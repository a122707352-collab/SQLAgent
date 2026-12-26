"""把本仓库 data/training/*.json 灌进当前配置的向量后端（幂等）。"""  # 文件头说明

import asyncio  # 主流程要异步
import json  # 读本地 JSON
import sys  # 改模块搜索路径
from pathlib import Path  # 处理路径

# 脚本在 scripts/ 下运行，要把 backend 根目录加进 sys.path 才能导入 app
BACKEND_DIR = Path(__file__).resolve().parent.parent  # 当前文件的上一层就是 backend/
sys.path.insert(0, str(BACKEND_DIR))  # 加到搜索路径最前面

from app.config import get_settings  # 读配置
from app.vector.embeddings import EmbeddingClient  # 翻译器
from app.vector.factory import get_vector_store  # 按配置选后端

DATA_DIR = BACKEND_DIR / "data" / "training"  # 本地训练数据目录


def load_training_data() -> dict[str, list[str]]:  # 读三类训练数据
    """从本仓库 JSON 读取 13 文档 + 8 DDL + 15 SQL 示例（只读本仓库 JSON）。"""
    return {  # 键与文件名对应
        key: json.loads(
            (DATA_DIR / f"{name}.json").read_text(encoding="utf-8")
        )  # 读文件转列表
        for key, name in [
            ("docs", "docs"),
            ("ddls", "ddl"),
            ("sqls", "sql"),
        ]  # 内部键 -> 文件名
    }


async def main() -> None:  # 主流程：读数据、灌库、打印结果
    """灌数据并打印每个集合的条数。重复运行新增应为 0（内容哈希幂等）。"""
    data = load_training_data()  # 读本地 JSON
    print("数据源:", {k: len(v) for k, v in data.items()})  # 先报各有多少条

    settings = get_settings()  # 读配置
    print("向量后端:", settings.vector_backend)  # 报当前用的哪个后端
    embedding = EmbeddingClient()  # 建翻译器
    store = get_vector_store(embedding)  # 工厂按配置造库（会自动确保集合存在）
    mapping = {  # 数据类型 -> 集合名
        "docs": settings.vector_doc_collection,  # 业务文档
        "ddls": settings.vector_ddl_collection,  # 建表语句
        "sqls": settings.vector_sql_collection,  # SQL 示例
    }
    for key, collection in mapping.items():  # 一类一类地灌
        texts = data[key]  # 取这一类的文本列表
        added = await store.add(
            collection, texts, [{"source": "seed"}] * len(texts)
        )  # 批量写入
        print(
            f"{key}: 新增 {added}, 现有 {await store.count(collection)}"
        )  # 报新增数和现有数（count 已统一为 async，需 await）

    await store.close()  # 关向量库（async 接口，需 await）
    await embedding.close()  # 关 HTTP 客户端


if __name__ == "__main__":  # 直接运行这个脚本时才执行
    asyncio.run(main())  # 启动异步主流程
