<!-- startup-context-version: 2026-10-20.1 -->
<!-- startup-context-digest: cbcf7c4e74781a0f459aa6811e755b0e56959a34e3a610b6b277d15384a0564a -->
# Anicca

このリポジトリは、苦しみを終わらせるための行動介入に取り組む、オープンな会社 **Anicca** の公開旗艦です。開けるものは全てここに置きます（製品のコード、研究、評価）。資格情報、運用の生記録、顧客の情報はこのリポジトリには置かず、別の非公開の運用リポに置きます。

**有料のご相談**　[メッセージ2案のシミュレーションと、希望に応じて参加者の同意を得て行う介入試験](https://aniccaai.com/enterprise?utm_source=github&utm_medium=referral&utm_campaign=paid_services&utm_content=readme_ja#simulation-diagnostic)を依頼できます。[現行のAIと候補2方式の有料比較](https://aniccaai.com/managerbench/ja?utm_source=github&utm_medium=referral&utm_campaign=paid_services&utm_content=readme_ja#compare)も承ります。オントロジー設計の見積もりは、同じ窓口で「どの行動と、どの結果を結びたいか」をお知らせください。個人情報や機密情報は送らないでください。

- 聖書: **One Bible** — https://github.com/Daisuke134/anicca-ops/blob/main/team/BIBLE.md
- 会社: Anicca（行動のOpenAI）
- モデル: **Manager**（通知や返信、提出物などの刺激に対して人がどう反応するかを学び、人が本当に欲しい反応が最大になる入力を選ぶモデル）https://huggingface.co/anicca-agent/manager-v0
- 評価: **ManagerBench**（AI が「人が欲しいもの」を作れたかどうかを測る、1つのベンチマーク。ケースは「状況 → AI が作ったもの（刺激） → 人の実測の反応」の形）https://github.com/Daisuke134/anicca/blob/main/benchmarks/managerbench/README.md
- 製品（旗艦）: **Anicca**（アファメーションとナッジのアプリ。iOS のコードは `apps/`）https://apps.apple.com/us/app/daily-affirmations-anicca/id6755129214
- 多くのプロダクト、一つのエンジン: iOSアプリ6本、Capafy、各プラットフォームでのサービス、データ販売、受託。すべて Manager + ManagerBench + データフライホイールで動く。目標は App Store を含むすべてのプラットフォームで独占を取り、企業・政府・エージェント・消費者のすべてに売ること。無人で仕事を回す **Life Manager**（下記）は会社の本体ではない。

入口: [START-HERE.md](START-HERE.md) · 研究記事: [aniccaai.com/blog](https://aniccaai.com/blog) · 会社の数字: [aniccaai.com/open](https://aniccaai.com/open) · ライセンス: MIT（[LICENSE](LICENSE)）

---

## Local Life Manager

**AIエージェントが事業をゼロから作り、人の継続介入なしで運営する。オープンソースのmoney printerです。**

利用する事業のアカウントを接続すると、エージェント自身が機会を探し、事業をゼロから立ち上げ、商品・サービスを販売し、日々の運営で収益を生み出す設計です。

> **初期開発中：** 事業の自律運営と確認済みの利益は目標であり、まだ実証されていません。現在の機能は[エージェント一覧](docs/agents.md)をご確認ください。

[English](README.md) · [導入ガイド](docs/getting-started.md) · [エージェント一覧](docs/agents.md)

## 事業と収益モデル

| 事業 | 収益モデル |
|---|---|
| 契約仕事 | ココナラ・Lancers・CrowdWorks・Mercorの有料案件。 |
| モバイルアプリ | アプリ販売・サブスクリプション。 |
| アフィリエイト・CPA | 紹介料や、登録・購入などの成果報酬。 |
| 執筆 | 有料記事・ニュースレター・執筆受託。 |
| デジタル商品 | プロンプト・電子書籍・LINEスタンプの販売。 |
| AIサービス | AIスキル・サブスクリプション・APIの販売。 |
| 投資 | 設定した株式売買戦略。 |

## 基本の要件

- **ChatGPT Plus以上。** ChatGPTでログインします。別途OpenAI APIキーは不要です。
- **スリープしないMac、インターネット接続、12 GiB以上の空き容量。** 常時稼働にはMac miniが便利です。

利用する事業に応じて各サービスのアカウントを接続してください。サービスによって追加料金がかかります。

## インストール

ターミナルで実行します。

```bash
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Daisuke134/life-manager/main/scripts/bootstrap.sh)" life-manager local
```

公式CodexログインでChatGPTアカウントにログインします。その後、導入ガイドに沿って利用する事業のアカウントを設定します。Dockerは不要です。

[導入手順、Macのスリープ防止、エージェント状態の確認 →](docs/getting-started.md)

- [不具合を報告する](https://github.com/Daisuke134/life-manager/issues)
- **ライセンス：** [MIT](LICENSE)
