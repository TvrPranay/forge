"use client";
import { useQuery } from "@tanstack/react-query";
import { useState } from "react";
import { get } from "@data/services/session";
import { label, when } from "@data/services/workspace";
import { ErrorState, LoadingState } from "@ui/components/common/States";

export type Row = Record<string, string | number | boolean | null> & { id: string };
export type Filter = { name: string; label: string; options?: string[]; type?: "date" | "text" };
export type Config = { kind: string; label: string; columns: [string, string][]; filters?: Filter[]; sorts: [string, string][] };

const DATES = new Set(["at", "registered", "created", "paid", "submitted", "updated"]);
export const cell = (key: string, value: unknown) => {
  if (value === "" || value === null || value === undefined) return "—";
  if (DATES.has(key)) return when(String(value));
  if (key === "amount_inr") return `₹${Number(value).toLocaleString("en-IN")}`;
  if (typeof value === "boolean") return value ? "Yes" : "No";
  return ["status", "payment", "registration", "submission", "account", "ai_status", "approval", "role"].includes(key) ? label(String(value)) : String(value);
};

export function Directory({ config, canExport, open, initial = {} }: { config: Config; canExport: boolean; open?: (row: Row) => void; initial?: Record<string, string> }) {
  const [params, setParams] = useState<Record<string, string>>(initial);
  const [page, setPage] = useState(1);
  const search = new URLSearchParams(Object.entries(params).filter(([, v]) => v)).toString();
  const query = useQuery({ queryKey: ["directory", config.kind, search, page], queryFn: () => get<{ rows: Row[]; total: number; page_size: number }>(`/manage/directory/${config.kind}?${search}&page=${page}`), placeholderData: (p) => p });
  const l = (key: string) => config.columns.find(([k]) => k === key)?.[1];
  const set = (name: string, value: string) => { setParams({ ...params, [name]: value }); setPage(1); };
  const data = query.data;
  const pages = data ? Math.max(1, Math.ceil(data.total / data.page_size)) : 1;
  return (
    <>
      <div className="fx-filters-row">
        <input type="search" placeholder={`Search ${config.label.toLowerCase()}`} aria-label="Search" value={params.q ?? ""} onChange={(e) => set("q", e.target.value)} />
        {config.filters?.map((f) => f.options
          ? <select key={f.name} aria-label={f.label} value={params[f.name] ?? ""} onChange={(e) => set(f.name, e.target.value)}><option value="">All: {f.label}</option>{f.options.map((o) => <option key={o} value={o}>{label(o)}</option>)}</select>
          : <label key={f.name}>{f.label} <input type={f.type ?? "text"} value={params[f.name] ?? ""} onChange={(e) => set(f.name, e.target.value)} /></label>)}
        <select aria-label="Sort" value={params.sort ?? config.sorts[0]![0]} onChange={(e) => set("sort", e.target.value)}>{config.sorts.map(([v, l]) => <option key={v} value={v}>Sort: {l}</option>)}</select>
        {canExport && <a className="fx-btn" href={`/api/v1/manage/export/${config.kind}?${search}`}>Export CSV ↓</a>}
      </div>
      {query.isError ? <ErrorState title="Could not load" message={query.error.message} /> : !data ? <LoadingState /> : (
        <>
          <div className="fx-table"><table>
            <thead><tr>{config.columns.map(([k, l]) => <th key={k} scope="col">{l}</th>)}{open && <th scope="col">Action</th>}</tr></thead>
            <tbody>{data.rows.map((row) => <tr key={row.id}>{config.columns.map(([k]) => <td key={k} data-label={l(k)} data-v={String(row[k])}>{cell(k, row[k])}</td>)}{open && <td><button className="fx-text" onClick={() => open(row)}>View details →</button></td>}</tr>)}</tbody>
          </table></div>
          {data.rows.length === 0 && <p className="fx-muted fx-pad">No matching records.</p>}
          <div className="fx-pager"><button className="fx-text" disabled={page <= 1} onClick={() => setPage(page - 1)}>← Previous</button><span>Page {page} of {pages} • {data.total} records</span><button className="fx-text" disabled={page >= pages} onClick={() => setPage(page + 1)}>Next →</button></div>
        </>
      )}
    </>
  );
}
