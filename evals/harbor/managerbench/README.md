# ManagerBench synthetic evidence and handoff tasks

Three public development fixtures exercise the [evidence and handoff rules](https://github.com/Daisuke134/anicca-ops/issues/2963) in a single-ticket format. The [two-ticket reference](https://github.com/Daisuke134/anicca-ops/pull/3335) also checks scope, action and blocker. These three tasks only check state, evidence IDs and next owner. They contain no user records or private test cases.

Each neutral task ID has the same instruction. The solver sees the synthetic ledger in the image. Solutions and verifiers stay outside it. A verdict earns 1 only for the correct state, owner and exact set of supporting event IDs, in any order. Missing, duplicate, extra, unrelated or wrong-commit citations earn 0, as do absent or malformed verdicts. The verifier uses a fixed reference independent of the writable workspace.

## Verification

Run `bash evals/harbor/managerbench/verify_local.sh` with Python 3.11+ to check configuration, common instructions, oracle and empty submissions, and adversarial edits in temporary directories. These are local shell checks only.

The [Harbor v0.31.0 task configuration](https://github.com/harbor-framework/harbor/blob/v0.31.0/src/harbor/models/task/config.py) uses schema 1.4. The [official example](https://github.com/harbor-framework/harbor/tree/v0.31.0/examples/tasks/hello-alpine) illustrates the task directory structure. With Harbor and Docker available, run each task separately from this directory.

```sh
for task in task-*; do
  harbor run -p "$task" -a oracle
  harbor run -p "$task" -a nop
done
```

Expected rewards are 1 for the oracle and 0 for nop. Record actual Harbor runs separately. The local checks establish neither model performance nor benchmark submission.
