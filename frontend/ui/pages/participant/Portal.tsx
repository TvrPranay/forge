"use client";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import Link from "next/link";
import { notFound, useParams } from "next/navigation";
import { useEffect, useState } from "react";
import { inr, longDate, time } from "@data/constants/format";
import type { Dashboard, Receipt } from "@data/services/registration";
import { get, send, useSignOut, type User } from "@data/services/session";
import { EmptyState, ErrorState, LoadingState } from "@ui/components/common/States";
import { LineField } from "@ui/components/forms/LineField";
import { useSubmit } from "@ui/components/forms/useSubmit";
import { PORTAL, PortalShell } from "@ui/layouts/PortalShell";
import { RequireUser } from "@ui/layouts/RequireUser";
import { ParticipantPass } from "./Pass";
import { Workspace } from "./Workspace";

const Go = ({ to, children }: { to: string; children: string }) => <Link className="fx-go" href={to}>{children} →</Link>;
const Head = ({ title, sub }: { title: string; sub?: string }) => (
  <div className="fx-phead"><h1><span className="fx-mask"><span>{title}</span></span></h1>{sub && <p>{sub}</p>}</div>
);

function Countdown({ date }: { date: string }) {
  const [now, setNow] = useState(() => Date.now());
  useEffect(() => { const t = setInterval(() => setNow(Date.now()), 1000); return () => clearInterval(t); }, []);
  const left = Math.max(0, new Date(`${date}T00:00:00+05:30`).getTime() - now) / 1000;
  return <p className="fx-count">{left ? `Countdown: ${Math.floor(left / 86400)}D : ${Math.floor(left / 3600) % 24}H : ${Math.floor(left / 60) % 60}M` : "FORGE 2027 is on"}</p>;
}

const STATUS: Record<string, string> = { draft: "Not submitted", payment_pending: "Payment pending", confirmed: "Confirmed", cancelled: "Cancelled" };
const Events = ({ data }: { data: Dashboard }) => data.schedule.length
  ? <ul className="fx-list">{data.schedule.map((s) => <li key={s.id} className="fx-line"><b>{s.title}</b><span>{longDate(s.day)} {time(s.starts_at)} {s.location}</span></li>)}</ul>
  : <p className="fx-muted">The schedule has not been published yet.</p>;
const News = ({ data, limit }: { data: Dashboard; limit?: number }) => data.announcements.length
  ? <ul className="fx-list">{data.announcements.slice(0, limit).map((a) => <li key={a.id} className="fx-line"><b>{a.title}</b><span>{a.body}</span></li>)}</ul>
  : <p className="fx-muted">No announcements yet.</p>;

function Home({ data }: { data: Dashboard }) {
  const team = data.team;
  return (
    <>
      <div className="fx-welcome">
        <Head title="Welcome to your build space." sub={[data.name, team && `Team: ${team.name}`, team?.code && `Team ID: #${team.code}`].filter(Boolean).join("  •  ")} />
        <div className="fx-box"><p>Registration: <b data-ok={data.registration === "confirmed" || undefined}>{data.registration ? STATUS[data.registration] : "Not started"}</b>{data.pass_issued && <b className="fx-orange"> • Pass issued</b>}</p>{data.event_start && <Countdown date={data.event_start} />}</div>
      </div>
      <p className="fx-mono fx-label">Project workspace</p>
      <div className="fx-box fx-work">
        {data.registration === "confirmed" ? <><div><h2>Build your <span className="fx-orange">submission</span></h2><p>Save drafts, upload files and submit before the round closes.</p></div><Link className="fx-cta fx-auto" href="/participant/workspace">Open project workspace <i>→</i></Link></>
          : <><div><h2>Finish your <span className="fx-orange">registration</span></h2><p>Your workspace opens once payment is verified.</p></div><Link className="fx-cta fx-auto" href="/register">{data.registration ? "Continue registration" : "Register your team"} <i>→</i></Link></>}
      </div>
      <div className="fx-three">
        <section><p className="fx-mono">My team</p><h3>{team?.name ?? "No team yet"}</h3>{team && <p>{team.members.length} members<br />Leader: {team.members.find((m) => m.is_leader)?.full_name}</p>}<Go to="/participant/team">View team</Go></section>
        <section><p className="fx-mono">Announcements</p><News data={data} limit={2} /><Go to="/participant/announcements">View all</Go></section>
        <section><p className="fx-mono">Upcoming event</p>{data.schedule[0] ? <><h3>{data.schedule[0].title}</h3><p>{longDate(data.schedule[0].day)} {time(data.schedule[0].starts_at)}</p></> : <p className="fx-muted">Timings to be announced.</p>}<Go to="/participant/schedule">View full schedule</Go></section>
      </div>
      {data.notifications.length > 0 && <section className="fx-pad"><p className="fx-mono">Latest notification</p><b>{data.notifications[0]!.title}</b><p>{data.notifications[0]!.body}</p><Go to="/participant/notifications">All notifications</Go></section>}
    </>
  );
}

function Team({ data }: { data: Dashboard }) {
  const client = useQueryClient();
  const [editing, setEditing] = useState("");
  const form = useSubmit(async (d) => {
    await send(`/participant/members/${editing}`, d, "PATCH");
    setEditing("");
    await client.invalidateQueries({ queryKey: ["dashboard"] });
  });
  const receipt = useQuery({ queryKey: ["receipt"], queryFn: () => get<{ receipt: Receipt | null }>("/payments/receipt") }).data?.receipt;
  if (!data.team) return <><Head title="Built as a team." /><div className="fx-pad"><EmptyState title="No team yet"><Link className="fx-link" href="/register">Register your team</Link></EmptyState></div></>;
  return (
    <>
      <Head title="Built as a team." sub={`${data.team.name}${data.team.code ? ` • #${data.team.code}` : ""} • ${data.team.members.length} members`} />
      <div className="fx-roster">
        {data.team.members.map((m, i) => (
          <article key={m.id}>
            <span className="fx-bignum">0{i + 1}</span><h3>{m.full_name}</h3>{m.is_leader && <p className="fx-chip">Team leader</p>}
            <p>{m.college}<br />{m.course} • {m.year}<br />{m.email}{m.public_id && <><br />#{m.public_id}</>}</p>
            {data.is_leader && (editing === m.id ? (
              <form onSubmit={form.onSubmit}>
                <LineField label="College" name="college" defaultValue={m.college} error={form.errors.college} /><LineField label="Course" name="course" defaultValue={m.course} error={form.errors.course} /><LineField label="Year" name="year" defaultValue={m.year} error={form.errors.year} />
                <button className="fx-btn fx-solid" disabled={form.busy}>Save</button>
              </form>
            ) : <button className="fx-btn" onClick={() => setEditing(m.id)}>Update details</button>)}
          </article>
        ))}
      </div>
      {receipt && <section className="fx-pad fx-box fx-receipt"><h2>Payment receipt {receipt.number}</h2>
        <p>{receipt.team} (#{receipt.team_code}) • Registration {receipt.reference}<br />{receipt.participants} × {inr(receipt.fee_paise / 100)} = <b>{inr(receipt.amount_paise / 100)}</b> • {receipt.status}<br />Transaction {receipt.transaction} • {new Date(receipt.paid_at).toLocaleString("en-IN")}</p>
        <button className="fx-btn" onClick={() => window.print()}>Print receipt</button></section>}
    </>
  );
}

function Support() {
  const client = useQueryClient();
  const { data = [] } = useQuery({ queryKey: ["tickets"], queryFn: () => get<{ id: string; subject: string; status: string; reply: string }[]>("/participant/tickets") });
  const form = useSubmit(async (d) => { await send("/participant/tickets", d); await client.invalidateQueries({ queryKey: ["tickets"] }); });
  return (
    <><Head title="Help and support." /><div className="fx-pad fx-narrow">
      <form onSubmit={form.onSubmit}>
        <LineField label="Subject" name="subject" error={form.errors.subject} />
        <div className="fx-field"><label htmlFor="msg">How can we help?</label><span className="fx-input"><textarea id="msg" name="message" rows={4} /></span>{form.errors.message && <p className="fx-error">{form.errors.message}</p>}</div>
        {form.errors.form && <p role="alert" className="fx-error">{form.errors.form}</p>}
        <button className="fx-cta fx-auto" disabled={form.busy}>Send request <i>→</i></button>
      </form>
      <ul className="fx-list">{data.map((t) => <li key={t.id} className="fx-line"><b>{t.subject}</b><span>{t.reply}</span><em>{t.status}</em></li>)}</ul>
    </div></>
  );
}

function Settings({ user }: { user: User }) {
  const client = useQueryClient();
  const signOut = useSignOut("/login");
  const [note, setNote] = useState("");
  const profile = useSubmit(async (d) => { await send("/auth/me", d, "PATCH"); await client.invalidateQueries({ queryKey: ["me"] }); setNote("Profile saved."); });
  const password = useSubmit(async (d) => { setNote((await send("/auth/password/change", d)).message ?? ""); });
  const leave = useSubmit(async (d) => { await send("/auth/deactivate", d); window.location.assign("/"); });
  return (
    <><Head title="Account settings." sub={user.email} /><div className="fx-pad fx-narrow">
      {note && <p role="status" className="fx-pending">{note}</p>}
      <form onSubmit={profile.onSubmit}><h2>Profile</h2><LineField label="Full name" name="full_name" defaultValue={user.full_name} error={profile.errors.full_name} /><LineField label="Mobile number" name="phone" defaultValue={user.phone} error={profile.errors.phone} /><button className="fx-btn fx-solid">Save profile</button></form>
      <form onSubmit={password.onSubmit}><h2>Password</h2><LineField label="Current password" name="current_password" type="password" autoComplete="current-password" error={password.errors.current_password} /><LineField label="New password" name="password" type="password" autoComplete="new-password" error={password.errors.password} /><button className="fx-btn fx-solid">Change password</button></form>
      <div><h2>Sessions</h2><button className="fx-btn" onClick={() => signOut(true)}>Sign out on all devices</button></div>
      <details><summary>Deactivate account</summary><form onSubmit={leave.onSubmit}><LineField label="Confirm with your password" name="password" type="password" error={leave.errors.password} /><button className="fx-btn">Deactivate my account</button></form></details>
    </div></>
  );
}

function View({ slug, user }: { slug: string; user: User }) {
  const client = useQueryClient();
  const query = useQuery({ queryKey: ["dashboard"], queryFn: () => get<Dashboard>("/participant/dashboard") });
  const unread = query.data?.notifications.some((n) => !n.read_at);
  useEffect(() => {
    if (slug === "notifications" && unread) send("/participant/notifications/read").then(() => client.invalidateQueries({ queryKey: ["dashboard"] }));
  }, [slug, unread, client]);
  if (query.isError) return <ErrorState title="Could not load your dashboard" message={query.error.message} />;
  if (!query.data) return <div className="fx-pad"><LoadingState /></div>;
  const data = query.data;
  switch (slug) {
    case "team": return <Team data={data} />;
    case "workspace": return <Workspace />;
    case "history": return <Workspace history />;
    case "schedule": return <><Head title="Event schedule." /><div className="fx-pad"><Events data={data} /></div></>;
    case "announcements": return <><Head title="Announcements." /><div className="fx-pad"><News data={data} /></div></>;
    case "notifications": return <><Head title="Notifications." /><div className="fx-pad">{data.notifications.length ? <ul className="fx-list">{data.notifications.map((n) => <li key={n.id} className="fx-line"><b>{n.title}</b><span>{n.body}</span><em>{new Date(n.created_at).toLocaleString("en-IN")}</em></li>)}</ul> : <p>No notifications yet.</p>}</div></>;
    case "pass": return <ParticipantPass />;
    case "support": return <Support />;
    case "settings": return <Settings user={user} />;
    default: return <Home data={data} />;
  }
}

export function Portal() {
  const slug = (useParams<{ section?: string[] }>().section ?? []).join("/");
  if (!PORTAL.some(([s]) => s === slug)) notFound();
  return <RequireUser>{(user) => <PortalShell user={user}><View slug={slug} user={user} /></PortalShell>}</RequireUser>;
}
