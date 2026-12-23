"""Initial event facts (blueprint-confirmed vs pending) and starter copy."""
from django.db import migrations

CONFIRMED = [
    ("event_name", "Event name", "text", "FORGE 2027"), ("edition", "Edition", "text", "Edition 01"),
    ("organiser", "Organiser", "text", "Teklozy"), ("start_date", "First day", "date", "2027-01-23"),
    ("end_date", "Last day", "date", "2027-01-24"), ("format", "Format", "text", "24-hour offline hackathon"),
    ("fee_inr", "Registration fee per participant (INR)", "integer", "400"),
    ("team_min", "Minimum team size", "integer", "2"), ("team_max", "Maximum team size", "integer", "5"),
    ("prize_first_inr", "First prize (INR)", "integer", "25000"), ("prize_second_inr", "Second prize (INR)", "integer", "15000"),
    ("prize_third_inr", "Third prize (INR)", "integer", "10000"),
    ("registration_open", "Registration open", "boolean", "false"),
]
PENDING = [
    ("venue", "Venue (name and address)", "text", ""), ("city", "City", "text", "Hyderabad"),
    ("directions", "Directions", "text", ""), ("reporting", "Reporting instructions", "text", ""),
    ("meals", "Meals", "text", ""), ("benefits", "Participant benefits and swag", "text", ""),
    ("accommodation", "Accommodation and fresh-up", "text", ""), ("transport", "Transportation", "text", ""),
    ("what_to_bring", "What to bring", "text", ""), ("emergency_contacts", "Emergency contacts", "text", ""),
    ("eligibility", "Who can participate", "text", ""), ("contact_email", "Public contact email", "text", ""),
    ("whatsapp_url", "WhatsApp community link", "url", ""), ("instagram_url", "Instagram link", "url", ""),
    ("linkedin_url", "LinkedIn link", "url", ""),
]
PAGES = [
    ("about", "About FORGE", "published", "FORGE 2027 is the first edition of a national technology hackathon powered by Teklozy.\n\n## Purpose\nBring builders together for 24 hours to turn an idea into a working solution."),
    ("team-formation", "Team formation", "published", "Teams have 2 to 5 members. Every member needs an individual account; team logins are never shared."),
    ("registration", "Registration process", "published", "## 1. Create your account\nVerify your email address.\n\n## 2. Add your team\nThe team leader adds every member.\n\n## 3. Pay\nThe fee is charged per participant. A registration is confirmed only after the payment is verified.\n\n## 4. Activate\nEach member receives a link to activate their own account."),
    ("format", "Event format", "published", "A 24-hour offline hackathon on 23 and 24 January 2027."),
    ("eligibility", "Who can participate", "draft", ""), ("what-to-bring", "What to bring", "draft", ""),
    ("rules", "Rules and guidelines", "draft", ""), ("submission", "Project submission", "draft", ""),
    ("judging", "Judging process", "draft", ""), ("privacy", "Privacy policy", "draft", ""),
    ("terms", "Terms and conditions", "draft", ""), ("refunds", "Refund and cancellation policy", "draft", ""),
]
FAQS = [
    ("registration", "What is FORGE 2027 and when is it?", "A 24-hour offline national hackathon on 23–24 January 2027, powered by Teklozy."),
    ("registration", "What is the registration fee and team size?", "The fee is ₹400 per participant. Teams have 2 to 5 members."),
    ("registration", "When is a registration confirmed?", "Only after the payment has been verified. Each member then receives an account activation link."),
    ("prizes", "What are the prizes?", "First ₹25,000, second ₹15,000 and third ₹10,000: ₹50,000 in total."),
]
PLANNED = [("Musical night", "An evening of live music and shared moments."), ("Campfire", "Spend time with fellow participants and create memories."),
           ("Startup connect", "Meet startup teams and founders."), ("Networking", "Connect with builders, industry professionals and innovators.")]


def seed(apps, schema_editor):
    Setting = apps.get_model("content", "EventSetting")
    for rows, confirmed in ((CONFIRMED, True), (PENDING, False)):
        for key, label, kind, value in rows:
            Setting.objects.get_or_create(key=key, defaults={"label": label, "kind": kind, "value": value, "confirmed": confirmed})
    for i, (slug, title, status, body) in enumerate(PAGES):
        apps.get_model("content", "Page").objects.get_or_create(slug=slug, defaults={"title": title, "status": status, "body": body, "order": i})
    for i, (category, question, answer) in enumerate(FAQS):
        apps.get_model("content", "Faq").objects.create(category=category, question=question, answer=answer, status="published", order=i)
    for i, (title, summary) in enumerate(PLANNED):
        apps.get_model("content", "Experience").objects.create(title=title, summary=summary, status="published", order=i)


class Migration(migrations.Migration):
    dependencies = [("content", "0001_initial")]
    operations = [migrations.RunPython(seed, migrations.RunPython.noop)]
