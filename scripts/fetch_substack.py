"""Fetch posts from a Substack/RSS feed and drop them in raw/inbox/.

Works for any RSS-served newsletter (Substack, Stratechery, Ghost, etc.).
For paywalled feeds, set SUBSTACK_AUTH_TOKEN to a token from your authenticated
RSS URL or a session cookie. For public feeds, leave it blank.

Usage:
    SUBSTACK_RSS_URL=https://example.substack.com/feed python3 fetch_substack.py
    python3 fetch_substack.py --rss-url https://example.substack.com/feed --limit 10
"""

from __future__ import annotations

import argparse
import os
import re
from datetime import datetime, timezone
from pathlib import Path

import feedparser
import requests
from html2text import HTML2Text

REPO_ROOT = Path(__file__).resolve().parent.parent
INBOX = REPO_ROOT / "raw" / "inbox"


def slugify(text: str, max_len: int = 80) -> str:
    text = text.lower().strip()
    text = re.sub(r"[^a-z0-9]+", "-", text).strip("-")
    return text[:max_len]


def fetch_html(url: str, auth_token: str | None) -> str:
    headers = {"User-Agent": "knowledge-base/1.0 (personal use)"}
    cookies = {}
    if auth_token:
        # Substack uses substack.sid; other Ghost-based newsletters use different
        # cookie names. Adjust as needed for your feed.
        cookies["substack.sid"] = auth_token
    r = requests.get(url, headers=headers, cookies=cookies, timeout=30)
    r.raise_for_status()
    return r.text


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--rss-url", default=os.environ.get("SUBSTACK_RSS_URL"))
    parser.add_argument("--auth-token", default=os.environ.get("SUBSTACK_AUTH_TOKEN"))
    parser.add_argument("--limit", type=int, default=20)
    parser.add_argument("--publication", default=None,
                        help="Subfolder name under raw/inbox/. Defaults to feed title.")
    args = parser.parse_args()

    if not args.rss_url:
        raise SystemExit("Set SUBSTACK_RSS_URL or pass --rss-url")

    feed = feedparser.parse(args.rss_url)
    if feed.bozo and not feed.entries:
        raise SystemExit(f"Failed to parse feed: {feed.bozo_exception}")

    publication = args.publication or slugify(feed.feed.get("title", "newsletter"))
    INBOX.mkdir(parents=True, exist_ok=True)

    h2t = HTML2Text()
    h2t.ignore_links = False
    h2t.body_width = 0

    written = skipped = failed = 0
    for entry in feed.entries[: args.limit]:
        title = entry.get("title", "untitled")
        link = entry.get("link", "")
        try:
            published = datetime(*entry.published_parsed[:6]).date().isoformat()
        except Exception:
            published = datetime.now(timezone.utc).date().isoformat()

        slug = f"{published}-{slugify(title)}"
        out_dir = INBOX / publication / slug
        if out_dir.exists():
            skipped += 1
            print(f"skip: {publication}/{slug}")
            continue

        try:
            html = fetch_html(link, args.auth_token)
            md = h2t.handle(html)
        except Exception as e:
            failed += 1
            print(f"fail: {slug}: {e}")
            continue

        out_dir.mkdir(parents=True)
        (out_dir / "content.md").write_text(md)
        (out_dir / "metadata.yaml").write_text(
            "source_type: article\n"
            f"publication: {publication}\n"
            f"title: {title!r}\n"
            f"url: {link}\n"
            f"date: {published}\n"
            "status: raw\n"
            f"fetched_at: {datetime.now(timezone.utc).isoformat()}\n"
        )
        written += 1
        print(f"ok:   {publication}/{slug}")

    print(f"\nwritten={written}  skipped={skipped}  failed={failed}  -> {INBOX}/{publication}/")


if __name__ == "__main__":
    main()
