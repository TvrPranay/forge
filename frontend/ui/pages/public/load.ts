import { cookies } from "next/headers";
import { getPage, getSite } from "@data/services/publicContent";

export type Search = { searchParams: Promise<{ preview?: string }> };
export const preview = async ({ searchParams }: Search) =>
  (await searchParams).preview ? { cookie: (await cookies()).toString() } : undefined;
export const loadSite = async (props: Search) => getSite(await preview(props));
export const loadPage = async (slug: string, props: Search) => getPage(slug, await preview(props));
