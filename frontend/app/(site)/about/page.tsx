import type { Metadata } from "next";
import { loadPage, type Search } from "@ui/pages/public/load";
import { About } from "@ui/pages/public/views";

export const metadata: Metadata = { title: "About", description: "Purpose, teams, registration, format and rules of FORGE 2027.", alternates: { canonical: "/about" } };
const TOPICS = ["about", "eligibility", "team-formation", "registration", "format", "what-to-bring", "rules", "submission", "judging"];
const NAMES: Record<string, string> = { eligibility: "Who can participate", "what-to-bring": "What to bring", rules: "Rules and guidelines", submission: "Project submission", judging: "Judging process" };

export default async function Page(props: Search) {
  const pages = await Promise.all(TOPICS.map(async (slug) => (await loadPage(slug, props)) ?? (NAMES[slug] ? { title: NAMES[slug], body: "" } : null)));
  return <About pages={pages} />;
}
