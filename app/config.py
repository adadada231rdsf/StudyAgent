"""全局配置：路径、基准日期、模型接入方式。"""
from __future__ import annotations

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
LOG_DIR = ROOT / "logs"
DATA_DIR.mkdir(exist_ok=True)
LOG_DIR.mkdir(exist_ok=True)


def _load_dotenv(path: Path) -> None:
    """读取项目根目录的 .env（已被 .gitignore 排除），不覆盖已存在的环境变量。"""
    if not path.exists():
        return
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


_load_dotenv(ROOT / ".env")

# 附录 C.1 固定测试基准日；自然语言里的“下周”都相对它解释
BASELINE_DATE = os.getenv("AGENT_BASELINE_DATE", "2026-11-06")

DB_PATH = Path(os.getenv("AGENT_DB", str(DATA_DIR / "agent.db")))

MODEL = os.getenv("AGENT_MODEL", "deepseek-chat")
API_BASE = os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com")
API_KEY = os.getenv("DEEPSEEK_API_KEY", "").strip()

MAX_ROUNDS = int(os.getenv("AGENT_MAX_ROUNDS", "8"))

# 只有配置了 Key 才走真实模型；否则进入 offline 演示模式
OFFLINE = os.getenv("AGENT_OFFLINE", "").lower() in {"1", "true", "yes"} or not API_KEY

PRIORITIES = ("高", "中", "低")
TASK_STATUSES = ("待完成", "进行中", "已完成")
