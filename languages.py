"""Draws assets/languages.svg from the code in my public GitHub repos."""
import json, os, re, sys, urllib.error, urllib.parse, urllib.request
from datetime import datetime, timezone

USER = "arafdewann"
COLORS = ["#d6ab4b", "#f3eee4", "#bdb091", "#a08f66", "#8f897d", "#6f695d"]


def get(url):
    req = urllib.request.Request(url, headers={"Accept": "application/vnd.github+json", "User-Agent": USER})
    if os.environ.get("GITHUB_TOKEN"):
        req.add_header("Authorization", "Bearer " + os.environ["GITHUB_TOKEN"])
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


# Only programming languages. HTML, CSS and page templates are markup, so they are left out.
KINDS = {
    "Python": "py", "TypeScript": "ts tsx mts cts", "JavaScript": "js jsx mjs cjs", "C": "c h", "C++": "cpp cc hpp",
    "Java": "java", "PowerShell": "ps1", "Shell": "sh bash", "SQL": "sql", "PHP": "php", "C#": "cs", "Go": "go",
}
KINDS = {"." + ending: name for name, endings in KINDS.items() for ending in endings.split()}
# Code that I didn't write: libraries, build output and lock files.
SKIP = re.compile(r"(^|/)(node_modules|dist|build|vendor|\.next|__pycache__)/|\.min\.js$|\.d\.ts$|(^|/)(bootstrap|jquery)[^/]*\.js$", re.I)


def count_files(files):
    """Add up the size of the code files in one repo."""
    files = {f["path"]: f.get("size", 0) for f in files if f["type"] == "blob" and not SKIP.search(f["path"])}
    totals = {}
    for path, size in files.items():
        stem, ending = os.path.splitext(path)
        # game.js next to game.ts is only the compiled copy, so count the TypeScript.
        if ending == ".js" and (stem + ".ts" in files or stem + ".tsx" in files):
            continue
        lang = KINDS.get(ending.lower())
        if lang:
            totals[lang] = totals.get(lang, 0) + size
    return totals


def collect():
    """Count the files myself. GitHub's own language numbers can be hours or days old."""
    totals, count, page = {}, 0, 1
    while True:
        repos = get(f"https://api.github.com/users/{USER}/repos?per_page=100&page={page}")
        for repo in repos:
            if repo["fork"] or not repo["size"]:
                continue
            try:
                tree = get(f"{repo['url']}/git/trees/{urllib.parse.quote(repo['default_branch'], safe='')}?recursive=1")["tree"]
            except urllib.error.HTTPError as error:
                if error.code in (404, 409):  # an empty repo has no files
                    continue
                raise
            count += 1
            for lang, size in count_files(tree).items():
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
    h = 104 + len(top) * 58
    today = datetime.now(timezone.utc).strftime("%d %b %Y").lstrip("0")
    label = ", ".join(f"{esc(n)} {v / whole * 100:.0f}%" for n, v in top)
    out = [f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 840 {h}" role="img" aria-labelledby="t">
<title id="t">Programming languages in my public repos: {label}</title>
<style>text{{font-family:"Avenir Next","Segoe UI","Helvetica Neue",Ubuntu,Arial,sans-serif;font-weight:600;font-size:26px;fill:#f3eee4}}
.g{{transform-origin:220px 0;animation:g 1.2s cubic-bezier(.2,.8,.2,1) backwards}}@keyframes g{{from{{transform:scaleX(0)}}}}
@media (prefers-reduced-motion:reduce){{.g{{animation:none}}}}</style>
<rect x="1" y="1" width="838" height="{h - 2}" rx="20" fill="#121211" stroke="#3a3731" stroke-width="2"/>''']
    for i, (name, size) in enumerate(top):
        y, w = 58 + i * 58, max(16, 480 * size / top[0][1])
        pct = size / whole * 100
        shown = f"{pct:.0f}%" if pct >= 1 else "&lt;1%"
        out.append(f'''<text x="42" y="{y + 9}">{esc(name)}</text><rect x="220" y="{y - 8}" width="480" height="16" rx="8" fill="#26241f"/><rect class="g" style="animation-delay:{i * .1:.1f}s" x="220" y="{y - 8}" width="{w:.0f}" height="16" rx="8" fill="{COLORS[i]}"/><text x="798" y="{y + 9}" text-anchor="end">{shown}</text>''')
    out.append(f'<text x="42" y="{h - 32}" style="font-size:23px;font-weight:500;fill:#a8a193">Code only, no HTML or CSS. {count} public repos, {today}</text></svg>')
    with open("assets/languages.svg", "w", encoding="utf-8") as f:
        f.write("\n".join(out) + "\n")


if __name__ == "__main__":
    draw(*collect())
