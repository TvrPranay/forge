import type { Metadata } from "next";
import { notFound } from "next/navigation";
import { loadPage, type Search } from "@ui/pages/public/load";
import { TextPage } from "@ui/pages/public/views";

const TITLES: Record<string, string> = { privacy: "Privacy policy", terms: "Terms and conditions", refunds: "Refund and cancellation policy" };
type Props = Search & { params: Promise<{ slug: string }> };

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  return { title: TITLES[(await params).slug] ?? "Not found" };
}
export default async function Page(props: Props) {
  const { slug } = await props.params;
  const title = TITLES[slug];
  if (!title) notFound();
  return <TextPage page={(await loadPage(slug, props)) ?? { title, body: "" }} />;
}
