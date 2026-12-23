"use client";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { useEffect, useRef, useState } from "react";
import { get, send } from "@data/services/session";
import { upload } from "@data/services/upload";
import { FIELD_LABELS, FILE_KINDS, fileSize, fileUrl, label, when, type Workspace as Data } from "@data/services/workspace";
import { EmptyState, ErrorState, LoadingState } from "@ui/components/common/States";
import { fieldErrors, type Errors } from "@ui/components/forms/useSubmit";

const STEPS = ["draft", "submitted", "under_review", "changes_requested", "accepted"];
const STEP_OF: Record<string, number> = { draft: 0, submitted: 1, resubmitted: 1, under_review: 2, changes_requested: 3, accepted: 4, rejected: 4 };

function Countdown({ to, offset }: { to: string; offset: number }) {
  const [left, setLeft] = useState(0);
  useEffect(() => {
    const update = () => setLeft(Math.max(0, (new Date(to).getTime() - (Date.now() + offset)) / 1000));
    const first = setTimeout(update, 0);
    const t = setInterval(update, 1000);
    return () => { clearTimeout(first); clearInterval(t); };
  }, [to, offset]);
  return <b className="fx-orange">{Math.floor(left / 3600)}H : {Math.floor(left / 60) % 60}M : {Math.floor(left % 60)}S</b>;
}

type Pending = { key: number; name: string; percent: number; error?: string; kind: string; file: File; abort: AbortController };

function Editor({ data, refresh, offset }: { data: Data; refresh: () => Promise<unknown>; offset: number }) {
  const round = data.round!;
  const project = data.project;
  const locked = !!data.lock_reason;
  const [values, setValues] = useState<Record<string, string>>(project?.data ?? {});
  const [dirty, setDirty] = useState(false);
  const [errors, setErrors] = useState<Errors>({});
  const [note, setNote] = useState("");
  const [busy, setBusy] = useState(false);
  const [preview, setPreview] = useState(false);
  const [kind, setKind] = useState(round.required_files[0] ?? "documentation");
  const [queue, setQueue] = useState<Pending[]>([]);
  const revision = useRef(project?.revision ?? 0);
  useEffect(() => { revision.current = project?.revision ?? 0; }, [project?.revision]);
  useEffect(() => {
    if (!dirty) return;
    const warn = (e: BeforeUnloadEvent) => e.preventDefault();
    window.addEventListener("beforeunload", warn);
    return () => window.removeEventListener("beforeunload", warn);
  }, [dirty]);

  const save = async () => {
    const saved = await send<{ revision: number }>("/participant/project", { round: round.id, revision: revision.current, data: values }, "PUT");
    revision.current = saved.revision;
    setDirty(false);
  };
  const act = async (submit: boolean) => {
    setBusy(true); setErrors({}); setNote("");
    try {
      await save();
      if (submit) {
        const v = await send<{ number: number }>("/participant/project/submit", { round: round.id });
        setNote(`Submitted as version ${v.number}.`);
      } else setNote("Draft saved.");
      setPreview(false);
      await refresh();
    } catch (e) { setErrors(fieldErrors(e)); setPreview(false); } finally { setBusy(false); }
  };

  const start = async (item: Pending) => {
    const patch = (p: Partial<Pending>) => setQueue((q) => q.map((x) => (x.key === item.key ? { ...x, ...p } : x)));
    const form = new FormData();
    form.set("round", round.id); form.set("kind", item.kind); form.set("file", item.file);
    patch({ error: undefined, percent: 0 });
    try {
      await upload("/participant/project/files", form, (percent) => patch({ percent }), item.abort.signal);
      await refresh();
      setQueue((q) => q.filter((x) => x.key !== item.key));
    } catch (e) {
      patch({ error: Object.values(fieldErrors(e))[0] });
    }
  };
  const add = (files: FileList | null) => {
    for (const file of Array.from(files ?? [])) {
      const item: Pending = { key: Math.random(), name: file.name, percent: 0, kind, file, abort: new AbortController() };
      if (file.size > round.max_file_mb * 1048576) item.error = `Files can be at most ${round.max_file_mb} MB.`;
      setQueue((q) => [...q, item]);
      if (!item.error) start(item);
    }
  };
  const remove = async (id: string) => {
    try { await send(`/files/${id}`, undefined, "DELETE"); await refresh(); } catch (e) { setErrors(fieldErrors(e)); }
  };

  const state = project?.state ?? "draft";
  const filled = [...round.required_fields.map((f) => !!values[f]?.trim()), !!values.title?.trim(), ...round.required_files.map((k) => !!project?.files.some((f) => f.kind === k))];
  const progress = Math.round((filled.filter(Boolean).length / filled.length) * 100);
  const required = new Set(["title", ...round.required_fields]);

  return (
    <>
      <div className="fx-meta">
        <span>{data.team.name} • #{data.team.code}</span>
        <span className="fx-tagbox">{round.name}</span>
        <span>{when(round.opens_at)} → {when(round.closes_at)}</span>
        <span>Status: <b className="fx-chip">{round.window}</b></span>
        {round.window === "open" && <span className="fx-tagbox">Closes in <Countdown to={round.closes_at} offset={offset} /></span>}
        {round.window === "upcoming" && <span className="fx-tagbox">Opens in <Countdown to={round.opens_at} offset={offset} /></span>}
      </div>
      <ol className="fx-status" aria-label="Submission status">
        {STEPS.map((s, i) => <li key={s} data-done={i <= STEP_OF[state]! || undefined} aria-current={i === STEP_OF[state] ? "step" : undefined}>{label(i === 1 && state === "resubmitted" ? state : i === 4 && state === "rejected" ? state : s)}</li>)}
      </ol>
      <div className="fx-meta"><span>Progress: {progress}% of required items</span><span>Latest version: {project?.versions[0] ? `v${String(project.versions[0].number).padStart(2, "0")}` : "none"}</span><span>Last saved: {when(project?.updated_at)}</span></div>
      {project?.feedback && <div className="fx-callout"><b>Reviewer feedback</b><p>{project.feedback}</p>{project.resubmit_until && <p>Resubmit by {when(project.resubmit_until)}.</p>}</div>}
      {data.lock_reason && <p className="fx-callout" role="status">{data.lock_reason}</p>}
      {round.description && <p className="fx-pad-x fx-muted">{round.description}</p>}

      <div className="fx-split">
        <section>
          <h2>01 {"//"} Project details</h2>
          {FIELD_LABELS.map(([name, text, type]) => (
            <div className="fx-rule-field" key={name}>
              <label htmlFor={name}>{text}{required.has(name) && <b className="fx-orange"> *</b>}</label>
              {type === "area"
                ? <textarea id={name} rows={3} disabled={locked} value={values[name] ?? ""} onChange={(e) => { setValues({ ...values, [name]: e.target.value }); setDirty(true); }} />
                : <input id={name} disabled={locked} value={values[name] ?? ""} onChange={(e) => { setValues({ ...values, [name]: e.target.value }); setDirty(true); }} />}
              {errors[name] && <p className="fx-error">{errors[name]}</p>}
            </div>
          ))}
        </section>
        <section>
          <h2>02 {"//"} Files</h2>
          {!locked && <>
            <div className="fx-field"><label htmlFor="kind">File category</label><span className="fx-input"><select id="kind" value={kind} onChange={(e) => setKind(e.target.value)}>{FILE_KINDS.map((k) => <option key={k} value={k}>{label(k)}</option>)}</select></span></div>
            <label className="fx-drop" onDragOver={(e) => e.preventDefault()} onDrop={(e) => { e.preventDefault(); add(e.dataTransfer.files); }}>
              <b>Drag and drop files here or browse</b>
              <span>{round.allowed_types.join(", ").toUpperCase()} • max {round.max_file_mb} MB each</span>
              <input type="file" multiple accept={round.allowed_types.map((t) => `.${t}`).join(",")} onChange={(e) => { add(e.target.files); e.target.value = ""; }} />
            </label>
          </>}
          {round.required_files.length > 0 && <p className="fx-mono">Required: {round.required_files.map(label).join(", ")}</p>}
          {errors.files && <p className="fx-error">{errors.files}</p>}
          <ul className="fx-list">
            {project?.files.map((f) => <li key={f.id} className="fx-line"><a href={fileUrl(f.id)}><b>{f.name}</b></a><span>{label(f.kind)} • {fileSize(f.size)}</span>{!locked && <button className="fx-text" onClick={() => remove(f.id)}>Remove</button>}</li>)}
            {queue.map((q) => (
              <li key={q.key} className="fx-line"><b>{q.name}</b>
                {q.error ? <><span className="fx-error">{q.error}</span><button className="fx-text" onClick={() => start({ ...q, abort: new AbortController() })}>Retry</button></> : <><progress max={100} value={q.percent} aria-label={`Uploading ${q.name}`} /><span>{q.percent}%</span></>}
                <button className="fx-text" onClick={() => { q.abort.abort(); setQueue((all) => all.filter((x) => x.key !== q.key)); }}>{q.error ? "Dismiss" : "Cancel"}</button>
              </li>
            ))}
          </ul>
          {!project?.files.length && !queue.length && <p className="fx-muted">No files yet.</p>}
        </section>
      </div>

      {preview && (
        <section className="fx-preview" aria-label="Submission preview">
          <h2>Preview: this is what reviewers will see</h2>
          <dl>{FIELD_LABELS.filter(([n]) => values[n]).map(([n, text]) => <div key={n}><dt>{text}</dt><dd>{values[n]}</dd></div>)}</dl>
          <p className="fx-mono">Files: {project?.files.map((f) => f.name).join(", ") || "none"}</p>
        </section>
      )}
      <div className="fx-bar">
        <p role="status">{errors.form ?? errors.detail ?? note ?? ""}{dirty && " Unsaved changes."}</p>
        {!locked && <div className="fx-actions">
          <button className="fx-btn" disabled={busy} onClick={() => act(false)}>Save as draft</button>
          <button className="fx-btn" onClick={() => setPreview(!preview)}>{preview ? "Close preview" : "Preview submission"}</button>
          <button className="fx-btn fx-solid" disabled={busy || queue.some((q) => !q.error)} onClick={() => window.confirm("Submit this version to the reviewers?") && act(true)}>Submit project →</button>
        </div>}
      </div>
      {data.announcements.length > 0 && <section className="fx-pad"><p className="fx-mono">Announcements</p><ul className="fx-list">{data.announcements.map((a) => <li key={a.id} className="fx-line"><b>{a.title}</b><span>{a.body}</span></li>)}</ul></section>}
    </>
  );
}

export function Workspace({ history = false }: { history?: boolean }) {
  const client = useQueryClient();
  const [round, setRound] = useState("");
  const query = useQuery({ queryKey: ["workspace", round], queryFn: async () => {
    const data = await get<Data>(`/participant/workspace${round ? `?round=${round}` : ""}`);
    return { data, offset: new Date(data.server_time).getTime() - Date.now() };
  } });
  const head = <div className="fx-phead"><h1><span className="fx-mask"><span>{history ? "Every version. Every milestone." : "Make your build count."}</span></span></h1><p>Your project, your progress, your submission.</p></div>;
  if (query.isError) return <>{head}<div className="fx-pad"><ErrorState title="Workspace unavailable" message={query.error.message} /></div></>;
  if (!query.data) return <div className="fx-pad"><LoadingState /></div>;
  const { data, offset } = query.data;
  const picker = data.rounds.length > 1 && <p className="fx-pad-x"><label>Round <select value={data.round?.id} onChange={(e) => setRound(e.target.value)}>{data.rounds.map((r) => <option key={r.id} value={r.id}>{r.name} ({r.window})</option>)}</select></label></p>;
  if (!data.round) return <>{head}<div className="fx-pad"><EmptyState title="Submissions are not open yet">The organisers have not published a submission round.</EmptyState></div></>;
  if (history) return (
    <>{head}{picker}
      <div className="fx-pad">
        {!data.project?.versions.length ? <EmptyState title="No submissions yet">Your versions will be listed here.</EmptyState> : data.project.versions.map((v) => (
          <details key={v.number} className="fx-version">
            <summary><b>v{String(v.number).padStart(2, "0")}</b> <span>{label(v.status)} • {when(v.at)} • {v.by}</span></summary>
            <dl>{FIELD_LABELS.filter(([n]) => v.data[n]).map(([n, text]) => <div key={n}><dt>{text}</dt><dd>{v.data[n]}</dd></div>)}</dl>
            <ul>{v.files.map((f) => <li key={f.id}><a className="fx-link" href={fileUrl(f.id)}>{f.name}</a> ({fileSize(f.size)})</li>)}</ul>
          </details>
        ))}
      </div>
    </>
  );
  return <>{head}{picker}<Editor key={data.round.id} data={data} offset={offset} refresh={() => client.invalidateQueries({ queryKey: ["workspace"] })} /></>;
}
