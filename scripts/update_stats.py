#!/usr/bin/env python3
"""Zero-dependency GitHub telemetry SVG generator (Dark + Light themes).

Runs cleanly in GitHub Actions with built-in GITHUB_TOKEN or locally with Python 3.
"""

from __future__ import annotations

import datetime as dt
import html
import json
import os
import urllib.request
from pathlib import Path

USERNAME = os.environ.get("GITHUB_USERNAME", "yangr8640-eng")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
EXCLUDE_REPOS = {"OpenBCI_GUI_ADS1299", "yangr8640-eng", "empty"}

OUT_DIR = Path(__file__).resolve().parent.parent / "assets"

LANG_COLORS = {
    "Python": "#3572A5",
    "JavaScript": "#f1e05a",
    "TypeScript": "#3178c6",
    "Swift": "#F05138",
    "C": "#555555",
    "C++": "#f34b7d",
    "C#": "#178600",
    "MATLAB": "#e16737",
    "Verilog": "#b2b7f8",
    "SystemVerilog": "#DAE1C2",
    "CSS": "#563d7c",
    "HTML": "#e34c26",
    "Jupyter Notebook": "#DA5B0B",
    "Shell": "#89e051",
    "Rust": "#dea584",
    "Go": "#00ADD8",
    "Ruby": "#701516",
}

THEMES = {
    "dark": {
        "bg": "#0d1117",
        "surface": "#161b22",
        "border": "#30363d",
        "borderSubtle": "#21262d",
        "text": "#f0f6fc",
        "textSec": "#8b949e",
        "textMuted": "#6e7681",
        "cyan": "#38bdf8",
        "violet": "#a78bfa",
        "emerald": "#34d399",
        "amber": "#fbbf24",
    },
    "light": {
        "bg": "#ffffff",
        "surface": "#f6f8fa",
        "border": "#d0d7de",
        "borderSubtle": "#e5e7eb",
        "text": "#1f2328",
        "textSec": "#57606a",
        "textMuted": "#6e7781",
        "cyan": "#0284c7",
        "violet": "#7c3aed",
        "emerald": "#059669",
        "amber": "#d97706",
    },
}

FONT_SANS = "-apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif"
FONT_MONO = "ui-monospace, SFMono-Regular, 'SF Mono', Menlo, Consolas, 'Liberation Mono', monospace"


def api_get(url: str):
    headers = {
        "User-Agent": "yangr8640-profile-stats",
        "Accept": "application/vnd.github+json",
    }
    if TOKEN:
        headers["Authorization"] = f"Bearer {TOKEN}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def fetch_metrics(username: str):
    user = api_get(f"https://api.github.com/users/{username}")
    repos = api_get(f"https://api.github.com/users/{username}/repos?per_page=100&type=owner")

    public_repos = user.get("public_repos", len(repos))
    original_repos = 0
    total_stars = 0
    lang_bytes: dict[str, int] = {}

    for repo in repos:
        if repo.get("fork"):
            continue
        original_repos += 1
        total_stars += int(repo.get("stargazers_count", 0))
        name = repo.get("name", "")
        if name in EXCLUDE_REPOS:
            continue
        try:
            langs = api_get(repo["languages_url"])
            for lang, count in langs.items():
                lang_bytes[lang] = lang_bytes.get(lang, 0) + int(count)
        except Exception:
            pass

    sorted_langs = sorted(lang_bytes.items(), key=lambda kv: kv[1], reverse=True)
    total_bytes = sum(v for _, v in sorted_langs) or 1
    primary_lang = sorted_langs[0][0] if sorted_langs else "Python"

    top_items = []
    other_bytes = 0
    for idx, (lang, val) in enumerate(sorted_langs):
        if idx < 5:
            top_items.append(
                {
                    "name": lang,
                    "pct": (val / total_bytes) * 100.0,
                    "color": LANG_COLORS.get(lang, "#8b949e"),
                }
            )
        else:
            other_bytes += val

    if other_bytes > 0:
        top_items.append(
            {
                "name": "C++ / MATLAB / Other",
                "pct": (other_bytes / total_bytes) * 100.0,
                "color": "#8b949e",
            }
        )

    return {
        "public_repos": str(public_repos),
        "original_repos": str(original_repos),
        "total_stars": str(total_stars),
        "primary_lang": primary_lang,
        "langs": top_items,
    }


def render_svg(data: dict, mode: str) -> str:
    t = THEMES[mode]
    metrics = [
        {"label": "PUBLIC REPOS", "value": data["public_repos"], "accent": "cyan"},
        {"label": "ORIGINAL REPOS", "value": data["original_repos"], "accent": "violet"},
        {"label": "TOTAL STARS", "value": data["total_stars"], "accent": "amber"},
        {"label": "PRIMARY LANG", "value": data["primary_lang"], "accent": "emerald"},
    ]

    tiles = []
    for idx, m in enumerate(metrics):
        col = idx % 2
        row = idx // 2
        x = 20 + col * 164
        y = 56 + row * 56
        tiles.append(
            f'<rect x="{x}" y="{y}" width="154" height="48" rx="9" fill="{t["surface"]}" stroke="{t["borderSubtle"]}" stroke-width="1" />'
            f'<text x="{x + 12}" y="{y + 18}" class="mono" font-size="9" font-weight="700" letter-spacing="0.8" fill="{t["textMuted"]}">{html.escape(m["label"])}</text>'
            f'<text x="{x + 12}" y="{y + 38}" class="sans" font-size="17" font-weight="700" fill="{t[m["accent"]]}">{html.escape(m["value"])}</text>'
        )

    bar_x = 384
    bar_w = 434
    cur_x = float(bar_x)
    segs = []
    langs = data["langs"]
    for i, item in enumerate(langs):
        seg_w = (bar_x + bar_w - cur_x) if i == len(langs) - 1 else max(4.0, (item["pct"] / 100.0) * bar_w)
        segs.append(f'<rect x="{cur_x:.1f}" y="76" width="{seg_w:.1f}" height="10" fill="{item["color"]}" />')
        cur_x += seg_w

    legends = []
    for idx, item in enumerate(langs):
        col = idx % 2
        row = idx // 2
        x = 384 + col * 222
        y = 110 + row * 22
        legends.append(
            f'<circle cx="{x + 5}" cy="{y - 3.5}" r="4" fill="{item["color"]}" />'
            f'<text x="{x + 15}" y="{y}" class="sans" font-size="11.5" font-weight="500" fill="{t["text"]}">{html.escape(item["name"])}</text>'
            f'<text x="{x + 206}" y="{y}" class="mono" font-size="11" font-weight="500" fill="{t["textSec"]}" text-anchor="end">{item["pct"]:.1f}%</text>'
        )

    today = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d")

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="840" height="176" viewBox="0 0 840 176" fill="none">
  <defs>
    <clipPath id="bar-clip">
      <rect x="{bar_x}" y="76" width="{bar_w}" height="10" rx="5" />
    </clipPath>
    <style>
      .sans {{ font-family: {FONT_SANS}; }}
      .mono {{ font-family: {FONT_MONO}; }}
    </style>
  </defs>

  <rect x="1" y="1" width="838" height="174" rx="14" fill="{t['bg']}" stroke="{t['border']}" stroke-width="1" />
  <path d="M 1 15 Q 1 1 15 1 L 825 1 Q 839 1 839 15 L 839 40 L 1 40 Z" fill="{t['surface']}" />
  <line x1="1" y1="40" x2="839" y2="40" stroke="{t['borderSubtle']}" stroke-width="1" />

  <circle cx="20" cy="21" r="3.5" fill="{t['emerald']}" />
  <text x="32" y="24.5" class="mono" font-size="11" font-weight="600" letter-spacing="0.7" fill="{t['textSec']}">GITHUB TELEMETRY // @{html.escape(USERNAME)}</text>
  <text x="818" y="24.5" class="mono" font-size="10" fill="{t['textMuted']}" text-anchor="end">AUTO-SYNCED · {today}</text>

  {''.join(tiles)}

  <line x1="364" y1="56" x2="364" y2="158" stroke="{t['borderSubtle']}" stroke-width="1" />

  <text x="384" y="65" class="mono" font-size="10" font-weight="700" letter-spacing="0.9" fill="{t['textMuted']}">LANGUAGE SPECTRUM (ORIGINAL REPOS)</text>
  <g clip-path="url(#bar-clip)">
    {''.join(segs)}
  </g>
  {''.join(legends)}
</svg>
"""


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    data = fetch_metrics(USERNAME)
    for mode in ("dark", "light"):
        (OUT_DIR / f"stats-{mode}.svg").write_text(render_svg(data, mode), encoding="utf-8")
    print(f"Updated stats SVGs for @{USERNAME}")


if __name__ == "__main__":
    main()
