"""SQLite storage compatible with the original Pulse database."""

import sqlite3
from contextlib import closing
from typing import NamedTuple

DAY = 86400


class Post(NamedTuple):
    timestamp: int
    category: str
    query: str
    region: str
    author: str
    body: str
    link: str


class Store:
    def __init__(self, path):
        self.path = path
        with self.connection() as conn:
            conn.execute("""CREATE TABLE IF NOT EXISTS posts(
                id TEXT PRIMARY KEY, t INTEGER, cat TEXT, q TEXT, geo TEXT,
                author TEXT, body TEXT, url TEXT)""")

    def connection(self):
        return closing(sqlite3.connect(self.path, timeout=20))

    def save(self, records, now):
        cutoff = now - 7 * DAY
        with self.connection() as conn, conn:
            cursor = conn.executemany(
                "INSERT OR IGNORE INTO posts VALUES(?,?,?,?,?,?,?,?)",
                ((key, *post) for key, post in records if post.timestamp >= cutoff),
            )
            conn.execute("DELETE FROM posts WHERE t<?", (cutoff,))
            return cursor.rowcount

    def sole_author(self):
        with self.connection() as conn:
            names = conn.execute(
                "SELECT DISTINCT author FROM posts WHERE author != '' LIMIT 2"
            ).fetchall()
        return names[0][0] if len(names) == 1 else None

    def window(self, end):
        with self.connection() as conn:
            rows = conn.execute(
                """SELECT t,cat,q,geo,author,body,url FROM posts
                WHERE t>=? AND t<? ORDER BY t DESC""",
                (end - 2 * DAY, end),
            )
            posts = [Post(*row) for row in rows]
            archive = []
            if not posts or posts[0].timestamp < end - DAY:
                archive = conn.execute(
                    """SELECT q,t FROM posts WHERE t>=? AND t<?
                    ORDER BY t DESC LIMIT 5""",
                    (end - 7 * DAY, end - DAY),
                ).fetchall()
        return posts, archive
