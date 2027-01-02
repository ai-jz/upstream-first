# vLLM

[`vllm-project/vllm`](https://github.com/vllm-project/vllm). Checked 2027-01-01.

## Their rules

- [Contribution guide](https://github.com/vllm-project/vllm/blob/main/docs/contributing/README.md) and [pull request template](https://github.com/vllm-project/vllm/blob/main/.github/PULL_REQUEST_TEMPLATE.md)
- [`AGENTS.md`](https://github.com/vllm-project/vllm/blob/main/AGENTS.md) and the [agent workflow guide](https://github.com/vllm-project/vllm/blob/main/docs/contributing/agent-workflow.md); some folders have their own `AGENTS.md`
- [`pr-checklist` skill](https://github.com/vllm-project/vllm/blob/main/.agents/skills/pr-checklist/SKILL.md): agents must run it before opening a pull request, drafts included
- [Their other skills](https://github.com/vllm-project/vllm/tree/main/.agents/skills). [`review-vllm-security`](https://github.com/vllm-project/vllm/blob/main/.agents/skills/review-vllm-security/SKILL.md) also covers log and error messages, which its description does not say

## Easy to miss

- **Breaking the contribution policy can lead to an automatic ban.** No duplicate work, no one-off tiny edits, and no pull request made by an agent alone: the person must understand the change, review every changed line and run the tests. Low-effort agent work is closed with the label [`closed-as-slop`](https://github.com/vllm-project/vllm/pulls?q=label%3Aclosed-as-slop), most often many small pull requests from one author.
- **AI help must be disclosed**: in the description, and with a commit trailer such as `Co-authored-by:`. The description must also say why the work is not a duplicate, and give the test commands with their results.
- Every commit needs a DCO sign-off. Titles start with bracketed tags, such as `[Bugfix][Scheduler]`.
- User-visible changes update the rendered docs in the same pull request.
- vLLM's bot removes everything below the template's `BEFORE SUBMITTING` line, so put the `## For maintainers` note above it.
- Contributors without write access may have at most 6 open pull requests.
- **CI may not run your test.** [`tests/AGENTS.md`](https://github.com/vllm-project/vllm/blob/main/tests/AGENTS.md) says to check that a step selects it, and to update the step if not. The step can also be commented out; then put the test in a fitting file that CI does run. If CI cannot run it, say so in the description and show your own run.
- **Check that someone was asked to review.** Once the pull request is ready, GitHub asks only the owners of the changed paths in [`CODEOWNERS`](https://github.com/vllm-project/vllm/blob/main/.github/CODEOWNERS). If there are none, tell the person: the contribution guide says to pick a reviewer by area or ask in `#pr-reviews` on [vLLM's Slack](https://slack.vllm.ai). After 7 days without a review, it allows a ping.

## Ask first

- A major architectural change, over 500 lines without kernel, data, config and test code, needs an RFC issue.
- Avoid changing the core files that `AGENTS.md` lists, such as the scheduler and the model runner. When you must, agree on the design with the person first.
- Explain why existing controls or automatic selection are not enough before adding a flag, config field or environment variable.
- Report a suspected vulnerability privately, with the person's go-ahead, through the form in [`SECURITY.md`](https://github.com/vllm-project/vllm/blob/main/SECURITY.md), before an issue, a pull request or a public branch shows it. vLLM's team rates it, and the fix is a public pull request only once they accept it as moderate or low. If you are unsure whether something counts, such as information in a log, ask the person first.

## Our defaults

- Give the person one command that runs the relevant tests, and have their result before you open the pull request: vLLM wants the submitter to run them. If they lack the hardware, agree with them how to validate the change, and say so in the description.
- Combine small changes that belong together. When several similar ones must stay apart, mark one or two ready at a time. An unrelated fix for a problem that someone met need not wait.

## Performance claims

Show an end-to-end gain on a concrete serving workload, such as `vllm bench serve`; a microbenchmark alone is not enough. Give results for `main` and for the change with full commands, commit IDs, hardware and Python version, and attach the raw output. Results from Python 3.12 or older do not count; the workflow guide lists the versions that do.

## Review and merge

**An approval may not come from a committer, and only a committer can merge.** Check the [committers list](https://github.com/vllm-project/vllm/blob/main/docs/governance/committers.md), then ask one for the area. [vllm#60655](https://github.com/vllm-project/vllm/pull/60655) was approved in October by someone not on it and had conflicts from early November; a committer merged it two days after its author updated it in late December.

## CI

New commits do not start CI. Once the pull request is approved or labeled `ready`, both of which survive a push, its author can comment `/ci run`, or `/ci retry` for failed jobs only. Without write access, an author cannot start a second full run on the same commit. If the branch is behind, the bot merges the target branch into it first, so pull before you push again.
