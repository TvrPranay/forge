"use client";
import Link from "next/link";
import { useState } from "react";
import { send } from "@data/services/session";
import { LineField } from "@ui/components/forms/LineField";
import { useSubmit } from "@ui/components/forms/useSubmit";
import { AuthFrame } from "@ui/layouts/AuthFrame";

/** Only same-site paths, so a crafted link cannot send a signed-in user elsewhere. */
export const safeNext = (fallback: string) => {
  const next = new URLSearchParams(window.location.search).get("next");
  return next && /^\/(?![\/\\])/.test(next) ? next : fallback;
};

export function Login() {
  const [notice, setNotice] = useState("");
  const form = useSubmit(async (d) => {
    setNotice("");
    await send("/auth/login", { email: d.email, password: d.password, remember: d.remember === "on" });
    window.location.assign(safeNext("/participant"));
  });
  return (
    <AuthFrame title={["Welcome", "back."]} tag="FORGE 2027 • National technology hackathon • 24-hour command centre access"
      aside={<>No account? <Link href="/signup">Create one ↗</Link></>}>
      <form onSubmit={form.onSubmit} noValidate>
        <LineField no="01" label="Email address" name="email" type="email" autoComplete="email" required error={form.errors.email} />
        <LineField no="02" label="Password" name="password" type="password" autoComplete="current-password" required error={form.errors.password} />
        <div className="fx-row">
          <label className="fx-check"><input type="checkbox" name="remember" /> Remember me</label>
          <Link href="/forgot-password">Forgot password? ↗</Link>
        </div>
        {form.errors.form && <p role="alert" className="fx-error">{form.errors.form}</p>}
        {notice && <p role="status">{notice}</p>}
        <button className="fx-cta" disabled={form.busy}>{form.busy ? "Signing in…" : "Login to command centre"} <i>→</i></button>
      </form>
      <p className="fx-foot">New to FORGE? <Link href="/signup">Create account ↗</Link></p>
    </AuthFrame>
  );
}
