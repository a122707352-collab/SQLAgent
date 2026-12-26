"""Agent 工具集：版本检查、表结构、训练数据检索、只读 SQL 执行。"""

import json
from typing import Any

from langchain_core.tools import tool

from app.config import get_settings
from app.db.engine import check_connection
from app.db.query import SQLValidationError, execute_sql as run_query
from app.db.schema import get_schema_text
from app.vector.embeddings import EmbeddingClient
from app.vector.factory import get_vector_store


@tool
async def check_mysql_version() -> str:
    """检查 MySQL 版本。"""

    version = await check_connection()
    return f"MySQL 版本：{version}"


@tool
async def get_all_tables_info() -> str:
    """获取当前数据库的所有表结构信息。"""

    # get_schema_text 是协程函数，漏 await 会返回协程对象而不是表结构文本
    return await get_schema_text()


def _format_hits(title: str, rows: list[dict[str, Any]]) -> str:
    """把一类检索结果拼成带编号的文本段落。"""
    if not rows:
        return ""
    lines = [f"{title}:"]
    for index, row in enumerate(rows, 1):
        lines.append(f"[{index}] {row['text']}")
    return "\n".join(lines)


@tool
async def search_training_data(question: str) -> str:
    """根据问题检索训练数据：相关 DDL、业务文档、相似问题-SQL 示例。"""
    settings = get_settings()
    embedding = EmbeddingClient()
    store = None
    try:
        store = get_vector_store(embedding)
        ddls = await store.search(settings.vector_ddl_collection, question, top_k=3)
        docs = await store.search(settings.vector_doc_collection, question, top_k=3)
        sqls = await store.search(settings.vector_sql_collection, question, top_k=3)
    except Exception as e:
        return f"检索训练数据失败：{e}，请直接用 get_all_tables_info 的实时表结构继续。"
    finally:
        if store is not None:
            await store.close()  # VectorStore.close 已是 async，与 embedding.close 一样统一 await
        await embedding.close()
    sections = [
        _format_hits("相关 DDL", ddls),
        _format_hits("相关业务文档", docs),
        _format_hits("相似问题-SQL 示例", sqls),
    ]
    text = "\n\n".join([section for section in sections if section])
    if not text:
        return "没有检索到相关训练数据，请直接用 get_all_tables_info 的实时表结构继续。"
    return text


@tool
async def execute_sql(sql: str) -> str:
    """执行一条制度SQL查询，返回列名、行与是否截断"""
    try:
        result = await run_query(sql)
    except SQLValidationError as e:
        return f"SQL 校验失败：{e}。请修改SQL后重试。"
    except Exception as e:
        return f"SQL 执行失败：{e}。请检查表名字段名后重试。"
    payload = {
        "columns": result.columns,
        "rows": result.rows,
        "row_count": result.row_count,
        "truncated": result.truncated,
    }
    return json.dumps(payload, ensure_ascii=False, default=str)


TOOLS = [
    check_mysql_version,
    get_all_tables_info,
    search_training_data,
    execute_sql,
]
