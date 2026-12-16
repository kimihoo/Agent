from pathlib import Path
import os

BACKEND_DIR = Path(__file__).resolve().parents[1]
ROOT_DIR = BACKEND_DIR.parent

DATA_DIR = Path(os.getenv("APP_DATA_DIR", str(BACKEND_DIR / "data")))
DATA_DIR.mkdir(parents=True, exist_ok=True)
DB_PATH = Path(os.getenv("DATABASE_PATH", str(DATA_DIR / "health_mvp.db")))
WEB_DIR = ROOT_DIR / "web"

CONSENT_VERSION = "mvp-v1"
DEMO_MODE = os.getenv("DEMO_MODE", "true").lower() in ("1", "true", "yes")
MAX_UPLOAD_BYTES = 10 * 1024 * 1024

# 可选：接入 OpenAI 兼容接口，仅用于润色“总结”文案；未配置时全部使用规则模板。
LLM_API_KEY = os.getenv("LLM_API_KEY", "").strip()
LLM_BASE_URL = os.getenv("LLM_BASE_URL", "https://api.deepseek.com/v1").rstrip("/")
LLM_MODEL = os.getenv("LLM_MODEL", "deepseek-chat")
