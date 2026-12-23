# Submissions, administration and evaluation

All paths are under `/api/v1`. Writes need a CSRF token. Permissions are checked server-side (`permissions/roles.py`).

## Teams
| Method | Path | Purpose |
|---|---|---|
| GET | participant/workspace?round= | round, window, lock reason, draft, files, versions |
| PUT | participant/project | save draft `{round, revision, data}`; 409 if a teammate saved first |
| POST | participant/project/submit | create an immutable version `{round}` |
| POST | participant/project/files | multipart `round, kind, file` |
| GET/DELETE | files/{id} | permission-checked download / remove from draft |

## Organisers
| Method | Path | Purpose |
|---|---|---|
| GET | manage/dashboard | live counts |
| GET | manage/directory/{participants,teams,payments,submissions,evaluations,activity} | search, filter, sort, page |
| GET/PATCH | manage/directory/{kind}/{id} | detail; edit participants and teams |
| GET | manage/export/{kind} | audited CSV (formula-safe) |
| GET/POST/PATCH/DELETE | manage/{resource} | settings, content, sponsors, gallery, rounds, criteria … |
| POST | manage/upload | public image/video |
| POST | manage/payments/{id}/reconcile | asks the gateway; never marks paid by hand |
| POST | manage/projects/{id}/review | under_review, changes_requested, accepted, rejected |
| GET | manage/evaluation/{project} | scores, AI reports, history |
| POST | manage/evaluation/{project}/{assign,unassign,reopen,ai,accept-ai,flag,calculate,adjust,approve} | |

## Judges
`GET judge/dashboard`, `GET|PUT judge/assignments/{id}` (own assignments only).

## Scoring
Criterion score / maximum × weight; active weights total 100. Human score = mean of all assigned judges.
Official = 0.20 × AI + 0.80 × human. A criterion the AI cannot support with a quote found in the material is left
unscored; a manager must accept such a report before it counts. If AI cannot run, only a manual adjustment with a
reason can set a score. Every result needs human approval. Nothing publishes a ranking.

## AI service
Django queues a Celery job → `POST ai-agent/api/v1/evaluations` (bearer token) → the agent downloads only that job's
files → reports to `internal/ai/callback` (HMAC, timestamp, applied once). Internal routes are blocked at the public proxy.
The agent reads public GitHub repositories through the API, never runs submitted code and does not open demo or video links.
Set `AI_AGENT_PROVIDER`, `AI_AGENT_API_KEY`, `AI_AGENT_MODEL`.

## Uploads and known limits
Type allow-list plus content signatures; archive traversal, link, bomb and password checks; random file names outside the
web root; downloads are attachments. **There is no antivirus scanning**: add it before the event, or open downloaded files
with care. Local disk storage: back up the `uploads` volume with the database.
