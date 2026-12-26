"""
Regression tests for security fixes and fail-closed worker/profile behavior.
"""

import os
import sys
import unittest
import uuid

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import config
from core.auth import authenticate_user, hash_password
from database.db import execute, query_one
from aura.swarm_workflow import _evaluate_preference_worker, run_lab8_langgraph


class TestSecurityAndFallbacks(unittest.TestCase):

    def test_no_hardcoded_api_key_or_default_mcp_token(self):
        """Config must not ship hardcoded RapidAPI secrets or static fallback MCP tokens."""
        self.assertFalse(getattr(config, "RAPIDAPI_KEY", ""))
        self.assertIsNone(os.environ.get("INTERNTRACK_GOVERNED_MCP_TOKEN") or config.INTERNTRACK_GOVERNED_MCP_TOKEN)

    def test_password_hashing_and_verification(self):
        """Passwords must be stored as salted hashes and plaintext matches rejected."""
        pw_hash = hash_password("SecurePass#2026")
        self.assertNotEqual(pw_hash, "SecurePass#2026")
        self.assertTrue(pw_hash.startswith(("scrypt:", "pbkdf2:")))

        coord = authenticate_user("coordinator@kletech.ac.in", "coord123")
        self.assertIsNotNone(coord)
        self.assertEqual(coord["role"], "COORDINATOR")

        self.assertIsNone(authenticate_user("coordinator@kletech.ac.in", "wrongpass"))
        # Also verify raw hash string itself does not authenticate
        stored = query_one("SELECT password_hash FROM users WHERE email = ?", ("coordinator@kletech.ac.in",))
        self.assertIsNone(authenticate_user("coordinator@kletech.ac.in", stored["password_hash"]))

    def test_missing_opportunity_fails_closed(self):
        """An unknown opportunity must mark WORKER_ERROR and is_eligible=False, not fabricate vacancies/stipend."""
        res = _evaluate_preference_worker(
            "Worker Missing Opp",
            "NonExistent Unicorn Corp 9999",
            {"student_id": "1KG21CS045"}
        )
        ev = res["evaluations"][0]
        trace = res["execution_trace"][0]
        self.assertEqual(ev["status"], "WORKER_ERROR")
        self.assertFalse(ev["is_eligible"])
        self.assertEqual(ev["available_vacancies"], 0)
        self.assertEqual(ev["stipend_monthly"], 0.0)
        self.assertEqual(trace["status"], "WORKER_ERROR")
        self.assertFalse(trace["is_eligible"])
        self.assertEqual(trace["available_vacancies"], 0)

    def test_missing_student_profile_does_not_default_to_8_5_cgpa(self):
        """Missing student profile must fail closed instead of inventing CGPA 8.5."""
        swarm = run_lab8_langgraph(
            student_usn="UNKNOWN_USN_XYZ",
            preferences=["ABC Technologies", "XYZ Labs", "PQR Solutions", "DEF AI"],
            run_id=f"RUN-NOSTUD-{uuid.uuid4().hex[:6].upper()}"
        )
        self.assertEqual(len(swarm["ranked_results"]), 0)
        self.assertEqual(len(swarm["worker_errors"]), 4)
        for item in swarm["evaluations"]:
            self.assertEqual(item["status"], "WORKER_ERROR")
            self.assertFalse(item["is_eligible"])
            self.assertEqual(item["available_vacancies"], 0)


if __name__ == "__main__":
    unittest.main()
