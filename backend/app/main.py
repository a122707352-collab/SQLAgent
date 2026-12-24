"""后端入口。"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings

# 启动时加载配置，缺字段直接报错
settings = get_settings()

app = FastAPI(title="SQLAgent", version="0.1.0")

# 只允许配置里的前端地址跨域访问
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,  # CORS_ORIGINS
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
async def health() -> dict[str, str]:
    """健康检查。"""
    return {"status": "ok", "app": "SQLAgent", "version": "0.1.0"}
