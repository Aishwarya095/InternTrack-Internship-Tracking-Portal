"""
INTERNTRACK — Optional LLM Explanation Node
Generates concise natural-language rationales for why a candidate is eligible,
ineligible, or excluded from a preference ranking. Uses GEMINI_API_KEY or
OPENAI_API_KEY from environment variables when available, and falls back
transparently to a deterministic explanation when offline/unconfigured.
"""

import json
import os
import urllib.request
from typing import Any, Dict, List, Optional


def _deterministic_summary(
    student_usn: str,
    ranked_results: List[Dict[str, Any]],
    worker_errors: List[Dict[str, Any]],
) -> str:
    if not ranked_results and worker_errors:
        return (
            f"Candidate {student_usn}: all {len(worker_errors)} preference evaluations failed "
            f"({', '.join(str(w.get('company')) for w in worker_errors)}). Human review required."
        )

    eligible = [r for r in ranked_results if r.get("is_eligible")]
    ineligible = [r for r in ranked_results if not r.get("is_eligible")]

    parts = []
    if eligible:
        top = eligible[0]
        parts.append(
            f"Top recommendation for {student_usn}: {top['company']} "
            f"(stipend ₹{int(top.get('stipend_monthly') or 0)}/mo, "
            f"{top.get('available_vacancies', 0)} open seats)."
        )
    else:
        parts.append(f"No eligible corporate preferences found for {student_usn}.")

    if ineligible:
        reasons = "; ".join(
            f"{r['company']} ({r.get('status_explanation', 'criteria not met')})"
            for r in ineligible[:2]
        )
        parts.append(f"Ineligible: {reasons}.")

    if worker_errors:
        parts.append(
            f"{len(worker_errors)} preference(s) excluded due to WORKER_ERROR."
        )

    return " ".join(parts)


def explain_swarm_outcome(
    student_usn: str,
    ranked_results: List[Dict[str, Any]],
    worker_errors: List[Dict[str, Any]],
    urlopen_fn=None,
) -> Dict[str, str]:
    """
    Produces a coordinator-ready explanation of eligibility and ranking outcomes.
    Uses Gemini or OpenAI when API keys are set in environment; otherwise returns
    a deterministic rule-based explanation with explicit source provenance.
    """
    fallback_text = _deterministic_summary(student_usn, ranked_results, worker_errors)
    gemini_key = os.environ.get("GEMINI_API_KEY", "").strip()
    openai_key = os.environ.get("OPENAI_API_KEY", "").strip()

    if not gemini_key and not openai_key:
        return {"summary": fallback_text, "source": "RULE_BASED_FALLBACK"}

    prompt = (
        f"Summarize internship swarm screening in 2 concise factual sentences for a faculty coordinator.\n"
        f"Student USN: {student_usn}\n"
        f"Ranked Valid Results: {json.dumps(ranked_results[:4], default=str)}\n"
        f"Worker Errors: {json.dumps(worker_errors, default=str)}"
    )
    opener = urlopen_fn or urllib.request.urlopen

    try:
        if gemini_key:
            model = os.environ.get("GEMINI_MODEL", "gemini-2.0-flash")
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={gemini_key}"
            body = json.dumps({"contents": [{"parts": [{"text": prompt}]}]}).encode("utf-8")
            req = urllib.request.Request(url, data=body, headers={"Content-Type": "application/json"}, method="POST")
            with opener(req, timeout=8) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                text = data["candidates"][0]["content"]["parts"][0]["text"].strip()
                if text:
                    return {"summary": text, "source": f"LLM:gemini/{model}"}

        if openai_key:
            model = os.environ.get("OPENAI_MODEL", "gpt-4o-mini")
            url = "https://api.openai.com/v1/chat/completions"
            body = json.dumps({
                "model": model,
                "messages": [{"role": "user", "content": prompt}],
                "max_tokens": 140,
            }).encode("utf-8")
            req = urllib.request.Request(
                url,
                data=body,
                headers={"Content-Type": "application/json", "Authorization": f"Bearer {openai_key}"},
                method="POST",
            )
            with opener(req, timeout=8) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                text = data["choices"][0]["message"]["content"].strip()
                if text:
                    return {"summary": text, "source": f"LLM:openai/{model}"}
    except Exception:
        pass

    return {"summary": fallback_text, "source": "RULE_BASED_FALLBACK"}
