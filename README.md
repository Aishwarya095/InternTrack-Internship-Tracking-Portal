# InternTrack
### Multi-Agent University Internship Lifecycle & Regulatory Governance Portal

[![Python Version](https://img.shields.io/badge/Python-3.10%2B-blue.svg?logo=python&logoColor=white)](https://www.python.org/)
[![Workflow Engine](https://img.shields.io/badge/Orchestration-LangGraph-purple.svg)](https://github.com/langchain-ai/langgraph)
[![Pytest Suite](https://img.shields.io/badge/pytest-105%2F105%20PASS-success.svg)](./tests/)
[![Governance](https://img.shields.io/badge/Workflow%20Governance-Human--in--the--Loop-orange.svg)](#-guiding-institutional-principle)
[![Deployment](https://img.shields.io/badge/Deployment-Live%20on%20Render-emerald.svg)](https://interntrack-internship-tracking-portal.onrender.com)
[![License](https://img.shields.io/badge/License-MIT-gray.svg)](./LICENSE)

> **Live Cloud Instance:** [https://interntrack-internship-tracking-portal.onrender.com](https://interntrack-internship-tracking-portal.onrender.com)  
> **Domain:** 8th-Semester Industry Internship Governance (AICTE / NEP 2020 — 12 Academic Credits)

![InternTrack Portal — Live UI Preview](./docs/screenshots/resume_builder_demo.jpg)

---

## 📑 Table of Contents

- [Executive Summary](#-executive-summary)
- [Guiding Institutional Principle](#️-guiding-institutional-principle)
- [System Architecture & Swarm Flow](#️-system-architecture--swarm-flow)
- [Key Platform Capabilities](#-key-platform-capabilities)
- [Multi-Role User Experience (RBAC)](#-multi-role-user-experience-rbac)
- [Architecture & Security Design Notes](#architecture--security-design-notes)
- [Measured Performance & Benchmarks](#-measured-performance--benchmarks)
- [Core Modules Matrix](#-core-modules-matrix)
- [Database & Pre-Seeded Cohort State](#️-database--pre-seeded-cohort-state)
- [Quick Start & Setup](#-quick-start--setup)
- [Running Automated Tests & Verification Scripts](#-running-automated-tests--verification-scripts)
- [Core REST API Endpoints](#-core-rest-api-endpoints)
- [Repository Directory Structure](#-repository-directory-structure)
- [License & Contact](#-license--contact)

---

## 📌 Executive Summary

**InternTrack** is a full-stack internship lifecycle and regulatory governance platform built for **8th-semester full-time university internships (12 academic credits)** under **AICTE** and **NEP 2020** mandates.

It implements a deterministic **LangGraph multi-agent workflow** with persistent SQLite checkpointing (`SqliteSaver`), **4-worker parallel preference screening**, **rule-based skill extraction** and resume building, **atomic vacancy management**, role-based human approval gates, in-semester progress tracking, 100-point rubric evaluations, and tamper-evident audit logging.

---

## 🛡️ Guiding Institutional Principle

```text
┌────────────────────────────────────────────────────────────────────────┐
│  "Workflows draft, screen, analyze, and flag; a named human approves." │
└────────────────────────────────────────────────────────────────────────┘
```

Under university academic statutes, automated workers cannot execute consequential academic commits without faculty sign-off:
* **Company Placement Commitments** pause at a persistent `SqliteSaver` checkpoint (`PAUSED_FOR_COORDINATOR_APPROVAL`) until a **Coordinator** approves.
* **12-Credit Sanctions & Final Grades (`S` / `A` / `B` / `C` / `D` / `F`)** require named **Coordinator** / **Head of Department (HOD)** approval.
* **Fail-Closed Error Isolation & Retries:** Workers retry transient failures (up to 2 retries) before emitting `WORKER_ERROR` with `is_eligible = False` and `0` vacancies; failed preferences are excluded from `ranked_results` and trigger a Coordinator alert.

---

## 🏗️ System Architecture & Swarm Flow

### Parallel Swarm Execution Path
```text
START ──▶ split ──┬──▶ Worker 1 (Preference 1) ──┐
                  ├──▶ Worker 2 (Preference 2) ──┼──▶ fan_in ──▶ explain ──▶ human_gate (PAUSE) ──▶ commit ──▶ END
                  ├──▶ Worker 3 (Preference 3) ──┤              (Optional LLM)    (SqliteSaver DB)
                  └──▶ Worker 4 (Preference 4) ──┘
```

### End-to-End Platform Workflow
```mermaid
flowchart TD
    subgraph S1["1. Student Portal & Resume Tools"]
        ST["Student Profile & SQLite Lookup"] --> RB["Resume & CV Builder (3-Step Wizard)"]
        RB -- "1-Click Transfer" --> SKILL["Rule-Based Skill Auto-Matcher (100+ Skills)"]
        ST --> PREF["4-Tier Company Preferences OR Placed Bypass"]
    end

    subgraph S2["2. LangGraph Parallel Multi-Agent Workflow"]
        PREF --> SPLIT["split: Load Student Profile & Preferences"]
        SPLIT --> W1["Worker 1"] & W2["Worker 2"] & W3["Worker 3"] & W4["Worker 4"]
        W1 & W2 & W3 & W4 --> RED["fan_in: Exclude Errors & Rank Valid Matches"]
    end

    subgraph S3["3. Persistent Human-in-the-Loop Gate (SqliteSaver)"]
        RED --> GATE{"Coordinator Gate: Paused Checkpoint"}
        GATE -- "Approved" --> COMMIT["Atomic Vacancy Decrement & Commit Placement"]
        GATE -- "Rejected + Mandatory Reason" --> TERM["Clean Termination & Audit Event"]
    end

    subgraph S4["4. Tracking, Evaluation & Credits"]
        COMMIT --> JRN["3-4 Month Progress Journals"]
        JRN --> SPEC["5 Engineering Discipline Evaluators"]
        SPEC --> RUBRIC["100-Point Rubric (Mentor: 40 | Presentation: 30 | Report: 30)"]
        RUBRIC --> HOD["HOD Sanction Desk & Cohort Analytics"]
        HOD --> CREDIT["Award 12 Academic Credits & Letter Grade"]
    end

    subgraph S5["5. Audit & Compliance Ledger"]
        COMMIT & RUBRIC & CREDIT --> AUDIT[("SQLite Store & Audit Trail")]
    end
```

---

## 🌟 Key Platform Capabilities

### 1. 📝 University Resume & CV Builder (`static/js/resume_builder.js`)
* **Live SQLite Type-to-Search:** Queries `/api/students/all?search=...` by Name or USN to pre-fill verified CGPA, branch, semester, credits, backlogs, and contact details.
* **3-Step Guided Wizard:** Walks students through *1. Academic Identity*, *2. Skills & Projects* (100+ clickable skill chips), and *3. Review & Match*.
* **Live ATS Preview & Export:** Renders a print-ready ATS white-paper sheet with Print/PDF export, plain-text copy, and **1-click transfer** directly into the Skills Auto-Matcher.

### 2. 📄 Hybrid Rule-Based + TF-IDF Skills Auto-Matcher (`workflows/resume_matcher.py`)
* **Rule-Based Skill Extraction + TF-IDF Cosine Similarity:** Combines deterministic pattern matching across a 100+ skill taxonomy and regex CGPA/branch extraction with TF-IDF vector cosine similarity (over unigrams and domain phrases) against catalog descriptions.
* **Skill-Gap Breakdown & Ranking:** Ranks active catalog internships by combined score and eligibility while listing matched and missing skills.

### 3. 🤖 LangGraph Parallel Multi-Agent Workflow (`aura/swarm_workflow.py`, `aura/sqlite_checkpointer.py`)
* **4-Worker Fan-Out / Fan-In:** Evaluates up to 4 company preferences concurrently against live SQLite CGPA, backlog, branch, and vacancy rules.
* **Persistent SQLite Checkpointing (`SqliteSaver`):** Stores graph checkpoints and paused run metadata in SQLite so pending Coordinator approvals survive server restarts.
* **Optional LLM Explanation Node (`aura/llm_explainer.py`):** Synthesizes coordinator-ready eligibility and ranking rationales via Gemini (`GEMINI_API_KEY`) or OpenAI (`OPENAI_API_KEY`) when configured, with a transparent `RULE_BASED_FALLBACK` when offline/unset.
* **Atomic Vacancy Decrement (`workflows/opportunities.py`):** Updates vacancies using a single conditional `UPDATE opportunities SET available_vacancies = available_vacancies - 1 ... WHERE id = ? AND available_vacancies > 0` checked via `rowcount`.

### 4. 🎯 5 Engineering Discipline Evaluators (`aura/domain_specialists.py`)
Pluggable domain evaluators validate checkable specifications and invariant checks across:
* **Python AI/ML & Deep Learning Systems** (`PYTHON_AI_ML`)
* **C Systems Programming & POSIX System Calls** (`C_SYSTEMS_OS`)
* **Relational DBMS & SQL Optimization** (`SQL_DBMS_DATA`)
* **Java Enterprise & Object-Oriented Architecture** (`JAVA_ENTERPRISE_OOP`)
* **Data Structures & Algorithmic Complexity** (`DS_ALGORITHMS`)

### 5. 🌐 External Opportunity Sync & Grounding (`aura/external_research.py`, `aura/grounding_agent.py`)
* **Live Job Feeds:** Syncs postings from Remotive, Arbeitnow, and optional RapidAPI Indeed search (`RAPIDAPI_KEY` env var) into the catalog.
* **Grounded Evidence Checks:** Generates cited `EvidenceRecord` / `EvidenceTable` checks against institutional rules (`SEC-1.1` – `SEC-2.1`) and rejects ungrounded claims.

### 6. 🧠 Memory, Scoped Connector & Resilience (`aura/memory_store.py`, `aura/mcp_connector.py`, `aura/resilience_engine.py`, `aura/governance.py`)
* **Two-Tier Memory:** Tracks active multi-turn sessions in `SessionState` alongside SQLite episodic records (`memory_records`).
* **HMAC Bearer Connector:** Issues and verifies signed Bearer tokens with role-based resource scoping.
* **Targeted Fault Repair & Version Rollback:** Detects validation/rubric violations, repairs failing sections within retry budget, masks sensitive faculty notes from Student views, and supports version rollback.

---

## 👥 Multi-Role User Experience (RBAC)

| Persona | Role Key | Primary Responsibilities & Permissions |
| :--- | :--- | :--- |
| **Student** | `STUDENT` | Build/match resumes, submit 4-tier company preferences or Placed-Company confirmations, log progress reports, view grades & 12 credits (internal remarks masked). |
| **Coordinator** | `COORDINATOR` | Screen eligibility & swarm recommendations, inspect failed workers, approve/reject placements (mandatory reason on reject), review progress, record 100-point rubric scores. |
| **Head of Department** | `HOD` | Department oversight, cohort evaluation sanctioning, inspect grade distributions (`S`–`F`), review `audit_logs`. |

### Architecture & Security Design Notes
* **HTTP Runtime:** Uses Python's standard-library `http.server.ThreadingHTTPServer` (`server.py`) for zero-framework concurrency rather than Flask or FastAPI.
* **Password Hashing:** User credentials in SQLite (`users`) are hashed with salted PBKDF2-SHA256 via `werkzeug.security` (`core/auth.py`).
* **Environment-Only Secrets:** `RAPIDAPI_KEY` and `INTERNTRACK_GOVERNED_MCP_TOKEN` have no hardcoded secrets in source control (`config.py`); when `INTERNTRACK_GOVERNED_MCP_TOKEN` is unset locally, an ephemeral per-process `secrets.token_urlsafe(32)` key is generated for MCP token signing.
* **Fail-Closed Execution:** Unresolved opportunities and missing student profiles return `WORKER_ERROR` (`is_eligible: False`, `0` vacancies), surface in `worker_errors` for Coordinator review, and are excluded from placement commits.

---

## 📈 Measured Performance & Benchmarks

Observed on local Windows / Python 3.14 against the seeded 55-opportunity SQLite catalog:

* **Parallel Swarm Latency (`run_lab8_langgraph`):** Evaluates **4 company preferences in parallel in `105.36 ms`** end-to-end (individual worker latencies: `21.73 ms`, `32.79 ms`, `21.91 ms`, `42.21 ms` — sequential sum `118.64 ms`).
* **Rule-Based Resume Matcher (`match_resume_to_opportunities` across 55 opportunities):**
  * *AI/ML Profile (CGPA 8.8):* **`10.79 ms`** → Top Match: **Tata Consultancy Services (TCS)** (`99.0%`, `EXCELLENT MATCH`)
  * *Full-Stack Profile (CGPA 7.5):* **`7.71 ms`** → Top Match: **PQR Solutions** (`99.0%`, `EXCELLENT MATCH`)
  * *Cloud/DevOps Profile (CGPA 7.9):* **`6.86 ms`** → Top Match: **GlobalTech Systems** (`99.0%`, `EXCELLENT MATCH`)
* **Clean-Clone Test Suite:** **`105 / 105` tests passing** via `python -m pytest -q` from a freshly wiped database (including concurrent vacancy decrement, concurrent coordinator approval, worker retry exhaustion, TF-IDF matching, optional LLM explainer fallback/mock checks, and cross-restart `SqliteSaver` recovery tests).

---

## 📊 Core Modules Matrix

| Stage | Capability | Module | Primary Test Suite |
| :---: | :--- | :--- | :--- |
| **01** | Clarify–Plan–Revise Goal Loop | `aura/planner_agent.py` | `tests/test_acceptance.py` |
| **02** | Deterministic DB Lookup Tool Agent | `aura/tool_agent.py` | `tests/test_acceptance.py` |
| **03** | Schema-Typed Reusable Skills | `aura/skills_registry.py` | `tests/test_lab3_acceptance_all.py` |
| **04** | Working + SQLite Episodic Memory | `aura/memory_store.py` | `tests/test_acceptance.py` |
| **05** | Scoped HMAC Bearer Connector | `aura/mcp_connector.py` | `scripts/verify_lab5_governance.py` |
| **06** | Step Budgets & Approval Runtime | `aura/controlled_runtime.py` | `scripts/verify_lab6_real_gate.py` |
| **07** | LangGraph Stateful Retry Workflow | `aura/workflow_graph.py` | `scripts/verify_lab7_complete_suite.py` |
| **08** | LangGraph 4-Worker Parallel Swarm | `aura/swarm_workflow.py` | `tests/test_lab8_complete_suite.py` |
| **09** | Grounded Evidence Table Verification | `aura/grounding_agent.py` | `tests/test_lab9_grounding.py` |
| **10** | Targeted Validation & Fault Repair | `aura/resilience_engine.py` | `tests/test_lab10_resilience.py` |
| **11** | Locked Spec & Automated Acceptance Gate | `aura/sdlc_factory.py` | `tests/test_lab11_sdlc_factory.py` |
| **12** | Confidentiality Masking & Rollback | `aura/governance.py` | `tests/test_lab12_governance.py` |
| **13** | 5 Engineering Discipline Evaluators | `aura/domain_specialists.py` | `tests/test_lab13_discipline_specialists.py` |
| **14** | Integrated Lifecycle Orchestrator | `aura/capstone_orchestrator.py` | `tests/test_lab14_capstone.py` |
| **—** | Optional LLM Eligibility Explainer | `aura/llm_explainer.py` | `tests/test_core_flow_concurrency.py` |
| **—** | Persistent SQLite Checkpointer | `aura/sqlite_checkpointer.py` | `tests/test_core_flow_concurrency.py` |

---

## 🗄️ Database & Pre-Seeded Cohort State

On startup, `server.py` (and `tests/conftest.py`) initializes SQLite (`database/interntrack.db`, `.gitignored`) and populates it via `database/seed_data.py` and `database/seed_opportunities.py`:

* **65 Synthetic Student Profiles** (`student_profiles`) with salted PBKDF2-SHA256 hashed demo login credentials (`users`).
* **55 Corporate Opportunities** (`opportunities`) combining benchmark fixtures, top MNCs, and real-world postings (**230 published vacancies**).
* **68 Student Submissions**, **44 Active Internships & Progress Reports**, **44 Evaluations**, and **Immutable Audit Logs**.

---

## 🚀 Quick Start & Setup

### Option 1: Local Setup
```bash
# 1. Clone the repository
git clone https://github.com/Aishwarya095/InternTrack-Internship-Tracking-Portal.git
cd InternTrack-Internship-Tracking-Portal

# 2. Create and activate a virtual environment
python -m venv .venv
# Windows PowerShell:
.\.venv\Scripts\Activate.ps1
# Linux / macOS:
source .venv/bin/activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. (Optional) Configure environment variables
cp .env.example .env

# 5. Start server (automatically initializes and seeds SQLite database)
python server.py
```
* **Web Portal:** [http://localhost:8000/](http://localhost:8000/)
* **Health Endpoint:** [http://localhost:8000/api/health](http://localhost:8000/api/health)

### Option 2: GitHub Codespaces
1. Click **Code ➔ Codespaces ➔ Create codespace on main**.
2. `.devcontainer/devcontainer.json` sets up Python 3.11, installs `requirements.txt`, and forwards port `8000`.
3. Run `python server.py` and open the forwarded browser tab.

---

## 🧪 Running Automated Tests & Verification Scripts

### 1. Run Full Suite from a Clean Clone (`pytest`)
No manual database seeding or separate server startup is required. `tests/conftest.py` initializes/seeds SQLite and starts an in-process test server automatically:
```bash
python -m pytest -q
```
Runs **105 tests** across:
- Workflow engine, concurrency race safety (8 threads on 2 seats & concurrent approvals), worker retries, and `SqliteSaver` persistence (`tests/test_core_flow_concurrency.py`)
- Auth hashing, environment secret checks, and fail-closed workers (`tests/test_security_and_fallbacks.py`)
- Rule-based + TF-IDF Resume Matcher & skill contracts (`tests/test_resume_matcher.py`, `tests/test_lab3_acceptance_all.py`)
- Multi-agent swarm, grounding, resilience, SDLC gate, governance, and specialist suites (`tests/test_acceptance.py`, `tests/test_lab8_complete_suite.py` – `tests/test_lab14_capstone.py`)

### 2. Unified Master Runner (81 Tests)
With `python server.py` running in Terminal 1:
```bash
python tests/run_master_verification_1_to_14.py
```

---

## 📡 Core REST API Endpoints

| HTTP Method | Endpoint | Description |
| :---: | :--- | :--- |
| `GET` | `/api/health` | Service status and timestamp |
| `GET` | `/api/dashboard/stats` | Cohort metrics, vacancies, and audit stats |
| `GET` | `/api/students/all` | Search/list student records (used by Resume Builder) |
| `GET` | `/api/opportunities` | List corporate internship openings & available vacancies |
| `POST` | `/api/opportunities/sync-indeed` | Ingest external job postings into catalog |
| `POST` | `/api/resume/match` | Rule-based skill extraction & compatibility ranking |
| `POST` | `/api/submissions` | Submit 4-tier company preferences or `PLACED_COMPANY` entry |
| `POST` | `/api/coordinator/review` | Coordinator application review & atomic placement commit |
| `POST` | `/api/hod/review` | HOD final sanction review |
| `POST` | `/api/aura/lab/8/run` | Trigger LangGraph 4-worker parallel preference swarm |
| `POST` | `/api/aura/lab/8/approve` | Coordinator Human Gate approval (resumes persisted checkpoint) |
| `POST` | `/api/aura/lab/8/reject` | Coordinator Human Gate rejection (mandatory reason) |
| `GET` / `POST` | `/api/tracking` / `/api/progress` | Retrieve internships and submit progress reports |
| `GET` / `POST` | `/api/evaluations` | View or submit 100-point rubric scores & 12-credit awards |
| `GET` | `/api/audit` | Query immutable regulatory audit log entries |
| `POST` | `/api/aura/chat` | Conversational workflow assistant (planner + deterministic DB tools) |

---

## 📁 Repository Directory Structure

```plaintext
InternTrack-Internship-Tracking-Portal/
├── .devcontainer/
│   └── devcontainer.json                     # Codespaces Python 3.11 & port 8000 setup
├── aura/                                     # Multi-Agent Workflow & Governance Modules
│   ├── capstone_orchestrator.py              # Integrated lifecycle orchestrator & dashboard
│   ├── controlled_runtime.py                 # Step budgets & human approval gatekeeper
│   ├── coordinator.py                        # Central chat & workflow router
│   ├── domain_specialists.py                 # 5 engineering discipline evaluators
│   ├── external_research.py                  # Live Remotive / Arbeitnow / RapidAPI job sync
│   ├── governance.py                         # Confidentiality masking & version rollback
│   ├── grounding_agent.py                    # Grounded evidence table verification
│   ├── llm_explainer.py                      # Optional Gemini/OpenAI explainer with deterministic fallback
│   ├── mcp_connector.py                      # HMAC Bearer connector & role authorization
│   ├── memory_store.py                       # Session working memory & SQLite episodic store
│   ├── planner_agent.py                      # Clarify–Plan–Revise goal workflow
│   ├── resilience_engine.py                  # Targeted validation & fault-repair loop
│   ├── sdlc_factory.py                       # Locked spec & acceptance gate
│   ├── skills_registry.py                    # 4 schema-typed reusable capability skills
│   ├── sqlite_checkpointer.py                # Persistent SqliteSaver & PersistentRunStore
│   ├── swarm_workflow.py                     # 4-worker parallel LangGraph swarm
│   ├── tool_agent.py                         # Deterministic DB lookup agent with call trace
│   └── workflow_graph.py                     # LangGraph stateful retry graph
├── core/                                     # Cross-Cutting Platform Infrastructure
│   ├── audit.py                              # Append-only audit trail persistence
│   ├── auth.py                               # Salted PBKDF2-SHA256 auth & RBAC helpers
│   └── notifications.py                      # Institutional notification dispatchers
├── database/                                 # SQLite Storage & Seed Layer
│   ├── db.py                                 # Connection helpers (WAL mode)
│   ├── schema.sql                            # Relational schema with FK & check constraints
│   ├── seed_data.py                          # Cohort seeder (65 synthetic students, hashed users)
│   └── seed_opportunities.py                 # Initial 55-opportunity catalog
│   # database/interntrack.db is .gitignored and auto-generated on startup
├── docs/
│   └── screenshots/
│       └── resume_builder_demo.jpg           # Live portal UI screenshot
├── scripts/                                  # Walkthrough & Manual Verification Utilities
│   ├── explain_labs_1_to_8.py                # Interactive console walkthrough
│   └── verify_*.py                           # Standalone manual verification scripts
├── static/                                   # Single-Page Web Application (HTML/CSS/JS)
│   ├── index.html                            # Main portal UI & navigation views
│   ├── css/
│   │   └── styles.css                        # Dark glassmorphic UI + ATS resume sheet CSS
│   └── js/
│       ├── app.js                            # Core SPA routing, role switcher & dashboard logic
│       ├── aura_studio.js                    # Interactive workflow studio UI
│       ├── resume_builder.js                 # Resume & CV Builder (SQLite lookup + ATS)
│       ├── resume_matcher.js                 # Rule-based Skills Auto-Matcher controller
│       └── workflow.js                       # Submissions, reviews, tracking & evaluation views
├── tests/                                    # Automated Pytest Suite (100 tests)
│   ├── conftest.py                           # Session DB seeder & in-process HTTP fixture
│   ├── run_master_verification_1_to_14.py    # Unified 81-test runner
│   ├── test_acceptance.py                    # Core rules & workflow acceptance suite (13 tests)
│   ├── test_core_flow_concurrency.py         # Eligibility, ranking, race & persistence tests (4 tests)
│   ├── test_lab3_acceptance_all.py           # Skill contract API tests (7 tests)
│   ├── test_lab8_complete_suite.py           # Parallel swarm & human gate tests (13 tests)
│   ├── test_lab9_grounding.py                # Grounding & evidence table tests (9 tests)
│   ├── test_lab10_resilience.py              # Ops resilience tests (9 tests)
│   ├── test_lab11_sdlc_factory.py            # SDLC acceptance gate tests (9 tests)
│   ├── test_lab12_governance.py              # Governance & rollback tests (9 tests)
│   ├── test_lab13_discipline_specialists.py  # Domain specialist tests (9 tests)
│   ├── test_lab14_capstone.py                # Integrated orchestrator tests (10 tests)
│   ├── test_resume_matcher.py                # Rule-based matcher unit tests (4 tests)
│   └── test_security_and_fallbacks.py        # Secret isolation, hashed auth & fail-closed tests (4 tests)
├── workflows/                                # Domain Business Workflows
│   ├── evaluation.py                         # 100-point rubric & 12-credit grading logic
│   ├── opportunities.py                      # Opportunity catalog & atomic vacancy decrement
│   ├── resume_matcher.py                     # Rule-based 100+ skill extractor & scorer
│   ├── students.py                           # Student profile CRUD & placed-company logic
│   ├── submissions.py                        # Versioned submissions & review state machine
│   └── tracking.py                           # Internship lifecycle & progress reports
├── .env.example                              # Environment variable template
├── .gitignore                                # Git ignore rules (*.db, __pycache__, .env)
├── config.py                                 # Ports, DB paths & env-only secret loading
├── LICENSE                                   # MIT License
├── pytest.ini                                # Pytest discovery & pythonpath configuration
├── README.md                                 # Project documentation
├── requirements.txt                          # Python package dependencies
└── server.py                                 # Standard-library HTTP API & static server
```

---

## 📄 License & Contact

Licensed under the **MIT License** — see [LICENSE](./LICENSE).

* **Author:** Aishwarya ([GitHub @Aishwarya095](https://github.com/Aishwarya095))
* **Repository:** [https://github.com/Aishwarya095/InternTrack-Internship-Tracking-Portal](https://github.com/Aishwarya095/InternTrack-Internship-Tracking-Portal)
* **Live Deployment:** [https://interntrack-internship-tracking-portal.onrender.com](https://interntrack-internship-tracking-portal.onrender.com)
