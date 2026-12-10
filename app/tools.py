"""三个必做工具的实现：参数校验、确认令牌、审计日志。

工具返回统一结构：
    {"ok": true,  "data": ...}
    {"ok": false, "error": "...", "detail": "...", "confirmation": {...}}
"""
from __future__ import annotations

import json
import uuid
from datetime import date, datetime
from typing import Any

from .config import BASELINE_DATE, LOG_DIR, PRIORITIES, TASK_STATUSES
from .db import get_conn

TOOL_NAMES = ("get_assignments", "get_tasks", "create_task")


# --------------------------------------------------------------------------- #
# 校验
# --------------------------------------------------------------------------- #
def _bad(detail: str) -> dict[str, Any]:
    return {"ok": False, "error": "invalid_arguments", "detail": detail}


def _parse_date(value: str, field: str) -> tuple[str | None, dict | None]:
    try:
        parsed = datetime.strptime(str(value).strip(), "%Y-%m-%d").date()
    except (ValueError, TypeError):
        return None, _bad(f"{field} 必须是 YYYY-MM-DD 格式的合法日期，收到：{value!r}")
    return parsed.isoformat(), None


def _clean(value: Any) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    return text or None


# --------------------------------------------------------------------------- #
# 确认令牌
# --------------------------------------------------------------------------- #
def issue_confirmation(payload: dict, session_id: str | None = None) -> str:
    token = uuid.uuid4().hex[:12]
    with get_conn() as c:
        c.execute(
            "INSERT INTO confirmations(token,payload,status,created_at) VALUES(?,?,?,?)",
            (token, json.dumps(payload, ensure_ascii=False), "pending",
             datetime.now().isoformat(timespec="seconds")),
        )
    log_event(session_id, "request_confirmation", {"payload": payload}, {"token": token})
    return token


def resolve_confirmation(token: str, accept: bool) -> dict[str, Any]:
    with get_conn() as c:
        row = c.execute("SELECT * FROM confirmations WHERE token=?", (token,)).fetchone()
        if row is None:
            return {"ok": False, "error": "unknown_token"}
        if row["status"] not in ("pending",):
            return {"ok": False, "error": "token_not_pending", "status": row["status"]}
        status = "confirmed" if accept else "rejected"
        c.execute("UPDATE confirmations SET status=? WHERE token=?", (status, token))
    return {"ok": True, "status": status, "payload": json.loads(row["payload"])}


def _check_token(token: str, payload: dict) -> tuple[bool, str]:
    if not token:
        return False, "missing_token"
    with get_conn() as c:
        row = c.execute("SELECT * FROM confirmations WHERE token=?", (token,)).fetchone()
        if row is None:
            return False, "unknown_token"
        if row["status"] != "confirmed":
            return False, f"token_{row['status']}"
        stored = json.loads(row["payload"])
        if stored != payload:
            return False, "payload_mismatch"
    return True, ""


def _consume(token: str) -> None:
    with get_conn() as c:
        c.execute("UPDATE confirmations SET status='used' WHERE token=?", (token,))


# --------------------------------------------------------------------------- #
# 日志
# --------------------------------------------------------------------------- #
def log_event(session_id: str | None, tool: str, args: dict, result: dict) -> None:
    ok = 1 if result.get("ok") else 0
    stamp = datetime.now().isoformat(timespec="seconds")
    with get_conn() as c:
        c.execute(
            "INSERT INTO tool_log(ts,session_id,tool,args,result,ok) VALUES(?,?,?,?,?,?)",
            (stamp, session_id, tool,
             json.dumps(args, ensure_ascii=False),
             json.dumps(result, ensure_ascii=False), ok),
        )
    if session_id:
        path = LOG_DIR / f"{session_id}.jsonl"
        with path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(
                {"ts": stamp, "tool": tool, "args": args, "result": result},
                ensure_ascii=False) + "\n")


# --------------------------------------------------------------------------- #
# 工具实现
# --------------------------------------------------------------------------- #
def get_assignments(course: str | None = None, due_before: str | None = None) -> dict[str, Any]:
    course = _clean(course)
    if due_before:
        due_before, err = _parse_date(due_before, "due_before")
        if err:
            return err

    sql = "SELECT id,course,title,due_date,status,note FROM assignments WHERE 1=1"
    params: list[Any] = []
    if course:
        sql += " AND course LIKE ?"
        params.append(f"%{course}%")
    if due_before:
        sql += " AND due_date <= ?"
        params.append(due_before)
    sql += " ORDER BY due_date ASC"

    with get_conn() as c:
        rows = [dict(r) for r in c.execute(sql, params).fetchall()]
    return {"ok": True, "data": {"count": len(rows), "assignments": rows}}


def get_tasks(status: str | None = None, course: str | None = None) -> dict[str, Any]:
    status = _clean(status)
    course = _clean(course)
    if status and status not in TASK_STATUSES:
        return _bad(f"status 只能是 {TASK_STATUSES} 之一，收到：{status!r}")

    sql = "SELECT id,title,course,due_at,priority,status,created_at FROM tasks WHERE 1=1"
    params: list[Any] = []
    if status:
        sql += " AND status = ?"
        params.append(status)
    if course:
        sql += " AND course LIKE ?"
        params.append(f"%{course}%")
    sql += " ORDER BY due_at ASC"

    with get_conn() as c:
        rows = [dict(r) for r in c.execute(sql, params).fetchall()]
    return {"ok": True, "data": {"count": len(rows), "tasks": rows}}


def create_task(title: str, course: str, due_at: str, priority: str = "中",
                confirm_token: str | None = None) -> dict[str, Any]:
    title = _clean(title)
    course = _clean(course)
    priority = _clean(priority) or "中"
    if not title or len(title) > 100:
        return _bad("title 必填，长度 1~100")
    if not course or len(course) > 60:
        return _bad("course 必填，长度 1~60")
    due_at, err = _parse_date(due_at, "due_at")
    if err:
        return err
    if priority not in PRIORITIES:
        return _bad(f"priority 只能是 {PRIORITIES} 之一，收到：{priority!r}")

    payload = {"title": title, "course": course, "due_at": due_at, "priority": priority}
    ok, reason = _check_token(confirm_token or "", payload)
    if not ok:
        token = issue_confirmation(payload)
        return {
            "ok": False,
            "error": "confirmation_required",
            "detail": "写入前必须由用户明确确认，请把待创建任务展示给用户并等待确认。",
            "confirmation": {"token": token, **payload},
        }

    stamp = datetime.now().isoformat(timespec="seconds")
    with get_conn() as c:
        cur = c.execute(
            "INSERT INTO tasks(title,course,due_at,priority,status,created_at)"
            " VALUES(?,?,?,?,?,?)",
            (title, course, due_at, priority, "待完成", stamp),
        )
        new_id = cur.lastrowid
    _consume(confirm_token or "")
    return {"ok": True, "data": {"id": new_id, **payload, "status": "待完成", "created_at": stamp}}


def execute(name: str, args: dict, session_id: str | None = None) -> dict[str, Any]:
    """统一入口：按名字分发、记录日志。"""
    funcs = {
        "get_assignments": get_assignments,
        "get_tasks": get_tasks,
        "create_task": create_task,
    }
    if name not in funcs:
        result = {"ok": False, "error": "unknown_tool", "detail": f"没有名为 {name} 的工具"}
    else:
        try:
            result = funcs[name](**{k: v for k, v in (args or {}).items() if v is not None})
        except TypeError as exc:          # 参数名不匹配
            result = _bad(f"参数不匹配：{exc}")
        except Exception as exc:          # 工具内部异常也不能中断对话
            result = {"ok": False, "error": "tool_error", "detail": str(exc)}
    log_event(session_id, name, args or {}, result)
    return result


def today() -> str:
    return BASELINE_DATE


def iso(d: date) -> str:
    return d.isoformat()
