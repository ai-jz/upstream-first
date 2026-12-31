# Worked example: a small fix, from symptom to merge

[vllm#78326](https://github.com/vllm-project/vllm/pull/78326) adds 27 lines, removes 7, and was merged two days after it opened. It is our own, and older than this skill.

## The problem and its cause

**Symptom:** a container that keeps only vLLM's cache folder compiled all its GPU kernels again on every start.

**Cause:** DeepGEMM reads its cache directory once, when its runtime starts. [An earlier change](https://github.com/vllm-project/vllm/pull/67756) made vLLM start that runtime before it set the directory, so the kernels went to another folder.

## Evidence that anyone can repeat

The description had the full script, which starts a small public model, and the result of running it twice with only `~/.cache` kept in between:

| | Second start | Kernels |
| --- | --- | --- |
| `main` | 172.4 s | in `~/.dj` |
| with the fix | 14.2 s | in `~/.cache/vllm/deep_gemm` |

It also showed the new test failing on `main` and passing with the fix.

**The first test was too weak.** It put a stand-in in place of DeepGEMM and checked that the directory was set before one call, which only repeats the fix. Before anyone reviewed it, the author [replaced it](https://github.com/vllm-project/vllm/pull/78326/commits/5b09c38a1fee540021695106c247260a68d93126) with one that starts a real model and looks for compiled kernels in the cache folder. That is what a user needs, and the test still holds if the code is rewritten.

## What the review removed

A maintainer asked for two changes, and [both left less to review](https://github.com/vllm-project/vllm/pull/78326/commits/afe5d6673095df9fc4e6630ce7329a0b7dc09d44):

- The version under review rewrote the code it moved, and explained the move in a longer comment. The maintainer asked for the old code and its short comment. The fix became the same block in an earlier place.
- It also added the variable to a table in the documentation. The maintainer did not want it there.

The rewrite had also respected a second variable that the original ignored. Going back dropped that, and the author said so in the reply instead of leaving it for someone to find.

**The lesson:** when a fix moves code, move it unchanged. A better comment and one more case are each something else for the reviewer to decide. Look for them in your own diff before you ask for review.

## Saying what is left

- The description says that kernels already in the old folder are not moved, so the first start after the upgrade compiles once more.
- It links two related pull requests and says what each does not change. That answers "is this a duplicate?" before anyone asks.
