import type { Metadata } from "next";
import { CheckinGate } from "./CheckinGate";

export const metadata: Metadata = { title: "Check-in", robots: { index: false, follow: false } };

export default function CheckinPage() {
  return <CheckinGate />;
}
