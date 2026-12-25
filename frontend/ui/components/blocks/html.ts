/** Markup shared by the desktop homepage, the phone homepage and the inner pages. Every inserted value is escaped. */
import { eventDates, inr, safeUrl } from "@data/constants/format";
import { EVENT } from "@data/constants/event";
import type { SiteContent } from "@data/services/publicContent";

export const esc = (v: unknown) => String(v ?? "").replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`);
type Settings = Record<string, unknown>;

const title = (kicker: string, a: string, accent: string) =>
  `<p class="fb-k">${kicker}</p><h2 class="fb-h">${a} <b>${accent}</b></h2>`;

/* ---------- Beyond the build ---------- */
const ICONS = {
  music: '<path d="M9 18V5l11-2v13"/><circle cx="6" cy="18" r="3"/><circle cx="17" cy="16" r="3"/>',
  fire: '<path d="M12 3c1 4 6 5 6 10a6 6 0 0 1-12 0c0-3 2-4 3-6 0 2 1 3 2 3 1-2 1-4 1-7z"/><path d="M4 21l16-2M4 19l16 2"/>',
  rocket: '<path d="M2 9l4-2 5 2 2-1 3-1 6 2-5 7-3 2-4-2-4-2z"/><path d="M11 9l-3 4c2 2 4 0 5-2l5 5"/>',
  net: '<circle cx="12" cy="12" r="9"/><ellipse cx="12" cy="12" rx="4" ry="9"/><path d="M3 12h18M5 7h14M5 17h14"/>',
};
const EXPERIENCES = [
  { key: "MUSICAL NIGHT", art: "music", text: "An evening of live music, entertainment and shared moments.", tags: "Live performance • Evening session • Acoustics & beats" },
  { key: "CAMPFIRE", art: "fire", text: "Spend time with fellow participants, connect and create memories.", tags: "Community • Outdoor experience • The night circle" },
  { key: "STARTUP CONNECT", art: "rocket", text: "Meet startup teams, interact with founders and explore potential.", tags: "Founders • Industry interaction • Venture hub" },
  { key: "NETWORKING", art: "net", text: "Connect with talented builders, industry professionals and innovators.", tags: "Collaboration • Builder network • 24H community" },
] as const;
const icon = (k: keyof typeof ICONS) => `<svg class="fb-ic" viewBox="0 0 24 24" aria-hidden="true">${ICONS[k]}</svg>`;

export function beyondHtml(c: SiteContent, uid: string) {
  const published = new Set(c.experiences.map((e) => e.title.toUpperCase()));
  const list = EXPERIENCES.filter((e) => published.has(e.key));
  if (!list.length) return "";
  const no = (i: number) => String(i + 1).padStart(2, "0");
  return `<div class="fb fb-beyond" data-beyond>${title("03 — Beyond the build", "Not everything happens on", "screen.")}
<p class="fb-note">Planned experiences, subject to confirmation</p>
<div class="fb-tabs" role="tablist" aria-label="Experiences">${list.map((e, i) => `<button type="button" role="tab" id="${uid}-t${i}" aria-controls="${uid}-p${i}" aria-selected="${i === 0}">${icon(e.art)}<em>${no(i)}</em><span>${e.key}</span></button>`).join("")}</div>
${list.map((e, i) => `<article class="fb-stage" role="tabpanel" id="${uid}-p${i}" aria-labelledby="${uid}-t${i}"${i ? " hidden" : ""}><div class="fb-copy"><strong>${no(i)}</strong><h3>${e.key}</h3><p>${e.text}</p><small>[ ${esc(e.tags)} ]</small></div><canvas data-art="${e.art}" aria-hidden="true"></canvas></article>`).join("")}
<div class="fb-minis">${list.map((e, i) => `<button type="button" class="fb-mini" data-go="${i}"${i ? "" : " hidden"}><i>${icon(e.art)}</i><span><b>${no(i)} — ${e.key}</b>${e.text}</span></button>`).join("")}</div></div>`;
}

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

/* ---------- FAQ as a conversation ---------- */
export function faqHtml(c: SiteContent, uid: string) {
  const list = c.faqs.slice(0, 6);
  return `<div class="fb fb-faq" data-chat><div class="fb-faqhead"><h2 class="fb-h">Got a question? <b>Just ask.</b></h2><p>Pick a question and FORGE answers, like a chat.</p><hr><p>Still stuck?<br><a href="/contact">Contact the organisers →</a></p><a class="fb-link" href="/faq">All questions ↗</a></div>
<div class="fb-thread">${list.length ? list.map((f, i) => `<div class="fb-turn${i ? "" : " on"}"><button type="button" class="fb-q" aria-expanded="${!i}" aria-controls="${uid}-a${i}"><i aria-hidden="true"></i><span>${esc(f.question)}</span></button><div class="fb-a" id="${uid}-a${i}" aria-live="polite"><em aria-hidden="true">F</em><p>${esc(f.answer)}</p><u aria-hidden="true"><s></s><s></s><s></s></u></div></div>`).join("") : '<p class="fb-empty">Answers will be published soon.</p>'}</div></div>`;
}

/* ---------- Footer: five filled pillars ---------- */
type Link = readonly [string, string];
export function footerHtml(s: Settings = {}, uid = "site") {
  const url = (k: string) => safeUrl(s[k]);
  const social = ([["instagram_url", "Instagram"], ["linkedin_url", "LinkedIn"], ["whatsapp_url", "WhatsApp Community"]] as const).filter(([k]) => url(k)).map(([k, l]) => [url(k), l] as Link);
  const start = String(s.start_date ?? EVENT.dates.start), end = String(s.end_date ?? EVENT.dates.end);
  const dates = eventDates(start, end).toLowerCase().replace(/(^|\s)\p{L}/gu, (m) => m.toUpperCase());
  const min = Number(s.team_min ?? EVENT.teamSize.min), max = Number(s.team_max ?? EVENT.teamSize.max);
  const link = ([href, label]: Link) => `<a href="${esc(href)}"${href.startsWith("http") ? ' target="_blank" rel="noopener noreferrer"' : ""}>${label}<b aria-hidden="true">↗</b></a>`;
  const text = (v: string) => `<span>${esc(v)}</span>`;
  const cols: [string, string[]][] = [
    ["Explore", ([["/", "Home"], ["/about", "About"], ["/schedule", "Schedule"], ["/prizes", "Prizes"], ["/sponsors", "Sponsors"], ["/gallery", "Gallery"]] as Link[]).map(link)],
    ["Participate", ([["/register", "Register Your Team"], ["/login", "Participant Login"], ["/about", "Event Information"], ["/faq", "FAQs"]] as Link[]).map(link)],
    ["Contact", ([["/contact", "Enquiry Form"], [s.contact_email ? `mailto:${String(s.contact_email)}` : "/contact", "Organiser Contact"], ["/contact#sponsorship", "Sponsorship Enquiries"], ["/contact#stall", "Stall Enquiries"], ...social] as Link[]).map(link)],
    ["The Event", [text(dates), text("24 hours, offline"), text(`Teams of ${min}–${max}`), text(`${inr(Number(s.fee_inr ?? EVENT.feePerPersonInr))} per person`)]],
    ["FORGE 2027", [text("Edition 01 • Powered by Teklozy"), text(String(s.venue || (s.city ? `Offline venue, ${String(s.city)}` : "Venue to be announced"))),
      ...([["/legal/privacy", "Privacy Policy"], ["/legal/terms", "Terms & Conditions"], ["/legal/refunds", "Refunds & Cancellation"]] as Link[]).map(link)]],
  ];
  // Phones open one group at a time using radio buttons (no script needed); desktop shows every group.
  const columns = cols.map(([name, rows], i) => `<div class="fb-col c${i}"><input class="fb-tab" type="radio" name="fb-${uid}" id="fb-${uid}-${i}"${i ? "" : " checked"}><h2><label for="fb-${uid}-${i}"><svg class="fb-side" viewBox="0 -30 100 212" preserveAspectRatio="none" aria-hidden="true"><text x="2" y="178" textLength="96" lengthAdjust="spacingAndGlyphs">${"FORGE"[i]}</text></svg><span>${name}</span></label></h2><nav aria-label="${name}">${rows.join("")}</nav></div>`).join("");
  // The letters have a row of their own, so all five share one top and one baseline.
  const word = [..."FORGE"].map((l, i) => `<div class="fb-letter c${i}" aria-hidden="true"><svg viewBox="0 -30 100 194" preserveAspectRatio="none"><text x="2" y="158" textLength="96" lengthAdjust="spacingAndGlyphs">${l}</text></svg></div>`).join("");
  return `<div class="fb-foot">${columns}${word}</div>`;
}
