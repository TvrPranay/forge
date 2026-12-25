"use client";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { get, send } from "@data/services/session";
import { label, when, type Version } from "@data/services/workspace";
import { ErrorState, LoadingState } from "@ui/components/common/States";
import { fieldErrors, type Errors } from "@ui/components/forms/useSubmit";
import { AiReport, Submission, type AiRow, type Criterion } from "@ui/pages/judge/shared";

type Judged = { state: string; scores: Record<string, { score: number | null; comment: string }>; total: string | null; strengths: string; weaknesses: string; missing_evidence: string };
type Detail = {
  team: string; team_code: string; title: string; round: string; rubric: Criterion[]; rubric_problem: string | null; submission: Version | null;
  assignments: { id: string; judge: string; due_at: string | null; evaluation: Judged | null }[]; spread: number | null; ai: AiRow[];
  result: null | { score: string | null; ai_score: string | null; human_score: string | null; adjusted: boolean; approved_at: string | null };
  history: { at: string; by: string | null; event: string; detail: Record<string, unknown> }[]; judges: { id: string; name: string }[];
};

export function EvaluationDetail({ id, capabilities, back }: { id: string; capabilities: string[]; back: () => void }) {
  const client = useQueryClient();
  const q = useQuery({ queryKey: ["evaluation", id], queryFn: () => get<Detail>(`/manage/evaluation/${id}`), refetchInterval: (s) => (s.state.data?.ai.some((j) => j.status === "queued" || j.status === "processing") ? 4000 : false) });
  const [errors, setErrors] = useState<Errors>({});
  const [judge, setJudge] = useState("");
  const [due, setDue] = useState("");
  if (q.isError) return <ErrorState title="Could not load" message={q.error.message} />;
  if (!q.data) return <LoadingState />;
  const d = q.data;
  const manage = capabilities.includes("evaluation.manage");
  const approve = capabilities.includes("evaluation.approve");
  const run = async (action: string, body: Record<string, unknown> = {}) => {
    setErrors({});
    try { await send(`/manage/evaluation/${id}/${action}`, body); } catch (e) { setErrors(fieldErrors(e)); }
    await client.invalidateQueries({ queryKey: ["evaluation", id] });
    await client.invalidateQueries({ queryKey: ["directory"] });
  };
  const ask = (action: string, body: Record<string, unknown> = {}, question = "Reason (recorded in the audit log):") => {
    const reason = window.prompt(question);
    if (reason) run(action, { ...body, reason });
  };
  const adjust = () => {
    const score = window.prompt("New official score out of 100:");
    if (score) ask("adjust", { score });
  };
  const latest = d.ai[0];
  const n = (v: string | number | null | undefined) => (v === null || v === undefined ? "—" : Number(v).toFixed(2));
  return (
    <div className="fx-record">
      <button className="fx-text" onClick={back}>← Back to list</button>
      <h2>Team #{d.team_code}: {d.team}</h2>
      <p>{d.title} • {d.round} • Judges {d.assignments.filter((a) => a.evaluation?.state === "submitted").length}/{d.assignments.length} • AI {latest ? label(latest.status) : "not requested"}{d.spread !== null && ` • Judge spread ${d.spread}`}</p>
      {d.rubric_problem && <p className="fx-error">{d.rubric_problem}</p>}
      <div className="fx-stats"><div><span>AI (20%)</span><b>{n(d.result?.ai_score ?? latest?.score)}</b></div><div><span>Human (80%)</span><b>{n(d.result?.human_score)}</b></div><div><span>Official score</span><b>{n(d.result?.score)}</b></div>
        <div><span>Approval</span><em>{d.result?.approved_at ? `Approved ${when(d.result.approved_at)}` : d.result?.adjusted ? "Adjusted, awaiting approval" : "Pending"}</em></div></div>
      <div className="fx-actions">
        {manage && <><button className="fx-btn" onClick={() => run("ai")}>{latest ? "Retry / refresh AI" : "Run AI evaluation"}</button>
          {latest?.status === "requires_review" && !latest.accepted && latest.score && <button className="fx-btn" onClick={() => ask("accept-ai")}>Accept incomplete AI score</button>}
          <button className="fx-btn" onClick={() => ask("flag")}>Flag incomplete</button>
          <button className="fx-btn" onClick={() => run("calculate")}>Calculate score</button></>}
        {approve && <><button className="fx-btn" onClick={adjust}>Manual adjustment</button>
          <button className="fx-btn fx-solid" disabled={!d.result?.score || !!d.result.approved_at} onClick={() => window.confirm("Approve this as the final official score?") && run("approve")}>Approve final score</button></>}
      </div>
      {Object.values(errors).map((m) => <p key={m} role="alert" className="fx-error">{m}</p>)}

      <div className="fx-table"><table>
        <thead><tr><th scope="col">Criterion</th><th scope="col">Weight</th><th scope="col">Max</th><th scope="col">AI (suggested)</th>{d.assignments.map((a) => <th key={a.id} scope="col">{a.judge}</th>)}</tr></thead>
        <tbody>{d.rubric.map((c) => <tr key={c.id}><td><b>{c.name}</b><br /><span className="fx-muted">{c.description}</span></td><td data-label="Weight">{Number(c.weight)}%</td><td data-label="Max">{c.max_score}</td>
          <td data-label="AI (suggested)" className="fx-orange">{latest?.report?.criteria.find((x) => x.criterion_id === c.id)?.suggested_score ?? "—"}</td>
          {d.assignments.map((a) => <td key={a.id} data-label={a.judge} title={a.evaluation?.scores[c.id]?.comment}>{a.evaluation?.scores[c.id]?.score ?? "—"}</td>)}</tr>)}
          <tr><td><b>Total (out of 100)</b></td><td /><td /><td data-label="AI (suggested)" className="fx-orange">{n(latest?.score)}</td>{d.assignments.map((a) => <td key={a.id} data-label={a.judge}>{n(a.evaluation?.total)}</td>)}</tr></tbody>
      </table></div>

      <h3>Judges</h3>
      <ul className="fx-list">{d.assignments.map((a) => <li key={a.id} className="fx-line"><b>{a.judge}</b><span>{a.due_at ? `due ${when(a.due_at)}` : "no deadline"}{a.evaluation?.strengths && ` • Strengths: ${a.evaluation.strengths}`}{a.evaluation?.weaknesses && ` • Weaknesses: ${a.evaluation.weaknesses}`}{a.evaluation?.missing_evidence && ` • Missing: ${a.evaluation.missing_evidence}`}</span><em>{a.evaluation ? label(a.evaluation.state) : "not started"}</em>
        {manage && a.evaluation?.state === "submitted" && <button className="fx-text" onClick={() => ask("reopen", { assignment: a.id })}>Reopen</button>}
        {manage && !a.evaluation && <button className="fx-text" onClick={() => run("unassign", { assignment: a.id })}>Remove</button>}</li>)}</ul>
      {manage && <div className="fx-filters-row">
        <select aria-label="Judge" value={judge} onChange={(e) => setJudge(e.target.value)}><option value="">Choose a judge</option>{d.judges.map((j) => <option key={j.id} value={j.id}>{j.name}</option>)}</select>
        <label>Deadline <input type="datetime-local" value={due} onChange={(e) => setDue(e.target.value)} /></label>
        <button className="fx-btn" disabled={!judge} onClick={() => run("assign", { judge, due_at: due ? new Date(due).toISOString() : null })}>Assign / update deadline</button>
        {!d.judges.length && <span className="fx-muted">Invite judges under Administration.</span>}
      </div>}

      <h3>AI report</h3>{latest ? <><AiReport job={latest} />{latest.usage.input_tokens !== undefined && <p className="fx-mono">Usage: {latest.usage.input_tokens} in / {latest.usage.output_tokens} out tokens{latest.usage.estimated_cost_usd != null && ` • about $${latest.usage.estimated_cost_usd}`} • attempt {latest.attempts}</p>}</> : <p className="fx-muted">Not requested yet.</p>}
      {d.submission && <details className="fx-version"><summary><b>Submission</b></summary><Submission version={d.submission} /></details>}
      <h3>Score history</h3>
      <ul className="fx-list">{d.history.map((h, i) => <li key={i} className="fx-line"><b>{label(h.event)}</b><span>{Object.entries(h.detail).filter(([k]) => k !== "scores").map(([k, v]) => `${k}: ${v}`).join(" • ")} {h.by}</span><em>{when(h.at)}</em></li>)}</ul>
    </div>
  );
}
