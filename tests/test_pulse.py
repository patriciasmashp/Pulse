import os
from datetime import datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import Mock, patch
from urllib.error import HTTPError

from pulse import config
from pulse.analytics import analyze
from pulse.collector import Collector
from pulse.dashboard import Dashboard, render
from pulse.storage import DAY, Post, Store
from pulse.threads import normalize

END = 1800000123


def post(age=1, author="author", body="новый проект"):
    return Post(END - age, "Тест", "проект", "Россия", author, body, "")


class Tests(TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.store = Store(self.root / "test.sqlite")
        self.client = Mock()
        self.collector = Collector(
            self.client,
            self.store,
            [("Тест", "проект"), ("Тест", "идея")],
            lambda delay: None,
        )

    def test_config(self):
        with (
            patch.object(config, "ROOT", self.root),
            patch.dict(os.environ, {}, clear=True),
        ):
            self.assertEqual(config.read_secret("THREADS_TOKEN"), "")
            (self.root / ".env").write_text(
                'THREADS_TOKEN="test#1" # comment', encoding="utf-8-sig"
            )
            self.assertEqual(config.read_secret("THREADS_TOKEN"), "test#1")
            os.environ["THREADS_TOKEN"] = ""
            self.assertEqual(config.read_secret("THREADS_TOKEN"), "")

    def test_rolling_window(self):
        result = analyze(
            [post(x) for x in (0, 1, 3600, 3601, DAY, 2 * DAY, 2 * DAY + 1)], END
        )
        self.assertEqual(result["recent"], 4)
        self.assertEqual(
            [x[0] for x in result["items"][0]["geo"]["Россия"]], [0, 0, 1, 23, 47]
        )

    def test_archive_and_retention(self):
        self.store.save([("a", post(7 * DAY)), ("b", post(7 * DAY + 1))], END)
        self.assertEqual(self.store.window(END), ([], [("проект", END - 7 * DAY)]))
        self.store.save([], END + 1)
        self.assertIsNone(self.store.sole_author())

    def test_phrase_threshold_and_whole_words(self):
        posts = [post(author=str(i)) for i in range(4)]
        self.assertEqual(len(analyze(posts[:3] + posts[:1], END)["items"]), 1)
        extra = post(body="новый проектор")
        phrase = analyze(posts + [extra], END)["items"][1]
        self.assertEqual(len(phrase["geo"]["Россия"]), 4)

    def test_empty(self):
        self.client.search.return_value = []
        self.assertIn("Нет результатов", self.collector.run_once())

    def test_stop_on_denied(self):
        self.client.search.side_effect = HTTPError("", 403, "", {}, None)
        self.assertIn("403", self.collector.run_once())
        self.assertEqual(self.client.search.call_count, 1)
        self.assertFalse(self.collector.status[0])

    @patch("pulse.collector.time.time", return_value=END)
    def test_collect_and_render(self, clock):
        self.client.username.return_value = "author"
        self.client.search.return_value = [
            {"text": "abc"},
            {
                "text": "Тест в Москве",
                "username": "author",
                "timestamp": datetime.fromtimestamp(END - 1, timezone.utc).isoformat(),
                "id": "1",
            },
        ]
        message = self.collector.run_once()
        self.assertIn("только ваши посты", message)
        self.assertIn("без кириллицы 2 · добавлено 1", message)
        self.assertEqual(self.store.window(END)[0][0].query, "проект")
        self.assertIn(
            "Тест в Москве", Dashboard(["Тест"], [], self.collector).page().decode()
        )

    def test_untrusted_text_and_links(self):
        row = {
            "text": "Пост",
            "permalink": "https://threads.net.example.org",
            "timestamp": "2026-01-01T10:00:00Z",
        }
        self.assertEqual(normalize(row, "cat", "q").link, "")
        self.assertNotIn(b"</script><img", render({"text": "</script><img"}))

    def test_preview(self):
        html = Dashboard(["Тест"], [("Тест", "спорт")]).page()
        self.assertIn(b'"demo": true', html)
        self.assertNotIn(b"<!--SCRIPTS-->", html)
