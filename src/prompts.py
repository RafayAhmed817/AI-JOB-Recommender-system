"""
All prompt templates in one file, so you can tweak wording without touching
chain logic.

ChatPromptTemplate.from_messages takes (role, text) pairs. `{curly}` parts
are variables filled in when the chain runs.
"""

from langchain_core.prompts import ChatPromptTemplate

# ---- 1. Resume -> analysis (summary, skill gaps, roadmap, keywords) ----
RESUME_ANALYSIS_PROMPT = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            "You are an experienced technical recruiter and career coach. "
            "Analyse the candidate's resume honestly and specifically. "
            "Base every statement on the resume text; do not invent experience. "
            "Job keywords must be short phrases a person would type into LinkedIn search.",
        ),
        ("human", "Here is the resume:\n\n{resume_text}"),
    ]
)

# ---- 2. Resume analysis + jobs -> ranked recommendations ----
JOB_RANKING_PROMPT = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            "You are a career advisor matching a candidate to job postings. "
            "Score each job 0-100 for fit using the candidaSte's skills, experience level and keywords. "
            "Only use job indexes that appear in the list. Return at most {top_k} jobs, best first.",
        ),
        (
            "human",
            "CANDIDATE\n"
            "Summary: {summary}\n"
            "Experience level: {experience_level}\n"
            "Skills: {skills}\n"
            "Target keywords: {keywords}\n\n"
            "JOBS\n{jobs_text}",
        ),
    ]
)
