"""Draws assets/lines.svg: how many lines of code I've written and changed in my public repos."""
import os, re, subprocess, sys, tempfile
from datetime import datetime, timezone

from languages import KINDS, SKIP, USER, get

NAMES = {"arafdewann", "md arafat koyes", "md arafat"}  # the names on my commits
MY_EMAIL = "125794297+arafdewann@users.noreply.github.com"  # GitHub puts this on edits I make on its website
ENDINGS = set(KINDS) | {".html", ".css", ".scss", ".ejs", ".hbs"}  # web pages count here


def my_lines(folder, seen):
    """Lines added plus lines removed in my own commits in one repo."""
    log = subprocess.run(
        ["git", "-C", folder, "log", "HEAD", "--no-merges", "--no-renames", "--no-abbrev", "--raw", "--numstat", "-z", "--format=%x01%an%x03%ae%x02"],
        check=True, capture_output=True).stdout.decode("utf-8", "replace")
    total = 0
    for commit in log.split("\x01")[1:]:
        name, _, body = commit.partition("\x02")
        name, _, email = name.partition("\x03")
        if name.strip().lower() not in NAMES and email.strip().lower() != MY_EMAIL:
            continue
        blobs, stats = {}, {}
        parts = body.split("\0")
        for i, part in enumerate(parts):
            part = part.lstrip("\n")
            if part.startswith(":") and i + 1 < len(parts):
                blobs[parts[i + 1]] = part.split()[3:5]  # the new version of the file, and what happened to it
            elif match := re.fullmatch(r"(\d+)\t(\d+)\t(.+)", part, re.S):
                stats[match[3]] = int(match[1]) + int(match[2])
        for path, lines in stats.items():
            stem, ending = os.path.splitext(path)
            blob, status = blobs[path]
            if ending.lower() not in ENDINGS or SKIP.search(path):
                continue
            # Skip deleted files, exact copies, and game.js when it is only game.ts compiled.
            if status == "D" or blob in seen or (ending == ".js" and {stem + ".ts", stem + ".tsx"} & stats.keys()):
                continue
            seen.add(blob)
            total += lines
    return total


def collect():
    total, count, page, seen = 0, 0, 1, set()
    while True:
        repos = get(f"https://api.github.com/users/{USER}/repos?per_page=100&page={page}")
        for repo in repos:
            if repo["fork"] or not repo["size"]:
                continue
            with tempfile.TemporaryDirectory() as folder:
                subprocess.run(["git", "clone", "--quiet", "--bare", "--single-branch", repo["clone_url"], folder], check=True)
                if subprocess.run(["git", "-C", folder, "rev-parse", "-q", "--verify", "HEAD"], capture_output=True).returncode:
                    continue  # an empty repo has no commits
                total += my_lines(folder, seen)
                count += 1
        if len(repos) < 100:
            return total, count
        page += 1


def draw(total, count):
    if not total:
        sys.exit("No lines found, keeping the old picture.")
    number = f"{total:,}"
    today = datetime.now(timezone.utc).strftime("%d %b %Y").lstrip("0")
    out = [f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 840 262" role="img" aria-labelledby="t">
<title id="t">{number} lines of code written and changed in my public repos</title>
<style>text{{font-family:"Avenir Next","Segoe UI","Helvetica Neue",Ubuntu,Arial,sans-serif;font-weight:600;fill:#f3eee4}}
.n{{font-size:104px;font-weight:700;fill:#d6ab4b}}
.r{{animation:r 1.4s cubic-bezier(.2,.8,.2,1) backwards}}@keyframes r{{from{{transform:translateY(120px)}}}}
@media (prefers-reduced-motion:reduce){{.r{{animation:none}}}}</style>
<clipPath id="c"><rect x="30" y="28" width="780" height="112"/></clipPath>
<rect x="1" y="1" width="838" height="260" rx="20" fill="#121211" stroke="#3a3731" stroke-width="2"/>
<g clip-path="url(#c)">''']
    x = 40
    for i, char in enumerate(number):
        width = 30 if char == "," else 62
        out.append(f'<text class="n r" style="animation-delay:{i * .08:.2f}s" x="{x + width / 2:.0f}" y="120" text-anchor="middle">{char}</text>')
        x += width
    out.append(f'''</g>
<text x="42" y="180" font-size="30">lines of code written and changed</text>
<text x="42" y="226" style="font-size:23px;font-weight:500;fill:#a8a193">Counted from my commits in {count} public repos, {today}</text></svg>''')
    with open("assets/lines.svg", "w", encoding="utf-8") as f:
        f.write("\n".join(out) + "\n")


if __name__ == "__main__":
    draw(*collect())
