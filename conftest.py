import os
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

os.environ.setdefault("AGENT_DB", str(ROOT / "tests" / "_agent_test.db"))
os.environ.setdefault("AGENT_OFFLINE", "1")
