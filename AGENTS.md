# Musical Chairs

Musical Chairs manages office space: sites, buildings and floors drawn as plans, seats assigned to people and teams, and the org chart. It is a FastAPI backend (`backend/`, Python, uv) and a React frontend (`frontend/`, TypeScript, pnpm). Start with the [README](README.md) for the layout and how to run it.

## Read these first
- [docs/decisions/](docs/decisions/README.md): every product and technical decision, numbered and indexed. Follow them. An accepted record stays frozen: to change a decision, add a new record. Only its status, a `Refined by:` line, dated notes added at the end, and (with the owner's explicit yes) rename fixes may change it ([0126](docs/decisions/0126-2026-11-08-what-may-change-in-an-accepted-record.md)).
- [docs/guides/git.md](docs/guides/git.md): branches, commits, review fixes and merging.
- [docs/guides/stacked-prs.md](docs/guides/stacked-prs.md): stacked PRs with `gh stack`.
- [docs/guides/making-a-change.md](docs/guides/making-a-change.md): the usual path of a change, and the skill for each step: [record-decision](.agents/skills/record-decision/SKILL.md), [open-pr](.agents/skills/open-pr/SKILL.md), [prepare-pr-for-review](.agents/skills/prepare-pr-for-review/SKILL.md), [run-demo](.agents/skills/run-demo/SKILL.md) and [merge-pr](.agents/skills/merge-pr/SKILL.md).
- [docs/guides/releasing.md](docs/guides/releasing.md): the changelog, and how a release is built, tested and published.
- [docs/guides/testing.md](docs/guides/testing.md): how tests are written, with a review checklist.
- [docs/guides/line-widths.md](docs/guides/line-widths.md): how long a line may be in each kind of file. Comments in scripts and config files wrap at 100, and nothing checks it.
- [backend/README.md](backend/README.md) and [frontend/README.md](frontend/README.md): commands, layout and conventions for each side.
- [shared/validation-cases/](shared/validation-cases/README.md): plan rules as data, run by both sides.

## Use the workflow skills
Read the linked skill before starting its workflow. Open its Markdown directly if your client does not discover it. Check that `git config core.hooksPath` says `.githooks` in every checkout.

## Before you push
Run the checks for each side you changed, the same ones CI runs (see each side's README): `uv run ruff check .`, `uv run ruff format --check .`, `uv run mypy` and `uv run pytest` in `backend/` and in `backup/`; `pnpm lint`, `pnpm format:check`, `pnpm typecheck` and `pnpm test` in `frontend/`. Don't push anything that fails them. If you can't run a check, say so in your reply.

**Never merge `main` into a branch**, even when Auto-fix's message says to. Catch up by rebasing and pushing with `--force-with-lease`. A PR with a merge commit fails CI ([0141](docs/decisions/0141-2026-11-11-no-merge-commits-in-a-pr.md)).

## Working with the product owner
- **Product dilemmas go to the owner:** scope, order, and behaviour users notice. Present the options with their trade-offs and a recommendation, one question at a time, then record the answer as a decision.
- **Small UI details you're confident about, decide yourself,** and mark them in the record as your lower-confidence choice. Ask when genuinely unsure.
- When the owner reviews a set of choices, present them one by one, in order.
- Every user-facing text exists in **English and Hebrew** (`frontend/src/i18n/`).
- Write in plain English: short sentences, no jargon the reader needs to look up.
- **Ask what "done" means** before building, unless the request says. For a small fix whose outcome is plain, state your own and go on. **A review fix that changes behaviour users notice is the owner's question**, never a quiet fix ([0134](docs/decisions/0134-2026-11-09-from-request-to-main.md)).
- **Put repository rules in the guides and skills.** Session memory keeps only the state of the work, and a new rule until the PR that writes it down merges ([0134](docs/decisions/0134-2026-11-09-from-request-to-main.md)).

## Code Review Guidelines
When reviewing a pull request (including automated Codex Cloud reviews, [0163](docs/decisions/0163-2027-01-02-codex-cloud-pr-reviews.md)):
1. **Guides and decisions first.** Flag anything that breaks a linked guide (including the review checklist in [docs/guides/testing.md](docs/guides/testing.md) for PRs with tests) or goes against an accepted record in [docs/decisions/](docs/decisions/README.md). Name the rule and link the file. Examples: test data defined inside a test body; an accepted decision record edited instead of superseded; a product or technical choice without a decision record; user-facing text missing English or Hebrew; review fixes squashed into reviewed commits; commit messages missing a user-facing summary or body.
2. **Maintainability.** Flag duplication that should be shared, unclear names, functions doing several jobs, dead or speculative code, comments that don't match the code, and tests checking implementation details over behaviour.
3. **Clear bugs.** Report bugs noticed along the way.
4. **Skip linter territory and noise.** Ignore anything `ruff`, `mypy`, ESLint, Prettier, or `tsc` already enforce, and pure style preferences no guide states. Don't repeat points already raised on the PR unless the latest commits didn't address them. Write in plain English: short sentences, no jargon.
