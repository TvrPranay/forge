from django.db import migrations

SETTINGS = [
    ("home_notice", "Homepage notice line", "text"),
    ("facilities", "Venue facilities", "text"),
]


def seed(apps, schema_editor):
    Setting = apps.get_model("content", "EventSetting")
    Page = apps.get_model("content", "Page")
    for key, label, kind in SETTINGS:
        Setting.objects.get_or_create(key=key, defaults={"label": label, "kind": kind, "value": "", "confirmed": False})
    Page.objects.get_or_create(slug="rules", defaults={"title": "Rules", "body": "", "status": "draft"})


class Migration(migrations.Migration):
    dependencies = [("content", "0002_seed")]
    operations = [migrations.RunPython(seed, migrations.RunPython.noop)]
