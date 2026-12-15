# Changelog

## 0.4.2 - 2026-12-15

- 修复 CI 超时夹具：将 `COMMUTE_SCHOOL_MODEL_TIMEOUT` 恢复为 1 秒，与 `test_timeout_becomes_model_timeout` 的 1.5 秒延迟匹配；仅测试夹具变更，业务逻辑不变。

## 0.4.1 - 2026-12-15

- 修复 CODE-1159a91 退回：确认与编辑从原始 case 重建 facts、draft、20 项门禁与 Markdown，复算 report/final/plan 摘要；确认后禁止编辑。
- Agent 计划严格校验完整 trace：唯一末步、失败工具错误重放、成功观察字节重放、最终稿绑定原稿、计划摘要与 HTTP 次数。
- 业务调用统一逐字段 `effective_config`：外部非空 env 优先、SQLite 回退；clear 只清应用 Key，空 Key 不发 Bearer。
- 新增 17 文件实际证据、manifest 原始字节复核、tamper 负例、双合法 base、Agent 失败恢复与 live BYOK 六项；保留合成 HTTP 自检。


## 0.4.0 - 2026-12-13

- 阶段 C：7 个只读工具、tool-or-final 计划（最多 5 步、终稿前至少两个不同工具）、逐工具重放确认。
- 新增 Agent 执行页、BYOK 设置页、工作台/录入/报告/边界共八页，SQLite 加密封存 Key。
- 新增 `tests/test_agent.py` 与合成 HTTP 证据路径；保留 20 项确定性门禁。
## 0.2.0 - 2026-12-11

- 阶段 B：路网距离与四维评分、可报性筛选、五类待核实项、20 项门禁、模型说明与核实动作。
- 新增 CLI 8 命令、Web 11 端点、SQLite 多版本与确认前摘要复核、合成 HTTP 证据脚本。
- CI 扩为双版本 19 步，含六段断言与三个 artifact。

## 0.1.0 - 2026-12-10

- 阶段 A 原创骨架、输入样例、契约测试与基础 CI。

