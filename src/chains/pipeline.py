"""
The whole diagram as ONE LangChain pipeline:

    resume text
        -> analysis   (Chain 1: Gemini -> ResumeAnalysis)
        -> jobs       (LinkedIn via Apify)
        -> ranking    (Chain 3: Gemini ranks the jobs)

`RunnablePassthrough.assign(name=...)` keeps everything already in the dict
and ADDS a new key. So the data grows step by step:

    {"resume_text"}
    -> {"resume_text", "analysis"}
    -> {"resume_text", "analysis", "jobs"}
    -> {"resume_text", "analysis", "jobs", "recommendations"}

Read this file after analysis_chain.py, job_api.py and ranking_chain.py.
"""

from langchain_core.runnables import Runnable, RunnableLambda, RunnablePassthrough

from src.chains.analysis_chain import build_analysis_chain
from src.chains.ranking_chain import recommend_jobs
from src.job_api import search_jobs
from src.schemas import PipelineResult


async def _fetch_jobs(data: dict) -> list:
    by_site = await search_jobs(data["analysis"].job_keywords, data.get("location"))
    return by_site["linkedin"]


async def _rank(data: dict):
    return await recommend_jobs(data["analysis"], data["jobs"], data.get("top_k", 10))


def _sync_not_supported(_):
    raise NotImplementedError("This pipeline is async only: use `await pipeline.ainvoke(...)`.")


def build_pipeline() -> Runnable:
    return (
        RunnablePassthrough.assign(analysis=build_analysis_chain())
        | RunnablePassthrough.assign(jobs=RunnableLambda(_sync_not_supported, afunc=_fetch_jobs))
        | RunnablePassthrough.assign(recommendations=RunnableLambda(_sync_not_supported, afunc=_rank))
    )


async def run_pipeline(resume_text: str, location: str | None = None, top_k: int = 10) -> PipelineResult:
    out = await build_pipeline().ainvoke({"resume_text": resume_text, "location": location, "top_k": top_k})
    return PipelineResult(analysis=out["analysis"], jobs_found=len(out["jobs"]), recommendations=out["recommendations"])
