# Dynamo and frontend-crates

[`ai-dynamo/dynamo`](https://github.com/ai-dynamo/dynamo) and [`ai-dynamo/frontend-crates`](https://github.com/ai-dynamo/frontend-crates). Checked 2027-01-01.

**Pick the right repository.** The protocol, renderer, tokenizer and parser crates live in frontend-crates; Dynamo uses their released versions. Integration code lives in Dynamo.

## Their rules

- Dynamo: [`CONTRIBUTING.md`](https://github.com/ai-dynamo/dynamo/blob/main/CONTRIBUTING.md), [contribution flow](https://github.com/ai-dynamo/dynamo/blob/main/docs/fern/pages/community/contributing/contribution-flow.mdx), [`AGENTS.md`](https://github.com/ai-dynamo/dynamo/blob/main/AGENTS.md), and [its skills](https://github.com/ai-dynamo/dynamo/tree/main/skills), such as `dynamo-issue-first` and `pr-checklist`, which runs `dynamo-perf-best-practices` for hot paths
- frontend-crates: [`CONTRIBUTING.md`](https://github.com/ai-dynamo/frontend-crates/blob/main/CONTRIBUTING.md), [`AGENTS.md`](https://github.com/ai-dynamo/frontend-crates/blob/main/AGENTS.md) and [its skills](https://github.com/ai-dynamo/frontend-crates/tree/main/.agents/skills)

## Ask first

- **Dynamo:** every pull request to `main` must link an issue, even a small fix. A large change, a feature or work across components needs an approved Contribution Request before you build it. Public APIs, communication architecture, backend contracts and changes to several major components need a Dynamo Enhancement Proposal (DEP).
- **frontend-crates:** 100 or more changed lines, counting additions and deletions, a new feature, a substantial refactor, a new parser or a public API change needs an approved Contribution Request first.

## Easy to miss

- Every commit needs a DCO sign-off. For CI to start by itself on a fork pull request to Dynamo, every commit must also be cryptographically signed and shown as `Verified`; that alone may not be enough. Otherwise a maintainer comments `/ok to test <sha>`. Wait for that instead of pushing again.
- frontend-crates asks for every commit to be both signed and signed off: `git commit -S -s`.
- A bug fix in frontend-crates shows the minimal input, the wrong output and the fixed output in the description. A change to parser behavior uses the parser template and adds conformance cases.
