"""Thu thập tin crypto từ RSS và lưu vào bảng news_items trên PostgreSQL.

Chạy độc lập trên Heroku để giữ lịch sử tin trong lúc hệ thống chính đang
được phát triển. Bảng và cách tính id (SHA-256 của URL đã chuẩn hóa) giống
module news của backend, nên dữ liệu nạp thẳng được vào database chính.

    python collector.py --once      lấy một lượt rồi thoát
    python collector.py --loop      lấy lặp lại theo NEWS_POLL_INTERVAL_SECONDS
    python collector.py --dry-run   lấy và in thống kê, không cần database
"""

from __future__ import annotations

import argparse
import calendar
import hashlib
import html
import json
import logging
import os
import re
import time
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

import feedparser
import httpx

log = logging.getLogger("news-collector")

DEFAULT_FEEDS = (
    "coindesk=https://www.coindesk.com/arc/outboundfeeds/rss/,"
    "cointelegraph=https://cointelegraph.com/rss,"
    "bitcoinmagazine=https://bitcoinmagazine.com/feed"
)

COIN_KEYWORDS = {
    "BTC": ("bitcoin", "btc"),
    "ETH": ("ethereum", "ether", "eth"),
}

SCHEMA = """
CREATE TABLE IF NOT EXISTS news_items (
    id            text PRIMARY KEY,
    title         text NOT NULL,
    content       text,
    source        text,
    url           text,
    published_at  bigint,
    crawled_at    bigint,
    related_coins text[],
    provider      text,
    raw_payload   jsonb
);
CREATE INDEX IF NOT EXISTS ix_news_items_published_at ON news_items (published_at DESC);
CREATE INDEX IF NOT EXISTS ix_news_items_related_coins ON news_items USING gin (related_coins);
"""

INSERT = """
INSERT INTO news_items
    (id, title, content, source, url, published_at, crawled_at, related_coins, provider, raw_payload)
VALUES
    (%(id)s, %(title)s, %(content)s, %(source)s, %(url)s, %(published_at)s, %(crawled_at)s,
     %(related_coins)s, %(provider)s, %(raw_payload)s::jsonb)
ON CONFLICT (id) DO NOTHING
"""


def parse_feeds(value: str) -> list[tuple[str, str]]:
    feeds = []
    for part in value.split(","):
        name, _, url = part.strip().partition("=")
        if name and url:
            feeds.append((name, url))
    return feeds


def normalize_url(url: str) -> str:
    """Bỏ tham số utm_* và phần #fragment để cùng một bài có cùng một URL."""
    parts = urlsplit(url.strip())
    query = [(k, v) for k, v in parse_qsl(parts.query, keep_blank_values=True) if not k.lower().startswith("utm_")]
    return urlunsplit((parts.scheme, parts.netloc, parts.path, urlencode(query), ""))


def news_id(normalized_url: str) -> str:
    return hashlib.sha256(normalized_url.encode("utf-8")).hexdigest()


def strip_html(text: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", text or ""))).strip()


def related_coins(text: str) -> list[str]:
    lowered = text.lower()
    return [coin for coin, words in COIN_KEYWORDS.items() if any(re.search(rf"\b{w}\b", lowered) for w in words)]


def to_item(entry: dict, source: str, now_ms: int) -> dict | None:
    link, title = entry.get("link"), strip_html(entry.get("title", ""))
    if not link or not title:
        return None
    url = normalize_url(link)
    content = strip_html(entry.get("summary", ""))
    parsed = entry.get("published_parsed") or entry.get("updated_parsed")
    published_at = calendar.timegm(parsed) * 1000 if parsed else now_ms
    return {
        "id": news_id(url),
        "title": title,
        "content": content,
        "source": source,
        "url": url,
        "published_at": published_at,
        "crawled_at": now_ms,
        "related_coins": related_coins(f"{title} {content}"),
        "provider": "rss",
        "raw_payload": json.dumps(entry, default=str),
    }


def fetch_items(feeds: list[tuple[str, str]]) -> list[dict]:
    """Lấy mọi feed; một feed lỗi chỉ ghi log và bỏ qua feed đó."""
    now_ms = int(time.time() * 1000)
    items: dict[str, dict] = {}
    headers = {"User-Agent": "news-collector/1.0"}
    with httpx.Client(timeout=20, follow_redirects=True, headers=headers) as client:
        for source, url in feeds:
            try:
                response = client.get(url)
                response.raise_for_status()
                entries = feedparser.parse(response.content).entries
            except Exception as exc:  # một feed lỗi không được làm hỏng cả lượt
                log.warning("feed %s lỗi: %s", source, exc)
                continue
            count = 0
            for entry in entries:
                item = to_item(entry, source, now_ms)
                if item:
                    items.setdefault(item["id"], item)
                    count += 1
            log.info("feed %s: %d tin", source, count)
    return list(items.values())


def database_url() -> str:
    url = os.environ["DATABASE_URL"]
    return url.replace("postgres://", "postgresql://", 1)


def collect_once(feeds: list[tuple[str, str]]) -> tuple[int, int]:
    import psycopg

    items = fetch_items(feeds)
    new = 0
    with psycopg.connect(database_url()) as conn:
        conn.execute(SCHEMA)
        for item in items:
            new += conn.execute(INSERT, item).rowcount
    log.info("lấy được %d tin, %d tin mới", len(items), new)
    return len(items), new


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    logging.getLogger("httpx").setLevel(logging.WARNING)
    parser = argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--once", action="store_true")
    mode.add_argument("--loop", action="store_true")
    mode.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    feeds = parse_feeds(os.environ.get("NEWS_RSS_FEEDS", DEFAULT_FEEDS))
    interval = int(os.environ.get("NEWS_POLL_INTERVAL_SECONDS", "900"))

    if args.dry_run:
        items = fetch_items(feeds)
        btc = sum("BTC" in item["related_coins"] for item in items)
        log.info("dry-run: %d tin, %d tin về BTC", len(items), btc)
        return
    if args.once:
        collect_once(feeds)
        return
    while True:
        try:
            collect_once(feeds)
        except Exception:  # lỗi một lượt không được dừng vòng lặp
            log.exception("lượt thu thập lỗi")
        time.sleep(interval)


if __name__ == "__main__":
    main()
