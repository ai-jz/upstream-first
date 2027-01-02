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

## CI and merge

CI needs the `run-ci` label and a pull request that is not a draft. Unless the author is allowed to approve CI, each push also needs a maintainer to approve the new commit, so push fixes together. Authors can comment `/rerun-failed-ci` on their own pull requests.
