/** Phone layout of the homepage. Same backend content as desktop, its own structure. Hidden from 900px up. */
import { longDate, safeUrl, time } from "@data/constants/format";
import { beyondHtml, faqHtml, footerHtml, sponsorsHtml } from "@ui/components/blocks/html";
import type { SiteContent } from "@data/services/publicContent";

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

  const prizes = [["First prize", "Champion • top rank", v.p1], ["Second prize", "Runner-up • tier 02", v.p2], ["Third place", "Tier 03 • finalist", v.p3]];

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
<header class="m-top"><a href="#m-top" class="m-logo" aria-label="FORGE 2027"><svg viewBox="0 0 26 28" aria-hidden="true"><path d="M4 0H26L22 6H9L7 12H18L14 17H6L3 28H0Z"/></svg>FORGE 2027</a><span class="m-by">Powered by<img src="/site/assets/img/teklozy.png" alt="Teklozy" width="62"></span><a class="m-pill" href="/login">Login</a></header>

<dialog id="m-menu" aria-label="Menu"><div class="m-menuhead"><span class="m-logo">FORGE 2027</span><button type="button" class="m-close" aria-label="Close menu">✕</button></div>
<nav>${menu.map(([href, label], i) => `<a href="${href}" style="--i:${i}"><em>${no(i)}</em>${label}</a>`).join("")}</nav>
<div class="m-actions"><a class="m-btn" href="/register">Register now →</a><a class="m-btn ghost" href="/login">Participant login</a><a class="m-btn ghost" href="/admin/login">Admin login</a></div></dialog>

<main>
<section class="m-hero" id="m-top" data-r>
<p class="m-k">FORGE 2027 — National technology hackathon</p>
<span class="m-24" aria-hidden="true">24</span>
<h1><span><i>BUILD.</i></span><span><i>BREAK.</i></span><span><i class="o">INNOVATE.</i></span></h1>
<p class="m-tag">[ 24H non-stop ]</p>
<p class="m-lead">24 hours to turn ambitious ideas into real-world solutions.</p>
<div class="m-actions"><a class="m-btn" href="/register">Register your team →</a><a class="m-btn ghost" href="#m-experience">Explore the event</a></div>
<dl class="m-facts">
<div><dt>01 — Dates</dt><dd>${esc(v.dates)}</dd><dd class="s">${esc(v.venueLine)}</dd></div>
<div><dt>02 — Format</dt><dd>24 hours / offline</dd><dd class="s">Non-stop innovation</dd></div>
<div><dt>03 — Squad</dt><dd>Team size ${esc(v.team)}</dd><dd class="s">Collaborative build</dd></div>
<div class="hot"><dt>04 — Entry</dt><dd>${esc(v.fee)} / person</dd><dd class="s">Entry registration</dd></div>
</dl>
</section>
<div class="m-ticker" aria-hidden="true"><div>${"<span>Ideas into impact</span><span>24H live</span><span>Build. Break. Innovate.</span>".repeat(2)}</div></div>

<section id="m-experience" data-r>${head("01 — The FORGE experience", "Where ideas", "become real.")}
<p class="m-lead">An intense 24-hour journey from identifying a problem to building a solution and presenting what you've created.</p>
<ol class="m-stack">${phases.map(([name, text, tag], i) => `<li style="--i:${i}"><em aria-hidden="true">${no(i)}</em><h3>${name}</h3><p>${text}</p><small>Phase ${no(i)} • ${tag}</small></li>`).join("")}</ol></section>

<section id="m-prizes" data-r>${head("02 — The rewards", "Great ideas.", "Real rewards.")}
<p class="m-lead">Exceptional thinking deserves recognition. Bring your best, compete with the brightest and make your work count.</p>
<div class="m-pool"><p>Total prize pool</p><strong data-count="${esc(v.totalN)}">${esc(v.total)}</strong>
<div class="m-podium" role="tablist" aria-label="Prizes">${[1, 0, 2].map((i) => `<button role="tab" id="m-pz-${i}" aria-controls="m-prize" aria-selected="${i === 0}" data-name="${prizes[i]![0]}" data-note="${prizes[i]![1]}" data-amount="${esc(prizes[i]![2])}" style="--n:${i}"><b>${no(i)}</b><span>${esc(prizes[i]![2])}</span></button>`).join("")}</div>
<div id="m-prize" role="tabpanel" aria-live="polite"><b>${prizes[0]![0]}</b><span>${esc(prizes[0]![2])}</span><small>${prizes[0]![1]}</small></div></div>
${s.benefits ? `<p class="m-empty">${esc(s.benefits)}</p>` : ""}</section>

<section id="m-beyond" class="m-flow" data-r>${beyondHtml(c, "m-exp")}</section>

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
