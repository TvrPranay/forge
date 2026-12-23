import type { Metadata } from "next";
import { loadSite, type Search } from "@ui/pages/public/load";
import { Prizes } from "@ui/pages/public/views";

const title = "Prizes";
const description = "Winner prizes for FORGE 2027.";
export const metadata: Metadata = { title, description, alternates: { canonical: "/prizes" }, openGraph: { title, description, url: "/prizes" } };

export default async function Page(props: Search) {
  return <Prizes site={await loadSite(props)} />;
}
