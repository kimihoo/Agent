"""RAG 问答与流式输出测试。"""
from __future__ import annotations

import json

from .conftest import auth


def test_ask_returns_answer_with_citations(client, tokens):
    resp = client.post(
        "/api/chat/ask",
        headers=auth(tokens["emp"]),
        json={"question": "年假有多少天？"},
    )
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["answer"].strip()
    assert body["citations"], "答案必须带来源"
    top = body["citations"][0]
    assert top["doc_title"] and top["page"] >= 1
    assert "请假" in top["section"]
    assert top["start_char"] >= 0 and top["end_char"] > top["start_char"]


def test_ask_rejects_empty_question(client, tokens):
    resp = client.post("/api/chat/ask", headers=auth(tokens["emp"]), json={"question": ""})
    assert resp.status_code == 422


def test_stream_emits_expected_events(client, tokens):
    events: list[str] = []
    with client.stream(
        "POST",
        "/api/chat/stream",
        headers=auth(tokens["fin"]),
        json={"question": "报销需要哪些材料？"},
    ) as resp:
        assert resp.status_code == 200
        for line in resp.iter_lines():
            if line.startswith("event:"):
                events.append(line.split(":", 1)[1].strip())
    assert {"meta", "citations", "token", "done"} <= set(events)


def test_conversation_is_persisted(client, tokens):
    resp = client.post(
        "/api/chat/ask",
        headers=auth(tokens["hr"]),
        json={"question": "请假流程是什么？"},
    )
    conversation_id = resp.json()["conversation_id"]
    detail = client.get(f"/api/conversations/{conversation_id}", headers=auth(tokens["hr"]))
    assert detail.status_code == 200
    messages = detail.json()["messages"]
    assert [m["role"] for m in messages] == ["user", "assistant"]
    assert any(c["doc_title"] for c in messages[1]["citations"])


def test_restricted_kb_not_used_by_employee(client, tokens):
    """普通员工提问不能命中受限的法务知识库。"""
    body = client.post(
        "/api/chat/ask",
        headers=auth(tokens["emp"]),
        json={"question": "合同付款账期有什么规定？"},
    ).json()
    titles = {c["kb_name"] for c in body["citations"]}
    assert "合同与法务规范库" not in titles


def test_followup_reuses_conversation_and_keeps_history(client, tokens):
    headers = auth(tokens["hr"])
    questions = ["年假有多少天？", "那病假呢？", "那需要提前几天申请？"]
    conversation_id = None
    for question in questions:
        payload = {"question": question}
        if conversation_id:
            payload["conversation_id"] = conversation_id
        body = client.post("/api/chat/ask", headers=headers, json=payload).json()
        conversation_id = conversation_id or body["conversation_id"]
        assert body["conversation_id"] == conversation_id
        assert body["citations"]
    detail = client.get(f"/api/conversations/{conversation_id}", headers=headers).json()
    assert [m["role"] for m in detail["messages"]] == [
        "user", "assistant", "user", "assistant", "user", "assistant"
    ]


def test_no_evidence_question_refuses_to_answer(client, tokens):
    for question in ("公司食堂几点开门？", "员工班车路线是怎样的？", "员工持股计划怎么申请？"):
        body = client.post(
            "/api/chat/ask",
            headers=auth(tokens["hr"]),
            json={"question": question},
        ).json()
        assert body["citations"] == [], question
        assert "未找到" in body["answer"], question


def test_llm_not_called_without_evidence(client, tokens, monkeypatch):
    from app.services import llm

    calls = {"count": 0}

    def must_not_call(messages, temperature=0.2):
        calls["count"] += 1
        return iter(())

    monkeypatch.setattr(llm, "_openai_stream", must_not_call)
    monkeypatch.setattr(llm, "LLM_ENABLED", True)
    body = client.post(
        "/api/chat/ask",
        headers=auth(tokens["hr"]),
        json={"question": "2026年公司年会在哪里举办？"},
    ).json()
    assert calls["count"] == 0
    assert body["citations"] == []
    assert "未找到" in body["answer"]


def test_false_premise_is_not_confirmed(client, tokens):
    body = client.post(
        "/api/chat/ask",
        headers=auth(tokens["hr"]),
        json={"question": "公司规定年假有20天，对吗？"},
    ).json()
    assert body["citations"]
    assert "5 天" in body["answer"]
    assert "20 天" not in body["answer"]


def test_augment_query_only_for_followups():
    from app.routers.chat import _augment_query

    history = [
        {"role": "user", "content": "年假有多少天？"},
        {"role": "assistant", "content": "5 天"},
    ]
    assert _augment_query("那病假呢？", history) == "年假有多少天？ 那病假呢？"
    assert _augment_query("报销需要哪些材料？", history) == "报销需要哪些材料？"
    assert _augment_query("年假有多少天？", []) == "年假有多少天？"


def test_llm_receives_conversation_history(client, tokens, monkeypatch):
    from app.services import llm

    captured: dict = {}

    def fake_stream(messages, temperature=0.2):
        captured["messages"] = messages
        yield "已结合上下文回答"

    monkeypatch.setattr(llm, "_openai_stream", fake_stream)
    monkeypatch.setattr(llm, "LLM_ENABLED", True)
    headers = auth(tokens["hr"])
    first = client.post(
        "/api/chat/ask", headers=headers, json={"question": "年假有多少天？"}
    ).json()
    client.post(
        "/api/chat/ask",
        headers=headers,
        json={"question": "那病假呢？", "conversation_id": first["conversation_id"]},
    )
    roles = [item["role"] for item in captured["messages"]]
    assert roles == ["system", "user", "assistant", "user"]
    assert "年假有多少天" in captured["messages"][1]["content"]
    assert "那病假呢" in captured["messages"][-1]["content"]


def test_cannot_continue_others_conversation(client, tokens):
    hr_conversation = client.post(
        "/api/chat/ask", headers=auth(tokens["hr"]), json={"question": "年假有多少天？"}
    ).json()["conversation_id"]
    resp = client.post(
        "/api/chat/ask",
        headers=auth(tokens["emp"]),
        json={"question": "那病假呢？", "conversation_id": hr_conversation},
    )
    assert resp.status_code == 404
