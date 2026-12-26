"""ChromaDB 向量库封装。"""

from pathlib import Path

import chromadb

from app.config import BASE_DIR, get_settings
from app.vector.base import collection_names, make_id
from app.vector.embeddings import EmbeddingClient


class ChromaStore:
    """用本地 ChromaDB 管理同样的三个集合。"""

    def __init__(self, embedding: EmbeddingClient) -> None:
        """读配置、打开（或创建）本地持久化目录、确保三个集合存在。"""
        settings = get_settings()
        persist = Path(settings.chroma_persist_dir)
        if not persist.is_absolute():
            persist = BASE_DIR / persist
        self.client = chromadb.PersistentClient(path=str(persist))
        self.embedding = embedding
        self.collections = collection_names(settings)
        self.batch_size = settings.vector_batch_size
        self._cols = {
            name: self.client.get_or_create_collection(
                name=name,
                embedding_function=None,
                metadata={"hnsw:space": "cosine"},
            )
            for name in self.collections
        }

    async def add(self, collection: str, texts: list[str], payloads: list[dict]) -> int:
        """把文本转成向量后写入集合，返回实际新增条数。"""
        if not texts:
            return 0
        total = 0
        step = self.batch_size
        for start in range(0, len(texts), step):
            batch_texts = texts[start : start + step]
            batch_payloads = payloads[start : start + step]
            vectors = await self.embedding.embed(batch_texts)
            ids = [make_id(text) for text in batch_texts]
            existing = set(self._cols[collection].get(ids=ids)["ids"])
            new = [i for i in range(len(batch_texts)) if ids[i] not in existing]
            if new:
                self._cols[collection].add(
                    ids=[ids[i] for i in new],
                    embeddings=[vectors[i] for i in new],
                    documents=[batch_texts[i] for i in new],
                    metadatas=[batch_payloads[i] or {"_": ""} for i in new],
                )
                total += len(new)
        return total

    async def search(self, collection: str, query: str, top_k: int = 3) -> list[dict]:
        """按语义相似度检索，返回 [{"id", "text"}]，形状与 Milvus 一致。"""
        vector = (await self.embedding.embed([query]))[0]
        result = self._cols[collection].query(
            query_embeddings=[vector], n_results=top_k, include=["documents"]
        )
        # chromadb 把 documents 标成 Optional（不传 include=["documents"] 时可能为 None），
        # 这里传了 include 所以运行时不为 None；or [[]] 兜底消除 Pylance 的可空下标告警。
        docs = (result["documents"] or [[]])[0]
        return [{"id": item_id, "text": text} for item_id, text in zip(result["ids"][0], docs)]

    async def count(self, collection: str) -> int:
        """统计集合里有多少条。"""
        return self._cols[collection].count()

    async def get_all(self, collection: str) -> list[dict]:
        """取出集合全部内容（id + 正文）。"""
        rows: list[dict] = []
        offset = 0
        step = self.batch_size
        while True:
            result = self._cols[collection].get(
                offset=offset, limit=step, include=["documents"]
            )
            if not result["ids"]:
                break
            # 同上：documents 是 Optional[List[str]]，or [] 兜底让 zip 的类型也严谨
            rows.extend(
                {"id": item_id, "text": text}
                for item_id, text in zip(result["ids"], result["documents"] or [])
            )
            offset += len(result["ids"])
        return rows

    async def delete(self, collection: str, item_id: str) -> None:
        """按 id 删除一条。"""
        self._cols[collection].delete(ids=[item_id])

    async def close(self) -> None:
        """Chroma 是本地文件库，没有网络连接要关，这里什么都不做（保持接口全 async）。"""
