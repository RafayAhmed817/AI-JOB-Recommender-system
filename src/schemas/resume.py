"""
Pydantic models for the resume analysis.

These classes do double duty, which is a key LangChain + FastAPI idea:
  1. LangChain: `llm.with_structured_output(ResumeAnalysis)` makes Gemini
     return exactly this shape (no manual JSON parsing).
  2. FastAPI: the same class is used as the response model, so the API docs
     at /docs show these fields automatically.

The `description=` text on each Field is sent to the LLM as part of the JSON
schema, so write it like an instruction.
"""
from pydantic import BaseModel, Field


class SkillGap(BaseModel):
    skill: str = Field(description="A skill or area the candidate is missing or weak in")
    why_it_matters: str = Field(description="One sentence on why employers want this skill")


class RoadmapStep(BaseModel):
    phase: str = Field(description="Short name for this phase, e.g. 'Strengthen ML fundamentals'")
    timeframe: str = Field(description="Rough duration, e.g. 'Weeks 1-4'")
    actions: list[str] = Field(description="Concrete things to do: courses, projects, certifications")


class ResumeAnalysis(BaseModel):
    """Everything the LLM extracts from the resume (the red arrows in the diagram)."""

    candidate_name: str | None = Field(default=None, description="Candidate's name if present on the resume")
    summary: str = Field(description="A 3-5 sentence professional summary of the resume")
    experience_level: str = Field(description="One of: student, entry, junior, mid, senior, lead")
    current_skills: list[str] = Field(description="Technical and soft skills the candidate already shows")
    skill_gaps: list[SkillGap] = Field(description="Skill gaps and missing areas for the candidate's target roles")
    roadmap: list[RoadmapStep] = Field(description="Future roadmap, 3-5 ordered phases")
    preparation_strategy: list[str] = Field(description="Interview and job-search preparation tips")
    job_keywords: list[str] = Field(
        description=(
            "3-5 short job-search keywords for job boards, most relevant first, "
            "e.g. 'machine learning engineer', 'python developer', 'fastapi'"
        )
    )
