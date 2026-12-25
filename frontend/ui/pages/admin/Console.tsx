"use client";
import Link from "next/link";
import { notFound, useParams, useRouter, useSearchParams } from "next/navigation";
import { Suspense, useState } from "react";
import { MobileDock, type DockItem } from "@ui/components/mobile/MobileDock";
import { useSignOut, type User } from "@data/services/session";
import { EmptyState } from "@ui/components/common/States";
import { RequireUser } from "@ui/layouts/RequireUser";
import { CheckinDesk } from "./Checkin";
import { Directory, type Config } from "./Directory";
import { ACTIVITY, EVALUATIONS, PARTICIPANTS, PAYMENTS, SUBMISSIONS, TEAMS } from "./directories";
import { EvaluationDetail } from "./Evaluation";
import { Overview } from "./Overview";
import { Record } from "./Records";
import { Resources } from "./Resources";
import { Staff } from "./Staff";

const SECTIONS: { slug: string; label: string; title: string; needs: string[] }[] = [
  { slug: "", label: "Overview", title: "The control room.", needs: ["dashboard.view"] },
  { slug: "teams", label: "Participants & Teams", title: "Participants & teams", needs: ["teams.view", "participants.view", "payments.view"] },
  { slug: "checkin", label: "Check-in", title: "Event check-in", needs: ["checkin.manage"] },
  { slug: "submissions", label: "Project & Submissions", title: "Projects & submissions", needs: ["submissions.view"] },
  { slug: "evaluation", label: "Evaluation & Judging", title: "Evaluation & judging", needs: ["evaluation.view"] },
  { slug: "event", label: "Event Management", title: "Event management", needs: ["settings.manage", "schedule.manage", "announcements.manage"] },
  { slug: "media", label: "Sponsors & Media", title: "Sponsors & media", needs: ["sponsors.manage", "gallery.manage"] },
  { slug: "content", label: "Website & Content", title: "Website & content", needs: ["content.manage", "enquiries.view", "support.manage"] },
  { slug: "administration", label: "Administration", title: "Administration", needs: ["staff.manage", "audit.view"] },
];

function Lists({ tabs, capabilities }: { tabs: Config[]; capabilities: string[] }) {
  const items = tabs.filter((t) => capabilities.includes(`${t.kind === "activity" ? "audit" : t.kind === "evaluations" ? "evaluation" : t.kind}.view`));
  const [active, setActive] = useState(items[0]?.kind);
  const [record, setRecord] = useState("");
  const q = useSearchParams().get("q") ?? "";
  const config = items.find((t) => t.kind === active);
  if (!config) return null;
  if (record) return <section className="fx-pad">{config.kind === "evaluations"
    ? <EvaluationDetail id={record} capabilities={capabilities} back={() => setRecord("")} />
    : <Record kind={config.kind} id={record} capabilities={capabilities} back={() => setRecord("")} />}</section>;
  return (
    <section className="fx-pad">
      {items.length > 1 && <div className="fx-tabs" role="tablist">{items.map((t) => <button key={t.kind} role="tab" aria-selected={t.kind === active} onClick={() => setActive(t.kind)}>{t.label}</button>)}</div>}
      <Directory key={config.kind + q} config={config} initial={q ? { q } : {}} canExport={capabilities.includes("exports.run")} open={config.kind === "activity" ? undefined : (row) => setRecord(row.id)} />
    </section>
  );
}

function Body({ slug, caps }: { slug: string; caps: string[] }) {
  switch (slug) {
    case "teams": return <Lists tabs={[TEAMS, PARTICIPANTS, PAYMENTS]} capabilities={caps} />;
    case "checkin": return <CheckinDesk />;
    case "submissions": return <><Lists tabs={[SUBMISSIONS]} capabilities={caps} /><Resources keys={["rounds"]} capabilities={caps} /></>;
    case "evaluation": return <><Lists tabs={[EVALUATIONS]} capabilities={caps} /><Resources keys={["criteria"]} capabilities={caps} /></>;
    case "event": return <Resources keys={["settings", "schedule", "announcements"]} capabilities={caps} />;
    case "media": return <Resources keys={["sponsors", "showcase", "albums", "media"]} capabilities={caps} />;
    case "content": return <Resources keys={["pages", "faqs", "experiences", "enquiries", "support"]} capabilities={caps} />;
    case "administration": return <>{caps.includes("staff.manage") && <Staff />}<Lists tabs={[ACTIVITY]} capabilities={caps} /></>;
    default: return <Overview />;
  }
}

const href = (slug: string) => (slug ? `/admin/${slug}` : "/admin");
const SHORTCUTS: Record<string, Omit<DockItem, "href">> = { "": { label: "Overview", icon: "grid" }, teams: { label: "Teams", icon: "team" }, checkin: { label: "Check-in", icon: "scan", main: true },
  submissions: { label: "Projects", icon: "send" }, evaluation: { label: "Scores", icon: "star" }, event: { label: "Event", icon: "calendar" } };

function Console({ user }: { user: User }) {
  const slug = (useParams<{ section?: string[] }>().section ?? []).join("/");
  const section = SECTIONS.find((s) => s.slug === slug);
  const signOut = useSignOut("/admin/login");
  const router = useRouter();
  const [q, setQ] = useState("");
  if (!section) notFound();
  const caps = user.capabilities;
  const visible = SECTIONS.filter((s) => s.needs.some((n) => caps.includes(n)));
  const allowed = visible.includes(section);
  return (
    <div className="fx-admin">
      <aside>
        <Link href="/" className="fx-logo">FORGE 2027<br />{"//"} Edition 01</Link><p className="fx-mono">Powered by Teklozy</p>
        <nav aria-label="Administration">{visible.map((s) => <Link key={s.label} href={s.slug ? `/admin/${s.slug}` : "/admin"} aria-current={s.slug === slug ? "page" : undefined}>{s.label}</Link>)}</nav>
        <p className="fx-mono">{user.full_name || user.email}<br />{user.role.replace(/_/g, " ")}</p>
        <button className="fx-btn" onClick={() => signOut()}>Logout ↗</button>
      </aside>
      <main>
        <div className="fx-phead"><p className="fx-mono">Administration module {"//"} {section.label}</p><h1><span className="fx-mask" key={slug}><span>{section.title}</span></span></h1>
          {caps.includes("teams.view") && slug === "" && <form role="search" className="fx-filters-row" onSubmit={(e) => { e.preventDefault(); router.push(`/admin/teams?q=${encodeURIComponent(q)}`); }}><input type="search" aria-label="Find a team" placeholder="Find a team…" value={q} onChange={(e) => setQ(e.target.value)} /><button className="fx-btn">Search</button></form>}</div>
        {allowed ? <Body key={slug} slug={slug} caps={caps} /> : <div className="fx-pad"><EmptyState title="Your role has no access to this area" /></div>}
      </main>
      <MobileDock label="Administration shortcuts" note={`${user.full_name || user.email} • ${user.role.replace(/_/g, " ")}`} onSignOut={signOut}
        items={visible.filter((s) => SHORTCUTS[s.slug]).slice(0, 4).map((s) => ({ href: href(s.slug), ...SHORTCUTS[s.slug]! }))}
        more={visible.map((s) => [href(s.slug), s.label] as const)} />
    </div>
  );
}

export function AdminConsole() {
  return <Suspense><RequireUser staff>{(user) => <Console user={user} />}</RequireUser></Suspense>;
}
