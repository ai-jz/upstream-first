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

- **Text that changes what an agent does:** give the same request to two agents with fresh context, one with the old text and one with the new, or without and with a new page, on the same model and effort. Choose a request that the old text gets wrong, and one that it gets right. Write down the right answer to each before the first run. Agents vary, so run each request at least five times with each text, with a new agent each time. Give the agents no way to publish, comment or merge, and judge what they would have done. Run it at least ten times when the change is important, which means that either of these is true:
  - It changes the principles, the rules on authority or the checklist before review, which reach every pull request made with the plugin.
  - The changed text itself decides whether an agent does something hard to take back, such as publishing or merging, or breaks a rule for which a project bans people.

  If the two texts are within two right answers of each other after five runs of the request that the old text gets wrong, run five more of each and count all ten. If you find no request that the old text gets wrong, say so, and link the real case behind the change: the runs then show only that the new text did no harm on those requests. After a later edit to the text, repeat the new text's runs, or say in the description why the edit cannot change them.
- **Hook:** add a test that fails without the change, and paste what the hook prints in a real Claude Code session.
- **A fact about a project:** link the project's own rule, and leave the date on its page as it is.

## The pull request

- Write the title as a Conventional Commit, such as `docs: correct a CI label`.
- For text that changes what an agent does, add an `## Evaluation` section to the description: the two commits compared, the model and effort, each request and its right answer, and how many of each text's runs were right, such as 4 of 5. Put what each agent did in a collapsed block, wrong answers included.
- No DCO sign-off or AI attribution is needed.
