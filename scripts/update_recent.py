"""Fill the README's recent-contributions block with the latest merged PRs to other people's repos."""
import json
import pathlib
import re
import subprocess

USER = "Solomag"
LIMIT = 6
README = pathlib.Path(__file__).resolve().parent.parent / "README.md"

out = subprocess.run(
    ["gh", "api", "-X", "GET", "search/issues",
     "-f", f"q=author:{USER} is:pr is:merged is:public -user:{USER}",
     "-f", "sort=updated", "-f", "per_page=30"],
    capture_output=True, text=True, encoding="utf-8", check=True).stdout
items = json.loads(out)["items"]
items.sort(key=lambda i: i["pull_request"]["merged_at"], reverse=True)

lines = []
for i in items[:LIMIT]:
    repo = i["repository_url"].split("/repos/")[1]
    date = i["pull_request"]["merged_at"][:10]
    title = i["title"].replace("|", "\\|")
    lines.append(f"- [{title}]({i['html_url']}) — **{repo.split('/')[1]}** · {date}")

CARDS = ["ssorgatem/tesl-reborn-android", "Solomag/scryfall-toolkit",
         "Solomag/lunatic-ui", "Solomag/LibreRadio"]
LANG_COLORS = {"Kotlin": "#A97BFF", "TypeScript": "#3178C6", "JavaScript": "#F1E05A",
               "C#": "#178600", "Java": "#B07219", "Python": "#3572A5"}


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def wrap(text, width=52, lines=2):
    words, out, cur = text.split(), [], ""
    for w in words:
        if len(cur) + len(w) + 1 > width:
            out.append(cur)
            cur = w
            if len(out) == lines:
                break
        else:
            cur = f"{cur} {w}".strip()
    else:
        out.append(cur)
    if len(out) == lines and len(" ".join(out)) < len(text):
        out[-1] = out[-1].rstrip(".,") + "…"
    return out[:lines]


def card(full):
    r = json.loads(subprocess.run(["gh", "api", f"repos/{full}"], capture_output=True,
                                  text=True, encoding="utf-8", check=True).stdout)
    name, lang = r["name"], r.get("language") or ""
    desc = wrap(r.get("description") or "")
    tspans = "".join(f'<tspan x="20" dy="{0 if i == 0 else 18}">{esc(l)}</tspan>'
                     for i, l in enumerate(desc))
    owner = "" if r["owner"]["login"] == USER else f'<tspan fill="#8b949e" font-weight="400">{esc(r["owner"]["login"])}/</tspan>'
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="400" height="120" viewBox="0 0 400 120">
<rect x="0.5" y="0.5" width="399" height="119" rx="8" fill="none" stroke="#8b949e" stroke-opacity="0.35"/>
<g font-family="Segoe UI,Ubuntu,Helvetica,Arial,sans-serif">
<text x="20" y="32" font-size="16" font-weight="600" fill="#2f81f7">{owner}{esc(name)}</text>
<text x="20" y="58" font-size="13" fill="#8b949e">{tspans}</text>
<circle cx="26" cy="100" r="6" fill="{LANG_COLORS.get(lang, '#8b949e')}"/>
<text x="38" y="104" font-size="12" fill="#8b949e">{esc(lang)}</text>
<text x="380" y="104" font-size="12" fill="#8b949e" text-anchor="end">★ {r["stargazers_count"]}</text>
</g></svg>'''
    path = README.parent / "cards" / f"{name}.svg"
    path.parent.mkdir(exist_ok=True)
    path.write_text(svg, encoding="utf-8")




def activity():
    q = 'query{user(login:"%s"){contributionsCollection{contributionCalendar{weeks{contributionDays{date contributionCount}}}}}}' % USER
    r = json.loads(subprocess.run(["gh", "api", "graphql", "-f", f"query={q}"], capture_output=True,
                                  text=True, encoding="utf-8", check=True).stdout)
    weeks = r["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
    days = [d for w in weeks for d in w["contributionDays"]][-31:]
    W, H, L, T, B = 820, 200, 40, 20, 30
    top = max(max(d["contributionCount"] for d in days), 1)
    pw, ph = W - L - 15, H - T - B
    pts = [(L + i * pw / 30, T + ph - d["contributionCount"] * ph / top) for i, d in enumerate(days)]
    line = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
    area = f"{L},{T + ph} {line} {pts[-1][0]:.1f},{T + ph}"
    grid = "".join(f'<line x1="{L}" x2="{W - 15}" y1="{T + ph * k / 4:.1f}" y2="{T + ph * k / 4:.1f}" stroke="#8b949e" stroke-opacity="0.2"/>'
                   f'<text x="{L - 6}" y="{T + ph * k / 4 + 4:.1f}" text-anchor="end">{round(top * (4 - k) / 4)}</text>' for k in range(5))
    labels = "".join(f'<text x="{pts[i][0]:.1f}" y="{H - 8}" text-anchor="middle">{days[i]["date"][5:].replace("-", ".")}</text>'
                     for i in range(0, 31, 5))
    dots = "".join(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="2.5" fill="#2f81f7"/>' for x, y in pts)
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">
<g font-family="Segoe UI,Ubuntu,Helvetica,Arial,sans-serif" font-size="11" fill="#8b949e">{grid}{labels}</g>
<polygon points="{area}" fill="#2f81f7" fill-opacity="0.15"/>
<polyline points="{line}" fill="none" stroke="#2f81f7" stroke-width="2" stroke-linejoin="round"/>{dots}
</svg>'''
    (README.parent / "cards" / "activity.svg").write_text(svg, encoding="utf-8")


def shade(hex_, k):
    r, g, b = (int(hex_[i:i + 2], 16) for i in (1, 3, 5))
    return "#%02x%02x%02x" % (int(r * k), int(g * k), int(b * k))


def activity3d(n_weeks=5):
    q = 'query{user(login:"%s"){contributionsCollection{contributionCalendar{weeks{contributionDays{date contributionCount weekday}}}}}}' % USER
    r = json.loads(subprocess.run(["gh", "api", "graphql", "-f", f"query={q}"], capture_output=True,
                                  text=True, encoding="utf-8", check=True).stdout)
    weeks = r["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"][-n_weeks:]
    days = [(c, d["weekday"], d["contributionCount"]) for c, w in enumerate(weeks) for d in w["contributionDays"]]
    top = max(max(n for _, _, n in days), 1)
    total = sum(n for _, _, n in days)
    tw, th, hmax = 34, 17, 130
    ox, oy = 7 * tw + 60, hmax + 40
    W, H = (n_weeks + 7) * tw + 90, oy + (n_weeks + 7) * th + 50
    shapes = []
    for c, row, n in sorted(days, key=lambda d: d[0] + d[1]):
        x, y = ox + (c - row) * tw, oy + (c + row) * th
        h = n * hmax / top
        if n:
            base = ["#9ec5fe", "#6ea8fe", "#2f81f7", "#1f6feb"][min(3, int(4 * n / (top + 1)))]
        else:
            base = "#3d444d"
        t = y - h
        top_face = f"{x},{t} {x + tw},{t + th} {x},{t + 2 * th} {x - tw},{t + th}"
        left = f"{x - tw},{t + th} {x},{t + 2 * th} {x},{y + 2 * th} {x - tw},{y + th}"
        right = f"{x + tw},{t + th} {x},{t + 2 * th} {x},{y + 2 * th} {x + tw},{y + th}"
        shapes.append(f'<polygon points="{left}" fill="{shade(base, 0.6)}"/>'
                      f'<polygon points="{right}" fill="{shade(base, 0.78)}"/>'
                      f'<polygon points="{top_face}" fill="{base}" stroke="#0d1117" stroke-opacity="0.25"/>')
    names = {1: "Mon", 3: "Wed", 5: "Fri"}
    for row, nm in names.items():
        shapes.append(f'<text x="{ox - row * tw - tw - 6}" y="{oy + row * th + th + 4}" text-anchor="end" font-size="11" fill="#8b949e" font-family="Segoe UI,Arial,sans-serif">{nm}</text>')
    for c, w in enumerate(weeks):
        d = w["contributionDays"][0]["date"]
        shapes.append(f'<text x="{ox + (c - 7) * tw + 10}" y="{oy + (c + 7) * th + th + 10}" font-size="11" fill="#8b949e" font-family="Segoe UI,Arial,sans-serif">wk {d[8:]}.{d[5:7]}</text>')
    for c, row, n in sorted(days, key=lambda d: d[0] + d[1]):
        if n >= top * 0.3:
            x, y = ox + (c - row) * tw, oy + (c + row) * th
            shapes.append(f'<text x="{x}" y="{y - n * hmax / top + th + 5}" text-anchor="middle" font-size="12" font-weight="700" fill="#ffffff" font-family="Segoe UI,Arial,sans-serif">{n}</text>')
    first, last = weeks[0]["contributionDays"][0]["date"], weeks[-1]["contributionDays"][-1]["date"]
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">
{"".join(shapes)}
<g font-family="Segoe UI,Ubuntu,Helvetica,Arial,sans-serif" fill="#8b949e">
<text x="{W - 20}" y="30" font-size="22" font-weight="600" fill="#2f81f7" text-anchor="end">{total}</text>
<text x="{W - 20}" y="50" font-size="12" text-anchor="end">contributions · {first[5:].replace("-", ".")}–{last[5:].replace("-", ".")}</text>
<text x="{W - 20}" y="66" font-size="12" text-anchor="end">one bar = one day, height = commits, PRs, issues</text>
</g></svg>'''
    (README.parent / "cards" / "activity.svg").write_text(svg, encoding="utf-8")


activity3d()

text = README.read_text(encoding="utf-8")
new = re.sub(r"(<!-- recent:start -->\n).*?(<!-- recent:end -->)",
             lambda m: m.group(1) + "\n".join(lines) + "\n" + m.group(2),
             text, flags=re.S)
README.write_text(new, encoding="utf-8")
