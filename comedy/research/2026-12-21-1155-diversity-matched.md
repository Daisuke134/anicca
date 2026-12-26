# 文体と表現多様性を分離する2×2学習候補 — 2026-12-21
PARTIAL / NO PROMOTION / publish OFF.

前回 #10181 は文体均衡とユニークな教師回答の増加が交絡していた。今回同じ12学習文脈の意味核ごとに3つのオリジナル言い換えを作成し、反復/多様 × 役割相関/要因均衡の4条件を生成した。多様条件の二群は同一順序の48意味核を共有する。役割あたり24行。文体の総露出と文字数を各多様性水準内で固定。仮説：モデルの退化改善が文体と多様性のどちらに由来するか、交互作用を含め検証できる。今回実行したのは下記JS生成とデータ整合性確認のみ。

```json
{
  "metrics": {
    "repeat_confounded": {
      "n": 48,
      "unique_targets": 12,
      "unique_cores": 12,
      "chars": 1024,
      "joint": {
        "boke": {
          "10": 24
        },
        "tsukkomi": {
          "01": 24
        }
      },
      "style_only_oracle_accuracy": 1
    },
    "repeat_factorial": {
      "n": 48,
      "unique_targets": 48,
      "unique_cores": 12,
      "chars": 1024,
      "joint": {
        "boke": {
          "10": 6,
          "11": 6,
          "00": 6,
          "01": 6
        },
        "tsukkomi": {
          "10": 6,
          "11": 6,
          "00": 6,
          "01": 6
        }
      },
      "style_only_oracle_accuracy": 0.5
    },
    "diverse_confounded": {
      "n": 48,
      "unique_targets": 48,
      "unique_cores": 48,
      "chars": 1030,
      "joint": {
        "boke": {
          "10": 24
        },
        "tsukkomi": {
          "01": 24
        }
      },
      "style_only_oracle_accuracy": 1
    },
    "diverse_factorial": {
      "n": 48,
      "unique_targets": 48,
      "unique_cores": 48,
      "chars": 1030,
      "joint": {
        "boke": {
          "10": 6,
          "11": 6,
          "00": 6,
          "01": 6
        },
        "tsukkomi": {
          "10": 6,
          "11": 6,
          "00": 6,
          "01": 6
        }
      },
      "style_only_oracle_accuracy": 0.5
    }
  },
  "checks": {
    "same_context_order": true,
    "same_diverse_core_order": true,
    "same_chars_within_diversity": true,
    "same_unique_diverse_targets": true
  }
}
```

再現: node build.cjs（今回同一build関数を実行、別Nodeプロセス未実施）。学習・自由生成・独立採点・固定舞台回帰・独立holdoutは0/未実施。Macコマンドは月間上限で拒否、ローカル環境はtransformers/tokenizers/llama_cpp不在、HF DNS失敗。追加有料計算0。教師の意味等価性・自然さ未確認、句読点もニュアンスを変える。ユニーク数は表層的で意味多様性と別。学習トークンをTokenizerで検証してから実学習を行う。複数seed、同一ベース、同一更新と予算、未知設定20以上、既存固定舞台、role fidelity・validity・funniness・diversity・NLLを別々に計測。人間/独立judge/笑いを混同しない。学習行は評価禁止。

権利：内部オリジナル合成、正式ライセンス未確定・外部公開OFF。Oogiri builder MITはデータに移転しない（https://github.com/CyberAgentAILab/oogiri-dataset-builder）。Humor-Benchの元データに商用禁止（https://nextml.github.io/caption-contest-data/index.html）。候補基底Qwen2.5-0.5B-Instruct Apache-2.0（https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct）、モデル未ロード。AAAI六軸を既存正本から参照。第三者データ取得なし。研究サイト実パス products/anicca-products/apps/landing/app/research/page.tsx確認、変更なし。

正本Skill v0.11 blob 2241937f20c334db8f95f79a0e1c80dc5817742f。金子・12/6・12/20講評と#10150/#10153に従い二人版、ダイス開始、電話先役、相方のツッコミ、停止、安全例外を保持。候補は一切昇格しない。
