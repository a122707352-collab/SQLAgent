"""只读 SQL 校验和执行。"""

from dataclasses import dataclass
from typing import Any

import sqlglot
from sqlalchemy import text
from sqlglot import exp
from sqlglot.errors import ParseError  # 直接从子模块导入：Pylance 不认 sqlglot.errors 属性

from app.db.engine import engine


class SQLValidationError(ValueError):
    """SQL 校验不通过。"""


@dataclass
class QueryResult:
    """查询结果。"""

    columns: list[str]
    rows: list[list[Any]]
    row_count: int
    truncated: bool


def validate_sql(sql: str, limit: int = 200) -> str:
    """校验只读查询，补上 LIMIT。"""
    sql = sql.strip().rstrip(";").strip()
    if not sql:
        raise SQLValidationError("SQL 不能为空")
    if "--" in sql or "/*" in sql or "#" in sql:
        raise SQLValidationError("SQL 不能包含注释")

    try:
        statements = [
            stmt for stmt in sqlglot.parse(sql, read="mysql") if stmt is not None
        ]
    except ParseError as exc:
        raise SQLValidationError(f"SQL 语法错误：{exc}") from exc

    if len(statements) != 1:
        raise SQLValidationError("一次只能执行一条 SQL")

    statement = statements[0]
    if not isinstance(statement, exp.Query):
        raise SQLValidationError("只允许 SELECT 查询")
    if statement.args.get("locks"):
        raise SQLValidationError("不允许加锁查询")
    if statement.find(exp.Into):
        raise SQLValidationError("不允许 SELECT INTO")

    existing_limit = statement.args.get("limit")
    if existing_limit is None:
        statement = statement.limit(limit)
    else:
        try:
            current = int(existing_limit.expression.name)
        except (AttributeError, ValueError):
            current = limit + 1
        if current > limit:
            statement = statement.limit(limit)
    return statement.sql(dialect="mysql")


async def execute_sql(
    sql: str,
    max_rows: int = 200,
    timeout_ms: int = 5000,
) -> QueryResult:
    """执行只读查询，最多返回 max_rows 行。"""
    checked_sql = validate_sql(sql, max_rows + 1)

    async with engine.connect() as conn:
        await conn.exec_driver_sql(f"SET SESSION max_execution_time = {timeout_ms}")
        result = await conn.execute(text(checked_sql))
        columns = list(result.keys())
        rows = [list(row) for row in result.fetchall()]

    truncated = len(rows) > max_rows
    if truncated:
        rows = rows[:max_rows]

    return QueryResult(
        columns=columns,
        rows=rows,
        row_count=len(rows),
        truncated=truncated,
    )
