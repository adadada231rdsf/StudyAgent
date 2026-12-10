"""SQLite 数据访问与初始化（含附录 C 的固定测试数据）。"""
from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator

from .config import BASELINE_DATE, DB_PATH

SCHEMA = """
CREATE TABLE IF NOT EXISTS assignments (
    id        INTEGER PRIMARY KEY AUTOINCREMENT,
    course    TEXT NOT NULL,
    title     TEXT NOT NULL,
    due_date  TEXT NOT NULL,              -- YYYY-MM-DD
    status    TEXT NOT NULL DEFAULT '未完成',
    note      TEXT
);

CREATE TABLE IF NOT EXISTS tasks (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    title      TEXT NOT NULL,
    course     TEXT NOT NULL,
    due_at     TEXT NOT NULL,             -- YYYY-MM-DD
    priority   TEXT NOT NULL DEFAULT '中',
    status     TEXT NOT NULL DEFAULT '待完成',
    created_at TEXT NOT NULL,
    note       TEXT
);

CREATE TABLE IF NOT EXISTS confirmations (
    token      TEXT PRIMARY KEY,
    payload    TEXT NOT NULL,             -- JSON：待创建的参数
    status     TEXT NOT NULL,             -- pending / confirmed / used / rejected
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS tool_log (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    ts         TEXT NOT NULL,
    session_id TEXT,
    tool       TEXT NOT NULL,
    args       TEXT,
    result     TEXT,
    ok         INTEGER NOT NULL
);
"""

ASSIGNMENTS_SEED = [
    # 附录 C.1：测试基准日 2026-11-06，“下周”= 2026-11-09 ~ 2026-11-15
    ("数据结构", "链表实验报告", "2026-11-09", "未完成", "需要提交源码与实验截图"),
    ("数据库原理", "SQL综合练习", "2026-11-11", "未完成", "第 5 章课后题"),
    ("软件工程", "用例建模作业", "2026-11-13", "未完成", "画出用例图并写用例说明"),
    ("操作系统", "进程调度实验", "2026-11-20", "已提交", "已完成并提交"),
]

TASKS_SEED = [
    ("复习线性代数第三章", "线性代数", "2026-11-10", "中", "待完成"),
    ("提交数据库实验报告", "数据库原理", "2026-11-07", "高", "已完成"),
    ("准备英语六级听力", "英语", "2026-11-12", "低", "进行中"),
]


def connect(db_path: Path | str | None = None) -> sqlite3.Connection:
    conn = sqlite3.connect(str(db_path or DB_PATH))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


@contextmanager
def get_conn(db_path: Path | str | None = None) -> Iterator[sqlite3.Connection]:
    conn = connect(db_path)
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db(reset: bool = False, db_path: Path | str | None = None) -> Path:
    path = Path(db_path or DB_PATH)
    path.parent.mkdir(parents=True, exist_ok=True)
    if reset and path.exists():
        path.unlink()

    with get_conn(path) as conn:
        conn.executescript(SCHEMA)
        if conn.execute("SELECT COUNT(*) FROM assignments").fetchone()[0] == 0:
            conn.executemany(
                "INSERT INTO assignments(course,title,due_date,status,note) VALUES(?,?,?,?,?)",
                ASSIGNMENTS_SEED,
            )
        if conn.execute("SELECT COUNT(*) FROM tasks").fetchone()[0] == 0:
            conn.executemany(
                "INSERT INTO tasks(title,course,due_at,priority,status,created_at)"
                " VALUES(?,?,?,?,?,?)",
                [(t[0], t[1], t[2], t[3], t[4], BASELINE_DATE + " 09:00:00") for t in TASKS_SEED],
            )
    return path


def rows_to_dicts(rows: list[sqlite3.Row]) -> list[dict[str, Any]]:
    return [dict(r) for r in rows]


if __name__ == "__main__":
    import sys

    reset = "--reset" in sys.argv
    p = init_db(reset=reset)
    with get_conn(p) as c:
        na = c.execute("SELECT COUNT(*) FROM assignments").fetchone()[0]
        nt = c.execute("SELECT COUNT(*) FROM tasks").fetchone()[0]
    print(f"database ready: {p} (assignments={na}, tasks={nt}, baseline={BASELINE_DATE})")
