# Fix: inline form errors (UX-FORM-02)

Illustrative. Keep the repo's validation library if it has one.

## Requirements
- Validate the whole step in one pass. Return an errors object keyed by field.
- Messages use visible labels and say how to fix it: "Enter a phone number we can text, like 480-555-0100."
- Render each message next to its field, linked with `aria-describedby`, field marked `aria-invalid`.
- Move focus to the first invalid field, or to a summary that links to each field.
- Clear a field's error when the person edits it.
- In wizards, Enter means Next. Add `noValidate` when you own validation, so native bubbles do not fight your messages.
- Required markers and validation must agree.

## React sketch
```jsx
function validateStep(values) {
  const errors = {};
  if (!values.email?.includes("@")) errors.email = "Enter an email address, like you@example.org.";
  if (!values.teamSize) errors.teamSize = "Pick a team size.";
  return errors;
}

function onNext() {
  const errors = validateStep(values);
  setErrors(errors);
  const first = Object.keys(errors)[0];
  if (first) document.getElementById(first)?.focus();
  else goToNextStep();
}
```
```jsx
<label htmlFor="email">Email</label>
<input id="email" type="email" autoComplete="email"
  aria-invalid={Boolean(errors.email)}
  aria-describedby={errors.email ? "email-error" : undefined} />
{errors.email && <p id="email-error" role="alert">{errors.email}</p>}
```

## Plain HTML
Same contract with native elements. Constraint validation (`required`, `type`, `pattern`) is fine for simple forms; test what the browser actually shows.

## Verify
Empty submit from the bottom of a long step shows every problem and lands focus on the first. One pass fixes all. Keyboard only, start to finish.
