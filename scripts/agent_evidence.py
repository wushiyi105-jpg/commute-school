"""Generate a synthetic agent evidence file for CI artifacts."""

from __future__ import annotations

import json
import os
from pathlib import Path

from commute_school.domain.agent import run_agent_report
from commute_school.domain.facts import build_facts
from commute_school.domain.store import CardStore
from tests.fixture_model import valid_output

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    case = json.loads((ROOT / "examples" / "commute-school-case.json").read_text("utf-8"))
    facts = build_facts(case)
    steps = [
        {"action": "tool", "tool": "commute_overview", "args": {}, "reason": "先读总览"},
        {"action": "tool", "tool": "household_detail", "args": {}, "reason": "核对家庭"},
        {"action": "final", "output": valid_output(facts), "reason": "给出候选与待核实"},
    ]

    def decide(state: dict, trace: list[dict]) -> dict:
        return steps[len(trace)]

    os.environ.setdefault("COMMUTE_SCHOOL_DB", "build/agent-evidence.sqlite3")
    os.environ.setdefault("COMMUTE_SCHOOL_AGENT_EVIDENCE", "build/agent-evidence.json")
    store = CardStore(ROOT / "build" / "agent-evidence.sqlite3")
    record = run_agent_report(case, decide=decide, store=store)
    print(record["report_id"], record["plan_sha256"], record["final_sha256"])


if __name__ == "__main__":
    main()
