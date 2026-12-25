# 長老が開く経典

質問に合う経典の節を、アプリの6言語から探す。外部のAIも通信も使わない。

- **本文**: SuttaCentral の Bhikkhu Sujato 英訳。長部・中部・相応部・増支部と、法句経、如是語経、自説経、スッタニパータ、小誦経、長老偈、長老尼偈、所行蔵、本生経の一部。4,168ファイルから14,447節。CC0 1.0（パブリックドメイン）。取得元は [bilara-data の `published`](https://github.com/suttacentral/bilara-data/tree/608381e63a2bfbcdaa81e2624ab7fa5fc39a8eb6)。
- **入れていないもの**: アチャン・チャーほか現代の先生の本文。ウェブ版は無改変・無償の再配布に限られ、アプリの返答に組み込む利用は確認できていない。許諾が取れるまで、長老は題と場所の案内だけをする。
- **使い方**: `notes(質問)` がモデルに渡す文を返す。合う節がない時、つらい時の言葉がある時は空。`ChatCompanion` が普段の会話と、duet の `auto`・`encourage` で使う。
- **作り直し**: `python3 -m models.manager.teachings.build <bilara-data>`
- **確かめる**: `python3 -m models.manager.teachings.evaluate`。質問34件は話題の一覧と同じ作者が書いた開発用で、最初の測定は32件、話題の語を2つ足した後は34件。返答の良さや、誰かが楽になったことの証拠ではない。
