# R-12　公開開発データで選択履歴のみの予測を測る

[ロードマップ](2026-12-10-anicca-7pillar-architecture-and-roadmap.md) の OSim の評価に、回答の繰り返しと頻度だけでどの程度予測できるかを測る比較対象を置く。学習・重み取得・介入配信・公式評価は行わない。

- [Psych-201-discrete](https://huggingface.co/datasets/marcelbinz/Psych-201-discrete/tree/060062064d00766ea0b5666c73268329d0f556b6/data) の公開 train だけを使う。[Psych-101](https://huggingface.co/datasets/marcelbinz/Psych-101/tree/611565c66395e2787cd7e3305149bb75dc138024) の訓練分割にある研究群および除外指定を含む研究群をすべて除き、選択を隠した全文が一意の各群先頭6件を指紋順に前半・後半に分ける。両データセットは Apache-2.0。本文と識別子、選択トークン列は保存・出力しない。
- [固定のトークナイザー](https://huggingface.co/cmu-lti/osim-8b-mid/tree/af9ef0347ede45b6ce0cfcf3851ea37da861bb13) で先頭1,024トークンに含まれる選択を正解を見る前に採点する。下敷きは既出全トークンの経験頻度に語彙151,936の一様分布1回分を加える。直前の選択への点質量と下敷きを等分する予測、過去の選択の経験頻度に下敷き1回分を加える予測の自然対数損失を比較する。各例の最初は下敷きだけを使う。
- 各標本について採点された入力・選択位置の指紋と、研究群単位の件数・平均損失のみを出す。固定した出所の不一致や欠損、選択不足を検出したら停止する。別標本にまたがる研究群の重複を独立な繰り返しと扱わない。参加者単位の独立性や介入効果を意味しない。
- [公開用の標準 Ubuntu CPU での一回の計測](https://github.com/Daisuke134/anicca/actions/runs/52510163098/job/162453649478) は 57 群、2 標本各 171 例、計 8,274 選択位置。手動で再現する。鍵・個人情報・クラウド課金設定を入力しない。再現は Python 3.12 で `python -B models/manager/eval/psych201_development.py`。curl、pyarrow 26.0.1、tokenizers 0.23.3 を使用する。自動実行の設定は置かない。
