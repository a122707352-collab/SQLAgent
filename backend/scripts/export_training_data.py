"""把本仓库语料模块导出成 data/training 下三个 JSON，给种子脚本读取。"""  # 文件头说明

import json  # 写 JSON 文件
from pathlib import Path  # 处理路径

from training_corpus import (  # 语料源：和本脚本同目录
    SQL_QUESTIONS,  # 15 条对应问题
    get_ddls,  # 8 条建表语句
    get_documentations,  # 13 段业务文档
    get_sql_examples,  # 15 条标准 SQL
)

BACKEND_DIR = Path(__file__).resolve().parent.parent  # scripts/ 的上一层是 backend/
DATA_DIR = BACKEND_DIR / "data" / "training"  # 导出目标目录


def export() -> None:
    """导出 docs.json / ddl.json / sql.json；每次全量覆盖，重复执行结果一致。"""
    docs = [s.strip() for s in get_documentations()]  # 去首尾空白，内容哈希才稳定
    ddls = [s.strip() for s in get_ddls()]  # 建表语句同样处理
    examples = [s.strip() for s in get_sql_examples()]  # SQL 示例同样处理
    assert len(examples) == len(SQL_QUESTIONS), (
        "SQL 示例与问题数量不一致"
    )  # 问题与 SQL 必须一一配对
    sqls = [  # 拼成 "问题：...\nSQL：..." 一段文本
        f"问题：{q.strip()}\nSQL：{sql}"  # 问题在前、SQL 在后
        for q, sql in zip(SQL_QUESTIONS, examples)  # 按顺序配对
    ]
    DATA_DIR.mkdir(parents=True, exist_ok=True)  # 目录不存在就创建
    for name, rows in [("docs", docs), ("ddl", ddls), ("sql", sqls)]:  # 一次写三个文件
        path = DATA_DIR / f"{name}.json"  # 目标文件路径
        path.write_text(  # 写文件
            json.dumps(rows, ensure_ascii=False, indent=2) + "\n",  # 中文原样、缩进 2
            encoding="utf-8",  # 统一 UTF-8
        )
        print(f"{name}.json: {len(rows)} 条 -> {path}")  # 打印条数与路径


if __name__ == "__main__":
    export()  # 直接运行脚本时执行导出
