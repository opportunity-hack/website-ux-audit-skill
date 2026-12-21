# Fix: focus and target tokens (UX-A11Y-01, UX-ACT-02, UX-A11Y-02)

Fix the shared tokens once. Screenshot before and after: chips wrap sooner.

## CSS floor
```css
:focus-visible {
  outline: 3px solid var(--focus, #1a5fb4);
  outline-offset: 2px;
}
.btn { min-height: 44px; padding: 10px 18px; font-size: 15px; }
.chip-btn { min-height: 44px; padding: 8px 14px; } /* a button, not a tag */
.icon-btn { min-width: 44px; min-height: 44px; }
input, select, textarea { font-size: 16px; } /* stops iOS focus zoom */
@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after {
    animation-duration: 0.01ms !important;
    animation-iteration-count: 1 !important;
    transition-duration: 0.01ms !important;
    scroll-behavior: auto !important;
  }
}
```
Numbers: WCAG 2.2 AA floor is 24x24 CSS px (SC 2.5.8, with exceptions); 44px is AAA (SC 2.5.5) and Apple HIG default; Material asks 48dp. 44px here is a product choice, not an AA claim. JavaScript animation (confetti, canvas) needs its own `matchMedia("(prefers-reduced-motion: reduce)")` check; CSS cannot stop it.

## Also in the same pass
- Toggle chips get `aria-pressed`. Nav gets `aria-current="page"`.
- Recompute faint text tokens against their real backgrounds. Content needs 4.5:1.
- Hand-rolled search inputs get the same focus ring as everything else.
- `text-wrap: balance` on display headings, tabular numbers in data columns. Nearly free.

## Verify
Tab through key pages. Measure rendered targets at mobile width. Contrast numbers recorded in the PR, not eyeballed.
