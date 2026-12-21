# Fix: you might not need an effect (UX-STATE-02)

React only. Read `package.json` first: React version, router, query library, compiler, lint preset. The patterns below are ordered. Take the first one that fits. Snippets are illustrative; the repo's own patterns win.

```mermaid
flowchart TD
    A[Something must happen] --> B{Is it a value you can<br/>compute from props or state?}
    B -- Yes --> C[Derive in render]
    B -- No --> D{Did the user just do something?}
    D -- Yes --> E[Event handler]
    D -- No --> F{Is it server data?}
    F -- Yes --> G[Framework data, or one<br/>query-cache key per resource]
    F -- No --> H{Reset state for a new item?}
    H -- Yes --> I[key on the component]
    H -- No --> J{Reading a browser or<br/>external store?}
    J -- Yes --> K[useSyncExternalStore]
    J -- No --> L[Effect, with exact-inverse cleanup]
```

## 0. Turn on the official linter first

Highest value, smallest diff, and it keeps working after you leave. The recommended preset includes `exhaustive-deps` and `rules-of-hooks`, and in current versions `set-state-in-effect` and other compiler-powered rules, usable without adopting React Compiler. Check it is enabled, not just installed, and whether a bundled config (`eslint-config-next`, react-app) already provides it.

```bash
npm install --save-dev eslint-plugin-react-hooks
```

```js
// eslint.config.js (flat config; legacy config extends plugin:react-hooks/recommended)
import reactHooks from "eslint-plugin-react-hooks";
import { defineConfig } from "eslint/config";

export default defineConfig([reactHooks.configs.flat.recommended]);
```

On a codebase whose dependency arrays were never checked, this will not be a small PR. Land it as warnings with a count, or per directory, and fix by harm: stale closures and derived state on key pages first. Do not silence it with a blanket disable, and do not refactor every effect to make the number zero.

## 1. Derived state: compute it, do not store it

Before. Two renders per keystroke, the first with the stale list, and a second effect sorting `shown` would have its work silently discarded every time the filter re-runs:

```js
const [shown, setShown] = useState([]);
useEffect(() => {
  setShown(teams.filter((t) => t.name.includes(query)));
}, [teams, query]);
```

After. One value, cannot desync. `useMemo` only if the computation is measurably expensive, and not at all if React Compiler is on:

```js
const shown = teams
  .filter((t) => t.name.includes(query))
  .toSorted(bySortConfig(sort));
```

Same for totals, percentages, counts, a selected object found by id (store the id, find the object in render), and a share URL. If a derived effect sits in front of a fetch effect, deleting it also removes a wasted render before every load.

## 2. Interaction logic: the handler knows what happened

Before. Fires on reload, on remount, and whenever anything else sets `submitted`:

```js
useEffect(() => {
  if (submitted) { postApplication(form); toast("Sent"); }
}, [submitted]);
```

After. The handler can await, disable the button in flight, and report the real result (UX-FEED-01, UX-FLOW-01):

```js
async function onSubmit(event) {
  event.preventDefault();
  setSending(true);
  try {
    await postApplication(form);
    toast("Application sent");
  } catch {
    setError("It did not send. Your answers are still here; try again.");
  } finally {
    setSending(false);
  }
}
```

Display-caused work is the exception: an impression event for a page that was actually shown belongs in an effect. Check it does not also fire on URL hydration and double-count.

## 3. Server data: give it a home, not a component

In order, depending on the stack you actually have:

- **The server already had it.** A page that fetches a list in `getStaticProps` or a loader, keeps only the length for a meta description, then refetches the list on the client behind a spinner is the most common expensive version. Return the data, pass it down, seed state from the prop so first paint has content. Counts a tile needs belong in the list payload or one aggregate endpoint, not one request per tile that renders nothing until its count arrives.
- **Framework data.** App Router and similar: fetch on the server, pass data to client components. Pages Router: `getStaticProps` / `getServerSideProps` with revalidation. Never recommend a router migration as a UX fix.
- **A query cache** (TanStack Query, SWR, or the repo's own shared hook grown a cache) for client data that several components need. One key per resource buys dedupe, a cache so Back does not spinner, stale-while-revalidate, retries, and invalidation after a mutation:

```js
// Three stat cards, one request. The key is the resource, not the component.
const { data: event, error } = useQuery({
  queryKey: ["event", eventId],
  queryFn: ({ signal }) => fetchEvent(eventId, signal),
});
```

- **Hand-rolled, done correctly**, when there is no framework path and no cache and the deadline is real. Hide it in one hook, abort or ignore stale responses, keep loading, empty, and failed distinct (UX-FEED-02), and depend on identity that means something:

```js
const hasToken = Boolean(accessToken); // presence, not the rotating value
useEffect(() => {
  if (!hasToken) return undefined;
  const controller = new AbortController();
  loadEvent(eventId, tokenRef.current, controller.signal)
    .then(setEvent)
    .catch((e) => { if (e.name !== "AbortError") setError(e); });
  return () => controller.abort();
}, [eventId, hasToken]);
```

Races only matter where a key can change while mounted: an in-page selector, a route param on the same component, search as you type. A mount-only fetch on a page that unmounts cannot race in practice. Name the switchable ones; do not report a count of unprotected fetches as a count of bugs.

## 4. Reset with key

Before: an effect copying props into a dozen setters when a dialog opens for a different record. After, let React throw the old state away:

```jsx
<EditDialog key={record.id} record={record} />
```

Not when the buffer has a dirty guard or the data polls: a remount there loses in-progress edits, which is worse than the effect. Plain open-and-reset dialogs are the ones this cleans up.

## 5. External stores: useSyncExternalStore

For browser values and stores outside React (media queries, online status, a storage key). The snapshot must be cached or primitive, or you loop:

```js
const online = useSyncExternalStore(
  (notify) => {
    window.addEventListener("online", notify);
    window.addEventListener("offline", notify);
    return () => {
      window.removeEventListener("online", notify);
      window.removeEventListener("offline", notify);
    };
  },
  () => navigator.onLine,
  () => true, // server snapshot
);
```

Available since React 18. Low return against storage effects that already work; do it when you are in the file anyway.

## 6. A correct effect, kept

External sync is what effects are for. This one should survive any audit:

```js
useEffect(() => {
  const map = createMap(nodeRef.current, { center, zoom });
  const onMove = () => onCenterChange(map.getCenter());
  map.on("moveend", onMove);
  return () => {
    map.off("moveend", onMove);
    map.remove();
  };
}, [center, zoom, onCenterChange]);
```

Setup, exact-inverse cleanup, dependencies that say what it syncs with. Same shape for sockets, observers, widgets, timers, focus, and debounced autosave with a dirty check and a flush on hide. On React 19.2+, `useEffectEvent` reads the latest props or state from inside an effect without making them dependencies, which removes a class of ref-mirror hacks. `useLayoutEffect` is right when you must measure before paint to avoid a visible jump.

## Do not

- **Ban `useEffect` in a codebase with no replacement layer.** A ban works where someone owns framework APIs for data, subscriptions, and widgets, and CI enforces it. Without that, the work relocates into worse places. The small version that does work: no raw fetch effects when the project already has framework data or a query cache.
- **`useMountEffect` as the only escape hatch.** Real sync often depends on a changing value (a room id, a socket URL, a map center). Mount-only invites ref guards and stale closures.
- **`setTimeout(..., 0)`, side effects during render, state updates during render to dodge a lint rule, module-level mutable singletons, an event emitter.** All of these hide the timing from React and from the next reader.
- **Ref guards that suppress Strict Mode's second setup.** Strict Mode's extra setup and cleanup cycle in development is a cleanup test. If the second run breaks something, the cleanup is the bug.
- **Lying dependency arrays**: omitting a value the effect reads, or adding an inline object that changes every render. If you are fighting `exhaustive-deps`, restructure the effect. A deliberate omission gets a comment saying why.
- **Creating a fetch promise during client render to feed `use()`.** It needs a stable, cached promise; a new one per render is a new anti-pattern, not a fix.
- **Counting effects, or reporting dead code.** Check reachability first. An unreachable file with the ugliest effects in the repo is not a user finding, and leading with it costs you the room.

## Verify

- Lint preset runs in CI; report the before and after counts, not just "enabled".
- Network tab, throttled: busiest listing and dashboard before and after. Duplicate requests, per-item requests, waterfalls, request count.
- Back button: cached content, not a spinner. Tab refocus: no refetch flash.
- Switch an in-page selector fast on a slow network; the older response must not win.
- Sort, then filter: the sort survives. Submit, then reload: no second POST, no second toast.
- Block the API: error still reads as error, never as empty or zero.
- Existing tests, type check, production build. Effects removed are behavior changes; a form buffer or autosave needs its own test before you touch it.

Sources: https://react.dev/learn/you-might-not-need-an-effect , https://react.dev/learn/synchronizing-with-effects , https://react.dev/reference/eslint-plugin-react-hooks , https://react.dev/reference/react/useSyncExternalStore
