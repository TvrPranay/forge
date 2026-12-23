import type { ReactNode } from "react";

/** Public pages arrive in Phase 2; "/" currently redirects to the approved static site. */
export default function PublicLayout({ children }: { children: ReactNode }) {
  return <>{children}</>;
}
