"""Refreshes the live parts of my profile README.

Runs daily from .github/workflows/profile.yml:
  - star and fork counts on the project cards in assets/
  - the list of pull requests I've opened on other people's repos

Standard library only, so the workflow doesn't need a pip install.
"""
import json
import os
import re
import sys
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
USER = "Surajkumar5050"
TOKEN = os.environ.get("GITHUB_TOKEN", "")

CARDS = [
    {
        "repo": "PantherApex/Panther",
        "template": "panther.svg",
        "out": "assets/panther.svg",
        "title": "Panther",
        "label": "Panther, a self-hosted agent daemon in Rust. 12 LLM providers behind one config value.",
    },
    {
        "repo": "Surajkumar5050/zyron-assistant",
        "template": "zyron.svg",
        "out": "assets/zyron.svg",
        "title": "Zyron",
        "label": "Zyron, an offline AI assistant for Windows that makes zero cloud calls.",
    },
]

# PRs to my own repos and orgs aren't contributions to other projects
OWN = {USER.lower(), "pantherapex"}
SINCE = "2025-01-01"
MAX_PRS = 6


def api(url):
    req = urllib.request.Request(url, headers={"Accept": "application/vnd.github+json", "User-Agent": USER})
    if TOKEN:
        req.add_header("Authorization", f"Bearer {TOKEN}")
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.load(r)


def short(n):
    if n >= 10000:
        return f"{n // 1000}k"
    if n >= 1000:
        return f"{n / 1000:.1f}k".replace(".0k", "k")
    return str(n)


def number(text, x_right, y, glyphs, fill):
    w = sum(glyphs[c]["a"] for c in text)
    x = x_right - w
    out = []
    for c in text:
        g = glyphs[c]
        out.append(f'<path fill="{fill}" transform="translate({x:.1f} {y})" d="{g["d"]}"/>')
        x += g["a"]
    return "".join(out), w


def live_block(stars, forks, table):
    g, paper, mist = table["glyphs"], table["paper"], table["mist"]
    y, right = 322, 564
    forks_svg, fw = number(short(forks), right, y, g, paper)
    fork_icon = table["fork"].format(x=f"{right - fw - 16:.1f}", y=y - 7, c=mist)
    left = right - fw - 44
    stars_svg, sw = number(short(stars), left, y, g, paper)
    star_icon = table["star"].format(x=f"{left - sw - 16:.1f}", y=y - 7, c=mist)
    return star_icon + stars_svg + fork_icon + forks_svg


def update_cards(offline=None):
    table = json.loads((HERE / "glyphs.json").read_text())
    for card in CARDS:
        if offline:
            stars, forks = offline[card["repo"]]
        else:
            try:
                data = api(f"https://api.github.com/repos/{card['repo']}")
                stars, forks = data["stargazers_count"], data["forks_count"]
            except Exception as e:  # keep yesterday's card rather than break it
                print(f"skip {card['repo']}: {e}", file=sys.stderr)
                continue
        svg = (HERE / "templates" / card["template"]).read_text()
        svg = svg.replace("{title}", card["title"])
        svg = svg.replace("{label}", f'{card["label"]} {stars} stars, {forks} forks.')
        svg = svg.replace("<!--LIVE-->", live_block(stars, forks, table))
        out = ROOT / card["out"]
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(svg)
        print(f"{card['repo']}: {stars} stars, {forks} forks")


def pr_lines(items):
    lines = []
    for it in items:
        repo = it["repository_url"].split("/repos/")[1]
        if repo.split("/")[0].lower() in OWN:
            continue
        if it.get("pull_request", {}).get("merged_at"):
            state = "merged"
        elif it["state"] == "open":
            state = "open"
        else:
            continue  # closed without merging, leave it off
        title = it["title"].replace("|", "/").replace("[", "(").replace("]", ")")
        lines.append(f"- [{repo}#{it['number']}]({it['html_url']}) {title} <sub>{state}</sub>")
        if len(lines) == MAX_PRS:
            break
    return lines


def update_prs(items=None):
    if items is None:
        q = f"is:pr author:{USER} created:>={SINCE}"
        params = {"q": q, "sort": "created", "order": "desc", "per_page": 30}
        try:
            items = api("https://api.github.com/search/issues?" + urllib.parse.urlencode(params))["items"]
        except Exception as e:
            print(f"skip PR list: {e}", file=sys.stderr)
            return
    lines = pr_lines(items)
    if not lines:
        return
    readme = ROOT / "README.md"
    text = readme.read_text()
    block = "<!-- prs:start -->\n" + "\n".join(lines) + "\n<!-- prs:end -->"
    new = re.sub(r"<!-- prs:start -->.*?<!-- prs:end -->", block, text, flags=re.S)
    if new != text:
        readme.write_text(new)
        print(f"PR list: {len(lines)} entries")


if __name__ == "__main__":
    update_cards()
    update_prs()
