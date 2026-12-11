"""Deterministic commute scoring and verification items for the comparison card."""
from __future__ import annotations

import re
from typing import Any

from commute_school.domain import spec


class FactsError(ValueError):
    """Raised when the case facts cannot be turned into a commute comparison."""


def _num(value: Any, field: str, *, minimum: float = 0.0) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise FactsError(f"{field} must be a number")
    number = float(value)
    if number < minimum:
        raise FactsError(f"{field} must be >= {minimum}")
    return number


def _int(value: Any, field: str, *, minimum: int = 0) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise FactsError(f"{field} must be an integer")
    if value < minimum:
        raise FactsError(f"{field} must be >= {minimum}")
    return value


def _text(value: Any, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise FactsError(f"{field} must be a non-empty string")
    return value.strip()


def _obj(value: Any, field: str) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise FactsError(f"{field} must be an object")
    return value


def _pick(source: dict[str, Any], key: str, field: str) -> Any:
    if key not in source:
        raise FactsError(f"missing field: {field}.{key}")
    return source[key]


def _fmt(value: float) -> str:
    return f"{value:g}"


def _hhmm(value: Any, field: str) -> tuple[str, int]:
    text = _text(value, field)
    match = re.fullmatch(r"(\d{1,2}):(\d{2})", text)
    if not match:
        raise FactsError(f"{field} must look like HH:MM")
    hour, minute = int(match.group(1)), int(match.group(2))
    if hour > 23 or minute > 59:
        raise FactsError(f"{field} is not a valid time")
    return text, hour * 60 + minute


def _routes(raw: Any, school_id: str) -> list[dict[str, Any]]:
    if not isinstance(raw, list) or not raw:
        raise FactsError(f"school {school_id} routes must be a non-empty array")
    routes: list[dict[str, Any]] = []
    seen: set[str] = set()
    for index, item in enumerate(raw):
        route = _obj(item, f"{school_id}.routes[{index}]")
        route_id = _text(_pick(route, "route_id", "route"), "route_id")
        if route_id in seen:
            raise FactsError(f"duplicate route_id in {school_id}: {route_id}")
        seen.add(route_id)
        mode = _text(_pick(route, "mode", "route"), "route mode")
        if mode not in spec.MODES:
            raise FactsError(f"{school_id}.{route_id} mode must be one of {list(spec.MODES)}")
        distance = round(_num(_pick(route, "distance_km", "route"), "distance_km", minimum=0.1), 1)
        transfers = _int(route.get("transfers", 0), "transfers")
        overhead = round(
            _num(
                route.get("overhead_minutes", spec.MODE_DEFAULT_OVERHEAD[mode]),
                "overhead_minutes",
            ),
            1,
        )
        minutes = round(
            distance / spec.MODE_SPEEDS_KPH[mode] * 60
            + overhead
            + spec.TRANSFER_PENALTY_MINUTES * transfers,
            1,
        )
        routes.append(
            {
                "route_id": route_id,
                "mode": mode,
                "mode_label": spec.MODE_LABELS[mode],
                "distance_km": distance,
                "transfers": transfers,
                "overhead_minutes": overhead,
                "minutes": minutes,
            }
        )
    return routes


def _schools(raw: Any) -> list[dict[str, Any]]:
    if not isinstance(raw, list) or len(raw) < 2:
        raise FactsError("facts.schools must list at least two schools")
    schools: list[dict[str, Any]] = []
    seen: set[str] = set()
    for index, item in enumerate(raw):
        school = _obj(item, f"schools[{index}]")
        school_id = _text(_pick(school, "school_id", "school"), "school_id")
        if school_id in seen:
            raise FactsError(f"duplicate school_id: {school_id}")
        seen.add(school_id)
        catchment = _text(_pick(school, "catchment", "school"), "catchment")
        if catchment not in spec.CATCHMENTS:
            raise FactsError(f"{school_id} catchment must be one of {list(spec.CATCHMENTS)}")
        alert = _text(_pick(school, "alert_level", "school"), "alert_level")
        if alert not in spec.ALERT_LABELS:
            raise FactsError(f"{school_id} alert_level must be one of {list(spec.ALERT_LABELS)}")
        start_text, start_minutes = _hhmm(_pick(school, "start_time", "school"), "start_time")
        schools.append(
            {
                "school_id": school_id,
                "name": _text(_pick(school, "name", "school"), "school name"),
                "catchment": catchment,
                "catchment_label": spec.CATCHMENT_LABELS[catchment],
                "catchment_note": _text(
                    _pick(school, "catchment_note", "school"), "catchment_note"
                ),
                "alert_level": alert,
                "alert_label": spec.ALERT_LABELS[alert],
                "required_years": round(
                    _num(_pick(school, "required_years", "school"), "required_years"), 1
                ),
                "start_time": start_text,
                "start_minutes": start_minutes,
                "routes": _routes(_pick(school, "routes", "school"), school_id),
            }
        )
    return schools


def _time_score(minutes: float, tolerance: float) -> float:
    span = (spec.TIME_ZERO_FACTOR - spec.TIME_FAST_FACTOR) * tolerance
    ratio = (spec.TIME_ZERO_FACTOR * tolerance - minutes) / span
    ratio = max(0.0, min(1.0, ratio))
    return round(ratio * spec.W_TIME, 1)


def _item(
    kind: str,
    index: int,
    school: dict[str, Any],
    value_text: str,
    evidence: str,
    anchors: list[str],
    numbers: dict[str, float],
    *,
    basis: str,
) -> dict[str, Any]:
    reason_code = spec.REASON_CODES[kind]
    return {
        "item_id": f"{spec.KIND_PREFIX[kind]}-{index:02d}",
        "kind": kind,
        "label": spec.KIND_LABELS[kind],
        "school_id": school["school_id"],
        "school_name": school["name"],
        "reason_code": reason_code,
        "reason_label": spec.REASON_LABELS[reason_code],
        "rule_code": spec.RULE_BY_KIND[kind],
        "blocking": kind in spec.BLOCKING_KINDS,
        "value_text": value_text,
        "evidence": evidence,
        "anchors": anchors,
        "numbers": numbers,
        "basis": basis,
    }


def build_facts(case: dict[str, Any]) -> dict[str, Any]:
    facts = _obj(_pick(case, "facts", "facts"), "facts")
    household = _obj(_pick(facts, "household", "facts"), "household")
    schools = _schools(_pick(facts, "schools", "facts"))

    household_id = _text(_pick(household, "household_id", "household"), "household_id")
    address = _text(_pick(household, "address", "household"), "address")
    district = _text(_pick(household, "district", "household"), "district")
    child_grade = _text(_pick(household, "child_grade", "household"), "child_grade")
    enroll_year = _int(_pick(household, "enroll_year", "household"), "enroll_year", minimum=2000)
    residence = round(_num(_pick(household, "residence_years", "household"), "residence_years"), 1)
    tolerance = round(
        _num(_pick(household, "tolerance_minutes", "household"), "tolerance_minutes",
             minimum=1.0),
        1,
    )
    departure_text, departure_minutes = _hhmm(
        _pick(household, "departure_time", "household"), "departure_time"
    )
    allowed_modes = household.get("allowed_modes", list(spec.MODES))
    if not isinstance(allowed_modes, list) or not allowed_modes:
        raise FactsError("household.allowed_modes must be a non-empty array")
    allowed_modes = [_text(mode, "allowed mode") for mode in allowed_modes]
    unknown = [mode for mode in allowed_modes if mode not in spec.MODES]
    if unknown:
        raise FactsError(f"unknown allowed modes: {unknown}")

    trace_parts = [
        (
            f"家庭 {household_id} {address} {district}，{enroll_year} 年入学{child_grade}，"
            f"落户 {_fmt(residence)} 年，容忍 {_fmt(tolerance)} 分钟，出发 {departure_text}"
        )
    ]
    for school in schools:
        trace_parts.append(
            f"{school['school_id']} {school['name']} 划片 {school['catchment_label']} "
            f"学位预警 {school['alert_label']} 落户要求 {_fmt(school['required_years'])} 年 "
            f"到校 {school['start_time']}"
        )
        for route in school["routes"]:
            suffix = "" if route["mode"] in allowed_modes else "（模式未启用）"
            trace_parts.append(
                f"{school['school_id']} {route['route_id']} {route['mode_label']} "
                f"{route['distance_km']:.1f} 公里 {route['minutes']:.1f} 分钟 "
                f"换乘 {route['transfers']} 次{suffix}"
            )
    for rule in spec.RULES:
        trace_parts.append(f"{rule['code']} {rule['text']}")
    trace_text = "\n".join(trace_parts)

    items: list[dict[str, Any]] = []
    counters: dict[str, int] = {kind: 0 for kind in spec.ITEM_KINDS}
    shortlist: list[dict[str, Any]] = []
    for school in schools:
        usable = [route for route in school["routes"] if route["mode"] in allowed_modes]
        if not usable:
            raise FactsError(
                f"school {school['school_id']} has no route with an allowed mode"
            )
        best = min(usable, key=lambda route: route["minutes"])
        arrival = round(departure_minutes + best["minutes"], 1)
        buffer = round(school["start_minutes"] - arrival, 1)
        time_score = _time_score(best["minutes"], tolerance)
        catch_score = spec.CATCHMENT_SCORES[school["catchment"]]
        short_enough = residence + 1e-9 >= school["required_years"]
        enroll_score = spec.ALERT_SCORES[school["alert_level"]] if short_enough else 0.0
        access_score = spec.ACCESS_SCORES[min(best["transfers"], 2)]
        score = round(time_score + catch_score + enroll_score + access_score, 1)
        eligible = short_enough and school["catchment"] != spec.CATCH_OUT
        shortlist.append(
            {
                "school_id": school["school_id"],
                "name": school["name"],
                "catchment": school["catchment"],
                "catchment_label": school["catchment_label"],
                "alert_level": school["alert_level"],
                "alert_label": school["alert_label"],
                "required_years": school["required_years"],
                "start_time": school["start_time"],
                "route_id": best["route_id"],
                "mode": best["mode"],
                "mode_label": best["mode_label"],
                "distance_km": best["distance_km"],
                "minutes": best["minutes"],
                "minutes_text": f"{_fmt(best['minutes'])} 分钟",
                "transfers": best["transfers"],
                "buffer": buffer,
                "buffer_text": f"{_fmt(buffer)} 分钟",
                "eligible": eligible,
                "score": score,
                "score_text": f"{score:.1f} 分",
                "part_scores": {
                    spec.PART_TIME: time_score,
                    spec.PART_CATCH: catch_score,
                    spec.PART_ENROLL: enroll_score,
                    spec.PART_ACCESS: access_score,
                },
            }
        )

        route_line = (
            f"{school['school_id']} {best['route_id']} {best['mode_label']} "
            f"{best['distance_km']:.1f} 公里 {best['minutes']:.1f} 分钟 "
            f"换乘 {best['transfers']} 次"
        )
        school_line = (
            f"{school['school_id']} {school['name']} 划片 {school['catchment_label']} "
            f"学位预警 {school['alert_label']} 落户要求 {_fmt(school['required_years'])} 年 "
            f"到校 {school['start_time']}"
        )

        if best["minutes"] > tolerance + 1e-9:
            counters[spec.KIND_TIME] += 1
            items.append(
                _item(
                    spec.KIND_TIME,
                    counters[spec.KIND_TIME],
                    school,
                    f"{_fmt(best['minutes'])} 分钟 / 容忍 {_fmt(tolerance)} 分钟",
                    route_line,
                    [f"{_fmt(best['minutes'])} 分钟", f"{_fmt(tolerance)} 分钟"],
                    {"minutes": best["minutes"], "tolerance": tolerance},
                    basis=f"{school['school_id']}.routes[{best['route_id']}].minutes",
                )
            )
        if school["catchment"] != spec.CATCH_IN:
            counters[spec.KIND_CATCH] += 1
            items.append(
                _item(
                    spec.KIND_CATCH,
                    counters[spec.KIND_CATCH],
                    school,
                    f"{school['catchment_label']}：{school['catchment_note']}",
                    school_line,
                    [school["catchment_label"]],
                    {"catchment_score": catch_score},
                    basis=f"{school['school_id']}.catchment",
                )
            )
        if not short_enough or school["alert_level"] == "red":
            counters[spec.KIND_ENROLL] += 1
            base = (
                f"落户 {_fmt(residence)} 年 / 要求 {_fmt(school['required_years'])} 年"
            )
            reason = base if not short_enough else base + "（红色预警）"
            items.append(
                _item(
                    spec.KIND_ENROLL,
                    counters[spec.KIND_ENROLL],
                    school,
                    reason,
                    school_line,
                    [f"{_fmt(residence)} 年", f"{_fmt(school['required_years'])} 年"],
                    {
                        "residence_years": residence,
                        "required_years": school["required_years"],
                    },
                    basis=f"{school['school_id']}.required_years",
                )
            )
        if best["transfers"] >= 1:
            counters[spec.KIND_TRANSFER] += 1
            items.append(
                _item(
                    spec.KIND_TRANSFER,
                    counters[spec.KIND_TRANSFER],
                    school,
                    f"换乘 {best['transfers']} 次",
                    route_line,
                    [f"{best['transfers']} 次"],
                    {"transfers": best["transfers"]},
                    basis=f"{school['school_id']}.routes[{best['route_id']}].transfers",
                )
            )
        if buffer < spec.BUFFER_MINUTES - 1e-9:
            counters[spec.KIND_BUFFER] += 1
            items.append(
                _item(
                    spec.KIND_BUFFER,
                    counters[spec.KIND_BUFFER],
                    school,
                    f"缓冲 {_fmt(buffer)} 分钟 / 要求 {_fmt(spec.BUFFER_MINUTES)} 分钟",
                    route_line,
                    [f"{_fmt(buffer)} 分钟", f"{_fmt(spec.BUFFER_MINUTES)} 分钟"],
                    {"buffer": buffer, "need": spec.BUFFER_MINUTES},
                    basis=f"{school['school_id']}.start_time - arrival",
                )
            )

    order = {kind: index for index, kind in enumerate(spec.ITEM_KINDS)}
    items.sort(key=lambda item: (order[item["kind"]], item["item_id"]))

    ranked = sorted(enumerate(shortlist), key=lambda pair: (-pair[1]["score"], pair[0]))
    shortlist = []
    for rank, (_, entry) in enumerate(ranked, start=1):
        entry = dict(entry)
        entry["rank"] = rank
        shortlist.append(entry)
    primary = next((entry for entry in shortlist if entry["eligible"]), None)
    primary_eligible = primary is not None
    if primary is None:
        primary = shortlist[0]

    blocking = sum(1 for item in items if item["blocking"])
    score = primary["score"]
    if not primary_eligible:
        level = "C"
    elif score >= spec.LEVEL_A_MIN and blocking == 0:
        level = "A"
    elif score >= spec.LEVEL_B_MIN:
        level = "B"
    else:
        level = "C"
    verdict = spec.LEVELS[level] if primary_eligible else "无确定可报学校，需扩大学区范围"

    parts = [
        {
            "part_key": spec.PART_TIME,
            "label": spec.PART_LABELS[spec.PART_TIME],
            "formula": (
                f"最短 {primary['minutes_text']} ÷ 容忍 {_fmt(tolerance)} 分钟折算"
                f"（{spec.TIME_FAST_FACTOR:g} 倍容忍内满分，"
                f"{spec.TIME_ZERO_FACTOR:g} 倍容忍为 0 分）"
            ),
            "score": primary["part_scores"][spec.PART_TIME],
        },
        {
            "part_key": spec.PART_CATCH,
            "label": spec.PART_LABELS[spec.PART_CATCH],
            "formula": (
                f"{primary['catchment_label']}"
                f"（划片内 {_fmt(spec.CATCHMENT_SCORES[spec.CATCH_IN])} / "
                f"共享 {_fmt(spec.CATCHMENT_SCORES[spec.CATCH_SHARED])} / "
                f"划片外 {_fmt(spec.CATCHMENT_SCORES[spec.CATCH_OUT])}）"
            ),
            "score": primary["part_scores"][spec.PART_CATCH],
        },
        {
            "part_key": spec.PART_ENROLL,
            "label": spec.PART_LABELS[spec.PART_ENROLL],
            "formula": (
                f"落户 {_fmt(residence)} 年 / 要求 {_fmt(primary['required_years'])} 年，"
                f"{primary['alert_label']}"
            ),
            "score": primary["part_scores"][spec.PART_ENROLL],
        },
        {
            "part_key": spec.PART_ACCESS,
            "label": spec.PART_LABELS[spec.PART_ACCESS],
            "formula": f"换乘 {primary['transfers']} 次（0 次 10 / 1 次 6 / 2 次及以上 2）",
            "score": primary["part_scores"][spec.PART_ACCESS],
        },
    ]
    for part in parts:
        cap = spec.PART_CAPS[part["part_key"]]
        part["cap"] = cap
        part["score_text"] = f"{part['score']:.1f} / {_fmt(cap)}"
    part_sum = round(sum(part["score"] for part in parts), 1)
    if abs(part_sum - score) > 0.05:
        raise FactsError(f"score parts do not add up: score={score} parts={part_sum}")

    counts = {
        "schools": len(schools),
        "routes": sum(len(school["routes"]) for school in schools),
        "items": len(items),
        "blocking": blocking,
        "reminders": len(items) - blocking,
        "time": sum(1 for item in items if item["kind"] == spec.KIND_TIME),
        "catchment": sum(1 for item in items if item["kind"] == spec.KIND_CATCH),
        "enroll": sum(1 for item in items if item["kind"] == spec.KIND_ENROLL),
        "transfer": sum(1 for item in items if item["kind"] == spec.KIND_TRANSFER),
        "buffer": sum(1 for item in items if item["kind"] == spec.KIND_BUFFER),
        "rules": len(spec.RULES),
        "parts": len(parts),
    }

    busy = {
        "as_of": _text(facts.get("as_of", ""), "facts.as_of"),
        "synthetic": bool(facts.get("synthetic", False)),
        "household": {
            "household_id": household_id,
            "address": address,
            "district": district,
            "child_grade": child_grade,
            "enroll_year": enroll_year,
            "residence_years": residence,
            "tolerance_minutes": tolerance,
            "departure_time": departure_text,
            "allowed_modes": allowed_modes,
        },
        "schools": [
            {
                "school_id": school["school_id"],
                "name": school["name"],
                "catchment": school["catchment"],
                "catchment_label": school["catchment_label"],
                "catchment_note": school["catchment_note"],
                "alert_level": school["alert_level"],
                "alert_label": school["alert_label"],
                "required_years": school["required_years"],
                "start_time": school["start_time"],
                "routes": school["routes"],
                "mode_allowed": {
                    route["route_id"]: route["mode"] in allowed_modes
                    for route in school["routes"]
                },
            }
            for school in schools
        ],
        "items": items,
        "item_ids": [item["item_id"] for item in items],
        "shortlist": shortlist,
        "shortlist_ids": [entry["school_id"] for entry in shortlist],
        "primary": primary,
        "primary_eligible": primary_eligible,
        "composition": parts,
        "totals": {"score": score, "score_text": f"{score:.1f} 分"},
        "anchors": {
            "household_id": household_id,
            "enroll_year": enroll_year,
            "primary_school": primary["name"],
            "primary_score_text": f"{score:.1f} 分",
            "primary_minutes_text": primary["minutes_text"],
            "catchment_label": primary["catchment_label"],
            "alert_label": primary["alert_label"],
            "items_text": f"{len(items)} 项",
            "blocking_text": f"{blocking} 条",
            "level": level,
            "tolerance_text": f"{_fmt(tolerance)} 分钟",
        },
        "counts": counts,
        "level": level,
        "verdict": verdict,
        "trace_text": trace_text,
    }

    numbers: set[float] = set()
    _collect_numbers(busy, numbers)
    busy["allowed_numbers"] = sorted(numbers)
    return busy


def _collect_numbers(value: Any, out: set[float]) -> None:
    if isinstance(value, bool) or value is None:
        return
    if isinstance(value, (int, float)):
        out.add(round(float(value), 4))
        return
    if isinstance(value, str):
        for token in re.findall(r"\d+(?:\.\d+)?", value):
            out.add(round(float(token), 4))
        return
    if isinstance(value, dict):
        for item in value.values():
            _collect_numbers(item, out)
        return
    if isinstance(value, (list, tuple)):
        for item in value:
            _collect_numbers(item, out)


__all__ = ["FactsError", "build_facts"]
