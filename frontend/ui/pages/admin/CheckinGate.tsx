"use client";
import Link from "next/link";
import { useEffect } from "react";
import { EmptyState } from "@ui/components/common/States";
import { RequireUser } from "@ui/layouts/RequireUser";
import { capturePassToken, CheckinDesk } from "./Checkin";

/** Phone-sized check-in screen that a scanned pass opens. */
export function CheckinGate() {
  // Saves the scanned token before the (asynchronous) session check can redirect to sign-in.
  useEffect(() => capturePassToken(), []);
  return (
    <RequireUser staff>
      {(user) => (
        <main>
          <div className="fx-phead"><p className="fx-mono">FORGE 2027 {"//"} <Link href="/admin">Admin</Link></p><h1>Check-in</h1></div>
          {user.capabilities.includes("checkin.manage") ? <CheckinDesk /> : <div className="fx-pad"><EmptyState title="Your role cannot check participants in" /></div>}
        </main>
      )}
    </RequireUser>
  );
}
