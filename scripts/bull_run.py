"""Draws assets/bull-run.svg: my avatar stampeding through my contribution graph.

Standard library only. In GitHub Actions it reads live data with GITHUB_TOKEN.
Locally: python scripts/bull_run.py days.json   ([["2026-10-06", 3], ...])
"""
import datetime as dt
import json
import os
import sys
import urllib.request

USER = "arnavquin-svg"
OUT = os.path.join(os.path.dirname(__file__), "..", "assets", "bull-run.svg")
PITCH, CELL, LEFT, TOP = 22, 18, 19, 44
PAINT = ["#f2432d", "#ffb627", "#1fc46a", "#5b74ff", "#a78bfa"]
LEVELS = ["#241f1a", "#5c4038", "#84584c", "#b06f60", "#e08b78"]
BULL = [".#.#.", "#####", "..#..", "..#.."]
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


def draw(days):
    days = sorted(days)
    first = dt.date.fromisoformat(days[0][0])
    start = first - dt.timedelta(days=(first.weekday() + 1) % 7)  # weeks begin on Sunday
    peak = max(max(n for _, n in days), 1)
    cells = []
    for date, n in days:
        week, row = divmod((dt.date.fromisoformat(date) - start).days, 7)
        level = 0 if n == 0 else min(4, 1 + (3 * n) // peak)
        cells.append((week, row, level))
    weeks = cells[-1][0] + 1
    width, height = LEFT * 2 + weeks * PITCH - 4, TOP + 7 * PITCH + 18

    # The route: jog through empty weeks, stomp on every square with a contribution.
    foot = lambda w, r: (LEFT + w * PITCH + CELL / 2 - 27, TOP + r * PITCH + CELL / 2 - 40)
    route, hits, clock = [(0.0, -80, foot(0, 3)[1])], {}, 1.0
    by_week = {}
    for w, r, level in cells:
        if level:
            by_week.setdefault(w, []).append(r)
    for w in range(weeks):
        for r in by_week.get(w, []):
            clock += 1.6
            route.append((clock, *foot(w, r)))
            hits[w, r] = clock
        clock += 0.45
    clock += 1.5
    route.append((clock, width + 40, foot(0, 3)[1]))
    total = max(9.0, min(22.0, clock * 0.22))
    sec = total / clock

    frames = "".join(f"{100 * t / clock:.2f}%{{transform:translate({x:.0f}px,{y:.0f}px)}}" for t, x, y in route)
    css = (
        f"@keyframes run{{{frames}}}"
        "@keyframes hop{50%{transform:translateY(-14px)}}"
        "@keyframes pop{0%{transform:scale(2.1);fill:#fff4e0}5%{transform:scale(1);fill:var(--p)}"
        "55%{fill:var(--p)}70%{fill:var(--c)}}"
        f".run{{animation:run {total:.2f}s linear infinite}}.hop{{animation:hop .34s ease-in-out infinite}}"
        f".pop{{transform-box:fill-box;transform-origin:center;animation:pop {total:.2f}s ease-out infinite}}"
        "@media(prefers-reduced-motion:reduce){*{animation:none!important}}"
    )
    empty, lit = [], []
    for w, r, level in cells:
        pos = f'x="{LEFT + w * PITCH}" y="{TOP + r * PITCH}" width="{CELL}" height="{CELL}" rx="4" fill="{LEVELS[level]}"'
        if level:
            style = f"--c:{LEVELS[level]};--p:{PAINT[(w + r) % 5]};animation-delay:{hits[w, r] * sec:.2f}s"
            lit.append(f'<rect class="pop" {pos} style="{style}"/>')
        else:
            empty.append(f"<rect {pos}/>")
    bull = "".join(
        f'<rect x="{c * 11}" y="{r * 11}" width="11.3" height="11.3" fill="#fff4e0"/>'
        for r, line in enumerate(BULL) for c, ch in enumerate(line) if ch == "#"
    )
    title = f"A pixel bull stampeding through {USER}'s last year of contributions"
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}" '
        f'role="img" aria-label="{title}"><title>{title}</title><style>{css}</style>'
        f'<rect width="{width}" height="{height}" rx="20" fill="#15120f"/>{"".join(empty)}{"".join(lit)}'
        f'<g class="run"><g class="hop">{bull}</g></g></svg>\n'
    )


if __name__ == "__main__":
    data = json.load(open(sys.argv[1])) if len(sys.argv) > 1 else fetch()
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(draw(data))
