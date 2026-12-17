"""项目统一的自定义异常定义。"""
from __future__ import annotations


class KnowledgeBaseError(Exception):
    """项目自定义异常基类，便于主程序统一捕获。"""


class EmbeddingError(KnowledgeBaseError):
    """文本向量化相关异常基类。"""


class EmptyTextError(EmbeddingError):
    """输入文本为空、仅包含空白字符或类型不合法。"""


class OllamaServiceError(EmbeddingError):
    """Ollama 服务不可用或连接失败。"""


class EmbeddingModelNotFoundError(EmbeddingError):
    """Ollama 中不存在指定的 Embedding 模型。"""


class EmbeddingResponseError(EmbeddingError):
    """Embedding 接口返回异常（错误响应、返回数量不符等）。"""


class EmbeddingDimensionError(EmbeddingError):
    """向量维度与期望不一致，或同一批向量维度不一致。"""


class TextSplitterError(KnowledgeBaseError):
    """文本切片输入或参数异常。"""


class DataFileError(KnowledgeBaseError):
    """文本文件或向量 JSON 文件读写异常。"""


class SimilarityError(KnowledgeBaseError):
    """相似度计算的输入或参数异常。"""


class BatchEmbeddingError(KnowledgeBaseError):
    """批量向量化任务级异常。"""
