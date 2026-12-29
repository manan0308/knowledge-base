"""Run against a temporary static server with Python Playwright and Chrome."""

from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
import json
import os

from playwright.sync_api import sync_playwright


class Handler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def check(browser, target, width, height, tmp):
    mobile = width <= 768
    context = browser.new_context(viewport={"width":width,"height":height}, accept_downloads=True,
                                  is_mobile=mobile, has_touch=mobile)
    page = context.new_page()
    errors = []
    external = []
    page.on("pageerror", lambda exc: errors.append(exc.message))
    page.on("request", lambda req: external.append(req.url) if req.url.startswith("http") and not req.url.startswith(target) else None)
    page.set_default_timeout(4500)

    def snap(name):
        if os.environ.get("KB_SHOTS"):
            page.screenshot(path=str(Path(os.environ["KB_SHOTS"]) / f"{name}-{width}.png"), full_page=True)
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), name

    def import_file(name, text):
        page.locator("#files").set_input_files({"name":name,"mimeType":"text/plain","buffer":text.encode()})

    page.goto(target)
    page.locator("#count").get_by_text("All sources · 0").wait_for(state="attached")
    snap("empty")
    if mobile:
        for control in ["privacy","backup","new","import","filter","title","byline","link","save"]:
            box = page.locator("#"+control).bounding_box()
            assert min(box["width"],box["height"]) >= 44, (control,box)
    page.fill("#title","Library workflow")
    page.locator("#title").press("Enter")
    assert page.locator("#byline").evaluate("el => document.activeElement === el")
    page.fill("#byline","Knowledge Base README")
    page.locator("#byline").press("Enter")
    assert page.locator("#body").evaluate("el => document.activeElement === el")
    page.fill("#body","A source needs a citation.\nUse the inbox for transcripts.\n[[Operating manual]]")
    page.locator("#body").press("Control+Enter")
    page.get_by_role("heading",name="Library workflow").wait_for()
    assert page.locator("button.orphan").count() == 1
    raw = "Notes must cite the original source.\nThe inbox stores the original transcript.\n<img src='invalid' onerror='alert(1)'>"
    import_file("Operating manual.md",raw)
    page.get_by_role("heading",name="Operating manual").wait_for()
    assert page.locator("#passages img").count() == 0
    assert page.locator("#edit").inner_text() == "Make a copy"
    assert page.locator("#inbound button").inner_text()=="Library workflow"
    snap("reading")
    page.reload()
    page.locator("#inbound button").click()
    assert page.locator("button.orphan").count()==0
    page.click("#edit")
    page.fill("#title","Updated workflow")
    page.click("#save")
    page.get_by_role("heading",name="Updated workflow").wait_for()
    page.locator("#passages button.cite").click()
    assert page.locator("#inbound button").inner_text()=="Updated workflow"
    if width <= 700:
        page.tap("#fold")
        assert not page.locator("#list").is_visible()
    page.keyboard.press("Control+k")
    page.keyboard.insert_text("TRANSCRIPTS")
    assert page.locator("#list").is_visible()
    assert page.locator("#list .item").count()==1
    page.locator("#filter").press("ArrowDown")
    assert page.locator("#list button").evaluate("el => document.activeElement === el")
    page.keyboard.press("Escape")
    page.locator("#filter").press("Enter")
    assert "inbox" in page.locator(".highlight").inner_text()
    page.fill("#filter","")
    page.click("#ask")
    page.fill("#prompt","Where does the inbox store transcripts?")
    page.click("#submit")
    assert page.locator(".match").count()==2
    snap("ask")
    page.locator(".match .cite").first.click()
    assert "inbox" in page.locator(".highlight").inner_text()
    page.click("#ask")
    page.get_by_text("Save excerpts as note").click()
    assert "#L2]]" in page.locator("#body").input_value()
    page.click("#save")
    page.locator("#passages button.cite").first.click()
    assert "inbox" in page.locator(".highlight").inner_text()
    page.click("#ask")
    page.fill("#prompt","absentphrase")
    page.click("#submit")
    assert "No matching passage" in page.inner_text("#answers")
    page.click("#browse")
    with page.expect_download() as result:
        page.click("#backup")
    exported = Path(tmp)/"backup.json"
    result.value.save_as(str(exported))
    assert len(json.loads(exported.read_text())["notes"])==3
    with page.expect_download() as note:
        page.click("#markdown")
    assert "inbox" in Path(note.value.path()).read_text()
    page.click("#delete")
    page.click("#close")
    assert page.locator("#list .item").count()==3
    page.click("#delete")
    page.click("#ok")
    page.locator("#count").get_by_text("All sources · 2").wait_for()
    page.locator("#files").set_input_files(str(exported))
    page.locator("#count").get_by_text("All sources · 3").wait_for()
    import_file("wrong.json","{}")
    assert "backups" in page.inner_text("#error")
    assert page.locator("#list .item").count()==3
    page.click("#new")
    page.fill("#title","Discarded")
    page.click("#ask")
    page.click("#close")
    assert page.locator("#title").input_value()=="Discarded"
    page.click("#cancel")
    page.click("#ok")
    assert page.locator("#reader").is_visible()
    # Renaming a cited note must preserve the old title as a link alias.
    page.click("#new")
    page.fill("#title","An ordinary link")
    page.fill("#body","[[Library workflow]]")
    page.click("#save")
    page.locator("#passages .cite").click()
    assert page.locator("#readTitle").inner_text()=="Updated workflow"
    # Long documents are paginated and still jump to their source lines.
    import_file("Long transcript.srt","First line\n"*310 + "Only final line")
    page.locator("#reader h1").filter(has_text="Long transcript").wait_for()
    assert page.locator(".line").count()==150
    page.fill("#filter","final line")
    page.locator("#list .item").click()
    assert page.locator(".line.highlight .number").inner_text()=="311"
    page.fill("#filter","")
    # A restored backup in a fresh browser must round-trip every saved source.
    other = browser.new_page()
    other.goto(target)
    other.get_by_text("All sources · 0").wait_for(state="attached")
    other.locator("#files").set_input_files(str(exported))
    other.get_by_text("All sources · 3").wait_for()
    other.close()
    if width==1366:
        # Open an older snapshot before the active tab makes a change.
        stale = context.new_page()
        stale.goto(target)
        stale.get_by_text("All sources · 5").wait_for(timeout=4500)
        repo = Path(__file__).resolve().parents[1]
        page.locator("#files").set_input_files([str(repo/"README.md"),str(repo/"CLAUDE.md")])
        page.get_by_text("All sources · 7").wait_for()
        page.click("#ask")
        page.fill("#prompt","How should sources be attributed?")
        page.click("#submit")
        assert page.locator(".match .cite").count()>0
        stale.click("#new")
        stale.fill("#title","Conflicting edit")
        stale.fill("#body","This tab has an earlier snapshot.")
        stale.click("#save")
        stale.locator("#error").wait_for()
        assert "another tab" in stale.inner_text("#error")
        page.reload()
        page.get_by_text("All sources · 7").wait_for()
        stale.close()
    assert not errors, errors
    assert not external, external
    context.close()
    print(f"Passed {width} × {height}",flush=True)


if __name__ == "__main__":
    path = Path(os.environ.get("KB_WEB", Path(__file__).resolve().parents[1] / "web"))
    server = ThreadingHTTPServer(("127.0.0.1",0),partial(Handler,directory=str(path)))
    Thread(target=server.serve_forever, daemon=True).start()
    with TemporaryDirectory() as tmp, sync_playwright() as engine:
        browser = engine.chromium.launch(channel=os.environ.get("KB_BROWSER","chrome"))
        for w,h in [(1366,860),(390,844),(320,700),(768,900)]:
            check(browser,f"http://127.0.0.1:{server.server_port}/",w,h,tmp)
        browser.close()
    server.shutdown()
