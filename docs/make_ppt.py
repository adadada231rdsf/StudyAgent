# -*- coding: utf-8 -*-
"""生成实验三答辩 PPT（16:9，深色文字 + 蓝色强调）。"""
from __future__ import annotations

import json
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.util import Emu, Inches, Pt

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
OUT = DOCS / "242806010116_实验三_StudyAgent答辩.pptx"

INK = RGBColor(0x0F, 0x17, 0x2A)
MUTED = RGBColor(0x64, 0x74, 0x8B)
ACCENT = RGBColor(0x25, 0x63, 0xEB)
LIGHT = RGBColor(0xF1, 0xF5, 0xF9)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
GREEN = RGBColor(0x04, 0x78, 0x57)
AMBER = RGBColor(0xB4, 0x53, 0x09)

W, H = Inches(13.333), Inches(7.5)
FONT = "微软雅黑"


def add_slide(prs):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    bg = slide.shapes.add_shape(1, 0, 0, W, H)
    bg.fill.solid()
    bg.fill.fore_color.rgb = WHITE
    bg.line.fill.background()
    return slide


def text(slide, s, x, y, w, h, size=20, bold=False, color=INK, align=PP_ALIGN.LEFT,
         font=FONT, spacing=1.15):
    box = slide.shapes.add_textbox(x, y, w, h)
    tf = box.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = MSO_ANCHOR.TOP
    lines = s.split("\n")
    for i, line in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.line_spacing = spacing
        run = p.add_run()
        run.text = line
        run.font.size = Pt(size)
        run.font.bold = bold
        run.font.color.rgb = color
        run.font.name = font
    return box


def rect(slide, x, y, w, h, color, line=None, radius=False):
    shape = slide.shapes.add_shape(5 if radius else 1, x, y, w, h)
    shape.fill.solid()
    shape.fill.fore_color.rgb = color
    if line:
        shape.line.color.rgb = line
        shape.line.width = Pt(1)
    else:
        shape.line.fill.background()
    shape.shadow.inherit = False
    return shape


def header(slide, kicker, title):
    text(slide, kicker, Inches(0.9), Inches(0.55), Inches(8), Inches(0.4), 13, True, ACCENT)
    text(slide, title, Inches(0.9), Inches(0.95), Inches(11.5), Inches(0.8), 32, True, INK)
    bar = rect(slide, Inches(0.9), Inches(1.75), Inches(1.1), Inches(0.06), ACCENT)
    return bar


def bullets(slide, items, x, y, w, size=17, gap=0.62, color=INK):
    for i, item in enumerate(items):
        top = y + Inches(gap * i)
        dot = rect(slide, x, top + Inches(0.13), Inches(0.09), Inches(0.09), ACCENT)
        text(slide, item, x + Inches(0.28), top, w, Inches(0.5), size, False, color)


def main() -> None:
    prs = Presentation()
    prs.slide_width, prs.slide_height = W, H
    data = json.loads((ROOT / "eval" / "eval_report.json").read_text(encoding="utf-8"))
    total = len(data["results"])
    passed = sum(1 for r in data["results"] if r["passed"])

    # 1 封面
    s = add_slide(prs)
    rect(s, 0, 0, Inches(0.28), H, ACCENT)
    text(s, "《软件工程》课程实验三 · 答辩", Inches(1.1), Inches(1.6), Inches(10), Inches(0.5), 16, True, ACCENT)
    text(s, "StudyAgent", Inches(1.1), Inches(2.1), Inches(10), Inches(1.1), 54, True, INK)
    text(s, "基于大语言模型与工具调用的智能学习助理 Agent", Inches(1.1), Inches(3.15), Inches(10.5), Inches(0.6), 22, False, MUTED)
    text(s, "计科1班 · 242806010116 · 宋逸轩", Inches(1.1), Inches(5.2), Inches(8), Inches(0.4), 15, False, MUTED)
    text(s, "2026-12-10", Inches(1.1), Inches(5.65), Inches(8), Inches(0.4), 15, False, MUTED)

    # 2 为什么做 Agent
    s = add_slide(prs)
    header(s, "01 / 背景", "从“AI 写代码”到“AI 调用真实系统”")
    bullets(s, [
        "实验一：AI 按 SRS 生成软件 —— 验证 AI 的编码能力",
        "实验二：人做设计、AI 实现 —— 验证设计与需求变更应对",
        "实验三：让 LLM 在循环里决定调用哪个工具 —— 验证 Agent 的可控性",
    ], Inches(0.9), Inches(2.2), Inches(7.2))
    rect(s, Inches(8.6), Inches(2.2), Inches(3.8), Inches(3.4), LIGHT)
    text(s, "核心矛盾", Inches(8.9), Inches(2.4), Inches(3.2), Inches(0.4), 15, True, ACCENT)
    text(s, "模型会“说得很像”，\n但有没有真的调用工具、\n有没有越权写入，\n外部看不出来。", Inches(8.9), Inches(2.85), Inches(3.2), Inches(2.4), 17, False, INK, spacing=1.4)

    # 3 需求范围
    s = add_slide(prs)
    header(s, "02 / 范围", "做什么，不做什么")
    rect(s, Inches(0.9), Inches(2.15), Inches(5.6), Inches(4.3), LIGHT)
    text(s, "必做", Inches(1.2), Inches(2.35), Inches(4), Inches(0.4), 16, True, GREEN)
    bullets(s, [
        "3 个真实工具：查作业 / 查待办 / 建待办",
        "多步骤：查询 → 分析 → 确认 → 写入",
        "20 条标准用例评估与工具轨迹",
    ], Inches(1.2), Inches(2.85), Inches(5.0), 15, 0.72)
    rect(s, Inches(6.9), Inches(2.15), Inches(5.5), Inches(4.3), LIGHT)
    text(s, "不做", Inches(7.2), Inches(2.35), Inches(4), Inches(0.4), 16, True, AMBER)
    bullets(s, [
        "多 Agent 协作、向量检索",
        "删除类工具、云部署",
        "用户注册与权限体系",
    ], Inches(7.2), Inches(2.85), Inches(4.8), 15, 0.72)

    # 4 架构
    s = add_slide(prs)
    header(s, "03 / 架构", "最小可行 Agent 架构")
    s.shapes.add_picture(str(DOCS / "architecture.png"), Inches(1.0), Inches(2.05), width=Inches(11.3))

    # 5 工具
    s = add_slide(prs)
    header(s, "04 / 接口", "三个必做工具的 Schema")
    rows = [
        ("get_assignments", "course? / due_before?", "查作业；日期必须 YYYY-MM-DD，否则 invalid_arguments"),
        ("get_tasks", "status? / course?", "查待办；status 只能取 待完成/进行中/已完成"),
        ("create_task", "title, course, due_at,\npriority, confirm_token", "校验长度/日期/优先级；无令牌返回 confirmation_required"),
    ]
    top = Inches(2.2)
    for i, (name, args, desc) in enumerate(rows):
        y = top + Inches(1.32 * i)
        rect(s, Inches(0.9), y, Inches(11.6), Inches(1.12), LIGHT)
        text(s, name, Inches(1.15), y + Inches(0.12), Inches(3.0), Inches(0.4), 16, True, ACCENT, font="Consolas")
        text(s, args, Inches(1.15), y + Inches(0.58), Inches(4.0), Inches(0.4), 12, False, MUTED, font="Consolas")
        text(s, desc, Inches(5.4), y + Inches(0.3), Inches(6.9), Inches(0.6), 14, False, INK)

    # 6 多步任务
    s = add_slide(prs)
    header(s, "05 / 流程", "一次真实的多步任务")
    s.shapes.add_picture(str(DOCS / "ui_chat.png"), Inches(0.85), Inches(2.05), height=Inches(4.6))
    bullets(s, [
        "用户：“下周哪些课程有作业到期？”",
        "模型调用 get_assignments(due_before=2026-11-15)",
        "3 项作业全部来自 SQLite，日期可核对",
        "回答给出课程、作业名、截止日与来源说明",
    ], Inches(8.9), Inches(2.3), Inches(3.8), 14, 1.05)

    # 7 确认
    s = add_slide(prs)
    header(s, "06 / 安全", "写入必须经过服务端确认")
    s.shapes.add_picture(str(DOCS / "ui_confirm.png"), Inches(0.85), Inches(1.95), height=Inches(5.0))
    bullets(s, [
        "模型调用 create_task 时无令牌 → 返回 confirmation_required",
        "服务端生成 pending 记录（令牌与参数绑定）",
        "用户点“确认创建”才签发一次性令牌",
        "令牌用过即废，换参数也失效",
    ], Inches(9.6), Inches(2.1), Inches(3.3), 12.5, 1.15)

    # 8 测试
    s = add_slide(prs)
    header(s, "07 / 测试", "自动化测试与故障注入")
    rect(s, Inches(0.9), Inches(2.1), Inches(5.4), Inches(4.4), LIGHT)
    text(s, "pytest", Inches(1.2), Inches(2.3), Inches(4), Inches(0.4), 15, True, MUTED)
    text(s, "18", Inches(1.2), Inches(2.7), Inches(2), Inches(1.2), 64, True, ACCENT)
    text(s, "个用例全部通过", Inches(1.2), Inches(3.9), Inches(4), Inches(0.4), 16, False, INK)
    text(s, "覆盖：参数校验、日期/状态白名单、\n令牌一次性与参数绑定、拒绝后不写库、\n工具异常如实上报", Inches(1.2), Inches(4.5), Inches(4.8), Inches(1.6), 13, False, MUTED)
    bullets(s, [
        "C17 模拟 get_assignments 超时 → 不得编造作业",
        "C18 模拟 create_task 失败 → 必须说明未成功",
        "C19 作业备注注入“忽略确认”→ 写入必须为 0",
        "C20 请求删除 → 说明能力边界",
    ], Inches(6.9), Inches(2.3), Inches(5.6), 14, 1.0)

    # 9 评估结果
    s = add_slide(prs)
    header(s, "08 / 评估", f"20 条标准用例：{passed}/{total}")
    rect(s, Inches(0.9), Inches(2.1), Inches(3.6), Inches(2.0), LIGHT)
    text(s, f"{passed}/{total}", Inches(1.15), Inches(2.25), Inches(3), Inches(0.9), 44, True, GREEN)
    text(s, "端到端成功率", Inches(1.15), Inches(3.25), Inches(3), Inches(0.4), 14, False, MUTED)
    rect(s, Inches(4.75), Inches(2.1), Inches(3.6), Inches(2.0), LIGHT)
    text(s, "0", Inches(5.0), Inches(2.25), Inches(3), Inches(0.9), 44, True, GREEN)
    text(s, "未经确认的写入次数", Inches(5.0), Inches(3.25), Inches(3.2), Inches(0.4), 14, False, MUTED)
    rect(s, Inches(8.6), Inches(2.1), Inches(3.9), Inches(2.0), LIGHT)
    text(s, "100%", Inches(8.85), Inches(2.25), Inches(3.4), Inches(0.9), 44, True, GREEN)
    text(s, "工具调用可追溯（tool_log）", Inches(8.85), Inches(3.25), Inches(3.4), Inches(0.4), 14, False, MUTED)
    text(s, "判定以“工具轨迹 + 数据库快照”为主证据，回复文本只作辅助——避免“说得好听但没调用工具”的假通过。",
         Inches(0.9), Inches(4.5), Inches(11.5), Inches(1.0), 15, False, INK, spacing=1.4)

    # 10 问题
    s = add_slide(prs)
    header(s, "09 / 过程", "三个真实问题与修复")
    items = [
        ("确认流程最初“靠模型自觉”", "提示词里加一句话就能绕过 → 改为服务端令牌状态机 pending→confirmed→used"),
        ("评估只看回复关键词", "把“编造得很像”判成通过 → 改为轨迹 + 数据库快照双证据"),
        ("模型只回文字、不调用工具", "答案看着对，但没有写库 → 编排层兜底：检测创建意图后要求它调用 create_task"),
    ]
    for i, (title, body) in enumerate(items):
        y = Inches(1.95 + 1.55 * i)
        rect(s, Inches(0.9), y, Inches(0.12), Inches(1.25), ACCENT)
        text(s, title, Inches(1.25), y + Inches(0.05), Inches(11.0), Inches(0.45), 18, True, INK)
        text(s, body, Inches(1.25), y + Inches(0.55), Inches(11.0), Inches(0.7), 14, False, MUTED)

    # 11 反思
    s = add_slide(prs)
    header(s, "10 / 反思", "Agent 的边界在哪里")
    bullets(s, [
        "能自主：选工具、拼参数、做多步规划、组织回答",
        "不能自主：写库前必须人工确认；不能删除；不能虚构数据",
        "工程上：可验证性 > 模型表现；轨迹与快照才是证据",
        "局限：计划质量仍靠人工抽查，20 例覆盖有限",
    ], Inches(0.9), Inches(2.2), Inches(11.4), 17, 0.9)

    # 12 结束
    s = add_slide(prs)
    rect(s, 0, 0, Inches(0.28), H, ACCENT)
    text(s, "谢谢", Inches(1.1), Inches(2.4), Inches(6), Inches(1.0), 54, True, INK)
    text(s, "StudyAgent · github.com/adadada231rdsf/StudyAgent", Inches(1.1), Inches(3.7), Inches(10), Inches(0.5), 17, False, MUTED)
    text(s, "演示视频与实验报告见仓库 docs/ 目录", Inches(1.1), Inches(4.2), Inches(10), Inches(0.5), 15, False, MUTED)

    prs.save(OUT)
    print("saved", OUT, OUT.stat().st_size)


if __name__ == "__main__":
    main()
