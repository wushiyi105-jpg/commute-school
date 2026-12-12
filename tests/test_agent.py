"""Stage C tests: read-only tools, tool-or-final plan, replay and pages."""

from __future__ import annotations

import json

import pytest
from fastapi.testclient import TestClient

from commute_school.domain.agent import confirm_agent, run_agent_report
from commute_school.domain.engine import TamperError
from commute_school.domain.facts import build_facts
from commute_school.domain.plan import PlanError
from commute_school.domain.store import CardStore
from commute_school.domain.tools import ToolArgumentError, ToolNotFoundError, ToolRegistry
from commute_school.iface.web import app
from tests.fixture_model import valid_output

client = TestClient(app)


def test_seven_tools_and_argument_errors(sample_case: dict, sample_facts: dict) -> None:
    registry = ToolRegistry(sample_facts, sample_case["sources"])
    assert len(registry.describe()) == 7
    overview = registry.call("commute_overview", {})["observation"]
    assert overview["household"]["household_id"] == sample_facts["household"]["household_id"]
    household = registry.call("household_detail", {})["observation"]
    assert household["address"] == sample_facts["household"]["address"]
    first = sample_facts["schools"][0]
    school = registry.call("school_detail", {"school_id": first["school_id"]})["observation"]
    assert school["name"] == first["name"] and school["routes"]
    route = registry.call(
        "route_detail", {"school_id": sample_facts["shortlist"][0]["school_id"]}
    )["observation"]
    assert route["minutes_text"]
    item = registry.call("item_detail", {"item_id": sample_facts["item_ids"][0]})["observation"]
    assert item["kind"] in {"TIME", "CATCH", "ENROLL", "TRANSFER", "BUFFER"}
    part = registry.call(
        "part_detail", {"part_key": sample_facts["composition"][0]["part_key"]}
    )["observation"]
    assert part["score_text"]
    source = registry.call("source_lookup", {"source_id": "S1"})["observation"]
    assert source["version"]
    with pytest.raises(ToolNotFoundError):
        registry.call("missing", {})
    with pytest.raises(ToolArgumentError):
        registry.call("item_detail", {"item_id": "NOPE"})
    with pytest.raises(ToolArgumentError):
        registry.call("commute_overview", {"x": 1})


def test_plan_requires_two_distinct_tools(sample_case: dict, tmp_path) -> None:
    facts = build_facts(sample_case)
    store = CardStore(tmp_path / "plans.sqlite3")
    steps = iter(
        [
            {"action": "tool", "tool": "commute_overview", "args": {}, "reason": "总览"},
            {"action": "final", "output": valid_output(facts), "reason": "结论"},
        ]
    )
    with pytest.raises(PlanError):
        run_agent_report(sample_case, decide=lambda state, trace: next(steps), store=store)


def test_agent_run_and_confirm_replay(sample_case: dict, tmp_path) -> None:
    facts = build_facts(sample_case)
    store = CardStore(tmp_path / "plans.sqlite3")
    steps = iter(
        [
            {"action": "tool", "tool": "commute_overview", "args": {}, "reason": "总览"},
            {"action": "tool", "tool": "household_detail", "args": {}, "reason": "家庭"},
            {"action": "final", "output": valid_output(facts), "reason": "结论"},
        ]
    )
    record = run_agent_report(sample_case, decide=lambda state, trace: next(steps), store=store)
    assert record["status"] == "model_validated"
    assert record["agent_plan"]["summary"]["tools"] == ["commute_overview", "household_detail"]
    assert len(record["plan_sha256"]) == 64
    assert len(record["final_sha256"]) == 64
    assert confirm_agent(record["report_id"], store)["status"] == "confirmed"


def test_confirm_rejects_tampered_observation(sample_case: dict, tmp_path) -> None:
    facts = build_facts(sample_case)
    store = CardStore(tmp_path / "plans.sqlite3")
    steps = iter(
        [
            {"action": "tool", "tool": "commute_overview", "args": {}, "reason": "总览"},
            {"action": "tool", "tool": "household_detail", "args": {}, "reason": "家庭"},
            {"action": "final", "output": valid_output(facts), "reason": "结论"},
        ]
    )
    record = run_agent_report(sample_case, decide=lambda state, trace: next(steps), store=store)
    plan = record["marks"]["agent_plan"]
    plan["trace"][0]["observation"]["as_of"] = "2099-01-01"
    store.save({**record, "marks": {**record["marks"], "agent_plan": plan}})
    with pytest.raises(TamperError):
        confirm_agent(record["report_id"], store)


def test_agent_http_and_pages(
    model_env, model_state, sample_case: dict, tmp_path, monkeypatch
) -> None:
    monkeypatch.setenv("COMMUTE_SCHOOL_DB", str(tmp_path / "web.sqlite3"))
    facts = build_facts(sample_case)
    model_state.queue = [
        json.dumps(
            {"action": "tool", "tool": "commute_overview", "args": {}, "reason": "总览"},
            ensure_ascii=False,
        ),
        json.dumps(
            {"action": "tool", "tool": "household_detail", "args": {}, "reason": "家庭"},
            ensure_ascii=False,
        ),
        json.dumps(
            {"action": "final", "output": valid_output(facts), "reason": "结论"},
            ensure_ascii=False,
        ),
    ]
    response = client.post("/agent/reports", json=sample_case)
    assert response.status_code == 200
    body = response.json()
    assert body["steps"] == 3
    assert body["tools"] == ["commute_overview", "household_detail"]
    for path in ("/", "/workbench", "/intake", "/reports-page", "/agent", "/settings", "/about"):
        assert client.get(path).status_code == 200
    assert client.get(body["page"]).status_code == 200
    assert client.get("/static/app.css").status_code == 200


def test_agent_endpoint_maps_plan_error(model_env, model_state, sample_case: dict) -> None:
    model_state.queue = [
        json.dumps(
            {
                "action": "final",
                "output": valid_output(build_facts(sample_case)),
                "reason": "跳步",
            },
            ensure_ascii=False,
        )
    ]
    response = client.post("/agent/reports", json=sample_case)
    assert response.status_code == 422
    assert "final before any successful tool call" in response.json()["detail"]
