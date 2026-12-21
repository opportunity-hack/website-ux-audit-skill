import { useRouter } from "next/router";
export default function Navbar() {
  const { pathname } = useRouter();
  const links = [["/events", "Events"], ["/projects", "Projects"], ["/about", "About"]];
  return (
    <nav>
      {links.map(([href, label]) => (
        <a key={href} href={href} aria-current={pathname === href ? "page" : undefined}>{label}</a>
      ))}
    </nav>
  );
}
