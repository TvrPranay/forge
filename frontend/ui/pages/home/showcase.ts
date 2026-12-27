import { eventDates, inr } from "@data/constants/format";
import type { SiteContent } from "@data/services/publicContent";
import { esc } from "@ui/components/blocks/html";

const rankNames = ["1st", "2nd", "3rd"] as const;
const shares = new Intl.NumberFormat("en-IN", { style: "percent", maximumFractionDigits: 1 });

export function prizeAmounts(settings: SiteContent["settings"]) {
  return ["prize_first_inr", "prize_second_inr", "prize_third_inr"].map((key) => {
    const amount = Number(settings[key]);
    return Number.isFinite(amount) && amount > 0 ? amount : 0;
  });
}

export function renderPrizes(settings: SiteContent["settings"], mobile = false) {
  const id = mobile ? "m-prizes" : "prizes";
  const amounts = prizeAmounts(settings);
  const total = amounts.reduce((sum, amount) => sum + amount, 0);
  const meter = total
    ? `<div class="hp-split" aria-hidden="true">${amounts.map((amount, i) =>
        `<span class="hp-rank-${i + 1}" style="--share:${amount / total}"></span>`).join("")}</div>`
    : "";

  return `<section id="${id}" class="home-showcase hp${mobile ? "" : " sc flow"}" aria-labelledby="${id}-title">
  <div class="home-showcase-inner">
    <div class="hp-intro">
      <div data-home-reveal>
        <h2 id="${id}-title">Great ideas.<br>Real rewards.</h2>
        <p>Build a working product in 24 hours. The top three teams share the cash prize pool.</p>
      </div>
      <div class="hp-total" data-home-reveal>
        <strong data-count="${total}">${inr(total)}</strong>
        <p>Total prize pool across the top three teams</p>
        ${meter}
      </div>
    </div>
    <ol class="hp-podium" aria-label="Prize breakdown">
      ${amounts.map((amount, i) => `<li class="hp-place hp-rank-${i + 1}" data-home-reveal>
        <h3>${rankNames[i]}</h3>
        <div class="hp-payout">
          <strong data-count="${amount}">${inr(amount)}</strong>
          ${total ? `<span>${shares.format(amount / total)} of pool</span>` : ""}
        </div>
      </li>`).join("")}
    </ol>
    ${settings.benefits ? `<p class="hp-benefits" data-home-reveal>${esc(settings.benefits)}</p>` : ""}
  </div>
</section>`;
}

const experiences = [
  { title: "Musical night", kind: "music", tag: "Live performance", photo: "band", second: "audience" },
  { title: "Campfire", kind: "fire", tag: "Outdoor gathering", photo: "campfire" },
  { title: "Startup connect", kind: "startup", tag: "Meet founders", photo: "founders" },
  { title: "Networking", kind: "network", tag: "Connect with peers", photo: "networking" },
] as const;

function experiencePhoto(name: string) {
  return `<img src="/site/assets/img/forge-bento-${name}.webp" width="496" height="496" alt="" loading="lazy" decoding="async">`;
}

export function renderBeyond(content: SiteContent, mobile = false) {
  const id = mobile ? "m-beyond" : "beyond";
  const list = experiences.flatMap((design) => {
    const event = content.experiences.find((item) => item.title.trim().toLowerCase() === design.title.toLowerCase());
    return event ? [{ design, event }] : [];
  });
  if (!list.length) return "";
  const { start_date, end_date, city } = content.settings;
  const date = start_date && end_date ? eventDates(String(start_date), String(end_date)) : "";
  const context = [date, city].filter(Boolean).map(esc).join(" · ");

  return `<section id="${id}" class="home-showcase hb${mobile ? "" : " sc flow"}" aria-labelledby="${id}-title">
  <div class="home-showcase-inner">
    <header class="hb-intro" data-home-reveal>
      <p class="hb-meta"><span>Beyond the build</span>${context ? `<span>${context}</span>` : ""}</p>
      <h2 id="${id}-title"><span>Not everything</span> <span>happens on <em>screen.</em></span></h2>
      ${list.some(({ event }) => !event.is_guaranteed) ? "<p>Planned experiences are subject to confirmation.</p>" : ""}
    </header>
    <div class="hb-grid${list.length === experiences.length ? " hb-grid--full" : ""}">
      ${list.map(({ design, event }, i) => `<article class="hb-tile hb-tile--${design.kind}" data-home-reveal>
        <div class="hb-copy">
          <span class="hb-number" aria-hidden="true">${String(i + 1).padStart(2, "0")}</span>
          <h3>${design.title}</h3>
          ${event.summary ? `<p>${esc(event.summary)}</p>` : ""}
        </div>
        <div class="hb-media">
          ${"second" in design ? `<canvas data-art="music" aria-hidden="true"></canvas>` : ""}
          ${experiencePhoto(design.photo)}
          ${"second" in design ? experiencePhoto(design.second) : ""}
          <span class="hb-tag">${design.tag}</span>
        </div>
      </article>`).join("")}
    </div>
    <p class="hb-credit">Illustrative imagery</p>
  </div>
</section>`;
}
