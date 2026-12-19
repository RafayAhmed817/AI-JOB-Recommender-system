"""
Pydantic models for jobs, search requests and recommendations.
"""


from pydantic import BaseModel, Field

from src.schemas.resume import ResumeAnalysis


# ---------- A job, normalised from any site ----------

class Job(BaseModel):
    """One job posting. Each Apify actor uses its own field names;
    src/job_api.py converts them into this single shape."""

    source: str  # the site it came from, e.g. "linkedin"
    title: str
    company: str | None = None
    location: str | None = None
    url: str | None = None
    posted_at: str | None = None
    description: str | None = None


# ---------- API request / response bodies ----------

class JobSearchRequest(BaseModel):
    keywords: list[str] = Field(min_length=1, examples=[["machine learning", "fastapi"]])
    location: str | None = Field(default=None, examples=["Lahore"])
    max_jobs_per_site: int | None = Field(default=None, ge=1, le=100)


class JobSearchResponse(BaseModel):
    keywords: list[str]
    jobs: list[Job]
    counts: dict[str, int]  # e.g. {"linkedin": 12}


class RecommendRequest(BaseModel):
    """Send the analysis from /upload-resume and the jobs from /search-jobs."""

    analysis: ResumeAnalysis
    jobs: list[Job]
    top_k: int = Field(default=10, ge=1, le=50)


# ---------- What the LLM returns when ranking ----------

class RankedJob(BaseModel):
    job_index: int = Field(description="The [index] number of the job in the list you were given")
    match_score: int = Field(ge=0, le=100, description="How well the candidate fits this job, 0-100")
    reason: str = Field(description="One or two sentences on why this job fits (or doesn't)")
    missing_skills: list[str] = Field(default_factory=list, description="Skills the job asks for that the candidate lacks")


class JobRanking(BaseModel):
    ranked_jobs: list[RankedJob] = Field(description="Best matching jobs, best first")
    overall_advice: str = Field(description="2-3 sentences of advice for applying to these jobs")


# ---------- Final output ----------

class RecommendedJob(Job):
    """A Job plus the LLM's score and reasoning."""

    match_score: int
    reason: str
    missing_skills: list[str] = []


class Recommendations(BaseModel):
    recommended_jobs: list[RecommendedJob]
    overall_advice: str


class PipelineResult(BaseModel):
    """Output of the one-shot /analyze-and-recommend endpoint."""

    analysis: ResumeAnalysis
    jobs_found: int
    recommendations: Recommendations