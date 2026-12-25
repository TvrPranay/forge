import Link from "next/link";
import { inr, longDate, safeUrl, time } from "@data/constants/format";
import type { SiteContent } from "@data/services/publicContent";
import { Fold } from "@ui/components/mobile/Fold";
import { Gallery } from "./Gallery";
import { EnquiryForm } from "./EnquiryForm";
import { Hero, Pending, Prose, Section } from "./parts";

type P = { site: SiteContent };
type Info = { title: string; body: string } | null;

export function About({ pages }: { pages: Info[] }) {
  return (<><Hero kicker="About the event" title="About" accent="FORGE.">Everything here is confirmed by the organising team. Topics still being finalised are marked.</Hero>
    {pages.map((p, i) => p && <Fold key={p.title} open={i === 0} no={String(i + 1).padStart(2, "0")} title={p.title}>{p.body ? <Prose text={p.body} /> : <Pending>Details will be published once confirmed.</Pending>}</Fold>)}
  </>);
}
export function TextPage({ page }: { page: Info & { title: string } }) {
  return (<><Hero kicker="FORGE 2027" title={page.title} /><div className="fx-section fx-single">{page.body ? <Prose text={page.body} /> : <Pending>This page has not been published yet.</Pending>}</div></>);
}
export function Schedule({ site }: P) {
  const days = [...new Set(site.schedule.map((s) => s.day))];
  return (<><Hero kicker="23–24 January 2027" title="24 hours." accent="Two days." />
    {days.length === 0 ? <div className="fx-section fx-single"><Pending>Activity timings are not confirmed yet. The schedule will appear here when published.</Pending></div> :
      days.map((day, i) => <Section key={day} no={`Day 0${i + 1}`} title={longDate(day)}><ol className="fx-timeline">
        {site.schedule.filter((s) => s.day === day).map((s) => <li key={s.id}><time>{time(s.starts_at) || "TBA"}{s.ends_at && ` – ${time(s.ends_at)}`}</time><h3>{s.title}</h3>{s.description && <p>{s.description}</p>}{s.location && <small>{s.location}</small>}</li>)}
      </ol></Section>)}
  </>);
}
export function Prizes({ site }: P) {
  const s = site.settings;
  const tiers = [["01", "First prize", s.prize_first_inr], ["02", "Second prize", s.prize_second_inr], ["03", "Third prize", s.prize_third_inr]] as const;
  const total = tiers.reduce((n, [, , v]) => n + Number(v ?? 0), 0);
  return (<><Hero kicker="Winner prizes" title="Real rewards." accent={`${inr(total)} total.`} />
    <div className="fx-prizes">{tiers.map(([no, label, amount]) => <div key={no}><span>{no}</span><p>{label}</p><strong>{amount ? inr(Number(amount)) : "TBA"}</strong></div>)}</div>
    <Section title="For every participant">{s.benefits ? <Prose text={String(s.benefits)} /> : <Pending>Participant benefits are not confirmed yet. They are separate from winner prizes and are not guaranteed until published here.</Pending>}</Section>
  </>);
}
export function Experience({ site }: P) {
  return (<><Hero kicker="Beyond the build" title="Not everything" accent="happens on screen." />
    <div className="fx-cards">{site.experiences.map((e, i) => <article key={e.id}><span className="fx-bignum">{String(i + 1).padStart(2, "0")}</span><h2>{e.title}</h2><p>{e.summary}</p><p className="fx-tagline">{e.is_guaranteed ? "Confirmed" : "Planned — subject to confirmation"}</p></article>)}</div>
    {site.settings.meals && <Section title="Meals and facilities"><Prose text={String(site.settings.meals)} /></Section>}
  </>);
}
const TIERS = [["title", "Title sponsor"], ["co_powered", "Co-powered sponsors"], ["technology", "Technology partners"], ["associate", "Associate partners"], ["community", "Community partners"], ["media", "Media partners"]] as const;
const Listing = ({ name, logo, website, text }: { name: string; logo: string; website: string; text?: string }) => (
  <article>
    {/* eslint-disable-next-line @next/next/no-img-element */}
    {safeUrl(logo) && <img src={logo} alt={`${name} logo`} loading="lazy" />}
    <h3>{name}</h3>{text && <p>{text}</p>}
    {safeUrl(website) && <a className="fx-link" href={website} target="_blank" rel="noopener noreferrer">Official website ↗</a>}
  </article>
);
export function Sponsors({ site }: P) {
  return (<><Hero kicker="The partnership arena" title="Great partners." accent="Greater possibilities." />
    {TIERS.map(([tier, label], i) => { const list = site.sponsors.filter((x) => x.tier === tier); return <Fold key={tier} open={list.length > 0 || i === 0} no={String(i + 1).padStart(2, "0")} title={label}>
      {list.length ? <div className="fx-cards">{list.map((x) => <Listing key={x.id} name={x.name} logo={x.logo_url} website={x.website} />)}</div> : <Pending />}</Fold>; })}
    <div className="fx-section fx-single"><Link className="fx-cta fx-auto" href="/contact#sponsorship">Sponsor FORGE <i>→</i></Link> <Link className="fx-cta fx-auto" href="/contact#stall">Book a stall <i>→</i></Link></div>
  </>);
}
export function Startups({ site }: P) {
  return (<><Hero kicker="Startup & industry showcase" title="Meet the" accent="builders." />
    <div className="fx-section fx-single">{site.showcase.length ? <div className="fx-cards">{site.showcase.map((x) => <Listing key={x.id} name={x.name} logo={x.logo_url} website={x.website} text={x.description} />)}</div> : <Pending>Participating companies will be listed once confirmed.</Pending>}</div></>);
}
export function GalleryView({ site }: P) {
  return (<><Hero kicker="The event archive" title="The moments." accent="The people." /><div className="fx-section fx-single"><Gallery albums={site.gallery} /></div></>);
}
const CATEGORIES = [["registration", "Registration"], ["experience", "Event experience"], ["travel", "Travel and facilities"], ["prizes", "Prizes and recognition"], ["rules", "Rules and submissions"]] as const;
const DETAILS = [["venue", "Venue"], ["directions", "Directions"], ["reporting", "Reporting instructions"], ["accommodation", "Fresh-up and accommodation"], ["meals", "Food"], ["transport", "Transportation"], ["what_to_bring", "What to bring"], ["emergency_contacts", "Emergency contacts"]] as const;
export function Faq({ site }: P) {
  return (<><Hero kicker="Information centre" title="Everything you" accent="need to know." />
    {CATEGORIES.map(([key, label], i) => { const list = site.faqs.filter((f) => f.category === key); return <Fold key={key} open={i === 0} no={String(i + 1).padStart(2, "0")} title={label}>
      {list.map((f) => <details key={f.id} className="fx-faq"><summary>{f.question}</summary><p>{f.answer}</p></details>)}{!list.length && <Pending>Answers will be published soon.</Pending>}</Fold>; })}
    <Fold title="Venue and facilities"><dl className="fx-dl">{DETAILS.map(([key, label]) => <div key={key}><dt>{label}</dt><dd>{site.settings[key] ? String(site.settings[key]) : <span className="fx-muted">To be confirmed</span>}</dd></div>)}</dl></Fold>
  </>);
}
export function Contact({ site }: P) {
  const links = [["whatsapp_url", "WhatsApp community"], ["instagram_url", "Instagram"], ["linkedin_url", "LinkedIn"]].filter(([k]) => safeUrl(site.settings[k!]));
  return (<><Hero kicker="Enquiries & community" title="Talk to" accent="FORGE." />
    <Fold open no="01" title="General enquiry"><EnquiryForm kind="general" /></Fold>
    <div id="sponsorship"><Fold anchor="sponsorship" no="02" title="Sponsorship"><EnquiryForm kind="sponsorship" /></Fold></div>
    <div id="stall"><Fold anchor="stall" no="03" title="Stall booking"><EnquiryForm kind="stall" /></Fold></div>
    {links.length > 0 && <Section title="Community">{links.map(([k, label]) => <a key={k} className="fx-btn" href={String(site.settings[k!])} target="_blank" rel="noopener noreferrer">{label} ↗</a>)}</Section>}
  </>);
}
