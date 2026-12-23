"""Controlled creation of staff accounts. There is no public administrator sign-up."""
import getpass

from django.contrib.auth.password_validation import validate_password
from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from apps.audit.services import record
from apps.authentication.models import Role, User


class Command(BaseCommand):
    help = "Create a staff account. Prompts for the password."

    def add_arguments(self, parser):
        parser.add_argument("email")
        parser.add_argument("--role", default=Role.SUPER_ADMIN, choices=[r for r in Role.values if r != Role.PARTICIPANT])
        parser.add_argument("--name", default="")

    def handle(self, *args, email, role, name, **kwargs):
        if User.objects.filter(email__iexact=email).exists():
            raise CommandError("That email already has an account.")
        password = getpass.getpass("Password (12+ characters): ")
        if password != getpass.getpass("Repeat password: "):
            raise CommandError("Passwords do not match.")
        if len(password) < 12:
            raise CommandError("Staff passwords need at least 12 characters.")
        validate_password(password)
        user = User.objects.create_user(email, password, role=role, full_name=name, email_verified_at=timezone.now())
        record("staff.created", actor=user, target=user.id, role=role, via="command")
        self.stdout.write("Created. MFA enrolment is required at first sign-in.")
