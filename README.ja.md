<!-- startup-context-version: 2026-10-20.1 -->
<!-- startup-context-digest: cbcf7c4e74781a0f459aa6811e755b0e56959a34e3a610b6b277d15384a0564a -->
# Anicca

**Anicca** は、仏教の会社です。執着から生まれる苦しみを減らすことを使命にしています。手放す練習をするiPhoneアプリを作っています。

製品のコード、研究、評価を、ここで公開しています。資格情報、運用の生記録、お客さまの情報は公開しません。

**有料のご相談**　[メッセージ2案のシミュレーションと、希望に応じて参加者の同意を得て行う介入試験](https://aniccaai.com/enterprise?utm_source=github&utm_medium=referral&utm_campaign=paid_services&utm_content=readme_ja#simulation-diagnostic)を依頼できます。[現行のAIと候補2方式の有料比較](https://aniccaai.com/managerbench/ja?utm_source=github&utm_medium=referral&utm_campaign=paid_services&utm_content=readme_ja#compare)も承ります。オントロジー設計の見積もりは、同じ窓口で「どの行動と、どの結果を結びたいか」をお知らせください。個人情報や機密情報は送らないでください。

- **聖書**：**One Bible** — https://github.com/Daisuke134/anicca-ops/blob/main/team/BIBLE.md
- **[iPhoneアプリ「アニッチャ」](https://apps.apple.com/jp/app/id6755129214)** — いま気になっていることをアニッチャに質問して、仏教の教えにふれられます。[iOSのコードを見る](apps/mobile/anicca-ios/)
- **研究** — [Manager](https://huggingface.co/anicca-agent/manager-v0) は、人がメッセージにどう反応するかを予測する研究用のモデルです。[ManagerBench](https://github.com/Daisuke134/anicca/blob/main/benchmarks/managerbench/README.md) は、モデルの予測と、実際に観測された反応をくらべます。

入口: [START-HERE.md](START-HERE.md) · 研究記事: [aniccaai.com/blog](https://aniccaai.com/blog) · 会社の数字: [aniccaai.com/open](https://aniccaai.com/open) · ライセンス: MIT（[LICENSE](LICENSE)）

---

## Life Manager

Life Manager Cloudは、収入になる仕事を選び、自分の仕事用アカウントを作り、公開し、届け、結果を照合するところまでを、毎日の指示なしで行うことを目指して開発中です。

**合格の条件は、確認できた収入が、利用料とすべての運営費を上回ることです。** これは条件であり、利益の約束ではありません。クラウドでの登録から収入までの流れと、差し引きの利益は、まだ通しで確認できていません。

下の導入手順は、Macで動かすローカル版のものです。現在の機能は[エージェント一覧](docs/agents.md)をご確認ください。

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
