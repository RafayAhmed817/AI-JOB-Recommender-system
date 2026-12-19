# What changed compared to your layout

| Your file | What happens to it | Why |
|---|---|---|
| `app.py` | **Kept**, now the Streamlit UI (like the video). It calls the FastAPI backend over HTTP. | Keeps the UI separate from the AI logic, so FastAPI is the real "engine" and any front end can use it. |
| `pyproject.toml` | **Kept**, filled with dependencies. | `uv sync` installs everything. |
| `.python-version` | **Kept** (3.12). Any 3.11+ works. | |
| `.gitignore` | **Kept**, adds `.env` and `uploads/`. | Never commit keys or resumes. |
| `README.md` | **Kept**, filled in. | |
| `src/__init__.py` | **Kept**. | Makes `src` a package so `from src... import` works. |
| `src/job_api.py` | **Kept**, now the Apify LinkedIn fetcher with `RunnableParallel`. | Same job as you planned: keywords in, jobs out. |
| `src/mcp_server.py` | **Kept**, exposes job search and resume analysis as MCP tools. | Optional extra: lets Claude Code/Desktop call your tools. The app works without it. |
| `src/requirements.txt` | **Kept**, mirrors `pyproject.toml`. | For people who use pip instead of uv. |
| `src/claude.md` | **Moved** to `CLAUDE.md` in the project root. | Claude Code reads `CLAUDE.md` from the root of the folder you open. Delete the one in `src/`. |

## New files

| New file | Purpose |
|---|---|
| `.env.example` | Template for your keys. Copy to `.env`. |
| `src/config.py` | Reads `.env` once (pydantic-settings). |
| `src/llm.py` | Creates the Gemini model in one place. |
| `src/prompts.py` | All prompt templates. |
| `src/resume_loader.py` | "Extract resume data" box: PDF to text. |
| `src/schemas/` | Pydantic models used by BOTH LangChain structured output and FastAPI. |
| `src/chains/analysis_chain.py` | The "LLM" box: summary, skill gaps, roadmap, keywords. |
| `src/chains/ranking_chain.py` | Last step: Gemini ranks the fetched jobs. |
| `src/chains/pipeline.py` | The whole diagram as one LCEL chain. |
| `src/api/main.py`, `src/api/routes.py` | FastAPI app and endpoints. |
| `tests/test_app.py` | 10 tests that run with fakes (no keys, no Apify credits). |

## One thing added to your diagram

Your diagram stops at the fetched jobs. I added the last step you described:
**keywords + jobs go back to the LLM, which scores each job 0-100 with a reason and the skills you're missing.**
