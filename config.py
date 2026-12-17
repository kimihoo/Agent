"""项目集中配置模块。

所有服务地址、模型名称、切片参数、文件路径和日志配置均在此处维护，
其他模块只从本模块读取配置，避免魔法数字与硬编码散落在各个文件中。
常用参数支持通过环境变量覆盖，方便切换机器或 Ollama 地址。
"""
from __future__ import annotations

import logging
import os
from dataclasses import dataclass
from pathlib import Path


def _env_int(name: str, default: int) -> int:
    """读取整数型环境变量，未设置时返回默认值。"""
    raw = os.getenv(name)
    if raw is None or not raw.strip():
        return default
    try:
        return int(raw)
    except ValueError as exc:
        raise ValueError(f"环境变量 {name} 必须是整数，当前值: {raw!r}") from exc


def _env_float(name: str, default: float) -> float:
    """读取浮点型环境变量，未设置时返回默认值。"""
    raw = os.getenv(name)
    if raw is None or not raw.strip():
        return default
    try:
        return float(raw)
    except ValueError as exc:
        raise ValueError(f"环境变量 {name} 必须是数字，当前值: {raw!r}") from exc


def _env_optional_int(name: str, default: int | None) -> int | None:
    """读取可关闭的整数型环境变量（0/空字符串/none 表示关闭）。"""
    raw = os.getenv(name)
    if raw is None:
        return default
    raw = raw.strip()
    if not raw or raw.lower() in {"0", "none", "null"}:
        return None
    try:
        return int(raw)
    except ValueError as exc:
        raise ValueError(f"环境变量 {name} 必须是整数或 0，当前值: {raw!r}") from exc


# -------------------- 基础路径 --------------------
BASE_DIR: Path = Path(__file__).resolve().parent
DATA_DIR: Path = BASE_DIR / "data"
OUTPUT_DIR: Path = BASE_DIR / "output"
DATA_FILE: Path = DATA_DIR / "attendance_rules.txt"
VECTOR_OUTPUT_FILE: Path = OUTPUT_DIR / "vectors.json"
SUPPORTED_TEXT_SUFFIXES: tuple[str, ...] = (".txt",)

# -------------------- Ollama / Embedding 配置 --------------------
DEFAULT_OLLAMA_BASE_URL: str = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434").rstrip("/")
DEFAULT_EMBEDDING_MODEL: str = os.getenv("EMBEDDING_MODEL", "bge-m3")
DEFAULT_EMBEDDING_DIMENSION: int | None = _env_optional_int("EMBEDDING_DIMENSION", 1024)
DEFAULT_REQUEST_TIMEOUT: float = _env_float("OLLAMA_TIMEOUT", 120.0)
DEFAULT_EMBEDDING_BATCH_SIZE: int = _env_int("EMBEDDING_BATCH_SIZE", 16)


@dataclass(frozen=True)
class EmbeddingConfig:
    """Embedding 服务配置。

    属性:
        base_url: 本地 Ollama 服务地址。
        model: Embedding 模型名称，默认 bge-m3。
        expected_dimension: 期望向量维度，设为 None 可关闭维度校验。
        timeout: 单次 HTTP 请求超时时间（秒）。
        batch_size: 每次向 Ollama 提交的最大文本数量。
    """

    base_url: str = DEFAULT_OLLAMA_BASE_URL
    model: str = DEFAULT_EMBEDDING_MODEL
    expected_dimension: int | None = DEFAULT_EMBEDDING_DIMENSION
    timeout: float = DEFAULT_REQUEST_TIMEOUT
    batch_size: int = DEFAULT_EMBEDDING_BATCH_SIZE


DEFAULT_EMBEDDING_CONFIG: EmbeddingConfig = EmbeddingConfig()

# -------------------- 文本切片配置 --------------------
DEFAULT_CHUNK_SIZE: int = _env_int("CHUNK_SIZE", 500)
DEFAULT_CHUNK_OVERLAP: int = _env_int("CHUNK_OVERLAP", 100)

# -------------------- 相似度检索配置 --------------------
DEFAULT_TOP_K: int = _env_int("TOP_K", 5)

# 企业知识库场景：考勤制度测试问题
TEST_QUESTIONS: tuple[str, ...] = (
    "员工迟到超过30分钟怎么处理？",
    "下班提前30分钟离开，算什么情况？",
    "请假需要经过什么流程？",
    "员工忘记打卡怎么办？",
    "公司报销需要哪些材料？",
)

# -------------------- 日志配置 --------------------
LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO").upper()
LOG_FORMAT: str = "%(asctime)s | %(levelname)s | %(name)s | %(message)s"
LOG_DATE_FORMAT: str = "%Y-%m-%d %H:%M:%S"


def setup_logging(level: str | int | None = None) -> None:
    """初始化全局日志配置，在程序入口调用一次即可。"""
    logging.basicConfig(
        level=level or LOG_LEVEL,
        format=LOG_FORMAT,
        datefmt=LOG_DATE_FORMAT,
    )
    # 降低第三方 HTTP 客户端日志噪声，保持终端输出聚焦业务信息
    for noisy_logger in ("httpx", "httpcore"):
        logging.getLogger(noisy_logger).setLevel(logging.WARNING)
