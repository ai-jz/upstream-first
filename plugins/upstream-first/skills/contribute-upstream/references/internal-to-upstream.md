# From internal work to an upstream pull request

For a fix or a performance improvement that was first built or measured on internal deployments.

## Is it an upstream change?

- **Does it help other users**, or only one deployment? A setting tuned for one model, GPU and workload belongs in a recipe. A better default, a removed bottleneck or a missing option may belong upstream.
- **Does upstream already have it?** Test the current default branch, not only the release you run.
- **Can it be split?** One pull request carries one idea. Measure each part alone, because a combined number does not show which part helped.

## Make the evidence public

Someone outside must be able to repeat the result:

1. Replace the model, dataset and traffic with public ones. Take the baseline on the upstream default branch.
2. Check that the gain is still there. If it needs the private workload, describe only the shape of that workload, such as input and output lengths, concurrency and cache hit rate, and only when the person says it may be shared. If the gain never shows on public models and data, it is probably a recipe setting: tell the person instead of opening a pull request.
3. Record full commands, both commits, the hardware and software versions, and the raw output.
4. Repeat the runs and show the spread. A gain within the noise is not a result.
5. Measure what could get worse: other request shapes, low concurrency, memory, startup time and output accuracy. Report it even when it is bad.

Lead with the end-to-end effect on serving, such as time to first token, time per output token or throughput. Use microbenchmarks and profiles to explain it.

## Keep internal information out

Check the diff, commit messages, branch name, logs, screenshots, benchmark files and description for:

- customer names, traffic, prompts or outputs;
- cluster, host, registry and project names, internal addresses, paths and links;
- results measured on internal traffic or models, even without names;
- costs, capacity, unreleased models and plans, and partners' information;
- credentials, tokens and account IDs.

Removing it in a later commit is not enough, because history stays public. Start a clean branch instead.

Confirm that the code is ours to give. If any of it came from a partner, a vendor or a project with another license, ask the person before publishing.

## After it is accepted

If upstream reshaped the change, measure again: the released version may behave differently from the patch.
