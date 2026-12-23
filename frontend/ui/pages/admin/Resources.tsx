"use client";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { get, send } from "@data/services/session";
import { upload } from "@data/services/upload";
import { EmptyState, ErrorState, LoadingState } from "@ui/components/common/States";
import { LineField } from "@ui/components/forms/LineField";
import { fieldErrors, type Errors } from "@ui/components/forms/useSubmit";
import { RESOURCES, type Field, type Resource } from "./resourceConfigs";

type Row = Record<string, string | number | boolean | string[] | null> & { id: string };

const toLocal = (iso: unknown) => {
  if (!iso) return "";
  const d = new Date(String(iso));
  return new Date(d.getTime() - d.getTimezoneOffset() * 60000).toISOString().slice(0, 16);
};

function MediaInput({ field, initial, error }: { field: Field; initial: string; error?: string }) {
  const [url, setUrl] = useState(initial);
  const [state, setState] = useState("");
  const pick = async (file?: File) => {
    if (!file) return;
    const form = new FormData();
    form.set("file", file);
    try {
      setUrl((await upload<{ url: string }>("/manage/upload", form, (p) => setState(`Uploading ${p}%`))).url);
      setState("Uploaded. Save to keep it.");
    } catch (e) { setState(Object.values(fieldErrors(e))[0] ?? "Upload failed."); }
  };
  return (
    <div className="fx-field">
      <label htmlFor={field.name}>{field.label}</label>
      <span className="fx-input"><input id={field.name} name={field.name} value={url} onChange={(e) => setUrl(e.target.value)} placeholder="https://" /></span>
      <input type="file" accept="image/png,image/jpeg,image/webp,video/mp4,video/webm" onChange={(e) => pick(e.target.files?.[0])} aria-label={`Upload ${field.label}`} />
      <p role="status" className="fx-muted">{state}</p>
      {/* eslint-disable-next-line @next/next/no-img-element */}
      {url && /\.(png|jpe?g|webp)$/i.test(url) && <img src={url} alt="Preview" className="fx-thumb" />}
      {error && <p className="fx-error">{error}</p>}
    </div>
  );
}

function AlbumSelect({ initial }: { initial: string }) {
  const { data } = useQuery({ queryKey: ["manage", "albums"], queryFn: () => get<Row[]>("/manage/albums") });
  if (!data) return <LoadingState />;
  return <div className="fx-field"><label htmlFor="album">Album</label><span className="fx-input"><select id="album" name="album" defaultValue={initial}>{data.map((a) => <option key={a.id} value={a.id}>{String(a.title)} ({String(a.year)})</option>)}</select></span>{!data.length && <p className="fx-error">Create an album first.</p>}</div>;
}

function Editor({ resource, row, done }: { resource: Resource; row: Row | null; done: () => void }) {
  const [errors, setErrors] = useState<Errors>({});
  const save = async (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const data = new FormData(event.currentTarget);
    const body = Object.fromEntries(resource.fields.map((f) => {
      if (f.type === "checkbox") return [f.name, data.has(f.name)];
      const value = String(data.get(f.name) ?? "");
      if (f.type === "time") return [f.name, value || null];
      if (f.type === "datetime") return [f.name, value ? new Date(value).toISOString() : null];
      if (f.type === "number") return [f.name, Number(value || 0)];
      return [f.name, value];
    }));
    try {
      await send(row ? `/manage/${resource.key}/${row.id}` : `/manage/${resource.key}`, body, row ? "PATCH" : "POST");
      done();
    } catch (e) { setErrors(fieldErrors(e)); }
  };
  const remove = async () => {
    if (!row || !window.confirm("Delete this entry permanently?")) return;
    try { await send(`/manage/${resource.key}/${row.id}`, undefined, "DELETE"); done(); } catch (e) { setErrors(fieldErrors(e)); }
  };
  const control = (f: Field) => {
    const value = row?.[f.name];
    if (f.type === "checkbox") return <label key={f.name} className="fx-check"><input type="checkbox" name={f.name} defaultChecked={row ? !!value : ["active", "allow_edits", "allow_resubmission"].includes(f.name)} /> {f.label}</label>;
    if (f.type === "media") return <MediaInput key={f.name} field={f} initial={String(value ?? "")} error={errors[f.name]} />;
    if (f.type === "album") return <AlbumSelect key={f.name} initial={String(value ?? "")} />;
    if (f.type === "textarea" || f.type === "select") return (
      <div key={f.name} className="fx-field"><label htmlFor={f.name}>{f.label}</label><span className="fx-input">
        {f.type === "textarea" ? <textarea id={f.name} name={f.name} rows={5} defaultValue={String(value ?? "")} />
          : <select id={f.name} name={f.name} defaultValue={String(value ?? f.options?.[0] ?? "")}>{f.options?.map((o) => <option key={o}>{o}</option>)}</select>}
      </span>{errors[f.name] && <p className="fx-error">{errors[f.name]}</p>}</div>
    );
    if (f.type === "datetime") return <LineField key={f.name} label={f.label} name={f.name} type="datetime-local" defaultValue={toLocal(value)} error={errors[f.name]} />;
    return <LineField key={f.name} label={f.label} name={f.name} type={f.type ?? "text"} step={f.type === "number" ? "any" : undefined} defaultValue={Array.isArray(value) ? value.join(", ") : String(value ?? "")} error={errors[f.name]} />;
  };
  return (
    <form onSubmit={save} className="fx-editor" noValidate>
      <h2>{row ? String(row[resource.title] || "Edit") : `New: ${resource.label}`}</h2>
      {row && resource.key === "enquiries" && <p>{String(row.kind)} • {String(row.email)} {String(row.phone)} • {String(row.organisation)}<br />{String(row.message)}</p>}
      {row && resource.key === "support" && <p>{String(row.message)}</p>}
      {resource.fields.map(control)}
      {(errors.form || errors.detail) && <p role="alert" className="fx-error">{errors.form ?? errors.detail}</p>}
      <div className="fx-actions">
        <button className="fx-btn fx-solid">Save</button>
        <button type="button" className="fx-btn" onClick={done}>Cancel</button>
        {row && resource.remove && <button type="button" className="fx-btn" onClick={remove}>Delete</button>}
      </div>
    </form>
  );
}

function Manager({ resource }: { resource: Resource }) {
  const client = useQueryClient();
  const query = useQuery({ queryKey: ["manage", resource.key], queryFn: () => get<Row[]>(`/manage/${resource.key}`) });
  const [editing, setEditing] = useState<Row | null | "new">(null);
  if (query.isPending) return <LoadingState />;
  if (query.isError) return <ErrorState title="Could not load" message={query.error.message} />;
  if (editing) return <Editor resource={resource} row={editing === "new" ? null : editing} done={() => { setEditing(null); client.invalidateQueries({ queryKey: ["manage", resource.key] }); }} />;
  const weight = resource.key === "criteria" ? query.data.filter((r) => r.active).reduce((s, r) => s + Number(r.weight), 0) : null;
  const tag = (row: Row) => {
    if (resource.key === "settings") return <><span>{String(row.value) || "—"}</span><em data-on={row.confirmed || undefined}>{row.confirmed ? "Published" : "Pending"}</em></>;
    if (resource.key === "rounds") return <em data-on={row.published || undefined}>{row.published ? "Published" : "Draft"}</em>;
    if (resource.key === "criteria") return <><span>{Number(row.weight)}% • max {String(row.max_score)}</span><em data-on={row.active || undefined}>{row.active ? "Active" : "Inactive"}</em></>;
    return <em data-on={row.status === "published" || undefined}>{String(row.status)}</em>;
  };
  return (
    <>
      <div className="fx-actions">
        {resource.create && <button className="fx-btn fx-solid" onClick={() => setEditing("new")}>+ Add</button>}
        {resource.preview && <a className="fx-btn" href={`${resource.preview}?preview=1`} target="_blank">Preview drafts ↗</a>}
      </div>
      {weight !== null && <p className={weight === 100 ? "fx-mono" : "fx-error"}>Active weight total: {weight}%{weight === 100 ? " (valid)" : " (must be 100)"}</p>}
      {query.data.length === 0 ? <EmptyState title="Nothing yet" /> : (
        <ul className="fx-list">{query.data.map((row) => (
          <li key={row.id}><button onClick={() => setEditing(row)}><b>{String(row[resource.title] || row.id)}</b>{tag(row)}</button></li>
        ))}</ul>
      )}
    </>
  );
}

/** Tabs over the organiser-managed records the signed-in role may change. */
export function Resources({ keys, capabilities }: { keys: string[]; capabilities: string[] }) {
  const items = keys.map((k) => RESOURCES.find((r) => r.key === k)!).filter((r) => capabilities.includes(r.capability));
  const [active, setActive] = useState(items[0]?.key);
  const resource = items.find((r) => r.key === active);
  if (!resource) return null;
  return (
    <section className="fx-pad">
      <div className="fx-tabs" role="tablist">{items.map((r) => <button key={r.key} role="tab" aria-selected={r.key === active} onClick={() => setActive(r.key)}>{r.label}</button>)}</div>
      <Manager key={resource.key} resource={resource} />
    </section>
  );
}
