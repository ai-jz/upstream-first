# Forks, approvals and CI

Read this when you work from a fork, or when an approval or a check stands between a pull request and its merge.

## Working from a fork

- A fork of a public repository is public. Pushing to it is publishing.
- One branch per pull request is normally enough. Reuse the branch and pull request that exist.
- Prefer a fork in the person's own account, and allow edits by maintainers so that they can update the branch. GitHub does not offer that for forks owned by an organization.
- Do not mention or link upstream issues and pull requests in fork-side pull requests, comments or commit messages: GitHub shows a reference on the upstream page.

## What each party can do

Work this out before telling the person to wait, then give one answer: who can act now, and what is left.

- **The author** can always update their own branch. Without write access they cannot merge.
- **Whether a push dismisses an approval** is a repository setting. Read `dismiss_stale_reviews_on_push` and `require_last_push_approval` from `gh api repos/<owner>/<repo>/rules/branches/<base>`. If they are absent, older branch protection may still apply and usually only an admin can read it, so look at whether approvals survived pushes on recently merged pull requests.
- **Auto-merge** is turned on by someone with write access. A push by an author without it turns auto-merge off again. GitHub's "Update branch" button with a merge commit left it on in [vllm#78326](https://github.com/vllm-project/vllm/pull/78326), so prefer that when there is no conflict.
- **CI on a fork** often waits for a maintainer, and may need a new approval for each push. The project's page says how.

Prefer reruns of failed jobs over new commits. Never push only to start CI.
