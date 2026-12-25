"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useState, type ReactNode } from "react";
import { MobileDock } from "@ui/components/mobile/MobileDock";
import { useSignOut, type User } from "@data/services/session";

export const PORTAL = [["", "Dashboard"], ["team", "My Team"], ["workspace", "Submission"], ["history", "History"], ["schedule", "Schedule"], ["announcements", "Announcements"],
  ["notifications", "Notifications"], ["pass", "Pass"], ["support", "Help"], ["settings", "Settings"]] as const;

export function PortalShell({ user, children }: { user: User; children: ReactNode }) {
  const path = usePathname();
  const [open, setOpen] = useState(false);
  const signOut = useSignOut("/login");
  return (
    <div className="fx-portal">
      <header>
        <Link href="/" className="fx-logo">FORGE 2027 / Edition 01</Link><span className="fx-by">Powered by<br />Teklozy</span>
        <button className="fx-btn fx-burger" aria-expanded={open} aria-controls="portal-nav" onClick={() => setOpen(!open)}>Menu</button>
        <nav id="portal-nav" aria-label="Participant portal" data-open={open || undefined}>
          {PORTAL.map(([slug, label]) => {
            const href = slug ? `/participant/${slug}` : "/participant";
            return <Link key={label} href={href} aria-current={path === href ? "page" : undefined} onClick={() => setOpen(false)}>{label}</Link>;
          })}
          <button onClick={() => signOut()}>Logout ↗</button>
        </nav>
        <span className="fx-who">{user.full_name}</span>
      </header>
      <main key={path}>{children}</main>
      <footer>• FORGE 2027 participant command centre • Powered by Teklozy • 23–24 January 2027</footer>
      <MobileDock label="Portal shortcuts" note={user.full_name} onSignOut={signOut} items={[{ href: "/participant", label: "Home", icon: "home" }, { href: "/participant/team", label: "Team", icon: "team" }, { href: "/participant/workspace", label: "Submit", icon: "send", main: true }, { href: "/participant/notifications", label: "Alerts", icon: "bell" }]}
        more={PORTAL.map(([slug, label]) => [slug ? `/participant/${slug}` : "/participant", label] as const)} />
    </div>
  );
}
