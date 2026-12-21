# Fix: truthful error and empty states (UX-FEED-02, UX-FEED-03)

## The four states
Every data surface renders exactly one of: loading, error (with retry), empty (with next step), content. Unknown is not a status. If a fetch fails, never render "nothing here", "no events", or a default user status.

## React sketch
```jsx
if (loading) return <SkeletonList />;
if (error) return (
  <div role="alert">
    <p>We could not load projects. This is on us, not your filters.</p>
    <button onClick={retry}>Try again</button>
  </div>
);
if (!items.length) return (
  <div>
    <p>Nothing matches those filters.</p>
    <button onClick={clearFilters}>Clear filters</button>
  </div>
);
```
Trace the hook first: the common bug is a hook that returns `error` and consumers that never read it.

## Toasts
One system, provider mounted in the app root, live region for screen readers (WCAG SC 4.1.3). When fixing a missing provider, grep for files that call two systems for the same event, or you will ship double toasts.

## Verify
Block the API in dev tools on every key page. Empty filters. Slow network. Destructive admin action shows a message exactly once.
