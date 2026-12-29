# Knowledge Base

A personal wiki inspired by [Andrej Karpathy’s LLM Wiki pattern](https://gist.github.com/karpathy/442a6bf555914893e9891c11519de94f).

Drop in a podcast transcript, article, thread or note. A coding agent uses [CLAUDE.md](CLAUDE.md) to read the source and update linked pages in an Obsidian vault. If a second guest disagrees with the first, both views stay on the topic page with links back to the original sources.

## Try the example offline

Use Python 3.10 or newer. The example needs no packages, account or network connection after cloning.

```bash
git clone https://github.com/manan0308/knowledge-base.git
cd knowledge-base
python3 scripts/demo.py --html demo.html
```

Open `demo.html` in a browser. Search for **volunteers** or select **Door count** to trace a claim back to the original note.

The demo passes three fictional library notes through the inbox importer, loads five hand-edited example pages and checks their citations. It only uses the bundled sample. To try the same files in Obsidian, run `python3 scripts/demo.py --vault ../library-example` and open the new folder as a vault.

On a VPS, run `python3 scripts/demo.py` for a disposable check or publish **only the generated HTML file**. Keep your checkout, sources, credentials and private wiki outside the web root.

## Set up your own vault

1. Open the cloned directory as an [Obsidian](https://obsidian.md/) vault. Exclude `examples/` from search and graph views to keep the fictional pages separate.
2. Add a note from any terminal. The importer saves the text and metadata in `raw/inbox/` and refuses to overwrite an existing note with the same date and title.

   ```bash
   printf '%s\n' 'What would make the Sunday shift easier to cover?' | python3 scripts/paste_ingest.py "Opening hours"
   ```

3. For agent-assisted synthesis, set up [Claude Code](https://docs.claude.com/en/docs/claude-code/overview) and run `claude` in the repo root. Check your provider’s costs and data handling before using private sources. The importer alone only saves documents.

The public repository ignores your `raw/`, `wiki/`, `index.md`, `log.md` and `.env` files. Keep a separate private backup of your work.

## Optional RSS and YouTube imports

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
```

The tests use sample responses. The following fetchers connect to the services you select and save results under `raw/inbox/`.

```bash
# Replace the example address with your feed
python scripts/fetch_substack.py --rss-url https://example.substack.com/feed --limit 5

# Public English captions, when available
python scripts/fetch_youtube_captions.py --channel @DwarkeshPatel --limit 3

# Adjust the channel list in the script before running a batch
./scripts/fetch_all_channels.sh 3
```

For a private feed, copy `.env.example` to `.env` and fill in the feed URL and optional session cookie there. Use `python scripts/fetch_substack.py --limit 5` so the URL and cookie come from the same configuration. Supplying `--rss-url` skips the saved cookie. Authenticated requests require the final HTTPS URL and never forward the cookie to a different host.

Use sources you have permission to access. YouTube may limit traffic or block caption requests from a VPS. A cookie file configured for channel listing only affects yt-dlp.

## How to use it

### Ingest a new source

1. Drop the raw content (transcript, article, note) into `raw/inbox/`.
2. Ask Claude Code to **"classify and route inbox"**. Review the proposed destinations. Once you approve, the agent moves each file into the right folder under `raw/` and writes its `metadata.yaml`.
3. Ask it to **"ingest the routed files"**. It reads each source end-to-end and updates the wiki.

Review the new entity, concept, topic and debate pages. Follow the citations to check who made each claim, where and when.

### Ask questions

Ask the agent anything about the wiki's content. It reads `index.md` to find relevant pages, drills in, and synthesizes an answer with citations. Per Rule 6 in `CLAUDE.md`, useful answers can be filed back into the wiki as new pages — nothing evaporates into chat history.

## Folder structure

```
knowledge-base/
├── CLAUDE.md           # Operating manual for the agent
├── README.md
├── examples/library/   # Fictional pages and preview template
├── scripts/            # Inbox importers and offline demo
├── index.md            # Auto-maintained catalog of all wiki pages (created on first ingest)
├── log.md              # Append-only activity log (created on first ingest)
├── raw/                # Immutable source documents
│   ├── inbox/          # Drop zone for unclassified sources
│   ├── podcasts/
│   ├── articles/
│   ├── blogs/
│   ├── notes/
│   └── threads/
└── wiki/               # Agent-generated Obsidian pages
    ├── sources/
    ├── entities/
    ├── concepts/
    ├── topics/
    ├── debates/
    └── episodes/
```

## The nine rules

The wiki is governed by nine non-negotiable rules in `CLAUDE.md`. The most important:

- **Editor, not writer.** Every claim must trace to something a real person said in a real source. No extrapolation.
- **Attribute everything.** Every claim includes who said it, which source, and a timestamp or section anchor.
- **Topics are canonical, sources are accretive.** The wiki is organized by topics — every new source contributes claims into existing pages instead of creating duplicates.
- **Flag, don't resolve.** When two credible people disagree, create a debate page with both positions cited. Never editorialize.

Read `CLAUDE.md` in full before your first ingest.

## License

MIT
