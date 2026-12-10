# -*- coding: utf-8 -*-
"""录制 StudyAgent 浏览器窗口为逐帧 PNG（供 ffmpeg 合成演示视频）。

    python docs/record_demo.py <秒数> <输出目录> [窗口标题关键字]
"""
from __future__ import annotations

import ctypes
import sys
import time
from ctypes import wintypes
from pathlib import Path

from PIL import ImageGrab

user32 = ctypes.windll.user32
user32.SetProcessDPIAware()


def find_window(keyword: str):
    hits = []

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def cb(hwnd, _):
        length = user32.GetWindowTextLengthW(hwnd)
        if length:
            buf = ctypes.create_unicode_buffer(length + 1)
            user32.GetWindowTextW(hwnd, buf, length + 1)
            if keyword in buf.value and user32.IsWindowVisible(hwnd):
                hits.append((hwnd, buf.value))
        return True

    user32.EnumWindows(cb, 0)
    return hits[0] if hits else (None, None)


def rect_of(hwnd):
    class RECT(ctypes.Structure):
        _fields_ = [("left", ctypes.c_long), ("top", ctypes.c_long),
                    ("right", ctypes.c_long), ("bottom", ctypes.c_long)]
    r = RECT()
    user32.GetWindowRect(hwnd, ctypes.byref(r))
    return r.left, r.top, r.right, r.bottom


def main() -> None:
    seconds = float(sys.argv[1]) if len(sys.argv) > 1 else 45.0
    outdir = Path(sys.argv[2] if len(sys.argv) > 2 else "docs/frames")
    keyword = sys.argv[3] if len(sys.argv) > 3 else "StudyAgent"
    outdir.mkdir(parents=True, exist_ok=True)
    for old in outdir.glob("frame_*.png"):
        old.unlink()

    hwnd, title = find_window(keyword)
    if not hwnd:
        raise SystemExit(f"找不到包含 {keyword!r} 的窗口")
    print("window:", title, hex(hwnd))

    user32.ShowWindow(hwnd, 9)
    user32.SetForegroundWindow(hwnd)
    time.sleep(0.6)

    left, top, right, bottom = rect_of(hwnd)
    bbox = (left, top, right, bottom)
    print("bbox", bbox)

    fps = 8
    interval = 1.0 / fps
    start = time.time()
    idx = 0
    while time.time() - start < seconds:
        tick = time.time()
        idx += 1
        img = ImageGrab.grab(bbox=bbox, all_screens=True)
        img.save(outdir / f"frame_{idx:05d}.png")
        sleep = interval - (time.time() - tick)
        if sleep > 0:
            time.sleep(sleep)
    print(f"frames {idx} in {time.time() - start:.1f}s")


if __name__ == "__main__":
    main()
