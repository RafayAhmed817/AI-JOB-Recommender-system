"""
Chain 3: (resume analysis + jobs) -> ranked Recommendations.

The LLM never sees full job objects. We number the jobs [0], [1], ... in the
prompt, the LLM answers with those numbers (JobRanking), and we map them
back to the real Job objects in Python. This keeps prompts small and stops the
LLM from inventing jobs or URLs.
"""

from langchain_core.runnables import Runnable, RunnableLambda

from src.llm import get_llm
from src.prompts import JOB_RANKING_PROMPT
from src.schemas import Job, JobRanking, Recommendations, RecommendedJob, ResumeAnalysis

DESCRIPTION_CHARS = 400  # trim long descriptions to save tokens


def format_jobs_for_prompt(jobs: list[Job]) -> str:
    lines = []
    for i, job in enumerate(jobs):
        desc = (job.description or "")[:DESCRIPTION_CHARS].replace("\n", " ")
        lines.append(f"[{i}] {job.title} | {job.company or '?'} | {job.location or '?'} | {job.source}\n    {desc}")
    return "\n".join(lines)


def build_prompt_inputs(data: dict) -> dict:
    """Turn our Python objects into the plain strings the prompt expects."""
    analysis: ResumeAnalysis = data["analysis"]
    return {
        "summary": analysis.summary,
        "experience_level": analysis.experience_level,
        "skills": ", ".join(analysis.current_skills),
        "keywords": ", ".join(analysis.job_keywords),
        "jobs_text": format_jobs_for_prompt(data["jobs"]),
        "top_k": data.get("top_k", 10),
    }


def build_ranking_chain() -> Runnable:
    """RunnableLambda wraps a normal Python function so it can sit in an LCEL pipe."""
    return RunnableLambda(build_prompt_inputs) | JOB_RANKING_PROMPT | get_llm().with_structured_output(JobRanking)


def merge_ranking_with_jobs(ranking: JobRanking, jobs: list[Job], top_k: int) -> Recommendations:
    recommended: list[RecommendedJob] = []
    seen: set[int] = set()
    for item in ranking.ranked_jobs:
        # Ignore bad or duplicate indexes the LLM might return.
        if item.job_index in seen or not 0 <= item.job_index < len(jobs):
            continue
        seen.add(item.job_index)
        recommended.append(
            RecommendedJob(
                **jobs[item.job_index].model_dump(),
                match_score=item.match_score,
                reason=item.reason,
                missing_skills=item.missing_skills,
            )
        )
    recommended.sort(key=lambda j: j.match_score, reverse=True)
    return Recommendations(recommended_jobs=recommended[:top_k], overall_advice=ranking.overall_advice)


async def recommend_jobs(analysis: ResumeAnalysis, jobs: list[Job], top_k: int = 10) -> Recommendations:
    if not jobs:
        return Recommendations(recommended_jobs=[], overall_advice="No jobs were found to rank. Try other keywords or a wider location.")
    ranking: JobRanking = await build_ranking_chain().ainvoke({"analysis": analysis, "jobs": jobs, "top_k": top_k})
    return merge_ranking_with_jobs(ranking, jobs, top_k)
