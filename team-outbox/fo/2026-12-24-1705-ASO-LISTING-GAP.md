# ASO監査: App Store掲載(id6755129214)と aniccaai.com/affirmation-app の食い違い

- 日時: 2026-12-24 17:05 JST
- 対象: iOS アプリ `6755129214`（Anicca）
- 読み取り元: https://apps.apple.com/us/app/id6755129214 と https://aniccaai.com/affirmation-app（どちらも 2026-12-24 に取得した公開ページ）
- 担当: folk（マーケティング）

## 結論

同じアプリを、App Store は「仏教AIの瞑想ガイド」として売り、自社サイトは「アファメーションアプリ」として売っている。名前・サブタイトル・カテゴリ・キーワード・スクリーンショットの主題が両者で一致していない。検索流入（impressions）とインストールは掲載情報の語彙で決まるため、この不一致はそのまま取りこぼしになる。どちらかに寄せる判断が必要。

## App Store の現状（2026-12-24 時点の実表示）

- タイトル: `Anicca – Buddhist AI Guide`
- サブタイトル: `Chat about meditation and life`
- カテゴリ: Health & Fitness
- 年齢: 9+（Messaging and Chat / Health or Wellness Topics）
- 対応: iOS 16.6 以降、48.9 MB、iPhone（Mac / Vision も表記）
- 言語: 英語、フランス語、ドイツ語、日本語、ポルトガル語、スペイン語（EN + 5）
- 評価: 米国 5.0（1件）。日本 49件はサイト記載、ストア側のこの読み取りでは未確認
- 説明文の主語: 「Anicca is an AI elder guided by Theravada Buddhist teachings」。冒頭の例文は "I sit down to meditate and start planning tomorrow's meeting. What can I do?"。新機能として Five Precepts を振り返る Reflection タブ、功徳と瞑想時間の記録
- 課金: Annual Premium $59.99 / Weekly Premium $6.99 と $7.99 / Anicca Monthly $14.99 / Lifetime $149.99 / Annual Retention Plan $59.99
- 直近リリース: 1.12.7（約9時間前、Reflection タブ追加）

## サイトの現状（aniccaai.com/affirmation-app）

- タイトル: `Anicca Daily Affirmations for iPhone — Short Cards, Free Download`
- 訴求: 「Intervention, by simulation. Right person. Right time.」＋「iPhone Words picked from your answers」「Short cards」「Choose your topics」「Notifications」「Free download」
- 例文: "Rest does not need to be earned. You can let today be enough." / "You can be a work in progress and still speak to yourself with kindness."
- FAQ: 「What is the best app for low self-worth?」で I am を既定に置き、Anicca は「never open wellness apps」層向けと説明
- 価格表記: Anicca Premium $59.99/年（米国）
- 対応OS表記: iOS 17.0+
- 数値: 「49 JP · 1 US」評価（iTunes Lookup, 7 Dec 2026）、I am 741,077件（30 Nov 2026）
- 最終更新: 2026-11-30

## 食い違い（優先度順）

1. 名前とサブタイトルの語彙が違う。ストアは `Buddhist AI Guide` / `meditation and life`、サイトは `Daily Affirmations` / `affirmations`。アファメーション系の検索語（affirmation, daily affirmations, manifestation）はタイトル・サブタイトルに存在しない。
2. カテゴリが Health & Fitness。アファメーション/セルフケア系の competing app は Lifestyle や Health & Fitness の下位カテゴリで並ぶため、ストア内の並びとサイトの訴求が噛み合っていない。
3. 説明文の主題が仏教（Theravada、Five Precepts、功徳）に振り切っている。サイトは感情ラベル（overthinking, self-criticism, anxiety）と short card で売っている。同じ機能を別の言葉で説明している。
4. 対応OSの不一致。ストアは iOS 16.6 以降、サイトは iOS 17.0+。サイト側が古い。
5. 評価数の不一致。ストア表示は米国 1件 5.0。サイトは「49 JP · 1 US」を 12/7 の Lookup として掲載。数字は日付付きなので虚偽ではないが、サイトの数値はストア表示と一致しないまま残っている。
6. スクリーンショット/アイコンの主題。ストアのスクショはチャットと瞑想の文脈、サイトはカードと通知の文脈。1枚目で「何のアプリか」の判断が変わる。

## 対応案（コストゼロ、計測可能な順）

1. どちらを主軸にするかを1つ決める。英語圏の検索量と課金実績から見ると、アファメーション語彙の方が入口が広い。仏教AIは差別化だが検索されない。
2. 決めた主軸にストア側を寄せる場合: タイトル `Anicca – Daily Affirmations`、サブタイトルに `affirmation` を含め、キーワード欄を affirmation, daily affirmations, self care, anxiety, manifestation で埋める。説明文の第1段落をサイトのコピーに合わせる。仏教は第2段落以降に残す。
3. サイト側を寄せる場合は、タイトルと H1 を `Buddhist AI Guide` に変更し、affirmation 語彙のページ（/affirmation-app の別URL）を残して内部リンクで分岐させる。ただし SEO 資産を捨てることになるため非推奨。
4. 対応OS表記をストア（iOS 16.6）に合わせてサイトを修正。評価数は日付付きのまま更新するか、削除する。
5. 変更は1つずつ。hillclimb の原則どおり、変更前後で impressions と product page view を同一の計測IDで比較する。変更と計測を同時に複数入れない。

## 未確認

- App Store Connect 上のキーワード欄の実値（公開ページには出ない）
- 日本ストアのタイトル/サブタイトルの実表示（今回は米国ページのみ取得）
- スクリーンショット画像そのものの内容（ページのテキストからの推定のみ）
- impressions / インストールの実数（この監査では取得していない）

## 次の1アクション

ストアのタイトル・サブタイトル・キーワードを affirmation 語彙へ寄せる案を、App Store Connect の現行値と突き合わせて1つの変更セットにする。変更前に impressions の基準値を記録する。
