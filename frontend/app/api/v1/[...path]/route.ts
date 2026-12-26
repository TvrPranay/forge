import { NextRequest, NextResponse } from "next/server";
import { isDemoMode } from "@data/constants/demo";

const SESSION_COOKIE = "forge_demo_session";

const DEMO_PARTICIPANT_EMAIL = "demo@forge2027.in";
const DEMO_PARTICIPANT_PASS = "DemoUser@2027";

const DEMO_ADMIN_EMAIL = "admin@forge2027.in";
const DEMO_ADMIN_PASS = "AdminUser@2027";

const PARTICIPANT_USER = {
  id: "usr-demo-01",
  email: DEMO_PARTICIPANT_EMAIL,
  full_name: "Aarav Sharma",
  phone: "+91 98765 43210",
  role: "participant",
  capabilities: [],
  mfa: false,
  recovery_codes: null,
};

const ADMIN_USER = {
  id: "usr-admin-01",
  email: DEMO_ADMIN_EMAIL,
  full_name: "Priya Nair",
  phone: "+91 99000 11223",
  role: "super_admin",
  capabilities: [
    "dashboard.view",
    "teams.view",
    "participants.view",
    "payments.view",
    "checkin.manage",
    "submissions.view",
    "evaluation.view",
    "settings.manage",
    "schedule.manage",
    "announcements.manage",
    "sponsors.manage",
    "gallery.manage",
    "content.manage",
    "enquiries.view",
    "support.manage",
    "staff.manage",
    "audit.view",
    "exports.run",
  ],
  mfa: true,
  recovery_codes: null,
};

const DEMO_QR =
  "data:image/svg+xml;utf8," +
  encodeURIComponent(
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 120 120"><rect width="120" height="120" fill="#fff"/><path fill="#000" d="M10 10h30v30H10zm8 8v14h14V18zm62-8h30v30H80zm8 8v14h14V18zM10 80h30v30H10zm8 8v14h14V88zm34-70h16v8H52zm0 16h8v16h-8zm16 8h8v8h-8zM48 52h24v16H48zm-38 0h16v8H10zm24 8h8v12h-8zm48-8h28v8H82zm0 16h12v12H82zm18 12h10v28H90v-8h10V80zm-42-4h16v8H58zm-8 16h24v8H50zm0 16h12v12H50zm20 0h16v12H70z"/></svg>'
  );

const PARTICIPANT_DASHBOARD = {
  name: "Aarav Sharma",
  registration: "confirmed",
  payment: "successful",
  is_leader: true,
  pass_issued: true,
  event_start: "2027-01-23",
  team: {
    name: "Apex Builders",
    code: "FRG-042",
    members: [
      { id: "m-1", full_name: "Aarav Sharma", college: "IIIT Hyderabad", course: "B.Tech CSE", year: "3rd Year", is_leader: true, public_id: "FRG27-0101", email: DEMO_PARTICIPANT_EMAIL },
      { id: "m-2", full_name: "Diya Menon", college: "IIIT Hyderabad", course: "B.Tech ECE", year: "3rd Year", is_leader: false, public_id: "FRG27-0102", email: "diya@example.edu" },
      { id: "m-3", full_name: "Rohan Verma", college: "BITS Pilani Hyderabad", course: "B.E. CS", year: "2nd Year", is_leader: false, public_id: "FRG27-0103", email: "rohan@example.edu" },
    ],
  },
  announcements: [
    { id: "a-1", title: "Check-in desk opens at 08:00 IST", body: "Bring a valid college ID and your digital pass QR code.", created_at: "2027-01-20T09:00:00Z" },
    { id: "a-2", title: "Hardware & Cloud credits available", body: "Visit the mentor desk after opening ceremony to claim credits.", created_at: "2027-01-21T12:00:00Z" },
  ],
  schedule: [
    { id: "s-1", day: "2027-01-23", starts_at: "08:00:00", ends_at: "09:30:00", title: "Registration & Check-in", location: "Main Atrium" },
    { id: "s-2", day: "2027-01-23", starts_at: "10:00:00", ends_at: "11:00:00", title: "Opening Ceremony", location: "Auditorium A" },
    { id: "s-3", day: "2027-01-23", starts_at: "11:00:00", ends_at: null, title: "24-Hour Build Begins", location: "Hackathon Hall" },
  ],
  notifications: [
    { id: "n-1", title: "Digital pass issued", body: "Your team passes for Apex Builders (#FRG-042) are ready.", created_at: "2027-01-19T14:30:00Z", read_at: null },
  ],
};

const ADMIN_DASHBOARD = {
  stats: {
    registrations: 48,
    participants: 164,
    teams: 42,
    checked_in: 31,
    amount_inr: 65600,
    payments_successful: 40,
    payments_pending: 2,
    payments_failed: 1,
    submitted_projects: 18,
    pending_reviews: 4,
    pending_evaluations: 6,
    open_tickets: 3,
  },
  active_announcements: 2,
  deadlines: [
    { label: "Round 1 Prototype Submission", at: "2027-01-23T22:00:00+05:30" },
    { label: "Final Code Freeze", at: "2027-01-24T11:00:00+05:30" },
  ],
  activity: [
    { id: 1, at: "2027-01-22T10:15:00Z", action: "payment.verified", user: "Apex Builders (#FRG-042)" },
    { id: 2, at: "2027-01-22T09:42:00Z", action: "submission.received", user: "NeuralPulse (#FRG-019)" },
    { id: 3, at: "2027-01-22T08:30:00Z", action: "checkin.completed", user: "Aarav Sharma" },
  ],
  announcements: [
    { title: "Check-in desk opens at 08:00 IST", audience: "all_participants" },
    { title: "Judge briefing at 09:30 IST", audience: "judges" },
  ],
};

const DIRECTORIES: Record<string, Record<string, unknown>[]> = {
  teams: [
    { id: "t-1", team_code: "FRG-042", name: "Apex Builders", leader: "Aarav Sharma", members: 3, college: "IIIT Hyderabad", project: "GridSense AI", registration: "confirmed", payment: "successful", submission: "submitted" },
    { id: "t-2", team_code: "FRG-019", name: "NeuralPulse", leader: "Karthik Rao", members: 4, college: "NIT Warangal", project: "MedTriage", registration: "confirmed", payment: "successful", submission: "under_review" },
    { id: "t-3", team_code: "FRG-027", name: "ByteCraft", leader: "Sneha Iyer", members: 2, college: "CBIT Hyderabad", project: "CivicFlow", registration: "payment_pending", payment: "pending", submission: "draft" },
  ],
  participants: [
    { id: "p-1", participant_id: "FRG27-0101", name: "Aarav Sharma", email: DEMO_PARTICIPANT_EMAIL, team: "Apex Builders", registration: "confirmed", payment: "successful", account: "active", checked_in: true, registered: "2027-01-15T10:00:00Z" },
    { id: "p-2", participant_id: "FRG27-0102", name: "Diya Menon", email: "diya@example.edu", team: "Apex Builders", registration: "confirmed", payment: "successful", account: "active", checked_in: true, registered: "2027-01-15T10:05:00Z" },
    { id: "p-3", participant_id: "FRG27-0088", name: "Karthik Rao", email: "karthik@example.edu", team: "NeuralPulse", registration: "confirmed", payment: "successful", account: "active", checked_in: false, registered: "2027-01-14T16:20:00Z" },
  ],
  payments: [
    { id: "pay-1", transaction: "pay_demo_98123", order: "order_demo_441", registration_id: "REG-042", team_code: "FRG-042", leader: "Aarav Sharma", amount_inr: 1200, status: "successful", created: "2027-01-15T10:12:00Z" },
    { id: "pay-2", transaction: "pay_demo_98124", order: "order_demo_442", registration_id: "REG-019", team_code: "FRG-019", leader: "Karthik Rao", amount_inr: 1600, status: "successful", created: "2027-01-14T16:30:00Z" },
    { id: "pay-3", transaction: "pay_demo_98125", order: "order_demo_443", registration_id: "REG-027", team_code: "FRG-027", leader: "Sneha Iyer", amount_inr: 800, status: "pending", created: "2027-01-18T11:00:00Z" },
  ],
  submissions: [
    { id: "sub-1", team_code: "FRG-042", team: "Apex Builders", title: "GridSense AI", round: "Round 1", status: "submitted", version: 2, submitted: "2027-01-23T21:10:00Z" },
    { id: "sub-2", team_code: "FRG-019", team: "NeuralPulse", title: "MedTriage", round: "Round 1", status: "under_review", version: 1, submitted: "2027-01-23T20:45:00Z" },
  ],
  evaluations: [
    { id: "ev-1", team_code: "FRG-042", team: "Apex Builders", title: "GridSense AI", judges: "2 / 3", ai_status: "completed", ai_score: 86, human_score: 88, final_score: 87.2, approval: "pending" },
    { id: "ev-2", team_code: "FRG-019", team: "NeuralPulse", title: "MedTriage", judges: "3 / 3", ai_status: "completed", ai_score: 91, human_score: 90, final_score: 90.4, approval: "approved" },
  ],
  activity: [
    { id: "act-1", at: "2027-01-22T10:15:00Z", user: DEMO_ADMIN_EMAIL, role: "super_admin", action: "payment.verified", target: "FRG-042", ip: "127.0.0.1", details: "Demo verification" },
    { id: "act-2", at: "2027-01-22T09:42:00Z", user: DEMO_PARTICIPANT_EMAIL, role: "participant", action: "submission.created", target: "GridSense AI", ip: "127.0.0.1", details: "Round 1 draft" },
  ],
};

const TICKETS = [
  { id: "tk-1", subject: "Hardware power strip request", status: "answered", reply: "Power strips are available at Desk B in the main hall." },
];

const ok = (data: unknown, status = 200) => NextResponse.json({ data }, { status });
const err = (message: string, code = "invalid_credentials", status = 400) =>
  NextResponse.json({ error: { code, message } }, { status });

async function handle(request: NextRequest, { params }: { params: Promise<{ path: string[] }> }) {
  if (process.env.BACKEND_URL) {
    return err("Not found", "not_found", 404);
  }
  // Sample data is opt-in. Without it, a missing setting must fail loudly instead of pretending to save.
  if (!isDemoMode()) {
    return err("This service is not connected yet. Nothing was saved. Please try again later.", "backend_not_configured", 503);
  }

  const { path } = await params;
  const route = "/" + path.join("/");
  const method = request.method.toUpperCase();
  const session = request.cookies.get(SESSION_COOKIE)?.value;

  if (route === "/auth/csrf") return ok({ csrf_token: "demo-csrf-token" });

  if (route === "/auth/me") {
    if (method === "PATCH") {
      return ok(session === "admin" ? ADMIN_USER : PARTICIPANT_USER);
    }
    if (session === "admin") return ok(ADMIN_USER);
    if (session === "participant") return ok(PARTICIPANT_USER);
    return err("Authentication required.", "unauthenticated", 401);
  }

  if (route === "/auth/login" && method === "POST") {
    const body = (await request.json().catch(() => ({}))) as { email?: string; password?: string };
    if (body.email?.trim().toLowerCase() === DEMO_PARTICIPANT_EMAIL && body.password === DEMO_PARTICIPANT_PASS) {
      const res = ok({ ok: true });
      res.cookies.set(SESSION_COOKIE, "participant", { httpOnly: true, path: "/", sameSite: "lax" });
      return res;
    }
    return err("Invalid email or password. Use demo@forge2027.in / DemoUser@2027.", "invalid_credentials", 401);
  }

  if (route === "/auth/staff/login" && method === "POST") {
    const body = (await request.json().catch(() => ({}))) as { email?: string; password?: string };
    if (body.email?.trim().toLowerCase() === DEMO_ADMIN_EMAIL && body.password === DEMO_ADMIN_PASS) {
      return ok({ mfa: "totp" });
    }
    return err("Invalid staff credentials. Use admin@forge2027.in / AdminUser@2027.", "invalid_credentials", 401);
  }

  if (route === "/auth/staff/mfa/verify" && method === "POST") {
    const body = (await request.json().catch(() => ({}))) as { code?: string };
    if (!body.code || body.code.trim().length < 6) return err("Enter any 6-digit demo code (e.g. 123456).", "invalid_code", 400);
    return ok({ mfa: "ok", email: DEMO_ADMIN_EMAIL, recovery_codes: null });
  }

  if (route === "/auth/staff/email/verify" && method === "POST") {
    const body = (await request.json().catch(() => ({}))) as { code?: string };
    if (!body.code || body.code.trim().length < 6) return err("Enter any 6-digit demo code (e.g. 123456).", "invalid_code", 400);
    const res = ok(ADMIN_USER);
    res.cookies.set(SESSION_COOKIE, "admin", { httpOnly: true, path: "/", sameSite: "lax" });
    return res;
  }

  if (route === "/auth/staff/email/resend" && method === "POST") {
    return ok({ message: "Demo mode: enter any 6-digit code (e.g. 123456)." });
  }

  if ((route === "/auth/logout" || route === "/auth/logout-all") && method === "POST") {
    const res = new NextResponse(null, { status: 204 });
    res.cookies.delete(SESSION_COOKIE);
    return res;
  }

  // Participant endpoints
  if (route === "/participant/dashboard") return ok(PARTICIPANT_DASHBOARD);
  if (route === "/participant/pass") {
    return ok({
      name: "Aarav Sharma",
      participant_id: "FRG27-0101",
      team: "Apex Builders",
      team_code: "FRG-042",
      registration: "confirmed",
      role: "Team Leader",
      position: 1,
      size: 3,
      college: "IIIT Hyderabad",
      course: "B.Tech CSE",
      qr_image: DEMO_QR,
      checked_in_at: null,
      start_date: "2027-01-23",
      end_date: "2027-01-24",
    });
  }
  if (route === "/payments/receipt") {
    return ok({
      receipt: {
        number: "RCPT-2027-0042",
        status: "paid",
        amount_paise: 120000,
        fee_paise: 40000,
        paid_at: "2027-01-15T10:12:00Z",
        reference: "REG-042",
        team: "Apex Builders",
        team_code: "FRG-042",
        transaction: "pay_demo_98123",
        participants: 3,
      },
    });
  }
  if (route === "/participant/tickets") {
    if (method === "POST") {
      const body = (await request.json().catch(() => ({}))) as { subject?: string };
      TICKETS.unshift({ id: `tk-${Date.now()}`, subject: body.subject || "New ticket", status: "open", reply: "" });
      return ok({ message: "Ticket submitted." });
    }
    return ok(TICKETS);
  }
  if (route === "/participant/notifications/read") return ok({ ok: true });

  // Admin endpoints
  if (route === "/manage/dashboard") return ok(ADMIN_DASHBOARD);
  if (route.startsWith("/manage/directory/")) {
    const kind = route.replace("/manage/directory/", "");
    const rows = DIRECTORIES[kind] ?? [];
    const q = (request.nextUrl.searchParams.get("q") ?? "").trim().toLowerCase();
    const filtered = q
      ? rows.filter((r) => Object.values(r).some((v) => String(v ?? "").toLowerCase().includes(q)))
      : rows;
    return ok({ rows: filtered, total: filtered.length, page_size: 25 });
  }
  if (route === "/manage/staff") return ok([ADMIN_USER]);

  // Generic demo fallback for other workspace/resource reads or writes
  if (method === "GET") return ok([]);
  return ok({ message: "Saved in demo mode." });
}

export const GET = handle;
export const POST = handle;
export const PATCH = handle;
export const PUT = handle;
export const DELETE = handle;
