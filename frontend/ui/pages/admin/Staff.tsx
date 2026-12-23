"use client";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { get, send } from "@data/services/session";
import { label } from "@data/services/workspace";
import { LoadingState } from "@ui/components/common/States";
import { LineField } from "@ui/components/forms/LineField";
import { fieldErrors, useSubmit, type Errors } from "@ui/components/forms/useSubmit";

const ROLES = ["administrator", "registration_manager", "event_manager", "submission_manager", "evaluation_manager", "judge", "super_admin"];
const EXTRA = ["dashboard.view", "settings.manage", "content.manage", "schedule.manage", "sponsors.manage", "gallery.manage", "announcements.manage", "enquiries.view", "support.manage",
  "participants.view", "participants.manage", "teams.view", "teams.manage", "registrations.view", "payments.view", "payments.reconcile", "submissions.view", "submissions.manage", "evaluation.view", "evaluation.manage", "evaluation.approve", "audit.view", "exports.run"];
type Account = { id: string; email: string; full_name: string; role: string; is_active: boolean; mfa_enabled: boolean; activated: boolean; permissions: string[]; extra_permissions: string[]; denied_permissions: string[] };

export function Staff() {
  const client = useQueryClient();
  const q = useQuery({ queryKey: ["staff"], queryFn: () => get<Account[]>("/manage/staff") });
  const [errors, setErrors] = useState<Errors>({});
  const [open, setOpen] = useState("");
  const invite = useSubmit(async (d) => { await send("/manage/staff", d); await client.invalidateQueries({ queryKey: ["staff"] }); });
  const change = async (id: string, body: Record<string, unknown>) => {
    setErrors({});
    try { await send(`/manage/accounts/${id}`, body, "PATCH"); } catch (e) { setErrors(fieldErrors(e)); }
    await client.invalidateQueries({ queryKey: ["staff"] });
  };
  if (!q.data) return <LoadingState />;
  const toggle = (a: Account, permission: string, on: boolean) => change(a.id, on
    ? { denied_permissions: a.denied_permissions.filter((p) => p !== permission), extra_permissions: [...a.extra_permissions, permission] }
    : { extra_permissions: a.extra_permissions.filter((p) => p !== permission), denied_permissions: [...a.denied_permissions, permission] });
  return (
    <section className="fx-pad">
      {Object.values(errors).map((m) => <p key={m} role="alert" className="fx-error">{m}</p>)}
      <ul className="fx-list">{q.data.map((a) => (
        <li key={a.id}><button onClick={() => setOpen(open === a.id ? "" : a.id)} aria-expanded={open === a.id}><b>{a.full_name || a.email}</b><span>{a.email} • {label(a.role)}</span><em data-on={a.is_active || undefined}>{!a.is_active ? "Deactivated" : !a.activated ? "Invited" : a.mfa_enabled ? "Active" : "Needs authenticator"}</em></button>
          {open === a.id && <div className="fx-record">
            <label>Role <select value={a.role} onChange={(e) => window.confirm("Change this role?") && change(a.id, { role: e.target.value })}>{ROLES.map((r) => <option key={r} value={r}>{label(r)}</option>)}</select></label>
            <div className="fx-actions">
              <button className="fx-btn" onClick={() => change(a.id, { is_active: !a.is_active })}>{a.is_active ? "Deactivate" : "Reactivate"}</button>
              <button className="fx-btn" onClick={() => window.confirm("Remove their authenticator? They enrol again.") && change(a.id, { reset_mfa: true })}>Reset authenticator</button>
              <button className="fx-btn" onClick={() => change(a.id, { revoke_sessions: true })}>Sign out everywhere</button>
              {!a.activated && <button className="fx-btn" onClick={() => change(a.id, { resend_invite: true })}>Resend invitation</button>}
            </div>
            {a.role !== "judge" && <fieldset className="fx-perms"><legend>Permissions</legend>{EXTRA.map((p) => <label key={p} className="fx-check"><input type="checkbox" checked={a.permissions.includes(p)} onChange={(e) => toggle(a, p, e.target.checked)} /> {p}</label>)}</fieldset>}
          </div>}
        </li>
      ))}</ul>
      <form onSubmit={invite.onSubmit} className="fx-editor">
        <h2>Invite a staff member or judge</h2>
        <LineField label="Full name" name="full_name" error={invite.errors.full_name} />
        <LineField label="Email" name="email" type="email" error={invite.errors.email} />
        <div className="fx-field"><label htmlFor="role">Role</label><span className="fx-input"><select id="role" name="role">{ROLES.map((r) => <option key={r} value={r}>{label(r)}</option>)}</select></span></div>
        {invite.errors.form && <p className="fx-error">{invite.errors.form}</p>}
        <button className="fx-btn fx-solid" disabled={invite.busy}>Send invitation</button>
      </form>
    </section>
  );
}
