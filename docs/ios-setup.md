# PENTO BIRDS — iOS / TestFlight 準備メモ（2026-12-04）

Capacitor 8.6.2（SPM）で iOS 化。Bundle ID は `jp.signlink.PentoBirds`。

## 構成の実測値

| 項目 | 値 |
|---|---|
| Capacitor | 8.6.2（`@capacitor/core` / `@capacitor/ios` / `@capacitor/cli` 同一） |
| `appId` / `appName` | `jp.signlink.PentoBirds` / `PENTO BIRDS` |
| `webDir` | `www`（`tools/make-www.mjs` がリポジトリ直下から生成） |
| 表示名 | `CFBundleDisplayName = PENTO BIRDS` |
| 版 | MARKETING_VERSION 1.0.0 / ビルド番号は run_number + 100 |
| 画面 | iPhone = 縦のみ、iPad = 縦＋上下逆、`UIRequiresFullScreen`、ステータスバーは明るい文字 |
| アイコン | `assets/icon/icon-1024.png`（正式アイコン③・透過なし）→ `AppIcon-512@2x.png` |
| スプラッシュ | アイコンの四隅色を引き伸ばした背景＋中央に角丸アイコン（1366×1366 を3枚） |
| 暗号化 | `ITSAppUsesNonExemptEncryption = false` |

## App Store Connect

- Bundle ID `jp.signlink.PentoBirds`（ASC id `H5BFRM43QY`、name `PentoBirds`、seed `TGBNH8WJV6`、
  platform は UNIVERSAL で返る、`IN_APP_PURCHASE` 有効）
- App Store 用プロビジョニングプロファイル `PentoBirds App Store CI`
  （id `AQ7T539Q9P` / UUID `119fa957-1e7e-4c25-ad46-435cdda629ea`）
- 既存の Apple Distribution 証明書 `9NQH4S4YRU`（Team `TGBNH8WJV6`、2027-12-02 まで）を利用
- IPA 検証ビルド：Run `47166354501`（`signing=manual` / `upload=no`、`1.0.0 (102)`、5,404 KB、100枚の鳥＋100枚の切り抜きを同梱）
- 初回検証 Run `47165345132`（`1.0.0 (101)`）も success。2回目は Service Worker の収録リスト修正後の最終版

## GitHub Secrets（7件）

- `APP_STORE_CONNECT_KEY_ID` = `A3HP7J8LCK`
- `APP_STORE_CONNECT_ISSUER_ID` = `a88c4a38-fcf8-44b6-afe8-0719ff0a8b2b`
- `APP_STORE_CONNECT_PRIVATE_KEY` = `notes/apple-asc-secrets.md` の PEM
- `IOS_TEAM_ID` = `TGBNH8WJV6`
- `IOS_DIST_CERT_P12_BASE64` = `work/asc/signing/distribution-legacy.p12`
- `IOS_DIST_CERT_PASSWORD` = `work/asc/signing/PASSWORD.txt`
- `IOS_PROVISIONING_PROFILE_NAME` = `PentoBirds App Store CI`

`IOS_PROVISIONING_PROFILE_BASE64` は任意（未登録でも Xcode が ASC キーで同名プロファイルを取得する）。

## App レコード作成（トモアキさんが ASC で実施）

マイApp →「＋」→ 新規App

| 項目 | 値 |
|---|---|
| プラットフォーム | iOS |
| 名前 | `PENTO BIRDS` |
| プライマリ言語 | 日本語 |
| バンドルID | `jp.signlink.PentoBirds` |
| SKU | `PENTOBIRDS-001` |
| ユーザアクセス | フルアクセス |

App レコードが無い状態では `upload=yes` の altool が弾かれるので、必ず先に新規Appを作る。
検証用の `upload=no` は App レコード無しでも通る（実測 Run `47165345132` / `47166354501`）。

## 次に必要なもの

1. App レコード作成（上の6項目）
2. `PENTO BIRDS PRO`（`jp.signlink.PentoBirds.pro`、非消耗型・¥200）の IAP 登録
3. App Store 用スクリーンショット（iPhone 6.7" / iPad 13"・日英）とメタデータ
4. `upload=yes` で TestFlight 配信 → 実機で PRO 購入テスト
