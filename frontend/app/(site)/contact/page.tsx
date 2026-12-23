import type { Metadata } from "next";
import { loadSite, type Search } from "@ui/pages/public/load";
import { Contact } from "@ui/pages/public/views";

const title = "Contact";
const description = "Sponsorship, stall and general enquiries.";
export const metadata: Metadata = { title, description, alternates: { canonical: "/contact" }, openGraph: { title, description, url: "/contact" } };

export default async function Page(props: Search) {
  return <Contact site={await loadSite(props)} />;
}
