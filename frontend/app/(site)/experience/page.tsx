import type { Metadata } from "next";
import { loadSite, type Search } from "@ui/pages/public/load";
import { Experience } from "@ui/pages/public/views";

const title = "Beyond the Build";
const description = "Experiences planned around the 24-hour build.";
export const metadata: Metadata = { title, description, alternates: { canonical: "/experience" }, openGraph: { title, description, url: "/experience" } };

export default async function Page(props: Search) {
  return <Experience site={await loadSite(props)} />;
}
