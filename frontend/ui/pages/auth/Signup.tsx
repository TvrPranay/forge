"use client";
import Link from "next/link";
import { useState } from "react";
import { ApiError } from "@data/api/errors";
import { send } from "@data/services/session";
import { LineField } from "@ui/components/forms/LineField";
import { useSubmit } from "@ui/components/forms/useSubmit";
import { AuthFrame } from "@ui/layouts/AuthFrame";

const strength = (p: string) => [p.length >= 10, /[a-z]/.test(p) && /[A-Z]/.test(p), /\d/.test(p), /[^A-Za-z0-9]/.test(p)].filter(Boolean).length;

export function Signup() {
  const [sent, setSent] = useState(false);
  const [password, setPassword] = useState("");
  const form = useSubmit(async (d) => {
    if (d.password !== d.confirm) throw new ApiError("", "validation_error", 400, { confirm: ["Passwords do not match."] });
    await send("/auth/signup", { full_name: d.full_name, email: d.email, phone: (d.phone ?? "").replace(/[\s-]/g, ""), password: d.password, accept_terms: d.terms === "on" });
    setSent(true);
  });
  const level = strength(password);
  return (
    <AuthFrame title={["Enter the", "Forge."]} accent="01" tag="Step 01 // Create individual participant credentials • Edition 01"
      aside={<>Already registered? <Link href="/login">Sign in ↗</Link></>}>
      {sent ? (
        <div role="status"><h2>Check your email</h2><p>Open the verification link we sent, then sign in.</p><Link href="/login" className="fx-cta">Go to sign in <i>→</i></Link></div>
      ) : (
        <form onSubmit={form.onSubmit} noValidate>
          <div className="fx-grid2">
            <LineField no="01" label="Full name" name="full_name" autoComplete="name" required error={form.errors.full_name} />
            <LineField no="02" label="Email address" name="email" type="email" autoComplete="email" required error={form.errors.email} />
            <LineField no="03" label="Mobile number" name="phone" type="tel" autoComplete="tel" required error={form.errors.phone} />
            <LineField no="04" label="Password" name="password" type="password" autoComplete="new-password" required value={password} onChange={(e) => setPassword(e.target.value)} error={form.errors.password} />
          </div>
          <LineField no="05" label="Confirm password" name="confirm" type="password" autoComplete="new-password" required error={form.errors.confirm} />
          <p className="fx-meter" aria-live="polite">Password strength: {["—", "Weak", "Fair", "Good", "Strong"][level]}
            <span>{[1, 2, 3, 4].map((i) => <i key={i} data-on={i <= level || undefined} />)}</span></p>
          <label className="fx-check"><input type="checkbox" name="terms" /> I accept the <Link href="/legal/terms">terms of service</Link> &amp; <Link href="/legal/privacy">privacy policy</Link></label>
          {(form.errors.accept_terms || form.errors.form) && <p role="alert" className="fx-error">{form.errors.accept_terms ?? form.errors.form}</p>}
          <button className="fx-cta" disabled={form.busy}>{form.busy ? "Creating…" : "Create account & enter the forge"} <i>→</i></button>
        </form>
      )}
    </AuthFrame>
  );
}
