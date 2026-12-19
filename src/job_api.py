"""
Step 2 of the diagram: Job keywords -> LinkedIn jobs (via Apify).

How Apify works in 3 lines:
  1. An "actor" is a ready-made scraper hosted on Apify (e.g. a LinkedIn jobs scraper).
  2. We start it with some JSON input and wait for it to finish (`actor.call`).
  3. Its results are stored in a "dataset", which we download (`dataset.list_items`).

Every actor has its OWN input format and output field names. That is why each
site has:
  - a `build_*_input()` function  -> change it if you switch actor
  - `normalize_job()`             -> maps any actor's fields onto our `Job` model

LangChain part: `build_job_fetcher()` returns a `RunnableParallel`. It has
one branch per site. Today that is only LinkedIn; a new site would be one more branch.
"""

import logging
from typing import Any

from apify_client import ApifyClientAsync
from langchain_core.runnables import RunnableLambda, RunnableParallel

from src.config import get_settings
from src.schemas import Job

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Actor inputs. Check the "Input" tab of the actor on apify.com if you change actors.
# ---------------------------------------------------------------------------

def build_linkedin_input(keywords: list[str], location: str, max_items: int) -> dict:
    # memo23/linkedin-jobs-scraper accepts several keywords in one run.
    return {"keywords": keywords, "location": location, "maxItems": max_items}


# ---------------------------------------------------------------------------
# Normalising: different actors, different field names -> one Job model
# ---------------------------------------------------------------------------

def _first(item: dict, *keys: str) -> Any:
    """Return the first non-empty value among `keys`."""
    for key in keys:
        value = item.get(key)
        if value:
            return value
    return None


def normalize_job(item: dict, source: str) -> Job | None:
    title = _first(item, "title", "jobTitle", "positionName", "job_title")
    if not title:
        return None  # skip rows with no title (ads, errors, empty rows)

    company = _first(item, "company", "companyName", "company_name")
    if isinstance(company, dict):  # some actors return {"name": ...}
        company = company.get("name")

    location = _first(item, "location", "jobLocation", "place")
    if isinstance(location, list):
        location = ", ".join(map(str, location))

    description = _first(item, "description", "descriptionText", "jobDescription", "job_description")

    return Job(
        source=source,
        title=str(title),
        company=str(company) if company else None,
        location=str(location) if location else None,
        url=_first(item, "jobUrl", "url", "link", "applyUrl", "platform_url", "official_url"),
        posted_at=str(_first(item, "postedAt", "posted_date", "postedTimeAgo", "publishedAt") or "") or None,
        description=str(description)[:2000] if description else None,
    )


# ---------------------------------------------------------------------------
# Running an actor
# ---------------------------------------------------------------------------

def _client() -> ApifyClientAsync:
    token = get_settings().apify_api_token
    if not token:
        raise RuntimeError("APIFY_API_TOKEN is not set. Add it to your .env file.")
    return ApifyClientAsync(token)


async def run_actor(actor_id: str, run_input: dict, max_items: int) -> list[dict]:
    """Start an Apify actor, wait for it, return its dataset rows as dicts."""
    client = _client()
    logger.info("Running Apify actor %s with input %s", actor_id, run_input)
    run = await client.actor(actor_id).call(run_input=run_input, max_items=max_items)
    if run is None:
        return []
    page = await client.dataset(run.default_dataset_id).list_items(limit=max_items, clean=True)
    return list(page.items)


# ---------------------------------------------------------------------------
# One async function per site. Errors are caught and logged, so a failed scrape
# returns an empty list instead of crashing the app.
# ---------------------------------------------------------------------------

async def fetch_linkedin_jobs(keywords: list[str], location: str, max_items: int) -> list[Job]:
    settings = get_settings()
    try:
        items = await run_actor(settings.linkedin_actor_id, build_linkedin_input(keywords, location, max_items), max_items)
    except Exception:
        logger.exception("LinkedIn fetch failed")
        return []
    return [job for item in items if (job := normalize_job(item, "linkedin"))]


def dedupe_jobs(jobs: list[Job]) -> list[Job]:
    """The same job can appear for two keywords; keep the first copy."""
    seen: set[tuple] = set()
    unique = []
    for job in jobs:
        key = (job.url,) if job.url else (job.title.lower(), (job.company or "").lower())
        if key not in seen:
            seen.add(key)
            unique.append(job)
    return unique


# ---------------------------------------------------------------------------
# LangChain: one RunnableParallel branch per site
# ---------------------------------------------------------------------------

def _sync_not_supported(_):
    raise NotImplementedError("The job fetcher is async only: use `await fetcher.ainvoke(...)`.")


def build_job_fetcher() -> RunnableParallel:
    """
    Input:  {"keywords": [...], "location": "...", "max_items": 15}
    Output: {"linkedin": [Job, ...]}

    RunnableParallel gives the SAME input to every branch and runs the branches
    concurrently when you call `ainvoke`. With one branch there is nothing to run
    in parallel, but it still gives us the {site: jobs} dict the app expects.
    RunnableLambda turns our async function into a Runnable.
    """
    return RunnableParallel(
        linkedin=RunnableLambda(_sync_not_supported, afunc=lambda x: fetch_linkedin_jobs(x["keywords"], x["location"], x["max_items"])),
    )


async def search_jobs(keywords: list[str], location: str | None = None, max_jobs_per_site: int | None = None) -> dict[str, list[Job]]:
    """Main entry point used by the API, the pipeline and the MCP server."""
    settings = get_settings()
    keywords = [k.strip() for k in keywords if k.strip()][: settings.max_keywords]
    if not keywords:
        return {"linkedin": []}
    result = await build_job_fetcher().ainvoke(
        {
            "keywords": keywords,
            "location": location or settings.default_location,
            "max_items": max_jobs_per_site or settings.max_jobs_per_site,
        }
    )
    return {site: dedupe_jobs(jobs) for site, jobs in result.items()}
