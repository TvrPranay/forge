from apps.content.models import EventSetting


def settings_map(include_pending=False):
    rows = EventSetting.objects.all()
    if not include_pending:
        rows = rows.filter(confirmed=True).exclude(value="")
    out = {}
    for row in rows:
        if row.kind == "integer":
            out[row.key] = int(row.value or 0)
        elif row.kind == "boolean":
            out[row.key] = row.value == "true"
        else:
            out[row.key] = row.value
    return out
