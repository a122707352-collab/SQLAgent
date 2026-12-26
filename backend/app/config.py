"""应用配置，从 .env 读取。"""

from functools import lru_cache  # 缓存配置实例
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

# backend 目录的绝对路径
BASE_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    """配置项，字段对应 .env 的键。"""

    model_config = SettingsConfigDict(
        env_file=BASE_DIR / ".env",  # .env 路径
        env_file_encoding="utf-8",  # 文件编码
        extra="ignore",  # 忽略 .env 里多余的键
    )
    # ===== LLM（OpenAI 兼容接口）=====
    llm_api_key: str
    llm_base_url: str
    llm_model: str
    llm_temperature: float
    llm_max_tokens: int
    # ===== Embedding =====
    embedding_api_url: str
    embedding_api_key: str
    embedding_model: str
    embedding_dim: int
    # ===== 向量存储（Milvus / Chroma 共用）=====
    vector_backend: str = "milvus"
    vector_ddl_collection: str = "sqlagent_ddl"
    vector_doc_collection: str = "sqlagent_docs"
    vector_sql_collection: str = "sqlagent_sql"
    vector_batch_size: int = Field(default=500, gt=0, le=2000)  # 每批写入/翻页条数
    # ===== Milvus =====
    milvus_uri: str
    milvus_database: str = "sqlagent"
    milvus_metric_type: str
    # ===== MySQL =====
    mysql_host: str
    mysql_port: int
    mysql_database: str
    mysql_user: str
    mysql_password: str
    # ===== app =====
    app_host: str
    app_port: int
    cors_origins: str
    chroma_persist_dir: str = "data/chroma"

    @property
    def cors_origin_list(self) -> list[str]:
        """CORS 白名单列表。"""
        return [
            origin.strip() for origin in self.cors_origins.split(",") if origin.strip()
        ]


@lru_cache
def get_settings() -> Settings:
    """返回全局配置实例。"""
    # BaseSettings 的必填字段由 .env/环境变量在运行时注入；Pylance 按 dataclass_transform
    # 合成 __init__ 时看不到这一点，会误报"缺少 19 个参数"，故仅在此行定点抑制
    return Settings()  # pyright: ignore[reportCallIssue]
