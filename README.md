# SQLAgent

基于 **FastAPI + LangGraph + Milvus** 的 NL2SQL 智能问数系统：用自然语言提问，自动读取数据库表结构、检索业务知识、生成并校验 SQL、执行查询，返回数据表格、图表配置与分析结论。

## 特性

- **自然语言查数**：自动生成 SQL，支持 MySQL 8 窗口函数、CTE 等语法
- **RAG 增强**：DDL、业务文档、历史 SQL 示例三类训练数据存入 Milvus，提问时按语义召回
- **只读安全**：SQL 语法校验、仅允许查询语句、自动限制返回行数、执行超时控制
- **流式输出**：SSE 推送执行步骤、SQL、查询数据、图表配置与分析结论
- **多轮对话**：基于 LangGraph Checkpointer 的会话记忆
- **训练数据管理**：通过 REST API 维护 DDL / 文档 / SQL 示例

## 技术栈

| 层 | 选型 |
|---|---|
| Web 框架 | FastAPI + Uvicorn |
| 配置管理 | pydantic-settings |
| Agent 编排 | LangChain 1.x + LangGraph 1.x |
| 数据库 | MySQL 8（SQLAlchemy 2.0 async + aiomysql，只读） |
| 向量库 | Milvus（pymilvus 2.6） |
| Embedding | OpenAI 兼容接口（硅基流动） |
| 流式协议 | SSE（sse-starlette） |
| 前端 | Vite + React + TypeScript |

## 目录结构

```
SQLAgent/
├── backend/
│   ├── app/
│   │   ├── main.py            # FastAPI 入口、CORS、健康检查
│   │   ├── config.py          # 配置管理（读取 .env）
│   │   ├── api/routes/        # REST / SSE 路由
│   │   ├── db/                # MySQL 异步连接、表结构读取、只读 SQL 执行
│   │   ├── vector/            # Embedding 客户端、Milvus 向量存储
│   │   ├── agent/             # Prompt、工具、LangGraph 状态图
│   │   └── services/          # 业务服务层
│   ├── scripts/               # 初始化脚本
│   ├── tests/                 # 测试
│   ├── .env.example
│   └── requirements.txt
└── frontend/                  # 前端工程
```

## 快速开始

### 1. 环境准备

- Python 3.11+
- MySQL 8（提供业务数据，建议只读账号）
- Milvus 2.4+（默认 `http://localhost:19530`）
- 一个 OpenAI 兼容的 LLM 接口与 Embedding 接口

### 2. 安装依赖

```bash
cd backend
pip install -r requirements.txt
```

### 3. 配置环境变量

```bash
cp .env.example .env
# 编辑 .env，填写 LLM / Embedding / Milvus / MySQL 连接信息
```

### 4. 启动服务

```bash
uvicorn app.main:app --reload --port 8001
```

健康检查：

```bash
curl http://127.0.0.1:8001/health
```

接口文档：`http://127.0.0.1:8001/docs`

## 项目状态

核心后端链路开发中，后续将补充前端页面与部署脚本。
