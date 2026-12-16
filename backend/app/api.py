from __future__ import annotations

import json
import uuid
from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, Depends, File, Header, HTTPException, UploadFile

from . import config
from .data.demo_reports import list_sample_meta
from .db import get_conn
from .schemas import AskIn, ConsentIn, DemoReportIn, ProfileIn, ReviewIn
from .services import llm, qa
from .services.extractor import build_demo_report, extract_upload, recompute_flag
from .services.interpreter import build_analysis
from .services.rules import EMERGENCY_SYMPTOMS
from .services.safety import AI_LABEL, DISCLAIMER, check_output_safety
from .utils import add_days, now_iso, parse_iso_date, today_iso

router = APIRouter()


def _clean_list(values: list[str], max_len: int = 40) -> list[str]:
    result: list[str] = []
    for value in values:
        text = str(value).strip()[:max_len]
        if text and text not in result:
            result.append(text)
    return result[:20]


def _clean_profile(payload: ProfileIn) -> dict:
    data = payload.model_dump()
    data["chronic_conditions"] = _clean_list(payload.chronic_conditions, 30)
    data["medications"] = _clean_list(payload.medications, 40)
    data["symptoms"] = _clean_list(payload.symptoms, 30)
    data["exercise"] = payload.exercise.strip()[:40]
    data["goal"] = payload.goal.strip()[:120]
    if data.get("sex") != "female":
        data["is_pregnant"] = False
    return data


def _session_info(conn, row) -> dict:
    profile_row = conn.execute("SELECT 1 FROM profiles WHERE session_id=?", (row["id"],)).fetchone()
    return {
        "session_id": row["id"],
        "consented": bool(row["consented_at"]),
        "consent_version": row["consent_version"],
        "consented_at": row["consented_at"],
        "has_profile": bool(profile_row),
    }


def require_session(
    x_session_id: Annotated[str | None, Header(alias="X-Session-Id")] = None,
) -> dict:
    if not x_session_id:
        raise HTTPException(status_code=401, detail="缺少会话标识，请重新进入。")
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM sessions WHERE id=?", (x_session_id,)).fetchone()
    if not row:
        raise HTTPException(status_code=401, detail="会话不存在，请重新进入。")
    if not row["consented_at"]:
        raise HTTPException(status_code=403, detail="请先完成知情同意。")
    return dict(row)


def _load_profile(conn, session_id: str) -> dict | None:
    row = conn.execute("SELECT data FROM profiles WHERE session_id=?", (session_id,)).fetchone()
    return json.loads(row["data"]) if row else None


def _serialize_report(row) -> dict:
    indicators = json.loads(row["indicators"])
    analysis = json.loads(row["analysis"]) if row["analysis"] else None
    return {
        "id": row["id"],
        "report_date": row["report_date"],
        "exam_type": row["exam_type"],
        "filename": row["filename"],
        "extraction_mode": row["extraction_mode"],
        "extraction_note": row["extraction_note"],
        "status": row["status"],
        "created_at": row["created_at"],
        "analyzed_at": row["analyzed_at"],
        "indicators": indicators,
        "analysis": analysis,
        "indicator_count": len(indicators),
        "abnormal_indicator_count": sum(
            1 for ind in indicators if ind.get("abnormal") not in ("normal", "unknown", None)
        ),
        "risk_level": analysis.get("risk_level") if analysis else None,
        "risk_label": analysis.get("risk_label") if analysis else None,
        "counts": analysis.get("counts") if analysis else None,
    }


def _serialize_report_summary(row) -> dict:
    report = _serialize_report(row)
    summary = None
    if report["analysis"]:
        summary = report["analysis"].get("summary") or ""
        if len(summary) > 90:
            summary = summary[:90] + "…"
    return {
        "id": report["id"],
        "report_date": report["report_date"],
        "exam_type": report["exam_type"],
        "filename": report["filename"],
        "status": report["status"],
        "created_at": report["created_at"],
        "analyzed_at": report["analyzed_at"],
        "extraction_mode": report["extraction_mode"],
        "indicator_count": report["indicator_count"],
        "abnormal_indicator_count": report["abnormal_indicator_count"],
        "risk_level": report["risk_level"],
        "risk_label": report["risk_label"],
        "counts": report["counts"],
        "summary_excerpt": summary,
    }


def _get_report(conn, report_id: str, session_id: str):
    row = conn.execute(
        "SELECT * FROM reports WHERE id=? AND session_id=?", (report_id, session_id)
    ).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="报告不存在或已删除。")
    return row


def _insert_report(session_id: str, payload: dict) -> dict:
    report_id = f"rep_{uuid.uuid4().hex[:10]}"
    with get_conn() as conn:
        conn.execute(
            """INSERT INTO reports
               (id, session_id, filename, report_date, exam_type, extraction_mode, extraction_note, indicators, status, created_at)
               VALUES (?,?,?,?,?,?,?,?,?,?)""",
            (
                report_id,
                session_id,
                payload.get("filename") or "",
                payload["report_date"],
                payload["exam_type"],
                payload["extraction_mode"],
                payload.get("extraction_note") or "",
                json.dumps(payload["indicators"], ensure_ascii=False),
                "draft",
                now_iso(),
            ),
        )
        row = conn.execute("SELECT * FROM reports WHERE id=?", (report_id,)).fetchone()
    return _serialize_report(row)


def _serialize_reminder(row) -> dict:
    today = today_iso()
    due = row["due_date"]
    try:
        days_until = (parse_iso_date(due) - parse_iso_date(today)).days
    except ValueError:
        days_until = 0
    keys = row.keys()
    return {
        "id": row["id"],
        "report_id": row["report_id"],
        "title": row["title"],
        "department": row["department"],
        "due_date": due,
        "window_text": row["window_text"],
        "status": row["status"],
        "created_at": row["created_at"],
        "overdue": bool(row["status"] == "pending" and days_until < 0),
        "days_until": days_until,
        "exam_type": row["exam_type"] if "exam_type" in keys else None,
        "report_date": row["report_date"] if "report_date" in keys else None,
    }


@router.get("/health")
def health():
    return {
        "status": "ok",
        "demo_mode": config.DEMO_MODE,
        "llm_enabled": llm.is_enabled(),
        "llm_mode": llm.mode_label(),
    }


@router.get("/meta")
def meta():
    return {
        "consent_version": config.CONSENT_VERSION,
        "emergency_symptoms": EMERGENCY_SYMPTOMS,
        "disclaimer": DISCLAIMER,
        "ai_label": AI_LABEL,
        "max_upload_mb": config.MAX_UPLOAD_BYTES // (1024 * 1024),
    }


@router.post("/sessions")
def create_session():
    session_id = f"sess_{uuid.uuid4().hex[:16]}"
    with get_conn() as conn:
        conn.execute("INSERT INTO sessions(id, created_at) VALUES(?,?)", (session_id, now_iso()))
    return {"session_id": session_id, "consented": False}


@router.get("/sessions/{session_id}")
def get_session(session_id: str):
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM sessions WHERE id=?", (session_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="会话不存在。")
        return _session_info(conn, row)


@router.post("/sessions/{session_id}/consent")
def give_consent(session_id: str, body: ConsentIn):
    if not (body.agreed and body.sensitive_consent):
        raise HTTPException(status_code=400, detail="需要同意服务条款，并单独同意处理敏感健康信息。")
    version = (body.version or config.CONSENT_VERSION).strip()[:40] or config.CONSENT_VERSION
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM sessions WHERE id=?", (session_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="会话不存在。")
        conn.execute(
            "UPDATE sessions SET consented_at=?, consent_version=? WHERE id=?",
            (now_iso(), version, session_id),
        )
        row = conn.execute("SELECT * FROM sessions WHERE id=?", (session_id,)).fetchone()
        return _session_info(conn, row)


@router.delete("/sessions/{session_id}")
def delete_session(session_id: str):
    with get_conn() as conn:
        conn.execute("DELETE FROM sessions WHERE id=?", (session_id,))
    return {"deleted": True}


@router.get("/profile")
def get_profile(session: dict = Depends(require_session)):
    with get_conn() as conn:
        return {"profile": _load_profile(conn, session["id"])}


@router.put("/profile")
def put_profile(body: ProfileIn, session: dict = Depends(require_session)):
    data = _clean_profile(body)
    with get_conn() as conn:
        conn.execute(
            """INSERT INTO profiles(session_id, data, updated_at) VALUES(?,?,?)
               ON CONFLICT(session_id) DO UPDATE SET data=excluded.data, updated_at=excluded.updated_at""",
            (session["id"], json.dumps(data, ensure_ascii=False), now_iso()),
        )
    return {"profile": data}


@router.get("/demo/samples")
def demo_samples():
    return {"samples": list_sample_meta()}


@router.post("/reports/demo")
def create_demo_report(body: DemoReportIn, session: dict = Depends(require_session)):
    with get_conn() as conn:
        profile = _load_profile(conn, session["id"])
    if not profile:
        raise HTTPException(status_code=400, detail="请先完善健康档案（性别、年龄、身高、体重）。")
    payload = build_demo_report(body.sample_id, profile)
    if not payload:
        raise HTTPException(status_code=404, detail="示例报告不存在。")
    return {"report": _insert_report(session["id"], payload)}


@router.post("/reports/upload")
async def upload_report(
    file: UploadFile = File(...),
    session: dict = Depends(require_session),
):
    with get_conn() as conn:
        profile = _load_profile(conn, session["id"])
    if not profile:
        raise HTTPException(status_code=400, detail="请先完善健康档案（性别、年龄、身高、体重）。")
    content = await file.read(config.MAX_UPLOAD_BYTES + 1)
    if len(content) > config.MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=400, detail="文件超过 10 MB 限制，请压缩后重新上传。")
    filename = Path(file.filename or "upload").name[:120] or "upload"
    try:
        payload = extract_upload(filename, content, profile)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"report": _insert_report(session["id"], payload)}


@router.get("/reports")
def list_reports(session: dict = Depends(require_session)):
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT * FROM reports WHERE session_id=? ORDER BY report_date DESC, created_at DESC",
            (session["id"],),
        ).fetchall()
    return {"reports": [_serialize_report_summary(row) for row in rows]}


@router.get("/reports/{report_id}")
def get_report(report_id: str, session: dict = Depends(require_session)):
    with get_conn() as conn:
        row = _get_report(conn, report_id, session["id"])
        return {"report": _serialize_report(row)}


@router.patch("/reports/{report_id}/review")
def review_report(report_id: str, body: ReviewIn, session: dict = Depends(require_session)):
    with get_conn() as conn:
        row = _get_report(conn, report_id, session["id"])
        profile = _load_profile(conn, session["id"])
        indicators = json.loads(row["indicators"])
        by_id = {ind["id"]: ind for ind in indicators}
        changed = False
        for item in body.items:
            ind = by_id.get(item.id)
            if not ind:
                raise HTTPException(status_code=400, detail=f"指标不存在：{item.id}")
            fields_set = item.model_fields_set
            if "value" in fields_set:
                if item.value != ind.get("value"):
                    changed = True
                ind["value"] = item.value
            if "value_text" in fields_set:
                text = (item.value_text or "").strip() or None
                if text != ind.get("value_text"):
                    changed = True
                ind["value_text"] = text
            if item.confirmed is not None:
                if ind.get("confirmed") != item.confirmed:
                    changed = True
                ind["confirmed"] = bool(item.confirmed)
            ind["abnormal"] = recompute_flag(ind, profile)
        conn.execute(
            "UPDATE reports SET indicators=? WHERE id=?",
            (json.dumps(indicators, ensure_ascii=False), report_id),
        )
        if changed:
            conn.execute(
                "UPDATE reports SET analysis=NULL, status='draft', analyzed_at=NULL WHERE id=?",
                (report_id,),
            )
            conn.execute("DELETE FROM reminders WHERE report_id=?", (report_id,))
        row = conn.execute("SELECT * FROM reports WHERE id=?", (report_id,)).fetchone()
    return {"report": _serialize_report(row)}


@router.post("/reports/{report_id}/analyze")
def analyze_report(report_id: str, session: dict = Depends(require_session)):
    with get_conn() as conn:
        row = _get_report(conn, report_id, session["id"])
        profile = _load_profile(conn, session["id"])
        if not profile:
            raise HTTPException(status_code=400, detail="请先完善健康档案（性别、年龄、身高、体重）。")
        indicators = json.loads(row["indicators"])
        if not indicators:
            raise HTTPException(status_code=400, detail="报告没有可分析的指标。")
        if any(not ind.get("confirmed") for ind in indicators):
            raise HTTPException(status_code=400, detail="请先核对并确认所有指标数值，再生成解读。")

        prev = conn.execute(
            """SELECT * FROM reports
               WHERE session_id=? AND id<>? AND analysis IS NOT NULL
                 AND (report_date < ? OR (report_date = ? AND created_at < ?))
               ORDER BY report_date DESC, created_at DESC LIMIT 1""",
            (session["id"], report_id, row["report_date"], row["report_date"], row["created_at"]),
        ).fetchone()
        previous = None
        if prev:
            previous = {
                "id": prev["id"],
                "report_date": prev["report_date"],
                "exam_type": prev["exam_type"],
                "indicators": json.loads(prev["indicators"]),
            }
        report_payload = {
            "id": row["id"],
            "report_date": row["report_date"],
            "exam_type": row["exam_type"],
            "filename": row["filename"],
            "indicators": indicators,
        }
        analysis = build_analysis(report_payload, profile, previous)

        texts = [analysis.get("summary", ""), analysis.get("doctor_summary", {}).get("text", "")]
        for finding in analysis.get("findings", []):
            texts.extend(
                [
                    finding.get("title", ""),
                    finding.get("explanation", ""),
                    finding.get("next_action", ""),
                ]
            )
        unsafe = any(not check_output_safety(text)[0] for text in texts)
        if unsafe:
            analysis["summary"] = "本次报告已生成，请重点查看下方异常项和复查建议；具体诊疗请以医生面诊为准。"
            analysis["generation_mode"] = "rules_template"

        analyzed_at = analysis.get("analyzed_at") or now_iso()
        conn.execute(
            "UPDATE reports SET analysis=?, status='analyzed', analyzed_at=? WHERE id=?",
            (json.dumps(analysis, ensure_ascii=False), analyzed_at, report_id),
        )
        conn.execute("DELETE FROM reminders WHERE report_id=?", (report_id,))
        base_date = row["report_date"] or today_iso()
        created = now_iso()
        for item in analysis.get("followups", []):
            due = add_days(base_date, int(item.get("days", 0)))
            conn.execute(
                """INSERT INTO reminders
                   (id, session_id, report_id, title, department, due_date, window_text, status, created_at)
                   VALUES (?,?,?,?,?,?,?,?,?)""",
                (
                    f"rem_{uuid.uuid4().hex[:10]}",
                    session["id"],
                    report_id,
                    item["title"],
                    item.get("department") or "全科",
                    due,
                    item.get("window") or "",
                    "pending",
                    created,
                ),
            )
        row = conn.execute("SELECT * FROM reports WHERE id=?", (report_id,)).fetchone()
    return {"report": _serialize_report(row)}


@router.get("/reports/{report_id}/trends")
def report_trends(report_id: str, session: dict = Depends(require_session)):
    with get_conn() as conn:
        _get_report(conn, report_id, session["id"])
        rows = conn.execute(
            "SELECT id, report_date, indicators FROM reports WHERE session_id=? ORDER BY report_date ASC, created_at ASC",
            (session["id"],),
        ).fetchall()
    series: dict[str, dict] = {}
    for row in rows:
        for ind in json.loads(row["indicators"]):
            if ind.get("value") is None:
                continue
            code = ind.get("code") or "UNKNOWN"
            entry = series.setdefault(
                code,
                {
                    "code": code,
                    "name": ind.get("name") or code,
                    "unit": ind.get("unit") or "",
                    "ref_low": ind.get("ref_low"),
                    "ref_high": ind.get("ref_high"),
                    "points": [],
                },
            )
            entry["points"].append(
                {
                    "report_id": row["id"],
                    "report_date": row["report_date"],
                    "value": ind["value"],
                    "abnormal": ind.get("abnormal"),
                }
            )
    ordered = sorted(series.values(), key=lambda item: (-len(item["points"]), item["code"]))
    return {"series": ordered}


@router.post("/reports/{report_id}/ask")
def ask_report(report_id: str, body: AskIn, session: dict = Depends(require_session)):
    question = body.question.strip()
    if not question:
        raise HTTPException(status_code=400, detail="请输入问题。")
    with get_conn() as conn:
        row = _get_report(conn, report_id, session["id"])
        profile = _load_profile(conn, session["id"])
        report = _serialize_report(row)
    if not report["analysis"]:
        raise HTTPException(status_code=409, detail="请先生成报告解读，再提问。")
    result = qa.answer_question(question, report, report["analysis"], profile)
    if not check_output_safety(result["answer"])[0]:
        result["answer"] = "请结合报告中的指标解读和复查建议，必要时咨询医生。"
    return {"question": question, **result}


@router.delete("/reports/{report_id}")
def delete_report(report_id: str, session: dict = Depends(require_session)):
    with get_conn() as conn:
        _get_report(conn, report_id, session["id"])
        conn.execute("DELETE FROM reports WHERE id=? AND session_id=?", (report_id, session["id"]))
    return {"deleted": True}


@router.get("/reminders")
def list_reminders(session: dict = Depends(require_session)):
    with get_conn() as conn:
        rows = conn.execute(
            """SELECT rm.*, rp.exam_type, rp.report_date
               FROM reminders rm JOIN reports rp ON rp.id = rm.report_id
               WHERE rm.session_id=?
               ORDER BY CASE WHEN rm.status='pending' THEN 0 ELSE 1 END, rm.due_date ASC, rm.created_at DESC""",
            (session["id"],),
        ).fetchall()
    return {"reminders": [_serialize_reminder(row) for row in rows]}


@router.post("/reminders/{reminder_id}/done")
def complete_reminder(reminder_id: str, session: dict = Depends(require_session)):
    with get_conn() as conn:
        row = conn.execute(
            "SELECT * FROM reminders WHERE id=? AND session_id=?", (reminder_id, session["id"])
        ).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="提醒不存在。")
        conn.execute("UPDATE reminders SET status='done' WHERE id=?", (reminder_id,))
        row = conn.execute(
            """SELECT rm.*, rp.exam_type, rp.report_date
               FROM reminders rm JOIN reports rp ON rp.id = rm.report_id WHERE rm.id=?""",
            (reminder_id,),
        ).fetchone()
    return {"reminder": _serialize_reminder(row)}
