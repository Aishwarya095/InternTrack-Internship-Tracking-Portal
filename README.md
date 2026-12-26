# InternTrack (AURA)
### Autonomous University Regulatory Assistant & Multi-Agent Internship Lifecycle Platform

[![Python Version](https://img.shields.io/badge/Python-3.10%2B-blue.svg?logo=python&logoColor=white)](https://www.python.org/)
[![Multi-Agent Framework](https://img.shields.io/badge/Orchestration-LangGraph-purple.svg)](https://github.com/langchain-ai/langgraph)
[![Master Verification](https://img.shields.io/badge/Master%20Verification-81%2F81%20PASS%20(100%25)-success.svg)](./run_master_verification_1_to_14.py)
[![Pytest Suite](https://img.shields.io/badge/pytest-96%2F96%20PASS-success.svg)](./tests/)
[![Governance](https://img.shields.io/badge/AI%20Governance-Human--in--the--Loop-orange.svg)](#-guiding-institutional-principle)
[![Deployment](https://img.shields.io/badge/Deployment-Live%20on%20Render-emerald.svg)](https://interntrack-internship-tracking-portal.onrender.com)
[![License](https://img.shields.io/badge/License-MIT-gray.svg)](./LICENSE)

> **Live Cloud Instance:** [https://interntrack-internship-tracking-portal.onrender.com](https://interntrack-internship-tracking-portal.onrender.com)  
> **Course / Reference:** 26ECAC401 Agentic AI — 15 Worklets / 14-Lab Build Book (Chapter 10 Capstone)  
> **Institution:** KLE Technological University, Hubballi

---

## 📑 Table of Contents

- [Executive Summary](#-executive-summary)
- [Guiding Institutional Principle](#️-guiding-institutional-principle)
- [System Architecture & Workflow](#️-system-architecture--workflow)
- [Key Platform Capabilities](#-key-platform-capabilities)
- [Multi-Role User Experience (RBAC)](#-multi-role-user-experience-rbac)
- [Measured Performance & Benchmarks](#-measured-performance--benchmarks)
- [Master 14-Lab Implementation Matrix](#-master-14-lab-implementation-matrix)
- [Database & Pre-Seeded Cohort State](#️-database--pre-seeded-cohort-state)
- [Quick Start & Setup](#-quick-start--setup)
- [Running Automated Tests & Verification Scripts](#-running-automated-tests--verification-scripts)
- [Core REST API Endpoints](#-core-rest-api-endpoints)
- [Repository Directory Structure](#-repository-directory-structure)
- [Regulatory Compliance & Attribution](#-regulatory-compliance--academic-attribution)

---

## 📌 Executive Summary

**InternTrack (AURA)** is a full-stack university internship lifecycle and regulatory governance platform built for **8th-semester full-time internships (12 academic credits)** under **AICTE** and **NEP 2020** mandates.

Rather than treating AI as an unstructured chatbot, AURA embeds **14 progressive LangGraph and Python agentic modules** directly into university workflows—covering student profiling, live Resume & CV building, NLP skill matching, parallel 4-preference eligibility screening, faculty approval gates, in-semester progress tracking, 100-point rubric evaluations, and tamper-evident audit logging.

---

## 🛡️ Guiding Institutional Principle

```text
┌────────────────────────────────────────────────────────────────────────┐
│  "Agents draft, screen, analyze, and flag; a named human approves."    │
└────────────────────────────────────────────────────────────────────────┘
```

Under university academic statutes, autonomous agents cannot execute unverified consequential academic decisions:
* **Company Placement Commitments** (allocating live corporate vacancies) pause at an explicit checkpoint (`PAUSED_FOR_COORDINATOR_APPROVAL`) until a **Coordinator** approves.
* **12-Credit Sanctions & Final Grades (`S` / `A` / `B` / `C` / `D` / `F`)** require named **Coordinator** / **Head of Department (HOD)** sign-off.
* Every workflow mutation is logged to SQLite (`audit_logs`) with role-based PII/feedback masking and snapshot-based rollback (`aura/lab12_governance.py`).

---

## 🏗️ System Architecture & Workflow

```mermaid
flowchart TD
    subgraph S1["1. Student Portal & Resume Intelligence"]
        ST["Student Profile & SQLite Lookup"] --> RB["University Resume & CV Builder (3-Step Wizard)"]
        RB -- "1-Click Transfer" --> SKILL["Resume / Skills Auto-Matcher (100+ Skills)"]
        ST --> PREF["4-Tier Company Preferences OR Placed Bypass"]
    end

    subgraph S2["2. AURA LangGraph Parallel Swarm"]
        PREF --> AG1["LangGraph Multi-Agent Engine (Lab 8)"]
        AG1 --> W1["Worker 1: Pref 1"]
        AG1 --> W2["Worker 2: Pref 2"]
        AG1 --> W3["Worker 3: Pref 3"]
        AG1 --> W4["Worker 4: Pref 4"]
        W1 & W2 & W3 & W4 --> RED["Fan-In Reducer & Eligibility Aggregation"]
    end

    subgraph S3["3. Human-in-the-Loop Governance Gate"]
        RED --> GATE{"Coordinator Gate: Approval Required?"}
        GATE -- "Paused Checkpoint" --> COORD["Coordinator Review Queue"]
        COORD -- "Approved" --> COMMIT["Commit Placement & Decrement Vacancy"]
        COORD -- "Rejected + Mandatory Reason" --> TERM["Clean Termination & Audit Event"]
    end

    subgraph S4["4. Tracking, Evaluation & Credits"]
        COMMIT --> JRN["3-4 Month Tracking: Progress Reports"]
        JRN --> SPEC["5 Discipline Specialists (Lab 13)"]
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
* **3-Step Guided Wizard:** Walks students through *1. Academic Identity*, *2. Skills & Projects* (100+ interactive skill chips), and *3. Review & Match*.
* **Live ATS Preview & Export:** Renders a clean, print-ready ATS white-paper sheet with Print/PDF export, plain-text copy, and **1-click transfer** directly into the Skills Auto-Matcher.

### 2. 📄 Resume / CV Skills Auto-Matcher (`workflows/resume_matcher.py`)
* **Taxonomy Extraction:** Detects 100+ technical skills (Python, PyTorch, React, Docker, Kubernetes, SQL, AWS, etc.) and extracts CGPA/branch metadata from pasted or transferred resumes.
* **Skill-Gap Breakdown & Ranking:** Ranks active catalog internships by match percentage while listing exact matched and missing prerequisite skills.

### 3. 🤖 LangGraph Multi-Agent Swarm (`aura/lab8_langgraph.py`)
* **4-Worker Fan-Out / Fan-In:** Evaluates up to 4 company preferences concurrently against live database CGPA, backlog, branch, and vacancy rules.
* **Interruptible Human Gate:** Persists run state at `PAUSED_FOR_COORDINATOR_APPROVAL` and resumes the exact checkpoint only upon Coordinator approval or mandatory-reason rejection.

### 4. 🎯 5 Engineering Discipline Specialists (`aura/lab13_specialists.py`)
Pluggable domain evaluators produce checkable specifications and invariant checks across 5 engineering packs:
* **Python AI/ML & Deep Learning Systems** (`PYTHON_AI_ML`)
* **C Systems Programming & POSIX System Calls** (`C_SYSTEMS_OS`)
* **Relational DBMS & SQL Optimization** (`SQL_DBMS_DATA`)
* **Java Enterprise & Object-Oriented Architecture** (`JAVA_ENTERPRISE_OOP`)
* **Data Structures & Algorithmic Complexity** (`DS_ALGORITHMS`)

### 5. 🌐 External Opportunity Sync & Grounding (`aura/external_research.py`, `aura/lab9_grounding.py`)
* **Live Job Feeds:** Syncs postings from Remotive, Arbeitnow, and Indeed (`POST /api/opportunities/sync-indeed`) into the catalog.
* **Grounded Evidence Tables:** Generates cited `EvidenceRecord` and `EvidenceTable` checks against faculty rubrics (`SEC-1.1` – `SEC-2.1`) and rejects ungrounded claims.

### 6. 🧠 Two-Tier Memory & Controlled Runtime (`aura/lab4_memory.py`, `aura/lab5_connector.py`, `aura/lab6_runtime.py`)
* **Working + Episodic Memory:** Tracks active multi-turn sessions in `SessionState` while persisting retrieval records in SQLite (`memory_records`).
* **Scoped Connector & Gate:** Enforces Bearer token authorization (`aura/lab5_connector.py`) and step-budgeted human-gated execution (`aura/lab6_runtime.py`).

### 7. 🛡️ Ops Resilience, SDLC Factory & Safety Governance (`aura/lab10_resilience.py` – `aura/lab12_governance.py`)
* **Self-Healing Diagnosis Loop (Lab 10):** Detects validation/rubric failures and repairs only the offending component within retry budget before escalating to a human coordinator.
* **Automated SDLC Green Gate (Lab 11):** Locks specifications and blocks release promotion unless all acceptance criteria pass.
* **PII Masking & Versioned Rollback (Lab 12):** Scrubs confidential faculty/NDA fields for Student views and supports atomic version rollback.

---

## 👥 Multi-Role User Experience (RBAC)

| Persona | Role Key | Primary Responsibilities & Permissions |
| :--- | :--- | :--- |
| **Student** | `STUDENT` | Build/match resumes, submit 4-tier company preferences or Placed-Company confirmations, log progress reports, view grades & 12 credits (sensitive remarks masked). |
| **Coordinator** | `COORDINATOR` | Screen eligibility & LangGraph recommendations, approve/reject placements (mandatory reason on reject), review progress, record 100-point rubric evaluations (Mentor 40 + Presentation 30 + Report 30). |
| **Head of Department** | `HOD` | Department oversight, cohort evaluation approval/sanctioning, inspect grade distributions (`S`–`F`), review `audit_logs`. |

### Architecture & Security Design Notes
* **HTTP Runtime:** Built on Python's standard-library `http.server` (`server.py`) for zero-framework prototype simplicity rather than Flask or FastAPI.
* **Authentication & Secrets:** Passwords in SQLite (`users`) are hashed with salted PBKDF2-SHA256 via `werkzeug.security` (`core/auth.py`). External keys (`RAPIDAPI_KEY`) and MCP signing secrets (`INTERNTRACK_GOVERNED_MCP_TOKEN`) are loaded strictly from environment variables (with an ephemeral per-process `secrets.token_urlsafe(32)` fallback for local MCP testing and no hardcoded credentials).
* **Fail-Closed Worker Isolation:** If a Lab 8 swarm worker encounters a missing student profile or unresolved opportunity, it marks `status: "WORKER_ERROR"` with `is_eligible: False`, `available_vacancies: 0`, and `stipend_monthly: 0.0`, excluding the failed branch from recommendations and commits.

---

## 📈 Measured Performance & Benchmarks

Observed on local Windows / Python 3.14 against the seeded 55-opportunity SQLite catalog:

* **Lab 8 Parallel Swarm (`run_lab8_langgraph`):** Evaluated **4 company preferences in parallel in `105.36 ms`** end-to-end (individual worker latencies: `21.73 ms`, `32.79 ms`, `21.91 ms`, `42.21 ms` — sum `118.64 ms`).
* **Resume / Skills Auto-Matcher (`match_resume_to_opportunities` across 55 opportunities):**
  * *AI/ML Profile (CGPA 8.8):* **`10.79 ms`** → Top Match: **Tata Consultancy Services (TCS)** (`99.0%`, `EXCELLENT MATCH`)
  * *Full-Stack Profile (CGPA 7.5):* **`7.71 ms`** → Top Match: **PQR Solutions** (`99.0%`, `EXCELLENT MATCH`)
  * *Cloud/DevOps Profile (CGPA 7.9):* **`6.86 ms`** → Top Match: **GlobalTech Systems** (`99.0%`, `EXCELLENT MATCH`)
* **Clean-Clone Full Verification:** **`96 / 96` tests passing** via `python -m pytest -q` (and **`81 / 81` tests** in `run_master_verification_1_to_14.py`).

---

## 📊 Master 14-Lab Implementation Matrix

All **81 tests** in `run_master_verification_1_to_14.py` pass across all 14 labs (plus **11 additional unit/API tests** in `tests/test_resume_matcher.py` and `tests/test_lab3_acceptance_all.py`):

| Lab # | Phase | Capability | Core Module | Verification Suite |
| :---: | :---: | :--- | :--- | :--- |
| **Lab 1** | Phase A | **Agent vs Chatbot:** Clarify–Plan–Revise Goal Loop | `aura/lab1_planner.py` | `tests/test_acceptance.py` |
| **Lab 2** | Phase A | **Tool-Using Agent:** Schema-Validated DB Lookups & Trace | `aura/lab2_tools.py` | `tests/test_acceptance.py` |
| **Lab 3** | Phase A | **Reusable Skills:** 4 Schema-Typed Capability Skills | `aura/lab3_skills.py` | `tests/test_lab3_acceptance_all.py` |
| **Lab 4** | Phase A | **Memory & Retrieval:** Session + SQLite Episodic Store | `aura/lab4_memory.py` | `tests/test_acceptance.py` |
| **Lab 5** | Phase A | **Governed Connector:** Scoped Bearer Auth & RBAC | `aura/lab5_connector.py` | `scripts/verify_lab5_governance.py` |
| **Lab 6** | Phase A | **Controlled Runtime:** Step Budgets & Coordinator Gate | `aura/lab6_runtime.py` | `scripts/verify_lab6_real_gate.py` |
| **Lab 7** | Phase B | **LangGraph Workflow:** Cyclic StateGraph & Retry Edges | `aura/lab7_langgraph.py` | `scripts/verify_lab7_complete_suite.py` |
| **Lab 8** | Phase B | **Parallel Swarm:** 4-Worker Fan-Out / Fan-In + Human Gate | `aura/lab8_langgraph.py` | `tests/test_lab8_complete_suite.py` (13 PASS) |
| **Lab 9** | Phase C | **Deep Research & Grounding:** Cited Evidence Tables | `aura/lab9_grounding.py` | `tests/test_lab9_grounding.py` (9 PASS) |
| **Lab 10** | Phase C | **Ops Resilience:** Validate, Diagnose & Targeted Repair | `aura/lab10_resilience.py` | `tests/test_lab10_resilience.py` (9 PASS) |
| **Lab 11** | Phase C | **SDLC Factory:** Locked Spec & Acceptance Green Gate | `aura/lab11_sdlc_factory.py` | `tests/test_lab11_sdlc_factory.py` (9 PASS) |
| **Lab 12** | Phase D | **Safety & Governance:** PII Masking & Version Rollback | `aura/lab12_governance.py` | `tests/test_lab12_governance.py` (9 PASS) |
| **Lab 13** | Phase D | **Discipline Specialists:** 5 Checkable Domain Evaluators | `aura/lab13_specialists.py` | `tests/test_lab13_discipline_specialists.py` (9 PASS) |
| **Lab 14** | Phase D | **Capstone Studio:** `deploy(...)` Integrated System | `aura/lab14_capstone.py` | `tests/test_lab14_capstone.py` (10 PASS) |
| **TOTAL** | | **Master 14-Lab Verification Runner** | **All 14 Modules** | **81 / 81 PASS (100%)** |

---

## 🗄️ Database & Pre-Seeded Cohort State

On startup, `server.py` automatically runs `init_db()` and `seed()` (`database/seed_data.py` + `database/seed_opportunities.py`) against SQLite (`database/interntrack.db`):

* **65 Student Profiles** (`student_profiles`) across CSE, ISE, ECE, and AIML cohorts.
* **55 Corporate Opportunities** (`opportunities`) combining 5 benchmark test fixtures, 20 top MNCs, and 30 real-world / Indeed postings (**230 published vacancies**).
* **68 Student Submissions** (`student_submissions`), including both 4-tier preference workflows and `PLACED_COMPANY` confirmations.
* **44 Active Internships & Progress Reports** (`internships`, `progress_reports`) and **44 Milestone Evaluations** (`evaluations`).
* **Immutable Regulatory Audit Logs** (`audit_logs`) tracking approvals, rejections, evaluations, and agent transitions.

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

# 5. Start the web server & initialize/seed SQLite automatically
python server.py
```
* **Web Portal:** [http://localhost:8000/](http://localhost:8000/)
* **Health Endpoint:** [http://localhost:8000/api/health](http://localhost:8000/api/health)

### Option 2: GitHub Codespaces
1. Open the repository on GitHub and click **Code ➔ Codespaces ➔ Create codespace on main**.
2. `.devcontainer/devcontainer.json` sets up Python 3.11, installs `requirements.txt`, and forwards port `8000`.
3. Run `python server.py` in the Codespaces terminal and click **Open in Browser**.

---

## 🧪 Running Automated Tests & Verification Scripts

### 1. Run Full Suite from a Clean Clone (`pytest`)
No manual database setup or separate server startup is needed. `tests/conftest.py` automatically initializes/seeds SQLite and starts an in-process test server on port `8000` when needed:
```bash
python -m pytest -q
```
Runs **96 tests** covering Labs 1–14, Resume / Skills Auto-Matcher, Lab 3 API contracts, and security/fail-closed regression checks.

### 2. Master 14-Lab Runner (81 Tests)
With `python server.py` running in Terminal 1, run in Terminal 2:
```bash
python run_master_verification_1_to_14.py
```

### 3. Walkthrough & Standalone Verification Scripts (`scripts/`)
```bash
# Interactive Labs 1-8 walkthrough
python scripts/explain_labs_1_to_8.py

# Standalone API verification scripts (with server.py running)
python scripts/verify_endpoints.py
python scripts/verify_lab5_governance.py
python scripts/verify_lab6_real_gate.py
python scripts/verify_lab7_complete_suite.py
python scripts/verify_anam_tcs_labs_1_to_9.py
```

---

## 📡 Core REST API Endpoints

| HTTP Method | Endpoint | Description |
| :---: | :--- | :--- |
| `GET` | `/api/health` | Service status and server timestamp |
| `GET` | `/api/dashboard/stats` | Aggregated cohort metrics, vacancies, and audit stats |
| `GET` | `/api/students/all` | Search/list university student records (used by Resume Builder) |
| `GET` | `/api/opportunities` | List corporate internship openings & available vacancies |
| `POST` | `/api/opportunities/sync-indeed` | Ingest live external job postings into catalog |
| `POST` | `/api/resume/match` | Extract CV skills & rank matching internship opportunities |
| `POST` | `/api/submissions` | Submit 4-tier company preferences or `PLACED_COMPANY` entry |
| `POST` | `/api/coordinator/review` | Coordinator application review & placement commitment |
| `POST` | `/api/hod/review` | HOD final sanction review |
| `POST` | `/api/aura/lab/8/run` | Trigger Lab 8 LangGraph 4-worker parallel evaluation swarm |
| `POST` | `/api/aura/lab/8/approve` | Coordinator Human Gate approval (commits & decrements vacancy) |
| `POST` | `/api/aura/lab/8/reject` | Coordinator Human Gate rejection (mandatory reason) |
| `GET` / `POST` | `/api/tracking` / `/api/progress` | Retrieve 3–4 month internships and submit progress reports |
| `GET` / `POST` | `/api/evaluations` | View or submit 100-point rubric scores & 12-credit awards |
| `GET` | `/api/audit` | Query immutable regulatory audit log entries |
| `POST` | `/api/aura/chat` | Conversational AURA assistant (Lab 1 Planner + Lab 2 Tools) |

---

## 📁 Repository Directory Structure

```plaintext
InternTrack-Internship-Tracking-Portal/
├── .devcontainer/
│   └── devcontainer.json                     # GitHub Codespaces Python 3.11 & port 8000 setup
├── aura/                                     # Agentic AI Engine & 14-Lab Modules
│   ├── coordinator.py                        # Central AURA conversational & workflow router
│   ├── external_research.py                  # Live Remotive / Arbeitnow / Indeed job researcher
│   ├── lab1_planner.py                       # Lab 1: Clarify–Plan–Revise goal agent
│   ├── lab2_tools.py                         # Lab 2: Tool-using DB lookup agent with trace
│   ├── lab3_skills.py                        # Lab 3: 4 schema-typed reusable skills
│   ├── lab4_memory.py                        # Lab 4: Two-tier working & SQLite episodic memory
│   ├── lab5_connector.py                     # Lab 5: Governed MCP-style connector & Bearer auth
│   ├── lab6_runtime.py                       # Lab 6: Controlled runtime, budgets & Human Gate
│   ├── lab7_langgraph.py                     # Lab 7: LangGraph StateGraph & checkpointing
│   ├── lab8_langgraph.py                     # Lab 8: 4-worker parallel swarm & fan-in reducer
│   ├── lab9_grounding.py                     # Lab 9: Deep research & cited evidence tables
│   ├── lab10_resilience.py                   # Lab 10: Self-healing validate/diagnose/repair loop
│   ├── lab11_sdlc_factory.py                 # Lab 11: Locked spec & SDLC green gate
│   ├── lab12_governance.py                   # Lab 12: Confidentiality masking & version rollback
│   ├── lab13_specialists.py                  # Lab 13: 5 engineering discipline specialist packs
│   └── lab14_capstone.py                     # Lab 14: Integrated capstone deploy() & dashboard
├── core/                                     # Cross-Cutting Platform Infrastructure
│   ├── audit.py                              # Append-only audit trail persistence
│   ├── auth.py                               # Role-based access control (RBAC) helpers
│   └── notifications.py                      # Institutional notification dispatchers
├── database/                                 # SQLite Storage & Seed Layer
│   ├── db.py                                 # Connection pooling (WAL mode) & query helpers
│   ├── schema.sql                            # Relational schema with FK & check constraints
│   ├── seed_data.py                          # Cohort seeder (65 students, hashed users, rubrics)
│   └── seed_opportunities.py                 # Initial 55-opportunity catalog (benchmarks + MNCs)
│   # Note: database/interntrack.db is .gitignored and auto-generated on startup/seeding
├── scripts/                                  # Walkthrough & Manual Verification Utilities
│   ├── explain_labs_1_to_8.py                # Interactive console walkthrough for Labs 1–8
│   └── verify_*.py                           # Standalone end-to-end verification scripts
├── static/                                   # Single-Page Web Application (HTML/CSS/JS)
│   ├── index.html                            # Main portal UI & navigation views
│   ├── css/
│   │   └── styles.css                        # Dark glassmorphic UI + ATS resume sheet CSS
│   └── js/
│       ├── app.js                            # Core SPA routing, role switcher & dashboard logic
│       ├── aura_studio.js                    # 14-Lab interactive AURA Studio UI
│       ├── resume_builder.js                 # AI Resume & CV Builder (SQLite lookup + ATS)
│       ├── resume_matcher.js                 # Resume / Skills Auto-Matcher controller
│       └── workflow.js                       # Submissions, reviews, tracking & evaluation views
├── tests/                                    # Automated Pytest & Unittest Suites (96 tests)
│   ├── conftest.py                           # Session DB seeder & in-process HTTP test fixture
│   ├── test_acceptance.py                    # Core rules & Labs 1–7 acceptance suite (13 tests)
│   ├── test_lab3_acceptance_all.py           # Lab 3 all-skills API acceptance tests (7 tests)
│   ├── test_lab8_complete_suite.py           # Lab 8 parallel swarm & gate tests (13 tests)
│   ├── test_lab9_grounding.py                # Lab 9 grounding & evidence table tests (9 tests)
│   ├── test_lab10_resilience.py              # Lab 10 ops resilience tests (9 tests)
│   ├── test_lab11_sdlc_factory.py            # Lab 11 SDLC green gate tests (9 tests)
│   ├── test_lab12_governance.py              # Lab 12 governance & rollback tests (9 tests)
│   ├── test_lab13_discipline_specialists.py  # Lab 13 domain specialist tests (9 tests)
│   ├── test_lab14_capstone.py                # Lab 14 integrated capstone tests (10 tests)
│   ├── test_resume_matcher.py                # Resume / Skills Auto-Matcher unit tests (4 tests)
│   └── test_security_and_fallbacks.py        # Security, hashed auth & fail-closed checks (4 tests)
├── workflows/                                # Domain Business Workflows
│   ├── evaluation.py                         # 100-point rubric & 12-credit grading logic
│   ├── opportunities.py                      # Opportunity catalog & atomic vacancy decrements
│   ├── resume_matcher.py                     # 100+ skill taxonomy matcher & metadata parser
│   ├── students.py                           # Student profile CRUD & placed-company logic
│   ├── submissions.py                        # Versioned submissions & review state machine
│   └── tracking.py                           # Internship lifecycle & progress reports
├── .env.example                              # Environment variable template
├── .gitignore                                # Git ignore rules
├── config.py                                 # Ports, DB paths, tokens & status constants
├── LICENSE                                   # MIT License
├── pytest.ini                                # Pytest discovery & pythonpath configuration
├── README.md                                 # Project documentation
├── requirements.txt                          # Python package dependencies
├── run_master_verification_1_to_14.py        # Unified 14-lab master test runner (81 tests)
└── server.py                                 # HTTP REST API & static frontend server
```

---

## 📜 Regulatory Compliance & Academic Attribution

* **AICTE Internship Policy Guidelines:** Enforces 3–4 month industry internship tracking, mentor evaluation weights, and institutional governance.
* **National Education Policy (NEP 2020):** Structured 100-point rubric evaluation leading to 12 academic credits.
* **Academic Worklet:** 26ECAC401 Agentic AI — KLE Technological University.

---

## 📄 License & Contact

Licensed under the **MIT License** — see [LICENSE](./LICENSE).

* **Author:** Aishwarya ([GitHub @Aishwarya095](https://github.com/Aishwarya095))
* **Repository:** [https://github.com/Aishwarya095/InternTrack-Internship-Tracking-Portal](https://github.com/Aishwarya095/InternTrack-Internship-Tracking-Portal)
* **Live Deployment:** [https://interntrack-internship-tracking-portal.onrender.com](https://interntrack-internship-tracking-portal.onrender.com)
