# -*- coding: utf-8 -*-
"""生成 StudyAgent 架构图（PNG），用于实验报告。"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "SimSun"]
plt.rcParams["axes.unicode_minus"] = False

OUT = Path(__file__).resolve().parent / "architecture.png"

BOXES = [
    ("用户", 0.08, 0.78, 0.16, 0.12, "#eef2ff"),
    ("Web / CLI 聊天界面", 0.32, 0.78, 0.28, 0.12, "#dbeafe"),
    ("Agent 循环\n(LLM 决策 + 工具调度)", 0.66, 0.72, 0.28, 0.20, "#dcfce7"),
    ("工具注册表\n参数校验 / 确认令牌", 0.66, 0.42, 0.28, 0.18, "#fef9c3"),
    ("业务函数\nassignments / tasks", 0.40, 0.42, 0.20, 0.18, "#fde68a"),
    ("SQLite\nagent.db", 0.12, 0.42, 0.20, 0.18, "#fca5a5"),
    ("DeepSeek API\n(tool calling)", 0.66, 0.10, 0.28, 0.16, "#e9d5ff"),
    ("审计日志\ntool_log / logs/*.jsonl", 0.40, 0.10, 0.20, 0.16, "#e5e7eb"),
]

EDGES = [
    ((0.24, 0.84), (0.32, 0.84), "提问"),
    ((0.60, 0.84), (0.66, 0.82), "消息"),
    ((0.80, 0.72), (0.80, 0.60), "tool_calls"),
    ((0.72, 0.51), (0.60, 0.51), "调用"),
    ((0.40, 0.51), (0.32, 0.51), "SQL"),
    ((0.80, 0.42), (0.80, 0.26), "模型请求"),
    ((0.66, 0.51), (0.60, 0.18), "记录"),
]


def main() -> None:
    fig, ax = plt.subplots(figsize=(11, 6.2), dpi=200)
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    for text, x, y, w, h, color in BOXES:
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.012,rounding_size=0.02",
                                    linewidth=1.2, edgecolor="#334155", facecolor=color))
        ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=11, color="#0f172a")

    for (x1, y1), (x2, y2), label in EDGES:
        ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle="-|>", mutation_scale=14,
                                     linewidth=1.1, color="#475569"))
        ax.text((x1 + x2) / 2 + 0.012, (y1 + y2) / 2 + 0.012, label, fontsize=9, color="#475569")

    ax.text(0.02, 0.03, "StudyAgent 最小可行架构：聊天 → Agent 循环 → 工具（含确认） → SQLite → 结果回模型",
            fontsize=9.5, color="#64748b")
    fig.savefig(OUT, bbox_inches="tight", facecolor="white")
    print("saved", OUT)


if __name__ == "__main__":
    main()
