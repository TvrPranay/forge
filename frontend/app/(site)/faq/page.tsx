import type { Metadata } from "next";
import { loadSite, type Search } from "@ui/pages/public/load";
import { Faq } from "@ui/pages/public/views";

const title = "Information and FAQs";
const description = "Registration, travel, prizes and rules.";
export const metadata: Metadata = { title, description, alternates: { canonical: "/faq" }, openGraph: { title, description, url: "/faq" } };

export default async function Page(props: Search) {
  return <Faq site={await loadSite(props)} />;
}
