"""报告抽取适配层。

- 示例报告 / 图片演示回退：离线可用，明确标注 demo 模式
- JSON：导入结构化报告
- TXT：按内置指标别名的轻量解析
- 生产替换点：接入 OCR（PaddleOCR/云 OCR）与 LLM 结构化抽取后，
  保持 normalize_indicator / report dict 结构不变即可。
"""

from __future__ import annotations

import json
import re
import uuid
from pathlib import Path

from .. import config
from ..data.demo_reports import get_sample
from ..data.indicators import (
    CATALOG,
    get_ref,
    resolve_code,
)
from ..utils import fmt_num, parse_iso_date, today_iso

ALLOWED_FLAGS = {"high", "low", "normal", "positive", "note", "unknown"}
NEGATIVE_WORDS = {"-", "阴性", "neg", "negative", "正常", "未见异常", "未见"}

DATE_RE = re.compile(r"(20\d{2})\s*[-/年.]\s*(\d{1,2})\s*[-/月.]\s*(\d{1,2})")
RANGE_RE = re.compile(r"(\d+(?:\.\d+)?)\s*(?:-|–|—|~|～|至)\s*(\d+(?:\.\d+)?)")
NUM_RE = re.compile(r"-?\d+(?:\.\d+)?")


def _to_float(value) -> float | None:
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return float(value)
    if isinstance(value, str):
        text = value.strip().replace(",", "")
        if not text:
            return None
        try:
            return float(text)
        except ValueError:
            return None
    return None


def _safe_date(value) -> str:
    if isinstance(value, str) and value.strip():
        try:
            return parse_iso_date(_normalize_date_text(value.strip())).isoformat()
        except Exception:
            return today_iso()
    return today_iso()


def _normalize_date_text(text: str) -> str:
    match = DATE_RE.search(text)
    if not match:
        return text
    y, m, d = match.groups()
    return f"{int(y):04d}-{int(m):02d}-{int(d):02d}"


def numeric_flag(value: float | None, ref_low: float | None, ref_high: float | None) -> str:
    if value is None:
        return "unknown"
    if ref_low is None and ref_high is None:
        return "unknown"
    if ref_high is not None and value > ref_high:
        return "high"
    if ref_low is not None and value < ref_low:
        return "low"
    return "normal"


def qualitative_flag(code: str, text: str | None) -> str:
    value = (text or "").strip()
    if code in ("URINE_PROTEIN", "URINE_GLUCOSE"):
        return "normal" if value in NEGATIVE_WORDS else "positive"
    if code.startswith("US_"):
        if not value or any(word in value for word in ("未见", "无", "正常", "阴性")):
            return "normal"
        return "note"
    return "note"


def _ref_text(ref_low, ref_high, fallback: str = "") -> str:
    if ref_low is not None and ref_high is not None:
        return f"{fmt_num(ref_low)}–{fmt_num(ref_high)}"
    if ref_high is not None:
        return f"≤{fmt_num(ref_high)}"
    if ref_low is not None:
        return f"≥{fmt_num(ref_low)}"
    return fallback


def normalize_indicator(raw: dict, profile: dict | None, index: int = 0) -> dict:
    sex = (profile or {}).get("sex")
    raw_name = str(raw.get("raw_name") or raw.get("name") or raw.get("code") or "").strip()
    code = resolve_code(raw.get("code"), raw_name)
    meta = CATALOG.get(code) if code else None

    value = _to_float(raw.get("value"))
    value_text = raw.get("value_text")
    if value_text is not None:
        value_text = str(value_text).strip() or None
    if value is None and value_text is None and raw.get("value") is not None:
        value_text = str(raw.get("value")).strip()

    if code and meta:
        kind = meta["kind"]
        name = meta["name"]
        unit = str(raw.get("unit") or meta.get("unit") or "").strip()
        default_low, default_high = get_ref(code, sex)
        raw_low = raw.get("ref_low")
        raw_high = raw.get("ref_high")
        ref_low = _to_float(raw_low) if raw_low not in (None, "") else default_low
        ref_high = _to_float(raw_high) if raw_high not in (None, "") else default_high
        if raw_low not in (None, "") or raw_high not in (None, ""):
            ref_text = str(raw.get("ref_text") or "").strip() or _ref_text(ref_low, ref_high)
        else:
            ref_text = str(raw.get("ref_text") or meta.get("ref_text") or "").strip() or _ref_text(
                ref_low, ref_high
            )
        has_custom_ref = raw_low not in (None, "") or raw_high not in (None, "")
    else:
        code = f"OTHER_{index + 1}"
        kind = "numeric" if value is not None else "text"
        name = raw_name or f"未识别指标 {index + 1}"
        unit = str(raw.get("unit") or "").strip()
        ref_low = _to_float(raw.get("ref_low"))
        ref_high = _to_float(raw.get("ref_high"))
        ref_text = str(raw.get("ref_text") or "").strip() or _ref_text(ref_low, ref_high)
        has_custom_ref = True
        meta = None

    if kind == "numeric" and value is not None:
        if ref_low is not None or ref_high is not None:
            abnormal = numeric_flag(value, ref_low, ref_high)
        else:
            abnormal = str(raw.get("abnormal") or "unknown")
        if has_custom_ref and abnormal == "normal":
            # 自定义参考区间正常时无需额外处理
            pass
    else:
        if meta and meta.get("kind") == "text":
            abnormal = qualitative_flag(code, value_text)
        else:
            raw_abnormal = str(raw.get("abnormal") or "").strip().lower()
            abnormal = raw_abnormal if raw_abnormal in ALLOWED_FLAGS else "note"

    confidence = raw.get("confidence")
    try:
        confidence = float(confidence) if confidence is not None else (0.96 if value is not None else 0.9)
    except (TypeError, ValueError):
        confidence = 0.92

    return {
        "id": f"ind_{uuid.uuid4().hex[:8]}",
        "code": code,
        "name": name,
        "raw_name": raw_name or name,
        "value": value,
        "value_text": value_text,
        "unit": unit,
        "ref_low": ref_low,
        "ref_high": ref_high,
        "ref_text": ref_text,
        "abnormal": abnormal,
        "confidence": round(min(max(confidence, 0.0), 1.0), 2),
        "confirmed": False,
    }


def recompute_flag(indicator: dict, profile: dict | None = None) -> str:
    code = indicator.get("code", "")
    meta = CATALOG.get(code)
    value = _to_float(indicator.get("value"))
    if value is not None and (meta is None or meta.get("kind") == "numeric"):
        ref_low = _to_float(indicator.get("ref_low"))
        ref_high = _to_float(indicator.get("ref_high"))
        if ref_low is None and ref_high is None:
            low, high = get_ref(code, (profile or {}).get("sex"))
            ref_low = indicator.get("ref_low") if indicator.get("ref_low") is not None else low
            ref_high = indicator.get("ref_high") if indicator.get("ref_high") is not None else high
        return numeric_flag(value, ref_low, ref_high)
    if meta and meta.get("kind") == "text":
        return qualitative_flag(code, indicator.get("value_text"))
    existing = str(indicator.get("abnormal") or "")
    return existing if existing in ALLOWED_FLAGS else "note"


def _normalize_list(raw_indicators: list[dict], profile: dict | None) -> list[dict]:
    return [normalize_indicator(raw, profile, i) for i, raw in enumerate(raw_indicators) if isinstance(raw, dict)]


def build_demo_report(sample_id: str, profile: dict | None) -> dict | None:
    sample = get_sample(sample_id)
    if not sample:
        return None
    return {
        "report_date": sample["report_date"],
        "exam_type": sample["exam_type"],
        "filename": sample["filename"],
        "extraction_mode": "demo_sample",
        "extraction_note": "示例报告：内置演示数据，已按当前健康档案的性别区间归一化。",
        "indicators": _normalize_list(sample["indicators"], profile or sample.get("profile")),
    }


def _parse_json_report(content: bytes, profile: dict | None) -> dict:
    try:
        data = json.loads(content.decode("utf-8-sig"))
    except Exception as exc:
        raise ValueError(f"JSON 解析失败：{exc}") from exc
    if not isinstance(data, dict) or not isinstance(data.get("indicators"), list):
        raise ValueError("JSON 需包含 indicators 数组（每项至少有 name/code 与 value 或 value_text）。")
    raw_indicators = [item for item in data["indicators"] if isinstance(item, dict)]
    if not raw_indicators:
        raise ValueError("indicators 不能为空。")
    indicators = _normalize_list(raw_indicators, profile)
    report_date = _safe_date(data.get("report_date"))
    exam_type = str(data.get("exam_type") or "上传报告（JSON 导入）")[:60]
    return {
        "report_date": report_date,
        "exam_type": exam_type,
        "filename": data.get("filename") or "report.json",
        "extraction_mode": "json_import",
        "extraction_note": "已导入结构化 JSON 报告，并按内置指标字典归一化。",
        "indicators": indicators,
    }


def _alias_pairs() -> list[tuple[str, str]]:
    pairs: list[tuple[str, str]] = []
    for code, meta in CATALOG.items():
        pairs.append((code.upper().replace("_", " "), code))
        pairs.append((code.upper().replace("_", "-"), code))
        pairs.append((code, code))
        for alias in meta.get("aliases", []):
            pairs.append((alias.upper(), code))
    pairs = [(alias, code) for alias, code in pairs if len(alias) >= 2]
    pairs.sort(key=lambda item: len(item[0]), reverse=True)
    return pairs


def _parse_text_report(filename: str, text: str, profile: dict | None) -> dict:
    raw_indicators: list[dict] = []
    report_date = None
    date_match = DATE_RE.search(text)
    if date_match:
        y, m, d = date_match.groups()
        report_date = f"{int(y):04d}-{int(m):02d}-{int(d):02d}"

    aliases = _alias_pairs()
    for raw_line in text.splitlines():
        line = raw_line.strip().lstrip("-•*· ").strip()
        if len(line) < 2:
            continue
        bp = re.search(r"(?:血压|BP)[^\d]{0,6}(\d{2,3})\s*[/／]\s*(\d{2,3})", line, re.IGNORECASE)
        if bp:
            raw_indicators.append({"code": "SBP", "raw_name": "收缩压", "value": float(bp.group(1))})
            raw_indicators.append({"code": "DBP", "raw_name": "舒张压", "value": float(bp.group(2))})
            continue

        upper = line.upper()
        matched_code = None
        matched_alias = ""
        for alias, code in aliases:
            if alias in upper:
                matched_code = code
                matched_alias = alias
                break
        if not matched_code:
            continue

        meta = CATALOG[matched_code]
        if meta.get("kind") == "text":
            value_text = re.split(r"[:：]", line)[-1].strip() if ("：" in line or ":" in line) else line
            raw_indicators.append(
                {
                    "code": matched_code,
                    "raw_name": line[:40],
                    "value_text": value_text[:80] or line[:80],
                }
            )
            continue

        pos = upper.find(matched_alias)
        remainder = line[pos + len(matched_alias) :]
        num = NUM_RE.search(remainder)
        if not num:
            continue
        value = float(num.group())
        rest = remainder[num.end() :]
        ref_match = RANGE_RE.search(rest)
        raw = {"code": matched_code, "raw_name": matched_alias, "value": value}
        if ref_match:
            raw["ref_low"] = float(ref_match.group(1))
            raw["ref_high"] = float(ref_match.group(2))
        raw_indicators.append(raw)

    if not raw_indicators:
        raise ValueError(
            "未能从文本中识别出指标。每行可写成“LDL-C 3.8 mmol/L 0-3.4”或“空腹血糖：6.4 mmol/L”。"
        )
    return {
        "report_date": _safe_date(report_date),
        "exam_type": "上传报告（文本解析）",
        "filename": filename or "report.txt",
        "extraction_mode": "text_parser",
        "extraction_note": "演示版规则解析：按行匹配内置指标别名与数值，建议人工校对；生产环境请接入正式 OCR/抽取模型。",
        "indicators": _normalize_list(raw_indicators, profile),
    }


def _pick_demo_sample(filename: str) -> str:
    lower = (filename or "").lower()
    if any(key in lower for key in ("急", "urgent", "高血糖", "hyper", "糖尿病")):
        return "urgent_hyperglycemia"
    if any(key in lower for key in ("甲", "贫血", "thyroid", "女", "anemia")):
        return "thyroid_anemia"
    if any(key in lower for key in ("复查", "recheck", "follow")):
        return "recheck_metabolic"
    return "annual_lipid"


def extract_upload(filename: str, content: bytes, profile: dict | None) -> dict:
    if len(content) > config.MAX_UPLOAD_BYTES:
        raise ValueError("文件超过 10 MB 限制，请压缩后重新上传。")
    ext = Path(filename or "").suffix.lower()
    if ext == ".json":
        result = _parse_json_report(content, profile)
        result["filename"] = filename
        return result
    if ext in (".txt", ".text", ".md"):
        try:
            text = content.decode("utf-8-sig")
        except UnicodeDecodeError:
            text = content.decode("gb18030", errors="ignore")
        result = _parse_text_report(filename, text, profile)
        return result

    if not config.DEMO_MODE:
        raise ValueError("OCR 服务尚未接入：请在 extractor.py 中接入 PaddleOCR/云 OCR 与结构化抽取适配器。")

    sample_id = _pick_demo_sample(filename)
    report = build_demo_report(sample_id, profile)
    report["filename"] = filename or report["filename"]
    report["extraction_mode"] = "demo_fallback"
    report["extraction_note"] = (
        "演示模式：图片/PDF 暂未接入真实 OCR，已使用内置示例报告替代。"
        "接入 OCR 与结构化抽取适配器后，前端流程与数据结构无需改动。"
    )
    return report
