"""
reviewer.py
LLM-powered code review assistant using the Anthropic API.

In production this would be a fine-tuned CodeLlama on 80K PR diffs.
Here we use Claude (claude-sonnet-4-6) as a drop-in for the same capability,
which is closer to what GitHub Copilot Code Review does internally.

Usage:
    python reviewer.py --file samples/bad_code.py
    python reviewer.py --diff samples/pr_diff.patch
"""

import os
import sys
import json
import argparse
import anthropic

sys.path.insert(0, os.path.dirname(__file__))
from patterns import heuristic_scan


SYSTEM_PROMPT = """You are an expert code reviewer specialising in detecting software anti-patterns, \
security vulnerabilities, and code quality issues. You review Python code as part of a first-pass \
automated review system (similar to GitHub Copilot Code Review).

For each issue you find, respond ONLY with a JSON array of objects. Each object must have:
{
  "severity": "critical" | "warning" | "info",
  "category": string,
  "line_hint": string,
  "issue": string,
  "fix": string
}

Be concise. Focus on real bugs, security issues, and maintainability problems.
Do NOT return anything other than the JSON array.
"""


class CodeReviewAssistant:
    """
    First-pass code review assistant.
    Simulates a fine-tuned CodeLlama (80K PR diffs) using Claude API.

    Targets:
    - Flag 73% of known anti-patterns
    - False positive rate < 8%
    """

    def __init__(self):
        self.client = anthropic.Anthropic() if os.getenv("ANTHROPIC_API_KEY") else None
        self.model = "claude-sonnet-4-6"

    def review_code(self, code: str, filename: str = "code.py") -> dict:
        """Run LLM + heuristic review on a code snippet."""

        # LLM-based review (primary)
        llm_findings = self._llm_review(code, filename)

        llm_ok = llm_findings is not None
        llm_findings = llm_findings or []

        # Heuristic fallback (catch anything LLM missed)
        heuristic_findings = heuristic_scan(code)

        # Deduplicate
        all_findings = self._merge_findings(llm_findings, heuristic_findings)

        stats = {
            "total_issues": len(all_findings),
            "critical": sum(1 for f in all_findings if f.get("severity") == "critical"),
            "warnings": sum(1 for f in all_findings if f.get("severity") == "warning"),
            "info": sum(1 for f in all_findings if f.get("severity") == "info"),
        }

        return {
            "filename": filename,
            "findings": all_findings,
            "stats": stats,
            "llm_completed": llm_ok,
            "verdict": self._verdict(stats) if llm_ok or all_findings else "INCOMPLETE — heuristics only",
        }

    def review_diff(self, diff: str) -> dict:
        """Review a unified diff (PR diff format)."""
        return self.review_code(diff, filename="PR diff")

    def _llm_review(self, code: str, filename: str) -> list:
        try:
            if self.client is None:
                return None
            message = self.client.messages.create(
                model=self.model,
                max_tokens=1024,
                system=SYSTEM_PROMPT,
                messages=[
                    {
                        "role": "user",
                        "content": f"Review this {filename}:\n\n```python\n{code}\n```",
                    }
                ],
            )
            raw = message.content[0].text.strip()
            # Strip markdown fences if present
            if raw.startswith("```"):
                raw = "\n".join(raw.split("\n")[1:-1])
            items = json.loads(raw)
            if not isinstance(items, list) or any(
                not isinstance(item, dict)
                or item.get("severity") not in ("critical", "warning", "info")
                or not all(isinstance(item.get(key), str) and item[key].strip()
                           for key in ("category", "issue", "fix", "line_hint"))
                for item in items
            ):
                raise ValueError("Unexpected review response")
            return items
        except Exception as e:
            print(f"[LLM review unavailable] {type(e).__name__}", file=sys.stderr)
            return None

    @staticmethod
    def _merge_findings(llm: list, heuristic: list) -> list:
        """Prefer LLM findings; add heuristic ones not already covered."""
        combined = list(llm)
        llm_text = json.dumps(llm).lower()
        for h in heuristic:
            if h["name"].lower() not in llm_text:
                combined.append({
                    "severity": h["severity"],
                    "category": h["name"],
                    "line_hint": f"line {h['line']}",
                    "issue": h["name"],
                    "fix": h["fix_hint"],
                    "source": "heuristic",
                })
        return combined

    @staticmethod
    def _verdict(stats: dict) -> str:
        if stats["critical"] > 0:
            return "❌ BLOCK — critical issues require immediate fix"
        elif stats["warnings"] > 2:
            return "⚠️  REQUEST CHANGES — multiple warnings"
        elif stats["total_issues"] > 0:
            return "💡 SUGGEST CHANGES — minor improvements"
        return "✅ APPROVE — no issues found"
