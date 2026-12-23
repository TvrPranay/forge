"""Recovery when an authenticator and its recovery codes are lost. Requires server access."""
from django.core.management.base import BaseCommand, CommandError

from apps.audit.services import record
from apps.authentication.models import Role, User


class Command(BaseCommand):
    help = "Remove a staff member's authenticator so they can enrol again. Ends their sessions."

    def add_arguments(self, parser):
        parser.add_argument("email")
        parser.add_argument("--reason", required=True)

    def handle(self, *args, email, reason, **kwargs):
        user = User.objects.filter(email__iexact=email).exclude(role=Role.PARTICIPANT).first()
        if not user:
            raise CommandError("No staff account has that email.")
        user.mfa_enabled, user.mfa_secret, user.mfa_recovery, user.mfa_last_step = False, "", [], 0
        user.session_version += 1
        user.save()
        record("mfa.reset", actor=None, target=user.id, via="command", reason=reason)
        self.stdout.write("Authenticator removed. They enrol again at next sign-in (password and email code still required).")
