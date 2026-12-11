# iOS 撮影の終了判定

[anicca-ops #1818](https://github.com/Daisuke134/anicca-ops/issues/1818) の撮影ジョブを修正する。Maestro の終了コードをジョブに返し、途中で失敗した場合も動画を閉じてログとスクリーンショットをアップロードする。

同じシェル手順で Maestro の終了コードが 0 と非ゼロの場合を試し、ジョブの終了判定と保存物を確認する。撮影アーティファクトは [#1758](https://github.com/Daisuke134/anicca-ops/issues/1758) の審査候補を照合する資料として扱う。
