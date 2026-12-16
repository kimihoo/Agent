import os
import sys
import tempfile
from pathlib import Path

import pytest

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

_TMP_DIR = tempfile.mkdtemp(prefix="health_mvp_tests_")
os.environ["APP_DATA_DIR"] = _TMP_DIR
os.environ["DATABASE_PATH"] = str(Path(_TMP_DIR) / "test.db")
os.environ["DEMO_MODE"] = "true"
os.environ.pop("LLM_API_KEY", None)

from fastapi.testclient import TestClient  # noqa: E402


@pytest.fixture()
def client():
    from app.db import get_conn
    from app.main import app

    with TestClient(app) as test_client:
        with get_conn() as conn:
            for table in ("reminders", "reports", "profiles", "sessions"):
                conn.execute(f"DELETE FROM {table}")
        yield test_client
        with get_conn() as conn:
            for table in ("reminders", "reports", "profiles", "sessions"):
                conn.execute(f"DELETE FROM {table}")


def _new_session(client: TestClient, profile: dict | None = None) -> tuple[str, dict]:
    created = client.post("/api/sessions").json()
    session_id = created["session_id"]
    headers = {"X-Session-Id": session_id}
    assert client.post(
        f"/api/sessions/{session_id}/consent",
        json={"agreed": True, "sensitive_consent": True},
    ).status_code == 200
    if profile is not None:
        assert client.put("/api/profile", headers=headers, json=profile).status_code == 200
    return session_id, headers


@pytest.fixture()
def make_session(client):
    def _factory(profile: dict | None = None, consent: bool = True) -> tuple[str, dict]:
        created = client.post("/api/sessions").json()
        session_id = created["session_id"]
        headers = {"X-Session-Id": session_id}
        if consent:
            assert client.post(
                f"/api/sessions/{session_id}/consent",
                json={"agreed": True, "sensitive_consent": True},
            ).status_code == 200
        if profile is not None:
            assert client.put("/api/profile", headers=headers, json=profile).status_code == 200
        return session_id, headers

    return _factory


@pytest.fixture()
def profile_male():
    return {
        "sex": "male",
        "age": 36,
        "height_cm": 175,
        "weight_kg": 83,
        "is_pregnant": False,
        "chronic_conditions": [],
        "medications": [],
        "symptoms": [],
        "exercise": "偶尔运动",
        "goal": "改善血脂和体重",
    }
