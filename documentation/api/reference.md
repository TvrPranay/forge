# API reference (generated from the route table)
Base path `/api/v1`. Envelope: `{data, meta}` or `{error:{code,message,details,request_id}}`.
Writes need the CSRF token from `GET /auth/csrf`. Staff permissions count only after all three sign-in layers.

| Path | Methods | Permission / protection |
|---|---|---|
| `/health/live` | GET | public or own session |
| `/health/ready` | GET | public or own session |
| `/auth/csrf` | GET | public or own session |
| `/auth/signup` | POST | public or own session |
| `/auth/verify-email` | POST | public or own session |
| `/auth/verify-email/resend` | POST | public or own session |
| `/auth/login` | POST | public or own session |
| `/auth/staff/login` | POST | public or own session |
| `/auth/staff/mfa/enrol` | POST | public or own session |
| `/auth/staff/mfa/verify` | POST | public or own session |
| `/auth/staff/email/resend` | POST | public or own session |
| `/auth/staff/email/verify` | POST | public or own session |
| `/auth/password/forgot` | POST | public or own session |
| `/auth/password/reset` | POST | public or own session |
| `/auth/password/change` | POST | public or own session |
| `/auth/logout` | POST | public or own session |
| `/auth/logout-all` | POST | public or own session |
| `/auth/deactivate` | POST | public or own session |
| `/auth/me` | GET, PATCH | public or own session |
| `/registration` | GET, PUT, DELETE (leader gives up an unconfirmed team) | participant session |
| `/registration/checkout` | POST | participant session |
| `/payments/verify` | POST | participant session |
| `/payments/webhook` | POST | Razorpay HMAC signature |
| `/payments/receipt` | GET | participant session |
| `/participant/dashboard` | GET | participant session |
| `/participant/members/<uuid:pk>` | PATCH | participant session |
| `/participant/pass` | GET | participant session |
| `/participant/notifications/read` | POST | participant session |
| `/participant/tickets` | GET, POST | participant session |
| `/participant/workspace` | GET | participant session |
| `/participant/project` | PUT | participant session |
| `/participant/project/submit` | POST | participant session |
| `/participant/project/files` | POST | participant session |
| `/files/<uuid:pk>` | GET, DELETE | team member, or assigned judge / organiser for submitted files |
| `/manage/checkin` | GET | checkin.manage |
| `/manage/checkin/lookup` | POST | checkin.manage |
| `/manage/checkin/<uuid:pk>` | POST | checkin.manage |
| `/manage/checkin/<uuid:pk>/undo` | POST | checkin.manage |
| `/manage/dashboard` | GET | dashboard.view |
| `/manage/directory/<slug:kind>` | GET | dashboard.view |
| `/manage/directory/<slug:kind>/<uuid:pk>` | GET, PATCH | dashboard.view |
| `/manage/export/<slug:kind>` | GET | dashboard.view |
| `/manage/payments/<uuid:pk>/reconcile` | POST | payments.reconcile |
| `/manage/upload` | POST | depends on the resource |
| `/public/media/<str:name>` | GET | public or own session |
| `/judge/dashboard` | GET | evaluation.score |
| `/judge/assignments/<uuid:pk>` | GET, PUT | evaluation.score |
| `/manage/evaluation/<uuid:pk>` | GET | evaluation.view |
| `/manage/evaluation/<uuid:pk>/<slug:action>` | POST | depends on the record or action |
| `/manage/projects/<uuid:pk>/review` | POST | submissions.manage |
| `/internal/ai/callback` | POST | service token and signature; not reachable from the public site |
| `/internal/ai/jobs/<uuid:job_id>/files/<uuid:pk>` | GET | service token and signature; not reachable from the public site |
| `/manage/staff` | GET, POST | staff.manage |
| `/manage/accounts/<uuid:pk>` | PATCH | depends on the record or action |
| `/manage/audit` | GET | audit.view |
| `/manage/<slug:resource>` | GET, POST | depends on the record or action |
| `/manage/<slug:resource>/<uuid:pk>` | PATCH, DELETE | depends on the record or action |
| `/public/site` | GET | public or own session |
| `/public/pages/<slug:slug>` | GET | public or own session |
| `/public/enquiries` | POST | public or own session |

`/manage/<resource>` covers: settings, pages, faqs, experiences, showcase, schedule, sponsors, albums, media, announcements, rounds, criteria, registrations, support, enquiries.
Directories (`/manage/directory/<kind>`, `/manage/export/<kind>`): participants, teams, payments, submissions, evaluations, activity.
