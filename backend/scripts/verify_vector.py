"""向量后端通用验收：对当前 VECTOR_BACKEND 跑同一套接口测试。

用法：先跑 seed_training.py 灌好数据，再跑本脚本。
Milvus 和 Chroma 各跑一遍，检查项与预期完全相同。
"""

import asyncio  # 异步主流程
import sys  # 改搜索路径
from pathlib import Path  # 处理路径

BACKEND_DIR = Path(__file__).resolve().parent.parent  # backend 根目录
sys.path.insert(0, str(BACKEND_DIR))  # 加进搜索路径

from app.config import get_settings  # 读配置
from app.vector.base import make_id  # 共用的内容哈希id
from app.vector.embeddings import EmbeddingClient  # 翻译器
from app.vector.factory import get_vector_store  # 按配置选后端

RESULTS: list[tuple[str, bool, str]] = []  # 收集每项结果


def check(name: str, ok: bool, detail: str = "") -> None:  # 记一项检查
    """打印并记录一项检查的通过情况。"""
    RESULTS.append((name, ok, detail))  # 存起来最后汇总
    print(f"{'PASS' if ok else 'FAIL'} | {name} | {detail}")  # 当场可见


async def main() -> None:  # 主流程
    """条数 / 检索 / 幂等 / 增删闭环 / 返回形状，五组检查。"""
    settings = get_settings()  # 读配置
    print("向量后端:", settings.vector_backend)  # 报当前后端
    embedding = EmbeddingClient()  # 翻译器
    store = get_vector_store(embedding)  # 当前后端的存储
    ddl = settings.vector_ddl_collection  # DDL 集合名
    docs = settings.vector_doc_collection  # 文档集合名
    sqls = settings.vector_sql_collection  # SQL 集合名

    for collection, expected in [(docs, 13), (ddl, 8), (sqls, 15)]:  # 1) 条数
        actual = await store.count(collection)  # 实际条数（接口全 async，统一 await）
        check(f"条数 {collection}", actual == expected, f"{actual}/{expected}")  # 对照

    queries = [  # 2) 检索：问题 -> 应命中的关键词
        (ddl, "电子产品销售事实表的结构", "fact_sales_electronics"),  # DDL 命中建表语句
        (docs, "GMV 是怎么计算的", "GMV"),  # 文档命中口径说明
        (sqls, "各品牌的销量排名", "品牌"),  # SQL 命中对应示例
    ]
    for collection, question, keyword in queries:  # 逐条检索
        hits = await store.search(collection, question, top_k=3)  # 取前 3
        ok = bool(hits) and any(
            keyword in hit["text"] for hit in hits
        )  # 命中关键词才算过
        top = hits[0]["id"][:8] if hits else "-"  # 首条 id 前 8 位
        check(f"检索「{question}」", ok, f"返回{len(hits)}条, 首条id={top}")  # 记录
        check(
            f"形状 {collection}",
            all(set(hit) == {"id", "text"} for hit in hits),
            "只含 id/text",
        )  # 两后端形状一致

    tmp_text = "CREATE TABLE _verify_tmp (id INT)"  # 3) 增删闭环用的临时数据
    added_first = await store.add(ddl, [tmp_text], [{"source": "verify"}])  # 第一次加
    added_again = await store.add(ddl, [tmp_text], [{"source": "verify"}])  # 重复加
    check(
        "幂等去重",
        added_first == 1 and added_again == 0,
        f"首次{added_first}, 重复{added_again}",
    )  # 重复应为 0
    after_add = await store.count(ddl)  # 8 + 1
    check("增后条数", after_add == 9, str(after_add))
    item_id = make_id(tmp_text)  # 临时数据的 id
    check(
        "get_all 含新条",
        any(row["id"] == item_id for row in await store.get_all(ddl)),
        item_id[:8],
    )  # 全量里能找到
    await store.delete(ddl, item_id)  # 删掉
    after_del = await store.count(ddl)  # 回到 8
    check("删后条数", after_del == 8, str(after_del))

    await store.close()  # 关存储
    await embedding.close()  # 关翻译器
    failed = [name for name, ok, _ in RESULTS if not ok]  # 汇总失败项
    print(f"\n结果: {len(RESULTS) - len(failed)}/{len(RESULTS)} 通过")  # 报总数
    if failed:  # 有失败
        print("失败项:", failed)  # 列出来
        sys.exit(1)  # 非零退出码


if __name__ == "__main__":  # 直接运行时
    asyncio.run(main())  # 启动
