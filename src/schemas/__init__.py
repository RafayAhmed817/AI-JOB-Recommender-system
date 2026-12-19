"""Re-export the models so you can write `from src.schemas import Job`."""

from src.schemas.jobs import (
    Job,
    JobRanking,
    JobSearchRequest,
    JobSearchResponse,
    PipelineResult,
    RankedJob,
    RecommendRequest,
    RecommendedJob,
    Recommendations,
)
from src.schemas.resume import ResumeAnalysis, RoadmapStep, SkillGap

__all__ = [
    "Job", "JobRanking", "JobSearchRequest", "JobSearchResponse", "PipelineResult", "RankedJob",
    "RecommendRequest", "RecommendedJob", "Recommendations", "ResumeAnalysis", "RoadmapStep", "SkillGap",
]
