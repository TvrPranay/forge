import Link from "next/link";
import type { ReactNode } from "react";
import { MobileDock } from "@ui/components/mobile/MobileDock";

const NAV = [["/about", "About"], ["/schedule", "Schedule"], ["/prizes", "Prizes"], ["/experience", "Experience"], ["/sponsors", "Sponsors"], ["/startups", "Startups"], ["/gallery", "Gallery"], ["/faq", "FAQ"], ["/contact", "Contact"]] as const;

export function SiteShell({ children }: { children: ReactNode }) {
  const links = NAV.map(([href, label]) => <Link key={href} href={href}>{label}</Link>);
  return (
    <>
      <header className="fx-nav">
        {/* "/" is a server route that returns the approved homepage document, so a full navigation is required. */}
        {/* eslint-disable-next-line @next/next/no-html-link-for-pages */}
        <a href="/" className="fx-logo">FORGE 2027</a><span className="fx-by">Powered by <b>Teklozy</b></span>
        <nav aria-label="Main" className="fx-links">{links}</nav>
        <span className="fx-navend"><Link href="/login" className="fx-btn">Login</Link><Link href="/register" className="fx-btn fx-solid">Register →</Link></span>
        <details className="fx-menu"><summary aria-label="Menu">Menu</summary><nav aria-label="Mobile">{links}<Link href="/login">Participant login</Link></nav></details>
      </header>
      <main>{children}</main>
      <footer className="fx-footer"><b className="fx-logo">FORGE 2027 {"//"} Edition 01</b>
        <nav aria-label="Legal"><Link href="/legal/privacy">Privacy</Link><Link href="/legal/terms">Terms</Link><Link href="/legal/refunds">Refunds</Link><Link href="/contact">Contact</Link></nav>
        <small>© 2027 FORGE. Powered by Teklozy.</small>
      </footer>
      <MobileDock label="Quick navigation" items={[{ href: "/schedule", label: "Schedule", icon: "calendar" }, { href: "/prizes", label: "Prizes", icon: "trophy" }, { href: "/register", label: "Register", icon: "send", main: true }, { href: "/faq", label: "FAQ", icon: "help" }]}
        more={[["/", "Home"], ...NAV, ["/login", "Participant login"]]} />
    </>
  );
}
