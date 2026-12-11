# 通勤学区

GIS 规则 + 模型解释：按路网距离、通行方式、划片、学位预警与落户年限给每所学校打分，再让运行时模型解释评分与通勤方案、列出待核实事项。

## 阶段

阶段 B：程序负责可复算的硬事实（距离、耗时、四维评分、可报性、等级、待核实条目），运行时模型负责口径说明、核实动作、候选解释与评分解释，20 项门禁逐项校验后才允许确认保存。

## 核心模型任务

> 依据路网和划片事实对用户通勤偏好提出候选路线与待核实事项

正式产物：**通勤学区对照卡**（8 节 Markdown + Web 卡片）。

## 硬事实怎么算

- 路线耗时 = 路网距离 ÷ 方式速度 × 60 + 固定耗时（等车 6 / 取车 2 / 停车 3 分钟）+ 换乘罚时 4 分钟 × 次数。
- 只有家长启用（`allowed_modes`）的方式才参与最短路线；未启用方式仍列在明细里，标「未启用」。
- 四维评分：通勤 40（最短耗时对容忍分钟的比值折算）、划片 30（划片内 30 / 共享 18 / 划片外 6）、资格 20（绿色 20 / 黄色 12 / 红色 4，落户年限不足为 0）、接送 10（0 次换乘 10 / 1 次 6 / 2 次及以上 2）。
- 可报性：落户年限达标且非划片外；首选取「可报学校中评分最高」的一所，不允许用高分不可报的学校当首选。
- 五类待核实项：通勤超时（阻断）、划片不确定（阻断）、入学资格风险（阻断）、需换乘（提醒）、到校缓冲不足 5 分钟（提醒）。
- 等级：A ≥ 80 分且无阻断 / B ≥ 65 分 / 其余 C；无可报学校时固定 C 并给出「需扩大学区范围」。

## 快速开始

```bash
python -m venv .venv
. .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
python -m commute_school intake --input examples/commute-school-case.json --out draft.json
export COMMUTE_SCHOOL_MODEL_BASE_URL=https://api.example.invalid/v1
export COMMUTE_SCHOOL_MODEL_API_KEY=...
export COMMUTE_SCHOOL_MODEL_NAME=...
python -m commute_school run --input examples/commute-school-case.json
uvicorn commute_school.iface.web:app --reload
```

CLI 8 命令：`intake / run / show / export / revise / confirm / history / doctor`；退出码 2 输入无效、3 模型未配置、4 门禁未过或摘要校验失败、5 模型调用失败。
Web 11 端点：`/`、`/intake`、`/reports`（POST/GET）、`/reports/{id}`、`/reports/{id}/page`、`/reports/{id}/sheet`、`/reports/{id}/edits`、`/reports/{id}/confirm`、`/sample`、`/healthz`。

## 输入样例

`examples/commute-school-case.json` 是合成样例：一个 2027 年入学的家庭比较三所学校——对口但红色预警且落户差半年的实验小学、共享学区且要换乘的二小、划片外但通勤最好的外国语小学。样例故意让「分数最高的两所不能报」，用来验证首选必须按资格筛。

## 目录

```text
commute_school/
  domain/        spec / facts / model / gate / render / store / engine
  iface/         Typer CLI、FastAPI Web
  templates/     index.html、card.html
examples/        合成输入
scripts/         合成 HTTP 证据脚本
docs/            商用标准、AI 能力边界、构建状态
tests/           契约 + 事实 + 模型 + 门禁 + 流程
```

## 开发边界

- Python 3.10+；依赖见 `pyproject.toml`。
- 不在仓库内提交真实 Key；`.env.example` 只列变量名，全部以 `COMMUTE_SCHOOL_` 开头。
- 只连合成 OpenAI 兼容端点，真实模型效果另行记录；距离与划片均为虚构样例。
- 商用标准全文见 `docs/PRODUCT_STANDARD.md`。

## 作者

shiyi · GitHub @wushiyi105-jpg · 18384198104
