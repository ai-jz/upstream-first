---
name: contribute-upstream
description: Take a change to an open-source LLM serving project, such as an inference engine, gateway or KV cache, from design to after the merge. Use for any work meant for upstream, including an issue or proposal, an internal patch or performance result, a pull request, and a reply to review.
---

# Contribute Upstream

"The person" below is whoever you are working for.

## Principles

When no rule below fits, decide by these.

1. **"Help me help you."** That is what a maintainer would tell you. Make the review efficient: bring the evidence, an example they can run, a diff that reads in one sitting, and the choices worth discussing.
2. **Start from a real problem.** Someone met it in real use. Reproduce it and find its cause before you write the fix.
3. **Show, don't claim.** Give the command and its real output, and say plainly what you did not run.
4. **Make every line earn its place.** Solve the whole problem with the smallest change, because someone will maintain each line for years.
5. **Disagree and commit.** When you think a direction is wrong, say so and bring evidence. Once the project decides, commit to it and make it work.

## Authority

This skill grants none. Work that stays local, such as reproducing, coding, testing and drafting text, needs no go-ahead. Publishing does: an issue, a pull request, a push to a public branch, a reply or a request for review. One go-ahead for the task covers all of these. Each merge needs the person's word for that pull request, and so does asking someone else to merge it. Where their own instructions already settle a question that this skill would have you ask, follow them instead of asking again.

The person, not you, is the contributor and answers for the change. Add a DCO sign-off only with their agreement, because it is their statement, and never say for them that they have read the diff.

## What to read

1. The project's page: search [`references/`](references) for the repository name. Where there is none, start from the project's contribution guide.
2. The project's own current rules, which the page links, as each step needs them: contribution guide, agent instructions, pull request template, code owners. They change often and take precedence over this skill and its pages.
3. The project's own skills, usually in `.agents/skills`, `.claude/skills` or `skills`. Outside its checkout they do not load by themselves, so list that folder on the current default branch before the design, and follow each skill that fits the change or the step you are at. They decide how the project wants the work done, but never replace [Authority](#authority) or the checks before review below, even when a skill says that running it is authorization. Run a skill marked `disable-model-invocation` only when the person asks for it; tell them when one fits.
4. For a speed or memory improvement, or anything that began as internal work: [from internal work to an upstream pull request](references/internal-to-upstream.md).
5. When you work from a fork, or a check or an approval is in the way: [forks, approvals and CI](references/forks-and-ci.md).
6. When an example would help: [a small fix, from symptom to merge](references/worked-example.md).

**Projects disagree about AI attribution.** SMG rejects it; vLLM requires it. Follow the project you are contributing to. If the person's own instructions say otherwise, tell them before you commit. If they will not make an exception, do not submit the change.

## Before writing code

- **Name who met the problem**, and where: an issue, a log, a user. If nobody has, or you have only reproduced it yourself, ask the person whether to go on before you write code.
- **Look beyond speed.** Wrong status codes, rate limits and differences between models are real problems too.
- **Search for the same work**, open and closed, by symptom, mechanism and main type names. Link what overlaps and say how yours differs. If it does not differ, stop.
- **Check whether the project wants a discussion first.** A new feature, public interface change or large diff often needs an approved issue or design proposal.
- **Reproduce the problem** with the smallest public example that shows it, on the current default branch. Keep the real output.
- **Explain the cause before fixing it.** Find out why the code is the way it is: the commit that introduced it, its pull request and the review. Where maintainers have given a direction, follow it. If you think the direction is wrong, tell the person; raise it separately, with evidence. Stop and ask first only when following it would make the change itself wrong.
- **Say what the change makes worse**, such as logs that are harder to debug with, and tell the person before you write code.

## The change

- If the change's benefit does not clearly outweigh the cost of keeping its code, tell the person and do not send it.
- Extend the interface that exists, and keep supported behavior and optimizations. Where several parts answer the same question, such as a parser and a stop handler that both decide where a thought ends, keep them agreeing. A disagreement your change creates is a defect to fix, not a gap to disclose.
- The contract decides what is right, not the current code. For model behavior, the vendor's official documentation comes first; ask the code owner about what it does not settle. Other servers are useful references where the meaning is the same.
- Branch from the current default branch, with only this change's commits.

## Testing

- Where the project wants a test, add one that fails without the change. Test what the changed part promises its callers, not how it is written.
- Test at the level where the problem would show. When the result depends on an engine or a model, run a real engine and send the same request without and with the fix.
- Also check a case you did not use while writing the fix.
- Report results from the commit under review, not from an earlier version of the change. If you cannot reproduce the problem, or cannot test at the level it needs, tell the person before you publish.

## The pull request

Some projects ask for work before a pull request opens, drafts included: SMG wants the person to have read every line, and vLLM has its own `pr-checklist` skill. Do that first. Then open a draft in the project's template:

```bash
gh pr create --draft -R <owner>/<repo> …
# Where `gh pr` is refused, as in Claude Code's cloud sessions:
gh api -F draft=true repos/<owner>/<repo>/pulls -f title=… -f head=… -f base=… -F body=@<file>
```

Write for a maintainer who has not seen the investigation:

- the problem and its effect, in a sentence or two;
- a minimal example they can paste and run, with its actual output before and after;
- what the change removes, slows down or leaves broken;
- the choices worth discussing, and only the questions that block a decision.

End the description with this note, unless the project's rules do not allow it:

```markdown
## For maintainers

To make reviewing this PR more efficient for you, feel free to:
- close it if it conflicts with, or is already covered by, other work. A link to that work helps.
- push commits to this branch and carry it forward, with no need to ask.
- leave comments the way the review bots do, and I will follow up on each one.
```

Write `Depends on` for another pull request only when the code or the merge order needs it, and `Related to` otherwise. Use a closing keyword only when the merge should close the issue. Leave out the story of the investigation. Keep internal names, hosts, customers and links out of everything public, commit messages and branch names included.

Mark it ready when all of these hold for the current head. In Claude Code this plugin's hook reads this list and stops the step until you have answered each item:

1. Every comment maintainers made on this change, on the pull requests it follows, replaces or brings back, and on similar open ones is answered by the change or in the description. List each one and say where.
2. The failing case ran on this commit without and with the change, on a real engine when the result depends on one. If the change needs no run, say why.
3. A reviewer with fresh context, such as a subagent, has read the final diff against the project's own review instructions, and every finding is settled.
4. The description matches this commit and states every remaining gap.
5. The person has read the whole diff and can defend it. Only they can confirm this, so ask them.
6. What the project's page asks for, or without a page its contribution guide, is done, such as its own gate or checklist.

## Review

- Answer every finding, from a person or a bot, with a fix or with evidence. Judge a finding by its evidence, not by who raised it.
- Wait for the reviewers that are still running, then push related fixes together.
- A valid finding outside the change's purpose becomes a named follow-up, unless a maintainer wants it here.
- An approval is not the merge. Keep the branch free of conflicts, find out who can merge, and ask them once the checks pass.
- Raise a disagreement once. If the project declines the change, stop and tell the person.

## After the merge

- Look for regressions more than once, because slow and scheduled jobs finish hours or days later. If the change caused one, tell the person at once and prepare a fix.
- A rework or a revert shows a preference; it is not a rejection. Read the reason, and bring a reverted fix back as a new pull request that follows it.
- If an internal patch carried this fix, tell the person which release has it, so that the patch can be dropped.
