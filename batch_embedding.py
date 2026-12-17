"""批量向量化模块。

负责批量读取 txt 文本、调用文本切片、分批生成向量、统计成功/失败数量，
并支持将结果保存为 JSON 以及转换为 Qdrant Point 结构供后续接入使用。
"""
from __future__ import annotations

import json
import logging
import re
import time
from collections.abc import Sequence
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from tqdm import tqdm

from config import (
    DATA_DIR,
    DEFAULT_CHUNK_OVERLAP,
    DEFAULT_CHUNK_SIZE,
    DEFAULT_EMBEDDING_CONFIG,
    SUPPORTED_TEXT_SUFFIXES,
    VECTOR_OUTPUT_FILE,
    EmbeddingConfig,
)
from embedding import ensure_embedding_ready, get_embedding, get_embeddings
from exceptions import (
    BatchEmbeddingError,
    DataFileError,
    EmbeddingModelNotFoundError,
    OllamaServiceError,
    TextSplitterError,
)
from text_splitter import split_text

logger = logging.getLogger(__name__)


@dataclass
class SourceDocument:
    """读取到的文本单元（默认按空行拆分的段落）。"""

    source: str
    text: str
    paragraph_index: int = 0


@dataclass
class ChunkTask:
    """待向量化的文本块任务。"""

    chunk_id: str
    chunk_index: int
    source: str
    paragraph_index: int
    text: str
    start_index: int
    end_index: int


@dataclass
class EmbeddedChunk:
    """向量化成功后的文本块记录。"""

    chunk_id: str
    chunk_index: int
    source: str
    text: str
    vector: list[float]
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class FailedChunk:
    """向量化失败的文本块记录。"""

    chunk_id: str
    chunk_index: int
    source: str
    text: str
    error: str


@dataclass
class BatchEmbeddingResult:
    """批量向量化任务的整体结果。"""

    items: list[EmbeddedChunk]
    failures: list[FailedChunk]
    total_chunks: int
    success_count: int
    failure_count: int
    model: str
    dimension: int | None
    created_at: str
    sources: list[str]
    chunk_size: int
    chunk_overlap: int
    elapsed_seconds: float

    def to_dict(self) -> dict[str, Any]:
        """转换为可直接 JSON 序列化的字典结构。"""
        return {
            "metadata": {
                "model": self.model,
                "dimension": self.dimension,
                "created_at": self.created_at,
                "total_chunks": self.total_chunks,
                "success_count": self.success_count,
                "failure_count": self.failure_count,
                "sources": list(self.sources),
                "chunk_size": self.chunk_size,
                "chunk_overlap": self.chunk_overlap,
                "elapsed_seconds": round(self.elapsed_seconds, 3),
            },
            "vectors": [asdict(item) for item in self.items],
            "failures": [asdict(item) for item in self.failures],
        }


def read_text_file(path: Path | str) -> str:
    """读取文本文件，优先 UTF-8（兼容 BOM），失败时回退 GB18030。"""
    file_path = Path(path)
    if not file_path.exists():
        raise DataFileError(f"文件不存在: {file_path}")
    if not file_path.is_file():
        raise DataFileError(f"路径不是文件: {file_path}")

    decode_error: UnicodeDecodeError | None = None
    for encoding in ("utf-8-sig", "gb18030"):
        try:
            content = file_path.read_text(encoding=encoding)
        except UnicodeDecodeError as exc:
            decode_error = exc
            continue
        except OSError as exc:
            raise DataFileError(f"读取文件失败: {file_path}，原因: {exc}") from exc

        if content.strip():
            return content

    if decode_error is not None:
        raise DataFileError(
            f"无法识别文件编码: {file_path}（已尝试 utf-8-sig / gb18030）"
        ) from decode_error
    raise DataFileError(f"文件内容为空: {file_path}")


def split_paragraphs(text: str) -> list[str]:
    """按空行把文本拆分为段落，并去掉每段首尾空白。"""
    paragraphs = [segment.strip() for segment in re.split(r"\n\s*\n", text)]
    return [paragraph for paragraph in paragraphs if paragraph]


def load_text_documents(
    data_dir: Path | str | None = None,
    *,
    split_by_paragraph: bool = True,
) -> list[SourceDocument]:
    """读取 data 目录下的全部 txt 文档。

    默认按空行将文件拆分为段落级文本单元，这样“制度1～制度5”这类短条款
    会各自成为一个文本块，便于后续检索；段落若超过切片长度，仍会进入
    split_text() 按长度滑动切片。设置 split_by_paragraph=False 可按整文件读取。
    """
    directory = Path(data_dir) if data_dir is not None else DATA_DIR
    if not directory.exists():
        raise DataFileError(f"数据目录不存在: {directory}")
    if not directory.is_dir():
        raise DataFileError(f"数据路径不是目录: {directory}")

    files = sorted(
        path
        for path in directory.iterdir()
        if path.is_file()
        and path.suffix.lower() in SUPPORTED_TEXT_SUFFIXES
        and not path.name.startswith(".")
    )
    if not files:
        raise DataFileError(
            f"目录中未找到支持的文本文件（{'/'.join(SUPPORTED_TEXT_SUFFIXES)}）: {directory}"
        )

    documents: list[SourceDocument] = []
    for file_path in files:
        content = read_text_file(file_path)
        if split_by_paragraph:
            paragraphs = split_paragraphs(content)
            if not paragraphs:
                logger.warning("文件没有有效段落，已跳过: %s", file_path)
                continue
            for paragraph_index, paragraph in enumerate(paragraphs):
                documents.append(
                    SourceDocument(
                        source=file_path.name,
                        text=paragraph,
                        paragraph_index=paragraph_index,
                    )
                )
        else:
            documents.append(SourceDocument(source=file_path.name, text=content, paragraph_index=0))

    if not documents:
        raise DataFileError(f"目录中未读取到有效文本内容: {directory}")

    logger.info("读取文本完成: 文件数=%d, 文本单元数=%d", len(files), len(documents))
    return documents


def split_documents(
    documents: Sequence[SourceDocument],
    chunk_size: int = DEFAULT_CHUNK_SIZE,
    chunk_overlap: int = DEFAULT_CHUNK_OVERLAP,
) -> list[ChunkTask]:
    """把文本单元列表切片为全局顺序编号的文本块任务列表。"""
    if not documents:
        raise BatchEmbeddingError("待切片的文档列表不能为空")

    tasks: list[ChunkTask] = []
    global_index = 0

    for document in documents:
        try:
            chunks = split_text(
                document.text,
                chunk_size=chunk_size,
                chunk_overlap=chunk_overlap,
            )
        except TextSplitterError as exc:
            logger.error(
                "文档切片失败，已跳过: source=%s, paragraph=%d, 原因=%s",
                document.source,
                document.paragraph_index,
                exc,
            )
            continue

        for chunk in chunks:
            tasks.append(
                ChunkTask(
                    chunk_id=chunk.chunk_id,
                    chunk_index=global_index,
                    source=document.source,
                    paragraph_index=document.paragraph_index,
                    text=chunk.text,
                    start_index=chunk.start_index,
                    end_index=chunk.end_index,
                )
            )
            global_index += 1

    if not tasks:
        raise BatchEmbeddingError("所有文档切片均失败，未生成任何文本块")

    logger.info("文档切片完成: 文本单元数=%d, 文本块数=%d", len(documents), len(tasks))
    return tasks


def _build_embedded_chunk(task: ChunkTask, vector: list[float], model: str) -> EmbeddedChunk:
    """组装单条成功的向量化记录及其 Metadata。"""
    return EmbeddedChunk(
        chunk_id=task.chunk_id,
        chunk_index=task.chunk_index,
        source=task.source,
        text=task.text,
        vector=vector,
        metadata={
            "source": task.source,
            "paragraph_index": task.paragraph_index,
            "chunk_index": task.chunk_index,
            "start_index": task.start_index,
            "end_index": task.end_index,
            "char_count": len(task.text),
            "model": model,
            "dimension": len(vector),
        },
    )


def _make_failed_chunk(task: ChunkTask, exc: Exception) -> FailedChunk:
    """组装单条失败记录。"""
    error_message = str(exc) or f"{type(exc).__name__}"
    return FailedChunk(
        chunk_id=task.chunk_id,
        chunk_index=task.chunk_index,
        source=task.source,
        text=task.text,
        error=error_message,
    )


def embed_chunks(
    chunks: Sequence[ChunkTask],
    config: EmbeddingConfig | None = None,
    *,
    batch_size: int | None = None,
    show_progress: bool = True,
    chunk_size: int = DEFAULT_CHUNK_SIZE,
    chunk_overlap: int = DEFAULT_CHUNK_OVERLAP,
) -> BatchEmbeddingResult:
    """对文本块列表执行批量向量化。

    特点:
        - 按 batch_size 分批调用 Ollama，避免一次性提交过多文本；
        - 单块失败只记录错误，不中断整个任务；
        - 批次失败时自动降级为逐条调用，定位并隔离问题文本块；
        - 使用 tqdm 显示处理进度，并统计成功/失败数量。
    """
    effective_config = config or DEFAULT_EMBEDDING_CONFIG
    chunk_list = list(chunks)
    if not chunk_list:
        raise BatchEmbeddingError("待向量化的文本块列表不能为空")

    effective_batch_size = effective_config.batch_size if batch_size is None else batch_size
    if effective_batch_size <= 0:
        raise BatchEmbeddingError(f"batch_size 必须大于 0，当前值: {effective_batch_size}")

    # 开始前统一检查 Ollama 服务与模型，环境问题直接抛出明确异常
    ensure_embedding_ready(effective_config)

    logger.info(
        "开始批量向量化: 文本块=%d, 批大小=%d, 模型=%s",
        len(chunk_list),
        effective_batch_size,
        effective_config.model,
    )
    start_time = time.perf_counter()

    items: list[EmbeddedChunk] = []
    failures: list[FailedChunk] = []
    sources: list[str] = []
    for task in chunk_list:
        if task.source not in sources:
            sources.append(task.source)

    total = len(chunk_list)
    progress = tqdm(total=total, desc="文本块向量化", unit="块", disable=not show_progress)

    try:
        for batch_start in range(0, total, effective_batch_size):
            batch = chunk_list[batch_start : batch_start + effective_batch_size]

            try:
                vectors = get_embeddings([task.text for task in batch], config=effective_config)
                if len(vectors) != len(batch):
                    raise BatchEmbeddingError(
                        f"返回向量数量与文本块数量不一致: {len(vectors)} != {len(batch)}"
                    )
                for task, vector in zip(batch, vectors):
                    items.append(_build_embedded_chunk(task, vector, effective_config.model))
                progress.update(len(batch))
                continue
            except (OllamaServiceError, EmbeddingModelNotFoundError) as service_exc:
                # 服务/模型级错误：后续文本块不可能成功，统一记录失败后结束
                logger.error("Ollama 服务或模型不可用，剩余文本块标记为失败: %s", service_exc)
                remaining = chunk_list[batch_start:]
                for task in remaining:
                    failures.append(_make_failed_chunk(task, service_exc))
                progress.update(len(remaining))
                break
            except Exception as batch_exc:
                # 其他批次异常：降级为逐条调用，避免单个问题块拖垮整个批次
                logger.warning(
                    "批次向量化失败，降级为逐条处理: 批次大小=%d, 原因=%s",
                    len(batch),
                    batch_exc,
                )

            service_abort_error: Exception | None = None
            for item_offset, task in enumerate(batch):
                try:
                    vector = get_embedding(task.text, config=effective_config)
                    items.append(_build_embedded_chunk(task, vector, effective_config.model))
                    progress.update(1)
                except (OllamaServiceError, EmbeddingModelNotFoundError) as item_exc:
                    failures.append(_make_failed_chunk(task, item_exc))
                    progress.update(1)
                    remaining_tasks = (
                        batch[item_offset + 1 :] + chunk_list[batch_start + len(batch) :]
                    )
                    for remaining_task in remaining_tasks:
                        failures.append(_make_failed_chunk(remaining_task, item_exc))
                    progress.update(len(remaining_tasks))
                    service_abort_error = item_exc
                    break
                except Exception as item_exc:
                    logger.error(
                        "文本块向量化失败: chunk_id=%s, source=%s, chunk_index=%d, 原因=%s",
                        task.chunk_id,
                        task.source,
                        task.chunk_index,
                        item_exc,
                    )
                    failures.append(_make_failed_chunk(task, item_exc))
                    progress.update(1)

            if service_abort_error is not None:
                logger.error("逐条处理时发现服务不可用，终止剩余任务: %s", service_abort_error)
                break
    finally:
        progress.close()

    elapsed_seconds = time.perf_counter() - start_time
    dimension = len(items[0].vector) if items else effective_config.expected_dimension
    result = BatchEmbeddingResult(
        items=items,
        failures=failures,
        total_chunks=total,
        success_count=len(items),
        failure_count=len(failures),
        model=effective_config.model,
        dimension=dimension,
        created_at=datetime.now(timezone.utc).isoformat(),
        sources=sources,
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        elapsed_seconds=elapsed_seconds,
    )

    if failures:
        logger.warning(
            "批量向量化结束: 成功=%d, 失败=%d, 耗时=%.2fs",
            result.success_count,
            result.failure_count,
            elapsed_seconds,
        )
    else:
        logger.info(
            "批量向量化结束: 成功=%d, 失败=%d, 耗时=%.2fs",
            result.success_count,
            result.failure_count,
            elapsed_seconds,
        )
    return result


def save_batch_result(
    result: BatchEmbeddingResult,
    output_path: Path | str | None = None,
) -> Path:
    """将批量向量化结果保存为 UTF-8 JSON 文件。"""
    path = Path(output_path) if output_path is not None else VECTOR_OUTPUT_FILE
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("w", encoding="utf-8") as file:
            json.dump(result.to_dict(), file, ensure_ascii=False, indent=2)
    except (OSError, TypeError, ValueError) as exc:
        raise DataFileError(f"保存向量结果失败: {path}，原因: {exc}") from exc

    logger.info(
        "向量结果已保存: %s（成功=%d，失败=%d）",
        path,
        result.success_count,
        result.failure_count,
    )
    return path


def load_vector_store(output_path: Path | str | None = None) -> dict[str, Any]:
    """读取并校验 vectors.json 向量结果文件。"""
    path = Path(output_path) if output_path is not None else VECTOR_OUTPUT_FILE
    if not path.exists():
        raise DataFileError(f"向量结果文件不存在: {path}，请先执行批量向量化并保存")

    try:
        with path.open("r", encoding="utf-8") as file:
            data = json.load(file)
    except json.JSONDecodeError as exc:
        raise DataFileError(f"向量结果文件不是合法 JSON: {path}，原因: {exc}") from exc
    except OSError as exc:
        raise DataFileError(f"读取向量结果文件失败: {path}，原因: {exc}") from exc

    if not isinstance(data, dict):
        raise DataFileError(f"向量结果文件结构错误: 顶层应为对象，实际为 {type(data).__name__}")

    vectors = data.get("vectors")
    if not isinstance(vectors, list):
        raise DataFileError(f"向量结果文件缺少 vectors 列表: {path}")

    for index, item in enumerate(vectors):
        if not isinstance(item, dict) or "vector" not in item or "text" not in item:
            raise DataFileError(f"向量结果文件 vectors[{index}] 缺少必需字段 vector/text")

    return data


def build_qdrant_points(
    items: Sequence[EmbeddedChunk | dict[str, Any]],
) -> list[dict[str, Any]]:
    """将向量记录转换为 Qdrant PointStruct 兼容的字典列表。

    返回结构为 {"id": chunk_id, "vector": [...], "payload": {...}}，
    下一阶段接入 Qdrant 时可直接使用：
        [PointStruct(**point) for point in build_qdrant_points(items)]
    """
    points: list[dict[str, Any]] = []
    for raw_item in items:
        if isinstance(raw_item, EmbeddedChunk):
            chunk_id = raw_item.chunk_id
            vector = raw_item.vector
            text = raw_item.text
            source = raw_item.source
            chunk_index: int | None = raw_item.chunk_index
            metadata = dict(raw_item.metadata)
        else:
            chunk_id = str(raw_item.get("chunk_id", ""))
            vector = raw_item.get("vector") or []
            text = str(raw_item.get("text", ""))
            source = str(raw_item.get("source", ""))
            raw_chunk_index = raw_item.get("chunk_index")
            chunk_index = raw_chunk_index if isinstance(raw_chunk_index, int) else None
            raw_metadata = raw_item.get("metadata")
            metadata = dict(raw_metadata) if isinstance(raw_metadata, dict) else {}

        if not chunk_id or not vector:
            raise BatchEmbeddingError(f"向量记录缺少 chunk_id 或 vector: {raw_item!r}")

        payload: dict[str, Any] = {
            **metadata,
            "chunk_id": chunk_id,
            "chunk_index": chunk_index,
            "source": source,
            "text": text,
        }
        points.append({"id": chunk_id, "vector": list(vector), "payload": payload})

    return points
