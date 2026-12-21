# Anti-patterns

Never recommend these, even when a stakeholder asks for the metric they would move. If an audit finds one, report it as a finding with the user cost named.

## Dark patterns
- Forced account creation before showing price, requirements, or a single field, when the backend does not require it. See UX-FORM-04.
- Hidden costs: totals, deposits, time commitment, or dates revealed only at the end.
- Confirm-shaming ("No, I hate saving money"), disguised ads, fake urgency or scarcity, countdowns that reset.
- Pre-checked consent, bundled consent, unsubscribe or cancel flows harder than signup (roach motel).
- Trick questions and double negatives in settings; privacy controls buried or worded to mislead.
- Ratings, badges, or "best seller" labels with no real data behind them, especially on people or nonprofits.
- Nagging: repeated prompts after a clear no, exit-intent traps, notifications that cannot be dismissed.

## Money and funnel deception
- Shrinking, fading, or de-emphasising the price, dropping decimals so a charge feels smaller, or a per-use or per-serving figure as the headline while the total hides. The total stays primary and equally legible.
- Inflated reference prices and value anchors. Only show a was-price that was really charged.
- Percentage-off urgency badges, spend-more bars, and thresholds raised to lift basket size. If a threshold exists, state it plainly once, in the visitor's currency.
- Scratch-to-win, try-your-luck popups, quiz and listicle funnels, and other engagement bait between the person and the task.
- Popup email capture on arrival, information withheld behind an email, comment, or form, and recovery offers that train people to abandon.
- Funnel padding: calls to action that loop or repeat the module below, interstitial upsells, subscription or add-ons preselected, tip prompts where no service exists.
- Partial refund to keep a faulty item, unless a full refund stays equally easy.
- Selling or accepting what you do not have: closed applications, full events, out-of-stock items taking submissions. See UX-FLOW-01.

## Proof, content, and measurement theatre
- Fake, incentivized-without-disclosure, undated, or cherry-picked reviews; trust badges for nothing; best-seller labels with no data; promoted sort order undisclosed. See UX-CONTENT-02.
- Keyword-stuffed SEO footers, thin generated intent pages at scale, vague undated claims, statistics with no source.
- Presentation that manufactures value instead of making it clear; color-wheel or palette advice with no contrast check. Contrast is luminance, not hue distance.
- A single lab performance score as a grade, A/B tests called on tiny samples, conversion rate optimized while value and trust fall, session replay of form contents, tracking before consent. See UX-MEASURE-01.
- Copying a big brand because it is big.

## Accessibility traps dressed as polish
- Hold-to-confirm delete. Undo is safer and works with motor impairments. See UX-FEED-04.
- Magnetic buttons, gravity headlines, liquid distortion, particle portraits, text decode effects, parallax on civic or task sites. They cost performance and hurt reduced-motion users.
- Hover-only or swipe-only actions, labels, or content. Touch and keyboard users never see them; every gesture needs a visible button, and drag needs a keyboard path.
- Auto-advancing one-time-code boxes that break paste, autofill, or error correction. See UX-FORM-03.
- Toasts as the only record of an error; sticky bars covering focused fields or anchor targets; spotlight reveals that hide content from touch, keyboard, and screen readers; floating labels that shrink into low contrast.
- Placeholder-only labels; icon-only destructive buttons; color as the only state signal.
- Removing focus outlines for a cleaner screenshot.
- Autoplaying video or carousels with no pause. WCAG 2.2 SC 2.2.2 (A).
- Animation on frequent actions. The tenth time, delight is delay.

## Engineering traps
- Recommending a fuzzy search library before tokenized search. See UX-SEARCH-01.
- Optimistic UI for money, permissions, or irreversible state without a safe rollback.
- Persisting passwords, payment data, or one-time codes in local storage in the name of drafts.
- Removing auth gates without checking backend constraints.
- Mounting a second toast system instead of fixing the first.
- Rewriting a design system (floating labels, new library, new palette) inside a UX fix PR.
- Commerce patterns copied onto non-commerce sites: cart fly animations, wishlist hearts, swatches, hover zoom, recently viewed where favorites already exist.
- Claiming thresholds you did not measure: 400ms, CLS, LCP, contrast from memory. See UX-FEED-01 and UX-PERF-01.
- Generic AI look as a substitute for a design system: purple-blue gradients, glow, frosted glass everywhere, gradient text, stock imagery. Not a usability failure by itself, but a sign nobody made decisions. Judge the decisions, not the vibe.

## Audit traps
- Findings from grep alone, unconfirmed in context.
- Counting one bad token as 200 findings.
- Severity inflation to make a report look important.
- Reporting proposals, drafts, or scanner leads as shipped facts.
- Legal advice or compliance certification from a UX audit, including accessibility overlays sold as compliance. Report presence and findability; the owner gets counsel.
- Unsourced conversion statistics, magic thresholds, or device rumors presented as findings.
