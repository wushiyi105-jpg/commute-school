"""Facts tests: distances, scores, eligibility and verification items."""
from __future__ import annotations

import copy
import json
from pathlib import Path
from typing import Any

import pytest

from commute_school.domain import spec
from commute_school.domain.facts import FactsError, build_facts

ROOT = Path(__file__).resolve().parents[1]
SAMPLE = ROOT / "examples" / "commute-school-case.json"


def _case() -> dict[str, Any]:
    return copy.deepcopy(json.loads(SAMPLE.read_text(encoding="utf-8")))


def _by_id(facts: dict[str, Any], item_id: str) -> dict[str, Any]:
    return next(item for item in facts["items"] if item["item_id"] == item_id)


def test_sample_counts(sample_facts: dict[str, Any]) -> None:
    counts = sample_facts["counts"]
    assert counts["schools"] == 3
    assert counts["routes"] == 4
    assert counts["items"] == 6
    assert counts["blocking"] == 4
    assert counts["reminders"] == 2
    assert counts["parts"] == 4
    assert counts["rules"] == 5


def test_sample_scores(sample_facts: dict[str, Any]) -> None:
    scores = {entry["school_id"]: entry["score"] for entry in sample_facts["shortlist"]}
    assert scores == {"SYN-SCH-01": 72.8, "SYN-SCH-02": 58.9, "SYN-SCH-03": 69.1}
    assert sample_facts["totals"]["score"] == 58.9
    assert sample_facts["totals"]["score_text"] == "58.9 分"


def test_shortlist_order(sample_facts: dict[str, Any]) -> None:
    ranks = [(entry["rank"], entry["school_id"]) for entry in sample_facts["shortlist"]]
    assert ranks == [(1, "SYN-SCH-01"), (2, "SYN-SCH-03"), (3, "SYN-SCH-02")]
    assert sample_facts["shortlist_ids"] == ["SYN-SCH-01", "SYN-SCH-03", "SYN-SCH-02"]


def test_primary_skips_ineligible(sample_facts: dict[str, Any]) -> None:
    assert sample_facts["primary"]["school_id"] == "SYN-SCH-02"
    assert sample_facts["primary_eligible"] is True
    assert sample_facts["primary"]["rank"] == 3
    assert sample_facts["level"] == "C"
    assert sample_facts["verdict"] == "暂不定校，需调整方案"


def test_composition_matches_total(sample_facts: dict[str, Any]) -> None:
    parts = sample_facts["composition"]
    assert [part["part_key"] for part in parts] == list(spec.PART_ORDER)
    assert [part["score"] for part in parts] == [22.9, 18.0, 12.0, 6.0]
    assert parts[0]["score_text"] == "22.9 / 40"
    assert parts[3]["score_text"] == "6.0 / 10"
    assert sum(part["score"] for part in parts) == 58.9


def test_item_ids_order(sample_facts: dict[str, Any]) -> None:
    assert sample_facts["item_ids"] == [
        "TM-01",
        "CT-01",
        "CT-02",
        "EN-01",
        "XF-01",
        "BF-01",
    ]


def test_blocking_flags(sample_facts: dict[str, Any]) -> None:
    assert _by_id(sample_facts, "TM-01")["blocking"] is True
    assert _by_id(sample_facts, "EN-01")["blocking"] is True
    assert _by_id(sample_facts, "XF-01")["blocking"] is False
    assert _by_id(sample_facts, "BF-01")["blocking"] is False


def test_time_score_curve() -> None:
    from commute_school.domain.facts import _time_score

    assert _time_score(15.0, 25.0) == 40.0
    assert _time_score(25.0, 25.0) == pytest.approx(28.6, abs=0.05)
    assert _time_score(50.0, 25.0) == 0.0
    assert _time_score(60.0, 25.0) == 0.0


def test_route_minutes_uses_speed_overhead_and_transfer(sample_facts: dict[str, Any]) -> None:
    bus = next(
        school for school in sample_facts["schools"] if school["school_id"] == "SYN-SCH-02"
    )
    route = bus["routes"][0]
    assert route["minutes"] == 30.0
    assert bus["mode_allowed"]["R-03"] is True


def test_disallowed_mode_route_is_ignored(sample_facts: dict[str, Any]) -> None:
    first = sample_facts["schools"][0]
    assert first["mode_allowed"]["R-02"] is False
    entry = next(
        entry for entry in sample_facts["shortlist"] if entry["school_id"] == "SYN-SCH-01"
    )
    assert entry["route_id"] == "R-01"
    assert entry["minutes"] == 21.3


def test_buffer_item_when_tight(sample_facts: dict[str, Any]) -> None:
    item = _by_id(sample_facts, "BF-01")
    assert item["school_id"] == "SYN-SCH-02"
    assert item["value_text"] == "缓冲 0 分钟 / 要求 5 分钟"
    assert item["anchors"] == ["0 分钟", "5 分钟"]


def test_catchment_items(sample_facts: dict[str, Any]) -> None:
    assert _by_id(sample_facts, "CT-01")["value_text"].startswith("共享学区：")
    assert _by_id(sample_facts, "CT-02")["school_id"] == "SYN-SCH-03"
    assert _by_id(sample_facts, "CT-02")["value_text"].startswith("划片外：")


def test_enroll_item_carries_years(sample_facts: dict[str, Any]) -> None:
    item = _by_id(sample_facts, "EN-01")
    assert item["anchors"] == ["2.5 年", "3 年"]
    assert item["school_id"] == "SYN-SCH-01"


def test_allowed_numbers_cover_scores(sample_facts: dict[str, Any]) -> None:
    allowed = set(sample_facts["allowed_numbers"])
    for value in (58.9, 72.8, 69.1, 22.9, 21.3, 30.0):
        assert value in allowed


def test_no_eligible_school_keeps_primary_ineligible() -> None:
    case = _case()
    case["facts"]["household"]["residence_years"] = 0.5
    case["facts"]["schools"][1]["required_years"] = 2
    case["facts"]["schools"][2]["catchment"] = "out"
    facts = build_facts(case)
    assert facts["primary_eligible"] is False
    assert facts["level"] == "C"
    assert facts["verdict"] == "无确定可报学校，需扩大学区范围"


def test_red_alert_alone_flags_enroll() -> None:
    case = _case()
    case["facts"]["household"]["residence_years"] = 3.5
    facts = build_facts(case)
    item = next(item for item in facts["items"] if item["kind"] == spec.KIND_ENROLL)
    assert "红色预警" in item["value_text"]
    assert item["blocking"] is True


INVALID = [
    ("no-schools", lambda c: c["facts"].pop("schools"), "schools"),
    (
        "one-school",
        lambda c: c["facts"].update({"schools": c["facts"]["schools"][:1]}),
        "at least two",
    ),
    (
        "bad-catchment",
        lambda c: c["facts"]["schools"][0].update({"catchment": "boundary"}),
        "catchment",
    ),
    (
        "bad-alert",
        lambda c: c["facts"]["schools"][0].update({"alert_level": "orange"}),
        "alert_level",
    ),
    (
        "duplicate-school",
        lambda c: c["facts"]["schools"][1].update({"school_id": "SYN-SCH-01"}),
        "duplicate school_id",
    ),
    (
        "no-allowed-mode",
        lambda c: c["facts"]["schools"][0]["routes"][0].update({"mode": "bike"}),
        "allowed mode",
    ),
    (
        "bad-time",
        lambda c: c["facts"]["household"].update({"departure_time": "7点半"}),
        "HH:MM",
    ),
    (
        "zero-distance",
        lambda c: c["facts"]["schools"][0]["routes"][0].update({"distance_km": 0}),
        "distance_km",
    ),
    (
        "unknown-mode",
        lambda c: c["facts"]["schools"][0]["routes"][0].update({"mode": "tram"}),
        "mode",
    ),
    (
        "duplicate-route",
        lambda c: c["facts"]["schools"][0]["routes"][1].update({"route_id": "R-01"}),
        "duplicate route_id",
    ),
]


@pytest.mark.parametrize("name,change,message", INVALID, ids=[row[0] for row in INVALID])
def test_invalid_cases_are_rejected(name: str, change: Any, message: str) -> None:
    case = _case()
    change(case)
    with pytest.raises(FactsError) as excinfo:
        build_facts(case)
    assert message in str(excinfo.value)


def test_missing_household_field_is_rejected() -> None:
    case = _case()
    case["facts"]["household"].pop("tolerance_minutes")
    with pytest.raises(FactsError) as excinfo:
        build_facts(case)
    assert "tolerance_minutes" in str(excinfo.value)
