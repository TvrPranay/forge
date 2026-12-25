/** Phone layout of the homepage. Same backend content as desktop, its own structure. Hidden from 900px up. */
import { longDate, safeUrl, time } from "@data/constants/format";
import type { SiteContent } from "@data/services/publicContent";

type Values = Record<string, string>;
const esc = (v: unknown) => String(v ?? "").replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`);
const no = (i: number) => String(i + 1).padStart(2, "0");

const head = (kicker: string, a: string, b: string) =>
  `<p class="m-k">${kicker}</p><h2 class="m-h"><span><i>${a}</i></span><span><i class="o">${b}</i></span></h2>`;

const BEYOND = [
  ["MUSICAL NIGHT", "An evening of live music, entertainment and shared moments.", "Live performance • Evening session",
    `<g class="m-eq">${[18, 34, 56, 88, 120, 72, 44, 96, 64, 30, 52, 22].map((h, i) => `<path style="--i:${i}" d="M${24 + i * 23} ${70 - h / 2}v${h}"/>`).join("")}</g>`],
  ["CAMPFIRE", "Spend time with fellow participants, connect and create memories.", "Community • Outdoor experience",
    `<path class="m-flame" d="M150 16c34 30 46 52 36 74-6 16-20 24-36 24s-31-8-36-23c-7-22 6-34 15-46 2 13 8 20 15 23-4-20-4-34 6-52z"/><path d="M96 130l108-18M96 112l108 18"/>`],
  ["STARTUP CONNECT", "Meet startup teams, interact with founders and explore potential opportunities.", "Founders • Industry interaction",
    `<path d="M50 100L110 40L170 90L235 35M110 40L150 118L170 90L250 105"/>${[[50, 100], [110, 40], [170, 90], [235, 35], [150, 118], [250, 105]].map(([x, y]) => `<circle cx="${x}" cy="${y}" r="9"/>`).join("")}`],
  ["NETWORKING", "Connect with talented builders, industry professionals and innovators.", "Builder network • 24H community",
    `<g class="m-orbit"><circle cx="150" cy="70" r="56" fill="none"/><circle cx="206" cy="70" r="8"/><circle cx="94" cy="70" r="8"/><circle cx="150" cy="14" r="8"/></g><circle cx="150" cy="70" r="18"/>`],
] as const;

export function renderMobile(c: SiteContent, v: Values) {
  const s = c.settings;
  const links = [["whatsapp_url", "WhatsApp community"], ["instagram_url", "Instagram"], ["linkedin_url", "LinkedIn"]]
    .map(([key, label]) => [safeUrl(s[key!]), label!] as const).filter(([url]) => url);
  const community = links.map(([url, label]) => `<a class="m-row" href="${esc(url)}" target="_blank" rel="noopener noreferrer">${label}<b>↗</b></a>`).join("");

  const menu = [["#m-experience", "The experience"], ["#m-schedule", "Schedule"], ["#m-prizes", "Prizes"], ["#m-sponsors", "Sponsors"], ["#m-gallery", "Gallery"], ["#m-faq", "FAQ"], ["/about", "About"], ["/contact", "Contact"]];

  const phases = [["Discover", "Find the problem. Challenge assumptions. Define an idea.", "Exploration &amp; scoping // initial hours"],
    ["Build", "Collaborate, experiment, develop and test a solution.", "24-hour build // execution, code &amp; prototype"],
    ["Showcase", "Demonstrate the project, present the outcome and compete.", "Demo &amp; evaluation"]];

  const prizes = [["First prize", "Champion • top rank", v.p1], ["Second prize", "Runner-up • tier 02", v.p2], ["Third place", "Tier 03 • finalist", v.p3]];

  const beyond = BEYOND.map((b, i) => ({ b, i })).filter(({ b }) => c.experiences.some((e) => e.title.toUpperCase() === b[0]));

  const days = [...new Set(c.schedule.map((x) => x.day))];
  const schedule = days.length
    ? `<div class="m-seg" role="tablist">${days.map((d, i) => `<button role="tab" id="m-tab-${i}" aria-controls="m-day-${i}" aria-selected="${i === 0}">Day ${no(i)}<small>${esc(longDate(d))}</small></button>`).join("")}</div>${days.map((d, i) =>
        `<ol class="m-line" role="tabpanel" id="m-day-${i}" aria-labelledby="m-tab-${i}"${i ? " hidden" : ""}>${c.schedule.filter((x) => x.day === d).map((x) =>
          `<li><time>${esc(time(x.starts_at) || "TBA")}${x.ends_at ? ` – ${esc(time(x.ends_at))}` : ""}</time><b>${esc(x.title)}</b>${x.description ? `<p>${esc(x.description)}</p>` : ""}${x.location ? `<small>${esc(x.location)}</small>` : ""}</li>`).join("")}</ol>`).join("")}`
    : `<p class="m-empty">The detailed schedule will be published here once the organising team confirms it.</p>`;

  const title = c.sponsors.find((x) => x.tier === "title");
  const tiers = [["Co-powered sponsors", ["co_powered"]], ["Technology partners", ["technology"]], ["Associate partners", ["associate"]], ["Community &amp; media partners", ["community", "media"]]] as const;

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

  const faqs = c.faqs.length
    ? c.faqs.slice(0, 6).map((f, i) => `<details class="m-acc" name="m-faq"><summary><em>${no(i)}</em>${esc(f.question)}</summary><p>${esc(f.answer)}</p></details>`).join("")
    : `<p class="m-empty">Answers will be published soon.</p>`;

  const group = (name: string, list: (readonly [string, string])[]) => `<details class="m-acc" name="m-foot"><summary>${name}</summary>${list.map(([href, label]) =>
    `<a class="m-row" href="${esc(href)}"${href.startsWith("http") ? ' target="_blank" rel="noopener noreferrer"' : ""}>${label}<b>↗</b></a>`).join("")}</details>`;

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

<section id="m-experience" data-r>${head("01 / The FORGE experience", "Where ideas", "become real.")}
<p class="m-lead">An intense 24-hour journey from identifying a problem to building a solution and presenting what you've created.</p>
<ol class="m-stack">${phases.map(([name, text, tag], i) => `<li style="--i:${i}"><em aria-hidden="true">${no(i)}</em><h3>${name}</h3><p>${text}</p><small>Phase ${no(i)} // ${tag}</small></li>`).join("")}</ol></section>

<section id="m-prizes" data-r>${head("02 // The rewards", "Great ideas.", "Real rewards.")}
<p class="m-lead">Exceptional thinking deserves recognition. Bring your best, compete with the brightest and make your work count.</p>
<div class="m-pool"><p>Total prize pool</p><strong data-count="${esc(v.totalN)}">${esc(v.total)}</strong>
<div class="m-podium" role="tablist" aria-label="Prizes">${[1, 0, 2].map((i) => `<button role="tab" id="m-pz-${i}" aria-controls="m-prize" aria-selected="${i === 0}" data-name="${prizes[i]![0]}" data-note="${prizes[i]![1]}" data-amount="${esc(prizes[i]![2])}" style="--n:${i}"><b>${no(i)}</b><span>${esc(prizes[i]![2])}</span></button>`).join("")}</div>
<div id="m-prize" role="tabpanel" aria-live="polite"><b>${prizes[0]![0]}</b><span>${esc(prizes[0]![2])}</span><small>${prizes[0]![1]}</small></div></div>
${s.benefits ? `<p class="m-empty">${esc(s.benefits)}</p>` : ""}</section>

${beyond.length ? `<section id="m-beyond" data-r>${head("03 // Beyond the build", "Not everything", "happens on screen.")}
<p class="m-lead">Build connections, take a break, meet industry minds and experience the moments that make FORGE unforgettable.</p>
<div class="m-deck" tabindex="0" role="group" aria-label="Experiences, swipe sideways">${beyond.map(({ b, i }) => `<article><svg viewBox="0 0 300 140" aria-hidden="true">${b[3]}</svg><em>${no(i)}</em><h3>${b[0]}</h3><p>${b[1]}</p><small>${b[2]}</small></article>`).join("")}</div>
<div class="m-dots" aria-hidden="true">${beyond.map((_, i) => `<i${i ? "" : ' class="on"'}></i>`).join("")}</div>
<p class="m-note">Planned experiences — subject to confirmation</p></section>` : ""}

<section id="m-schedule" data-r>${head("04 // The 24-hour schedule", "24 hours.", "One continuous build.")}${schedule}<a class="m-more" href="/schedule">Full schedule →</a></section>

<section id="m-sponsors" data-r>${head("05 // The partnership arena", "Great partners.", "Greater possibilities.")}
<p class="m-lead">FORGE 2027 is made possible through organisations that believe in innovation, technology and the next generation of builders.</p>
<a class="m-title" href="/contact#sponsorship"><small>01 // ${title ? "Title sponsor" : "Title partner opportunity"}</small><b>${esc(title?.name ?? "Title sponsor")}</b><span>${title ? "At the forefront of national technology innovation." : "Lead partnership naming rights, opening keynote presence and developer community engagement."}</span><em>Explore title partnership ↗</em></a>
${tiers.map(([label, keys], i) => {
    const list = c.sponsors.filter((x) => (keys as readonly string[]).includes(x.tier));
    return `<details class="m-acc" name="m-tier"><summary><em>${no(i + 1)}</em>${label}</summary>${list.length
      ? list.map((x) => `<a class="m-row" href="/sponsors">${esc(x.name)}<b>↗</b></a>`).join("")
      : `<a class="m-row" href="/contact#sponsorship">To be announced — enquire<b>↗</b></a>`}</details>`;
  }).join("")}
<div class="m-actions"><a class="m-btn" href="/contact#sponsorship">Explore sponsorship →</a><a class="m-btn ghost" href="/contact#stall">Enquire about a stall</a></div></section>

<section id="m-gallery" data-r>${head("06 // The event archive", "The moments.", "The people. The build.")}${gallery}<a class="m-more" href="/gallery">View all gallery →</a></section>

<section id="m-faq" data-r>${head("07 // Participant information", "Everything you", "need to know.")}${faqs}
<div class="m-help"><b>Still have questions?</b>${s.contact_email ? `<a href="mailto:${esc(s.contact_email)}">${esc(s.contact_email)}</a>` : ""}<a href="/contact">Support desk →</a></div>
<a class="m-more" href="/faq">All information →</a></section>

<section class="m-cta" id="m-cta" data-r><p class="m-k">08 // Your next 24 hours start here</p>
<h2 class="m-h"><span><i>Stop waiting.</i></span><span><i>Start building.</i></span></h2>
<b class="m-24h" aria-hidden="true">24H</b>
<dl><div><dt>Date</dt><dd>${esc(v.dates)}</dd></div><div><dt>Team</dt><dd>${esc(v.team)} members</dd></div><div><dt>Fee</dt><dd>${esc(v.fee)} / person</dd></div></dl>
<a class="m-btn dark" href="/register">Register your team →</a><a class="m-more" href="/faq">Explore participant information →</a></section>
${community ? `<section class="m-community">${community}</section>` : ""}
</main>

<footer class="m-foot"><p class="m-word" aria-hidden="true">FORGE<span>01</span></p><p>2027 / Edition. The first edition of the FORGE series: one national build experience, powered by Teklozy.</p>
${group("Explore", [["#m-top", "Home"], ["/about", "About"], ["#m-schedule", "Schedule"], ["#m-prizes", "Prizes"], ["#m-sponsors", "Sponsors"], ["#m-gallery", "Gallery"]])}
${group("Participate", [["/register", "Register your team"], ["/login", "Participant login"], ["/admin/login", "Admin login"], ["/about", "Event information"], ["/faq", "FAQs"]])}
${links.length ? group("Connect", links.map(([url, label]) => [url, label] as const)) : ""}
${group("Contact", [...(s.contact_email ? [[`mailto:${s.contact_email}`, "Official email"] as const] : []), ["/contact", "Organiser contact"], ["/contact#sponsorship", "Sponsorship enquiries"], ["/contact#stall", "Stall enquiries"]])}
<nav class="m-legal"><a href="/legal/privacy">Privacy policy</a><a href="/legal/terms">Terms &amp; conditions</a><a href="/legal/refunds">Refunds &amp; cancellation</a></nav>
<p class="m-note">© 2027 FORGE. All rights reserved.</p></footer>

<nav class="m-dock" aria-label="Quick navigation"><a href="#m-top" data-s="m-top">Home</a><a href="#m-schedule" data-s="m-schedule">Schedule</a><a class="m-go" href="/register">Register</a><a href="#m-prizes" data-s="m-prizes">Prizes</a><button type="button" class="m-open" aria-haspopup="dialog">Menu</button></nav>
</div>`;
}
