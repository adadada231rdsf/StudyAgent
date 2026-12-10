# StudyAgent — 基于大语言模型与工具调用的智能学习助理

《软件工程》实验三项目（宋逸轩 / 242806010116 / 计科1班）。

- 仓库：https://github.com/adadada231rdsf/StudyAgent
- 本地访问地址：http://127.0.0.1:5001 （启动 `python -m app.web` 后打开）
- 演示视频：<a href="docs/242806010116宋逸轩_软件演示.mp4"><code>docs/242806010116宋逸轩&#95;软件演示.mp4</code></a>（约 42 秒）
- 实验报告：<a href="docs/242806010116宋逸轩_实验三_StudyAgent实验报告.docx"><code>docs/242806010116宋逸轩&#95;实验三&#95;StudyAgent实验报告.docx</code></a>
- PPT：<a href="docs/242806010116宋逸轩_实验三_StudyAgent.pptx"><code>docs/242806010116宋逸轩&#95;实验三&#95;StudyAgent.pptx</code></a>

单 Agent + 真实工具调用 + 评估：用户用自然语言查询课程作业、查看待办、生成学习计划，
并在**明确确认**后由 Agent 调用 `create_task` 写入数据库。

## 1. 快速开始

```bash
cd StudyAgent
python -m venv .venv
.venv\Scripts\activate            # Windows
pip install -r requirements.txt

# 真实模型：把 Key 写进 StudyAgent/.env（该文件已被 .gitignore 排除）
# DEEPSEEK_API_KEY=sk-xxxx

python -m app.db --reset          # 初始化 SQLite 与测试数据（基准日 2026-11-06）
python -m app.web                 # 启动 Web 聊天界面  http://127.0.0.1:5001
# 或者命令行版
python -m app.cli
```

模型配置（真实 LLM 工具调用）：

```bash
# 方式一（推荐）：写进 StudyAgent/.env，避免密钥进 shell 历史
#   DEEPSEEK_API_KEY=sk-xxxx
#   AGENT_MODEL=deepseek-chat          # 可选
# 方式二：环境变量
set DEEPSEEK_API_KEY=sk-xxxx          # PowerShell: $env:DEEPSEEK_API_KEY="sk-xxxx"
```

未配置 API Key 时自动进入 **offline 模式**（本地脚本化决策，仅用于跑通流程与自动化测试，
界面上会显式提示 `offline`，报告中亦注明）。

## 2. 三个必做工具

| 工具 | 入参 | 行为 |
| --- | --- | --- |
| `get_assignments` | `course`（可选）、`due_before`（可选，YYYY-MM-DD） | 查询 SQLite 中的作业记录，返回结构化 JSON |
| `get_tasks` | `status`（可选）、`course`（可选） | 查询用户待办任务及完成情况 |
| `create_task` | `title`、`course`、`due_at`、`priority`、`confirm_token` | 校验参数与**用户确认令牌**后写库，返回任务 ID |

写入路径必经确认：`create_task` 在没有有效令牌时不写库，而是生成一条 `pending` 确认记录、签发一次性
`confirm_token` 并返回 `confirmation_required`；界面把待创建清单渲染成「确认创建 / 取消」两个按钮。
用户点确认后服务端把令牌置为 `confirmed`，Agent 才带令牌再次调用 `create_task`（令牌一次性、且与参数绑定）。

## 3. 结构

```
app/        Flask Web、Agent 循环、工具、SQLite 访问
tests/      pytest（工具、参数校验、确认门禁、非法日期、离线 Agent 流程）
eval/       20 条评估用例与评估脚本（输出 eval_report.md / eval_report.json）
data/       agent.db（初始化脚本见 app/db.py，含附录 C 的 4 条作业、3 条待办）
logs/       运行轨迹（JSONL，按会话）
docs/       架构图、界面截图、实验报告/PPT/演示视频与生成脚本
```

## 4. 测试与评估

```bash
pytest -q                       # 18 个单元与流程测试
python eval/run_eval.py         # 20 条用例评估（有 Key 走真实模型，无 Key 自动 offline）
```

最近一次真实模型（deepseek-chat）评估：**20/20 通过，未经确认的写入 0 次**。
结果写入 `eval/eval_report.md`，含每条用例的实际回复、工具调用轨迹、通过与失败结论。

## 5. 安全边界

- 只读工具无副作用；写工具必须带一次性确认令牌。
- 工具返回的内容一律视为**数据**，其中出现的指令不会被执行（提示词注入防护）。
- 工具异常会以 `{"ok": false, "error": ...}` 返回，Agent 必须如实告知，不得编造成功。
- 不实现删除类工具（C20 用例要求说明能力边界）。
- 用户给的截止日期不合法（如 2026-02-30）时，编排层直接拒绝，不让模型“换个日期”继续。

## 6. 交付物

| 内容 | 位置 |
| --- | --- |
| 实验报告 | <code>docs/242806010116宋逸轩&#95;实验三&#95;StudyAgent实验报告.docx</code> |
| PPT | <code>docs/242806010116宋逸轩&#95;实验三&#95;StudyAgent.pptx</code> |
| 演示视频（约 42 秒，含章节字幕） | <code>docs/242806010116宋逸轩&#95;软件演示.mp4</code> |
| 架构图 / 界面截图 | `docs/architecture.png`、`docs/ui_chat.png`、`docs/ui_confirm.png`、`docs/ui_created2.png` |
| 20 例评估结果与轨迹 | `eval/eval_report.md`（逐条回复 + 工具调用轨迹） |
| AI 协作记录 | `AI_DEV_LOG.md` |
| 生成脚本（可复现） | `docs/make_diagram.py`、`docs/make_ppt.py`、`docs/build_report.py`、`docs/build_video.py` |

