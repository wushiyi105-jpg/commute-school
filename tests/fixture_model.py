"""Deterministic model output for the synthetic HTTP stub."""
from __future__ import annotations

import json
from typing import Any

from commute_school.domain import spec


def _fmt(value: float) -> str:
    return f"{value:g}"


def _attribution(item: dict[str, Any], facts: dict[str, Any]) -> str:
    numbers = item["numbers"]
    kind = item["kind"]
    if kind == spec.KIND_TIME:
        return (
            f"该路线按路网距离、方式速度与换乘罚时加总为 {_fmt(numbers['minutes'])} 分钟，"
            f"超过家长给的 {_fmt(numbers['tolerance'])} 分钟容忍，单程通勤会挤压早晚时间。"
        )
    if kind == spec.KIND_CATCH:
        label = item["value_text"].split("：")[0]
        return (
            f"该校划片口径是{label}：本小区并不是唯一对口，顺位与材料都要等当年公告，"
            "所以不能按确定对口来安排。"
        )
    if kind == spec.KIND_ENROLL:
        return (
            f"本家庭落户 {_fmt(numbers['residence_years'])} 年，学校要求 "
            f"{_fmt(numbers['required_years'])} 年，年限与预警叠加后可能在顺位上排不进。"
        )
    if kind == spec.KIND_TRANSFER:
        return (
            f"该路线需要换乘 {numbers['transfers']} 次，接驳步行与首末班时间都会影响实际到校，"
            "雨天更容易延误。"
        )
    return (
        f"按当前出发时刻，到校缓冲只有 {_fmt(numbers['buffer'])} 分钟，低于 "
        f"{_fmt(numbers['need'])} 分钟要求，早高峰任何延误都会变成迟到。"
    )


def _action(item: dict[str, Any], facts: dict[str, Any]) -> str:
    numbers = item["numbers"]
    kind = item["kind"]
    household = facts["household"]
    if kind == spec.KIND_TIME:
        return (
            f"核对早高峰实测耗时，比较两个出发时刻，确认能否压到 "
            f"{_fmt(numbers['tolerance'])} 分钟以内。"
        )
    if kind == spec.KIND_CATCH:
        return (
            f"查询当年区教育局划片公告与顺位表，电话确认 {household['enroll_year']} 年"
            "共享学区的录取顺位。"
        )
    if kind == spec.KIND_ENROLL:
        return (
            f"复核房产证与落户时间，向学校书面确认 {_fmt(numbers['required_years'])} 年"
            "要求的计算截止点，并同步准备备选。"
        )
    if kind == spec.KIND_TRANSFER:
        return (
            f"实测 {household['departure_time']} 出发的换乘路线，核对首班车时间与接驳距离"
            "是否适合一年级。"
        )
    return (
        f"把出发时间提前 {_fmt(numbers['need'])} 分钟并实测一周，核对到校时刻是否稳定"
        "早于上课时间。"
    )


def _note(item: dict[str, Any]) -> str:
    return f"{item['item_id']} 以当年划片公告与学校招生简章为准，需向区教育局或学校书面确认。"


def _entry_reason(entry: dict[str, Any], facts: dict[str, Any]) -> str:
    household = facts["household"]
    if entry["eligible"]:
        if entry["school_id"] == facts["primary"]["school_id"]:
            return "是当前唯一资格可报的学校，但通勤与换乘仍需先解决"
        return "资格可报，可作备选"
    if entry["catchment"] == spec.CATCH_OUT:
        return "属划片外，只能按择校或民办通道报名，不保证学位"
    return (
        f"落户 {_fmt(household['residence_years'])} 年未达 "
        f"{_fmt(entry['required_years'])} 年要求，只能等年限或换目标"
    )


PART_TEXT = {
    spec.PART_TIME: (
        "通勤时间得分按最短路线与容忍分钟的比值折算，{minutes}相对{tolerance}容忍越界越多，"
        "得分越低。"
    ),
    spec.PART_CATCH: (
        "划片确定性按对口程度给分，{catchment}只拿 {score}，因为顺位录取并不保证本小区"
        "儿童能进。"
    ),
    spec.PART_ENROLL: (
        "入学资格按落户年限与预警等级给分，落户 {residence} 年对应 {required} 年要求，"
        "{alert}下仍有顺位风险，得 {score}。"
    ),
    spec.PART_ACCESS: (
        "接送可行性按换乘次数给分，需换乘 {transfers} 次的路线拿 {score}，直达才能满分。"
    ),
}


def _summary(facts: dict[str, Any]) -> str:
    household = facts["household"]
    anchors = facts["anchors"]
    primary = facts["primary"]
    top = facts["shortlist"][0]
    return (
        f"入学年份 {household['enroll_year']}：本家庭落户 {_fmt(household['residence_years'])} 年、"
        f"单程容忍 {_fmt(household['tolerance_minutes'])} 分钟，"
        f"程序按路网距离与划片口径比较 {facts['counts']['schools']} 所学校。"
        f"首选 {primary['name']}：综合评分 {anchors['primary_score_text']}，"
        f"通勤 {anchors['primary_minutes_text']}（{primary['mode_label']} "
        f"{primary['distance_km']} 公里、需换乘 {primary['transfers']} 次），"
        f"划片 {anchors['catchment_label']}、学位预警 {anchors['alert_label']}；"
        f"共列出待核实 {anchors['items_text']}，其中阻断 {anchors['blocking_text']}，"
        f"等级 {anchors['level']}。分数最高的 {top['name']} 因落户年限未达要求、"
        "第三所学校因划片外均不可直接报，所以首选退到资格可报的学校。"
        "建议先核实顺位与接驳，再决定是否以此校为第一志愿。"
    )


def valid_output(facts: dict[str, Any]) -> dict[str, Any]:
    """Build a gate-clean answer derived only from the program facts."""
    findings = [
        {
            "item_id": item["item_id"],
            "reason_code": item["reason_code"],
            "attribution": _attribution(item, facts),
            "value_text": item["value_text"],
            "action": _action(item, facts),
            "evidence": item["evidence"],
            "note": _note(item),
        }
        for item in facts["items"]
    ]
    shortlist = [
        {
            "school_id": entry["school_id"],
            "explanation": (
                f"{entry['name']}评分 {entry['score_text']}、"
                f"通勤 {entry['minutes_text']}，{_entry_reason(entry, facts)}。"
            ),
        }
        for entry in facts["shortlist"]
    ]
    household = facts["household"]
    composition = []
    for part in facts["composition"]:
        composition.append(
            {
                "part_key": part["part_key"],
                "label": part["label"],
                "explanation": PART_TEXT[part["part_key"]].format(
                    minutes=facts["primary"]["minutes_text"],
                    tolerance=facts["anchors"]["tolerance_text"],
                    catchment=facts["primary"]["catchment_label"],
                    score=part["score_text"],
                    residence=_fmt(household["residence_years"]),
                    required=_fmt(facts["primary"]["required_years"]),
                    alert=facts["primary"]["alert_label"],
                    transfers=facts["primary"]["transfers"],
                ),
                "score_text": part["score_text"],
            }
        )
    return {
        "summary": _summary(facts),
        "findings": findings,
        "shortlist": shortlist,
        "composition": composition,
        "checks": [
            "核对当年划片公告与学校招生简章，确认共享学区顺位与材料清单。",
            "实测早高峰通勤两次，记录到校时刻与换乘等待时间后再定出发时间。",
        ],
        "risks": [
            "本卡只做通勤与划片对照，不构成入学承诺；划片与预警以当年官方公告为准。",
            "若落户年限或顺位不满足，需同步准备备选学校，避免只盯一所。",
        ],
    }


def envelope(output: dict[str, Any]) -> str:
    """Wrap an output object in an OpenAI-compatible chat completion body."""
    content = json.dumps(output, ensure_ascii=False)
    return json.dumps(
        {"choices": [{"message": {"role": "assistant", "content": content}}]},
        ensure_ascii=False,
    )
