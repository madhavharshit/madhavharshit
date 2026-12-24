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
            "Technical manuals & videos turned into searchable knowledge "
            "and hands-on mobile AR training."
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
            "OCR-powered inspection platform for checking product-label "
            "declarations & compliance cases."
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
            "Offline Markdown notes & checklists for Android and macOS "
            "with self-hostable encrypted sync."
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
            "Football community management platform uniting clubs, "
            "players, fixtures, and match operations."
        ),
        "default_language": "JavaScript",
        "default_stars": 0,
        "default_forks": 0,
        "forked_from": "sawaransh/Footscape",
        "tags": ["JavaScript", "React", "Full-Stack"],
        "motif": "pitch_radar",
    },
]

# Single-line monochrome tech stack tiles rendered inside the Hero card
HERO_STACK_TILES: list[tuple[str, str]] = [
    ("python", "Python"),
    ("pytorch", "PyTorch"),
    ("fastapi", "FastAPI"),
    ("rag", "RAG"),
    ("kotlin", "Kotlin"),
    ("javascript", "JavaScript"),
    ("react", "React"),
    ("postgres", "PostgreSQL"),
    ("docker", "Docker"),
]

# OLED Tech-Black & Precision Ceramic White Palette
THEMES: dict[str, dict[str, str]] = {
    "dark": {
        "canvas": "#000000",
        "card_top": "#0E0E12",
        "card_mid": "#060608",
        "card_bot": "#020203",
        "subcard_top": "#121216",
        "subcard": "#0A0A0D",
        "subcard_border": "#2A2A32",
        "subcard_hi": "#454552",
        "border": "#27272F",
        "border_hi": "#484854",
        "grid_dot": "#34343E",
        "text_primary": "#FFFFFF",
        "text_bright": "#F4F4F6",
        "text_secondary": "#C4C4CE",
        "text_muted": "#8A8A96",
        "accent": "#FFFFFF",
        "accent_soft": "#E4E4EA",
        "accent_dim": "#5A5A66",
        "pill_bg": "#0B0B0F",
        "pill_border": "#2D2D36",
        "pill_text": "#E4E4EC",
        "cta_bg": "#FFFFFF",
        "cta_text": "#000000",
        "divider": "#1D1D24",
        "glow": "#FFFFFF",
        "glow_opacity": "0.11",
        "rim_opacity": "0.70",
        "sheen_opacity": "0.06",
    },
    "light": {
        "canvas": "#FFFFFF",
        "card_top": "#FFFFFF",
        "card_mid": "#FAFAFB",
        "card_bot": "#F4F4F6",
        "subcard_top": "#FFFFFF",
        "subcard": "#F5F5F7",
        "subcard_border": "#DCDCE2",
        "subcard_hi": "#A1A1AA",
        "border": "#D8D8DF",
        "border_hi": "#A1A1AA",
        "grid_dot": "#D0D0D8",
        "text_primary": "#000000",
        "text_bright": "#09090B",
        "text_secondary": "#3F3F46",
        "text_muted": "#666670",
        "accent": "#000000",
        "accent_soft": "#27272A",
        "accent_dim": "#A1A1AA",
        "pill_bg": "#FFFFFF",
        "pill_border": "#D4D4DC",
        "pill_text": "#18181B",
        "cta_bg": "#000000",
        "cta_text": "#FFFFFF",
        "divider": "#E4E4EA",
        "glow": "#000000",
        "glow_opacity": "0.045",
        "rim_opacity": "0.30",
        "sheen_opacity": "0.03",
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

    # GraphQL Contribution Calendar (live inside GitHub Actions)
    yearly_contributions: int | None = None
    gql_query = """
    query($login: String!) {
      user(login: $login) {
        contributionsCollection {
          contributionCalendar {
            totalContributions
          }
        }
      }
    }
    """
    gql_resp = github_graphql(gql_query, {"login": USERNAME})
    try:
        yearly_contributions = int(
            gql_resp["data"]["user"]["contributionsCollection"]["contributionCalendar"]["totalContributions"]
        )
    except (TypeError, KeyError, IndexError):
        pass

    return {
        "username": USERNAME,
        "synced_label": synced_label,
        "live_connected": live_connected,
        "repo_count": repo_count,
        "yearly_contributions": yearly_contributions,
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
    height: float = 23.0,
    gap: float = 7.0,
    max_x: float = 416.0,
) -> str:
    parts: list[str] = []
    cx = x_start
    for label in items:
        w = est_pill_width(label, char_w=6.5, pad_x=18.0)
        if cx + w > max_x:
            break
        parts.append(
            f'<g>'
            f'<rect x="{cx:.1f}" y="{y:.1f}" width="{w:.1f}" height="{height:.1f}" rx="{height/2:.1f}" '
            f'fill="{bg}" stroke="{border}" stroke-width="1"/>'
            f'<text x="{cx + w / 2:.1f}" y="{y + height / 2 + 3.6:.1f}" text-anchor="middle" '
            f'font-family="{FONT_MONO}" font-size="10.5" font-weight="500" fill="{text_color}">{escape(label)}</text>'
            f'</g>'
        )
        cx += w + gap
    return "".join(parts)


# ---------------------------------------------------------------------------
# Monochrome Minimalist Tech Icons (centered around cx, cy — ~14x14px)
# ---------------------------------------------------------------------------

def render_tech_icon(key: str, cx: float, cy: float, t: dict[str, str]) -> str:
    c = t["accent"]
    s = t["text_secondary"]
    if key == "python":
        # Geometric interlocking dual-bracket emblem
        return (
            f'<path d="M{cx-4:.1f} {cy-1.5:.1f} V{cy-4.5:.1f} A2 2 0 0 1 {cx-2:.1f} {cy-6.5:.1f} H{cx+2.5:.1f} A2 2 0 0 1 {cx+4.5:.1f} {cy-4.5:.1f} V{cy-1.5:.1f} A2 2 0 0 1 {cx+2.5:.1f} {cy+0.5:.1f} H{cx-2.5:.1f}" fill="none" stroke="{c}" stroke-width="1.35" stroke-linecap="round"/>'
            f'<path d="M{cx+4:.1f} {cy+1.5:.1f} V{cy+4.5:.1f} A2 2 0 0 1 {cx+2:.1f} {cy+6.5:.1f} H{cx-2.5:.1f} A2 2 0 0 1 {cx-4.5:.1f} {cy+4.5:.1f} V{cy+1.5:.1f} A2 2 0 0 1 {cx-2.5:.1f} {cy-0.5:.1f} H{cx+2.5:.1f}" fill="none" stroke="{s}" stroke-width="1.35" stroke-linecap="round"/>'
            f'<circle cx="{cx-1.6:.1f}" cy="{cy-4:.1f}" r="0.9" fill="{c}"/>'
            f'<circle cx="{cx+1.6:.1f}" cy="{cy+4:.1f}" r="0.9" fill="{s}"/>'
        )
    if key == "pytorch":
        # Open ring + spark dot
        return (
            f'<path d="M{cx+4.2:.1f} {cy-3.8:.1f} A5.7 5.7 0 1 1 {cx-0.2:.1f} {cy-5.7:.1f}" fill="none" stroke="{c}" stroke-width="1.45" stroke-linecap="round"/>'
            f'<circle cx="{cx+3.2:.1f}" cy="{cy-5.2:.1f}" r="1.3" fill="{c}"/>'
        )
    if key == "fastapi":
        # Lightning bolt inside circle
        return (
            f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="6.3" fill="none" stroke="{s}" stroke-width="1.2"/>'
            f'<polygon points="{cx+0.8:.1f},{cy-4.2:.1f} {cx-3.1:.1f},{cy+0.6:.1f} {cx-0.2:.1f},{cy+0.6:.1f} {cx-0.9:.1f},{cy+4.2:.1f} {cx+3.1:.1f},{cy-0.6:.1f} {cx+0.2:.1f},{cy-0.6:.1f}" fill="{c}"/>'
        )
    if key == "rag":
        # Connected vector knowledge triangle
        return (
            f'<path d="M{cx-4.5:.1f} {cy-3:.1f} L{cx+4.8:.1f} {cy-3.8:.1f} L{cx:.1f} {cy+4.8:.1f} Z" fill="none" stroke="{s}" stroke-width="1.2"/>'
            f'<circle cx="{cx-4.5:.1f}" cy="{cy-3:.1f}" r="1.8" fill="{c}"/>'
            f'<circle cx="{cx+4.8:.1f}" cy="{cy-3.8:.1f}" r="1.8" fill="{c}"/>'
            f'<circle cx="{cx:.1f}" cy="{cy+4.8:.1f}" r="1.8" fill="{c}"/>'
        )
    if key == "kotlin":
        # Crisp geometric Kotlin K-wedge
        return (
            f'<polygon points="{cx-5.2:.1f},{cy-5.2:.1f} {cx+5.2:.1f},{cy-5.2:.1f} {cx+0.2:.1f},{cy:.1f} {cx+5.2:.1f},{cy+5.2:.1f} {cx-5.2:.1f},{cy+5.2:.1f}" fill="{c}" fill-opacity="0.16" stroke="{c}" stroke-width="1.3" stroke-linejoin="round"/>'
        )
    if key == "javascript":
        # Clean rounded JS keycap monogram
        return (
            f'<rect x="{cx-6.2:.1f}" y="{cy-6.2:.1f}" width="12.4" height="12.4" rx="2.6" fill="none" stroke="{s}" stroke-width="1.25"/>'
            f'<text x="{cx+0.3:.1f}" y="{cy+3.3:.1f}" text-anchor="middle" font-family="{FONT_MONO}" font-size="7.5" font-weight="800" fill="{c}">JS</text>'
        )
    if key == "react":
        # Iconic atomic 3-orbit emblem
        return (
            f'<ellipse cx="{cx:.1f}" cy="{cy:.1f}" rx="6.6" ry="2.6" fill="none" stroke="{s}" stroke-width="1.1"/>'
            f'<ellipse cx="{cx:.1f}" cy="{cy:.1f}" rx="6.6" ry="2.6" fill="none" stroke="{s}" stroke-width="1.1" transform="rotate(60 {cx:.1f} {cy:.1f})"/>'
            f'<ellipse cx="{cx:.1f}" cy="{cy:.1f}" rx="6.6" ry="2.6" fill="none" stroke="{s}" stroke-width="1.1" transform="rotate(-60 {cx:.1f} {cy:.1f})"/>'
            f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="1.5" fill="{c}"/>'
        )
    if key == "postgres":
        # Crisp stacked database cylinder
        return (
            f'<ellipse cx="{cx:.1f}" cy="{cy-4:.1f}" rx="5.5" ry="2.1" fill="none" stroke="{c}" stroke-width="1.25"/>'
            f'<path d="M{cx-5.5:.1f} {cy-4:.1f} V{cy+4:.1f} A5.5 2.1 0 0 0 {cx+5.5:.1f} {cy+4:.1f} V{cy-4:.1f}" fill="none" stroke="{s}" stroke-width="1.25"/>'
            f'<path d="M{cx-5.5:.1f} {cy:.1f} A5.5 2.1 0 0 0 {cx+5.5:.1f} {cy:.1f}" fill="none" stroke="{s}" stroke-width="1.1"/>'
        )
    # docker: clean container stack
    return (
        f'<rect x="{cx-5.8:.1f}" y="{cy-1:.1f}" width="3.4" height="3" rx="0.6" fill="none" stroke="{c}" stroke-width="1.15"/>'
        f'<rect x="{cx-1.6:.1f}" y="{cy-1:.1f}" width="3.4" height="3" rx="0.6" fill="none" stroke="{c}" stroke-width="1.15"/>'
        f'<rect x="{cx+2.6:.1f}" y="{cy-1:.1f}" width="3.4" height="3" rx="0.6" fill="none" stroke="{c}" stroke-width="1.15"/>'
        f'<rect x="{cx-1.6:.1f}" y="{cy-4.8:.1f}" width="3.4" height="3" rx="0.6" fill="none" stroke="{s}" stroke-width="1.15"/>'
        f'<path d="M{cx-6.6:.1f} {cy+3.5:.1f} H{cx+6.4:.1f} Q{cx+4.5:.1f} {cy+6.2:.1f} {cx:.1f} {cy+6.2:.1f} Q{cx-4.8:.1f} {cy+6.2:.1f} {cx-6.6:.1f} {cy+3.5:.1f} Z" fill="none" stroke="{c}" stroke-width="1.2"/>'
    )


# ---------------------------------------------------------------------------
# Component 1: Compact Monochrome Hero Banner (900 x 204)
# ---------------------------------------------------------------------------

def render_hero(data: dict[str, Any], mode: str) -> str:
    t = THEMES[mode]
    status_text = f"GITHUB.COM/{data['username'].upper()}"
    if data["yearly_contributions"] is not None:
        sync_pill = f"{data['repo_count']} REPOS · {data['yearly_contributions']} CONTRIBUTIONS"
    elif data["live_connected"]:
        sync_pill = f"SYNCED · {data['synced_label']}"
    else:
        sync_pill = "AUTO-SYNC · EVERY 6H"

    # Single horizontal line of 9 uniform monochrome tech tiles spanning x=28..872 (844px)
    n_tiles = len(HERO_STACK_TILES)
    tile_gap = 9.0
    total_w = 844.0
    tile_w = (total_w - tile_gap * (n_tiles - 1)) / n_tiles  # 85.77px
    tile_h = 44.0
    tile_y = 142.0

    tiles_svg = []
    for idx, (icon_key, label) in enumerate(HERO_STACK_TILES):
        tx = 28.0 + idx * (tile_w + tile_gap)
        cx = tx + tile_w / 2.0
        tiles_svg.append(
            f'<g>'
            f'<rect x="{tx:.1f}" y="{tile_y:.1f}" width="{tile_w:.1f}" height="{tile_h:.1f}" rx="10" '
            f'fill="url(#keycap-{mode})" stroke="{t["subcard_border"]}" stroke-width="1"/>'
            f'<line x1="{tx + 12:.1f}" y1="{tile_y + 0.6:.1f}" x2="{tx + tile_w - 12:.1f}" y2="{tile_y + 0.6:.1f}" '
            f'stroke="{t["accent"]}" stroke-opacity="0.32" stroke-width="0.9"/>'
            f'{render_tech_icon(icon_key, cx, tile_y + 15.5, t)}'
            f'<text x="{cx:.1f}" y="{tile_y + 35.5:.1f}" text-anchor="middle" '
            f'font-family="{FONT_SANS}" font-size="10" font-weight="600" fill="{t["text_bright"]}">{escape(label)}</text>'
            f'</g>'
        )

    sync_w = est_pill_width(sync_pill, char_w=6.0, pad_x=20)
    sync_x = 872 - sync_w

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="900" height="204" viewBox="0 0 900 204" fill="none">
  <defs>
    <linearGradient id="bg-{mode}" x1="0" y1="0" x2="900" y2="204" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="{t['card_top']}"/>
      <stop offset="45%" stop-color="{t['card_mid']}"/>
      <stop offset="100%" stop-color="{t['card_bot']}"/>
    </linearGradient>
    <linearGradient id="keycap-{mode}" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="{t['subcard_top']}"/>
      <stop offset="100%" stop-color="{t['subcard']}"/>
    </linearGradient>
    <linearGradient id="sheen-{mode}" x1="0" y1="0" x2="520" y2="204" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="{t['glow']}" stop-opacity="{t['sheen_opacity']}"/>
      <stop offset="45%" stop-color="{t['glow']}" stop-opacity="0"/>
      <stop offset="100%" stop-color="{t['glow']}" stop-opacity="0"/>
    </linearGradient>
    <linearGradient id="border-rim-{mode}" x1="40" y1="0" x2="860" y2="0" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="{t['accent']}" stop-opacity="0"/>
      <stop offset="28%" stop-color="{t['accent']}" stop-opacity="{t['rim_opacity']}"/>
      <stop offset="50%" stop-color="{t['accent']}" stop-opacity="0.9"/>
      <stop offset="72%" stop-color="{t['accent']}" stop-opacity="{t['rim_opacity']}"/>
      <stop offset="100%" stop-color="{t['accent']}" stop-opacity="0"/>
    </linearGradient>
    <linearGradient id="name-grad-{mode}" x1="28" y1="48" x2="500" y2="92" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="{t['text_primary']}"/>
      <stop offset="70%" stop-color="{t['text_primary']}"/>
      <stop offset="100%" stop-color="{t['text_secondary']}"/>
    </linearGradient>
    <radialGradient id="spot-1-{mode}" cx="0" cy="0" r="1" gradientUnits="userSpaceOnUse" gradientTransform="translate(220 0) rotate(12) scale(400 135)">
      <stop offset="0%" stop-color="{t['glow']}" stop-opacity="{t['glow_opacity']}"/>
      <stop offset="100%" stop-color="{t['glow']}" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="spot-2-{mode}" cx="0" cy="0" r="1" gradientUnits="userSpaceOnUse" gradientTransform="translate(794 86) scale(130 105)">
      <stop offset="0%" stop-color="{t['glow']}" stop-opacity="{t['glow_opacity']}"/>
      <stop offset="100%" stop-color="{t['glow']}" stop-opacity="0"/>
    </radialGradient>
    <filter id="glow-{mode}" x="-50%" y="-50%" width="200%" height="200%">
      <feGaussianBlur stdDeviation="2.4" result="blur"/>
      <feMerge>
        <feMergeNode in="blur"/>
        <feMergeNode in="SourceGraphic"/>
      </feMerge>
    </filter>
    <pattern id="dots-{mode}" x="0" y="0" width="20" height="20" patternUnits="userSpaceOnUse">
      <circle cx="2" cy="2" r="0.85" fill="{t['grid_dot']}" opacity="0.45"/>
    </pattern>
    <clipPath id="hero-clip-{mode}">
      <rect x="1" y="1" width="898" height="202" rx="16"/>
    </clipPath>
  </defs>

  <style>
    @keyframes pulseDot {{
      0%, 100% {{ opacity: 1; transform: scale(1); }}
      50% {{ opacity: 0.45; transform: scale(0.86); }}
    }}
    @keyframes pulseRing {{
      0% {{ opacity: 0.65; r: 3.5; }}
      100% {{ opacity: 0; r: 10; }}
    }}
    @keyframes breathe {{
      0%, 100% {{ opacity: 0.78; }}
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
      33%, 95% {{ opacity: 0; transform: translateY(-5px); }}
      100% {{ opacity: 1; transform: translateY(0px); }}
    }}
    @keyframes role2 {{
      0%, 28% {{ opacity: 0; transform: translateY(5px); }}
      33%, 61% {{ opacity: 1; transform: translateY(0px); }}
      66%, 100% {{ opacity: 0; transform: translateY(-5px); }}
    }}
    @keyframes role3 {{
      0%, 61% {{ opacity: 0; transform: translateY(5px); }}
      66%, 94% {{ opacity: 1; transform: translateY(0px); }}
      100% {{ opacity: 0; transform: translateY(-5px); }}
    }}
    .live-dot {{ animation: pulseDot 2.4s ease-in-out infinite; transform-box: fill-box; transform-origin: center; }}
    .live-ring {{ animation: pulseRing 2.4s ease-out infinite; }}
    .spot {{ animation: breathe 7s ease-in-out infinite; }}
    .orbit-1 {{ animation: spinSlow 30s linear infinite; transform-origin: 794px 86px; }}
    .orbit-2 {{ animation: spinRev 20s linear infinite; transform-origin: 794px 86px; }}
    .r1 {{ animation: role1 9s ease-in-out infinite; }}
    .r2 {{ animation: role2 9s ease-in-out infinite; }}
    .r3 {{ animation: role3 9s ease-in-out infinite; }}
  </style>

  <g clip-path="url(#hero-clip-{mode})">
    <rect x="0" y="0" width="900" height="204" rx="16" fill="url(#bg-{mode})"/>
    <rect x="0" y="0" width="900" height="204" fill="url(#dots-{mode})"/>
    <rect x="0" y="0" width="900" height="204" fill="url(#sheen-{mode})"/>
    <rect x="0" y="0" width="900" height="204" fill="url(#spot-1-{mode})" class="spot"/>
    <rect x="0" y="0" width="900" height="204" fill="url(#spot-2-{mode})" class="spot"/>
    <rect x="0" y="0" width="900" height="1.5" fill="url(#border-rim-{mode})"/>

    <!-- Precision Hardware Corner Micro-Ticks -->
    <g stroke="{t['border_hi']}" stroke-width="1" opacity="0.7">
      <path d="M12 16 H18 M15 13 V19"/>
      <path d="M882 16 H888 M885 13 V19"/>
      <path d="M12 188 H18 M15 185 V191"/>
      <path d="M882 188 H888 M885 185 V191"/>
    </g>

    <!-- Precision OLED Orbital Wireframe -->
    <g opacity="0.95">
      <circle cx="794" cy="86" r="41" stroke="{t['border_hi']}" stroke-width="1" stroke-dasharray="2 4" opacity="0.75"/>
      <g class="orbit-1">
        <circle cx="794" cy="86" r="30.5" stroke="{t['accent']}" stroke-width="1.15" stroke-dasharray="22 12 4 12" opacity="0.72"/>
        <circle cx="824.5" cy="86" r="2.8" fill="{t['accent']}" filter="url(#glow-{mode})"/>
        <circle cx="763.5" cy="86" r="2.2" fill="{t['text_secondary']}"/>
      </g>
      <g class="orbit-2">
        <circle cx="794" cy="86" r="19.5" stroke="{t['text_secondary']}" stroke-width="1.05" stroke-dasharray="10 7" opacity="0.75"/>
        <circle cx="794" cy="66.5" r="2.4" fill="{t['accent']}"/>
      </g>
      <polygon points="794,74 805,86 794,98 783,86" fill="{t['accent']}" fill-opacity="0.1" stroke="{t['accent']}" stroke-width="1.35"/>
      <circle cx="794" cy="86" r="2.8" fill="{t['accent']}" filter="url(#glow-{mode})"/>
      <path d="M763 59 L763 54 L768 54 M820 54 L825 54 L825 59 M763 113 L763 118 L768 118 M820 118 L825 118 L825 113"
            stroke="{t['text_muted']}" stroke-width="1.25" stroke-linecap="round" opacity="0.85"/>
    </g>

    <!-- Top Status Bar -->
    <g>
      <circle cx="35" cy="25" r="3.4" fill="{t['accent']}" class="live-ring"/>
      <circle cx="35" cy="25" r="3.4" fill="{t['accent']}" class="live-dot" filter="url(#glow-{mode})"/>
      <text x="48" y="28.5" font-family="{FONT_MONO}" font-size="10" font-weight="600" letter-spacing="1.3" fill="{t['text_secondary']}">{escape(status_text)}</text>

      <rect x="{sync_x:.1f}" y="14" width="{sync_w:.1f}" height="21" rx="10.5" fill="{t['pill_bg']}" stroke="{t['pill_border']}" stroke-width="1"/>
      <text x="{sync_x + sync_w/2:.1f}" y="28" text-anchor="middle" font-family="{FONT_MONO}" font-size="9.5" font-weight="600" fill="{t['text_secondary']}">{escape(sync_pill)}</text>
    </g>

    <!-- Identity & Animated Role Switcher -->
    <text x="28" y="72" font-family="{FONT_SANS}" font-size="31" font-weight="800" letter-spacing="-0.85" fill="url(#name-grad-{mode})">{escape(DISPLAY_NAME)}</text>

    <g font-family="{FONT_MONO}" font-size="12" font-weight="600">
      <g class="r1">
        <text x="28" y="96" fill="{t['text_primary']}">▸  Applied AI · Retrieval-Augmented Systems &amp; OCR</text>
      </g>
      <g class="r2">
        <text x="28" y="96" fill="{t['text_primary']}">▸  Full-Stack &amp; Cross-Platform Engineering (Web · Android · macOS)</text>
      </g>
      <g class="r3">
        <text x="28" y="96" fill="{t['text_primary']}">▸  Computer Vision &amp; Hands-On Mobile Augmented Reality</text>
      </g>
    </g>

    <text x="28" y="121" font-family="{FONT_SANS}" font-size="13.2" font-weight="400" fill="{t['text_secondary']}">{escape(BIO_TAGLINE)}</text>

    <!-- Single-Line Anodized Tech-Black Keycap Strip -->
    {"".join(tiles_svg)}
  </g>

  <rect x="0.75" y="0.75" width="898.5" height="202.5" rx="16" stroke="{t['border']}" stroke-width="1.2"/>
</svg>'''


# ---------------------------------------------------------------------------
# Component 2: Compact Clickable Monochrome Project Cards (440 x 172 each)
# ---------------------------------------------------------------------------

def render_project_motif(motif: str, t: dict[str, str]) -> str:
    """Compact animated monochrome architectural artwork (372, 16, 48x48)."""
    accent = t["accent"]
    soft = t["text_secondary"]
    muted = t["text_muted"]

    box = (
        f'<rect x="372" y="16" width="48" height="48" rx="12" '
        f'fill="{t["subcard"]}" stroke="{t["subcard_border"]}" stroke-width="1"/>'
    )
    if motif == "ar_cube":
        return box + f'''
        <g>
          <path d="M380 28 L380 24 L384 24 M408 24 L412 24 L412 28 M380 52 L380 56 L384 56 M408 56 L412 56 L412 52"
                stroke="{muted}" stroke-width="1.25" stroke-linecap="round" opacity="0.85"/>
          <g class="float-slow">
            <polygon points="396,28 407,34.5 396,41 385,34.5" fill="{accent}" fill-opacity="0.14" stroke="{accent}" stroke-width="1.25"/>
            <polygon points="385,34.5 396,41 396,52 385,45.5" fill="{accent}" fill-opacity="0.07" stroke="{soft}" stroke-width="1.2"/>
            <polygon points="407,34.5 396,41 396,52 407,45.5" fill="{accent}" fill-opacity="0.04" stroke="{soft}" stroke-width="1.2"/>
            <circle cx="396" cy="41" r="1.9" fill="{accent}"/>
          </g>
        </g>'''
    if motif == "ocr_scan":
        return box + f'''
        <g>
          <rect x="382" y="25" width="28" height="30" rx="4" fill="none" stroke="{soft}" stroke-width="1.25" opacity="0.85"/>
          <line x1="387" y1="32" x2="405" y2="32" stroke="{muted}" stroke-width="1.6" stroke-linecap="round"/>
          <line x1="387" y1="38" x2="401" y2="38" stroke="{muted}" stroke-width="1.6" stroke-linecap="round"/>
          <line x1="387" y1="44" x2="397" y2="44" stroke="{muted}" stroke-width="1.6" stroke-linecap="round"/>
          <rect x="380" y="28" width="32" height="1.8" rx="0.9" fill="{accent}" class="scan-beam"/>
          <circle cx="406" cy="50" r="5" fill="{accent}"/>
          <path d="M403.7 50 L405.3 51.6 L408.3 48.5" stroke="{t['canvas']}" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/>
        </g>'''
    if motif == "encrypted_note":
        return box + f'''
        <g>
          <rect x="381" y="25" width="23" height="29" rx="4" fill="{accent}" fill-opacity="0.06" stroke="{soft}" stroke-width="1.25"/>
          <line x1="386" y1="32" x2="398" y2="32" stroke="{accent}" stroke-width="1.5" stroke-linecap="round"/>
          <line x1="386" y1="38" x2="396" y2="38" stroke="{muted}" stroke-width="1.5" stroke-linecap="round"/>
          <line x1="386" y1="44" x2="394" y2="44" stroke="{muted}" stroke-width="1.5" stroke-linecap="round"/>
          <g class="pulse-soft">
            <rect x="396" y="39" width="15" height="13" rx="3.2" fill="{accent}" stroke="{t['subcard']}" stroke-width="1.4"/>
            <path d="M399.8 39 V36.2 A3.7 3.7 0 0 1 407.2 36.2 V39" fill="none" stroke="{accent}" stroke-width="1.5" stroke-linecap="round"/>
            <circle cx="403.5" cy="45.5" r="1.5" fill="{t['canvas']}"/>
          </g>
        </g>'''
    return box + f'''
    <g>
      <rect x="381" y="26" width="30" height="28" rx="3.5" fill="none" stroke="{soft}" stroke-width="1.2" opacity="0.8"/>
      <line x1="396" y1="26" x2="396" y2="54" stroke="{muted}" stroke-width="1" opacity="0.65"/>
      <circle cx="396" cy="40" r="5.5" fill="none" stroke="{muted}" stroke-width="1.1" opacity="0.8"/>
      <path d="M386 33 Q396 30 405 37" fill="none" stroke="{accent}" stroke-width="1.15" stroke-dasharray="2 2"/>
      <circle cx="386" cy="33" r="2.3" fill="{accent}" class="pulse-soft"/>
      <circle cx="405" cy="37" r="2.3" fill="{soft}" class="pulse-soft"/>
      <circle cx="391" cy="46.5" r="2" fill="{accent}"/>
    </g>'''


def render_project_card(project: dict[str, Any], mode: str) -> str:
    t = THEMES[mode]
    slug = project["slug"]

    desc_lines = wrap_text(project["description"], max_chars=52, max_lines=2)
    desc_svg = "".join(
        f'<text x="20" y="{76 + i * 16.5}" font-family="{FONT_SANS}" font-size="12.2" fill="{t["text_secondary"]}">{escape(line)}</text>'
        for i, line in enumerate(desc_lines)
    )

    cat_w = est_pill_width(project["category"], char_w=5.9, pad_x=26)
    if project.get("forked_from"):
        fork_label = f"fork · {project['forked_from'].split('/')[0]}"
        fw = est_pill_width(fork_label, char_w=5.6, pad_x=14)
        fx = 20 + cat_w + 7
        origin_badge = (
            f'<rect x="{fx:.1f}" y="16" width="{fw:.1f}" height="19" rx="9.5" '
            f'fill="none" stroke="{t["pill_border"]}" stroke-width="1"/>'
            f'<text x="{fx + fw/2:.1f}" y="28.6" text-anchor="middle" font-family="{FONT_MONO}" '
            f'font-size="9" fill="{t["text_muted"]}">{escape(fork_label)}</text>'
        )
    else:
        orig_label = "original"
        ow = est_pill_width(orig_label, char_w=5.6, pad_x=14)
        ox = 20 + cat_w + 7
        origin_badge = (
            f'<rect x="{ox:.1f}" y="16" width="{ow:.1f}" height="19" rx="9.5" '
            f'fill="{t["accent"]}" fill-opacity="0.11" stroke="{t["border_hi"]}" stroke-width="1"/>'
            f'<text x="{ox + ow/2:.1f}" y="28.6" text-anchor="middle" font-family="{FONT_MONO}" '
            f'font-size="9" font-weight="600" fill="{t["text_bright"]}">{orig_label}</text>'
        )

    pills_svg = render_pills(
        project["tags"],
        x_start=20,
        y=106,
        bg=t["pill_bg"],
        border=t["pill_border"],
        text_color=t["pill_text"],
        height=20,
        gap=6,
        max_x=420,
    )

    lang = project["language"]
    stars = project["stars"]
    forks = project["forks"]
    updated = project["updated"]

    motif_svg = render_project_motif(project["motif"], t)

    lang_w = len(lang) * 6.6 + 20
    star_x = 20 + lang_w + 12
    fork_x = star_x + 42
    upd_x = fork_x + 42

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="440" height="172" viewBox="0 0 440 172" fill="none">
  <defs>
    <linearGradient id="pbg-{slug}-{mode}" x1="0" y1="0" x2="440" y2="172" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="{t['card_top']}"/>
      <stop offset="48%" stop-color="{t['card_mid']}"/>
      <stop offset="100%" stop-color="{t['card_bot']}"/>
    </linearGradient>
    <radialGradient id="pglow-{slug}-{mode}" cx="0" cy="0" r="1" gradientUnits="userSpaceOnUse" gradientTransform="translate(396 30) rotate(135) scale(175 118)">
      <stop offset="0%" stop-color="{t['glow']}" stop-opacity="{t['glow_opacity']}"/>
      <stop offset="100%" stop-color="{t['glow']}" stop-opacity="0"/>
    </radialGradient>
    <linearGradient id="ptop-{slug}-{mode}" x1="16" y1="0" x2="424" y2="0" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="{t['accent']}" stop-opacity="0"/>
      <stop offset="35%" stop-color="{t['accent']}" stop-opacity="{t['rim_opacity']}"/>
      <stop offset="50%" stop-color="{t['accent']}" stop-opacity="0.9"/>
      <stop offset="65%" stop-color="{t['accent']}" stop-opacity="{t['rim_opacity']}"/>
      <stop offset="100%" stop-color="{t['accent']}" stop-opacity="0"/>
    </linearGradient>
    <pattern id="pdots-{slug}-{mode}" x="0" y="0" width="22" height="22" patternUnits="userSpaceOnUse">
      <circle cx="2" cy="2" r="0.8" fill="{t['grid_dot']}" opacity="0.32"/>
    </pattern>
    <clipPath id="pclip-{slug}-{mode}">
      <rect x="1" y="1" width="438" height="170" rx="15"/>
    </clipPath>
  </defs>

  <style>
    @keyframes floatSlow {{
      0%, 100% {{ transform: translateY(0px); }}
      50% {{ transform: translateY(-2.5px); }}
    }}
    @keyframes scanBeam {{
      0%, 100% {{ transform: translateY(0px); opacity: 1; }}
      50% {{ transform: translateY(20px); opacity: 0.6; }}
    }}
    @keyframes pulseSoft {{
      0%, 100% {{ opacity: 1; }}
      50% {{ opacity: 0.52; }}
    }}
    .float-slow {{ animation: floatSlow 3.8s ease-in-out infinite; }}
    .scan-beam {{ animation: scanBeam 2.8s ease-in-out infinite; }}
    .pulse-soft {{ animation: pulseSoft 2.8s ease-in-out infinite; }}
  </style>

  <g clip-path="url(#pclip-{slug}-{mode})">
    <rect x="0" y="0" width="440" height="172" rx="15" fill="url(#pbg-{slug}-{mode})"/>
    <rect x="0" y="0" width="440" height="172" fill="url(#pdots-{slug}-{mode})"/>
    <rect x="0" y="0" width="440" height="172" fill="url(#pglow-{slug}-{mode})"/>
    <rect x="0" y="0" width="440" height="1.5" fill="url(#ptop-{slug}-{mode})"/>

    <!-- Top Category Pill + Origin Badge -->
    <rect x="20" y="16" width="{cat_w:.1f}" height="19" rx="9.5" fill="{t['pill_bg']}" stroke="{t['pill_border']}" stroke-width="1"/>
    <circle cx="30" cy="25.5" r="2.3" fill="{t['accent']}"/>
    <text x="{37 + (cat_w - 20)/2:.1f}" y="28.6" text-anchor="middle" font-family="{FONT_MONO}" font-size="9" font-weight="600" letter-spacing="0.4" fill="{t['text_bright']}">{escape(project['category'])}</text>
    {origin_badge}

    <!-- Compact Animated Monochrome Artwork -->
    {motif_svg}

    <!-- Project Title & 2-Line Description -->
    <text x="20" y="56" font-family="{FONT_SANS}" font-size="19.5" font-weight="800" letter-spacing="-0.45" fill="{t['text_primary']}">{escape(project['title'])}</text>
    {desc_svg}

    <!-- Tech Stack Chips -->
    {pills_svg}

    <!-- Divider -->
    <line x1="20" y1="135" x2="420" y2="135" stroke="{t['divider']}" stroke-width="1"/>

    <!-- Footer Telemetry Row -->
    <circle cx="25.5" cy="153.5" r="3.6" fill="{t['accent_soft']}"/>
    <text x="35.5" y="157" font-family="{FONT_MONO}" font-size="11" font-weight="600" fill="{t['text_bright']}">{escape(lang)}</text>

    <!-- Stars -->
    <path d="M{star_x:.1f} 149.2 L{star_x + 1.5:.1f} 152.2 L{star_x + 4.7:.1f} 152.7 L{star_x + 2.3:.1f} 154.9 L{star_x + 2.9:.1f} 158.1 L{star_x:.1f} 156.6 L{star_x - 2.9:.1f} 158.1 L{star_x - 2.3:.1f} 154.9 L{star_x - 4.7:.1f} 152.7 L{star_x - 1.5:.1f} 152.2 Z"
          fill="none" stroke="{t['text_muted']}" stroke-width="1.15" stroke-linejoin="round"/>
    <text x="{star_x + 9:.1f}" y="157" font-family="{FONT_MONO}" font-size="11" fill="{t['text_secondary']}">{stars}</text>

    <!-- Forks -->
    <g stroke="{t['text_muted']}" stroke-width="1.15" fill="none" stroke-linecap="round">
      <circle cx="{fork_x:.1f}" cy="150.2" r="1.6"/>
      <circle cx="{fork_x + 5.6:.1f}" cy="150.2" r="1.6"/>
      <circle cx="{fork_x + 2.8:.1f}" cy="157.3" r="1.6"/>
      <path d="M{fork_x:.1f} 151.8 V153.6 Q{fork_x:.1f} 154.8 {fork_x + 2.8:.1f} 154.8 Q{fork_x + 5.6:.1f} 154.8 {fork_x + 5.6:.1f} 151.8 M{fork_x + 2.8:.1f} 154.8 V155.7"/>
    </g>
    <text x="{fork_x + 12:.1f}" y="157" font-family="{FONT_MONO}" font-size="11" fill="{t['text_secondary']}">{forks}</text>

    <!-- Synced Age -->
    <text x="{upd_x + 4:.1f}" y="157" font-family="{FONT_MONO}" font-size="10" fill="{t['text_muted']}">· {escape(updated)}</text>

    <!-- Inverted Monochrome Explore Pill -->
    <rect x="344" y="143" width="76" height="21" rx="10.5" fill="{t['cta_bg']}"/>
    <text x="382" y="156.8" text-anchor="middle" font-family="{FONT_MONO}" font-size="10" font-weight="700" fill="{t['cta_text']}">Explore ↗</text>
  </g>

  <rect x="0.75" y="0.75" width="438.5" height="170.5" rx="15" stroke="{t['border']}" stroke-width="1.2"/>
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

    for filename, svg in outputs.items():
        (ASSETS_DIR / filename).write_text(svg, encoding="utf-8")

    mode_str = "LIVE API" if data["live_connected"] else "OFFLINE BASELINE"
    print(f"[dashboard] Generated {len(outputs)} monochrome SVGs in {ASSETS_DIR} ({mode_str}, user=@{data['username']})")


if __name__ == "__main__":
    main()
