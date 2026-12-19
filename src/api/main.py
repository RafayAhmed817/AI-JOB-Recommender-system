"""
FastAPI application entry point.

Run it from the project root:
    uv run uvicorn src.api.main:app --reload
Then open http://localhost:8000/docs to try every endpoint in the browser.
"""

import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from src.api.routes import router

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")

app = FastAPI(
    title="Job Recommender API",
    description="Resume analysis with Gemini + LangChain, jobs from LinkedIn via Apify.",
    version="0.1.0",
)

# Allow a browser frontend (e.g. a React app later) to call this API.
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

app.include_router(router)


@app.get("/health")
async def health():
    return {"status": "ok"}
