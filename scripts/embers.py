"""Draws assets/embers.svg: a year of contributions, each one still burning.

Standard library only. In GitHub Actions it reads live data with GITHUB_TOKEN.
Locally: python scripts/embers.py days.json   ([["2026-10-06", 3], ...])
"""
import datetime as dt
import json
import math
import os
import sys
import urllib.request

USER = "arnavquin-svg"
OUT = os.path.join(os.path.dirname(__file__), "..", "assets", "embers.svg")
WIDTH, HEIGHT, LEFT, TOP, PITCH = 1200, 330, 56, 150, 20.8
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


def wisp(x, y, tall, phase):
    """A thin curl of smoke rising from (x, y)."""
    pts = [(x + math.sin(k * 0.9 + phase) * k * 1.5, y - tall * k / 8) for k in range(9)]
    d = f"M{x:.0f} {y:.0f}"
    for (ax, ay), (bx, by) in zip(pts[1:], pts[2:]):
        d += f"Q{ax:.1f} {ay:.1f} {(ax + bx) / 2:.1f} {(ay + by) / 2:.1f}"
    return d


def draw(days):
    days = sorted(days)
    first = dt.date.fromisoformat(days[0][0])
    start = first - dt.timedelta(days=(first.weekday() + 1) % 7)  # weeks begin on Sunday
    peak = max(max(n for _, n in days), 1)
    dots, smoke, embers = [], [], []
    for i, (date, n) in enumerate(days):
        week, row = divmod((dt.date.fromisoformat(date) - start).days, 7)
        x, y = LEFT + 3 + week * PITCH, TOP + row * PITCH
        if not n:
            dots.append(f"M{x:.1f} {y:.1f}h0")
            continue
        heat = math.sqrt(n / peak)
        delay = f"animation-delay:-{i * 1.7 % 6:.1f}s"
        smoke.append(f'<path class="s" pathLength="1" d="{wisp(x, y, 50 + 80 * heat, i)}" style="{delay}"/>')
        embers.append(f'<circle class="e" cx="{x:.1f}" cy="{y:.1f}" r="{4 + 5 * heat:.1f}" style="{delay}"/>')
    css = (
        "@keyframes e{0%,100%{opacity:.6}50%{opacity:1}}.e{animation:e 3s ease-in-out infinite}"
        "@keyframes s{0%{stroke-dashoffset:1;opacity:0}25%{opacity:.8}100%{stroke-dashoffset:-1;opacity:0}}"
        ".s{stroke-dasharray:1;animation:s 6s ease-out infinite}"
        "@media(prefers-reduced-motion:reduce){*{animation:none!important}}"
    )
    title = f"{USER}'s last year of contributions, each one a glowing ember"
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {HEIGHT}" width="{WIDTH}" height="{HEIGHT}" '
        f'role="img" aria-label="{title}"><title>{title}</title><style>{css}</style>'
        f'<rect width="{WIDTH}" height="{HEIGHT}" fill="#0a0a0a"/><path d="M56 1H1144" stroke="#2a2826" stroke-width="2"/>'
        f'<path d="{"".join(dots)}" stroke="#45413c" stroke-width="4" stroke-linecap="round"/>'
        f'<g fill="none" stroke="#efe9df" stroke-width="1.8" stroke-linecap="round">{"".join(smoke)}</g>'
        f'<g fill="#e0281f">{"".join(embers)}</g></svg>\n'
    )


if __name__ == "__main__":
    data = json.load(open(sys.argv[1])) if len(sys.argv) > 1 else fetch()
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(draw(data))
