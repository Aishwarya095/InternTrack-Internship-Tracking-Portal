# InternTrack

[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-blue.svg)](https://www.python.org/)
[![LangGraph](https://img.shields.io/badge/Orchestration-LangGraph-purple.svg)](https://github.com/langchain-ai/langgraph)
[![Tests](https://img.shields.io/badge/pytest-105%20passed-brightgreen.svg)](./tests/)
[![License: MIT](https://img.shields.io/badge/License-MIT-gray.svg)](./LICENSE)

**Live Demo:** [interntrack-internship-tracking-portal.onrender.com](https://interntrack-internship-tracking-portal.onrender.com)

InternTrack is a full-stack university internship application, eligibility screening, and 12-credit tracking portal built with Python, SQLite3, and a LangGraph multi-agent workflow with human-in-the-loop coordinator approval.

![InternTrack Resume Builder & Live Portal](./docs/screenshots/resume_builder_demo.jpg)

---

## Core Architecture

```text
START ─▶ split ─┬─▶ worker_1 ─┐
                ├─▶ worker_2 ─┼─▶ fan_in ─▶ explain ─▶ human_gate (PAUSE) ─▶ commit ─▶ END
                ├─▶ worker_3 ─┤             (optional       ▲
                └─▶ worker_4 ─┘               LLM)     SqliteSaver
```

- **Parallel Preference Swarm (`aura/swarm_workflow.py`):** Evaluates 4 company preferences concurrently against live SQLite CGPA, backlog, and vacancy rules (`105.36 ms` observed end-to-end).
- **Fail-Closed Error Isolation:** Workers retry transient failures (up to 2 retries). Missing profiles or unresolved companies return `WORKER_ERROR` (`is_eligible=False`, `0` vacancies), are excluded from `ranked_results`, and surface to the Coordinator.
- **Persistent Human Gate (`aura/sqlite_checkpointer.py`):** Custom `SqliteSaver` checkpointer stores LangGraph state and pending approvals in SQLite so paused runs survive server restarts.
- **Atomic Vacancy Updates (`workflows/opportunities.py`, `workflows/submissions.py`):** Conditional `UPDATE ... WHERE available_vacancies > 0` checked via `rowcount` prevents double-booking under concurrent approvals.
- **Resume Builder & Matcher (`static/js/resume_builder.js`, `workflows/resume_matcher.py`):** SQLite student lookup, ATS resume preview, and hybrid rule-based + TF-IDF cosine similarity ranking (`6.86–10.79 ms` across 55 opportunities).
- **Auth & Audit (`core/auth.py`, `core/audit.py`):** Salted PBKDF2-SHA256 password hashing via `werkzeug.security`, RBAC (`STUDENT`, `COORDINATOR`, `HOD`), and append-only SQLite audit logs.

---

## Project Layout

| Path | Purpose |
| :--- | :--- |
| `server.py` | `http.server.ThreadingHTTPServer` REST API & static file server |
| `aura/` | LangGraph workflow (`swarm_workflow.py`, `workflow_graph.py`), `sqlite_checkpointer.py`, `llm_explainer.py`, governance & domain modules |
| `workflows/` | Core domain logic: atomic vacancies, submissions, student profiles, tracking, rubric evaluation, TF-IDF matcher |
| `core/` | Auth (`werkzeug.security`), audit logger, and notifications |
| `database/` | SQLite schema (`schema.sql`), cohort seeder (`seed_data.py`), and 55-opportunity catalog (`seed_opportunities.py`) |
| `static/` | Single-page web frontend (Dashboard, Resume Builder, Skills Matcher, Coordinator/HOD Desks) |
| `tests/` | 105 `pytest` tests (`conftest.py` auto-seeds DB and runs an in-process test server) |

---

## Quick Start

1. **Clone the repository:**
   ```bash
   git clone https://github.com/Aishwarya095/InternTrack-Internship-Tracking-Portal.git
   cd InternTrack-Internship-Tracking-Portal
   ```

2. **Create and activate a virtual environment:**
   ```bash
   python -m venv .venv
   # Windows (PowerShell):
   .\.venv\Scripts\Activate.ps1
   # Linux / macOS:
   source .venv/bin/activate
   ```

3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Start the server:**
   ```bash
   python server.py
   ```

On startup, `server.py` initializes `database/interntrack.db` (`.gitignored`), seeds 65 synthetic student profiles and 55 opportunities, and serves the portal at `http://localhost:8000/`.

---

## Testing

No manual database setup or separate server process is required:

```bash
python -m pytest -q
```

Verified locally from a cleanly wiped database: **`105 passed in 71.18s`** (covering eligibility, ranking, 8-thread atomic vacancy contention, concurrent coordinator approvals, worker retry exhaustion, `SqliteSaver` restart recovery, hashed auth, and API routes).

---

## Environment Variables

Copy `.env.example` to `.env` for local overrides or configure in Render:

| Variable | Required | Description |
| :--- | :--- | :--- |
| `PORT` | No | HTTP server port (default `8000`) |
| `INTERNTRACK_GOVERNED_MCP_TOKEN` | Prod | HMAC secret for scoped connector tokens (ephemeral key generated locally if unset) |
| `RAPIDAPI_KEY` | No | Optional RapidAPI JSearch key for live Indeed job sync |
| `GEMINI_API_KEY` / `OPENAI_API_KEY` | No | Optional LLM key for `explain_node` (falls back deterministically when unset) |

---

## License

MIT — see [LICENSE](./LICENSE).
