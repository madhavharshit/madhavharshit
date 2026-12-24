#!/usr/bin/env python3
"""
Dynamic GitHub Profile Dashboard SVG Generator
Fetches live GitHub telemetry (REST + optional GraphQL) and renders
dual-theme (Dark & Light) animated Bento SVG components into ./assets/.
Zero external dependencies — runs cleanly in Python 3.9+ and GitHub Actions.
"""

from __future__ import annotations

import json
import math
import os
import sys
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

LANG_COLORS = {
    "Python": "#3572A5",
    "Kotlin": "#A97BFF",
    "JavaScript": "#F1E05A",
    "TypeScript": "#3178C6",
    "HTML": "#E34C26",
    "CSS": "#563D7C",
    "Shell": "#89E051",
    "Dockerfile": "#384D54",
    "Swift": "#F05138",
    "C++": "#F34B7D",
    "Java": "#B07219",
    "Go": "#00ADD8",
    "Rust": "#DEA584",
    "Jupyter Notebook": "#DA5B0B",
    "Jupyter": "#DA5B0B",
    "C": "#555555",
    "C#": "#178600",
    "Kotlin": "#A97BFF",
}

LANG_ALIASES = {
    "Jupyter Notebook": "Jupyter",
    "Objective-C": "Obj-C",
    "Visual Basic": "VB",
}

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
        "accent_dark": "#38BDF8",
        "accent_dark_2": "#818CF8",
        "accent_light": "#0284C7",
        "accent_light_2": "#4F46E5",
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
        "accent_dark": "#34D399",
        "accent_dark_2": "#2DD4BF",
        "accent_light": "#059669",
        "accent_light_2": "#0D9488",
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
        "accent_dark": "#C084FC",
        "accent_dark_2": "#A78BFA",
        "accent_light": "#7C3AED",
        "accent_light_2": "#9333EA",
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
        "accent_dark": "#FBBF24",
        "accent_dark_2": "#FB923C",
        "accent_light": "#D97706",
        "accent_light_2": "#EA580C",
        "motif": "pitch_radar",
    },
]

TECH_DOMAINS = [
    {
        "num": "01",
        "title": "Applied AI, ML & Computer Vision",
        "subtitle": "Agentic AI, retrieval pipelines & OCR",
        "accent_dark": "#38BDF8",
        "accent_light": "#0284C7",
        "icon": "brain",
        "items": ["PyTorch", "RAG", "FAISS", "Whisper", "PaddleOCR"],
    },
    {
        "num": "02",
        "title": "Backend & Data Systems",
        "subtitle": "High-speed APIs, SQL & encrypted sync",
        "accent_dark": "#34D399",
        "accent_light": "#059669",
        "icon": "server",
        "items": ["Python", "FastAPI", "Node.js", "Express", "PostgreSQL"],
    },
    {
        "num": "03",
        "title": "Web, Mobile & Native",
        "subtitle": "Cross-platform & desktop apps",
        "accent_dark": "#C084FC",
        "accent_light": "#7C3AED",
        "icon": "layers",
        "items": ["Kotlin", "JavaScript", "React", "React Native", "Expo"],
    },
    {
        "num": "04",
        "title": "Spatial AR & DevOps",
        "subtitle": "WebAR experiences & CI/CD automation",
        "accent_dark": "#FBBF24",
        "accent_light": "#D97706",
        "icon": "cube",
        "items": ["MindAR", "A-Frame", "Docker", "Git", "Actions"],
    },
]

THEMES: dict[str, dict[str, str]] = {
    "dark": {
        "canvas": "#0D1117",
        "card_top": "#141B26",
        "card_bot": "#0E141E",
        "subcard": "#17202E",
        "subcard_border": "#263245",
        "border": "#222C3C",
        "border_hi": "#334155",
        "grid_dot": "#1E293B",
        "text_primary": "#F0F6FC",
        "text_secondary": "#94A3B8",
        "text_muted": "#64748B",
        "pill_bg": "#182232",
        "pill_border": "#283548",
        "pill_text": "#CBD5E1",
        "divider": "#1F2937",
        "hero_accent_1": "#38BDF8",
        "hero_accent_2": "#818CF8",
        "hero_accent_3": "#C084FC",
        "live_green": "#34D399",
        "chart_grid": "#1E293B",
        "bar_track": "#1A2332",
        "shadow_opacity": "0.35",
    },
    "light": {
        "canvas": "#FFFFFF",
        "card_top": "#FFFFFF",
        "card_bot": "#F8FAFC",
        "subcard": "#F1F5F9",
        "subcard_border": "#E2E8F0",
        "border": "#E2E8F0",
        "border_hi": "#CBD5E1",
        "grid_dot": "#CBD5E1",
        "text_primary": "#0F172A",
        "text_secondary": "#475569",
        "text_muted": "#64748B",
        "pill_bg": "#F1F5F9",
        "pill_border": "#E2E8F0",
        "pill_text": "#334155",
        "divider": "#E2E8F0",
        "hero_accent_1": "#0284C7",
        "hero_accent_2": "#4F46E5",
        "hero_accent_3": "#7C3AED",
        "live_green": "#059669",
        "chart_grid": "#E2E8F0",
        "bar_track": "#E2E8F0",
        "shadow_opacity": "0.08",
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
    # If PROFILE_STATS_TOKEN is present, include owned private repos for accurate repo totals
    authed_repos = (
        github_get("https://api.github.com/user/repos?affiliation=owner&per_page=100&sort=updated")
        if STATS_TOKEN
        else None
    )
    public_repos_data = github_get(f"https://api.github.com/users/{USERNAME}/repos?per_page=100&sort=updated")
    repos_data = authed_repos if isinstance(authed_repos, list) and authed_repos else public_repos_data
    events_data = github_get(f"https://api.github.com/users/{USERNAME}/events/public?per_page=20")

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

    # Aggregate repo stats
    if isinstance(repos_data, list) and repos_data:
        if isinstance(authed_repos, list) and authed_repos:
            public_repos = sum(
                1 for r in authed_repos
                if isinstance(r, dict) and (r.get("owner", {}).get("login", "").lower() == USERNAME.lower())
            )
        else:
            public_repos = int(user_data.get("public_repos", len(repos_data))) if isinstance(user_data, dict) else len(repos_data)
        total_stars = sum(int(r.get("stargazers_count", 0)) for r in repos_data if isinstance(r, dict))
        total_forks = sum(int(r.get("forks_count", 0)) for r in repos_data if isinstance(r, dict))
        followers = int(user_data.get("followers", 0)) if isinstance(user_data, dict) else 0
    else:
        public_repos = 17
        total_stars = sum(p["stars"] for p in enriched_projects)
        total_forks = sum(p["forks"] for p in enriched_projects)
        followers = 0

    # Compute language distribution (log-dampened repo weighting so one asset-heavy repo doesn't skew DNA)
    lang_weights: dict[str, float] = {}
    if isinstance(repos_data, list) and repos_data:
        for idx, r in enumerate(repos_data[:12]):
            if not isinstance(r, dict):
                continue
            lang_url = r.get("languages_url")
            langs = github_get(lang_url) if (lang_url and idx < 8) else None
            if isinstance(langs, dict) and langs:
                # Cap each repo's total weight so code-heavy projects stay balanced
                repo_total = sum(int(v) for v in langs.values()) or 1
                scale = min(repo_total, 250000) / repo_total
                for k, v in langs.items():
                    if k in ("HTML", "CSS", "SCSS") and r.get("name", "").lower() in ("portfolio", USERNAME.lower()):
                        continue
                    lang_weights[k] = lang_weights.get(k, 0.0) + int(v) * scale
            elif r.get("language"):
                if r["language"] in ("HTML", "CSS") and r.get("name", "").lower() in ("portfolio", USERNAME.lower()):
                    continue
                size_weight = min(2000.0, max(200.0, float(r.get("size", 200))))
                lang_weights[r["language"]] = lang_weights.get(r["language"], 0.0) + size_weight

    if not lang_weights:
        # Accurate baseline reflecting SkillBridge (Python/JS), CompliScan (Python), LilacNotes (Kotlin), Footscape (JS)
        lang_weights = {
            "Python": 48,
            "Kotlin": 24,
            "JavaScript": 20,
            "TypeScript": 8,
        }

    total_lang = sum(lang_weights.values()) or 1
    sorted_langs = sorted(lang_weights.items(), key=lambda kv: kv[1], reverse=True)
    top_langs: list[dict[str, Any]] = []
    used_pct = 0.0
    for lang, val in sorted_langs[:3]:
        pct = round((val / total_lang) * 100, 1)
        used_pct += pct
        display_lang = truncate(LANG_ALIASES.get(lang, lang), 11)
        top_langs.append({"name": display_lang, "pct": pct, "color": LANG_COLORS.get(lang, "#64748B")})
    if len(sorted_langs) == 4:
        lang, _ = sorted_langs[3]
        rem = max(0.1, round(100.0 - used_pct, 1))
        display_lang = truncate(LANG_ALIASES.get(lang, lang), 11)
        top_langs.append({"name": display_lang, "pct": rem, "color": LANG_COLORS.get(lang, "#64748B")})
    elif len(sorted_langs) > 4:
        rem = max(0.1, round(100.0 - used_pct, 1))
        top_langs.append({"name": "Other", "pct": rem, "color": "#64748B"})

    # GraphQL Contribution Calendar (runs live inside GitHub Actions)
    weekly_series: list[int] = []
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
        weekly_series = [sum(int(d["contributionCount"]) for d in w["contributionDays"]) for w in weeks[-16:]]
        # Calculate current streak
        all_days = [d for w in weeks for d in w["contributionDays"]]
        streak = 0
        for idx, day in enumerate(reversed(all_days)):
            c = int(day["contributionCount"])
            if c > 0:
                streak += 1
            elif idx == 0:
                # Today might not have commits yet; allow yesterday to continue streak
                continue
            else:
                break
        current_streak = streak
    except (TypeError, KeyError, IndexError):
        pass

    # Parse live events for Mission Control Feed (deduplicated & informative)
    feed_items: list[dict[str, str]] = []
    seen_keys: set[str] = set()
    if isinstance(events_data, list):
        for ev in events_data:
            if len(feed_items) >= 4:
                break
            if not isinstance(ev, dict):
                continue
            ev_type = ev.get("type", "")
            repo_name = (ev.get("repo", {}).get("name") or "").split("/")[-1] or "repository"
            when = relative_time(ev.get("created_at"))
            payload = ev.get("payload") or {}
            entry: dict[str, str] | None = None
            dedup_key = ""
            if ev_type == "PushEvent":
                commits = payload.get("commits") or []
                branch = (payload.get("ref") or "").split("/")[-1] or "main"
                msg = commits[0].get("message", "").splitlines()[0] if commits else f"Pushed updates to {branch}"
                entry = {"badge": "PUSH", "repo": repo_name, "summary": msg, "when": when, "tone": "cyan"}
                dedup_key = f"push:{repo_name}:{msg}"
            elif ev_type == "CreateEvent":
                ref_type = payload.get("ref_type", "branch")
                ref = payload.get("ref") or repo_name
                entry = {"badge": "INIT", "repo": repo_name, "summary": f"Created {ref_type} {ref}", "when": when, "tone": "emerald"}
                dedup_key = f"create:{repo_name}:{ref}"
            elif ev_type == "PullRequestEvent":
                action = payload.get("action", "updated").capitalize()
                pr = payload.get("pull_request") or {}
                pr_num = payload.get("number") or pr.get("number")
                title = pr.get("title") or (f"Pull request #{pr_num}" if pr_num else "Pull request")
                if pr_num and f"#{pr_num}" not in title:
                    title = f"#{pr_num} · {title}"
                entry = {"badge": "PR", "repo": repo_name, "summary": f"{action} {title}", "when": when, "tone": "violet"}
                dedup_key = f"pr:{repo_name}:{pr_num or action}"
            elif ev_type == "ForkEvent":
                entry = {"badge": "FORK", "repo": repo_name, "summary": f"Forked repository into @{USERNAME}", "when": when, "tone": "amber"}
                dedup_key = f"fork:{repo_name}"
            elif ev_type == "WatchEvent":
                entry = {"badge": "STAR", "repo": repo_name, "summary": f"Starred {repo_name}", "when": when, "tone": "amber"}
                dedup_key = f"star:{repo_name}"
            if entry and dedup_key not in seen_keys:
                seen_keys.add(dedup_key)
                feed_items.append(entry)

    if not feed_items:
        feed_items = [
            {"badge": "AR", "repo": "SkillBridge", "summary": "Searchable technical manuals & mobile AR training procedures", "when": "Python", "tone": "cyan"},
            {"badge": "OCR", "repo": "CompliScan", "summary": "Product-label declaration OCR & compliance case tracking", "when": "Python", "tone": "emerald"},
            {"badge": "SYNC", "repo": "LilacNotes", "summary": "Offline Markdown & self-hostable encrypted sync (Android/macOS)", "when": "Kotlin", "tone": "violet"},
            {"badge": "WEB", "repo": "Footscape", "summary": "Football community management platform & match operations", "when": "JS", "tone": "amber"},
        ]

    if not weekly_series:
        # Smooth telemetry curve placeholder until GitHub Action runs with GITHUB_TOKEN
        weekly_series = [4, 7, 5, 11, 9, 14, 12, 18, 15, 22, 17, 25, 21, 28, 24, 31]

    return {
        "username": USERNAME,
        "synced_label": synced_label,
        "live_connected": live_connected,
        "public_repos": public_repos,
        "total_stars": total_stars,
        "total_forks": total_forks,
        "followers": followers,
        "projects": enriched_projects,
        "languages": top_langs,
        "weekly_series": weekly_series,
        "yearly_contributions": yearly_contributions,
        "current_streak": current_streak,
        "feed_items": feed_items,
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
        # Append remaining words if we exited early
        consumed = sum(len(l.split()) for l in lines)
        rest = " ".join(words[consumed:])
        if len(rest) > max_chars:
            rest = rest[: max_chars - 1].rstrip(" ,.;:") + "…"
        lines.append(rest)
    return lines[:max_lines]


def truncate(text: str, max_chars: int) -> str:
    if len(text) <= max_chars:
        return text
    return text[: max_chars - 1].rstrip() + "…"


def est_pill_width(label: str, char_w: float = 6.6, pad_x: float = 18.0) -> float:
    return round(len(label) * char_w + pad_x, 1)


def render_pills(
    items: list[str],
    x_start: float,
    y: float,
    bg: str,
    border: str,
    text_color: str,
    accent: str | None = None,
    height: float = 23.0,
    gap: float = 7.0,
    max_x: float = 415.0,
) -> str:
    parts: list[str] = []
    cx = x_start
    for idx, label in enumerate(items):
        w = est_pill_width(label, char_w=6.5, pad_x=18.0)
        if cx + w > max_x:
            break
        dot_svg = ""
        text_x = cx + w / 2
        if accent and idx == 0:
            w += 8
            dot_svg = f'<circle cx="{cx + 10:.1f}" cy="{y + height / 2:.1f}" r="2.7" fill="{accent}"/>'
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
# Component 1: Hero Command Center Banner (900 x 276)
# ---------------------------------------------------------------------------

def render_hero(data: dict[str, Any], mode: str) -> str:
    t = THEMES[mode]
    a1, a2, a3 = t["hero_accent_1"], t["hero_accent_2"], t["hero_accent_3"]
    status_text = f"LIVE TELEMETRY · GITHUB.COM/{data['username'].upper()}"
    sync_pill = f"SYNCED · {data['synced_label']}" if data["live_connected"] else "AUTO-SYNC · EVERY 6H"

    kpis = [
        ("FEATURED BUILDS", f"{len(data['projects']):02d}", a1),
        ("REPOSITORIES", f"{data['public_repos']:02d}", a2),
        ("TOTAL STARS", f"{data['total_stars']:02d}", a3),
        ("CORE DOMAINS", "AI · CV · AR", t["live_green"]),
    ]

    kpi_svg = []
    kpi_x = 32.0
    kpi_y = 196
    kpi_w = 198.5
    kpi_gap = 14.0
    for idx, (label, value, color) in enumerate(kpis):
        x = kpi_x + idx * (kpi_w + kpi_gap)
        kpi_svg.append(
            f'<g>'
            f'<rect x="{x:.1f}" y="{kpi_y}" width="{kpi_w:.1f}" height="54" rx="12" '
            f'fill="{t["subcard"]}" fill-opacity="0.72" stroke="{t["subcard_border"]}" stroke-width="1"/>'
            f'<rect x="{x + 12:.1f}" y="{kpi_y + 13}" width="3" height="28" rx="1.5" fill="{color}" opacity="0.9"/>'
            f'<text x="{x + 25:.1f}" y="{kpi_y + 23}" font-family="{FONT_MONO}" font-size="9.5" '
            f'font-weight="600" letter-spacing="0.9" fill="{t["text_muted"]}">{escape(label)}</text>'
            f'<text x="{x + 25:.1f}" y="{kpi_y + 43}" font-family="{FONT_SANS}" font-size="16" '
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
    <linearGradient id="border-rim-{mode}" x1="0" y1="0" x2="900" y2="0" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="{a1}" stop-opacity="0.65"/>
      <stop offset="50%" stop-color="{a2}" stop-opacity="0.45"/>
      <stop offset="100%" stop-color="{a3}" stop-opacity="0.65"/>
    </linearGradient>
    <linearGradient id="name-grad-{mode}" x1="32" y1="80" x2="540" y2="120" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="{t['text_primary']}"/>
      <stop offset="72%" stop-color="{t['text_primary']}"/>
      <stop offset="100%" stop-color="{a1}"/>
    </linearGradient>
    <radialGradient id="aurora-1-{mode}" cx="0" cy="0" r="1" gradientUnits="userSpaceOnUse" gradientTransform="translate(150 20) rotate(25) scale(340 160)">
      <stop offset="0%" stop-color="{a1}" stop-opacity="0.18"/>
      <stop offset="100%" stop-color="{a1}" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="aurora-2-{mode}" cx="0" cy="0" r="1" gradientUnits="userSpaceOnUse" gradientTransform="translate(760 110) rotate(-15) scale(240 160)">
      <stop offset="0%" stop-color="{a3}" stop-opacity="0.17"/>
      <stop offset="100%" stop-color="{a3}" stop-opacity="0"/>
    </radialGradient>
    <pattern id="dots-{mode}" x="0" y="0" width="22" height="22" patternUnits="userSpaceOnUse">
      <circle cx="2" cy="2" r="1" fill="{t['grid_dot']}" opacity="0.55"/>
    </pattern>
    <clipPath id="hero-clip-{mode}">
      <rect x="1" y="1" width="898" height="274" rx="18"/>
    </clipPath>
  </defs>

  <style>
    @keyframes pulseDot {{
      0%, 100% {{ opacity: 1; transform: scale(1); }}
      50% {{ opacity: 0.45; transform: scale(0.85); }}
    }}
    @keyframes pulseRing {{
      0% {{ opacity: 0.65; r: 4; }}
      100% {{ opacity: 0; r: 10; }}
    }}
    @keyframes breathe {{
      0%, 100% {{ opacity: 0.85; }}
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
    .live-dot {{ animation: pulseDot 2.2s ease-in-out infinite; transform-box: fill-box; transform-origin: center; }}
    .live-ring {{ animation: pulseRing 2.2s ease-out infinite; }}
    .aurora {{ animation: breathe 7s ease-in-out infinite; }}
    .orbit-1 {{ animation: spinSlow 28s linear infinite; transform-origin: 760px 112px; }}
    .orbit-2 {{ animation: spinRev 19s linear infinite; transform-origin: 760px 112px; }}
    .r1 {{ animation: role1 9s ease-in-out infinite; }}
    .r2 {{ animation: role2 9s ease-in-out infinite; }}
    .r3 {{ animation: role3 9s ease-in-out infinite; }}
  </style>

  <!-- Main Card Frame -->
  <g clip-path="url(#hero-clip-{mode})">
    <rect x="0" y="0" width="900" height="276" rx="18" fill="url(#bg-{mode})"/>
    <rect x="0" y="0" width="900" height="276" fill="url(#dots-{mode})"/>
    <rect x="0" y="0" width="900" height="276" fill="url(#aurora-1-{mode})" class="aurora"/>
    <rect x="0" y="0" width="900" height="276" fill="url(#aurora-2-{mode})" class="aurora"/>
    <!-- Subtle Top Specular Accent Bar -->
    <rect x="0" y="0" width="900" height="2.5" fill="url(#border-rim-{mode})"/>

    <!-- Right-side Animated Spatial AI & AR Telemetry Emblem -->
    <g opacity="0.92">
      <circle cx="760" cy="112" r="64" stroke="{t['border_hi']}" stroke-width="1" stroke-dasharray="3 5" opacity="0.65"/>
      <g class="orbit-1">
        <circle cx="760" cy="112" r="49" stroke="{a1}" stroke-width="1.25" stroke-dasharray="28 16 8 16" opacity="0.65"/>
        <circle cx="809" cy="112" r="4" fill="{a1}"/>
        <circle cx="711" cy="112" r="3" fill="{a3}"/>
      </g>
      <g class="orbit-2">
        <circle cx="760" cy="112" r="32" stroke="{a2}" stroke-width="1.2" stroke-dasharray="14 10" opacity="0.75"/>
        <circle cx="760" cy="80" r="3.5" fill="{t['live_green']}"/>
      </g>
      <!-- Center AR Wireframe Diamond -->
      <polygon points="760,94 776,112 760,130 744,112" fill="{a1}" fill-opacity="0.1" stroke="{a1}" stroke-width="1.4"/>
      <circle cx="760" cy="112" r="4" fill="{a1}"/>
      <!-- Reticle Corner Brackets -->
      <path d="M718 76 L718 70 L724 70 M796 70 L802 70 L802 76 M718 148 L718 154 L724 154 M796 154 L802 154 L802 148"
            stroke="{t['text_muted']}" stroke-width="1.4" stroke-linecap="round" opacity="0.75"/>
    </g>

    <!-- Top Status HUD Bar -->
    <g>
      <circle cx="40" cy="34" r="4" fill="{t['live_green']}" class="live-ring"/>
      <circle cx="40" cy="34" r="4" fill="{t['live_green']}" class="live-dot"/>
      <text x="54" y="37.5" font-family="{FONT_MONO}" font-size="10.5" font-weight="600" letter-spacing="1.1" fill="{t['text_secondary']}">{escape(status_text)}</text>

      <rect x="{sync_x:.1f}" y="22" width="{sync_w:.1f}" height="23" rx="11.5" fill="{t['pill_bg']}" stroke="{t['pill_border']}" stroke-width="1"/>
      <text x="{sync_x + sync_w/2:.1f}" y="37" text-anchor="middle" font-family="{FONT_MONO}" font-size="10" font-weight="500" fill="{t['text_muted']}">{escape(sync_pill)}</text>
    </g>

    <!-- Identity & Animated Role Switcher -->
    <text x="32" y="96" font-family="{FONT_SANS}" font-size="34" font-weight="800" letter-spacing="-0.8" fill="url(#name-grad-{mode})">{escape(DISPLAY_NAME)}</text>

    <g font-family="{FONT_MONO}" font-size="13" font-weight="600">
      <g class="r1">
        <text x="32" y="126" fill="{a1}">▸  Applied AI · Retrieval-Augmented Systems &amp; OCR</text>
      </g>
      <g class="r2">
        <text x="32" y="126" fill="{a2}">▸  Full-Stack &amp; Cross-Platform Engineering (Web · Android · macOS)</text>
      </g>
      <g class="r3">
        <text x="32" y="126" fill="{a3}">▸  Computer Vision &amp; Hands-On Mobile Augmented Reality</text>
      </g>
    </g>

    <text x="32" y="160" font-family="{FONT_SANS}" font-size="14.5" font-weight="400" fill="{t['text_secondary']}">{escape(BIO_TAGLINE)}</text>

    <!-- Bottom 4-Tile KPI Telemetry Strip -->
    {"".join(kpi_svg)}
  </g>

  <!-- Crisp Outer Border -->
  <rect x="0.75" y="0.75" width="898.5" height="274.5" rx="18" stroke="{t['border']}" stroke-width="1.2"/>
</svg>'''


# ---------------------------------------------------------------------------
# Component 2: Individual Clickable Bento Project Cards (440 x 244 each)
# ---------------------------------------------------------------------------

def render_project_motif(motif: str, accent: str, accent2: str, t: dict[str, str]) -> str:
    """Custom bespoke animated vector artwork for each of the 4 projects (positioned at 356, 20, size 60x60)."""
    box = (
        f'<rect x="356" y="20" width="60" height="60" rx="14" '
        f'fill="{accent}" fill-opacity="0.09" stroke="{accent}" stroke-opacity="0.28" stroke-width="1"/>'
    )
    if motif == "ar_cube":
        # Floating 3D isometric cube + AR corner brackets
        return box + f'''
        <g>
          <path d="M367 34 L367 29 L372 29 M400 29 L405 29 L405 34 M367 66 L367 71 L372 71 M400 71 L405 71 L405 66"
                stroke="{accent}" stroke-width="1.5" stroke-linecap="round" opacity="0.75"/>
          <g class="float-slow">
            <polygon points="386,34 400,42 386,50 372,42" fill="{accent}" fill-opacity="0.22" stroke="{accent}" stroke-width="1.4"/>
            <polygon points="372,42 386,50 386,65 372,57" fill="{accent2}" fill-opacity="0.14" stroke="{accent}" stroke-width="1.4"/>
            <polygon points="400,42 386,50 386,65 400,57" fill="{accent}" fill-opacity="0.1" stroke="{accent2}" stroke-width="1.4"/>
            <circle cx="386" cy="50" r="2.2" fill="{accent}"/>
          </g>
        </g>'''
    if motif == "ocr_scan":
        # Product label lines + animated laser scanner bar + check dot
        return box + f'''
        <g>
          <rect x="369" y="32" width="34" height="36" rx="5" fill="none" stroke="{accent}" stroke-width="1.4" opacity="0.75"/>
          <line x1="375" y1="40" x2="397" y2="40" stroke="{t['text_muted']}" stroke-width="2" stroke-linecap="round"/>
          <line x1="375" y1="47" x2="392" y2="47" stroke="{t['text_muted']}" stroke-width="2" stroke-linecap="round"/>
          <line x1="375" y1="54" x2="388" y2="54" stroke="{t['text_muted']}" stroke-width="2" stroke-linecap="round"/>
          <rect x="366" y="35" width="40" height="2.4" rx="1.2" fill="{accent}" class="scan-beam"/>
          <circle cx="398" cy="61" r="6" fill="{accent}"/>
          <path d="M395.3 61 L397.2 62.9 L400.8 59.2" stroke="{t['canvas']}" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/>
        </g>'''
    if motif == "encrypted_note":
        # Markdown note sheet + pulsing encrypted shield/lock
        return box + f'''
        <g>
          <rect x="368" y="31" width="28" height="36" rx="5" fill="{accent}" fill-opacity="0.12" stroke="{accent}" stroke-width="1.4"/>
          <line x1="374" y1="40" x2="389" y2="40" stroke="{accent}" stroke-width="1.8" stroke-linecap="round"/>
          <line x1="374" y1="47" x2="386" y2="47" stroke="{t['text_muted']}" stroke-width="1.8" stroke-linecap="round"/>
          <line x1="374" y1="54" x2="384" y2="54" stroke="{t['text_muted']}" stroke-width="1.8" stroke-linecap="round"/>
          <g class="pulse-soft">
            <rect x="387" y="48" width="18" height="15" rx="4" fill="{accent}" stroke="{t['card_top']}" stroke-width="1.5"/>
            <path d="M391.5 48 V44.5 A4.5 4.5 0 0 1 400.5 44.5 V48" fill="none" stroke="{accent2}" stroke-width="1.8" stroke-linecap="round"/>
            <circle cx="396" cy="55.5" r="1.8" fill="{t['canvas']}"/>
          </g>
        </g>'''
    # pitch_radar
    return box + f'''
    <g>
      <rect x="367" y="33" width="38" height="34" rx="4" fill="none" stroke="{accent}" stroke-width="1.3" opacity="0.7"/>
      <line x1="386" y1="33" x2="386" y2="67" stroke="{accent}" stroke-width="1.1" opacity="0.5"/>
      <circle cx="386" cy="50" r="7" fill="none" stroke="{accent}" stroke-width="1.2" opacity="0.7"/>
      <path d="M374 42 Q386 38 397 47" fill="none" stroke="{accent2}" stroke-width="1.3" stroke-dasharray="2.5 2.5"/>
      <circle cx="374" cy="42" r="2.8" fill="{accent}" class="pulse-soft"/>
      <circle cx="397" cy="47" r="2.8" fill="{accent2}" class="pulse-soft"/>
      <circle cx="380" cy="58" r="2.5" fill="{accent}"/>
    </g>'''


def render_project_card(project: dict[str, Any], mode: str) -> str:
    t = THEMES[mode]
    accent = project["accent_dark"] if mode == "dark" else project["accent_light"]
    accent2 = project["accent_dark_2"] if mode == "dark" else project["accent_light_2"]
    slug = project["slug"]

    desc_lines = wrap_text(project["description"], max_chars=46, max_lines=3)
    desc_svg = "".join(
        f'<text x="24" y="{104 + i * 19}" font-family="{FONT_SANS}" font-size="13" fill="{t["text_secondary"]}">{escape(line)}</text>'
        for i, line in enumerate(desc_lines)
    )

    cat_w = est_pill_width(project["category"], char_w=6.2, pad_x=30)
    fork_badge = ""
    if project.get("forked_from"):
        fork_label = f"fork · {project['forked_from'].split('/')[0]}"
        fw = est_pill_width(fork_label, char_w=5.9, pad_x=16)
        fx = 24 + cat_w + 8
        fork_badge = (
            f'<rect x="{fx:.1f}" y="22" width="{fw:.1f}" height="21" rx="10.5" '
            f'fill="{t["pill_bg"]}" stroke="{t["pill_border"]}" stroke-width="1"/>'
            f'<text x="{fx + fw/2:.1f}" y="35.8" text-anchor="middle" font-family="{FONT_MONO}" '
            f'font-size="9.5" fill="{t["text_muted"]}">{escape(fork_label)}</text>'
        )
    else:
        orig_label = "original"
        ow = est_pill_width(orig_label, char_w=5.9, pad_x=16)
        ox = 24 + cat_w + 8
        fork_badge = (
            f'<rect x="{ox:.1f}" y="22" width="{ow:.1f}" height="21" rx="10.5" '
            f'fill="{accent}" fill-opacity="0.12" stroke="{accent}" stroke-opacity="0.35" stroke-width="1"/>'
            f'<text x="{ox + ow/2:.1f}" y="35.8" text-anchor="middle" font-family="{FONT_MONO}" '
            f'font-size="9.5" font-weight="600" fill="{accent}">{orig_label}</text>'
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
    lang_color = LANG_COLORS.get(lang, accent)
    stars = project["stars"]
    forks = project["forks"]
    updated = project["updated"]

    motif_svg = render_project_motif(project["motif"], accent, accent2, t)

    # Calculate clean footer spacing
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
      <stop offset="0%" stop-color="{accent}" stop-opacity="0.16"/>
      <stop offset="100%" stop-color="{accent}" stop-opacity="0"/>
    </radialGradient>
    <linearGradient id="ptop-{slug}-{mode}" x1="20" y1="0" x2="420" y2="0" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="{accent}" stop-opacity="0"/>
      <stop offset="35%" stop-color="{accent}" stop-opacity="0.85"/>
      <stop offset="70%" stop-color="{accent2}" stop-opacity="0.85"/>
      <stop offset="100%" stop-color="{accent2}" stop-opacity="0"/>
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
      50% {{ transform: translateY(25px); opacity: 0.6; }}
    }}
    @keyframes pulseSoft {{
      0%, 100% {{ opacity: 1; }}
      50% {{ opacity: 0.55; }}
    }}
    .float-slow {{ animation: floatSlow 3.6s ease-in-out infinite; }}
    .scan-beam {{ animation: scanBeam 2.8s ease-in-out infinite; }}
    .pulse-soft {{ animation: pulseSoft 2.6s ease-in-out infinite; }}
  </style>

  <g clip-path="url(#pclip-{slug}-{mode})">
    <rect x="0" y="0" width="440" height="244" rx="16" fill="url(#pbg-{slug}-{mode})"/>
    <rect x="0" y="0" width="440" height="244" fill="url(#pglow-{slug}-{mode})"/>
    <rect x="0" y="0" width="440" height="2.2" fill="url(#ptop-{slug}-{mode})"/>

    <!-- Top Category Pill + Origin Badge -->
    <rect x="24" y="22" width="{cat_w:.1f}" height="21" rx="10.5" fill="{accent}" fill-opacity="0.12" stroke="{accent}" stroke-opacity="0.32" stroke-width="1"/>
    <circle cx="35" cy="32.5" r="2.7" fill="{accent}"/>
    <text x="{42 + (cat_w - 22)/2:.1f}" y="35.8" text-anchor="middle" font-family="{FONT_MONO}" font-size="9.5" font-weight="600" letter-spacing="0.4" fill="{accent}">{escape(project['category'])}</text>
    {fork_badge}

    <!-- Bespoke Animated Domain Artwork -->
    {motif_svg}

    <!-- Project Title & Description -->
    <text x="24" y="76" font-family="{FONT_SANS}" font-size="22" font-weight="800" letter-spacing="-0.4" fill="{t['text_primary']}">{escape(project['title'])}</text>
    {desc_svg}

    <!-- Tech Stack Chips -->
    {pills_svg}

    <!-- Divider -->
    <line x1="24" y1="200" x2="416" y2="200" stroke="{t['divider']}" stroke-width="1"/>

    <!-- Footer Telemetry Row -->
    <circle cx="30" cy="222" r="4.5" fill="{lang_color}"/>
    <text x="41" y="226" font-family="{FONT_MONO}" font-size="11.5" font-weight="600" fill="{t['text_secondary']}">{escape(lang)}</text>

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

    <!-- Click Action Pill -->
    <rect x="334" y="210" width="82" height="23" rx="11.5" fill="{accent}" fill-opacity="0.12" stroke="{accent}" stroke-opacity="0.36" stroke-width="1"/>
    <text x="375" y="225" text-anchor="middle" font-family="{FONT_MONO}" font-size="10.5" font-weight="600" fill="{accent}">Explore ↗</text>
  </g>

  <rect x="0.75" y="0.75" width="438.5" height="242.5" rx="16" stroke="{t['border']}" stroke-width="1.2"/>
</svg>'''


# ---------------------------------------------------------------------------
# Component 3: Live Telemetry & Language DNA Bento (900 x 248)
# ---------------------------------------------------------------------------

def smooth_spline_path(points: list[tuple[float, float]]) -> str:
    if len(points) < 2:
        return ""
    d = [f"M {points[0][0]:.1f} {points[0][1]:.1f}"]
    for i in range(len(points) - 1):
        p0 = points[max(0, i - 1)]
        p1 = points[i]
        p2 = points[i + 1]
        p3 = points[min(len(points) - 1, i + 2)]
        cp1x = p1[0] + (p2[0] - p0[0]) / 6.0
        cp1y = p1[1] + (p2[1] - p0[1]) / 6.0
        cp2x = p2[0] - (p3[0] - p1[0]) / 6.0
        cp2y = p2[1] - (p3[1] - p1[1]) / 6.0
        d.append(f"C {cp1x:.1f} {cp1y:.1f}, {cp2x:.1f} {cp2y:.1f}, {p2[0]:.1f} {p2[1]:.1f}")
    return " ".join(d)


def render_telemetry(data: dict[str, Any], mode: str) -> str:
    t = THEMES[mode]
    a1, a2, a3 = t["hero_accent_1"], t["hero_accent_2"], t["hero_accent_3"]

    # Left panel chart coordinates (panel width 512, chart inside x: 26..486, y: 66..148)
    series = data["weekly_series"]
    max_v = max(max(series), 1)
    x0, x1 = 28.0, 484.0
    y_top, y_bot = 68.0, 146.0
    pts: list[tuple[float, float]] = []
    n = len(series)
    for idx, val in enumerate(series):
        px = x0 + (x1 - x0) * (idx / max(1, n - 1))
        ratio = val / max_v
        py = y_bot - ratio * (y_bot - y_top) * 0.88 - 4.0
        pts.append((px, py))

    line_d = smooth_spline_path(pts)
    area_d = f"{line_d} L {pts[-1][0]:.1f} {y_bot:.1f} L {pts[0][0]:.1f} {y_bot:.1f} Z"
    end_x, end_y = pts[-1]

    contrib_val = str(data["yearly_contributions"]) if data["yearly_contributions"] is not None else "Live"
    streak_val = f"{data['current_streak']}d" if data["current_streak"] is not None else "Active"
    repos_val = str(data["public_repos"])

    left_stats = [
        ("CONTRIBUTIONS (1Y)", contrib_val, a1),
        ("CURRENT STREAK", streak_val, t["live_green"]),
        ("PUBLIC REPOS", repos_val, a3),
    ]
    left_stats_svg = []
    for idx, (lbl, val, col) in enumerate(left_stats):
        sx = 24 + idx * 158
        left_stats_svg.append(
            f'<rect x="{sx}" y="172" width="146" height="52" rx="11" fill="{t["subcard"]}" stroke="{t["subcard_border"]}" stroke-width="1"/>'
            f'<text x="{sx + 13}" y="191" font-family="{FONT_MONO}" font-size="9" font-weight="600" letter-spacing="0.7" fill="{t["text_muted"]}">{escape(lbl)}</text>'
            f'<text x="{sx + 13}" y="213" font-family="{FONT_SANS}" font-size="16" font-weight="700" fill="{col}">{escape(val)}</text>'
        )

    # Right panel: Language DNA (panel x: 528..900, width 372)
    langs = data["languages"]
    bar_x = 552.0
    bar_y = 76.0
    bar_w = 324.0
    bar_h = 12.0
    seg_svg = []
    cur_x = bar_x
    for idx, lang in enumerate(langs):
        seg_w = max(8.0, (lang["pct"] / 100.0) * bar_w)
        if idx == len(langs) - 1:
            seg_w = max(4.0, (bar_x + bar_w) - cur_x)
        seg_svg.append(
            f'<rect x="{cur_x:.1f}" y="{bar_y:.1f}" width="{seg_w:.1f}" height="{bar_h:.1f}" fill="{lang["color"]}"/>'
        )
        cur_x += seg_w

    lang_rows = []
    for idx, lang in enumerate(langs[:4]):
        col_i = idx % 2
        row_i = idx // 2
        lx = 552 + col_i * 166
        ly = 112 + row_i * 42
        lang_rows.append(
            f'<rect x="{lx}" y="{ly}" width="156" height="34" rx="9" fill="{t["subcard"]}" stroke="{t["subcard_border"]}" stroke-width="1"/>'
            f'<circle cx="{lx + 14}" cy="{ly + 17}" r="4.2" fill="{lang["color"]}"/>'
            f'<text x="{lx + 26}" y="{ly + 21}" font-family="{FONT_SANS}" font-size="12" font-weight="600" fill="{t["text_primary"]}">{escape(lang["name"])}</text>'
            f'<text x="{lx + 144}" y="{ly + 21}" text-anchor="end" font-family="{FONT_MONO}" font-size="11" font-weight="600" fill="{t["text_secondary"]}">{lang["pct"]:.1f}%</text>'
        )

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="900" height="248" viewBox="0 0 900 248" fill="none">
  <defs>
    <linearGradient id="tbg-{mode}" x1="0" y1="0" x2="0" y2="248" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="{t['card_top']}"/>
      <stop offset="100%" stop-color="{t['card_bot']}"/>
    </linearGradient>
    <linearGradient id="wave-stroke-{mode}" x1="28" y1="0" x2="484" y2="0" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="{a1}"/>
      <stop offset="55%" stop-color="{a2}"/>
      <stop offset="100%" stop-color="{a3}"/>
    </linearGradient>
    <linearGradient id="wave-fill-{mode}" x1="0" y1="68" x2="0" y2="148" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="{a1}" stop-opacity="0.28"/>
      <stop offset="100%" stop-color="{a1}" stop-opacity="0"/>
    </linearGradient>
    <clipPath id="bar-clip-{mode}">
      <rect x="{bar_x:.1f}" y="{bar_y:.1f}" width="{bar_w:.1f}" height="{bar_h:.1f}" rx="6"/>
    </clipPath>
  </defs>

  <style>
    @keyframes drawLine {{
      from {{ stroke-dashoffset: 620; }}
      to {{ stroke-dashoffset: 0; }}
    }}
    @keyframes endPulse {{
      0%, 100% {{ opacity: 0.9; r: 4.5; }}
      50% {{ opacity: 0.35; r: 8.5; }}
    }}
    .wave-line {{ stroke-dasharray: 620; animation: drawLine 2.2s ease-out forwards; }}
    .end-beacon {{ animation: endPulse 2.4s ease-in-out infinite; }}
  </style>

  <!-- Left Panel: Contribution Rhythm -->
  <rect x="0.75" y="0.75" width="510.5" height="246.5" rx="16" fill="url(#tbg-{mode})" stroke="{t['border']}" stroke-width="1.2"/>
  <text x="24" y="33" font-family="{FONT_MONO}" font-size="10.5" font-weight="700" letter-spacing="1.1" fill="{a1}">ACTIVITY TELEMETRY</text>
  <text x="24" y="51" font-family="{FONT_SANS}" font-size="13" fill="{t['text_secondary']}">16-week coding momentum &amp; commit cadence</text>

  <rect x="382" y="20" width="106" height="22" rx="11" fill="{t['pill_bg']}" stroke="{t['pill_border']}" stroke-width="1"/>
  <text x="435" y="34.5" text-anchor="middle" font-family="{FONT_MONO}" font-size="9.5" font-weight="600" fill="{t['text_muted']}">LAST 16 WEEKS</text>

  <!-- Subtle Horizontal Chart Gridlines -->
  <line x1="28" y1="74" x2="484" y2="74" stroke="{t['chart_grid']}" stroke-width="1" stroke-dasharray="3 4"/>
  <line x1="28" y1="110" x2="484" y2="110" stroke="{t['chart_grid']}" stroke-width="1" stroke-dasharray="3 4"/>
  <line x1="28" y1="146" x2="484" y2="146" stroke="{t['chart_grid']}" stroke-width="1"/>

  <!-- Smooth Animated Area Spline -->
  <path d="{area_d}" fill="url(#wave-fill-{mode})"/>
  <path d="{line_d}" fill="none" stroke="url(#wave-stroke-{mode})" stroke-width="2.6" stroke-linecap="round" class="wave-line"/>
  <circle cx="{end_x:.1f}" cy="{end_y:.1f}" r="4.5" fill="{a3}" class="end-beacon"/>
  <circle cx="{end_x:.1f}" cy="{end_y:.1f}" r="3.6" fill="{a3}" stroke="{t['card_top']}" stroke-width="1.5"/>

  <!-- Bottom 3 Metric Sub-Tiles -->
  {"".join(left_stats_svg)}

  <!-- Right Panel: Language DNA -->
  <rect x="528.75" y="0.75" width="370.5" height="246.5" rx="16" fill="url(#tbg-{mode})" stroke="{t['border']}" stroke-width="1.2"/>
  <text x="552" y="33" font-family="{FONT_MONO}" font-size="10.5" font-weight="700" letter-spacing="1.1" fill="{a3}">LANGUAGE DNA</text>
  <text x="552" y="51" font-family="{FONT_SANS}" font-size="13" fill="{t['text_secondary']}">Distribution across active repositories</text>

  <!-- Segmented Language Progress Bar -->
  <rect x="{bar_x:.1f}" y="{bar_y:.1f}" width="{bar_w:.1f}" height="{bar_h:.1f}" rx="6" fill="{t['bar_track']}"/>
  <g clip-path="url(#bar-clip-{mode})">
    {"".join(seg_svg)}
  </g>

  <!-- 2x2 Language Breakdown Pills -->
  {"".join(lang_rows)}

  <!-- Bottom Footnote Strip -->
  <line x1="552" y1="205" x2="876" y2="205" stroke="{t['divider']}" stroke-width="1"/>
  <text x="552" y="226" font-family="{FONT_MONO}" font-size="10" fill="{t['text_muted']}">STACK BALANCE</text>
  <text x="876" y="226" text-anchor="end" font-family="{FONT_MONO}" font-size="10" font-weight="600" fill="{t['text_secondary']}">AI · Mobile · Full-Stack</text>
</svg>'''


# ---------------------------------------------------------------------------
# Component 4: Tech Stack Architecture Bento (900 x 242)
# ---------------------------------------------------------------------------

def render_domain_icon(icon: str, x: float, y: float, accent: str) -> str:
    box = f'<rect x="{x}" y="{y}" width="32" height="32" rx="9" fill="{accent}" fill-opacity="0.12" stroke="{accent}" stroke-opacity="0.3" stroke-width="1"/>'
    cx, cy = x + 16, y + 16
    if icon == "brain":
        return box + (
            f'<circle cx="{cx - 4}" cy="{cy - 3}" r="2.2" fill="{accent}"/>'
            f'<circle cx="{cx + 5}" cy="{cy - 4}" r="2.2" fill="{accent}"/>'
            f'<circle cx="{cx}" cy="{cy + 5}" r="2.2" fill="{accent}"/>'
            f'<path d="M{cx - 4} {cy - 3} L{cx + 5} {cy - 4} L{cx} {cy + 5} Z" fill="none" stroke="{accent}" stroke-width="1.3"/>'
        )
    if icon == "server":
        return box + (
            f'<rect x="{cx - 7}" y="{cy - 6}" width="14" height="5" rx="1.5" fill="none" stroke="{accent}" stroke-width="1.3"/>'
            f'<rect x="{cx - 7}" y="{cy + 1}" width="14" height="5" rx="1.5" fill="none" stroke="{accent}" stroke-width="1.3"/>'
            f'<circle cx="{cx - 4}" cy="{cy - 3.5}" r="1" fill="{accent}"/>'
            f'<circle cx="{cx - 4}" cy="{cy + 3.5}" r="1" fill="{accent}"/>'
        )
    if icon == "layers":
        return box + (
            f'<polygon points="{cx},{cy - 7} {cx + 8},{cy - 2.5} {cx},{cy + 2} {cx - 8},{cy - 2.5}" fill="{accent}" fill-opacity="0.2" stroke="{accent}" stroke-width="1.3"/>'
            f'<polyline points="{cx - 8},{cy + 2} {cx},{cy + 6.5} {cx + 8},{cy + 2}" fill="none" stroke="{accent}" stroke-width="1.3" stroke-linecap="round"/>'
        )
    return box + (
        f'<polygon points="{cx},{cy - 7} {cx + 7},{cy - 3} {cx},{cy + 1} {cx - 7},{cy - 3}" fill="{accent}" fill-opacity="0.22" stroke="{accent}" stroke-width="1.2"/>'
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
        accent = dom["accent_dark"] if mode == "dark" else dom["accent_light"]

        pills = render_pills(
            dom["items"],
            x_start=x + 20,
            y=y + 72,
            bg=t["pill_bg"],
            border=t["pill_border"],
            text_color=t["pill_text"],
            accent=accent,
            height=24,
            gap=7,
            max_x=x + cell_w - 16,
        )

        cells.append(
            f'<g>'
            f'<rect x="{x + 0.75}" y="{y + 0.75}" width="{cell_w - 1.5}" height="{cell_h - 1.5}" rx="15" '
            f'fill="url(#sbg-{mode})" stroke="{t["border"]}" stroke-width="1.2"/>'
            f'{render_domain_icon(dom["icon"], x + 20, y + 20, accent)}'
            f'<text x="{x + 64}" y="{y + 34}" font-family="{FONT_SANS}" font-size="14.5" font-weight="700" fill="{t["text_primary"]}">{escape(dom["title"])}</text>'
            f'<text x="{x + 64}" y="{y + 51}" font-family="{FONT_SANS}" font-size="11.5" fill="{t["text_muted"]}">{escape(dom["subtitle"])}</text>'
            f'<text x="{x + cell_w - 20}" y="{y + 34}" text-anchor="end" font-family="{FONT_MONO}" font-size="11" font-weight="700" fill="{accent}" opacity="0.7">{dom["num"]}</text>'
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
# Component 5: Live Activity / Mission Control Feed (900 x 198)
# ---------------------------------------------------------------------------

def render_activity_feed(data: dict[str, Any], mode: str) -> str:
    t = THEMES[mode]
    tone_map = {
        "cyan": "#38BDF8" if mode == "dark" else "#0284C7",
        "emerald": "#34D399" if mode == "dark" else "#059669",
        "violet": "#C084FC" if mode == "dark" else "#7C3AED",
        "amber": "#FBBF24" if mode == "dark" else "#D97706",
    }

    rows = []
    for idx, item in enumerate(data["feed_items"][:4]):
        ry = 56 + idx * 33
        col = tone_map.get(item.get("tone", "cyan"), t["hero_accent_1"])
        badge = item["badge"][:4]
        repo = truncate(item["repo"], 16)
        summary = truncate(item["summary"], 64)
        when = item["when"]
        cursor = '<rect x="858" y="62" width="6" height="13" rx="1" fill="' + col + '" class="blink"/>' if idx == 0 else ""

        row_bg = f'<rect x="18" y="{ry - 3}" width="864" height="28" rx="8" fill="{t["subcard"]}" fill-opacity="0.55"/>' if idx % 2 == 0 else ""
        rows.append(
            f'<g>'
            f'{row_bg}'
            f'<rect x="28" y="{ry + 2}" width="46" height="18" rx="5" fill="{col}" fill-opacity="0.14" stroke="{col}" stroke-opacity="0.35" stroke-width="0.9"/>'
            f'<text x="51" y="{ry + 14.3}" text-anchor="middle" font-family="{FONT_MONO}" font-size="9.5" font-weight="700" fill="{col}">{escape(badge)}</text>'
            f'<text x="88" y="{ry + 14.8}" font-family="{FONT_MONO}" font-size="11.5" font-weight="700" fill="{t["text_primary"]}">{escape(repo)}</text>'
            f'<text x="218" y="{ry + 14.8}" font-family="{FONT_SANS}" font-size="12" fill="{t["text_secondary"]}">{escape(summary)}</text>'
            f'<text x="{850 if idx == 0 else 872}" y="{ry + 14.5}" text-anchor="end" font-family="{FONT_MONO}" font-size="10.5" fill="{t["text_muted"]}">{escape(when)}</text>'
            f'{cursor}'
            f'</g>'
        )

    header_label = "LIVE GITHUB ACTIVITY FEED" if data["live_connected"] else "FLAGSHIP REPOSITORY PULSE"

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="900" height="198" viewBox="0 0 900 198" fill="none">
  <defs>
    <linearGradient id="fbg-{mode}" x1="0" y1="0" x2="0" y2="198" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="{t['card_top']}"/>
      <stop offset="100%" stop-color="{t['card_bot']}"/>
    </linearGradient>
  </defs>

  <style>
    @keyframes blink {{
      0%, 49% {{ opacity: 1; }}
      50%, 100% {{ opacity: 0; }}
    }}
    .blink {{ animation: blink 1.1s steps(1) infinite; }}
  </style>

  <rect x="0.75" y="0.75" width="898.5" height="196.5" rx="16" fill="url(#fbg-{mode})" stroke="{t['border']}" stroke-width="1.2"/>

  <!-- Terminal Header Strip -->
  <circle cx="28" cy="26" r="4.2" fill="#EF4444" opacity="0.75"/>
  <circle cx="43" cy="26" r="4.2" fill="#F59E0B" opacity="0.75"/>
  <circle cx="58" cy="26" r="4.2" fill="#10B981" opacity="0.75"/>
  <text x="76" y="29.5" font-family="{FONT_MONO}" font-size="10.5" font-weight="700" letter-spacing="1.1" fill="{t['text_secondary']}">{escape(header_label)}</text>

  <text x="876" y="29.5" text-anchor="end" font-family="{FONT_MONO}" font-size="10" fill="{t['live_green']}">●  github-actions · auto-refresh</text>
  <line x1="18" y1="43" x2="882" y2="43" stroke="{t['divider']}" stroke-width="1"/>

  {"".join(rows)}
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
        outputs[f"telemetry-{mode}.svg"] = render_telemetry(data, mode)
        outputs[f"stack-{mode}.svg"] = render_stack(mode)
        outputs[f"activity-{mode}.svg"] = render_activity_feed(data, mode)

    for filename, svg in outputs.items():
        (ASSETS_DIR / filename).write_text(svg, encoding="utf-8")

    mode_str = "LIVE API" if data["live_connected"] else "OFFLINE BASELINE"
    print(f"[dashboard] Generated {len(outputs)} SVGs in {ASSETS_DIR} ({mode_str}, user=@{data['username']})")


if __name__ == "__main__":
    main()
