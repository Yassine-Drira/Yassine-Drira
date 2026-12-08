#!/usr/bin/env python3
"""Generate dark-violet GitHub stats & top-languages SVGs directly via GitHub GraphQL API."""

from __future__ import annotations

import html
import json
import math
import os
import pathlib
import urllib.request

USERNAME = os.environ.get("GITHUB_USERNAME", "Yassine-Drira")
TOKEN = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN") or ""
OUT_DIR = pathlib.Path(__file__).resolve().parents[2] / "generated"

QUERY = """
query($login: String!) {
  user(login: $login) {
    name
    contributionsCollection {
      totalCommitContributions
      restrictedContributionsCount
      totalPullRequestContributions
      totalIssueContributions
    }
    pullRequests(states: [OPEN, CLOSED, MERGED]) { totalCount }
    issues { totalCount }
    repositoriesContributedTo(first: 1, contributionTypes: [COMMIT, PULL_REQUEST, ISSUE, REPOSITORY]) {
      totalCount
    }
    repositories(first: 100, ownerAffiliations: OWNER, isFork: false, orderBy: {field: STARGAZERS, direction: DESC}) {
      nodes {
        stargazerCount
        languages(first: 10, orderBy: {field: SIZE, direction: DESC}) {
          edges {
            size
            node {
              name
              color
            }
          }
        }
      }
    }
  }
}
"""


def fetch_github_stats() -> dict:
    if not TOKEN:
        raise RuntimeError("Missing GH_TOKEN or GITHUB_TOKEN environment variable")
    payload = json.dumps({"query": QUERY, "variables": {"login": USERNAME}}).encode("utf-8")
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=payload,
        headers={
            "Authorization": f"bearer {TOKEN}",
            "Content-Type": "application/json",
            "User-Agent": f"{USERNAME}-profile-stats",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    if "errors" in data:
        raise RuntimeError(f"GraphQL error: {data['errors']}")
    return data["data"]["user"]


def compute_rank(stars: int, commits: int, prs: int, issues: int, repos: int) -> tuple[str, float]:
    score = stars * 3 + commits * 0.45 + prs * 2.5 + issues * 1.2 + repos * 4
    pct = min(0.96, max(0.35, 1.0 - math.exp(-score / 450.0)))
    if pct >= 0.88:
        return "A+", pct
    if pct >= 0.78:
        return "A", pct
    if pct >= 0.65:
        return "B+", pct
    return "B", pct


def format_num(n: int) -> str:
    if n >= 1000:
        return f"{n / 1000:.1f}k" if n % 1000 >= 100 else f"{n // 1000}k"
    return str(n)


def render_stats_svg(user: dict) -> str:
    cc = user["contributionsCollection"]
    commits = int(cc["totalCommitContributions"]) + int(cc.get("restrictedContributionsCount", 0))
    prs = int(user["pullRequests"]["totalCount"])
    issues = int(user["issues"]["totalCount"])
    contributed = int(user["repositoriesContributedTo"]["totalCount"])
    stars = sum(int(r["stargazerCount"]) for r in user["repositories"]["nodes"])

    rank, pct = compute_rank(stars, commits, prs, issues, contributed)
    display_name = html.escape(user.get("name") or USERNAME)

    radius = 38
    circumference = 2 * math.pi * radius
    dashoffset = circumference * (1.0 - pct)

    rows = [
        ("Total Stars Earned:", format_num(stars), "M8 .25a.75.75 0 0 1 .673.418l1.882 3.815 4.21.612a.75.75 0 0 1 .416 1.279l-3.046 2.97.719 4.192a.751.751 0 0 1-1.088.791L8 12.347l-3.766 1.98a.75.75 0 0 1-1.088-.79l.72-4.194L.818 6.374a.75.75 0 0 1 .416-1.28l4.21-.611L7.327.668A.75.75 0 0 1 8 .25Z"),
        ("Total Commits (1y):", format_num(commits), "M1.643 3.143L.427 1.927A.25.25 0 0 0 0 2.104V5.75c0 .138.112.25.25.25h3.646a.25.25 0 0 0 .177-.427L2.715 4.215a6.5 6.5 0 1 1-1.18 4.458.75.75 0 1 0-1.493.154 8.001 8.001 0 1 0 1.6-5.684ZM7.75 4a.75.75 0 0 1 .75.75v2.992l2.028.812a.75.75 0 0 1-.557 1.392l-2.5-1A.75.75 0 0 1 7 8.25v-3.5A.75.75 0 0 1 7.75 4Z"),
        ("Total PRs:", format_num(prs), "M1.5 3.25a2.25 2.25 0 1 1 3 2.122v5.256a2.251 2.251 0 1 1-1.5 0V5.372A2.25 2.25 0 0 1 1.5 3.25Zm5.677-.177L9.573.677A.25.25 0 0 1 10 .854V2.5h1A2.5 2.5 0 0 1 13.5 5v5.628a2.251 2.251 0 1 1-1.5 0V5a1 1 0 0 0-1-1h-1v1.646a.25.25 0 0 1-.427.177L7.177 3.427a.25.25 0 0 1 0-.354ZM3.75 2.5a.75.75 0 1 0 0 1.5.75.75 0 0 0 0-1.5Zm0 9.5a.75.75 0 1 0 0 1.5.75.75 0 0 0 0-1.5Zm8.25.75a.75.75 0 1 0 1.5 0 .75.75 0 0 0-1.5 0Z"),
        ("Total Issues:", format_num(issues), "M8 9.5a1.5 1.5 0 1 0 0-3 1.5 1.5 0 0 0 0 3Z M8 0a8 8 0 1 1 0 16A8 8 0 0 1 8 0ZM1.5 8a6.5 6.5 0 1 0 13 0 6.5 6.5 0 0 0-13 0Z"),
        ("Contributed to:", format_num(contributed), "M2 2.5A2.5 2.5 0 0 1 4.5 0h8.75a.75.75 0 0 1 .75.75v12.5a.75.75 0 0 1-.75.75h-2.5a.75.75 0 0 1 0-1.5h1.75v-2h-8a1 1 0 0 0-.714 1.7.75.75 0 1 1-1.072 1.05A2.495 2.495 0 0 1 2 11.5Zm10.5-1h-8a1 1 0 0 0-1 1v6.708A2.486 2.486 0 0 1 4.5 9h8ZM5 12.25a.25.25 0 0 1 .25-.25h3.5a.25.25 0 0 1 .25.25v3.25a.25.25 0 0 1-.4.2l-1.45-1.087a.249.249 0 0 0-.3 0L5.4 15.7a.25.25 0 0 1-.4-.2Z"),
    ]

    rows_svg = []
    for idx, (label, val, icon_path) in enumerate(rows):
        y = 58 + idx * 25
        rows_svg.append(
            f'<g transform="translate(24, {y})">'
            f'<svg x="0" y="-12" width="15" height="15" viewBox="0 0 16 16" fill="#9B8AFB">'
            f'<path d="{icon_path}"/></svg>'
            f'<text x="24" y="0" class="label">{html.escape(label)}</text>'
            f'<text x="265" y="0" class="value">{html.escape(val)}</text>'
            f'</g>'
        )

    return f'''<svg width="450" height="195" viewBox="0 0 450 195" fill="none" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="{display_name} GitHub Stats">
  <style>
    .title {{ font: 600 17px 'Segoe UI', Ubuntu, Sans-Serif; fill: #B7A5FF; }}
    .label {{ font: 600 13.5px 'Segoe UI', Ubuntu, Sans-Serif; fill: #C9C6D5; }}
    .value {{ font: 700 13.5px 'Segoe UI', Ubuntu, Sans-Serif; fill: #EAE7FF; text-anchor: end; }}
    .rank-text {{ font: 800 22px 'Segoe UI', Ubuntu, Sans-Serif; fill: #EAE7FF; dominant-baseline: central; text-anchor: middle; }}
  </style>
  <rect x="0.5" y="0.5" width="449" height="194" rx="8" fill="#09090F" stroke="#17152B"/>
  <text x="24" y="34" class="title">{display_name}'s GitHub Stats</text>
  {"".join(rows_svg)}
  <g transform="translate(366, 108)">
    <circle cx="0" cy="0" r="{radius}" stroke="#231F38" stroke-width="6" fill="none"/>
    <circle cx="0" cy="0" r="{radius}" stroke="#9B8AFB" stroke-width="6" stroke-linecap="round" fill="none"
      stroke-dasharray="{circumference:.2f}" stroke-dashoffset="{dashoffset:.2f}"
      transform="rotate(-90)"/>
    <text x="0" y="1" class="rank-text">{rank}</text>
  </g>
</svg>
'''


def render_top_langs_svg(user: dict) -> str:
    totals: dict[str, int] = {}
    colors: dict[str, str] = {}
    for repo in user["repositories"]["nodes"]:
        for edge in repo["languages"]["edges"]:
            name = edge["node"]["name"]
            color = edge["node"].get("color") or "#9B8AFB"
            totals[name] = totals.get(name, 0) + int(edge["size"])
            colors[name] = color

    ranked = sorted(totals.items(), key=lambda kv: kv[1], reverse=True)[:6]
    grand_total = sum(sz for _, sz in ranked) or 1

    bar_w = 326.0
    bar_x = 24.0
    bar_y = 52.0
    bar_segments = []
    cur_x = bar_x
    for name, sz in ranked:
        w = (sz / grand_total) * bar_w
        bar_segments.append(
            f'<rect x="{cur_x:.2f}" y="{bar_y}" width="{max(w, 1.5):.2f}" height="8" fill="{colors[name]}"/>'
        )
        cur_x += w

    legend_items = []
    for idx, (name, sz) in enumerate(ranked):
        col = idx % 2
        row = idx // 2
        lx = 24 + col * 174
        ly = 88 + row * 29
        pct = (sz / grand_total) * 100.0
        legend_items.append(
            f'<g transform="translate({lx}, {ly})">'
            f'<circle cx="5" cy="-4" r="5" fill="{colors[name]}"/>'
            f'<text x="16" y="0" class="lang">{html.escape(name)} {pct:.1f}%</text>'
            f'</g>'
        )

    return f'''<svg width="374" height="195" viewBox="0 0 374 195" fill="none" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Most Used Languages">
  <style>
    .title {{ font: 600 17px 'Segoe UI', Ubuntu, Sans-Serif; fill: #B7A5FF; }}
    .lang {{ font: 500 12.2px 'Segoe UI', Ubuntu, Sans-Serif; fill: #C9C6D5; }}
  </style>
  <defs>
    <clipPath id="bar-clip">
      <rect x="{bar_x}" y="{bar_y}" width="{bar_w}" height="8" rx="4"/>
    </clipPath>
  </defs>
  <rect x="0.5" y="0.5" width="373" height="194" rx="8" fill="#09090F" stroke="#17152B"/>
  <text x="24" y="34" class="title">Most Used Languages</text>
  <g clip-path="url(#bar-clip)">
    {"".join(bar_segments)}
  </g>
  {"".join(legend_items)}
</svg>
'''


def main() -> int:
    user = fetch_github_stats()
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    (OUT_DIR / "stats.svg").write_text(render_stats_svg(user), encoding="utf-8")
    (OUT_DIR / "top-langs.svg").write_text(render_top_langs_svg(user), encoding="utf-8")
    print(f"Generated {OUT_DIR / 'stats.svg'} and {OUT_DIR / 'top-langs.svg'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
