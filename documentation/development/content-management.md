# Public content (implemented)

Sign in at `/admin/login`, then `/admin`.

- **Event settings:** every event fact. Only rows marked *Confirmed* (and not empty) are public.
  Seeded confirmed: name, dates, format, ₹400 fee, team size 2–5, prizes. Seeded **pending**: venue,
  city, meals, benefits, accommodation, transport, timings-related notes, contact and social links.
- **Pages, FAQs, experiences, sponsors, startups, albums, media, announcements, schedule:**
  draft → published → archived. "Preview drafts" adds `?preview=1`, visible only to MFA-verified
  content editors.
- Sponsor logos and gallery media can be uploaded in the admin panel or referenced by URL.

The homepage is the approved design as a server-filled template
(`frontend/ui/pages/home/template.html`, generated once by
`ui/assets/reference/build-home-template.py`). Headline copy and illustrations are part of the design.
