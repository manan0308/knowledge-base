"""Read content from stdin and drop it in raw/inbox/ as a note.

Usage:
    pbpaste | python3 paste_ingest.py "my note title"
    cat article.md | python3 paste_ingest.py "article title"
"""

from __future__ import annotations

import re
import sys
from datetime import datetime, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
INBOX = REPO_ROOT / "raw" / "inbox"


def slugify(text: str, max_len: int = 80) -> str:
    text = text.lower().strip()
    text = re.sub(r"[^a-z0-9]+", "-", text).strip("-")
    return text[:max_len]


def main() -> None:
    if len(sys.argv) < 2:
        sys.exit("usage: paste_ingest.py <title>")
    title = sys.argv[1]
    content = sys.stdin.read()
    if not content.strip():
        sys.exit("error: stdin empty")

    date = datetime.now(timezone.utc).date().isoformat()
    slug = f"{date}-{slugify(title)}"
    out_dir = INBOX / slug
    out_dir.mkdir(parents=True, exist_ok=True)

    (out_dir / "content.md").write_text(content)
    (out_dir / "metadata.yaml").write_text(
        "source_type: note\n"
        f"title: {title!r}\n"
        f"date: {date}\n"
        "status: raw\n"
        f"fetched_at: {datetime.now(timezone.utc).isoformat()}\n"
    )
    print(f"saved -> {out_dir}")


if __name__ == "__main__":
    main()
