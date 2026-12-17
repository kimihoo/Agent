"""文本切片模块。

按字符长度滑动切片，优先在句子结束标点处断开，
保留原文内容，并为每个切片生成唯一 chunk_id 与顺序编号。
"""
from __future__ import annotations

import logging
import uuid
from dataclasses import dataclass

from config import DEFAULT_CHUNK_OVERLAP, DEFAULT_CHUNK_SIZE
from exceptions import TextSplitterError

logger = logging.getLogger(__name__)

# 优先断句标点：句号、感叹号、问号、分号、英文句末标点、省略号及换行符
_SENTENCE_BOUNDARIES: frozenset[str] = frozenset("。！？；.!?;…\n")
# 次选断句标点：逗号、顿号、冒号（找不到句末标点时再使用）
_CLAUSE_BOUNDARIES: frozenset[str] = frozenset("，,、：:")


@dataclass
class TextChunk:
    """单个文本切片及其在原文中的位置信息。"""

    chunk_id: str
    chunk_index: int
    text: str
    start_index: int
    end_index: int
    char_count: int


def _find_split_position(text: str, min_end: int, hard_end: int) -> int:
    """在 [min_end, hard_end) 范围内寻找最靠后的断句位置，返回切片结束下标。

    优先匹配句末标点，其次匹配逗号/顿号/冒号；都找不到时退化为按长度硬切。
    """
    if hard_end <= min_end:
        return hard_end

    window = text[min_end:hard_end]
    for boundaries in (_SENTENCE_BOUNDARIES, _CLAUSE_BOUNDARIES):
        for offset in range(len(window) - 1, -1, -1):
            if window[offset] in boundaries:
                return min_end + offset + 1
    return hard_end


def split_text(
    text: str,
    chunk_size: int = DEFAULT_CHUNK_SIZE,
    chunk_overlap: int = DEFAULT_CHUNK_OVERLAP,
) -> list[TextChunk]:
    """将文本按字符长度切分为多个文本块。

    参数:
        text: 原始文本，必须为非空字符串。
        chunk_size: 每个文本块的最大字符数，默认 500。
        chunk_overlap: 相邻文本块的重叠字符数，默认 100，必须小于 chunk_size。

    返回:
        TextChunk 列表；短文本（长度不超过 chunk_size）直接返回一个文本块。
    """
    if not isinstance(text, str):
        raise TextSplitterError(f"text 必须是 str 类型，当前类型: {type(text).__name__}")
    if chunk_size <= 0:
        raise TextSplitterError(f"chunk_size 必须大于 0，当前值: {chunk_size}")
    if chunk_overlap < 0:
        raise TextSplitterError(f"chunk_overlap 不能为负数，当前值: {chunk_overlap}")
    if chunk_overlap >= chunk_size:
        raise TextSplitterError(
            f"chunk_overlap 必须小于 chunk_size，当前值: chunk_size={chunk_size}, chunk_overlap={chunk_overlap}"
        )
    if not text.strip():
        raise TextSplitterError("待切片文本不能为空或仅包含空白字符")

    total_length = len(text)
    chunks: list[TextChunk] = []
    start = 0
    chunk_index = 0

    while start < total_length:
        hard_end = min(start + chunk_size, total_length)

        if hard_end < total_length:
            # 至少在后半段寻找断句点，避免产生过短的文本块
            min_end = start + max(1, chunk_size // 2)
            end = _find_split_position(text, min_end, hard_end) if min_end < hard_end else hard_end
        else:
            end = hard_end

        chunk_text = text[start:end]
        # 跳过纯空白切片，保证不产生空文本块
        if chunk_text.strip():
            chunks.append(
                TextChunk(
                    chunk_id=str(uuid.uuid4()),
                    chunk_index=chunk_index,
                    text=chunk_text,
                    start_index=start,
                    end_index=end,
                    char_count=len(chunk_text),
                )
            )
            chunk_index += 1

        if end >= total_length:
            break

        # 下一块从 end - overlap 开始，同时保证至少前进 1 个字符，避免死循环
        start = max(end - chunk_overlap, start + 1)

    if not chunks:
        raise TextSplitterError("文本切片结果为空，请检查输入文本和切片参数")

    logger.debug("文本切片完成: 原文长度=%d, 切片数=%d", total_length, len(chunks))
    return chunks
