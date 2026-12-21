# Example: scanner run on ohack.dev

A real run, summarized honestly. Opportunity Hack is a nonprofit that runs
hackathons where teams build free software for other nonprofits, and
ohack.dev is its public site. The frontend repo is public and this summary
was written with the owner's permission. It shows what the static scanner
is good for (leads, ranked) and what it is not (a verdict, a grade, or a
substitute for using the site).

## The run

- Date: Dec 21, 2026
- Target: frontend-ohack.dev, `develop` snapshot at commit `9ee073cfa`,
  exported read-only. The clone was not modified.
- Stack detected: Next.js, React, MUI, notistack
- Scanned: 797 source files, 9 images
- Command: `python3 scripts/ux_audit.py <snapshot> --output <dir>`
- Result: **565 findings** - 30 high, 350 medium, 185 low.
  Confidence: **3 confirmed, 181 likely, 381 possible.**

Read that confidence line first. 381 of 565 are "possible", which means a
lead for a human, not a defect. Per-file caps also apply, so every count
below is a floor, not a total. A site does not have "565 UX bugs" because
a grep-shaped tool printed 565 lines.

## Counts by principle

| Principle | Name | Findings |
|---|---|---:|
| UX-A11Y-01 | Visible keyboard focus | 18 |
| UX-A11Y-02 | Contrast in every state | 1 |
| UX-A11Y-03 | Labels for icons and inputs | 138 |
| UX-A11Y-04 | Reduced motion | 12 |
| UX-ACT-01 | One primary action | 47 |
| UX-ACT-02 | Touch targets | 6 |
| UX-FEED-01 | Loading and route-change feedback | 1 |
| UX-FEED-02 | Errors and empty states tell the truth | 41 |
| UX-FEED-03 | Success and failure are confirmed | 2 |
| UX-FEED-04 | Undo beats confirmation dialogs | 9 |
| UX-FORM-01 | Drafts survive | 1 |
| UX-FORM-02 | Inline errors that explain the fix | 21 |
| UX-FORM-03 | Autocomplete and correct input types | 104 |
| UX-META-01 | Titles and share previews | 2 |
| UX-MOB-01 | Mobile tables | 37 |
| UX-NAV-01 | Wayfinding | 10 |
| UX-PERF-01 | Images and layout shift | 20 |
| UX-SEARCH-01 | Forgiving search, filters, URL state | 79 |
| UX-TYPE-01 | Typography | 16 |

That is all 19 principles a static scan can honestly see. The other 6 of
the 25 (UX-FORM-04, UX-CONTENT-01, UX-CONTENT-02, UX-FLOW-01, UX-STATE-01,
UX-MEASURE-01) came out as manual checks, 22 lines in total, not as
findings.

## What it caught that mattered

The top of the ranked list is mostly single, specific hits, which is the
ranking working as intended: severity and confidence first, volume capped.

- **UX-FORM-01, draft expiry (high, likely).** One hit:
  `src/hooks/use-form-persistence.js:34`, a saved draft treated as recent
  only under 24 hours. Application forms are exactly the kind people
  start on Friday and finish on Sunday. One line, whole-funnel impact.
- **UX-FEED-03, toast provider (high, likely).** 42 notistack calls in 8
  files, no provider tag anywhere in the repo. If that holds at runtime,
  success and failure both look like nothing happened. Static evidence
  only; the fix starts with performing one of those actions and watching.
- **UX-A11Y-02, contrast token (high, confirmed).** `--faint #8A8F9A` on
  `--paper #FBFAF6` computes to 3.10:1, under the 4.5:1 normal-text
  ratio, with 60 `var()` uses in the repo. The ratio is arithmetic; what
  needs a human is whether those uses carry counts and dates or only
  decoration.
- **UX-FORM-02, form errors (21).** 16 files with a single top-level
  error string and no per-field errors object, plus 5 multi-step
  application forms (hacker, judge, mentor, sponsor, volunteer) where
  Enter may submit the whole form. All "possible": a submit handler that
  checks the step is fine, so each needs a two-minute test, not a rewrite
  on faith.
- **UX-FORM-03, autocomplete (104 in 58 files, likely).** The largest
  single class, and usually the cheapest fix per field: tokens and
  semantic types, phone keypad included.
- **UX-A11Y-03, labels (138).** 35 icon buttons with no accessible label,
  61 labelled by tooltip only (nothing on touch), 30 placeholder-may-be-
  the-only-label, 12 images without alt. Alt text lives here, not in
  UX-META-01, so it is never double-counted.
- **UX-ACT-02, targets (6, possible).** Including the shared `.ohx-btn`
  style estimated at about 37px tall from font, line-height, and padding.
  An estimate, labeled as one: measure the rendered box before claiming
  anything. 44px is the usable target, not a WCAG AA requirement.
- **UX-PERF-01, images (20).** The other two confirmed findings are file
  sizes: a 1,114 KB PNG and a 478 KB JPG. Size is a fact; harm depends on
  where they load and what the image pipeline serves.
- **UX-SEARCH-01 (79) and UX-FEED-02 (41).** Whole-query substring search
  and listing state missing from the URL, and fetch catches with no error
  state. Both classes are "possible" heavy and need the consumer traced
  before they enter a report.

## UX-META-01 on a real Next.js app: 2 findings, not 150

This site renders metadata globally: `_app.js` reads the page title and
open-graph data from props. A naive check would flag every route file
without a literal `<title>` in source. Instead the scanner emitted two
aggregate leads:

- **42 of 150 route files show no page-level metadata signals** (medium,
  possible). The first examples are admin pages, which may be fine to
  leave plain. The work is checking the rendered head of a few, funnel
  pages first, not editing 42 files.
- **25 page files set `noindex`** (low, possible): 404, 500, admin,
  judging, and similar. Most look deliberate. The lead is reading the
  list for a public page hiding in it.

No duplicate literal titles, no relative `og:image`, and no sitewide
`noindex` in the shell were found. That is absence of a static hit, not a
pass: the manual check still says paste key URLs into the channels people
actually use and look at the preview.

## What it missed, by design

Nothing here says whether the primary task works. The manual checks carry
the questions that decide the audit:

- UX-FLOW-01: apply end to end on a phone on a slow network, then try the
  closed and already-submitted paths. Is success a real confirmation with
  what happens next and by when?
- UX-CONTENT-01/02: five-second test, deciding facts on cards, contact
  and policy pages one step from the form, dated proof.
- UX-STATE-01: select everything, read the record, kill the network
  mid-submit, rotate mid-form.
- UX-MEASURE-01: trackers with consent declined, field data instead of
  one lab score.
- UX-FORM-04: every key form signed out. UX-ACT-01: one primary action
  per key page (the 47 static hits are only unexplained disabled
  controls, not a judgment about the hero).
- Real latency, LCP, CLS, rendered target sizes, focus order, and
  contrast on images or alpha. Source text cannot see any of them.

## False positives to expect

- MUI and design-system wrappers: labels, padding, and focus rings can
  arrive from a theme or spread props the scan cannot follow.
- "Possible" classes by construction: placeholder-only labels (a wrapping
  `<label>` is invisible here), disabled controls (the explanation may
  sit further away), swallowed fetches (a caller may handle it), tables
  that scroll (admin desktop tables may be a documented choice).
- Metadata supplied through a layout component or a data object with
  names the scanner does not recognize lands in the aggregate lead.
- Deliberate `noindex`, decorative small type, and native confirm dialogs
  on genuinely destructive admin actions.

Budget for it: confirm every hit in context, drop what does not hold, and
report only what survived. The scanner's job is to make the first hour of
an audit cheap, not to write the audit.
