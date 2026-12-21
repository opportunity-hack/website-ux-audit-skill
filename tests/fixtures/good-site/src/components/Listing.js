import { useState } from "react";
export default function Listing({ items }) {
  const params = new URLSearchParams(window.location.search);
  const [searchQuery, setSearchQuery] = useState(params.get("q") || "");
  const words = searchQuery.toLowerCase().split(/\s+/).filter(Boolean);
  const shown = items.filter((i) =>
    words.every((w) => (i.title + " " + i.tags).toLowerCase().includes(w)));
  return (
    <section>
      <p>{shown.length} results</p>
      <div style={{ overflowX: "auto" }}>
        <table><tbody>{shown.map((i) => <tr key={i.id}><td data-label="Title">{i.title}</td></tr>)}</tbody></table>
      </div>
      <a href="https://example.org" target="_blank" rel="noopener noreferrer">Partner</a>
    </section>
  );
}
