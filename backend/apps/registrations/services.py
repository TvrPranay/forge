import secrets

from django.db import IntegrityError, transaction
from django.utils import timezone
from rest_framework import serializers

from apps.audit.services import record
from apps.authentication import services as accounts
from apps.authentication.models import Role, User
from apps.content.services import settings_map
from apps.notifications.services import notify
from apps.participants.models import Participant
from apps.payments.models import Payment
from apps.registrations.models import Counter, Registration
from apps.teams.models import Team
from integrations import razorpay

LOCKED = ("This team is already registered. Contact support to make changes.")


def config():
    data = settings_map()
    required = ("fee_inr", "team_min", "team_max")
    if any(k not in data for k in required):
        raise serializers.ValidationError({"form": ["Registration is not configured yet."]})
    return data


def ensure_open():
    if not config().get("registration_open"):
        raise serializers.ValidationError({"form": ["Registration is not open yet."]})


def team_for(user):
    participation = Participant.objects.select_related("team", "team__registration").filter(user=user).first()
    return participation.team if participation else Team.objects.filter(leader=user).first()


def check_membership(user, team, emails):
    """Nobody may belong to two teams that have reached checkout."""
    if User.objects.filter(email__in=emails).exclude(role=Role.PARTICIPANT).exists():
        raise serializers.ValidationError({"members": ["An organiser account cannot be a team member."]})
    clash = Participant.objects.filter(email__in=emails).exclude(team=team).filter(
        team__registration__status__in=["payment_pending", "confirmed"])
    if clash.exists():
        raise serializers.ValidationError({"members": [f"Already registered in another team: {clash.first().email}"]})
    linked = Participant.objects.filter(user__email__in=emails).exclude(team=team)
    if linked.exists():
        raise serializers.ValidationError({"members": [f"Already part of another team: {linked.first().email}"]})


@transaction.atomic
def save_draft(user, data):
    """The team leader's draft. Replaces the member list; safe to repeat after a refresh."""
    ensure_open()
    team = team_for(user)
    if team and team.leader_id != user.id:
        raise serializers.ValidationError({"form": ["Only the team leader can change the registration."]})
    if team:
        registration = Registration.objects.select_for_update().get(team=team)
        if registration.status == Registration.Status.CONFIRMED:
            raise serializers.ValidationError({"form": [LOCKED]})
        if registration.status == Registration.Status.PAYMENT_PENDING:
            # Editing invalidates the open order. A late payment on it is reported for manual review.
            registration.payments.filter(status=Payment.Status.PENDING).update(status=Payment.Status.CANCELLED)
    members = data.get("members", [])
    emails = [user.email] + [m["email"].lower() for m in members]
    if len(set(emails)) != len(emails):
        raise serializers.ValidationError({"members": ["Every member needs a different email address."]})
    phones = [data["leader"]["phone"]] + [m["phone"] for m in members]
    if len(set(phones)) != len(phones):
        raise serializers.ValidationError({"members": ["Every member needs a different phone number."]})
    if len(emails) > config()["team_max"]:
        raise serializers.ValidationError({"members": [f"A team can have at most {config()['team_max']} members."]})
    check_membership(user, team, emails)
    fields = {k: data[k] for k in ("name", "college", "domain", "interests") if k in data}
    try:
        with transaction.atomic():
            if team:
                Team.objects.filter(pk=team.pk).update(updated_at=timezone.now(), **fields)
                team.refresh_from_db()
            else:
                team = Team.objects.create(leader=user, **fields)
    except IntegrityError:
        raise serializers.ValidationError({"name": ["That team name is taken."]}) from None
    registration, _ = Registration.objects.get_or_create(team=team)
    registration.status = Registration.Status.DRAFT
    registration.save()
    team.members.all().delete()
    Participant.objects.create(team=team, user=user, is_leader=True, email=user.email, **data["leader"])
    for member in members:
        Participant.objects.create(team=team, **{**member, "email": member["email"].lower()})
    return team


def quote(team):
    settings = config()
    size = team.members.count()
    return {"size": size, "fee_paise": settings["fee_inr"] * 100, "amount_paise": size * settings["fee_inr"] * 100,
            "min": settings["team_min"], "max": settings["team_max"]}


@transaction.atomic
def checkout(user):
    """Create (or reuse) a server-side gateway order for the current team."""
    ensure_open()
    team = Team.objects.filter(leader=user).first()
    if not team:
        raise serializers.ValidationError({"form": ["Add your team first."]})
    registration = Registration.objects.select_for_update().get(team=team)
    if registration.status == Registration.Status.CONFIRMED:
        raise serializers.ValidationError({"form": [LOCKED]})
    q = quote(team)
    if not q["min"] <= q["size"] <= q["max"]:
        raise serializers.ValidationError({"members": [f"A team needs {q['min']} to {q['max']} members."]})
    check_membership(user, team, list(team.members.values_list("email", flat=True)))
    payment = registration.payments.filter(status=Payment.Status.PENDING, amount_paise=q["amount_paise"]).first()
    if not payment:
        order = razorpay.create_order(q["amount_paise"], str(registration.id)[:40])
        registration.payments.filter(status=Payment.Status.PENDING).update(status=Payment.Status.CANCELLED)
        payment = Payment.objects.create(registration=registration, order_id=order["id"], amount_paise=q["amount_paise"])
        notify(user, "payment_pending", "FORGE registration received: payment pending",
               f"Team {team.name} is saved. The registration is confirmed only after payment is verified.")
    registration.status = Registration.Status.PAYMENT_PENDING
    registration.fee_paise, registration.amount_paise = q["fee_paise"], q["amount_paise"]
    registration.save()
    return payment


def _next_team_number():
    Counter.objects.get_or_create(name="team")
    counter = Counter.objects.select_for_update().get(name="team")
    counter.value += 1
    counter.save()
    return counter.value


@transaction.atomic
def confirm_payment(order_id, payment_id, amount_paise):
    """Idempotent: browser callback and webhook may both arrive, in any order, more than once."""
    registration_id = Payment.objects.values_list("registration_id", flat=True).get(order_id=order_id)
    registration = Registration.objects.select_for_update().get(pk=registration_id)
    payment = Payment.objects.select_for_update().get(order_id=order_id)
    if payment.status in (Payment.Status.SUCCESSFUL, Payment.Status.REFUNDED):
        return payment
    if amount_paise != payment.amount_paise:
        record("payment.amount_mismatch", target=payment.id, expected=payment.amount_paise, received=amount_paise)
        raise serializers.ValidationError({"form": ["Payment amount does not match. Contact support."]})
    stale = payment.status == Payment.Status.CANCELLED or registration.status == Registration.Status.CONFIRMED
    payment.status, payment.payment_id, payment.paid_at = Payment.Status.SUCCESSFUL, payment_id, timezone.now()
    payment.receipt_number = f"FRG27-R-{payment.id.hex[:10].upper()}"
    payment.save()
    team = registration.team
    if stale:
        # Money arrived for a superseded or duplicate order: keep it on record for a refund, change nothing else.
        record("payment.needs_review", target=payment.id, reason="superseded or duplicate order")
        return payment
    number = _next_team_number()
    registration.status, registration.confirmed_at = Registration.Status.CONFIRMED, timezone.now()
    registration.reference = f"FRG-REG-{number:04d}"
    registration.save()
    team.code = f"FRG-27-{number:04d}"
    team.save()
    for index, member in enumerate(team.members.select_related("user"), start=1):
        member.public_id = f"{team.code}-{index:02d}"
        member.qr_token = secrets.token_urlsafe(32)
        user = member.user or User.objects.filter(email=member.email).first()
        if not user:
            user = User.objects.create_user(member.email, None, full_name=member.full_name, phone=member.phone)
        elif not user.email_verified_at and not member.is_leader:
            # Someone may have signed up with this address without owning it: only the inbox can set a password.
            user.set_unusable_password()
            user.session_version += 1
            user.save()
        member.user = user
        member.save()
        if user.has_usable_password():
            notify(user, "payment_successful", "FORGE 2027 registration confirmed",
                   f"Team {team.name} ({team.code}) is confirmed. Sign in to see your pass.", accounts.link("/participant"))
        else:
            accounts.send_password_link(user, "/activate", "account_activation", "Activate your FORGE 2027 account",
                                        f"You are registered with team {team.name} ({team.code}). Set your own password to activate your account.")
    record("registration.confirmed", actor=team.leader, target=registration.id, team=team.code, amount_paise=amount_paise)
    return payment


@transaction.atomic
def mark_failed(order_id):
    payment = Payment.objects.select_for_update().filter(order_id=order_id, status=Payment.Status.PENDING).first()
    if not payment:
        return
    # A gateway order can be retried after a failed attempt, so only the attempt is reported.
    notify(payment.registration.team.leader, "payment_failed", "FORGE payment attempt failed",
           "Your payment did not go through. You can retry from the registration page.")


@transaction.atomic
def mark_refunded(payment_id):
    payment = Payment.objects.select_for_update().filter(payment_id=payment_id, status=Payment.Status.SUCCESSFUL).first()
    if not payment:
        return
    payment.status = Payment.Status.REFUNDED
    payment.save(update_fields=["status", "updated_at"])
    registration = payment.registration
    if not registration.payments.filter(status=Payment.Status.SUCCESSFUL).exists():
        registration.status = Registration.Status.CANCELLED
        registration.save(update_fields=["status", "updated_at"])
        registration.team.members.update(qr_token=None, checked_in_at=None, checked_in_by=None)
    record("payment.refunded", target=payment.id)
