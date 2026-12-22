---
name: website-ux-audit
description: "Audit a website codebase for usability and accessibility problems that cost real users time or work: lost form drafts, errors people cannot find, small touch targets, invisible focus, low contrast, login walls, silent failures, unshareable filter state, vague pages that hide cost or audience, broken share previews, critical paths with no confirmation, state that lies, React effects that flicker, race, or refetch what a cache should hold, dishonest measurement, and slow or shifting pages. Use when asked to audit, review, or improve website UX, usability, accessibility, forms, or conversion friction, or to turn UX findings into small verified fixes. Read-only audit first; code changes only with explicit authorization."
license: MIT
metadata:
  version: "1.1.0"
---

# Website UX Audit

Portable skill for coding agents (Muse, Claude, Codex, or any agent that can read files and run shell commands) and for humans. No vendor-specific tools are required.

Principles live in `references/principles.md` with stable IDs (`UX-FORM-01`, `UX-A11Y-01`, and so on). Anti-patterns live in `references/anti-patterns.md`. Fix playbooks live in `references/fixes/`. Report templates live in `templates/`.

## Rules that do not bend

1. **Read-only first.** An audit changes nothing. Fix code only when the user authorizes fixes, and only the fixes they authorized.
2. **Never invent a finding from grep alone.** A scanner hit or search match is a lead. Open the file, read the surrounding code, confirm the element is rendered, reachable, and not already handled by a parent, theme, library, or global rule. If you cannot confirm, label it unconfirmed or drop it.
3. **Evidence or it does not ship.** Every finding carries `file:line`, the principle ID, severity, confidence, and who it hurts and how.
4. **Never touch production, secrets, or credentials.** Do not read `.env` files, keys, or tokens. Do not deploy, migrate, or change infrastructure as part of a UX fix.
5. **Respect the existing design system.** Fix tokens and shared components before call sites. Do not import a new component library, palette, or typeface to fix a focus ring.
6. **Accessibility is not optional polish.** WCAG failures are findings, not suggestions. Do not trade a visible focus ring or contrast for a cleaner screenshot.
7. **No dark patterns.** Never recommend anything in `references/anti-patterns.md`, even if it would raise a conversion number.
8. **Say what you did not verify.** Static code reading cannot prove latency, layout shift, screen reader output, or visual result. List those gaps plainly.

## Workflow

### 1. Scope and stack

- Confirm the repo path, branch, and which surfaces matter (public pages, forms, admin). Ask only if scope is genuinely unclear; otherwise state your assumption.
- Identify the stack from the repo itself: framework, router, component library, design tokens or theme file, form library, test and build commands (`package.json`, `Makefile`, README, CI config).
- Find the funnel: the forms and pages where a user gives time, data, or money. Audit those first. A broken application form outranks a misaligned footer.
- Note what already works. An audit that only lists failures gets ignored and risks breaking good patterns. Name the best existing pattern for each problem so fixes copy the repo, not the internet.

### 2. Read-only audit

Optional static scan, if this repo's scanner is present:

```bash
python3 scripts/ux_audit.py <repo-path> --format both
```

Treat scanner output as leads, per rule 2. Then read code by principle area:

- Forms: `UX-FORM-01` to `UX-FORM-04`. Draft survival, error placement, autocomplete and input types, login walls.
- Actions: `UX-ACT-01`, `UX-ACT-02`. One primary action, target size.
- Accessibility: `UX-A11Y-01` to `UX-A11Y-04`. Focus, contrast, labels, reduced motion.
- Feedback: `UX-FEED-01` to `UX-FEED-04`. Loading, truthful error and empty states, toasts, undo.
- Navigation and search: `UX-NAV-01`, `UX-SEARCH-01`.
- Mobile, performance, type: `UX-MOB-01`, `UX-PERF-01`, `UX-TYPE-01`.
- Content and trust: `UX-CONTENT-01`, `UX-CONTENT-02`. Plain hero, deciding facts on cards, help at the doubt point, findable policy pages, honest dated proof.
- Metadata, flow, state, measurement: `UX-META-01`, `UX-FLOW-01`, `UX-STATE-01`, `UX-STATE-02`, `UX-MEASURE-01`.
- React effects (`UX-STATE-02`): check `package.json` first (React version, router, query library, compiler, lint preset), then read effects on key pages for user-visible harm only. Do not count `useEffect` calls, do not recommend banning them, and give no Server Component advice to a Pages Router site. The scanner covers the deterministic leads (no hooks linter, rotating credential in deps, duplicate endpoints, missing cleanup); derived state, races, waterfalls, and per-item fetching are yours to read, because regex precision there was measured and it is bad.

### Manual and runtime checklist

Static reading cannot settle these. Run what the environment allows, and list the rest as not verified:

- Complete the critical path end to end at 360px and on a real phone if available, signed out, slow network, through upload or payment to the confirmation. Try the closed, full, and already-submitted paths.
- Five-second test per key page: what is this, for whom, what next. Reach every primary audience from home. Compare two cards without opening either.
- Select every optional thing and read the cart or record back. Kill the network mid-submit. Resize, rotate, reload, and press Back mid-form.
- Keyboard only: tab the funnel, watch focus under sticky bars, open and escape menus. Turn on reduced motion. Zoom to 200%.
- Intermediate viewports (tablet, split-screen, near-square), not only phone and desktop. On-screen keyboard open on the longest form.
- Paste key URLs where people share them and check the preview; open several pages and read the tabs.
- Decline consent and watch what still loads. Block the API and load every key page: error must not read as empty.
- Submit an empty long form from the bottom; paste a one-time code; use autofill.
- React apps: network tab on the busiest listing and dashboard (duplicate requests, one request per tile, waterfalls). Press Back and watch for a spinner where a cache should be. Refocus the tab and watch for a refetch flash. Switch an in-page selector fast on a throttled network; the older response must not win. Sort a table, then change a filter: is the sort still there? Submit, then reload: no second POST or toast.

Check shared tokens and theme files before counting call sites. One small button token is one finding with many victims, not 200 findings.

### 3. Findings

Use `templates/audit-report.md`. For each finding:

| Field | Meaning |
|---|---|
| ID | Principle ID from `references/principles.md` |
| Evidence | `file:line`, plus the exact code or value |
| Severity | Critical: loses work, blocks a task, or lies about state. High: blocks some users or a common path. Medium: slows or confuses. Low: polish |
| Confidence | High: read and confirmed in context. Medium: confirmed in code, runtime not checked. Low: lead only |
| Impact | Who, on which page, doing what |
| Fix | Smallest correct change, and the existing repo pattern to copy |
| Effort / risk | S, M, or L, and what could break |

Separate confirmed findings from leads. Do not pad the count.

### 4. Rank the top fixes

Rank by user cost, not by how easy the fix is to describe:

1. People lose work they were told was saved.
2. A button looks dead, or an error renders where nobody is looking.
3. The interface lies: an outage shown as "nothing here", a success with no message.
4. A group of users cannot complete the task at all (keyboard, low vision, touch).
5. The main page has no obvious next action, or never says what it is, for whom, or what it costs.
6. Everything else.

Recommend a short list (three to five) with effort and risk. Say what you would skip and why.

### 5. Fix, only with authorization

- One concern per pull request. Tokens in one PR, form errors in another, URL state in a third.
- Start with the smallest surface that proves the pattern (one form, one listing), then reuse it.
- Follow `references/fixes/` playbooks, adapted to the repo's stack and conventions. Snippets there are illustrative; the repo's own patterns win.
- Do not change auth rules, validation rules, or data models under cover of a UX fix. Surface those as decisions for the owner.
- Keep diffs reviewable. If a fix needs a design-system change, say so and stop for approval.

### 6. Verify

- Run the repo's own tests, type check, lint, and production build. Report exact commands and results.
- Screenshot before and after for visual changes, desktop and mobile widths, when tooling allows.
- Keyboard pass: tab through changed surfaces, confirm visible focus and no traps.
- Check contrast numbers for changed colors; do not eyeball them.
- Test the failure paths you touched: API error, empty result, expired draft, double submit.
- A fix is done when a check proves it, not when the code looks right.

### 7. Report

Use `templates/pr-description.md` for fixes. Always include:

- What changed and which principle IDs it addresses.
- Verification actually run, with results.
- **Not verified:** runtime latency, real devices, screen readers, backend constraints, anything you sampled instead of reading fully.
- Follow-ups you deliberately left out.

## Common traps

- Claiming WCAG AA requires 44px targets. It does not. See `UX-ACT-02`.
- Treating 400ms as a measured law. See `UX-FEED-01`.
- Counting `outline: none` hits without checking for a replacement focus style.
- Recommending a fuzzy search library before trying tokenized search.
- Mounting a toast provider without checking for double toasts from a second system.
- Removing a login gate without checking what the backend needs the account for.
- Adding animation to frequent actions. Frequent actions should be instant.
- Reporting a proposal, a draft, or a scanner hit as a shipped fact.
- Calling 1200x630 an Open Graph standard. The protocol sets no size; it is a platform recommendation. See `UX-META-01`.
- Recommending a `useEffect` ban, a `useMountEffect` wrapper, `setTimeout 0`, or a router migration as a UX fix. See `UX-STATE-02`: lint preset first, harm named per finding, legitimate external sync left alone.
- Giving legal or compliance advice, quoting unsourced conversion statistics, or judging performance from one lab run.
