import { useState } from "react";
import { useSnackbar } from "notistack";

export default function Apply() {
  const [activeStep, setActiveStep] = useState(0);
  const [error, setError] = useState("");
  const { enqueueSnackbar } = useSnackbar();

  function restore() {
    const saved = JSON.parse(localStorage.getItem("draft") || "null");
    const hoursSinceSaved = (new Date() - new Date(saved.savedAt)) / (1000 * 60 * 60);
    if (hoursSinceSaved < 24) return saved.formData;
    return null;
  }
  function validate(form) {
    if (!form.name) { setError("Please fill out the name field"); return false; }
    if (!form.email) { setError("Please fill out the email field"); return false; }
    if (!form.bio) { setError("Please fill out the bio field"); return false; }
    return true;
  }
  async function load() {
    try {
      const res = await fetch("/api/events");
      return await res.json();
    } catch (e) {
      console.error(e);
      return [];
    }
  }
  function clear() {
    if (window.confirm("Are you sure you want to clear all form data?")) {
      localStorage.removeItem("draft");
      enqueueSnackbar("Cleared");
    }
  }
  const handleSubmit = () => validate({});
  return (
    <form onSubmit={handleSubmit}>
      {error && <div className="alert">{error}</div>}
      <TextField name="fullName" label="Full name" />
      <TextField name="email" label="Email" />
      <TextField name="phone" label="Phone" type="text" />
      <input placeholder="Search the site" />
      <IconButton onClick={clear}><DeleteIcon /></IconButton>
      <button type="submit" disabled={!agreed}>Apply</button>
      <img src="/hero.png" />
      <div onClick={clear}>Clear everything</div>
    </form>
  );
}
