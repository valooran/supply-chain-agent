import json
import sys
import time
from datetime import datetime
from pathlib import Path

from langfuse import get_client

from supply_agent.agent import run_agent

EVAL_DIR = Path(__file__).parent
FROZEN_TODAY = "2026-11-10"


def tools_used(messages: list) -> list[str]:
    names = []
    for m in messages:
        if m["role"] == "assistant" and not isinstance(m["content"], str):
            for b in m["content"]:
                if getattr(b, "type", None) == "tool_use":
                    names.append(b.name)
    return names


def check(case: dict, answer: str, tools: list[str]) -> list[str]:
    text = answer.lower()
    failures = []
    for s in case.get("must_contain", []):
        if s.lower() not in text:
            failures.append(f"missing '{s}'")
    for s in case.get("must_not_contain", []):
        if s.lower() in text:
            failures.append(f"contains '{s}'")
    options = case.get("must_contain_any")
    if options and not any(s.lower() in text for s in options):
        failures.append(f"none of {options}")
    for t in case.get("expected_tools", []):
        if t not in tools:
            failures.append(f"didn't call {t}")
    for t in case.get("forbidden_tools", []):
        if t in tools:
            failures.append(f"called forbidden {t}")
    return failures


def main():
    cases = json.loads((EVAL_DIR / "cases.json").read_text(encoding="utf-8"))
    only = sys.argv[1] if len(sys.argv) > 1 else None
    results = []
    for case in cases:
        if only and case["id"] != only:
            continue
        start = time.time()
        try:
            answer, messages = run_agent(
                case["question"], verbose=False,
                role=case.get("role", "viewer"), today=FROZEN_TODAY,
            )
            tools = tools_used(messages)
            failures = check(case, answer, tools)
        except Exception as e:
            answer, tools, failures = "", [], [f"crashed: {e}"]
        passed = not failures
        results.append({"id": case["id"], "passed": passed, "failures": failures,
                        "tools": tools, "answer": answer})
        print(f"{'PASS' if passed else 'FAIL'}  {case['id']:<20} {time.time() - start:5.1f}s  {'; '.join(failures)}")

    score = sum(r["passed"] for r in results)
    print(f"\nScore: {score}/{len(results)}")
    out = EVAL_DIR / "results" / f"{datetime.now():%Y%m%d-%H%M%S}.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(results, indent=2), encoding="utf-8")
    get_client().flush()


if __name__ == "__main__":
    main()