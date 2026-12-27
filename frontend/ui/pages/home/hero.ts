import type { SiteContent } from "@data/services/publicContent";
import { esc } from "@ui/components/blocks/html";

const art = "/site/assets/img/forge-hero-";

const icons = {
  prize: '<path d="M8 4h8v6a4 4 0 0 1-8 0V4Zm4 10v6m-4 0h8M8 6H4v2a4 4 0 0 0 4 4m8-6h4v2a4 4 0 0 1-4 4"/>',
  perks: '<path d="M4 10h16v3H4zM6 13v7h12v-7m-6-3v10m0-10c-3 0-6-1-6-3a2 2 0 0 1 4-1l2 4Zm0 0c3 0 6-1 6-3a2 2 0 0 0-4-1l-2 4Z"/>',
  events: '<path d="M3 11v2m4-6v10m5-13v16m5-13v10m4-6v2"/>',
} as const;

function highlight(kind: keyof typeof icons, href: string, label: string, title: string | undefined) {
  return `<a class="fh-card fh-card--${kind}" href="${href}">
    <span class="fh-icon"><svg viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.55" stroke-linecap="round" stroke-linejoin="round">${icons[kind]}</svg></span>
    <span class="fh-card-text"><span>${esc(label)}</span><strong>${esc(title)}</strong></span>
    <span class="fh-arrow" aria-hidden="true">↗</span>
  </a>`;
}

export function renderHero(content: SiteContent, values: Record<string, string>, mobile = false) {
  const id = mobile ? "m-top" : "hero";
  const anchor = mobile ? "#m-" : "#";
  const feature = content.experiences.find((event) => event.title.toLowerCase() === "musical night") ?? content.experiences[0];
  const perksPublished = Boolean(content.settings.benefits || content.settings.meals);
  const perksHref = content.settings.meals && !content.settings.benefits ? "/experience" : "/prizes";

  return `<section id="${id}" class="fh${mobile ? "" : " sc"}" aria-labelledby="${id}-title">
  <div class="fh-panel">
    <div class="fh-copy">
      <p class="fh-kicker">${esc(content.settings.event_name || "FORGE 2027")} <span aria-hidden="true">/</span> National hackathon</p>
      <h1 id="${id}-title"><span>Build.</span> <span>Break.</span> <span>Innovate.</span></h1>
      <p class="fh-lead">24 hours offline to turn ambitious ideas into working products.</p>
      <div class="fh-when"><strong>${esc(values.dates)}</strong><span>${esc(values.venueLine)}</span></div>
      <div class="fh-actions">
        <a class="fh-primary" href="/register">Register your team <span aria-hidden="true">↗</span></a>
        <a class="fh-secondary" href="${anchor}experience">Explore the event <span aria-hidden="true">↓</span></a>
      </div>
      <p class="fh-entry">Teams of ${esc(values.team)} <span aria-hidden="true">·</span> ${esc(values.fee)} per person</p>
    </div>
    <div class="fh-stage">
      <div class="fh-art" aria-hidden="true">
        <img class="fh-ribbons" src="${art}ribbons.webp" width="670" height="524" alt="">
        <img src="${art}character.webp" width="670" height="524" fetchpriority="high" alt="">
      </div>
      <div class="fh-cards" role="group" aria-label="Event highlights">
        ${highlight("prize", `${anchor}prizes`, "Total prize pool", values.total)}
        ${highlight("perks", perksHref, perksPublished ? "Participant perks" : "Perks preview", "Goodies & meals")}
        ${highlight("events", feature ? "/experience" : `${anchor}schedule`, feature && !feature.is_guaranteed ? "Planned event" : "Event highlight", feature?.title ?? "24-hour build")}
      </div>
    </div>
  </div>
</section>`;
}
