import type { Metadata } from "next";
import { SetPassword } from "@ui/pages/auth/Password";

export const metadata: Metadata = { title: "Activate account", robots: { index: false } };
export default function Activate() {
  return <SetPassword activate />;
}
