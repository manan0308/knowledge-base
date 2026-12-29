"""All network boundaries are mocked. These tests require requirements.txt."""

import io
import os
import sys
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import demo
import fetch_substack as rss
import fetch_youtube_captions as youtube
from paste_ingest import save_note


class InboxTest(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def test_duplicate_note_is_immutable(self):
        path = save_note("A title", "first", self.root)
        with self.assertRaises(FileExistsError):
            save_note("A title!", "second", self.root)
        self.assertEqual((path / "content.md").read_text(), "first")

    def test_no_empty_note(self):
        with self.assertRaises(ValueError):
            save_note("A title", " ", self.root)
        self.assertEqual(list(self.root.iterdir()), [])

    def test_curated_demo_and_missing_citation(self):
        pages = demo.build_vault(self.root)
        html = demo.preview(self.root, pages)
        self.assertEqual(html.count("<article "), 5)
        self.assertEqual(html.count("<q>"), 3)
        pages[0].write_text(pages[0].read_text().replace("measuring-visits", "missing"))
        with self.assertRaisesRegex(ValueError, "Broken link"):
            demo.preview(self.root, pages)

    @patch.object(youtube.YouTubeTranscriptApi, "fetch", autospec=True)
    @patch.object(youtube.subprocess, "check_output")
    def test_youtube_current_api(self, listing, captions):
        listing.return_value = '{"id":"sample12345", "title":"Sunday hours"}\n'
        captions.return_value = [SimpleNamespace(start=3783.5, text="Library note")]
        with patch.object(youtube, "INBOX", self.root), patch.object(youtube, "load_dotenv"), \
                patch.object(sys, "argv", ["fetch", "--channel", "@Test"]), redirect_stdout(io.StringIO()):
            youtube.main()
        self.assertEqual(captions.call_args.args[-1], "sample12345")
        self.assertIn("https://www.youtube.com/@Test/videos", listing.call_args.args[0])
        path = self.root / "test/unknown-sunday-hours"
        self.assertEqual((path / "transcript.md").read_text(), "[01:03:03] Library note")
        self.assertIn('channel: "@Test"', (path / "metadata.yaml").read_text())

    @patch.object(rss.requests, "get")
    def test_rss_entry_cannot_receive_foreign_cookie(self, get):
        url = "https://library.example/feed"
        xml = b"""<rss version="2.0"><channel><title>Library</title>
            <item><title>Doors</title><link>https://other.example/item</link>
            <pubDate>Sun, 03 May 2026 15:00:00 GMT</pubDate></item></channel></rss>"""
        get.side_effect = [Mock(is_redirect=False, content=xml, url=url, headers={}),
                           Mock(is_redirect=False, text="<p>One note</p>")]
        settings = {"SUBSTACK_RSS_URL": url, "SUBSTACK_AUTH_TOKEN": "sample"}
        with patch.dict(os.environ, settings), patch.object(rss, "INBOX", self.root), \
                patch.object(sys, "argv", ["fetch"]), redirect_stdout(io.StringIO()):
            rss.main()
        first, second = get.call_args_list
        self.assertEqual(first.kwargs["cookies"], {"substack.sid": "sample"})
        self.assertFalse(first.kwargs["allow_redirects"])
        self.assertEqual(second.kwargs["cookies"], {})
        path = self.root / "library/2026-05-03-doors/content.md"
        self.assertEqual(path.read_text().strip(), "One note")

    @patch.object(rss.requests, "get")
    def test_rss_override_ignores_saved_cookie(self, get):
        url = "https://other.example/feed"
        get.return_value = Mock(is_redirect=False, url=url, headers={}, content=b"<rss><channel/></rss>")
        with patch.dict(os.environ, {"SUBSTACK_RSS_URL": "https://library.example/feed",
                                    "SUBSTACK_AUTH_TOKEN": "sample"}), \
                patch.object(rss, "INBOX", self.root), patch.object(sys, "argv", ["fetch", "--rss-url", url]), \
                redirect_stdout(io.StringIO()):
            rss.main()
        self.assertEqual(get.call_args.kwargs["cookies"], {})


if __name__ == "__main__":
    unittest.main()
