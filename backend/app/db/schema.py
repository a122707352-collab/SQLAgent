"""读取数据库表结构。"""

from typing import Any

from sqlalchemy import text

from app.db.engine import engine

# 当前库的所有表
TABLES_SQL = text(
    """
    SELECT TABLE_NAME AS table_name, TABLE_COMMENT AS table_comment
    FROM information_schema.TABLES
    WHERE TABLE_SCHEMA = DATABASE()
    ORDER BY TABLE_NAME
    """
)

# 当前库所有字段，按表名和字段顺序排
COLUMNS_SQL = text(
    """
    SELECT
        TABLE_NAME AS table_name,
        COLUMN_NAME AS column_name,
        COLUMN_TYPE AS column_type,
        IS_NULLABLE AS is_nullable,
        COLUMN_KEY AS column_key,
        COLUMN_DEFAULT AS column_default,
        COLUMN_COMMENT AS column_comment
    FROM information_schema.COLUMNS
    WHERE TABLE_SCHEMA = DATABASE()
    ORDER BY TABLE_NAME, ORDINAL_POSITION
    """
)


async def get_schema() -> list[dict[str, Any]]:
    """获取数据库表结构。"""
    async with engine.connect() as conn:
        table_rows = (await conn.execute(TABLES_SQL)).all()
        column_rows = (await conn.execute(COLUMNS_SQL)).all()

    columns_by_table: dict[str, list[dict[str, Any]]] = {}
    for row in column_rows:
        columns_by_table.setdefault(row.table_name, []).append(
            {
                "name": row.column_name,
                "type": row.column_type,
                "nullable": row.is_nullable == "YES",
                "key": row.column_key,
                "default": row.column_default,
                "comment": row.column_comment,
            }
        )
    return [
        {
            "table": row.table_name,
            "comment": row.table_comment or "",
            "columns": columns_by_table.get(row.table_name, []),
        }
        for row in table_rows
    ]


def format_schema(schema: list[dict[str, Any]]) -> str:
    """把表结构转成文本。"""
    lines: list[str] = []
    for table in schema:
        title = f"表 {table['table']}"
        if table["comment"]:
            title += f"（{table['comment']}）"
        lines.append(title)
        for col in table["columns"]:
            flags: list[str] = []
            if col["key"] == "PRI":
                flags.append("主键")
            if not col["nullable"]:
                flags.append("非空")
            flag_text = f" [{' '.join(flags)}]" if flags else ""
            comment_text = f"  -- {col['comment']}" if col["comment"] else ""
            lines.append(f"  {col['name']} {col['type']}{flag_text}{comment_text}")
        lines.append("")
    return "\n".join(lines).strip()


async def get_schema_text() -> str:
    """读表结构并转成文本。"""
    return format_schema(await get_schema())
