# 毎日のひとこと、入口の説明、つらい時の相談先

2026-12-24 の成田さんの指示（毎日、その人に合わせた通知を届ける。チャットで説法する。どんな質問にも答える）を受けた変更。[通知の旧仕様](2026-12-14-ios-reminder-quiet-window.md) のうち、「朝8時と夜20時を別の日に使う」「無応答なら2回で止める」「全員同じ固定文」はこの文書で置き換える。ほかの規則（許可と AI 同意、本人別の保存、停止の優先、本人の切替、自分の予約だけを置き換えること）は変えない。

## 毎日のひとこと

- 長老に時刻を任せていて、今日すでに説法を聞いた場合、最後の鐘と昨日の席が重なれば、今日の教えを振り返る問いを優先する。通知用の短文（`ui.push.recall.*`）と通常の文（`recall.*`）を同じ問いとして扱う。本人指定の時刻、個別計画の優先、鐘の数、受信許諾は変えない。

- 本人が気がかりを1つ選ぶ: 不安・考えすぎ、怒り・いらいら、後悔・自分を責める、手放せない気持ち、さみしさ・人との関係、いろいろ聞きたい。回数は1〜3回、時刻は自由。選ばない人は「いろいろ」を朝8時に1回。
- 毎日届ける。アプリを開くたびに14日先まで予約し直す。14日間開かなければ自然に止まる。最大42件で、iOS の予約上限64件に収まる。
- 話した直後、または長老から話しかけた直後の1時間の枠は出さない。時差があっても、現地の1日に選んだ回数を超えない。
- 1日の最初の1通は選んだ気がかりの言葉（各7種）、残りは共通の言葉（14種）。どの回数でも7日は同じ文を出さない。本人ごとに順番をずらす。
- 文は `daily-words.json` の書き下ろし。引用や既存の訳文は使わず、もとにした教えの場所だけを添える。法句経の番号は F. Max Müller 訳（Project Gutenberg 2017、米国パブリックドメイン）で照合した。
- 設定画面で次に届く文を見てから決める。メニューからいつでも変更、停止できる。
- 選んだ内容は端末にだけ保存する。ロック画面には、選んだテーマの言葉だけを出し、相談の内容や名前は出さない。チャットを開いた時の長老のひとことには、既存の「選んだ希望の区分」として反映する。
- 通知を押すと、その文がチャットに長老の発言として残る。続けて「どういう意味？」と聞ける。
- 通知の決定記録の `policy_version` は `v13-daily-words-1`。旧方針の記録と混ぜて比べない。

## 入口

最初の画面で、仏教の教えで話す AI 長老だと伝える。1画面だけなので、進み具合の棒と点数は出さない。質問は増やさない。毎日のひとことの案内は、チャットの中に1枚だけ出し、閉じたら出さない。

## つらい時の相談先

- 死にたい気持ちや自傷をうかがわせる言葉を端末の中だけで見分け、発言のすぐ下に相談先を出す。AI の返事、通信、無料回数に左右されない。該当する発言は無料回数に数えない。判定は保存も送信もしない。
- 判定時に限り、語間の改行・タブ・全角空白など連続する空白を半角空白1つにまとめる。単語は連結しない。原文、既存の危機表現と国ごとの相談先を維持する。英語の diet など食事を指す単語への部分一致や、単独の明示的な否定は除外し、同じ発言中の別のSOSを残す。
- 言い回しの一覧による判定なので、遠回しな表現は拾えない。長老の返答側の規則（危険な話題では専門の窓口を案内する）と両方で支える。
- 番号は端末の国で決める。日本は [厚生労働省「まもろうよ こころ」](https://www.mhlw.go.jp/mamorouyokokoro/soudan/tel/index.html) のよりそいホットラインと #いのちSOS（どちらも24時間、無料）。ほかの国の番号は 2026-12-24 に公的機関または運営団体のページで照合した: [米国 988](https://www.samhsa.gov/mental-health/988/key-messages)、[カナダ 988](https://988.ca/about)、[英国・アイルランド 116 123](https://www.samaritans.org/how-we-can-help/contact-samaritan/)、[フランス 3114](https://sante.gouv.fr/le-numero-national-de-prevention-du-suicide)、[スペイン 024](https://www.sanidad.gob.es/linea024/home.htm)、[ドイツ 0800 111 0 111](https://familienportal.de/familienportal/lebenslagen/krise-und-konflikt/krisetelefone-anlaufstellen)、[オーストリア 142](https://www.gesundheit.gv.at/leben/suizidpraevention/anlaufstellen/notrufnummern.html)、[スイス 143](https://www.zh.ch/de/wirtschaft-arbeit/arbeitsbedingungen/arbeitsssicherheit-gesundheitsschutz/psychosoziale-risiken-arbeitsplatz/anlaufstellen-fuer-arbeitnehmende-zum-betrieblichen-gesundheitsschutz/angebote/dargebotene-hand-tel-143.html)、[ブラジル 188](https://www.conass.org.br/prevencao-ao-suicidio-conta-com-ligacao-gratuita-em-todo-pais/)、[オーストラリア 13 11 14](https://www.healthdirect.gov.au/lifeline)、[ニュージーランド 1737](https://mentalhealth.org.nz/helplines)。一覧にない国は findahelpline.com を案内する。

## 確認

`scripts/tests/test_daily_words.py`（文、出典、6言語、上限との順序）、`aniccaiosTests/NotificationHotfixTests.swift`（毎日の予約、回数、時差、停止、7日間の重複なし、相談先）。実機での通知の到着、ロック画面、画面の見え方は別に確認する。

## 1.12.9 に足した画面の直しと撮影（2026-12-24 追記）

- **チャットの上端**: 白い画面の上に半透明の帯を重ねていたため、ステータスバーの下に灰色の境目が出ていた。会話はヘッダーの下を通らないので帯をなくし、背景を1つにした。マスコットの絵は正方形の中で上に寄っているので、体の中心を円の中心に合わせ、呼吸と首ふりの分の余白を残した。`scripts/tests/test_chat_header.py` が、2つの大きさで円からはみ出さないことを計算で確かめる。
- **振り返りの記録**（#10359、Dots 作）: 五戒を振り返った日、善行、瞑想の日数・分・連続日数を、端末の記録だけから数える。今日の入力を先に見せ、記録が1日もないうちは出さない。
- **撮影**: `scripts/capture-offline-screens.sh ja,en` が Release 版の11画面を新しいシミュレーターで撮る。会話のサーバーには送らず、購入も共有もしない。途中で落ちても、それまでの画面と落ちた行番号を残す。安全の確認は Dots が足した。

## 同意の画面と計測の整理（2026-12-24 追記）

- 同意の画面は、何を、どこへ送り、何を保存するかを同意ボタンの前に残し、細かい説明だけを「くわしく見る」に折りたたむ。日本語の見出しは「AIと話す前に」。
- 研究への任意の協力も、要点を見せたまま、詳しい項目とやめ方を折りたたむ。
- 広告の計測 SDK（Singular）と、RevenueCat への端末IDの受け渡しを外す。Singular は鍵がなく起動していなかった。
- `PrivacyInfo.xcprivacy` を [App Store の回答案](../../app-store/1.12.9-privacy.md) と同じ内容にする。
