/** Server-side reads of published content. */
import { z } from "zod";

const item = <T extends z.ZodRawShape>(shape: T) => z.array(z.object(shape));
export const siteSchema = z.object({
  settings: z.record(z.string(), z.union([z.string(), z.number(), z.boolean()])),
  pages: item({ slug: z.string(), title: z.string() }),
  schedule: item({ id: z.string(), day: z.string(), starts_at: z.string().nullable(), ends_at: z.string().nullable(), title: z.string(), description: z.string(), location: z.string() }),
  faqs: item({ id: z.string(), category: z.string(), question: z.string(), answer: z.string() }),
  experiences: item({ id: z.string(), title: z.string(), summary: z.string(), is_guaranteed: z.boolean() }),
  sponsors: item({ id: z.string(), name: z.string(), tier: z.string(), description: z.string().default(""), logo_url: z.string(), website: z.string() }),
  showcase: item({ id: z.string(), name: z.string(), description: z.string(), logo_url: z.string(), website: z.string() }),
  gallery: item({ id: z.string(), title: z.string(), event: z.string(), year: z.number(), items: item({ id: z.string(), kind: z.string(), url: z.string(), thumbnail_url: z.string(), caption: z.string() }) }),
});
export type SiteContent = z.infer<typeof siteSchema>;
const pageSchema = z.object({ slug: z.string(), title: z.string(), summary: z.string(), body: z.string(), status: z.string() });

export const backendUrl = () => process.env.BACKEND_URL ?? "http://localhost:8000";

const DEV_FALLBACK_PAGES: Record<string, z.infer<typeof pageSchema>> = {
  about: {
    slug: "about",
    title: "About FORGE",
    summary: "A 24-hour national technology hackathon powered by Teklozy.",
    body: "FORGE 2027 is the first edition of a national technology hackathon powered by Teklozy.\n\n## Purpose\nBring builders together for 24 hours to turn an idea into a working solution.",
    status: "published",
  },
  "team-formation": {
    slug: "team-formation",
    title: "Team formation",
    summary: "Teams have 2 to 5 members.",
    body: "Teams have 2 to 5 members. Every member needs an individual account; team logins are never shared.",
    status: "published",
  },
  registration: {
    slug: "registration",
    title: "Registration process",
    summary: "How to register your team for FORGE 2027.",
    body: "## 1. Create your account\nVerify your email address.\n\n## 2. Add your team\nThe team leader adds every member.\n\n## 3. Pay\nThe fee is charged per participant. A registration is confirmed only after the payment is verified.\n\n## 4. Activate\nEach member receives a link to activate their own account.",
    status: "published",
  },
  format: {
    slug: "format",
    title: "Event format",
    summary: "A 24-hour offline hackathon on 23 and 24 January 2027.",
    body: "A 24-hour offline hackathon on 23 and 24 January 2027.",
    status: "published",
  },
};

const DEV_FALLBACK_SITE: SiteContent = {
  settings: {
    event_name: "FORGE 2027",
    edition: "Edition 01",
    organiser: "Teklozy",
    start_date: "2027-01-23",
    end_date: "2027-01-24",
    format: "24-hour offline hackathon",
    fee_inr: 400,
    team_min: 2,
    team_max: 5,
    prize_first_inr: 25000,
    prize_second_inr: 15000,
    prize_third_inr: 10000,
    registration_open: false,
    city: "Hyderabad",
  },
  pages: Object.values(DEV_FALLBACK_PAGES).map(({ slug, title }) => ({ slug, title })),
  schedule: [],
  faqs: [
    { id: "1", category: "registration", question: "What is FORGE 2027 and when is it?", answer: "A 24-hour offline national hackathon on 23–24 January 2027, powered by Teklozy." },
    { id: "2", category: "registration", question: "What is the registration fee and team size?", answer: "The fee is ₹400 per participant. Teams have 2 to 5 members." },
    { id: "3", category: "registration", question: "When is a registration confirmed?", answer: "Only after the payment has been verified. Each member then receives an account activation link." },
    { id: "4", category: "prizes", question: "What are the prizes?", answer: "First ₹25,000, second ₹15,000 and third ₹10,000: ₹50,000 in total." },
  ],
  experiences: [
    { id: "1", title: "Musical night", summary: "An evening of live music and shared moments.", is_guaranteed: false },
    { id: "2", title: "Campfire", summary: "Spend time with fellow participants and create memories.", is_guaranteed: false },
    { id: "3", title: "Startup connect", summary: "Meet startup teams and founders.", is_guaranteed: false },
    { id: "4", title: "Networking", summary: "Connect with builders, industry professionals and innovators.", is_guaranteed: false },
  ],
  sponsors: [],
  showcase: [],
  gallery: [],
};

async function read<T>(path: string, schema: z.ZodType<T>, preview?: { cookie: string }): Promise<T | null> {
  try {
    const response = await fetch(`${backendUrl()}/api/v1/public${path}${preview ? "?preview=1" : ""}`, {
      cache: "no-store",
      // Server-to-server call on the private network; the header stops production from redirecting it to HTTPS.
      headers: { "x-forwarded-proto": "https", ...(preview && { cookie: preview.cookie }) },
      signal: AbortSignal.timeout(8000),
    });
    if (response.status === 404) return null;
    if (!response.ok) throw new Error(`Content request failed (${response.status})`);
    return schema.parse((await response.json()).data);
  } catch (error) {
    if (!process.env.BACKEND_URL) {
      if (path === "/site") return DEV_FALLBACK_SITE as T;
      if (path.startsWith("/pages/")) return (DEV_FALLBACK_PAGES[path.slice(7)] ?? null) as T | null;
    }
    throw error;
  }
}

export const getSite = async (preview?: { cookie: string }) => (await read("/site", siteSchema, preview))!;
export const getPage = (slug: string, preview?: { cookie: string }) =>
  /^[a-z0-9-]+$/.test(slug) ? read(`/pages/${slug}`, pageSchema, preview) : Promise.resolve(null);
