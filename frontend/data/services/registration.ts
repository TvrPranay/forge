export type Member = { full_name: string; email: string; phone: string; college: string; course: string; year: string; is_leader?: boolean };
export type RegistrationState = {
  open: boolean; fee_inr: number; team_min: number; team_max: number; payments_available: boolean;
  status: "draft" | "payment_pending" | "confirmed" | "cancelled" | null; is_leader: boolean;
  team: null | { name: string; code: string | null; college: string; domain: string; interests: string; members: Member[] };
  quote: null | { size: number; fee_paise: number; amount_paise: number };
};
export type Order = { order_id: string; amount_paise: number; currency: string; key_id: string; name: string; email: string; phone: string };
export type Dashboard = {
  name: string; registration: RegistrationState["status"]; payment: string | null; is_leader: boolean; pass_issued: boolean; event_start: string | null;
  team: null | { name: string; code: string | null; members: (Omit<Member, "email" | "phone"> & { id: string; public_id: string | null; email: string | null })[] };
  announcements: { id: string; title: string; body: string; created_at: string }[];
  schedule: { id: string; day: string; starts_at: string | null; ends_at: string | null; title: string; location: string }[];
  notifications: { id: string; title: string; body: string; created_at: string; read_at: string | null }[];
};
export type Pass = {
  name: string; participant_id: string; team: string; team_code: string; registration: string; role: string; position: number; size: number;
  college: string; course: string; qr_image: string; checked_in_at: string | null; start_date: string | null; end_date: string | null;
};
export type Receipt = { number: string; status: string; amount_paise: number; fee_paise: number; paid_at: string; reference: string; team: string; team_code: string; transaction: string; participants: number };
