# 大喜利 回答プロンプト — 半分の長さ・1行15字（2026-11-23）

正本の回答生成プロンプト。旧版は比較用にそのまま残す。舞台台本ではなく、大喜利ベンチの**回答生成**指示。

## 新版（採用）

```text
答えだけ15字。
{topic}
```

- 1行・15字前後。説明、前置き、候補の列挙をさせない。
- 旧版の 37 文字（`{topic}` を含む）から 16 文字。**43%**。
- 実測の回答平均は 26.5 字 → 15.0 字。詳細は [`../research/2026-11-23-ogiri-half-length.md`](../research/2026-11-23-ogiri-half-length.md)。

## 旧版（比較用・削除しない）

```text
大喜利のお題に一言でボケて答えてください。
お題: {topic}
回答:
```

## 適用箇所

- `models/manager/api/bench/run_bench.py` の `OGIRI_ANSWER_PROMPT`（旧版は `OGIRI_ANSWER_PROMPT_V1`）。
- 計測：`comedy/benchmarks/measure_ogiri_prompt.py` と `comedy/benchmarks/ogiri-prompt-variants.json`。

## 限界

- 文字数・形式の指示であり、面白さの保証ではない。15字を超える出力は形式ゲートで検出する。
- モデルは指示を無視することがある。実測は同一モデル・同一お題・同一温度のテキスト生成に限る。
- 人間の笑い、勝率、音声の速さは、実際の審査員・音声実行なしには `not measured`。
