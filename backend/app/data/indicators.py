"""体检指标字典与科普知识（演示版）。

生产环境应替换为经执业医师审核、带版本号的知识库；
这里的参考区间与阈值仅用于 MVP 演示，不能替代临床标准。
"""

CATALOG = {
    "SBP": {
        "name": "收缩压",
        "aliases": ["收缩压", "SBP", "高压", "systolic blood pressure"],
        "unit": "mmHg",
        "category": "血压",
        "kind": "numeric",
        "ref": {"default": (90, 139)},
        "ref_text": "90–139（理想 <120）",
        "department": "心内科 / 全科",
        "plain": "收缩压是心脏收缩时血管内的压力，理想水平一般低于 120 mmHg。",
    },
    "DBP": {
        "name": "舒张压",
        "aliases": ["舒张压", "DBP", "低压", "diastolic blood pressure"],
        "unit": "mmHg",
        "category": "血压",
        "kind": "numeric",
        "ref": {"default": (60, 89)},
        "ref_text": "60–89（理想 <80）",
        "department": "心内科 / 全科",
        "plain": "舒张压是心脏舒张时血管内的压力，理想水平一般低于 80 mmHg。",
    },
    "FPG": {
        "name": "空腹血糖",
        "aliases": ["空腹血糖", "血糖", "FPG", "GLU", "葡萄糖", "空腹葡萄糖"],
        "unit": "mmol/L",
        "category": "血糖",
        "kind": "numeric",
        "ref": {"default": (3.9, 6.1)},
        "department": "内分泌科",
        "plain": "空腹血糖反映空腹状态下的血糖水平，正常参考范围通常为 3.9–6.1 mmol/L。",
    },
    "HBA1C": {
        "name": "糖化血红蛋白",
        "aliases": ["糖化血红蛋白", "HBA1C", "HbA1c", "糖化"],
        "unit": "%",
        "category": "血糖",
        "kind": "numeric",
        "ref": {"default": (4.0, 6.0)},
        "department": "内分泌科",
        "plain": "糖化血红蛋白反映近 2–3 个月的平均血糖水平。",
    },
    "TC": {
        "name": "总胆固醇",
        "aliases": ["总胆固醇", "TC", "CHOL", "胆固醇"],
        "unit": "mmol/L",
        "category": "血脂",
        "kind": "numeric",
        "ref": {"default": (0, 5.2)},
        "department": "心内科 / 全科",
        "plain": "总胆固醇是血液中胆固醇的总量，偏高与动脉粥样硬化风险相关。",
    },
    "TG": {
        "name": "甘油三酯",
        "aliases": ["甘油三酯", "TG", "三酸甘油酯"],
        "unit": "mmol/L",
        "category": "血脂",
        "kind": "numeric",
        "ref": {"default": (0, 1.7)},
        "department": "心内科 / 全科",
        "plain": "甘油三酯受饮食和饮酒影响较大，明显升高还会增加胰腺炎风险。",
    },
    "LDL_C": {
        "name": "低密度脂蛋白胆固醇",
        "aliases": ["低密度脂蛋白胆固醇", "低密度脂蛋白", "LDL-C", "LDL", "LDL_C"],
        "unit": "mmol/L",
        "category": "血脂",
        "kind": "numeric",
        "ref": {"default": (0, 3.4)},
        "department": "心内科 / 全科",
        "plain": "低密度脂蛋白胆固醇常被称为“坏胆固醇”，是评估心血管风险的重要指标。",
    },
    "HDL_C": {
        "name": "高密度脂蛋白胆固醇",
        "aliases": ["高密度脂蛋白胆固醇", "高密度脂蛋白", "HDL-C", "HDL", "HDL_C"],
        "unit": "mmol/L",
        "category": "血脂",
        "kind": "numeric",
        "ref": {"male": (1.0, 2.2), "female": (1.3, 2.2), "default": (1.0, 2.2)},
        "department": "心内科 / 全科",
        "plain": "高密度脂蛋白胆固醇通常被称为“好胆固醇”，偏低时心血管保护作用减弱。",
    },
    "ALT": {
        "name": "谷丙转氨酶",
        "aliases": ["谷丙转氨酶", "丙氨酸氨基转移酶", "ALT", "GPT"],
        "unit": "U/L",
        "category": "肝功能",
        "kind": "numeric",
        "ref": {"default": (7, 40)},
        "department": "消化内科 / 肝病科",
        "plain": "谷丙转氨酶主要存在于肝细胞内，升高常提示肝细胞受到刺激或损伤。",
    },
    "AST": {
        "name": "谷草转氨酶",
        "aliases": ["谷草转氨酶", "天门冬氨酸氨基转移酶", "AST", "GOT"],
        "unit": "U/L",
        "category": "肝功能",
        "kind": "numeric",
        "ref": {"default": (13, 35)},
        "department": "消化内科 / 肝病科",
        "plain": "谷草转氨酶升高可见于肝脏、心肌或肌肉等组织的损伤。",
    },
    "GGT": {
        "name": "γ-谷氨酰转肽酶",
        "aliases": ["γ-谷氨酰转肽酶", "谷氨酰转肽酶", "GGT", "γ-GT"],
        "unit": "U/L",
        "category": "肝功能",
        "kind": "numeric",
        "ref": {"male": (7, 45), "female": (7, 32), "default": (7, 45)},
        "department": "消化内科 / 肝病科",
        "plain": "γ-谷氨酰转肽酶对饮酒、脂肪肝和胆道问题较敏感。",
    },
    "UA": {
        "name": "尿酸",
        "aliases": ["尿酸", "UA", "血尿酸", "uric acid"],
        "unit": "μmol/L",
        "category": "代谢",
        "kind": "numeric",
        "ref": {"male": (208, 428), "female": (155, 357), "default": (155, 428)},
        "department": "内分泌科 / 风湿免疫科",
        "plain": "尿酸长期偏高会增加痛风和尿酸性肾结石的风险。",
    },
    "CREA": {
        "name": "肌酐",
        "aliases": ["肌酐", "血肌酐", "CREA", "Cr", "CREAT"],
        "unit": "μmol/L",
        "category": "肾功能",
        "kind": "numeric",
        "ref": {"male": (57, 97), "female": (41, 73), "default": (41, 97)},
        "department": "肾内科 / 全科",
        "plain": "血肌酐是评估肾脏滤过功能的常用指标，但受肌肉量等因素影响。",
    },
    "HGB": {
        "name": "血红蛋白",
        "aliases": ["血红蛋白", "HGB", "Hb", "血色素"],
        "unit": "g/L",
        "category": "血常规",
        "kind": "numeric",
        "ref": {"male": (130, 175), "female": (115, 150), "default": (115, 175)},
        "department": "血液科 / 全科",
        "plain": "血红蛋白负责携带氧气，偏低可能提示贫血。",
    },
    "WBC": {
        "name": "白细胞计数",
        "aliases": ["白细胞计数", "白细胞", "WBC"],
        "unit": "×10⁹/L",
        "category": "血常规",
        "kind": "numeric",
        "ref": {"default": (3.5, 9.5)},
        "department": "血液科 / 全科",
        "plain": "白细胞是免疫系统的一部分，升高可见于感染、炎症等，降低可见于病毒感染、药物等。",
    },
    "PLT": {
        "name": "血小板计数",
        "aliases": ["血小板计数", "血小板", "PLT"],
        "unit": "×10⁹/L",
        "category": "血常规",
        "kind": "numeric",
        "ref": {"default": (125, 350)},
        "department": "血液科 / 全科",
        "plain": "血小板参与凝血，过高或过低都需要结合临床复查评估。",
    },
    "TSH": {
        "name": "促甲状腺激素",
        "aliases": ["促甲状腺激素", "TSH"],
        "unit": "mIU/L",
        "category": "甲状腺",
        "kind": "numeric",
        "ref": {"default": (0.27, 4.2)},
        "department": "内分泌科",
        "plain": "促甲状腺激素是筛查甲状腺功能的敏感指标，需结合 FT4 等结果判断。",
    },
    "FT4": {
        "name": "游离甲状腺素",
        "aliases": ["游离甲状腺素", "FT4", "游离T4"],
        "unit": "pmol/L",
        "category": "甲状腺",
        "kind": "numeric",
        "ref": {"default": (12.0, 22.0)},
        "department": "内分泌科",
        "plain": "游离甲状腺素反映甲状腺激素的实际水平，通常与 TSH 一起解读。",
    },
    "K": {
        "name": "血钾",
        "aliases": ["血钾", "钾", "K", "K+", "POTASSIUM"],
        "unit": "mmol/L",
        "category": "电解质",
        "kind": "numeric",
        "ref": {"default": (3.5, 5.3)},
        "department": "急诊 / 全科",
        "plain": "血钾过高或过低都可能影响心脏节律，明显异常需要尽快处理。",
    },
    "URINE_PROTEIN": {
        "name": "尿蛋白",
        "aliases": ["尿蛋白", "尿蛋白质", "PRO", "URINE_PROTEIN"],
        "unit": "",
        "category": "尿常规",
        "kind": "text",
        "ref": {"default": None},
        "ref_text": "阴性（-）",
        "department": "肾内科 / 全科",
        "plain": "尿蛋白阳性需要复查晨尿，并排查肾脏或泌尿系统因素。",
    },
    "URINE_GLUCOSE": {
        "name": "尿糖",
        "aliases": ["尿糖", "尿葡萄糖", "GLU-U", "URINE_GLUCOSE"],
        "unit": "",
        "category": "尿常规",
        "kind": "text",
        "ref": {"default": None},
        "ref_text": "阴性（-）",
        "department": "内分泌科 / 全科",
        "plain": "尿糖阳性常与血糖升高有关，需要结合血糖结果判断。",
    },
    "US_FATTY_LIVER": {
        "name": "脂肪肝（超声）",
        "aliases": ["脂肪肝", "US_FATTY_LIVER", "腹部超声脂肪肝"],
        "unit": "",
        "category": "超声",
        "kind": "text",
        "ref": {"default": None},
        "ref_text": "未见脂肪肝",
        "department": "消化内科 / 肝病科",
        "plain": "脂肪肝与超重、饮酒、糖脂代谢异常密切相关，早中期通过生活方式干预往往可以改善。",
    },
    "US_THYROID_NODULE": {
        "name": "甲状腺结节（超声）",
        "aliases": ["甲状腺结节", "US_THYROID_NODULE"],
        "unit": "",
        "category": "超声",
        "kind": "text",
        "ref": {"default": None},
        "ref_text": "未见结节",
        "department": "内分泌科 / 甲状腺外科",
        "plain": "甲状腺结节很常见，多数为良性，是否需要穿刺或随访主要看超声分级和大小。",
    },
    "US_BREAST_NODULE": {
        "name": "乳腺结节（超声）",
        "aliases": ["乳腺结节", "US_BREAST_NODULE"],
        "unit": "",
        "category": "超声",
        "kind": "text",
        "ref": {"default": None},
        "ref_text": "未见结节",
        "department": "乳腺外科",
        "plain": "乳腺结节需结合 BI-RADS 分级随访，分级越高越需要专科评估。",
    },
    "US_LIVER_CYST": {
        "name": "肝囊肿（超声）",
        "aliases": ["肝囊肿", "US_LIVER_CYST"],
        "unit": "",
        "category": "超声",
        "kind": "text",
        "ref": {"default": None},
        "ref_text": "未见囊肿",
        "department": "消化内科 / 肝病科",
        "plain": "体检发现的单纯性小肝囊肿通常为良性，定期复查即可。",
    },
}

QUALITATIVE_CODES = {
    "URINE_PROTEIN",
    "URINE_GLUCOSE",
    "US_FATTY_LIVER",
    "US_THYROID_NODULE",
    "US_BREAST_NODULE",
    "US_LIVER_CYST",
}

NEGATIVE_WORDS = {"-", "阴性", "neg", "negative", "正常", "未见异常", "未见"}


def resolve_code(raw_code: str | None, raw_name: str | None = None) -> str | None:
    """把原始名称/别名归一化为内置指标编码。"""
    candidates = [c for c in (raw_code, raw_name) if c]
    for candidate in candidates:
        upper = candidate.strip().upper()
        if upper in CATALOG:
            return upper
        if upper.replace(" ", "_") in CATALOG:
            return upper.replace(" ", "_")
    aliases = []
    for code, meta in CATALOG.items():
        aliases.append((code, code.upper()))
        for alias in meta.get("aliases", []):
            aliases.append((code, alias.upper()))
    aliases.sort(key=lambda item: len(item[1]), reverse=True)
    for candidate in candidates:
        upper = candidate.strip().upper()
        for code, alias in aliases:
            if alias and alias in upper:
                return code
    return None


def get_ref(code: str, sex: str | None = None) -> tuple[float | None, float | None]:
    meta = CATALOG.get(code)
    if not meta:
        return (None, None)
    ref = meta.get("ref") or {}
    if sex in ref and ref[sex] is not None:
        return ref[sex]
    default = ref.get("default")
    return default if default else (None, None)


def get_unit(code: str) -> str:
    return (CATALOG.get(code) or {}).get("unit", "")


def get_name(code: str) -> str:
    return (CATALOG.get(code) or {}).get("name", code)


def get_department(code: str, fallback: str = "全科") -> str:
    return (CATALOG.get(code) or {}).get("department", fallback)
