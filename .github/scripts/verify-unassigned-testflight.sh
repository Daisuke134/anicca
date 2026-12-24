#!/bin/bash
# A retry may only recover one unassigned internal job. An absent field is not proof.
set -euo pipefail
[[ "$BUILD_NUMBER" == 202612232045 && "$GITHUB_RUN_ATTEMPT" == 2 ]] || exit 1
repo="repos/$GITHUB_REPOSITORY"
previous=$(gh api "$repo/actions/runs/$GITHUB_RUN_ID/attempts/1/jobs" |
  jq -er --argjson run "$GITHUB_RUN_ID" --arg sha "$GITHUB_SHA" --arg tag "${GITHUB_REF#refs/tags/}" \
    --arg checks "https://api.github.com/$repo/check-runs/" '
    select(.total_count == 1 and (.jobs | length) == 1) | .jobs[0] |
    select(.run_id == $run and .run_attempt == 1 and .head_sha == $sha and .head_branch == $tag and
           .name == "publish_testflight" and .labels == ["macos-15-intel"] and
           .status == "completed" and .conclusion == "cancelled" and .steps == [] and
           .runner_id == 0 and .runner_name == "" and .runner_group_id == 0 and .runner_group_name == "" and
           .check_run_url == ($checks + (.id | tostring))) | .id')
[[ "$previous" =~ ^[1-9][0-9]*$ ]] || exit 1
gh api "$repo/check-runs/$previous/annotations" |
  jq -e 'length == 1 and .[0].annotation_level == "failure" and
         .[0].message == "The job was not acquired by Runner of type hosted even after multiple attempts"' >/dev/null
