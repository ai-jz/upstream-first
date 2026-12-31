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

## Refreshing the project pages

On its schedule, [`refresh-pages.yml`](.github/workflows/refresh-pages.yml) compares each project's rule files with what they were on the "Checked" date of its page. When some changed, one agent edits the pages, a second agent reviews the edit, and the run opens a draft pull request that shows the rule behind each change. A person reads the diff, marks it ready and merges it.

- **A page takes part** when it has a "Checked" date and links the project's repository. There is no other state: a merge sets the dates, and the next run starts from them. While a pull request from an earlier run is open, a run does nothing.
- **When no page needs an edit**, there is a pull request only if the agent reports something that it may not edit, or if a date is older than `STALE` in the script. It sets the dates.
- **It needs** the environment `refresh-pages`, limited to the default branch, with the secret `CLAUDE_CODE_OAUTH_TOKEN` from `claude setup-token`, which lasts a year. It also needs the repository setting "Allow GitHub Actions to create and approve pull requests".
- **To change a prompt** in `scripts/refresh-pages/`, try it on rules that really changed: in a throwaway clone, put an older date and the older text on a page, commit that, and run the steps that `refresh_pages.py` lists.
