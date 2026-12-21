import { useState } from "react";
export default function Listing({ items }) {
  const [searchQuery, setSearchQuery] = useState("");
  const [page, setPage] = useState(1);
  const shown = items.filter((i) => i.title.toLowerCase().includes(searchQuery.toLowerCase()));
  return (
    <section>
      <table><tbody>{shown.map((i) => <tr key={i.id}><td>{i.title}</td></tr>)}</tbody></table>
      <a href="https://example.org" target="_blank">Partner</a>
    </section>
  );
}
