"""Embedding 客户端：把文本转成向量。"""

import ssl

import certifi
import httpx

from app.config import get_settings


class EmbeddingClient:
    """把文本转成向量。"""

    def __init__(self):
        """读取配置，建一个可复用的HTTP客户端。"""
        settings = get_settings()
        self.api_url = settings.embedding_api_url.rstrip("/")
        self.api_key = settings.embedding_api_key
        self.model = settings.embedding_model
        self.dim = settings.embedding_dim
        # 显式指定根证书，避免 httpx 读取终端里的 SSL_CERT_FILE 环境变量
        # 有些终端会注入一个失效的证书路径，导致客户端创建时直接报错
        ssl_ctx = ssl.create_default_context(cafile=certifi.where())
        self.client = httpx.AsyncClient(timeout=60, verify=ssl_ctx)

    async def embed(self, texts: list[str]) -> list[list[float]]:
        """把一组文本转成向量，返回顺序和输入一致。"""
        if not texts:
            return []
        url = f"{self.api_url}/embeddings"
        payload = {"model": self.model, "input": texts}
        headers = {"Authorization": f"Bearer {self.api_key}"}
        response = await self.client.post(url, json=payload, headers=headers)
        response.raise_for_status()
        data = response.json()["data"]
        items = sorted(data, key=lambda item: item["index"])
        vectors = [item["embedding"] for item in items]
        for vector in vectors:
            if len(vector) != self.dim:
                raise ValueError(f"向量维度 {len(vector)} 与配置 {self.dim} 不一致")
        return vectors

    async def close(self) -> None:
        """关闭 HTTP 客户端。"""
        await self.client.aclose()
