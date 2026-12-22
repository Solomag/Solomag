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

CARDS = ["Solomag/tesl-reborn-android", "Solomag/scryfall-toolkit",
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
    dates = {(c, d["weekday"]): d["date"] for c, w in enumerate(weeks) for d in w["contributionDays"]}
    for c, row, n in sorted(days, key=lambda d: d[0] + d[1]):
        if n >= top * 0.3:
            x, y = ox + (c - row) * tw, oy + (c + row) * th
            ty = y - n * hmax / top + th
            dt = dates[(c, row)]
            shapes.append(f'<g font-family="Segoe UI,Arial,sans-serif" text-anchor="middle" fill="#ffffff">'
                          f'<text x="{x}" y="{ty}" font-size="12" font-weight="700">{n}</text>'
                          f'<text x="{x}" y="{ty + 12}" font-size="9" fill-opacity="0.85">{dt[8:]}.{dt[5:7]}</text></g>')
    first, last = weeks[0]["contributionDays"][0]["date"], weeks[-1]["contributionDays"][-1]["date"]
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">
{"".join(shapes)}
<g font-family="Segoe UI,Ubuntu,Helvetica,Arial,sans-serif" fill="#8b949e">
<text x="{W - 20}" y="30" font-size="22" font-weight="600" fill="#2f81f7" text-anchor="end">{total}</text>
<text x="{W - 20}" y="50" font-size="12" text-anchor="end">contributions · {first[5:].replace("-", ".")}–{last[5:].replace("-", ".")}</text>
<text x="{W - 20}" y="66" font-size="12" text-anchor="end">one bar = one day, height = commits, PRs, issues</text>
</g></svg>'''
    (README.parent / "cards" / "activity.svg").write_text(svg, encoding="utf-8")


def activity_snake(n_weeks=5):
    q = 'query{user(login:"%s"){contributionsCollection{contributionCalendar{weeks{contributionDays{date contributionCount weekday}}}}}}' % USER
    r = json.loads(subprocess.run(["gh", "api", "graphql", "-f", f"query={q}"], capture_output=True,
                                  text=True, encoding="utf-8", check=True).stdout)
    weeks = r["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"][-n_weeks:]
    cs, gap, L, T = 30, 6, 60, 34
    levels = ["#161b22", "#0e4429", "#006d32", "#26a641", "#39d353"]
    counts = sorted(d["contributionCount"] for w in weeks for d in w["contributionDays"] if d["contributionCount"])
    qs = [counts[int(len(counts) * k / 4)] for k in (1, 2, 3)] if counts else [1, 2, 3]

    def level(n):
        return 0 if n == 0 else 1 + sum(n >= t for t in qs)

    cells = []  # snake order: week by week, alternating direction
    for r_, w in enumerate(weeks):
        ds = w["contributionDays"]
        ds = ds if r_ % 2 == 0 else ds[::-1]
        for d in ds:
            cells.append((L + d["weekday"] * (cs + gap), T + r_ * (cs + gap), d))
    N, seg, pause = len(cells), 5, 8
    steps = N + seg + pause
    dur = steps * 0.22
    kt = ";".join(f"{s / steps:.4f}" for s in range(steps)) + ";1"
    out = []
    for i, (x, y, d) in enumerate(cells):
        lv = level(d["contributionCount"])
        title = f'<title>{d["date"]}: {d["contributionCount"]}</title>'
        if lv:
            t1, t2 = (i + 1) / steps, (N + seg + 2) / steps
            out.append(f'<rect x="{x}" y="{y}" width="{cs}" height="{cs}" rx="6" fill="{levels[lv]}">{title}'
                       f'<animate attributeName="fill" values="{levels[lv]};{levels[0]};{levels[lv]}" keyTimes="0;{t1:.4f};{t2:.4f}" '
                       f'calcMode="discrete" dur="{dur:.2f}s" repeatCount="indefinite"/></rect>')
        else:
            out.append(f'<rect x="{x}" y="{y}" width="{cs}" height="{cs}" rx="6" fill="{levels[0]}">{title}</rect>')
    for k in range(seg):
        pos = [cells[min(max(s - k, 0), N - 1)] for s in range(steps)]
        vis = ["1" if 0 <= s - k < N + k and s < N + seg else "0" for s in range(steps)]
        xs = ";".join(str(p[0] + 3) for p in pos) + f";{pos[-1][0] + 3}"
        ys = ";".join(str(p[1] + 3) for p in pos) + f";{pos[-1][1] + 3}"
        op = ";".join(vis) + ";0"
        a = f'calcMode="discrete" keyTimes="{kt}" dur="{dur:.2f}s" repeatCount="indefinite"'
        out.append(f'<rect width="{cs - 6}" height="{cs - 6}" rx="{8 if k == 0 else 5}" fill="#2f81f7" fill-opacity="{1 - k * 0.15:.2f}">'
                   f'<animate attributeName="x" values="{xs}" {a}/><animate attributeName="y" values="{ys}" {a}/>'
                   f'<animate attributeName="opacity" values="{op}" {a}/></rect>')
    font = 'font-family="Segoe UI,Ubuntu,Helvetica,Arial,sans-serif" fill="#8b949e"'
    heads = "".join(f'<text x="{L + i * (cs + gap) + cs / 2}" y="{T - 10}" text-anchor="middle">{n}</text>'
                    for i, n in enumerate(["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"]))
    rows = "".join(f'<text x="{L - 10}" y="{T + i * (cs + gap) + cs / 2 + 4}" text-anchor="end">'
                   f'{w["contributionDays"][0]["date"][8:]}.{w["contributionDays"][0]["date"][5:7]}</text>' for i, w in enumerate(weeks))
    total = sum(d["contributionCount"] for w in weeks for d in w["contributionDays"])
    W = L + 7 * (cs + gap) + 190
    H = T + n_weeks * (cs + gap) + 6
    best = max((d for w in weeks for d in w["contributionDays"]), key=lambda d: d["contributionCount"])
    side = (f'<text x="{W - 10}" y="{T + 20}" text-anchor="end" font-size="26" font-weight="600" fill="#39d353">{total}</text>'
            f'<text x="{W - 10}" y="{T + 40}" text-anchor="end">contributions in 5 weeks</text>'
            f'<text x="{W - 10}" y="{T + 70}" text-anchor="end">best day: {best["contributionCount"]}</text>'
            f'<text x="{W - 10}" y="{T + 86}" text-anchor="end">{best["date"][8:]}.{best["date"][5:7]}</text>'
            + "".join(f'<rect x="{W - 10 - (5 - i) * 16}" y="{T + 110}" width="12" height="12" rx="3" fill="{c}"/>' for i, c in enumerate(levels))
            + f'<text x="{W - 94}" y="{T + 120}" text-anchor="end" font-size="10">less</text>'
            f'<text x="{W - 10}" y="{T + 136}" text-anchor="end" font-size="10">more</text>')
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">'
           f'<g {font} font-size="11">{heads}{rows}{side}</g>{"".join(out)}</svg>')
    (README.parent / "cards" / "activity.svg").write_text(svg, encoding="utf-8")


def get_json(url):
    import urllib.request
    req = urllib.request.Request(url, headers={"User-Agent": "profile-stats"})
    with urllib.request.urlopen(req, timeout=30) as f:
        return json.load(f)


def gh_json(*args):
    return json.loads(subprocess.run(["gh", "api", *args], capture_output=True,
                                     text=True, encoding="utf-8", check=True).stdout)


def font_css():
    """Inline Inter (latin subset) so the card looks the same everywhere: <img> SVGs can't load web fonts."""
    import base64
    import urllib.request
    ua = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/130.0 Safari/537.36"}
    css = urllib.request.urlopen(urllib.request.Request(
        "https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700&text="
        "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz%26%C2%B7%E2%98%85%2C.-%20",
        headers=ua), timeout=30).read().decode()
    out = []
    for w, url in re.findall(r"font-weight: (\d+);\s*src: url\((\S+?)\)", css):
        data = base64.b64encode(urllib.request.urlopen(urllib.request.Request(url, headers=ua), timeout=30).read()).decode()
        out.append(f"@font-face{{font-family:Inter;font-weight:{w};src:url(data:font/woff2;base64,{data})}}")
    return "".join(out)


def impact():
    mods = [m for m in get_json("https://mods.windhawk.net/catalog.json")["mods"].values()
            if m.get("metadata", {}).get("author") == "Solo_mag"]
    wh_users = sum(m["details"]["users"] for m in mods)
    votes = sum(m["details"]["ratingUsers"] for m in mods)
    stars = sum(m["details"]["rating"] * m["details"]["ratingUsers"] for m in mods) / max(votes, 1) / 2
    downloads = sum(a["download_count"] for r in ("LibreRadio", "GaGa", "scryfall-toolkit", "TidalConnectTailscale", "tesl-reborn-android")
                    for rel in gh_json(f"repos/{USER}/{r}/releases?per_page=100") for a in rel["assets"])
    amo = get_json("https://addons.mozilla.org/api/v5/addons/addon/scryfall-toolkit/")["average_daily_users"]
    import urllib.request
    cws = urllib.request.Request(
        "https://chromewebstore.google.com/detail/ofpociogpmmgfjgjnfppnllabhjjnclf?hl=en",
        headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/130.0 Safari/537.36",
                 "Accept-Language": "en"})
    m = None
    for _ in range(3):
        try:
            with urllib.request.urlopen(cws, timeout=30) as f:
                m = re.search(r">([\d,]+)\s+users?<", f.read().decode("utf-8", "replace"))
        except OSError:
            pass
        if m:
            break
    if not m:  # store sometimes serves a page without the count: keep the last known value
        old = pathlib.Path("cards/impact.svg")
        m = old.exists() and re.search(r">([\d,]+) Chrome", old.read_text(encoding="utf-8"))
    chrome = int(m.group(1).replace(",", "")) if m else 0
    prs = gh_json("-X", "GET", "search/issues", "-f",
                  f"q=author:{USER} is:pr is:merged is:public -user:{USER}")["total_count"]
    tiles = [
        (wh_users, "Windhawk mod users", f"{len(mods)} mods · {stars:.1f} ★"),
        (downloads, "app downloads", "LibreRadio, GaGa & more"),
        (prs, "PRs merged upstream", "TidaLuna, luna-plugins & more"),
        (amo + chrome, "extension users", f"{chrome} Chrome · {amo} Firefox"),
    ]
    tw, th, g = 200, 112, 10
    W = 4 * tw + 3 * g
    parts = []
    for i, (num, label, sub) in enumerate(tiles):
        x = i * (tw + g)
        cx = x + tw / 2
        parts.append(f'<rect x="{x + .5}" y=".5" width="{tw - 1}" height="{th - 1}" rx="12" fill="#2f81f7" fill-opacity="0.06" stroke="#8b949e" stroke-opacity="0.3"/>'
                     f'<text x="{cx}" y="50" text-anchor="middle" font-size="34" font-weight="700" fill="#2f81f7" letter-spacing="-1">{num}</text>'
                     f'<text x="{cx}" y="76" text-anchor="middle" font-size="13" font-weight="600" fill="#8b949e">{esc(label)}</text>'
                     f'<text x="{cx}" y="95" text-anchor="middle" font-size="11" fill="#8b949e" fill-opacity="0.75">{esc(sub)}</text>')
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{th}" viewBox="0 0 {W} {th}">'
           f'<style>{font_css()}</style>'
           f'<g font-family="Inter,Segoe UI,Helvetica,Arial,sans-serif">{"".join(parts)}</g></svg>')
    (README.parent / "cards").mkdir(exist_ok=True)
    (README.parent / "cards" / "impact.svg").write_text(svg, encoding="utf-8")


def upstream(min_stars=250):
    """Bigger open-source projects with merged PRs, most-starred first."""
    counts = {}
    for page in range(1, 11):
        res = gh_json("-X", "GET", "search/issues", "-f",
                      f"q=author:{USER} is:pr is:merged is:public -user:{USER}",
                      "-f", "per_page=100", "-f", f"page={page}")
        for i in res["items"]:
            repo = i["repository_url"].split("/repos/")[1]
            counts[repo] = counts.get(repo, 0) + 1
        if len(res["items"]) < 100:
            break
    rows = []
    for repo, n in counts.items():
        r = gh_json(f"repos/{repo}")
        if r["stargazers_count"] >= min_stars and not r["private"]:
            rows.append((r["stargazers_count"], r["full_name"], r["html_url"], n))
    rows.sort(reverse=True)
    out = []
    for stars, name, url, n in rows:
        k = f"{stars / 1000:.1f}k".replace(".0k", "k") if stars >= 1000 else str(stars)
        pr = f"https://github.com/{name}/pulls?q=is%3Apr+is%3Amerged+author%3A{USER}"
        out.append(f"| [**{name}**]({url}) | ★ {k} | [{n} merged PR{'s' * (n != 1)}]({pr}) |")
    return ["| Project | Stars | My work |", "|---|---|---|"] + out


impact()

text = README.read_text(encoding="utf-8")
text = re.sub(r"(<!-- upstream:start -->\n).*?(<!-- upstream:end -->)",
              lambda m: m.group(1) + "\n".join(upstream()) + "\n" + m.group(2),
              text, flags=re.S)
new = re.sub(r"(<!-- recent:start -->\n).*?(<!-- recent:end -->)",
             lambda m: m.group(1) + "\n".join(lines) + "\n" + m.group(2),
             text, flags=re.S)
README.write_text(new, encoding="utf-8")
