"""tests/test_project4.py — Code Review Assistant"""

import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

import pytest
from patterns import heuristic_scan, ANTI_PATTERNS


# ── Anti-pattern registry ────────────────────────────────────────────
def test_registry_not_empty():
    assert len(ANTI_PATTERNS) >= 6


def test_all_patterns_have_required_fields():
    for ap in ANTI_PATTERNS:
        assert ap.id, f"Pattern missing id: {ap}"
        assert ap.name
        assert ap.severity in ("critical", "warning", "info")
        assert ap.regex
        assert ap.fix_hint


# ── Heuristic scanner ────────────────────────────────────────────────
BARE_EXCEPT = """
try:
    risky()
except:
    pass
"""

MUTABLE_DEFAULT = """
def foo(items=[]):
    items.append(1)
    return items
"""

HARDCODED_SECRET = """
api_key = "sk-mysecretkey123"
password = "admin123"
"""

SQL_INJECTION = """
cursor.execute("SELECT * FROM users WHERE id = '%s'" % user_id)
"""

GLOBAL_VAR = """
counter = 0
def inc():
    global counter
    counter += 1
"""

SHADOW_BUILTIN = """
list = [1, 2, 3]
id = "some_id"
"""


def test_detect_bare_except():
    findings = heuristic_scan(BARE_EXCEPT)
    ids = [f["id"] for f in findings]
    assert "AP001" in ids


def test_detect_mutable_default():
    findings = heuristic_scan(MUTABLE_DEFAULT)
    ids = [f["id"] for f in findings]
    assert "AP002" in ids


def test_detect_hardcoded_secret():
    findings = heuristic_scan(HARDCODED_SECRET)
    ids = [f["id"] for f in findings]
    assert "AP005" in ids


def test_detect_global_var():
    findings = heuristic_scan(GLOBAL_VAR)
    ids = [f["id"] for f in findings]
    assert "AP004" in ids


def test_detect_shadow_builtin():
    findings = heuristic_scan(SHADOW_BUILTIN)
    ids = [f["id"] for f in findings]
    assert "AP006" in ids


def test_clean_code_no_findings():
    clean = """
def compute_ndcg(y_true: list, y_pred: list, k: int = 10) -> float:
    import math
    pairs = sorted(zip(y_pred, y_true), reverse=True)[:k]
    dcg = sum((2**r - 1) / math.log2(i + 2) for i, (_, r) in enumerate(pairs))
    return dcg
"""
    findings = heuristic_scan(clean)
    # May find AP008 (missing type hint on outer def), but no critical
    critical = [f for f in findings if f["severity"] == "critical"]
    assert len(critical) == 0


def test_bad_code_file_has_multiple_issues():
    """The sample bad_code.py should trigger at least 4 patterns."""
    sample_path = os.path.join(os.path.dirname(__file__), "..", "samples", "bad_code.py")
    with open(sample_path) as f:
        code = f.read()
    findings = heuristic_scan(code)
    assert len(findings) >= 4, f"Only found {len(findings)} issues in bad_code.py"


def test_finding_has_line_number():
    findings = heuristic_scan(BARE_EXCEPT)
    for f in findings:
        assert "line" in f
        assert isinstance(f["line"], int)
        assert f["line"] >= 1


def test_finding_has_fix_hint():
    findings = heuristic_scan(MUTABLE_DEFAULT)
    for f in findings:
        assert "fix_hint" in f
        assert len(f["fix_hint"]) > 5


def test_ap002_immutable_tuple_default():
    assert not any(hit["id"] == "AP002" for hit in heuristic_scan("def f(options=()): pass"))
    for value in ("[]", "{}", "[ ]", "{ }"):
        assert any(hit["id"] == "AP002" for hit in heuristic_scan(f"def f(options={value}): pass"))
