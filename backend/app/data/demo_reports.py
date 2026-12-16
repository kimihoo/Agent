from datetime import date, timedelta


def _num(code, value, confidence=0.96):
    return {"code": code, "raw_name": code, "value": value, "confidence": confidence}


def _txt(code, value_text, confidence=0.9):
    return {"code": code, "raw_name": code, "value_text": value_text, "confidence": confidence}


def _build_samples() -> dict:
    today = date.today()
    d_annual = (today - timedelta(days=365)).isoformat()
    d_recheck = (today - timedelta(days=24)).isoformat()
    d_urgent = (today - timedelta(days=4)).isoformat()
    d_thyroid = (today - timedelta(days=45)).isoformat()

    samples = {
        "annual_lipid": {
            "id": "annual_lipid",
            "title": "年度体检 · 血脂与代谢",
            "subtitle": "男性 36 岁；血脂、尿酸、转氨酶和轻度脂肪肝多项异常",
            "tags": ["血脂", "尿酸", "脂肪肝", "血糖偏高"],
            "highlights": ["血脂偏高", "尿酸偏高", "轻度脂肪肝", "空腹血糖受损可能"],
            "report_date": d_annual,
            "exam_type": "年度体检（综合套餐）",
            "filename": "年度体检报告.pdf",
            "profile": {
                "sex": "male",
                "age": 36,
                "height_cm": 175,
                "weight_kg": 83,
                "is_pregnant": False,
                "chronic_conditions": [],
                "medications": [],
                "symptoms": [],
                "exercise": "偶尔运动",
                "goal": "改善血脂、尿酸和体重",
            },
            "indicators": [
                _num("SBP", 138),
                _num("DBP", 86),
                _num("FPG", 6.4),
                _num("TC", 6.1),
                _num("TG", 3.1),
                _num("LDL_C", 4.3),
                _num("HDL_C", 0.95),
                _num("ALT", 58),
                _num("AST", 36),
                _num("GGT", 78),
                _num("UA", 505),
                _num("CREA", 88),
                _num("HGB", 152),
                _num("WBC", 6.2),
                _num("PLT", 210),
                _num("TSH", 2.1),
                _num("FT4", 15.6),
                _txt("URINE_PROTEIN", "-"),
                _txt("URINE_GLUCOSE", "-"),
                _txt("US_FATTY_LIVER", "轻度脂肪肝"),
                _txt("US_LIVER_CYST", "肝囊肿（直径约 8 mm）"),
            ],
        },
        "recheck_metabolic": {
            "id": "recheck_metabolic",
            "title": "年度复查 · 代谢指标对比",
            "subtitle": "男性 37 岁；复查显示血脂、尿酸下降，血糖仍偏高",
            "tags": ["复查对比", "血脂", "血糖", "脂肪肝"],
            "highlights": ["血脂下降", "血糖仍偏高", "轻度脂肪肝"],
            "report_date": d_recheck,
            "exam_type": "年度复查体检",
            "filename": "年度复查报告.pdf",
            "profile": {
                "sex": "male",
                "age": 37,
                "height_cm": 175,
                "weight_kg": 80,
                "is_pregnant": False,
                "chronic_conditions": [],
                "medications": [],
                "symptoms": [],
                "exercise": "每周 2–3 次",
                "goal": "继续改善血脂和血糖",
            },
            "indicators": [
                _num("SBP", 132),
                _num("DBP", 84),
                _num("FPG", 6.2),
                _num("HBA1C", 6.3),
                _num("TC", 5.6),
                _num("TG", 2.0),
                _num("LDL_C", 3.7),
                _num("HDL_C", 1.05),
                _num("ALT", 43),
                _num("AST", 30),
                _num("GGT", 52),
                _num("UA", 452),
                _num("CREA", 85),
                _num("HGB", 153),
                _num("WBC", 6.0),
                _num("PLT", 205),
                _num("TSH", 2.3),
                _num("FT4", 15.2),
                _txt("URINE_PROTEIN", "-"),
                _txt("URINE_GLUCOSE", "-"),
                _txt("US_FATTY_LIVER", "轻度脂肪肝"),
                _txt("US_LIVER_CYST", "肝囊肿（直径约 8 mm）"),
            ],
        },
        "urgent_hyperglycemia": {
            "id": "urgent_hyperglycemia",
            "title": "异常复查 · 高血糖警示",
            "subtitle": "男性 45 岁；空腹血糖显著升高，演示高关注与急症提示",
            "tags": ["高血糖", "血压偏高", "血脂", "急症演示"],
            "highlights": ["空腹血糖 21.5", "糖化血红蛋白 10.8%", "血压 168/104"],
            "report_date": d_urgent,
            "exam_type": "体检异常复查",
            "filename": "异常复查报告.pdf",
            "profile": {
                "sex": "male",
                "age": 45,
                "height_cm": 172,
                "weight_kg": 92,
                "is_pregnant": False,
                "chronic_conditions": [],
                "medications": [],
                "symptoms": [],
                "exercise": "很少运动",
                "goal": "体检异常复查",
            },
            "indicators": [
                _num("SBP", 168),
                _num("DBP", 104),
                _num("FPG", 21.5),
                _num("HBA1C", 10.8),
                _num("TC", 7.9),
                _num("TG", 8.6),
                _num("LDL_C", 5.2),
                _num("HDL_C", 0.88),
                _num("ALT", 96),
                _num("AST", 62),
                _num("GGT", 120),
                _num("UA", 610),
                _num("CREA", 102),
                _num("HGB", 158),
                _num("WBC", 7.4),
                _num("PLT", 230),
                _num("K", 4.2),
                _num("TSH", 1.8),
                _num("FT4", 14.8),
                _txt("URINE_PROTEIN", "±"),
                _txt("URINE_GLUCOSE", "++"),
                _txt("US_FATTY_LIVER", "中度脂肪肝"),
            ],
        },
        "thyroid_anemia": {
            "id": "thyroid_anemia",
            "title": "女性体检 · 甲状腺与贫血",
            "subtitle": "女性 29 岁；轻度贫血、TSH 偏高、甲状腺结节 TI-RADS 3 类",
            "tags": ["贫血", "甲状腺", "女性指标"],
            "highlights": ["轻度贫血", "TSH 偏高", "甲状腺结节 TI-RADS 3"],
            "report_date": d_thyroid,
            "exam_type": "女性体检套餐",
            "filename": "女性体检报告.pdf",
            "profile": {
                "sex": "female",
                "age": 29,
                "height_cm": 163,
                "weight_kg": 54,
                "is_pregnant": False,
                "chronic_conditions": [],
                "medications": [],
                "symptoms": [],
                "exercise": "每周 1–2 次",
                "goal": "了解贫血和甲状腺指标",
            },
            "indicators": [
                _num("SBP", 108),
                _num("DBP", 68),
                _num("FPG", 4.9),
                _num("TC", 4.4),
                _num("TG", 0.9),
                _num("LDL_C", 2.3),
                _num("HDL_C", 1.6),
                _num("ALT", 18),
                _num("AST", 20),
                _num("GGT", 16),
                _num("UA", 268),
                _num("CREA", 58),
                _num("HGB", 106),
                _num("WBC", 3.3),
                _num("PLT", 180),
                _num("TSH", 6.9),
                _num("FT4", 13.8),
                _txt("URINE_PROTEIN", "-"),
                _txt("URINE_GLUCOSE", "-"),
                _txt("US_THYROID_NODULE", "甲状腺结节 TI-RADS 3 类"),
                _txt("US_BREAST_NODULE", "乳腺结节 BI-RADS 2 类"),
            ],
        },
    }
    return samples


def list_sample_meta() -> list[dict]:
    samples = _build_samples()
    metas = []
    for sample in samples.values():
        metas.append(
            {
                "id": sample["id"],
                "title": sample["title"],
                "subtitle": sample["subtitle"],
                "tags": sample["tags"],
                "highlights": sample["highlights"],
                "report_date": sample["report_date"],
                "exam_type": sample["exam_type"],
                "indicator_count": len(sample["indicators"]),
                "profile": sample["profile"],
            }
        )
    return metas


def get_sample(sample_id: str) -> dict | None:
    return _build_samples().get(sample_id)
