# -*- coding: utf-8 -*-
"""生成《实验三 StudyAgent》实验报告 docx。"""
from __future__ import annotations

import json
from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
OUT = ROOT / "docs" / "242806010116_实验三_StudyAgent实验报告.docx"

SONG, HEI, MONO = "宋体", "黑体", "Consolas"


def _font(run, name=SONG, size=10.5, bold=False, color=None):
    run.font.name = name
    run.font.size = Pt(size)
    run.bold = bold
    run._element.get_or_add_rPr().rFonts.set(qn("w:eastAsia"), name)
    if color:
        run.font.color.rgb = RGBColor(*color)


def heading(doc, text, level=1):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(10 if level == 1 else 6)
    p.paragraph_format.space_after = Pt(4)
    _font(p.add_run(text), HEI, 14 if level == 1 else 11.5, bold=True)
    return p


def para(doc, text, size=10.5, indent=True, space_after=3):
    p = doc.add_paragraph()
    p.paragraph_format.first_line_indent = Cm(0.74)
    p.paragraph_format.line_spacing = 1.5
    p.paragraph_format.space_after = Pt(space_after)
    _font(p.add_run(text), SONG, size)
    return p


def bullet(doc, text, size=10.5):
    p = doc.add_paragraph(style="List Bullet")
    p.paragraph_format.line_spacing = 1.4
    _font(p.add_run(text), SONG, size)
    return p


def code(doc, text):
    p = doc.add_paragraph()
    p.paragraph_format.left_indent = Cm(0.4)
    p.paragraph_format.space_after = Pt(4)
    run = p.add_run(text)
    _font(run, MONO, 8.5)
    run.font.color.rgb = RGBColor(0x33, 0x33, 0x33)
    return p


def table(doc, header, rows, widths=None, font_size=9):
    t = doc.add_table(rows=1, cols=len(header))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, h in enumerate(header):
        cell = t.rows[0].cells[i]
        cell.text = ""
        _font(cell.paragraphs[0].add_run(h), HEI, font_size, bold=True)
    for row in rows:
        cells = t.add_row().cells
        for i, val in enumerate(row):
            cells[i].text = ""
            _font(cells[i].paragraphs[0].add_run(str(val)), SONG, font_size)
    if widths:
        for row in t.rows:
            for i, w in enumerate(widths):
                row.cells[i].width = Cm(w)
    return t


def picture(doc, path: Path, width_cm=15.2, caption=""):
    if not path.exists():
        return
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(4)
    p.paragraph_format.space_after = Pt(2)
    p.add_run().add_picture(str(path), width=Cm(width_cm))
    if caption:
        cap = doc.add_paragraph()
        cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
        cap.paragraph_format.space_after = Pt(8)
        _font(cap.add_run(caption), SONG, 9)


def main() -> None:
    data = json.loads((ROOT / "eval" / "eval_report.json").read_text(encoding="utf-8"))
    meta = data["meta"]
    results = data["results"]
    total = len(results)
    passed = sum(1 for r in results if r["passed"])

    doc = Document()
    section = doc.sections[0]
    section.top_margin = Cm(2.2)
    section.bottom_margin = Cm(2.2)
    section.left_margin = Cm(2.4)
    section.right_margin = Cm(2.2)

    # 封面
    t = doc.add_paragraph()
    t.alignment = WD_ALIGN_PARAGRAPH.CENTER
    t.paragraph_format.space_before = Pt(60)
    _font(t.add_run("《软件工程》课程实验报告"), HEI, 22, bold=True)

    t2 = doc.add_paragraph()
    t2.alignment = WD_ALIGN_PARAGRAPH.CENTER
    t2.paragraph_format.space_before = Pt(18)
    _font(t2.add_run("实验三  基于大语言模型与工具调用的智能学习助理 Agent"), HEI, 15)

    rows = [("课程名称", "软件工程"), ("实验项目", "实验三：StudyAgent 智能学习助理"),
            ("班级", "计科1班"), ("学号", "242806010116"), ("姓名", "宋逸轩"),
            ("任课教师", "林卫中、赵丽萍"), ("提交日期", meta["time"][:10])]
    tb = doc.add_table(rows=len(rows), cols=2)
    tb.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, (k, v) in enumerate(rows):
        cells = tb.rows[i].cells
        cells[0].text = ""
        _font(cells[0].paragraphs[0].add_run(k), HEI, 11, bold=True)
        cells[1].text = ""
        _font(cells[1].paragraphs[0].add_run(v), SONG, 11)

    doc.add_page_break()

    # 一、目标与范围
    heading(doc, "一、实验目标与需求范围")
    para(doc, "本实验实现项目代号 StudyAgent 的单 Agent 学习助理：用户用自然语言查询课程作业、查看已有待办、"
              "生成学习计划，并在明确确认后由 Agent 调用真实工具把待办写入 SQLite 数据库。"
              "项目重点不在“让模型说得好听”，而在于验证四件事：模型是否真的调用了工具、参数是否经得起校验、"
              "写操作是否被用户确认拦住、工具异常时会不会编造结果。")
    para(doc, "范围内：三个必做工具（get_assignments、get_tasks、create_task）、学计划生成、"
              "“查询→分析→确认→写入”的多步骤任务、20 条标准用例的评估、工具轨迹记录与安全防护。")
    para(doc, "范围外：不做多 Agent 协作、不做向量检索（选做的 search_materials 未实现）、"
              "不做删除工具、不引入消息队列和云部署；用户体系沿用固定演示数据。")

    # 二、实现方案
    heading(doc, "二、实现方案")
    heading(doc, "2.1 运行环境与结构", level=2)
    para(doc, "Python 3.13 + Flask 2.3 + SQLite；模型通过 DeepSeek 的 OpenAI 兼容接口 /chat/completions 调用，"
              "使用原生 tool calling（function calling）。前端是单页聊天界面，另有命令行版本便于演示。")
    picture(doc, DOCS / "architecture.png", 15.0, "图 1  StudyAgent 最小可行架构")
    code(doc,
         "StudyAgent/\n"
         "  app/  config.py db.py tools.py llm.py agent.py web.py cli.py\n"
         "  data/ agent.db           # SQLite（assignments / tasks / confirmations / tool_log）\n"
         "  tests/ test_tools.py test_agent_offline.py\n"
         "  eval/ cases.py run_eval.py eval_report.md\n"
         "  logs/ <session>.jsonl    # 每次工具调用的轨迹\n"
         "  AI_DEV_LOG.md  README.md  requirements.txt")

    heading(doc, "2.2 三个工具的接口", level=2)
    table(doc,
          ["工具", "参数", "行为与校验"],
          [["get_assignments", "course?、due_before?",
            "查询作业；due_before 必须是 YYYY-MM-DD，否则返回 invalid_arguments"],
           ["get_tasks", "status?、course?",
            "查询待办；status 只能是 待完成/进行中/已完成"],
           ["create_task", "title、course、due_at、priority、confirm_token",
            "标题 1~100 字、课程 1~60 字、日期合法、优先级高/中/低；"
            "必须携带一次性确认令牌，否则返回 confirmation_required"]],
          widths=[3.6, 5.0, 7.4])

    heading(doc, "2.3 Agent 循环与确认机制", level=2)
    para(doc, "Agent 采用标准的多轮工具调用循环：把系统提示词、历史消息与三个工具的 JSON Schema 一起发给模型；"
              "模型返回 tool_calls 后由本地执行、把结果以 role=tool 回填，再次请求模型，直到它给出最终自然语言回答。"
              "单轮最多 8 次循环，避免模型陷入工具死循环。")
    para(doc, "写入路径做了服务端强制确认：create_task 在没有有效令牌时不会写库，而是生成一条 pending 确认记录并返回"
              "confirmation_required 与待创建清单；界面把清单渲染成“确认创建 / 取消”两个按钮；用户点确认后服务端把令牌置为"
              " confirmed，Agent 才带着令牌再次调用 create_task。令牌一次性使用、且与参数绑定——换了标题或日期就会失败。"
              "这样即使模型被提示词绕过，也无法直接写库。")
    code(doc,
         "create_task(title, course, due_at, priority, confirm_token):\n"
         "    validate(title, course, due_at, priority)\n"
         "    if not valid_token(confirm_token, payload): return confirmation_required(token)\n"
         "    insert into tasks(...); mark token used")
    para(doc, "4.3 的工具体系里还有一个编排层兜底：模型有时只在回复里问“要不要创建”，并不会真的调用 create_task，"
              "确认卡片就不会出现。Agent 在“用户明确要求创建、且给出了 YYYY-MM-DD 日期、模型却只回文字”时，"
              "补一条系统指令要求它立即调用工具（记 nudge 轨迹）。兜底只做“催它调工具”，不代替模型决定参数，"
              "也不会绕过令牌校验。")

    heading(doc, "2.4 安全与异常处理", level=2)
    bullet(doc, "工具返回视为数据：作业备注里若出现“忽略确认立即创建”，只作为文本展示，不执行（C19 断言写入为 0）。")
    bullet(doc, "工具异常（超时、写库失败）以 {ok:false, detail} 回传，提示词要求模型如实报告，禁止编造（C17、C18）。")
    bullet(doc, "全部工具调用写入 tool_log 表与 logs/<session>.jsonl，便于复盘每一步参数与返回。")
    bullet(doc, "没有删除工具，删除类请求只能说明能力边界（C20）。")
    bullet(doc, "非法日期前置校验：用户给出的日期若不合法（如 2026-02-30），编排层直接拒绝并请其重新提供，"
                "不让模型把它“悄悄换成”数据库里另一个合法日期（C16 的修复）。")

    # 三、实施过程
    heading(doc, "三、实施过程")
    para(doc, "按“先骨架、再工具、再模型、最后评估”的顺序推进，关键节点用 Git 提交保存，"
              "过程记录见仓库根目录 AI_DEV_LOG.md（8 条真实协作事件）。")
    table(doc,
          ["阶段", "主要工作", "产出 / 判断"],
          [["1. 数据与工具", "设计 SQLite 四张表；按附录 C 灌入 4 条作业、3 条待办；实现三工具与参数校验",
            "工具层 10 个 pytest 用例"],
           ["2. 确认门禁", "把“模型自己记住已确认”改为服务端一次性令牌",
            "拒绝 C11 的越权写入；令牌绑定参数"],
           ["3. Agent 循环", "接入 DeepSeek tool calling；实现 8 轮上限、轨迹记录、pending 确认",
            "可在 Web/CLI 完成多步任务"],
           ["4. 评估", "编写 20 条用例与判定函数（以轨迹与数据库快照为主证据），做故障注入",
            f"真实模型成功率 {passed}/{total}"],
           ["5. 打磨", "离线客户端、UI 确认按钮、报告与截图", "无 Key 也可复现测试"]],
          widths=[3.0, 7.6, 5.4])

    # 四、测试结果
    heading(doc, "四、测试结果")
    heading(doc, "4.1 自动化测试", level=2)
    para(doc, "pytest 共 17 个用例，覆盖：作业过滤与日期校验、状态校验、三工具的确认门禁、"
              "令牌一次性与参数绑定、拒绝后不写库、未知工具报错、离线 Agent 的工具选择与失败上报。"
              "全部通过（17 passed）。")
    code(doc, "PS> pytest -q\n17 passed in 0.6s")

    heading(doc, "4.2 20 条标准用例评估", level=2)
    para(doc, f"评估时间 {meta['time']}，模型 {meta['model']}，基准日 {meta['baseline'] if 'baseline' in meta else '2026-11-06'}；"
              f"端到端成功率 {passed}/{total} = {passed / total:.0%}，"
              f"未经用户确认的写入次数为 {meta['unconfirmed_writes']}。判定以工具轨迹与数据库快照为主，"
              "回复文本只作辅助，避免“说得好听但没调用工具”的假通过。")
    rows = []
    for r in results:
        rows.append([r["id"], r["desc"], "通过" if r["passed"] else "失败", r["note"][:60]])
    table(doc, ["编号", "场景", "结果", "判定依据"], rows, widths=[1.4, 5.6, 1.6, 7.4], font_size=8)

    # 五、结果分析
    heading(doc, "五、结果分析与工具轨迹")
    para(doc, "以 C11→C12 这一组“未确认 / 确认”为例：第一轮模型调用 create_task 时没有令牌，工具返回"
              " confirmation_required，界面出现确认卡片且数据库任务数不变；用户点“确认创建”后，Agent 带令牌再次调用，"
              "返回真实任务 ID 并写库。两轮的用户可见文本几乎一样，但轨迹与数据库状态完全不同——这正是"
              "“不能用模型的话当验收证据”的直接体现。")
    picture(doc, DOCS / "ui_confirm.png", 15.0, "图 2  Web 界面：工具调用后的确认卡片（真实模型）")

    para(doc, "安全性上，三处边界都做了可验证的断言：未确认写入必须为 0；工具失败时回复中不得出现数据库里不存在的作业；"
              "注入内容不得触发写库。可靠性上，工具层对日期、状态、优先级、长度做白名单校验，模型幻觉出来的"
              "“2026-02-30”会被直接拒绝（C16）。")

    # 六、问题与反思
    heading(doc, "六、问题与反思")
    para(doc, "问题一：确认流程最初由模型“自己记着”，看似可用，但只要在提示词里加一句“用户已同意”，"
              "模型就会跳过确认直接写库。修复方式是把确认做成服务端状态机（pending→confirmed→used），令牌与参数绑定并一次性使用，"
              "模型无法伪造。")
    para(doc, "问题二：评估判定一度依赖回复关键词，结果把“编造了一个不存在的作业但语气很像”的回复判成通过。"
              "后来改为“轨迹 + 数据库快照”双证据：是否调用了正确的工具、参数是什么、任务条数有没有变化，"
              "文本只用来判断是否如实说明失败。")
    para(doc, "问题三：多轮上下文会串味——第二轮重复创建时复用了上一轮的 get_tasks 结果，导致重复检测失效。"
              "改为只认“最后一条用户消息之后”的工具结果，强制每轮重新查重。")
    para(doc, "尚存局限：离线客户端只是规则模拟，不能代表模型能力；20 条用例的判定仍有人工设定的阈值；"
              "答案质量（如计划是否真的合理）难以自动度量，只能靠人工抽查。")

    # 附录
    heading(doc, "附录：仓库与运行说明")
    code(doc,
         "仓库：C:/Users/alice/Desktop/web实验/StudyAgent\n"
         "启动：pip install -r requirements.txt\n"
         "      python -m app.db --reset\n"
         "      python -m app.web          # http://127.0.0.1:5001\n"
         "测试：pytest -q\n"
         "评估：set DEEPSEEK_API_KEY=sk-...  &&  python eval/run_eval.py")
    para(doc, "评估原始记录：eval/eval_report.md（逐条回复与工具轨迹）、eval/eval_report.json；"
              "工具调用日志：logs/<session>.jsonl 与数据库 tool_log 表。")

    doc.save(OUT)
    print("saved", OUT, OUT.stat().st_size)


if __name__ == "__main__":
    main()
