import type { NextRequest } from "next/server";
import { getSite } from "@data/services/publicContent";
import { renderHome } from "@ui/pages/home/render";

export const dynamic = "force-dynamic";

export async function GET(request: NextRequest) {
  const preview = request.nextUrl.searchParams.has("preview") ? { cookie: request.headers.get("cookie") ?? "" } : undefined;
  const headers = { "Content-Type": "text/html; charset=utf-8", "Cache-Control": "no-store" };
  try {
    const site = process.env.SITE_URL ?? "http://localhost:3000";
    return new Response(await renderHome(await getSite(preview), site), { headers });
  } catch (error) {
    console.error("Homepage content unavailable", error);
    return new Response("<!doctype html><title>FORGE 2027</title><h1>FORGE 2027</h1><p>The site is temporarily unavailable. Please try again shortly.</p>", { status: 503, headers });
  }
}
