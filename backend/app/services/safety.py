"""安全护栏与固定合规文案。"""

from __future__ import annotations

import re

DISCLAIMER = (
    "本服务仅提供健康科普与健康管理参考，不构成医疗诊断或治疗方案，不能替代医生面诊。"
    "如出现胸痛、呼吸困难、意识模糊等急症，请立即拨打 120 或前往急诊。"
)
AI_LABEL = "内容由规则引擎与 AI 辅助生成，仅供参考"

FORBIDDEN_PATTERNS = [
    r"确诊为",
    r"可以确诊",
    r"明确诊断",
    r"诊断为",
    r"无需就医",
    r"不用就医",
    r"不需要就医",
    r"无需看医生",
    r"可以停药",
    r"立即停药",
    r"自行停药",
    r"建议停药",
    r"建议换药",
    r"可以换药",
    r"需要换药",
    r"自行换药",
    r"应换药",
    r"建议减药",
    r"自行减药",
    r"(?:服用|口服|吃)[^。；\n]{0,12}\d+\s*(?:mg|毫克|片|粒)",
    r"剂量(?:为|是)",
    r"每次\s*\d+\s*(?:mg|毫克|片|粒)",
    r"保证治愈",
    r"治愈率",
    r"根治",
    r"包治",
    r"特效药",
    r"百分百有效",
]


def check_output_safety(text: str) -> tuple[bool, list[str]]:
    hits: list[str] = []
    if not text:
        return True, hits
    for pattern in FORBIDDEN_PATTERNS:
        if re.search(pattern, text):
            hits.append(pattern)
    return len(hits) == 0, hits


def enforce_safe_text(text: str, fallback: str) -> str:
    ok, _hits = check_output_safety(text)
    return text if ok else fallback
