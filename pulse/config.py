import json
import os
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def read_secret(name):
    """Prefer the process environment, including an explicit empty value."""
    if name in os.environ:
        return os.environ[name].strip()
    try:
        lines = (ROOT / ".env").read_text(encoding="utf-8-sig").splitlines()
    except FileNotFoundError:
        return ""
    for line in lines:
        key, sep, value = line.strip().removeprefix("export ").partition("=")
        if not sep or key.strip() != name:
            continue
        value = value.strip()
        if value.startswith(("'", '"')):
            content, end, rest = value[1:].partition(value[0])
            if not end or (rest.strip() and not rest.lstrip().startswith("#")):
                raise SystemExit(f"Проверьте кавычки для {name} в .env")
            return content.strip()
        return (
            re.split(r"\s+#", value, maxsplit=1)[0] if not value.startswith("#") else ""
        )
    return ""


def load_topics():
    path = ROOT / "topics.json"
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    if (
        not isinstance(data, dict)
        or not data
        or not all(
            isinstance(qs, list)
            and qs
            and all(isinstance(q, str) and q.strip() for q in qs)
            for qs in data.values()
        )
    ):
        raise ValueError(
            "topics.json должен содержать категории с непустыми списками запросов"
        )
    return data
