# Fix: route progress and loading (UX-FEED-01)

## Requirements
- Navigation shows progress immediately, even on slow Wi-Fi.
- Submit buttons disable in flight, change label or show a spinner, and cannot double-submit.
- Skeletons match the coming layout. Spinner boxes that collapse into content cause layout shift (UX-PERF-01).
- Text renders before heavy assets. Above-the-fold sections are not client-only spinner boxes without a reason.

## Next.js pages router sketch
```js
useEffect(() => {
  const start = () => setNavigating(true);
  const done = () => setNavigating(false);
  Router.events.on("routeChangeStart", start);
  Router.events.on("routeChangeComplete", done);
  Router.events.on("routeChangeError", done);
  return () => {
    Router.events.off("routeChangeStart", start);
    Router.events.off("routeChangeComplete", done);
    Router.events.off("routeChangeError", done);
  };
}, []);
```
Render a slim top bar while `navigating`, with `role="progressbar"` and an accessible label, and honor reduced motion. App router: use `loading.js` boundaries and link pending states per the version in the repo. Plain HTML: the browser already shows progress; do not break it with click handlers that swallow navigation.

## Caution
Do not claim a 400ms threshold without measuring. See UX-FEED-01 for where that number comes from. Measure INP and LCP instead (web.dev targets in UX-PERF-01).

## Verify
Throttled network, tap every main nav link. Double-click every submit. Reduced motion on.
