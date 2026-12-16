"""确定性规则引擎：异常指标分层、红线提示、复查计划聚合。

安全关键逻辑（风险等级、急症提示、复查时间）全部放在这里，
LLM 只负责后续的语言润色，不参与风险判定。
"""

from __future__ import annotations

from ..data.indicators import CATALOG, NEGATIVE_WORDS, get_ref
from ..utils import fmt_num

RISK_LABELS = {"low": "低关注", "medium": "中关注", "high": "高关注"}
RISK_ORDER = {"high": 0, "medium": 1, "low": 2}

EMERGENCY_SYMPTOMS = [
    "胸痛",
    "呼吸困难",
    "晕厥或意识模糊",
    "剧烈腹痛",
    "呕血或黑便",
]


def _make(
    ind: dict,
    profile: dict | None,
    *,
    flag: str,
    risk: str,
    title: str,
    explanation: str,
    next_action: str,
    department: str | None = None,
    recheck: str = "",
    followup_days: int | None = None,
    followup_title: str | None = None,
    emergency: bool = False,
    tags: tuple[str, ...] = (),
) -> dict:
    code = ind.get("code", "")
    meta = CATALOG.get(code) or {}
    value = ind.get("value")
    unit = ind.get("unit") or meta.get("unit") or ""
    if value is not None:
        value_display = f"{fmt_num(value)} {unit}".strip()
    else:
        value_display = (ind.get("value_text") or "").strip()
    return {
        "code": code,
        "name": ind.get("name") or meta.get("name") or code,
        "value": value,
        "value_text": ind.get("value_text"),
        "value_display": value_display,
        "unit": unit,
        "ref_low": ind.get("ref_low"),
        "ref_high": ind.get("ref_high"),
        "ref_text": ind.get("ref_text") or meta.get("ref_text") or "",
        "flag": flag,
        "risk": risk,
        "risk_label": RISK_LABELS[risk],
        "title": title,
        "explanation": explanation,
        "next_action": next_action,
        "department": department or meta.get("department") or "全科",
        "recheck": recheck,
        "followup_title": followup_title,
        "followup_days": followup_days,
        "emergency": emergency,
        "tags": list(tags),
        "trend": None,
    }


def _ref_bounds(ind: dict, code: str, profile: dict | None) -> tuple[float | None, float | None]:
    low = ind.get("ref_low")
    high = ind.get("ref_high")
    if low is None or high is None:
        d_low, d_high = get_ref(code, (profile or {}).get("sex"))
        low = d_low if low is None else low
        high = d_high if high is None else high
    return low, high


def _eval_sbp(ind, profile):
    v = ind.get("value")
    if v is None:
        return None
    if v >= 180:
        return _make(
            ind, profile, flag="high", risk="high", title="收缩压显著升高",
            explanation="收缩压达到 180 mmHg 及以上属于需要立即处理的范围。",
            next_action="请立即休息并尽快就医；如伴胸痛、呼吸困难、剧烈头痛或意识异常，立即拨打 120。",
            recheck="立即或今日就医", followup_days=0, followup_title="立即就医（血压）",
            emergency=True, tags=("blood_pressure",), department="心血管内科 / 急诊",
        )
    if v >= 160:
        return _make(
            ind, profile, flag="high", risk="high", title="收缩压明显偏高",
            explanation="收缩压达到 160 mmHg 及以上需要医生评估，单次测量也不能掉以轻心。",
            next_action="建议 1–2 周内到心内科或全科就诊，并在家监测血压、记录早晚数值。",
            recheck="1–2 周内门诊评估", followup_days=14, followup_title="尽快评估血压",
            tags=("blood_pressure",),
        )
    if v >= 140:
        return _make(
            ind, profile, flag="high", risk="medium", title="收缩压偏高",
            explanation="收缩压达到 140 mmHg 及以上属于高血压范围，但单次体检结果不能直接确诊，需要不同日期重复测量确认。",
            next_action="建议 2–4 周内复测血压或到心内科/全科门诊评估，同时减少盐摄入、规律运动。",
            recheck="2–4 周内复测或门诊评估", followup_days=28, followup_title="复测血压",
            tags=("blood_pressure",),
        )
    if v >= 120:
        return _make(
            ind, profile, flag="note", risk="low", title="收缩压处于正常高值",
            explanation="收缩压 120–139 mmHg 属于正常高值，尚未达到高血压范围，但值得提前关注。",
            next_action="建议低盐饮食、规律运动，并在 1–3 个月内复测血压；如多次 ≥140/90 请就诊。",
            recheck="1–3 个月复测血压", followup_days=90, followup_title="复测血压",
            tags=("blood_pressure",),
        )
    if v < 90:
        return _make(
            ind, profile, flag="low", risk="medium", title="收缩压偏低",
            explanation="收缩压低于 90 mmHg 属于偏低范围，部分人平时血压就偏低。",
            next_action="建议复测血压；如伴头晕、乏力、站起时眼前发黑或晕厥，请及时就医。",
            recheck="复测血压并咨询全科", followup_days=30, followup_title="复测血压",
            tags=("blood_pressure",),
        )
    return None


def _eval_dbp(ind, profile):
    v = ind.get("value")
    if v is None:
        return None
    if v >= 110:
        return _make(
            ind, profile, flag="high", risk="high", title="舒张压显著升高",
            explanation="舒张压达到 110 mmHg 及以上属于需要立即处理的范围。",
            next_action="请立即休息并尽快就医；如伴胸痛、呼吸困难、剧烈头痛或意识异常，立即拨打 120。",
            recheck="立即或今日就医", followup_days=0, followup_title="立即就医（血压）",
            emergency=True, tags=("blood_pressure",), department="心血管内科 / 急诊",
        )
    if v >= 100:
        return _make(
            ind, profile, flag="high", risk="high", title="舒张压明显偏高",
            explanation="舒张压达到 100 mmHg 及以上需要医生评估。",
            next_action="建议 1–2 周内到心内科或全科就诊，并在家监测血压、记录早晚数值。",
            recheck="1–2 周内门诊评估", followup_days=14, followup_title="尽快评估血压",
            tags=("blood_pressure",),
        )
    if v >= 90:
        return _make(
            ind, profile, flag="high", risk="medium", title="舒张压偏高",
            explanation="舒张压达到 90 mmHg 及以上属于高血压范围，需要不同日期复测确认。",
            next_action="建议 2–4 周内复测血压或到心内科/全科门诊评估，同时减少盐摄入、规律运动。",
            recheck="2–4 周内复测或门诊评估", followup_days=28, followup_title="复测血压",
            tags=("blood_pressure",),
        )
    if v >= 80:
        return _make(
            ind, profile, flag="note", risk="low", title="舒张压处于正常高值",
            explanation="舒张压 80–89 mmHg 属于正常高值，值得提前关注。",
            next_action="建议低盐饮食、规律运动，并在 1–3 个月内复测血压。",
            recheck="1–3 个月复测血压", followup_days=90, followup_title="复测血压",
            tags=("blood_pressure",),
        )
    if v < 60:
        return _make(
            ind, profile, flag="low", risk="medium", title="舒张压偏低",
            explanation="舒张压低于 60 mmHg 属于偏低范围。",
            next_action="建议复测血压；如伴头晕、乏力、晕厥或明显不适，请及时就医。",
            recheck="复测血压并咨询全科", followup_days=30, followup_title="复测血压",
            tags=("blood_pressure",),
        )
    return None


def _eval_fpg(ind, profile):
    v = ind.get("value")
    if v is None:
        return None
    if v >= 16.7:
        return _make(
            ind, profile, flag="high", risk="high", title="空腹血糖显著升高",
            explanation="空腹血糖达到这个水平需要尽快就医评估，可能存在明显高血糖风险。",
            next_action="请尽快到内分泌科或急诊就诊；如出现恶心呕吐、呼吸深快、明显口渴或意识改变，立即拨打 120。",
            recheck="立即或今日就医", followup_days=0, followup_title="尽快就医（高血糖）",
            emergency=True, tags=("glucose", "weight"), department="内分泌科 / 急诊",
        )
    if v >= 7.0:
        return _make(
            ind, profile, flag="high", risk="high", title="空腹血糖偏高（达到糖尿病诊断参考范围）",
            explanation="空腹血糖 ≥7.0 mmol/L 需要医生重复检测确认；单次结果不能直接确诊糖尿病。",
            next_action="建议 1–2 周内内分泌科就诊，复查空腹血糖和糖化血红蛋白。",
            recheck="1–2 周内内分泌科就诊", followup_days=14, followup_title="内分泌科就诊（血糖）",
            tags=("glucose", "weight"),
        )
    if v >= 6.1:
        return _make(
            ind, profile, flag="high", risk="medium", title="空腹血糖偏高（空腹血糖受损可能）",
            explanation="处于正常上限与糖尿病诊断参考范围之间，是值得重视的血糖信号。",
            next_action="建议 3 个月内复查空腹血糖和糖化血红蛋白；减少含糖饮料和精制主食，饭后步行 15–20 分钟。",
            recheck="3 个月后复查血糖", followup_days=90, followup_title="复查血糖",
            tags=("glucose", "weight"),
        )
    if v < 2.8:
        return _make(
            ind, profile, flag="low", risk="high", title="空腹血糖明显偏低",
            explanation="空腹血糖低于 2.8 mmol/L 属于明显低血糖范围，需要尽快处理。",
            next_action="如伴心慌、出汗、手抖或意识模糊，请立即进食含糖食物并尽快就医；反复低血糖请内分泌科评估。",
            recheck="尽快就医评估", followup_days=0, followup_title="评估低血糖",
            emergency=True, tags=("glucose",),
        )
    if v < 3.9:
        return _make(
            ind, profile, flag="low", risk="medium", title="空腹血糖偏低",
            explanation="空腹血糖低于 3.9 mmol/L 属于偏低范围。",
            next_action="可复查空腹血糖；如经常心慌、出汗、手抖，请及时就医。",
            recheck="2–4 周复查空腹血糖", followup_days=28, followup_title="复查血糖",
            tags=("glucose",),
        )
    return None


def _eval_hba1c(ind, profile):
    v = ind.get("value")
    if v is None:
        return None
    if v >= 6.5:
        return _make(
            ind, profile, flag="high", risk="high", title="糖化血红蛋白偏高（达到糖尿病诊断参考范围）",
            explanation="糖化血红蛋白反映近 2–3 个月平均血糖，达到 6.5% 需要医生结合检测确认。",
            next_action="建议 1–2 周内内分泌科就诊，复查血糖相关指标并评估。",
            recheck="1–2 周内内分泌科就诊", followup_days=14, followup_title="内分泌科就诊（血糖）",
            tags=("glucose", "weight"),
        )
    if v >= 6.0:
        return _make(
            ind, profile, flag="high", risk="medium", title="糖化血红蛋白处于临界范围",
            explanation="6.0%–6.4% 提示近期平均血糖偏高，需要关注饮食与运动。",
            next_action="建议 3 个月复查糖化血红蛋白，控制精制碳水和含糖饮料。",
            recheck="3 个月后复查糖化血红蛋白", followup_days=90, followup_title="复查血糖",
            tags=("glucose", "weight"),
        )
    return None


def _eval_tc(ind, profile):
    v = ind.get("value")
    if v is None:
        return None
    if v >= 7.2:
        return _make(
            ind, profile, flag="high", risk="high", title="总胆固醇明显偏高",
            explanation="总胆固醇明显升高会增加动脉粥样硬化风险，需要医生结合其他指标综合评估。",
            next_action="建议 1–3 个月内到心内科/全科评估；同时减少高饱和脂肪食物，增加蔬菜、全谷物和运动。",
            recheck="1–3 个月复查血脂并门诊评估", followup_days=60, followup_title="复查血脂",
            tags=("lipid", "weight"),
        )
    if v > 5.2:
        return _make(
            ind, profile, flag="high", risk="medium", title="总胆固醇偏高",
            explanation="总胆固醇超过参考上限，长期偏高会增加心血管风险。",
            next_action="建议 3 个月复查血脂；减少肥肉、油炸食品和奶油糕点，增加蔬菜、全谷物和规律运动。",
            recheck="3 个月后复查血脂", followup_days=90, followup_title="复查血脂",
            tags=("lipid", "weight"),
        )
    return None


def _eval_tg(ind, profile):
    v = ind.get("value")
    if v is None:
        return None
    if v >= 5.6:
        return _make(
            ind, profile, flag="high", risk="high", title="甘油三酯明显升高",
            explanation="甘油三酯达到 5.6 mmol/L 及以上会增加急性胰腺炎风险，需要尽快评估。",
            next_action="建议数天内到心内科/内分泌科就诊；严格戒酒，少吃油炸食品、肥肉和甜食。",
            recheck="近期门诊评估并复查血脂", followup_days=7, followup_title="尽快评估甘油三酯",
            tags=("lipid", "weight"),
        )
    if v > 1.7:
        return _make(
            ind, profile, flag="high", risk="medium", title="甘油三酯偏高",
            explanation="甘油三酯受饮食和饮酒影响较大，偏高通常与饮酒、高糖高脂饮食和体重相关。",
            next_action="建议 3 个月复查血脂；限酒、少喝含糖饮料、减少高脂高糖食物，规律运动。",
            recheck="3 个月后复查血脂", followup_days=90, followup_title="复查血脂",
            tags=("lipid", "weight"),
        )
    return None


def _eval_ldl(ind, profile):
    v = ind.get("value")
    if v is None:
        return None
    if v >= 4.9:
        return _make(
            ind, profile, flag="high", risk="high", title="低密度脂蛋白胆固醇明显偏高",
            explanation="低密度脂蛋白胆固醇明显升高会显著增加心血管风险，需要医生评估。",
            next_action="建议 1–2 个月内到心内科/全科就诊评估；如合并糖尿病、高血压或吸烟，控制目标会更严格。",
            recheck="1–2 个月复查血脂并门诊评估", followup_days=60, followup_title="复查血脂",
            tags=("lipid", "weight"),
        )
    if v > 3.4:
        return _make(
            ind, profile, flag="high", risk="medium", title="低密度脂蛋白胆固醇偏高",
            explanation="低密度脂蛋白胆固醇常被称为“坏胆固醇”，偏高会增加动脉粥样硬化风险。",
            next_action="建议 3 个月复查血脂；减少饱和脂肪和反式脂肪，增加膳食纤维和运动；如有糖尿病、高血压等风险请咨询医生目标值。",
            recheck="3 个月后复查血脂", followup_days=90, followup_title="复查血脂",
            tags=("lipid", "weight"),
        )
    return None


def _eval_hdl(ind, profile):
    v = ind.get("value")
    if v is None:
        return None
    low, _high = _ref_bounds(ind, "HDL_C", profile)
    if low is not None and v < low:
        return _make(
            ind, profile, flag="low", risk="medium", title="高密度脂蛋白胆固醇偏低",
            explanation="高密度脂蛋白有助于清除血管中的多余胆固醇，偏低会减弱这种保护作用。",
            next_action="建议规律有氧运动、戒烟限酒、控制体重，3–6 个月复查血脂。",
            recheck="3–6 个月复查血脂", followup_days=90, followup_title="复查血脂",
            tags=("lipid", "weight"),
        )
    return None


def _eval_alt(ind, profile):
    v = ind.get("value")
    if v is None:
        return None
    if v > 200:
        return _make(
            ind, profile, flag="high", risk="high", title="谷丙转氨酶明显升高",
            explanation="谷丙转氨酶超过正常上限 5 倍以上，需要尽快明确原因。",
            next_action="建议 1 周内消化内科/肝病科就诊，复查肝功能并排查肝损伤原因；避免饮酒和不明成分保健品。",
            recheck="1 周内复查肝功能并就诊", followup_days=7, followup_title="尽快复查肝功能",
            tags=("liver",),
        )
    if v > 80:
        return _make(
            ind, profile, flag="high", risk="high", title="谷丙转氨酶升高较明显",
            explanation="谷丙转氨酶超过正常上限 2 倍，提示肝细胞可能受到刺激或损伤。",
            next_action="建议 1–2 周内消化内科/肝病科就诊，复查肝功能并评估脂肪肝、饮酒、药物等因素。",
            recheck="1–2 周复查肝功能", followup_days=14, followup_title="复查肝功能",
            tags=("liver",),
        )
    if v > 40:
        return _make(
            ind, profile, flag="high", risk="medium", title="谷丙转氨酶轻度升高",
            explanation="谷丙转氨酶轻度升高常见于脂肪肝、饮酒、熬夜或药物等，需要结合其他指标看。",
            next_action="建议 4–8 周复查肝功能；戒酒，避免不明成分保健品，控制体重。",
            recheck="4–8 周复查肝功能", followup_days=60, followup_title="复查肝功能",
            tags=("liver",),
        )
    return None


def _eval_ast(ind, profile):
    v = ind.get("value")
    if v is None:
        return None
    if v > 70:
        return _make(
            ind, profile, flag="high", risk="high", title="谷草转氨酶升高较明显",
            explanation="谷草转氨酶明显升高可见于肝脏或其他组织损伤，需要医生评估。",
            next_action="建议 1–2 周内消化内科/肝病科就诊，复查肝功能并结合其他检查判断。",
            recheck="1–2 周复查肝功能", followup_days=14, followup_title="复查肝功能",
            tags=("liver",),
        )
    if v > 35:
        return _make(
            ind, profile, flag="high", risk="medium", title="谷草转氨酶轻度升高",
            explanation="谷草转氨酶轻度升高可能与脂肪肝、饮酒、运动或药物等有关。",
            next_action="建议 4–8 周复查肝功能，避免饮酒和不必要的药物/保健品。",
            recheck="4–8 周复查肝功能", followup_days=60, followup_title="复查肝功能",
            tags=("liver",),
        )
    return None


def _eval_ggt(ind, profile):
    v = ind.get("value")
    if v is None:
        return None
    _low, high = _ref_bounds(ind, "GGT", profile)
    upper = high or 45
    if v > upper * 2.5:
        return _make(
            ind, profile, flag="high", risk="high", title="γ-谷氨酰转肽酶明显升高",
            explanation="该指标明显升高常与饮酒、脂肪肝或胆道问题有关，需要医生评估。",
            next_action="建议 1–2 周内消化内科/肝病科就诊，复查肝功能并戒酒。",
            recheck="1–2 周复查肝功能", followup_days=14, followup_title="复查肝功能",
            tags=("liver",),
        )
    if v > upper:
        return _make(
            ind, profile, flag="high", risk="medium", title="γ-谷氨酰转肽酶偏高",
            explanation="该指标对饮酒、脂肪肝和胆道问题较敏感，偏高需要结合其他肝功指标看。",
            next_action="建议 4–8 周复查肝功能；戒酒，控制体重，避免不明成分保健品。",
            recheck="4–8 周复查肝功能", followup_days=60, followup_title="复查肝功能",
            tags=("liver",),
        )
    return None


def _eval_ua(ind, profile):
    v = ind.get("value")
    if v is None:
        return None
    if v >= 600:
        return _make(
            ind, profile, flag="high", risk="high", title="尿酸明显升高",
            explanation="尿酸达到 600 μmol/L 及以上属于明显升高，痛风和尿酸性肾结石风险增加。",
            next_action="建议 1 个月内到内分泌科或风湿免疫科就诊；严格限酒、少喝含糖饮料，少吃动物内脏、浓肉汤和部分海鲜，多饮水。",
            recheck="1 个月内门诊评估并复查尿酸", followup_days=30, followup_title="评估尿酸",
            tags=("uric_acid", "weight"),
        )
    _low, high = _ref_bounds(ind, "UA", profile)
    if high is not None and v > high:
        return _make(
            ind, profile, flag="high", risk="medium", title="尿酸偏高",
            explanation="尿酸超过参考上限会增加痛风和尿酸性肾结石风险，常与饮食、饮酒和体重相关。",
            next_action="建议 3 个月复查尿酸；少高嘌呤食物和酒，避免含糖饮料，每天饮水约 2000 ml（心肾功能受限者遵医嘱）。",
            recheck="3 个月后复查尿酸", followup_days=90, followup_title="复查尿酸",
            tags=("uric_acid", "weight"),
        )
    return None


def _eval_crea(ind, profile):
    v = ind.get("value")
    if v is None:
        return None
    _low, high = _ref_bounds(ind, "CREA", profile)
    if high is None:
        return None
    if v > high * 1.5:
        return _make(
            ind, profile, flag="high", risk="high", title="肌酐明显升高",
            explanation="血肌酐明显升高可能提示肾脏滤过功能下降，需要尽快评估。",
            next_action="建议 1–2 周内肾内科就诊，复查肾功能和尿常规；避免脱水及自行服用止痛药。",
            recheck="1–2 周复查肾功能", followup_days=14, followup_title="肾内科就诊（肾功能）",
            tags=("kidney",),
        )
    if v > high:
        return _make(
            ind, profile, flag="high", risk="medium", title="肌酐偏高",
            explanation="血肌酐超过参考上限可能与饮水少、肌肉量、药物或肾脏因素有关。",
            next_action="建议 1–3 个月复查肾功能和尿常规，注意血压、血糖，避免自行服用止痛药等肾毒性药物。",
            recheck="1–3 个月复查肾功能", followup_days=60, followup_title="复查肾功能",
            tags=("kidney",),
        )
    return None


def _eval_hgb(ind, profile):
    v = ind.get("value")
    if v is None:
        return None
    low, high = _ref_bounds(ind, "HGB", profile)
    if v < 60:
        return _make(
            ind, profile, flag="low", risk="high", title="血红蛋白明显偏低",
            explanation="血红蛋白低于 60 g/L 属于明显贫血范围，需要尽快处理。",
            next_action="请尽快就医；如出现明显心慌、气短、晕厥请立即拨打 120。",
            recheck="立即或今日就医", followup_days=0, followup_title="立即就医（贫血）",
            emergency=True, tags=("anemia",),
        )
    if v < 90:
        return _make(
            ind, profile, flag="low", risk="high", title="血红蛋白偏低（中度以上贫血可能）",
            explanation="血红蛋白低于 90 g/L 提示中度以上贫血可能，需要查明原因。",
            next_action="建议 1–2 周内血液科或全科就诊，复查血常规并评估贫血原因。",
            recheck="1–2 周内就诊评估贫血", followup_days=14, followup_title="血液科/全科就诊（贫血）",
            tags=("anemia",),
        )
    if low is not None and v < low:
        return _make(
            ind, profile, flag="low", risk="medium", title="血红蛋白偏低（轻度贫血可能）",
            explanation="血红蛋白低于参考下限，可能为轻度贫血，常见原因包括缺铁、月经失血等。",
            next_action="建议 1–3 个月复查血常规，必要时检查铁蛋白；增加瘦肉、适量动物肝脏和深绿色蔬菜，并搭配维生素 C，不要自行长期补铁。",
            recheck="1–3 个月复查血常规", followup_days=60, followup_title="复查血常规",
            tags=("anemia",),
        )
    if high is not None and v > high:
        return _make(
            ind, profile, flag="high", risk="medium", title="血红蛋白偏高",
            explanation="血红蛋白高于参考上限，可能与饮水少、吸烟或慢性缺氧等因素有关。",
            next_action="建议 1–3 个月复查血常规，多饮水；如长期吸烟建议戒烟并咨询医生。",
            recheck="1–3 个月复查血常规", followup_days=90, followup_title="复查血常规",
            tags=("blood",),
        )
    return None


def _eval_wbc(ind, profile):
    v = ind.get("value")
    if v is None:
        return None
    if v < 2.0 or v > 20.0:
        return _make(
            ind, profile, flag="high" if v > 20 else "low", risk="high", title="白细胞计数明显异常",
            explanation="白细胞明显偏离正常范围，需要结合症状尽快评估。",
            next_action="建议 1–2 周内血液科或全科就诊，复查血常规；如伴发热、感染症状请及时就医。",
            recheck="1–2 周复查血常规", followup_days=14, followup_title="血液科/全科就诊（血常规）",
            tags=("blood",),
        )
    if v < 3.5:
        return _make(
            ind, profile, flag="low", risk="medium", title="白细胞计数偏低",
            explanation="白细胞偏低可见于病毒感染、药物或个体差异等，需要复查确认。",
            next_action="建议 2–4 周复查血常规；如伴发热、反复感染或明显乏力，请及时就医。",
            recheck="2–4 周复查血常规", followup_days=28, followup_title="复查血常规",
            tags=("blood",),
        )
    if v > 9.5:
        return _make(
            ind, profile, flag="high", risk="medium", title="白细胞计数偏高",
            explanation="白细胞偏高常见于感染、炎症、吸烟或应激状态，需要结合症状判断。",
            next_action="建议 2–4 周复查血常规；如伴发热、咽痛、咳嗽等感染症状，请及时就医。",
            recheck="2–4 周复查血常规", followup_days=28, followup_title="复查血常规",
            tags=("blood",),
        )
    return None


def _eval_plt(ind, profile):
    v = ind.get("value")
    if v is None:
        return None
    if v < 50 or v > 600:
        return _make(
            ind, profile, flag="low" if v < 50 else "high", risk="high", title="血小板计数明显异常",
            explanation="血小板明显过高或过低都需要尽快评估出血或血栓风险。",
            next_action="建议 1–2 周内血液科就诊，复查血常规。",
            recheck="1–2 周复查血常规", followup_days=14, followup_title="血液科就诊（血小板）",
            tags=("blood",),
        )
    if v < 100 or v > 450:
        return _make(
            ind, profile, flag="low" if v < 100 else "high", risk="medium", title="血小板计数异常",
            explanation="血小板计数偏离参考范围，需要复查确认并寻找原因。",
            next_action="建议 2–4 周复查血常规；如有异常出血或明显不适，请及时就医。",
            recheck="2–4 周复查血常规", followup_days=28, followup_title="复查血常规",
            tags=("blood",),
        )
    return None


def _eval_tsh(ind, profile):
    v = ind.get("value")
    if v is None:
        return None
    if v > 10 or v < 0.1:
        return _make(
            ind, profile, flag="high" if v > 10 else "low", risk="high", title="促甲状腺激素明显异常",
            explanation="促甲状腺激素明显偏离参考范围，需要内分泌科评估甲状腺功能。",
            next_action="建议 1–3 个月内到内分泌科就诊，复查甲功全套（TSH、FT4 等）。",
            recheck="1–3 个月内分泌科就诊", followup_days=30, followup_title="内分泌科就诊（甲状腺）",
            tags=("thyroid",),
        )
    if v > 4.2:
        return _make(
            ind, profile, flag="high", risk="medium", title="促甲状腺激素偏高",
            explanation="TSH 偏高可能提示甲状腺功能偏低，需要结合 FT4 判断。",
            next_action="建议 1–3 个月复查甲功（TSH、FT4）；如正在备孕或已经怀孕，请尽快咨询内分泌科/产科。",
            recheck="1–3 个月复查甲状腺功能", followup_days=60, followup_title="复查甲状腺功能",
            tags=("thyroid",),
        )
    if v < 0.27:
        return _make(
            ind, profile, flag="low", risk="medium", title="促甲状腺激素偏低",
            explanation="TSH 偏低可能提示甲状腺功能偏亢，需要结合 FT4 判断。",
            next_action="建议 1–3 个月复查甲功（TSH、FT4）并内分泌科评估；如心悸、手抖、明显消瘦请及时就医。",
            recheck="1–3 个月复查甲状腺功能", followup_days=60, followup_title="复查甲状腺功能",
            tags=("thyroid",),
        )
    return None


def _eval_ft4(ind, profile):
    v = ind.get("value")
    if v is None:
        return None
    low, high = _ref_bounds(ind, "FT4", profile)
    if (low is not None and v < low) or (high is not None and v > high):
        return _make(
            ind, profile, flag="low" if (low is not None and v < low) else "high", risk="medium",
            title="游离甲状腺素异常",
            explanation="游离甲状腺素偏离参考范围，需要结合 TSH 一起判断甲状腺功能。",
            next_action="建议 1–3 个月复查甲功全套（TSH、FT4）并内分泌科评估。",
            recheck="1–3 个月复查甲状腺功能", followup_days=60, followup_title="复查甲状腺功能",
            tags=("thyroid",),
        )
    return None


def _eval_k(ind, profile):
    v = ind.get("value")
    if v is None:
        return None
    if v > 6.0 or v < 2.8:
        return _make(
            ind, profile, flag="high" if v > 6.0 else "low", risk="high", title="血钾明显异常",
            explanation="血钾明显过高或过低都可能影响心脏节律，需要尽快处理。",
            next_action="请尽快就医复查电解质；如伴心慌、乏力、胸闷，立即拨打 120。",
            recheck="立即或今日就医", followup_days=0, followup_title="立即就医（电解质）",
            emergency=True, tags=("electrolyte",), department="急诊 / 肾内科",
        )
    if v > 5.3 or v < 3.5:
        return _make(
            ind, profile, flag="high" if v > 5.3 else "low", risk="medium", title="血钾异常",
            explanation="血钾轻度偏离参考范围，可能与饮食、药物或脱水等有关。",
            next_action="建议 1–2 周复查电解质并咨询医生；避免自行补钾或滥用利尿剂。",
            recheck="1–2 周复查电解质", followup_days=14, followup_title="复查电解质",
            tags=("electrolyte",),
        )
    return None


def _eval_urine_protein(ind, profile):
    text = (ind.get("value_text") or "").strip()
    if not text or text in NEGATIVE_WORDS:
        return None
    plus_count = text.count("+") + (1 if text == "±" else 0)
    if plus_count >= 2:
        return _make(
            ind, profile, flag="positive", risk="high", title="尿蛋白阳性（较明显）",
            explanation="尿蛋白阳性提示可能存在肾脏滤过问题，需要复查并进一步评估。",
            next_action="建议 1–2 周内肾内科就诊，复查清晨尿常规和肾功能，同时控制血压、血糖。",
            recheck="1–2 周复查尿常规和肾功能", followup_days=14, followup_title="肾内科就诊（尿蛋白）",
            tags=("kidney",),
        )
    return _make(
        ind, profile, flag="positive", risk="medium", title="尿蛋白弱阳性/阳性",
        explanation="单次尿蛋白弱阳性或阳性可能与发热、运动、饮水少或肾脏因素有关，需要复查确认。",
        next_action="建议 1 个月内复查清晨中段尿常规；如持续阳性请肾内科就诊。",
        recheck="1 个月复查尿常规", followup_days=30, followup_title="复查尿常规",
        tags=("kidney",),
    )


def _eval_urine_glucose(ind, profile):
    text = (ind.get("value_text") or "").strip()
    if not text or text in NEGATIVE_WORDS:
        return None
    return _make(
        ind, profile, flag="positive", risk="medium", title="尿糖阳性",
        explanation="尿糖阳性可能与血糖升高有关，也可能受饮食或肾脏因素影响。",
        next_action="建议结合空腹血糖结果，1 个月内复查血糖和尿常规；必要时内分泌科评估。",
        recheck="1 个月复查尿常规和血糖", followup_days=30, followup_title="复查尿常规与血糖",
        tags=("kidney", "glucose"),
    )


def _eval_fatty_liver(ind, profile):
    text = (ind.get("value_text") or "").strip()
    if not text or any(word in text for word in ("未见", "无脂肪肝", "正常")):
        return None
    if "重度" in text:
        return _make(
            ind, profile, flag="note", risk="high", title="重度脂肪肝（超声）",
            explanation="重度脂肪肝提示肝脏脂肪沉积较多，需要评估肝功能并积极干预。",
            next_action="建议 1 个月内到消化内科/肝病科就诊，复查肝功能并制定减重计划。",
            recheck="1 个月内就诊并复查", followup_days=30, followup_title="消化/肝病科就诊（脂肪肝）",
            tags=("liver", "weight"),
        )
    if "中度" in text:
        return _make(
            ind, profile, flag="note", risk="medium", title="中度脂肪肝（超声）",
            explanation="脂肪肝与超重、饮酒和糖脂代谢异常密切相关，中度脂肪肝需要积极干预。",
            next_action="建议 3 个月复查肝功能与腹部超声，控制体重并戒酒。",
            recheck="3 个月复查腹部超声及肝功能", followup_days=90, followup_title="复查腹部超声及肝功能",
            tags=("liver", "weight"),
        )
    return _make(
        ind, profile, flag="note", risk="medium", title="轻度脂肪肝（超声）",
        explanation="轻度脂肪肝通常没有明显症状，但通过控制体重、减少饮酒和规律运动往往可以改善。",
        next_action="建议 6 个月复查腹部超声；控制体重、减少饮酒和含糖饮料，每周至少 150 分钟运动。",
        recheck="6 个月复查腹部超声", followup_days=180, followup_title="复查腹部超声",
        tags=("liver", "weight"),
    )


def _eval_thyroid_nodule(ind, profile):
    text = (ind.get("value_text") or "").strip()
    if not text or any(word in text for word in ("未见", "正常", "无结节")):
        return None
    if "4" in text or "5" in text:
        return _make(
            ind, profile, flag="note", risk="high", title="甲状腺结节（TI-RADS 4 类及以上）",
            explanation="TI-RADS 4 类及以上提示结节有可疑特征，需要专科医生进一步评估。",
            next_action="建议 1–3 个月内到内分泌科或甲状腺外科就诊，评估是否需要细针穿刺等检查。",
            recheck="1–3 个月甲状腺外科就诊", followup_days=60, followup_title="甲状腺外科就诊（结节）",
            tags=("thyroid",),
        )
    if "2" in text and "3" not in text:
        return _make(
            ind, profile, flag="note", risk="low", title="甲状腺结节（倾向良性）",
            explanation="TI-RADS 2 类通常倾向良性，按常规随访即可。",
            next_action="建议 12 个月复查甲状腺超声；如结节明显增大或出现压迫症状及时就诊。",
            recheck="12 个月复查甲状腺超声", followup_days=365, followup_title="复查甲状腺超声",
            tags=("thyroid",),
        )
    return _make(
        ind, profile, flag="note", risk="medium", title="甲状腺结节（TI-RADS 3 类）",
        explanation="TI-RADS 3 类通常倾向良性，但仍需要定期超声随访。",
        next_action="建议 6–12 个月复查甲状腺超声，并到内分泌科/甲状腺外科随访。",
        recheck="6–12 个月复查甲状腺超声", followup_days=180, followup_title="复查甲状腺超声",
        tags=("thyroid",),
    )


def _eval_breast_nodule(ind, profile):
    text = (ind.get("value_text") or "").strip()
    if not text or any(word in text for word in ("未见", "正常", "无结节")):
        return None
    if "4" in text or "5" in text:
        return _make(
            ind, profile, flag="note", risk="high", title="乳腺结节（BI-RADS 4 类及以上）",
            explanation="BI-RADS 4 类及以上提示需要专科进一步评估，不能只观察。",
            next_action="建议 1 个月内到乳腺外科就诊，进一步检查明确性质。",
            recheck="1 个月内乳腺外科就诊", followup_days=30, followup_title="乳腺外科就诊（结节）",
            tags=("breast",),
        )
    if "3" in text:
        return _make(
            ind, profile, flag="note", risk="medium", title="乳腺结节（BI-RADS 3 类）",
            explanation="BI-RADS 3 类倾向良性，但需要短期随访观察变化。",
            next_action="建议 3–6 个月复查乳腺超声，并在乳腺外科随访。",
            recheck="3–6 个月复查乳腺超声", followup_days=90, followup_title="复查乳腺超声",
            tags=("breast",),
        )
    if "2" in text:
        return _make(
            ind, profile, flag="note", risk="low", title="乳腺结节（BI-RADS 2 类，倾向良性）",
            explanation="BI-RADS 2 类通常为良性发现，不需要特殊治疗，按常规复查即可。",
            next_action="建议按年度体检复查乳腺超声；如结节增大或出现异常症状及时就诊。",
            recheck="12 个月复查乳腺超声", followup_days=365, followup_title="复查乳腺超声",
            tags=("breast",),
        )
    return _make(
        ind, profile, flag="note", risk="medium", title="乳腺结节（超声）",
        explanation="乳腺结节需要结合 BI-RADS 分级进行随访。",
        next_action="建议 3–6 个月复查乳腺超声，并咨询乳腺外科医生。",
        recheck="3–6 个月复查乳腺超声", followup_days=90, followup_title="复查乳腺超声",
        tags=("breast",),
    )


def _eval_liver_cyst(ind, profile):
    text = (ind.get("value_text") or "").strip()
    if not text or any(word in text for word in ("未见", "无囊肿", "正常")):
        return None
    return _make(
        ind, profile, flag="note", risk="low", title="肝囊肿（超声发现）",
        explanation="体检发现的单纯性小肝囊肿通常为良性，不需要特殊治疗，也不需要过度担心。",
        next_action="建议 6–12 个月复查腹部超声；如囊肿明显增大或出现腹痛、腹胀再就诊。",
        recheck="6–12 个月复查腹部超声", followup_days=180, followup_title="复查腹部超声",
        tags=("liver",),
    )


CODE_EVALUATORS = {
    "SBP": _eval_sbp,
    "DBP": _eval_dbp,
    "FPG": _eval_fpg,
    "HBA1C": _eval_hba1c,
    "TC": _eval_tc,
    "TG": _eval_tg,
    "LDL_C": _eval_ldl,
    "HDL_C": _eval_hdl,
    "ALT": _eval_alt,
    "AST": _eval_ast,
    "GGT": _eval_ggt,
    "UA": _eval_ua,
    "CREA": _eval_crea,
    "HGB": _eval_hgb,
    "WBC": _eval_wbc,
    "PLT": _eval_plt,
    "TSH": _eval_tsh,
    "FT4": _eval_ft4,
    "K": _eval_k,
    "URINE_PROTEIN": _eval_urine_protein,
    "URINE_GLUCOSE": _eval_urine_glucose,
    "US_FATTY_LIVER": _eval_fatty_liver,
    "US_THYROID_NODULE": _eval_thyroid_nodule,
    "US_BREAST_NODULE": _eval_breast_nodule,
    "US_LIVER_CYST": _eval_liver_cyst,
}


def _eval_generic(ind: dict, profile: dict | None) -> dict | None:
    value = ind.get("value")
    flag = ind.get("abnormal")
    name = ind.get("name") or "该指标"
    if value is not None and flag not in ("high", "low"):
        ref_low = ind.get("ref_low")
        ref_high = ind.get("ref_high")
        try:
            numeric = float(value)
            if ref_high is not None and numeric > float(ref_high):
                flag = "high"
            elif ref_low is not None and numeric < float(ref_low):
                flag = "low"
        except (TypeError, ValueError):
            pass
    if value is not None and flag in ("high", "low"):
        direction = "偏高" if flag == "high" else "偏低"
        return _make(
            ind, profile, flag=flag, risk="medium", title=f"{name}{direction}",
            explanation="该指标超出报告参考范围，但单次结果需要结合症状、病史和其他检查综合判断。",
            next_action="建议携带完整报告咨询全科或相应专科，并按建议复查。",
            recheck="3 个月后复查", followup_days=90, followup_title=f"复查{name}",
            department="全科", tags=("other",),
        )
    if value is None and flag == "positive":
        return _make(
            ind, profile, flag="positive", risk="medium", title=f"{name}异常",
            explanation="该指标提示阳性或异常，需要结合临床情况复查确认。",
            next_action="建议 1–3 个月内复查并咨询医生。",
            recheck="1–3 个月复查", followup_days=90, followup_title=f"复查{name}",
            department="全科", tags=("other",),
        )
    return None


def _evaluate_bmi(profile: dict | None) -> dict | None:
    if not profile or profile.get("is_pregnant"):
        return None
    height = profile.get("height_cm")
    weight = profile.get("weight_kg")
    if not height or not weight:
        return None
    try:
        height_m = float(height) / 100.0
        bmi = round(float(weight) / (height_m * height_m), 1)
    except (TypeError, ValueError, ZeroDivisionError):
        return None
    pseudo = {
        "code": "BMI",
        "name": "体重指数（BMI）",
        "value": bmi,
        "unit": "kg/m²",
        "ref_low": 18.5,
        "ref_high": 23.9,
        "ref_text": "18.5–23.9",
    }
    if bmi >= 28:
        return _make(
            pseudo, profile, flag="high", risk="medium", title="体重指数属于肥胖范围",
            explanation="按中国成人标准，BMI 28 及以上属于肥胖，会增加高血糖、高血脂、高血压和脂肪肝风险。",
            next_action="建议制定循序渐进减重计划，先以 3 个月减重 3%–5% 为目标；必要时到营养科或内分泌科门诊评估。",
            recheck="3 个月复评体重与腰围", followup_days=90, followup_title="体重管理复评",
            department="营养科 / 内分泌科", tags=("weight",),
        )
    if bmi >= 24:
        return _make(
            pseudo, profile, flag="high", risk="medium", title="体重指数属于超重范围",
            explanation="按中国成人标准，BMI 24–27.9 属于超重，与血脂、血糖、尿酸异常和脂肪肝关系密切。",
            next_action="建议 3 个月减重 3%–5%，通过饮食结构调整和每周 150 分钟以上运动实现。",
            recheck="3 个月复评体重与腰围", followup_days=90, followup_title="体重管理复评",
            department="营养科 / 内分泌科", tags=("weight",),
        )
    if bmi < 18.5:
        return _make(
            pseudo, profile, flag="low", risk="medium", title="体重指数偏低",
            explanation="BMI 低于 18.5 属于体重偏低，可能影响免疫力和营养状态。",
            next_action="建议保证蛋白质和总能量摄入，必要时营养科评估；如近期明显消瘦请就医排查原因。",
            recheck="3 个月复评体重", followup_days=90, followup_title="体重管理复评",
            department="营养科 / 全科", tags=("weight",),
        )
    return None


def evaluate_indicators(indicators: list[dict], profile: dict | None) -> list[dict]:
    findings: list[dict] = []
    for ind in indicators:
        code = ind.get("code", "")
        evaluator = CODE_EVALUATORS.get(code)
        finding = evaluator(ind, profile) if evaluator else _eval_generic(ind, profile)
        if finding:
            findings.append(finding)
    bmi_finding = _evaluate_bmi(profile)
    if bmi_finding:
        findings.append(bmi_finding)
    order = {id(f): i for i, f in enumerate(findings)}
    findings.sort(key=lambda f: (RISK_ORDER.get(f["risk"], 9), 0 if f.get("emergency") else 1, order[id(f)]))
    return findings


def overall_risk(findings: list[dict]) -> str:
    risks = {f["risk"] for f in findings}
    if "high" in risks:
        return "high"
    if "medium" in risks:
        return "medium"
    return "low"


def count_risks(findings: list[dict]) -> dict:
    return {
        "high": sum(1 for f in findings if f["risk"] == "high"),
        "medium": sum(1 for f in findings if f["risk"] == "medium"),
        "low": sum(1 for f in findings if f["risk"] == "low"),
        "total": len(findings),
    }


def evaluate_emergency(findings: list[dict], profile: dict | None) -> tuple[bool, list[str], str | None]:
    reasons: list[str] = []
    for f in findings:
        if f.get("emergency"):
            reasons.append(f"{f['name']}：{f.get('value_display') or f['title']}")
    symptoms = [s for s in ((profile or {}).get("symptoms") or []) if s in EMERGENCY_SYMPTOMS]
    for symptom in symptoms:
        reasons.append(f"你填写了症状：{symptom}")
    if not reasons:
        return False, [], None
    message = (
        "检测到需要立即重视的情况：" + "；".join(reasons)
        + "。请尽快就医或拨打 120，不要等待线上解读。"
    )
    return True, reasons, message


def collect_followups(findings: list[dict]) -> list[dict]:
    merged: dict[str, dict] = {}
    for f in findings:
        title = f.get("followup_title")
        days = f.get("followup_days")
        if not title or days is None:
            continue
        if title not in merged or days < merged[title]["days"]:
            merged[title] = {
                "title": title,
                "days": int(days),
                "window": f.get("recheck") or "",
                "department": f.get("department") or "全科",
            }
    return sorted(merged.values(), key=lambda item: (item["days"], item["title"]))
