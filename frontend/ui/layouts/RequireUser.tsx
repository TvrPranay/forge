"use client";
import { usePathname, useRouter } from "next/navigation";
import { useEffect, type ReactNode } from "react";
import { useUser, type User } from "@data/services/session";
import { ErrorState, LoadingState } from "@ui/components/common/States";

/** Convenience redirect only. Every protected API checks permissions on the server. */
export function RequireUser({ staff = false, judge = false, children }: { staff?: boolean; judge?: boolean; children: (user: User) => ReactNode }) {
  const { data: user, isPending, isError, refetch } = useUser();
  const router = useRouter();
  const path = usePathname();
  const wrongDesk = !!user && staff && user.mfa && user.role !== "participant" && (user.role === "judge") !== judge;
  const allowed = !!user && (staff ? user.role !== "participant" && user.mfa && !wrongDesk : user.role === "participant");
  useEffect(() => {
    if (isPending || isError || allowed) return;
    if (wrongDesk) router.replace(judge ? "/admin" : "/judge");
    else router.replace(`${staff ? (judge ? "/judge/login" : "/admin/login") : "/login"}?next=${encodeURIComponent(path)}`);
  }, [isPending, isError, allowed, wrongDesk, router, path, staff, judge]);
  if (isError) return <div className="fx-pad"><ErrorState title="Cannot reach the server" message="Check your connection." action={<button className="fx-btn" onClick={() => refetch()}>Retry</button>} /></div>;
  if (!allowed) return <div className="fx-pad"><LoadingState /></div>;
  return <>{children(user)}</>;
}
