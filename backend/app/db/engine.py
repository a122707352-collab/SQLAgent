"""数据库引擎"""

from sqlalchemy import text
from sqlalchemy.engine import URL
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine

from app.config import get_settings

settings = get_settings()

DATABASE_URL = URL.create(
    drivername="mysql+aiomysql",
    host=settings.mysql_host,
    port=settings.mysql_port,
    database=settings.mysql_database,
    username=settings.mysql_user,
    password=settings.mysql_password,
    query={"charset": "utf8mb4"},
)

engine: AsyncEngine = create_async_engine(
    DATABASE_URL,
    pool_size=5,
    max_overflow=10,
    pool_recycle=1800,
    echo=False,
)


async def check_connection() -> str:
    """检查数据库连接"""
    async with engine.connect() as conn:
        result = await conn.execute(text("SELECT VERSION()"))
        return result.scalar_one()


async def close_engine() -> None:
    """关闭数据库引擎"""
    await engine.dispose()
