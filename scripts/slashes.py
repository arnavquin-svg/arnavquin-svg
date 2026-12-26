"""Draws assets/slashes.svg: a year of contributions, each one an ink slash.

Standard library only. In GitHub Actions it reads live data with GITHUB_TOKEN.
Locally: python scripts/slashes.py days.json   ([["2026-10-06", 3], ...])
"""
import datetime as dt
import json
import math
import os
import sys
import urllib.request

USER = "arnavquin-svg"
OUT = os.path.join(os.path.dirname(__file__), "..", "assets", "slashes.svg")
WIDTH, HEIGHT, LEFT, TOP, PITCH = 1200, 300, 56, 120, 20.8
BLUES = ["#3a63f0", "#6f8ff8", "#2a49c8"]
QUERY = """query($u:String!){user(login:$u){contributionsCollection{
contributionCalendar{weeks{contributionDays{date contributionCount}}}}}}"""


def fetch():
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        json.dumps({"query": QUERY, "variables": {"u": USER}}).encode(),
        {"Authorization": "Bearer " + os.environ["GITHUB_TOKEN"], "User-Agent": USER},
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.load(r)
    if data.get("errors"):
        sys.exit(f"GitHub API error: {data['errors']}")
    cal = data["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    return [(d["date"], d["contributionCount"]) for w in cal["weeks"] for d in w["contributionDays"]]


def slash(x, y, reach, width, seed):
    """An ink stroke through (x, y), thick in the middle and sharp at both ends."""
    angle = math.radians(-62 + (seed * 37 % 25) - 12)
    ux, uy = math.cos(angle), math.sin(angle)
    ax, ay, bx, by = x - ux * reach * 0.35, y - uy * reach * 0.35, x + ux * reach * 0.65, y + uy * reach * 0.65
    cx, cy = (ax + bx) / 2, (ay + by) / 2
    return (
        f"M{ax:.1f} {ay:.1f}Q{cx - uy * width:.1f} {cy + ux * width:.1f} {bx:.1f} {by:.1f}"
        f"Q{cx + uy * width:.1f} {cy - ux * width:.1f} {ax:.1f} {ay:.1f}Z"
    )


def draw(days):
    days = sorted(days)
    first = dt.date.fromisoformat(days[0][0])
    start = first - dt.timedelta(days=(first.weekday() + 1) % 7)  # weeks begin on Sunday
    peak = max(max(n for _, n in days), 1)
    dots, echoes, cuts = [], [], []
    for i, (date, n) in enumerate(days):
        week, row = divmod((dt.date.fromisoformat(date) - start).days, 7)
        x, y = LEFT + 3 + week * PITCH, TOP + row * PITCH
        if not n:
            dots.append(f"M{x:.1f} {y:.1f}h0")
            continue
        heat = math.sqrt(n / peak)
        delay = f"animation-delay:{week * 0.03 + row * 0.05:.2f}s"
        path = slash(x, y, 46 + 74 * heat, 4 + 7 * heat, i)
        echoes.append(f'<path class="m" d="{slash(x + 7, y + 3, 60 + 90 * heat, 1.6, i)}" style="{delay}"/>')
        cuts.append(f'<path class="c" d="{path}" fill="{BLUES[i % 3]}" style="{delay}"/>')
    css = (
        ".c,.m{transform-box:fill-box;transform-origin:0 100%}"
        "@keyframes c{0%{transform:scale(0)}5%,90%{transform:scale(1);opacity:1}100%{transform:scale(1);opacity:0}}"
        "@keyframes m{0%{transform:scale(0);opacity:1}6%{transform:scale(1);opacity:1}30%,100%{transform:scale(1);opacity:.25}}"
        ".c{animation:c 9s cubic-bezier(.1,.9,.2,1) infinite backwards}.m{animation:m 9s cubic-bezier(.1,.9,.2,1) infinite backwards}"
        "@media(prefers-reduced-motion:reduce){*{animation:none!important}}"
    )
    title = f"{USER}'s last year of contributions, each active day an ink slash"
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {HEIGHT}" width="{WIDTH}" height="{HEIGHT}" '
        f'role="img" aria-label="{title}"><title>{title}</title><style>{css}</style>'
        f'<rect width="{WIDTH}" height="{HEIGHT}" fill="#0d0f1c"/>'
        f'<path d="M50 3Q600 6 1150 2Q600 1 50 3Z" fill="#958d87" opacity=".7"/>'
        f'<path d="{"".join(dots)}" stroke="#4b4a57" stroke-width="4" stroke-linecap="round"/>'
        f'{"".join(cuts)}<g fill="#dfe5f3">{"".join(echoes)}</g></svg>\n'
    )


if __name__ == "__main__":
    data = json.load(open(sys.argv[1])) if len(sys.argv) > 1 else fetch()
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(draw(data))
