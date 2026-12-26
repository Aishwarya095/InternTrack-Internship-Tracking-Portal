"""
Core-flow unit and concurrency tests:
1. Eligibility rules (CGPA, backlogs, vacancies)
2. Swarm ranking order and failed-worker exclusion
3. Concurrent atomic decrement_vacancy (multi-threaded race safety)
4. SqliteSaver + PersistentRunStore checkpoint recovery across restarts
"""

import os
import sys
import threading
import unittest
import uuid

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from aura.sqlite_checkpointer import PersistentRunStore, SqliteSaver
from aura.llm_explainer import explain_swarm_outcome
from aura.swarm_workflow import _evaluate_preference_worker, build_lab8_swarm_graph, lab8_active_runs, run_lab8_langgraph
from database.db import execute, query_one
from workflows.opportunities import check_eligibility_and_vacancy, create_opportunity, decrement_vacancy
from workflows.submissions import coordinator_review_submission, create_submission


class TestCoreFlowAndConcurrency(unittest.TestCase):

    def test_eligibility_checks_cgpa_backlogs_and_vacancies(self):
        """Verifies strict CGPA, backlog, and open-vacancy eligibility checks."""
        # Sneha (1KG21CS099): CGPA 6.8, 1 backlog -> ineligible for OPP-001 (min 7.5, 0 backlogs)
        res_fail = check_eligibility_and_vacancy("1KG21CS099", "OPP-001")
        self.assertFalse(res_fail["is_eligible"])
        self.assertFalse(res_fail["cgpa_eligible"])
        self.assertFalse(res_fail["backlogs_eligible"])

        # Rahul (1KG21CS045): CGPA 8.5, 0 backlogs -> eligible for OPP-001
        res_pass = check_eligibility_and_vacancy("1KG21CS045", "OPP-001")
        self.assertTrue(res_pass["is_eligible"])

    def test_swarm_ranking_and_worker_error_surfacing(self):
        """Verifies ranking by eligibility/stipend and surfacing worker errors to Coordinator."""
        res = run_lab8_langgraph(
            student_usn="1KG21CS045",
            preferences=["PQR Solutions", "ABC Technologies", "XYZ Labs", "InvalidCo 404"],
            run_id=f"RUN-RANK-{uuid.uuid4().hex[:6].upper()}",
        )
        self.assertEqual(len(res["worker_errors"]), 1)
        self.assertEqual(res["worker_errors"][0]["company"], "InvalidCo 404")
        self.assertEqual(len(res["ranked_results"]), 3)
        self.assertIn("could not be evaluated", res["coordinator_notice"])
        # Highest stipend among eligible (XYZ Labs = 40000, ABC = 35000, PQR = 30000)
        self.assertEqual(res["ranked_results"][0]["company"], "XYZ Labs")

    def test_worker_retries_transient_crash_then_succeeds(self):
        """A transient worker crash is retried automatically before succeeding."""
        calls = {"count": 0}

        def flaky_eval(usn, opp_id):
            calls["count"] += 1
            if calls["count"] == 1:
                raise RuntimeError("Transient DB timeout")
            return check_eligibility_and_vacancy(usn, opp_id)

        out = _evaluate_preference_worker(
            "Worker Retry",
            "ABC Technologies",
            {"student_id": "1KG21CS045"},
            eval_fn=flaky_eval,
            max_retries=2,
        )
        ev = out["evaluations"][0]
        self.assertEqual(ev["status"], "EVALUATED")
        self.assertEqual(ev["attempts"], 2)
        self.assertTrue(ev["is_eligible"])

    def test_worker_exhausts_retries_marks_worker_error(self):
        """Persistent worker crash exhausts retries and returns WORKER_ERROR."""
        def crashing_eval(usn, opp_id):
            raise RuntimeError("Simulated crash")

        out = _evaluate_preference_worker(
            "Worker Crash",
            "ABC Technologies",
            {"student_id": "1KG21CS045"},
            eval_fn=crashing_eval,
            max_retries=2,
        )
        ev = out["evaluations"][0]
        self.assertEqual(ev["status"], "WORKER_ERROR")
        self.assertEqual(ev["attempts"], 3)
        self.assertFalse(ev["is_eligible"])
        self.assertEqual(ev["available_vacancies"], 0)

    def test_concurrent_coordinator_approvals_prevent_oversell(self):
        """Two concurrent coordinator approvals for a 1-vacancy company only grant 1."""
        comp_name = f"RaceApproval Corp {uuid.uuid4().hex[:6].upper()}"
        opp = create_opportunity(
            "Coordinator",
            {
                "company": comp_name,
                "title": "Backend Intern",
                "domain": "Engineering",
                "total_vacancies": 1,
                "deadline": "2026-12-31",
                "status": "PUBLISHED",
            },
        )
        sub1 = create_submission("1KG21CS045", {"submission_type": "NORMAL", "pref_1_company": comp_name})
        sub2 = create_submission("1KG21CS008", {"submission_type": "NORMAL", "pref_1_company": comp_name})

        barrier = threading.Barrier(2)
        outcomes = []
        lock = threading.Lock()

        def approve_sub(sid):
            barrier.wait()
            try:
                coordinator_review_submission(
                    sid, "APPROVE", "Dr. Ramesh Kulkarni", {"approved_company": comp_name}
                )
                with lock:
                    outcomes.append("APPROVED")
            except ValueError:
                with lock:
                    outcomes.append("REJECTED_FULL")

        t1 = threading.Thread(target=approve_sub, args=(sub1["id"],))
        t2 = threading.Thread(target=approve_sub, args=(sub2["id"],))
        t1.start()
        t2.start()
        t1.join()
        t2.join()

        self.assertEqual(outcomes.count("APPROVED"), 1)
        self.assertEqual(outcomes.count("REJECTED_FULL"), 1)
        final_opp = query_one("SELECT available_vacancies, status FROM opportunities WHERE id = ?", (opp["id"],))
        self.assertEqual(final_opp["available_vacancies"], 0)
        self.assertEqual(final_opp["status"], "CLOSED")
        execute("DELETE FROM internships WHERE submission_id IN (?, ?)", (sub1["id"], sub2["id"]))
        execute("DELETE FROM student_submissions WHERE id IN (?, ?)", (sub1["id"], sub2["id"]))
        execute("DELETE FROM opportunities WHERE id = ?", (opp["id"],))

    def test_concurrent_atomic_decrement_vacancy_no_oversell(self):
        """8 concurrent threads racing for 2 seats must strictly grant 2 and reject 6."""
        opp = create_opportunity(
            "Coordinator",
            {
                "company": f"RaceTest Corp {uuid.uuid4().hex[:6].upper()}",
                "title": "Concurrency Intern",
                "domain": "Systems",
                "location": "Bengaluru",
                "total_vacancies": 2,
                "deadline": "2026-12-31",
                "status": "PUBLISHED",
            },
        )
        opp_id = opp["id"]
        self.assertEqual(opp["available_vacancies"], 2)

        barrier = threading.Barrier(8)
        results = []
        lock = threading.Lock()

        def worker():
            barrier.wait()
            try:
                decrement_vacancy(opp_id)
                with lock:
                    results.append("OK")
            except ValueError:
                with lock:
                    results.append("FULL")

        threads = [threading.Thread(target=worker) for _ in range(8)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()

        self.assertEqual(results.count("OK"), 2)
        self.assertEqual(results.count("FULL"), 6)

        final_opp = query_one("SELECT available_vacancies, filled_vacancies, status FROM opportunities WHERE id = ?", (opp_id,))
        self.assertEqual(final_opp["available_vacancies"], 0)
        self.assertEqual(final_opp["filled_vacancies"], 2)
        self.assertEqual(final_opp["status"], "CLOSED")

        execute("DELETE FROM opportunities WHERE id = ?", (opp_id,))

    def test_sqlite_checkpointer_persists_pending_approval_across_restart(self):
        """Paused approval state must persist in SqliteSaver and reload cleanly on a fresh graph/store."""
        run_id = f"RUN-PERSIST-{uuid.uuid4().hex[:6].upper()}"
        res = run_lab8_langgraph(
            student_usn="1KG21CS045",
            preferences=["ABC Technologies", "XYZ Labs", "PQR Solutions", "DEF AI"],
            run_id=run_id,
        )
        self.assertEqual(res["status"], "PAUSED_FOR_COORDINATOR_APPROVAL")

        # Simulate process restart: clear in-memory dict cache and create fresh SqliteSaver + graph
        dict.clear(lab8_active_runs)
        reloaded_run = PersistentRunStore("lab8").get(run_id)
        self.assertIsNotNone(reloaded_run)
        self.assertEqual(reloaded_run["status"], "PAUSED_FOR_COORDINATOR_APPROVAL")

        fresh_graph = build_lab8_swarm_graph(checkpointer=SqliteSaver())
        state = fresh_graph.get_state({"configurable": {"thread_id": run_id}})
        self.assertEqual(state.next, ("commit",))

    def test_optional_llm_explainer_fallback_and_mocked_llm(self):
        """Explainer uses deterministic fallback offline and Gemini API when configured."""
        old_g = os.environ.pop("GEMINI_API_KEY", None)
        old_o = os.environ.pop("OPENAI_API_KEY", None)
        try:
            res_fb = explain_swarm_outcome(
                "1KG21CS045",
                [{"company": "ABC Technologies", "is_eligible": True, "stipend_monthly": 35000, "available_vacancies": 3}],
                [],
            )
            self.assertEqual(res_fb["source"], "RULE_BASED_FALLBACK")
            self.assertIn("ABC Technologies", res_fb["summary"])

            class _FakeResp:
                def __enter__(self):
                    return self
                def __exit__(self, *args):
                    return False
                def read(self):
                    import json
                    return json.dumps({
                        "candidates": [{"content": {"parts": [{"text": "Eligible for ABC Technologies (3 seats open)."}]}}]
                    }).encode("utf-8")

            os.environ["GEMINI_API_KEY"] = "test-key"
            res_llm = explain_swarm_outcome(
                "1KG21CS045",
                [{"company": "ABC Technologies", "is_eligible": True, "stipend_monthly": 35000, "available_vacancies": 3}],
                [],
                urlopen_fn=lambda req, timeout=8: _FakeResp(),
            )
            self.assertTrue(res_llm["source"].startswith("LLM:gemini/"))
            self.assertIn("ABC Technologies", res_llm["summary"])
        finally:
            os.environ.pop("GEMINI_API_KEY", None)
            if old_g is not None:
                os.environ["GEMINI_API_KEY"] = old_g
            if old_o is not None:
                os.environ["OPENAI_API_KEY"] = old_o


if __name__ == "__main__":
    unittest.main()
