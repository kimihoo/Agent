"""合同结构化抽取、规则校验与人工复核测试。"""
from __future__ import annotations

import json

from .conftest import auth


def test_apply_llm_fields_prefers_regex_and_fills_gaps():
    from app.services.contracts import apply_llm_fields

    fields = {"amount": 480000, "payment_days": None, "prepay_ratio": 40}
    payload = {"amount": 1, "payment_days": 90, "prepay_ratio": 30, "penalty_ratio": 0.5}
    merged = apply_llm_fields(fields, payload)
    # 正则已抽到的值不被覆盖，缺失的才由大模型补齐
    assert merged == {"amount": 480000, "payment_days": 90, "prepay_ratio": 40, "penalty_ratio": 0.5}


def test_shot_messages_keeps_fixed_prefix_and_user_last():
    from app.services.contracts import FIELD_SHOTS, _field_shots_with_schema
    from app.services.llm import shot_messages

    messages = shot_messages("sys", _field_shots_with_schema(), "真实合同")
    roles = [item["role"] for item in messages]
    assert roles[0] == "system"
    assert roles[-1] == "user" and messages[-1]["content"].endswith("真实合同")
    assert roles[1:-1] == ["user", "assistant"] * len(FIELD_SHOTS)
    # 每个示例答案都是合法 JSON，且字段集合与 schema 一致
    for _, answer in FIELD_SHOTS:
        data = json.loads(answer)
        assert set(data) == {"contract_no", "counterparty", "amount", "payment_days",
                             "penalty_ratio", "prepay_ratio", "clauses"}
    # 示例覆盖的关键归一：预付款期限不算账期、月转天、千分比转百分比
    assert json.loads(FIELD_SHOTS[0][1])["payment_days"] is None
    assert json.loads(FIELD_SHOTS[1][1])["payment_days"] == 90
    assert json.loads(FIELD_SHOTS[2][1])["penalty_ratio"] == 0.5


def test_llm_extract_sends_few_shots_and_merges_into_analysis(client, tokens, monkeypatch):
    from app.services import contracts as contracts_service

    captured: dict = {}

    def fake_completion(messages, temperature=0.0):
        captured["messages"] = messages
        captured["temperature"] = temperature
        # 故意给出与正则冲突的值：预付 30（正则为 40）、账期 60（正则为 90）
        return json.dumps({
            "contract_no": "", "counterparty": "", "amount": 1,
            "payment_days": 60, "penalty_ratio": None, "prepay_ratio": 30, "clauses": [],
        })

    monkeypatch.setattr(contracts_service, "LLM_ENABLED", True)
    from app.services import llm

    monkeypatch.setattr(llm, "chat_completion", fake_completion)
    contracts = client.get("/api/contracts", headers=auth(tokens["admin"])).json()
    contract_id = contracts[0]["id"]

    resp = client.post(f"/api/contracts/{contract_id}/reanalyze", headers=auth(tokens["admin"]))
    assert resp.status_code == 200

    roles = [item["role"] for item in captured["messages"]]
    assert roles == ["system"] + ["user", "assistant"] * len(contracts_service.FIELD_SHOTS) + ["user"]
    assert captured["temperature"] == 0
    # 真实合同文本在最后一条 user 消息中
    assert "智维信息技术有限公司" in captured["messages"][-1]["content"]

    detail = resp.json()
    # 正则优先：金额不被大模型的 1 覆盖；预付比例仍为 40（触发 R013）、账期仍为 90（触发 R011）
    assert detail["amount"] == 480000
    codes = {risk["rule_code"] for risk in detail["risks"]}
    assert {"R013", "R011"} <= codes


def test_sample_contract_has_structured_analysis(client, tokens):
    contracts = client.get("/api/contracts", headers=auth(tokens["admin"])).json()
    assert len(contracts) == 1
    contract_id = contracts[0]["id"]

    detail = client.get(f"/api/contracts/{contract_id}", headers=auth(tokens["admin"])).json()
    assert detail["status"] == "pending_review"
    assert detail["amount"] == 480000
    assert detail["counterparty"] == "智维信息技术有限公司"
    assert detail["risk_level"] == "high"
    assert len(detail["clauses"]) >= 6

    codes = {risk["rule_code"] for risk in detail["risks"]}
    assert {"R013", "R014", "R011", "R012"} <= codes


def test_approve_blocked_until_high_risks_disposed(client, tokens):
    headers = auth(tokens["legal"])
    detail = client.get("/api/contracts/1", headers=headers).json()

    resp = client.post(
        "/api/contracts/1/review",
        headers=headers,
        json={"decision": "approve", "comment": "同意"},
    )
    assert resp.status_code == 400
    assert "高风险" in resp.json()["detail"]

    for risk in detail["risks"]:
        if risk["status"] == "open":
            patched = client.patch(
                f"/api/contracts/1/risks/{risk['id']}",
                headers=headers,
                json={"status": "accepted", "note": "业务已确认可接受"},
            )
            assert patched.status_code == 200

    still_blocked = client.get("/api/contracts/1", headers=headers).json()
    assert all(risk["status"] != "open" for risk in still_blocked["risks"])


def test_reject_requires_comment(client, tokens):
    resp = client.post(
        "/api/contracts/1/review",
        headers=auth(tokens["legal"]),
        json={"decision": "changes", "comment": "   "},
    )
    assert resp.status_code == 400


def test_approve_after_disposition(client, tokens):
    resp = client.post(
        "/api/contracts/1/review",
        headers=auth(tokens["legal"]),
        json={"decision": "approve", "comment": "高风险已处置，同意签署"},
    )
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["status"] == "approved"
    assert body["tasks"][0]["decision"] == "approve"


def test_non_reviewer_cannot_dispose_risk(client, tokens):
    resp = client.patch(
        "/api/contracts/1/risks/1",
        headers=auth(tokens["fin"]),
        json={"status": "ignored", "note": ""},
    )
    assert resp.status_code == 403
