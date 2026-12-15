"""Markdown rendering for the commute-school comparison card."""
from __future__ import annotations

from typing import Any

from commute_school.domain import spec


def _fmt(value: float) -> str:
    return f"{value:g}"


def _table(headers: list[str], rows: list[list[str]]) -> list[str]:
    lines = ["| " + " | ".join(headers) + " |", "| " + " | ".join(["---"] * len(headers)) + " |"]
    for row in rows:
        lines.append("| " + " | ".join(cell.replace("|", "/") for cell in row) + " |")
    return lines


def _provenance(meta: dict[str, Any]) -> list[str]:
    """Render the trust-chain section shared by base and agent cards."""
    if not meta.get("stage") and not meta.get("final_sha256"):
        return []
    lines = ["## 0. 版本与来源", ""]
    lines.append(f"- 阶段：{meta.get('stage', 'unknown')}")
    lines.append(f"- 是否人工编辑：{'是' if meta.get('edited') else '否'}")
    for label, key in (
        ("原模型稿", "original_output_sha256"),
        ("模型稿", "model_output_sha256"),
        ("计划", "plan_sha256"),
        ("成稿", "final_sha256"),
    ):
        value = meta.get(key)
        if value:
            lines.append(f"- {label}摘要：`{value}`")
    lines.append("")
    log = meta.get("edit_log") or []
    if log:
        lines.extend(["### 人工编辑记录", ""])
        for index, item in enumerate(log, start=1):
            fields = "/".join(item.get("fields", []))
            lines.append(
                f"- 第 {index} 次（{item.get('at', '')}）：{fields}；"
                f"前稿 `{item.get('before_sha256', '')[:16]}` → "
                f"后稿 `{item.get('after_sha256', '')[:16]}`"
            )
        lines.append("")
    return lines


def render_markdown(
    facts: dict[str, Any],
    output: dict[str, Any],
    meta: dict[str, Any],
) -> str:
    household = facts["household"]
    primary = facts["primary"]
    totals = facts["totals"]
    counts = facts["counts"]
    anchors = facts["anchors"]
    lines: list[str] = []

    lines.append(f"# 通勤学区对照卡 · {primary['name']}")
    lines.append("")
    lines.append(
        f"报告编号 `{meta['report_id']}`　版本 v{meta['version']}　案例 `{meta['case_id']}`　"
        f"模型请求 {meta['model_requests']} 次"
    )
    lines.append("")
    lines.extend(_provenance(meta))

    lines.append("## 1. 复核结论")
    lines.append("")
    lines.append(
        f"{household['address']}（{household['district']}）{household['enroll_year']} 年"
        f"{household['child_grade']}入学，首选 **{primary['name']}**："
        f"综合评分 **{totals['score_text']}**，最短路线 {primary['minutes_text']}"
        f"（{primary['mode_label']} {primary['distance_km']} 公里），"
        f"划片 {primary['catchment_label']}、{primary['alert_label']}。"
    )
    lines.append("")
    lines.append(
        f"共列出 {anchors['items_text']}待核实项，其中阻断 {anchors['blocking_text']}、"
        f"提醒 {counts['reminders']} 条，等级 **{facts['level']}**：{facts['verdict']}。"
    )
    lines.append("")
    if not facts["primary_eligible"]:
        lines.append("当前候选里没有确定可报的学校：先解决落户年限或划片资格，再谈通勤。")
        lines.append("")
    elif primary["rank"] != 1:
        top = facts["shortlist"][0]
        lines.append(
            f"分数最高的 {top['name']}（{top['score_text']}）因资格或划片原因不可报，"
            f"所以首选退到第 {primary['rank']} 名的 {primary['name']}；"
            "分数与可报性是两件事，选校要先看资格。"
        )
        lines.append("")

    lines.append("## 2. 家庭与偏好口径")
    lines.append("")
    mode_text = "、".join(spec.MODE_LABELS[mode] for mode in household["allowed_modes"])
    lines.extend(
        _table(
            ["项目", "内容"],
            [
                ["家庭编号", household["household_id"]],
                ["居住地址", household["address"]],
                ["入学年份", f"{household['enroll_year']} 年（{household['child_grade']}）"],
                ["落户年限", f"{_fmt(household['residence_years'])} 年"],
                ["通勤容忍", f"{_fmt(household['tolerance_minutes'])} 分钟（单程）"],
                ["出发时间", household["departure_time"]],
                ["可用方式", mode_text],
            ],
        )
    )
    lines.append("")
    lines.append(
        "路线耗时 = 路网距离 ÷ 方式速度 × 60 + 固定耗时（等车、取车、停车）+ 换乘罚时 4 分钟/次；"
        "到校缓冲 = 到校时刻 − 出发时刻 与学校到校时间的差。以上全部由程序计算。"
    )
    lines.append("")

    lines.append("## 3. 评分构成（首选学校）")
    lines.append("")
    explanation_by_key = {
        part.get("part_key"): part.get("explanation", "")
        for part in output.get("composition", [])
        if isinstance(part, dict)
    }
    rows = []
    for part in facts["composition"]:
        rows.append(
            [
                part["label"],
                part["score_text"],
                part["formula"],
                str(explanation_by_key.get(part["part_key"], "")),
            ]
        )
    lines.extend(_table(["评分分项", "得分", "口径", "模型解释"], rows))
    lines.append("")
    lines.append(
        f"四项合计 {totals['score_text']}，与首选学校综合评分一致；"
        f"满分 {_fmt(spec.W_TIME + spec.W_CATCH + spec.W_ENROLL + spec.W_ACCESS)} 分。"
    )
    lines.append("")

    lines.append("## 4. 候选路线对照")
    lines.append("")
    lines.extend(
        _table(
            [
                "排名",
                "学校",
                "划片",
                "学位预警",
                "落户要求",
                "最短路线",
                "耗时",
                "缓冲",
                "可报",
                "评分",
            ],
            [
                [
                    str(entry["rank"]),
                    entry["name"],
                    entry["catchment_label"],
                    entry["alert_label"],
                    f"{_fmt(entry['required_years'])} 年",
                    f"{entry['mode_label']} {entry['distance_km']} 公里",
                    entry["minutes_text"],
                    entry["buffer_text"],
                    "是" if entry["eligible"] else "否",
                    entry["score_text"],
                ]
                for entry in facts["shortlist"]
            ],
        )
    )
    lines.append("")
    lines.append(
        "学校明细与全部路线（含家长未启用的方式，不计入最短路线）："
    )
    lines.append("")
    for school in facts["schools"]:
        allowed = school["mode_allowed"]
        lines.append(
            f"**{school['name']}**（{school['school_id']}）{school['catchment_label']}，"
            f"{school['alert_label']}，落户要求 {_fmt(school['required_years'])} 年，"
            f"到校 {school['start_time']}。划片口径：{school['catchment_note']}"
        )
        lines.append("")
        lines.extend(
            _table(
                ["路线", "方式", "距离", "耗时", "换乘", "是否启用"],
                [
                    [
                        route["route_id"],
                        route["mode_label"],
                        f"{route['distance_km']} 公里",
                        f"{route['minutes']} 分钟",
                        str(route["transfers"]),
                        "启用" if allowed.get(route["route_id"]) else "未启用",
                    ]
                    for route in school["routes"]
                ],
            )
        )
        lines.append("")

    lines.append("## 5. 待核实项清单")
    lines.append("")
    lines.extend(
        _table(
            ["规则", "判定条件", "处理口径"],
            [
                [rule["code"], rule["text"], "阻断" if rule["blocking"] else "提醒"]
                for rule in spec.RULES
            ],
        )
    )
    lines.append("")
    lines.extend(
        _table(
            ["条目", "学校", "类型", "规则", "严重度", "口径值"],
            [
                [
                    item["item_id"],
                    item["school_name"],
                    item["label"],
                    item["rule_code"],
                    "阻断" if item["blocking"] else "提醒",
                    item["value_text"],
                ]
                for item in facts["items"]
            ],
        )
    )
    lines.append("")
    lines.append(
        f"阻断 {counts['blocking']} 条、提醒 {counts['reminders']} 条；"
        f"通勤 {counts['time']} 条、划片 {counts['catchment']} 条、资格 {counts['enroll']} 条、"
        f"换乘 {counts['transfer']} 条、缓冲 {counts['buffer']} 条。"
    )
    lines.append("")

    lines.append("## 6. 逐项说明与核实动作")
    lines.append("")
    for finding in [item for item in output.get("findings", []) if isinstance(item, dict)]:
        lines.append(f"### {finding.get('item_id')}（{finding.get('reason_code')}）")
        lines.append("")
        lines.append(f"- 口径说明：{finding.get('attribution', '')}")
        lines.append(f"- 核实动作：{finding.get('action', '')}")
        lines.append(f"- 原文依据：`{finding.get('evidence', '')}`")
        lines.append(f"- 边界说明：{finding.get('note', '')}")
        lines.append(f"- 程序口径值：{finding.get('value_text', '')}")
        lines.append("")

    lines.append("## 7. 风险提示与门禁")
    lines.append("")
    lines.append("发布前核对动作：")
    lines.append("")
    for item in output.get("checks", []):
        lines.append(f"- {item}")
    lines.append("")
    lines.append("家长风险提示：")
    lines.append("")
    for item in output.get("risks", []):
        lines.append(f"- {item}")
    lines.append("")
    gate_checks = {check["id"]: check for check in meta.get("checks", [])}
    lines.extend(
        _table(
            ["门禁", "结果", "检查内容"],
            [
                [
                    check_id,
                    "通过" if gate_checks.get(check_id, {}).get("ok", True) else "未通过",
                    spec.CHECK_LABELS[check_id],
                ]
                for check_id in spec.CHECK_IDS
            ],
        )
    )
    lines.append("")
    lines.append(
        f"门禁 {meta['gate_checks']} 项，通过 {meta['gate_checks'] - len(meta['gate_failed'])} 项；"
        f"模型请求 {meta['model_requests']} 次。"
    )
    lines.append("")

    lines.append("## 8. 来源与摘要")
    lines.append("")
    lines.append(f"- 输入摘要：`{meta['input_sha256']}`")
    sample_kind = "合成" if facts["synthetic"] else "真实"
    lines.append(f"- 案例：`{meta['case_id']}`　批次样例：{sample_kind}")
    lines.append(f"- 路网与划片口径日期：{facts['as_of']}")
    for source in meta["sources"]:
        lines.append(f"- 来源：{source['name']}（{source['version']}）")
    lines.append(
        f"- 程序摘要：首选 {primary['name']}、综合评分 {totals['score_text']}、"
        f"通勤 {primary['minutes_text']}、"
        f"待核实 {counts['items']} 条（阻断 {counts['blocking']}）、等级 {facts['level']}。"
    )
    lines.append("")
    lines.append(
        "本对照卡由程序测算与运行时模型说明共同生成；距离、耗时、评分、资格与等级均由程序确定，"
        "模型不得改写。产物用于家长选校前的对照与核实，不构成入学承诺。"
    )
    lines.append("")
    return "\n".join(lines)
