# Knowledge Base

Write notes, import transcripts and articles, and follow a claim back to its original line. The browser app opens with an empty library. You can also use the optional [Obsidian and Claude Code workflow](#work-with-obsidian-and-claude-code) for a file-based wiki inspired by [Andrej Karpathy’s LLM Wiki pattern](https://gist.github.com/karpathy/442a6bf555914893e9891c11519de94f).

## Run the browser app

```bash
git clone https://github.com/manan0308/knowledge-base.git
cd knowledge-base
python3 -m http.server 8090 --bind 127.0.0.1 --directory web
```

Open [the local notebook](http://127.0.0.1:8090/). Any static HTTPS host can serve the contents of `web/` under a subdirectory. Keep the rest of the checkout outside the web root. There is no backend, build step or account requirement.

### Add and connect sources

- **New note** saves your text and optional author, date or URL. The source field is for attribution. The app never fetches the URL.
- **Import** accepts one or more UTF-8 text files in TXT, Markdown, CSV, SRT or VTT format. You can also drop files on the page. Imported text is preserved as a read-only source. Use **Make a copy** for edits. The limit is 2 MB per text source and 30 MB for the full JSON backup.
- **Link a source** inserts a wiki link. You can also type `[[title]]`, `[[title|label]]` or `[[title#L42]]`. Open a line number to quote that line in a new linked note. Follow **Linked from** to see backlinks. Previous titles remain valid after a rename.
- **Search** filters titles, attribution and body text. Use ⌘ K or Ctrl K to focus it. Select a matching source to jump to the first matching line. Save from the editor with ⌘ Enter or Ctrl Enter.
- **Ask library** ranks passages by the words in your question and shows the source and original line number for each result. Save excerpts to create a linked note. When the browser reports that its [on-device Prompt API model](https://developer.chrome.com/docs/ai/prompt-api) is already available, **Summarize on device** can draft an English answer from the displayed passages. Check the citations yourself. Search works independently of the model.

### Privacy and backups

The browser stores saved sources in IndexedDB for this site and browser profile. There is no sync between devices or automatic connection to local files. Clearing site data, losing the browser profile or closing a private session can remove your notes. This is ordinary browser storage. Other apps on the same origin and people with access to the browser profile may be able to read it. For sensitive material, use a dedicated trusted origin.

**Export** downloads a plaintext JSON backup of all saved sources. Protect it like the original documents. **Import** restores the backup locally, skips identical entries and refuses conflicting titles without overwriting existing notes. **Markdown** downloads an individual source for a file-based workflow. Embedded HTML is displayed as text in the app. Treat exported files as untrusted when opening them in other tools.

## Work with Obsidian and Claude Code

For a local file-based wiki, open the cloned directory in [Obsidian](https://obsidian.md/). This is separate from the browser library. To move a note from the browser, download its Markdown and put it in `raw/inbox/`. You can also pipe text into `python3 scripts/paste_ingest.py "title"`.

Start [Claude Code](https://docs.claude.com/en/docs/claude-code/overview) from the repository root and review [CLAUDE.md](CLAUDE.md). Ask it to **classify and route inbox**, approve the destinations, then ask it to **ingest the routed files**. It uses raw documents to maintain linked source, person, organization, concept, topic and debate pages under `wiki/`. Review attribution and any disagreements before relying on them.

Check the provider’s costs and data handling before giving the agent private material. Git ignores files in `raw/` and `wiki/` and personal state in `index.md`, `log.md` and `.env`. Keep separate private backups.

## Optional RSS and YouTube importers

Use Python 3.10 or newer. The CLI importers write to `raw/inbox/`. They connect to external services only when you run them.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python scripts/fetch_substack.py --help
python scripts/fetch_youtube_captions.py --help
```

For private RSS, copy `.env.example` to `.env`, add the feed URL and optional cookie together, and run `python scripts/fetch_substack.py --limit 5`. An explicit `--rss-url` skips the saved cookie. Authenticated requests require a final HTTPS URL. A cookie configured for YouTube channel listing only affects yt-dlp. Caption retrieval requires publicly accessible English captions and may be rate-limited.

## Checks

```bash
# Node 22.7+ for local retrieval, links and backup validation
node --test tests/library.test.mjs

# Optional CLI dependencies above
python -m unittest discover -s tests -v

# Requires Google Chrome and Python Playwright
python -m pip install playwright
python tests/browser.py
```

The browser tests use an isolated profile and loopback server. They cover editing, multi-source retrieval, safe text rendering, line citations, reloads, pagination, JSON recovery and Markdown downloads across desktop and mobile sizes.

## License

MIT
