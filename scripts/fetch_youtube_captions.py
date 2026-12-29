"""Fetch YouTube captions from a channel and drop them in raw/inbox/.

Uses yt-dlp to enumerate recent videos and youtube-transcript-api to pull
the auto-generated or human captions.

Usage:
    python3 fetch_youtube_captions.py --channel @DwarkeshPatel --limit 5

Notes:
    - YouTube rate-limits caption fetches. Expect IP cooldowns after ~15 in a
      short window. Keep --limit small or wait between channels.
    - YT_COOKIES_FILE applies only to yt-dlp channel listing.
      Caption downloads require public access.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

from dotenv import load_dotenv
from youtube_transcript_api import YouTubeTranscriptApi

REPO_ROOT = Path(__file__).resolve().parent.parent
INBOX = REPO_ROOT / "raw" / "inbox"


def slugify(text: str, max_len: int = 80) -> str:
    text = text.lower().strip()
    text = re.sub(r"[\W_]+", "-", text).strip("-")
    return text[:max_len]


def list_videos(channel: str, limit: int) -> list[dict]:
    cmd = [
        sys.executable, "-m", "yt_dlp", "--ignore-config",
        "--flat-playlist",
        "--dump-json",
        "--playlist-end", str(limit),
        f"https://www.youtube.com/@{channel.lstrip('@')}/videos",
    ]
    cookies = os.environ.get("YT_COOKIES_FILE")
    if cookies:
        cmd.extend(["--cookies", cookies])
    out = subprocess.check_output(cmd, text=True)
    return [json.loads(line) for line in out.strip().splitlines() if line]


def fetch_transcript(video_id: str) -> str:
    transcript = YouTubeTranscriptApi().fetch(video_id)
    lines = []
    for entry in transcript:
        ts = int(entry.start)
        h, rem = divmod(ts, 3600)
        m, s = divmod(rem, 60)
        lines.append(f"[{h:02d}:{m:02d}:{s:02d}] {entry.text}")
    if not lines:
        raise ValueError("empty transcript")
    return "\n".join(lines)


def main() -> None:
    load_dotenv(REPO_ROOT / ".env")
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--channel", required=True, help="e.g. @DwarkeshPatel")
    parser.add_argument("--limit", type=int, default=5)
    args = parser.parse_args()

    channel_slug = slugify(args.channel.lstrip("@"))
    if not channel_slug or args.limit < 1:
        parser.error("provide a channel handle and a positive limit")
    INBOX.mkdir(parents=True, exist_ok=True)

    try:
        videos = list_videos(args.channel, args.limit)
    except subprocess.CalledProcessError as e:
        raise SystemExit(f"yt-dlp failed: {e}")

    written = skipped = failed = 0
    for video in videos:
        title = video.get("title", "untitled")
        video_id = video.get("id")
        if not video_id:
            continue
        ts = video.get("timestamp")
        date = (
            datetime.fromtimestamp(ts, tz=timezone.utc).date().isoformat()
            if ts else "unknown"
        )
        slug = f"{date}-{slugify(title) or slugify(video_id)}"
        out_dir = INBOX / channel_slug / slug
        if out_dir.exists():
            skipped += 1
            print(f"skip: {channel_slug}/{slug}")
            continue

        try:
            transcript = fetch_transcript(video_id)
        except Exception as e:
            failed += 1
            print(f"fail: {slug}: {e}")
            continue

        out_dir.mkdir(parents=True)
        (out_dir / "transcript.md").write_text(transcript, encoding="utf-8")
        (out_dir / "metadata.yaml").write_text(
            "source_type: podcast\n"
            f"channel: {json.dumps(args.channel, ensure_ascii=False)}\n"
            f"title: {json.dumps(title, ensure_ascii=False)}\n"
            f"video_id: {json.dumps(video_id)}\n"
            f"url: https://www.youtube.com/watch?v={video_id}\n"
            f"date: {date}\n"
            "status: raw\n"
            f"fetched_at: {datetime.now(timezone.utc).isoformat()}\n",
            encoding="utf-8",
        )
        written += 1
        print(f"ok:   {channel_slug}/{slug}")

    print(f"\nwritten={written}  skipped={skipped}  failed={failed}  -> {INBOX}/{channel_slug}/")
    if failed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
