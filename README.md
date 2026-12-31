# upstream-first

![Kept local: only you have the patch, and you carry it over every release. Upstream first: once your patch is merged, everyone who uses the project has it.](assets/upstream-first.svg)

*Mobile first* means that you design for the phone, and the desktop version grows from there. *Upstream first* is the same idea for a patch, whether it is a fix or a feature: make it in the open-source project, where everyone who uses the project gets it and can improve it. A patch that stays local helps only one team, and that team has to carry it through every upgrade.

This plugin helps people and their code agents contribute that way to open-source LLM serving projects. It points your agent to each project's own rules, and in Claude Code a hook keeps the pull request a draft until the agent has answered a short checklist. If you already have a local patch, start with the problem it solves.

We hope it grows into a shared best practice for contributing. Its lessons come from real pull requests, and [you can add yours](CONTRIBUTING.md).

## Five principles

1. **"Help me help you."** Make the maintainer's review efficient.
2. **Start from a real problem.** Reproduce it, and find its cause before you write the fix.
3. **Show, don't claim.** Give the command and its real output.
4. **Make every line earn its place.** Solve the whole problem with the smallest change.
5. **Disagree and commit.** When you think a direction is wrong, bring evidence. Once the project decides, make it work.

The skill [says more about each](plugins/upstream-first/skills/contribute-upstream/SKILL.md#principles).

## What is in it

| Part | What it does |
| --- | --- |
| [`contribute-upstream`](plugins/upstream-first/skills/contribute-upstream/SKILL.md) skill | Takes a change from choosing the problem to following up after the merge |
| [Reference pages](plugins/upstream-first/skills/contribute-upstream/references) | Link a project's own rules, and name what is easy to miss |
| [From internal work to upstream](plugins/upstream-first/skills/contribute-upstream/references/internal-to-upstream.md) | Public evidence for a performance gain, and keeping internal information out |
| [Worked example](plugins/upstream-first/skills/contribute-upstream/references/worked-example.md) | Follows a small merged fix, and what its review changed |
| [Draft hook](plugins/upstream-first/hooks/draft_until_ready.py) | Keeps an upstream pull request a draft until the agent has answered a short checklist |
| [Page refresh](.github/workflows/refresh-pages.yml) | Updates a reference page when the project's own rules change, and merges the update by itself. A second agent reviews it first, and a person decides when a check fails |

The skill gives an agent no authority. It needs your go-ahead to publish, once for each task, and to merge, once for each pull request. You read the whole diff before a pull request is ready for review.

## Install it (recommended)

You do the work in the upstream project's checkout, not here, so install the plugin and it is available everywhere.

In Claude Code:

```
/plugin marketplace add ai-jz/upstream-first
/plugin install upstream-first@upstream-first
```

Then ask for what you need, for example "turn this patch into an upstream pull request". The agent loads the skill by itself; `/upstream-first:contribute-upstream` loads it by hand.

**Updates are off by default.** Turn on auto-update under `/plugin` > Marketplaces > upstream-first, or update by hand with `claude plugin update upstream-first@upstream-first` in your shell.

## Or open this repository

Claude Code and Codex also find the skill when you open this repository. Use this to try it or to improve it. The hook runs only with the plugin.

The repository also carries the files a Codex plugin needs, but installing it in Codex has not been tested yet.

## Improve it

After a pull request teaches something the next person should know, add it here. This repository follows its own skill: [`CONTRIBUTING.md`](CONTRIBUTING.md) says how, and [`CLAUDE.md`](CLAUDE.md) says what may go in and where. Contribute only what you have the right to share: no employer's or customer's confidential information, and nothing personal.

## License

[Apache-2.0](LICENSE)
