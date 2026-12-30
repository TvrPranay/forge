# How we build and change FORGE
A short development cycle for a small team. Conventions: `conventions.md`. Design rules: `../architecture/system-design.md`.

| Stage | What to do | Done when |
|---|---|---|
| 1. Requirement | Write who needs what and why, plus what must never happen | Someone else can read it and agree |
| 2. Design | Find the owning app. Ask the five questions below | Any new pattern or dependency is explained in the pull request |
| 3. Build | Branch from `main`: `feature/...` or `fix/...`. Small commits | Views are thin, rules are in services |
| 4. Test | Test the rule, the refusal, and two people at once if it can happen | A bug fix has a test that failed before it |
| 5. Review | Open a pull request; the checks run by themselves | Checks pass and another person approves |
| 6. Release | Migrate on a copy first, then release | You know how to go back |
| 7. Operate | Watch errors, slow requests and the email backlog | Problems become stage 1 items |

## Five design questions
1. What if this request arrives twice?
2. What if two people do this at the same moment?
3. What if Redis, email or the AI service is down?
4. Who is allowed to do this, and is it in the audit log?
5. Which rule belongs in the database as a constraint?

## Adding common things
| To add | Change |
|---|---|
| A record organisers manage | one `Managed` entry in `api/v1/manage.py` |
| An admin list with search and export | one row function and one `Directory` in `api/v1/directories.py` |
| An announcement audience | a choice on the model and a class in `announcements/audiences.py` |
| An email with a new link | an `Action` and a function marked `@link_for` |
| A background job | `tasks.py` in the owning app; `tasks/` only if it combines apps |

## Migrations
Never edit one that has been applied. Before adding a constraint to a database with data, check for rows that break it:
the migration stops if it finds one. Add a column first, use it in the next release, remove the old one after that.

## Freeze before the event
- One week before: only fixes. Rehearse registration, submission, judging and check-in from start to finish.
- Two days before: no migrations.
- During the event: every change needs two people and a way back. Agree who is on call each shift.
