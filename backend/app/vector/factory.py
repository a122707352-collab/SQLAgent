"""向量存储工厂：按配置选后端，业务代码不直接 import 具体实现"""

from app.config import get_settings
from app.vector.base import VectorStore
from app.vector.embeddings import EmbeddingClient


def get_vector_store(embedding: EmbeddingClient) -> VectorStore:
    """按配置返回一个向量存储后端实例。"""

    backend = get_settings().vector_backend.strip().lower()
    if backend == "milvus":
        from app.vector.milvus_store import MilvusStore

        return MilvusStore(embedding)

    elif backend == "chroma":
        from app.vector.chroma_store import ChromaStore

        return ChromaStore(embedding)
    else:
        raise ValueError(f"未知的 VECTOR_BACKEND: {backend!r} (可选 milvus/chroma)")
