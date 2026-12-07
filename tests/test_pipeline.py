from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from resume_analyzer import analyze_resume, extract_resume, load_resources
from resume_analyzer.report import build_csv_report, build_json_report, build_markdown_report
from streamlit.testing.v1 import AppTest

DATA = ROOT / "data"
SAMPLES = ROOT / "samples"


def test_upload_source_shows_file_uploader():
    app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=10).run()
    assert not app.exception
    assert not app.file_uploader

    app.radio(key="resume_source").set_value("Upload my own").run()

    assert not app.exception
    assert len(app.file_uploader) == 1


def test_resources_load():
    dictionary, roles = load_resources(DATA)
    assert len(dictionary.skills) == 161
    assert len(roles) == 15


def test_pdf_sample_analysis_and_frontend_recommendation():
    dictionary, roles = load_resources(DATA)
    path = SAMPLES / "arjun_mehta_frontend_developer.pdf"
    extracted = extract_resume(path.name, path.read_bytes())
    result = analyze_resume(
        extracted.text, filename=path.name, source_type=extracted.source_type,
        dictionary=dictionary, roles=roles, page_count=extracted.page_count,
        warnings=extracted.warnings,
    )
    assert result.skill_count > 0
    assert result.best_match.role.title in {"Frontend Developer", "Full Stack Developer"}
    assert any(name in result.skills for name in ["React", "JavaScript", "HTML", "CSS"])


def test_docx_sample_analysis_and_data_role():
    dictionary, roles = load_resources(DATA)
    path = SAMPLES / "meera_iyer_cybersecurity_analyst.docx"
    extracted = extract_resume(path.name, path.read_bytes())
    result = analyze_resume(
        extracted.text, filename=path.name, source_type=extracted.source_type,
        dictionary=dictionary, roles=roles,
    )
    assert result.skill_count > 0
    assert result.score_for("cybersecurity-analyst") is not None
    assert result.score_for("cybersecurity-analyst").coverage > 0


def test_reports_are_generated():
    dictionary, roles = load_resources(DATA)
    text = "Python SQL Pandas Statistics Data Analysis Excel Power BI"
    result = analyze_resume(text, filename="demo.txt", source_type="TEXT", dictionary=dictionary, roles=roles)
    assert "Resume Analysis Report" in build_markdown_report(result)
    assert '"role_ranking"' in build_json_report(result)
    assert "overall_match" in build_csv_report(result)
    assert "learning_roadmap" in build_json_report(result)


def test_roadmaps_present_for_all_roles():
    payload = __import__("json").loads((DATA / "roles.json").read_text(encoding="utf-8"))
    assert all(role.get("learning_roadmap") for role in payload["roles"])


def test_overall_match_uses_weighted_skill_coverage():
    dictionary, roles = load_resources(DATA)
    result = analyze_resume(
        "Python SQL Pandas Statistics Data Analysis Excel Power BI",
        filename="demo.txt", source_type="TEXT", dictionary=dictionary, roles=roles,
    )
    for score in result.role_scores:
        assert score.overall == score.coverage


def test_full_skill_coverage_scores_100_even_with_extra_resume_skills():
    dictionary, roles = load_resources(DATA)
    role = next(role for role in roles if role.id == "data-analyst")
    text = " ".join(requirement.skill for requirement in role.requirements)
    text += " Project Management"

    result = analyze_resume(
        text, filename="demo.txt", source_type="TEXT", dictionary=dictionary, roles=roles,
    )
    score = result.score_for(role.id)

    assert score is not None
    assert not score.missing
    assert score.coverage == 100
    assert score.overall == 100


def test_role_without_any_exact_skill_matches_has_zero_similarity():
    dictionary, roles = load_resources(DATA)
    result = analyze_resume(
        "Project Management",
        filename="demo.txt", source_type="TEXT", dictionary=dictionary, roles=roles,
    )

    cloud_engineer = result.score_for("cloud-engineer")
    assert cloud_engineer is not None
    assert not cloud_engineer.matched
    assert cloud_engineer.overall == 0
    assert cloud_engineer.similarity == 0
