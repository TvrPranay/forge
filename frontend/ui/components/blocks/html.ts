/** Markup shared by the desktop homepage, the phone homepage and the inner pages. Every inserted value is escaped. */
import { eventDates, inr, safeUrl } from "@data/constants/format";
import { EVENT } from "@data/constants/event";
import type { SiteContent } from "@data/services/publicContent";

export const esc = (v: unknown) => String(v ?? "").replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`);
type Settings = Record<string, unknown>;

const title = (kicker: string, a: string, accent: string) =>
  `<p class="fb-k">${kicker}</p><h2 class="fb-h">${a} <b>${accent}</b></h2>`;

/* ---------- Sponsors ---------- */
const TIERS = [["technology", "Technology partners"], ["associate", "Associate partners"], ["community", "Community partners"], ["media", "Media partners"]] as const;

export function sponsorsHtml(c: SiteContent) {
  const by = (tier: string) => c.sponsors.filter((s) => s.tier === tier);
  const logo = (url: string, name: string) => (safeUrl(url) ? `<img src="${esc(url)}" alt="${esc(name)}" loading="lazy">` : `<b>${esc(name)}</b>`);
  const t = by("title")[0];
  const co = by("co_powered");
  const slots = [...co, ...Array(Math.max(0, 2 - co.length)).fill(null)] as ((typeof co)[number] | null)[];
  const card = (s: (typeof co)[number] | null) => s
    ? `<article class="fb-co"><div class="fb-logo">${logo(s.logo_url, s.name)}</div><h3>${esc(s.name)}</h3><p>${esc(s.description || "Co-powered partner of FORGE 2027.")}</p>${safeUrl(s.website) ? `<a href="${esc(s.website)}" target="_blank" rel="noopener noreferrer">Visit website ↗</a>` : "<small>Co-powered partner</small>"}</article>`
    : `<a class="fb-co open" href="/contact#sponsorship"><div class="fb-logo"><b>+</b></div><h3>Partner slot open</h3><p>Co-powered partnership: track leadership, mentoring or an innovation track.</p><small>Claim this slot ↗</small></a>`;
  // Only a published title sponsor is ever named; the organiser is not assumed to be one.
  const mark = t && safeUrl(t.logo_url) ? logo(t.logo_url, t.name) : "";
  const more = TIERS.map(([key, label]) => [label, by(key)] as const).filter(([, l]) => l.length);
  return `<div class="fb fb-sponsors">${title("05 — The partnership arena", "Only 3 partners. One powerful", "ecosystem.")}
${t
  ? `<article class="fb-title${mark ? "" : " solo"}">${mark ? `<div class="fb-logo">${mark}</div>` : ""}<div><small>Title partner</small><h3>${esc(t.name)}</h3><p>${esc(t.description || "Full title partnership, naming rights, opening ceremony keynote.")}</p></div></article>`
  : `<a class="fb-title solo open" href="/contact#sponsorship"><div><small>Title partner</small><h3>Title partner slot open</h3><p>Full title partnership, naming rights, opening ceremony keynote. Claim this slot ↗</p></div></a>`}
<div class="fb-cos">${slots.map(card).join("")}</div>
${more.map(([label, l]) => `<div class="fb-tier"><small>${label}</small>${l.map((s) => `<span>${esc(s.name)}</span>`).join("")}</div>`).join("")}
<div class="fb-acts"><a class="fb-btn" href="/contact#sponsorship">Become a partner →</a><a class="fb-link" href="/contact#sponsorship">Request the sponsorship deck ↗</a><a class="fb-link" href="/contact#stall">Enquire about a stall ↗</a></div></div>`;
}

const forgeMark = '<svg viewBox="0 0 26 28" width="18" height="19" aria-hidden="true"><path fill="currentColor" d="M4 0H26L22 6H9L7 12H18L14 17H6L3 28H0Z"/></svg>';

export function faqHtml(c: SiteContent, uid: string) {
  const list = c.faqs.slice(0, 6);
  return `<div class="fb fb-faq" data-chat>
    <header class="fb-faqhead">
      <h2>Got a question? <b>Just ask.</b></h2>
      <p>Pick a question and FORGE answers, like a chat.</p>
    </header>
    <div class="fb-thread">${list.length ? list.map((f, i) => `<details class="fb-turn" name="${uid}"${i ? "" : " open"}>
      <summary class="fb-q"><i aria-hidden="true"></i><span>${esc(f.question)}</span></summary>
      <div class="fb-a"><span class="fb-avatar" aria-hidden="true">${forgeMark}</span><p>${esc(f.answer)}</p><span class="fb-typing" aria-hidden="true"><i></i><i></i><i></i></span></div>
    </details>`).join("") : '<p class="fb-empty">Answers will be published soon.</p>'}</div>
    <div class="fb-faq-links"><span>Still stuck? <a href="/contact">Contact the organisers →</a></span><a href="/faq">All questions ↗</a></div>
  </div>`;
}

type Link = readonly [string, string];

const factsIcons = {
  dates: '<path d="M5 7h14v13H5zM8 4v5m8-5v5M5 11h14"/>',
  teams: '<circle cx="10" cy="8" r="3"/><path d="M4 19v-1a6 6 0 0 1 12 0v1m0-14a3 3 0 0 1 0 6m2 2a5 5 0 0 1 3 5v1"/>',
  fee: '<path d="M4 7h16v3a2 2 0 0 0 0 4v3H4v-3a2 2 0 0 0 0-4zM13 9v.5m0 2.5v.5m0 2.5v.5"/>',
  location: '<path d="M19 10c0 5-7 10-7 10s-7-5-7-10a7 7 0 0 1 14 0Z"/><circle cx="12" cy="10" r="2.5"/>',
};
const footerArrow = '<svg viewBox="0 0 20 20" width="16" height="16" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 10h12m-5-5 5 5-5 5"/></svg>';

export function footerHtml(s: Settings = {}) {
  const social = ([["instagram_url", "Instagram"], ["linkedin_url", "LinkedIn"], ["whatsapp_url", "WhatsApp"]] as const)
    .flatMap(([key, label]): Link[] => {
      const href = safeUrl(s[key]);
      return href ? [[href, label]] : [];
    });
  const start = String(s.start_date || EVENT.dates.start), end = String(s.end_date || EVENT.dates.end);
  const dates = eventDates(start, end).toLowerCase().replace(/(^|\s)\p{L}/gu, (c) => c.toUpperCase());
  const min = Number(s.team_min ?? EVENT.teamSize.min), max = Number(s.team_max ?? EVENT.teamSize.max);
  const place = String(s.venue || s.city || "Venue to be announced");
  const link = ([href, label]: Link) => `<a href="${esc(href)}"${href.startsWith("http") ? ' target="_blank" rel="noopener noreferrer"' : ""}>${esc(label)}</a>`;
  const groups: readonly [string, readonly Link[]][] = [
    ["Explore", [["/", "Home"], ["/about", "About"], ["/schedule", "Schedule"], ["/prizes", "Prizes"], ["/sponsors", "Sponsors"], ["/gallery", "Gallery"]]],
    ["Participate", [["/register", "Register your team"], ["/login", "Participant login"], ["/experience", "Event experience"], ["/faq", "FAQs"]]],
    ["Contact", [["/contact", "Enquiry form"], [s.contact_email ? `mailto:${String(s.contact_email)}` : "/contact", "Organiser contact"], ["/contact#sponsorship", "Sponsorship enquiries"], ["/contact#stall", "Stall enquiries"]]],
  ];
  const legal: Link[] = [["/legal/privacy", "Privacy Policy"], ["/legal/terms", "Terms & Conditions"], ["/legal/refunds", "Refunds & Cancellation"]];
  const facts = [
    ["dates", "Date & format", `${dates} · 24 hours, offline`],
    ["teams", "Teams", `${min}–${max} members per team`],
    ["fee", "Fee", `${inr(Number(s.fee_inr ?? EVENT.feePerPersonInr))} per person`],
    ["location", "Location", place],
  ] as const;

  return `<div class="fb-foot">
    <div class="ff-main ff-inner">
      <div class="ff-intro">
        <a class="ff-brand" href="/">${forgeMark}<span>FORGE <b>2027</b></span></a>
        <h2>A 24-hour offline hackathon</h2>
        <p>${esc(dates)}${s.city ? ` · ${esc(s.city)}` : ""}</p>
        <div class="ff-actions"><a href="/register">Register your team ${footerArrow}</a><a href="/login">Participant login</a></div>
      </div>
      <div class="ff-groups">${groups.map(([label, links]) => `<nav aria-label="${label}"><h2>${label}</h2>${links.map(link).join("")}</nav>`).join("")}</div>
      <div class="ff-facts"><h2>The event</h2><dl>${facts.map(([key, label, value]) => `<div>
        <span class="ff-icon" aria-hidden="true"><svg viewBox="0 0 24 24" width="17" height="17" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round">${factsIcons[key]}</svg></span>
        <dt>${label}</dt><dd>${esc(value)}</dd>
      </div>`).join("")}</dl></div>
    </div>
    <div class="ff-wordmark ff-inner" aria-hidden="true"><svg viewBox="0 0 1200 165" focusable="false">
      <text x="4" y="144" textLength="1192" lengthAdjust="spacingAndGlyphs">FORGE 2027</text>
    </svg></div>
    <div class="ff-bottom"><div class="ff-inner">
      <p>© 2027 FORGE 2027 · Edition 01 · Powered by Teklozy</p>
      <nav aria-label="Legal">${legal.map(link).join("")}</nav>
      ${social.length ? `<nav aria-label="Social media">${social.map(link).join("")}</nav>` : ""}
    </div></div>
  </div>`;
}
