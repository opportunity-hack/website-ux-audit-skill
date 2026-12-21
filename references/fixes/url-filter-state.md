# Fix: search, filters, and URL state (UX-SEARCH-01)

Illustrative for Next.js pages router; app router and plain HTML notes below.

## Tokenized search first
```js
export function matches(item, query) {
  const haystack = [item.title, item.description, ...(item.tags ?? [])]
    .join(" ").toLowerCase();
  return query.toLowerCase().split(/\s+/).filter(Boolean)
    .every((word) => haystack.includes(word));
}
```
Two correct words in any order now match. Add typo tolerance only if real queries still fail.

## State in the URL
```js
// Read once from the URL, write back on change (shallow, no scroll jump).
const { q = "", tag = "", page = "1" } = router.query;
function update(next) {
  router.replace(
    { pathname: router.pathname, query: { ...router.query, ...next } },
    undefined, { shallow: true, scroll: false });
}
```
App router: `useSearchParams` plus `router.replace` with a built `URLSearchParams`. Plain HTML: `history.replaceState` and `URLSearchParams`. Framework APIs change; check the repo's version.

## Also
Result count, active filters as removable chips, sensible default sort, sticky filter bar on long listings, scroll restoration on Back.

## Verify
Filter to page 4, open an item, press Back: same view. Copy the URL into a private window: same view.
