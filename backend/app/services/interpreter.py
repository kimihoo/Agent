"""把规则引擎结果组织成用户可读的解读、90 天计划与就诊摘要。"""

from __future__ import annotations

from ..utils import fmt_num, now_iso
from . import llm
from .rules import (
    RISK_LABELS,
    collect_followups,
    count_risks,
    evaluate_emergency,
    evaluate_indicators,
    overall_risk,
)
from .safety import AI_LABEL, DISCLAIMER, check_output_safety

TAG_ORDER = [
    "glucose",
    "blood_pressure",
    "lipid",
    "liver",
    "uric_acid",
    "kidney",
    "anemia",
    "thyroid",
    "breast",
    "blood",
    "electrolyte",
    "weight",
    "other",
]

FOCUS_TEMPLATES = {
    "glucose": {
        "title": "稳住血糖",
        "actions": [
            "把含糖饮料、甜点和白粥白面减半，主食一半换成全谷物或杂豆",
            "先吃蔬菜和蛋白质，再吃主食；饭后步行 15–20 分钟",
            "每周至少 5 天进行 30 分钟中等强度运动，超重者以 3 个月减重 3%–5% 为目标",
        ],
        "target": "3 个月复查空腹血糖与糖化血红蛋白",
    },
    "blood_pressure": {
        "title": "把血压管起来",
        "actions": [
            "在家早晚各测 1 次血压，连续 7 天记录，就诊时带给医生",
            "每天食盐 <5 g，少吃腌制品、外卖和加工肉",
            "每周 150 分钟中等强度有氧运动，限制饮酒",
        ],
        "target": "2–4 周复测血压并记录；如持续 ≥140/90 请就诊",
    },
    "lipid": {
        "title": "管理血脂",
        "actions": [
            "少吃肥肉、油炸食品和奶油糕点，每周吃 2 次鱼类，增加燕麦、豆类和蔬菜",
            "每周至少 5 天快走、骑车等中等强度运动 30 分钟",
            "超重者先以 3 个月减重 3%–5% 为目标",
        ],
        "target": "3 个月复查血脂四项",
    },
    "liver": {
        "title": "给肝脏减负",
        "actions": [
            "严格戒酒，避免不明成分保健品和随意用药",
            "控制体重，避免快速极端节食，规律三餐",
            "每周运动 150 分钟以上，保证睡眠",
        ],
        "target": "按复查时间复查肝功能与腹部超声",
    },
    "uric_acid": {
        "title": "降低尿酸",
        "actions": [
            "少喝啤酒和含糖饮料，少吃动物内脏、浓肉汤和部分海鲜",
            "每天饮水约 2000 ml（心肾功能受限者遵医嘱）",
            "规律运动但避免突然剧烈运动，控制体重循序渐进",
        ],
        "target": "3 个月复查尿酸",
    },
    "kidney": {
        "title": "保护肾脏",
        "actions": [
            "按建议复查清晨尿常规与肾功能",
            "控制血压和血糖，清淡低盐饮食",
            "避免自行服用止痛药、不明成分中草药或保健品",
        ],
        "target": "1–3 个月复查尿常规与肾功能",
    },
    "anemia": {
        "title": "查明贫血原因",
        "actions": [
            "适量增加瘦红肉、动物血或肝脏（每周 1–2 次、少量），搭配富含维生素 C 的蔬果",
            "不要自行长期补铁，先复查血常规并评估铁蛋白等指标",
            "如月经量多、黑便或明显乏力，尽快就医",
        ],
        "target": "1–3 个月复查血常规并咨询医生",
    },
    "thyroid": {
        "title": "关注甲状腺",
        "actions": [
            "按复查时间复查甲功（TSH、FT4）和甲状腺超声",
            "不自行服用或调整甲状腺相关药物",
            "规律作息，避免过度压力，如备孕或怀孕请提前告知医生",
        ],
        "target": "按复查时间表随访甲状腺功能与超声",
    },
    "breast": {
        "title": "乳腺结节随访",
        "actions": [
            "按 BI-RADS 分级时间复查乳腺超声",
            "如结节明显增大、出现异常溢液或疼痛，提前就诊",
            "不自行按摩或使用成分不明的外用产品",
        ],
        "target": "按复查时间表到乳腺外科随访",
    },
    "blood": {
        "title": "复查血常规",
        "actions": [
            "按建议时间复查血常规，观察指标变化",
            "如出现发热、明显乏力、出血倾向等，及时就医",
            "避免自行用药或自行判断原因",
        ],
        "target": "按复查时间复查血常规",
    },
    "electrolyte": {
        "title": "复查电解质",
        "actions": [
            "按建议复查电解质，避免脱水",
            "不自行补钾或滥用利尿剂",
            "如出现心慌、乏力、胸闷，立即就医",
        ],
        "target": "1–2 周复查电解质",
    },
    "weight": {
        "title": "体重管理",
        "actions": [
            "每餐一半蔬菜、四分之一优质蛋白、四分之一主食",
            "每周记录体重与腰围，避免含糖饮料和夜宵",
            "每周 150–300 分钟运动 + 2 次力量训练，循序渐进",
        ],
        "target": "3 个月减重 3%–5%",
    },
    "other": {
        "title": "按建议复查并咨询医生",
        "actions": [
            "携带完整报告咨询全科或相应专科",
            "按复查时间复测相关指标",
            "如症状加重或出现明显不适，提前就医",
        ],
        "target": "3 个月复查相关指标",
    },
}

DIET_EXTRAS = {
    "glucose": "主食定量，先吃蔬菜和蛋白质再吃主食；把含糖饮料和甜点换成白水或无糖茶。",
    "lipid": "减少肥肉、动物油、奶油糕点和反式脂肪；每周吃 2 次鱼类，适量豆类和燕麦。",
    "liver": "严格戒酒，避免不明成分保健品叠加；规律三餐，不快速极端节食。",
    "uric_acid": "少喝啤酒和含糖饮料，少吃动物内脏、浓肉汤和部分海鲜；每天饮水约 2000 ml（心肾功能受限者遵医嘱）。",
    "blood_pressure": "少盐少油，少吃腌制品、外卖和加工肉；增加蔬菜、全谷物（肾功能异常者遵医嘱）。",
    "anemia": "适量瘦红肉、动物血或肝脏（每周 1–2 次、少量），搭配富含维生素 C 的蔬果促进铁吸收。",
    "kidney": "清淡饮食，按医生建议控制蛋白质和盐；不自行服用止痛药、不明成分中草药或保健品。",
}

DIET_BASE = [
    "每天蔬菜 300–500 g、水果 200–350 g，主食粗细搭配，少精制碳水和含糖饮料。",
    "每天食盐 <5 g、烹调油 25–30 g，少吃腌制、油炸和加工食品。",
    "戒酒或严格限酒；不吸烟，避免二手烟。",
]

EXERCISE_BASE = [
    "每周累计至少 150 分钟中等强度有氧运动（快走、骑车、游泳等），可拆成每次 30 分钟、每周 5 天。",
    "每周 2 次力量训练（深蹲、俯卧撑、弹力带等），量力而行，注意热身。",
    "每坐 1 小时起身活动 3–5 分钟；体重较大或关节不适时优先选择快走、游泳、骑车等低冲击运动。",
]


def _active_tags(findings: list[dict]) -> list[str]:
    present: set[str] = set()
    for f in findings:
        if f["risk"] in ("high", "medium"):
            present.update(f["tags"])
    return [tag for tag in TAG_ORDER if tag in present]


def _reason_for_tag(tag: str, findings: list[dict]) -> str:
    related = [f for f in findings if tag in f["tags"] and f["risk"] in ("high", "medium")]
    if not related:
        related = [f for f in findings if tag in f["tags"]]
    parts = [f"{f['title']}（{f['value_display']}）" if f.get("value_display") else f["title"] for f in related[:2]]
    return "本次提示：" + "、".join(parts)


def _weight_target(profile: dict) -> str:
    weight = profile.get("weight_kg")
    if weight:
        low = round(float(weight) * 0.03, 1)
        high = round(float(weight) * 0.05, 1)
        return f"3 个月减重 3%–5%（约 {fmt_num(low)}–{fmt_num(high)} kg）"
    return "3 个月减重 3%–5%"


def build_plan(
    findings: list[dict],
    profile: dict | None,
    emergency: bool,
    emergency_message: str | None,
) -> dict:
    profile = profile or {}
    active_tags = _active_tags(findings)
    focus: list[dict] = []

    if emergency:
        top = next((f for f in findings if f.get("emergency")), findings[0] if findings else None)
        focus.append(
            {
                "title": "优先完成就医评估",
                "reason": emergency_message or "存在需要尽快处理的情况",
                "actions": [top["next_action"]] if top else ["请尽快就医或拨打 120。"],
                "target": "按红色提示尽快就医；完成医生评估后，再执行下面的生活方式计划。",
            }
        )

    max_focus = 3
    for tag in active_tags:
        if len(focus) >= max_focus:
            break
        template = FOCUS_TEMPLATES.get(tag)
        if not template:
            continue
        target = _weight_target(profile) if tag == "weight" and not profile.get("is_pregnant") else template["target"]
        focus.append(
            {
                "title": template["title"],
                "reason": _reason_for_tag(tag, findings),
                "actions": list(template["actions"]),
                "target": target,
            }
        )

    if not focus:
        if findings:
            top = findings[0]
            focus.append(
                {
                    "title": "按计划复查随访",
                    "reason": "本次主要为低关注提示：" + "、".join(f["title"] for f in findings[:3]),
                    "actions": [top["next_action"]],
                    "target": "按复查时间表随访；出现症状或指标变化时提前就医。",
                }
            )
        else:
            focus.append(
                {
                    "title": "保持当前好习惯",
                    "reason": "本次报告暂未发现需要特别关注的异常指标。",
                    "actions": [
                        "保持每周 150 分钟中等强度运动和 2 次力量训练",
                        "均衡饮食、规律作息、戒烟限酒",
                        "按年度体检复查，关注指标长期趋势",
                    ],
                    "target": "保持体重稳定，按年度复查。",
                }
            )

    tags_for_content = active_tags if active_tags else []
    diet = list(DIET_BASE)
    for tag in tags_for_content:
        extra = DIET_EXTRAS.get(tag)
        if extra and extra not in diet:
            diet.append(extra)
    diet = diet[:5]

    if emergency:
        exercise = [
            "当前存在需要优先就医的异常，请先完成医生评估；在医生允许前避免剧烈运动。",
            "日常可保持轻松步行，量力而行；如出现胸闷、胸痛、气短、头晕，立即停止并就医。",
        ]
    else:
        exercise = list(EXERCISE_BASE)
        if any(f["risk"] == "high" for f in findings):
            exercise.append("如运动中出现胸闷、胸痛、心慌、头晕等不适，立即停止并就医。")
        exercise = exercise[:4]

    monitoring = ["每周固定 1 次测体重（晨起空腹、排便后）并记录变化趋势。"]
    if "blood_pressure" in tags_for_content:
        monitoring.append("如血压偏高，建议早晚各测 1 次，连续记录 7 天，就诊时带给医生。")
    if "glucose" in tags_for_content:
        monitoring.append("如医生建议，可记录空腹或餐后 2 小时血糖；不要自行调整药物。")
    monitoring.append("按复查提醒的时间复测相关指标；如症状加重或出现新不适，提前就医。")
    if profile.get("is_pregnant"):
        monitoring.insert(0, "孕期饮食、运动和监测目标请遵循产科医生方案。")

    return {
        "focus": focus,
        "diet": diet,
        "exercise": exercise,
        "monitoring": monitoring,
        "followups": [],
    }


def _template_summary(
    findings: list[dict],
    risk_level: str,
    counts: dict,
    total_indicators: int,
    emergency: bool,
    special_notes: list[str],
) -> str:
    parts: list[str] = []
    if emergency:
        parts.append("本次结果中出现需要立即重视的异常提示，请优先按红色提示尽快就医或拨打 120，不要只依赖线上解读。")
    if counts["total"] == 0:
        parts.append("本次报告暂未发现需要特别关注的异常指标，整体关注级别为「低关注」。")
        parts.append("建议继续保持规律作息、均衡饮食和每周 150 分钟运动，并按年度体检复查。")
    else:
        label = RISK_LABELS[risk_level]
        parts.append(
            f"本次报告共梳理 {total_indicators} 项指标，发现 {counts['total']} 项需要关注的内容，"
            f"整体关注级别为「{label}」。"
        )
        top = findings[:3]
        top_text = "；".join(
            f"{f['title']}（{f['value_display']}）" if f.get("value_display") else f["title"] for f in top
        )
        parts.append(f"最需要留意的是：{top_text}。")
        parts.append(f"下一步：{findings[0]['next_action']}")
        if risk_level != "high":
            parts.append("其余多数问题可以先通过 90 天行动计划逐步改善，并按复查时间表随访。")
    if special_notes:
        parts.append(special_notes[0])
    return "".join(parts)


def _attach_trends(findings: list[dict], previous_report: dict | None) -> None:
    if not previous_report:
        return
    prev_map = {
        ind.get("code"): ind
        for ind in previous_report.get("indicators", [])
        if ind.get("value") is not None
    }
    for f in findings:
        prev = prev_map.get(f["code"])
        if not prev or prev.get("value") is None or f.get("value") is None:
            continue
        try:
            prev_value = float(prev["value"])
            cur_value = float(f["value"])
        except (TypeError, ValueError):
            continue
        delta = round(cur_value - prev_value, 2)
        direction = "up" if delta > 0 else "down" if delta < 0 else "flat"
        unit = f.get("unit") or ""
        f["trend"] = {
            "previous_value": prev_value,
            "previous_display": f"{fmt_num(prev_value)} {unit}".strip(),
            "previous_date": previous_report.get("report_date", ""),
            "delta": delta,
            "direction": direction,
        }


def _build_questions(findings: list[dict], profile: dict | None) -> list[str]:
    questions: list[str] = []
    tags: set[str] = set()
    for f in findings[:3]:
        tags.update(f["tags"])
        value = f.get("value_display") or f["title"]
        questions.append(f"我的{f['name']}{value}，需要先复查还是进一步用药评估？还需要做哪些检查？")
    tag_questions = {
        "glucose": "血糖相关指标需要复查空腹血糖、糖化血红蛋白，还是做口服葡萄糖耐量试验？",
        "blood_pressure": "我的血压需要达到什么控制目标？是否需要做进一步检查？",
        "lipid": "我的血脂控制目标是多少？是否需要用药评估？",
        "liver": "转氨酶升高和脂肪肝需要进一步查肝炎病毒、肝脏弹性等检查吗？",
        "uric_acid": "尿酸需要只靠饮食控制，还是需要药物评估？",
        "kidney": "尿蛋白或肌酐异常需要复查哪些项目？",
        "anemia": "贫血需要进一步查铁蛋白、维生素 B12 或叶酸吗？",
        "thyroid": "甲状腺结节或甲功异常需要多久复查一次？是否需要穿刺？",
        "breast": "乳腺结节需要多久复查一次？",
        "weight": "我的体重管理目标怎么制定更安全？",
    }
    for tag in TAG_ORDER:
        if tag in tags and tag in tag_questions:
            questions.append(tag_questions[tag])
    if not findings:
        questions.append("本次体检结果整体正常，下一年的体检项目是否需要调整？")
    deduped: list[str] = []
    for q in questions:
        if q not in deduped:
            deduped.append(q)
    return deduped[:5]


def _bmi_text(profile: dict | None) -> str:
    if not profile:
        return ""
    height = profile.get("height_cm")
    weight = profile.get("weight_kg")
    if not height or not weight:
        return ""
    try:
        bmi = float(weight) / ((float(height) / 100) ** 2)
        return f"{bmi:.1f}"
    except (TypeError, ValueError, ZeroDivisionError):
        return ""


def build_doctor_summary(
    findings: list[dict],
    profile: dict | None,
    report: dict,
    emergency_message: str | None,
) -> dict:
    profile = profile or {}
    sex_label = {"male": "男", "female": "女", "other": "其他"}.get(profile.get("sex"), "未填写")
    bmi = _bmi_text(profile)
    basic = f"基本信息：{sex_label}，{profile.get('age', '未填写')} 岁"
    if profile.get("height_cm"):
        basic += f"；身高 {fmt_num(profile.get('height_cm'))} cm"
    if profile.get("weight_kg"):
        basic += f"，体重 {fmt_num(profile.get('weight_kg'))} kg"
    if bmi:
        basic += f"，BMI {bmi}"
    chronic = "、".join(profile.get("chronic_conditions") or []) or "无"
    meds = "、".join(profile.get("medications") or []) or "无"
    basic += f"；慢病：{chronic}；在用药物：{meds}"

    flag_labels = {"high": "偏高", "low": "偏低", "positive": "阳性", "note": "提示"}
    items = []
    lines = ["【体检报告就诊摘要】", basic, f"报告日期：{report.get('report_date')}  体检类型：{report.get('exam_type')}", ""]
    lines.append("异常/需关注项：")
    if findings:
        for f in findings:
            flag_label = flag_labels.get(f["flag"], f["flag"])
            ref = f"，参考 {f['ref_text']}" if f.get("ref_text") else ""
            trend_text = ""
            if f.get("trend"):
                t = f["trend"]
                arrow = {"up": "↑", "down": "↓", "flat": "→"}[t["direction"]]
                trend_text = f"，较 {t['previous_date']} {arrow}{fmt_num(abs(t['delta']))}"
            lines.append(f"- {f['name']}：{f['value_display']}（{flag_label}{ref}）[{f['risk_label']}]{trend_text}")
            items.append(
                {
                    "name": f["name"],
                    "value_display": f["value_display"],
                    "flag": f["flag"],
                    "risk": f["risk"],
                    "risk_label": f["risk_label"],
                    "ref_text": f.get("ref_text", ""),
                    "trend": f.get("trend"),
                }
            )
    else:
        lines.append("- 本次未见需要特别关注的异常项")

    questions = _build_questions(findings, profile)
    lines.append("")
    lines.append("建议咨询医生：")
    for i, question in enumerate(questions, 1):
        lines.append(f"{i}. {question}")
    if emergency_message:
        lines.append("")
        lines.append(f"紧急提示：{emergency_message}")
    lines.append("")
    lines.append("说明：本摘要由用户授权的体检数据自动整理，仅供就诊沟通参考，不构成诊断或治疗方案。")

    return {"text": "\n".join(lines), "items": items, "questions": questions}


def _special_notes(profile: dict | None, findings: list[dict]) -> list[str]:
    notes: list[str] = []
    profile = profile or {}
    if profile.get("is_pregnant"):
        notes.append("孕期体检指标与一般人群参考范围不同，请以产科医生解读为准；本服务中的体重与运动目标不适用于孕期。")
    if profile.get("chronic_conditions") or profile.get("medications"):
        notes.append("你填写了慢病或用药信息，指标控制目标可能与一般人群不同，请以主诊医生意见为准。")
    return notes


def build_analysis(
    report: dict,
    profile: dict | None,
    previous_report: dict | None = None,
) -> dict:
    indicators = report.get("indicators", [])
    findings = evaluate_indicators(indicators, profile)
    _attach_trends(findings, previous_report)

    counts = count_risks(findings)
    risk_level = overall_risk(findings)
    emergency, emergency_reasons, emergency_message = evaluate_emergency(findings, profile)
    special_notes = _special_notes(profile, findings)
    plan = build_plan(findings, profile, emergency, emergency_message)
    followups = collect_followups(findings)
    plan["followups"] = followups

    summary_template = _template_summary(findings, risk_level, counts, len(indicators), emergency, special_notes)
    llm_payload = {
        "risk_level": RISK_LABELS[risk_level],
        "emergency": emergency,
        "counts": counts,
        "total_indicators": len(indicators),
        "top_findings": [
            {
                "name": f["name"],
                "value_display": f["value_display"],
                "risk_label": f["risk_label"],
                "title": f["title"],
                "next_action": f["next_action"],
            }
            for f in findings[:5]
        ],
        "special_notes": special_notes,
        "must_keep": "不诊断、不开药、不改变风险等级、保留急症提示与复查建议",
    }
    summary, generation_mode = llm.polish_summary(llm_payload, summary_template)
    safe, _hits = check_output_safety(summary)
    if not safe:
        summary = summary_template
        generation_mode = "rules_template"

    doctor_summary = build_doctor_summary(findings, profile, report, emergency_message)

    return {
        "risk_level": risk_level,
        "risk_label": RISK_LABELS[risk_level],
        "emergency": emergency,
        "emergency_reasons": emergency_reasons,
        "emergency_message": emergency_message,
        "counts": counts,
        "total_indicators": len(indicators),
        "summary": summary,
        "generation_mode": generation_mode,
        "findings": findings,
        "plan": plan,
        "followups": followups,
        "doctor_summary": doctor_summary,
        "special_notes": special_notes,
        "sources": [
            "体检指标科普知识库（演示版，上线前需执业医师审核）",
            "《中国居民膳食指南（2022）》通用要点",
            "常见体检异常健康管理通用建议（演示版）",
        ],
        "disclaimer": DISCLAIMER,
        "ai_label": AI_LABEL,
        "previous_report_id": previous_report.get("id") if previous_report else None,
        "previous_report_date": previous_report.get("report_date") if previous_report else None,
        "analyzed_at": now_iso(),
    }
