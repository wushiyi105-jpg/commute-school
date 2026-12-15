"""Runtime model client for the commute-school comparison card."""
from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Any

from commute_school.domain import spec

SYSTEM_PROMPT = """你是家长选校前的通勤与划片核对助手：程序已算好每所学校的最短路线、
四维评分、资格判定与全部待核实项，你只写说明、核实动作与评分解释。

硬规则：
1. findings 的 item_id 必须与输入 item_ids 完全一致，不得增删、改名或合并，顺序也要一致。
2. reason_code 必须照抄该条目给出的 reason_code，不得自创代码。
3. value_text 必须照抄该条目的 value_text，不得改写分钟数、年限或换乘次数。
4. attribution 写 20-100 字，说明这一项为什么会成为问题（路网耗时、划片口径、落户年限、
   换乘接驳或到校缓冲），必须提到该条目的全部锚点（分钟数、年限、次数或划片状态词），
   不得引入新数字，也不得断言学校录取或不录取。
5. action 写 10-120 字，给家长可执行的核实动作，必须包含核对、复核、查询、查、电话确认、
   书面确认、实测中的至少一个动作词，并带上要核实的数字。
6. evidence 必须照抄该条目的 evidence，不得改写原文。
7. note 写 20-100 字，说明判断边界与需要向谁核实，并带上该条目 item_id。
8. shortlist 必须与输入 shortlist 一一对应：school_id 照抄，顺序一致；explanation 写
   40-120 字，必须原样包含该学校的评分（如 58.9 分）与通勤分钟（如 30 分钟），
   说明这所学校为什么排在这个位置、还差什么条件。
9. composition 必须与输入 composition 一一对应：part_key、label、score_text 照抄，
   explanation 写 40-120 字，解释这一项得分怎么来的、还能怎么补分。
10. summary 写 150-450 字，必须原样包含：入学年份、首选学校、综合评分、通勤分钟、
    划片状态、学位预警、待核实 N 项、阻断 B 条、等级。你只写说明与动作，不改分数、
    资格、排名、首选学校与等级，不承诺录取，也不替家长决定最终志愿。"""


class ModelConfigError(RuntimeError):
    """Raised when runtime model configuration is missing."""


class ModelTimeout(RuntimeError):
    """Raised when the model call times out."""


class ModelHTTPError(RuntimeError):
    """Raised when the model endpoint returns a non-2xx response."""


class ModelOutputError(RuntimeError):
    """Raised when the model output cannot be parsed as the expected envelope."""


@dataclass(frozen=True)
class ModelConfig:
    base_url: str
    api_key: str
    model: str
    timeout: float = 60.0

    @classmethod
    def from_env(cls) -> ModelConfig:
        base_url = os.environ.get("COMMUTE_SCHOOL_MODEL_BASE_URL", "").strip()
        api_key = os.environ.get("COMMUTE_SCHOOL_MODEL_API_KEY", "").strip()
        model = os.environ.get("COMMUTE_SCHOOL_MODEL_NAME", "").strip()
        if not base_url or not api_key or not model:
            raise ModelConfigError(
                "COMMUTE_SCHOOL_MODEL_BASE_URL / COMMUTE_SCHOOL_MODEL_API_KEY / "
                "COMMUTE_SCHOOL_MODEL_NAME must be set"
            )
        timeout = float(os.environ.get("COMMUTE_SCHOOL_MODEL_TIMEOUT", "60") or 60)
        return cls(base_url=base_url, api_key=api_key, model=model, timeout=timeout)


def resolve_config() -> ModelConfig:
    """Resolve the effective per-field configuration on every call."""
    from commute_school.domain.ai_settings import effective_config

    return effective_config()


class HttpTransport:
    """Single-shot JSON POST to an OpenAI-compatible chat endpoint."""

    def __init__(self, config: ModelConfig) -> None:
        self.config = config
        self.requests_made = 0

    def _headers(self) -> dict[str, str]:
        headers = {"Content-Type": "application/json"}
        api_key = self.config.api_key.strip()
        if api_key:
            headers["Authorization"] = f"Bearer {api_key}"
        return headers

    def post(self, messages: list[dict[str, str]]) -> dict[str, Any]:
        payload = json.dumps(
            {"model": self.config.model, "messages": messages, "temperature": 0.2},
            ensure_ascii=False,
        ).encode("utf-8")
        request = urllib.request.Request(
            self.config.base_url.rstrip("/") + "/chat/completions",
            data=payload,
            headers=self._headers(),
            method="POST",
        )
        self.requests_made += 1
        try:
            with urllib.request.urlopen(request, timeout=self.config.timeout) as response:
                body = response.read().decode("utf-8")
        except TimeoutError as exc:
            raise ModelTimeout("model call timed out") from exc
        except urllib.error.HTTPError as exc:
            raise ModelHTTPError(f"model endpoint returned HTTP {exc.code}") from exc
        except urllib.error.URLError as exc:
            raise ModelHTTPError(f"model endpoint unreachable: {exc.reason}") from exc
        try:
            return json.loads(body)
        except json.JSONDecodeError as exc:
            raise ModelOutputError("model response is not JSON") from exc


def build_messages(facts: dict[str, Any]) -> list[dict[str, str]]:
    household = facts["household"]
    payload = {
        "as_of": facts["as_of"],
        "household": household,
        "schools": [
            {
                "school_id": school["school_id"],
                "name": school["name"],
                "catchment": school["catchment_label"],
                "catchment_note": school["catchment_note"],
                "alert_level": school["alert_label"],
                "required_years": school["required_years"],
                "start_time": school["start_time"],
                "routes": school["routes"],
            }
            for school in facts["schools"]
        ],
        "items": facts["items"],
        "item_ids": facts["item_ids"],
        "shortlist": [
            {
                "school_id": entry["school_id"],
                "name": entry["name"],
                "rank": entry["rank"],
                "score_text": entry["score_text"],
                "minutes_text": entry["minutes_text"],
                "mode": entry["mode_label"],
                "catchment": entry["catchment_label"],
                "alert_level": entry["alert_label"],
                "eligible": entry["eligible"],
            }
            for entry in facts["shortlist"]
        ],
        "primary": {
            "school_id": facts["primary"]["school_id"],
            "name": facts["primary"]["name"],
            "eligible": facts["primary_eligible"],
        },
        "composition": facts["composition"],
        "totals": facts["totals"],
        "level": facts["level"],
        "verdict": facts["verdict"],
        "anchors": facts["anchors"],
        "counts": facts["counts"],
        "output_schema": {
            "summary": "string",
            "findings": [
                {
                    "item_id": "string",
                    "reason_code": "string",
                    "attribution": "string",
                    "value_text": "string",
                    "action": "string",
                    "evidence": "string",
                    "note": "string",
                }
            ],
            "shortlist": [{"school_id": "string", "explanation": "string"}],
            "composition": [
                {
                    "part_key": "string",
                    "label": "string",
                    "explanation": "string",
                    "score_text": "string",
                }
            ],
            "checks": ["string"],
            "risks": ["string"],
        },
    }
    return [
        {"role": "system", "content": SYSTEM_PROMPT},
        {
            "role": "user",
            "content": (
                "下面是程序算出的通勤与划片事实、待核实条目与评分构成，"
                "请只输出 JSON 对象，不要输出其他文字：\n"
                + json.dumps(payload, ensure_ascii=False, indent=2)
            ),
        },
    ]


def parse_envelope(payload: dict[str, Any]) -> str:
    try:
        choices = payload["choices"]
        content = choices[0]["message"]["content"]
    except (KeyError, IndexError, TypeError) as exc:
        raise ModelOutputError("response misses choices[0].message.content") from exc
    if not isinstance(content, str) or not content.strip():
        raise ModelOutputError("model content is empty")
    return content.strip()


def parse_output(content: str) -> dict[str, Any]:
    text = content.strip()
    if text.startswith("```"):
        lines = text.splitlines()
        if len(lines) >= 3 and lines[-1].strip().startswith("```"):
            text = "\n".join(lines[1:-1])
    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        raise ModelOutputError("model content is not a JSON object") from exc
    if not isinstance(data, dict):
        raise ModelOutputError("model output must be a JSON object")
    missing = [key for key in spec.OUTPUT_KEYS if key not in data]
    if missing:
        raise ModelOutputError(f"model output misses keys: {missing}")
    for key in ("findings", "shortlist", "composition", "checks", "risks"):
        if not isinstance(data[key], list):
            raise ModelOutputError(f"{key} must be an array")
    if not isinstance(data["summary"], str):
        raise ModelOutputError("summary must be a string")
    return data


def generate(config: ModelConfig, facts: dict[str, Any]) -> tuple[dict[str, Any], int]:
    transport = HttpTransport(config)
    raw = transport.post(build_messages(facts))
    output = parse_output(parse_envelope(raw))
    return output, transport.requests_made


def probe_model(config: ModelConfig | None = None) -> dict[str, Any]:
    """Send one minimal request to verify the runtime model configuration."""
    config = config or resolve_config()
    transport = HttpTransport(config)
    envelope = transport.post(
        [{"role": "user", "content": '只回复 {"status":"ok"}，不要输出其他文字。'}]
    )
    content = parse_envelope(envelope)
    return {"status": "ok", "detail": content[:80], "requests": transport.requests_made}
