#!/usr/bin/env bash
set -euo pipefail

if [[ $# -lt 7 ]]; then
  echo 'Usage: propose_snapshot_pr.sh prefix commit-message title region theme description path...' >&2
  exit 2
fi
prefix=$1; commit_message=$2; title=$3; region=$4; theme=$5; description=$6
shift 6
base=${BASE_BRANCH:?BASE_BRANCH is required}
if [[ ! "$prefix" =~ ^automation/[a-z0-9-]+/$ ]]; then
  echo 'Invalid automation branch prefix' >&2
  exit 2
fi

if ! existing=$(gh api --method GET --paginate "repos/$GITHUB_REPOSITORY/pulls" \
  -f state=open -f base="$base" -F per_page=100 \
  --jq ".[] | select(.head.repo.full_name == \"$GITHUB_REPOSITORY\" and (.head.ref | startswith(\"$prefix\"))) | [.number, .head.ref, .head.sha] | @tsv"); then
  echo 'Unable to check existing data PRs; validated candidate remains in the artifact.' >&2
  exit 1
fi
if [[ "$existing" == *$'\n'* ]]; then
  echo 'Multiple matching data PRs are open; manual review required.' >&2
  exit 1
fi
if [[ -n "$existing" ]]; then
  IFS=$'\t' read -r pr_number branch previous_sha <<< "$existing"
  if [[ "${SOURCE_FAILED:-false}" == 'true' ]]; then
    echo 'A source failed; existing reviewed candidate remains unchanged. Inspect the new artifact.'
    exit 0
  fi
  manual=$(gh api --paginate "repos/$GITHUB_REPOSITORY/pulls/$pr_number/commits" \
    --jq '.[] | select(.commit.author.name != "github-actions[bot]") | .sha')
  if [[ -n "$manual" ]]; then
    echo 'The existing data PR has human commits; candidate retained as artifact for manual reconciliation.' >&2
    exit 1
  fi
else
  branch="$prefix$GITHUB_RUN_ID-$GITHUB_RUN_ATTEMPT"
fi

git config user.name 'github-actions[bot]'
git config user.email '41898282+github-actions[bot]@users.noreply.github.com'
git add -- "$@"
git commit -m "$commit_message"
gh auth setup-git

body="${RUNNER_TEMP:-/tmp}/snapshot-pr-$GITHUB_RUN_ID.md"
printf '%s\n' "$description" > "$body"
if [[ -n "$theme" ]]; then
  analysis=$(node scripts/analysis_review.mjs check "$region" "$theme")
else
  analysis=$(node scripts/analysis_review.mjs check "$region")
fi
if [[ -n "$analysis" ]]; then
  printf '\n## 分析待覆核\n\n%s\n' "$analysis" >> "$body"
fi
if [[ -n "$existing" ]]; then
  # Only machine-owned automation branches are refreshed; the lease rejects concurrent edits.
  git push --force-with-lease="refs/heads/$branch:$previous_sha" origin "HEAD:refs/heads/$branch"
  gh pr edit "$pr_number" --body-file "$body"
  printf 'Updated pending data PR #%s\n' "$pr_number"
else
  git push origin "HEAD:refs/heads/$branch"
  draft_args=()
  if [[ "${DRAFT_PR:-false}" == 'true' ]]; then draft_args+=(--draft); fi
  gh pr create --base "$base" --head "$branch" --title "$title" --body-file "$body" "${draft_args[@]}"
fi
