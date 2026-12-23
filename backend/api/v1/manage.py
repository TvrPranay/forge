"""One audited CRUD surface for organiser-managed records."""
from django.core.exceptions import ValidationError as DjangoValidationError
from django.core.validators import URLValidator
from django.shortcuts import get_object_or_404
from django.utils.dateparse import parse_date
from rest_framework import serializers
from rest_framework.exceptions import MethodNotAllowed, NotFound
from rest_framework.response import Response

from apps.announcements.models import Announcement
from apps.audit.services import record
from apps.content import models as content
from apps.enquiries.models import Enquiry
from apps.evaluation.models import Criterion
from apps.gallery.models import Album, Media
from apps.registrations.models import Registration
from apps.schedules.models import ScheduleItem
from apps.sponsors.models import Sponsor
from apps.submissions.models import FIELDS, FILE_KINDS, SubmissionRound
from apps.submissions.files import TYPES
from apps.support.models import Ticket

from .staff import Guarded


class SettingSerializer(serializers.ModelSerializer):
    class Meta:
        model = content.EventSetting
        fields = ["id", "key", "label", "kind", "value", "confirmed"]
        read_only_fields = ["key", "label", "kind"]

    def validate(self, attrs):
        row = self.instance
        value = attrs.get("value", row.value).strip()
        ok = True
        if value:
            if row.kind == "integer":
                ok = value.isdigit()
            elif row.kind == "boolean":
                ok = value in ("true", "false")
            elif row.kind == "date":
                ok = bool(parse_date(value))
            elif row.kind == "url":
                try:
                    URLValidator(schemes=["https"])(value)
                except DjangoValidationError:
                    ok = False
        if not ok:
            raise serializers.ValidationError({"value": [f"Not a valid {row.kind} value."]})
        attrs["value"] = value
        return attrs


class RegistrationSerializer(serializers.ModelSerializer):
    team_name = serializers.CharField(source="team.name", read_only=True)
    team_code = serializers.CharField(source="team.code", read_only=True)


def auto(model_class, names, base=serializers.ModelSerializer):
    meta = type("Meta", (), {"model": model_class, "fields": ["id", *names]})
    return type(f"{model_class.__name__}Serializer", (base,), {"Meta": meta})


class CommaList(serializers.Field):
    """Stored as a list, edited as comma separated text."""

    def __init__(self, choices, **kwargs):
        self.choices = list(choices)
        super().__init__(required=False, **kwargs)

    def to_representation(self, value):
        return ", ".join(value)

    def to_internal_value(self, data):
        items = data if isinstance(data, list) else str(data).split(",")
        items = [str(i).strip().lower() for i in items if str(i).strip()]
        bad = [i for i in items if i not in self.choices]
        if bad:
            raise serializers.ValidationError(f"Unknown: {', '.join(bad)}. Use: {', '.join(self.choices)}.")
        return items


class RoundSerializer(serializers.ModelSerializer):
    required_fields = CommaList(FIELDS)
    required_files = CommaList(FILE_KINDS)
    allowed_types = CommaList(TYPES)
    max_file_mb = serializers.IntegerField(min_value=1, max_value=200, required=False)

    class Meta:
        model = SubmissionRound
        fields = ["id", "name", "description", "opens_at", "closes_at", "required_fields", "required_files",
                  "allowed_types", "max_file_mb", "allow_edits", "allow_resubmission", "published"]

    def validate(self, attrs):
        opens = attrs.get("opens_at", getattr(self.instance, "opens_at", None))
        closes = attrs.get("closes_at", getattr(self.instance, "closes_at", None))
        if opens and closes and closes <= opens:
            raise serializers.ValidationError({"closes_at": ["Must be after the opening time."]})
        return attrs


class CriterionSerializer(serializers.ModelSerializer):
    max_score = serializers.IntegerField(min_value=1, max_value=1000, required=False)
    weight = serializers.DecimalField(max_digits=5, decimal_places=2, min_value=0, max_value=100)

    class Meta:
        model = Criterion
        fields = ["id", "name", "description", "instructions", "max_score", "weight", "active", "order"]


COMMON = ["status", "order"]
# name: (serializer, capability, can_create, can_delete)
RESOURCES = {
    "settings": (SettingSerializer, "settings.manage", False, False),
    "pages": (auto(content.Page, ["slug", "title", "summary", "body", *COMMON]), "content.manage", True, True),
    "faqs": (auto(content.Faq, ["category", "question", "answer", *COMMON]), "content.manage", True, True),
    "experiences": (auto(content.Experience, ["title", "summary", "is_guaranteed", *COMMON]), "content.manage", True, True),
    "showcase": (auto(content.Showcase, ["name", "description", "logo_url", "website", *COMMON]), "content.manage", True, True),
    "schedule": (auto(ScheduleItem, ["day", "starts_at", "ends_at", "title", "description", "location", *COMMON]), "schedule.manage", True, True),
    "sponsors": (auto(Sponsor, ["name", "tier", "description", "logo_url", "website", *COMMON]), "sponsors.manage", True, True),
    "albums": (auto(Album, ["title", "event", "year", *COMMON]), "gallery.manage", True, True),
    "media": (auto(Media, ["album", "kind", "url", "thumbnail_url", "caption", "category", "featured", *COMMON]), "gallery.manage", True, True),
    "announcements": (auto(Announcement, ["title", "body", "category", "priority", "audience", "team_codes", "publish_at", "expires_at", *COMMON]), "announcements.manage", True, True),
    "rounds": (RoundSerializer, "submissions.manage", True, False),
    "criteria": (CriterionSerializer, "evaluation.manage", True, False),
    "registrations": (auto(Registration, ["team_name", "team_code", "status", "reference", "amount_paise", "confirmed_at"], RegistrationSerializer), "registrations.view", False, False),
    "support": (auto(Ticket, ["subject", "message", "reply", "status"]), "support.manage", False, False),
    "enquiries": (auto(Enquiry, ["kind", "name", "email", "phone", "organisation", "message", "status"]), "enquiries.view", False, False),
}


class Resource(Guarded):
    @property
    def required_permission(self):
        entry = RESOURCES.get(self.kwargs["resource"])
        return entry[1] if entry else None

    def entry(self):
        if self.kwargs["resource"] not in RESOURCES:
            raise NotFound()
        return RESOURCES[self.kwargs["resource"]]

    def save(self, serializer, action):
        instance = serializer.save()
        record(f"content.{action}", self.request, target=f"{self.kwargs['resource']}:{instance.pk}",
               changes={k: str(v)[:200] for k, v in serializer.validated_data.items()})
        return Response(serializer.data, status=201 if action == "created" else 200)


class ResourceList(Resource):
    def get(self, request, resource):
        serializer = self.entry()[0]
        return Response(serializer(serializer.Meta.model.objects.all()[:500], many=True).data)

    def post(self, request, resource):
        serializer_class, _, can_create, _ = self.entry()
        if not can_create:
            raise MethodNotAllowed("POST")
        serializer = serializer_class(data=request.data)
        serializer.is_valid(raise_exception=True)
        return self.save(serializer, "created")


class ResourceItem(Resource):
    def patch(self, request, resource, pk):
        serializer_class = self.entry()[0]
        instance = get_object_or_404(serializer_class.Meta.model, pk=pk)
        data = request.data
        if resource == "registrations":
            raise MethodNotAllowed("PATCH")  # payment state is changed only by verified gateway events
        if resource == "enquiries":
            data = {"status": request.data.get("status", instance.status)}
        if resource == "support":
            data = {k: v for k, v in request.data.items() if k in ("reply", "status")}
        serializer = serializer_class(instance, data=data, partial=True)
        serializer.is_valid(raise_exception=True)
        return self.save(serializer, "updated")

    def delete(self, request, resource, pk):
        serializer_class, _, _, can_delete = self.entry()
        if not can_delete:
            raise MethodNotAllowed("DELETE")
        get_object_or_404(serializer_class.Meta.model, pk=pk).delete()
        record("content.deleted", request, target=f"{resource}:{pk}")
        return Response(status=204)
