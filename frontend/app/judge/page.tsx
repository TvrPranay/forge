import type { Metadata } from "next";

export const metadata: Metadata = { title: "Judge portal", robots: { index: false } };
export { JudgeDashboard as default } from "@ui/pages/judge/Judge";
