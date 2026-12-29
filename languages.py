"""Draws languages.svg from the code in my public GitHub repos."""
import json, os, sys, urllib.request
from datetime import datetime, timezone

USER = "arafdewann"
COLORS = ["#ffd84a", "#ff6a4d", "#7fd1ff", "#fff6e0", "#7be0a3", "#ff9fc6"]


def get(url):
    req = urllib.request.Request(url, headers={"Accept": "application/vnd.github+json", "User-Agent": USER})
    if os.environ.get("GITHUB_TOKEN"):
        req.add_header("Authorization", "Bearer " + os.environ["GITHUB_TOKEN"])
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def collect():
    totals, count, page = {}, 0, 1
    while True:
        repos = get(f"https://api.github.com/users/{USER}/repos?per_page=100&page={page}")
        for repo in repos:
            if repo["fork"]:
                continue
            count += 1
            for lang, size in get(repo["languages_url"]).items():
                totals[lang] = totals.get(lang, 0) + size
        if len(repos) < 100:
            return totals, count
        page += 1


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;")


def draw(totals, count):
    whole = sum(totals.values())
    if not whole:
        sys.exit("No code found, keeping the old picture.")
    top = sorted(totals.items(), key=lambda x: -x[1])[:6]
    h = 100 + len(top) * 68
    today = datetime.now(timezone.utc).strftime("%d %b %Y").lstrip("0")
    label = ", ".join(f"{esc(n)} {v / whole * 100:.0f}%" for n, v in top)
    out = [f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 840 {h}" role="img" aria-labelledby="t">
<title id="t">Languages in my public repos: {label}</title>
<style>text{{font-family:"Avenir Next","Segoe UI","Helvetica Neue",Ubuntu,Arial,sans-serif;font-weight:700;font-size:27px;fill:#fff6e0}}
.g{{animation:g 1.4s cubic-bezier(.2,.8,.2,1) backwards}}@keyframes g{{from{{transform:translateX(-520px)}}}}
.e{{transform-box:fill-box;transform-origin:center;animation:e 4.6s infinite}}@keyframes e{{0%,92%,100%{{transform:scaleY(1)}}96%{{transform:scaleY(.08)}}}}
@media (prefers-reduced-motion:reduce){{.g,.e{{animation:none}}}}</style>
<rect width="840" height="{h}" rx="26" fill="#2438e8"/><clipPath id="c"><rect x="210" y="0" width="630" height="{h}"/></clipPath>''']
    for i, (name, size) in enumerate(top):
        y, w = 34 + i * 68, max(62, 500 * size / top[0][1])
        x = 210 + w
        pct = size / whole * 100
        shown = f"{pct:.0f}%" if pct >= 1 else "<1%"
        eyes = "".join(f'<circle cx="{x - d:.0f}" cy="{y + 22}" r="8" fill="#0e1240"/><circle cx="{x - d + 3:.0f}" cy="{y + 19}" r="2.6" fill="#fff6e0"/>' for d in (42, 19))
        out.append(f'''<text x="36" y="{y + 32}">{esc(name)}</text><g clip-path="url(#c)"><g class="g" style="animation-delay:{i * .12:.2f}s"><rect x="210" y="{y}" width="{w:.0f}" height="46" rx="23" fill="{COLORS[i]}"/><g class="e" style="animation-delay:{i * .7:.1f}s">{eyes}</g><text x="{x + 14:.0f}" y="{y + 32}">{esc(shown)}</text></g></g>''')
    out.append(f'<text x="36" y="{h - 30}" style="font-size:24px;fill:#ffd84a">Counted across {count} public repos on {today}</text></svg>')
    with open("languages.svg", "w", encoding="utf-8") as f:
        f.write("\n".join(out) + "\n")


if __name__ == "__main__":
    draw(*collect())
