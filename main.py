"""本地文本向量化模块交互式测试主程序。

提供单条向量化、批量向量化、文档切片、批量入库、JSON 保存、
相似度检索以及考勤制度完整演示等功能。
"""
from __future__ import annotations

import logging
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from typing import Any

from batch_embedding import (
    BatchEmbeddingResult,
    ChunkTask,
    SourceDocument,
    embed_chunks,
    load_text_documents,
    load_vector_store,
    save_batch_result,
    split_documents,
)
from config import (
    DATA_DIR,
    DEFAULT_CHUNK_OVERLAP,
    DEFAULT_CHUNK_SIZE,
    DEFAULT_EMBEDDING_CONFIG,
    DEFAULT_TOP_K,
    TEST_QUESTIONS,
    VECTOR_OUTPUT_FILE,
    setup_logging,
)
from embedding import get_embedding, get_embeddings
from exceptions import DataFileError, KnowledgeBaseError
from similarity import SimilarityResult, search_similar

logger = logging.getLogger(__name__)

MENU_TEXT = """
================ 本地文本向量化与检索测试 ================
1. 单条文本向量化
2. 查看当前向量维度
3. 查看当前向量前 10 个数值
4. 输入多条文本并批量向量化
5. 从 data 目录读取 txt 文档并切片
6. 对文档切片进行批量向量化
7. 将向量结果保存为 JSON 文件
8. 输入问题并进行相似度检索（Top 5）
9. 运行考勤制度完整演示（5 个测试问题）
0. 退出
==========================================================
"""


@dataclass
class AppState:
    """保存交互过程中的最近一次结果，便于菜单项之间复用。"""

    last_text: str | None = None
    last_vector: list[float] | None = None
    documents: list[SourceDocument] = field(default_factory=list)
    chunks: list[ChunkTask] = field(default_factory=list)
    batch_result: BatchEmbeddingResult | None = None
    result_saved: bool = False


def format_vector_preview(vector: Sequence[float], count: int = 10, precision: int = 6) -> str:
    """格式化向量前 count 个数值，便于终端查看。"""
    preview = ", ".join(f"{value:.{precision}f}" for value in vector[:count])
    return f"[{preview}]"


def _compact_text(text: str, max_length: int = 60) -> str:
    """压缩换行和多余空白，并截断过长文本用于终端展示。"""
    single_line = " ".join(text.split())
    if len(single_line) <= max_length:
        return single_line
    return single_line[:max_length] + "..."


def load_and_split_documents(state: AppState) -> list[ChunkTask]:
    """读取 data 目录文本并切片，同时更新到程序状态中。"""
    documents = load_text_documents(DATA_DIR)
    chunks = split_documents(
        documents,
        chunk_size=DEFAULT_CHUNK_SIZE,
        chunk_overlap=DEFAULT_CHUNK_OVERLAP,
    )
    state.documents = documents
    state.chunks = chunks
    return chunks


def _ensure_chunks(state: AppState) -> list[ChunkTask]:
    """若尚未加载文档切片，则自动读取 data 目录并切片。"""
    if not state.chunks:
        logger.info("尚未加载文档切片，自动读取 data 目录")
        load_and_split_documents(state)
    return state.chunks


def _get_searchable_items(state: AppState) -> list[dict[str, Any]]:
    """获取用于检索的向量记录：优先使用未保存的内存结果，否则读取 vectors.json。"""
    if state.batch_result is not None and not state.result_saved:
        print("使用当前内存中的向量结果进行检索（尚未保存为 JSON）。")
        return state.batch_result.to_dict()["vectors"]

    store = load_vector_store(VECTOR_OUTPUT_FILE)
    items = store.get("vectors", [])
    print(f"已从 {VECTOR_OUTPUT_FILE} 加载 {len(items)} 条向量。")
    return items


def _print_search_results(question: str, results: Sequence[SimilarityResult]) -> None:
    """按排名打印检索结果。"""
    print(f"\n问题：{question}")
    if not results:
        print("未检索到相关文本。")
        return
    for rank, result in enumerate(results, start=1):
        chunk_index = result.metadata.get("chunk_index", "-")
        print(
            f"  {rank}. 相似度={result.score:.4f} | chunk_index={chunk_index} "
            f"| chunk_id={result.chunk_id} | source={result.source}"
        )
        print(f"     文本：{_compact_text(result.text, max_length=200)}")


def action_single_embedding(state: AppState) -> None:
    """菜单 1：单条文本向量化。"""
    text = input("请输入要向量化的文本: ")
    vector = get_embedding(text)
    state.last_text = text
    state.last_vector = vector
    print(f"向量化成功：模型={DEFAULT_EMBEDDING_CONFIG.model}，维度={len(vector)}")
    print(f"前 10 个数值：{format_vector_preview(vector)}")


def action_show_dimension(state: AppState) -> None:
    """菜单 2：查看当前向量维度。"""
    if state.last_vector is None:
        print("当前没有可用的向量，请先执行选项 1。")
        return
    print(f"当前向量维度：{len(state.last_vector)}")


def action_show_first_ten(state: AppState) -> None:
    """菜单 3：查看当前向量前 10 个数值。"""
    if state.last_vector is None:
        print("当前没有可用的向量，请先执行选项 1。")
        return
    print(f"当前向量前 10 个数值：{format_vector_preview(state.last_vector)}")


def action_batch_text_embedding(state: AppState) -> None:
    """菜单 4：输入多条文本并批量向量化。"""
    print("请输入多条文本，每行一条；输入空行结束：")
    texts: list[str] = []
    while True:
        try:
            line = input("> ")
        except EOFError:
            break
        if not line.strip():
            break
        texts.append(line)

    if not texts:
        print("未输入任何文本。")
        return

    vectors = get_embeddings(texts)
    state.last_text = texts[0]
    state.last_vector = vectors[0]
    print(f"批量向量化成功：共 {len(vectors)} 条，维度={len(vectors[0])}")
    for index, (text, vector) in enumerate(zip(texts, vectors), start=1):
        print(
            f"  [{index}] {_compact_text(text, max_length=30)} "
            f"| 前 5 个数值：{format_vector_preview(vector, count=5)}"
        )


def action_load_and_split(state: AppState) -> None:
    """菜单 5：从 data 目录读取 txt 文档并切片。"""
    chunks = load_and_split_documents(state)
    print(
        f"读取完成：文本单元 {len(state.documents)} 个，切片 {len(chunks)} 个"
        f"（chunk_size={DEFAULT_CHUNK_SIZE}, chunk_overlap={DEFAULT_CHUNK_OVERLAP}）"
    )
    for chunk in chunks[:10]:
        print(
            f"  chunk_index={chunk.chunk_index} | chunk_id={chunk.chunk_id} "
            f"| source={chunk.source} | 字数={len(chunk.text)}"
        )
        print(f"     文本：{_compact_text(chunk.text)}")
    if len(chunks) > 10:
        print(f"  ... 其余 {len(chunks) - 10} 个切片省略")


def action_embed_chunks(state: AppState) -> None:
    """菜单 6：对文档切片进行批量向量化。"""
    chunks = _ensure_chunks(state)
    result = embed_chunks(
        chunks,
        config=DEFAULT_EMBEDDING_CONFIG,
        show_progress=True,
        chunk_size=DEFAULT_CHUNK_SIZE,
        chunk_overlap=DEFAULT_CHUNK_OVERLAP,
    )
    state.batch_result = result
    state.result_saved = False
    print(
        f"批量向量化完成：总计 {result.total_chunks} 块，成功 {result.success_count} 块，"
        f"失败 {result.failure_count} 块，向量维度={result.dimension}"
    )
    if result.failures:
        print("部分文本块失败：")
        for failure in result.failures[:5]:
            print(
                f"  chunk_index={failure.chunk_index} | source={failure.source} "
                f"| 错误={failure.error}"
            )


def action_save_vectors(state: AppState) -> None:
    """菜单 7：将向量结果保存为 JSON 文件。"""
    if state.batch_result is None:
        print("当前没有可保存的向量结果，请先执行选项 6（或选项 9 自动完成）。")
        return
    path = save_batch_result(state.batch_result, VECTOR_OUTPUT_FILE)
    state.result_saved = True
    print(f"向量结果已保存：{path}")
    print(
        f"  成功 {state.batch_result.success_count} 条，"
        f"失败 {state.batch_result.failure_count} 条，"
        f"维度 {state.batch_result.dimension}"
    )


def action_similarity_search(state: AppState) -> None:
    """菜单 8：输入问题，与已有文本向量进行相似度比较并输出 Top 5。"""
    items = _get_searchable_items(state)
    question = input("请输入要检索的问题: ")
    query_vector = get_embedding(question)
    results = search_similar(query_vector, items, top_k=DEFAULT_TOP_K)
    _print_search_results(question, results)
    print("\n注意：语义相似度仅用于检索候选文本，不能直接作为考勤规则判断结果。")


def action_attendance_demo(state: AppState) -> None:
    """菜单 9：一键运行考勤制度完整演示（读取 -> 切片 -> 向量化 -> 保存 -> 检索）。"""
    print("开始运行考勤制度完整演示：读取 -> 切片 -> 向量化 -> 保存 -> 检索")
    chunks = load_and_split_documents(state)
    print(f"已生成 {len(chunks)} 个文本块。")

    result = embed_chunks(
        chunks,
        config=DEFAULT_EMBEDDING_CONFIG,
        show_progress=True,
        chunk_size=DEFAULT_CHUNK_SIZE,
        chunk_overlap=DEFAULT_CHUNK_OVERLAP,
    )
    state.batch_result = result
    print(
        f"向量化完成：成功 {result.success_count}，失败 {result.failure_count}，"
        f"维度 {result.dimension}"
    )
    if result.success_count == 0:
        state.result_saved = False
        print("没有任何文本块向量化成功，演示终止。")
        return

    path = save_batch_result(result, VECTOR_OUTPUT_FILE)
    state.result_saved = True
    print(f"向量结果已保存：{path}")

    items = result.to_dict()["vectors"]
    for question in TEST_QUESTIONS:
        query_vector = get_embedding(question)
        results = search_similar(query_vector, items, top_k=DEFAULT_TOP_K)
        _print_search_results(question, results)

    print("\n注意：语义相似度仅用于检索候选文本，不能直接作为考勤规则判断结果。")


ACTIONS: dict[str, Callable[[AppState], None]] = {
    "1": action_single_embedding,
    "2": action_show_dimension,
    "3": action_show_first_ten,
    "4": action_batch_text_embedding,
    "5": action_load_and_split,
    "6": action_embed_chunks,
    "7": action_save_vectors,
    "8": action_similarity_search,
    "9": action_attendance_demo,
}


def main() -> None:
    """交互式主循环。"""
    setup_logging()
    state = AppState()

    while True:
        print(MENU_TEXT)
        try:
            choice = input("请选择操作编号: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\n已退出程序。")
            break

        if choice == "0":
            print("已退出程序。")
            break

        action = ACTIONS.get(choice)
        if action is None:
            print(f"无效选项: {choice!r}，请输入 0-9。")
            continue

        try:
            action(state)
        except KnowledgeBaseError as exc:
            logger.error("操作失败: %s", exc)
            print(f"\n[错误] {exc}")
        except (EOFError, KeyboardInterrupt):
            print("\n已取消当前操作。")
        except Exception as exc:
            logger.exception("发生未预期异常")
            print(f"\n[未预期错误] {type(exc).__name__}: {exc}")


if __name__ == "__main__":
    main()
