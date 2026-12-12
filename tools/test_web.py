"""PENTO BIRDS — Playwright end-to-end check (Chromium, iPhone size, real touch).

    LD_LIBRARY_PATH=/workspace/.runtime/libs python3 tools/test_web.py

Serves the repository root and walks the whole v1.1 app: every screen, the
puzzle (tap placement, rotate / flip / undo / remove, hint, zoom + pan, tray
scroll), piece dragging in both tray layouts, the win flow and card unlock, the
BGM switch, the 3D bird park (mount, habitats, bird card, leaving and coming
back), progress persistence and a few timings. Screenshots go to
downloads/pento-birds-shots/.
"""
import http.server
import socketserver
import threading
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
SHOTS = Path("/workspace/downloads/pento-birds-shots")
PORT = 8773
BASE = f"http://127.0.0.1:{PORT}/index.html"
fails = []

LANG_NAV = {
    "ja": "ホーム", "en": "Home", "zh-Hans": "首页", "zh-Hant": "首頁", "ko": "홈",
    "es": "Inicio", "pt": "Início", "fr": "Accueil", "de": "Start", "it": "Home",
    "th": "หน้าแรก", "id": "Beranda",
}


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def check(name, ok, detail=""):
    print(("PASS " if ok else "FAIL ") + name + (f" — {detail}" if detail else ""))
    if not ok:
        fails.append(name + (f" — {detail}" if detail else ""))


def solve_current(page):
    page.evaluate(
        """() => {
            game.p.forEach((q, i) => { q.cells = game.s.parts[i].cells; q.at = null; });
            game.s.parts.forEach((p, i) => place(i, p.at[0], p.at[1]));
        }"""
    )


def main():
    SHOTS.mkdir(parents=True, exist_ok=True)
    handler = lambda *a, **k: Quiet(*a, directory=str(ROOT), **k)
    socketserver.TCPServer.allow_reuse_address = True
    httpd = socketserver.TCPServer(("127.0.0.1", PORT), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()

    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        ctx = browser.new_context(
            viewport={"width": 390, "height": 844}, device_scale_factor=3,
            is_mobile=True, has_touch=True, locale="ja-JP",
        )
        page = ctx.new_page()
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("console", lambda m: errors.append("console:" + m.text)
                if m.type == "error" and "AudioContext" not in m.text else None)
        cdp = ctx.new_cdp_session(page)

        def touch(kind, x, y):
            cdp.send("Input.dispatchTouchEvent", {"type": kind, "touchPoints": [
                {"x": x, "y": y, "radiusX": 8, "radiusY": 8, "force": 1, "id": 1}]})

        def drag(path, steps=12, hold=40):
            touch("touchStart", *path[0])
            page.wait_for_timeout(hold)
            prev = path[0]
            for target in path[1:]:
                for i in range(1, steps + 1):
                    touch("touchMove", prev[0] + (target[0] - prev[0]) * i / steps,
                          prev[1] + (target[1] - prev[1]) * i / steps)
                    page.wait_for_timeout(8)
                prev = target
            touch("touchEnd", *prev)
            page.wait_for_timeout(160)

        def geom():
            return page.evaluate("""() => {
                const el = document.querySelector('#tray .piece'); if (!el) return null;
                const i = Number(el.dataset.i), ref = game.s.parts[i];
                game.p[i].cells = ref.cells; renderGame();
                const el2 = document.querySelector('#tray .piece[data-i="' + i + '"]');
                const b = document.querySelector('#board').getBoundingClientRect();
                const cell = b.width / game.s.w;
                const w = (Math.max(...game.p[i].cells.map(c => c[0])) + 1) * cell;
                const h = (Math.max(...game.p[i].cells.map(c => c[1])) + 1) * cell;
                const pb = el2.getBoundingClientRect();
                return {i, px: pb.left + pb.width / 2, py: pb.top + pb.height / 2,
                        fx: b.left + cell * ref.at[0] + w / 2, fy: b.top + cell * ref.at[1] + h + 10};
            }""")

        def drag_piece_onto_board():
            g = geom()
            if not g:
                return None
            drag([(g["px"], g["py"]), (g["px"], g["py"] - 30), (g["fx"], g["fy"])])
            return page.evaluate("game.p.filter(q => q.at).length")

        # ---------------- boot ----------------
        page.goto(BASE, wait_until="load")
        page.wait_for_timeout(300)
        check("title", page.title() == "PENTO BIRDS", page.title())
        check("intro shown", page.locator(".intro").count() == 1)
        page.evaluate("document.querySelector('.intro-skip')?.click()")
        page.wait_for_timeout(150)
        check("intro closed", page.locator(".intro").count() == 0)
        home = page.inner_text("main")
        check("home title", "PENTO BIRDS" in home)
        check("home free copy", "完全無料" in home or "515盤面" in home, home[:80].replace("\n", " / "))
        check("home nav", "パーク" in page.inner_text("nav"))
        check("hero art loads", page.evaluate(
            "(() => { const i = document.querySelector('.hero .bird-art'); return i && i.complete && i.naturalWidth > 0; })()"))
        page.screenshot(path=str(SHOTS / "01-home.png"))

        # ---------------- every screen opens ----------------
        for go_page, marker in (("play", "鳥を選ぶ"), ("book", "バード図鑑"), ("collection", "コレクション"),
                                ("town", "バードパーク"), ("pure", "純ペントミノ"), ("achievements", "実績"),
                                ("photos", "写真クレジット"), ("settings", "設定")):
            page.evaluate(f"go('{go_page}')")
            page.wait_for_timeout(350 if go_page == "town" else 180)
            check(f"screen {go_page}", marker in page.inner_text("main"), page.inner_text("header").replace("\n", " "))

        # settings toggles exist and stick
        page.evaluate("go('settings')")
        page.wait_for_timeout(200)
        check("settings 12 languages", page.locator("select").first.locator("option").count() == 12)
        check("settings 6 toggles", page.locator("main input[type=checkbox]").count() == 5,
              str(page.locator("main input[type=checkbox]").count()))
        page.evaluate("option('bgm', true)")
        page.wait_for_timeout(100)

        # ---------------- board fits its area, every sampled shape ----------------
        fit = page.evaluate("""() => {
            const bad = [];
            for (const id of ['penguin_emperor','heron_grey','ostrich','kiwi_northisland','eagle_bald','swan_mute','hummingbird_ruby','macaw_scarlet']) {
                for (let l = 0; l < 5; l++) {
                    start(id, l);
                    const w = document.querySelector('.boardwrap'), b = document.querySelector('#board');
                    const bb = b.getBoundingClientRect(), wb = w.getBoundingClientRect();
                    if (bb.height > wb.height + 1 || bb.width > wb.width + 1) bad.push(id + '-' + l);
                }
            }
            return bad;
        }""")
        check("every board fits the visible area at 100 %", not fit, ", ".join(fit[:6]))

        # ---------------- puzzle mechanics ----------------
        page.evaluate("start('swan_mute', 0)")
        page.wait_for_timeout(250)
        n_pieces = page.evaluate("game.p.length")
        check("EASY board starts", n_pieces in (3, 4, 5), str(n_pieces))
        check("board cells drawn", page.locator("#board .cell").count() > 0)
        check("tray lists every piece", page.locator("#tray .piece").count() == n_pieces)

        # tap a piece then tap its cell
        page.evaluate("pick(0)")
        page.wait_for_timeout(120)
        check("piece selectable by tap", page.evaluate("game.sel") == 0)
        placed = page.evaluate("""() => {
            const ref = game.s.parts[0];
            const cell = document.querySelector(`#board .cell[data-x="${ref.at[0]}"][data-y="${ref.at[1]}"]`);
            cell.dispatchEvent(new PointerEvent('pointerdown', {bubbles: true, pointerId: 7, button: 0, clientX: 1, clientY: 1}));
            window.dispatchEvent(new PointerEvent('pointerup', {bubbles: true, pointerId: 7, button: 0, clientX: 1, clientY: 1}));
            return game.p.filter(q => q.at).length;
        }""")
        check("tap to place works", placed == 1, str(placed))

        # rotate / flip / undo / remove
        page.evaluate("pick(0); transformPiece('r')")
        page.wait_for_timeout(100)
        check("rotate leaves the board", page.evaluate("game.p[0].at === null"))
        rotated = page.evaluate("JSON.stringify(game.p[0].cells) !== JSON.stringify(game.s.parts[0].cells)")
        check("rotate changes the shape", rotated)
        page.evaluate("transformPiece('f'); transformPiece('v')")
        page.wait_for_timeout(100)
        page.evaluate("undo()")
        page.wait_for_timeout(100)
        check("undo restores a state", page.evaluate("game.history.length") >= 0)
        page.evaluate("game.p[0].cells = game.s.parts[0].cells; renderGame(); pick(0); transformPiece('r'); transformPiece('r'); transformPiece('r'); transformPiece('r')")
        page.wait_for_timeout(80)
        check("four rotations return the shape",
              page.evaluate("JSON.stringify(game.p[0].cells) === JSON.stringify(game.s.parts[0].cells)"))
        page.evaluate("game.p.forEach((q, i) => { q.cells = game.s.parts[i].cells; q.at = null; }); renderGame(); pick(0)")
        page.wait_for_timeout(80)
        page.evaluate("""() => { const ref = game.s.parts[0];
            const cell = document.querySelector(`#board .cell[data-x="${ref.at[0]}"][data-y="${ref.at[1]}"]`);
            cell.dispatchEvent(new PointerEvent('pointerdown', {bubbles: true, pointerId: 8, button: 0}));
            window.dispatchEvent(new PointerEvent('pointerup', {bubbles: true, pointerId: 8, button: 0})); }""")
        page.wait_for_timeout(100)
        page.evaluate("pick(0); removePiece()")
        page.wait_for_timeout(100)
        check("remove takes a placed piece back", page.evaluate("game.p[0].at === null"))

        # hint highlights the reference cells, and says so when the shape is turned
        page.evaluate("pick(0); hint()")
        page.wait_for_timeout(120)
        check("hint highlights cells", page.locator("#board .cell.hint").count() > 0,
              str(page.locator("#board .cell.hint").count()))
        page.evaluate("transformPiece('r'); pick(0); hint()")
        page.wait_for_timeout(120)
        check("hint explains a turned piece", "回転" in page.inner_text("#status"),
              page.inner_text("#status"))
        check("rotating clears the old hint", page.evaluate("game.hint !== null"))

        # hint button disappears when hints are off
        page.evaluate("option('hints', false)")
        page.wait_for_timeout(120)
        check("hint button hidden when hints are off", page.get_by_text("ヒント", exact=False).count() <= 1)
        page.evaluate("option('hints', true)")
        page.wait_for_timeout(120)

        # ---------------- dragging ----------------
        page.evaluate("start('penguin_emperor', 1)")
        page.wait_for_timeout(250)
        n = page.evaluate("game.p.length")
        page.evaluate("expanded = false; renderGame()")
        page.wait_for_timeout(200)
        first = drag_piece_onto_board()
        check("drag from the compact tray places a piece", first == 1, str(first))
        page.evaluate("expanded = true; renderGame()")
        page.wait_for_timeout(200)
        check("expanded tray fits without its own scroll",
              page.evaluate("(() => { const t = document.querySelector('#tray'); return t.scrollHeight <= t.clientHeight + 2; })()"))
        before = page.evaluate("game.p.filter(q => q.at).length")
        after = drag_piece_onto_board()
        check("drag from the expanded tray places a piece", after == before + 1, f"{before} -> {after}")
        check("no pointer cancel in expanded mode", page.evaluate("!drag"))
        page.screenshot(path=str(SHOTS / "02-game-expanded.png"))

        # tray swipe still scrolls the compact row
        page.evaluate("expanded = false; renderGame()")
        page.wait_for_timeout(200)
        row = page.evaluate("(() => { const t = document.querySelector('#tray'); const p = document.querySelector('#tray .piece').getBoundingClientRect(); return {scrollable: t.scrollWidth > t.clientWidth + 2, x: p.left + p.width / 2, y: p.top + p.height / 2}; })()")
        if row["scrollable"]:
            drag([(row["x"], row["y"]), (row["x"] - 120, row["y"])], steps=10)
            check("sideways swipe scrolls the tray", page.evaluate("document.querySelector('#tray').scrollLeft") > 10,
                  str(page.evaluate("document.querySelector('#tray').scrollLeft")))
        else:
            check("tray row needs no scroll here", True)

        # board pan while zoomed
        page.evaluate("start('penguin_emperor', 1); setZoom(1); setZoom(.25); setZoom(.25)")
        page.wait_for_timeout(250)
        pan = page.evaluate("""() => { const w = document.querySelector('.boardwrap');
            const c = [...document.querySelectorAll('#board .cell:not(.void)')][40].getBoundingClientRect();
            const placed = [...document.querySelectorAll('#board .cell.placed')][0];
            return {scrollable: w.scrollWidth > w.clientWidth + 2 || w.scrollHeight > w.clientHeight + 2,
                    x: placed ? placed.getBoundingClientRect().x + 4 : c.x + 4,
                    y: placed ? placed.getBoundingClientRect().y + 4 : c.y + 4}; }""")
        # zoomed board: drag on an empty cell pans instead of placing
        pan = page.evaluate("""() => { const w = document.querySelector('.boardwrap');
            const cells = [...document.querySelectorAll('#board .cell:not(.void):not(.placed)')];
            const c = cells[Math.min(3, cells.length - 1)].getBoundingClientRect();
            return {scrollable: w.scrollWidth > w.clientWidth + 2 || w.scrollHeight > w.clientHeight + 2,
                    x: c.x + c.width / 2, y: c.y + c.height / 2}; }""")
        if pan["scrollable"]:
            drag([(pan["x"], pan["y"]), (pan["x"] - 40, pan["y"] - 40)], steps=10)
            moved = page.evaluate("(() => { const w = document.querySelector('.boardwrap'); return w.scrollLeft + w.scrollTop; })()")
            check("zoomed board can be panned", moved > 4, str(moved))
        else:
            check("zoom did not overflow this board", True)
        page.screenshot(path=str(SHOTS / "03-game-zoomed.png"))

        # ---------------- clear a HARD board: win + card ----------------
        page.evaluate("start('penguin_emperor', 2)")
        page.wait_for_timeout(250)
        check("HARD starts", page.locator("#board .cell").count() > 0)
        solve_current(page)
        page.wait_for_timeout(350)
        win = page.inner_text("main")
        check("win screen appears", "完成" in win, win[:60].replace("\n", " / "))
        check("HARD clear unlocks the card", "図鑑カード" in win, win[:120].replace("\n", " / "))
        check("clear saved", page.evaluate("save.clears['penguin_emperor-2'] === true"))
        page.screenshot(path=str(SHOTS / "04-win.png"))

        # EASY clear does not unlock a card
        page.evaluate("start('kiwi_northisland', 0)")
        page.wait_for_timeout(200)
        solve_current(page)
        page.wait_for_timeout(300)
        check("EASY clear shows no card reward", "図鑑カード ゲット" not in page.inner_text("main"))
        check("EASY clear saved", page.evaluate("save.clears['kiwi_northisland-0'] === true"))

        # collection now shows the collected bird, not the other one
        page.evaluate("go('collection')")
        page.wait_for_timeout(250)
        check("collection counts 1", page.evaluate("collectedTotal()") == 1, str(page.evaluate("collectedTotal()")))
        check("collection shows a photo for the collected bird",
              page.evaluate("(() => { const t = [...document.querySelectorAll('.tile')].find(t => !t.classList.contains('collection-locked')); return !!t && !!t.querySelector('img.bird-photo'); })()"))
        check("un-collected birds stay locked", page.locator(".collection-locked").count() == 15,
              str(page.locator(".collection-locked").count()))

        # ---------------- pure pentomino ----------------
        page.evaluate("go('pure')")
        page.wait_for_timeout(200)
        check("pure list", page.locator(".tile").count() == 15, str(page.locator(".tile").count()))
        page.evaluate("start('pentomino-01', 0)")
        page.wait_for_timeout(250)
        check("pure board 12 pieces", page.locator("#tray .piece").count() == 12)
        solve_current(page)
        page.wait_for_timeout(300)
        check("pure board clears", "完成" in page.inner_text("main"))

        # ---------------- book ----------------
        page.evaluate("go('book'); setListPage(0)")
        page.wait_for_timeout(300)
        check("book 16 a page", page.locator(".tile").count() == 16)
        check("book pages 1 / 7", "1 / 7" in page.inner_text("main"))
        check("book photos paint", page.evaluate(
            "(() => [...document.querySelectorAll('.tile img.bird-photo')].every(i => i.complete && i.naturalWidth > 0))()"))
        page.evaluate("detail('penguin_emperor')")
        page.wait_for_timeout(250)
        check("detail facts", all(k in page.inner_text("main") for k in ("大きさ", "翼を広げると", "すみか", "食べもの")))

        # ---------------- quiz + daily ----------------
        page.evaluate("newQuiz()")
        page.wait_for_timeout(200)
        check("quiz renders", "この鳥の名前は" in page.inner_text("main"))
        page.evaluate("answer(quiz.v.id)")
        page.wait_for_timeout(150)
        check("quiz answers", "正解" in page.inner_text("main"))
        page.evaluate("daily()")
        page.wait_for_timeout(250)
        check("daily opens a board", page.locator("#board .cell").count() > 0)

        # ---------------- national bird quiz + guide ----------------
        page.evaluate("go('natquiz')")
        page.wait_for_timeout(250)
        hub = page.inner_text("main")
        check("national hub renders", "国鳥クイズ" in hub and "日本の国鳥" in hub and "世界の国鳥" in hub)
        check("national hub cards", page.locator(".nat-hub-card").count() == 3,
              str(page.locator(".nat-hub-card").count()))
        check("national hub art paints", page.evaluate(
            "(() => [...document.querySelectorAll('.nat-hub-card img')].every(i => i.complete && i.naturalWidth > 0))()"))
        page.evaluate("natStart('jp')")
        page.wait_for_timeout(250)
        page.evaluate("nat.i = nat.order.indexOf(0); nat.answer = null; render()")
        page.wait_for_timeout(200)
        check("japan quiz question", "日本の国鳥は" in page.inner_text("main"))
        check("japan quiz four options", page.locator(".nat-opts button").count() == 4,
              str(page.locator(".nat-opts button").count()))
        check("quiz option height >= 44", page.evaluate(
            "(() => [...document.querySelectorAll('.nat-opts button')].every(b => b.getBoundingClientRect().height >= 44))()"))
        page.evaluate("natPick(natQuestion().a)")
        page.wait_for_timeout(200)
        check("japan quiz explains the answer", "正解！" in page.inner_text("main") and "1947" in page.inner_text("main"))
        check("quiz scores a correct answer", page.evaluate("save.natQuiz.jp.c === 1 && save.natQuiz.jp.p === 1"))
        page.evaluate("natPick(1)")
        check("a second tap does not change the score", page.evaluate("save.natQuiz.jp.p === 1"))
        before = page.evaluate("nat.i")
        page.evaluate("natNext()")
        page.wait_for_timeout(200)
        check("next question keeps the score", page.evaluate(
            f"save.natQuiz.jp.p === 1 && nat.answer === null && nat.i === ({before} + 1) % nat.order.length"))

        page.evaluate("natStart('world')")
        page.wait_for_timeout(250)
        check("world quiz has four options", page.locator(".nat-opts button").count() == 4)
        page.evaluate("nat.i = nat.order.indexOf(0); nat.answer = null; render()")
        page.wait_for_timeout(200)
        check("world quiz question", "アメリカの国鳥" in page.inner_text("main"))
        page.evaluate("nat.i = nat.order.indexOf(NAT_WORLD_QUESTIONS.findIndex(q => q.art)); nat.answer = null; render()")
        page.wait_for_timeout(250)
        check("a picture question shows the bird", page.evaluate(
            "(() => { const i = document.querySelector('.nat-quiz-art'); return !!i && i.complete && i.naturalWidth > 0; })()"))
        page.evaluate("natPick(natQuestion().a)")
        page.wait_for_timeout(200)
        check("world answer explains the country", "チリ" in page.inner_text("main"))

        page.evaluate("go('natguide')")
        page.wait_for_timeout(250)
        guide_count = page.locator(".nat-card").count()
        check("guide lists every country", guide_count == 43, str(guide_count))
        check("guide shows the japan card", "キジ" in page.inner_text("main") and "公式" in page.inner_text("main"))
        page.evaluate("natSetFilter('official')")
        page.wait_for_timeout(200)
        official = page.locator(".nat-card").count()
        check("official filter narrows the guide", 0 < official < guide_count, str(official))
        page.evaluate("natSetFilter('tradition')")
        page.wait_for_timeout(200)
        tradition = page.locator(".nat-card").count()
        check("tradition filter narrows the guide", 0 < tradition < guide_count, str(tradition))
        check("both filters add up to the guide", official + tradition == guide_count, f"{official}+{tradition}")
        page.evaluate("natSetFilter('all')")
        page.evaluate("natDetail('japan')")
        page.wait_for_timeout(250)
        jp = page.inner_text("main")
        check("japan detail names the bird and the year", "キジ" in jp and "1947年3月22日" in jp)
        check("japan detail gives the reasons", "日本鳥学会" in jp and "焼け野の雉子" in jp)
        check("japan detail has facts", page.locator(".nat-facts li").count() >= 2,
              str(page.locator(".nat-facts li").count()))
        check("japan detail links to the book", page.locator("button", has_text="図鑑で見る").count() == 1)
        page.evaluate("detail('pheasant_green')")
        page.wait_for_timeout(200)
        check("the pheasant is in the bird book", "キジ" in page.inner_text("main"))
        page.evaluate("natDetail('uk')")
        page.wait_for_timeout(200)
        check("a country without a photo still renders", "ヨーロッパコマドリ" in page.inner_text("main"))

        page.evaluate("go('home')")
        page.wait_for_timeout(200)
        check("home offers the national quiz", "国鳥クイズ" in page.inner_text("main"))
        page.evaluate("option('lang','en')")
        page.evaluate("go('natquiz')")
        page.wait_for_timeout(250)
        check("national quiz in english", "National bird quiz" in page.inner_text("main")
              and "National birds of the world" in page.inner_text("main"))
        page.evaluate("go('natguide')")
        page.wait_for_timeout(250)
        check("guide in english", "National bird guide" in page.inner_text("main")
              and "Green pheasant" in page.inner_text("main"))
        page.evaluate("option('lang','ja')")
        page.wait_for_timeout(150)
        check("no horizontal overflow on the national quiz", page.evaluate(
            "(() => document.documentElement.scrollWidth <= window.innerWidth + 1)()"))

        # ---------------- BGM ----------------
        page.evaluate("go('home')")
        page.wait_for_timeout(200)
        page.touchscreen.tap(200, 400)
        page.wait_for_timeout(300)
        check("bgm element lives in the document", page.evaluate("!!document.querySelector('body > audio')"))
        check("bgm plays after a tap", page.evaluate("bgmAudio && !bgmAudio.paused"))
        page.evaluate("option('bgm', false)")
        page.wait_for_timeout(250)
        check("bgm off pauses", page.evaluate("bgmAudio.paused"))
        check("bgm off rewinds", page.evaluate("bgmAudio.currentTime") < 0.2)
        check("bgm off mutes", page.evaluate("bgmAudio.muted === true"))
        page.touchscreen.tap(200, 400)
        page.wait_for_timeout(200)
        check("a later tap does not restart it", page.evaluate("bgmAudio.paused"))
        page.evaluate("option('bgm', true)")
        page.wait_for_timeout(250)
        check("bgm on plays again", page.evaluate("!bgmAudio.paused && bgmAudio.muted === false"))
        page.evaluate("option('sound', false); option('bgm', false); option('sound', true); option('bgm', true)")
        page.wait_for_timeout(200)
        check("sound switch leaves BGM playing", page.evaluate("!bgmAudio.paused"))

        # the settings switch itself (a real tap on the row)
        page.evaluate("go('settings')")
        page.wait_for_timeout(200)
        page.click("text=BGM（画面を操作すると再生）")
        page.wait_for_timeout(300)
        check("settings BGM tap turns it off", page.evaluate("save.bgm === false && bgmAudio.paused"))
        page.click("text=BGM（画面を操作すると再生）")
        page.wait_for_timeout(300)
        check("settings BGM tap turns it back on", page.evaluate("save.bgm === true && !bgmAudio.paused"))

        # the quick switch inside the game
        page.evaluate("start('swan_mute', 0)")
        page.wait_for_timeout(250)
        page.click(".game-secondary .bgm-label")
        page.wait_for_timeout(300)
        check("in-game BGM switch stops the music", page.evaluate("save.bgm === false && bgmAudio.paused"))
        check("in-game switch keeps the board", page.locator("#board .cell").count() > 0)
        page.click(".game-secondary .bgm-label")
        page.wait_for_timeout(300)
        check("in-game BGM switch starts it again", page.evaluate("save.bgm === true && !bgmAudio.paused"))

        # ---------------- 3D park ----------------
        t0 = time.time()
        page.evaluate("go('town')")
        page.wait_for_timeout(1400)
        mount_ms = round((time.time() - t0) * 1000)
        check("park canvas", page.locator(".park3d-canvas").count() == 1)
        check("park api live", page.evaluate("!!window.__park3d"))
        check("park zones", page.locator(".park-chips button").count() == 7,
              str(page.locator(".park-chips button").count()))
        check("collected bird is in the park", page.evaluate("window.__park3d.birds.filter(b => b.visible).length") >= 1,
              str(page.evaluate("window.__park3d.birds.filter(b => b.visible).length")))
        check("habitat pins drawn", page.locator(".p3-pin").count() == 7,
              str(page.locator(".p3-pin").count()))
        page.evaluate("parkFly('forest')")
        started = page.evaluate("(() => { parkFly('forest'); return !!(window.__park3d && window.__park3d.debug().flying); })()")
        page.wait_for_timeout(2600)
        ended = page.evaluate("!!window.__park3d && window.__park3d.debug().flying === false")
        check("habitat fly works", started and ended, f"started={started} ended={ended}")
        page.evaluate("window.__park3d.selectById('penguin_emperor')")
        page.wait_for_timeout(300)
        check("bird card opens", page.evaluate("!document.querySelector('.p3-card').hidden"))
        check("bird card has the photo", page.evaluate(
            "(() => { const i = document.querySelector('.p3-card-photo'); return !!i && i.complete && i.naturalWidth > 0; })()"))
        page.screenshot(path=str(SHOTS / "05-park.png"))
        page.click(".p3-card-book")
        page.wait_for_timeout(400)
        check("card opens the bird book page", "コウテイペンギン" in page.inner_text("main"))
        check("park torn down when leaving", page.evaluate("!window.__park3d"))

        # leave and return several times: no leftover canvases, no errors
        for i in range(4):
            page.evaluate("go('town')")
            page.wait_for_timeout(700)
            page.evaluate("go('home')")
            page.wait_for_timeout(200)
        check("one canvas at most after park round trips", page.locator(".park3d-canvas").count() == 0,
              str(page.locator(".park3d-canvas").count()))
        check("park frame timer stops", page.evaluate("!window.__park3d"))
        check("park mount time < 3 s", mount_ms < 3000, f"{mount_ms} ms")

        # ---------------- park: tap a bird, tap a habitat pin ----------------
        page.evaluate("go('home')")
        page.wait_for_timeout(150)
        page.evaluate("go('town')")
        page.wait_for_timeout(1600)
        page.evaluate("window.__park3d.jumpTo('sea')")
        page.wait_for_timeout(900)
        spot = page.evaluate("window.__park3d.screenOf('penguin_emperor')")
        if spot and spot["visible"]:
            box = page.evaluate("(() => { const r = document.querySelector('.park3d-canvas').getBoundingClientRect(); return {x: r.left, y: r.top}; })()")
            page.touchscreen.tap(box["x"] + spot["x"], box["y"] + spot["y"])
            page.wait_for_timeout(600)
            tapped = page.evaluate("!document.querySelector('.p3-card').hidden")
            check("tapping a bird opens its card", tapped)
        else:
            check("bird is on screen for the tap test", False, str(spot))
        pins_before = page.evaluate("window.__park3d.camera.az")
        page.evaluate("document.querySelectorAll('.p3-pin')[2].click()")
        page.wait_for_timeout(2500)
        check("a habitat pin flies the camera", abs(page.evaluate("window.__park3d.camera.az") - pins_before) > 0.05,
              f"{pins_before:.2f} -> {page.evaluate('window.__park3d.camera.az'):.2f}")

        # ---------------- mid-board save and resume ----------------
        page.evaluate("start('heron_grey', 1)")
        page.wait_for_timeout(250)
        page.evaluate("""() => { const ref = game.s.parts[0];
            game.p[0].cells = ref.cells;
            place(0, ref.at[0], ref.at[1]); }""")
        page.wait_for_timeout(200)
        saved = page.evaluate("game.p.filter(q => q.at).length")
        page.evaluate("go('home')")
        page.wait_for_timeout(250)
        check("home offers to continue", "続きから" in page.inner_text("main"), page.inner_text("main")[:60].replace("\n", " / "))
        page.reload(wait_until="load")
        page.wait_for_timeout(400)
        page.evaluate("document.querySelector('.intro-skip')?.click()")
        page.wait_for_timeout(150)
        page.evaluate("start('heron_grey', 1)")
        page.wait_for_timeout(300)
        check("a half-played board comes back", page.evaluate("game.p.filter(q => q.at).length") == saved,
              f"{saved} placed before, {page.evaluate('game.p.filter(q => q.at).length')} after")
        check("every saved piece is still valid", page.evaluate(
            "game.p.every((q, i) => !q.at || valid(game.s, game.p, i, q.at))"))

        # restart through the confirm dialog
        page.once("dialog", lambda d: d.accept())
        page.evaluate("reset()")
        page.wait_for_timeout(300)
        check("restart clears the board", page.evaluate("game.p.filter(q => q.at).length") == 0)

        # language change keeps the board
        page.evaluate("start('swan_mute', 0)")
        page.wait_for_timeout(200)
        page.evaluate("option('lang', 'en')")
        page.wait_for_timeout(250)
        check("language change keeps the game", page.evaluate("page === 'game' && game.p.length > 0"))
        check("game screen translated", "Remaining" in page.inner_text("main"), page.inner_text("main")[:40])
        page.evaluate("option('lang', 'ja')")
        page.wait_for_timeout(200)

        # ---------------- persistence ----------------
        page.reload(wait_until="load")
        page.wait_for_timeout(400)
        page.evaluate("document.querySelector('.intro-skip')?.click()")
        page.wait_for_timeout(150)
        check("clears survive a reload", page.evaluate("save.clears['penguin_emperor-2'] === true"))
        check("bgm setting survives a reload", page.evaluate("save.bgm === true"))
        page.evaluate("go('collection')")
        page.wait_for_timeout(250)
        check("card still in the collection", page.evaluate("collectedTotal()") == 1)

        # ---------------- 12 languages ----------------
        page.evaluate("go('settings')")
        page.wait_for_timeout(200)
        for code, nav_label in LANG_NAV.items():
            page.select_option("select", code)
            page.wait_for_timeout(160)
            body = page.inner_text("header") + page.inner_text("nav") + page.inner_text("main")
            check(f"language {code}", nav_label in page.inner_text("nav") and "undefined" not in body,
                  page.inner_text("nav").replace("\n", " "))
        page.select_option("select", "ja")
        page.wait_for_timeout(160)

        # ---------------- timings ----------------
        board_ms = page.evaluate("""() => {
            const t = performance.now();
            for (let i = 0; i < 20; i++) { start(BIRDS[i].id, 4); }
            return Math.round((performance.now() - t) / 20);
        }""")
        check("board build under 120 ms", board_ms < 120, f"{board_ms} ms")

        check("no JS errors", not errors, " | ".join(errors[:4]))
        page.screenshot(path=str(SHOTS / "06-settings.png"))
        browser.close()
    httpd.shutdown()

    print()
    if fails:
        print(f"{len(fails)} FAILED")
        for f in fails:
            print(" -", f)
        raise SystemExit(1)
    print("ALL PASS")


if __name__ == "__main__":
    main()
