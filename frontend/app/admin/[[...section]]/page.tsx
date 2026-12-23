import type { Metadata } from "next";

export const metadata: Metadata = { title: "Administration", robots: { index: false } };
export { AdminConsole as default } from "@ui/pages/admin/Console";
