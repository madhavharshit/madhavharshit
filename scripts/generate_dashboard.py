#!/usr/bin/env python3
"""
Dynamic Monochrome GitHub Profile Dashboard SVG Generator
Fetches live GitHub telemetry (REST + GraphQL) and renders dual-theme
(Dark & Light) architectural monochrome animated Bento SVGs into ./assets/.
Zero external dependencies — runs cleanly in Python 3.9+ and GitHub Actions.
"""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parent.parent
ASSETS_DIR = ROOT / "assets"

USERNAME = os.environ.get("GITHUB_USERNAME", "madhavharshit").strip() or "madhavharshit"
STATS_TOKEN = os.environ.get("STATS_TOKEN", "").strip()
GITHUB_TOKEN = STATS_TOKEN or os.environ.get("GITHUB_TOKEN", "").strip()
OFFLINE_MODE = os.environ.get("DASHBOARD_OFFLINE", "").strip().lower() in ("1", "true", "yes")

DISPLAY_NAME = "Harshit Madhav Pachauri"
BIO_TAGLINE = "CS Undergrad @ TIET · Building ML, Agentic AI, OCR & mobile AR systems."

FEATURED_PROJECTS: list[dict[str, Any]] = [
    {
        "slug": "skillbridge",
        "repo": "SkillBridge",
        "title": "SkillBridge",
        "category": "AI · MOBILE AR",
        "description": (
            "Turn technical manuals and training videos into searchable knowledge, "
            "expert-approved procedures, and hands-on mobile AR training."
        ),
        "default_language": "Python",
        "default_stars": 2,
        "default_forks": 1,
        "forked_from": None,
        "tags": ["RAG", "FAISS", "Whisper", "MindAR"],
        "motif": "ar_cube",
    },
    {
        "slug": "compliscan",
        "repo": "CompliScan",
        "title": "CompliScan",
        "category": "OCR · COMPLIANCE",
        "description": (
            "OCR-powered inspection platform for checking product-label declarations "
            "and tracking compliance cases with visual evidence."
        ),
        "default_language": "Python",
        "default_stars": 0,
        "default_forks": 0,
        "forked_from": "sawaransh/CompliScan",
        "tags": ["PaddleOCR", "Tesseract", "FastAPI"],
        "motif": "ocr_scan",
    },
    {
        "slug": "lilacnotes",
        "repo": "LilacNotes",
        "title": "LilacNotes",
        "category": "NATIVE · E2EE SYNC",
        "description": (
            "Lilac Notes for Android and macOS. Offline Markdown notes, checklists, "
            "and self-hostable end-to-end encrypted sync."
        ),
        "default_language": "Kotlin",
        "default_stars": 0,
        "default_forks": 0,
        "forked_from": "sawaransh/LilacNotes",
        "tags": ["Kotlin", "Android", "macOS", "Markdown"],
        "motif": "encrypted_note",
    },
    {
        "slug": "footscape",
        "repo": "Footscape",
        "title": "Footscape",
        "category": "FULL-STACK · COMMUNITY",
        "description": (
            "Football community management platform uniting clubs, players, fixtures, "
            "and match-day operations in one modern web experience."
        ),
        "default_language": "JavaScript",
        "default_stars": 0,
        "default_forks": 0,
        "forked_from": "sawaransh/Footscape",
        "tags": ["JavaScript", "React", "Full-Stack"],
        "motif": "pitch_radar",
    },
]

TECH_DOMAINS = [
    {
        "num": "01",
        "title": "Applied AI, ML & Computer Vision",
        "subtitle": "Agentic AI, retrieval pipelines & OCR",
        "icon": "brain",
        "items": ["PyTorch", "RAG", "FAISS", "Whisper", "PaddleOCR"],
    },
    {
        "num": "02",
        "title": "Backend & Data Systems",
        "subtitle": "High-speed APIs, SQL & encrypted sync",
        "icon": "server",
        "items": ["Python", "FastAPI", "Node.js", "Express", "PostgreSQL"],
    },
    {
        "num": "03",
        "title": "Web, Mobile & Native",
        "subtitle": "Cross-platform & desktop apps",
        "icon": "layers",
        "items": ["Kotlin", "JavaScript", "React", "React Native", "Expo"],
    },
    {
        "num": "04",
        "title": "Spatial AR & DevOps",
        "subtitle": "WebAR experiences & CI/CD automation",
        "icon": "cube",
        "items": ["MindAR", "A-Frame", "Docker", "Git", "Actions"],
    },
]

# Swiss Editorial Monochrome Palette (Pure Neutral Zinc/Obsidian & Alabaster/Ink)
THEMES: dict[str, dict[str, str]] = {
    "dark": {
        "canvas": "#0D1117",
        "card_top": "#15171C",
        "card_bot": "#0C0E12",
        "subcard": "#1A1D23",
        "subcard_border": "#2A2E37",
        "border": "#262A33",
        "border_hi": "#3F4552",
        "grid_dot": "#2E333E",
        "text_primary": "#FAFAFA",
        "text_bright": "#E4E4E7",
        "text_secondary": "#A1A1AA",
        "text_muted": "#71717A",
        "accent": "#F4F4F5",
        "accent_soft": "#D4D4D8",
        "accent_dim": "#52525B",
        "pill_bg": "#181B21",
        "pill_border": "#2C303A",
        "pill_text": "#D4D4D8",
        "cta_bg": "#F4F4F5",
        "cta_text": "#09090B",
        "divider": "#232730",
        "glow": "#FFFFFF",
        "glow_opacity": "0.08",
        "rim_opacity": "0.35",
    },
    "light": {
        "canvas": "#FFFFFF",
        "card_top": "#FFFFFF",
        "card_bot": "#F7F7F8",
        "subcard": "#F4F4F5",
        "subcard_border": "#E4E4E7",
        "border": "#E4E4E7",
        "border_hi": "#D4D4D8",
        "grid_dot": "#D4D4D8",
        "text_primary": "#09090B",
        "text_bright": "#18181B",
        "text_secondary": "#52525B",
        "text_muted": "#71717A",
        "accent": "#18181B",
        "accent_soft": "#3F3F46",
        "accent_dim": "#A1A1AA",
        "pill_bg": "#F4F4F5",
        "pill_border": "#E4E4E7",
        "pill_text": "#27272A",
        "cta_bg": "#18181B",
        "cta_text": "#FAFAFA",
        "divider": "#E4E4E7",
        "glow": "#18181B",
        "glow_opacity": "0.05",
        "rim_opacity": "0.22",
    },
}

FONT_SANS = "-apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif"
FONT_MONO = "'SFMono-Regular', Consolas, 'Liberation Mono', Menlo, monospace"


# ---------------------------------------------------------------------------
# GitHub API Client (Live Data + Graceful Offline Fallback)
# ---------------------------------------------------------------------------

def github_get(url: str, timeout: int = 8) -> Any | None:
    if OFFLINE_MODE:
        return None
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "madhavharshit-dashboard-generator",
    }
    if GITHUB_TOKEN:
        headers["Authorization"] = f"Bearer {GITHUB_TOKEN}"
    req = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, OSError):
        return None


def github_graphql(query: str, variables: dict[str, Any], timeout: int = 10) -> Any | None:
    if OFFLINE_MODE or not GITHUB_TOKEN:
        return None
    payload = json.dumps({"query": query, "variables": variables}).encode("utf-8")
    headers = {
        "Accept": "application/vnd.github+json",
        "Content-Type": "application/json",
        "Authorization": f"Bearer {GITHUB_TOKEN}",
        "User-Agent": "madhavharshit-dashboard-generator",
    }
    req = urllib.request.Request("https://api.github.com/graphql", data=payload, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, OSError):
        return None


def relative_time(iso_str: str | None) -> str:
    if not iso_str:
        return "Active"
    try:
        dt = datetime.fromisoformat(iso_str.replace("Z", "+00:00"))
        now = datetime.now(timezone.utc)
        delta = max(0, int((now - dt).total_seconds()))
        if delta < 3600:
            mins = max(1, delta // 60)
            return f"{mins}m ago"
        if delta < 86400:
            return f"{delta // 3600}h ago"
        days = delta // 86400
        if days < 30:
            return f"{days}d ago"
        months = days // 30
        if months < 12:
            return f"{months}mo ago"
        return f"{months // 12}y ago"
    except ValueError:
        return "Active"


def collect_telemetry() -> dict[str, Any]:
    """Fetch live GitHub metrics; fall back gracefully to verified baseline data."""
    now_utc = datetime.now(timezone.utc)
    synced_label = now_utc.strftime("%b %d, %Y · %H:%M UTC")

    user_data = github_get(f"https://api.github.com/users/{USERNAME}")
    authed_repos = (
        github_get("https://api.github.com/user/repos?affiliation=owner&per_page=100&sort=updated")
        if STATS_TOKEN
        else None
    )
    public_repos_data = github_get(f"https://api.github.com/users/{USERNAME}/repos?per_page=100&sort=updated")
    repos_data = authed_repos if isinstance(authed_repos, list) and authed_repos else public_repos_data

    live_connected = isinstance(user_data, dict) and "login" in user_data

    repos_by_lower: dict[str, dict[str, Any]] = {}
    if isinstance(repos_data, list):
        for r in repos_data:
            if isinstance(r, dict) and r.get("name"):
                repos_by_lower[r["name"].lower()] = r

    # Enrich featured projects
    enriched_projects: list[dict[str, Any]] = []
    for proj in FEATURED_PROJECTS:
        p = dict(proj)
        live = repos_by_lower.get(proj["repo"].lower())
        if not live and live_connected:
            live = github_get(f"https://api.github.com/repos/{USERNAME}/{proj['repo']}")
        if isinstance(live, dict) and live.get("name"):
            p["stars"] = int(live.get("stargazers_count", proj["default_stars"]))
            p["forks"] = int(live.get("forks_count", proj["default_forks"]))
            p["language"] = live.get("language") or proj["default_language"]
            p["updated"] = relative_time(live.get("pushed_at") or live.get("updated_at"))
            if live.get("description") and len(live["description"].strip()) >= 55:
                p["description"] = live["description"].strip()
            if live.get("fork") and isinstance(live.get("parent"), dict):
                p["forked_from"] = live["parent"].get("full_name") or proj["forked_from"]
        else:
            p["stars"] = proj["default_stars"]
            p["forks"] = proj["default_forks"]
            p["language"] = proj["default_language"]
            p["updated"] = "Pinned"
        enriched_projects.append(p)

    # Aggregate repo count
    if isinstance(repos_data, list) and repos_data:
        if isinstance(authed_repos, list) and authed_repos:
            repo_count = sum(
                1 for r in authed_repos
                if isinstance(r, dict) and (r.get("owner", {}).get("login", "").lower() == USERNAME.lower())
            )
        else:
            repo_count = int(user_data.get("public_repos", len(repos_data))) if isinstance(user_data, dict) else len(repos_data)
    else:
        repo_count = 17

    # GraphQL Contribution Calendar (live inside GitHub Actions with PROFILE_STATS_TOKEN / GITHUB_TOKEN)
    yearly_contributions: int | None = None
    current_streak: int | None = None

    gql_query = """
    query($login: String!) {
      user(login: $login) {
        contributionsCollection {
          contributionCalendar {
            totalContributions
            weeks {
              contributionDays {
                contributionCount
                date
              }
            }
          }
        }
      }
    }
    """
    gql_resp = github_graphql(gql_query, {"login": USERNAME})
    try:
        cal = gql_resp["data"]["user"]["contributionsCollection"]["contributionCalendar"]
        yearly_contributions = int(cal["totalContributions"])
        weeks = cal["weeks"]
        all_days = [d for w in weeks for d in w["contributionDays"]]
        streak = 0
        for idx, day in enumerate(reversed(all_days)):
            c = int(day["contributionCount"])
            if c > 0:
                streak += 1
            elif idx == 0:
                continue
            else:
                break
        current_streak = streak
    except (TypeError, KeyError, IndexError):
        pass

    return {
        "username": USERNAME,
        "synced_label": synced_label,
        "live_connected": live_connected,
        "repo_count": repo_count,
        "yearly_contributions": yearly_contributions,
        "current_streak": current_streak,
        "projects": enriched_projects,
    }


# ---------------------------------------------------------------------------
# Typography & SVG Layout Helpers
# ---------------------------------------------------------------------------

def wrap_text(text: str, max_chars: int, max_lines: int = 3) -> list[str]:
    words = text.split()
    lines: list[str] = []
    cur = ""
    for word in words:
        candidate = f"{cur} {word}".strip()
        if len(candidate) <= max_chars:
            cur = candidate
        else:
            if cur:
                lines.append(cur)
            cur = word
            if len(lines) == max_lines - 1:
                break
    if cur and len(lines) < max_lines:
        consumed = sum(len(l.split()) for l in lines)
        rest = " ".join(words[consumed:])
        if len(rest) > max_chars:
            rest = rest[: max_chars - 1].rstrip(" ,.;:") + "…"
        lines.append(rest)
    return lines[:max_lines]


def est_pill_width(label: str, char_w: float = 6.5, pad_x: float = 18.0) -> float:
    return round(len(label) * char_w + pad_x, 1)


def render_pills(
    items: list[str],
    x_start: float,
    y: float,
    bg: str,
    border: str,
    text_color: str,
    dot_color: str | None = None,
    height: float = 23.0,
    gap: float = 7.0,
    max_x: float = 416.0,
) -> str:
    parts: list[str] = []
    cx = x_start
    for idx, label in enumerate(items):
        w = est_pill_width(label, char_w=6.5, pad_x=18.0)
        if cx + w > max_x:
            break
        dot_svg = ""
        text_x = cx + w / 2
        if dot_color and idx == 0:
            w += 8
            dot_svg = f'<circle cx="{cx + 10:.1f}" cy="{y + height / 2:.1f}" r="2.4" fill="{dot_color}"/>'
            text_x = cx + w / 2 + 4
        parts.append(
            f'<g>'
            f'<rect x="{cx:.1f}" y="{y:.1f}" width="{w:.1f}" height="{height:.1f}" rx="{height/2:.1f}" '
            f'fill="{bg}" stroke="{border}" stroke-width="1"/>'
            f'{dot_svg}'
            f'<text x="{text_x:.1f}" y="{y + height / 2 + 3.6:.1f}" text-anchor="middle" '
            f'font-family="{FONT_MONO}" font-size="10.5" font-weight="500" fill="{text_color}">{escape(label)}</text>'
            f'</g>'
        )
        cx += w + gap
    return "".join(parts)


# ---------------------------------------------------------------------------
# Component 1: Monochrome Hero Banner (900 x 276)
# ---------------------------------------------------------------------------

def render_hero(data: dict[str, Any], mode: str) -> str:
    t = THEMES[mode]
    status_text = f"GITHUB.COM/{data['username'].upper()}"
    sync_pill = f"SYNCED · {data['synced_label']}" if data["live_connected"] else "AUTO-SYNC · EVERY 6H"

    contrib_val = str(data["yearly_contributions"]) if data["yearly_contributions"] is not None else "130+"
    streak_val = f"{data['current_streak']}d" if data["current_streak"] is not None else "9d"

    kpis = [
        ("CONTRIBUTIONS (1Y)", contrib_val),
        ("ACTIVE STREAK", streak_val),
        ("REPOSITORIES", f"{data['repo_count']:02d}"),
        ("FEATURED BUILDS", f"{len(data['projects']):02d}"),
    ]

    kpi_svg = []
    kpi_x = 32.0
    kpi_y = 196
    kpi_w = 198.5
    kpi_gap = 14.0
    for idx, (label, value) in enumerate(kpis):
        x = kpi_x + idx * (kpi_w + kpi_gap)
        bar_op = "0.95" if idx == 0 else ("0.65" if idx == 1 else "0.4")
        kpi_svg.append(
            f'<g>'
            f'<rect x="{x:.1f}" y="{kpi_y}" width="{kpi_w:.1f}" height="54" rx="12" '
            f'fill="{t["subcard"]}" fill-opacity="0.82" stroke="{t["subcard_border"]}" stroke-width="1"/>'
            f'<rect x="{x + 12:.1f}" y="{kpi_y + 13}" width="2.5" height="28" rx="1.25" fill="{t["accent"]}" opacity="{bar_op}"/>'
            f'<text x="{x + 25:.1f}" y="{kpi_y + 23}" font-family="{FONT_MONO}" font-size="9.5" '
            f'font-weight="600" letter-spacing="0.9" fill="{t["text_muted"]}">{escape(label)}</text>'
            f'<text x="{x + 25:.1f}" y="{kpi_y + 43}" font-family="{FONT_SANS}" font-size="17" '
            f'font-weight="700" fill="{t["text_primary"]}">{escape(value)}</text>'
            f'</g>'
        )

    sync_w = est_pill_width(sync_pill, char_w=6.2, pad_x=22)
    sync_x = 868 - sync_w

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="900" height="276" viewBox="0 0 900 276" fill="none">
  <defs>
    <linearGradient id="bg-{mode}" x1="0" y1="0" x2="900" y2="276" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="{t['card_top']}"/>
      <stop offset="100%" stop-color="{t['card_bot']}"/>
    </linearGradient>
    <linearGradient id="border-rim-{mode}" x1="60" y1="0" x2="840" y2="0" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="{t['accent']}" stop-opacity="0"/>
      <stop offset="50%" stop-color="{t['accent']}" stop-opacity="{t['rim_opacity']}"/>
      <stop offset="100%" stop-color="{t['accent']}" stop-opacity="0"/>
    </linearGradient>
    <linearGradient id="name-grad-{mode}" x1="32" y1="70" x2="540" y2="120" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="{t['text_primary']}"/>
      <stop offset="100%" stop-color="{t['accent_soft']}"/>
    </linearGradient>
    <radialGradient id="spot-1-{mode}" cx="0" cy="0" r="1" gradientUnits="userSpaceOnUse" gradientTransform="translate(200 10) rotate(18) scale(380 175)">
      <stop offset="0%" stop-color="{t['glow']}" stop-opacity="{t['glow_opacity']}"/>
      <stop offset="100%" stop-color="{t['glow']}" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="spot-2-{mode}" cx="0" cy="0" r="1" gradientUnits="userSpaceOnUse" gradientTransform="translate(760 112) scale(180 140)">
      <stop offset="0%" stop-color="{t['glow']}" stop-opacity="{t['glow_opacity']}"/>
      <stop offset="100%" stop-color="{t['glow']}" stop-opacity="0"/>
    </radialGradient>
    <pattern id="dots-{mode}" x="0" y="0" width="22" height="22" patternUnits="userSpaceOnUse">
      <circle cx="2" cy="2" r="0.95" fill="{t['grid_dot']}" opacity="0.5"/>
    </pattern>
    <clipPath id="hero-clip-{mode}">
      <rect x="1" y="1" width="898" height="274" rx="18"/>
    </clipPath>
  </defs>

  <style>
    @keyframes pulseDot {{
      0%, 100% {{ opacity: 1; transform: scale(1); }}
      50% {{ opacity: 0.4; transform: scale(0.85); }}
    }}
    @keyframes pulseRing {{
      0% {{ opacity: 0.55; r: 3.8; }}
      100% {{ opacity: 0; r: 10; }}
    }}
    @keyframes breathe {{
      0%, 100% {{ opacity: 0.8; }}
      50% {{ opacity: 1; }}
    }}
    @keyframes spinSlow {{
      from {{ transform: rotate(0deg); }}
      to {{ transform: rotate(360deg); }}
    }}
    @keyframes spinRev {{
      from {{ transform: rotate(360deg); }}
      to {{ transform: rotate(0deg); }}
    }}
    @keyframes role1 {{
      0%, 28% {{ opacity: 1; transform: translateY(0px); }}
      33%, 95% {{ opacity: 0; transform: translateY(-6px); }}
      100% {{ opacity: 1; transform: translateY(0px); }}
    }}
    @keyframes role2 {{
      0%, 28% {{ opacity: 0; transform: translateY(6px); }}
      33%, 61% {{ opacity: 1; transform: translateY(0px); }}
      66%, 100% {{ opacity: 0; transform: translateY(-6px); }}
    }}
    @keyframes role3 {{
      0%, 61% {{ opacity: 0; transform: translateY(6px); }}
      66%, 94% {{ opacity: 1; transform: translateY(0px); }}
      100% {{ opacity: 0; transform: translateY(-6px); }}
    }}
    .live-dot {{ animation: pulseDot 2.4s ease-in-out infinite; transform-box: fill-box; transform-origin: center; }}
    .live-ring {{ animation: pulseRing 2.4s ease-out infinite; }}
    .spot {{ animation: breathe 8s ease-in-out infinite; }}
    .orbit-1 {{ animation: spinSlow 32s linear infinite; transform-origin: 760px 112px; }}
    .orbit-2 {{ animation: spinRev 22s linear infinite; transform-origin: 760px 112px; }}
    .r1 {{ animation: role1 9s ease-in-out infinite; }}
    .r2 {{ animation: role2 9s ease-in-out infinite; }}
    .r3 {{ animation: role3 9s ease-in-out infinite; }}
  </style>

  <g clip-path="url(#hero-clip-{mode})">
    <rect x="0" y="0" width="900" height="276" rx="18" fill="url(#bg-{mode})"/>
    <rect x="0" y="0" width="900" height="276" fill="url(#dots-{mode})"/>
    <rect x="0" y="0" width="900" height="276" fill="url(#spot-1-{mode})" class="spot"/>
    <rect x="0" y="0" width="900" height="276" fill="url(#spot-2-{mode})" class="spot"/>
    <rect x="0" y="0" width="900" height="1.8" fill="url(#border-rim-{mode})"/>

    <!-- Minimalist Architectural Orbital Wireframe -->
    <g opacity="0.9">
      <circle cx="760" cy="112" r="64" stroke="{t['border_hi']}" stroke-width="1" stroke-dasharray="2 5" opacity="0.7"/>
      <g class="orbit-1">
        <circle cx="760" cy="112" r="49" stroke="{t['accent_soft']}" stroke-width="1.15" stroke-dasharray="30 16 6 16" opacity="0.55"/>
        <circle cx="809" cy="112" r="3.5" fill="{t['accent']}"/>
        <circle cx="711" cy="112" r="2.6" fill="{t['text_secondary']}"/>
      </g>
      <g class="orbit-2">
        <circle cx="760" cy="112" r="32" stroke="{t['text_secondary']}" stroke-width="1.1" stroke-dasharray="14 10" opacity="0.6"/>
        <circle cx="760" cy="80" r="3" fill="{t['accent_soft']}"/>
      </g>
      <polygon points="760,94 776,112 760,130 744,112" fill="{t['accent']}" fill-opacity="0.06" stroke="{t['accent']}" stroke-width="1.3"/>
      <circle cx="760" cy="112" r="3.4" fill="{t['accent']}"/>
      <path d="M718 76 L718 70 L724 70 M796 70 L802 70 L802 76 M718 148 L718 154 L724 154 M796 154 L802 154 L802 148"
            stroke="{t['text_muted']}" stroke-width="1.3" stroke-linecap="round" opacity="0.75"/>
    </g>

    <!-- Top Status Bar -->
    <g>
      <circle cx="40" cy="34" r="3.8" fill="{t['accent']}" class="live-ring"/>
      <circle cx="40" cy="34" r="3.8" fill="{t['accent']}" class="live-dot"/>
      <text x="54" y="37.5" font-family="{FONT_MONO}" font-size="10.5" font-weight="600" letter-spacing="1.2" fill="{t['text_secondary']}">{escape(status_text)}</text>

      <rect x="{sync_x:.1f}" y="22" width="{sync_w:.1f}" height="23" rx="11.5" fill="{t['pill_bg']}" stroke="{t['pill_border']}" stroke-width="1"/>
      <text x="{sync_x + sync_w/2:.1f}" y="37" text-anchor="middle" font-family="{FONT_MONO}" font-size="10" font-weight="500" fill="{t['text_muted']}">{escape(sync_pill)}</text>
    </g>

    <!-- Identity & Animated Role Switcher -->
    <text x="32" y="96" font-family="{FONT_SANS}" font-size="35" font-weight="800" letter-spacing="-0.9" fill="url(#name-grad-{mode})">{escape(DISPLAY_NAME)}</text>

    <g font-family="{FONT_MONO}" font-size="12.8" font-weight="600">
      <g class="r1">
        <text x="32" y="126" fill="{t['text_bright']}">▸  Applied AI · Retrieval-Augmented Systems &amp; OCR</text>
      </g>
      <g class="r2">
        <text x="32" y="126" fill="{t['text_bright']}">▸  Full-Stack &amp; Cross-Platform Engineering (Web · Android · macOS)</text>
      </g>
      <g class="r3">
        <text x="32" y="126" fill="{t['text_bright']}">▸  Computer Vision &amp; Hands-On Mobile Augmented Reality</text>
      </g>
    </g>

    <text x="32" y="160" font-family="{FONT_SANS}" font-size="14.2" font-weight="400" fill="{t['text_secondary']}">{escape(BIO_TAGLINE)}</text>

    <!-- Bottom 4-Tile Live KPI Strip -->
    {"".join(kpi_svg)}
  </g>

  <rect x="0.75" y="0.75" width="898.5" height="274.5" rx="18" stroke="{t['border']}" stroke-width="1.2"/>
</svg>'''


# ---------------------------------------------------------------------------
# Component 2: Individual Clickable Monochrome Project Cards (440 x 244 each)
# ---------------------------------------------------------------------------

def render_project_motif(motif: str, t: dict[str, str]) -> str:
    """Minimalist animated monochrome architectural artwork (356, 20, 60x60)."""
    accent = t["accent"]
    soft = t["text_secondary"]
    muted = t["text_muted"]

    box = (
        f'<rect x="356" y="20" width="60" height="60" rx="14" '
        f'fill="{t["subcard"]}" stroke="{t["subcard_border"]}" stroke-width="1"/>'
    )
    if motif == "ar_cube":
        return box + f'''
        <g>
          <path d="M367 34 L367 29 L372 29 M400 29 L405 29 L405 34 M367 66 L367 71 L372 71 M400 71 L405 71 L405 66"
                stroke="{muted}" stroke-width="1.4" stroke-linecap="round" opacity="0.85"/>
          <g class="float-slow">
            <polygon points="386,34 400,42 386,50 372,42" fill="{accent}" fill-opacity="0.14" stroke="{accent}" stroke-width="1.35"/>
            <polygon points="372,42 386,50 386,65 372,57" fill="{accent}" fill-opacity="0.07" stroke="{soft}" stroke-width="1.3"/>
            <polygon points="400,42 386,50 386,65 400,57" fill="{accent}" fill-opacity="0.04" stroke="{soft}" stroke-width="1.3"/>
            <circle cx="386" cy="50" r="2.2" fill="{accent}"/>
          </g>
        </g>'''
    if motif == "ocr_scan":
        return box + f'''
        <g>
          <rect x="369" y="32" width="34" height="36" rx="5" fill="none" stroke="{soft}" stroke-width="1.35" opacity="0.85"/>
          <line x1="375" y1="40" x2="397" y2="40" stroke="{muted}" stroke-width="1.8" stroke-linecap="round"/>
          <line x1="375" y1="47" x2="392" y2="47" stroke="{muted}" stroke-width="1.8" stroke-linecap="round"/>
          <line x1="375" y1="54" x2="388" y2="54" stroke="{muted}" stroke-width="1.8" stroke-linecap="round"/>
          <rect x="366" y="35" width="40" height="2" rx="1" fill="{accent}" class="scan-beam"/>
          <circle cx="398" cy="61" r="6" fill="{accent}"/>
          <path d="M395.3 61 L397.2 62.9 L400.8 59.2" stroke="{t['canvas']}" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/>
        </g>'''
    if motif == "encrypted_note":
        return box + f'''
        <g>
          <rect x="368" y="31" width="28" height="36" rx="5" fill="{accent}" fill-opacity="0.06" stroke="{soft}" stroke-width="1.35"/>
          <line x1="374" y1="40" x2="389" y2="40" stroke="{accent}" stroke-width="1.7" stroke-linecap="round"/>
          <line x1="374" y1="47" x2="386" y2="47" stroke="{muted}" stroke-width="1.7" stroke-linecap="round"/>
          <line x1="374" y1="54" x2="384" y2="54" stroke="{muted}" stroke-width="1.7" stroke-linecap="round"/>
          <g class="pulse-soft">
            <rect x="387" y="48" width="18" height="15" rx="4" fill="{accent}" stroke="{t['subcard']}" stroke-width="1.5"/>
            <path d="M391.5 48 V44.5 A4.5 4.5 0 0 1 400.5 44.5 V48" fill="none" stroke="{accent}" stroke-width="1.7" stroke-linecap="round"/>
            <circle cx="396" cy="55.5" r="1.8" fill="{t['canvas']}"/>
          </g>
        </g>'''
    return box + f'''
    <g>
      <rect x="367" y="33" width="38" height="34" rx="4" fill="none" stroke="{soft}" stroke-width="1.25" opacity="0.8"/>
      <line x1="386" y1="33" x2="386" y2="67" stroke="{muted}" stroke-width="1.1" opacity="0.65"/>
      <circle cx="386" cy="50" r="7" fill="none" stroke="{muted}" stroke-width="1.15" opacity="0.8"/>
      <path d="M374 42 Q386 38 397 47" fill="none" stroke="{accent}" stroke-width="1.25" stroke-dasharray="2.5 2.5"/>
      <circle cx="374" cy="42" r="2.7" fill="{accent}" class="pulse-soft"/>
      <circle cx="397" cy="47" r="2.7" fill="{soft}" class="pulse-soft"/>
      <circle cx="380" cy="58" r="2.4" fill="{accent}"/>
    </g>'''


def render_project_card(project: dict[str, Any], mode: str) -> str:
    t = THEMES[mode]
    slug = project["slug"]

    desc_lines = wrap_text(project["description"], max_chars=46, max_lines=3)
    desc_svg = "".join(
        f'<text x="24" y="{104 + i * 19}" font-family="{FONT_SANS}" font-size="13" fill="{t["text_secondary"]}">{escape(line)}</text>'
        for i, line in enumerate(desc_lines)
    )

    cat_w = est_pill_width(project["category"], char_w=6.2, pad_x=30)
    if project.get("forked_from"):
        fork_label = f"fork · {project['forked_from'].split('/')[0]}"
        fw = est_pill_width(fork_label, char_w=5.9, pad_x=16)
        fx = 24 + cat_w + 8
        origin_badge = (
            f'<rect x="{fx:.1f}" y="22" width="{fw:.1f}" height="21" rx="10.5" '
            f'fill="none" stroke="{t["pill_border"]}" stroke-width="1"/>'
            f'<text x="{fx + fw/2:.1f}" y="35.8" text-anchor="middle" font-family="{FONT_MONO}" '
            f'font-size="9.5" fill="{t["text_muted"]}">{escape(fork_label)}</text>'
        )
    else:
        orig_label = "original"
        ow = est_pill_width(orig_label, char_w=5.9, pad_x=16)
        ox = 24 + cat_w + 8
        origin_badge = (
            f'<rect x="{ox:.1f}" y="22" width="{ow:.1f}" height="21" rx="10.5" '
            f'fill="{t["accent"]}" fill-opacity="0.11" stroke="{t["border_hi"]}" stroke-width="1"/>'
            f'<text x="{ox + ow/2:.1f}" y="35.8" text-anchor="middle" font-family="{FONT_MONO}" '
            f'font-size="9.5" font-weight="600" fill="{t["text_bright"]}">{orig_label}</text>'
        )

    pills_svg = render_pills(
        project["tags"],
        x_start=24,
        y=162,
        bg=t["pill_bg"],
        border=t["pill_border"],
        text_color=t["pill_text"],
        height=22,
        gap=7,
        max_x=416,
    )

    lang = project["language"]
    stars = project["stars"]
    forks = project["forks"]
    updated = project["updated"]

    motif_svg = render_project_motif(project["motif"], t)

    lang_w = len(lang) * 6.9 + 22
    star_x = 24 + lang_w + 14
    fork_x = star_x + 44
    upd_x = fork_x + 44

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="440" height="244" viewBox="0 0 440 244" fill="none">
  <defs>
    <linearGradient id="pbg-{slug}-{mode}" x1="0" y1="0" x2="440" y2="244" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="{t['card_top']}"/>
      <stop offset="100%" stop-color="{t['card_bot']}"/>
    </linearGradient>
    <radialGradient id="pglow-{slug}-{mode}" cx="0" cy="0" r="1" gradientUnits="userSpaceOnUse" gradientTransform="translate(390 36) rotate(135) scale(185 130)">
      <stop offset="0%" stop-color="{t['glow']}" stop-opacity="{t['glow_opacity']}"/>
      <stop offset="100%" stop-color="{t['glow']}" stop-opacity="0"/>
    </radialGradient>
    <linearGradient id="ptop-{slug}-{mode}" x1="20" y1="0" x2="420" y2="0" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="{t['accent']}" stop-opacity="0"/>
      <stop offset="50%" stop-color="{t['accent']}" stop-opacity="{t['rim_opacity']}"/>
      <stop offset="100%" stop-color="{t['accent']}" stop-opacity="0"/>
    </linearGradient>
    <clipPath id="pclip-{slug}-{mode}">
      <rect x="1" y="1" width="438" height="242" rx="16"/>
    </clipPath>
  </defs>

  <style>
    @keyframes floatSlow {{
      0%, 100% {{ transform: translateY(0px); }}
      50% {{ transform: translateY(-3px); }}
    }}
    @keyframes scanBeam {{
      0%, 100% {{ transform: translateY(0px); opacity: 0.95; }}
      50% {{ transform: translateY(25px); opacity: 0.55; }}
    }}
    @keyframes pulseSoft {{
      0%, 100% {{ opacity: 1; }}
      50% {{ opacity: 0.5; }}
    }}
    .float-slow {{ animation: floatSlow 3.8s ease-in-out infinite; }}
    .scan-beam {{ animation: scanBeam 2.8s ease-in-out infinite; }}
    .pulse-soft {{ animation: pulseSoft 2.8s ease-in-out infinite; }}
  </style>

  <g clip-path="url(#pclip-{slug}-{mode})">
    <rect x="0" y="0" width="440" height="244" rx="16" fill="url(#pbg-{slug}-{mode})"/>
    <rect x="0" y="0" width="440" height="244" fill="url(#pglow-{slug}-{mode})"/>
    <rect x="0" y="0" width="440" height="1.6" fill="url(#ptop-{slug}-{mode})"/>

    <!-- Top Category Pill + Origin Badge -->
    <rect x="24" y="22" width="{cat_w:.1f}" height="21" rx="10.5" fill="{t['pill_bg']}" stroke="{t['pill_border']}" stroke-width="1"/>
    <circle cx="35" cy="32.5" r="2.5" fill="{t['accent']}"/>
    <text x="{42 + (cat_w - 22)/2:.1f}" y="35.8" text-anchor="middle" font-family="{FONT_MONO}" font-size="9.5" font-weight="600" letter-spacing="0.4" fill="{t['text_bright']}">{escape(project['category'])}</text>
    {origin_badge}

    <!-- Bespoke Animated Monochrome Artwork -->
    {motif_svg}

    <!-- Project Title & Description -->
    <text x="24" y="76" font-family="{FONT_SANS}" font-size="22" font-weight="800" letter-spacing="-0.5" fill="{t['text_primary']}">{escape(project['title'])}</text>
    {desc_svg}

    <!-- Tech Stack Chips -->
    {pills_svg}

    <!-- Divider -->
    <line x1="24" y1="200" x2="416" y2="200" stroke="{t['divider']}" stroke-width="1"/>

    <!-- Footer Telemetry Row (Pure Monochrome) -->
    <circle cx="30" cy="222" r="4" fill="{t['accent_soft']}"/>
    <text x="41" y="226" font-family="{FONT_MONO}" font-size="11.5" font-weight="600" fill="{t['text_bright']}">{escape(lang)}</text>

    <!-- Stars -->
    <path d="M{star_x:.1f} 217.5 L{star_x + 1.6:.1f} 220.7 L{star_x + 5.1:.1f} 221.2 L{star_x + 2.5:.1f} 223.6 L{star_x + 3.1:.1f} 227.1 L{star_x:.1f} 225.4 L{star_x - 3.1:.1f} 227.1 L{star_x - 2.5:.1f} 223.6 L{star_x - 5.1:.1f} 221.2 L{star_x - 1.6:.1f} 220.7 Z"
          fill="none" stroke="{t['text_muted']}" stroke-width="1.2" stroke-linejoin="round"/>
    <text x="{star_x + 10:.1f}" y="226" font-family="{FONT_MONO}" font-size="11.5" fill="{t['text_secondary']}">{stars}</text>

    <!-- Forks -->
    <g stroke="{t['text_muted']}" stroke-width="1.2" fill="none" stroke-linecap="round">
      <circle cx="{fork_x:.1f}" cy="218.5" r="1.7"/>
      <circle cx="{fork_x + 6:.1f}" cy="218.5" r="1.7"/>
      <circle cx="{fork_x + 3:.1f}" cy="226.2" r="1.7"/>
      <path d="M{fork_x:.1f} 220.2 V222.2 Q{fork_x:.1f} 223.5 {fork_x + 3:.1f} 223.5 Q{fork_x + 6:.1f} 223.5 {fork_x + 6:.1f} 220.2 M{fork_x + 3:.1f} 223.5 V224.5"/>
    </g>
    <text x="{fork_x + 13:.1f}" y="226" font-family="{FONT_MONO}" font-size="11.5" fill="{t['text_secondary']}">{forks}</text>

    <!-- Synced Age -->
    <text x="{upd_x + 6:.1f}" y="226" font-family="{FONT_MONO}" font-size="10.5" fill="{t['text_muted']}">· {escape(updated)}</text>

    <!-- Inverted Monochrome Explore Pill -->
    <rect x="334" y="210" width="82" height="23" rx="11.5" fill="{t['cta_bg']}"/>
    <text x="375" y="225" text-anchor="middle" font-family="{FONT_MONO}" font-size="10.5" font-weight="700" fill="{t['cta_text']}">Explore ↗</text>
  </g>

  <rect x="0.75" y="0.75" width="438.5" height="242.5" rx="16" stroke="{t['border']}" stroke-width="1.2"/>
</svg>'''


# ---------------------------------------------------------------------------
# Component 3: Monochrome Engineering Stack Architecture (900 x 242)
# ---------------------------------------------------------------------------

def render_domain_icon(icon: str, x: float, y: float, t: dict[str, str]) -> str:
    accent = t["accent"]
    box = f'<rect x="{x}" y="{y}" width="32" height="32" rx="9" fill="{t["subcard"]}" stroke="{t["subcard_border"]}" stroke-width="1"/>'
    cx, cy = x + 16, y + 16
    if icon == "brain":
        return box + (
            f'<circle cx="{cx - 4}" cy="{cy - 3}" r="2.1" fill="{accent}"/>'
            f'<circle cx="{cx + 5}" cy="{cy - 4}" r="2.1" fill="{accent}"/>'
            f'<circle cx="{cx}" cy="{cy + 5}" r="2.1" fill="{accent}"/>'
            f'<path d="M{cx - 4} {cy - 3} L{cx + 5} {cy - 4} L{cx} {cy + 5} Z" fill="none" stroke="{accent}" stroke-width="1.25"/>'
        )
    if icon == "server":
        return box + (
            f'<rect x="{cx - 7}" y="{cy - 6}" width="14" height="5" rx="1.5" fill="none" stroke="{accent}" stroke-width="1.25"/>'
            f'<rect x="{cx - 7}" y="{cy + 1}" width="14" height="5" rx="1.5" fill="none" stroke="{accent}" stroke-width="1.25"/>'
            f'<circle cx="{cx - 4}" cy="{cy - 3.5}" r="1" fill="{accent}"/>'
            f'<circle cx="{cx - 4}" cy="{cy + 3.5}" r="1" fill="{accent}"/>'
        )
    if icon == "layers":
        return box + (
            f'<polygon points="{cx},{cy - 7} {cx + 8},{cy - 2.5} {cx},{cy + 2} {cx - 8},{cy - 2.5}" fill="{accent}" fill-opacity="0.14" stroke="{accent}" stroke-width="1.25"/>'
            f'<polyline points="{cx - 8},{cy + 2} {cx},{cy + 6.5} {cx + 8},{cy + 2}" fill="none" stroke="{accent}" stroke-width="1.25" stroke-linecap="round"/>'
        )
    return box + (
        f'<polygon points="{cx},{cy - 7} {cx + 7},{cy - 3} {cx},{cy + 1} {cx - 7},{cy - 3}" fill="{accent}" fill-opacity="0.16" stroke="{accent}" stroke-width="1.2"/>'
        f'<path d="M{cx - 7} {cy - 3} V{cy + 4} L{cx} {cy + 8} L{cx + 7} {cy + 4} V{cy - 3} M{cx} {cy + 1} V{cy + 8}" fill="none" stroke="{accent}" stroke-width="1.2"/>'
    )


def render_stack(mode: str) -> str:
    t = THEMES[mode]
    cells = []
    cell_w = 442
    cell_h = 113
    gap_x = 16
    gap_y = 16

    for idx, dom in enumerate(TECH_DOMAINS):
        col = idx % 2
        row = idx // 2
        x = col * (cell_w + gap_x)
        y = row * (cell_h + gap_y)

        pills = render_pills(
            dom["items"],
            x_start=x + 20,
            y=y + 72,
            bg=t["pill_bg"],
            border=t["pill_border"],
            text_color=t["pill_text"],
            dot_color=t["accent_soft"],
            height=24,
            gap=7,
            max_x=x + cell_w - 16,
        )

        cells.append(
            f'<g>'
            f'<rect x="{x + 0.75}" y="{y + 0.75}" width="{cell_w - 1.5}" height="{cell_h - 1.5}" rx="15" '
            f'fill="url(#sbg-{mode})" stroke="{t["border"]}" stroke-width="1.2"/>'
            f'{render_domain_icon(dom["icon"], x + 20, y + 20, t)}'
            f'<text x="{x + 64}" y="{y + 34}" font-family="{FONT_SANS}" font-size="14.5" font-weight="700" fill="{t["text_primary"]}">{escape(dom["title"])}</text>'
            f'<text x="{x + 64}" y="{y + 51}" font-family="{FONT_SANS}" font-size="11.5" fill="{t["text_muted"]}">{escape(dom["subtitle"])}</text>'
            f'<text x="{x + cell_w - 20}" y="{y + 34}" text-anchor="end" font-family="{FONT_MONO}" font-size="11" font-weight="700" fill="{t["text_muted"]}">{dom["num"]}</text>'
            f'{pills}'
            f'</g>'
        )

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="900" height="242" viewBox="0 0 900 242" fill="none">
  <defs>
    <linearGradient id="sbg-{mode}" x1="0" y1="0" x2="0" y2="242" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="{t['card_top']}"/>
      <stop offset="100%" stop-color="{t['card_bot']}"/>
    </linearGradient>
  </defs>
  {"".join(cells)}
</svg>'''


# ---------------------------------------------------------------------------
# Entrypoint
# ---------------------------------------------------------------------------

def main() -> None:
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    data = collect_telemetry()

    outputs: dict[str, str] = {}
    for mode in ("dark", "light"):
        outputs[f"hero-{mode}.svg"] = render_hero(data, mode)
        for proj in data["projects"]:
            outputs[f"project-{proj['slug']}-{mode}.svg"] = render_project_card(proj, mode)
        outputs[f"stack-{mode}.svg"] = render_stack(mode)

    for filename, svg in outputs.items():
        (ASSETS_DIR / filename).write_text(svg, encoding="utf-8")

    mode_str = "LIVE API" if data["live_connected"] else "OFFLINE BASELINE"
    print(f"[dashboard] Generated {len(outputs)} monochrome SVGs in {ASSETS_DIR} ({mode_str}, user=@{data['username']})")


if __name__ == "__main__":
    main()
