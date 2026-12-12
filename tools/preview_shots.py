"""PENTO BIRDS — 全画面の実画面プレビュー（Playwright・iPhone / iPad）。

    LD_LIBRARY_PATH=/workspace/.runtime/libs python3 tools/preview_shots.py

Serves the repository root and writes one screenshot per screen to
/workspace/downloads/pento-birds-preview/. Nothing here changes the app; it
only walks every page (home, play, choose, game, win, pure, book, detail,
collection, park, both quizzes, the national bird guide and its detail pages,
achievements, settings, photo credits, privacy) so the layout can be looked at
before a build goes to TestFlight.
"""
import http.server
import socketserver
import threading
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
OUT = Path("/workspace/downloads/pento-birds-preview")
PORT = 8774
BASE = f"http://127.0.0.1:{PORT}/index.html"

SEED = {
    "lang": "ja", "size": "normal", "hints": True, "sound": False, "bgm": False,
    "vibration": True, "reduceMotion": False,
    "clears": {f"{i}-2": True for i in (
        "pheasant_green", "eagle_bald", "peacock_indian", "kiwi_northisland",
        "penguin_emperor", "swan_mute", "owl_eagle", "quetzal_resplendent")},
    "boards": {}, "favorites": {"pheasant_green": True},
    "natQuiz": {"jp": {"c": 3, "p": 4}, "world": {"c": 2, "p": 3}},
    "last": {"id": "pheasant_green", "l": 0},
}


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for old in OUT.glob("*.png"):
        old.unlink()
    handler = lambda *a, **k: Quiet(*a, directory=str(ROOT), **k)
    socketserver.TCPServer.allow_reuse_address = True
    httpd = socketserver.TCPServer(("127.0.0.1", PORT), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()

    with sync_playwright() as pw:
        browser = pw.chromium.launch()

        def session(width, height, dsf, prefix):
            ctx = browser.new_context(viewport={"width": width, "height": height},
                                      device_scale_factor=dsf, is_mobile=True,
                                      has_touch=True, locale="ja-JP")
            page = ctx.new_page()
            page.goto(BASE)
            page.evaluate("seed => { localStorage.setItem('pento-birds-prototype-v1', JSON.stringify(seed)); }", SEED)
            page.reload()
            page.wait_for_timeout(700)

            def shot(name):
                page.screenshot(path=str(OUT / f"{prefix}-{name}.png"))
                print("shot", prefix, name)

            def go(js, wait=350):
                page.evaluate(js)
                page.wait_for_timeout(wait)

            shot("00-intro")
            if page.locator(".intro-skip").count():
                page.click(".intro-skip")
                page.wait_for_timeout(250)
            shot("01-home")
            go("go('play')")
            shot("02-play")
            go("choose('pheasant_green')")
            shot("03-choose")
            go("start('pheasant_green',2)")
            page.evaluate("place(0, game.s.parts[0].at[0], game.s.parts[0].at[1])")
            page.evaluate("place(1, game.s.parts[1].at[0], game.s.parts[1].at[1])")
            page.wait_for_timeout(300)
            shot("04-game")
            page.evaluate("""() => {
                game.p.forEach((q, i) => { q.cells = game.s.parts[i].cells; q.at = null; });
                game.s.parts.forEach((p, i) => place(i, p.at[0], p.at[1]));
            }""")
            page.wait_for_timeout(500)
            shot("05-win")
            go("go('pure')")
            shot("06-pure")
            go("go('book')")
            shot("07-book")
            go("detail('pheasant_green')")
            shot("08-detail")
            go("go('collection')")
            shot("09-collection")
            go("go('town')", 3000)
            shot("10-park")
            go("go('quiz')")
            shot("11-quiz")
            go("go('natquiz')")
            shot("12-natquiz")
            go("natStart('jp'); nat.i = nat.order.indexOf(0); nat.answer = null; render()")
            shot("13-natplay-question")
            go("natPick(0)")
            shot("14-natplay-answer")
            go("go('natguide')")
            shot("15-natguide")
            go("natSetFilter('official')")
            shot("16-natguide-official")
            go("natSetFilter('all'); natDetail('japan')")
            shot("17-natbird-japan")
            go("natDetail('usa')")
            shot("18-natbird-usa")
            go("natDetail('uk')")
            shot("19-natbird-uk")
            go("go('achievements')")
            shot("20-achievements")
            go("go('settings')")
            shot("21-settings")
            go("go('photos')")
            shot("22-photos")
            page.goto(BASE.replace("index.html", "privacy.html"))
            page.wait_for_timeout(400)
            shot("23-privacy")

            # long guide at the top of the page, plus the English UI
            page.goto(BASE)
            page.wait_for_timeout(500)
            go("go('natguide')")
            page.evaluate("window.scrollTo(0, 0)")
            page.wait_for_timeout(200)
            shot("24-natguide-top")
            go("option('lang','en'); go('natquiz')")
            shot("25-natquiz-en")
            go("go('natguide')")
            shot("26-natguide-en")
            go("natDetail('japan')")
            shot("27-natbird-japan-en")
            ctx.close()

        session(390, 844, 2, "iphone")
        session(1024, 1366, 2, "ipad")
        browser.close()
    print("wrote", len(list(OUT.glob('*.png'))), "screenshots to", OUT)


if __name__ == "__main__":
    main()
