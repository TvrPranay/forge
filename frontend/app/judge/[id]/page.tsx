import type { Metadata } from "next";

export const metadata: Metadata = { title: "Project review", robots: { index: false } };
export { JudgeReview as default } from "@ui/pages/judge/Judge";
