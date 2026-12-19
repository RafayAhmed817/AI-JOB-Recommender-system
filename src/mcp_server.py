"""
MCP server: lets an AI assistant (Claude Desktop, Claude Code, Cursor...) use
this project's job search and resume analysis as TOOLS.

Why keep it? Your app works without it. It's a bonus that lets you ask an
assistant "find me FastAPI jobs in Lahore" and have it call your Apify code.

Note: this uses the MCP Python SDK v2, where `FastMCP` was renamed to
`MCPServer` (`from mcp.server.mcpserver import MCPServer`). Tutorials written
for v1 still show `from mcp.server.fastmcp import FastMCP`.

Run (stdio transport, which is what desktop assistants use):
    uv run python -m src.mcp_server

Register with Claude Code from the project root:
    claude mcp add job-recommender -- uv run python -m src.mcp_server
"""

from mcp.server.mcpserver import MCPServer

from src.chains.analysis_chain import analyze_resume
from src.job_api import search_jobs
from src.resume_loader import extract_text_from_pdf
from src.schemas import Job, ResumeAnalysis

mcp = MCPServer("job-recommender")


@mcp.tool()
async def search_linkedin_jobs(keywords: list[str], location: str | None = None, max_jobs_per_site: int = 10) -> list[Job]:
    """Search LinkedIn for jobs matching the keywords (e.g. ["python developer", "fastapi"]).

    If location is not given, DEFAULT_LOCATION from the settings (Pakistan) is used."""
    by_site = await search_jobs(keywords, location, max_jobs_per_site)
    return by_site["linkedin"]


@mcp.tool()
async def analyze_resume_pdf(pdf_path: str) -> ResumeAnalysis:
    """Analyse a resume PDF on disk: summary, skill gaps, roadmap and job keywords."""
    return await analyze_resume(extract_text_from_pdf(pdf_path))


if __name__ == "__main__":
    mcp.run()  # stdio by default
