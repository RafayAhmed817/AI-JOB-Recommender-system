# CLAUDE.md

Guidance for Claude Code when working in this repository.

## About this project and the developer

AI job recommender: the user uploads a resume PDF, Gemini analyses it, Apify actors
scrape matching jobs from LinkedIn, and Gemini ranks the jobs.

**The developer is learning LangChain.** When you write or change code:
- Explain *why* in short comments, especially around LangChain concepts (LCEL `|`, Runnables,
  `with_structured_output`, `RunnableParallel`, `RunnablePassthrough.assign`).
- Prefer clear, beginner-readable code over clever one-liners.
- After a change, summarise what you did and which LangChain idea it used.
- Don't silently swap LangChain for raw SDK calls (e.g. `google-genai` directly). The LangChain
  version is the point of the project.

## Architecture (data flow)

```
Resume PDF
  └─ src/resume_loader.py          pypdf -> LangChain Documents -> text
       └─ src/chains/analysis_chain.py   prompt | Gemini.with_structured_output(ResumeAnalysis)
            ├─ summary, skill_gaps, roadmap, preparation_strategy   (shown to user)
            └─ job_keywords
                 └─ src/job_api.py       RunnableParallel(linkedin=...)  via an Apify actor
                      └─ list[Job] (normalised)
                           └─ src/chains/ranking_chain.py   Gemini.with_structured_output(JobRanking)
                                └─ Recommendations (jobs + match_score + reason)

src/chains/pipeline.py chains all of the above with RunnablePassthrough.assign.
```

Front ends on top of the same code:
- `src/api/` FastAPI backend (the main interface).
- `app.py` Streamlit UI. It calls the FastAPI backend over HTTP and never imports chains directly.
- `src/mcp_server.py` MCP server exposing job search and resume analysis as tools.

## Project layout

```
app.py                     Streamlit UI (calls the API)
pyproject.toml             Dependencies (uv). src/requirements.txt mirrors it for pip users.
.env.example               Copy to .env
src/
  config.py                Settings from .env (pydantic-settings), get_settings()
  llm.py                   get_llm(): the ONLY place ChatGoogleGenerativeAI is created
  prompts.py               All ChatPromptTemplates
  resume_loader.py         PDF -> text
  job_api.py               Apify actor calls, input builders, normalize_job(), RunnableParallel fetcher
  mcp_server.py            MCP tools (mcp SDK v2, MCPServer)
  schemas/
    resume.py              ResumeAnalysis, SkillGap, RoadmapStep
    jobs.py                Job, JobSearchRequest/Response, RecommendRequest, JobRanking, Recommendations
  chains/
    analysis_chain.py      resume text -> ResumeAnalysis
    ranking_chain.py       analysis + jobs -> Recommendations
    pipeline.py            full end-to-end LCEL pipeline
  api/
    main.py                FastAPI app, /health
    routes.py              /upload-resume, /search-jobs, /recommend-jobs, /analyze-and-recommend
tests/test_app.py          Runs with fakes; needs no API keys
```

## Commands

```bash
uv sync                                         # install everything (creates .venv)
cp .env.example .env                            # then fill in keys
uv run uvicorn src.api.main:app --reload        # API on http://localhost:8000 (docs at /docs)
uv run streamlit run app.py                     # UI on http://localhost:8501 (API must be running)
uv run python -m src.mcp_server                 # MCP server over stdio
uv run pytest                                   # tests (no keys or credits needed)
```

Always run commands from the project root so `src.` imports resolve.

## Environment variables

| Variable | Required | Purpose |
|---|---|---|
| `GOOGLE_API_KEY` (or `GEMINI_API_KEY`) | yes | Gemini key from Google AI Studio |
| `GEMINI_MODEL` | no | Default `gemini-3.8-flash` |
| `APIFY_API_TOKEN` | yes | Apify token |
| `LINKEDIN_ACTOR_ID` | no | Default `memo23/linkedin-jobs-scraper` |
| `DEFAULT_LOCATION` | no | Default `Pakistan` |
| `MAX_JOBS_PER_SITE` | no | Default 15 |
| `MAX_KEYWORDS` | no | Max keywords searched (each costs Apify credits), default 3 |
| `API_BASE_URL` | no | Where Streamlit finds the API, default `http://localhost:8000` |

Never hardcode keys, never print them, never commit `.env`.

## Conventions

- **Pydantic models are the single source of truth.** The same model is used for
  `with_structured_output(...)` and as the FastAPI `response_model`. Add a field in `src/schemas/`
  once; don't define parallel dicts. `Field(description=...)` text is sent to the LLM, so write it
  as an instruction.
- **Async everywhere in the request path.** FastAPI handlers are `async def`, chains are called
  with `await chain.ainvoke(...)`. Never call `.invoke()` inside an async handler.
- **Prompts live in `src/prompts.py`**, built with `ChatPromptTemplate.from_messages`.
- **Create the LLM only via `get_llm()`** in `src/llm.py`.
- **Apify actors differ per actor.** If you change `LINKEDIN_ACTOR_ID`, update
  `build_linkedin_input` in `src/job_api.py` to match that actor's input
  tab on apify.com, and extend the key lists in `normalize_job()` if its output field names differ.
- **A failed scrape must not crash the app.** Site fetchers catch errors, log them and return `[]`.
- **The ranking LLM returns job indexes, not job data.** Map indexes back in Python
  (`merge_ranking_with_jobs`) and ignore invalid ones. Never let the LLM produce URLs.
- **Tests must not hit real APIs.** Use `monkeypatch` to replace `search_jobs`, `recommend_jobs`,
  `build_analysis_chain`, etc. Add a test for every new endpoint.
- Type hints on all functions; Python 3.11+ syntax (`str | None`, `list[str]`).

## Library versions and gotchas (checked December 2026)

- LangChain 1.x: import building blocks from `langchain_core` (`langchain_core.prompts`,
  `langchain_core.runnables`, `langchain_core.documents`). Gemini comes from
  `langchain_google_genai.ChatGoogleGenerativeAI`.
- `langchain-community` is being sunset, so we do **not** depend on it (no `PyPDFLoader`);
  `resume_loader.py` uses `pypdf` and returns `langchain_core.documents.Document`s.
- Gemini `with_structured_output` defaults to `method="json_schema"` (native structured output).
  Don't combine it with other tools in the same call.
- `apify-client` v3: `await client.actor(id).call(run_input=...)` returns a `Run` model; read the
  dataset with `client.dataset(run.default_dataset_id).list_items()` and use `.items`.
- `mcp` SDK v2: `FastMCP` is now `MCPServer` (`from mcp.server.mcpserver import MCPServer`).
  Old tutorials using `mcp.server.fastmcp` won't work.
- Gemini model names change often; check https://ai.google.dev/gemini-api/docs/models before
  changing `GEMINI_MODEL`.

## Ideas for next steps (ask before starting large ones)

- Cache Apify results per keyword set (e.g. a JSON file or SQLite) to save credits while developing.
- Stream analysis output to the UI with `astream`.
- Add LangSmith tracing (`LANGSMITH_TRACING=true`) to see each chain step.
- Store past analyses per user.
