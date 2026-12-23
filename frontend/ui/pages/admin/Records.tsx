"use client";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { get, send } from "@data/services/session";
import { label, type Version } from "@data/services/workspace";
import { ErrorState, LoadingState } from "@ui/components/common/States";
import { LineField } from "@ui/components/forms/LineField";
import { fieldErrors, useSubmit, type Errors } from "@ui/components/forms/useSubmit";
import { Submission } from "@ui/pages/judge/shared";
import { cell, type Row } from "./Directory";

type Detail = { record: Row; members?: Row[]; history?: Row[]; project?: { feedback: string; versions: Version[] } };

function Edit({ kind, id, fields, record, done }: { kind: string; id: string; fields: [string, string, string][]; record: Row; done: () => void }) {
  const [saved, setSaved] = useState("");
  const form = useSubmit(async (d) => { await send(`/manage/directory/${kind}/${id}`, d, "PATCH"); setSaved("Saved."); done(); });
  return (
    <form onSubmit={form.onSubmit} className="fx-editor">
      {fields.map(([name, text, source]) => <LineField key={name} label={text} name={name} defaultValue={String(record[source] ?? "")} error={form.errors[name]} />)}
      {form.errors.form && <p className="fx-error">{form.errors.form}</p>}
      <button className="fx-btn fx-solid" disabled={form.busy}>Save changes</button> <span role="status">{saved}</span>
    </form>
  );
}

function Review({ id, done }: { id: string; done: () => void }) {
  const [note, setNote] = useState("");
  const form = useSubmit(async (d) => {
    await send(`/manage/projects/${id}/review`, { state: d.state, feedback: d.feedback, resubmit_until: d.until ? new Date(d.until).toISOString() : null });
    setNote("Review saved. The team has been notified."); done();
  });
  return (
    <form onSubmit={form.onSubmit} className="fx-editor">
      <h3>Review decision</h3>
      <div className="fx-field"><label htmlFor="state">Status</label><span className="fx-input"><select id="state" name="state">{["under_review", "changes_requested", "accepted", "rejected"].map((s) => <option key={s} value={s}>{label(s)}</option>)}</select></span></div>
      <div className="fx-field"><label htmlFor="feedback">Feedback to the team</label><span className="fx-input"><textarea id="feedback" name="feedback" rows={3} /></span></div>
      <LineField label="Resubmission deadline (changes requested)" name="until" type="datetime-local" />
      {Object.values(form.errors).map((m) => <p key={m} className="fx-error">{m}</p>)}
      <button className="fx-btn fx-solid" disabled={form.busy}>Save review</button> <span role="status">{note}</span>
    </form>
  );
}

export function Record({ kind, id, capabilities, back }: { kind: string; id: string; capabilities: string[]; back: () => void }) {
  const client = useQueryClient();
  const q = useQuery({ queryKey: ["record", kind, id], queryFn: () => get<Detail>(`/manage/directory/${kind}/${id}`) });
  const [message, setMessage] = useState<Errors>({});
  const refresh = () => { client.invalidateQueries({ queryKey: ["record", kind, id] }); client.invalidateQueries({ queryKey: ["directory"] }); };
  if (q.isError) return <ErrorState title="Could not load" message={q.error.message} />;
  if (!q.data) return <LoadingState />;
  const { record, members, history, project } = q.data;
  const can = (c: string) => capabilities.includes(c);
  const reconcile = async () => {
    const reason = window.prompt("Reason for reconciling with the gateway:");
    if (!reason) return;
    try { setMessage({ form: (await send(`/manage/payments/${id}/reconcile`, { reason })).message ?? "" }); refresh(); } catch (e) { setMessage(fieldErrors(e)); }
  };
  const account = async () => {
    const active = record.account !== "active";
    if (!window.confirm(`${active ? "Activate" : "Deactivate"} this account?`)) return;
    try { await send(`/manage/directory/participants/${id}`, { account_active: active }, "PATCH"); refresh(); } catch (e) { setMessage(fieldErrors(e)); }
  };
  return (
    <div className="fx-record">
      <button className="fx-text" onClick={back}>← Back to list</button>
      <h2>{String(record.name ?? record.team ?? record.order)}</h2>
      <dl className="fx-facts-grid">{Object.entries(record).filter(([k]) => !k.endsWith("id") || k === "participant_id" || k === "registration_id").map(([k, v]) => <div key={k}><dt>{label(k)}</dt><dd>{cell(k, v)}</dd></div>)}</dl>
      {Object.values(message).map((m) => <p key={m} role="status" className="fx-callout">{m}</p>)}
      {kind === "participants" && can("participants.manage") && <>
        <Edit kind={kind} id={id} record={record} done={refresh} fields={[["full_name", "Name", "name"], ["phone", "Phone", "phone"], ["college", "College", "college"], ["course", "Course", "course"], ["year", "Year", "year"]]} />
        {record.account !== "none" && <button className="fx-btn" onClick={account}>{record.account === "active" ? "Deactivate account" : "Activate account"}</button>}
      </>}
      {kind === "teams" && <>
        <h3>Members</h3>
        <ul className="fx-list">{members?.map((m) => <li key={m.id} className="fx-line"><b>{String(m.name)}</b><span>{String(m.email)} • {String(m.phone)}{m.leader ? " • leader" : ""}</span><em>{String(m.account)}</em></li>)}</ul>
        {can("teams.manage") && <Edit kind={kind} id={id} record={record} done={refresh} fields={[["name", "Team name", "name"], ["college", "College", "college"], ["domain", "Domain", "domain"]]} />}
      </>}
      {kind === "payments" && <>
        {can("payments.reconcile") && <button className="fx-btn fx-solid" onClick={reconcile}>Reconcile with gateway</button>}
        <p className="fx-muted">A payment is marked successful only when the gateway reports a captured payment.</p>
        <h3>History</h3><ul className="fx-list">{history?.map((h) => <li key={h.id} className="fx-line"><b>{String(h.action)}</b><span>{String(h.details)}</span><em>{cell("at", h.at)}</em></li>)}</ul>
      </>}
      {kind === "submissions" && project && <>
        {project.versions.length === 0 ? <p className="fx-muted">Nothing has been submitted yet. Drafts are private to the team.</p> : project.versions.map((v) => <details key={v.number} open={v === project.versions[0]} className="fx-version"><summary><b>Version {v.number}</b></summary><Submission version={v} /></details>)}
        {can("submissions.manage") && project.versions.length > 0 && <Review id={id} done={refresh} />}
      </>}
    </div>
  );
}
