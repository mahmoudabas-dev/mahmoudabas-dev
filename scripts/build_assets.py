#!/usr/bin/env python3
"""Generate the profile README cards from real GitHub data.

Inputs : data/profile.json, data/contrib.json, data/photo.jpg
Outputs: assets/*.svg, assets/hero.png (raster of assets/hero.svg, because the
         photo cannot be embedded in an SVG that GitHub will render)

Palette is taken from the hero photo: near-black navy ground, bright nebula blue
accent. Every number is fetched from the public GitHub API by scripts/fetch_data.py.
"""
import json, os, subprocess, sys
from collections import Counter

from PIL import Image, ImageOps

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
A = os.path.join(ROOT, "assets")
os.makedirs(A, exist_ok=True)

# --- palette, sampled from data/photo.jpg -------------------------------------
BG      = "#05070e"   # page ground, near black with a blue cast
PANEL   = "#0a1122"   # card / tile fill
BORDER  = "#1b2a45"
ACCENT  = "#3b7bff"   # bright nebula blue
DIM     = "#1d61dc"
DEEP    = "#12306b"
GLOW    = "#8fbcff"
TEXT    = "#cfd8e6"
MUTED   = "#7c8ba3"
MONO = "ui-monospace, SFMono-Regular, 'SF Mono', Menlo, Consolas, 'Liberation Mono', monospace"

# portrait frame, shared by the photo and its dot-matrix twin
PHOTO_CROP = (340, 175, 1135, 1170)   # head and shoulders, 4:5

prof = json.load(open(os.path.join(ROOT, "data/profile.json")))
contrib = json.load(open(os.path.join(ROOT, "data/contrib.json")))


def esc(s):
    return (s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))


def head(w, h, bg=BG):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
            f'viewBox="0 0 {w} {h}" font-family="{MONO}">'
            f'<rect width="{w}" height="{h}" fill="{bg}"/>')


# ---------------------------------------------------------------- portrait
PIX = {
 "M": ["10001","11011","10101","10001","10001","10001","10001"],
 "A": ["01110","10001","10001","11111","10001","10001","10001"],
 "H": ["10001","10001","10001","11111","10001","10001","10001"],
 "O": ["01110","10001","10001","10001","10001","10001","01110"],
 "U": ["10001","10001","10001","10001","10001","10001","01110"],
 "D": ["11110","10001","10001","10001","10001","10001","11110"],
}


def pixel_word(word, x, y, cell, gap=1, fill=ACCENT):
    out, cx = [], x
    for ch in word:
        g = PIX[ch]
        for r, row in enumerate(g):
            for c, v in enumerate(row):
                if v == "1":
                    out.append(f'<rect x="{cx + c*cell}" y="{y + r*cell}" width="{cell-gap}" '
                               f'height="{cell-gap}" fill="{fill}"/>')
        cx += 5 * cell + cell
    return "".join(out)


def crop_photo():
    im = Image.open(os.path.join(ROOT, "data/photo.jpg")).convert("RGB")
    c = im.crop(PHOTO_CROP).resize((800, 1000), Image.LANCZOS)
    out = os.path.join(A, "photo-crop.jpg")
    c.save(out, quality=90, optimize=True)
    return out


def hero():
    """One panel: the photo on the left, the type block beside it."""
    W, H = 1180, 442
    PW, PH = 288, 360                     # 4:5, the same shape as the crop
    PX, PY = 48, 36
    s = head(W, H)
    s += (f'<rect x="{PX-10}" y="{PY-10}" width="{PW+20}" height="{PH+20}" rx="16" '
          f'fill="{ACCENT}" opacity="0.07"/>')
    s += (f'<image href="photo-crop.jpg" x="{PX}" y="{PY}" width="{PW}" height="{PH}" '
          f'preserveAspectRatio="xMidYMid slice" clip-path="inset(0 round 12px)"/>')
    s += (f'<rect x="{PX+0.5}" y="{PY+0.5}" width="{PW-1}" height="{PH-1}" rx="12" '
          f'fill="none" stroke="{BORDER}"/>')
    s += (f'<text x="{PX + PW//2}" y="{PY + PH + 26}" font-size="12" fill="{MUTED}" '
          f'text-anchor="middle" letter-spacing="0.6">github.com/{esc(prof["handle"])}</text>')

    nx = PX + PW + 60
    s += pixel_word("MAHMOUD", nx, 104, 13)
    ty = 104 + 7 * 13 + 53
    s += f'<text x="{nx}" y="{ty}" font-size="20" fill="{TEXT}">Freelance full-stack web developer</text>'
    s += f'<text x="{nx}" y="{ty+31}" font-size="20" fill="{TEXT}">Founder of TED WEB</text>'
    s += f'<circle cx="{nx+5}" cy="{ty+66}" r="4" fill="{ACCENT}"/>'
    s += (f'<text x="{nx+20}" y="{ty+71}" font-size="15" fill="{MUTED}">'
          f'Egypt \u00b7 bilingual Arabic / English builds</text>')
    s += '</svg>'
    open(os.path.join(A, "hero.svg"), "w").write(s)


def render_hero_png():
    """GitHub renders <img> from a repo reliably; a photo inside an SVG does not.
    So the hero ships as a 2x PNG produced from hero.svg."""
    chrome = next((c for c in ("google-chrome", "chromium", "chromium-browser")
                   if subprocess.run(["which", c], capture_output=True).returncode == 0), None)
    if not chrome:
        print("no chrome found, keeping the existing hero.png", file=sys.stderr)
        return
    subprocess.run([chrome, "--headless=new", "--disable-gpu", "--no-sandbox",
                    "--hide-scrollbars", "--force-device-scale-factor=2",
                    "--window-size=1180,442",
                    f"--screenshot={os.path.join(A, 'hero.png')}",
                    f"file://{os.path.join(A, 'hero.svg')}"],
                   check=True, capture_output=True)
    print("hero.png", Image.open(os.path.join(A, "hero.png")).size)


# ---------------------------------------------------------------- git log
def gitlog():
    rows = prof["commits"][:6]
    W = 1180
    rh = 34
    H = 44 + rh * len(rows) + 8
    s = head(W, H)
    s += f'<text x="20" y="26" font-size="14" fill="{MUTED}">git log --graph --all</text>'
    y = 44
    for i, c in enumerate(rows):
        cy = y + rh*i + 12
        if i < len(rows) - 1:
            s += f'<line x1="27" y1="{cy+6}" x2="27" y2="{cy+rh-6}" stroke="{DEEP}" stroke-width="2"/>'
        s += f'<circle cx="27" cy="{cy}" r="5" fill="{ACCENT}"/>'
        msg = c["msg"]
        if len(msg) > 76:
            cut = msg[:76]
            if " " in cut[40:]:
                cut = cut[:cut.rfind(" ")]
            msg = cut.rstrip(" ,;:") + " ..."
        s += (f'<text x="46" y="{cy+5}" font-size="14.5">'
              f'<tspan fill="{ACCENT}">{c["sha"]}</tspan>'
              f'<tspan fill="{MUTED}">  {esc(c["repo"])}</tspan>'
              f'<tspan fill="{TEXT}">  {esc(msg)}</tspan></text>')
        s += f'<text x="{W-20}" y="{cy+5}" font-size="12" fill="{MUTED}" text-anchor="end">{c["date"]}</text>'
    s += "</svg>"
    open(os.path.join(A, "gitlog.svg"), "w").write(s)


# ---------------------------------------------------------------- stack
STACK = [
    ("html5", "HTML", "#e34f26"),
    ("css", "CSS", "#663399"),
    ("javascript", "JavaScript", "#f7df1e"),
    ("typescript", "TypeScript", "#3178c6"),
    ("react", "React", "#61dafb"),
    ("nextdotjs", "Next.js", "#ffffff"),
    ("nodedotjs", "Node.js", "#5fa04e"),
    ("php", "PHP", "#777bb4"),
    ("git", "Git", "#f05032"),
]


def icon_path(slug):
    cache = os.path.join(ROOT, "data/icons")
    os.makedirs(cache, exist_ok=True)
    f = os.path.join(cache, slug + ".svg")
    if not os.path.exists(f):
        subprocess.run(["curl", "-sSL", "--max-time", "25", "-o", f,
                        f"https://cdn.simpleicons.org/{slug}"], check=True)
    txt = open(f, encoding="utf-8").read()
    i = txt.find("<path")
    j = txt.find("/>", i)
    return txt[i:j+2]


def stack():
    W, H = 1180, 150
    tw, th = 116, 118
    gap = (W - 40 - tw * len(STACK)) / (len(STACK) - 1)
    s = head(W, H)
    s += f'<text x="20" y="26" font-size="14" fill="{MUTED}">ls ~/stack</text>'
    for i, (slug, label, color) in enumerate(STACK):
        x = 20 + i * (tw + gap)
        y = 40
        s += (f'<rect x="{x:.1f}" y="{y}" width="{tw}" height="{th}" rx="10" fill="{PANEL}" '
              f'stroke="{BORDER}"/>')
        p = icon_path(slug)
        s += (f'<g transform="translate({x + tw/2 - 21:.1f},{y + 22}) scale(1.75)" fill="{color}">'
              f'<svg width="24" height="24" viewBox="0 0 24 24">{p}</svg></g>')
        s += (f'<text x="{x + tw/2:.1f}" y="{y + th - 18}" font-size="12" fill="{TEXT}" '
              f'text-anchor="middle">{label}</text>')
    s += "</svg>"
    open(os.path.join(A, "stack.svg"), "w").write(s)


# ---------------------------------------------------------------- stats
def stats():
    tot_contrib = sum(d.get("count", 0) for d in contrib)
    active = sum(1 for d in contrib if d.get("count", 0) > 0)
    commits = prof["stats"]["commits"]
    repos = prof["public_repos"]
    best = cur = 0
    for d in contrib:
        if d.get("count", 0) > 0:
            cur += 1
            best = max(best, cur)
        else:
            cur = 0
    bars = [("contributions", tot_contrib), ("commits", commits),
            ("repos", repos), ("active days", active), ("longest streak", best)]
    W, H = 1180, 290
    s = head(W, H)
    s += f'<text x="20" y="26" font-size="14" fill="{MUTED}">github stats · public data</text>'
    maxv = max(v for _, v in bars)
    cell = 15
    slot = W / len(bars)
    base = H - 52
    for i, (label, v) in enumerate(bars):
        cx = slot * i + slot / 2
        n = max(1, round(v / maxv * 8))
        for k in range(n):
            y = base - (k + 1) * cell - k * 4
            fill = ACCENT if k < n - 1 else GLOW
            s += f'<rect x="{cx - 32:.1f}" y="{y}" width="64" height="{cell}" rx="2" fill="{fill}"/>'
        s += (f'<text x="{cx:.1f}" y="{base - n*cell - (n-1)*4 - 14}" font-size="22" '
              f'fill="{TEXT}" text-anchor="middle">{v}</text>')
        s += (f'<text x="{cx:.1f}" y="{base + 26}" font-size="13.5" fill="{MUTED}" '
              f'text-anchor="middle">{label}</text>')
    s += f'<line x1="20" y1="{base}" x2="{W-20}" y2="{base}" stroke="{BORDER}"/>'
    s += "</svg>"
    open(os.path.join(A, "stats.svg"), "w").write(s)


# ---------------------------------------------------------------- heatmap
def heatmap():
    W, H = 1180, 236
    cell, gap = 14, 3
    x0, y0 = 48, 66
    days = contrib
    weeks = [days[i:i+7] for i in range(0, len(days), 7)]
    levels = [PANEL, DEEP, DIM, ACCENT, GLOW]
    s = head(W, H)
    s += f'<text x="20" y="26" font-size="14" fill="{MUTED}">contribution streak · last 12 months</text>'
    for r in range(7):
        if r % 2 == 1:
            s += (f'<text x="40" y="{y0 + r*(cell+gap) + cell - 3}" font-size="11.5" fill="{MUTED}" '
                  f'text-anchor="end">{["Sun","Mon","Tue","Wed","Thu","Fri","Sat"][r]}</text>')
    months = {}
    for wi, wk in enumerate(weeks):
        for di, d in enumerate(wk):
            lvl = d.get("level", 0)
            s += (f'<rect x="{x0 + wi*(cell+gap)}" y="{y0 + di*(cell+gap)}" width="{cell}" '
                  f'height="{cell}" rx="2" fill="{levels[lvl]}"/>')
        if wk and wk[0]["date"][:7] not in months:
            months[wk[0]["date"][:7]] = wi
    last = -9
    for m, wi in sorted(months.items(), key=lambda kv: kv[1]):
        if wi - last < 4:
            continue
        last = wi
        name = ["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"][int(m[5:7])-1]
        s += f'<text x="{x0 + wi*(cell+gap)}" y="{y0 - 12}" font-size="12" fill="{MUTED}">{name}</text>'
    tot = sum(d.get("count", 0) for d in days)
    active = sum(1 for d in days if d.get("count", 0) > 0)
    best = cur = 0
    for d in days:
        if d.get("count", 0) > 0:
            cur += 1; best = max(best, cur)
        else:
            cur = 0
    run = 0
    for d in reversed(days):
        if d.get("count", 0) > 0:
            run += 1
        else:
            if d is days[-1]:
                continue
            break
    rx = x0 + len(weeks) * (cell + gap) + 52
    rows = [("contributions", f"{tot}"), ("active days", f"{active}"),
            ("longest streak", f"{best} days"), ("current streak", f"{run} day" + ("" if run == 1 else "s"))]
    for i, (k, v) in enumerate(rows):
        y = y0 + 6 + i * 44
        s += f'<text x="{rx}" y="{y}" font-size="12.5" fill="{MUTED}">{k}</text>'
        s += f'<text x="{rx}" y="{y+22}" font-size="20" fill="{TEXT}">{v}</text>'
    s += (f'<text x="{rx}" y="{y0 + 6 + 4*44}" font-size="11.5" fill="{MUTED}">'
          f'public contributions only</text>')
    s += "</svg>"
    open(os.path.join(A, "heatmap.svg"), "w").write(s)


# ---------------------------------------------------------------- footer bar
def pushbar():
    W, H = 1180, 92
    s = head(W, H)
    s += f'<text x="20" y="30" font-size="13" fill="{MUTED}">$ git push origin main</text>'
    s += f'<text x="20" y="52" font-size="13" fill="{TEXT}">Writing objects: 100% done.</text>'
    for i in range(88):
        s += f'<rect x="{20 + i*13}" y="66" width="10" height="10" rx="2" fill="{ACCENT}"/>'
    s += "</svg>"
    open(os.path.join(A, "push.svg"), "w").write(s)


# ---------------------------------------------------------------- social badges
SOCIALS = [
    ("github", "GitHub", "#ffffff"),
    ("globe", "Portfolio", "#ffffff"),
    ("gmail", "Email", ACCENT),
]

INLINE_ICONS = {
    "globe": ('<g fill="none" stroke="{color}" stroke-width="1.7" stroke-linecap="round">'
              '<circle cx="12" cy="12" r="9"/><ellipse cx="12" cy="12" rx="4.2" ry="9"/>'
              '<path d="M3.2 12h17.6"/><path d="M4.6 7.2h14.8"/><path d="M4.6 16.8h14.8"/></g>'),
}


def badges():
    for slug, label, color in SOCIALS:
        if slug in INLINE_ICONS:
            glyph = INLINE_ICONS[slug].replace("{color}", color)
        else:
            glyph = f'<g fill="{color}">{icon_path(slug)}</g>'
        W, H = 150, 44
        s = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
             f'font-family="{MONO}">'
             f'<rect x="0.5" y="0.5" width="{W-1}" height="{H-1}" rx="8" fill="{PANEL}" stroke="{BORDER}"/>'
             f'<g transform="translate(14,10)"><svg width="24" height="24" viewBox="0 0 24 24">{glyph}</svg></g>'
             f'<text x="48" y="28" font-size="14" fill="{TEXT}">{label}</text></svg>')
        open(os.path.join(A, f"badge-{slug}.svg"), "w").write(s)


def dot():
    open(os.path.join(A, "dot.svg"), "w").write(
        f'<svg xmlns="http://www.w3.org/2000/svg" width="11" height="11" viewBox="0 0 11 11">'
        f'<rect width="11" height="11" rx="2" fill="{ACCENT}"/></svg>')


if __name__ == "__main__":
    crop_photo()
    hero()
    if "--skip-hero" not in sys.argv:
        render_hero_png()
    gitlog(); stack(); stats(); heatmap(); pushbar(); badges(); dot()
    print("wrote:", sorted(os.listdir(A)))
