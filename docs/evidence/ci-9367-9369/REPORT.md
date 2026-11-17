# PR #9367 / #9369 CI修正引き渡し — 2026-11-17

指定 branch: codex/ci-9367-9369。pushなし。再開時に #9367 修正は既にHEADに存在したため重複実装せず保持した。

## #9367

Run: https://github.com/Daisuke134/anicca/actions/runs/43752394966
失敗step: Run unit tests (unsigned)。アプリbuild後、実Keychainテストが失敗。

```text
KeychainService.swift:19: error: -[aniccaiosTests.AppleAuthenticationTests testKeychainReplacesAndDeletesCredentialData] : failed: caught error: "Error Domain=NSOSStatusErrorDomain Code=-34018 "(null)""
Test Case '-[aniccaiosTests.AppleAuthenticationTests testKeychainReplacesAndDeletesCredentialData]' failed (7.888 seconds).
```

原因: CODE_SIGNING_ALLOWED=NO のテストホストでKeychainアクセスに必要な署名・entitlementがない。修正はシミュレーターテストをローカルad-hoc署名にする。device build、テスト選択、失敗exit伝播は維持。テストには最初のsaveのreadback assertionを追加。アプリ本体の動作変更なし。

適用commit: `052411b713c2de728b97cb4c721712c5df5ececd` のみ。
Museの codex/app-gates-2 checkoutで未適用の場合:

```sh
git cherry-pick 052411b713c2de728b97cb4c721712c5df5ececd
```

このcommitが既に祖先なら再適用不要。

## #9369

Run: https://github.com/Daisuke134/anicca/actions/runs/43753958986
失敗step: Build app (unsigned)。#9367とは異なるコンパイルエラー。

```text
WidgetConfiguration.swift:39:6: error: no exact matches in call to initializer
AniccaWidget.swift:105:25: error: initializer 'init(intent:label:)' is not available due to missing import of defining module '_AppIntents_SwiftUI'
AniccaWidgetBundle.swift:9:40: error: static method 'buildBlock' requires that 'AniccaWidgetControl' conform to 'Widget'
AniccaWidgetBundle.swift:6:27: error: function declares an opaque return type 'some Widget', but the return statements in its body do not have matching underlying types
```

既存の修正commit `5e8f3a2554a7ffff42023a11883e7010de068c92` を同梱 `9369-widget-fix.patch` として保存。
動的Stringの既定値をdefaultResultへ移動、AppIntents import追加、Widgetではない未実装サンプルtimer controlをbundleから削除し、iOS17可用性returnとiOS16 fallbackを整理。削除するtimer performはコメントと.resultのみで実機能未実装。Live Activityと既存widget設定を維持するビルド修正。CIは変更しない。

適用は次のどちらか一方のみ。#9367のcommitをこのPRに適用する必要は今回のログからは認められない。

```sh
# codex/widget-gate-fix checkoutで、commitが利用可能なら:
git cherry-pick 5e8f3a2554a7ffff42023a11883e7010de068c92
# または同じcheckoutで、今回のworktreeに保存したpatchを使用:
git am /home/hatch/workspace/anicca-wt-ci-9367-9369/docs/evidence/ci-9367-9369/9369-widget-fix.patch
```

検証済みpatch base: `538b7c3158b0e5bc423591016ae0e2e57b04a86c`。既に修正適用済みなら再適用不要。

## 今回の検証と制約

- gh run list と gh run view --log-failed を両head branch / 両runに実行し上記診断を再取得。
- 一時GIT_INDEX_FILEへ#9369 baseをread-treeし、git apply --cached --check / --cached を実行。write-treeが5e8f3a2のtreeと完全一致。
- 現在のworkflowをPyYAMLでparseし全run stepをbash -nで確認: PASS。
- git diff --check: PASS。
- Linux VMのためXcode build / XCTestは実行不能。Actionsログ分析と修正commitが証拠であり、CI成功は未確認。Museが各PRに適用してmacOS Actionsを再実行し、buildとunit testsの成功を確認する必要がある。
- patch内の過去のテスト結果は元commitの履歴であり、今回再実行した結果ではない。
- 使用手順: /home/hatch/.agents/skills/{using-superpowers,systematic-debugging,verification-before-completion}/SKILL.md。Astra Advisorは未提供。
- ローカル文書はLife Manager originとpushを要求するが、今回の明示assignmentはanicca/current branch/commit-onlyを指定するため後者を優先。
- 全文ログは資格情報の混入防止のためcommitせず、必要な診断のみ記載。worktreeは引き渡しのため保持。
