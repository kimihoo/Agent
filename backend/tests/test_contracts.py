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


def test_llm_classify_clause_uses_shots_and_validates_output(monkeypatch):
    from app.services import contracts as contracts_service
    from app.services import llm

    captured: dict = {}

    def fake_completion(messages, temperature=0.0):
        captured["messages"] = messages
        return '{"clause_type": "acceptance"}'

    monkeypatch.setattr(contracts_service, "LLM_ENABLED", True)
    monkeypatch.setattr(llm, "chat_completion", fake_completion)

    assert contracts_service.llm_classify_clause("第 5 条", "甲方应于收到交付物后 10 日内完成验收。") == "acceptance"
    roles = [item["role"] for item in captured["messages"]]
    assert roles == ["system"] + ["user", "assistant"] * len(contracts_service.CLASSIFY_SHOTS) + ["user"]
    assert captured["messages"][-1]["content"].startswith("第 5 条")
    # system 中列出了全部 10 个类型供模型选择
    for key in contracts_service.CLAUSE_TYPES:
        assert key in captured["messages"][0]["content"]


def test_llm_classify_clause_rejects_unknown_type(monkeypatch):
    from app.services import contracts as contracts_service
    from app.services import llm

    monkeypatch.setattr(contracts_service, "LLM_ENABLED", True)
    # 模型返回了 schema 之外的类型 → 视为无效，而不是写入脏数据
    monkeypatch.setattr(llm, "chat_completion", lambda messages, temperature=0.0: '{"clause_type": "unknown"}')
    assert contracts_service.llm_classify_clause("第 1 条", "任何一方均应遵守本协议项下的全部义务。") is None
    # 模型输出不是 JSON → 返回 None
    monkeypatch.setattr(llm, "chat_completion", lambda messages, temperature=0.0: "这不是条款")
    assert contracts_service.llm_classify_clause("第 1 条", "任何一方均应遵守本协议项下的全部义务。") is None


def test_llm_classify_clause_disabled_without_llm():
    from app.services import contracts as contracts_service

    assert contracts_service.LLM_ENABLED is False
    assert contracts_service.llm_classify_clause("第 1 条", "内容") is None


# 标题必须独占一行，_segments 才能切出来
CONTRACT_WITH_TRICKY_CLAUSES = (
    "甲方：星云科技有限公司\n"
    "乙方：智维信息技术有限公司\n"
    "第一条 付款方式\n"
    "甲方应在验收后 30 日内支付全部价款。\n"
    "第二条 双方权利义务\n"
    "乙方应按约定支付人员成本，甲方应按时支付服务费，双方各自承担保密义务。\n"
    "第三条 通知与送达\n"
    "双方指定下列联系人负责日常沟通与文件往来，变更时应提前书面告知对方。\n"
)


def test_needs_llm_fallback_covers_miss_and_low_confidence():
    from app.services.contracts import _classify, _needs_llm_fallback, _segments

    by_heading = {s.heading: s for s in _segments(CONTRACT_WITH_TRICKY_CLAUSES)}
    # 标题命中“付款” → 高置信，不兜底
    payment = _classify(by_heading["第一条 付款方式"], False)
    assert payment[0][0] == "payment" and not _needs_llm_fallback(payment)
    # 标题零命中、仅正文出现 2 次“支付” → 被关键词误判为 payment，属于低置信，需要兜底
    rights = _classify(by_heading["第二条 双方权利义务"], False)
    assert rights[0][0] == "payment" and _needs_llm_fallback(rights)
    # 完全未命中 → 需要兜底
    notice = _classify(by_heading["第三条 通知与送达"], False)
    assert notice == [] and _needs_llm_fallback(notice)


def test_extract_clauses_does_not_call_llm_for_confident_matches(monkeypatch):
    from app.services import contracts as contracts_service

    calls: list[str] = []
    monkeypatch.setattr(contracts_service, "LLM_ENABLED", True)
    monkeypatch.setattr(
        contracts_service, "llm_classify_clause",
        lambda heading, content: calls.append(heading) or "dispute",
    )
    clauses = {c["clause_type"]: c for c in contracts_service.extract_clauses(CONTRACT_WITH_TRICKY_CLAUSES)}
    # 高置信的付款条款不会触发大模型
    assert "第一条 付款方式" not in calls
    # 低置信的“双方权利义务”和未命中的“通知与送达”都交给了大模型
    assert set(calls) == {"第二条 双方权利义务", "第三条 通知与送达"}
    # 大模型把两者都判为 dispute，因此不再出现误判的 payment
    assert "payment" in clauses and clauses["payment"]["heading"] == "第一条 付款方式"
    assert clauses["dispute"]["extractor"] == "llm-classify" and clauses["dispute"]["confidence"] == 0.7
    assert clauses["payment"]["extractor"] == "rule"


def test_extract_clauses_keeps_keyword_result_when_llm_fails(monkeypatch):
    from app.services import contracts as contracts_service

    monkeypatch.setattr(contracts_service, "LLM_ENABLED", True)
    # 大模型未启用/调用失败 → 返回 None，退回关键词结果
    monkeypatch.setattr(contracts_service, "llm_classify_clause", lambda heading, content: None)
    types = {c["clause_type"] for c in contracts_service.extract_clauses(CONTRACT_WITH_TRICKY_CLAUSES)}
    # 低置信的 payment 仍按关键词结果保留，未命中的“通知与送达”仍被丢弃
    assert "payment" in types
    assert all(c["extractor"] == "rule" for c in contracts_service.extract_clauses(CONTRACT_WITH_TRICKY_CLAUSES))


def test_reanalyze_uses_llm_classification_for_low_confidence(client, tokens, monkeypatch):
    from app.services import contracts as contracts_service

    monkeypatch.setattr(contracts_service, "LLM_ENABLED", True)
    monkeypatch.setattr(
        contracts_service, "llm_extract",
        lambda text: {"contract_no": "", "counterparty": "", "amount": None,
                      "payment_days": None, "penalty_ratio": None, "prepay_ratio": None, "clauses": []},
    )
    # “第四条 双方权利义务”原本被关键词误判为 payment；这里让大模型给出正确类别
    monkeypatch.setattr(
        contracts_service, "llm_classify_clause",
        lambda heading, content: "termination" if "权利义务" in heading else None,
    )

    contracts = client.get("/api/contracts", headers=auth(tokens["admin"])).json()
    detail = client.post(
        f"/api/contracts/{contracts[0]['id']}/reanalyze", headers=auth(tokens["admin"])
    ).json()

    by_type = {row["clause_type"]: row for row in detail["clauses"]}
    assert by_type["termination"]["extractor"] == "llm-classify"
    assert "权利义务" in by_type["termination"]["heading"]
    # 高置信条款仍标记为 rule
    assert by_type["payment"]["extractor"] == "rule"
    assert by_type["liability"]["extractor"] == "rule"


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
