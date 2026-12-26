# 長老が開く経典

質問に合う経典の節を、アプリの6言語から探す。外部のAIも通信も使わない。

- **本文**: SuttaCentral の Bhikkhu Sujato 英訳。長部・中部・相応部・増支部と、法句経、如是語経、自説経、スッタニパータ、小誦経、長老偈、長老尼偈、所行蔵、本生経の一部。4,168ファイルから14,447節。CC0 1.0（パブリックドメイン）。取得元は [bilara-data の `published`](https://github.com/suttacentral/bilara-data/tree/608381e63a2bfbcdaa81e2624ab7fa5fc39a8eb6)。
- **訳者の希望**: 訳者は、この訳を[AIの訓練、AIの開発、AIを使った技術に使わないでほしい](https://github.com/suttacentral/bilara-data/blob/published/_publication.json)と求めている。CC0 なので法律上は使えるが、返事を決めるまで本番には入れず、訓練にも使わない。
- **入れていないもの**: アチャン・チャーほか現代の先生の本文。ウェブ版は無改変・無償の再配布に限られ、アプリの返答に組み込む利用は確認できていない。許諾が取れるまで、長老は題と場所の案内だけをする。
- **使い方**: `notes(質問)` がモデルに渡す文を返す。合う節がない時、つらい時の言葉がある時は空。`ChatCompanion` が普段の会話と、duet の `auto`・`encourage` で使う。
- **作り直し**: `python3 -m models.manager.teachings.build <bilara-data>`
- **確かめる**: `python3 -m models.manager.teachings.evaluate`。質問34件は話題の一覧と同じ作者が書いた開発用で、最初の測定は32件、話題の語を2つ足した後は34件。返答の良さや、誰かが楽になったことの証拠ではない。

## 全部の媒体で、同じ日に同じ教え

`python3 -m models.manager.teachings.today --date 2026-12-28 --lang ja` が、その日の教え、経典の場所、今日の練習、元の節、媒体ごとの組み立て方を返す。

- 言葉はアプリの `daily-words.json` をそのまま使う。別の名言集を増やさない。
- 1週間は1つのテーマ、1日は1つの教え。言語が違っても `teaching_id` は同じ。気がかり5つの35の教えを、5週間で一巡する。
- 投稿を予約する前に `problems({'teaching_id', 'lang', 'text'})` を見る。教えの番号がない、経典の場所が見えない、意訳をブッダの発言として書いた投稿を見つける。
- 形、写真、書体、投稿時刻は、これまでどおり各アカウントの担当が決める。本人が出る動画は対象外。
- まだどの投稿ツールにもつないでいない。アプリの通知も、本人が選んだ気がかりを優先し、この日付の表には合わせていない。

## 長老が話す短い動画

`elder_clip/` が、台本（`lines.json`）から1080×1920の動画を作る。

1. `python3 elder_clip/voice.py OUT kurabe kurabe_en`：声を作る。名前の最後が `_en` なら英語。
2. `node elder_clip/render.js OUT kurabe`：絵と声を一本にする。

声は `voices/ja.flac` と `voices/en.flac`（2026-12-25 に成田さんが選んだ「マスコットB」）。Qwen3-TTS で文章の説明から作った、実在しない声。`voices/reserve-monk-ja.flac` は予備の老僧。AIで作ったことは、動画の画面ではなく投稿の説明文に書く。アプリと、これから作る動画の声は、最初の老僧。`elder_clip/app_voice.py` が作る（日本語は VOICEVOX:麒ヶ島宗麟、英語は `voices/app-en.flac`）。
