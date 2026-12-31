# Contributing

This repository follows its own skill. Load [`contribute-upstream`](plugins/upstream-first/skills/contribute-upstream/SKILL.md) and work through it as for any project it covers, from finding the problem to the checklist before review. This page is the contribution guide it sends you to, and holds only what is particular to this repository. [`CLAUDE.md`](CLAUDE.md) says what may go in, where it goes and which checks to run.

## What helps most

- A lesson that a real pull request taught you, with a link to it.
- A project's rule that we have wrong, or that has changed.
- A page for a project you have contributed to.
- A case where the skill or the hook misled an agent: the request, what the agent did, and what you expected. An issue is enough.

Open an issue first to change the principles, the checklist before review, or how the hook works, because these reach every pull request made with the plugin.

## Show that it works

The skill asks for the failing case without and with the change. Here that means:

- **Text that changes what an agent does:** give the same request to two agents with fresh context, one with the old text and one with the new, or without and with a new page. Choose a request that the old text gets wrong, and paste what each agent did. Then check a request that the old text got right. Agents vary, so say how often you ran each.
- **Hook:** add a test that fails without the change, and paste what the hook prints in a real Claude Code session.
- **A fact about a project:** link the project's own rule, and leave the date on its page as it is.

## The pull request

- Write the title as a Conventional Commit, such as `docs: correct a CI label`.
- No DCO sign-off or AI attribution is needed.
