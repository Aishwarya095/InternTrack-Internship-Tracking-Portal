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
from aura.swarm_workflow import build_lab8_swarm_graph, lab8_active_runs, run_lab8_langgraph
from database.db import execute, query_one
from workflows.opportunities import check_eligibility_and_vacancy, create_opportunity, decrement_vacancy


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
        self.assertEqual(len(res["eligible_ranked"]), 3)
        # Highest stipend among eligible (XYZ Labs = 40000, ABC = 35000, PQR = 30000)
        self.assertEqual(res["eligible_ranked"][0]["company"], "XYZ Labs")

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


if __name__ == "__main__":
    unittest.main()
