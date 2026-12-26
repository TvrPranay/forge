"""Provision the first Super Administrator. Safe to run again: it never creates a second one."""
from django.conf import settings
from django.contrib.auth.tokens import default_token_generator
from django.core.management.base import BaseCommand, CommandError
from django.core.validators import validate_email
from django.db import transaction
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode

from apps.audit.services import record
from apps.authentication import services
from apps.authentication.models import Role, User


class Command(BaseCommand):
    help = "Create the first Super Administrator and issue a one-time activation link. No password is generated."

    def add_arguments(self, parser):
        parser.add_argument("email")
        parser.add_argument("--name", default="")
        parser.add_argument("--print-link", action="store_true",
                            help="Show the one-time link in this terminal instead of emailing it.")

    def handle(self, *args, email, name, print_link, **kwargs):
        email = email.strip().lower()
        validate_email(email)
        with transaction.atomic():
            existing = User.objects.select_for_update().filter(role=Role.SUPER_ADMIN, is_active=True)
            user = next((u for u in existing if u.email == email), None)
            if existing and not user:
                raise CommandError("A Super Administrator already exists. Use that account to invite others.")
            if user and user.has_usable_password():
                self.stdout.write("That Super Administrator is already activated. Nothing changed.")
                return
            if not user:
                if User.objects.filter(email=email).exists():
                    raise CommandError("That email belongs to another account.")
                user = User.objects.create_user(email, None, role=Role.SUPER_ADMIN, full_name=name)
                record("staff.created", actor=user, target=user.id, role=user.role, via="bootstrap")
            if print_link:
                uid = urlsafe_base64_encode(force_bytes(user.pk))
                token = default_token_generator.make_token(user)
                self.stdout.write("One-time activation link (valid for one hour, do not share or log it):")
                self.stdout.write(f"{settings.FRONTEND_URL}/activate?uid={uid}&token={token}")
            else:
                services.send_password_link(user, services.Action.ACTIVATE, "staff_invite", "Activate your FORGE administrator account",
                                            "Set your password, then sign in to enrol an authenticator app.")
                self.stdout.write(f"Activation link sent to {email}. It is valid for one hour.")
