import { useEffect, useState } from "react";

export default function StatsCard() {
  const [count, setCount] = useState(0);
  useEffect(() => {
    fetch("/api/events").then((r) => r.json()).then((rows) => setCount(rows.length));
  }, []);
  return <p>{count}</p>;
}
