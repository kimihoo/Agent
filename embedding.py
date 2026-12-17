"""本地文本向量化模块。

通过 Ollama Python SDK 调用本地 BGE-M3 模型（当前的 /api/embed 接口），
所有向量计算均在本地 Ollama 完成，不调用任何外部 Embedding API。
"""
from __future__ import annotations

import logging
import math
from collections.abc import Sequence
from functools import lru_cache

from ollama import Client, RequestError, ResponseError

from config import DEFAULT_EMBEDDING_CONFIG, EmbeddingConfig
from exceptions import (
    EmbeddingDimensionError,
    EmbeddingError,
    EmbeddingModelNotFoundError,
    EmbeddingResponseError,
    EmptyTextError,
    OllamaServiceError,
)

logger = logging.getLogger(__name__)


@lru_cache(maxsize=8)
def _get_client(base_url: str, timeout: float) -> Client:
    """按服务地址复用 Ollama 客户端，避免重复创建 HTTP 连接。"""
    return Client(host=base_url, timeout=timeout)


def _normalise_model_name(model: str) -> str:
    """把模型名称统一成 Ollama 的“名称:标签”形式，便于匹配。"""
    name = model.strip()
    if not name:
        return name
    if ":" not in name:
        return f"{name}:latest"
    return name


def _validate_text(text: str, index: int | None = None) -> None:
    """校验单条文本是否为非空字符串。"""
    location = f"第 {index + 1} 条文本" if index is not None else "文本"
    if not isinstance(text, str):
        raise EmptyTextError(f"{location}必须是 str 类型，当前类型: {type(text).__name__}")
    if not text or not text.strip():
        raise EmptyTextError(f"{location}不能为空或仅包含空白字符")


def _fetch_installed_models(config: EmbeddingConfig) -> list[str]:
    """请求 /api/tags 获取 Ollama 已安装模型列表，同时校验服务可达性。"""
    client = _get_client(config.base_url, config.timeout)
    try:
        response = client.list()
    except RequestError as exc:
        raise OllamaServiceError(
            f"无法连接 Ollama 服务（{config.base_url}）。"
            f"请确认 Ollama 已启动，并检查地址和端口是否正确。原始错误: {exc}"
        ) from exc
    except ResponseError as exc:
        raise OllamaServiceError(
            f"Ollama 服务返回异常响应（{config.base_url}）: {exc}"
        ) from exc
    except Exception as exc:
        raise OllamaServiceError(
            f"访问 Ollama 服务失败（{config.base_url}）: {type(exc).__name__}: {exc}"
        ) from exc

    models: list[str] = []
    for item in response.models:
        model_name = getattr(item, "model", None) or getattr(item, "name", None)
        if model_name:
            models.append(str(model_name))
    return models


def _assert_model_installed(model_name: str, installed_models: Sequence[str]) -> None:
    """确认目标模型是否已下载，未下载时抛出带操作指引的异常。"""
    target = _normalise_model_name(model_name)
    installed_normalised = {_normalise_model_name(name) for name in installed_models}
    if target not in installed_normalised:
        installed_display = ", ".join(sorted(installed_models)) if installed_models else "无"
        raise EmbeddingModelNotFoundError(
            f"Ollama 中未找到 Embedding 模型 '{model_name}'。"
            f"当前已安装模型: {installed_display}。"
            f"请先在终端执行: ollama pull {model_name}"
        )


def check_ollama_service(config: EmbeddingConfig | None = None) -> bool:
    """检查 Ollama 服务是否可正常连接。"""
    effective_config = config or DEFAULT_EMBEDDING_CONFIG
    _fetch_installed_models(effective_config)
    logger.debug("Ollama 服务连接正常: %s", effective_config.base_url)
    return True


def check_embedding_model(config: EmbeddingConfig | None = None) -> bool:
    """检查配置的 Embedding 模型是否已在 Ollama 中下载。"""
    effective_config = config or DEFAULT_EMBEDDING_CONFIG
    installed_models = _fetch_installed_models(effective_config)
    _assert_model_installed(effective_config.model, installed_models)
    logger.debug("Embedding 模型可用: %s", effective_config.model)
    return True


def ensure_embedding_ready(config: EmbeddingConfig | None = None) -> None:
    """一次性检查 Ollama 服务与 Embedding 模型是否就绪。"""
    effective_config = config or DEFAULT_EMBEDDING_CONFIG
    installed_models = _fetch_installed_models(effective_config)
    _assert_model_installed(effective_config.model, installed_models)


def _validate_vector(
    vector: Sequence[float],
    expected_dimension: int | None,
    description: str,
) -> list[float]:
    """校验单个向量：非空、数值有效、维度符合预期，并转换为 Python List[float]。"""
    try:
        result = [float(value) for value in vector]
    except (TypeError, ValueError) as exc:
        raise EmbeddingResponseError(f"{description}不是有效的数值向量: {exc}") from exc

    if not result:
        raise EmbeddingResponseError(f"{description}为空向量")

    if not all(math.isfinite(value) for value in result):
        raise EmbeddingResponseError(f"{description}包含 NaN 或无穷大数值")

    if expected_dimension is not None and len(result) != expected_dimension:
        raise EmbeddingDimensionError(
            f"{description}维度不一致：期望 {expected_dimension} 维，实际 {len(result)} 维。"
            "如果模型实际维度不同，请修改 config.py 中的 EMBEDDING_DIMENSION，"
            "或设置环境变量 EMBEDDING_DIMENSION=0 关闭维度校验。"
        )
    return result


def _request_embeddings(inputs: list[str], config: EmbeddingConfig) -> list[list[float]]:
    """调用 Ollama /api/embed 接口，返回并校验向量列表。"""
    client = _get_client(config.base_url, config.timeout)
    logger.debug("调用 Ollama Embedding: model=%s, 数量=%d", config.model, len(inputs))

    try:
        # Ollama 当前推荐 /api/embed，SDK 的 embed() 同时支持单条文本与文本列表
        response = client.embed(model=config.model, input=inputs)
    except RequestError as exc:
        raise OllamaServiceError(
            f"调用 Ollama Embedding 服务失败（{config.base_url}）: {exc}"
        ) from exc
    except ResponseError as exc:
        error_text = str(getattr(exc, "error", exc))
        lowered = error_text.lower()
        if exc.status_code == 404 or "not found" in lowered or "pull" in lowered:
            raise EmbeddingModelNotFoundError(
                f"Ollama 中未找到 Embedding 模型 '{config.model}'，"
                f"请先执行: ollama pull {config.model}。原始错误: {error_text}"
            ) from exc
        raise EmbeddingResponseError(f"Ollama Embedding 接口返回错误: {error_text}") from exc
    except Exception as exc:
        raise EmbeddingError(
            f"调用 Embedding 模型时发生异常: {type(exc).__name__}: {exc}"
        ) from exc

    embeddings = list(response.embeddings)
    if len(embeddings) != len(inputs):
        raise EmbeddingResponseError(
            f"Ollama 返回的向量数量与输入不一致：输入 {len(inputs)} 条，返回 {len(embeddings)} 条"
        )

    vectors: list[list[float]] = []
    for index, vector in enumerate(embeddings):
        vectors.append(
            _validate_vector(vector, config.expected_dimension, f"第 {index + 1} 个返回向量")
        )

    dimensions = {len(vector) for vector in vectors}
    if len(dimensions) > 1:
        raise EmbeddingDimensionError(f"同一批返回的向量维度不一致: {sorted(dimensions)}")
    return vectors


def get_embedding(text: str, config: EmbeddingConfig | None = None) -> list[float]:
    """将单条文本转换为向量（Python List[float]）。

    参数:
        text: 待向量化的文本，不能为空。
        config: Embedding 配置，默认使用 config.py 中的配置。

    返回:
        浮点数列表，BGE-M3 默认输出 1024 维向量。
    """
    effective_config = config or DEFAULT_EMBEDDING_CONFIG
    _validate_text(text)
    vectors = get_embeddings([text], config=effective_config)
    return vectors[0]


def get_embeddings(
    texts: Sequence[str],
    config: EmbeddingConfig | None = None,
) -> list[list[float]]:
    """将多条文本分批转换为向量。

    参数:
        texts: 文本序列（不能直接传单个字符串，单条请使用 get_embedding）。
        config: Embedding 配置，默认使用 config.py 中的配置。

    返回:
        与输入顺序一致的二维浮点列表；同一批返回的向量维度保持一致。
    """
    effective_config = config or DEFAULT_EMBEDDING_CONFIG
    if isinstance(texts, (str, bytes)):
        raise EmptyTextError("get_embeddings() 需要传入文本序列；单条文本请使用 get_embedding()")

    try:
        text_list = list(texts)
    except TypeError as exc:
        raise EmptyTextError(f"texts 必须是可迭代的文本序列: {exc}") from exc

    if not text_list:
        raise EmptyTextError("文本列表不能为空")

    for index, text in enumerate(text_list):
        _validate_text(text, index=index)

    if effective_config.batch_size <= 0:
        raise EmbeddingError(f"batch_size 必须大于 0，当前值: {effective_config.batch_size}")

    # 先统一检查服务和模型，错误信息可以直接定位环境问题
    ensure_embedding_ready(effective_config)

    all_vectors: list[list[float]] = []
    for start in range(0, len(text_list), effective_config.batch_size):
        batch = text_list[start : start + effective_config.batch_size]
        all_vectors.extend(_request_embeddings(batch, effective_config))

    dimensions = {len(vector) for vector in all_vectors}
    if len(dimensions) > 1:
        raise EmbeddingDimensionError(f"批量向量化结果维度不一致: {sorted(dimensions)}")

    logger.info(
        "向量化完成: 文本数=%d, 向量维度=%d, 模型=%s",
        len(all_vectors),
        len(all_vectors[0]),
        effective_config.model,
    )
    return all_vectors
