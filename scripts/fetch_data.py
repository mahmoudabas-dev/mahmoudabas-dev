#!/usr/bin/env python3
"""Fetch the real numbers the profile cards are drawn from.

Writes data/profile.json, data/contrib.json and data/avatar.png.
Only public GitHub data is used: the REST API and the public contribution
calendar. Set GITHUB_TOKEN when running this often (Actions does it for you).
"""
import html
import json
import os
import re
import sys
import urllib.request

HANDLE = os.environ.get("PROFILE_HANDLE", "mahmoudabas-dev")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")
os.makedirs(DATA, exist_ok=True)
TOKEN = os.environ.get("GITHUB_TOKEN")

# repos whose commit history is worth showing in the git log card, newest work first
LOG_REPOS = ["mahmoudabas-dev", "mahmoudabas-dev.github.io", "althunian-store",
             "madinat-al-computer", "mostasharak-albeei-v10", "cook-with-me", "nagdy-clinic"]


def get(url, raw=False, accept=None):
    req = urllib.request.Request(url, headers={"User-Agent": "profile-readme-builder"})
    if accept:
        req.add_header("Accept", accept)
    if TOKEN:
        req.add_header("Authorization", f"Bearer {TOKEN}")
    with urllib.request.urlopen(req, timeout=45) as r:
        body = r.read()
    return body if raw else json.loads(body.decode("utf-8"))


def main():
    user = get(f"https://api.github.com/users/{HANDLE}")
    repos = get(f"https://api.github.com/users/{HANDLE}/repos?per_page=100&sort=updated")
    pub = [r for r in repos if not r["private"]]

    langs = {}
    for r in pub:
        try:
            for k, v in get(f"https://api.github.com/repos/{HANDLE}/{r['name']}/languages").items():
                langs[k] = langs.get(k, 0) + v
        except Exception as e:
            print("languages failed for", r["name"], e, file=sys.stderr)

    commits = []
    for name in LOG_REPOS:
        try:
            for c in get(f"https://api.github.com/repos/{HANDLE}/{name}/commits?per_page=5"):
                commits.append({"sha": c["sha"][:7], "repo": name,
                                "date": c["commit"]["author"]["date"][:10],
                                "msg": c["commit"]["message"].split("\n")[0]})
        except Exception as e:
            print("commits failed for", name, e, file=sys.stderr)
    commits.sort(key=lambda c: c["date"], reverse=True)

    def search_count(q):
        try:
            return get("https://api.github.com/search/" + q)["total_count"]
        except Exception as e:
            print("search failed", q, e, file=sys.stderr)
            return 0

    n_commits = search_count(f"commits?q=author:{HANDLE}")
    n_prs = search_count(f"issues?q=author:{HANDLE}+type:pr")
    n_issues = search_count(f"issues?q=author:{HANDLE}+type:issue")

    page = get(f"https://github.com/users/{HANDLE}/contributions", raw=True).decode("utf-8")
    cells = {}
    for m in re.finditer(r'data-date="([\d-]+)"[^>]*id="contribution-day-component-([\d-]+)"[^>]*data-level="(\d)"', page):
        cells[m.group(2)] = {"date": m.group(1), "level": int(m.group(3))}
    for m in re.finditer(r'<tool-tip[^>]*for="contribution-day-component-([\d-]+)"[^>]*>([^<]+)</tool-tip>', page):
        k = m.group(1)
        if k in cells:
            t = html.unescape(m.group(2)).strip()
            mm = re.match(r"^(\d+|No)\s+contribution", t)
            cells[k]["count"] = 0 if (not mm or mm.group(1) == "No") else int(mm.group(1))
    days = sorted(cells.values(), key=lambda d: d["date"])

    avatar = get(f"https://github.com/{HANDLE}.png?size=460", raw=True)
    open(os.path.join(DATA, "avatar.png"), "wb").write(avatar)

    profile = {
        "handle": HANDLE,
        "name": user.get("name") or HANDLE,
        "bio": user.get("bio") or "",
        "location": user.get("location") or "",
        "followers": user["followers"],
        "following": user["following"],
        "public_repos": user["public_repos"],
        "joined": user["created_at"][:10],
        "langs": langs,
        "stats": {"contributions": sum(d.get("count", 0) for d in days),
                  "commits": n_commits, "prs": n_prs, "issues": n_issues,
                  "stars": sum(r["stargazers_count"] for r in pub),
                  "repos": len(pub),
                  "active_days": sum(1 for d in days if d.get("count", 0) > 0)},
        "commits": commits,
        "fetched_at": user.get("updated_at"),
    }
    json.dump(profile, open(os.path.join(DATA, "profile.json"), "w"), ensure_ascii=False, indent=1)
    json.dump(days, open(os.path.join(DATA, "contrib.json"), "w"))
    print("contributions", profile["stats"]["contributions"], "commits", n_commits,
          "repos", profile["public_repos"], "days", len(days))


if __name__ == "__main__":
    main()
