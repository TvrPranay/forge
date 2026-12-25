"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useRef } from "react";

const ICONS = {
  home: "M3 11l9-8 9 8M6 9v11h12V9", calendar: "M4 6h16v15H4zM4 11h16M9 3v5M15 3v5", trophy: "M7 4h10v5a5 5 0 01-10 0zM7 6H4a3 3 0 003 4M17 6h3a3 3 0 01-3 4M12 14v5M8 20h8",
  help: "M9 9a3 3 0 116 0c0 2-3 2-3 5M12 18v.5", team: "M9 11a3.5 3.5 0 100-7 3.5 3.5 0 000 7zM2 20a7 7 0 0114 0M16 4a3.5 3.5 0 010 7M18 14a7 7 0 014 6",
  send: "M12 20V5M6 11l6-6 6 6", bell: "M6 17V10a6 6 0 0112 0v7H4h16M10 21h4", scan: "M4 9V4h5M15 4h5v5M20 15v5h-5M9 20H4v-5M4 12h16",
  star: "M12 3l3 6 6 1-4.5 4.5L18 21l-6-3-6 3 1.5-6.500L3 10l6-1z", grid: "M4 4h7v7H4zM13 4h7v7h-7zM4 13h7v7H4zM13 13h7v7h-7z", more: "M4 7h16M4 12h16M4 17h16",
} as const;
export type Icon = keyof typeof ICONS;
export type DockItem = { href: string; label: string; icon: Icon; main?: boolean };

const Glyph = ({ name }: { name: Icon }) => <svg viewBox="0 0 24 24" aria-hidden="true"><path d={ICONS[name]} /></svg>;

/**
 * Thumb-reach navigation for phones, with a sheet holding every other destination. Hidden on desktop by CSS.
 * Uses role="navigation" rather than <nav> so the desktop header rules for <nav> cannot reach it.
 */
export function MobileDock({ label, items, more, note, onSignOut }: {
  label: string; items: DockItem[]; more: (readonly [string, string])[]; note?: string; onSignOut?: () => void;
}) {
  const path = usePathname();
  const sheet = useRef<HTMLDialogElement>(null);
  const close = () => sheet.current?.close();
  const current = (href: string) => (path === href ? "page" as const : undefined);
  return (
    <>
      <div className="m-bar" role="navigation" aria-label={label}>
        {items.map((i) => <Link key={i.href} href={i.href} aria-current={current(i.href)} data-main={i.main || undefined}><Glyph name={i.icon} />{i.label}</Link>)}
        <button type="button" aria-haspopup="dialog" data-on={more.some(([href]) => href === path && !items.some((i) => i.href === href)) || undefined} onClick={() => sheet.current?.showModal()}><Glyph name="more" />More</button>
      </div>
      <dialog ref={sheet} className="m-sheet" aria-label="All pages" onClick={(e) => e.target === sheet.current && close()}>
        <div>
          <header>{note && <p>{note}</p>}<button type="button" aria-label="Close" onClick={close}>✕</button></header>
          <div role="navigation" aria-label="All pages">{more.map(([href, text]) => href === "/"
            // "/" is a server route returning the approved homepage document, so it needs a full navigation.
            ? <a key={href} href={href}>{text}</a>
            : <Link key={href} href={href} aria-current={current(href)} onClick={close}>{text}</Link>)}</div>
          {onSignOut && <button type="button" className="m-out" onClick={onSignOut}>Logout ↗</button>}
        </div>
      </dialog>
    </>
  );
}
