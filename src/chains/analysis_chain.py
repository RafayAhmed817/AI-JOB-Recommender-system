"""
Chain 1: resume text -> ResumeAnalysis.

This is the classic LCEL (LangChain Expression Language) pattern:

    prompt | llm.with_structured_output(Model)

The `|` pipe sends the output of the left side into the right side.
  - prompt turns {"resume_text": "..."} into chat messages
  - the structured LLM returns a ResumeAnalysis object (not plain text)
"""

from langchain_core.runnables import Runnable

from src.llm import get_llm
from src.prompts import RESUME_ANALYSIS_PROMPT
from src.schemas import ResumeAnalysis


def build_analysis_chain() -> Runnable:
    structured_llm = get_llm().with_structured_output(ResumeAnalysis)
    return RESUME_ANALYSIS_PROMPT | structured_llm


async def analyze_resume(resume_text: str) -> ResumeAnalysis:
    """Async helper used by FastAPI. `ainvoke` = async version of `invoke`."""
    chain = build_analysis_chain()
    return await chain.ainvoke({"resume_text": resume_text})
