"""Start the local Pulse dashboard or export an offline demo."""

import argparse
from http.server import ThreadingHTTPServer
from threading import Thread

from pulse.collector import Collector
from pulse.config import ROOT, load_topics, read_secret
from pulse.dashboard import Dashboard, handler
from pulse.storage import Store
from pulse.threads import Threads


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--preview", action="store_true", help="Создать Demo.html в папке проекта"
    )
    args = parser.parse_args()
    topics = load_topics()
    queries = [(category, q) for category, words in topics.items() for q in words]
    if args.preview:
        (ROOT / "Demo.html").write_bytes(Dashboard(topics, queries).page())
        return
    token = read_secret("THREADS_TOKEN")
    collector = (
        Collector(Threads(token), Store(ROOT / "threads.sqlite"), queries)
        if token
        else None
    )
    dashboard = Dashboard(topics, queries, collector)
    with ThreadingHTTPServer(("127.0.0.1", 8765), handler(dashboard)) as server:
        if collector:
            Thread(target=collector.run, daemon=True).start()
        print("http://127.0.0.1:8765", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
