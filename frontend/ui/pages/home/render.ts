/** Fills the approved homepage with backend content. Every inserted value is escaped. */
import { readFile } from "node:fs/promises";
import { join } from "node:path";
import { eventDates, inr, longDate, safeUrl, time } from "@data/constants/format";
import type { SiteContent } from "@data/services/publicContent";
import { renderMobile } from "./mobile";

const esc = (v: unknown) => String(v ?? "").replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`);

const head = (kicker: string, a: string, b: string) =>
  `<p class="fx-k">${kicker}</p><h2><span class="fx-m"><span>${a}</span></span><span class="fx-m"><span class="o">${b}</span></span></h2>`;

function schedule(c: SiteContent) {
  const days = [...new Set(c.schedule.map((s) => s.day))];
  const body = days.length
    ? `<div class="fx-days">${days.map((day, i) => `<div><h3>Day 0${i + 1} — ${esc(longDate(day))}</h3><ol>${c.schedule.filter((s) => s.day === day).map((s) =>
        `<li><time>${esc(time(s.starts_at) || "TBA")}${s.ends_at ? ` – ${esc(time(s.ends_at))}` : ""}</time><b>${esc(s.title)}</b><p>${esc(s.description)}</p><small>${esc(s.location)}</small></li>`).join("")}</ol></div>`).join("")}</div>`
    : `<p class="fx-empty">The detailed schedule will be published here once the organising team confirms it.</p>`;
  return `<div class="fx-flow">${head("04 // The 24-hour schedule", "24 hours.", "One continuous build.")}${body}<a class="fx-a" href="/schedule">Full schedule →</a></div>`;
}

function gallery(c: SiteContent) {
  const items = c.gallery.flatMap((a) => a.items.map((m) => ({ ...m, album: a }))).filter((m) => safeUrl(m.url)).slice(0, 8);
  const body = items.length
    ? `<div class="fx-gal">${items.map((m) => {
        const thumb = safeUrl(m.thumbnail_url) || (m.kind === "photo" ? m.url : "");
        const img = thumb ? `<img src="${esc(thumb)}" alt="${esc(m.caption)}" loading="lazy">` : "<span>Video</span>";
        return m.kind === "photo"
          ? `<button class="card" data-full="${esc(m.url)}" data-cat="${m.album.year}" data-cap="${esc(m.caption)}">${img}</button>`
          : `<a class="fx-vid" href="${esc(m.url)}" target="_blank" rel="noopener noreferrer">${img}<b>▶ ${esc(m.caption)}</b></a>`;
      }).join("")}</div>`
    : `<p class="fx-empty">Photos and films from FORGE 2027 will appear here.</p>`;
  return `<div class="fx-flow">${head("06 // The event archive", "The moments.", "The people. The build.")}${body}<a class="fx-a" href="/gallery">View all gallery →</a></div>`;
}

function faq(c: SiteContent) {
  return `<div class="fx-flow">${head("07 // Participant information", "Everything you", "need to know.")}<div class="fx-faqs">${c.faqs.slice(0, 6).map((f) =>
    `<details><summary>${esc(f.question)}</summary><p>${esc(f.answer)}</p></details>`).join("")}</div><a class="fx-a" href="/faq">All information →</a></div>`;
}

export async function renderHome(c: SiteContent, siteUrl: string) {
  let html = await readFile(join(process.cwd(), "ui/pages/home/template.html"), "utf8");
  const s = c.settings;
  const num = (k: string) => Number(s[k] ?? 0);
  const dates = s.start_date && s.end_date ? eventDates(String(s.start_date), String(s.end_date)) : "DATES TO BE ANNOUNCED";
  const city = String(s.city ?? "");
  const total = num("prize_first_inr") + num("prize_second_inr") + num("prize_third_inr");
  const values: Record<string, string> = {
    dates, team: `${num("team_min")}–${num("team_max")}`, fee: inr(num("fee_inr")),
    venueLine: String(s.venue ?? (city ? `OFFLINE VENUE / ${city.toUpperCase()}` : "VENUE TO BE ANNOUNCED")),
    cityDot: city ? `${city.toUpperCase()} • ` : "", citySlash: city ? `// ${city.toUpperCase()}` : "",
    p1: inr(num("prize_first_inr")), p2: inr(num("prize_second_inr")), p3: inr(num("prize_third_inr")), total: inr(total),
    p1N: String(num("prize_first_inr")), p2N: String(num("prize_second_inr")), p3N: String(num("prize_third_inr")), totalN: String(total),
    enrolment: s.registration_open ? "ENROLMENT OPEN" : "REGISTRATION OPENS SOON",
    email: String(s.contact_email ?? "use the enquiry form"),
    pageTitle: "FORGE 2027 — National Technology Hackathon",
    description: `24-hour offline hackathon, ${dates}. Powered by Teklozy.`,
    siteUrl,
    title1: "TITLE SPONSOR", title2: "OPPORTUNITY",
  };
  for (const [prefix, tier] of [["co", "co_powered"], ["tech", "technology"], ["assoc", "associate"], ["comm", "community"], ["media", "media"]] as const) {
    const list = c.sponsors.filter((x) => x.tier === tier);
    for (let i = 1; i <= 3; i++) values[`${prefix}${i}`] = list[i - 1]?.name ?? `${tier.replace("_", "-").toUpperCase()} PARTNER 0${i}`;
  }
  const title = c.sponsors.find((x) => x.tier === "title");
  if (title) Object.assign(values, { title1: title.name, title2: "TITLE SPONSOR" });
  // Community links exist only when an official URL has been confirmed.
  for (const key of ["instagram_url", "linkedin_url", "whatsapp_url"]) {
    const url = safeUrl(s[key]);
    if (url) values[key] = url;
    else html = html.replace(new RegExp(`<a [^>]*href="\\{\\{${key}\\}\\}"[\\s\\S]*?</a>`, "g"), "");
  }
  // Experiences removed or unpublished by the organiser disappear from the page.
  const published = new Set(c.experiences.map((e) => e.title.toUpperCase()));
  html = html.replace(/data-exp="([^"]*)"/g, (_, name: string) => (published.has(name) ? "" : "hidden"));
  if (s.home_notice) html = html.replace(/<body[^>]*>/, (tag) => `${tag}<p style="margin:0;padding:8px 16px;background:#000;color:#fff;text-align:center;font:600 13px/1.4 sans-serif">${esc(s.home_notice)}</p>`);
  const blocks: Record<string, string> = { scheduleHtml: schedule(c), galleryHtml: gallery(c), faqHtml: faq(c), mobileHtml: renderMobile(c, values) };
  return html.replace(/\{\{(\w+)\}\}/g, (_, key: string) => blocks[key] ?? esc(values[key] ?? ""));
}
