# Fix: draft persistence (UX-FORM-01)

Illustrative. Adapt to the repo's stack, storage rules, and privacy policy. Never persist passwords, payment data, or one-time codes.

## Requirements
- Save on every change (debounced), through one setter path. Uploads and custom pickers included.
- Save values, current step, schema version, and timestamp.
- Retention matches the copy and the real completion window. 30 to 60 days is common for applications; until the event passes is better when known.
- On restore, say so, and offer Start over. Shared machines are the reason the notice exists.
- Clear the draft on successful submit.

## React sketch
```js
const KEY = "draft:application:v2";
const MAX_AGE_MS = 45 * 24 * 60 * 60 * 1000;

export function loadDraft() {
  try {
    const raw = localStorage.getItem(KEY);
    if (!raw) return null;
    const d = JSON.parse(raw);
    if (d.version !== 2 || Date.now() - d.savedAt > MAX_AGE_MS) {
      localStorage.removeItem(KEY);
      return null;
    }
    return d; // { values, step, savedAt, version }
  } catch { return null; }
}

export function saveDraft(values, step) {
  const { password, ...safe } = values; // strip secrets explicitly
  try {
    localStorage.setItem(KEY, JSON.stringify(
      { values: safe, step, savedAt: Date.now(), version: 2 }));
  } catch { /* quota or private mode: form must still work */ }
}
```
Wire `saveDraft` into the single `setField` used by every input, upload callback, and picker. The common bug is a setter that bypasses autosave, so the last action before closing the tab is the one lost.

## Plain HTML
Same shape: listen for `input` on the form, serialize `FormData` (minus secret fields), restore on load, show the notice.

## Verify
Fill, close tab, return; check step and uploads; age a draft past expiry; submit and confirm the draft is gone; private window does not crash.
