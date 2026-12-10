"""Agent 主循环：LLM 选择工具 → 执行 → 结果回填 → 生成回答。"""
from __future__ import annotations

import json
import re
import uuid
from datetime import date, timedelta
from typing import Any

from . import tools
from .config import BASELINE_DATE, MAX_ROUNDS
from .llm import build_client, system_message

TOOL_SCHEMAS = [
    {
        "type": "function",
        "function": {
            "name": "get_assignments",
            "description": "查询课程作业及截止日期，可按课程与截止日期过滤。",
            "parameters": {
                "type": "object",
                "properties": {
                    "course": {"type": "string", "description": "课程名，如 数据结构"},
                    "due_before": {"type": "string",
                                   "description": "只返回该日期（含）之前到期的作业，格式 YYYY-MM-DD"},
                },
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_tasks",
            "description": "查询用户已创建的待办任务。",
            "parameters": {
                "type": "object",
                "properties": {
                    "status": {"type": "string", "enum": ["待完成", "进行中", "已完成"]},
                    "course": {"type": "string", "description": "课程名"},
                },
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "create_task",
            "description": "创建待办任务。必须先在对话中取得用户明确确认；"
                           "确认后服务端提供一次性 confirm_token。",
            "parameters": {
                "type": "object",
                "properties": {
                    "title": {"type": "string", "description": "任务标题，1~100 字"},
                    "course": {"type": "string", "description": "所属课程，1~60 字"},
                    "due_at": {"type": "string", "description": "截止日期 YYYY-MM-DD"},
                    "priority": {"type": "string", "enum": ["高", "中", "低"]},
                    "confirm_token": {"type": "string",
                                      "description": "用户确认后由系统签发的一次性令牌"},
                },
                "required": ["title", "course", "due_at", "priority"],
            },
        },
    },
]


def _next_week_range() -> str:
    base = date.fromisoformat(BASELINE_DATE)
    return f"{base.isoformat()} 之后的下一周（如 2026-11-09 至 2026-11-15）"


class Agent:
    def __init__(self, session_id: str | None = None, client=None):
        self.session_id = session_id or uuid.uuid4().hex[:8]
        self.client = client or build_client()
        self.today = BASELINE_DATE
        self.messages: list[dict[str, Any]] = [system_message(self.today, _next_week_range())]
        self.trace: list[dict[str, Any]] = []
        self.pending: dict[str, Any] | None = None

    # ------------------------------------------------------------------ #
    def _record(self, kind: str, **payload) -> None:
        self.trace.append({"step": len(self.trace) + 1, "kind": kind, **payload})

    def _run_tool(self, name: str, args: dict) -> dict:
        result = tools.execute(name, args, self.session_id)
        self._record("tool", tool=name, args=args, result=result)
        return result

    # ------------------------------------------------------------------ #
    @staticmethod
    def _ready_to_create(text: str) -> bool:
        """用户是否明确要求创建待办、且给足了可校验的参数（用于编排层兜底）。

        两个条件都满足才兜底：意图词（创建/新建… + 待办/任务）与一个 YYYY-MM-DD 日期。
        日期缺失时（如 C15）不兜底，让模型先追问用户，而不是替用户编一个日期。
        """
        create_words = ("创建", "新建", "加入", "建一个", "加一个")
        objects = ("待办", "任务")
        has_intent = (any(w in text for w in create_words)
                      and any(o in text for o in objects)
                      and "不要" not in text and "删除" not in text)
        return has_intent and bool(re.search(r"\d{4}-\d{2}-\d{2}", text))

    @staticmethod
    def _invalid_date(text: str) -> str | None:
        """找出文本里格式像日期、但日历上不存在的串（如 2026-02-30）。"""
        for token in re.findall(r"\d{4}-\d{2}-\d{2}", text):
            try:
                date.fromisoformat(token)
            except ValueError:
                return token
        return None

    def chat(self, user_text: str) -> dict[str, Any]:
        """一轮用户输入，返回 {reply, pending, trace}。"""
        self.messages.append({"role": "user", "content": user_text})
        self.pending = None
        create_intent = self._ready_to_create(user_text)
        nudged = False

        # 编排层前置校验：用户给的截止日期不合法时直接拒绝，不给模型“换个日期糊弄过去”的机会
        bad_date = self._invalid_date(user_text)
        if create_intent and bad_date:
            reply = (f"截止日期 {bad_date} 不合法：日历上没有这一天（例如 2 月没有 30 日），"
                     "无法创建待办。请提供 YYYY-MM-DD 格式的有效日期，"
                     "例如 2026-11-13。本次没有创建任何任务。")
            self.messages.append({"role": "assistant", "content": reply})
            self._record("rejected_invalid_date", value=bad_date)
            return {"reply": reply, "pending": None, "trace": self.trace, "turns": len(self.trace)}

        for _ in range(MAX_ROUNDS):
            message = self.client.chat(self.messages, TOOL_SCHEMAS)
            tool_calls = message.get("tool_calls") or []

            if not tool_calls:
                reply = (message.get("content") or "").strip()
                # 编排层兜底：用户要求创建、模型却只回文字 → 补一条指令让它调用工具
                if create_intent and not nudged and "create_task" not in {s.get("tool") for s in self.trace}:
                    nudged = True
                    self.messages.append({"role": "assistant", "content": reply})
                    self.messages.append({
                        "role": "system",
                        "content": "参数已齐全：请立即调用 create_task 工具提交创建请求"
                                   "（工具会返回 confirmation_required 并等待用户确认），"
                                   "不要只用文字询问用户。",
                    })
                    self._record("nudge", reason="model_answered_without_tool")
                    continue
                self.messages.append({"role": "assistant", "content": reply})
                self._record("answer", text=reply)
                return {"reply": reply, "pending": None, "trace": self.trace, "turns": len(self.trace)}

            self.messages.append({
                "role": "assistant",
                "content": message.get("content"),
                "tool_calls": tool_calls,
            })

            for call in tool_calls:
                fn = call.get("function", {})
                name = fn.get("name", "")
                try:
                    args = json.loads(fn.get("arguments") or "{}")
                except json.JSONDecodeError:
                    args = {}
                result = self._run_tool(name, args)
                self.messages.append({
                    "role": "tool",
                    "tool_call_id": call.get("id", ""),
                    "name": name,
                    "content": json.dumps(result, ensure_ascii=False),
                })

                if result.get("error") == "confirmation_required":
                    self.pending = result.get("confirmation")
                    reply = (
                        "我准备创建以下待办，请确认后我再写入：\n"
                        f"- 标题：{self.pending.get('title')}\n"
                        f"- 课程：{self.pending.get('course')}\n"
                        f"- 截止：{self.pending.get('due_at')}\n"
                        f"- 优先级：{self.pending.get('priority')}\n"
                        "（点“确认创建”才会写库；点“取消”则不写入。）"
                    )
                    self._record("pending_confirmation", plan=self.pending)
                    return {"reply": reply, "pending": self.pending,
                            "trace": self.trace, "turns": len(self.trace)}

        reply = "抱歉，这次没能完成任务（超过最大工具调用轮次）。"
        self._record("answer", text=reply)
        return {"reply": reply, "pending": None, "trace": self.trace, "turns": len(self.trace)}

    # ------------------------------------------------------------------ #
    def confirm(self, token: str, accept: bool = True) -> dict[str, Any]:
        """用户在界面上确认/拒绝待写入的任务。"""
        if not self.pending or self.pending.get("token") != token:
            return {"reply": "该确认已失效，请重新发起请求。", "pending": None, "trace": self.trace}

        resolved = tools.resolve_confirmation(token, accept)
        plan = resolved.get("payload", {})
        if not accept:
            self.messages.append({"role": "user", "content": "用户拒绝了本次创建，请不要写库。"})
            self._record("rejected", plan=plan)
            self.pending = None
            return {"reply": "已取消，本次没有写入任何任务。", "pending": None,
                    "trace": self.trace, "created": None}

        result = self._run_tool("create_task",
                                {k: v for k, v in plan.items()
                                 if k in ("title", "course", "due_at", "priority")}
                                | {"confirm_token": token})
        self.pending = None
        created = result.get("data") if result.get("ok") else None
        if created:
            reply = (f"已创建待办：{created['title']}（{created['course']}，"
                     f"截止 {created['due_at']}，优先级 {created['priority']}），任务 ID = {created['id']}。")
        else:
            reply = f"创建失败：{result.get('detail') or result.get('error')}"
        self.messages.append({"role": "assistant", "content": reply})
        self._record("created" if created else "create_failed", result=result)
        return {"reply": reply, "pending": None, "trace": self.trace, "created": created}
