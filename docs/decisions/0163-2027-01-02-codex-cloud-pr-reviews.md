# 0163 — Codex Cloud replaces the Claude GitHub review bot

- **Date:** 2027-01-02
- **Status:** Accepted
- **Supersedes:** [0101](0101-2026-10-19-claude-reviews-only.md)
- **Refines:** [0134](0134-2026-11-09-from-request-to-main.md) (the review bot trigger and login), [0153](0153-2026-11-22-when-sessions-use-github-auto-merge.md) (checking whether a review is still running before merging)

## Context
The owner cancelled the Anthropic subscription that funded `CLAUDE_CODE_OAUTH_TOKEN` in `.github/workflows/claude.yml` and `.github/workflows/claude-code-review.yml`. Neither Google AI Pro nor ChatGPT Plus permits reusing personal OAuth tokens inside GitHub-hosted Actions runners under their terms of service, and Musical Chairs is a public repository where self-hosted runners carry untrusted PR risks.

ChatGPT Plus includes OpenAI's hosted **Codex Cloud** GitHub code reviewer (`chatgpt-codex-connector`), which reviews PRs on the subscription quota, responds to `@codex review`, and reads `AGENTS.md`.

## Options considered
- **Codex Cloud GitHub code review (`@codex review`)** ✅. Covered by the owner's ChatGPT Plus subscription at no extra API cost, reads `AGENTS.md`, and requires no GitHub Actions secrets.
- **Generic GitHub Actions bot (`opencode` or `agy`) with API billing (`OPENROUTER_API_KEY` or `GEMINI_API_KEY`).** Model-configurable (e.g. Gemini Neon on Medium), but adds pay-as-you-go API billing when an included subscription option is available.
- **Keep Claude GitHub workflows.** Blocked by the cancelled Anthropic subscription.

## Decision
1. Remove `.github/workflows/claude.yml` and `.github/workflows/claude-code-review.yml` and use **Codex Cloud** (`chatgpt-codex-connector`) for GitHub PR reviews. *(The owner's choice)*
2. Put Musical Chairs' review checklist—guides and decisions first, maintainability second, clear bugs third, skipping linter territory—in a `## Code Review Guidelines` section of [AGENTS.md](../../AGENTS.md) so Codex Cloud applies it automatically. *(Agent's choice)*
3. Re-reviews are requested by commenting `@codex review` on the PR, replacing `@claude review`. *(The owner's choice)*
4. Coding sessions treat threads authored solely by `chatgpt-codex-connector` (or `github-actions` on older PRs) as review-bot threads that they may reply to and resolve once fixed or explained. *(Agent's choice)*
5. Because Codex Cloud does not run as a GitHub Actions workflow, [`merge-pr`](../../.agents/skills/merge-pr/SKILL.md) checks for an in-progress Codex review (such as a pending 👀 reaction on the PR or latest `@codex review` comment with no newer review) instead of polling `claude-code-review.yml`. *(Agent's choice)*

## Consequences
- The owner connects `reznik-gev/MusicalChairs` in ChatGPT Codex settings (`chatgpt.com/codex/settings`), enables code review, and removes the unused `CLAUDE_CODE_OAUTH_TOKEN` repository secret.
- [docs/guides/git.md](../guides/git.md), [prepare-pr-for-review](../../.agents/skills/prepare-pr-for-review/SKILL.md), and [merge-pr](../../.agents/skills/merge-pr/SKILL.md) update the bot trigger, login, and pre-merge check.
- General Q&A via `@claude` on issues and PRs is retired; coding and questions happen in local assistant sessions.
