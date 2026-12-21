import { useEffect, useRef, useState } from "react";

// Correct effects, on purpose: the scanner must stay silent here.
export default function Effects({ accessToken, eventId }) {
  const [width, setWidth] = useState(0);
  const tokenRef = useRef(accessToken);
  // Ref sync: this is the fix for token rotation, not the bug.
  useEffect(() => {
    tokenRef.current = accessToken;
  }, [accessToken]);
  // External sync with exact-inverse cleanup.
  useEffect(() => {
    const onResize = () => setWidth(window.innerWidth);
    window.addEventListener("resize", onResize);
    return () => window.removeEventListener("resize", onResize);
  }, []);
  // Presence, not the rotating value; abort on cleanup.
  const hasToken = Boolean(accessToken);
  useEffect(() => {
    if (!hasToken) return undefined;
    const controller = new AbortController();
    fetch(`/api/profile/${eventId}`, { signal: controller.signal });
    return () => controller.abort();
  }, [hasToken, eventId]);
  return <p>{width}</p>;
}
