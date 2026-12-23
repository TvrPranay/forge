import type { ReactNode } from "react";

export function Hero({ kicker, title, accent, children }: { kicker: string; title: string; accent?: string; children?: ReactNode }) {
  return (
    <header className="fx-pagehead">
      <p className="fx-kicker">{kicker}</p>
      <h1><span className="fx-mask"><span>{title}</span></span>{accent && <span className="fx-mask"><span className="fx-orange">{accent}</span></span>}</h1>
      <div className="fx-rule" />
      {children && <div className="fx-lead">{children}</div>}
    </header>
  );
}
export const Section = ({ no, title, children }: { no?: string; title: string; children: ReactNode }) => (
  <section className="fx-section"><h2>{no && <span className="fx-orange">{no} {"// "}</span>}{title}</h2><div>{children}</div></section>
);
export const Pending = ({ children = "To be announced" }: { children?: ReactNode }) => <p className="fx-pending">{children}</p>;

/** Plain text with "## " sub-headings. No HTML is interpreted. */
export function Prose({ text }: { text: string }) {
  return <>{text.split(/\n{2,}|\n(?=## )/).map((block, i) => {
    const [first = "", ...rest] = block.split("\n");
    if (!first.startsWith("## ")) return <p key={i}>{block}</p>;
    return <div key={i}><h3>{first.slice(3)}</h3>{rest.length > 0 && <p>{rest.join("\n")}</p>}</div>;
  })}</>;
}
