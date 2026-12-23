import type { Metadata } from "next";

export const metadata: Metadata = { title: "Sign in", robots: { index: false } };
export { Login as default } from "@ui/pages/auth/Login";
