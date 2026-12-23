export type FileRow = { id: string; kind: string; name: string; size: number; uploaded_at?: string };
export type Version = { number: number; status: string; at: string; by: string; data: Record<string, string>; files: FileRow[] };
export type Project = { id: string; state: string; data: Record<string, string>; feedback: string; resubmit_until: string | null; revision: number; updated_at: string; files: FileRow[]; versions: Version[] };
export type Round = { id: string; name: string; description: string; opens_at: string; closes_at: string; window: "upcoming" | "open" | "closed"; required_fields: string[]; required_files: string[]; allowed_types: string[]; max_file_mb: number };
export type Workspace = { team: { name: string; code: string }; server_time: string; rounds: { id: string; name: string; window: string }[]; round: Round | null; project: Project | null; lock_reason: string | null; announcements: { id: string; title: string; body: string }[] };

export const FIELD_LABELS: [string, string, "line" | "area"][] = [
  ["title", "Project title", "line"], ["problem_statement", "Problem statement", "area"], ["description", "Project description", "area"],
  ["solution", "Proposed solution", "area"], ["innovation", "Innovation and uniqueness", "area"], ["tech_stack", "Technology stack", "line"],
  ["github_url", "GitHub repository URL", "line"], ["demo_url", "Live demo URL", "line"], ["video_url", "Demo video URL", "line"],
  ["documentation", "Additional documentation", "area"],
];
export const FILE_KINDS = ["presentation", "documentation", "source", "image", "video", "diagram", "other"];
export const fileSize = (n: number) => (n >= 1048576 ? `${(n / 1048576).toFixed(1)} MB` : `${Math.max(1, Math.round(n / 1024))} KB`);
export const when = (iso?: string | null) => (iso ? new Date(iso).toLocaleString("en-IN", { day: "numeric", month: "short", year: "numeric", hour: "2-digit", minute: "2-digit" }) : "—");
export const label = (v: string) => v.replace(/_/g, " ");
export const fileUrl = (id: string) => `/api/v1/files/${id}`;
