import type { Metadata } from "next";

export const metadata: Metadata = { title: "Create account", robots: { index: false } };
export { Signup as default } from "@ui/pages/auth/Signup";
