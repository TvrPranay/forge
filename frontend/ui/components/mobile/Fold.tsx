"use client";
import { useEffect, useId, useState, type ReactNode } from "react";
import { PHONE, useMobile } from "./useMobile";

/** A page section that folds open and closed on phones. On desktop it is the plain section. */
export function Fold({ no, title, open = false, anchor, children }: { no?: string; title: string; open?: boolean; anchor?: string; children: ReactNode }) {
  const phone = useMobile();
  const [shown, setShown] = useState(open);
  const id = useId();
  useEffect(() => {
    if (!anchor) return;
    const check = () => {
      if (window.location.hash !== `#${anchor}`) return;
      setShown(true);
      // The sections above fold after hydration, so bring this one back into view.
      if (window.matchMedia(PHONE).matches) setTimeout(() => document.getElementById(anchor)?.scrollIntoView(), 80);
    };
    const first = setTimeout(check, 0);
    window.addEventListener("hashchange", check);
    return () => { clearTimeout(first); window.removeEventListener("hashchange", check); };
  }, [anchor]);
  const heading = <>{no && <span className="fx-orange">{no} {"// "}</span>}{title}</>;
  return (
    <section className="fx-section" data-fold={phone ? (shown ? "open" : "shut") : undefined}>
      <h2>{phone ? <button type="button" aria-expanded={shown} aria-controls={id} onClick={() => setShown(!shown)}><span>{heading}</span></button> : heading}</h2>
      <div id={id} hidden={phone && !shown}>{children}</div>
    </section>
  );
}
