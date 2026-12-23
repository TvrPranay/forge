"use client";
import { useQuery } from "@tanstack/react-query";
import Link from "next/link";
import { get } from "@data/services/session";
import { label, when } from "@data/services/workspace";
import { ErrorState, LoadingState } from "@ui/components/common/States";

type Board = { stats: Record<string, number>; deadlines: { label: string; at: string }[]; activity: { id: number; at: string; action: string; user: string }[]; announcements: { title: string; audience: string }[]; active_announcements: number };

const CARDS: [string, string, string][] = [
  ["registrations", "Total registrations", "teams"], ["participants", "Registered participants", "teams"], ["teams", "Total teams", "teams"], ["checked_in", "Checked in", "checkin"],
  ["amount_inr", "Amount received", "teams"], ["payments_successful", "Successful payments", "teams"], ["payments_pending", "Pending payments", "teams"], ["payments_failed", "Failed payments", "teams"],
  ["submitted_projects", "Submitted projects", "submissions"], ["pending_reviews", "Pending reviews", "submissions"],
];
const ATTENTION: [string, string, string][] = [
  ["pending_evaluations", "Projects awaiting an approved score", "evaluation"], ["pending_reviews", "Submissions awaiting review", "submissions"],
  ["open_tickets", "Help requests awaiting a response", "content"], ["payments_pending", "Payments awaiting verification", "teams"],
];

export function Overview() {
  const q = useQuery({ queryKey: ["admin-dashboard"], queryFn: () => get<Board>("/manage/dashboard") });
  if (q.isError) return <div className="fx-pad"><ErrorState title="Could not load" message={q.error.message} /></div>;
  if (!q.data) return <div className="fx-pad"><LoadingState /></div>;
  const { stats, deadlines, activity, announcements, active_announcements } = q.data;
  return (
    <>
      <div className="fx-stats">{CARDS.filter(([k]) => k in stats).map(([k, text, to]) => <Link key={k} href={`/admin/${to}`}><span>{text}</span><b>{k === "amount_inr" ? `₹${stats[k]!.toLocaleString("en-IN")}` : stats[k]}</b></Link>)}
        <div><span>Active announcements</span><b>{active_announcements}</b></div></div>
      <section className="fx-pad">
        <h2>01 {"//"} What needs your attention</h2>
        <ul className="fx-list">{ATTENTION.filter(([k]) => k in stats).map(([k, text, to]) => <li key={k}><Link className="fx-line fx-rowlink" href={`/admin/${to}`}><b className="fx-attention">{String(stats[k]).padStart(2, "0")}</b><span>{text}</span><em data-on={!stats[k] || undefined}>{stats[k] ? "Review →" : "Clear"}</em></Link></li>)}</ul>
      </section>
      <div className="fx-three">
        <section><h3>Recent activity</h3>{activity.length ? activity.map((a) => <p key={a.id}><span className="fx-mono">{when(a.at)}</span><br />{label(a.action.replace(".", ": "))} {a.user}</p>) : <p className="fx-muted">Visible to roles with audit access.</p>}</section>
        <section><h3>Upcoming deadlines</h3>{deadlines.length ? deadlines.map((d) => <p key={d.label}><b>{d.label}</b><br />{when(d.at)}</p>) : <p className="fx-muted">No published submission rounds.</p>}</section>
        <section><h3>Announcements</h3>{announcements.length ? announcements.map((a) => <p key={a.title}><b>{a.title}</b><br />{label(a.audience)}</p>) : <p className="fx-muted">None active.</p>}</section>
      </div>
    </>
  );
}
