"use client";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { useEffect, useRef, useState } from "react";
import { get, send } from "@data/services/session";
import { when } from "@data/services/workspace";
import { useSubmit } from "@ui/components/forms/useSubmit";

type Person = {
  id: string; participant_id: string; name: string; college: string; course: string; team: string; team_code: string; leader: boolean;
  eligible: boolean; problems: string[]; checked_in_at: string | null; checked_in_by: string | null;
};
type Summary = { eligible: number; checked_in: number; recent: { name: string; participant_id: string; team: string; at: string; by: string }[] };
const KEY = "forge-pass-token";

/** A phone camera opens /checkin#token. Keep it across the staff sign-in redirect, then clear it. */
export function capturePassToken() {
  const token = window.location.hash.slice(1);
  if (!token) return;
  sessionStorage.setItem(KEY, token);
  window.history.replaceState(null, "", window.location.pathname);
}

export function CheckinDesk() {
  const [person, setPerson] = useState<Person>();
  const [done, setDone] = useState("");
  const client = useQueryClient();
  const summary = useQuery({ queryKey: ["checkin"], queryFn: () => get<Summary>("/manage/checkin"), refetchInterval: 15_000 });
  const update = (next: Person) => { setPerson(next); void client.invalidateQueries({ queryKey: ["checkin"] }); };
  const lookup = useSubmit(async (d) => {
    setPerson(undefined); setDone("");
    update(await send<Person>("/manage/checkin/lookup", { participant_id: d.participant_id }));
  });
  const scanned = useSubmit(async () => {
    const token = sessionStorage.getItem(KEY);
    if (!token) return;
    sessionStorage.removeItem(KEY);
    update(await send<Person>("/manage/checkin/lookup", { token }));
  });
  const confirm = useSubmit(async () => {
    update(await send<Person>(`/manage/checkin/${person!.id}`));
    setDone("Check-in recorded.");
  });
  const undo = useSubmit(async (d) => {
    update(await send<Person>(`/manage/checkin/${person!.id}/undo`, { reason: d.reason }));
    setDone("Check-in removed.");
  });
  const ran = useRef(false);
  useEffect(() => {
    capturePassToken();
    if (ran.current) return;
    ran.current = true;
    void scanned.run();
  }, [scanned]);
  const failure = [scanned, lookup, confirm, undo].flatMap((f) => Object.values(f.errors))[0];
  return (
    <section className="fx-pad fx-checkin">
      {summary.data && <p className="fx-mono">{summary.data.checked_in} of {summary.data.eligible} participants checked in</p>}
      <p>Scan a participant&apos;s QR code with the phone camera, or enter the ID printed on the pass.</p>
      <form onSubmit={lookup.onSubmit}>
        <input name="participant_id" aria-label="Participant ID" placeholder="FRG-27-0101-01" autoCapitalize="characters" required />
        <button className="fx-btn" disabled={lookup.busy}>Find participant</button>
      </form>
      {failure && <p role="alert" className="fx-error">{failure}</p>}
      {done && <p role="status">{done}</p>}
      {person && (
        <div className="fx-verdict" data-ok={person.eligible}>
          <p className="fx-mono">{person.checked_in_at ? "Already checked in" : person.eligible ? "Eligible to enter" : "Do not admit"}</p>
          <h2>{person.name}</h2>
          <p className="fx-mono">{person.participant_id} {"//"} {person.team} ({person.team_code}){person.leader ? " // Team leader" : ""}<br />{[person.college, person.course].filter(Boolean).join(" // ")}</p>
          {person.problems.map((p) => <p key={p} className="fx-error">{p}</p>)}
          {person.checked_in_at ? (
            <>
              <p>Checked in {when(person.checked_in_at)} by {person.checked_in_by}.</p>
              <form onSubmit={undo.onSubmit}><input name="reason" aria-label="Reason for undoing" placeholder="Reason for undoing" minLength={5} required /><button className="fx-btn" disabled={undo.busy}>Undo check-in</button></form>
            </>
          ) : person.eligible && (
            <>
              <p>Match the name against a photo ID before confirming.</p>
              <button className="fx-cta" disabled={confirm.busy} onClick={() => confirm.run()}>Confirm check-in <i>→</i></button>
            </>
          )}
        </div>
      )}
      {!!summary.data?.recent.length && <><h3>Latest arrivals</h3><ul className="fx-list">{summary.data.recent.map((r) => <li key={r.participant_id} className="fx-line"><b>{r.name}</b><span>{r.team}</span><em>{when(r.at)}</em></li>)}</ul></>}
    </section>
  );
}
