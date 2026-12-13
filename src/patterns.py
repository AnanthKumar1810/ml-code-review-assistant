"""
patterns.py
Registry of code anti-patterns detected by the LLM-powered code review assistant.
Mirrors the kinds of patterns CodeLlama fine-tuning would classify.
"""

from dataclasses import dataclass
from typing import List
import re


@dataclass
class AntiPattern:
    id: str
    name: str
    severity: str          # "critical" | "warning" | "info"
    description: str
    regex: str             # Heuristic fallback (LLM is primary)
    fix_hint: str


ANTI_PATTERNS: List[AntiPattern] = [
    AntiPattern(
        id="AP001", name="Bare except clause", severity="warning",
        description="Catches all exceptions including SystemExit and KeyboardInterrupt.",
        regex=r"except\s*:",
        fix_hint="Catch specific exceptions: except (ValueError, TypeError):",
    ),
    AntiPattern(
        id="AP002", name="Mutable default argument", severity="critical",
        description="Default mutable arguments are shared across all calls.",
        regex=r"def\s+\w+\([^)]*=\s*(\[\s*\]|\{\s*\})",
        fix_hint="Use None as default and initialise inside the function.",
    ),
    AntiPattern(
        id="AP003", name="SQL string interpolation", severity="critical",
        description="Vulnerable to SQL injection via string formatting.",
        regex=r'(execute|query)\s*\(\s*[f\"].*%s.*\"|.*\.format\(',
        fix_hint="Use parameterised queries: cursor.execute(sql, (param,))",
    ),
    AntiPattern(
        id="AP004", name="Global variable mutation", severity="warning",
        description="Implicit global mutation makes code hard to test and reason about.",
        regex=r"global\s+\w+",
        fix_hint="Pass state explicitly through function parameters or a class.",
    ),
    AntiPattern(
        id="AP005", name="Hardcoded credentials", severity="critical",
        description="API keys / passwords committed to source code.",
        regex=r"(password|api_key|secret|token)\s*=\s*['\"][^'\"]{6,}['\"]",
        fix_hint="Use environment variables: os.environ['API_KEY']",
    ),
    AntiPattern(
        id="AP006", name="Shadowing built-in name", severity="info",
        description="Reusing names like `list`, `id`, `type` shadows Python builtins.",
        regex=r"\b(list|id|type|input|filter|map|zip)\s*=",
        fix_hint="Rename to a more descriptive, non-conflicting name.",
    ),
    AntiPattern(
        id="AP007", name="Nested loop complexity O(n²)", severity="warning",
        description="Nested loops over the same collection may indicate O(n²) complexity.",
        regex=r"for\s+\w+\s+in\s+(\w+).*\n\s+for\s+\w+\s+in\s+\1",
        fix_hint="Consider a set/dict lookup or sorting+two-pointer for O(n log n).",
    ),
    AntiPattern(
        id="AP008", name="Missing type hints on public API", severity="info",
        description="Public functions without type hints reduce IDE support and readability.",
        regex=r"def\s+[a-z]\w+\([^)]*\)\s*:",
        fix_hint="Add PEP 484 type annotations: def foo(x: int) -> str:",
    ),
]


def heuristic_scan(code: str) -> List[dict]:
    """Regex-based heuristic fallback scan (LLM is the primary detector)."""
    found = []
    for ap in ANTI_PATTERNS:
        try:
            matches = list(re.finditer(ap.regex, code, re.MULTILINE))
        except re.error:
            matches = []
        for m in matches:
            found.append({
                "id": ap.id,
                "name": ap.name,
                "severity": ap.severity,
                "line": code[: m.start()].count("\n") + 1,
                "snippet": code[m.start(): m.end()][:80],
                "fix_hint": ap.fix_hint,
            })
    return found
