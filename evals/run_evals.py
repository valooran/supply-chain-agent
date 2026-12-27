import json
import sys
import time
from datetime import datetime
from pathlib import Path
import argparse
import os
import re

from langfuse import get_client

from supply_agent.agent import run_agent
from supply_agent.mcp_client import call_mcp_tool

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
    for s in case.get("must_contain", []) + case.get("_expected", []):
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

def resolve_expected(key: str) -> list[str]:
    """Ground truth read straight from the data source, at the moment the eval runs."""
    if key == "late_po_numbers":
        return [po["po_number"] for po in call_mcp_tool("list_purchase_orders", {"status": "late"})]
    if key == "below_reorder_products":
        # Odoo names can start with a code like "[FURN_8888] "; agents often leave it out
        return [re.sub(r"^\[.*?\]\s*", "", r["product"]) for r in call_mcp_tool("list_below_reorder", {})]
    raise ValueError(f"Unknown expect_from: {key}")

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", choices=["sample", "odoo"], default="sample")
    parser.add_argument("case_id", nargs="?")
    args = parser.parse_args()

    os.environ["DATA_SOURCE"] = args.source
    cases_file = "cases.json" if args.source == "sample" else "cases_odoo.json"
    today = FROZEN_TODAY if args.source == "sample" else None
    cases = json.loads((EVAL_DIR / cases_file).read_text(encoding="utf-8"))

    results = []
    for case in cases:
        if args.case_id and case["id"] != args.case_id:
            continue
        if "expect_from" in case:
            case["_expected"] = resolve_expected(case["expect_from"])
            if not case["_expected"]:
                print(f"WARN  {case['id']}: ground truth is empty, so this case can't fail")
        start = time.time()
        try:
            answer, messages = run_agent(case["question"], verbose=False,
                                         role=case.get("role", "viewer"), today=today)
            tools = tools_used(messages)
            failures = check(case, answer, tools)
        except Exception as e:
            answer, tools, failures = "", [], [f"crashed: {e}"]
        passed = not failures
        results.append({"id": case["id"], "passed": passed, "failures": failures,
                        "tools": tools, "answer": answer})
        print(f"{'PASS' if passed else 'FAIL'}  {case['id']:<22} {time.time() - start:5.1f}s  {'; '.join(failures)}")

    score = sum(r["passed"] for r in results)
    print(f"\nScore ({args.source}): {score}/{len(results)}")
    out = EVAL_DIR / "results" / f"{args.source}-{datetime.now():%Y%m%d-%H%M%S}.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(results, indent=2), encoding="utf-8")
    get_client().flush()


if __name__ == "__main__":
    main()