#!/usr/bin/env python3
"""Builds every SVG used by README.md (dot-matrix style, no dependencies).

    python scripts/build_assets.py          # everything
    python scripts/build_assets.py live     # only stats.svg + contrib.svg (what the daily workflow runs)

Env: GH_USER (default bhaumik-1910), GITHUB_TOKEN (optional; enables the GraphQL contribution calendar).
"""
import os, re, sys, json, datetime, urllib.request
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
USER = os.environ.get("GH_USER", "bhaumik-1910")
TOKEN = os.environ.get("GITHUB_TOKEN")

BG, CARD, EDGE = "#000000", "#0E0E0E", "#262626"
ACC, ACC_HI = "#00CFFF", "#9BEBFF"
WHITE, TEXT, MUTED, DIM = "#FFFFFF", "#E6E6E6", "#8E8E8E", "#5A5A5A"
UNLIT = "rgba(255,255,255,.06)"
MONO = "'Space Mono', ui-monospace, 'SF Mono', Menlo, Consolas, monospace"
SANS = "Inter, -apple-system, 'Segoe UI', Helvetica, Arial, sans-serif"

# ---------------------------------------------------------------- 5x7 dot font
G = {}
def _g(ch, rows): G[ch] = rows.split()
_g("A","01110 10001 10001 11111 10001 10001 10001"); _g("B","11110 10001 10001 11110 10001 10001 11110")
_g("C","01110 10001 10000 10000 10000 10001 01110"); _g("D","11110 10001 10001 10001 10001 10001 11110")
_g("E","11111 10000 10000 11110 10000 10000 11111"); _g("F","11111 10000 10000 11110 10000 10000 10000")
_g("G","01110 10001 10000 10111 10001 10001 01111"); _g("H","10001 10001 10001 11111 10001 10001 10001")
_g("I","01110 00100 00100 00100 00100 00100 01110"); _g("J","00111 00010 00010 00010 00010 10010 01100")
_g("K","10001 10010 10100 11000 10100 10010 10001"); _g("L","10000 10000 10000 10000 10000 10000 11111")
_g("M","10001 11011 10101 10101 10001 10001 10001"); _g("N","10001 11001 10101 10011 10001 10001 10001")
_g("O","01110 10001 10001 10001 10001 10001 01110"); _g("P","11110 10001 10001 11110 10000 10000 10000")
_g("Q","01110 10001 10001 10001 10101 10010 01101"); _g("R","11110 10001 10001 11110 10100 10010 10001")
_g("S","01111 10000 10000 01110 00001 00001 11110"); _g("T","11111 00100 00100 00100 00100 00100 00100")
_g("U","10001 10001 10001 10001 10001 10001 01110"); _g("V","10001 10001 10001 10001 10001 01010 00100")
_g("W","10001 10001 10001 10101 10101 11011 10001"); _g("X","10001 10001 01010 00100 01010 10001 10001")
_g("Y","10001 10001 01010 00100 00100 00100 00100"); _g("Z","11111 00001 00010 00100 01000 10000 11111")
_g("0","01110 10001 10011 10101 11001 10001 01110"); _g("1","00100 01100 00100 00100 00100 00100 01110")
_g("2","01110 10001 00001 00010 00100 01000 11111"); _g("3","11110 00001 00001 01110 00001 00001 11110")
_g("4","00010 00110 01010 10010 11111 00010 00010"); _g("5","11111 10000 11110 00001 00001 10001 01110")
_g("6","00110 01000 10000 11110 10001 10001 01110"); _g("7","11111 00001 00010 00100 01000 01000 01000")
_g("8","01110 10001 10001 01110 10001 10001 01110"); _g("9","01110 10001 10001 01111 00001 00010 01100")
_g(",","00000 00000 00000 00000 00110 00100 01000")

def text_width(t, pitch):
    return (sum(4 if c == " " else 6 for c in t) - 1) * pitch

def dot_path(points, r):
    """One <path> d-string drawing many circles (far cheaper than one <circle> element each)."""
    d, k = [], f"{2*r:g}"
    for cx, cy in points:
        d.append(f"M{cx - r:.1f} {cy:.1f}a{r:g} {r:g} 0 1 0 {k} 0a{r:g} {r:g} 0 1 0 -{k} 0")
    return "".join(d)

def dot_text(t, x, y, pitch, r, fill, delay=None, step=0.06, ghost=UNLIT, cls="fc"):
    """Render text as dots: ONE static ghost path + one lit path per letter (a letter = one animated group)."""
    out, ghost_pts, col, idx = [], [], 0, 0
    for ch in t.upper():
        if ch == " ":
            col += 4; continue
        lit = []
        for ry, row in enumerate(G[ch]):
            for rx, bit in enumerate(row):
                p = (x + (col + rx) * pitch + r, y + ry * pitch + r)
                (lit if bit == "1" else ghost_pts).append(p)
        if lit:
            path = f'<path d="{dot_path(lit, r)}" fill="{fill}"/>'
            if delay is not None:
                path = f'<g class="{cls}" style="animation-delay:{delay + idx * step:.2f}s">{path}</g>'
            out.append(path)
        col += 6; idx += 1
    if ghost and ghost_pts:
        out.insert(0, f'<path d="{dot_path(ghost_pts, r)}" fill="{ghost}"/>')
    return "".join(out)

STYLE = (
    "<style>"
    ".fc{transform-box:fill-box;transform-origin:center;animation:fc .3s cubic-bezier(.2,.8,.2,1) backwards}"
    "@keyframes fc{from{transform:scaleY(0);opacity:0}}"
    ".up{animation:up .7s cubic-bezier(.2,.8,.2,1) backwards}"
    "@keyframes up{from{opacity:0;transform:translateY(14px)}}"
    ".g{animation:gb .9s ease-out backwards}@keyframes gb{from{opacity:0}}"
    ".cur{animation:cur 1s steps(1) infinite}@keyframes cur{50%{opacity:0}}"
    ".hl{animation:hl 7s ease-in-out infinite}"
    "@keyframes hl{0%,8%,100%{stroke:#2A2A2A}3%{stroke:" + ACC + "}}"
    ".wv{animation:wv 2.6s ease-in-out infinite}@keyframes wv{0%,100%{opacity:1}30%{opacity:.3}}"
    ".wk{transform-box:fill-box;transform-origin:center;animation:wk .5s cubic-bezier(.2,.8,.2,1) backwards}"
    "@keyframes wk{from{transform:scale(0);opacity:0}}"
    ".td{transform-box:fill-box;transform-origin:center;animation:td 1.4s ease-in-out infinite}"
    "@keyframes td{0%{transform:scale(1);opacity:.9}100%{transform:scale(1.9);opacity:.15}}"
    ".gl{animation:gl 6s cubic-bezier(.4,0,.2,1) 2.4s infinite backwards}"
    "@keyframes gl{from{transform:translateX(-200px)}to{transform:translateX(1260px)}}"
    "@media (prefers-reduced-motion:reduce){*{animation:none!important}}"
    "</style>"
)

def svg(w, h, body, title, rx=28, defs=""):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{escape(title)}">'
            f'<title>{escape(title)}</title>{STYLE}'
            f'<defs><clipPath id="c"><rect width="{w}" height="{h}" rx="{rx}"/></clipPath>{defs}</defs>'
            f'<g clip-path="url(#c)"><rect width="{w}" height="{h}" fill="{BG}"/>{body}</g></svg>')

def grid_defs():
    return ('<pattern id="grid" width="20" height="20" patternUnits="userSpaceOnUse">'
            '<circle cx="10" cy="10" r="1.6" fill="rgba(255,255,255,.13)"/></pattern>')

def mono(x, y, t, size=13, fill=MUTED, ls=2, anchor="start", extra="", weight=700):
    return (f'<text x="{x}" y="{y}" font-family="{MONO}" font-size="{size}" font-weight="{weight}" letter-spacing="{ls}" '
            f'fill="{fill}" text-anchor="{anchor}" {extra}>{t}</text>')

def sans(x, y, t, size, fill, weight=400, ls=0, anchor="start", extra=""):
    return (f'<text x="{x}" y="{y}" font-family="{SANS}" font-size="{size}" font-weight="{weight}" letter-spacing="{ls}" '
            f'fill="{fill}" text-anchor="{anchor}" {extra}>{t}</text>')

def up(delay): return f'class="up" style="animation-delay:{delay}s"'

# ---------------------------------------------------------------- data
def fetch(url, data=None, auth=True):
    h = {"User-Agent": "profile-readme-builder"}
    if TOKEN and auth: h["Authorization"] = "bearer " + TOKEN
    if data: h["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=h)
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf8")

def get_repos():
    return [r for r in json.loads(fetch(f"https://api.github.com/users/{USER}/repos?per_page=100")) if not r["fork"]]

LEVELS = {"NONE": 0, "FIRST_QUARTILE": 1, "SECOND_QUARTILE": 2, "THIRD_QUARTILE": 3, "FOURTH_QUARTILE": 4}
def get_days():
    """-> (total, [(date, count, level)]) from GraphQL (token) or the public contributions page."""
    if TOKEN:
        q = ("query($l:String!){user(login:$l){contributionsCollection{contributionCalendar{totalContributions "
             "weeks{contributionDays{date contributionCount contributionLevel}}}}}}")
        res = json.loads(fetch("https://api.github.com/graphql", json.dumps({"query": q, "variables": {"l": USER}}).encode()))
        cal = res["data"]["user"]["contributionsCollection"]["contributionCalendar"]
        days = [(datetime.date.fromisoformat(d["date"]), d["contributionCount"], LEVELS[d["contributionLevel"]])
                for w in cal["weeks"] for d in w["contributionDays"]]
        return cal["totalContributions"], sorted(days)
    html = fetch(f"https://github.com/users/{USER}/contributions", auth=False)
    tips = {i: t for i, t in re.findall(r'<tool-tip[^>]*for="(contribution-day-component-[\d-]+)"[^>]*>\s*([^<]*?)\s*</tool-tip>', html)}
    days = []
    for tag in re.findall(r"<td\b[^>]*data-date[^>]*>", html):
        d = re.search(r'data-date="([\d-]+)"', tag).group(1)
        lv = int(re.search(r'data-level="(\d)"', tag).group(1))
        i = re.search(r'id="(contribution-day-component-[\d-]+)"', tag).group(1)
        m = re.match(r"(\d+)", tips.get(i, ""))
        days.append((datetime.date.fromisoformat(d), int(m.group(1)) if m else 0, lv))
    m = re.search(r"([\d,]+)\s+contributions?\s+in\s+the\s+last\s+year", html)
    total = int(m.group(1).replace(",", "")) if m else sum(c for _, c, _ in days)
    return total, sorted(days)

# ---------------------------------------------------------------- hero
def hero():
    W, H = 1200, 460
    b = [f'<rect width="{W}" height="{H}" fill="url(#grid)" class="g"/>',
         mono(66, 70, "HI, I&apos;M", 15, MUTED, 3, extra=up(0.2))]
    pitch, r = 7.7, 2.8
    b.append(dot_text("BHAUMIK", 66, 92, pitch, r, WHITE, delay=0.4))
    b.append(dot_text("KOTHIYA", 66 + text_width("BHAUMIK ", pitch) + pitch, 92, pitch, r, ACC, delay=0.7))
    b.append(sans(66, 200, "I build web apps that solve real problems.", 32, WHITE, 700, -1, extra=up(1.0)))
    b.append(sans(66, 238, "MSc IT student · React, Next.js &amp; Node · shipping real products, end to end.", 17, MUTED, extra=up(1.2)))
    b.append(mono(66, 290, "NOW BUILDING", 13, MUTED, 2.5, extra=up(1.3)))
    b.append(dot_text("FULL STACK", 66, 306, 5, 1.8, WHITE, delay=1.4, step=0.07))
    # terminal card
    cx, cy = 780, 56
    b.append(f'<g {up(0.6)}><rect x="{cx}" y="{cy}" width="360" height="232" rx="18" fill="{CARD}" stroke="{EDGE}" stroke-width="1.5"/>')
    for i, c in enumerate(["#333", "#333", ACC]):
        b.append(f'<circle cx="{cx+24+i*18}" cy="{cy+22}" r="5" fill="{c}"/>')
    b.append(f'<text x="{cx+340}" y="{cy+27}" font-family="{MONO}" font-size="12" fill="#555" text-anchor="end">~/bhaumik</text>')
    lines = [("$ whoami", WHITE), ("web developer · msc it", MUTED), ("$ cat now.txt", WHITE),
             ("LMS + ESG + ERP platforms", ACC), ("React · Next.js · Node", MUTED)]
    y = cy + 66
    for t, col in lines:
        wt = "700" if t.startswith("$") else "400"
        b.append(f'<text x="{cx+24}" y="{y}" font-family="{MONO}" font-size="15" font-weight="{wt}" fill="{col}">{t}</text>')
        y += 28
    b.append(f'<text x="{cx+24}" y="{y}" font-family="{MONO}" font-size="15" font-weight="700" fill="{WHITE}">$</text>')
    b.append(f'<rect class="cur" x="{cx+44}" y="{y-14}" width="9" height="18" fill="{ACC}"/></g>')
    b.append(f'<g {up(1.5)}><circle cx="788" cy="322" r="5" fill="{ACC}"/>{sans(804, 327, "Open to collaborations · India", 15, MUTED)}</g>')
    # glow track
    b.append(f'<path d="{dot_path([(x, 420) for x in range(50, 1151, 22)], 2)}" fill="rgba(255,255,255,.15)"/>')
    b.append(f'<circle r="26" fill="url(#glow)" opacity=".55"><animateMotion dur="8s" begin="1.8s" repeatCount="indefinite" path="M50 420 L1150 420"/><set attributeName="opacity" to="0" dur="1.8s"/></circle>')
    b.append(f'<circle r="5" fill="#fff"><animateMotion dur="8s" begin="1.8s" repeatCount="indefinite" path="M50 420 L1150 420"/><set attributeName="opacity" to="0" dur="1.8s"/></circle>')
    defs = grid_defs() + f'<radialGradient id="glow"><stop offset="0" stop-color="{ACC}" stop-opacity=".9"/><stop offset="1" stop-color="{ACC}" stop-opacity="0"/></radialGradient>'
    return svg(W, H, "".join(b), "Hi, I'm Bhaumik Kothiya. I build web apps that solve real problems.", defs=defs)

# ---------------------------------------------------------------- stats
def stats(repos):
    n_repos = len(repos)
    n_live = sum(1 for r in repos if r.get("homepage"))
    n_stars = sum(r["stargazers_count"] for r in repos)
    n_lang = len({r["language"] for r in repos if r["language"]})
    items = [(n_repos, "PUBLIC REPOS"), (n_live, "LIVE DEMOS"), (n_stars, "GITHUB STARS"), (n_lang, "LANGUAGES USED")]
    b = []
    for i, (n, label) in enumerate(items):
        cx = 150 + i * 300
        s = str(n); pitch = 6.4
        b.append(dot_text(s, cx - text_width(s, pitch) / 2 - 1, 33.2, pitch, 2.3, ACC if i == 3 else WHITE, delay=0.3 + i * 0.2))
        b.append(mono(cx, 120, label, 13, MUTED, 2, "middle"))
        if i: b.append(f'<line x1="{i*300}" y1="32" x2="{i*300}" y2="118" stroke="#222" stroke-dasharray="2 5"/>')
    return svg(1200, 150, "".join(b), f"{n_repos} public repos, {n_live} live demos, {n_stars} GitHub stars, {n_lang} languages used")

# ---------------------------------------------------------------- project cards
CARDS = [
    ("capacity-connect", "Capacity Connect", "Learning platform built for SIH",
     ["Courses, assessments and certificates", "Trainee, trainer and admin roles", "Performance tracking + competency mapping"], "JavaScript · Vercel · SIH"),
    ("ecosphere", "EcoSphere", "AI-powered ESG management platform",
     ["Sustainability management for organizations", "Streamlined compliance in one place", "Environmental, social and governance"], "JavaScript · AI · Vercel"),
    ("vendorbridge", "VendorBridge", "Procurement and vendor management ERP",
     ["RFQs, quotations and approvals", "Purchase orders and vendor records", "Procurement analytics dashboard"], "React · Vite · Tailwind CSS"),
    ("rental-management", "Rental Management", "Full rental flow, customer to admin",
     ["Products, bookings, pickups and returns", "Security deposits and late fees", "One dashboard for admins"], "JavaScript · Vercel"),
    ("globetrotter", "GlobeTrotter", "Personalized travel planning platform",
     ["Multi-city itineraries", "Trip budgets and travel timelines", "Discover places, share trip plans"], "JavaScript · Planner"),
    ("cyber-guard", "Cyber Guard", "Cybersecurity monitoring app",
     ["Monitor and detect digital threats", "Prevention with a clean interface", "Live demo on Vercel"], "TypeScript · Vercel"),
]
def cards():
    (ASSETS / "projects").mkdir(parents=True, exist_ok=True)
    for slug, title, sub, bullets, foot in CARDS:
        b = [f'<rect x="1" y="1" width="578" height="248" rx="21" fill="none" stroke="#242424" stroke-width="1.5"/>',
             '<rect x="24" y="24" width="64" height="64" rx="16" fill="#161616"/>']
        for i in range(6):
            b.append(f'<circle class="wv" cx="{40+(i%3)*16}" cy="{47+(i//3)*16}" r="3.4" fill="#fff" style="animation-delay:{i*.22:.2f}s"/>')
        b.append(dot_text(title, 107, 32, 3.6, 1.3, WHITE, delay=0.2))
        b.append(sans(107, 80, escape(sub), 16, MUTED))
        for i, t in enumerate(bullets):
            y = 126 + i * 28
            b.append(f'<g {up(0.4 + i*0.15)}><circle cx="31" cy="{y-5}" r="3.5" fill="{ACC}"/>{sans(46, y, escape(t), 17, TEXT)}</g>')
        b.append('<line x1="24" y1="200" x2="556" y2="200" stroke="#222"/>')
        b.append(mono(24, 228, escape(foot), 14, ACC, 0))
        (ASSETS / "projects" / f"{slug}.svg").write_text(svg(580, 250, "".join(b), f"{title}: {sub}", rx=22), encoding="utf8")

# ---------------------------------------------------------------- stack
STACK = [("FRONTEND", ["HTML5", "CSS3", "JavaScript", "TypeScript", "React", "Next.js", "Redux", "Tailwind", "Vite"]),
         ("MOBILE", ["Flutter", "Dart"]),
         ("BACKEND", ["Node.js", "Express", "PHP", "REST APIs"]),
         ("DATABASE", ["MySQL", "MongoDB", "SQLite"]),
         ("INFRA", ["Firebase", "AWS", "Vercel", "Netlify", "Git", "GitHub"])]
def stack():
    b, n = [], 0
    for i, (cat, items) in enumerate(STACK):
        y = 40 + i * 66
        b.append(mono(36, y + 26, cat, 13, MUTED, 2))
        x = 180
        for it in items:
            w = round(len(it) * 8.6 + 34)
            b.append(f'<g class="up" style="animation-delay:{0.1 + n*0.04:.2f}s"><rect class="hl" x="{x}" y="{y}" width="{w}" height="38" rx="19" fill="#121212" stroke="#2A2A2A" stroke-width="1.5" style="animation-delay:{n*0.23:.2f}s"/>'
                     f'{sans(x + w/2, y + 25, escape(it), 15, WHITE, 600, 0, "middle")}</g>')
            x += w + 9; n += 1
    alt = "Stack. " + " ".join(f"{c.title()}: {', '.join(i)}." for c, i in STACK)
    return svg(1200, 380, "".join(b), alt)

# ---------------------------------------------------------------- contributions
def contrib():
    total, days = get_days()
    bycount = {d: c for d, c, _ in days}
    first = days[0][0] - datetime.timedelta(days=(days[0][0].weekday() + 1) % 7)
    gap, R, gx0, gy0 = 20.5, 7.6, 64, 174
    colors = ["#1A1A1A", "#06485A", "#0A8AA8", ACC, ACC_HI]
    scale = [0.55, 0.8, 0.9, 1.0, 1.08]
    # streaks
    seq = [c for _, c, _ in days]
    cur = 0
    for c in reversed(seq[:-1] if seq and seq[-1] == 0 else seq):
        if c > 0: cur += 1
        else: break
    best = run = 0
    for c in seq:
        run = run + 1 if c > 0 else 0
        best = max(best, run)
    top_day = max(days, key=lambda t: t[1])
    b = [mono(66, 52, "CONTRIBUTIONS · LAST 12 MONTHS", 13, MUTED, 2.5),
         dot_text(f"{total:,}", 64, 68, 6.2, 2.2, WHITE, delay=0.3),
         mono(66, 122, "TOTAL", 11, MUTED, 1.6)]
    for cx, val, label, col in [(720, cur, "CURRENT STREAK", ACC), (880, best, "LONGEST STREAK", WHITE), (1040, top_day[1], "BEST DAY", WHITE)]:
        s = str(val)
        b.append(dot_text(s, cx - text_width(s, 4.2) / 2, 70, 4.2, 1.5, col, delay=0.5))
        b.append(mono(cx, 122, label, 11, MUTED, 1.6, "middle"))
    # month labels
    ncols = max((d - first).days // 7 for d, _, _ in days) + 1
    last_x = -99
    for d, _, _ in days:
        if d.day == 1:
            c = (d - first).days // 7
            x = gx0 + 10.25 + c * gap
            if x - last_x > 40:
                b.append(mono(round(x - 10), 160, d.strftime("%b").upper(), 11, DIM, 0.5, weight=400))
                last_x = x
    # grid
    wk = {}  # week column -> level -> [points]; drawn as one path per (week, level)
    for d, c, lv in days:
        col = (d - first).days // 7; row = (d.weekday() + 1) % 7
        cx, cy = gx0 + 10.25 + col * gap, gy0 + 10.25 + row * gap
        wk.setdefault(col, {}).setdefault(lv, []).append((cx, cy))
        if d == days[-1][0]:
            tday = f'<circle class="td" cx="{cx:.2f}" cy="{cy:.2f}" r="{R}" fill="none" stroke="{ACC_HI}" stroke-width="2"/>'
    for col in sorted(wk):
        paths = "".join(f'<path d="{dot_path(pts, round(R * scale[lv], 2))}" fill="{colors[lv]}"/>' for lv, pts in sorted(wk[col].items()))
        b.append(f'<g class="wk" style="animation-delay:{0.2 + col*0.03:.2f}s">{paths}</g>')
    b.append(tday)
    b.append(f'<rect class="gl" x="0" y="{gy0}" width="160" height="{7*gap}" fill="url(#gl)"/>')
    # legend
    b.append(mono(66, 361.5, f"BEST DAY {top_day[0].isoformat()}", 11, DIM, 1.6))
    b.append(mono(964, 361.5, "LESS", 11, DIM, 1.6, "end"))
    for i in range(5):
        b.append(f'<circle cx="{986 + i*24 + 8}" cy="{357.5}" r="{R*scale[i]*0.85:.2f}" fill="{colors[i]}"/>')
    b.append(mono(1112, 361.5, "MORE", 11, DIM, 1.6))
    defs = f'<linearGradient id="gl"><stop offset="0" stop-color="{ACC}" stop-opacity="0"/><stop offset=".5" stop-color="{ACC_HI}" stop-opacity=".22"/><stop offset="1" stop-color="{ACC}" stop-opacity="0"/></linearGradient>'
    return svg(1200, 409.5, "".join(b), f"{total:,} contributions in the last 12 months, current streak {cur} days, longest {best}", defs=defs)

# ---------------------------------------------------------------- footer
def footer():
    t = "THANKS FOR VISITING"
    pitch = 4.4
    w = text_width(t, pitch)
    b = [dot_text(t, (640 - w) / 2, 34, pitch, 1.9, ACC, delay=0.2),
         sans(320, 104, "Star a repo, open an issue, or just say hi.", 15, MUTED, 400, 0, "middle")]
    return svg(640, 130, "".join(b), "Thanks for visiting", rx=24)

# ---------------------------------------------------------------- avatar (profile picture source)
def avatar():
    import math
    S, c = 500, 250
    b = [f'<rect width="{S}" height="{S}" fill="{BG}"/>', f'<rect width="{S}" height="{S}" fill="url(#grid)"/>']
    n = 90
    for i in range(n):
        a = -math.pi / 2 + 2 * math.pi * i / n
        x, y = c + 222 * math.cos(a), c + 222 * math.sin(a)
        lit = i < int(n * 0.72)
        b.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{3.6 if lit else 2.6}" fill="{ACC if lit else "#262626"}" opacity="{0.35 + 0.65 * i / (n * 0.72) if lit else 1:.2f}"/>')
    pitch, r = 29, 11
    w = text_width("BK", pitch)
    x0, y0 = c - w / 2 - 2, c - 7 * pitch / 2 + 2
    b.append(dot_text("B", x0, y0, pitch, r, WHITE, ghost="rgba(255,255,255,.07)"))
    b.append(dot_text("K", x0 + 6 * pitch, y0, pitch, r, ACC, ghost="rgba(255,255,255,.07)"))
    top = (c, c - 222)
    b.append(f'<g><circle r="22" fill="url(#glow)" opacity=".7"/><circle r="5.5" fill="#fff"/>'
             f'<animateMotion dur="8s" repeatCount="indefinite" path="M{c} {c-222} A222 222 0 1 1 {c-0.01} {c-222}"/></g>')
    defs = grid_defs() + f'<radialGradient id="glow"><stop offset="0" stop-color="{ACC}" stop-opacity=".9"/><stop offset="1" stop-color="{ACC}" stop-opacity="0"/></radialGradient>'
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{S}" height="{S}" viewBox="0 0 {S} {S}" role="img" aria-label="BK logo">'
            f'<title>BK logo</title><defs>{defs}</defs>{"".join(b)}</svg>')

# ---------------------------------------------------------------- main
def write(name, content):
    ASSETS.mkdir(exist_ok=True)
    (ASSETS / name).write_text(content, encoding="utf8")
    print("wrote", name)

if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "all"
    write("stats.svg", stats(get_repos()))
    write("contrib.svg", contrib())
    if mode == "all":
        write("hero.svg", hero()); write("stack.svg", stack()); write("footer.svg", footer()); write("avatar.svg", avatar()); cards(); print("wrote projects/*")
