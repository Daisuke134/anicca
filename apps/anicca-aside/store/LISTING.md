# Anicca Aside — Chrome Web Store listing draft

Status: ready to paste into the Chrome Web Store developer dashboard. Not published.
Owner of the outward step (developer account, $5 registration, upload, submit) is
参謀 (`HANDOFF @sanbou` at the bottom). Nothing here is submitted automatically.

## At a glance

| Field | Value |
|---|---|
| Package | `store/dist/anicca-aside-0.1.0.zip` (build with `python3 store/build_store_zip.py`) |
| Version | 0.1.0 (`manifest_version` 3) |
| Category | Productivity |
| Language | English (default), Japanese |
| Icons | 16 / 32 / 48 / 128 px |
| Screenshots | `store/screenshots/aside-quiet-1280x800.png`, `store/screenshots/aside-suggestion-1280x800.png` |
| Demo | `store/demo/anicca-aside-demo.gif` (15 s, real Chrome run) |
| Permissions | `sidePanel` only |
| Remote code | None |
| Data collected | None |

## Name (max 75)

Anicca Aside — Quiet Behavioral Intervention

## Short description (max 132)

A quiet side-panel check-in: notice a long session on one tab or rapid tab switching, and offer one gentle break suggestion. Nothing is saved or sent.

## Detailed description

Anicca Aside is a small, deliberately quiet side panel that sits next to the page
you are reading.

It watches two things only: how long you have stayed on the current tab, and how
often you switch tabs in the last minute. When one of those crosses a threshold,
the panel offers one short suggestion — a breath, or picking a single small task.
Most of the time it says nothing. Staying quiet is the point.

How it behaves

- The panel counts only while it is visible and its window has focus.
- A suggestion appears only when you ask for one: open the panel and press Check now.
- Thresholds: 15 minutes on one tab, or 12 tab switches within a minute.
- English, Japanese, Spanish and French messages follow your browser language.
- Focus mode suppresses every suggestion.

What it does not do

- It does not read page content. It has no content scripts and asks for no host
  permissions.
- It does not store history, send analytics, or contact any server. The extension
  makes no network requests at all.
- It does not run in incognito windows.
- It does not intervene on its own. It never edits, blocks, or navigates a page.

Anicca builds tools that help people notice craving and clinging without force.
Aside is one small experiment in that direction: a suggestion quiet enough to be
declined.

## Permission justification (dashboard field)

`sidePanel` — used to display the extension's own side panel. The extension
requests no host permissions and reads no page content.

## Privacy practices (dashboard questionnaire)

- Single purpose: "Show a quiet, user-initiated break suggestion in its side panel
  based on local tab timing, without collecting data."
- Does this item collect user data? No.
- Personally identifiable information, health, financial, authentication,
  personal communications, location, web history, user activity, website content:
  none collected or transmitted.
- Remote code: "No, I am not using remote code."
- Data sale to third parties: No.
- Data use for unrelated purposes: No.
- Certify that the privacy policy describes these practices: yes, once the policy
  is published (see `store/PRIVACY.md`, host at `https://aniccaai.com/aside/privacy`).

## Japanese listing

### 名前（75文字以内）

Anicca Aside — 静かな行動介入

### 短い説明（132文字以内）

サイドパネルに常駐し、同じタブでの長時間の滞在や頻繁なタブ切り替えに気づいたとき、短い休憩の提案を1つだけ返します。何も保存せず、送信しません。

### 詳細説明

Anicca Aside は、読んでいるページの横に静かに寄り添う小さなサイドパネルです。

見ているのは2つだけです。いまのタブにどれだけ留まっているか、直近1分で
何回タブを切り替えたか。どちらかがしきい値を超えたとき、短い提案を1つだけ
返します。深呼吸をひとつ、あるいは小さなタスクを1つに絞ってみる、などです。
ほとんどの時間は何も言いません。静かなことがこのツールの目的です。

振る舞い

- パネルが見えていて、そのウィンドウがフォーカスされている間だけ数えます。
- 提案が出るのは、パネルを開いて「Check now」を押したときだけです。
- しきい値: 同じタブに15分、または1分間に12回のタブ切り替え。
- 表示言語はブラウザの言語に合わせて、日本語・英語・スペイン語・フランス語。
- 集中モードでは提案をすべて抑制します。

しないこと

- ページの中身を読みません。content script も host 権限もありません。
- 履歴の保存、分析の送信、サーバーへの通信をしません。ネットワーク通信は
  一切ありません。
- シークレットウィンドウでは動きません。
- 自動で介入しません。ページを書き換えたり、ブロックしたり、遷移させたり
  しません。

Anicca は、執着やこだわりに気づくための道具をつくっています。Aside はその
小さな実験のひとつで、断れるくらい静かな提案を目指しています。

### 権限の説明

`sidePanel` — 拡張機能自身のサイドパネルを表示するために使います。host
権限は要求せず、ページの内容も読みません。

### プライバシー

ユーザーデータを収集しません。リモートコードを使用しません。シークレット
ウィンドウでは動作しません。ポリシー本文は `store/PRIVACY.md`（公開予定:
`https://aniccaai.com/aside/privacy`）。

## Assets checklist

- [x] 128 px icon (`icons/icon-128.png`)
- [x] 1280x800 screenshots (two)
- [x] 15 s demo GIF (real capture; see `store/README.md` for provenance)
- [ ] Small promo tile 440x280 (optional, not required for review)
- [ ] Privacy policy URL live (draft ready, hosting is the 参謀 rail)
- [ ] Chrome Web Store developer account + one-time US$5 registration fee

## HANDOFF @sanbou

1. Register or confirm the Chrome Web Store developer account for Anicca and pay
   the one-time US$5 fee (no agent rail can do this without the fee).
2. Build the package on the PR branch: `cd apps/anicca-aside && python3 store/build_store_zip.py`,
   then upload `store/dist/anicca-aside-0.1.0.zip`.
3. Paste the name, short description, detailed description and permission
   justification above; set category Productivity, language English + Japanese.
4. Upload both screenshots and answer the privacy questionnaire exactly as in
   "Privacy practices".
5. Publish `store/PRIVACY.md` at `https://aniccaai.com/aside/privacy` and use that
   URL in the listing (the dashboard asks for it before review).
6. Submit for review. Do not publish to production until review passes; report the
   submission id back to anicca-ops#9789.
