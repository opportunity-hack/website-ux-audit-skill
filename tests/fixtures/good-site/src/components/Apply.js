import { useState } from "react";
import { useSnackbar } from "notistack";

const DRAFT_DAYS = 45;

export default function Apply() {
  const [activeStep, setActiveStep] = useState(0);
  const [errors, setErrors] = useState({});
  const [loadError, setLoadError] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const { enqueueSnackbar } = useSnackbar();

  function restore() {
    const saved = JSON.parse(localStorage.getItem("draft") || "null");
    if (!saved) return null;
    const maxAge = DRAFT_DAYS * 24 * 60 * 60 * 1000;
    return Date.now() - saved.savedAt < maxAge ? saved : null;
  }
  function validate(form) {
    const next = {};
    if (!form.name) next.name = "Add your name so the team knows who you are";
    if (!form.email) next.email = "Add an email we can reach you at";
    setErrors(next);
    return Object.keys(next).length === 0;
  }
  async function load() {
    try {
      const res = await fetch("/api/events");
      return await res.json();
    } catch (e) {
      setLoadError("Events could not load. Check your connection and retry.");
      return null;
    }
  }
  function onKeyDown(event) {
    if (event.key === "Enter" && activeStep < 2) {
      event.preventDefault();
      setActiveStep(activeStep + 1);
    }
  }
  const handleSubmit = () => { if (validate({})) enqueueSnackbar("Application sent"); };
  return (
    <form onSubmit={handleSubmit} onKeyDown={onKeyDown} noValidate>
      {loadError && <p role="alert">{loadError}</p>}
      <TextField name="fullName" label="Full name" autoComplete="name"
        error={Boolean(errors.name)} helperText={errors.name} />
      <TextField name="email" label="Email" type="email" autoComplete="email"
        error={Boolean(errors.email)} helperText={errors.email} />
      <TextField name="phone" label="Phone" type="tel" autoComplete="tel" />
      <label htmlFor="site-search">Search</label>
      <input id="site-search" type="search" placeholder="Search the site" />
      <IconButton aria-label="Clear saved draft" onClick={() => {}}><DeleteIcon /></IconButton>
      <button type="submit" disabled={submitting}>Send application</button>
      <img src="/hero.webp" alt="Teams working at last year event" width="1200" height="630" />
    </form>
  );
}
