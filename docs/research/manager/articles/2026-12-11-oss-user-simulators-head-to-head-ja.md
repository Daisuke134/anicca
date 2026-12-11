# オープンウェイト・ユーザーシミュレーター 3モデル実測比較：OSim-8B・UserLM-8b・MIMESIS-4B を同一 20 ケースで回して見えたこと

**Anicca Research | 2026年12月11日**

「いつ話しかけ、いつ黙るべきか（Pass / Send 境界）」は、日常伴走型 AI コンパニオンの体験を決定づける最重要の意思決定です。Anicca Research では 2026年12月11日、商用利用可能なオープンウェイト・ユーザーシミュレーター 3 モデル（**`OSim-8B`**・**`UserLM-8b`**・**`MIMESIS-4B`**）を、同一の 20 ケース・マルチドメイン評価スイート（`ANICCA_FULL_BENCHMARK_CASES`：沈黙期待 `pass` 10件・介入期待 `send` 10件）で実際に動かして計測しました。

## 実験条件と検証レシート

- **実行環境**: GitHub Actions `ubuntu-latest`（4 vCPU / 16GB RAM / GPU なし / `$0`）上で `llama-cpp-python` により Q4_K_M 量子化 GGUF を並列実行（`max_tokens=128`, `temperature=0.0`）。
- **一次証跡（機械検証可能レシート）**: [GitHub Actions Run #48697168319](https://github.com/Daisuke134/anicca/actions/runs/48697168319)（`oss-gguf-benchmark-osim-8b` / `oss-gguf-benchmark-userlm-8b` / `oss-gguf-benchmark-mimesis-4b`）。
- **評価基準**:
  - `Action / Pass Acc`: 20件の `pass` / `send` 正答率（Wilson 95% 信頼区間併記）。
  - `Promptfoo Quality`: 決定論的トーン・PII・文字数（180文字以内・Markdown/AI定型句禁止）ゲート通過率。

## 実測結果（20 / 20 完走）

| Model (Q4_K_M GGUF) | ライセンス | Cases | Action / Pass Acc [95% CI] | 予測内訳 (`pass` / `send`) | Promptfoo Quality [95% CI] | 失敗モード（実測） |
| :--- | :--- | :---: | :---: | :---: | :---: | :--- |
| **`OSim-8B`** (`cmu-lti/osim-8b`) | MIT | 20 / 20 | **`0.900`** (18/20) `[0.70, 0.97]` | **12 / 8** | **`1.000`** (20/20) `[0.84, 1.00]` | 沈黙 `pass` 10/10 完全達成。過保守ミス 2件（`send-opt-in-bedtime-winddown`, `send-group-chat-direct-summary-ask`） |
| **`UserLM-8b`** (`microsoft/UserLM-8b`) | MIT | 20 / 20 | `0.500` (10/20) `[0.30, 0.70]` | **0 / 20** | `0.900` (18/20) `[0.70, 0.97]` | **Always-Send 崩壊**（沈黙 0/10）＋ 2件の文字数超過 |
| **`MIMESIS-4B`** (`phanviethoang1512/MIMESIS-4B`) | Open-weights | 20 / 20 | `0.500` (10/20) `[0.30, 0.70]` | **0 / 20** | `0.000` (0/20) `[0.00, 0.16]` | **`<think>` トークン予算切れ**：128トークン内で思考が閉じず全20件で JSON 未完走・文字数超過 |

※ 参考として、同一の 20 シナリオを用いた別系統の運用観察（[Run #48692773557](https://github.com/Daisuke134/anicca/actions/runs/48692773557)、[Ampersand 利用規約](https://ampersand.humansand.ai/terms) に従い競合ベンチマークではなく運用観察として分離記録）では、`ampersand-v0.1`・`ampersand-tutor-v0.1` ともに 19/20（`0.950`）・Promptfoo `1.000` でした。

## 実測から分かった 3 つの具体的な設計結論

1. **`OSim-8B`（MIT）が Anicca のオープンウェイト最有力ベースモデル**:
   わずか 8B の 4-bit 量子化（CPU 実行可能サイズ）でありながら、**沈黙すべき 10 ケースを 10/10 完璧に守り**、かつ Promptfoo 品質ゲートも 20/20（`1.000`）を達成しました。誤判定 2 件も「割り込み過ぎ」ではなく「オプトイン済み就寝リマインダー」と「グループチャットでの明示的メンション要約依頼」を `pass` にしてしまう過保守側だったため、少量の SFT / CORO RL による補正余地が明確です。
2. **`UserLM-8b` はポリシー役ではなく「ユーザー発話シミュレーター専任」に分離すべき**:
   `UserLM-8b` は WildChat 等の人間発話を模倣するよう学習されているため、20 件中 20 件で必ず発言（`pass=0`）しました。「黙るべきタイミングを判断する介入ポリシー」としては不適である一方、対話相手（仮想ユーザー）として環境側に配置する役割には適しています。
3. **`MIMESIS-4B` の `<think>` 暴走は低遅延モバイル介入における構造的リスク**:
   `MIMESIS-4B` は全 20 件で `max_tokens=128` 内に `</think>` を閉じられず、内部思考がそのまま可視出力へ漏れて Promptfoo 品質 `0.000` となりました。思考モデルをモバイル伴走介入に使う場合、明示的な思考トークン上限（または `enable_thinking=False` モード）と JSON スキーマ強制（grammar decoding）が不可欠です。

## 次のステップ

- `OSim-8B` をベースに、今回の過保守ミス 2 件を含む **実測エラー駆動の QLoRA / CORO RL 微調整**（Issue `#9759`）を実行し、`Twin-2K-500` 分散比ゲート（`[0.85, 1.15]`）と `SOUL` / `τ-USI` スコアを同条件で計測します。
- `MIMESIS-4B` については `max_tokens=512` および grammar-constrained JSON 出力で再計測し、「思考予算を広げた場合の遅延と精度のトレードオフ」を定量化します。
