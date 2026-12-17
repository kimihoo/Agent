"""向量相似度计算与 Top-K 检索模块。

基于 NumPy 实现余弦相似度，支持单对向量、单查询对多向量比较，
以及针对带文本记录（vectors.json 中的记录）的相似度排序检索。
"""
from __future__ import annotations

import logging
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any

import numpy as np

from exceptions import SimilarityError

logger = logging.getLogger(__name__)


@dataclass
class SimilarityResult:
    """单条相似度检索结果。"""

    chunk_id: str
    text: str
    source: str
    score: float
    metadata: dict[str, Any] = field(default_factory=dict)


def _to_valid_vector(vector: Sequence[float], name: str) -> np.ndarray:
    """把输入转换为非零、有限的一维浮点向量，异常时抛出 SimilarityError。"""
    if isinstance(vector, (str, bytes)):
        raise SimilarityError(f"{name}必须是数值序列，不能是字符串")
    try:
        array = np.asarray(vector, dtype=np.float64)
    except (TypeError, ValueError) as exc:
        raise SimilarityError(f"{name}包含无法转换为数值的元素: {exc}") from exc
    if array.ndim != 1:
        raise SimilarityError(f"{name}必须是一维向量，当前形状: {array.shape}")
    if array.size == 0:
        raise SimilarityError(f"{name}不能为空向量")
    if not np.all(np.isfinite(array)):
        raise SimilarityError(f"{name}包含 NaN 或无穷大，无法计算相似度")
    if float(np.linalg.norm(array)) == 0.0:
        raise SimilarityError(f"{name}是零向量，无法计算余弦相似度")
    return array


def cosine_similarity(vector_a: Sequence[float], vector_b: Sequence[float]) -> float:
    """计算两个向量之间的余弦相似度，返回 [-1, 1] 之间的浮点数。"""
    a = _to_valid_vector(vector_a, "向量 A")
    b = _to_valid_vector(vector_b, "向量 B")
    if a.size != b.size:
        raise SimilarityError(f"向量维度不一致: 向量 A 为 {a.size} 维，向量 B 为 {b.size} 维")

    numerator = float(np.dot(a, b))
    denominator = float(np.linalg.norm(a) * np.linalg.norm(b))
    if denominator == 0.0:
        raise SimilarityError("向量范数为 0，无法计算余弦相似度")
    return float(np.clip(numerator / denominator, -1.0, 1.0))


def cosine_similarities(
    query_vector: Sequence[float],
    vectors: Sequence[Sequence[float]],
) -> list[float]:
    """计算一个查询向量与多个候选向量的余弦相似度（保持输入顺序）。"""
    query = _to_valid_vector(query_vector, "查询向量")
    if isinstance(vectors, (str, bytes)):
        raise SimilarityError("vectors 必须是向量序列，不能是字符串")

    try:
        vector_list = list(vectors)
    except TypeError as exc:
        raise SimilarityError(f"vectors 必须是可迭代的向量序列: {exc}") from exc
    if not vector_list:
        raise SimilarityError("待比较的候选向量列表不能为空")

    matrix_rows: list[np.ndarray] = []
    for index, vector in enumerate(vector_list):
        candidate = _to_valid_vector(vector, f"第 {index + 1} 个候选向量")
        if candidate.size != query.size:
            raise SimilarityError(
                f"第 {index + 1} 个候选向量维度不一致: "
                f"查询向量 {query.size} 维，候选向量 {candidate.size} 维"
            )
        matrix_rows.append(candidate)

    matrix = np.vstack(matrix_rows)
    query_norm = float(np.linalg.norm(query))
    matrix_norms = np.linalg.norm(matrix, axis=1)
    if query_norm == 0.0 or np.any(matrix_norms == 0.0):
        raise SimilarityError("存在零向量，无法计算余弦相似度")

    scores = (matrix @ query) / (matrix_norms * query_norm)
    clipped = np.clip(scores, -1.0, 1.0)
    return [float(score) for score in clipped.tolist()]


def rank_vectors(
    query_vector: Sequence[float],
    vectors: Sequence[Sequence[float]],
) -> list[tuple[int, float]]:
    """返回按相似度从高到低排序的 (原始下标, 相似度) 列表。"""
    scores = cosine_similarities(query_vector, vectors)
    ranked = sorted(enumerate(scores), key=lambda pair: pair[1], reverse=True)
    return [(index, float(score)) for index, score in ranked]


def search_similar(
    query_vector: Sequence[float],
    items: Sequence[Mapping[str, Any]],
    top_k: int = 5,
) -> list[SimilarityResult]:
    """在带文本的向量记录中检索与查询向量最相似的前 top_k 条。

    参数:
        query_vector: 查询文本的向量。
        items: 向量记录列表，每条记录至少包含 vector 字段，
               通常包含 chunk_id、text、source、metadata 字段。
        top_k: 返回条数，默认 5。
    """
    if top_k <= 0:
        raise SimilarityError(f"top_k 必须大于 0，当前值: {top_k}")

    try:
        item_list = list(items)
    except TypeError as exc:
        raise SimilarityError(f"items 必须是可迭代的文本向量记录序列: {exc}") from exc
    if not item_list:
        raise SimilarityError("候选文本向量列表不能为空")

    vectors: list[Sequence[float]] = []
    for index, item in enumerate(item_list):
        if not isinstance(item, Mapping):
            raise SimilarityError(f"第 {index + 1} 条候选记录格式错误: 应为字典/Mapping")
        if "vector" not in item:
            raise SimilarityError(f"第 {index + 1} 条候选记录缺少 vector 字段")
        vectors.append(item["vector"])

    scores = cosine_similarities(query_vector, vectors)

    # 按相似度降序排序（分数相同时保持原始顺序）
    ranked_indices = sorted(range(len(item_list)), key=lambda idx: scores[idx], reverse=True)

    results: list[SimilarityResult] = []
    for index in ranked_indices[:top_k]:
        item = item_list[index]
        raw_metadata = item.get("metadata")
        metadata = dict(raw_metadata) if isinstance(raw_metadata, Mapping) else {}
        results.append(
            SimilarityResult(
                chunk_id=str(item.get("chunk_id", f"item-{index}")),
                text=str(item.get("text", "")),
                source=str(item.get("source", "")),
                score=float(scores[index]),
                metadata=metadata,
            )
        )
    return results
