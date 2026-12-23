import type { MetadataRoute } from "next";

export default function sitemap(): MetadataRoute.Sitemap {
  const base = process.env.SITE_URL ?? "http://localhost:3000";
  return ["", "/about", "/schedule", "/prizes", "/experience", "/sponsors", "/startups", "/gallery", "/faq", "/contact"].map((p) => ({ url: `${base}${p}` }));
}
