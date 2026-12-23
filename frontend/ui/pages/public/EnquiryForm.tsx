"use client";
import { useState } from "react";
import { send } from "@data/services/session";
import { LineField } from "@ui/components/forms/LineField";
import { useSubmit } from "@ui/components/forms/useSubmit";

export function EnquiryForm({ kind }: { kind: "general" | "sponsorship" | "stall" }) {
  const [done, setDone] = useState("");
  const form = useSubmit(async (d) => setDone((await send("/public/enquiries", { ...d, kind })).message ?? "Received."));
  if (done) return <p role="status">{done}</p>;
  return (
    <form onSubmit={form.onSubmit} noValidate>
      <div className="fx-grid2">
        <LineField label="Name" name="name" autoComplete="name" error={form.errors.name} />
        <LineField label="Email" name="email" type="email" autoComplete="email" error={form.errors.email} />
        <LineField label="Phone (optional)" name="phone" type="tel" autoComplete="tel" error={form.errors.phone} />
        <LineField label={kind === "general" ? "Organisation (optional)" : "Organisation"} name="organisation" autoComplete="organization" error={form.errors.organisation} />
      </div>
      <div className="fx-field" data-invalid={form.errors.message ? "" : undefined}>
        <label htmlFor={`${kind}-msg`}>Message</label>
        <span className="fx-input"><textarea id={`${kind}-msg`} name="message" rows={4} maxLength={4000} /></span>
        {form.errors.message && <p role="alert" className="fx-error">{form.errors.message}</p>}
      </div>
      <input type="text" name="website_confirm" tabIndex={-1} autoComplete="off" aria-hidden="true" className="fx-hp" />
      {form.errors.form && <p role="alert" className="fx-error">{form.errors.form}</p>}
      <button className="fx-cta fx-auto" disabled={form.busy}>Send enquiry <i>→</i></button>
    </form>
  );
}
