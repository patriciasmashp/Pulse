"""Serve only the assembled dashboard. No file paths are exposed."""

import json
import time
from http.server import BaseHTTPRequestHandler

from .analytics import analyze
from .config import ROOT
from .demo import demo
from .threads import places


def render(snapshot):
    def asset(name):
        return (ROOT / "web" / name).read_text(encoding="utf8")

    data = json.dumps(snapshot, ensure_ascii=False).replace("<", "\\u003c")
    scripts = f'<script id="snapshot" type="application/json">{data}</script>'
    for name in ("ranking.js", "dashboard.js"):
        scripts += f"<script>{asset(name)}</script>"
    return (
        asset("index.html")
        .replace("<!--STYLE-->", f"<style>{asset('style.css')}</style>")
        .replace("<!--SCRIPTS-->", scripts)
        .encode()
    )


class Dashboard:
    def __init__(self, topics, queries, collector=None):
        self.categories = list(topics)
        self.queries = queries
        self.collector = collector

    def page(self):
        end = int(time.time()) + 1
        if self.collector:
            running, state = self.collector.status
            posts, archive = self.collector.store.window(end)
        else:
            end = end // 3600 * 3600
            running, state = False, "Демо"
            posts, archive = demo(end, self.queries), []
        return render(
            dict(
                **analyze(posts, end, discover=bool(self.collector)),
                archive=archive,
                running=running,
                demo=self.collector is None,
                state=state,
                places=list(places) + ["Не определено"],
                cats=self.categories,
            )
        )


def handler(dashboard):
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path == "/favicon.ico":
                self.send_response(204)
                self.end_headers()
                return
            if self.path != "/":
                return self.send_error(404)
            body = dashboard.page()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    return Handler
