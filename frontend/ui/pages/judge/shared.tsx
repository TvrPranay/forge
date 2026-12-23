import { FIELD_LABELS, fileSize, fileUrl, label, when, type Version } from "@data/services/workspace";

export type Criterion = { id: string; name: string; description: string; instructions: string; max_score: number; weight: string };
export type AiRow = { id: string; status: string; score: string | null; version: number; attempts: number; error: string; accepted: boolean; finished_at: string | null;
  usage: { input_tokens?: number; output_tokens?: number; estimated_cost_usd?: number | null };
  report: null | { summary: string; flags: string[]; limitations: string[]; model: string; provider: string;
    criteria: { criterion_id: string; name: string; suggested_score: number | null; max_score: number; explanation?: string; confidence?: string;
      evidence?: { source: string; quote: string }[]; strengths?: string[]; weaknesses?: string[]; missing_evidence?: string[]; limitations?: string[] }[] } };

const isWeb = (v: string) => /^https:\/\//i.test(v);

export function Submission({ version }: { version: Version }) {
  return (
    <>
      <p className="fx-mono">Version {version.number} • {label(version.status)} • {when(version.at)} • {version.by}</p>
      <dl className="fx-dlist">{FIELD_LABELS.filter(([n]) => version.data[n]).map(([n, text]) => (
        <div key={n}><dt>{text}</dt><dd>{isWeb(version.data[n]!) ? <a className="fx-link" href={version.data[n]} target="_blank" rel="noopener noreferrer nofollow">{version.data[n]} ↗</a> : version.data[n]}</dd></div>
      ))}</dl>
      <h3>Files</h3>
      {version.files.length ? <ul className="fx-list">{version.files.map((f) => <li key={f.id} className="fx-line"><a href={fileUrl(f.id)}><b>{f.name}</b></a><span>{label(f.kind)} • {fileSize(f.size)}</span></li>)}</ul> : <p className="fx-muted">No files.</p>}
    </>
  );
}

const Points = ({ title, items }: { title: string; items?: string[] }) => (items?.length ? <p><b>{title}:</b> {items.join(" • ")}</p> : null);

export function AiReport({ job }: { job: AiRow }) {
  if (!job.report) return <p className="fx-muted">Status: {label(job.status)}. {job.error}</p>;
  const r = job.report;
  return (
    <div className="fx-ai">
      <p className="fx-callout"><b>AI-generated suggestion. Not human-approved.</b> Overall {job.score ?? "not scored"} / 100 • {label(job.status)} • {r.provider} {r.model} • submission v{job.version}</p>
      {r.flags.map((f) => <p key={f} className="fx-error">⚑ {f}</p>)}
      <p>{r.summary}</p>
      {r.criteria.map((c) => (
        <details key={c.criterion_id}>
          <summary><b>{c.name}</b> <span>{c.suggested_score ?? "not scored"} / {c.max_score} • confidence {c.confidence ?? "low"}</span></summary>
          <p>{c.explanation}</p>
          {c.evidence?.map((e, i) => <blockquote key={i}>“{e.quote}”<cite>{e.source}</cite></blockquote>)}
          <Points title="Strengths" items={c.strengths} /><Points title="Weaknesses" items={c.weaknesses} />
          <Points title="Missing evidence" items={c.missing_evidence} /><Points title="Limitations" items={c.limitations} />
        </details>
      ))}
      <Points title="Report limitations" items={r.limitations} />
    </div>
  );
}
