"""向量存储抽象接口"""

import hashlib
from typing import Protocol

from app.config import Settings


def make_id(content: str) -> str:
    """根据内容生成唯一 ID。"""
    return hashlib.sha256(content.encode("utf-8")).hexdigest()[:32]


def collection_names(settings: Settings) -> list[str]:
    """根据配置生成向量存储的集合名列表。"""
    return [
        settings.vector_ddl_collection,
        settings.vector_doc_collection,
        settings.vector_sql_collection,
    ]


class VectorStore(Protocol):
    """向量存储统一接口。

    约定：
    - 六个方法全部 async def（含 count/get_all/delete/close）：与 EmbeddingClient 的异步风格
      统一，调用方一律 await，不用记"哪个同步、哪个异步"；底层同步 SDK（Chroma/Milvus）
      直接在 async 方法里调用即可，不必另开线程池。协议签名与实现完全一致后，Pylance 也
      不会再对 factory.py 的返回类型报"B 不满足 VectorStore 协议"。
    - add 返回"实际新增条数"（sha256 去重，重复内容不算新增）
    - search / get_all 返回 [{"id": ..., "text": ...}]，两后端形状一致
    - count 返回实际条数（不是含已删除记录的统计值）
    """

    collections: list[str]

    async def add(self, collection: str, texts: list[str], payloads: list[dict]) -> int:
        """向指定集合添加文本，返回实际新增条数。"""
        ...

    async def search(self, collection: str, query: str, top_k: int = 3) -> list[dict]:
        """在指定集合中搜索文本，返回 top_k 结果。"""
        ...

    async def count(self, collection: str) -> int:
        """返回指定集合的实际条数。"""
        ...

    async def get_all(self, collection: str) -> list[dict]:
        """取出集合全部内容（id + 正文）。"""
        ...

    async def delete(self, collection: str, item_id: str) -> None:
        """按 id 删除一条。"""
        ...

    async def close(self) -> None:
        """释放连接（本地后端可以是空操作）。"""
        ...
