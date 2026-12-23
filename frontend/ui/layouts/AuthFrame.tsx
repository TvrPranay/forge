import Link from "next/link";
import type { ReactNode } from "react";

export function AuthFrame({ title, accent, tag, aside, children }: {
  title: string[]; accent?: string; tag: string; aside?: ReactNode; children: ReactNode;
}) {
  return (
    <div className="fx-auth">
      <header>
        <Link href="/" className="fx-logo">FORGE 2027 {"//"} EDITION 01</Link>
        <span className="fx-by">• Powered by <b>Teklozy</b></span>
        <span className="fx-aside">{aside}</span>
      </header>
      <section className="fx-hero" aria-hidden="false">
        <h1>
          {title.map((line, i) => <span key={line} className="fx-mask"><span style={{ animationDelay: `${i * 0.09}s` }}>{line}</span></span>)}
          {accent && <span className="fx-mask"><span className="fx-orange" style={{ animationDelay: "0.2s" }}>{accent}</span></span>}
        </h1>
        <p className="fx-tag">[ {tag} ]</p>
      </section>
      <main className="fx-panel">{children}</main>
    </div>
  );
}
