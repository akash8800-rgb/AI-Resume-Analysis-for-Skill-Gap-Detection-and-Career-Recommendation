from __future__ import annotations

import html
import json
import re
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from resume_analyzer import (
    AnalysisResult,
    ResumeExtractionError,
    analyze_resume,
    extract_resume,
    load_resources,
)
from resume_analyzer.models import RoleScore
from resume_analyzer.report import build_csv_report, build_json_report, build_markdown_report

ROOT = Path(__file__).resolve().parent
SAMPLES_DIR = ROOT / "samples"
TARGET_NONE = "Recommend best roles"

st.set_page_config(
    page_title="AI Resume Analysis for Skill Gap Detection & Career Recommendation",
    page_icon="🎯",
    layout="wide",
    initial_sidebar_state="expanded",
)

CSS = """
<style>
:root {
    --ink: #0f172a;
    --muted: #64748b;
    --line: #e2e8f0;
    --indigo: #4f46e5;
    --indigo-soft: #eef2ff;
    --teal: #0d9488;
    --rose: #e11d48;
    --amber: #b45309;
}
html, body, [class*="css"] {
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
}
.stApp { background: #f7f8fc; }
.block-container { padding-top: 1.4rem; padding-bottom: 2.5rem; max-width: 1240px; }
[data-testid="stSidebar"] { background: #ffffff; border-right: 1px solid #e8eaf0; }
[data-testid="stSidebar"] .block-container { padding-top: 1.2rem; }
[data-testid="stSidebarCollapseButton"] { display: none !important; }
.st-key-sidebar_toggle { width: fit-content; margin: 2.4rem 0 0.6rem 0; }
.st-key-sidebar_toggle button {
    border-radius: 999px;
    min-height: 2.1rem;
    padding: 0.3rem 0.9rem;
    font-size: 0.78rem;
    font-weight: 650;
    background: #ffffff;
    border: 1px solid var(--line);
    color: var(--ink);
    box-shadow: 0 4px 14px rgba(15, 23, 42, 0.08);
}
.st-key-sidebar_toggle button:hover {
    border-color: var(--indigo);
    color: var(--indigo);
    background: #ffffff;
}
.st-key-sidebar_toggle button p { color: inherit !important; font-size: 0.78rem; }
h1, h2, h3 { color: var(--ink); letter-spacing: -0.025em; }
p { color: #334155; }
#MainMenu, footer { visibility: hidden; }
[data-testid="stAppDeployButton"], [data-testid="stToolbar"] { display: none !important; }
[data-testid="stMetric"] {
    background: #ffffff;
    border: 1px solid var(--line);
    border-radius: 16px;
    padding: 0.9rem 1rem;
    box-shadow: 0 4px 14px rgba(15, 23, 42, 0.035);
}
[data-testid="stMetricLabel"] p { color: var(--muted); font-size: 0.78rem; font-weight: 600; }
[data-testid="stMetricValue"] { color: var(--ink); font-size: 1.55rem; }
.hero {
    background:
        radial-gradient(circle at 12% 18%, rgba(129, 140, 248, 0.42), transparent 42%),
        radial-gradient(circle at 90% 90%, rgba(45, 212, 191, 0.22), transparent 38%),
        linear-gradient(135deg, #0f172a 0%, #1e1b4b 58%, #312e81 100%);
    border-radius: 26px;
    padding: 3rem 3rem 2.6rem;
    color: #ffffff;
    box-shadow: 0 22px 55px rgba(30, 27, 75, 0.22);
}
.hero .eyebrow { color: #a5b4fc; }
.hero .hero-title {
    color: #ffffff;
    font-size: clamp(2.2rem, 4vw, 3.5rem);
    line-height: 1.06;
    margin: 0.55rem 0 1rem;
    max-width: 850px;
    font-weight: 750;
    letter-spacing: -0.03em;
}
.hero .hero-title span { color: #a5b4fc; }
.hero p { color: #cbd5e1; font-size: 1.05rem; max-width: 720px; line-height: 1.6; }
.hero-badges { display: flex; flex-wrap: wrap; gap: 0.55rem; margin-top: 1.4rem; }
.hero-badges span {
    background: rgba(255,255,255,0.09);
    border: 1px solid rgba(255,255,255,0.16);
    color: #e2e8f0;
    border-radius: 999px;
    padding: 0.34rem 0.72rem;
    font-size: 0.76rem;
    font-weight: 600;
}
.eyebrow {
    text-transform: uppercase;
    letter-spacing: 0.14em;
    font-size: 0.7rem;
    font-weight: 750;
    color: var(--indigo);
}
.section-head { margin: 1.8rem 0 0.9rem; }
.section-title { font-size: 1.55rem; font-weight: 750; color: var(--ink); margin: 0.2rem 0 0.25rem; letter-spacing: -0.025em; }
.h3 { font-size: 1rem; font-weight: 700; color: var(--ink); margin: 0 0 0.4rem; line-height: 1.3; letter-spacing: -0.01em; }
.section-head p { color: var(--muted); margin: 0; font-size: 0.94rem; }
.feature-grid, .steps, .role-grid {
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 1rem;
}
.feature-card, .step, .panel, .role-card {
    background: #ffffff;
    border: 1px solid var(--line);
    border-radius: 18px;
    box-shadow: 0 5px 16px rgba(15, 23, 42, 0.04);
}
.feature-card { padding: 1.35rem; }
.feature-icon { font-size: 1.35rem; margin-bottom: 0.6rem; }
.feature-card .h3 { font-size: 1rem; margin: 0 0 0.4rem; }
.feature-card p { color: var(--muted); font-size: 0.88rem; line-height: 1.5; margin: 0; }
.step { padding: 1.2rem 1.3rem; }
.step-num {
    display: inline-flex; align-items: center; justify-content: center;
    width: 1.8rem; height: 1.8rem; border-radius: 999px;
    background: var(--indigo-soft); color: var(--indigo);
    font-weight: 750; font-size: 0.82rem; margin-bottom: 0.65rem;
}
.step .h3 { font-size: 0.98rem; margin: 0 0 0.3rem; }
.step p { color: var(--muted); font-size: 0.86rem; line-height: 1.45; margin: 0; }
.callout {
    background: linear-gradient(120deg, #eef2ff, #f0fdfa);
    border: 1px solid #c7d2fe;
    border-radius: 18px;
    padding: 1.15rem 1.35rem;
    font-size: 0.92rem;
    color: #312e81;
    margin: 1.2rem 0;
}
.callout strong { color: #1e1b4b; }
.formula {
    background: #0f172a; color: #e2e8f0; border-radius: 16px;
    padding: 1rem 1.2rem; font-family: "Cascadia Code", Consolas, monospace;
    font-size: 0.86rem; margin: 0.6rem 0;
}
.result-head { display: flex; justify-content: space-between; gap: 1.5rem; align-items: flex-end; margin: 0.2rem 0 1rem; }
.result-title { font-size: 2rem; font-weight: 750; color: var(--ink); margin: 0.2rem 0 0.25rem; letter-spacing: -0.03em; overflow-wrap: anywhere; }
.result-head p { color: var(--muted); margin: 0; font-size: 0.9rem; }
.result-pill {
    background: #0f172a; color: #ffffff; border-radius: 16px;
    padding: 0.8rem 1.1rem; min-width: 170px; text-align: right;
}
.result-pill span { display: block; color: #a5b4fc; font-size: 1.6rem; font-weight: 750; line-height: 1.1; }
.result-pill small { color: #94a3b8; font-size: 0.72rem; text-transform: uppercase; letter-spacing: 0.1em; }
.focus-banner {
    background: #ffffff; border: 1px solid #c7d2fe; border-left: 5px solid var(--indigo);
    border-radius: 12px; padding: 0.8rem 1rem; margin: 0.4rem 0 1.1rem;
    color: #334155; font-size: 0.9rem;
}
.kpi-grid { display: grid; grid-template-columns: repeat(5, minmax(0, 1fr)); gap: 0.75rem; margin: 0.5rem 0 1rem; }
.kpi { background: #ffffff; border: 1px solid var(--line); border-radius: 16px; padding: 0.85rem 1rem; min-height: 88px; box-shadow: 0 4px 14px rgba(15, 23, 42, 0.035); }
.kpi span { display: block; color: var(--muted); font-size: 0.72rem; font-weight: 600; line-height: 1.3; }
.kpi strong { display: block; color: var(--ink); font-size: 1.45rem; line-height: 1.25; margin-top: 0.28rem; overflow-wrap: anywhere; }
.kpi strong.small { font-size: 1.02rem; line-height: 1.3; }
.role-card { padding: 1.15rem 1.2rem; min-height: 270px; display: flex; flex-direction: column; }
.role-card.best { border-color: #a5b4fc; background: linear-gradient(180deg, #eef2ff 0%, #ffffff 55%); }
.role-card-top { display: flex; justify-content: space-between; align-items: center; margin-bottom: 0.6rem; }
.role-rank { color: var(--muted); font-size: 0.75rem; font-weight: 700; text-transform: uppercase; letter-spacing: 0.08em; }
.role-pct { color: var(--ink); font-size: 1.35rem; font-weight: 800; }
.role-pct small { color: var(--muted); font-size: 0.7rem; font-weight: 600; }
.role-card .h3 { font-size: 1.05rem; margin: 0 0 0.35rem; }
.role-summary { color: var(--muted); font-size: 0.82rem; line-height: 1.45; margin: 0 0 0.8rem;
    display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; }
.role-meta { display: flex; justify-content: space-between; color: var(--muted); font-size: 0.73rem; margin-top: 0.55rem; }
.bar { height: 7px; border-radius: 999px; background: #eef0f5; overflow: hidden; margin: 0.25rem 0 0.35rem; }
.bar > span { display: block; height: 100%; border-radius: 999px; background: linear-gradient(90deg, #6366f1, #14b8a6); }
.chips { display: flex; flex-wrap: wrap; gap: 0.34rem; margin-top: 0.5rem; }
.chip {
    display: inline-block; padding: 0.24rem 0.55rem; border-radius: 999px;
    background: var(--indigo-soft); color: #3730a3; border: 1px solid #e0e7ff;
    font-size: 0.73rem; font-weight: 600; line-height: 1.3;
}
.chip.missing { background: #fff1f2; color: #9f1239; border-color: #ffe4e6; }
.chip.neutral { background: #f8fafc; color: #475569; border-color: #e2e8f0; }
.chip.core { box-shadow: inset 0 0 0 1px #fecdd3; }
.chip .count { opacity: 0.6; font-weight: 500; }
.panel { padding: 1.2rem 1.25rem; }
.panel .h3 { font-size: 1rem; margin: 0 0 0.55rem; }
.panel p { color: var(--muted); font-size: 0.85rem; line-height: 1.5; }
.anatomy-score { font-size: 2.25rem; font-weight: 800; color: var(--ink); line-height: 1; margin: 0.3rem 0 0.8rem; }
.anatomy-score small { font-size: 0.85rem; color: var(--muted); font-weight: 500; }
.anatomy-row { margin: 0.7rem 0; }
.anatomy-row .label { display: flex; justify-content: space-between; font-size: 0.8rem; color: #475569; }
.anatomy-note { color: var(--muted); font-size: 0.78rem; line-height: 1.45; margin-top: 0.8rem; }
.category-block { margin-bottom: 1.15rem; }
.category-head { display: flex; justify-content: space-between; align-items: baseline; border-bottom: 1px solid #eef0f5; padding-bottom: 0.3rem; margin-bottom: 0.15rem; }
.category-head strong { font-size: 0.86rem; color: #334155; }
.category-head span { font-size: 0.72rem; color: var(--muted); }
.check-panel { padding: 1.1rem 1.2rem; }
.readiness-head { display: flex; justify-content: space-between; align-items: baseline; margin-bottom: 0.15rem; }
.readiness-head strong { font-size: 1.5rem; color: var(--ink); }
.readiness-head span { color: var(--muted); font-size: 0.76rem; }
.check-row { display: flex; gap: 0.65rem; padding: 0.55rem 0; border-bottom: 1px solid #f1f5f9; }
.check-row:last-child { border-bottom: 0; }
.check-icon { flex: 0 0 1.25rem; width: 1.25rem; height: 1.25rem; border-radius: 999px; display: flex; align-items: center; justify-content: center; font-size: 0.68rem; font-weight: 800; margin-top: 0.1rem; }
.check-icon.pass { background: #dcfce7; color: #15803d; }
.check-icon.warn { background: #fef3c7; color: #b45309; }
.check-label { font-size: 0.82rem; font-weight: 650; color: #334155; }
.check-detail { font-size: 0.76rem; color: var(--muted); line-height: 1.4; }
.check-tip { font-size: 0.74rem; color: #92400e; background: #fffbeb; border-radius: 7px; padding: 0.2rem 0.45rem; display: inline-block; margin-top: 0.2rem; }
.gap-row { display: flex; justify-content: space-between; align-items: center; padding: 0.55rem 0; border-bottom: 1px solid #f1f5f9; gap: 1rem; }
.gap-row:last-child { border-bottom: 0; }
.gap-skill { font-size: 0.86rem; font-weight: 650; color: #334155; }
.gap-cat { font-size: 0.73rem; color: var(--muted); }
.priority { font-size: 0.68rem; font-weight: 750; text-transform: uppercase; letter-spacing: 0.05em; padding: 0.2rem 0.5rem; border-radius: 999px; white-space: nowrap; }
.priority.core { background: #ffe4e6; color: #9f1239; }
.priority.important { background: #fef3c7; color: #92400e; }
.priority.supporting { background: #e2e8f0; color: #475569; }
.coverage-cycle { margin: 0.65rem 0; }
.coverage-cycle .label { display: flex; justify-content: space-between; font-size: 0.8rem; color: #475569; }
.suggestion { display: flex; gap: 0.7rem; align-items: flex-start; padding: 0.55rem 0; border-bottom: 1px solid #f1f5f9; }
.suggestion:last-child { border-bottom: 0; }
.suggestion-num { flex: 0 0 1.5rem; height: 1.5rem; border-radius: 999px; background: #eef2ff; color: var(--indigo); font-size: 0.75rem; font-weight: 750; display: flex; align-items: center; justify-content: center; }
.suggestion strong { font-size: 0.86rem; color: #334155; }
.suggestion p { margin: 0; font-size: 0.75rem; color: var(--muted); }
.footer { margin-top: 2.5rem; padding-top: 1.2rem; border-top: 1px solid var(--line); color: var(--muted); font-size: 0.78rem; line-height: 1.6; }
.sidebar-brand { display: flex; gap: 0.7rem; align-items: center; margin: 0.1rem 0 0.8rem; }
.logo { width: 2.3rem; height: 2.3rem; border-radius: 12px; background: linear-gradient(135deg, #4f46e5, #0d9488); color: #fff; display: flex; align-items: center; justify-content: center; font-weight: 800; font-size: 1.05rem; }
.sidebar-brand strong { display: block; color: var(--ink); font-size: 1rem; line-height: 1.2; }
.sidebar-brand span { display: block; color: var(--muted); font-size: 0.72rem; }
[data-testid="stSidebar"] .stButton button, [data-testid="stSidebar"] [data-testid="stFormSubmitButton"] button { border-radius: 11px; font-weight: 650; }
[data-testid="stFormSubmitButton"] button, [data-testid="stFormSubmitButton"] button *,
button[kind="primary"], button[kind="primary"] * { color: #ffffff !important; }
[data-testid="stFormSubmitButton"] button:hover, button[kind="primary"]:hover { background: #4338ca; }
.stTabs [data-baseweb="tab-list"] { gap: 0.35rem; }
.stTabs [data-baseweb="tab"] { border-radius: 10px 10px 0 0; padding: 0.55rem 0.9rem; }
.stTabs [aria-selected="true"] { background: #eef2ff; color: var(--indigo); }
@media (max-width: 1100px) {
    .kpi-grid { grid-template-columns: repeat(3, minmax(0, 1fr)); }
    [data-testid="stHorizontalBlock"] { flex-wrap: wrap !important; gap: 0.8rem !important; }
    [data-testid="stHorizontalBlock"] > [data-testid="stColumn"] {
        flex: 1 1 100% !important;
        width: 100% !important;
        min-width: 100% !important;
    }
}
@media (max-width: 900px) {
    .feature-grid, .steps, .role-grid { grid-template-columns: 1fr; }
    .hero { padding: 2rem 1.4rem; }
    .result-head { flex-direction: column; align-items: flex-start; }
    .result-pill { text-align: left; width: 100%; }
}
@media (max-width: 640px) {
    .kpi-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
}
</style>
"""
st.markdown(CSS, unsafe_allow_html=True)


@st.cache_resource(show_spinner=False)
def get_resources():
    return load_resources()


@st.cache_data(show_spinner=False)
def get_manifest() -> list[dict]:
    path = SAMPLES_DIR / "manifest.json"
    if not path.exists():
        return []
    return json.loads(path.read_text(encoding="utf-8"))


@st.cache_data(ttl=3600, show_spinner=False)
def fetch_live_jobs(query: str, limit: int = 12) -> list[dict]:
    params = urllib.parse.urlencode({"search": query, "limit": limit})
    url = f"https://remotive.com/api/remote-jobs?{params}"
    request = urllib.request.Request(
        url,
        headers={"User-Agent": "SkillScope-AI/1.0"},
    )
    try:
        with urllib.request.urlopen(request, timeout=12) as response:
            payload = json.loads(response.read().decode("utf-8"))
        return payload.get("jobs", [])[:limit]
    except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError, json.JSONDecodeError):
        return []


def init_state() -> None:
    defaults = {
        "result": None,
        "error": None,
        "target_role_id": None,
        "target_role_title": None,
        "source_label": "",
        "gap_role_select": None,
        "sidebar_open": True,
    }
    for key, value in defaults.items():
        st.session_state.setdefault(key, value)


def esc(value: object) -> str:
    return html.escape(str(value), quote=True)


def bar(value: float) -> str:
    value = max(0.0, min(100.0, float(value)))
    return f'<div class="bar"><span style="width:{value:.1f}%"></span></div>'


def chip(text: str, kind: str = "") -> str:
    return f'<span class="chip {kind}">{esc(text)}</span>'


def kpi_grid(items: list[tuple[str, str, bool]]) -> str:
    cards = []
    for label, value, compact in items:
        value_class = "small" if compact else ""
        cards.append(
            f'<div class="kpi"><span>{esc(label)}</span><strong class="{value_class}">{esc(value)}</strong></div>'
        )
    return f'<div class="kpi-grid">{"".join(cards)}</div>'


def section_head(title: str, subtitle: str, eyebrow: str = "") -> None:
    eyebrow_html = f'<div class="eyebrow">{esc(eyebrow)}</div>' if eyebrow else ""
    st.html(f'<div class="section-head">{eyebrow_html}<div class="section-title">{esc(title)}</div><p>{esc(subtitle)}</p></div>')


def role_card(score: RoleScore, rank: int) -> str:
    missing = score.missing[:3]
    if missing:
        chips = "".join(chip(item.skill, "missing") for item in missing)
        if len(score.missing) > 3:
            chips += chip(f"+{len(score.missing) - 3} more", "neutral")
    else:
        chips = chip("No required gaps", "neutral")

    return f"""
    <div class="role-card{' best' if rank == 1 else ''}">
        <div class="role-card-top">
            <span class="role-rank">Rank #{rank}</span>
            <span class="role-pct">{score.overall:.1f}<small>/100</small></span>
        </div>
        <div class="h3">{esc(score.role.title)}</div>
        <p class="role-summary">{esc(score.role.summary)}</p>
        {bar(score.overall)}
        <div class="role-meta"><span>{len(score.matched)}/{len(score.role.requirements)} skills matched</span><span>{len(score.missing)} gaps</span></div>
        <div class="chips">{chips}</div>
    </div>
    """


def readiness_panel(result: AnalysisResult) -> str:
    rows = []
    for check in result.checks:
        passed = check.status == "pass"
        icon = "✓" if passed else "!"
        tip = f'<div class="check-tip">{esc(check.tip)}</div>' if not passed else ""
        rows.append(
            f"""
            <div class="check-row">
                <div class="check-icon {'pass' if passed else 'warn'}">{icon}</div>
                <div>
                    <div class="check-label">{esc(check.label)}</div>
                    <div class="check-detail">{esc(check.detail)}</div>
                    {tip}
                </div>
            </div>
            """
        )
    return f"""
    <div class="panel check-panel">
        <div class="readiness-head"><strong>{result.readiness_score}/100</strong><span>Resume readiness</span></div>
        {bar(result.readiness_score)}
        {''.join(rows)}
        <div class="anatomy-note">Heuristic guidance only, not a hiring assessment.</div>
    </div>
    """


def priority_breakdown(score: RoleScore) -> str:
    rows = []
    for priority in ("Core", "Important", "Supporting"):
        required = [item for item in score.role.requirements if item.priority == priority]
        if not required:
            continue
        matched = sum(1 for item in required if item.skill in score.matched_skills)
        percent = matched / len(required) * 100
        rows.append(
            f"""
            <div class="coverage-cycle">
                <div class="label"><span>{priority}</span><span>{matched}/{len(required)} covered · {percent:.0f}%</span></div>
                {bar(percent)}
            </div>
            """
        )
    return f'<div class="panel"><div class="h3">Coverage by priority</div>{"".join(rows)}</div>'


def gap_list(score: RoleScore) -> str:
    if not score.missing:
        return '<div class="panel"><div class="h3">No required gaps</div><p>This curated role profile is fully covered by the resume.</p></div>'
    rows = []
    for item in sorted(score.missing, key=lambda req: (-req.weight, req.skill)):
        category = get_resources()[0].by_name[item.skill].category
        rows.append(
            f"""
            <div class="gap-row">
                <div><div class="gap-skill">{esc(item.skill)}</div><div class="gap-cat">{esc(category)}</div></div>
                <span class="priority {item.priority.lower()}">{item.priority}</span>
            </div>
            """
        )
    return f'<div class="panel"><div class="h3">Missing skills in detail</div>{"".join(rows)}</div>'


def skill_profile_html(result: AnalysisResult, dictionary) -> str:
    grouped: dict[str, list] = {}
    for hit in result.skills.values():
        grouped.setdefault(hit.skill.category, []).append(hit)

    blocks = []
    for category in dictionary.categories:
        hits = grouped.get(category)
        if not hits:
            continue
        hits.sort(key=lambda hit: hit.skill.name)
        chips = []
        for hit in hits:
            count = f' <span class="count">×{hit.count}</span>' if hit.count > 1 else ""
            chips.append(f'<span class="chip">{esc(hit.skill.name)}{count}</span>')
        blocks.append(
            f"""
            <div class="category-block">
                <div class="category-head"><strong>{esc(category)}</strong><span>{len(hits)} skill{'' if len(hits) == 1 else 's'}</span></div>
                <div class="chips">{''.join(chips)}</div>
            </div>
            """
        )
    if not blocks:
        return '<p style="color:#64748b">No dictionary skills detected.</p>'
    return "".join(blocks)


def ranking_frame(result: AnalysisResult) -> pd.DataFrame:
    rows = []
    for index, score in enumerate(result.role_scores, start=1):
        rows.append(
            {
                "Rank": index,
                "Role": score.role.title,
                "Overall": score.overall,
                "Similarity %": score.similarity,
                "Matched skills": f"{len(score.matched)}/{len(score.role.requirements)}",
                "Core gaps": ", ".join(score.core_gaps) if score.core_gaps else "—",
            }
        )
    return pd.DataFrame(rows)


def render_landing(dictionary, roles: list) -> None:
    st.html(f"""
        <div class="hero">
            <div class="eyebrow">BCA major project · Galgotias University</div>
            <div class="hero-title">AI Resume Analysis for <span>Skill Gap Detection & Career Recommendation</span></div>
            <p>See how your skills map to curated career roles, where the gaps are, and what to build next.
            SkillScope AI scores weighted skill coverage, shows supplementary TF-IDF similarity, and recommends career paths with curated learning roadmaps.</p>
            <div class="hero-badges">
                <span>PDF + DOCX</span>
                <span>{len(dictionary.skills)} curated skills</span>
                <span>{len(roles)} career roles</span>
                <span>Explainable scoring</span>
                <span>Runs locally</span>
            </div>
        </div>
        """)

    st.html("""
        <div class="feature-grid">
            <div class="feature-card">
                <div class="feature-icon">🧭</div>
                <div class="h3">Structured skill profile</div>
                <p>Resume text is normalised, aliases are resolved, and skills are grouped into clear categories.</p>
            </div>
            <div class="feature-card">
                <div class="feature-icon">🎯</div>
                <div class="h3">Targeted gap analysis</div>
                <p>Compare your profile with curated role requirements and see core, important, and supporting gaps.</p>
            </div>
            <div class="feature-card">
                <div class="feature-icon">📈</div>
                <div class="h3">Ranked career matches</div>
                <p>Roles are ranked by weighted required-skill coverage, with TF-IDF similarity as a tie-breaker.</p>
            </div>
        </div>
        """)

    section_head(
        "How it works",
        "Three transparent stages, from uploaded file to an actionable report.",
        "Method",
    )
    st.html("""
        <div class="steps">
            <div class="step">
                <div class="step-num">1</div>
                <div class="h3">Read the resume</div>
                <p>Validate the file, extract text from PDF or DOCX, and clean unicode and whitespace.</p>
            </div>
            <div class="step">
                <div class="step-num">2</div>
                <div class="h3">Profile the skills</div>
                <p>Match the text against a curated dictionary of canonical skills and known variants such as ML or JS.</p>
            </div>
            <div class="step">
                <div class="step-num">3</div>
                <div class="h3">Score the fit</div>
                <p>Calculate weighted skill coverage and gaps; use TF-IDF cosine similarity as a secondary ranking signal.</p>
            </div>
        </div>
        """)

    sample_names = " · ".join(
        f"{item['name']} ({item['role']})" for item in get_manifest()
    )
    st.html(f"""
        <div class="callout">
            <strong>No resume handy?</strong> Choose a sample resume in the sidebar — {esc(sample_names)} —
            or upload your own PDF/DOCX. Every sample is available in both formats.
        </div>
        """)

    left, right = st.columns([1.35, 1])
    with left:
        st.html("""
            <div class="panel">
                <div class="h3">Scoring, without the black box</div>
                <p>The overall match score is weighted coverage of the role's required skills:</p>
                <div class="formula">Match(r) = 100 × matched requirement weight / total requirement weight</div>
                <p>Core requirements carry more weight than supporting ones. TF-IDF cosine similarity remains a
                separate lexical signal and is used to break ties between roles with the same coverage.</p>
                <p style="margin-bottom:0">Scores are decision-support indicators, not guarantees of job suitability.</p>
            </div>
            """)
    with right:
        st.html("""
            <div class="panel">
                <div class="h3">What you get</div>
                <div class="chips" style="margin-top:0.2rem">
                    <span class="chip">Skill profile by category</span>
                    <span class="chip">Ranked role matches</span>
                    <span class="chip">Core &amp; supporting gaps</span>
                    <span class="chip">Resume readiness checks</span>
                    <span class="chip">Markdown / JSON / CSV export</span>
                </div>
                <p style="margin-top:0.9rem;margin-bottom:0">Upload a machine-readable resume of 10 MB or less.
                Scanned image-only PDFs need to be exported as text first.</p>
            </div>
            """)

    with st.expander("Explore the curated role dataset"):
        rows = [
            {
                "Role": role.title,
                "Core requirements": ", ".join(
                    item.skill for item in role.requirements if item.weight == 3
                ),
                "Requirements": len(role.requirements),
            }
            for role in roles
        ]
        st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")


def render_sidebar(dictionary, roles: list):
    manifest = get_manifest()
    with st.sidebar:
        st.html("""
            <div class="sidebar-brand">
                <div class="logo">S</div>
                <div><strong>AI Resume Analysis for Skill Gap Detection &amp; Career Recommendation</strong><span>Resume intelligence</span></div>
            </div>
            """)
        st.caption("Skill profiling, gap analysis, and career matching for students.")

        source = st.radio(
            "Resume source",
            ("Try a sample", "Upload my own"),
            help="Samples exercise both the PDF and DOCX pipelines.",
            key="resume_source",
        )

        # Keep the uploader outside the form so file selection updates immediately.
        # The selected file is then passed to run_analysis when the form is submitted.
        sample_item = None
        sample_format = "PDF"
        uploaded = None

        if source == "Try a sample":
            if manifest:
                labels = [f"{item['name']} — {item['role']}" for item in manifest]
                selected_label = st.selectbox("Sample resume", labels, key="sample_resume")
                sample_item = manifest[labels.index(selected_label)]
                available_formats = [fmt for fmt in ("PDF", "DOCX") if sample_item.get(fmt.lower())]
                if len(available_formats) > 1:
                    sample_format = st.radio(
                        "Sample format", available_formats, horizontal=True, key="sample_format"
                    )
                elif available_formats:
                    sample_format = available_formats[0]
                    st.caption(f"Available sample format: {sample_format}")
                else:
                    st.warning("No sample file is available for this profile.")
            else:
                st.warning("Sample files are missing. Generate them with scripts/generate_samples.py.")
        else:
            uploaded = st.file_uploader(
                "Upload your resume (PDF or DOCX)",
                type=("pdf", "docx"),
                help="Choose a text-based PDF or DOCX file, up to 10 MB.",
                key="resume_upload",
            )

        with st.form("analysis_form", border=False):
            target_title = st.selectbox(
                "Target role (optional)",
                (TARGET_NONE, *[role.title for role in roles]),
                help="Pick a role to focus the gap report, or let the app recommend roles.",
            )

            submitted = st.form_submit_button(
                "Analyze resume",
                type="primary",
                width="stretch",
            )

        st.caption("PDF or DOCX · 10 MB max · one resume per analysis")
        st.caption("Files are processed in memory on this machine. Nothing is uploaded.")

        with st.expander("Dataset & method"):
            st.markdown(
                f"""
                - **{len(dictionary.skills)}** canonical skills across **{len(dictionary.categories)}** categories
                - **{len(roles)}** curated career-role profiles
                - Dictionary matching with alias normalisation
                - Weighted set difference for skill gaps
                - TF-IDF cosine similarity as a secondary ranking signal
                - Fully local analysis; no external API key or RAG service required
                """
            )

        if st.session_state.get("result") is not None:
            st.divider()
            if st.button("Start a new analysis", width="stretch"):
                clear_result()
                st.rerun()

    if submitted:
        run_analysis(source, sample_item, sample_format, uploaded, target_title, roles)


def render_sidebar_toggle() -> None:
    """Show a labelled control that hides or restores the sidebar."""

    if not st.session_state.get("sidebar_open", True):
        st.markdown(
            '<style>[data-testid="stSidebar"]{display:none !important;}</style>',
            unsafe_allow_html=True,
        )

    label = "☰  Hide sidebar" if st.session_state.get("sidebar_open", True) else "☰  Show sidebar"
    if st.button(label, key="sidebar_toggle"):
        st.session_state["sidebar_open"] = not st.session_state.get("sidebar_open", True)
        st.rerun()


def clear_result() -> None:
    st.session_state["result"] = None
    st.session_state["error"] = None
    st.session_state["target_role_id"] = None
    st.session_state["target_role_title"] = None
    st.session_state["source_label"] = ""
    st.session_state["gap_role_select"] = None


def run_analysis(source, sample_item, sample_format, uploaded, target_title, roles) -> None:
    st.session_state["error"] = None

    if source == "Try a sample":
        if not sample_item:
            st.session_state["error"] = "Sample files are unavailable. Generate them with scripts/generate_samples.py."
            return
        filename = sample_item[sample_format.lower()]
        path = SAMPLES_DIR / filename
        if not path.exists():
            st.session_state["error"] = f"Sample file {filename} is missing from the samples folder."
            return
        data = path.read_bytes()
    else:
        if uploaded is None:
            st.session_state["error"] = "Choose a PDF or DOCX resume before running the analysis."
            return
        filename = uploaded.name
        data = uploaded.getvalue()
        if len(data) > 10 * 1024 * 1024:
            st.session_state["error"] = "Resume file is larger than 10 MB. Please upload a smaller PDF or DOCX."
            return

    dictionary, role_profiles = get_resources()
    target_id = next(
        (role.id for role in role_profiles if role.title == target_title),
        None,
    )

    try:
        with st.spinner("Reading the resume and scoring role matches…"):
            extracted = extract_resume(filename, data)
            result = analyze_resume(
                extracted.text,
                filename=filename,
                source_type=extracted.source_type,
                dictionary=dictionary,
                roles=role_profiles,
                page_count=extracted.page_count,
                warnings=extracted.warnings,
            )
    except ResumeExtractionError as exc:
        st.session_state["error"] = str(exc)
        st.session_state["result"] = None
        return
    except Exception:
        st.session_state["error"] = (
            "Something unexpected happened while analysing the resume. "
            "Try a different text-based PDF or DOCX file."
        )
        st.session_state["result"] = None
        return

    st.session_state["result"] = result
    st.session_state["target_role_id"] = target_id
    st.session_state["target_role_title"] = next(
        (role.title for role in role_profiles if role.id == target_id),
        None,
    )
    st.session_state["source_label"] = filename
    st.session_state["gap_role_select"] = st.session_state["target_role_title"] or result.best_match.role.title


def render_overview(result: AnalysisResult, target_id: str | None) -> None:
    section_head(
        "Your strongest career fits",
        "The top three roles by overall match, followed by every role score.",
        "Recommendations",
    )
    cards = "".join(
        role_card(score, index)
        for index, score in enumerate(result.role_scores[:3], start=1)
    )
    st.html(f'<div class="role-grid">{cards}</div>')

    focus = result.score_for(target_id) if target_id else result.best_match
    focus = focus or result.best_match

    left, right = st.columns([1.65, 1])
    with left:
        with st.container(border=True):
            st.markdown("#### All role matches")
            fig = go.Figure(
                go.Bar(
                    x=[score.overall for score in result.role_scores],
                    y=[score.role.title for score in result.role_scores],
                    orientation="h",
                    marker={
                        "color": [
                            "#4f46e5" if score.role.id == focus.role.id else "#a5b4fc"
                            for score in result.role_scores
                        ],
                        "line": {"width": 0},
                    },
                    text=[f"{score.overall:.1f}" for score in result.role_scores],
                    textposition="outside",
                    cliponaxis=False,
                    hovertemplate="<b>%{y}</b><br>Overall match: %{x:.1f}/100<extra></extra>",
                )
            )
            fig.update_layout(
                height=390,
                margin={"l": 10, "r": 35, "t": 8, "b": 10},
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)",
                font={"family": "Segoe UI, sans-serif", "color": "#475569", "size": 12},
                xaxis={
                    "range": [0, 105],
                    "showgrid": True,
                    "gridcolor": "#eef0f5",
                    "zeroline": False,
                    "showticklabels": False,
                    "title": "",
                },
                yaxis={"autorange": "reversed", "title": "", "tickfont": {"size": 11}},
                showlegend=False,
                bargap=0.35,
            )
            st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})

    with right:
        st.html(
            f"""
            <div class="panel">
                <div class="h3">Score anatomy</div>
                <div class="eyebrow">Focus role</div>
                <div style="font-size:1rem;font-weight:700;color:#1e293b;margin-top:0.2rem">{esc(focus.role.title)}</div>
                <div class="anatomy-score">{focus.overall:.1f}<small> / 100</small></div>
                <div class="anatomy-row">
                    <div class="label"><span>TF-IDF cosine similarity · secondary signal</span><span>{focus.similarity:.1f}%</span></div>
                    {bar(focus.similarity)}
                </div>
                <div class="anatomy-note">
                    {len(focus.matched)} of {len(focus.role.requirements)} required skills matched.
                    {len(focus.missing)} gaps remain, including {len(focus.core_gaps)} core gaps.
                </div>
            </div>
            """)

    section_head(
        "Full ranking",
        "Every role is scored against the same curated requirements and weights.",
    )
    frame = ranking_frame(result)
    st.dataframe(
        frame,
        hide_index=True,
        width="stretch",
        column_config={
            "Overall": st.column_config.ProgressColumn(
                "Overall match", min_value=0, max_value=100, format="%.1f"
            ),
            "Similarity %": st.column_config.NumberColumn("Text similarity %", format="%.1f"),
            "Matched skills": st.column_config.TextColumn("Matched skills"),
            "Core gaps": st.column_config.TextColumn("Core gaps", width="large"),
        },
    )
    st.caption(
        "Overall match is weighted required-skill coverage; complete coverage scores 100/100. "
        "TF-IDF cosine similarity is a separate signal used to break ranking ties. "
        "Scores are decision-support indicators, not hiring decisions."
    )

    if result.warnings:
        st.warning(" ".join(result.warnings))


def render_gaps(result: AnalysisResult, dictionary) -> None:
    section_head(
        "Close the gap for a specific role",
        "Switch roles to see which requirements are already covered and which are missing.",
        "Gap analysis",
    )
    titles = [score.role.title for score in result.role_scores]
    default_title = st.session_state.get("gap_role_select")
    if default_title not in titles:
        default_title = result.best_match.role.title
    selected_title = st.selectbox(
        "Explore a role",
        titles,
        index=titles.index(default_title),
        key="gap_role_select",
    )
    score = next(item for item in result.role_scores if item.role.title == selected_title)

    st.html(
        kpi_grid(
            [
                ("Overall match", f"{score.overall:.1f}/100", False),
                ("TF-IDF similarity", f"{score.similarity:.1f}%", False),
                ("Missing skills", str(len(score.missing)), False),
                ("Core gaps", str(len(score.core_gaps)), False),
            ]
        ))

    left, right = st.columns(2)
    with left:
        matched_chips = "".join(chip(skill) for skill in score.matched_skills) or (
            '<span class="chip neutral">No required skills detected yet</span>'
        )
        st.html(f"""
            <div class="panel">
                <div class="h3">Skills you already show</div>
                <p>{len(score.matched)} of {len(score.role.requirements)} requirements matched.</p>
                <div class="chips">{matched_chips}</div>
            </div>
            """)
    with right:
        if score.missing:
            missing_chips = "".join(
                chip(item.skill, f"missing{' core' if item.weight == 3 else ''}")
                for item in sorted(score.missing, key=lambda req: (-req.weight, req.skill))
            )
            hint = (
                "Start with the core gaps, then add supporting skills."
                if score.core_gaps
                else "No core gaps remain. Add supporting skills to broaden your profile."
            )
            body = f'<p>{hint}</p><div class="chips">{missing_chips}</div>'
        else:
            body = '<p style="margin-bottom:0">This curated role profile is fully covered. Focus on deepening evidence and impact.</p>'
        st.html(f"""
            <div class="panel">
                <div class="h3">Skills to build next</div>
                {body}
            </div>
            """)

    left, right = st.columns(2)
    with left:
        st.html(priority_breakdown(score))
    with right:
        suggestions = sorted(score.missing, key=lambda req: (-req.weight, req.skill))[:3]
        if suggestions:
            rows = []
            for index, item in enumerate(suggestions, start=1):
                category = dictionary.by_name[item.skill].category
                rows.append(
                    f"""
                    <div class="suggestion">
                        <div class="suggestion-num">{index}</div>
                        <div><strong>{esc(item.skill)}</strong><p>{esc(category)} · {item.priority} priority for {esc(score.role.title)}</p></div>
                    </div>
                    """
                )
            body = "".join(rows)
        else:
            body = "<p>No required gaps for this role. Use projects to demonstrate depth.</p>"
        st.html(f'<div class="panel"><div class="h3">Suggested focus</div>{body}<div class="anatomy-note">Use the learning roadmap below to plan the next skills to develop.</div></div>')

    st.html(gap_list(score))
    if score.role.learning_roadmap:
        roadmap_rows = "".join(
            f'<div class="suggestion"><div class="suggestion-num">{index}</div><div><strong>{esc(step)}</strong></div></div>'
            for index, step in enumerate(score.role.learning_roadmap, start=1)
        )
        st.html(
            f'<div class="panel"><div class="h3">Suggested learning roadmap</div>'
            f'<p>Follow these steps to build evidence for the selected career path.</p>'
            f'{roadmap_rows}</div>'
        )
    st.caption(
        "Gap detection compares required skills with detected skills using weighted set difference. "
        "A missing keyword may still be demonstrated through equivalent experience."
    )


def render_profile(result: AnalysisResult, dictionary) -> None:
    section_head(
        "Your skill profile",
        "Canonical skills grouped by category, plus practical resume-readiness checks.",
        "Profile",
    )
    st.html(kpi_grid(
            [
                ("Skills found", str(result.skill_count), False),
                ("Categories covered", str(len({hit.skill.category for hit in result.skills.values()})), False),
                ("Readiness", f"{result.readiness_score}/100", False),
                ("Word count", str(result.word_count), False),
            ]
        ))

    left, right = st.columns([1.1, 1])
    with left:
        st.html(
            f'<div class="panel"><div class="h3">Skill profile by category</div>{skill_profile_html(result, dictionary)}</div>')
    with right:
        st.html(readiness_panel(result))

    with st.expander("Evidence behind each detected skill"):
        rows = [
            {
                "Skill": hit.skill.name,
                "Category": hit.skill.category,
                "Mentions": hit.count,
                "Matched as": ", ".join(hit.matched_terms),
            }
            for hit in sorted(result.skills.values(), key=lambda item: (item.skill.category, item.skill.name))
        ]
        st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")

    if result.warnings:
        st.warning(" ".join(result.warnings))


def render_export(result: AnalysisResult, target_id: str | None, target_title: str | None) -> None:
    section_head(
        "Take your report with you",
        "Download a readable summary, structured data, or the full role ranking.",
        "Export",
    )
    markdown = build_markdown_report(result, target_id)
    json_report = build_json_report(result, target_id)
    csv_report = build_csv_report(result)
    stem = re.sub(r"[^A-Za-z0-9_-]+", "_", Path(result.filename).stem).strip("_")[:60] or "resume"

    col1, col2 = st.columns(2)
    with col1:
        with st.container(border=True):
            st.markdown("#### Download reports")
            st.download_button(
                "Markdown report",
                data=markdown,
                file_name=f"{stem}_skillscope_report.md",
                mime="text/markdown",
                type="primary",
                width="stretch",
            )
            st.download_button(
                "JSON data",
                data=json_report,
                file_name=f"{stem}_skillscope_report.json",
                mime="application/json",
                width="stretch",
            )
            st.download_button(
                "Role ranking CSV",
                data=csv_report,
                file_name=f"{stem}_skillscope_roles.csv",
                mime="text/csv",
                width="stretch",
            )
    with col2:
        st.html(
            f"""
            <div class="panel">
                <div class="h3">Report contents</div>
                <p><strong>Source:</strong> {esc(result.filename)} · {esc(result.source_type)}
                {f"· {result.page_count} page(s)" if result.page_count else ""}</p>
                <p><strong>Focus:</strong> {esc(target_title or result.best_match.role.title)}</p>
                <p>The Markdown report includes the snapshot, focus-role gaps, full ranking, skill profile, and
                readiness checks. JSON and CSV are intended for further analysis.</p>
                <p style="margin-bottom:0">Reports contain skill names and short evidence snippets, not the full resume text.</p>
            </div>
            """)

    with st.expander("Preview the Markdown report"):
        st.code(markdown, language="markdown")


def render_learning_roadmap(result: AnalysisResult, target_id: str | None, target_title: str | None) -> None:
    """Show the curated, role-specific learning roadmap defined in the approved abstract."""
    focus = result.score_for(target_id) if target_id else result.best_match
    if focus is None:
        focus = result.best_match

    section_head(
        "Career learning roadmap",
        "A practical sequence of topics to build the skills required for your selected career path.",
        "Career recommendation",
    )
    st.html(kpi_grid([
        ("Recommended role", focus.role.title, True),
        ("Current skill coverage", f"{focus.coverage:.1f}%", False),
        ("Skills to develop", str(len(focus.missing)), False),
        ("Core skill gaps", str(len(focus.core_gaps)), False),
    ]))

    if focus.missing:
        missing_rows = "".join(
            f'<div class="suggestion"><div class="suggestion-num">{index}</div>'
            f'<div><strong>{esc(item.skill)}</strong><p>{esc(item.priority)} priority</p></div></div>'
            for index, item in enumerate(sorted(focus.missing, key=lambda req: (-req.weight, req.skill)), start=1)
        )
        st.html(f'<div class="panel"><div class="h3">Skills to acquire</div>{missing_rows}</div>')
    else:
        st.success("All skills in this curated role profile were detected. Focus on stronger project evidence and practical depth.")

    roadmap = focus.role.learning_roadmap
    if roadmap:
        roadmap_rows = "".join(
            f'<div class="suggestion"><div class="suggestion-num">{index}</div>'
            f'<div><strong>{esc(step)}</strong></div></div>'
            for index, step in enumerate(roadmap, start=1)
        )
        st.html(
            f'<div class="panel"><div class="h3">Recommended learning sequence</div>'
            f'<p>Follow these curated steps, then add projects that demonstrate the skills.</p>'
            f'{roadmap_rows}</div>'
        )
    else:
        st.info("A curated learning roadmap has not yet been added for this role.")

    st.caption(
        "Recommendations are based on the selected role profile and detected skill gaps. "
        "They are guidance for learning and placement preparation, not a hiring decision."
    )


def render_live_jobs(result: AnalysisResult, target_id: str | None, target_title: str | None) -> None:
    focus = result.score_for(target_id) if target_id else result.best_match
    focus = focus or result.best_match
    section_head(
        "Live job openings",
        "Remote openings matched to the strongest or selected career role.",
        "Live listings",
    )

    query = target_title or focus.role.title
    col1, col2 = st.columns([3, 1])
    with col1:
        search_query = st.text_input(
            "Search live jobs",
            value=query,
            key="live_job_query",
        )
    with col2:
        limit = st.selectbox("Results", [6, 12, 20], index=1, key="live_job_limit")

    jobs = fetch_live_jobs(search_query.strip(), int(limit))
    if not jobs:
        st.warning("Live listings could not be loaded right now. Check your internet connection and try again.")
        st.caption("Listings are provided by Remotive and may be remote-only.")
        return

    st.caption(f"{len(jobs)} current listings found by Remotive")
    for job in jobs:
        title = esc(job.get("title", "Untitled role"))
        company = esc(job.get("company_name", "Unknown company"))
        location = esc(job.get("candidate_required_location", "Location not specified"))
        date = esc(str(job.get("publication_date", ""))[:10])
        url = str(job.get("url", "")).strip()
        description = re.sub(r"<[^>]+>", " ", str(job.get("description", "")))
        description = re.sub(r"\s+", " ", description).strip()
        summary = description[:220] + ("..." if len(description) > 220 else "")

        st.html(
            f"""
            <div class="panel" style="margin-bottom:0.75rem">
                <div class="h3">{title}</div>
                <p style="margin:0.2rem 0 0.55rem;color:#64748b">
                    {company} · {location} · Published {date}
                </p>
                <p style="margin-bottom:0.65rem">{esc(summary)}</p>
                {f'<a href="{esc(url)}" target="_blank" rel="noopener noreferrer"><strong>View listing</strong></a>' if url else ""}
            </div>
            """
        )


def render_results(result: AnalysisResult, target_id: str | None, target_title: str | None) -> None:
    dictionary, _ = get_resources()
    best = result.best_match
    page_text = f" · {result.page_count} page(s)" if result.page_count else ""

    st.html(f"""
        <div class="result-head">
            <div>
                <div class="eyebrow">Analysis complete</div>
                <div class="result-title">{esc(result.filename)}</div>
                <p>{esc(result.source_type)}{page_text} · {result.word_count} words · {result.skill_count} skills detected</p>
            </div>
            <div class="result-pill">
                <small>Strongest fit</small>
                <span>{esc(best.role.title)}</span>
                <small>{best.overall:.1f} / 100 match</small>
            </div>
        </div>
        """)

    st.html(kpi_grid(
            [
                ("Skills found", str(result.skill_count), False),
                ("Best-fit role", best.role.title, True),
                ("Match score", f"{best.overall:.1f}/100", False),
                ("Core gaps", str(len(best.core_gaps)), False),
                ("Readiness", f"{result.readiness_score}/100", False),
            ]
        ))

    if target_id and target_title:
        target = result.score_for(target_id)
        if target:
            rank = result.role_scores.index(target) + 1
            st.html(f"""
                <div class="focus-banner">
                    <strong>Focus role:</strong> {esc(target_title)} · {target.overall:.1f}/100 match ·
                    {target.coverage:.1f}% skill coverage · ranked #{rank} for this profile.
                </div>
                """)
    else:
        st.caption(
            "No target role selected, so the dashboard highlights the strongest recommendation. "
            "Choose a target role in the sidebar to focus the report."
        )

    if result.warnings:
        st.warning(" ".join(result.warnings))

    overview_tab, gaps_tab, profile_tab, roadmap_tab, live_jobs_tab, export_tab = st.tabs(
        ["Overview", "Skill gaps", "Skill profile", "Career roadmap", "Live jobs", "Export"]
    )
    with overview_tab:
        render_overview(result, target_id)
    with gaps_tab:
        render_gaps(result, dictionary)
    with profile_tab:
        render_profile(result, dictionary)
    with roadmap_tab:
        render_learning_roadmap(result, target_id, target_title)
    with live_jobs_tab:
        render_live_jobs(result, target_id, target_title)
    with export_tab:
        render_export(result, target_id, target_title)

    st.html("""
        <div class="footer">
            <strong>SkillScope AI</strong> · BCA major project · School of Computer Applications and Technology, Galgotias University<br>
            Akash · Vinay Singh · Aarav Kumar · Guided by Mr. Anshuman<br>
            Decision-support tool only. Scores depend on a curated dataset and do not determine job suitability.
        </div>
        """)


def main() -> None:
    init_state()
    dictionary, roles = get_resources()
    render_sidebar_toggle()
    render_sidebar(dictionary, roles)

    if st.session_state.get("error"):
        st.error(st.session_state["error"])
        st.info(
            "Use a text-based PDF or a DOCX file. Image-only scanned PDFs cannot be read reliably, "
            "and password-protected files must be unlocked first."
        )

    if st.session_state.get("result"):
        render_results(
            st.session_state["result"],
            st.session_state.get("target_role_id"),
            st.session_state.get("target_role_title"),
        )
    else:
        render_landing(dictionary, roles)


if __name__ == "__main__":
    main()

