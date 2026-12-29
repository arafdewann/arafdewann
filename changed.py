"""Did I push code to any public repo since the pictures were last drawn? Prints yes or no.

This runs every 15 minutes, so the slow counting only starts when there is something new.
"""
from datetime import datetime, timezone

from languages import USER, get


def last_drawn():
    """When the pictures were last saved. The first line of the file keeps the time."""
    try:
        with open("assets/last-count.txt", encoding="utf-8") as f:
            return datetime.fromisoformat(f.readline().strip())
    except (OSError, ValueError):
        return datetime.min.replace(tzinfo=timezone.utc)


def newest_push():
    pushes, page = [], 1
    while True:
        repos = get(f"https://api.github.com/users/{USER}/repos?per_page=100&page={page}")
        # Saving the pictures is a push to this repo too, so leave it out or it would never stop.
        pushes += [datetime.fromisoformat(r["pushed_at"].replace("Z", "+00:00")) for r in repos if r["pushed_at"] and not r["fork"] and r["name"] != USER]
        if len(repos) < 100:
            return max(pushes)
        page += 1


if __name__ == "__main__":
    print("yes" if newest_push() > last_drawn() else "no")
