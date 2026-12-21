# Website UX Audit Skill

Audit a website codebase for the usability and accessibility problems that actually cost people time or work, then fix them in small verified chunks. Built for coding agents and humans. No vendor lock-in.

It looks for lost form drafts, errors rendered where nobody is looking, buttons too small to tap, invisible keyboard focus, faint text used for real content, login walls in front of forms, outages shown as "nothing here", silent admin failures, filter state that dies on Back, pages that shift under your finger, heroes that never say what the thing is, cards with no cost or date, broken share previews, closed forms still taking submissions, selected add-ons that never arrive, React effects that flash stale data or refetch what a cache should hold, and measurement that tracks first and asks later.

26 checks with stable IDs, grounded in primary sources: WCAG 2.2, Apple Human Interface Guidelines, Material Design, Nielsen Norman Group heuristics, web.dev, MDN, the Open Graph protocol, and React's own documentation. Thresholds say which level they belong to. Example: WCAG AA target size is 24x24 CSS px (SC 2.5.8, with exceptions), 44x44 is AAA (SC 2.5.5) and Apple HIG default, Material asks 48dp. This repo will not tell you 44px is an AA requirement, because it is not.

## Quick start

### With a coding agent

Point your agent at this repo and ask:

```text
Read SKILL.md in website-ux-audit-skill, then audit ~/code/my-site.
Read-only. Rank the top three fixes with evidence.
```

Install locations vary by agent. Common patterns:

- Muse: copy or symlink this folder into your skills directory, or reference `SKILL.md` from your project instructions.
- Codex: reference `SKILL.md` from `AGENTS.md`, or place the folder where your Codex setup loads skills.
- Muse and other agents: add the folder as a custom skill, or just tell the agent to read `SKILL.md` first.
- Any agent with file and shell access works. The skill uses no vendor-specific tools.

### Scanner (optional, static leads)

```bash
python3 scripts/ux_audit.py <repo-path> --format both
```

Scanner output is leads, not findings. Every hit gets confirmed in context before it enters a report. That rule is the point of this repo.

### Humans

Read `references/principles.md`, start with your funnel forms, and use `templates/audit-report.md`.

## Workflow

```mermaid
flowchart TD
    A[Scope and stack] --> B[Read-only audit]
    B --> C[Scanner leads, if used]
    C --> D[Confirm every hit in context]
    B --> D
    D --> E[Findings: file and line, severity, confidence, impact]
    E --> F[Ranked top fixes]
    F --> G{Fixes authorized?}
    G -- No --> H[Report, including not verified]
    G -- Yes --> I[One concern per PR]
    I --> J[Tests, build, screenshots, keyboard, failure paths]
    J --> H
```

## Example output (illustrative)

Invented site, real format. Not a report about any actual codebase.

| ID | Finding | Evidence | Severity | Confidence |
|---|---|---|---|---|
| UX-FORM-01 | Drafts expire in 24 hours; banner promises "come back later"; step not saved | `src/hooks/useDraft.js:39` | Critical | High |
| UX-FORM-02 | One error at a time, above the form, no scroll; messages built from camelCase keys | `src/pages/apply.js:710` | Critical | High |
| UX-ACT-02 | Shared button token about 37px tall; filter chips about 20px, below the 24px AA floor | `src/design/tokens.js:127` | High | Medium, measure rendered |
| UX-FEED-02 | API error renders as "No events right now" | `src/hooks/useEvents.js:52` | High | High |
| UX-SEARCH-01 | Whole-query substring search; filter state not in URL, Back resets to page 1 | `src/components/List.js:88` | High | High |

Top fix: drafts and inline errors first. People are losing work they were told was saved. Not verified: runtime latency, screen readers, backend auth constraints.

## What is in here

- `SKILL.md` - the agent workflow and the rules that do not bend
- `references/principles.md` - 26 checks: rule, why, primary source, detection, fix, false positives, severity
- `references/anti-patterns.md` - dark patterns and polish traps, never recommendations
- `references/fixes/` - playbooks: draft persistence, inline form errors, focus and target tokens, error and empty states, URL filter state, route progress and loading, you might not need an effect
- `templates/` - audit report and PR description
- `scripts/`, `tests/` - static scanner and its tests

## Coverage

Forms and drafts, actions and target size, focus, contrast, labels and motion, loading, error and empty states, toasts and undo, wayfinding, search and filters, mobile data, performance, typography, content clarity and trust, titles and share previews, the critical path and its confirmation, visible state versus system state, React effects judged by user-visible harm rather than count, and honest measurement. Plus a manual and runtime checklist in `SKILL.md`, because code reading alone cannot prove a phone checkout works.

## Safety model

- Read-only audit first. Code changes only with explicit authorization, one concern per PR.
- Never invent a finding from grep alone. Confirm in context, or label it a lead.
- Never touch production, secrets, credentials, or infrastructure.
- Never persist passwords, payment data, or one-time codes.
- No dark patterns, even when asked for the metric.
- Accessibility is not optional polish.
- Every report says what was not verified. Static reading cannot prove latency, layout shift, or screen reader output.

## Credits

Inspired by a review of public UX short-form videos; principles independently sourced from the primary references cited in `references/principles.md`. No endorsement is claimed.

Code written by Tarry (Muse) - Model: Muse Wonder, Effort: xhigh

## License

MIT. Copyright 2026 Opportunity Hack. See `LICENSE`.
