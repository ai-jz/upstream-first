# SMG

[`smg-project/smg`](https://github.com/smg-project/smg), the Shepherd Model Gateway. Checked 2026-12-29.

## Their rules

- [`CONTRIBUTING.md`](https://github.com/smg-project/smg/blob/main/CONTRIBUTING.md), [`GOVERNANCE.md`](https://github.com/smg-project/smg/blob/main/GOVERNANCE.md), [pull request template](https://github.com/smg-project/smg/blob/main/.github/PULL_REQUEST_TEMPLATE.md)
- [`REVIEW.md`](https://github.com/smg-project/smg/blob/main/REVIEW.md): what reviewers and the review bots look for
- [`.github/API_REVIEW.md`](https://github.com/smg-project/smg/blob/main/.github/API_REVIEW.md): the API review check
- [SMG Dev Guide](https://github.com/smg-project/smg-dev-guide): the maintainers' guide for agents. Update your clone before each use. Read `smg:map` and the recipe for the change before writing code. A recipe can lag `main`; SMG's code and rules win.

## Easy to miss

- **No AI attribution** in commits, pull request text or review replies; a hook rejects it.
- Every commit needs a DCO sign-off (`git commit -s`) and a Conventional Commits message.
- Name the branch `<type>/<desc>` or `<username>/<desc>`, in lowercase. A bot closes a pull request whose branch in SMG's own repository is named otherwise.
- Aim for at most 400 changed lines and one concern. New comment lines are limited too.
- With write access, push the branch to `smg-project/smg` itself: the review bots do not run on forks, and a bot closes such a fork pull request after seven days. Without write access, a fork is fine.
- Run the Dev Guide's `scripts/gate.sh` on the commit and paste its real output in the Test Plan.

## Ask first

- Start with an issue for new architecture, a breaking API change, a new crate or a deprecation.
- A change to an API surface needs API review approval, and each new commit needs a new approval, so request it last. The check goes by file path. When you change API behavior outside those paths, ask for the `api-change` label.
- For model behavior that the vendor's documentation does not settle, ask the code owner in [`CODEOWNERS`](https://github.com/smg-project/smg/blob/main/.github/CODEOWNERS).

## Our defaults

- Send a missing feature upstream, as configuration where possible, rather than carrying it in a fork, so that moving to each new release stays cheap.
- A new way of reading a model's output also runs in the shared suites: contract tests, recorded fixtures and fuzz targets.
- Check what CI may not cover, where the change reaches it: HTTP and gRPC routers, each mode the code branches on (regular, PD, EPD, IGW, service discovery), streamed text that splits a character, a real engine behind SMG, and the cost of a hot path to requests that do not use the change.
- The `## For maintainers` note goes after the template's Checklist, where SMG's release tool does not read it into the release note.

## Before a merge

SMG's rules and code owners decide who may merge. If that is the person, also check that every thread is settled, that the change works on current `main`, and that the gateway perf result has been read and anything unusual explained. That run is advisory and slow, and merging cancels it.
