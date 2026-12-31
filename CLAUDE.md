# CLAUDE.md

This repository holds a plugin with one skill, `contribute-upstream`, and one hook. The [README](README.md) says how to install and use it. `AGENTS.md` is a symlink to this file.

**To change this repository, load `contribute-upstream` and follow it**, as for any project it covers. [`CONTRIBUTING.md`](CONTRIBUTING.md) is its contribution guide.

## What may go in

The repository is public, and history stays.

- **Nothing internal to any company:** no customers, clusters, hosts, private repositories, deployment settings or unpublished results. If a lesson came from someone's employer, leave it out unless they have the right to share it.
- **Nothing personal:** no private conversations, one person's accounts, permissions or paths, and no profiles of maintainers. To say who to ask, link the project's `CODEOWNERS`.
- **Nothing the project already says.** Link its rule, and add only what people miss or what we decided. Date each project page with when it was last checked against those rules.

## Where it goes

- True for every project: `plugins/upstream-first/skills/contribute-upstream/SKILL.md`. Keep it short; it loads in full each time. The hook reads its checklist from there, so keep the line that starts with "Mark it ready" and the numbered list below it.
- True for one project: its page under `references/`. Keep "their rules" apart from "our defaults".
- `.claude/skills` and `.agents/skills` are symlinks to the plugin's skill. Edit the plugin's copy.

A lesson belongs here once a real pull request has shown it. Link that pull request in the commit message.

Do not list or rank projects in the README, the manifests or the skill's description.

The README repeats the principles of `SKILL.md` in short. Change both together.

## Checks

```bash
python3 -m unittest discover tests
claude plugin validate .
```

Link each repository that a project page covers on that page, because agents find the page by the repository's name. To cover the project with the hook, add its owner, or one repository as `<owner>/<repo>`, to `UPSTREAMS` in `plugins/upstream-first/hooks/draft_until_ready.py`.
