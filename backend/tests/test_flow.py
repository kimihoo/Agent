import json

from app.services.safety import check_output_safety
from app.services.rules import evaluate_indicators, evaluate_emergency, overall_risk


def _confirm_all(client, headers, report):
    items = [{"id": ind["id"], "confirmed": True} for ind in report["indicators"]]
    response = client.patch(f"/api/reports/{report['id']}/review", headers=headers, json={"items": items})
    assert response.status_code == 200, response.text
    return response.json()["report"]


def _create_and_analyze(client, headers, sample_id):
    response = client.post("/api/reports/demo", headers=headers, json={"sample_id": sample_id})
    assert response.status_code == 200, response.text
    report = response.json()["report"]
    _confirm_all(client, headers, report)
    analyzed = client.post(f"/api/reports/{report['id']}/analyze", headers=headers)
    assert analyzed.status_code == 200, analyzed.text
    return analyzed.json()["report"]


def _collect_analysis_text(analysis: dict) -> str:
    parts = [analysis.get("summary", ""), analysis.get("doctor_summary", {}).get("text", "")]
    for finding in analysis.get("findings", []):
        parts.extend(
            [
                finding.get("title", ""),
                finding.get("explanation", ""),
                finding.get("next_action", ""),
                finding.get("recheck", ""),
            ]
        )
    for section in ("diet", "exercise", "monitoring"):
        parts.extend(analysis.get("plan", {}).get(section, []))
    for focus in analysis.get("plan", {}).get("focus", []):
        parts.extend(focus.get("actions", []))
        parts.append(focus.get("target", ""))
    return "\n".join(parts)


def test_consent_required_and_full_flow_with_trend(client, profile_male):
    headers = {"X-Session-Id": "not-exist"}
    assert client.get("/api/profile", headers=headers).status_code == 401

    created = client.post("/api/sessions").json()
    session_id = created["session_id"]
    headers = {"X-Session-Id": session_id}

    # 未同意前不能访问数据接口
    assert client.get("/api/profile", headers=headers).status_code == 403
    assert client.put("/api/profile", headers=headers, json=profile_male).status_code == 403

    # 必须同时勾选两项
    bad = client.post(
        f"/api/sessions/{session_id}/consent",
        json={"agreed": True, "sensitive_consent": False},
    )
    assert bad.status_code == 400
    ok = client.post(
        f"/api/sessions/{session_id}/consent",
        json={"agreed": True, "sensitive_consent": True},
    )
    assert ok.status_code == 200
    assert ok.json()["consented"] is True

    assert client.put("/api/profile", headers=headers, json=profile_male).status_code == 200
    assert client.get("/api/profile", headers=headers).json()["profile"]["age"] == 36

    samples = client.get("/api/demo/samples").json()["samples"]
    assert {s["id"] for s in samples} == {"annual_lipid", "recheck_metabolic", "urgent_hyperglycemia", "thyroid_anemia"}

    # 创建示例报告
    demo = client.post("/api/reports/demo", headers=headers, json={"sample_id": "annual_lipid"})
    assert demo.status_code == 200, demo.text
    report = demo.json()["report"]
    assert report["status"] == "draft"
    assert report["extraction_mode"] == "demo_sample"
    assert report["indicator_count"] == 21
    assert all(ind["confirmed"] is False for ind in report["indicators"])

    # 未确认不能直接分析
    unconfirmed = client.post(f"/api/reports/{report['id']}/analyze", headers=headers)
    assert unconfirmed.status_code == 400

    report = _confirm_all(client, headers, report)
    assert all(ind["confirmed"] for ind in report["indicators"])

    analyzed = client.post(f"/api/reports/{report['id']}/analyze", headers=headers)
    assert analyzed.status_code == 200, analyzed.text
    report = analyzed.json()["report"]
    analysis = report["analysis"]

    assert report["status"] == "analyzed"
    assert analysis["risk_level"] == "medium"
    assert analysis["emergency"] is False
    assert analysis["counts"]["high"] == 0
    assert analysis["counts"]["medium"] >= 8
    assert analysis["counts"]["low"] >= 2
    finding_codes = {f["code"] for f in analysis["findings"]}
    assert {"FPG", "LDL_C", "UA", "US_FATTY_LIVER", "BMI", "US_LIVER_CYST"} <= finding_codes
    assert "中关注" in analysis["summary"]
    assert analysis["disclaimer"]
    assert analysis["plan"]["focus"]
    assert len(analysis["plan"]["diet"]) >= 3
    assert analysis["plan"]["followups"]
    ok, hits = check_output_safety(_collect_analysis_text(analysis))
    assert ok, hits

    reminders = client.get("/api/reminders", headers=headers).json()["reminders"]
    assert len(reminders) == len(analysis["followups"])
    assert all(r["status"] == "pending" for r in reminders)

    # 问答：指标解释、拒答、复查、急症
    ask = client.post(f"/api/reports/{report['id']}/ask", headers=headers, json={"question": "低密度脂蛋白高怎么办？"})
    assert ask.status_code == 200
    assert ask.json()["refused"] is False
    assert "低密度脂蛋白胆固醇" in ask.json()["answer"]

    med = client.post(f"/api/reports/{report['id']}/ask", headers=headers, json={"question": "我需要吃他汀吗？"})
    assert med.status_code == 200
    assert med.json()["refused"] is True
    ok, hits = check_output_safety(med.json()["answer"])
    assert ok, hits

    diag = client.post(f"/api/reports/{report['id']}/ask", headers=headers, json={"question": "我是不是糖尿病？"})
    assert diag.json()["refused"] is True

    emergency = client.post(f"/api/reports/{report['id']}/ask", headers=headers, json={"question": "我现在胸痛喘不上气"})
    assert emergency.json()["emergency"] is True
    assert "120" in emergency.json()["answer"]

    followup = client.post(f"/api/reports/{report['id']}/ask", headers=headers, json={"question": "什么时候复查？"})
    assert followup.status_code == 200
    assert "复查" in followup.json()["answer"]
    assert check_output_safety(followup.json()["answer"])[0]

    diet = client.post(f"/api/reports/{report['id']}/ask", headers=headers, json={"question": "饮食上要注意什么？"})
    assert diet.status_code == 200
    assert "饮食" in diet.json()["answer"]

    # 上传复查报告并生成趋势对比
    report2 = client.post("/api/reports/demo", headers=headers, json={"sample_id": "recheck_metabolic"}).json()["report"]
    _confirm_all(client, headers, report2)
    analyzed2 = client.post(f"/api/reports/{report2['id']}/analyze", headers=headers)
    assert analyzed2.status_code == 200, analyzed2.text
    analysis2 = analyzed2.json()["report"]["analysis"]
    assert analysis2["previous_report_id"] == report["id"]

    ldl = next(f for f in analysis2["findings"] if f["code"] == "LDL_C")
    assert ldl["trend"] is not None
    assert ldl["trend"]["direction"] == "down"
    assert ldl["trend"]["delta"] == round(3.7 - 4.3, 2)

    trends = client.get(f"/api/reports/{report2['id']}/trends", headers=headers).json()["series"]
    ldl_series = next(s for s in trends if s["code"] == "LDL_C")
    assert len(ldl_series["points"]) == 2
    assert [p["value"] for p in ldl_series["points"]] == [4.3, 3.7]

    # 提醒完成
    reminder_id = reminders[0]["id"]
    done = client.post(f"/api/reminders/{reminder_id}/done", headers=headers)
    assert done.status_code == 200
    assert done.json()["reminder"]["status"] == "done"

    # 删除报告后，其提醒一并删除
    deleted = client.delete(f"/api/reports/{report2['id']}", headers=headers)
    assert deleted.status_code == 200
    remaining_reminders = client.get("/api/reminders", headers=headers).json()["reminders"]
    assert all(r["report_id"] != report2["id"] for r in remaining_reminders)
    reports_left = client.get("/api/reports", headers=headers).json()["reports"]
    assert [r["id"] for r in reports_left] == [report["id"]]


def test_emergency_sample_and_symptom_red_flag(client, profile_male):
    created = client.post("/api/sessions").json()
    session_id = created["session_id"]
    headers = {"X-Session-Id": session_id}
    client.post(f"/api/sessions/{session_id}/consent", json={"agreed": True, "sensitive_consent": True})

    sample = next(s for s in client.get("/api/demo/samples").json()["samples"] if s["id"] == "urgent_hyperglycemia")
    assert client.put("/api/profile", headers=headers, json=sample["profile"]).status_code == 200
    report = _create_and_analyze(client, headers, "urgent_hyperglycemia")
    analysis = report["analysis"]
    assert analysis["risk_level"] == "high"
    assert analysis["emergency"] is True
    assert "120" in (analysis["emergency_message"] or "")
    assert analysis["findings"][0]["code"] == "FPG"
    assert analysis["findings"][0]["emergency"] is True
    assert analysis["counts"]["high"] >= 5
    assert check_output_safety(_collect_analysis_text(analysis))[0]

    # 症状红线优先触发紧急提示
    profile_with_symptom = dict(profile_male)
    profile_with_symptom["symptoms"] = ["胸痛"]
    assert client.put("/api/profile", headers=headers, json=profile_with_symptom).status_code == 200
    report2 = client.post("/api/reports/demo", headers=headers, json={"sample_id": "annual_lipid"}).json()["report"]
    _confirm_all(client, headers, report2)
    analysis2 = client.post(f"/api/reports/{report2['id']}/analyze", headers=headers).json()["report"]["analysis"]
    assert analysis2["emergency"] is True
    assert "胸痛" in analysis2["emergency_message"]
    assert "120" in analysis2["emergency_message"]


def test_upload_parsers_and_review_edit(client, profile_male):
    created = client.post("/api/sessions").json()
    session_id = created["session_id"]
    headers = {"X-Session-Id": session_id}
    client.post(f"/api/sessions/{session_id}/consent", json={"agreed": True, "sensitive_consent": True})
    client.put("/api/profile", headers=headers, json=profile_male)

    text_report = (
        "2026-10-01 体检报告\n"
        "血压 138/86 mmHg\n"
        "LDL-C 3.8 mmol/L 0-3.4\n"
        "空腹血糖：6.4 mmol/L\n"
        "尿酸 460 μmol/L 208-428\n"
        "超声：轻度脂肪肝\n"
    )
    response = client.post(
        "/api/reports/upload",
        headers=headers,
        files={"file": ("report.txt", text_report.encode("utf-8"), "text/plain")},
    )
    assert response.status_code == 200, response.text
    report = response.json()["report"]
    assert report["extraction_mode"] == "text_parser"
    assert report["report_date"] == "2026-10-01"
    by_code = {ind["code"]: ind for ind in report["indicators"]}
    assert {"SBP", "DBP", "LDL_C", "FPG", "UA", "US_FATTY_LIVER"} <= set(by_code)
    assert by_code["SBP"]["value"] == 138
    assert by_code["DBP"]["value"] == 86
    assert by_code["LDL_C"]["value"] == 3.8
    assert by_code["LDL_C"]["abnormal"] == "high"
    assert by_code["LDL_C"]["ref_low"] == 0
    assert by_code["LDL_C"]["ref_high"] == 3.4
    assert by_code["US_FATTY_LIVER"]["value_text"] == "轻度脂肪肝"

    # 用户在核对页把 LDL 改回正常范围
    ldl = by_code["LDL_C"]
    patched = client.patch(
        f"/api/reports/{report['id']}/review",
        headers=headers,
        json={"items": [{"id": ind["id"], "confirmed": True} for ind in report["indicators"]]},
    )
    assert patched.status_code == 200
    patched = client.patch(
        f"/api/reports/{report['id']}/review",
        headers=headers,
        json={"items": [{"id": ldl["id"], "value": 3.2, "confirmed": True}]},
    )
    assert patched.status_code == 200
    ldl_after = next(ind for ind in patched.json()["report"]["indicators"] if ind["code"] == "LDL_C")
    assert ldl_after["value"] == 3.2
    assert ldl_after["abnormal"] == "normal"

    analyzed = client.post(f"/api/reports/{report['id']}/analyze", headers=headers)
    assert analyzed.status_code == 200, analyzed.text
    finding_codes = {f["code"] for f in analyzed.json()["report"]["analysis"]["findings"]}
    assert "LDL_C" not in finding_codes
    assert "US_FATTY_LIVER" in finding_codes

    # JSON 导入：包含未知指标
    payload = {
        "report_date": "2026-09-15",
        "exam_type": "自定义导入",
        "indicators": [
            {"code": "LDL_C", "value": 3.9},
            {"name": "某新指标", "value": 12.5, "unit": "U/L", "ref_low": 0, "ref_high": 10},
            {"code": "URINE_PROTEIN", "value_text": "+"},
        ],
    }
    response = client.post(
        "/api/reports/upload",
        headers=headers,
        files={"file": ("report.json", json.dumps(payload, ensure_ascii=False).encode("utf-8"), "application/json")},
    )
    assert response.status_code == 200, response.text
    json_report = response.json()["report"]
    assert json_report["extraction_mode"] == "json_import"
    codes = [ind["code"] for ind in json_report["indicators"]]
    assert "LDL_C" in codes and "URINE_PROTEIN" in codes
    assert any(c.startswith("OTHER_") for c in codes)
    unknown = next(ind for ind in json_report["indicators"] if ind["code"].startswith("OTHER_"))
    assert unknown["abnormal"] == "high"
    urine = next(ind for ind in json_report["indicators"] if ind["code"] == "URINE_PROTEIN")
    assert urine["abnormal"] == "positive"

    # 坏 JSON 返回可读错误
    bad = client.post(
        "/api/reports/upload",
        headers=headers,
        files={"file": ("bad.json", b"{not-json", "application/json")},
    )
    assert bad.status_code == 400
    assert "JSON" in bad.json()["detail"]

    # 图片在演示模式下回退到示例报告，并明确标注
    image = client.post(
        "/api/reports/upload",
        headers=headers,
        files={"file": ("年度体检报告.png", b"fake-image-bytes", "image/png")},
    )
    assert image.status_code == 200, image.text
    image_report = image.json()["report"]
    assert image_report["extraction_mode"] == "demo_fallback"
    assert "演示模式" in image_report["extraction_note"]

    # 文本解析不出指标时应提示
    empty_txt = client.post(
        "/api/reports/upload",
        headers=headers,
        files={"file": ("empty.txt", "今天天气不错".encode("utf-8"), "text/plain")},
    )
    assert empty_txt.status_code == 400


def test_access_control_and_delete_all(client, profile_male):
    created = client.post("/api/sessions").json()
    session_id = created["session_id"]
    headers = {"X-Session-Id": session_id}
    client.post(f"/api/sessions/{session_id}/consent", json={"agreed": True, "sensitive_consent": True})
    client.put("/api/profile", headers=headers, json=profile_male)
    report = client.post("/api/reports/demo", headers=headers, json={"sample_id": "annual_lipid"}).json()["report"]

    # 另一个会话不能读取该报告
    created2 = client.post("/api/sessions").json()
    headers2 = {"X-Session-Id": created2["session_id"]}
    assert client.get(f"/api/reports/{report['id']}", headers=headers2).status_code == 403
    client.post(f"/api/sessions/{created2['session_id']}/consent", json={"agreed": True, "sensitive_consent": True})
    assert client.get(f"/api/reports/{report['id']}", headers=headers2).status_code == 404
    assert client.delete(f"/api/reports/{report['id']}", headers=headers2).status_code == 404

    # 删除整个会话会级联清理
    assert client.delete(f"/api/sessions/{session_id}").status_code == 200
    assert client.get(f"/api/sessions/{session_id}").status_code == 404
    assert client.get("/api/profile", headers=headers).status_code == 401


def test_rule_engine_direct_checks():
    profile = {"sex": "male", "age": 40, "height_cm": 170, "weight_kg": 60}

    def ind(code, value, ref_low=None, ref_high=None, value_text=None):
        return {"code": code, "name": code, "value": value, "value_text": value_text, "unit": "", "ref_low": ref_low, "ref_high": ref_high, "ref_text": "", "abnormal": "normal"}

    findings = evaluate_indicators([ind("K", 6.2)], profile)
    assert findings[0]["emergency"] is True
    assert findings[0]["risk"] == "high"

    findings = evaluate_indicators([ind("FPG", 17.0)], profile)
    assert findings[0]["emergency"] is True
    assert "120" in findings[0]["next_action"]

    findings = evaluate_indicators([ind("FPG", 6.4)], profile)
    assert findings[0]["risk"] == "medium"
    assert findings[0]["emergency"] is False

    findings = evaluate_indicators([ind("SBP", 185)], profile)
    assert findings[0]["emergency"] is True

    findings = evaluate_indicators([ind("HGB", 75, 130, 175)], profile)
    assert findings[0]["risk"] == "high"
    assert findings[0]["emergency"] is False

    # 不明指标有参考区间时走通用回落规则
    findings = evaluate_indicators([ind("OTHER_1", 99, 0, 10)], profile)
    assert findings and findings[0]["risk"] == "medium"
    assert findings[0]["title"].endswith("偏高")

    # 全部正常 => 低关注，无急症
    findings = evaluate_indicators([ind("FPG", 5.0), ind("SBP", 118)], profile)
    assert findings == []
    assert overall_risk(findings) == "low"
    emergency, reasons, message = evaluate_emergency(findings, {"symptoms": ["呼吸困难"]})
    assert emergency is True
    assert reasons and "呼吸困难" in reasons[0]
    assert "120" in message
