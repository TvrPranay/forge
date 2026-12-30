"use client";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import Link from "next/link";
import { useState, type FormEvent } from "react";
import { inr } from "@data/constants/format";
import { pay } from "@data/services/checkout";
import type { Member, RegistrationState } from "@data/services/registration";
import { get, send, type User } from "@data/services/session";
import { ErrorState, LoadingState } from "@ui/components/common/States";
import { LineField } from "@ui/components/forms/LineField";
import { fieldErrors, type Errors } from "@ui/components/forms/useSubmit";
import { RequireUser } from "@ui/layouts/RequireUser";

const STEPS = ["Team details", "Team members", "Domain & interests", "Review & payment", "Confirmation"];
const YEARS = ["1st year", "2nd year", "3rd year", "4th year", "Postgraduate", "Other"];
const blank = (): Member => ({ full_name: "", email: "", phone: "", college: "", course: "", year: "3rd year" });

function MemberFields({ value, onChange, errors, prefix, email }: { value: Member; onChange: (m: Member) => void; errors: Errors; prefix: string; email?: boolean }) {
  const bind = (k: keyof Member) => ({
    value: String(value[k] ?? ""), error: errors[`${prefix}.${k}`],
    onChange: (e: { target: { value: string } }) => onChange({ ...value, [k]: e.target.value }),
  });
  return (
    <>
      <div className="fx-grid3">
        <LineField label="Full name" {...bind("full_name")} />
        {email ? <LineField label="Email address" type="email" {...bind("email")} /> : <LineField label="Email address" value={value.email} readOnly />}
        <LineField label="Phone number" type="tel" {...bind("phone")} />
        <LineField label="College / institution" {...bind("college")} />
        <LineField label="Course / department" {...bind("course")} />
        <div className="fx-field"><label>Year of study</label><span className="fx-input">
          <select aria-label="Year of study" value={value.year} onChange={(e) => onChange({ ...value, year: e.target.value })}>{YEARS.map((y) => <option key={y}>{y}</option>)}</select>
        </span></div>
      </div>
    </>
  );
}

function Wizard({ user, data, onDiscard }: { user: User; data: RegistrationState; onDiscard: () => void }) {
  const client = useQueryClient();
  const saved = data.team;
  const [step, setStep] = useState(data.status === "confirmed" ? 4 : data.status === "payment_pending" ? 3 : 0);
  const [team, setTeam] = useState({ name: saved?.name ?? "", college: saved?.college ?? "", domain: saved?.domain ?? "", interests: saved?.interests ?? "" });
  const [leader, setLeader] = useState<Member>(saved?.members.find((m) => m.is_leader) ?? { ...blank(), full_name: user.full_name, email: user.email, phone: user.phone });
  const [members, setMembers] = useState<Member[]>(() => {
    const list = saved?.members.filter((m) => !m.is_leader) ?? [];
    return list.length ? list : [blank()];
  });
  const [errors, setErrors] = useState<Errors>({});
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState("");
  const [leaving, setLeaving] = useState(false);
  const size = 1 + members.length;

  const run = async (task: () => Promise<void>) => {
    setBusy(true); setErrors({}); setMessage("");
    try { await task(); } catch (e) {
      const found = fieldErrors(e);
      if (found.form === "Something went wrong. Try again." && e instanceof Error) found.form = e.message;
      setErrors(found);
    } finally { setBusy(false); }
  };
  const save = async (withMembers: boolean) => {
    const { email: _e, is_leader: _l, ...own } = leader;
    void _e; void _l;
    const next = await send<RegistrationState>("/registration", {
      ...team, leader: own,
      members: withMembers ? members.map(({ is_leader, ...m }) => { void is_leader; return m; }) : saved?.members.filter((m) => !m.is_leader) ?? [],
    }, "PUT");
    client.setQueryData(["registration"], next);
  };
  const next = (event: FormEvent) => {
    event.preventDefault();
    run(async () => {
      if (step === 1 && size < data.team_min) throw new Error(`A team needs at least ${data.team_min} members.`);
      await save(step > 0);
      setStep(step + 1);
    });
  };
  const discard = () => run(async () => {
    client.setQueryData(["registration"], await send<RegistrationState>("/registration", undefined, "DELETE"));
    onDiscard();
  });
  const checkout = () => run(async () => {
    const result = await pay();
    await client.invalidateQueries({ queryKey: ["registration"] });
    if (result === "confirmed") setStep(4);
    else setMessage(result === "pending" ? "Payment received by the gateway and awaiting verification. Do not pay again; refresh shortly." : "Payment window closed. No registration has been confirmed.");
  });

  if (!data.is_leader) return <main className="fx-pad"><h1 className="text-headline">You are already in a team</h1><p>Only your team leader can change the registration.</p><Link className="fx-cta fx-auto" href="/participant">Open dashboard <i>→</i></Link></main>;
  if (!data.open && data.status !== "confirmed") return <main className="fx-pad"><h1 className="text-headline">Registration is not open yet</h1><p>Your account is ready. Come back once the organising team opens registration.</p><Link className="fx-cta fx-auto" href="/participant">Open dashboard <i>→</i></Link></main>;

  const amount = data.quote ? data.quote.amount_paise / 100 : 0;
  return (
    <div className="fx-reg">
      <aside>
        <Link href="/" className="fx-logo">FORGE 2027</Link><p className="fx-mono">Edition 01 with Teklozy</p>
        <div className="fx-rule" />
        <p className="fx-mono">[ 01 • Entry portal — team registration</p>
        <h1><span className="fx-mask"><span>Register</span></span><span className="fx-mask"><span>your team.</span></span></h1>
        <ul className="fx-facts"><li>Date: <b>23–24 January 2027</b></li><li>Format: <b>24-hour offline hackathon</b></li><li>Team size: <b>{data.team_min}–{data.team_max} members</b></li><li>Entry fee: <b>{inr(data.fee_inr)} per person</b></li></ul>
        <ol className="fx-steps">{STEPS.map((label, i) => <li key={label} aria-current={i === step ? "step" : undefined} data-done={i < step || undefined}><span>[ 0{i + 1} ]</span><b>{label}</b></li>)}</ol>
        <p className="fx-mono">Team: <b>{team.name || "—"}</b><br />Leader: <b>{user.full_name}</b><br />Fee estimate: <b className="fx-orange">{inr(size * data.fee_inr)} INR</b></p>
      </aside>
      <main key={step} className="fx-step">
        <span className="fx-ghost" aria-hidden="true">0{step + 1}</span>
        {step < 3 && (
          <form onSubmit={next} noValidate>
            <h2>Step 0{step + 1} • {STEPS[step]}</h2>
            {step === 0 && <>
              <div className="fx-grid2">
                <LineField label="Team name" value={team.name} error={errors.name} onChange={(e) => setTeam({ ...team, name: e.target.value })} />
                <LineField label="College / institution" value={team.college} error={errors.college} onChange={(e) => setTeam({ ...team, college: e.target.value })} />
              </div>
              <fieldset className="fx-member"><legend>Member 01 • Team leader</legend><MemberFields value={leader} onChange={setLeader} errors={errors} prefix="leader" /></fieldset>
            </>}
            {step === 1 && <>
              <p>Add between {data.team_min - 1} and {data.team_max - 1} additional members.</p>
              <p className="fx-chip">Team composition: {size} / {data.team_max} members{size >= data.team_min ? " — eligible to proceed" : ""}</p>
              {members.map((m, i) => (
                <fieldset className="fx-member" key={i}><legend>Member 0{i + 2} • Team member</legend>
                  <MemberFields value={m} email errors={errors} prefix={`members.${i}`} onChange={(v) => setMembers(members.map((x, j) => (j === i ? v : x)))} />
                  {members.length > 1 && <button type="button" className="fx-btn" onClick={() => setMembers(members.filter((_, j) => j !== i))}>Remove member</button>}
                </fieldset>
              ))}
              {size < data.team_max && <button type="button" className="fx-btn" onClick={() => setMembers([...members, blank()])}>+ Add team member ({size + 1} of {data.team_max})</button>}
            </>}
            {step === 2 && <>
              <LineField label="Problem domain (optional)" value={team.domain} onChange={(e) => setTeam({ ...team, domain: e.target.value })} />
              <LineField label="Interests and skills (optional)" value={team.interests} onChange={(e) => setTeam({ ...team, interests: e.target.value })} />
            </>}
            {(errors.form || errors.members) && <p role="alert" className="fx-error">{errors.form ?? errors.members}</p>}
            <div className="fx-stepbar">
              {step > 0 ? <button type="button" className="fx-btn" onClick={() => setStep(step - 1)}>← Back</button> : <span />}
              <button className="fx-cta fx-auto" disabled={busy}>{busy ? "Saving…" : `Continue to step 0${step + 2}`} <i>→</i></button>
            </div>
          </form>
        )}
        {step === 3 && (
          <div>
            <h2>Step 04 • Secure payment breakdown</h2>
            <dl className="fx-summary"><div><dt>Team</dt><dd>{saved?.name}</dd></div><div><dt>Participants</dt><dd>{saved?.members.map((m) => `${m.full_name} (${m.email})`).join(", ")}</dd></div><div><dt>Team size</dt><dd>{data.quote?.size} members</dd></div><div><dt>Fee per person</dt><dd>{inr(data.fee_inr)}</dd></div></dl>
            <div className="fx-total"><p className="fx-mono">Total payable amount</p><strong>{inr(amount)}</strong><p className="fx-mono">Status: {data.status === "payment_pending" ? "Pending verification" : "Not paid"}</p></div>
            {!data.payments_available && <p role="alert" className="fx-pending">Online payment is not available yet. Your team is saved.</p>}
            {(errors.form || errors.members) && <p role="alert" className="fx-error">{errors.form ?? errors.members}</p>}
            {message && <p role="status" className="fx-pending">{message}</p>}
            <button className="fx-cta" onClick={checkout} disabled={busy || !data.payments_available}>{busy ? "Please wait…" : `Proceed to pay ${inr(amount)} INR`} <i>→</i></button>
            <div className="fx-stepbar"><button className="fx-btn" onClick={() => setStep(1)}>← Edit team details</button><button className="fx-btn" onClick={() => client.invalidateQueries({ queryKey: ["registration"] })}>Refresh status</button></div>
          </div>
        )}
        {step < 4 && saved && data.status !== "confirmed" && data.status !== "cancelled" && (
          <div className="fx-stepbar">
            {leaving ? <>
              <span>Delete team {saved.name}? Its details are removed and everyone can join another team.</span>
              <button type="button" className="fx-btn" onClick={() => setLeaving(false)}>Keep team</button>
              <button type="button" className="fx-btn" disabled={busy} onClick={discard}>Yes, delete it</button>
            </> : <button type="button" className="fx-btn" onClick={() => setLeaving(true)}>Delete this team</button>}
          </div>
        )}
        {step === 4 && data.status === "confirmed" && (
          <div>
            <h2>Registration confirmed</h2>
            <p>Team <b>{data.team?.name}</b> • ID <b>{data.team?.code}</b></p>
            <p>Each member receives an activation link by email to set their own password.</p>
            <Link className="fx-cta fx-auto" href="/participant/pass">View your pass <i>→</i></Link>
          </div>
        )}
        {step === 4 && data.status !== "confirmed" && <LoadingState label="Checking payment" />}
      </main>
    </div>
  );
}

function Loader({ user }: { user: User }) {
  const [round, setRound] = useState(0); // a new key restarts the form empty
  const query = useQuery({ queryKey: ["registration"], queryFn: () => get<RegistrationState>("/registration"), refetchInterval: (q) => (q.state.data?.status === "payment_pending" ? 15000 : false) });
  if (query.isError) return <ErrorState title="Could not load registration" message={query.error.message} />;
  if (!query.data) return <div className="fx-pad"><LoadingState /></div>;
  return <Wizard key={round} user={user} data={query.data} onDiscard={() => setRound(round + 1)} />;
}

export function Register() {
  return <RequireUser>{(user) => <Loader user={user} />}</RequireUser>;
}
