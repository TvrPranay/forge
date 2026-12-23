import re, sys
from bs4 import BeautifulSoup
src, dst = sys.argv[1], sys.argv[2]
s = BeautifulSoup(open(src).read(), "html.parser")
sec = lambda i: s.find(id=i)
def text(t): return " ".join(t.get_text(" ").split())
def num(st, k):
    m = re.search(rf"--{k}:(-?[\d.]+)px", st or ""); return float(m[1]) if m else None
def leaf_sub(root, pattern, repl):
    hit = 0
    for n in list(root.find_all(string=re.compile(pattern))):
        n.replace_with(re.sub(pattern, repl, n)); hit += 1
    if not hit: print("MISSING", pattern)
def drop_containing(root, pattern):
    for n in list(root.find_all(string=re.compile(pattern))):
        el = n.find_parent(class_="t")
        if el: el.decompose()

# hero
h = sec("hero")
leaf_sub(h, r"OFFLINE VENUE / HYDERABAD", "{{venueLine}}")
leaf_sub(h, r"23–24 JANUARY 2027", "{{dates}}")
leaf_sub(h, r"TEAM SIZE 2–5", "TEAM SIZE {{team}}")
leaf_sub(h, r"₹400 / PERSON", "{{fee}} / PERSON")
# prizes: keep confirmed amounts only; unconfirmed benefits are removed
p = sec("prizes"); board = p.find(class_="board")
for el in list(board.find_all(recursive=False)):
    ys = [num(x.get("style"), "y") for x in [el, *el.find_all(style=True)]]
    ys = [y for y in ys if y is not None]
    if ys and min(ys) >= 585: el.decompose()
    elif el.name == "svg" and num(el.get("style"), "y") is not None and num(el.get("style"), "y") >= 570: el.decompose()
drop_containing(p, r"Trophy|Certificate|Swag")
board["style"] = "--H:600px"
for amt, key in (("50,000", "total"), ("25,000", "p1"), ("15,000", "p2"), ("10,000", "p3")):
    for el in p.find_all(attrs={"data-count": amt.replace(",", "")}): el["data-count"] = "{{%sN}}" % key
    leaf_sub(p, "₹" + amt, "{{%s}}" % key)
# beyond: planned unless the organiser says otherwise
b = sec("beyond")
for col in b.select(".g.col"):
    m = re.search(r"\b0\d — ([A-Z ]+)", text(col))
    col["data-exp"] = m[1].strip() if m else ""
leaf_sub(b, r"SCREEN\.", "SCREEN.")
b.find(class_="board").append(BeautifulSoup('<p class="fx-planned">Planned experiences — subject to confirmation</p>', "html.parser"))
# sponsors
sp = sec("sponsors")
leaf_sub(sp, r"1,000\+ participants\.", "participants.")
for label, key in (("CO-POWERED PARTNER", "co"), ("TECH PARTNER", "tech"), ("ASSOCIATE PARTNER", "assoc"), ("COMMUNITY PARTNER", "comm"), ("MEDIA PARTNER", "media")):
    for n in list(sp.find_all(string=re.compile(label + r" 0\d"))):
        i = re.search(r"0(\d)", n)[1]; n.replace_with("{{%s%s}}" % (key, i))
for n in list(sp.find_all(string=re.compile("TITLE SPONSOR"))): n.replace_with("{{title1}}")
for n in list(sp.find_all(string=re.compile(r"^\s*OPPORTUNITY\s*$"))): n.replace_with("{{title2}}")
for a in sp.find_all("a"): a["href"] = "/contact#sponsorship" if "STALL" not in text(a).upper() else "/contact#stall"
# call to action
c = sec("cta")
drop_containing(c, r"ALL INCLUSIVE|KIT, CERTIFICATION|1440PX")
leaf_sub(c, r"HYDERABAD • 23–24 JANUARY 2027", "{{cityDot}}{{dates}}")
leaf_sub(c, r"// HYDERABAD", "{{citySlash}}")
leaf_sub(c, r"23–24 JANUARY 2027$", "{{dates}}")
leaf_sub(c, r"2–5 MEMBERS", "{{team}} MEMBERS")
leaf_sub(c, r"₹400 PER PERSON", "{{fee}} PER PERSON")
leaf_sub(c, r"ENROLMENT OPEN", "{{enrolment}}")
f = sec("footer")
leaf_sub(f, r"23–24 JANUARY 2027", "{{dates}}")
leaf_sub(f, r"TEAMS OF 2–5", "TEAMS OF {{team}}")
leaf_sub(f, r"₹400 PER PERSON", "{{fee}} PER PERSON")
leaf_sub(f, r"contact@forge2027\.in", "{{email}}")
# links
routes = {"register": "/register", "login": "/login", "instagram": "{{instagram_url}}", "linkedin": "{{linkedin_url}}", "whatsapp": "{{whatsapp_url}}",
          "privacy": "/legal/privacy", "terms": "/legal/terms", "refund": "/legal/refunds", "stall": "/contact#stall", "sponsorship": "/contact#sponsorship",
          "contact": "/contact", "organiser": "/contact", "participant information": "/faq", "event information": "/about", "faqs": "/faq", "about": "/about", "support": "/contact"}
for a in s.find_all("a"):
    t = text(a).lower()
    if a.find_parent(id="nav"):
        href = {"about": "/about", "participant login →": "/login", "register now →": "/register"}.get(t)
        if href: a["href"] = href
        continue
    if a.find_parent(id="sponsors"): continue
    for key, href in routes.items():
        if key in t:
            a["href"] = href; a.attrs.pop("data-todo", None); a.attrs.pop("target", None)
            break
# data-driven sections are rendered from the backend
for sid in ("schedule", "gallery", "faq"):
    el = sec(sid); el.clear(); el.append("{{%sHtml}}" % sid)
s.find("title").string = "{{pageTitle}}"
s.find("meta", attrs={"name": "description"})["content"] = "{{description}}"
s.head.append(BeautifulSoup('<meta property="og:type" content="website"><meta property="og:title" content="{{pageTitle}}"><meta property="og:description" content="{{description}}"><meta property="og:url" content="{{siteUrl}}"><link rel="canonical" href="{{siteUrl}}">', "html.parser"))
out = str(s).replace('href="css/style.css"', 'href="/site/css/style.css"').replace('src="js/main.js"', 'src="/site/js/main.js"').replace('"assets/img/', '"/site/assets/img/')
open(dst, "w").write(out)
print("leftovers:", sorted(set(re.findall(r"(?i)hyderabad|certificat|swag|meals|trophy|lunch|dinner", out))))
