"""PENTO BIRDS — Playwright E2E (Chromium, iPhone size).

    LD_LIBRARY_PATH=/workspace/.runtime/libs python3 tools/test_web.py

Serves the repository root and walks the whole app: the free/PRO boundary,
book pagination (16 birds a page), the bird park (drag, zoom, minimap), the
12 languages, progress persistence and every illustration loading.
Screenshots go to downloads/pento-birds-shots/.
"""
import http.server
import socketserver
import threading
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
SHOTS = Path("/workspace/downloads/pento-birds-shots")
PHOTO_SHOTS = Path("/workspace/downloads/pento-birds-photo-preview")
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
        photo_status = {}
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("response", lambda r: photo_status.setdefault(r.url.split("/assets/photos/")[-1], r.status)
                if "/assets/photos/" in r.url else None)
        page.on(
            "console",
            lambda m: errors.append("console:" + m.text)
            if m.type == "error" and "AudioContext" not in m.text
            else None,
        )

        page.goto(BASE, wait_until="load")
        page.wait_for_timeout(300)
        check("title", page.title() == "PENTO BIRDS", page.title())
        check("intro shown", page.locator(".intro").count() == 1)
        check("intro bird image", page.locator(".intro-bird").count() == 1)
        page.evaluate("document.querySelector('.intro-skip')?.click()")
        page.wait_for_timeout(150)
        check("intro closed", page.locator(".intro").count() == 0)

        home = page.inner_text("main")
        check("home title", "PENTO BIRDS" in home)
        check("home free chip", "FREE" in home)
        check("home price ¥200", "¥200" in home, home[:120].replace("\n", " / "))
        check("home discovery", "0 / 100" in home)
        check("home birds count", "100種の鳥" in home)
        check("hero illustration loads", page.evaluate(
            "(() => { const i=document.querySelector('.hero .bird-art'); return i && i.complete && i.naturalWidth>0; })()"))
        nav = page.inner_text("nav")
        check("nav ja", LANG_NAV["ja"] in nav and "パーク" in nav)

        # ---- Play list / difficulty tiers ----
        page.evaluate("go('play')")
        page.wait_for_timeout(200)
        check("play tiles 16", page.locator(".tile").count() == 16, str(page.locator(".tile").count()))
        page.evaluate("choose('penguin_emperor')")
        page.wait_for_timeout(200)
        cards = page.locator(".difficulty-card")
        check("five difficulties", cards.count() == 5, str(cards.count()))
        locked = page.locator(".difficulty-card.locked")
        check("intermediate and advanced locked", locked.count() == 3, str(locked.count()))
        check("tier labels", "初級" in page.inner_text("main") and "上級" in page.inner_text("main"))
        # ---- 15-piece design: counts on the cards and the band per level ----
        card_counts = page.evaluate(
            "(() => [0,1,2,3,4].map(l => stage(chosen, l).parts.length))()")
        check("EASY 3-5 pieces, MASTER 15", card_counts[0] in (3, 4, 5) and card_counts[4] == 15, str(card_counts))
        check("piece counts climb with the level",
              card_counts == sorted(card_counts) and len(set(card_counts)) == 5, str(card_counts))
        check("cards print the piece count", page.locator(".difficulty-card").first.inner_text().count("ピース") >= 1,
              page.locator(".difficulty-card").first.inner_text().replace("\n", " / "))
        check("15-piece note", "最大15ピース" in page.inner_text("main"))
        ceiling = page.evaluate("""() => {
            let max = 0, worst = null, perLevel = [0,0,0,0,0];
            for (const v of BIRDS) for (let l = 0; l < 5; l++) {
                const n = makeStage(v, l).parts.length;
                perLevel[l] = Math.max(perLevel[l], n);
                if (n > max) { max = n; worst = v.id + '-' + l; }
            }
            for (const v of PURE_BIRDS) max = Math.max(max, makePureStage(v).parts.length);
            return { max, worst, perLevel };
        }""")
        check("no board above 15 pieces", ceiling["max"] <= 15, str(ceiling))
        check("level ceilings 5/8/11/14/15", ceiling["perLevel"] == [5, 8, 11, 14, 15], str(ceiling["perLevel"]))
        page.screenshot(path=str(SHOTS / "01-choose-locked.png"))

        page.evaluate("start('penguin_emperor',2)")
        page.wait_for_timeout(200)
        pro_text = page.inner_text("main")
        check("locked HARD -> PRO", "PENTO BIRDS PRO" in pro_text, pro_text[:80].replace("\n", " / "))
        check("locked reason", "初級を2つクリア" in pro_text)
        page.screenshot(path=str(SHOTS / "02-pro-from-lock.png"))

        # ---- Beginner clears unlock Intermediate for free ----
        page.evaluate("start('penguin_emperor',0)")
        page.wait_for_timeout(200)
        check("EASY starts", page.locator("#board .cell").count() > 0)
        solve_current(page)
        page.wait_for_timeout(200)
        win1 = page.inner_text("main")
        check("EASY clear", "完成" in win1)
        check("no unlock after one", "中級が解放" not in win1)
        check("win shows illustration", page.evaluate(
            "(() => { const i=document.querySelector('main .bird-art'); return !i || (i.complete && i.naturalWidth>0); })()"))

        page.evaluate("start('penguin_emperor',1)")
        page.wait_for_timeout(200)
        solve_current(page)
        page.wait_for_timeout(200)
        win2 = page.inner_text("main")
        check("NORMAL clear", "完成" in win2)
        check("intermediate unlocked message", "中級が解放されました" in win2, win2[:120].replace("\n", " / "))
        page.screenshot(path=str(SHOTS / "03-clear-unlock.png"))

        page.evaluate("choose('penguin_emperor')")
        page.wait_for_timeout(200)
        check("intermediate now open", page.locator(".difficulty-card.locked").count() == 1,
              str(page.locator(".difficulty-card.locked").count()))
        page.evaluate("start('penguin_emperor',2)")
        page.wait_for_timeout(200)
        check("HARD playable", page.locator("#board .cell").count() > 0)

        page.evaluate("choose('penguin_emperor')")
        page.evaluate("start('penguin_emperor',4)")
        page.wait_for_timeout(200)
        check("MASTER -> PRO", "PENTO BIRDS PRO" in page.inner_text("main"))

        # ---- PRO purchase (web preview, never a charge) ----
        pro_items = page.locator(".pro-list li")
        check("PRO lists four benefits", pro_items.count() == 4, str(pro_items.count()))
        pro_text_all = page.inner_text("main")
        check("PRO book benefit", "図鑑カード解放" in pro_text_all)
        check("pro price", "¥200" in page.inner_text("main"))
        check("buy button", page.locator("button", has_text="PROを購入").count() == 1)
        page.click("button:has-text('PROを購入')")
        page.wait_for_timeout(500)
        after = page.inner_text("main")
        check("PRO unlocked", "PROが有効" in after or "PRO購入済み" in after, after[:120].replace("\n", " / "))
        check("save.pro", page.evaluate("save.pro") is True)
        page.screenshot(path=str(SHOTS / "04-pro-owned.png"))

        page.evaluate("choose('penguin_emperor')")
        page.wait_for_timeout(200)
        check("all difficulties open", page.locator(".difficulty-card.locked").count() == 0)
        page.evaluate("start('penguin_emperor',4)")
        page.wait_for_timeout(200)
        check("MASTER playable", page.locator("#board .cell").count() > 0)
        tray = page.locator("#tray .piece")
        check("MASTER tray has 15 pieces", tray.count() == 15, str(tray.count()))
        check("MASTER header counts 15", "/15" in page.inner_text("main"),
              page.inner_text(".board-toolbar").replace("\n", " / "))
        page.screenshot(path=str(SHOTS / "09-master-tray.png"))
        solve_current(page)
        page.wait_for_timeout(300)
        check("MASTER 15-piece board is solvable", "完成" in page.inner_text("main"))
        page.evaluate("start('kakapo',3)")
        page.wait_for_timeout(200)
        check("EXPERT tray 12-14 pieces", 12 <= page.locator("#tray .piece").count() <= 14,
              str(page.locator("#tray .piece").count()))
        solve_current(page)
        page.wait_for_timeout(250)
        check("EXPERT board is solvable", "完成" in page.inner_text("main"))

        # ---- Collection (PRO) ----
        page.evaluate("go('collection')")
        page.wait_for_timeout(300)
        check("collection 16 tiles", page.locator(".tile").count() == 16, str(page.locator(".tile").count()))
        check("no locked collection", page.locator(".collection-locked").count() == 0,
              str(page.locator(".collection-locked").count()))
        check("collection photographs", page.evaluate(
            "(() => [...document.querySelectorAll('.tile img')].every(i => i.complete && i.naturalWidth > 0 && i.src.includes('/assets/photos/')))()"))
        page.screenshot(path=str(SHOTS / "05-collection.png"))

        # ---- Book: 16 a page, page 1 / 7, next page different birds ----
        page.evaluate("go('book')")
        page.wait_for_timeout(300)
        book = page.inner_text("main")
        check("book title", "バード図鑑" in book)
        check("book 16 tiles", page.locator(".tile").count() == 16, str(page.locator(".tile").count()))
        check("book pages 1 / 7", "1 / 7" in book, book[-120:].replace("\n", " / "))
        first_name = page.locator(".tile strong").first.inner_text()
        page.click("button:has-text('次へ')")
        page.wait_for_timeout(250)
        book2 = page.inner_text("main")
        check("book page 2", "2 / 7" in book2)
        check("book page changes birds", first_name != page.locator(".tile strong").first.inner_text())
        check("book photographs", page.evaluate(
            "(() => [...document.querySelectorAll('.tile img')].every(i => i.complete && i.naturalWidth > 0 && i.src.includes('/assets/photos/')))()"))
        check("book photo count on page", page.locator(".tile img.bird-photo").count() == 16,
              str(page.locator(".tile img.bird-photo").count()))
        PHOTO_SHOTS.mkdir(parents=True, exist_ok=True)
        page.screenshot(path=str(SHOTS / "06-book-page2.png"))
        page.screenshot(path=str(PHOTO_SHOTS / "02-book.png"))

        # ---- Detail with facts ----
        page.evaluate("detail('penguin_emperor')")
        page.wait_for_timeout(250)
        detail = page.inner_text("main")
        check("detail name ja", "コウテイペンギン" in detail)
        check("detail facts", all(k in detail for k in ("大きさ", "翼を広げると", "すみか", "食べもの")))
        check("detail length", "110 cm" in detail)
        check("detail photograph", page.evaluate(
            "(() => { const i=document.querySelector('main .bird-photo'); return i && i.complete && i.naturalWidth>0 && i.src.includes('/assets/photos/'); })()"))
        check("detail credit line", page.locator(".photo-credit").count() == 1, str(page.locator(".photo-credit").count()))
        check("detail real-photo note", "実際の野鳥写真" in detail)
        page.screenshot(path=str(SHOTS / "07-detail.png"))
        page.screenshot(path=str(PHOTO_SHOTS / "03-detail.png"))

        # ---- Photo credits screen: all 100 species with a licence ----
        page.evaluate("go('photos')")
        page.wait_for_timeout(300)
        credits_text = page.inner_text("main")
        check("credits title", "写真クレジット" in credits_text)
        check("credits 100 links", page.locator(".credit-list a").count() == 100,
              str(page.locator(".credit-list a").count()))
        check("credits licences shown", "CC0" in credits_text and "CC BY" in credits_text)
        check("credits links out", page.evaluate(
            "(() => [...document.querySelectorAll('.credit-list a')].every(a => a.href.startsWith('https://')))()"))
        page.screenshot(path=str(PHOTO_SHOTS / "01-credits.png"))
        page.screenshot(path=str(SHOTS / "07b-credits.png"))

        # ---- Settings + restore ----
        page.evaluate("go('settings')")
        page.wait_for_timeout(200)
        settings = page.inner_text("main")
        check("settings 12 languages", page.locator("select").first.locator("option").count() == 12,
              str(page.locator("select").first.locator("option").count()))
        check("settings PRO active", "PROが有効" in settings)
        check("settings privacy", "プライバシーポリシー" in settings)
        page.click("button:has-text('購入を復元')")
        page.wait_for_timeout(350)
        check("restore message", "復元しました" in page.inner_text("main"))

        # ---- 12 languages ----
        for code, nav_label in LANG_NAV.items():
            page.select_option("select", code)
            page.wait_for_timeout(160)
            body = page.inner_text("header") + page.inner_text("nav") + page.inner_text("main")
            ok = nav_label in page.inner_text("nav") and "undefined" not in body
            check(f"language {code}", ok, page.inner_text("nav").replace("\n", " "))
        page.select_option("select", "ja")
        page.wait_for_timeout(160)

        # ---- Park: birds, drag, zoom, minimap ----
        page.evaluate("go('town')")
        page.wait_for_timeout(500)
        park = page.inner_text("main")
        check("park renders", "バードパーク" in park)
        park_birds = page.locator(".park-bird")
        check("park birds appear", park_birds.count() >= 1, str(park_birds.count()))
        check("park background", page.evaluate(
            "(() => { const i=document.querySelector('.park-map'); return i && i.complete && i.naturalWidth>0; })()"))
        check("park pins", page.locator(".park-pin").count() == 7, str(page.locator(".park-pin").count()))
        scale0 = page.evaluate("PK.s")
        page.evaluate("parkZoom(1)")
        page.wait_for_timeout(200)
        scale1 = page.evaluate("PK.s")
        check("park zoom in", scale1 > scale0, f"{scale0:.2f} -> {scale1:.2f}")
        page.evaluate("parkZoom(-1)")
        page.wait_for_timeout(200)
        before = page.evaluate("PK.x")
        page.mouse.move(200, 500)
        page.mouse.down()
        page.mouse.move(120, 500, steps=8)
        page.mouse.up()
        page.wait_for_timeout(250)
        after_x = page.evaluate("PK.x")
        check("park drag moves", abs(after_x - before) > 5, f"{before:.1f} -> {after_x:.1f}")
        check("park minimap window", page.evaluate("document.querySelector('#parkMiniWin').style.width") != "")
        page.screenshot(path=str(SHOTS / "08-park.png"))

        # ---- Other screens ----
        page.evaluate("go('pure')")
        page.wait_for_timeout(200)
        check("pure renders", "純ペントミノ" in page.inner_text("main"))
        page.evaluate("go('achievements')")
        page.wait_for_timeout(200)
        check("achievements render", "実績" in page.inner_text("main"))
        page.evaluate("newQuiz()")
        page.wait_for_timeout(200)
        check("quiz renders", "この鳥の名前は" in page.inner_text("main"))
        check("quiz illustration", page.evaluate(
            "(() => { const i=document.querySelector('main .bird-art'); return i && i.complete && i.naturalWidth>0; })()"))

        # ---- Reload keeps PRO ----
        page.reload(wait_until="load")
        page.wait_for_timeout(350)
        page.evaluate("document.querySelector('.intro-skip')?.click()")
        page.wait_for_timeout(150)
        check("PRO survives reload", page.evaluate("save.pro") is True)
        check("plan panel PRO", "PRO" in page.inner_text("main"))

        missing = [k for k, v in photo_status.items() if v != 200]
        check("every photo request is 200", not missing, " | ".join(missing[:5]))
        bad = page.evaluate("""async () => {
            const ids = Object.keys(window.PHOTO_CREDITS || {});
            const bad = [];
            for (const id of ids) {
                const r = await fetch('assets/photos/' + id + '.webp', { method: 'HEAD' });
                if (!r.ok) bad.push(id + ':' + r.status);
            }
            return bad;
        }""")
        check("all 100 photo files reachable", bad == [], " | ".join(bad[:5]))
        # ---- All seven book pages: photographs paint, no broken tile ----
        page.evaluate("go('book')")
        page.wait_for_timeout(200)
        broken_pages = []
        for i in range(7):
            page.evaluate(f"setListPage({i})")
            page.evaluate("document.querySelectorAll('.tile img').forEach(i => i.loading = 'eager')")
            page.wait_for_timeout(350)
            ok = page.evaluate(
                "(() => { const imgs = [...document.querySelectorAll('.tile img.bird-photo')];"
                " return imgs.length >= 4 && imgs.every(i => i.complete && i.naturalWidth > 0); })()")
            if not ok:
                broken_pages.append(i + 1)
        check("all 7 book pages show their photographs", not broken_pages, str(broken_pages))
        page.evaluate("setListPage(0)")
        page.wait_for_timeout(200)
        page.screenshot(path=str(PHOTO_SHOTS / "02-book.png"))

        check("no JS errors", not errors, " | ".join(errors[:3]))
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
