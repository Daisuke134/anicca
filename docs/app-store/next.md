# 検索語の欄だけの差し替え案

`next/` には、App Store の検索語の欄（`keywords`）だけを入れる。名前、サブタイトル、説明文、画像、更新内容は変えない。2026-12-24 時点では App Store Connect に反映していない。

## 理由

- [Apple の案内](https://developer.apple.com/app-store/search/): 検索語は合計100文字まで。名前、サブタイトル、カテゴリにある語、複数形、他社のアプリ名は入れない。
- [1.12.7](1.12.7/) の日本語は 30/100 文字で、「瞑想」と「仏教」はサブタイトルにもある。新しく拾える語は5語だけだった。[1.12.9 の案](https://github.com/Daisuke134/anicca/pull/10355)も同じ欄のまま。
- 39地域のうち21地域で、名前かサブタイトルとの重なりがある。

## 範囲

アプリが対応する6言語の12地域。ほかの27地域は変えない。

| 言語 | 前 | 後 |
|---|---:|---:|
| 日本語 | 30 | 94 |
| 英語（4地域） | 97 | 100 |
| スペイン語（スペイン / メキシコ） | 90 / 90 | 97 / 99 |
| フランス語（フランス / カナダ） | 88 / 88 | 95 / 97 |
| ドイツ語 | 89 | 99 |
| ポルトガル語（ブラジル / ポルトガル） | 87 / 87 | 95 / 95 |

入れた語は、教え（無常、慈悲、五戒）、人（ブッダ、お坊さん）、いまの気がかり（不安、怒り、後悔、孤独、手放す）。気がかりの5つは 1.12.9 の「毎日のひとこと」の選択肢と同じ。

入れなかった語: `calm` などの他社名、「名言」（経典の引用ではないため）、「座禅」（テーラワーダの実践ではないため）、「うつ」「治療」など効能に見える語。

検索の回数は測れていない。どの語がよく検索されるかは、反映後の順位と表示回数で確かめる。

## 検査

```sh
python3 apps/mobile/anicca-ios/scripts/store_keywords.py docs/app-store/next docs/app-store/1.12.7-info
python3 -m pytest -q apps/mobile/anicca-ios/scripts/tests/test_store_keywords.py
```

`aso_keyword_carry.py`（anicca-ops）は `meditation` や `瞑想` が消えたと知らせる。サブタイトルに残っているので意図どおり。英語の `reflection` は `buddha`、`dharma`、`letting go` に場所を譲った。

## 編集できる時にすぐ入れる手順

[App Store Connect CLI](https://github.com/rorkai/App-Store-Connect-CLI) の `localizations upload` を使う。`next/` のファイルには `keywords` しか入っていないので、ほかの欄は送らない。`VERSION_ID` は、編集できる状態の版の ID。

```sh
python3 apps/mobile/anicca-ios/scripts/store_keywords.py docs/app-store/next docs/app-store/1.12.7-info   # 12地域すべて ok
asc localizations upload --version "VERSION_ID" --path docs/app-store/next --dry-run                       # 12地域、keywords だけが変わる
asc localizations upload --version "VERSION_ID" --path docs/app-store/next
asc localizations list --version "VERSION_ID"                                                              # 読み戻して next/ と比べる
```

`--dry-run` に `keywords` 以外の変更が出たら、入れずに止める。名前かサブタイトルを変えた版では、2つ目の引数をその版の app-info のフォルダに替えて検査し直す。

## 反映と判定

1. App Store Connect の書き手1人が、審査に出す前の下書きで `keywords` だけを上書きし、読み戻す。提出を待たせない。間に合わなければ次の版に入れる。
2. 反映前の基準: 表示 週202回と128回（12/8〜14、12/15〜21）、初回ダウンロード 週4件と3件。
3. 公開後の2週間を同じ集計で比べる。画像や説明文も同時に変わるので、表示回数の差だけで検索語の効果とは言わない。語ごとの順位と合わせて見る。
