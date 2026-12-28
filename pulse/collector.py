"""One query commits atomically. Status is published as an immutable pair."""

import sqlite3
import time
from urllib.error import HTTPError

from .threads import normalize


class Collector:
    def __init__(self, client, store, queries, pause=time.sleep):
        self.client = client
        self.store = store
        self.queries = queries
        self.pause = pause
        self.status = (True, "Ожидание запуска")

    def access_hint(self):
        author = self.store.sole_author()
        try:
            if author and author == self.client.username():
                return " · В базе только ваши посты. Проверьте Advanced Access для threads_keyword_search в Meta App Review."
        except (OSError, ValueError):
            pass
        return ""

    def run_once(self):
        errors = received = skipped = added = 0
        last_error = ""
        for i, (category, query) in enumerate(self.queries, 1):
            self.status = (
                True,
                f"Сбор {i}/{len(self.queries)} · получено {received} · добавлено {added} · ошибок {errors}",
            )
            try:
                rows = self.client.search(query)
                received += len(rows)
                records = []
                for row in rows:
                    post = normalize(row, category, query)
                    if post is None:
                        skipped += 1
                    else:
                        records.append((row["id"], post))
                added += self.store.save(records, int(time.time()))
            except (OSError, sqlite3.Error, ValueError, KeyError, TypeError) as exc:
                errors += 1
                code = exc.code if isinstance(exc, HTTPError) else type(exc).__name__
                last_error = f"Ошибка {code} · {query}"
                print(last_error, flush=True)
                if code in (400, 401, 403, 429):
                    break
            if i < len(self.queries):
                self.pause(2)
        if errors:
            message = f"{last_error} · всего ошибок {errors}"
        elif not received:
            message = "Нет результатов API. Проверьте доступ к публичному поиску threads_keyword_search и запросы в topics.json"
        elif received == skipped:
            message = "Все результаты исключены фильтром языка"
        else:
            message = "Сбор завершён"
        message += (
            f" · получено {received} · без кириллицы {skipped} · добавлено {added}"
        )
        if not errors:
            message += self.access_hint()
        self.status = False, message
        return message

    def run(self):
        while True:
            try:
                print(self.run_once(), flush=True)
            except (
                Exception
            ) as exc:  # Keep the background worker alive without logging tokens.
                self.status = False, f"Ошибка сбора · {type(exc).__name__}"
                print(self.status[1], flush=True)
            self.pause(4 * 3600)
