import type { Metadata } from "next";
import { loadSite, type Search } from "@ui/pages/public/load";
import { GalleryView } from "@ui/pages/public/views";

const title = "Gallery";
const description = "Photos and videos from FORGE.";
export const metadata: Metadata = { title, description, alternates: { canonical: "/gallery" }, openGraph: { title, description, url: "/gallery" } };

export default async function Page(props: Search) {
  return <GalleryView site={await loadSite(props)} />;
}
