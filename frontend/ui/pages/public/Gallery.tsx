"use client";
/* eslint-disable @next/next/no-img-element */
import * as Dialog from "@radix-ui/react-dialog";
import { useState } from "react";
import { safeUrl } from "@data/constants/format";
import type { SiteContent } from "@data/services/publicContent";
import { Pending } from "./parts";

export function Gallery({ albums }: { albums: SiteContent["gallery"] }) {
  const [year, setYear] = useState(0);
  const [at, setAt] = useState<number | null>(null);
  const shown = albums.filter((a) => (!year || a.year === year) && a.items.length);
  const media = shown.flatMap((a) => a.items).filter((m) => safeUrl(m.url));
  const years = [...new Set(albums.map((a) => a.year))].sort();
  const current = at === null ? null : media[at];
  const step = (n: number) => setAt((i) => ((i ?? 0) + n + media.length) % media.length);
  if (!albums.some((a) => a.items.length)) return <Pending>Photos and films will appear here once uploaded.</Pending>;
  return (
    <>
      <div className="fx-filters" role="group" aria-label="Filter by year">
        {[0, ...years].map((y) => <button key={y} className="fx-btn" aria-pressed={year === y} onClick={() => setYear(y)}>{y || "All"}</button>)}
      </div>
      {shown.map((album) => <section key={album.id}><h2 className="fx-album">{album.title} <small>{album.event} · {album.year}</small></h2>
        <div className="fx-masonry">{album.items.filter((m) => safeUrl(m.url)).map((m) => (
          <figure key={m.id}><button onClick={() => setAt(media.findIndex((x) => x.id === m.id))} aria-label={m.caption || "Open media"}>
            {m.kind === "photo" || safeUrl(m.thumbnail_url) ? <img src={safeUrl(m.thumbnail_url) || m.url} alt={m.caption} loading="lazy" /> : <span>▶ Video</span>}
          </button>{m.caption && <figcaption>{m.caption}</figcaption>}</figure>
        ))}</div></section>)}
      <Dialog.Root open={at !== null} onOpenChange={(o) => !o && setAt(null)}>
        <Dialog.Portal><Dialog.Overlay className="fx-veil" />
          <Dialog.Content className="fx-viewer" aria-describedby={undefined} onKeyDown={(e) => { if (e.key === "ArrowLeft") step(-1); if (e.key === "ArrowRight") step(1); }}>
            <Dialog.Title>{current?.caption || "Gallery"}</Dialog.Title>
            {current && (current.kind === "video" ? <a className="fx-cta fx-auto" href={current.url} target="_blank" rel="noopener noreferrer">Play video ↗</a> : <img src={current.url} alt={current.caption} />)}
            <div><button className="fx-btn" onClick={() => step(-1)}>← Previous</button><button className="fx-btn" onClick={() => step(1)}>Next →</button><Dialog.Close className="fx-btn">Close</Dialog.Close></div>
          </Dialog.Content>
        </Dialog.Portal>
      </Dialog.Root>
    </>
  );
}
