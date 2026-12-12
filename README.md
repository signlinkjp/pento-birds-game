# PENTO BIRDS

世界の鳥を組み立てる、ペントミノパズル＋バード図鑑（Capacitor 8 / iOS）。
T-MAKS（Sign Link）の PENTO シリーズ第5弾。`PENTO ATLAS` / `PENTO DOGS` / `PENTO CATS` / `PENTO VEHICLES` と同じ系統で、
1羽の鳥のシルエットを5段階の難易度で組み上げます。

- 収録：**世界の鳥 100種**（海15・水辺17・森13・草原16・山14・南国16・夜10）／盤面 **515**
  （100種 × EASY / NORMAL / HARD / EXPERT / MASTER = 500 ＋ 純ペントミノ15面）
- 難易度：**1面あたり最大15ピース**。EASY 3〜5 → NORMAL 6〜8 → HARD 9〜11 → EXPERT 12〜14 → MASTER 15ピース。
  盤面は拡大率（1.0 / 1.25 / 1.5 / 1.75 / 2.0）で大きくなり、ピース数と大きさの両方で段階を付ける（`engine.js`）
- 言語：**12言語**（日本語・英語・簡体中文・繁體中文・한국어・Español・Português・Français・Deutsch・Italiano・ไทย・Bahasa Indonesia）
- 課金：**なし（完全無料）**。全515面を最初から遊べる。コレクションとパークだけは、その鳥の HARD以上を
  実際にクリアしたときに解放される（図鑑は全種無料で閲覧可）
- バードパーク：**Three.js の立体島**。7つの環境（海と島・水辺・森・草原・山・南国・夜の森）を
  地形・水面・植生・雪・ヤシ・岩・空・光・影で構成し、解放済みの鳥が切り抜きのまま暮らす。
  1本指で回転、2本指で移動とズーム、環境チップでカメラが飛ぶ
- 図鑑：**1ページ16種**のページ送り。**実在の野鳥写真**（CC0等）と大きさ・翼長・すみか・食べもの付き。
  写真の撮影者・ライセンスは「写真クレジット」に100種ぶん表示
- 通信：なし。進行状況は端末内（localStorage キー `pento-birds-prototype-v1`）に保存
- 公開Web：https://signlinkjp.github.io/pento-birds-game/ （`main` 直下をそのまま配信）
- プライバシーポリシー：https://signlinkjp.github.io/pento-birds-game/privacy.html

## 中身

| ファイル | 役割 |
|---|---|
| `index.html` | 画面の骨格（ヘッダー・`<main>`・下部ナビ） |
| `style.css` | 配色・レイアウト・セーフエリア・パーク・オープニング |
| `data.js` | 100種の鳥（日本語/英語名・解説・大きさ・翼長・すみか・食べもの・ドット絵シルエット） |
| `engine.js` | 盤面生成（シルエットの拡大・ピース分割）・回転・反転・判定 |
| `pure.js` | 純ペントミノ15面（12種を各1個・60マス）の正解配置 |
| `locales.js` | 12言語のUI文言カタログ（英語キー → 10言語） |
| `progression.js` | 進行ルール（全盤面無料・カード／パークの解放条件） |
| `park3d.js` | 3Dバードパーク（Three.js の島・地形・水面・植生・鳥・カメラ操作） |
| `assets/vendor/three.min.js` | Three.js r149（MIT・オフライン同梱） |
| `app.js` | 画面遷移・ドラッグ＆タップ配置・保存・クイズ・図鑑・パーク・オープニング |
| `assets/photos/*.webp` | 図鑑用の実写写真100枚（CC0等・640×480 WebP） |
| `photo-credits.js` | 写真100枚の撮影者・ライセンス・出典（図鑑の「写真クレジット」） |
| `assets/birds/*.webp` | 鳥ごとのオリジナルイラスト100枚（透過） |
| `assets/cutouts/*.webp` | パーク用の透過切り抜き100枚（同じ原画から生成） |
| `assets/fonts/mplus-rounded-*.woff2` | 丸ゴシック M PLUS Rounded 1c のサブセット（SIL OFL） |
| `assets/audio/town-theme.wav` | パークのBGM（ループ・音量16%） |
| `assets/icon/` | アプリアイコン原画（1024）とスプラッシュ |
| `sw.js` / `manifest.webmanifest` | Web 版のオフラインキャッシュと PWA 設定 |
| `tools/fetch_photos.py` | 100種の実写写真を iNaturalist（CC0優先）→ Wikimedia Commons から取得・WebP化 |
| `tools/photos_pick.py` | 写真候補のコンタクトシート確認と差し替え（`tools/photos/choices.json`） |
| `tools/birds_specs.py` | 100種の名前・解説・測定値・絵のレシピ（唯一の原データ） |
| `tools/birds_art.py` | 100種のイラストと盤面シルエットを生成（SVG→WebP） |
| `tools/make-data.py` | `birds_specs.py` → `data.js` |
| `tools/make-park.py` | バードパーク背景を生成 |
| `tools/make-icons.py` | アイコン原画 → 1024 / 512 / 192 / 180 とスプラッシュ |
| `tools/make-www.mjs` | リポジトリ直下 → `www/`（iOS が読む場所）を作る |
| `tools/test_web.py` | iPhone サイズの Playwright E2E（Chromium） |
| `build.py` | 画像を埋め込んだ単体HTML `PENTO-BIRDS-v1.0.0.html` を作る |
| `ios/` | Capacitor iOS プロジェクト（`jp.signlink.PentoBirds`） |
| `IMAGE_LEDGER.md` / `EXPANSION_PLAN.md` / `PARK_DESIGN.md` | 画像の出典台帳・収録計画・パーク設計 |

## ローカルでの動かし方

```sh
npm ci
npm run www            # www/ を作る
npm run serve          # http://localhost:8080/ でブラウザ確認
npm test               # 100種・515盤面・最大15ピース・全盤面無料・カード条件・12言語・3Dパーク同梱
python3 build.py       # 単体HTML（イラスト・写真・クレジットを埋め込み）を書き出す
LD_LIBRARY_PATH=/workspace/.runtime/libs python3 tools/test_web.py   # Playwright E2E
npx cap sync ios       # www/ を ios/App/App/public へ
```

`npx` が `uv_os_get_passwd` で落ちる環境（/etc/passwd に uid が無いコンテナ）では
`node -r ./tools/cap-shim.cjs node_modules/@capacitor/cli/bin/capacitor sync ios` を使います。

## 図鑑の写真

図鑑の100種は、**実在の野鳥の写真**です。`tools/fetch_photos.py` が iNaturalist の CC0 写真（研究グレードの
観察記録）を優先し、CC0 で揃わない種だけ Wikimedia Commons（CC0／パブリックドメイン → CC BY／CC BY-SA）で
補完します。原画は 4:3 にトリミングして 640×480 の WebP にし、100枚で約3MB。ライセンス内訳は
**CC0 97 / CC BY 2.0 2 / パブリックドメイン 1** で、撮影者と出典は `photo-credits.js` とアプリ内
「写真クレジット」に表示します（詳細は `IMAGE_LEDGER.md`）。

```sh
python3 tools/fetch_photos.py all     # 種の同定 → 候補収集 → 変換 → photo-credits.js
python3 tools/photos_pick.py strip <id>   # 候補を並べて確認
python3 tools/photos_pick.py choose <id> 3
```

## イラスト（遊ぶモード）

100種すべて、`tools/birds_specs.py` のレシピから `tools/birds_art.py` が描いた**オリジナル作品**です。
ホーム・盤面・クリア画面・クイズ・パークの切り抜きに使い、第三者の写真・画像は使っていません
（詳細は `IMAGE_LEDGER.md`）。描き直すときは

```sh
LD_LIBRARY_PATH=/workspace/.runtime/libs python3 tools/birds_art.py --all
python3 tools/make-data.py
```

## アイコン

**正式アイコン（2026-12-04 決定）** は `downloads/pento-birds-icon-3.png`（フクロウとピースのポップアイコン・1024×1024 RGB）。
差し替えるときは原画を渡して

```sh
python3 tools/make-icons.py <原画.png>
```

を実行すると `icon-1024 / 512 / 192 / 180`、`assets/icon/`、iOS の `AppIcon-512@2x.png` と
スプラッシュ3枚（`Splash.imageset`）がまとめて更新されます（iOS 用は透過なし・角丸なし）。

## iOS（TestFlight）

`.github/workflows/ios-testflight.yml`（`docs/ios-testflight.yml` と同一）を GitHub から手動実行するだけです。

- **手動実行のみ**（`workflow_dispatch`）。`main` への push では走らないので、fail メールは飛びません。
- `runs-on: macos-26` / 署名は既定 `manual`（既存の Apple Distribution 証明書 `9NQH4S4YRU`）/
  `upload=no` で IPA 検証、`upload=yes` で TestFlight へ。
- ビルド番号は `run_number + 100`。マーケティングバージョンは `ios-testflight.yml` の `1.1.0`（1.0.0 は公開済みのため 1.1.0 で上げた）。
- 必要な Secrets（7件）と App Store Connect 側の準備は `docs/ios-setup.md` を参照。

## バードパーク

下部ナビの「パーク」で開く全画面の森。ヘッダーとナビは隠れ、地図が画面の高さいっぱいに広がります。

- 1本指ドラッグで回転、2本指で移動・ピンチズーム、＋−ボタン／ホイール／ダブルタップでもズーム
- 下部チップ（海と島・水辺・森・草原・山・南国・夜の森）でその環境へカメラが飛ぶ、⤢で島全体へ
- 鳥は `assets/cutouts/` の透過画像を3D空間に配置。タップで暮らしの吹き出しとカード
- HARD以上をクリアした鳥だけが登場（コレクションと同じ条件）。詳細は `PARK_DESIGN.md`

## 現在地（v1.1.0）

`STATUS.md` のとおり、**100種・515盤面・図鑑16種/ページ・3Dパーク7環境・コレクション条件**は実装済み
（`node test.cjs` と Playwright で確認）。残りは実機（TestFlight）での確認と、App Store 用スクリーンショット・
メタデータです。
