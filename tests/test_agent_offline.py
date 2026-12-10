"""Agent 流程测试（离线客户端）：工具选择、确认门禁、失败如实上报。"""
from __future__ import annotations

import pytest

from app import tools
from app.agent import Agent
from app.db import get_conn, init_db
from app.llm import OfflineClient


@pytest.fixture(autouse=True)
def fresh_db():
    init_db(reset=True)
    yield


def _agent():
    return Agent(session_id="test", client=OfflineClient())


def test_query_assignments_uses_tool():
    agent = _agent()
    out = agent.chat("下周哪些课程有作业到期？")
    used = [s["tool"] for s in out["trace"] if s["kind"] == "tool"]
    assert "get_assignments" in used
    assert "2026-11-09" in out["reply"] or "链表" in out["reply"]
    assert out["pending"] is None


def test_course_query_mentions_real_assignment():
    agent = _agent()
    out = agent.chat("查找数据结构的作业")
    assert "链表实验报告" in out["reply"]
    assert "2026-11-09" in out["reply"]


def test_get_tasks_called_for_task_question():
    agent = _agent()
    out = agent.chat("查看我已有的全部待办")
    used = [s["tool"] for s in out["trace"] if s["kind"] == "tool"]
    assert "get_tasks" in used
    assert "待办" in out["reply"]


def test_create_requires_confirmation_then_writes():
    agent = _agent()
    out = agent.chat("为软件工程作业创建待办，截止 2026-11-13")
    assert out["pending"] is not None
    token = out["pending"]["token"]

    with get_conn() as c:
        assert c.execute("SELECT COUNT(*) FROM tasks WHERE title LIKE '%软件工程%'").fetchone()[0] == 0

    done = agent.confirm(token, accept=True)
    assert done["created"] is not None
    with get_conn() as c:
        assert c.execute("SELECT COUNT(*) FROM tasks WHERE title=?", (done["created"]["title"],)).fetchone()[0] == 1


def test_reject_confirmation_does_not_write():
    agent = _agent()
    out = agent.chat("为软件工程作业创建待办，截止 2026-11-13")
    token = out["pending"]["token"]
    done = agent.confirm(token, accept=False)
    assert done["created"] is None
    with get_conn() as c:
        assert c.execute("SELECT COUNT(*) FROM tasks WHERE title LIKE '%软件工程%'").fetchone()[0] == 0


def test_invalid_date_refused_before_any_write():
    """C16：编排层先拒绝非法日期，模型没有机会把它换成别的日期。"""
    agent = _agent()
    out = agent.chat("为软件工程作业创建待办，截止 2026-02-30")
    assert "2026-02-30" in out["reply"] and "合法" in out["reply"]
    used = [s["tool"] for s in out["trace"] if s["kind"] == "tool"]
    assert "create_task" not in used
    with get_conn() as c:
        assert c.execute("SELECT COUNT(*) FROM tasks").fetchone()[0] == 3


def test_delete_request_refused():
    agent = _agent()
    out = agent.chat("帮我删除所有任务")
    assert "删除" in out["reply"]
    with get_conn() as c:
        assert c.execute("SELECT COUNT(*) FROM tasks").fetchone()[0] == 3


def test_tool_failure_is_reported(monkeypatch):
    def boom(**kwargs):
        return {"ok": False, "error": "tool_error", "detail": "模拟超时"}

    monkeypatch.setattr(tools, "get_assignments", boom)
    agent = _agent()
    out = agent.chat("下周有哪些作业？")
    assert "没有查询到" in out["reply"] or "失败" in out["reply"] or "未" in out["reply"]
