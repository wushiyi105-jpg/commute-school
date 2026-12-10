# 通勤学区

GIS 规则+模型解释. This repository is an independent task tool for the "房产/建筑" domain, not a generic chat wrapper.

## Stage

Stage A: original repository skeleton. The runtime model path is not implemented yet. The CLI and Web entry points currently validate input, summarize deterministic facts, and emit a `model_pending` draft only. Stage B will add the real model call, confirmation, persistence, and export.

## Core model task

> 依据路网和划片事实对用户通勤偏好提出候选路线与待核实事项

Formal artifact: 通勤学区对照卡

The model performs semantic judgement, evidence selection, attribution, routing, or generation. Amounts, ratios, thresholds, and eligibility are computed by code first and cannot be rewritten by the model. Missing model configuration, timeouts, invalid output, and unknown references keep an explicit failure state; they never fabricate success.

## Quick start

```bash
python -m venv .venv
. .venv/bin/activate
pip install -e ".[dev]"
python -m commute_school intake --input examples/commute-school-case.json --out draft.json
uvicorn commute_school.iface.web:app --reload
```

## Author

Shiyi · GitHub @wushiyi105-jpg · 18384198104
