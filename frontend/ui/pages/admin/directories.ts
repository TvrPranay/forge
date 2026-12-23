import type { Config } from "./Directory";

const payment = ["pending", "successful", "failed", "cancelled", "refunded"];
const registration = ["draft", "payment_pending", "confirmed", "cancelled"];
const submission = ["draft", "submitted", "under_review", "changes_requested", "resubmitted", "accepted", "rejected"];

export const PARTICIPANTS: Config = {
  kind: "participants", label: "Participants",
  columns: [["participant_id", "Participant ID"], ["name", "Name"], ["email", "Email"], ["team", "Team"], ["registration", "Registration"], ["payment", "Payment"], ["account", "Account"], ["checked_in", "Checked in"], ["registered", "Registered"]],
  filters: [{ name: "registration", label: "registration", options: registration }, { name: "payment", label: "payment", options: payment }],
  sorts: [["registered", "Newest"], ["name", "Name"], ["team", "Team"]],
};
export const TEAMS: Config = {
  kind: "teams", label: "Teams",
  columns: [["team_code", "Team ID"], ["name", "Team name"], ["leader", "Leader"], ["members", "Members"], ["college", "College"], ["project", "Project"], ["registration", "Registration"], ["payment", "Payment"], ["submission", "Submission"]],
  filters: [{ name: "registration", label: "registration", options: registration }, { name: "payment", label: "payment", options: payment }, { name: "submission", label: "submission", options: submission }],
  sorts: [["registered", "Newest"], ["name", "Name"], ["code", "Team ID"]],
};
export const PAYMENTS: Config = {
  kind: "payments", label: "Payments",
  columns: [["transaction", "Transaction ID"], ["order", "Gateway order"], ["registration_id", "Registration"], ["team_code", "Team ID"], ["leader", "Participant"], ["amount_inr", "Amount"], ["status", "Status"], ["created", "Created"]],
  filters: [{ name: "status", label: "status", options: payment }],
  sorts: [["created", "Newest"], ["amount", "Amount"]],
};
export const SUBMISSIONS: Config = {
  kind: "submissions", label: "Submissions",
  columns: [["team_code", "Team ID"], ["team", "Team"], ["title", "Project"], ["round", "Round"], ["status", "Status"], ["version", "Version"], ["submitted", "Submitted"]],
  filters: [{ name: "status", label: "status", options: submission }],
  sorts: [["updated", "Recently updated"], ["team", "Team"]],
};
export const EVALUATIONS: Config = {
  kind: "evaluations", label: "Evaluations",
  columns: [["team_code", "Team ID"], ["team", "Team"], ["title", "Project"], ["judges", "Judges done"], ["ai_status", "AI status"], ["ai_score", "AI"], ["human_score", "Human"], ["final_score", "Final"], ["approval", "Approval"]],
  sorts: [["team", "Team"], ["score", "Final score"]],
};
export const ACTIVITY: Config = {
  kind: "activity", label: "Activity",
  columns: [["at", "When"], ["user", "User"], ["role", "Role"], ["action", "Action"], ["target", "Record"], ["ip", "Address"], ["details", "Details"]],
  filters: [{ name: "user", label: "User email" }, { name: "role", label: "role", options: ["super_admin", "administrator", "registration_manager", "event_manager", "submission_manager", "evaluation_manager", "judge", "participant"] },
    { name: "module", label: "module", options: ["auth", "mfa", "account", "staff", "role", "permissions", "content", "submission", "evaluation", "payment", "export", "participant", "team"] },
    { name: "action", label: "Action" }, { name: "from", label: "From", type: "date" }, { name: "to", label: "To", type: "date" }],
  sorts: [["at", "Newest"]],
};
