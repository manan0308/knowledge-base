"""Import posts from a public or authenticated RSS feed into raw/inbox/.

Usage:
    SUBSTACK_RSS_URL=https://example.substack.com/feed python3 fetch_substack.py
    python3 fetch_substack.py --rss-url https://example.substack.com/feed --limit 10

Put private feed URLs and any substack.sid cookie in .env. An explicit
--rss-url never picks up a saved cookie intended for another feed.
"""

from __future__ import annotations

import argparse
import json
import os
import re
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit

import feedparser
import requests
from dotenv import dotenv_values
from html2text import HTML2Text

REPO_ROOT = Path(__file__).resolve().parent.parent
INBOX = REPO_ROOT / "raw" / "inbox"


def slugify(text: str, max_len: int = 80) -> str:
    return re.sub(r"[\W_]+", "-", text.lower())[:max_len].strip("-")


def fetch(url: str, feed_url: str, auth_token: str | None) -> requests.Response:
    target, source = urlsplit(url), urlsplit(feed_url)
    if target.scheme not in ("https", "http") or not target.hostname:
        raise ValueError("expected HTTP(S) URL")
    # Entry URLs come from the feed. Never forward its cookie to other sites.
    cookies = {}
    if auth_token and target.scheme == source.scheme == "https" and target.netloc == source.netloc:
        cookies["substack.sid"] = auth_token
    response = requests.get(
        url, headers={"User-Agent": "knowledge-base/1.0 (personal use)"},
        cookies=cookies, timeout=30, allow_redirects=not cookies,
    )
    response.raise_for_status()
    if response.is_redirect:
        raise ValueError("use the final HTTPS URL for authenticated requests")
    return response


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--rss-url")
    parser.add_argument("--auth-token")
    parser.add_argument("--limit", type=int, default=20)
    parser.add_argument("--publication", help="Inbox subfolder name. Defaults to feed title.")
    args = parser.parse_args()

    # Keep the selected URL and its cookie together. A shell override must
    # never inherit a cookie meant for a different URL in the .env file.
    settings = os.environ if "SUBSTACK_RSS_URL" in os.environ else dotenv_values(REPO_ROOT / ".env")
    rss_url = args.rss_url or settings.get("SUBSTACK_RSS_URL")
    token = args.auth_token
    if not args.rss_url and token is None:
        token = settings.get("SUBSTACK_AUTH_TOKEN")
    if not rss_url or args.limit < 1:
        parser.error("provide SUBSTACK_RSS_URL or --rss-url and a positive limit")
    if token and urlsplit(rss_url).scheme != "https":
        parser.error("use HTTPS for authenticated feeds")

    try:
        response = fetch(rss_url, rss_url, token)
        feed = feedparser.parse(response.content, response_headers={
            "content-location": response.url,
            "content-type": response.headers.get("content-type", "application/rss+xml"),
        })
    except (requests.RequestException, ValueError) as exc:
        raise SystemExit(f"Feed failed ({type(exc).__name__}). Check the feed URL and access.") from None
    if feed.bozo and not feed.entries:
        raise SystemExit("Could not parse RSS. Check the feed URL and access.")

    publication = slugify(args.publication or feed.feed.get("title", "")) or "newsletter"
    INBOX.mkdir(parents=True, exist_ok=True)

    h2t = HTML2Text()
    h2t.ignore_links = False
    h2t.body_width = 0

    written = skipped = failed = 0
    for entry in feed.entries[:args.limit]:
        title = entry.get("title", "untitled")
        link = entry.get("link", "")
        if entry.get("published_parsed"):
            published = datetime(*entry.published_parsed[:6]).date().isoformat()
        else:
            published = datetime.now(timezone.utc).date().isoformat()

        slug = f"{published}-{slugify(title)}"
        out_dir = INBOX / publication / slug
        if out_dir.exists():
            skipped += 1
            print(f"skip: {publication}/{slug}")
            continue

        try:
            html = fetch(link, rss_url, token).text
            md = h2t.handle(html)
        except Exception as exc:
            failed += 1
            print(f"fail: {slug} ({type(exc).__name__})")
            continue

        out_dir.mkdir(parents=True)
        (out_dir / "content.md").write_text(md, encoding="utf-8")
        (out_dir / "metadata.yaml").write_text(
            "source_type: article\n"
            f"publication: {json.dumps(publication, ensure_ascii=False)}\n"
            f"title: {json.dumps(title, ensure_ascii=False)}\n"
            f"url: {json.dumps(link, ensure_ascii=False)}\n"
            f"date: {published}\n"
            "status: raw\n"
            f"fetched_at: {datetime.now(timezone.utc).isoformat()}\n",
            encoding="utf-8",
        )
        written += 1
        print(f"ok:   {publication}/{slug}")

    print(f"\nwritten={written}  skipped={skipped}  failed={failed}  -> {INBOX}/{publication}/")
    if failed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
