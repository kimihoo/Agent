"""可选的 OpenAI 兼容 LLM 适配层。

默认不启用；配置 LLM_API_KEY 后，仅用于润色总结文案。
风险判定、红线提示、复查计划始终由规则引擎决定。
"""

from __future__ import annotations

import json

from .. import config


def is_enabled() -> bool:
    return bool(config.LLM_API_KEY)


def mode_label() -> str:
    return f"llm_enhanced:{config.LLM_MODEL}" if is_enabled() else "rules_template"


def polish_summary(payload: dict, fallback: str) -> tuple[str, str]:
    if not is_enabled():
        return fallback, "rules_template"
    try:
        import httpx
    except ImportError:
        return fallback, "rules_template"

    system = (
        "你是健康管理助手。只能根据给定的结构化结果做通俗解释和生活方式建议，"
        "不做疾病诊断，不提供用药、剂量、停药或换药建议，不承诺疗效，不改变风险等级。"
        "请把总结改写成 80–160 字中文，语气平实，不制造焦虑。只返回 JSON：{\"summary\": \"...\"}。"
    )
    user = json.dumps(payload, ensure_ascii=False)
    try:
        response = httpx.post(
            f"{config.LLM_BASE_URL}/chat/completions",
            headers={"Authorization": f"Bearer {config.LLM_API_KEY}"},
            json={
                "model": config.LLM_MODEL,
                "temperature": 0.2,
                "messages": [
                    {"role": "system", "content": system},
                    {"role": "user", "content": user},
                ],
                "response_format": {"type": "json_object"},
            },
            timeout=20.0,
        )
        response.raise_for_status()
        content = response.json()["choices"][0]["message"]["content"]
        data = json.loads(content)
        summary = str(data.get("summary") or "").strip()
        if 30 <= len(summary) <= 400:
            from .safety import check_output_safety

            ok, _hits = check_output_safety(summary)
            if ok:
                return summary, mode_label()
    except Exception:
        pass
    return fallback, "rules_template"
