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

On its schedule, [`refresh-pages.yml`](.github/workflows/refresh-pages.yml) compares each project's rule files with what they were on the "Checked" date of its page. When some changed, one agent edits the pages and a second agent reviews the edit. If the review finds something blocking, the first agent fixes the edit once, and the second reviews it again. When the first agent finds nothing to edit, the second checks that too before the dates are renewed. The run then opens a pull request that shows the rule behind each change.

**Only the pull request that this workflow opens can merge with no person reading it.** A page edit made in any other way follows [`CONTRIBUTING.md`](CONTRIBUTING.md). The run merges its pull request when the last review has nothing blocking, every quoted rule is in the project's file or among the words that the project removed from it, every changed page has a reason, "Our defaults" is untouched, and the agent found nothing wrong that it may not edit. Otherwise the pull request stays a draft and says why it waits for a person. Two limits hold whatever the agents write: they can edit only the pages with a "Checked" date, and the job that pushes and merges runs no agent. A revert undoes a wrong update, but it also brings back the old dates, so the next run compares the same changes again. To prevent that, correct the page instead and keep the new date.

- **A page takes part** when it has a "Checked" date and links the project's repository. There is no other state: a merge sets the dates, and the next run starts from them. Set a date by hand only after you compared all rules of that project with the page, because the next run skips every earlier change. A run compares the usual rule files and the Markdown files that a page links, not the files in a linked folder or other types such as YAML, so check those yourself. While a pull request from an earlier run is open, a run does nothing.
- **When no page needs an edit**, there is a pull request only if something waits for a person, or if a date is as old as `STALE` in the script. It sets the dates.
- **To change a prompt, the model or its effort** in `scripts/refresh-pages/`, first read the model's current prompting guide. Then compare the old and the new version as [`CONTRIBUTING.md`](CONTRIBUTING.md) asks, on rules that really changed: in a throwaway clone, put an older date and the older text on a page, commit that, and run the steps that `refresh_pages.py` lists.
