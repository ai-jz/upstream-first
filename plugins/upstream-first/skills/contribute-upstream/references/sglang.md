# SGLang

[`sgl-project/sglang`](https://github.com/sgl-project/sglang). Checked 2027-01-01.

## Their rules

- [`AGENTS.md`](https://github.com/sgl-project/sglang/blob/main/AGENTS.md): read it before you plan a change. It names the rules for the files you touch and the `simplify-pr` skill to run before you open a pull request
- [Their skills](https://github.com/sgl-project/sglang/tree/main/.agents/skills)
- [Contribution guide](https://docs.sglang.io/docs/developer_guide/contribution_guide) and [pull request template](https://github.com/sgl-project/sglang/blob/main/.github/pull_request_template.md)
- [`MAINTAINER.md`](https://github.com/sgl-project/sglang/blob/main/.github/MAINTAINER.md): how a pull request gets merged, and the Merge Oncalls for each area
- [Unit test admission](https://github.com/sgl-project/sglang/blob/main/.claude/rules/unit-test-admission.md)

## Easy to miss

- **The default is no new unit test.** Use existing tests, an end-to-end run or a reproduction script. A regression test for a real bug is welcome when it fails without the fix and passes with it.
- Titles follow `[Type] scope: title`, such as `[Fix] attention: Fix KV cache indexing`. CI checks this.
- New contributors work from a fork.
- A change to model output needs accuracy results. A change to speed needs benchmark and profiling results, following [Benchmark and Profiling](https://docs.sglang.io/docs/developer_guide/benchmark_and_profiling). The guide's GSM8K command is a sanity check, not a speed test.
- **A bot closes idle pull requests** of authors without write access: a draft, or a title marked WIP, after 21 days without an update; any other after 90 days; and all of them once the author has more than 5 open and none was updated in the last 7 days. An approving review protects that pull request, and a closed one can be reopened. The [workflow](https://github.com/sgl-project/sglang/blob/main/.github/workflows/close-stale-prs.yml) has the current limits.

## CI and merge

Before asking for CI or a merge, read [issue #21065](https://github.com/sgl-project/sglang/issues/21065). While it is open, CI is paused and only CI fixes may merge. Even when it is closed, a `MIN_BASE_SHA` line in it blocks CI until your branch contains that commit.

**Do not wait for a bot to assign a Merge Oncall.** `MAINTAINER.md` says one does, but none did in [sglang#43026](https://github.com/sgl-project/sglang/pull/43026), where a code owner with write access approved and merged. Ping a Merge Oncall for the area yourself once the pull request is ready, as the template says. When it is approved and CI is green, ask them, or that code owner, to merge.

CI needs the `run-ci` label and a pull request that is not a draft. Unless the author is allowed to approve CI, each push also needs a maintainer to approve the new commit, so push fixes together. Authors can comment `/rerun-failed-ci` on their own pull requests.
