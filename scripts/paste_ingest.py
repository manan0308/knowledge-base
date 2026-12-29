"""Save stdin as an inbox note. Example: cat article.md | python3 paste_ingest.py "title"."""

from __future__ import annotations

import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
INBOX = REPO_ROOT / "raw" / "inbox"


def slugify(text: str, max_len: int = 80) -> str:
    return re.sub(r"[\W_]+", "-", text.lower())[:max_len].strip("-") or "note"


def save_note(title: str, content: str, inbox: Path = INBOX,
              created_at: datetime | None = None) -> Path:
    if not title.strip():
        raise ValueError("title empty")
    if not content.strip():
        raise ValueError("stdin empty")
    now = created_at or datetime.now(timezone.utc)
    date = now.date().isoformat()
    out_dir = inbox / f"{date}-{slugify(title)}"
    # Raw documents are immutable. A repeated slug must never replace a note.
    out_dir.mkdir(parents=True)
    (out_dir / "content.md").write_text(content, encoding="utf-8")
    (out_dir / "metadata.yaml").write_text(
        "source_type: note\n"
        f"title: {json.dumps(title, ensure_ascii=False)}\n"
        f"date: {date}\n"
        "status: raw\n"
        f"fetched_at: {now.isoformat()}\n",
        encoding="utf-8",
    )
    return out_dir


def main() -> None:
    if len(sys.argv) != 2:
        sys.exit("usage: paste_ingest.py <title>")
    try:
        out_dir = save_note(sys.argv[1], sys.stdin.read())
    except FileExistsError as exc:
        sys.exit(f"note already exists at {exc.filename}. Choose another title.")
    except ValueError as exc:
        sys.exit(f"error: {exc}")
    print(f"saved -> {out_dir}")


if __name__ == "__main__":
    main()
