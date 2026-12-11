# 构建状态

- 阶段：B（基础自检完成，40 项齐备后再统一进阶段 C）
- 版本：0.2.0
- 核心模型闭环：已实现并经合成 HTTP 证据验证（单次请求、门禁 20 项）
- 当前可运行：CLI 8 命令、Web 11 端点、SQLite 多版本、改稿升版、确认前摘要复核
- 测试：契约 6 + 事实 + 模型 + 门禁 20 项变异 + 流程（见 `tests/`）
- 取证：`.github/workflows/test.yml` 双 Python 版本 19 步，含 facts / determinism / gates / sheet / shortlist / evidence 六段断言
- 证据：`build/synthetic-http-evidence.json`（CI 上传 artifact）
- 下一步：阶段 C 统一补四能力、故障注入、部署文档与 85 分自检
