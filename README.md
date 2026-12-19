<div align="center">

# 💼 AI Job Recommender

**Upload your resume. Understand your strengths and gaps. Find the LinkedIn jobs that fit you best.**

![Python](https://img.shields.io/badge/Python-3.11+-3776AB?style=for-the-badge&logo=python&logoColor=white)
![LangChain](https://img.shields.io/badge/LangChain-1.x-1C3C3C?style=for-the-badge&logo=langchain&logoColor=white)
![Gemini](https://img.shields.io/badge/Google_Gemini-8E75B2?style=for-the-badge&logo=googlegemini&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white)

[Features](#-features) • [How it works](#-how-it-works) • [Quick start](#-quick-start) • [API](#-api) • [MCP server](#-mcp-server)

</div>

---

## ✨ Features

| | |
|---|---|
| 📄 **Resume summary** | Your profile, experience level and current skills, read from a PDF |
| 🧩 **Skill gaps** | What you are missing for your target roles, and why it matters |
| 🗺️ **Career roadmap** | Step-by-step phases with timeframes and concrete actions |
| 🎯 **Preparation strategy** | Practical tips for interviews and job hunting |
| 🔎 **LinkedIn job search** | Jobs found from keywords in your resume (default location: Pakistan 🇵🇰) |
| ⭐ **Smart ranking** | Each recommended job gets a 0-100 match score, a reason and the skills to improve |

## 🧠 How it works

```mermaid
flowchart TD
    A["📄 Resume PDF"] --> B["Extract text"]
    B --> C["Gemini analyses the resume"]
    C --> D["Summary, skill gaps, roadmap, preparation tips"]
    C --> E["Job keywords"]
    E --> F["LinkedIn jobs via Apify"]
    C --> G["Gemini ranks the jobs"]
    F --> G
    G --> H["⭐ Recommended jobs with match scores"]
```

When ranking, Gemini only returns job **numbers**, which Python maps back to the real listings.
This means the model can't invent a job or a link.

### LangChain ideas used

| Step | File | Concept |
|---|---|---|
| Read the PDF | [`src/resume_loader.py`](src/resume_loader.py) | `Document` objects |
| Analyse the resume | [`src/chains/analysis_chain.py`](src/chains/analysis_chain.py) | `prompt \| llm.with_structured_output(Model)` |
| Fetch jobs | [`src/job_api.py`](src/job_api.py) | `RunnableParallel`, `RunnableLambda` |
| Rank jobs | [`src/chains/ranking_chain.py`](src/chains/ranking_chain.py) | Structured output |
| Full pipeline | [`src/chains/pipeline.py`](src/chains/pipeline.py) | `RunnablePassthrough.assign` |

## 🚀 Quick start

**You need:** Python 3.11+, [uv](https://docs.astral.sh/uv/), a [Gemini API key](https://aistudio.google.com/apikey) and an [Apify token](https://console.apify.com/settings/integrations).

**1. Install** (run from the project folder)

```bash
uv sync
```

**2. Add your keys**

```bash
cp .env.example .env
```

Open `.env` and fill in `GOOGLE_API_KEY` and `APIFY_API_TOKEN`.

**3. Run** (two terminals)

```bash
uv run uvicorn src.api.main:app --reload    # backend
uv run streamlit run app.py                 # web page
```

Open **http://localhost:8501** and upload your resume. 🎉

<details>
<summary><b>Using pip instead of uv</b></summary>

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows
source .venv/bin/activate       # macOS / Linux
pip install -r src/requirements.txt
```

Then run the same commands without `uv run`.

</details>

<details>
<summary><b>All settings</b></summary>

| Variable | Required | Default | Purpose |
|---|---|---|---|
| `GOOGLE_API_KEY` | ✅ | | Gemini key |
| `APIFY_API_TOKEN` | ✅ | | Apify token |
| `GEMINI_MODEL` | | `gemini-3.8-flash` | Gemini model |
| `LINKEDIN_ACTOR_ID` | | `memo23/linkedin-jobs-scraper` | Apify LinkedIn scraper |
| `DEFAULT_LOCATION` | | `Pakistan` | Where to search |
| `MAX_JOBS_PER_SITE` | | `15` | Jobs per search |
| `MAX_KEYWORDS` | | `3` | Keywords per search |
| `API_BASE_URL` | | `http://localhost:8000` | Where the web page finds the backend |

</details>

> [!NOTE]
> Each search runs a paid Apify actor. Keep `MAX_JOBS_PER_SITE` small while testing.

## 🔌 API

Interactive docs are at **http://localhost:8000/docs** while the backend is running.

| Method | Path | Send | Get back |
|---|---|---|---|
| `POST` | `/upload-resume` | PDF file | Resume analysis |
| `POST` | `/search-jobs` | `{"keywords": ["python developer"], "location": "Lahore"}` | LinkedIn jobs |
| `POST` | `/recommend-jobs` | Analysis + jobs | Ranked jobs |
| `POST` | `/analyze-and-recommend` | PDF file | Everything in one call |
| `GET` | `/health` | | `{"status": "ok"}` |

## 🤖 MCP server

Use the job search from an AI assistant such as Claude Code. It provides two tools,
`search_linkedin_jobs` and `analyze_resume_pdf`:

```bash
claude mcp add job-recommender -- uv run python -m src.mcp_server
```

## 📁 Project structure

```text
├── app.py                  Streamlit web page
├── src/
│   ├── api/                FastAPI app and endpoints
│   ├── chains/             LangChain analysis, ranking and full pipeline
│   ├── schemas/            Pydantic models
│   ├── job_api.py          LinkedIn search through Apify
│   ├── resume_loader.py    PDF to text
│   ├── prompts.py          Prompts sent to Gemini
│   ├── llm.py              Gemini setup
│   ├── config.py           Settings from .env
│   └── mcp_server.py       Tools for AI assistants
└── tests/                  Tests that need no API keys
```

## 🧪 Tests

```bash
uv run pytest
```

Gemini and Apify are replaced with fakes, so tests are free and need no keys.

---

<div align="center">

Built with LangChain, Gemini, FastAPI and Streamlit.

**If you find this useful, please give it a ⭐**

</div>
