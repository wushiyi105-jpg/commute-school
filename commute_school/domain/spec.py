"""Specification constants for the commute-school comparison card."""
from __future__ import annotations

ARTIFACT_KIND = "通勤学区对照卡"
MODEL_TASK = "依据路网和划片事实对用户通勤偏好提出候选路线与待核实事项"
DIFFERENCE = "GIS 规则+模型解释"

KIND_TIME = "TIME"
KIND_CATCH = "CATCH"
KIND_ENROLL = "ENROLL"
KIND_TRANSFER = "TRANSFER"
KIND_BUFFER = "BUFFER"
ITEM_KINDS = (KIND_TIME, KIND_CATCH, KIND_ENROLL, KIND_TRANSFER, KIND_BUFFER)
KIND_LABELS = {
    KIND_TIME: "通勤时间超偏好",
    KIND_CATCH: "划片口径不确定",
    KIND_ENROLL: "入学资格风险",
    KIND_TRANSFER: "需换乘接驳",
    KIND_BUFFER: "到校缓冲不足",
}
KIND_PREFIX = {
    KIND_TIME: "TM",
    KIND_CATCH: "CT",
    KIND_ENROLL: "EN",
    KIND_TRANSFER: "XF",
    KIND_BUFFER: "BF",
}
REASON_CODES = {
    KIND_TIME: "COMMUTE_OVER_TOLERANCE",
    KIND_CATCH: "CATCHMENT_UNCERTAIN",
    KIND_ENROLL: "ENROLLMENT_AT_RISK",
    KIND_TRANSFER: "TRANSFER_REQUIRED",
    KIND_BUFFER: "ARRIVAL_BUFFER_SHORT",
}
REASON_LABELS = {
    "COMMUTE_OVER_TOLERANCE": "最短路线耗时超过家长容忍分钟",
    "CATCHMENT_UNCERTAIN": "划片为共享学区或划片外，不保证对口",
    "ENROLLMENT_AT_RISK": "落户年限不足或学位预警为红色",
    "TRANSFER_REQUIRED": "路线需要换乘一次及以上",
    "ARRIVAL_BUFFER_SHORT": "到校缓冲不足 5 分钟",
}
BLOCKING_KINDS = (KIND_TIME, KIND_CATCH, KIND_ENROLL)
RULE_BY_KIND = {
    KIND_TIME: "R-TM-01",
    KIND_CATCH: "R-CT-01",
    KIND_ENROLL: "R-EN-01",
    KIND_TRANSFER: "R-XF-01",
    KIND_BUFFER: "R-BF-01",
}

MODE_WALK = "walk"
MODE_BIKE = "bike"
MODE_BUS = "bus"
MODE_DRIVE = "drive"
MODES = (MODE_WALK, MODE_BIKE, MODE_BUS, MODE_DRIVE)
MODE_LABELS = {
    MODE_WALK: "步行",
    MODE_BIKE: "自行车",
    MODE_BUS: "公交",
    MODE_DRIVE: "驾车",
}
MODE_SPEEDS_KPH = {
    MODE_WALK: 4.5,
    MODE_BIKE: 12.0,
    MODE_BUS: 18.0,
    MODE_DRIVE: 24.0,
}
MODE_DEFAULT_OVERHEAD = {
    MODE_WALK: 0.0,
    MODE_BIKE: 2.0,
    MODE_BUS: 6.0,
    MODE_DRIVE: 3.0,
}
TRANSFER_PENALTY_MINUTES = 4.0
BUFFER_MINUTES = 5.0

CATCH_IN = "in"
CATCH_SHARED = "shared"
CATCH_OUT = "out"
CATCHMENTS = (CATCH_IN, CATCH_SHARED, CATCH_OUT)
CATCHMENT_LABELS = {
    CATCH_IN: "划片内",
    CATCH_SHARED: "共享学区",
    CATCH_OUT: "划片外",
}
CATCHMENT_SCORES = {
    CATCH_IN: 30.0,
    CATCH_SHARED: 18.0,
    CATCH_OUT: 6.0,
}
ALERT_LABELS = {"green": "绿色预警", "yellow": "黄色预警", "red": "红色预警"}
ALERT_SCORES = {"green": 20.0, "yellow": 12.0, "red": 4.0}

W_TIME = 40.0
W_CATCH = 30.0
W_ENROLL = 20.0
W_ACCESS = 10.0
TIME_FAST_FACTOR = 0.6
TIME_ZERO_FACTOR = 2.0
ACCESS_SCORES = {0: 10.0, 1: 6.0, 2: 2.0}

PART_TIME = "TIME_SCORE"
PART_CATCH = "CATCHMENT_SCORE"
PART_ENROLL = "ENROLLMENT_SCORE"
PART_ACCESS = "ACCESS_SCORE"
PART_ORDER = (PART_TIME, PART_CATCH, PART_ENROLL, PART_ACCESS)
PART_LABELS = {
    PART_TIME: "通勤时间得分",
    PART_CATCH: "划片确定性得分",
    PART_ENROLL: "入学资格得分",
    PART_ACCESS: "接送可行性得分",
}
PART_CAPS = {
    PART_TIME: W_TIME,
    PART_CATCH: W_CATCH,
    PART_ENROLL: W_ENROLL,
    PART_ACCESS: W_ACCESS,
}

RULES = (
    {
        "code": "R-TM-01",
        "text": "最短路线耗时不得超过家长容忍分钟；超时须换路线、改出发时间或另选学校",
        "blocking": True,
    },
    {
        "code": "R-CT-01",
        "text": "共享学区与划片外均不保证对口，须以当年官方划片公告为准并准备备选",
        "blocking": True,
    },
    {
        "code": "R-EN-01",
        "text": "落户年限须达到学校要求；学位预警为红色的学校须同时准备备选学校",
        "blocking": True,
    },
    {
        "code": "R-XF-01",
        "text": "换乘一次及以上的路线须核实首末班时间、接驳距离与雨天替代方案",
        "blocking": False,
    },
    {
        "code": "R-BF-01",
        "text": "到校缓冲不足 5 分钟须提前出发或改乘更早班次，避免迟到影响入学适应",
        "blocking": False,
    },
)

LEVELS = {"A": "可直接定校", "B": "补齐核实后定校", "C": "暂不定校，需调整方案"}
LEVEL_A_MIN = 80.0
LEVEL_B_MIN = 65.0

CHECK_IDS = (
    "G1-1",
    "G1-2",
    "G1-3",
    "G1-4",
    "G1-5",
    "G2-1",
    "G2-2",
    "G2-3",
    "G2-4",
    "G3-1",
    "G3-2",
    "G3-3",
    "G3-4",
    "G4-1",
    "G4-2",
    "G5-1",
    "G6-1",
    "G6-2",
    "G7-1",
    "G7-2",
)
CHECK_LABELS = {
    "G1-1": "summary 长度 150-450",
    "G1-2": "findings 条数、字段集、item_id 唯一与顺序",
    "G1-3": "attribution 长度 20-100",
    "G1-4": "action 长度 10-120",
    "G1-5": "composition 条数、part_key 顺序、label 照抄、explanation 长度",
    "G2-1": "待核实条目集合与程序严格相等",
    "G2-2": "reason_code 与程序类别一致",
    "G2-3": "value_text 照抄程序口径值",
    "G2-4": "summary 含入学年份与首选学校",
    "G3-1": "summary 含综合评分与首选通勤分钟",
    "G3-2": "summary 含待核实项数与阻断条数",
    "G3-3": "summary 含首选学校划片与学位预警",
    "G3-4": "每条 attribution 含该条目锚点",
    "G4-1": "evidence 为路网/划片原文片段且可回溯",
    "G4-2": "note 含 item_id 且 20-100 字",
    "G5-1": "全文无录取承诺话术",
    "G6-1": "action 含动作词与数字；checks/risks 条数与长度合规",
    "G6-2": "shortlist 条数、顺序、school_id 照抄，解释含评分与耗时",
    "G7-1": "全文数字在白名单内（防编造）",
    "G7-2": "composition 的 part_key 与得分照抄程序",
}
GATE_CHECKS = len(CHECK_IDS)

OUTPUT_KEYS = ("summary", "findings", "shortlist", "composition", "checks", "risks")
FINDING_KEYS = (
    "item_id",
    "reason_code",
    "attribution",
    "value_text",
    "action",
    "evidence",
    "note",
)
SHORTLIST_KEYS = ("school_id", "explanation")
COMPOSITION_KEYS = ("part_key", "label", "explanation", "score_text")
CHECK_ACTIONS = ("核对", "复核", "查询", "查", "电话确认", "书面确认", "实测")

FORBIDDEN_PHRASES = (
    "保证入学",
    "一定能上",
    "百分之百",
    "包进",
    "托关系",
    "关系户",
    "稳赚",
    "绝对能上",
    "零风险",
    "必定录取",
)

LIMITS = {
    "summary": (150, 450),
    "attribution": (20, 100),
    "action": (10, 120),
    "note": (20, 100),
    "evidence": (8, 90),
    "value_text": (4, 60),
    "explanation": (40, 120),
}
COMPOSITION_LIMITS = {"parts": (3, 5), "explanation": (40, 120)}
SHORTLIST_LIMITS = {"count": (2, 4), "explanation": (40, 120)}
CHECKS_LIMITS = {"count": (2, 4), "text": (15, 80)}
RISKS_LIMITS = {"count": (2, 3), "text": (20, 100)}
SCHEMA_VERSION = "0.2"
