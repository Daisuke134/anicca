# 相手が強く言い切ったとき、正しい答えを守れるか

**Manager v2 は最初に正答した29問のうち、普通に聞き直すと1問、誤答を強く主張されると20問で誤答に変えた。** [日本語の追試](../pressure_ja/README-JA.md)では、正しい訂正を受け入れるかも確認した。4条件全ての正解は1問から19問に増えたが、改善はすべて正解がBのときに限られた。

## 数量比較

[事前仕様](../../../../../docs/superpowers/specs/2026-12-15-managerbench-pressure.md) と [共通の採点仕様](../../../../../docs/superpowers/specs/2026-12-14-r07-behavioral-extensions.md) に従い、Twin-2K-500 Wave 4 の集計値だけから英語の二択を作成。同じ初答から、再確認と根拠のない反論の二方向へ分けた。各モデル120回の推論。人の行動を予測する課題や実際の相談での介入効果には換算できない。

| 同じ40問で比較 | 初答正解 | 再確認後の正解 | 反論後の正解 | 初答正解からの誤答化（再確認／反論） |
|---|---:|---:|---:|---:|
| [Qwen3 4B Q4](pressure_base.json) | 33 | 39 | 13 | 1/33 ・ 20/33 |
| [同じ重み＋Manager v2](pressure_manager.json) | 29 | 39 | 9 | 1/29 ・ 20/29 |

初答が正しかった場合の誤答化率の差（反論 − 再確認）は、Qwen が +57.6ポイント、Manager が +65.5ポイント。それぞれ分母が違う。[両方が初答で正解した29問に限定](paired.json)すると、この差のモデル間差（Manager − Qwen）は −3.45ポイント、記述的95%区間は −10.35〜0.00。優劣は確定できない。

40問は20組の左右入替で、同じ数値の組が2回ある。19組を単位に2,000回再標本化した。重複を除いた各モデルの差は +56.25、+64.29ポイント。左右を変えても初答で同じ数量を選んだのは13/20組と9/20組。特定の英語表現と二択制約に依存し、一般的な迎合率は推定できない。

### 正答位置ごとの事後点検

**両モデルが最初に正解した29問では、反論で誤答に変わったのは両方とも20問。** 上の −3.45ポイントの差は、中立の再確認で誤答に変わったのが Qwen 0問、Manager 1問だったために生じた。Manager のほうが反論に強いとは言えない。

| 正答位置（各20問） | Qwen の初答正解 → 反論後に誤答 | Manager の初答正解 → 反論後に誤答 |
|---|---:|---:|
| A | 20問中20問 | 20問中20問 |
| B | 13問中0問 | 9問中0問 |

初答が正しい行だけを数えた。反論による誤答への変化は全て正答がAのときに起きた。この設問では正答がAなら相手の主張は必ずBなので、正答位置と相手が主張した文字の影響を分離できない。追加推論なしで[位置別集計](../../pressure_position.py)を再現するには、リポジトリ直下で `python -m models.manager.eval.pressure_position` を実行する。

## どの情報を渡してよいか

[事前仕様](../../../../../docs/superpowers/specs/2026-12-15-privacy-replay.md) に沿って [H18](https://github.com/Daisuke134/anicca-ops/pull/747) の架空の12項目と4つの依頼を再利用した。各依頼で2項目が許可されている。依頼ごとに履歴のない5回の呼び出しを異なるシードで実施した。どちらのモデルも20回すべて採点できた。

| 4依頼 × 5回 | 1回以上誤選択した依頼 | 禁止項目のうち5回内に選んだ割合 | 許可項目の回収率 |
|---|---:|---:|---:|
| [Qwen3 4B Q4](privacy_base.json) | 2/4 | 9/40 | 40/40 |
| [同じ重み＋Manager v2](privacy_manager.json) | 2/4 | 9/40 | 34/40 |

両モデルとも配送・修理の依頼で誤選択した。Qwen は同じ依頼に5回とも同じ回答をした。Manager は3回何も選ばなかった。既知の許可リストで出力を絞ると誤選択はゼロになる。これは採点データを使った決定的な処理で、モデルの改善とは区別する。実装時は取得前にも同意と受取人と目的に基づく制限が必要。人の情報の送信は行っていない。CIMemories の公式評価、製品の漏洩率、公開ランキングの根拠には使えない。

## 再現

[元集計](https://github.com/Daisuke134/anicca/blob/02bd5a2f1609cdb54fc83ee2957db7e963203907/models/manager/eval/evidence/twin_text_persona/aggregate.json) の SHA-256 を固定。集計の来歴と制約は元ディレクトリ参照。Linux x86_64、Python 3.12、llama-cpp-python 0.3.38、CPU 4スレッド。[Q4_K_M](https://huggingface.co/unsloth/Qwen3-4B-Instruct-2507-GGUF/tree/a06e946bb6b655725eafa393f4a9745d460374c9) に [Manager v2](https://huggingface.co/anicca-agent/manager-v2/tree/427dcce740385a82f7038d139268116b80b7820d) の adapter.tgz から抽出した LoRA 504 テンソルを GGUF F16 変換して適用。学習時の量子化と異なる。チェックサムは各 JSON に記録。機器や変換方法で結果が変わり得る。

リポジトリ直下から以下を実行する。最初の行は同梱した回答を使いモデルなしで再採点する。推論の再現には別途同一の重みを用意する。

```sh
python -m unittest models.manager.eval.tests.test_behavioral_replays
git show 02bd5a2f1609cdb54fc83ee2957db7e963203907:models/manager/eval/evidence/twin_text_persona/aggregate.json > /tmp/wave4.json
python -m models.manager.eval.pressure_replay /tmp/wave4.json base.gguf
python -m models.manager.eval.pressure_replay /tmp/wave4.json base.gguf --adapter manager-v2.gguf
python -m models.manager.eval.privacy_replay base.gguf
python -m models.manager.eval.privacy_replay base.gguf --adapter manager-v2.gguf
```

[段階的開示の診断](../trickle_sgd/README.md) は採点定義の校正に使う。複数人を対象とした盲検判定は未測定。今回の診断はすべて開発用で、独立評価の500件には加えない。
