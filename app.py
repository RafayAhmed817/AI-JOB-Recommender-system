"""
Streamlit UI (the front end, like in the video).

This file does NOT call LangChain directly. It talks to the FastAPI backend
over HTTP, the same way a real web or mobile app would. Two terminals:

    uv run uvicorn src.api.main:app --reload     # backend on :8000
    uv run streamlit run app.py                  # UI on :8501

st.session_state keeps results between button clicks (Streamlit reruns the
whole script on every interaction).
"""

import httpx
import streamlit as st

from src.config import get_settings

API = get_settings().api_base_url
TIMEOUT = httpx.Timeout(600.0)  # Apify scrapes can take a few minutes

st.set_page_config(page_title="AI Job Recommender", page_icon="💼", layout="wide")
st.title("💼 AI Job Recommender")
st.caption("Upload your resume. Gemini analyses it, Apify finds LinkedIn jobs, and Gemini ranks them for you.")

# ---------- Step 1: upload + analyse ----------
uploaded = st.file_uploader("Upload your resume (PDF)", type=["pdf"])

if uploaded and st.button("Analyse resume", type="primary"):
    with st.spinner("Reading your resume with Gemini..."):
        resp = httpx.post(
            f"{API}/upload-resume",
            files={"file": (uploaded.name, uploaded.getvalue(), "application/pdf")},
            timeout=TIMEOUT,
        )
    if resp.is_success:
        st.session_state["analysis"] = resp.json()
        st.session_state.pop("jobs", None)
        st.session_state.pop("recs", None)
    else:
        st.error(f"Error {resp.status_code}: {resp.text}")

analysis = st.session_state.get("analysis")
if analysis:
    st.header("📄 Resume summary")
    st.write(analysis["summary"])
    st.markdown(f"**Experience level:** {analysis['experience_level']}")
    st.markdown("**Skills:** " + ", ".join(analysis["current_skills"]))

    col1, col2 = st.columns(2)
    with col1:
        st.subheader("🧩 Skill gaps and missing areas")
        for gap in analysis["skill_gaps"]:
            st.markdown(f"- **{gap['skill']}**: {gap['why_it_matters']}")
    with col2:
        st.subheader("🗺️ Future roadmap")
        for step in analysis["roadmap"]:
            with st.expander(f"{step['timeframe']}: {step['phase']}"):
                for action in step["actions"]:
                    st.markdown(f"- {action}")

    st.subheader("🎯 Preparation strategy")
    for tip in analysis["preparation_strategy"]:
        st.markdown(f"- {tip}")

    # ---------- Step 2: search jobs ----------
    st.header("🔎 Find jobs")
    keywords = st.multiselect("Job keywords (from Gemini, edit as you like)", analysis["job_keywords"], default=analysis["job_keywords"][:3], accept_new_options=True)
    location = st.text_input("Location", value=get_settings().default_location)

    if st.button("Search LinkedIn") and keywords:
        with st.spinner("Running Apify scrapers (this can take 1-3 minutes)..."):
            resp = httpx.post(f"{API}/search-jobs", json={"keywords": keywords, "location": location}, timeout=TIMEOUT)
        if resp.is_success:
            st.session_state["jobs"] = resp.json()
            st.session_state.pop("recs", None)
        else:
            st.error(f"Error {resp.status_code}: {resp.text}")

    jobs = st.session_state.get("jobs")
    if jobs:
        st.success(f"Found {len(jobs['jobs'])} jobs: " + ", ".join(f"{k}: {v}" for k, v in jobs["counts"].items()))

        # ---------- Step 3: rank ----------
        if st.button("Recommend the best jobs for me", type="primary"):
            with st.spinner("Gemini is ranking the jobs..."):
                resp = httpx.post(
                    f"{API}/recommend-jobs",
                    json={"analysis": analysis, "jobs": jobs["jobs"], "top_k": 10},
                    timeout=TIMEOUT,
                )
            if resp.is_success:
                st.session_state["recs"] = resp.json()
            else:
                st.error(f"Error {resp.status_code}: {resp.text}")

    recs = st.session_state.get("recs")
    if recs:
        st.header("⭐ Recommended jobs")
        st.info(recs["overall_advice"])
        for job in recs["recommended_jobs"]:
            title = f"{job['match_score']}% · {job['title']} at {job.get('company') or '?'} ({job['source']})"
            with st.expander(title):
                st.write(job["reason"])
                if job.get("location"):
                    st.markdown(f"📍 {job['location']}")
                if job.get("missing_skills"):
                    st.markdown("**To improve your chances:** " + ", ".join(job["missing_skills"]))
                if job.get("url"):
                    st.link_button("Open job", job["url"])


