from django.contrib.auth.base_user import AbstractBaseUser, BaseUserManager
from django.db import models
from django.db.models.functions import Lower
from django.utils import timezone
from django.utils.crypto import salted_hmac

from common.models import BaseModel


class Role(models.TextChoices):
    SUPER_ADMIN = "super_admin", "Super Administrator"
    ADMINISTRATOR = "administrator", "Administrator"
    REGISTRATION_MANAGER = "registration_manager", "Registration Manager"
    EVENT_MANAGER = "event_manager", "Event Manager"
    SUBMISSION_MANAGER = "submission_manager", "Submission Manager"
    EVALUATION_MANAGER = "evaluation_manager", "Evaluation Manager"
    JUDGE = "judge", "Judge"
    PARTICIPANT = "participant", "Participant"


class UserManager(BaseUserManager):
    def create_user(self, email, password=None, **extra):
        if not email:
            raise ValueError("Email is required")
        user = self.model(email=email.strip().lower(), **extra)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password, **extra):
        extra.setdefault("email_verified_at", timezone.now())
        return self.create_user(email, password, role=Role.SUPER_ADMIN, **extra)


class User(AbstractBaseUser, BaseModel):
    """One account per person. Roles map to capabilities in permissions/roles.py."""

    email = models.EmailField(unique=True)
    full_name = models.CharField(max_length=120, blank=True)
    phone = models.CharField(max_length=16, blank=True)
    role = models.CharField(max_length=24, choices=Role.choices, default=Role.PARTICIPANT)
    is_active = models.BooleanField(default=True)
    email_verified_at = models.DateTimeField(null=True, blank=True)
    session_version = models.PositiveIntegerField(default=1)
    mfa_secret = models.TextField(blank=True)  # encrypted at rest
    mfa_enabled = models.BooleanField(default=False)
    mfa_last_step = models.BigIntegerField(default=0)
    mfa_recovery = models.JSONField(default=list, blank=True)  # password-hashed, single use

    # Per-account adjustments to the role's capabilities, set only by a super administrator.
    extra_permissions = models.JSONField(default=list, blank=True)
    denied_permissions = models.JSONField(default=list, blank=True)

    objects = UserManager()
    USERNAME_FIELD = "email"
    REQUIRED_FIELDS: list[str] = []

    class Meta:
        db_table = "auth_user_account"
        constraints = [models.UniqueConstraint(Lower("email"), name="uq_user_email_ci")]

    @property
    def is_staff_member(self):
        return self.role != Role.PARTICIPANT

    def get_session_auth_hash(self):
        # Bumping session_version or changing the password ends every existing session.
        value = f"{self.password}:{self.session_version}"
        return salted_hmac("forge.session", value, algorithm="sha256").hexdigest()

    def revoke_sessions(self):
        self.session_version += 1
        self.save(update_fields=["session_version", "updated_at"])

    def __str__(self):
        return str(self.id)


class EmailChallenge(BaseModel):
    """Third staff sign-in layer. Only a hash of the emailed code is stored."""

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="+")
    code_hash = models.CharField(max_length=128)
    expires_at = models.DateTimeField()
    sent_at = models.DateTimeField()
    sends = models.PositiveSmallIntegerField(default=1)
    attempts = models.PositiveSmallIntegerField(default=0)
    consumed_at = models.DateTimeField(null=True, blank=True)
