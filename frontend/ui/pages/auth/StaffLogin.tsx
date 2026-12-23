"use client";
import Link from "next/link";
import { toDataURL } from "qrcode";
import { useState } from "react";
import { send, type User } from "@data/services/session";
import { LineField } from "@ui/components/forms/LineField";
import { useSubmit } from "@ui/components/forms/useSubmit";
import { safeNext } from "@ui/pages/auth/Login";
import { AuthFrame } from "@ui/layouts/AuthFrame";

type Verified = { mfa: string; email: string; recovery_codes: string[] | null };
const home = (role: string) => window.location.assign(safeNext(role === "judge" ? "/judge" : "/admin"));

export function StaffLogin({ title = ["Control", "room."] }: { title?: string[] }) {
  const [step, setStep] = useState<"password" | "code" | "recovery" | "email">("password");
  const [address, setAddress] = useState("");
  const [sent, setSent] = useState("");
  const [enrol, setEnrol] = useState<{ secret: string; qr: string }>();
  const [recovery, setRecovery] = useState<string[]>([]);
  const password = useSubmit(async (d) => {
    const { mfa } = await send<{ mfa: string }>("/auth/staff/login", { email: d.email, password: d.password });
    if (mfa === "enrol") {
      const data = await send<{ secret: string; otpauth_uri: string }>("/auth/staff/mfa/enrol");
      setEnrol({ secret: data.secret, qr: await toDataURL(data.otpauth_uri, { margin: 1, width: 220 }) });
    }
    setStep("code");
  });
  const code = useSubmit(async (d) => {
    const result = await send<Verified>("/auth/staff/mfa/verify", { code: d.code });
    setAddress(result.email);
    if (result.mfa === "email_unavailable") setSent("The email could not be sent. Save your codes, then ask the server operator to check email settings.");
    if (result.recovery_codes) {
      setRecovery(result.recovery_codes);
      setStep("recovery");
    } else setStep("email");
  });
  const mailed = useSubmit(async (d) => {
    const user = await send<User>("/auth/staff/email/verify", { code: d.code });
    home(user.role);
  });
  const resend = useSubmit(async () => setSent((await send("/auth/staff/email/resend")).message ?? ""));
  return (
    <AuthFrame title={title} tag="Staff access // Password, authenticator and email code required" aside={<Link href="/">Public site ↗</Link>}>
      {step === "password" && (
        <form onSubmit={password.onSubmit} noValidate>
          <LineField no="01" label="Work email" name="email" type="email" autoComplete="username" error={password.errors.email} />
          <LineField no="02" label="Password" name="password" type="password" autoComplete="current-password" error={password.errors.password} />
          {password.errors.form && <p role="alert" className="fx-error">{password.errors.form}</p>}
          <div className="fx-row"><span /><Link href="/forgot-password">Forgot password? ↗</Link></div>
          <button className="fx-cta" disabled={password.busy}>Continue <i>→</i></button>
        </form>
      )}
      {step === "code" && (
        <form onSubmit={code.onSubmit} noValidate>
          {enrol && <div className="fx-enrol"><p>Scan with an authenticator app, then enter the 6-digit code.</p>
            {/* eslint-disable-next-line @next/next/no-img-element */}
            <img src={enrol.qr} alt="Authenticator QR code" width={220} height={220} /><code>{enrol.secret}</code></div>}
          <LineField no="03" label={enrol ? "Authenticator code" : "Authenticator or recovery code"} name="code" autoComplete="one-time-code" autoFocus error={code.errors.code} />
          {code.errors.form && <p role="alert" className="fx-error">{code.errors.form}</p>}
          <button className="fx-cta" disabled={code.busy}>Verify <i>→</i></button>
        </form>
      )}
      {step === "recovery" && (
        <div><h2>Save your recovery codes</h2><p>Each works once. They are not shown again.</p>
          <ul className="fx-codes">{recovery.map((c) => <li key={c}>{c}</li>)}</ul>
          {sent && <p className="fx-error">{sent}</p>}
          <button className="fx-cta" onClick={() => setStep("email")}>I have saved them <i>→</i></button></div>
      )}
      {step === "email" && (
        <>
          <form onSubmit={mailed.onSubmit} noValidate>
            <p>Step 3 of 3. Enter the 6-digit code emailed to <b>{address}</b>.</p>
            <LineField no="04" label="Email code" name="code" inputMode="numeric" autoComplete="one-time-code" autoFocus error={mailed.errors.code} />
            {mailed.errors.form && <p role="alert" className="fx-error">{mailed.errors.form}</p>}
            <button className="fx-cta" disabled={mailed.busy}>Sign in <i>→</i></button>
          </form>
          <form onSubmit={resend.onSubmit}><button className="fx-btn" disabled={resend.busy}>Send a new code</button>
            <p role="status">{resend.errors.form ?? sent}</p></form>
        </>
      )}
    </AuthFrame>
  );
}
