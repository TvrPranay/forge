# Database
PostgreSQL 16. Generated from the Django models; migrations are in `backend/apps/*/migrations/`.
Every table has a UUID id and timestamps unless noted. Django's auth, content type and session tables also exist.

| App | Model | Fields (→ relationship) |
|---|---|---|
| authentication | User | password, last_login, email, full_name, phone, role, is_active, email_verified_at, session_version, mfa_secret, mfa_enabled, mfa_last_step, mfa_recovery, extra_permissions, denied_permissions |
| authentication | EmailChallenge | user → User, code_hash, expires_at, sent_at, sends, attempts, consumed_at |
| participants | Participant | team → Team, user → User, full_name, email, phone, college, course, year, is_leader, public_id, qr_token, checked_in_at, checked_in_by → User |
| teams | Team | name, code, leader → User, college, domain, interests |
| registrations | Registration | team → Team, status, reference, fee_paise, amount_paise, confirmed_at |
| registrations | Counter | name, value |
| payments | Payment | registration → Registration, order_id, payment_id, amount_paise, status, receipt_number, paid_at |
| payments | WebhookEvent | event_id, received_at |
| submissions | SubmissionRound | name, description, opens_at, closes_at, required_fields, required_files, allowed_types, max_file_mb, allow_edits, allow_resubmission, published |
| submissions | Project | team → Team, round → SubmissionRound, data, state, feedback, resubmit_until, revision |
| submissions | ProjectFile | project → Project, kind, name, stored_name, size, sha256, content_type, uploaded_by → User, removed_at |
| submissions | SubmissionVersion | project → Project, number, data, files, status, submitted_by → User |
| evaluation | Criterion | name, description, instructions, max_score, weight, active, order |
| evaluation | Assignment | project → Project, judge → User, due_at |
| evaluation | Evaluation | assignment → Assignment, state, scores, strengths, weaknesses, missing_evidence, rubric, version_number, total, submitted_at |
| evaluation | EvaluationHistory | project → Project, actor → User, event, detail |
| evaluation | AIEvaluation | project → Project, version → SubmissionVersion, rubric, rubric_hash, status, report, score, accepted_by → User, error, attempts, usage, started_at, finished_at |
| evaluation | Result | project → Project, human_score, ai_score, score, calculation, adjusted, approved_by → User, approved_at |
| announcements | Announcement | status, order, title, body, category, priority, audience, team_codes, publish_at, expires_at |
| notifications | Notification | user → User, kind, title, body, action, email_status, email_attempts, email_due_at, read_at, dedupe_key |
| schedules | ScheduleItem | status, order, day, starts_at, ends_at, title, description, location |
| sponsors | Sponsor | status, order, name, tier, logo_url, website, description |
| enquiries | Enquiry | kind, name, email, phone, organisation, message, status |
| gallery | Album | status, order, title, event, year |
| gallery | Media | status, order, album → Album, kind, url, thumbnail_url, caption, category, featured |
| content | EventSetting | key, label, kind, value, confirmed |
| content | Page | status, order, slug, title, summary, body |
| content | Faq | status, order, category, question, answer |
| content | Experience | status, order, title, summary, is_guaranteed |
| content | Showcase | status, order, name, description, logo_url, website |
| support | Ticket | user → User, subject, message, reply, status |
| audit | AuditLog | actor → User, action, target, ip, request_id, metadata |

## Integrity rules enforced in the database or a transaction
Unique team name, team code, participant ID, QR token, payment order; one notification per user per event key;
one assignment per project and judge; one AI report per version and rubric; row locks on payment confirmation,
team numbering, check-in and submission.
