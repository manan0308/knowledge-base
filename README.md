# Knowledge Base

[Run locally](#run-locally) · [File-based wiki](#optional-file-based-wiki) · [More projects](https://www.mananagarwal.in/ai-tinkering/)

Keep notes, articles and transcripts together. Search for a claim, jump to the line it came from and save the evidence in a linked note. The local notebook starts empty and works without an account, model or API key.

## Run locally

Use Git and Python 3. The browser app needs no additional packages or build step.

```sh
git clone https://github.com/manan0308/knowledge-base.git
cd knowledge-base
python3 -m http.server 8073 --bind 127.0.0.1 --directory web
```

Open [the local notebook](http://127.0.0.1:8073/). If you already have a JSON backup, choose **Import** to restore it. Stop the server with Ctrl+C. To return to this library, run the last command again and use the same browser profile, address and port.

For static hosting, serve only the contents of [web/](web/) under any HTTPS subdirectory. Keep the rest of the checkout outside the public web root.

## Build your first connection

1. **Add a source.** Choose **New note**, add a title and paste some text. The author, date or URL is optional. Select **Save note**. You can also **Import** a file from your phone or computer.
2. **Find a passage.** Open **Ask library**, enter a question using words from the source and select **Find answers**. Tap a citation to see the exact line in context.
3. **Keep the evidence.** Select a line number to quote that line in a new note, or choose **Save excerpts as note** in the results. Add your own interpretation and save. The original source now shows the new note under **Linked from**.

Your library stays in this browser. **Export** downloads a plain-text JSON backup. Keep one before changing devices or clearing site data.

## Get more from the library

| Task | How it works |
| --- | --- |
| Bring in existing files | Import one or more UTF-8 TXT, Markdown, CSV, SRT or VTT files. You can also drag files onto the page. Each text source can be up to 2 MB. |
| Preserve the original | Imported text is read-only. Use **Make a copy** to edit a version that links to the original. The attribution field never fetches a URL. |
| Search by title or text | Search filters titles, previous titles, source details and body text. Select a result to reach the first matching line. On phones, use **Hide** and **Show** to make room for reading. |
| Connect sources | Select **Link a source** or type `[[title]]`. Use `[[title#L42]]` to link directly to line 42. Renamed notes retain their earlier titles as aliases. |
| Take a note elsewhere | Open the note and select **Markdown** to download it. Treat exported text as untrusted if another tool renders embedded HTML. |

For a shorter label, write `[[title|label]]`. For keyboard access, press **Ctrl K** or **⌘ K** to focus search. Enter opens the first result. Use the arrow keys to browse and Escape to return to search. In the editor, **Ctrl Enter** or **⌘ Enter** saves.

### How questions work

**Ask library** ranks matching passages across your sources and shows up to six excerpts, with at most two per source. A precise name or phrase helps when a question finds too little. Results link to the original line numbers, so editing the lines in a note can change where a citation lands.

When a compatible browser already has its [on-device Prompt API model](https://developer.chrome.com/docs/ai/prompt-api) available, **Summarize on device** can draft an English answer from the displayed passages. Check the source lines yourself. The app never uploads documents to a model server.

### Privacy and recovery

Saved sources live in IndexedDB for this website and browser profile. They do not sync across devices. Clearing site data or closing a private window can erase them. Others using this profile and other apps on the same origin may have access. Use a dedicated trusted origin for sensitive material.

**Import** restores a JSON backup, skips identical entries and stops on a conflicting title without overwriting your current library. Restore in a fresh profile if you need to compare two versions. The full backup is limited to 30 MB. Protect exported files like the original documents.

## Optional file-based wiki

The repository also includes an [Obsidian](https://obsidian.md/) and [Claude Code](https://docs.claude.com/en/docs/claude-code/overview) workflow inspired by [Andrej Karpathy’s LLM Wiki pattern](https://gist.github.com/karpathy/442a6bf555914893e9891c11519de94f). The browser library and the local wiki are independent.

1. Open the cloned directory in Obsidian. Move exported Markdown into `raw/inbox/`, or pipe text into `python3 scripts/paste_ingest.py "title"`.
2. Review [CLAUDE.md](CLAUDE.md). Start Claude Code at the repository root, ask it to **classify and route inbox** and approve the destinations.
3. Ask it to **ingest the routed files**. Review the links, attribution and disagreements on the source, entity, concept, topic and debate pages under `wiki/`.

Check your provider’s pricing and privacy practices before processing documents. Git ignores personal files under `raw/` and `wiki/` as well as `index.md`, `log.md` and `.env`. Keep private backups.

### Optional RSS and YouTube importers

The CLI tools use Python 3.10 or newer. They contact the chosen external service when run and save text under `raw/inbox/`.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python scripts/fetch_substack.py --help
python scripts/fetch_youtube_captions.py --help
```

For a private RSS feed, copy [.env.example](.env.example) to `.env`. Set the final HTTPS feed URL and optional cookie together, then run `python scripts/fetch_substack.py --limit 5`. An explicit `--rss-url` skips the saved cookie. The optional YouTube cookie file only affects yt-dlp channel listing. Caption downloads require public English captions and may be rate-limited.

## Verify the build

```sh
# Retrieval, wiki links and backup validation with Node 22.7+
node --test tests/library.test.mjs

# CLI checks in the virtual environment above
python -m unittest discover -s tests -v

# Browser checks with Google Chrome installed
python -m pip install playwright
python tests/browser.py
```

The browser checks use temporary profiles on a loopback server. They exercise editing, mobile layouts, keyboard shortcuts, source links, pagination, backup recovery and stale-tab protection without uploading test documents.

## License

MIT
