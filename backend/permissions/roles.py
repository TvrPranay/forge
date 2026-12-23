"""Explicit capability list per role. This is the single source of truth for authorisation."""
from apps.authentication.models import Role

ALL = frozenset({
    "staff.manage", "audit.view", "dashboard.view", "settings.manage", "content.manage", "schedule.manage",
    "sponsors.manage", "gallery.manage", "announcements.manage", "enquiries.view", "support.manage",
    "participants.view", "participants.manage", "teams.view", "teams.manage", "registrations.view",
    "payments.view", "payments.reconcile", "submissions.view", "submissions.manage",
    "evaluation.view", "evaluation.manage", "evaluation.approve", "evaluation.score", "exports.run",
    "checkin.manage",
})

CAPABILITIES = {
    Role.SUPER_ADMIN: ALL - {"evaluation.score"},
    Role.ADMINISTRATOR: ALL - {"staff.manage", "evaluation.score"},
    Role.REGISTRATION_MANAGER: frozenset({
        "dashboard.view", "participants.view", "participants.manage", "teams.view", "teams.manage",
        "registrations.view", "payments.view", "payments.reconcile", "support.manage", "exports.run", "checkin.manage",
    }),
    Role.EVENT_MANAGER: frozenset({
        "dashboard.view", "settings.manage", "content.manage", "schedule.manage", "announcements.manage",
        "gallery.manage", "sponsors.manage", "enquiries.view", "checkin.manage",
    }),
    Role.SUBMISSION_MANAGER: frozenset({
        "dashboard.view", "teams.view", "submissions.view", "submissions.manage", "exports.run",
    }),
    Role.EVALUATION_MANAGER: frozenset({
        "dashboard.view", "teams.view", "submissions.view", "evaluation.view", "evaluation.manage",
        "evaluation.approve", "exports.run",
    }),
    Role.JUDGE: frozenset({"evaluation.score"}),
    Role.PARTICIPANT: frozenset({"participant.portal"}),
}

# Never grantable as a one-off: only the role carries these.
NOT_GRANTABLE = {"staff.manage", "evaluation.score", "participant.portal"}


def capabilities(user):
    base = CAPABILITIES.get(user.role, frozenset())
    if user.role in (Role.PARTICIPANT, Role.JUDGE):
        return base
    extra = set(user.extra_permissions or []) & (ALL - NOT_GRANTABLE)
    return frozenset((base | extra) - set(user.denied_permissions or []))
