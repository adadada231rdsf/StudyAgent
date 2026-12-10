# StudyAgent — 基于大语言模型与工具调用的智能学习助理

《软件工程》实验三项目（宋逸轩 / 242806010116 / 计科1班）。

单 Agent + 真实工具调用 + 评估：用户用自然语言查询课程作业、查看待办、生成学习计划，
并在**明确确认**后由 Agent 调用 `create_task` 写入数据库。

## 1. 快速开始

```bash
cd StudyAgent
python -m venv .venv
.venv\Scripts\activate            # Windows
pip install -r requirements.txt

python -m app.db --reset          # 初始化 SQLite 与测试数据（基准日 2026-11-06）
python -m app.web                 # 启动 Web 聊天界面  http://127.0.0.1:5001
# 或者命令行版
python -m app.cli
```

模型配置（真实 LLM 工具调用）：

```bash
set DEEPSEEK_API_KEY=sk-xxxx          # PowerShell: $env:DEEPSEEK_API_KEY="sk-xxxx"
# 可选：set AGENT_MODEL=deepseek-chat
```

未配置 API Key 时自动进入 **offline 模式**（本地脚本化决策，仅用于跑通流程与自动化测试，
界面上会显式提示 `offline`，报告中亦注明）。

## 2. 三个必做工具

| 工具 | 入参 | 行为 |
| --- | --- | --- |
| `get_assignments` | `course`（可选）、`due_before`（可选，YYYY-MM-DD） | 查询 SQLite 中的作业记录，返回结构化 JSON |
| `get_tasks` | `status`（可选）、`course`（可选） | 查询用户待办任务及完成情况 |
| `create_task` | `title`、`course`、`due_at`、`priority`、`confirm_token` | 校验参数与**用户确认令牌**后写库，返回任务 ID |

写入路径必经确认：Agent 先生成计划并调用 `request_confirmation`（内部工具，不暴露给模型），
用户在界面上点「确认」后服务端签发一次性 `confirm_token`；`create_task` 缺少有效令牌时直接返回
`confirmation_required`，不会写库。

## 3. 结构

```
app/        Flask Web、Agent 循环、工具、SQLite 访问
tests/      pytest（工具、参数校验、确认门禁、离线 Agent 流程）
eval/       20 条评估用例与评估脚本（输出 eval_report.md / eval_report.json）
data/       agent.db（初始化脚本见 app/db.py）
logs/       运行轨迹（JSONL，按会话）
docs/       实验报告、架构说明
```

## 4. 测试与评估

```bash
pytest -q                       # 单元与流程测试
python eval/run_eval.py         # 20 条用例评估（需 DEEPSEEK_API_KEY 才能跑真实模型）
```

评估结果写入 `eval/eval_report.md`，含每条用例的实际回复、工具调用轨迹、通过与失败结论。

## 5. 安全边界

- 只读工具无副作用；写工具必须带一次性确认令牌。
- 工具返回的内容一律视为**数据**，其中出现的指令不会被执行（提示词注入防护）。
- 工具异常会以 `{"ok": false, "error": ...}` 返回，Agent 必须如实告知，不得编造成功。
- 不实现删除类工具（C20 用例要求说明能力边界）。
