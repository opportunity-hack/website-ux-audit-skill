# Principles

26 checks with stable IDs. The scanner, reports, and fix playbooks all use these IDs. Thresholds were checked against primary sources on Dec 21, 2026.

Primary sources used throughout:

- WCAG 2.2, W3C Recommendation: https://www.w3.org/TR/WCAG22/
- Understanding SC 2.5.8 Target Size (Minimum): https://www.w3.org/WAI/WCAG22/Understanding/target-size-minimum.html
- Understanding SC 2.5.5 Target Size (Enhanced): https://www.w3.org/WAI/WCAG22/Understanding/target-size-enhanced.html
- Apple Human Interface Guidelines, Accessibility: https://developer.apple.com/design/human-interface-guidelines/accessibility
- Material Design 3, Accessibility: https://m3.material.io/foundations/overview/principles
- Nielsen Norman Group, 10 Usability Heuristics: https://www.nngroup.com/articles/ten-usability-heuristics/
- web.dev, Web Vitals: https://web.dev/articles/vitals
- MDN, HTML autocomplete attribute: https://developer.mozilla.org/en-US/docs/Web/HTML/Reference/Attributes/autocomplete
- MDN, prefers-reduced-motion: https://developer.mozilla.org/en-US/docs/Web/CSS/Reference/At-rules/@media/prefers-reduced-motion
- The Open Graph protocol: https://ogp.me/
- Meta for Developers, Images in Link Shares: https://developers.facebook.com/documentation/sharing/webmasters/images
- web.dev, Web Vitals field measurement best practices: https://web.dev/articles/vitals-field-measurement-best-practices
- React, You Might Not Need an Effect: https://react.dev/learn/you-might-not-need-an-effect
- React, Synchronizing with Effects: https://react.dev/learn/synchronizing-with-effects
- React, eslint-plugin-react-hooks: https://react.dev/reference/eslint-plugin-react-hooks

Severity defaults below are starting points. A finding on the main funnel outranks the same finding in a rarely used admin screen.

---

## UX-FORM-01: Drafts survive as long as you promised

- **Rule:** Any long or multi-step form saves a draft automatically, restores values and the current step, shows that a draft was restored, and offers a clear way to start over. Retention matches the copy. If the banner says "come back later", 24 hours is a lie for a form people fill in over a weekend.
- **Why:** Lost work is the most expensive UX failure. Nielsen heuristic 3, user control and freedom; heuristic 5, error prevention.
- **Source:** NN/g heuristics (above). WCAG 2.2 SC 3.3.7 Redundant Entry (AA) also pushes against making people re-enter information they already gave.
- **Detect, static:** persistence hooks and their expiry constants; forms with many fields and no draft; save paths that some setters bypass (uploads, custom pickers); step state not serialized.
- **Detect, runtime/manual:** fill half a form, close the tab, return the next day, on a second device if drafts are server-side.
- **Fix:** `references/fixes/draft-persistence.md`. Extend expiry to the real completion window, save step, route every setter through one save path, show a restored notice.
- **False positives:** short forms (search, login), sensitive fields that must not persist (passwords, payment data, one-time codes). Never persist secrets in local storage.
- **Severity:** Critical when work is lost after a save promise. High when a long form has no draft at all.

## UX-FORM-02: Errors appear where the person is looking, all at once, in human words

- **Rule:** Validate a step or form in one pass and report every problem. Mark each field, put the message next to it, say how to fix it, use the field's visible label (never a camelCase key), and move focus or scroll to the first problem. Enter in a multi-step form means Next, not full submit. Show format hints and password rules before entry. Mark optional fields. Explain disabled buttons. Require only what the task needs: a phone number, tip, or account detail with no task reason stays optional or goes.
- **Why:** One error at a time, rendered off screen, makes Next look like a dead button. Nielsen heuristic 9, help users recognize, diagnose, and recover from errors.
- **Source:** WCAG 2.2 SC 3.3.1 Error Identification (A), 3.3.2 Labels or Instructions (A), 3.3.3 Error Suggestion (AA); NN/g heuristics.
- **Detect, static:** single top-level error string; first-failure returns; messages built from object keys; error alert far from the submit button with no scroll or focus; `onSubmit` calling full submit in a wizard; required markers validation never checks.
- **Detect, runtime/manual:** submit an empty long step from the bottom of the page. Count clicks needed to learn all problems.
- **Fix:** `references/fixes/inline-form-errors.md`.
- **False positives:** server errors that genuinely apply to the whole form; native validation that is intentional and tested.
- **Severity:** Critical when a submit appears to do nothing. High otherwise on funnel forms.

## UX-FORM-03: Autocomplete, input types, and prefill

- **Rule:** Every personal-data field carries the right `autocomplete` token (`name`, `email`, `tel`, `organization`, `street-address`, `postal-code`, `current-password`, `new-password`, `one-time-code`) and input type (`type="email"`, `type="tel"`, `type="url"`), plus `inputmode` where type alone is not enough. Prefill from the signed-in profile, only into empty fields. Inputs at 16px or larger on mobile avoid iOS focus zoom. One-time codes get one field with `autocomplete="one-time-code"` where possible; segmented fields must accept paste, autofill, and backspace without trapping focus. Never prefill consent, upsell quantities, or a guessed country that silently changes price or terms.
- **Why:** Browsers and password managers already know this data. Retyping it on a phone is slow and error prone.
- **Source:** MDN autocomplete (above); WCAG 2.2 SC 1.3.5 Identify Input Purpose (AA).
- **Detect, static:** forms with zero positive `autocomplete` attributes; phone fields as plain text; profile data read by one form and ignored by its siblings.
- **Detect, runtime/manual:** open the form on a phone with saved details. Check keyboards.
- **Fix:** add tokens and types field by field; reuse the repo's best prefill pattern. Do not set `autocomplete="off"` on personal data to look secure. It does not help, and browsers may ignore it on sign-in fields.
- **False positives:** fields about a third party (a nominee's email), one-off codes other than the user's own, search boxes.
- **Severity:** Medium, High on long mobile forms. Effort is usually small.

## UX-FORM-04: No login wall before value

- **Rule:** Show what the form asks, how long it takes, and what it costs before demanding an account. Where the backend allows it, let people start as a guest and offer the account after. If an account is truly required, say why on the page, not in a redirect.
- **Why:** A redirect to login before a single field is visible asks for trust with no information. Nielsen heuristic 1, visibility of system status, and plain funnel arithmetic.
- **Source:** NN/g heuristics. This is a product decision, not a WCAG rule. Present it that way.
- **Detect, static:** auth redirects at the top of form pages; lead forms that require accounts while a sibling form for the same person does not.
- **Detect, runtime/manual:** visit every funnel page signed out.
- **Fix:** render the form or a faithful preview with step count and requirements, gate only the submit if needed, explain the account's benefit. Check backend constraints first (dedupe, invites, check-in, abuse). Never remove auth on a UX hunch.
- **False positives:** account data itself (settings, billing), legally gated content, abuse-heavy surfaces with a documented reason.
- **Severity:** High for lead and application forms. Confidence stays Medium until backend constraints are checked.

## UX-ACT-01: One obvious primary action

- **Rule:** Each screen has one visually primary action that matches the visitor's most likely intent and the current state (open, closed, already applied). Secondary actions look secondary. Long pages and long forms keep the action reachable, for example a sticky action bar on mobile. Button labels say what happens ("Submit application"), not "OK". The main button stays in the same place across steps. Every call to action goes to a real next step, not a loop, a repeat of the module under it, or an extra hop before the detail or form.
- **Why:** Hick's law: decision time grows with the number and complexity of choices. Six identical cards make the visitor do the ranking the site should have done. Treat Hick's law as direction, not a formula for a specific button count.
- **Source:** Hick (1952); NN/g heuristic 8, aesthetic and minimalist design. NN/g heuristics page above.
- **Detect, static:** hero components with no call to action; rows of equal-weight pills or cards; primary styling on several buttons; state logic that exists in one component and is re-derived in another.
- **Detect, runtime/manual:** five-second test per key page. What should I do here?
- **Fix:** state-driven primary action reusing the existing open/closed logic, demote the rest, cut or move navigation pills. Never offer a closed application.
- **False positives:** dashboards and admin tools where tasks genuinely rank equally; comparison pages.
- **Severity:** High on the highest-traffic conversion page.

## UX-ACT-02: Touch targets people can hit

- **Rule:** Know which number you are claiming.
  - WCAG 2.2 SC 2.5.8 Target Size (Minimum), **AA: at least 24x24 CSS px**, with exceptions for spacing, equivalent control, inline targets, unmodified user-agent controls, and essential presentation.
  - WCAG 2.2 SC 2.5.5 Target Size (Enhanced), **AAA: at least 44x44 CSS px**, no spacing exception.
  - Apple HIG: 44x44 pt default control size on iOS and iPadOS (28x28 pt listed minimum; buttons guidance says a hit region of at least 44x44 pt as a general rule).
  - Material Design: 48x48 dp touch targets, about 9mm, with spacing between targets.
  Practical target for web work: 44px minimum height for primary actions and filter controls, 48px where space allows. Do not report 44px as a WCAG AA requirement. It is not.
- **Why:** Fitts's law: smaller and farther targets take longer and miss more often. The hit area counts, not the icon glyph.
- **Source:** WCAG 2.2 and Understanding pages, Apple HIG, Material (all above).
- **Detect, static:** shared button and chip tokens first; tags reused as buttons; `size="small"` icon buttons; padding and font size that compute under 24px, or under 44px for primary actions.
- **Detect, runtime/manual:** measure rendered boxes in dev tools at mobile width. Static math is an estimate.
- **Fix:** `references/fixes/focus-and-targets.md`. Fix the token, add a real chip-button style, keep spacing between targets.
- **False positives:** inline links in sentences, unmodified native controls, dense desktop admin tables that still meet 24px, targets with large invisible padding.
- **Severity:** High below 24px without an exception. Medium for primary actions between 24px and 44px.

## UX-A11Y-01: Focus is always visible

- **Rule:** Every keyboard-focusable element shows a visible focus indicator, and sticky headers or banners never hide the focused element entirely. Use `:focus-visible` instead of removing outlines. Sticky headers and action bars need scroll margin for anchors and must not cover the focused field, checked at a small viewport with the on-screen keyboard open.
- **Why:** Without it, keyboard users are navigating blind.
- **Source:** WCAG 2.2 SC 2.4.7 Focus Visible (AA); SC 2.4.11 Focus Not Obscured, Minimum (AA, new in 2.2); SC 2.4.13 Focus Appearance (AAA) is a good design target: indicator area at least a 2 CSS px thick perimeter, 3:1 contrast change.
- **Detect, static:** `outline: none` or `outline: 0` with no replacement in the same rule, theme, or global CSS; click-only rows and divs with no keyboard path (also SC 2.1.1 Keyboard, A).
- **Detect, runtime/manual:** tab through the page. This is the real test.
- **Fix:** `references/fixes/focus-and-targets.md`. One global `:focus-visible` rule plus rings on hand-rolled inputs.
- **False positives:** `outline: none` paired with a border, shadow, or background change that is genuinely visible.
- **Severity:** High. Critical when a task has no keyboard path at all.

## UX-A11Y-02: Contrast in every state

- **Rule:** Normal text at least **4.5:1**; large text (at least 18pt, about 24 CSS px, or 14pt bold, about 18.7 CSS px) at least **3:1**; user interface components and meaningful graphics at least **3:1** against adjacent colors. Ratios are not rounded: 4.499:1 fails 4.5:1. Check hover, focus, selected, placeholder, and disabled-adjacent states, and text on images. Never use a decorative faint token for real content like dates and counts. Placeholder text is not a label and usually fails contrast. Low-alpha borders often fail the 3:1 non-text ratio for inputs and focus. Disabled controls are exempt from WCAG contrast; exempt is not usable, and is a reason to explain on submit instead of disabling.
- **Why:** Low contrast text is unreadable in sunlight, on cheap screens, and with aging eyes, not only for people with a diagnosis.
- **Source:** WCAG 2.2 SC 1.4.3 Contrast, Minimum (AA); SC 1.4.11 Non-text Contrast (AA); SC 1.4.6 Contrast, Enhanced (AAA, 7:1 and 4.5:1).
- **Detect, static:** compute ratios from token pairs actually used together. A hex value alone proves nothing without its background.
- **Detect, runtime/manual:** browser dev tools contrast readout, grayscale pass, bright-room phone pass.
- **Fix:** darken or lighten the token once, or stop using it for content. Recompute after the change.
- **False positives:** logos, pure decoration, inactive controls (exempt in 1.4.3, still worth keeping readable), large display text judged by the normal-text ratio.
- **Severity:** High for content and controls below AA.

## UX-A11Y-03: Labels for fields, icons, and states

- **Rule:** Every input has a programmatic label; placeholder text is not a label. Icon-only buttons have an accessible name (`aria-label` or visible text); tooltips alone do nothing on touch. Selected states are exposed (`aria-pressed`, `aria-current`, `aria-selected`) and visible without color alone. Destructive icon buttons get names first.
- **Why:** Screen reader and voice-control users get "button, button, button" otherwise. Sighted touch users get a guessing game.
- **Source:** WCAG 2.2 SC 1.3.1 Info and Relationships (A), 3.3.2 Labels or Instructions (A), 4.1.2 Name, Role, Value (A), 1.4.1 Use of Color (A).
- **Detect, static:** icon buttons with no `aria-label`, title, or text; inputs with placeholder only; toggle chips with no `aria-pressed`; nav with no `aria-current`.
- **Detect, runtime/manual:** accessibility tree in dev tools; screen reader spot check when available.
- **Fix:** visible text where space allows, accessible names everywhere else, state attributes on toggles and nav.
- **False positives:** decorative icons correctly hidden with `aria-hidden`; names supplied by a wrapper component. Check the wrapper before reporting.
- **Severity:** High for unnamed destructive or funnel controls.

## UX-A11Y-04: Reduced motion, and restraint for everyone

- **Rule:** Honor `prefers-reduced-motion: reduce`: remove parallax, large scroll-linked movement, confetti, and autoplaying motion; replace movement that explains a change with a fade or instant cut. For all users: frequent actions are instant, no bounce on everyday UI, exits shorter than entrances, nothing flashes more than three times in a second, automatic motion over five seconds can be paused.
- **Why:** Motion can cause dizziness, nausea, and headaches for people with vestibular disorders. Decoration that slows a daily task annoys everyone else.
- **Source:** WCAG 2.2 SC 2.2.2 Pause, Stop, Hide (A), SC 2.3.1 Three Flashes or Below Threshold (A), SC 2.3.3 Animation from Interactions (AAA); MDN prefers-reduced-motion (above).
- **Detect, static:** animation and confetti code with no media query or `matchMedia` check; no global reduced-motion rule; long transitions on frequent actions.
- **Detect, runtime/manual:** turn the OS setting on and use the site.
- **Fix:** one global CSS rule as a floor, plus explicit checks in JavaScript-driven animation, which CSS cannot stop.
- **False positives:** loading spinners and progress indicators that carry information; essential motion with no static equivalent.
- **Severity:** Medium. High for flashing or unpausable autoplay.

## UX-FEED-01: Every action answers fast, even if the work is slow

- **Rule:** A tap or click produces visible feedback right away: button state change, progress bar on route change, skeleton that matches the coming layout, optimistic update where rollback is safe. Disable submit in flight and show that it is working, so nobody submits twice. Keep text rendering ahead of heavy assets.
- **Why:** Silence reads as failure, so people tap again or leave. Nielsen heuristic 1.
- **Source and a caution:** The often-quoted "400ms Doherty threshold" comes from Doherty and Thadani, IBM, 1982, *The Economic Value of Rapid Response Time*, a company report, not a peer-reviewed study. It argued for sub-second response with data down to 0.3 seconds; the exact 400ms figure comes from later summaries. Use it as a reference point for feedback speed, never as a pass or fail law, and never claim a site meets it without measuring. Measurable modern target: Interaction to Next Paint at or under 200ms at the 75th percentile (web.dev, above).
- **Detect, static:** no route-change progress; spinner boxes where skeletons belong; celebrations or confirmations that wait on a POST; submit buttons that stay enabled.
- **Detect, runtime/manual:** throttle the network and use the site. Venue Wi-Fi is the real test.
- **Fix:** `references/fixes/route-progress-and-loading.md`.
- **False positives:** instant client-side filtering that needs no indicator; optimistic UI that would lie about money or irreversible state.
- **Severity:** High when navigation gives no feedback on slow networks.

## UX-FEED-02: Error and empty states tell the truth

- **Rule:** Loading, empty, and error are three different states with three different messages. An API outage never renders as "nothing here". Unknown status never renders as a definite status. Empty states teach the next step and offer it (clear filters, create the first item). Errors offer retry.
- **Why:** A lying empty state sends people away from a site that is merely broken, and hides outages from the team.
- **Source:** NN/g heuristics 1 and 9.
- **Detect, static:** fetch hooks that return an error no consumer reads; `catch` blocks that set empty arrays or default statuses; blank grids with no message.
- **Detect, runtime/manual:** block the API in dev tools and load every key page.
- **Fix:** `references/fixes/error-and-empty-states.md`.
- **False positives:** genuinely empty states with correct copy; errors already surfaced by a boundary higher up. Trace the consumer before reporting.
- **Severity:** Critical when an outage misstates a user's own status. High otherwise.

## UX-FEED-03: One toast system, and it actually renders

- **Rule:** Success and failure of consequential actions always produce a message a person can see and a screen reader can announce. One notification system per app. Verify the provider is mounted. Big moments deserve a real success screen (see UX-FLOW-01), not a toast that vanishes. A toast is never the only record of an error: errors stay inline, and toasts pause on hover or focus and use a live region.
- **Why:** Silent success and silent failure look identical. Admins repeat destructive actions they think did not run.
- **Source:** NN/g heuristic 1; WCAG 2.2 SC 4.1.3 Status Messages (AA).
- **Detect, static:** toast calls with no provider in the app root; two systems called for the same event; unmirrored calls in destructive flows; toasts with no live region.
- **Detect, runtime/manual:** perform the action in a test environment and watch. Static evidence alone rates Medium confidence.
- **Fix:** pick one system, mount it, remove double calls in the same pass, add `role="status"` or the library's equivalent.
- **False positives:** inline status that already confirms the action in place.
- **Severity:** High for silent destructive or money actions.

## UX-FEED-04: Undo beats confirmation, confirmations stay rare

- **Rule:** Prefer undo for reversible actions. Reserve confirmation dialogs for irreversible or expensive ones, name the consequence in the dialog and on the button, and separate destructive actions from safe ones. No `window.confirm` on page load. A clear-form action clears the screen and the draft, or says what it actually does. Give sends, publishes, submissions, and deletes a short undo grace period where the backend allows it; a grace period beats a warning dialog.
- **Why:** People click through routine confirmations without reading. Undo protects without interrupting. Hold-to-confirm is worse than both for motor accessibility.
- **Source:** NN/g heuristics 3 and 5; WCAG 2.2 SC 3.3.4 Error Prevention, Legal, Financial, Data (AA) for the cases that do need review or reversal.
- **Detect, static:** zero undo in the codebase; confirm dialogs on load; one-click draft deletion; destructive buttons beside primary ones.
- **Detect, runtime/manual:** delete something in a test account and try to get it back.
- **Fix:** soft delete plus timed undo toast where the backend allows; specific confirmation where it does not.
- **False positives:** payments, legal submissions, and account deletion, which should keep deliberate confirmation.
- **Severity:** Medium. High for one-click loss of user work.

## UX-NAV-01: Wayfinding

- **Rule:** People can tell where they are, where they can go, and how to get back. Active nav state with `aria-current`, breadcrumbs or clear headings on deep pages, grouped menus with no near-duplicate labels, progress with named steps in wizards, completed steps clickable, scroll position preserved on Back.
- **Why:** Recognition beats recall. Nielsen heuristics 1, 4, and 6.
- **Source:** NN/g heuristics; WCAG 2.2 SC 2.4.2 Page Titled (A), 2.4.5 Multiple Ways (AA), 2.4.6 Headings and Labels (AA).
- **Detect, static:** nav with no active-state logic; flat menus with dozens of links; duplicate labels for one destination; steppers with no step buttons.
- **Detect, runtime/manual:** land deep from a search engine result. Can you orient in five seconds?
- **Fix:** active states, grouping, one label per destination, clickable completed steps.
- **False positives:** single-page sites; linear flows where going back would break a documented rule.
- **Severity:** Medium.

## UX-SEARCH-01: Search forgives, filters show, state lives in the URL

- **Rule:** Tokenized search before fuzzy libraries: every word must match somewhere, in any order, across the fields people would search. First check filters exist and cover the real attributes people choose by, sized to the catalog; items reachable only by scrolling are unreachable. Show result counts, active filters as removable chips, a sensible default sort with any promoted order disclosed, and sticky filters on long listings. Add synonyms before fuzzy matching, show what was searched, offer a correction instead of silently changing the query, and make zero results helpful. Put query, filters, sort, and page in the URL so Back, refresh, and shared links restore the same view.
- **Why:** Whole-query substring search returns nothing for two correct words in the wrong order. State in component memory means Back loses the user's place.
- **Source:** NN/g heuristics 3, 6, and 7. URL state is standard web platform practice; see MDN on the History API and URLSearchParams: https://developer.mozilla.org/en-US/docs/Web/API/URLSearchParams
- **Detect, static:** `toLowerCase().includes(wholeQuery)`; listing state only in `useState`; no result count; listings with no search at all.
- **Detect, runtime/manual:** search two words out of order, open result four, press Back.
- **Fix:** `references/fixes/url-filter-state.md`.
- **False positives:** tiny lists that fit on one screen; admin grids with their own saved-view system.
- **Severity:** High on core listings.

## UX-MOB-01: Tables and dense data on phones

- **Rule:** No page requires horizontal scrolling at 320 CSS px width for its main task, two-dimensional data excepted. Tables used on phones get a card view, priority columns, or a scroll region with a visible affordance and sticky first column. Touch targets and type sizes hold at mobile widths. Test intermediate widths too, not one phone and one desktop: tablet, split-screen, near-square and foldable-ish viewports. Form, cart, and filter state survives resize and rotation (see UX-STATE-01). Table semantics and header association survive the mobile view; comparison views may highlight differences, never by color alone, with the full spec still available.
- **Why:** Check-in, judging, and field work happen on phones, often on bad Wi-Fi, often one-handed.
- **Source:** WCAG 2.2 SC 1.4.10 Reflow (AA): content at 320 CSS px width without loss of information or functionality, except parts that need two-dimensional layout. SC 1.4.4 Resize Text (AA).
- **Detect, static:** wide tables with no responsive variant; fixed pixel widths; one mobile card view in the repo that siblings never copied.
- **Detect, runtime/manual:** 360px viewport, real phone if available.
- **Fix:** copy the repo's existing mobile pattern; hide low-priority columns behind a detail view, never behind hover.
- **False positives:** genuine spreadsheets, maps, and code; desktop-only admin with a documented decision.
- **Severity:** High for phone-used operational surfaces.

## UX-PERF-01: Images, layout shift, and loading order

- **Rule:** Reserve space for images and embeds (width and height or aspect ratio). Serve modern formats (AVIF or WebP for photos, SVG for logos and icons, never SVG for photography), size images to their display size, lazy-load below the fold, and never lazy-load the hero. Targets at the 75th percentile of real visits: **LCP at or under 2.5s, INP at or under 200ms, CLS at or under 0.1**.
- **Why:** Shifting layout makes people tap the wrong thing. Slow heroes lose the visit before the pitch.
- **Source:** web.dev Web Vitals (above). Field data judges; lab tests diagnose. Do not report a Lighthouse run as a field result, or a single lab score as a grade: repeat runs, name device and network, and treat one bad lab number as a lead. See UX-MEASURE-01.
- **Detect, static:** images with no dimensions; multi-megabyte files in `public/`; client-only spinner boxes for above-the-fold content; fonts with no fallback metrics.
- **Detect, runtime/manual:** Lighthouse or WebPageTest for diagnosis, CrUX or real-user data for verdicts.
- **Fix:** dimensions and aspect ratios, framework image component, priority on the hero, height-matched placeholders.
- **False positives:** framework image components that reserve space for you; decorative backgrounds that cannot shift text.
- **Severity:** Medium. High when the funnel shifts under the user's finger.

## UX-TYPE-01: Typography people can read

- **Rule:** Body line length roughly 45 to 75 characters; line height at least 1.5 for body text; text survives 200% zoom and user spacing overrides; headings use `text-wrap: balance` where supported; numbers that align in columns use tabular figures; no text in images where real text works. Labels stay visible while typing; placeholder-only labels fail UX-A11Y-03.
- **Why:** Long lines lose the reader's place. Proportional digits make columns jitter as values change.
- **Source:** WCAG 2.2 SC 1.4.4 Resize Text (AA), 1.4.5 Images of Text (AA), 1.4.12 Text Spacing (AA), 1.4.8 Visual Presentation (AAA, source of the 80-character and 1.5 line-height figures; present as AAA guidance, not an AA rule).
- **Detect, static:** prose containers with no max width; `ch` limits absent; small fixed font sizes; `font-variant-numeric` missing in score and price columns.
- **Detect, runtime/manual:** 200% zoom pass; read a long page on a phone.
- **Fix:** prose measure token, tabular numbers in data components, balanced headings. Prefer persistent labels above fields: floating labels shrink text and complicate autofill and contrast. That is still a design-system decision; do not rewrite a component library in a UX PR.
- **False positives:** display type, data tables, code.
- **Severity:** Low to Medium.

## UX-CONTENT-01: Say what it is, for whom, and what it costs

- **Rule:** The hero states in plain words what this is, who it is for, and the next step; a brand-voice headline that never names the thing fails. No primary audience or category is buried in nav or at the page bottom: each is one obvious step from home. Fewer, stronger sections beat competing modules and duplicate calls to action. Listing cards carry the deciding facts before the click (cost, date, location, eligibility), and detail pages put the description and deciding information where people look first, before decoration. There is no single "fold"; test at real viewports. Answers to real blocking questions sit where the doubt occurs (near the form, price, or eligibility rule), current and specific, not only in a distant FAQ dump. One genuinely useful page per real audience or intent is fine; thin generated pages at scale are not. Localize honestly: currency, dates, timezones, and advertised thresholds or terms must match what the cart or form actually charges in that place.
- **Why:** People cannot choose what they cannot identify or compare. Nielsen heuristics 2 (match the real world), 6 (recognition), 8 (minimalist design), 10 (help at the point of need).
- **Source:** NN/g heuristics (above); WCAG 2.2 SC 2.4.6 Headings and Labels (AA), SC 3.1.1 Language of Page (A).
- **Detect, static:** hero copy with no noun; cards missing cost/date/eligibility fields that exist in the data; FAQ content far from the form; hardcoded currency or threshold copy beside localized prices.
- **Detect, runtime/manual:** five-second test (what, who, next step); reach each audience from home; compare two cards without opening either; check a second locale or timezone.
- **Fix:** rewrite the hero plainly, cut or merge duplicate sections, add deciding fields to cards, move answers to the doubt point, derive terms from the same source as the charge.
- **False positives:** prices that genuinely need a quote (say so and give the range or process); art or brand pages with no task.
- **Severity:** High when the main page or cards hide the decision. Medium for misplaced help.

## UX-CONTENT-02: Trust pages findable, proof honest, claims dated

- **Rule:** Contact, privacy, terms, refund or cancellation, and accessibility pages exist where relevant, are findable from the footer and the commitment point, and are written plainly. Audit presence, findability, and clarity only: never give legal advice, certify compliance, or treat an accessibility overlay as compliance. Proof near a decision is real, dated, and attributable, in the customer's own language; no fake, incentivized-without-disclosure, or cherry-picked reviews, no badges for nothing, no popularity labels without data. Content is concrete: dates, numbers with sources, descriptive headings, defined terms, stale dates removed. Consent wording says specifically what will be sent or tracked, unticked by default.
- **Why:** Trust is a task requirement before money or personal data, and vague claims help nobody, human or machine.
- **Source:** NN/g heuristics 1 and 2; WCAG 2.2 SC 2.4.5 Multiple Ways (AA), SC 3.2.6 Consistent Help (A, new in 2.2). Review and consent rules are jurisdiction-specific (for example FTC rules in the US); name the risk, do not rule on it.
- **Detect, static:** footer links; testimonial data with no date or source; hardcoded "best seller"; past dates in current copy; pre-ticked marketing boxes.
- **Detect, runtime/manual:** from checkout or the form, find contact and refund terms in one step; date-check the homepage.
- **Fix:** link the pages that exist, flag the ones that do not for the owner, date and attribute proof or remove it, source or delete numbers.
- **False positives:** a small site with one combined policy page that is clear and findable.
- **Severity:** High for fake proof or no contact path before payment. Medium for stale or vague content.

## UX-META-01: Titles, alt text, and share previews per key page

- **Rule:** Every key page has a unique descriptive `<title>` (tabs, history, screen readers), a meta description in human words, and share metadata: `og:title`, `og:type`, `og:url`, `og:image` with absolute URLs, plus `og:description` and `og:image:alt` where set. 1200x630 is a platform recommendation, not a standard: the Open Graph protocol defines the properties and no image size; Meta recommends at least 1200x630 (about 1.91:1, 600x315 minimum for a large preview), other platforms crop differently, so keep text and logos away from edges and test the actual preview. Images get real alt text or are marked decorative. Public pages are not accidentally `noindex`.
- **Why:** A link pasted into chat or mail is often the first screen a person sees. A cropped logo, a guessed image, or the same title on every page is a UX failure before the visit starts.
- **Source:** Open Graph protocol and Meta Images in Link Shares (above); WCAG 2.2 SC 2.4.2 Page Titled (A), SC 1.1.1 Non-text Content (A).
- **Detect, static:** one title or share image set in the root layout and never overridden; relative `og:image`; missing alt; `noindex` left from staging.
- **Detect, runtime/manual:** paste key URLs into the channels people actually use, or a preview debugger; check tabs with several pages open.
- **Fix:** per-page metadata from the page's own title, summary, and image; absolute URLs; a default share image only as fallback.
- **False positives:** private, admin, or deliberately unlisted pages, which should stay out of indexes and previews.
- **Severity:** Medium. High when the main funnel page previews wrong or is noindexed.

## UX-FLOW-01: The critical path works end to end, and closes the loop

- **Rule:** The primary task (apply, book, buy, donate) completes end to end on a real phone or at minimum a 360px viewport, including upload, payment, and confirmation, signed out where that is allowed. Before commitment, state the total, the terms, and the response, delivery, or decision time. Apply known discounts or entitlements automatically and show accurate fees early; no code hunting, no late surprises. Closed, full, or unavailable things accept no submissions and say when or whether they reopen. Success is a real confirmation, not an animation: what was submitted, a reference where one exists, what happens next and by when, and an edit or contact path. No dead ends. Fewer steps is not automatically better: one overwhelming page can lose to clear steps, so decide by testing, not fashion. Wallet payment and address validation help where the platform offers them.
- **Why:** One broken step costs the whole funnel, and uncertainty after submitting generates support mail and duplicate submissions.
- **Source:** NN/g heuristics 1, 3, and 5; WCAG 2.2 SC 3.3.4 Error Prevention (AA) for legal, financial, and data submissions, SC 3.2.6 Consistent Help (A).
- **Detect, static:** submit handlers with no confirmation route; closed state checked in the banner but not the handler; fees computed only at the last step; success shown before the request resolves.
- **Detect, runtime/manual:** do the whole task on a phone on a slow network, then try the closed and already-submitted paths. This check cannot be done from code alone; say so when you could not run it.
- **Fix:** confirmation page from the submitted record, server-side closed check, totals and timelines from one source, clear button label at the point of payment.
- **False positives:** flows gated by a documented legal or safety step; waitlists that are honestly labeled as waitlists.
- **Severity:** Critical when the path breaks or a closed thing takes submissions. High for missing confirmation or timelines.

## UX-STATE-01: Visible state equals system state

- **Rule:** What looks selected, saved, added, or done is selected, saved, added, or done. Toggles, add-ons, checkboxes, and builders are checked against the result (cart, record, running total), not their own styling. Progress in a builder shows how many are chosen and the running total. Selectors show the real thing where they can, with a text label and programmatic selected state, never an abstract code alone. State survives Back, reload, resize, rotation, and a failed request, with optimistic updates rolled back visibly on failure. Recently viewed and similar memory is removable, especially on shared devices. Live previews have a text equivalent.
- **Why:** A state lie is worse than an error: the person leaves believing the task is done.
- **Source:** NN/g heuristic 1; WCAG 2.2 SC 4.1.2 Name, Role, Value (A), SC 4.1.3 Status Messages (AA), SC 1.4.1 Use of Color (A).
- **Detect, static:** local selected state never sent or read back; success UI not gated on the response; totals computed in two places; draft copy that outlives the draft.
- **Detect, runtime/manual:** select every optional thing and read the cart or record; kill the network mid-submit; rotate and resize mid-form.
- **Fix:** one source of truth, render from the confirmed record, reconcile after failure, name what was prefilled.
- **False positives:** purely visual preferences with no system effect, if they do not imply one.
- **Severity:** Critical when money, consent, or a submission is misstated. High otherwise.

## UX-STATE-02: Effects sync external systems, nothing else

- **Rule:** React only, and only where a user can feel it. Do not count `useEffect` calls and do not recommend banning them. Flag an effect when you can name the harm: derived state set in an effect (a stale frame, a flicker, a sort or filter silently discarded when another effect re-runs), interaction logic in an effect (a toast or POST that fires on reload or remount, because by effect time you know state changed, not what caused it), effect chains in front of the network, hand-rolled fetching with no shared cache (sibling components requesting the same resource, one request per list item, waterfalls, a spinner on Back, a slower earlier response painting over a newer one), a rotating credential or unstable object in the dependency array, a subscription with no cleanup. Ask the docs' test: should this run because the component was displayed, or because the user did something? Display is an effect candidate, interaction is a handler, neither is probably derived. Replacement order: derive in render, event handler, framework data or a query cache, `key` reset, `useSyncExternalStore`, then an effect with exact-inverse cleanup.
- **Why:** An effect runs after paint, so state computed in one costs a second render with the wrong value committed first, and two sources of truth can desync for good. Server state outlives any component; keeping it per component means no dedupe, no cache, and races re-implemented per file. Nielsen heuristics 1 (visibility of system status) and 5 (error prevention), plus LCP and CLS when content pops in tile by tile.
- **Source:** React, You Might Not Need an Effect and Synchronizing with Effects (above); eslint-plugin-react-hooks (above). The official recommended lint preset now catches the common classes deterministically (`exhaustive-deps`, `rules-of-hooks`, and in current versions `set-state-in-effect`, usable without adopting React Compiler), so turning it on in CI is usually the highest-value recommendation, ahead of refactoring every effect. A ban only works where someone owns a framework layer that supplies the replacements; without that it pushes worse hacks (see the playbook do-nots).
- **Check the stack first:** `package.json` before any advice: React version, router, query library, React Compiler, lint preset actually installed and enabled. No Server Component, `use()`, or server action advice for a Pages Router site; there the levers are server data the page already fetched, passed down, a query cache or one shared hook with dedupe, derive in render, `key`. `useEffectEvent` needs React 19.2+. Note whether Strict Mode is on before calling a development double-invoke a production bug, and check the file is reachable before reporting it: dead code with ugly effects is not a user finding.
- **Detect, static:** scanner leads only where precision holds: no react-hooks linter, a rotating credential in deps, async callbacks, missing dependency arrays, subscriptions with no cleanup, the same endpoint template fetched from 3+ files, `exhaustive-deps` disables as an inventory. Measured against a hand classification of 519 effects in a real Next.js site, "effect only setStates" was 76% false positives as a bug claim and literal unprotected fetch caught 26% of unprotected fetching at about 38% false positives, because fetching hides behind helpers. Derived state, races, waterfalls, and per-item fetching are read by a human, on key pages first.
- **Detect, runtime/manual:** network tab on the busiest listing and dashboard: duplicate requests, one request per tile, requests that start only after a parent resolves. Press Back and watch for a spinner. Refocus the tab and watch for a refetch flash. Switch an in-page selector fast on a throttled network and check the older response cannot win. Sort a table, then change a filter: is the sort still there?
- **Fix:** `references/fixes/you-might-not-need-an-effect.md`. Smallest first: lint preset, derive the value, move the POST into the handler, pass down data the server already had, one cache key per resource, `key` for a plain reset, presence instead of a token value.
- **False positives:** legitimate external sync with correct cleanup, which is often most of a codebase: maps, charts, payment widgets, sockets, observers, listeners, timers, focus, storage, display analytics, debounced autosave, a ref sync (`tokenRef.current = accessToken` is the fix, not the bug). Form buffers with a dirty guard, where a `key` remount would lose in-progress edits on poll. Intentional server-data-plus-refetch that works around a stale backend cache, usually documented in the file. `useLayoutEffect` measuring before paint to prevent the flicker you just reported. A fetch effect in a project with no framework data path and no query library, done with abort or ignore cleanup: correct beats fashionable. Libraries use effects internally; a query cache is effects written by people who tested the races, which is a good trade, not purity.
- **Severity:** by harm, not by pattern. High: wrong data painted (a race, a stale closure, a token rotation flashing "not registered"), a duplicate submit, a leak that stacks handlers, a public catalog that renders empty then pops in per item. Medium: duplicate or per-item requests on a key page, a spinner on Back, no hooks linter at all. Low: an extra render with no visible flash, analytics sprawl, maintainability only. Say "no visible harm" when that is the truth.

## UX-MEASURE-01: Measure honestly, or do not claim it

- **Rule:** Recommendations name the metric they might harm. Conversion rate alone is a bad target: deep discounts and pressure can lift it while value, trust, and return visits fall. Analytics, heatmaps, replay, and A/B tests need a real consent choice, no recording of form contents or personal data, and enough traffic before a test is called; small sites get qualitative evidence (task tests, support mail, search terms, where users already complain) over vanity scores. Performance verdicts come from field data at the 75th percentile where available; lab runs diagnose. Unsourced statistics (percentages of shoppers, loss per second, traffic shares) never enter an audit. Copying a big brand is not evidence.
- **Why:** Measurement theatre produces confident wrong work, and surveillance without consent is a user cost, not a tool.
- **Source:** web.dev Web Vitals and field measurement best practices (above); NN/g heuristics. Consent law is jurisdiction-specific; flag, do not advise.
- **Detect, static:** trackers loaded before consent; replay with no input masking; dashboards or comments citing a single lab score; tests with no sample or duration.
- **Detect, runtime/manual:** load signed out with consent declined and watch network requests; ask what decision each metric changed.
- **Fix:** gate trackers on consent, mask inputs, report field data with device and sample, pair every rate with value and a guardrail metric.
- **False positives:** privacy-respecting aggregate analytics with no personal data; lab tests clearly labeled as diagnosis.
- **Severity:** High for tracking before consent or recorded form contents. Medium for verdicts without data.
