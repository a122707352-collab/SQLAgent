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
        self.batch_size = settings.vector_batch_size  # 每批写入/翻页条数

    def _existing_ids(self, collection: str, ids: list[str]) -> set[str]:
        """按主键查询集合中已存在的 ID。"""
        if not ids:
            return set()
        rows = self.client.query(
            collection_name=collection,
            ids=ids,
            output_fields=["id"],
        )
        return {row["id"] for row in rows}

    async def add(self, collection: str, texts: list[str], payloads: list[dict]) -> int:
        """分批向量化并去重写入集合，返回实际新增条数。"""
        if not texts:
            return 0
        total = 0
        step = self.batch_size
        for start in range(0, len(texts), step):
            batch_texts = texts[start : start + step]
            batch_payloads = payloads[start : start + step]
            vectors = await self.embedding.embed(batch_texts)
            rows = [
                {
                    "id": make_id(text),
                    "vector": vector,
                    "text": text,
                    **payload,
                }
                for text, vector, payload in zip(batch_texts, vectors, batch_payloads)
            ]
            existing_ids = self._existing_ids(collection, [row["id"] for row in rows])
            new_rows = [row for row in rows if row["id"] not in existing_ids]
            if new_rows:
                self.client.insert(collection_name=collection, data=new_rows)
                self.client.flush(collection_name=collection)
                total += len(new_rows)
        return total

    async def search(self, collection: str, query: str, top_k: int = 3) -> list[dict]:
        """按语义相似度检索，返回 [{"id", "text"}]。"""
        vector = (await self.embedding.embed([query]))[0]
        results = self.client.search(
            collection_name=collection,
            data=[vector],
            limit=top_k,
            output_fields=["id", "text"],
        )
        return [hit["entity"] for hit in results[0]]

    async def count(self, collection: str) -> int:
        """统计集合里有多少条。"""
        result = self.client.query(
            collection_name=collection,
            filter="",
            output_fields=["count(*)"],
        )
        return int(result[0]["count(*)"])

    async def get_all(self, collection: str) -> list[dict]:
        """分批翻页取出集合全部内容（id + 正文）。"""
        iterator = self.client.query_iterator(
            collection_name=collection,
            batch_size=self.batch_size,
            filter="",
            output_fields=["id", "text"],
        )
        rows: list[dict] = []
        try:
            while True:
                batch = iterator.next()
                if not batch:
                    break
                rows.extend({"id": row["id"], "text": row["text"]} for row in batch)
        finally:
            iterator.close()
        return rows

    async def delete(self, collection: str, item_id: str) -> None:
        """按 id 删除一条。"""
        self.client.delete(collection_name=collection, ids=[item_id])
        self.client.flush(collection_name=collection)

    async def close(self) -> None:
        """关闭 Milvus 客户端（与 VectorStore 协议一致，统一 await）。"""
        self.client.close()
