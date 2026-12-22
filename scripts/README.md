# ux_audit.py

Static UX scanner. Python 3.9+ standard library only, nothing to install.
It produces leads with honest confidence, not verdicts: confirm every hit
in context before it enters a report.

```bash
python3 scripts/ux_audit.py <repo-path>                      # Markdown to stdout
python3 scripts/ux_audit.py <repo-path> --output /tmp/audit  # ux-audit.md + ux-audit.json
python3 scripts/ux_audit.py <repo-path> --format json        # JSON to stdout
python3 scripts/ux_audit.py <repo-path> --fail-on high       # CI gate, exit 1
```

Exit codes: 0 the scan ran, 1 the `--fail-on` threshold was met, 2 tool
error. Findings alone never fail a run. The scanned repo is never modified.

## What it checks

Heuristics mapped to the principle IDs in `references/principles.md`, each
with file, line, severity, confidence (possible, likely, confirmed),
evidence, why, and a fix pointer. Confirmed is reserved for facts measured
from the repo: contrast ratios computed from literal hex tokens, and image
file size. Everything grep-shaped stays possible or likely.

Covered where static reading is honest: short draft expiry, single
top-level form errors, Enter submitting a multi-step form, missing
autocomplete and semantic input types, control heights estimated from
font and padding, outline removal, missing global focus style, token
contrast, unlabelled icon buttons and images, animation without a
reduced-motion check, missing route-change feedback in the app shell,
swallowed fetch failures, toast calls with no provider mounted, native
confirm dialogs, nav without current-page state, whole-query substring
search, listing state missing from the URL, scroll-only tables, large
images, tiny type, page metadata (UX-META-01), and the React effect
leads whose precision survives regex (UX-STATE-02, below).

Metadata, without the framework flood: Next.js route files (pages router
and app-router `page.*`) and, when no framework owns routing, standalone
HTML pages are checked for title, meta description, and share tags. If a
shell renders metadata globally (`_app` reading props, `_document`, a root
layout export), pages with no page-level signals collapse into one
aggregate possible lead instead of per-page guesses. Dynamic mechanisms
(metadata exports, `generateMetadata`, SEO components, open-graph props)
are recognized, not field-checked. Literal facts are reported either way:
the same `<title>` text on multiple pages, a relative `og:image`, and
`noindex` - high in the shell, one aggregate verify-intent lead per page
set, since cart and admin pages usually mean it. Alt text stays under
UX-A11Y-03, so it is never double-counted. The actual share preview is a
manual check; source cannot show what a chat app crops.

Effects, narrowly on purpose. A balanced-parenthesis reader over masked
source (no AST, no following calls into helpers) reports: React effects
with no eslint-plugin-react-hooks or bundled config in package.json, a
rotating credential (accessToken and friends, ref syncs excluded) in a
dependency array, async callbacks, missing dependency arrays,
subscriptions with no cleanup seen, the same GET endpoint template
fetched from 3+ files (low, possible, top 10), and exhaustive-deps
disables as one low inventory lead. Measured against a hand
classification of 519 effects in a real Next.js site, the tempting
checks were rejected: "effect only setStates" was 76% false positives as
a bug claim, literal unprotected fetch caught 26% of unprotected
fetching at about 38% false positives, fetch-inside-map by co-occurrence
about 90% false, and disables as bugs 91 to 100% false. Derived state,
races, waterfalls, and per-item fetching are manual checks in every
report. Effect count is never a finding.

Not covered, listed as manual checks in every report instead: login walls
(UX-FORM-04), content and deciding facts (UX-CONTENT-01), trust pages and
honest proof (UX-CONTENT-02), share previews (UX-META-01), the critical
path end to end (UX-FLOW-01), visible state versus system state
(UX-STATE-01), consent and honest measurement (UX-MEASURE-01), one
primary action, empty-state truth at runtime, undo, sticky actions,
prefill, real latency, CLS, LCP, and the effect harm only reading can
see. 26 principle IDs in total: 20 scannable, 6 manual-only.

Stack detection reads `package.json` and file extensions: Next.js, React,
Nuxt, Vue, SvelteKit, Svelte, Angular, Astro, plain HTML/CSS, plus common
libraries (MUI, Tailwind, notistack, and friends). CSS, SCSS, Vue and
Svelte single-file components, and CSS-in-JS objects (MUI `sx`, emotion,
styled-components style objects) are all read.

## Configuration

Optional, in the scanned repo root:

- `.ux-audit-ignore`: one glob per line, `#` comments.
- `.ux-audit.json`: `{"ignore": ["src/legacy/*"], "disable": ["UX-NAV-01"], "large_image_kb": 500}`

`node_modules`, build output, tests, fixtures, and minified files are
skipped by default. Per-file caps keep one noisy file from flooding the
report, so counts are floors, not totals.

## Tests

```bash
python3 -m unittest discover -s tests -v
```

The contract: `tests/fixtures/bad-site` triggers every principle a static
scan can see (metadata included: missing title, duplicate title, relative
`og:image`, `noindex`), manual-only principles never appear as findings,
a global head downgrades to one aggregate lead, correct effects (ref
sync, cleanup, token presence) stay silent, and
`tests/fixtures/good-site`, which fixes exactly those things, stays
silent. If a new check breaks the good fixture, the check is probably
wrong, not the fixture.

A real run, with counts and false-positive notes:
`examples/ohack-dev-summary.md`.
