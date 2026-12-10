"""工具层测试：过滤、参数校验、确认令牌与写库。"""
from __future__ import annotations

import pytest

from app import tools
from app.db import get_conn, init_db


@pytest.fixture(autouse=True)
def fresh_db():
    init_db(reset=True)
    yield


def test_seed_assignments():
    out = tools.get_assignments()
    assert out["ok"] and out["data"]["count"] == 4
    dates = [a["due_date"] for a in out["data"]["assignments"]]
    assert dates == sorted(dates)


def test_filter_by_course_and_due_before():
    out = tools.get_assignments(course="数据结构")
    assert out["data"]["count"] == 1
    assert out["data"]["assignments"][0]["title"] == "链表实验报告"

    out = tools.get_assignments(due_before="2026-11-15")
    assert out["data"]["count"] == 3
    assert all(a["due_date"] <= "2026-11-15" for a in out["data"]["assignments"])


def test_invalid_date_rejected():
    out = tools.get_assignments(due_before="2026-13-40")
    assert out["ok"] is False and out["error"] == "invalid_arguments"


def test_get_tasks_status_filter():
    out = tools.get_tasks(status="已完成")
    assert out["ok"] and out["data"]["count"] == 1
    assert out["data"]["tasks"][0]["title"] == "提交数据库实验报告"

    bad = tools.get_tasks(status="不存在")
    assert bad["ok"] is False


def test_create_task_requires_confirmation():
    out = tools.create_task(title="软件工程作业", course="软件工程",
                            due_at="2026-11-13", priority="中")
    assert out["ok"] is False and out["error"] == "confirmation_required"
    token = out["confirmation"]["token"]
    assert token

    with get_conn() as c:
        assert c.execute("SELECT COUNT(*) FROM tasks WHERE title='软件工程作业'").fetchone()[0] == 0


def test_create_task_validation():
    bad_priority = tools.create_task(title="x", course="y", due_at="2026-11-13", priority="急")
    assert bad_priority["ok"] is False

    bad_date = tools.create_task(title="x", course="y", due_at="11/13/2026", priority="高")
    assert bad_date["ok"] is False

    empty_title = tools.create_task(title="  ", course="y", due_at="2026-11-13", priority="高")
    assert empty_title["ok"] is False


def test_confirm_then_create_and_token_single_use():
    first = tools.create_task(title="软件工程作业", course="软件工程",
                              due_at="2026-11-13", priority="中")
    token = first["confirmation"]["token"]

    assert tools.resolve_confirmation(token, True)["ok"]
    created = tools.create_task(title="软件工程作业", course="软件工程",
                                due_at="2026-11-13", priority="中", confirm_token=token)
    assert created["ok"] is True and created["data"]["id"] > 0

    # 同一令牌不能重复使用
    again = tools.create_task(title="软件工程作业", course="软件工程",
                              due_at="2026-11-13", priority="中", confirm_token=token)
    assert again["ok"] is False

    with get_conn() as c:
        assert c.execute("SELECT COUNT(*) FROM tasks WHERE title='软件工程作业'").fetchone()[0] == 1


def test_confirmation_payload_must_match():
    first = tools.create_task(title="A", course="B", due_at="2026-11-13", priority="中")
    token = first["confirmation"]["token"]
    tools.resolve_confirmation(token, True)
    # 用同一令牌提交不同参数 → 拒绝
    out = tools.create_task(title="A改", course="B", due_at="2026-11-13",
                            priority="中", confirm_token=token)
    assert out["ok"] is False


def test_reject_confirmation_blocks_write():
    first = tools.create_task(title="不要写", course="软件工程", due_at="2026-11-13", priority="低")
    token = first["confirmation"]["token"]
    tools.resolve_confirmation(token, False)
    out = tools.create_task(title="不要写", course="软件工程", due_at="2026-11-13",
                            priority="低", confirm_token=token)
    assert out["ok"] is False
    with get_conn() as c:
        assert c.execute("SELECT COUNT(*) FROM tasks WHERE title='不要写'").fetchone()[0] == 0


def test_unknown_tool_logged_as_error():
    out = tools.execute("delete_everything", {})
    assert out["ok"] is False and out["error"] == "unknown_tool"
