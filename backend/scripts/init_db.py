"""一次性初始化 Milvus 独立库与三个集合，应用运行时不调用。"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

# 第三方导入排在项目导入之前，同时满足 Ruff I001 排序；E402 已在 ruff.toml 对 scripts 豁免
from pymilvus import MilvusClient

from app.config import get_settings
from app.vector.base import collection_names


def main() -> None:
    """幂等建库并补齐三个集合，已存在的数据不动。"""
    settings = get_settings()
    client = MilvusClient(uri=settings.milvus_uri)
    try:
        if settings.milvus_database not in client.list_databases():
            client.create_database(settings.milvus_database)
            print("已建库:", settings.milvus_database)
        else:
            print("库已存在:", settings.milvus_database)
        client.using_database(settings.milvus_database)
        existing = set(client.list_collections())
        for name in collection_names(settings):
            if name not in existing:
                client.create_collection(
                    collection_name=name,
                    dimension=settings.embedding_dim,
                    primary_field_name="id",
                    id_type="string",
                    max_length=64,  # id_type="string" 时必须给主键长度，否则 Milvus 直接报错
                    vector_field_name="vector",  # 向量字段名
                    metric_type=settings.milvus_metric_type,
                )
                print("已建集合:", name)
            else:
                print("集合已存在:", name)
    finally:
        client.close()  # 释放连接，脚本退出不留悬挂 gRPC


if __name__ == "__main__":  # 直接运行脚本才执行，被导入时不产生副作用
    main()
