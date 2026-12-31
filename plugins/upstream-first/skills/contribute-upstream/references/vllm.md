# vLLM

[`vllm-project/vllm`](https://github.com/vllm-project/vllm). Checked 2026-12-29.

## Their rules

- [Contribution guide](https://github.com/vllm-project/vllm/blob/main/docs/contributing/README.md) and [pull request template](https://github.com/vllm-project/vllm/blob/main/.github/PULL_REQUEST_TEMPLATE.md)
- [`AGENTS.md`](https://github.com/vllm-project/vllm/blob/main/AGENTS.md) and the [agent workflow guide](https://github.com/vllm-project/vllm/blob/main/docs/contributing/agent-workflow.md); some folders have their own `AGENTS.md`
- [`pr-checklist` skill](https://github.com/vllm-project/vllm/blob/main/.agents/skills/pr-checklist/SKILL.md): agents must run it before opening a pull request, drafts included

## Easy to miss

- **Breaking the contribution policy can lead to an automatic ban.** No duplicate work, no one-off tiny edits, and no pull request made by an agent alone: the person must understand the change, review every changed line and run the tests.
- **AI help must be disclosed**: in the description, and with a commit trailer such as `Co-authored-by:`. The description must also say why the work is not a duplicate, and give the test commands with their results.
- Every commit needs a DCO sign-off. Titles start with bracketed tags, such as `[Bugfix][Scheduler]`.
- User-visible changes update the rendered docs in the same pull request.
- vLLM's bot removes everything below the template's `BEFORE SUBMITTING` line, so put the `## For maintainers` note above it.
- Contributors without write access may have at most 6 open pull requests.

## Ask first

- A major architectural change, over 500 lines without kernel, data, config and test code, needs an RFC issue.
- Avoid changing the core files that `AGENTS.md` lists, such as the scheduler and the model runner. When you must, agree on the design with the person first.
- Explain why existing controls or automatic selection are not enough before adding a flag, config field or environment variable.

## Performance claims

Show an end-to-end gain on a concrete serving workload, such as `vllm bench serve`; a microbenchmark alone is not enough. Give results for `main` and for the change with full commands, commit IDs, hardware and Python version, and attach the raw output. Results from Python 3.12 or older do not count; the workflow guide lists the versions that do.

## CI

New commits do not start CI. Once the pull request is approved or labeled `ready`, both of which survive a push, its author can comment `/ci run`, or `/ci retry` for failed jobs only. Without write access, an author cannot start a second full run on the same commit. If the branch is behind, the bot merges the target branch into it first, so pull before you push again.
