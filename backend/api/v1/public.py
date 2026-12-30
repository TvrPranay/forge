from django.shortcuts import get_object_or_404
from rest_framework import permissions, serializers
from rest_framework.response import Response

from apps.content import models as content
from apps.content import public_cache
from apps.content.services import settings_map
from apps.enquiries.models import Enquiry
from apps.gallery.models import Album, Media
from apps.schedules.models import ScheduleItem
from apps.sponsors.models import Sponsor
from permissions.base import staff_session_ok
from permissions.roles import capabilities

from .auth import PublicView


def can_preview(request):
    """Drafts are visible only to MFA-verified content editors who ask for them."""
    user = request.user
    return bool(request.query_params.get("preview") and user.is_authenticated
                and staff_session_ok(request) and "content.manage" in capabilities(user))


def visible(queryset, preview):
    return queryset.exclude(status="archived") if preview else queryset.filter(status="published")


public_cache.connect(content.EventSetting, content.Page, content.Faq, content.Experience, content.Showcase,
                     ScheduleItem, Sponsor, Album, Media)


class SiteView(PublicView):
    throttle_classes = []  # read-only and fetched by the site server

    def get(self, request):
        if can_preview(request):
            return Response(self.build(preview=True))
        return Response(public_cache.get_or_build(self.build))

    @staticmethod
    def build(preview=False):
        albums = visible(Album.objects.all(), preview).prefetch_related("items")
        return {
            "settings": settings_map(),
            "pages": list(visible(content.Page.objects.all(), preview).values("slug", "title")),
            "schedule": list(visible(ScheduleItem.objects.all(), preview).values("id", "day", "starts_at", "ends_at", "title", "description", "location")),
            "faqs": list(visible(content.Faq.objects.all(), preview).values("id", "category", "question", "answer")),
            "experiences": list(visible(content.Experience.objects.all(), preview).values("id", "title", "summary", "is_guaranteed")),
            "sponsors": list(visible(Sponsor.objects.all(), preview).values("id", "name", "tier", "description", "logo_url", "website")),
            "showcase": list(visible(content.Showcase.objects.all(), preview).values("id", "name", "description", "logo_url", "website")),
            "gallery": [{"id": a.id, "title": a.title, "event": a.event, "year": a.year,
                         "items": [{"id": m.id, "kind": m.kind, "url": m.url, "thumbnail_url": m.thumbnail_url, "caption": m.caption}
                                   for m in a.items.all() if m.status == "published" or (preview and m.status == "draft")]}
                        for a in albums],
        }


class PageView(PublicView):
    throttle_classes = []

    def get(self, request, slug):
        page = get_object_or_404(visible(content.Page.objects.all(), can_preview(request)), slug=slug)
        return Response({"slug": page.slug, "title": page.title, "summary": page.summary, "body": page.body, "status": page.status})


class EnquirySerializer(serializers.ModelSerializer):
    website_confirm = serializers.CharField(required=False, allow_blank=True, write_only=True)  # honeypot

    class Meta:
        model = Enquiry
        fields = ["kind", "name", "email", "phone", "organisation", "message", "website_confirm"]


class EnquiryView(PublicView):
    throttle_scope = "enquiry"
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        data = dict(self.data(EnquirySerializer))
        if not data.pop("website_confirm", ""):
            Enquiry.objects.create(**data)
        return Response({"message": "Thank you. Your enquiry has been received."}, status=201)
