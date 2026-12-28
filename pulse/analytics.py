"""Group posts within a 48-hour window ending at an exclusive timestamp."""

import itertools
import re
from collections import defaultdict

from .storage import DAY

STOP = set(
    "это как для что про или вот кто где уже мне все ещё есть так его без был она мои них тут вас нас когда если только тоже очень можно просто сегодня почему меня свою мой вам чем ещё".split()
)


def phrases(posts):
    authors = defaultdict(set)
    matches = defaultdict(list)
    for post in posts:
        words = re.findall("[а-яё]{3,}", post.body.lower())
        pairs = dict.fromkeys(itertools.pairwise(words))
        for x, y in pairs:
            if x in STOP or y in STOP:
                continue
            phrase = f"{x} {y}"
            matches[phrase].append(post)
            if post.author:
                authors[phrase].add(post.author)
    for phrase in sorted(authors, key=lambda p: -len(authors[p]))[:5]:
        if len(authors[phrase]) >= 4 and phrase != posts[0].query.lower():
            yield phrase, matches[phrase]


def group(posts, end, phrase=None):
    regions = defaultdict(list)
    for post in posts:
        bucket = regions[post.region]
        hour = (end - 1 - post.timestamp) // 3600
        bucket.append(
            [hour, post.author, post.body[:180] if len(bucket) < 8 else "", post.link]
        )
    first = posts[0]
    return {
        "name": phrase or first.query,
        "cat": first.category,
        "geo": regions,
        "source": first.query,
        "found": phrase is not None,
    }


def analyze(posts, end, discover=True):
    grouped = defaultdict(list)
    recent = 0
    for post in posts:
        if end - 2 * DAY <= post.timestamp < end:
            grouped[post.query].append(post)
            recent += int(post.timestamp >= end - DAY)
    items = []
    for subset in grouped.values():
        items.append(group(subset, end))
        if discover:
            items.extend(group(matches, end, name) for name, matches in phrases(subset))
    return {"items": items, "recent": recent, "end": end}
