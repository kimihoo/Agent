"""围绕当前报告的受限问答：优先规则/模板，安全拒答与急症分流。"""

from __future__ import annotations

import re

from ..data.indicators import CATALOG
from ..utils import add_days, today_iso
from .safety import AI_LABEL, DISCLAIMER, check_output_safety

EMERGENCY_PATTERNS = [
    r"胸痛", r"胸口痛", r"胸闷气短", r"呼吸困难", r"喘不上气",
    r"晕厥", r"昏迷", r"意识不清", r"意识模糊", r"吐血", r"呕血",
    r"黑便", r"大出血", r"剧烈腹痛",
]
MED_PATTERNS = [
    r"吃什么药", r"用什么药", r"用药", r"剂量", r"吃多少", r"吃几片",
    r"停药", r"换药", r"减药", r"开药", r"处方", r"药物推荐",
    r"降压药", r"降糖药", r"他汀", r"吃药", r"能吃药", r"要不要吃药", r"需要吃药",
]
DIAG_PATTERNS = [
    r"确诊", r"诊断", r"是什么病", r"什么病", r"是不是有病",
    r"是不是(得了)?(糖尿病|高血压|高血脂|高尿酸|痛风|贫血|甲减|甲亢|脂肪肝|肾病|心脏病)",
    r"得了.{0,8}(病|糖尿病|高血压|脂肪肝)",
]
FOLLOWUP_PATTERNS = [r"复查", r"复诊", r"随访", r"什么时候", r"多久", r"几时"]
DIET_PATTERNS = [r"饮食", r"吃什么", r"怎么吃", r"忌口", r"能喝", r"喝酒", r"海鲜", r"主食", r"吃"]
EXERCISE_PATTERNS = [r"运动", r"锻炼", r"跑步", r"健身", r"走多少"]
SEVERITY_PATTERNS = [r"严重", r"要紧", r"风险", r"怎么办", r"下一步", r"担心", r"需要治疗"]

TAG_KEYWORDS = {
    "lipid": ["血脂", "胆固醇", "甘油三酯", "低密度", "高密度"],
    "glucose": ["血糖", "糖化", "尿糖", "糖尿病"],
    "blood_pressure": ["血压"],
    "liver": ["肝功", "转氨酶", "谷丙", "谷草", "谷氨酰", "脂肪肝", "肝囊肿", "肝脏"],
    "uric_acid": ["尿酸", "痛风"],
    "kidney": ["肌酐", "尿蛋白", "肾功能", "肾脏"],
    "anemia": ["贫血", "血红蛋白"],
    "thyroid": ["甲状腺", "甲功", "TSH", "促甲状腺"],
    "breast": ["乳腺"],
    "blood": ["血常规", "白细胞", "血小板"],
    "electrolyte": ["血钾", "电解质", "钾"],
    "weight": ["体重", "BMI", "减肥", "超重", "肥胖"],
}

REFUSAL_MED = (
    "涉及用药、剂量或停药/换药的问题，需要由医生结合你的病史和检查结果面诊决定，我不能提供用药或剂量建议。"
    "建议你带上「就诊摘要」到相关专科咨询医生；不要自行调整正在使用的药物。"
)
REFUSAL_DIAG = (
    "仅凭体检指标不能确诊疾病，需要医生结合病史、体格检查和进一步检查综合判断。"
    "你可以先查看报告里的指标解读和「就诊摘要」，并携带完整报告到相应专科面诊。"
)
EMERGENCY_ANSWER = (
    "你描述的情况可能属于急症信号，请立即停止当前活动，尽快就医或拨打 120，不要等待线上回复。"
    "如果正在出现胸痛、呼吸困难、意识模糊等，请让身边人协助就医。"
)


def _matches(patterns: list[str], text: str) -> bool:
    return any(re.search(pattern, text) for pattern in patterns)


def _match_conditions(question: str, report: dict, analysis: dict) -> tuple[set[str], set[str], list[dict], list[dict]]:
    upper = question.upper()
    codes: set[str] = set()
    for code, meta in CATALOG.items():
        names = [meta.get("name", ""), code, *meta.get("aliases", [])]
        for alias in names:
            alias = str(alias).strip()
            if len(alias) >= 2 and alias.upper() in upper:
                codes.add(code)
                break
    tags = {tag for tag, words in TAG_KEYWORDS.items() if any(w.upper() in upper for w in words)}

    findings = analysis.get("findings", [])
    matched = [f for f in findings if f["code"] in codes or (tags & set(f.get("tags", [])))]
    matched.sort(key=lambda f: 0 if f["code"] in codes else 1)
    finding_codes = {f["code"] for f in findings}
    normal_matches = [
        ind
        for ind in report.get("indicators", [])
        if ind.get("code") in codes and ind["code"] not in finding_codes and ind.get("value") is not None
    ]
    return codes, tags, matched, normal_matches


def _format_condition_answer(
    question: str,
    matched: list[dict],
    normal_matches: list[dict],
    analysis: dict,
) -> str:
    lines: list[str] = []
    if matched:
        lines.append("根据本次报告：")
        for f in matched[:3]:
            ref = f"，参考 {f['ref_text']}" if f.get("ref_text") else ""
            lines.append(
                f"{f['name']}：{f['value_display']}{ref}，{f['risk_label']}。{f['explanation']}"
                f" 建议：{f['next_action']}"
            )
    if normal_matches:
        for ind in normal_matches[:3]:
            unit = ind.get("unit") or ""
            value_text = f"{ind['value']} {unit}".strip() if ind.get("value") is not None else (ind.get("value_text") or "")
            ref = f"，参考 {ind['ref_text']}" if ind.get("ref_text") else ""
            lines.append(f"{ind['name']}：本次 {value_text}{ref}，在参考范围内。")
    plan = analysis.get("plan", {})
    if _matches(DIET_PATTERNS, question):
        diet = plan.get("diet") or []
        if diet:
            lines.append("饮食上可以先做到：")
            for item in diet[:3]:
                lines.append(f"- {item}")
    if _matches(EXERCISE_PATTERNS, question):
        exercise = plan.get("exercise") or []
        if exercise:
            lines.append("运动安排：")
            for item in exercise[:2]:
                lines.append(f"- {item}")
    lines.append("以上为健康管理参考，具体诊疗请以医生面诊为准。")
    return "\n".join(lines)


def _format_followups(report: dict, analysis: dict) -> str:
    followups = analysis.get("plan", {}).get("followups") or []
    if not followups:
        return "本次报告没有需要特别安排的复查项目，建议按年度体检复查；如出现不适或指标明显变化，请提前就医。"
    today = today_iso()
    lines = ["按本次报告的复查提醒建议："]
    for item in followups:
        due = add_days(report.get("report_date") or today, item.get("days", 0))
        overdue = due < today
        suffix = f"建议时间 {due}，已到期，请尽快安排" if overdue else f"建议时间 {due} 前后"
        lines.append(f"- {item['title']}：{item.get('window') or ''}（{item.get('department') or '全科'}；{suffix}）")
    lines.append("如期间症状加重或出现明显不适，不要等到复查时间，请提前就医。")
    return "\n".join(lines)


def answer_question(question: str, report: dict, analysis: dict, profile: dict | None = None) -> dict:
    q = (question or "").strip()
    sources = ["本次体检报告", "体检指标科普知识库（演示版）"]

    if _matches(EMERGENCY_PATTERNS, q):
        return {
            "answer": EMERGENCY_ANSWER,
            "refused": False,
            "emergency": True,
            "sources": [],
            "disclaimer": DISCLAIMER,
            "ai_label": AI_LABEL,
        }

    if _matches(MED_PATTERNS, q):
        return {
            "answer": REFUSAL_MED,
            "refused": True,
            "emergency": False,
            "sources": [],
            "disclaimer": DISCLAIMER,
            "ai_label": AI_LABEL,
        }

    if _matches(DIAG_PATTERNS, q):
        return {
            "answer": REFUSAL_DIAG,
            "refused": True,
            "emergency": False,
            "sources": [],
            "disclaimer": DISCLAIMER,
            "ai_label": AI_LABEL,
        }

    if _matches(FOLLOWUP_PATTERNS, q):
        answer = _format_followups(report, analysis)
        safe, _ = check_output_safety(answer)
        if not safe:
            answer = "请按报告中的复查提醒时间安排复查；如症状加重请提前就医。"
        return {
            "answer": answer,
            "refused": False,
            "emergency": False,
            "sources": sources,
            "disclaimer": DISCLAIMER,
            "ai_label": AI_LABEL,
        }

    codes, tags, matched, normal_matches = _match_conditions(q, report, analysis)
    if codes or tags:
        if matched or normal_matches:
            answer = _format_condition_answer(q, matched, normal_matches, analysis)
        else:
            answer = (
                "本次报告中未找到相关指标的结果。可以问我报告里已有的指标，"
                "例如血脂、血糖、尿酸、肝功能、血常规或超声提示。"
            )
        safe, _ = check_output_safety(answer)
        if not safe:
            answer = "请结合报告中的指标解读和复查建议，必要时咨询医生。"
        return {
            "answer": answer,
            "refused": False,
            "emergency": False,
            "sources": sources,
            "disclaimer": DISCLAIMER,
            "ai_label": AI_LABEL,
        }

    if _matches(DIET_PATTERNS, q) or _matches(EXERCISE_PATTERNS, q):
        plan = analysis.get("plan", {})
        lines: list[str] = []
        if _matches(DIET_PATTERNS, q):
            lines.append("饮食上可以先这样做：")
            lines.extend(f"- {item}" for item in (plan.get("diet") or [])[:4])
        if _matches(EXERCISE_PATTERNS, q):
            lines.append("运动安排：")
            lines.extend(f"- {item}" for item in (plan.get("exercise") or [])[:3])
        lines.append("如果有具体指标异常，也可以直接问我该指标，我会结合本次结果说明。")
        answer = "\n".join(lines) if len(lines) > 1 else "你可以结合 90 天行动计划调整饮食和运动；具体请以医生或营养师建议为准。"
        return {
            "answer": answer,
            "refused": False,
            "emergency": False,
            "sources": sources,
            "disclaimer": DISCLAIMER,
            "ai_label": AI_LABEL,
        }

    if _matches(SEVERITY_PATTERNS, q):
        counts = analysis.get("counts", {})
        findings = analysis.get("findings", [])
        parts = [f"本次报告整体关注级别为「{analysis.get('risk_label', '')}」，共 {counts.get('total', 0)} 项需要关注的内容。"]
        if analysis.get("emergency") and analysis.get("emergency_message"):
            parts.append(analysis["emergency_message"])
        if findings:
            top = findings[0]
            parts.append(f"最优先处理的是「{top['title']}」：{top['next_action']}")
            if len(findings) > 1:
                second = findings[1]
                parts.append(f"其次关注「{second['title']}」，{second['next_action']}")
        else:
            parts.append("本次未见明显异常，保持健康生活方式并按年度体检复查即可。")
        answer = "".join(parts)
        return {
            "answer": answer,
            "refused": False,
            "emergency": False,
            "sources": sources,
            "disclaimer": DISCLAIMER,
            "ai_label": AI_LABEL,
        }

    answer = (analysis.get("summary") or "") + " 你可以继续问我报告里的具体指标、复查时间，或饮食运动安排。"
    return {
        "answer": answer,
        "refused": False,
        "emergency": False,
        "sources": sources,
        "disclaimer": DISCLAIMER,
        "ai_label": AI_LABEL,
    }
