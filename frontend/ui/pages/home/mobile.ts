/** Phone layout of the homepage. Same backend content as desktop, its own structure. Hidden from 900px up. */
import { longDate, safeUrl, time } from "@data/constants/format";
import { faqHtml, footerHtml, sponsorsHtml } from "@ui/components/blocks/html";
import type { SiteContent } from "@data/services/publicContent";
import { renderHero } from "./hero";
import { renderBeyond, renderPrizes } from "./showcase";

type Values = Record<string, string>;
const esc = (v: unknown) => String(v ?? "").replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`);
const no = (i: number) => String(i + 1).padStart(2, "0");

const head = (kicker: string, a: string, b: string) =>
  `<p class="m-k">${kicker}</p><h2 class="m-h"><span><i>${a}</i></span><span><i class="o">${b}</i></span></h2>`;

export function renderMobile(c: SiteContent, v: Values) {
  const s = c.settings;
  const menu = [["#m-experience", "The experience"], ["#m-schedule", "Schedule"], ["#m-prizes", "Prizes"], ["#m-sponsors", "Sponsors"], ["#m-gallery", "Gallery"], ["#m-faq", "FAQ"], ["/about", "About"], ["/contact", "Contact"]];

  const phases = [["Discover", "Find the problem. Challenge assumptions. Define an idea.", "Exploration &amp; scoping • initial hours"],
    ["Build", "Collaborate, experiment, develop and test a solution.", "24-hour build • execution, code &amp; prototype"],
    ["Showcase", "Demonstrate the project, present the outcome and compete.", "Demo &amp; evaluation"]];

  const days = [...new Set(c.schedule.map((x) => x.day))];
  const schedule = days.length
    ? `<div class="m-seg" role="tablist">${days.map((d, i) => `<button role="tab" id="m-tab-${i}" aria-controls="m-day-${i}" aria-selected="${i === 0}">Day ${no(i)}<small>${esc(longDate(d))}</small></button>`).join("")}</div>${days.map((d, i) =>
        `<ol class="m-line" role="tabpanel" id="m-day-${i}" aria-labelledby="m-tab-${i}"${i ? " hidden" : ""}>${c.schedule.filter((x) => x.day === d).map((x) =>
          `<li><time>${esc(time(x.starts_at) || "TBA")}${x.ends_at ? ` – ${esc(time(x.ends_at))}` : ""}</time><b>${esc(x.title)}</b>${x.description ? `<p>${esc(x.description)}</p>` : ""}${x.location ? `<small>${esc(x.location)}</small>` : ""}</li>`).join("")}</ol>`).join("")}`
    : `<p class="m-empty">The detailed schedule will be published here once the organising team confirms it.</p>`;

  const items = c.gallery.flatMap((a) => a.items).filter((m) => safeUrl(m.url)).slice(0, 8);
  let photo = 0;
  const gallery = items.length
    ? `<div class="m-mosaic">${items.map((m) => {
        const thumb = safeUrl(m.thumbnail_url) || (m.kind === "photo" ? m.url : "");
        const img = thumb ? `<img src="${esc(thumb)}" alt="${esc(m.caption)}" loading="lazy">` : "<span></span>";
        return m.kind === "photo"
          ? `<button data-photo="${photo++}" aria-label="View ${esc(m.caption)}">${img}</button>`
          : `<a href="${esc(m.url)}" target="_blank" rel="noopener noreferrer">${img}<b>▶ ${esc(m.caption)}</b></a>`;
      }).join("")}</div>`
    : `<p class="m-empty">Photos and films from FORGE 2027 will appear here.</p>`;

  return `<div id="m">
<header class="m-top home-header">
  <a href="#m-top" class="m-logo" aria-label="FORGE 2027 home"><svg viewBox="0 0 26 28" aria-hidden="true"><path d="M4 0H26L22 6H9L7 12H18L14 17H6L3 28H0Z"/></svg>FORGE 2027</a>
  <span class="m-by">Powered by<img src="/site/assets/img/teklozy.png" alt="Teklozy" width="62"></span>
  <a class="home-login" href="/login" aria-label="Participant login">Login</a>
  <button type="button" class="m-open home-menu" aria-label="Open menu" aria-haspopup="dialog" aria-controls="m-menu"><svg viewBox="0 0 20 20" width="20" height="20" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" aria-hidden="true"><path d="M4 7h12M4 13h12"/></svg></button>
</header>

<dialog id="m-menu" aria-label="Menu"><div class="m-menuhead"><span class="m-logo">FORGE 2027</span><button type="button" class="m-close" aria-label="Close menu">✕</button></div>
<nav>${menu.map(([href, label], i) => `<a href="${href}" style="--i:${i}"><em>${no(i)}</em>${label}</a>`).join("")}</nav>
<div class="m-actions"><a class="m-btn" href="/register">Register now →</a><a class="m-btn ghost" href="/login">Participant login</a></div></dialog>

<main>
${renderHero(c, v, true)}
<div class="m-ticker" aria-hidden="true"><div>${"<span>Ideas into impact</span><span>24H live</span><span>Build. Break. Innovate.</span>".repeat(2)}</div></div>

<section id="m-experience" data-r>${head("01 — The FORGE experience", "Where ideas", "become real.")}
<p class="m-lead">An intense 24-hour journey from identifying a problem to building a solution and presenting what you've created.</p>
<ol class="m-stack">${phases.map(([name, text, tag], i) => `<li style="--i:${i}"><em aria-hidden="true">${no(i)}</em><h3>${name}</h3><p>${text}</p><small>Phase ${no(i)} • ${tag}</small></li>`).join("")}</ol></section>

${renderPrizes(s, true)}

${renderBeyond(c, true)}

<section id="m-schedule" data-r>${head("04 — The 24-hour schedule", "24 hours.", "One continuous build.")}${schedule}<a class="m-more" href="/schedule">Full schedule →</a></section>

<section id="m-sponsors" class="m-flow" data-r>${sponsorsHtml(c)}</section>

<section id="m-gallery" data-r>${head("06 — The event archive", "The moments.", "The people. The build.")}${gallery}<a class="m-more" href="/gallery">View all gallery →</a></section>

<section id="m-faq" class="m-flow" data-r>${faqHtml(c, "m-faq-q")}</section>

<section class="m-cta" id="m-cta" data-r><p class="m-k">08 — Your next 24 hours start here</p>
<h2 class="m-h"><span><i>Stop waiting.</i></span><span><i>Start building.</i></span></h2>
<b class="m-24h" aria-hidden="true">24H</b>
<dl><div><dt>Date</dt><dd>${esc(v.dates)}</dd></div><div><dt>Team</dt><dd>${esc(v.team)} members</dd></div><div><dt>Fee</dt><dd>${esc(v.fee)} / person</dd></div></dl>
<a class="m-btn dark" href="/register">Register your team →</a><a class="m-more" href="/faq">Explore participant information →</a></section>
</main>

<footer>${footerHtml(s)}</footer>

<nav class="m-dock" aria-label="Quick navigation"><a href="#m-top" data-s="m-top">Home</a><a href="#m-schedule" data-s="m-schedule">Schedule</a><a class="m-go" href="/register">Register</a><a href="#m-prizes" data-s="m-prizes">Prizes</a><button type="button" class="m-open" aria-haspopup="dialog">Menu</button></nav>
</div>`;
}
