import type { Metadata } from "next";
import { loadSite, type Search } from "@ui/pages/public/load";
import { Sponsors } from "@ui/pages/public/views";

const title = "Sponsors and partners";
const description = "FORGE 2027 sponsors and partnership opportunities.";
export const metadata: Metadata = { title, description, alternates: { canonical: "/sponsors" }, openGraph: { title, description, url: "/sponsors" } };

export default async function Page(props: Search) {
  return <Sponsors site={await loadSite(props)} />;
}
