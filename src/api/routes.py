"""
FastAPI endpoints. Each one maps to a box in the diagram, so you can test the
steps one by one at http://localhost:8000/docs.

  POST /upload-resume          Resume PDF  -> ResumeAnalysis (summary, gaps, roadmap, keywords)
  POST /search-jobs            keywords    -> LinkedIn jobs
  POST /recommend-jobs         analysis + jobs -> ranked recommendations
  POST /analyze-and-recommend  Resume PDF  -> everything at once (the full LCEL pipeline)

All handlers are `async def` and call the chains with `ainvoke`, so the server
stays responsive while waiting for Gemini or Apify.
"""

from fastapi import APIRouter, File, Form, HTTPException, UploadFile

from src.chains.analysis_chain import analyze_resume
from src.chains.pipeline import run_pipeline
from src.chains.ranking_chain import recommend_jobs
from src.job_api import search_jobs
from src.resume_loader import extract_text_from_bytes
from src.schemas import (
    JobSearchRequest,
    JobSearchResponse,
    PipelineResult,
    Recommendations,
    RecommendRequest,
    ResumeAnalysis,
)

router = APIRouter()

MAX_PDF_BYTES = 5 * 1024 * 1024  


@router.post("/upload-resume", response_model=ResumeAnalysis)
async def upload_resume(file: UploadFile = File(..., description="Resume as a PDF")):
    resume_text = await _read_resume(file)
    return await analyze_resume(resume_text)


async def _read_resume(file: UploadFile) -> str:
    """Validate the upload and return its text. Shared by two endpoints."""
    if not (file.filename or "").lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Please upload a PDF file.")
    data = await file.read()
    if len(data) > MAX_PDF_BYTES:
        raise HTTPException(status_code=413, detail="PDF is larger than 5 MB.")
    try:
        return extract_text_from_bytes(data)
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e)) from e




@router.post("/search-jobs", response_model=JobSearchResponse)
async def search_jobs_endpoint(body: JobSearchRequest):
    by_site = await search_jobs(body.keywords, body.location, body.max_jobs_per_site)
    jobs = by_site["linkedin"]
    return JobSearchResponse(keywords=body.keywords, jobs=jobs, counts={site: len(j) for site, j in by_site.items()})


@router.post("/recommend-jobs", response_model=Recommendations)
async def recommend_jobs_endpoint(body: RecommendRequest):
    return await recommend_jobs(body.analysis, body.jobs, body.top_k)


@router.post("/analyze-and-recommend", response_model=PipelineResult)
async def analyze_and_recommend(
    file: UploadFile = File(...),
    location: str | None = Form(default=None),
    top_k: int = Form(default=10),
):
    resume_text = await _read_resume(file)
    return await run_pipeline(resume_text, location=location, top_k=top_k)

