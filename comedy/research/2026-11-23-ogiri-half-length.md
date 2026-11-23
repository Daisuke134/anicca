# 大喜利プロンプト半減 — 旧/新の同一お題テキスト計測（2026-11-23）

## 結論

- 回答指示は **37 字 → 16 字（43%）**。`{topic}` を含むテンプレート同士の比較。
- 実測の回答平均は **26.5 字 → 15.0 字**。目標の「1行・15字前後」に一致。
- 形式ゲートは新回答 **6/6 PASS**（`max_chars=20`、`max_questions=0`）。
- **勝率・面白さ・人間の笑いは `not measured`**。実審査員がいないため。
- p50 は同一モデル・同一条件の API 往復で測定したが、新の方が遅い結果（1102.8 ms → 1744.2 ms）。サンプル6件、429再試行の影響があり、「速くなった」とは言わない。

## 対象プロンプト

旧版は `models/manager/api/bench/run_bench.py` の大喜利ベンチ（`COMEDY_PROMPTS` 3題）で使われていた回答プロンプト。旧版は削除せず `OGIRI_ANSWER_PROMPT_V1` として保持した。

| | プロンプト |
|---|---|
| 旧 | `大喜利のお題に一言でボケて答えてください。\nお題: {topic}\n回答:` |
| 新 | `答えだけ15字。\n{topic}` |

- 旧: 37字（`{topic}` を1つのプレースホルダとして数える）
- 新: 16字
- 比率: **0.432**

正本: [`comedy/prompts/OGIRI-ANSWER.md`](../prompts/OGIRI-ANSWER.md)、機械可読設定: [`comedy/benchmarks/ogiri-prompt-variants.json`](../benchmarks/ogiri-prompt-variants.json)。

## 方法

- お題は旧プロンプトと同じ3題を両方に使用。
  1. `AIが絶対に言わないセリフを言ってください`
  2. `世界一使えないカーナビ、なんて言う？`
  3. `100年後のコンビニ、店員の一言`
- モデル: `gemini-3.1-flash-lite`（`modelVersion` はAPI応答で確認）。
- 条件: テキスト、temperature 0.7、`maxOutputTokens=256`、`thinkingBudget=0`。旧・新とも同一。
- 各お題2回、合計6回答ずつ（12回答）。
- これは**同一モデル内の旧/新プロンプト比較**。2026-11-17のGPT/Claude/Grok結果とは混ぜない。
- 生成は本worktree内の一時ファイルで行い、回答・レイテンシ・`responseId` を `comedy/benchmarks/runs/` に保存した。APIキーは環境変数からのみ読み、保存・表示していない。

## 結果

| 指標 | 旧 | 新 | 備考 |
|---|---:|---:|---|
| プロンプト文字数（テンプレート） | 37 | 16 | **43%** |
| お題込み平均プロンプト文字数 | 48.33 | 27.33 | お題の長さに依存 |
| 回答平均文字数 | 26.5 | 15.0 | 57% |
| p50 レイテンシ (ms) | 1102.8 | 1744.2 | 成功したHTTP往復のみ。小標本 |
| 勝率 | — | — | **not measured**（実審査員なし） |
| 面白さ | — | — | **NOT_MEASURED** |

### 回答ごとの文字数

- 旧: 32, 20, 27, 28, 27, 25（平均 26.5）
- 新: 17, 17, 19, 10, 13, 14（平均 15.0）

旧回答の6件中2件は `回答:` や `お題:` をそのまま返した。これは実際の旧プロンプト下の挙動であり、そのまま記録した。新回答に前置き・説明の混入は0件。

### レイテンシの限界

- 6件ずつの中央値であり、429/503 の再試行待ちは計測から除外した。成功した呼び出しだけでもレイテンシの分散が大きい。
- したがって「新の方が速い」という結論は出さない。プロンプトを短くしたこと自体の速度効果は、より大きな同一条件の標本で再計測する必要がある。

## 実行コマンドと結果

```bash
python3 comedy/benchmarks/measure_ogiri_prompt.py \
  --config comedy/benchmarks/ogiri-prompt-variants.json \
  --responses comedy/benchmarks/runs/2026-11-23-ogiri-half-length-old.jsonl \
              comedy/benchmarks/runs/2026-11-23-ogiri-half-length-new.jsonl \
  --output comedy/benchmarks/runs/2026-11-23-ogiri-half-length-metrics.json
```

出力（最終行）:

```text
avg_chars 26.5->15 | prompt_chars 37->16 (43%) | p50_ms 1102.8->1744.2 | win_rate not measured
```

形式ゲート:

```bash
python3 comedy/benchmarks/validate_run.py \
  --tasks comedy/benchmarks/runs/2026-11-23-ogiri-half-length-tasks.jsonl \
  --responses comedy/benchmarks/runs/2026-11-23-ogiri-half-length-new.jsonl \
  --output comedy/benchmarks/runs/2026-11-23-ogiri-half-length-format.json --strict
```

結果: `passed=3 failed=0 missing=0` が2グループ、合計 **6/6 PASS**、終了コード0。

## テスト

- `python3 comedy/benchmarks/test_measure_ogiri_prompt.py` → **6/6 PASS**
- `python3 comedy/benchmarks/validate_run.py ... --strict` → **6/6 PASS**

## ファイル

- `comedy/prompts/OGIRI-ANSWER.md` — 新旧プロンプトの正本
- `comedy/benchmarks/ogiri-prompt-variants.json` — テンプレートとお題
- `comedy/benchmarks/measure_ogiri_prompt.py` — オフライン計測
- `comedy/benchmarks/test_measure_ogiri_prompt.py` — 単体テスト
- `comedy/benchmarks/runs/2026-11-23-ogiri-half-length-tasks.jsonl`
- `comedy/benchmarks/runs/2026-11-23-ogiri-half-length-old.jsonl`
- `comedy/benchmarks/runs/2026-11-23-ogiri-half-length-new.jsonl`
- `comedy/benchmarks/runs/2026-11-23-ogiri-half-length-format.json`
- `comedy/benchmarks/runs/2026-11-23-ogiri-half-length-metrics.json`
- `models/manager/api/bench/run_bench.py` — 新プロンプトを既定、旧版を定数として保持
- `models/manager/api/client_example.py` — 新プロンプトの例

## していないこと

- 人間の審査員による勝率・面白さの採点
- 実機Voice・観客の笑い・会場での聞こえ方
- GPT/Claude/Grokとの横比較
- X・大喜利サイトへの投稿、自動応募、自動返信
- 新プロンプトが常に15字を守るという保証（モデルは指示を無視し得る。形式ゲートは20字超をFAILにする）
