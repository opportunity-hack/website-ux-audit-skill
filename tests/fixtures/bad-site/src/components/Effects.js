import { useEffect, useState } from "react";

export default function Effects({ accessToken, eventId }) {
  const [events, setEvents] = useState([]);
  // Rotating credential in deps, plus one of three raw fetches of /api/events.
  useEffect(() => {
    fetch("/api/events").then((r) => r.json()).then(setEvents);
  }, [accessToken, eventId]);
  // Listener with no cleanup.
  useEffect(() => {
    window.addEventListener("resize", () => setEvents([]));
  }, []);
  // Async callback: React never sees a cleanup.
  useEffect(async () => {
    const res = await fetch(`/api/events/${eventId}`);
    setEvents(await res.json());
  }, [eventId]);
  // No dependency array: runs after every render.
  useEffect(() => {
    document.title = `${events.length} events`;
  });
  useEffect(() => {
    setEvents([]);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);
  return <p>{events.length} events</p>;
}
