import type { Metadata } from "next";
import { loadSite, type Search } from "@ui/pages/public/load";
import { Schedule } from "@ui/pages/public/views";

const title = "Schedule";
const description = "Day 1 and Day 2 of FORGE 2027.";
export const metadata: Metadata = { title, description, alternates: { canonical: "/schedule" }, openGraph: { title, description, url: "/schedule" } };

export default async function Page(props: Search) {
  return <Schedule site={await loadSite(props)} />;
}
