# 0162 — One workflow for coding assistants

- **Date:** 2027-01-01
- **Status:** Accepted
- **Refines:** [0134](0134-2026-11-09-from-request-to-main.md) (where sessions find the workflow and how new choices are marked)

## Context

The owner asked in [PR #215](https://github.com/reznik-gev/MusicalChairs/pull/215) for Claude, GPT and Gemini sessions to follow the same repository rules. The first version copied the instructions and skills. Review found that the copies already differed on when the session asks the review bot to look again.

## Options considered

- **One copy with short client entry files** ✅. Clients start from their existing entry points and can read the shared rules directly on any checkout.
- Separate full copies. Each change needs a second edit and a check to catch drift.
- Git symlinks. Windows checkouts without symlink support get plain text paths in place of skill documents.

## Decision

1. Claude, GPT and Gemini sessions use the same workflow. *(The owner's choice)*
2. Keep the repository rules in [AGENTS.md](../../AGENTS.md) and the full skills in [`.agents/skills/`](../../.agents/skills/). [CLAUDE.md](../../CLAUDE.md), [GEMINI.md](../../GEMINI.md) and the Claude Code skill entries direct clients to those files. Clients can open the skill links directly. *(Agent's choice)*
3. Mark details decided by the session as *(Agent's choice)* in new records. Earlier records keep their original text under [0126](0126-2026-11-08-what-may-change-in-an-accepted-record.md). Commit trailers credit the assistant that did the work and use the existing owner and App identity rules. *(Agent's choice)*

## Consequences

The Git and change guides link the shared rules and skills. Every session follows the same review steps, including the `@claude review` comment after a round that changes code or docs, and checks the same Git hooks. Client testing checks that each assistant reaches the shared rules and can explain the review steps.
