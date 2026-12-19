"""
Tests that run WITHOUT any API keys or credits: Gemini and Apify are replaced
with fakes using pytest's `monkeypatch`.

Run: uv run pytest
"""

from fastapi.testclient import TestClient

from src import job_api
from src.api import routes
from src.api.main import app
from src.chains.ranking_chain import merge_ranking_with_jobs
from src.schemas import Job, JobRanking, RankedJob, Recommendations, ResumeAnalysis

client = TestClient(app)

FAKE_ANALYSIS = ResumeAnalysis(
    summary="Python developer with ML projects.",
    experience_level="junior",
    current_skills=["python", "pandas"],
    skill_gaps=[],
    roadmap=[],
    preparation_strategy=["Practise system design"],
    job_keywords=["machine learning", "fastapi"],
)
JOBS = [
    Job(source="linkedin", title="ML Engineer", company="A", url="https://x/1"),
    Job(source="linkedin", title="Backend Dev", company="B", url="https://x/2"),
]


def test_health():
    assert client.get("/health").json() == {"status": "ok"}


def test_normalize_different_field_names():
    li = job_api.normalize_job({"title": "ML Engineer", "company": "A", "jobUrl": "https://l/1"}, "linkedin")
    other = job_api.normalize_job({"title": "Data Scientist", "company_name": "B", "platform_url": "https://l/2"}, "linkedin")
    assert li.company == "A" and li.url == "https://l/1"
    assert other.company == "B" and other.url == "https://l/2"
    assert job_api.normalize_job({"foo": "bar"}, "linkedin") is None


def test_dedupe():
    assert len(job_api.dedupe_jobs([JOBS[0], JOBS[0], JOBS[1]])) == 2


def test_merge_ranking_ignores_bad_indexes():
    ranking = JobRanking(
        ranked_jobs=[
            RankedJob(job_index=1, match_score=60, reason="ok"),
            RankedJob(job_index=0, match_score=90, reason="great"),
            RankedJob(job_index=99, match_score=100, reason="invented"),
        ],
        overall_advice="Apply!",
    )
    recs = merge_ranking_with_jobs(ranking, JOBS, top_k=5)
    assert [j.title for j in recs.recommended_jobs] == ["ML Engineer", "Backend Dev"]


async def test_job_fetcher(monkeypatch):
    async def fake_linkedin(keywords, location, max_items):
        return [JOBS[0]]

    monkeypatch.setattr(job_api, "fetch_linkedin_jobs", fake_linkedin)
    result = await job_api.search_jobs(["ml"], "Pakistan", 5)
    assert result == {"linkedin": [JOBS[0]]}


def test_search_jobs_endpoint(monkeypatch):
    async def fake_search(keywords, location=None, max_jobs_per_site=None):
        return {"linkedin": JOBS}

    monkeypatch.setattr(routes, "search_jobs", fake_search)
    body = client.post("/search-jobs", json={"keywords": ["ml"]}).json()
    assert body["counts"] == {"linkedin": 2}


def test_recommend_endpoint(monkeypatch):
    async def fake_recommend(analysis, jobs, top_k):
        return Recommendations(recommended_jobs=[], overall_advice="ok")

    monkeypatch.setattr(routes, "recommend_jobs", fake_recommend)
    resp = client.post("/recommend-jobs", json={"analysis": FAKE_ANALYSIS.model_dump(), "jobs": [j.model_dump() for j in JOBS]})
    assert resp.status_code == 200


def test_upload_rejects_non_pdf():
    resp = client.post("/upload-resume", files={"file": ("cv.txt", b"hello", "text/plain")})
    assert resp.status_code == 400


def test_pdf_text_extraction():
    from pypdf import PdfWriter

    from src.resume_loader import extract_text_from_bytes

    # A blank PDF has no text, so we expect a friendly error.
    buf = __import__("io").BytesIO()
    writer = PdfWriter()
    writer.add_blank_page(width=200, height=200)
    writer.write(buf)
    try:
        extract_text_from_bytes(buf.getvalue())
        raise AssertionError("expected ValueError")
    except ValueError:
        pass


async def test_full_pipeline_with_fakes(monkeypatch):
    """Runs the whole LCEL pipeline with Gemini and Apify swapped for fakes."""
    from langchain_core.runnables import RunnableLambda

    from src.chains import pipeline

    async def fake_search(keywords, location=None, max_jobs_per_site=None):
        assert keywords == FAKE_ANALYSIS.job_keywords  # keywords flow from the analysis step
        return {"linkedin": JOBS}

    async def fake_recommend(analysis, jobs, top_k):
        return Recommendations(recommended_jobs=[], overall_advice=f"ranked {len(jobs)}")

    monkeypatch.setattr(pipeline, "build_analysis_chain", lambda: RunnableLambda(lambda _: FAKE_ANALYSIS))
    monkeypatch.setattr(pipeline, "search_jobs", fake_search)
    monkeypatch.setattr(pipeline, "recommend_jobs", fake_recommend)

    result = await pipeline.run_pipeline("some resume text")
    assert result.jobs_found == 2
    assert result.recommendations.overall_advice == "ranked 2"


async def test_default_location_is_pakistan(monkeypatch):
    """When no location is given, the search uses the default from config.py."""
    from src.config import Settings

    seen = {}

    async def fake_linkedin(keywords, location, max_items):
        seen["location"] = location
        return []

    # _env_file=None ignores your personal .env, so this checks the code's own default.
    monkeypatch.delenv("DEFAULT_LOCATION", raising=False)
    monkeypatch.setattr(job_api, "get_settings", lambda: Settings(_env_file=None))
    monkeypatch.setattr(job_api, "fetch_linkedin_jobs", fake_linkedin)
    await job_api.search_jobs(["ml"])
    assert seen["location"] == "Pakistan"
