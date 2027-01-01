#!/usr/bin/env python3
"""Builds the SVG cards used in the profile README.

    assets/whoami.svg    static intro card
    assets/projects.svg  top 5 most-starred public repositories (public API)
    assets/now.svg       latest public commit from the 5 most recently active
                         public repositories (public API)

Only the standard library is needed. Run from anywhere:

    python3 tools/build_cards.py

Set GITHUB_TOKEN (or GH_TOKEN) to raise the API rate limit. The daily
GitHub Actions workflow runs this script and commits any changes.
"""
from __future__ import annotations

import base64
import json
import math
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
FONT_DIR = Path(__file__).resolve().parent / "fonts"

USER = os.environ.get("PROFILE_USER", "dynodevv")
API = "https://api.github.com"

W = 880
INK = "#15130e"
SAND = "#d2c899"

PROMPT = "dyno@dynoPC ~ % "
PROMPT_FS = 12.5
PROMPT_CHAR_W = PROMPT_FS * 0.6
PAD_X = 34
RIGHT_X = W - PAD_X

WHOAMI_TITLE = "dyno@dynoPC ~ % whoami"
WHOAMI_TEXT = (
    "Hungary-based builder of projects that shouldn't exist, larper of everything "
    "that I find cool, and using AI to do fun lil experiments. (◕‿◕)"
)
WHOAMI_LINES = [
    "Hungary-based builder of projects that shouldn't exist, larper of everything",
    "that I find cool, and using AI to do fun lil experiments. (◕‿◕)",
]
PROJECTS_CMD = "gh repo list dynodevv --sort stars -L 5"
NOW_CMD = "cat /etc/now"

CARD_TOP = 72
ROW_H = 56
CARD_H = 360  # 72 + 5 * 56 + 8


# --------------------------------------------------------------------------
# fonts / styling
# --------------------------------------------------------------------------
def _b64(path: Path) -> str:
    return base64.b64encode(path.read_bytes()).decode()


def font_faces() -> str:
    main = _b64(FONT_DIR / "GoogleSansCode-latin.woff2")
    kaomoji = _b64(FONT_DIR / "Kaomoji.woff2")
    return f"""
@font-face {{
  font-family: 'Google Sans Code';
  font-style: normal;
  font-weight: 700;
  src: url(data:font/woff2;base64,{main}) format('woff2');
}}
@font-face {{
  font-family: 'Kaomoji';
  font-style: normal;
  font-weight: 700;
  src: url(data:font/woff2;base64,{kaomoji}) format('woff2');
}}
svg > text {{
  font-family: 'Google Sans Code', ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
  font-weight: 700;
}}
.k {{
  font-family: 'Kaomoji', 'Google Sans Code', ui-monospace, monospace;
}}
.beam {{ animation: blink 1.1s step-end infinite; }}
@keyframes blink {{
  0% {{ opacity: .9; }}
  50% {{ opacity: 0; }}
  100% {{ opacity: 0; }}
}}
@media (prefers-reduced-motion: reduce) {{
  .beam {{ animation: none; opacity: .9; }}
}}
""".strip()


def esc(value: str) -> str:
    return escape(value, {'"': "&quot;"})


def svg_doc(height: int, title: str, desc: str, body: list[str]) -> str:
    content = "\n".join(body)
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {height}" width="{W}" height="{height}" role="img" aria-labelledby="cardTitle cardDesc">
<title id="cardTitle">{esc(title)}</title>
<desc id="cardDesc">{esc(desc)}</desc>
<defs>
<style>
{font_faces()}
</style>
</defs>
<rect width="{W}" height="{height}" fill="{INK}"/>
{content}
<rect x="0.5" y="0.5" width="{W - 1}" height="{height - 1}" fill="none" stroke="{SAND}" stroke-opacity=".14"/>
</svg>
"""


def prompt_svg(y: int, command: str) -> list[str]:
    line = PROMPT + command
    beam_x = PAD_X + len(line) * PROMPT_CHAR_W + 5
    return [
        f'<text x="{PAD_X}" y="{y}" font-size="{PROMPT_FS}" fill="{SAND}" fill-opacity=".62">{esc(line)}</text>',
        f'<rect class="beam" x="{beam_x:.1f}" y="{y - 10.8:.1f}" width="1.6" height="13.5" '
        f'fill="{SAND}" fill-opacity=".9"/>',
    ]


def hairline(y: float, opacity: float = 0.12) -> str:
    return (
        f'<line x1="{PAD_X}" x2="{RIGHT_X}" y1="{y:.1f}" y2="{y:.1f}" '
        f'stroke="{SAND}" stroke-opacity="{opacity}"/>'
    )


# --------------------------------------------------------------------------
# text helpers
# --------------------------------------------------------------------------
def collapse(text: str | None) -> str:
    return " ".join((text or "").split())


def truncate(text: str, limit: int) -> str:
    text = collapse(text)
    if len(text) <= limit:
        return text
    return text[: limit - 1].rstrip() + "…"


def parse_time(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


# --------------------------------------------------------------------------
# cards
# --------------------------------------------------------------------------
def build_whoami() -> str:
    height = 160
    body = [
        *prompt_svg(38, "whoami"),
        hairline(58),
    ]
    for i, line in enumerate(WHOAMI_LINES):
        y = 100 + i * 29
        if "◕‿◕" in line:
            before, after = line.split("◕‿◕", 1)
            body.append(
                f'<text x="{PAD_X}" y="{y}" font-size="17" fill="{SAND}">'
                f'{esc(before)}<tspan class="k">◕‿◕</tspan>{esc(after)}</text>'
            )
        else:
            body.append(f'<text x="{PAD_X}" y="{y}" font-size="17" fill="{SAND}">{esc(line)}</text>')
    return svg_doc(height, WHOAMI_TITLE, WHOAMI_TEXT, body)


def star_points(cx: float, cy: float, r_out: float = 5.8, r_in: float = 2.45) -> str:
    pts = []
    for i in range(10):
        r = r_out if i % 2 == 0 else r_in
        angle = -math.pi / 2 + i * math.pi / 5
        pts.append(f"{cx + r * math.cos(angle):.1f},{cy + r * math.sin(angle):.1f}")
    return " ".join(pts)


def top_repos(repos: list[dict], limit: int = 5) -> list[dict]:
    public = [r for r in repos if not r.get("private") and not r.get("visibility") == "private"]
    ranked = sorted(
        public,
        key=lambda r: (
            -int(r.get("stargazers_count") or 0),
            -parse_time(r["pushed_at"]).timestamp() if r.get("pushed_at") else 0,
            (r.get("name") or "").lower(),
        ),
    )
    return ranked[:limit]


def build_projects(repos: list[dict]) -> str:
    top = top_repos(repos)
    name_fs = 16.5
    desc_fs = 13.2
    stars_fs = 14.5
    name_x = PAD_X + 30
    desc_max = int((RIGHT_X - name_x) / (desc_fs * 0.6))
    name_max = int((RIGHT_X - name_x - 110) / (name_fs * 0.6))

    body = [*prompt_svg(38, PROJECTS_CMD), hairline(58)]
    for i, repo in enumerate(top):
        top_y = CARD_TOP + i * ROW_H
        base1 = top_y + 17
        base2 = top_y + 38
        name = truncate(repo.get("name", ""), name_max)
        desc = truncate(repo.get("description") or "No description yet", desc_max)
        stars = int(repo.get("stargazers_count") or 0)
        count_text = str(stars)
        count_w = len(count_text) * stars_fs * 0.6
        star_cx = RIGHT_X - count_w - 13.5
        body.extend(
            [
                f'<text x="{PAD_X}" y="{base1}" font-size="12" fill="{SAND}" fill-opacity=".42">{i + 1}</text>',
                f'<text x="{name_x}" y="{base1}" font-size="{name_fs}" fill="{SAND}">{esc(name)}</text>',
                f'<polygon points="{star_points(star_cx, base1 - 5.4)}" fill="{SAND}" fill-opacity=".9"/>',
                f'<text x="{RIGHT_X}" y="{base1}" font-size="{stars_fs}" fill="{SAND}" '
                f'fill-opacity=".9" text-anchor="end">{esc(count_text)}</text>',
                f'<text x="{name_x}" y="{base2}" font-size="{desc_fs}" fill="{SAND}" '
                f'fill-opacity=".58">{esc(desc)}</text>',
            ]
        )
        if i < len(top) - 1:
            body.append(hairline(top_y + 49, 0.08))

    summary = "; ".join(f"{r.get('name')} ({r.get('stargazers_count', 0)} stars)" for r in top)
    return svg_doc(
        CARD_H,
        f"dyno@dynoPC ~ % {PROJECTS_CMD}",
        "My five most-starred public repositories: " + summary,
        body,
    )


def is_own_commit(commit: dict, user: str) -> bool:
    author = commit.get("author") or {}
    if (author.get("login") or "").lower() == user.lower():
        return True
    git_author = (commit.get("commit") or {}).get("author") or {}
    name = (git_author.get("name") or "").strip().lower()
    email = (git_author.get("email") or "").lower()
    if "bot" in name or "bot" in email:
        return False
    return name in ("dyno", "dynodevv", user.lower()) or f"{user.lower()}" in email


def latest_own_commit(repo: str, commits: list[dict]) -> dict | None:
    for commit in commits:
        if not is_own_commit(commit, USER):
            continue
        meta = commit.get("commit") or {}
        author = meta.get("author") or {}
        message = collapse((meta.get("message") or "").split("\n", 1)[0]) or "(no message)"
        date_value = author.get("date") or (meta.get("committer") or {}).get("date") or ""
        if not date_value:
            continue
        return {
            "repo": repo,
            "sha": (commit.get("sha") or "")[:7],
            "message": message,
            "date": date_value,
            "timestamp": parse_time(date_value).timestamp(),
        }
    return None


def build_now(commits_by_repo: dict[str, list[dict]]) -> str:
    latest = [
        row
        for repo, commits in commits_by_repo.items()
        if (row := latest_own_commit(repo, commits)) is not None
    ]
    latest.sort(key=lambda row: (-row["timestamp"], row["repo"].lower()))
    latest = latest[:5]

    repo_fs = 15.8
    msg_fs = 13.4
    sha_fs = 12.5
    date_fs = 12.0
    sha_w = 7 * sha_fs * 0.6
    msg_x = PAD_X + sha_w + 12
    msg_max = int((RIGHT_X - msg_x) / (msg_fs * 0.6))
    repo_max = int((RIGHT_X - PAD_X - 120) / (repo_fs * 0.6))

    body = [*prompt_svg(38, NOW_CMD), hairline(58)]
    for i, row in enumerate(latest):
        top_y = CARD_TOP + i * ROW_H
        base1 = top_y + 17
        base2 = top_y + 38
        repo = truncate(row["repo"], repo_max)
        message = truncate(row["message"], msg_max)
        date_text = parse_time(row["date"]).strftime("%Y-%m-%d")
        body.extend(
            [
                f'<text x="{PAD_X}" y="{base1}" font-size="{repo_fs}" fill="{SAND}">{esc(repo)}</text>',
                f'<text x="{RIGHT_X}" y="{base1}" font-size="{date_fs}" fill="{SAND}" '
                f'fill-opacity=".45" text-anchor="end">{esc(date_text)}</text>',
                f'<text x="{PAD_X}" y="{base2}" font-size="{sha_fs}" fill="{SAND}" '
                f'fill-opacity=".42">{esc(row["sha"])}</text>',
                f'<text x="{msg_x:.1f}" y="{base2}" font-size="{msg_fs}" fill="{SAND}" '
                f'fill-opacity=".82">{esc(message)}</text>',
            ]
        )
        if i < len(latest) - 1:
            body.append(hairline(top_y + 49, 0.08))

    summary = "; ".join(f"{row['repo']}: {row['message']} ({row['sha']})" for row in latest)
    return svg_doc(
        CARD_H,
        f"dyno@dynoPC ~ % {NOW_CMD}",
        "Latest commit from each of my most recently active public repositories: " + summary,
        body,
    )


# --------------------------------------------------------------------------
# GitHub API
# --------------------------------------------------------------------------
def api_get(url: str, token: str | None) -> tuple[object, str]:
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "dynodevv-profile-cards",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"
    request = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            return json.load(response), response.headers.get("Link", "")
    except urllib.error.HTTPError as error:
        raise RuntimeError(f"GitHub API {error.code} for {url}: {error.reason}") from error


def fetch_repos(token: str | None) -> list[dict]:
    repos: list[dict] = []
    page = 1
    while True:
        url = f"{API}/users/{urllib.parse.quote(USER)}/repos?per_page=100&type=owner&page={page}"
        data, link = api_get(url, token)
        if not isinstance(data, list):
            raise RuntimeError(f"unexpected repos response: {str(data)[:120]}")
        repos.extend(data)
        if len(data) < 100 or 'rel="next"' not in link:
            break
        page += 1
    return [repo for repo in repos if not repo.get("private")]


def fetch_commits(repos: list[dict], token: str | None) -> dict[str, list[dict]]:
    out: dict[str, list[dict]] = {}
    for repo in repos:
        name = repo["name"]
        url = f"{API}/repos/{urllib.parse.quote(USER)}/{urllib.parse.quote(name)}/commits?per_page=5"
        try:
            data, _ = api_get(url, token)
        except RuntimeError as error:
            print(f"warning: {name}: {error}", file=sys.stderr)
            out[name] = []
            continue
        out[name] = data if isinstance(data, list) else []
    return out


def write_asset(name: str, svg: str) -> None:
    ASSETS.mkdir(parents=True, exist_ok=True)
    path = ASSETS / name
    path.write_text(svg)
    print(f"wrote {path.relative_to(ROOT)} ({len(svg) / 1024:.1f} KB)")


def main() -> None:
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    repos = fetch_repos(token)
    if not repos:
        raise SystemExit("no public repositories found")
    commits = fetch_commits(repos, token)
    if not any(commits.values()):
        raise SystemExit("no commits fetched; keeping existing cards")

    write_asset("whoami.svg", build_whoami())
    write_asset("projects.svg", build_projects(repos))
    write_asset("now.svg", build_now(commits))


if __name__ == "__main__":
    main()
