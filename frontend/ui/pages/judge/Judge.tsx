"use client";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import Link from "next/link";
import { useParams } from "next/navigation";
import { useState } from "react";
import { get, send, useSignOut, type User } from "@data/services/session";
import { label, when, type Version } from "@data/services/workspace";
import { EmptyState, ErrorState, LoadingState } from "@ui/components/common/States";
import { fieldErrors, type Errors } from "@ui/components/forms/useSubmit";
import { RequireUser } from "@ui/layouts/RequireUser";
import { AiReport, Submission, type AiRow, type Criterion } from "./shared";

type Head = { project_id: string; team: string; team_code: string; title: string; round: string; status: string };
type Board = { assignments: (Head & { id: string; due_at: string | null; state: string })[]; completed: number; pending: number; announcements: { id: string; title: string; body: string }[] };
type Scores = Record<string, { score: number | string | null; comment?: string }>;
type Evaluation = { state: string; scores: Scores; strengths: string; weaknesses: string; missing_evidence: string; total: string | null; submitted_at: string | null };
type Review = Head & { due_at: string | null; rubric: Criterion[]; rubric_problem: string | null; submission: Version; feedback: string; ai: AiRow | null; evaluation: Evaluation | null;
  versions: { number: number; at: string; status: string }[] };

function Shell({ user, children }: { user: User; children: React.ReactNode }) {
  const signOut = useSignOut("/judge/login");
  return (
    <div className="fx-portal">
      <header><Link href="/judge" className="fx-logo">FORGE 2027 / Judging</Link><span className="fx-by">{user.full_name}</span><button className="fx-btn fx-end" onClick={() => signOut()}>Logout ↗</button></header>
      <main>{children}</main>
      <footer>• FORGE 2027 judge portal • Powered by Teklozy • Scores are confidential</footer>
    </div>
  );
}

function Dashboard() {
  const q = useQuery({ queryKey: ["judge"], queryFn: () => get<Board>("/judge/dashboard") });
  if (q.isError) return <div className="fx-pad"><ErrorState title="Could not load" message={q.error.message} /></div>;
  if (!q.data) return <div className="fx-pad"><LoadingState /></div>;
  const { assignments, completed, pending, announcements } = q.data;
  const next = assignments.filter((a) => a.due_at && a.state !== "submitted").map((a) => a.due_at!).sort()[0];
  return (
    <>
      <div className="fx-phead"><h1><span className="fx-mask"><span>Judge with evidence.</span></span></h1></div>
      <div className="fx-stats">
        <div><span>Assigned</span><b>{assignments.length}</b></div><div><span>Pending</span><b>{pending}</b></div><div><span>Completed</span><b>{completed}</b></div>
        <div><span>Progress</span><b>{assignments.length ? Math.round((completed / assignments.length) * 100) : 0}%</b></div>
        <div><span>Next deadline</span><em>{next ? when(next) : "None set"}</em></div>
      </div>
      <div className="fx-pad">
        {assignments.length === 0 ? <EmptyState title="No projects assigned yet" /> : (
          <ul className="fx-list">{assignments.map((a) => <li key={a.id}><Link className="fx-line fx-rowlink" href={`/judge/${a.id}`}><b>{a.team} #{a.team_code}</b><span>{a.title} • {a.round}{a.due_at ? ` • due ${when(a.due_at)}` : ""}</span><em data-on={a.state === "submitted" || undefined}>{label(a.state)}</em></Link></li>)}</ul>
        )}
        {announcements.length > 0 && <><p className="fx-mono fx-gap">Announcements</p><ul className="fx-list">{announcements.map((a) => <li key={a.id} className="fx-line"><b>{a.title}</b><span>{a.body}</span></li>)}</ul></>}
      </div>
    </>
  );
}

function Scoring({ id, data }: { id: string; data: Review }) {
  const client = useQueryClient();
  const saved = data.evaluation;
  const [scores, setScores] = useState<Scores>(saved?.scores ?? {});
  const [text, setText] = useState({ strengths: saved?.strengths ?? "", weaknesses: saved?.weaknesses ?? "", missing_evidence: saved?.missing_evidence ?? "" });
  const [errors, setErrors] = useState<Errors>({});
  const [note, setNote] = useState("");
  const done = saved?.state === "submitted";
  const save = async (submit: boolean) => {
    if (submit && !window.confirm("Submit final scores? You cannot edit them afterwards.")) return;
    setErrors({}); setNote("");
    try {
      await send(`/judge/assignments/${id}`, { scores, ...text, submit }, "PUT");
      setNote(submit ? "Evaluation submitted." : "Draft saved.");
      await client.invalidateQueries({ queryKey: ["judge"] });
    } catch (e) { setErrors(fieldErrors(e)); }
  };
  const set = (cid: string, patch: Partial<Scores[string]>) => setScores((s) => ({ ...s, [cid]: { score: null, ...s[cid], ...patch } }));
  const weighted = data.rubric.reduce((sum, c) => sum + (Number(scores[c.id]?.score) || 0) / c.max_score * Number(c.weight), 0);
  if (data.rubric_problem) return <p className="fx-callout">Scoring is not ready: {data.rubric_problem}</p>;
  return (
    <form onSubmit={(e) => e.preventDefault()}>
      <h2>Your scores</h2>
      {done && <p className="fx-callout">Submitted {when(saved.submitted_at)}. Total {saved.total} / 100.</p>}
      {data.rubric.map((c) => (
        <fieldset key={c.id} disabled={done} className="fx-score">
          <legend>{c.name} <span>{Number(c.weight)}% • out of {c.max_score}</span></legend>
          <p className="fx-muted">{c.description} {c.instructions}</p>
          <label>Score<input type="number" min={0} max={c.max_score} step="0.5" value={scores[c.id]?.score ?? ""} onChange={(e) => set(c.id, { score: e.target.value === "" ? null : Number(e.target.value) })} /></label>
          <label>Comment<textarea rows={2} value={scores[c.id]?.comment ?? ""} onChange={(e) => set(c.id, { comment: e.target.value })} /></label>
        </fieldset>
      ))}
      {(["strengths", "weaknesses", "missing_evidence"] as const).map((k) => <div key={k} className="fx-rule-field"><label htmlFor={k}>{label(k)}</label><textarea id={k} rows={3} disabled={done} value={text[k]} onChange={(e) => setText({ ...text, [k]: e.target.value })} /></div>)}
      <p className="fx-mono">Weighted total: <b>{weighted.toFixed(2)}</b> / 100</p>
      {Object.values(errors).map((m) => <p key={m} role="alert" className="fx-error">{m}</p>)}
      <p role="status">{note}</p>
      {!done && <div className="fx-actions fx-scorebar"><button type="button" className="fx-btn" onClick={() => save(false)}>Save draft</button><button type="button" className="fx-btn fx-solid" onClick={() => save(true)}>Submit evaluation →</button></div>}
    </form>
  );
}

function ReviewView({ id }: { id: string }) {
  const q = useQuery({ queryKey: ["judge", id], queryFn: () => get<Review>(`/judge/assignments/${id}`), refetchOnWindowFocus: false });
  if (q.isError) return <div className="fx-pad"><ErrorState title="Not available" message={q.error.message} /></div>;
  if (!q.data) return <div className="fx-pad"><LoadingState /></div>;
  const d = q.data;
  return (
    <>
      <div className="fx-phead"><p className="fx-mono"><Link href="/judge">← All assigned projects</Link></p><h1>{d.team} #{d.team_code}</h1><p>{d.title} • {d.round}{d.due_at ? ` • due ${when(d.due_at)}` : ""}</p></div>
      <div className="fx-split">
        <section><h2>Submission</h2><Submission version={d.submission} />
          <p className="fx-mono fx-gap">History: {d.versions.map((v) => `v${v.number} ${when(v.at)}`).join(" • ")}</p>
          <h2 className="fx-gap">AI evaluation report</h2>{d.ai ? <AiReport job={d.ai} /> : <p className="fx-muted">No AI report is available for this version.</p>}
        </section>
        <section><Scoring key={`${d.submission.number}-${d.evaluation?.state === "submitted"}`} id={id} data={d} /></section>
      </div>
    </>
  );
}

export function JudgeDashboard() {
  return <RequireUser staff judge>{(user) => <Shell user={user}><Dashboard /></Shell>}</RequireUser>;
}

export function JudgeReview() {
  const { id } = useParams<{ id: string }>();
  return <RequireUser staff judge>{(user) => <Shell user={user}><ReviewView id={id} /></Shell>}</RequireUser>;
}
