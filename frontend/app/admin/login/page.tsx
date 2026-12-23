import type { Metadata } from "next";

export const metadata: Metadata = { title: "Staff sign in", robots: { index: false } };
export { StaffLogin as default } from "@ui/pages/auth/StaffLogin";
