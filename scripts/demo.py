"""Check the fictional library example and optionally export a standalone preview."""

from __future__ import annotations

import argparse
import re
from datetime import datetime, timezone
from html import escape
from pathlib import Path
from tempfile import TemporaryDirectory

from paste_ingest import save_note

EXAMPLE = Path(__file__).resolve().parents[1] / "examples" / "library"

# A fixed set of fictional inputs. The demo never enumerates your raw/ or wiki/.
NOTES = [
    (3, "Door count",
     "First Sunday at the library. We counted 48 entries, 31 of them after 1 pm. "
     "The counter includes anyone coming back in. The desk recorded 16 loans."),
    (10, "Desk interviews",
     "At checkout today we asked 12 visitors why they came. Seven used the study "
     "tables without borrowing anything. Three borrowed books and two returned them."),
    (17, "Shift roster",
     "I have volunteers for the noon shift on all four Sundays in June. "
     "The 2 pm slot is still open on 14 and 28 June."),
]
LINK = re.compile(r"\[\[([^|\]]+)\|([^\]]+)\]\]")


def build_vault(root: Path) -> list[Path]:
    """Exercise the real note importer, then apply hand-edited example pages."""
    paths = [Path("topics/sunday-hours.md"), Path("concepts/measuring-visits.md")]
    for day, title, text in NOTES:
        now = datetime(2026, 5, day, 16, tzinfo=timezone.utc)
        inbox = save_note(title, text, root / "raw/inbox", now)
        routed = root / "raw/notes" / inbox.name
        routed.parent.mkdir(parents=True, exist_ok=True)
        inbox.rename(routed)
        meta = routed / "metadata.yaml"
        contents = meta.read_text(encoding="utf-8")
        if "status: raw\n" not in contents or (routed / "content.md").read_text(encoding="utf-8") != text:
            raise ValueError(f"Incomplete inbox note: {title}")
        meta.write_text(contents.replace("status: raw\n", "status: processed\n"), encoding="utf-8")
        paths.append(Path("sources") / f"{inbox.name}.md")

    pages = []
    for name in paths:
        page = root / "wiki" / name
        page.parent.mkdir(parents=True, exist_ok=True)
        page.write_bytes((EXAMPLE / "wiki" / name).read_bytes())
        pages.append(page)
    catalog = "# Library · fictional sample\n\n" + "".join(f"- [[{p.stem}]]\n" for p in pages)
    (root / "index.md").write_text(catalog, encoding="utf-8")
    return pages


def preview(root: Path, pages: list[Path]) -> str:
    """Render the example's limited Markdown conventions and check every link."""
    nav, articles = [], []
    slugs = {p.stem for p in pages}
    for page in pages:
        _, meta, body = page.read_text(encoding="utf-8").split("---", 2)
        info = dict(line.split(": ", 1) for line in meta.strip().splitlines())
        heading, *paragraphs = body.strip().split("\n\n")
        title = escape(heading.removeprefix("# "))
        if paragraphs[0] != "## TL;DR":
            raise ValueError(f"Missing overview in {page.name}")
        links = set()

        def link(match: re.Match) -> str:
            target, label = match.groups()
            links.add(target)
            if target == f"raw/notes/{page.stem}/content":
                note = (root / f"{target}.md").read_text(encoding="utf-8")
                return f"<q>{escape(note)}</q>"
            if target not in slugs:
                raise ValueError(f"Broken link from {page.name} to {target}")
            return f'<a href="#{target}">{label}</a>'

        section = []
        for paragraph in paragraphs:
            if paragraph.startswith("## "):
                heading = paragraph[3:].replace("Source", "Original note")
                section.append(f"<h2>{escape(heading)}</h2>")
            else:
                section.append(f"<p>{LINK.sub(link, escape(paragraph))}</p>")
        cited = sum(k.startswith(("2026-", "raw/")) for k in links)
        if cited != int(info["source_count"]):
            raise ValueError(f"Check the source count in {page.name}")
        kind = escape(info["page_type"])
        stamp = datetime.fromisoformat(info["last_updated"]).strftime("%d %b %Y")
        nav.append(f'<a href="#{page.stem}">{title}<small>{kind}</small></a>')
        articles.append(
            f'<article id="{page.stem}" tabindex="-1"><div class="meta">{kind} · {stamp}</div>'
            f'<h1>{title}</h1>{"".join(section)}</article>'
        )
    template = (EXAMPLE / "preview.html").read_text(encoding="utf-8")
    return template.replace("<!-- navigation -->", "".join(nav)).replace("<!-- pages -->", "".join(articles))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--html", type=Path, help="Write a standalone preview to this file.")
    parser.add_argument("--vault", type=Path, help="Keep the example in a new folder for Obsidian.")
    args = parser.parse_args()
    with TemporaryDirectory() as tmp:
        root = args.vault or Path(tmp)
        if args.vault:
            root.mkdir(parents=True, exist_ok=False)
        pages = build_vault(root)
        html = preview(root, pages)
        if args.html:
            args.html.parent.mkdir(parents=True, exist_ok=True)
            args.html.write_text(html, encoding="utf-8")
        print(f"OK: {len(NOTES)} sample notes, {len(pages)} wiki pages, all citations resolved.")


if __name__ == "__main__":
    main()
