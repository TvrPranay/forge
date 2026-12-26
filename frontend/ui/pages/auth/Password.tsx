"use client";
import Link from "next/link";
import { useEffect, useRef, useState } from "react";
import { send } from "@data/services/session";
import { LineField } from "@ui/components/forms/LineField";
import { fieldErrors, useSubmit } from "@ui/components/forms/useSubmit";
import { AuthFrame } from "@ui/layouts/AuthFrame";

const param = (name: string) => new URLSearchParams(window.location.search).get(name) ?? "";

export function ForgotPassword() {
  const [done, setDone] = useState("");
  const form = useSubmit(async (d) => setDone((await send("/auth/password/forgot", { email: d.email })).message ?? ""));
  return (
    <AuthFrame title={["Reset", "access."]} tag="Account recovery" aside={<Link href="/login">Sign in ↗</Link>}>
      {done ? <p role="status">{done}</p> : (
        <form onSubmit={form.onSubmit} noValidate>
          <LineField no="01" label="Email address" name="email" type="email" autoComplete="email" error={form.errors.email} />
          {form.errors.form && <p role="alert" className="fx-error">{form.errors.form}</p>}
          <button className="fx-cta" disabled={form.busy}>Send reset link <i>→</i></button>
        </form>
      )}
    </AuthFrame>
  );
}

export function SetPassword({ activate = false }: { activate?: boolean }) {
  const [done, setDone] = useState(false);
  const [needCode, setNeedCode] = useState(false);
  const form = useSubmit(async (d) => {
    try {
      await send("/auth/password/reset", { uid: param("uid"), token: param("token"), password: d.password, code: d.code ?? "" });
      setDone(true);
    } catch (e) {
      if (fieldErrors(e).code) setNeedCode(true);
      throw e;
    }
  });
  return (
    <AuthFrame title={activate ? ["Activate", "account."] : ["New", "password."]} tag="Single-use secure link">
      {done ? <><p role="status">Password saved.</p><Link className="fx-cta" href="/login">Sign in <i>→</i></Link></> : (
        <form onSubmit={form.onSubmit} noValidate>
          <LineField no="01" label="New password" name="password" type="password" autoComplete="new-password" error={form.errors.password} />
          {needCode && <LineField no="02" label="Authenticator code" name="code" inputMode="numeric" autoComplete="one-time-code" error={form.errors.code} />}
          {(form.errors.token || form.errors.form) && <p role="alert" className="fx-error">{form.errors.token ?? form.errors.form}</p>}
          {form.errors.token && <p><Link href="/forgot-password">Send me a new link</Link></p>}
          <button className="fx-cta" disabled={form.busy}>Save password <i>→</i></button>
        </form>
      )}
    </AuthFrame>
  );
}

export function VerifyEmail() {
  const [state, setState] = useState("Verifying your email…");
  const once = useRef(false);
  useEffect(() => {
    if (once.current) return;
    once.current = true;
    send("/auth/verify-email", { token: param("token") })
      .then((r) => setState(r.message ?? "Verified."))
      .catch((e) => setState(fieldErrors(e).token ?? "We could not verify that link."));
  }, []);
  return (
    <AuthFrame title={["Verify", "email."]} tag="Account verification">
      <p role="status">{state}</p>
      <Link className="fx-cta" href="/login">Sign in <i>→</i></Link>
    </AuthFrame>
  );
}
