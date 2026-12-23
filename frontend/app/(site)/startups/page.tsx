import type { Metadata } from "next";
import { loadSite, type Search } from "@ui/pages/public/load";
import { Startups } from "@ui/pages/public/views";

const title = "Startups and industry";
const description = "Startups and industry representatives at FORGE 2027.";
export const metadata: Metadata = { title, description, alternates: { canonical: "/startups" }, openGraph: { title, description, url: "/startups" } };

export default async function Page(props: Search) {
  return <Startups site={await loadSite(props)} />;
}
