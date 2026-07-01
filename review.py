"""
review.py
CLI for the LLM-powered code review assistant.

Usage:
    python review.py --file samples/bad_code.py
    python review.py --file samples/bad_code.py --json
    python review.py --diff samples/pr_diff.patch
"""

import argparse
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "src"))
from reviewer import CodeReviewAssistant


SEVERITY_ICONS = {"critical": "🔴", "warning": "🟡", "info": "🔵"}


def print_report(result: dict):
    print(f"\n{'='*60}")
    print(f"  📋 Code Review Report: {result['filename']}")
    print(f"{'='*60}")
    print(f"  Verdict: {result['verdict']}")
    print(f"  Issues : {result['stats']['total_issues']} "
          f"(🔴{result['stats']['critical']} critical "
          f"🟡{result['stats']['warnings']} warnings "
          f"🔵{result['stats']['info']} info)")
    print(f"{'='*60}\n")

    for i, finding in enumerate(result["findings"], 1):
        sev = finding.get("severity", "info")
        icon = SEVERITY_ICONS.get(sev, "⚪")
        print(f"  [{i}] {icon} {finding.get('category', 'Issue')} [{sev.upper()}]")
        if finding.get("line_hint"):
            print(f"       📍 {finding['line_hint']}")
        print(f"       Problem : {finding.get('issue', '')}")
        print(f"       Fix     : {finding.get('fix', '')}")
        print()


def main():
    p = argparse.ArgumentParser(description="LLM Code Review Assistant")
    p.add_argument("--file", help="Python file to review")
    p.add_argument("--diff", help="Unified diff / PR patch to review")
    p.add_argument("--json", action="store_true", help="Output raw JSON")
    args = p.parse_args()

    if not args.file and not args.diff:
        p.print_help(); return

    reviewer = CodeReviewAssistant()

    if args.file:
        with open(args.file) as f:
            code = f.read()
        result = reviewer.review_code(code, filename=os.path.basename(args.file))
    else:
        with open(args.diff) as f:
            diff = f.read()
        result = reviewer.review_diff(diff)

    if args.json:
        print(json.dumps(result, indent=2))
    else:
        print_report(result)


if __name__ == "__main__":
    main()
