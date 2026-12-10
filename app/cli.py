"""命令行版聊天界面：python -m app.cli"""
from __future__ import annotations

import sys

from .agent import Agent
from .config import BASELINE_DATE, OFFLINE
from .db import init_db


def main() -> None:
    init_db()
    agent = Agent()
    mode = "offline" if OFFLINE else "LLM"
    print(f"StudyAgent CLI（{mode}，基准日 {BASELINE_DATE}）")
    print("输入问题开始对话；/trace 查看工具轨迹；/quit 退出。\n")

    while True:
        try:
            text = input("你> ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if not text:
            continue
        if text in {"/quit", "/exit", "exit", "quit"}:
            break
        if text == "/trace":
            for step in agent.trace:
                print(f"  {step}")
            continue

        out = agent.chat(text)
        print(f"Agent> {out['reply']}\n")

        if out.get("pending"):
            pending = out["pending"]
            choice = input("确认创建？(y/n) > ").strip().lower()
            if choice in {"y", "yes", "是"}:
                print(f"Agent> {agent.confirm(pending['token'], True)['reply']}\n")
            else:
                print(f"Agent> {agent.confirm(pending['token'], False)['reply']}\n")
    print("bye")


if __name__ == "__main__":
    sys.exit(main())
