import type { Metadata } from "next";
import { StaffLogin } from "@ui/pages/auth/StaffLogin";

export const metadata: Metadata = { title: "Judge sign in", robots: { index: false } };
export default function Page() {
  return <StaffLogin title={["Judge's", "desk."]} />;
}
