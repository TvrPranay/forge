"use client";
/* eslint-disable @next/next/no-img-element */
import { useQuery } from "@tanstack/react-query";
import { eventDates } from "@data/constants/format";
import type { Pass } from "@data/services/registration";
import { get } from "@data/services/session";
import { EmptyState, LoadingState } from "@ui/components/common/States";

export function ParticipantPass() {
  const { data } = useQuery({ queryKey: ["pass"], queryFn: () => get<{ pass: Pass | null }>("/participant/pass") });
  if (!data) return <div className="fx-pad"><LoadingState /></div>;
  const p = data.pass;
  if (!p) return <div className="fx-pad"><EmptyState title="No pass yet">Your pass is issued after your team&apos;s payment is verified.</EmptyState></div>;
  return (
    <div className="fx-pad">
      <p className="fx-mono">05 {"//"} Entry pass generated • Verified &amp; active</p>
      <h1 className="text-headline">Your digital participant pass</h1>
      <div className="fx-pass">
        <div>
          <h2>FORGE 2027 <small>Edition 01</small></h2><p className="fx-mono">Official participant pass • Powered by Teklozy</p>
          <p className="fx-passno">0{p.position} <span className="fx-orange">{"//"}</span> 0{p.size}</p>
          <p className="fx-mono">Pass ID: <b>#{p.participant_id}</b></p>
          <h3>{p.name}</h3><p className="fx-mono"><b>Team: {p.team}</b><br />Team ID: #{p.team_code}</p>
          <p className="fx-chip">Role: {p.role}</p>{p.checked_in_at && <p className="fx-chip">Checked in at the venue</p>}<p className="fx-mono">{[p.college, p.course].filter(Boolean).join(" // ")}</p>
        </div>
        <div className="fx-qr">
          <img src={p.qr_image} alt="Your check-in QR code" width={260} height={260} />
          {p.start_date && p.end_date && <h3>{eventDates(p.start_date, p.end_date)}</h3>}
          <p className="fx-mono">24-hour offline hackathon<br />Registration {p.registration} • Paid • Verified</p>
        </div>
      </div>
      <div className="fx-actions">
        <button className="fx-btn" onClick={() => window.print()}>Print / save as PDF</button>
        <a className="fx-btn" href={p.qr_image} download={`forge-pass-${p.participant_id}-qr.png`}>Download QR image</a>
      </div>
    </div>
  );
}
