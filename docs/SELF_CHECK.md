# 阶段 C 自检

- 只读取证：`commute_overview`、`household_detail`、`school_detail`、`route_detail`、`item_detail`、`part_detail`、`source_lookup` 共 7 个工具；未知工具、未知对象和多余参数均报错。
- 独立执行：`POST /agent/reports` 走 tool-or-final 协议，最多 5 步，终稿前至少两个不同工具；无配置、超时、非 2xx、非法 JSON 均显式失败。
- 归因与解释：每条待核实项必须带原因码、程序口径值、锚点、可回溯证据与核实动作；终稿过 20 项门禁。
- 可靠性：确认阶段逐工具重放观察内容与 SHA，再重跑门禁；摘要被改动即判篡改。
- UI：首页、工作台、录入、报告、详情、Agent、设置、边界均可访问；桌面与移动端布局自适应。
- BYOK：Key 只存本机 SQLite，异或加密封存，接口只返回末四位；不写入仓库。
- 测试：阶段 B 85 例保留，新增 `tests/test_agent.py` 覆盖工具、两步限制、重放与页面。
