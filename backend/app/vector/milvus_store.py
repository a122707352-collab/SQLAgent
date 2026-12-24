from pymilvus import MilvusClient

from app.config import get_settings
from app.vector.base import collection_names, make_id
from app.vector.embeddings import EmbeddingClient


class MilvusStore:
    """管理独立数据库 sqlagent 里的 DDL、文档、SQL 三个集合。"""

    def __init__(self, embedding: EmbeddingClient) -> None:
        """直连已由 init_db.py 建好的数据库，不负责建库建集合。"""
        settings = get_settings()
        self.client = MilvusClient(
            uri=settings.milvus_uri,
            db_name=settings.milvus_database,
        )
        self.embedding = embedding
        self.dim = settings.embedding_dim
        self.metric = settings.milvus_metric_type
        self.collections = collection_names(settings)

    async def add(self, collection: str, texts: list[str], payloads: list[dict]) -> int:
        """把文本转成向量后写入集合，返回实际新增条数。"""
        if not texts:
            return 0
        vectors = await self.embedding.embed(texts)
        rows = [
            {
                "id": make_id(text),
                "vector": vector,
                "text": text,
                **payload,
            }
            for text, vector, payload in zip(texts, vectors, payloads)
        ]
