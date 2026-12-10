# -*- coding: utf-8 -*-
"""把录制的逐帧图片合成演示视频（去重 + 章节字幕 + 片头片尾）。

    python docs/build_video.py
"""
from __future__ import annotations

import subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
FRAME_DIRS = [ROOT / "docs" / "frames", ROOT / "docs" / "frames2"]
OUT = ROOT / "docs" / "242806010116宋逸轩_软件演示.mp4"
FFMPEG = None

W = 1200
FPS = 8
FONT = "C:/Windows/Fonts/msyh.ttc"


def ffmpeg_exe() -> str:
    global FFMPEG
    if FFMPEG:
        return FFMPEG
    import imageio_ffmpeg
    FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
    return FFMPEG


def load_frames() -> list[Image.Image]:
    frames: list[Image.Image] = []
    for d in FRAME_DIRS:
        for p in sorted(d.glob("frame_*.png")):
            try:
                frames.append(Image.open(p).convert("RGB"))
            except Exception:
                pass
    return frames


def dedupe(frames: list[Image.Image], threshold: float = 3.0, max_static: int = 6) -> list[Image.Image]:
    kept: list[Image.Image] = []
    last_small = None
    static_run = 0
    for img in frames:
        small = img.resize((160, 100))
        if last_small is None:
            kept.append(img)
            last_small = small
            continue
        diff = sum(abs(a - b) for a, b in zip(small.tobytes(), last_small.tobytes()))
        diff /= (160 * 100 * 3)
        if diff > threshold:
            kept.append(img)
            last_small = small
            static_run = 0
        else:
            static_run += 1
            if static_run >= max_static:
                kept.append(img)
                last_small = small
                static_run = 0
    return kept


def fit(img: Image.Image) -> Image.Image:
    ratio = W / img.width
    return img.resize((W, int(img.height * ratio)), Image.LANCZOS)


def caption(img: Image.Image, text: str) -> Image.Image:
    canvas = img.copy()
    draw = ImageDraw.Draw(canvas, "RGBA")
    h = canvas.height
    draw.rectangle([0, h - 54, canvas.width, h], fill=(15, 23, 42, 205))
    font = ImageFont.truetype(FONT, 26)
    draw.text((28, h - 44), text, font=font, fill=(255, 255, 255))
    return canvas


def title_card(title: str, sub: str, foot: str) -> Image.Image:
    img = Image.new("RGB", (W, 750), "#ffffff")
    draw = ImageDraw.Draw(img)
    draw.rectangle([0, 0, 14, img.height], fill="#2563eb")
    draw.text((70, 190), title, font=ImageFont.truetype(FONT, 76), fill="#0f172a")
    draw.text((70, 300), sub, font=ImageFont.truetype(FONT, 34), fill="#475569")
    draw.text((70, 420), foot, font=ImageFont.truetype(FONT, 24), fill="#64748b")
    return img


def main() -> None:
    frames = dedupe(load_frames())
    print("kept frames:", len(frames))

    head = title_card("StudyAgent 演示",
                      "基于 LLM 与工具调用的学习助理 · 实验三",
                      "查询作业 → 生成计划 → 用户确认 → 写入 SQLite")
    seq: list[Image.Image] = [fit(head)] * (FPS * 3)

    n = len(frames)
    for i, img in enumerate(frames):
        p = i / max(n - 1, 1)
        if p < 0.34:
            text = "① 自然语言提问：模型调用 get_assignments 查询真实作业"
        elif p < 0.72:
            text = "② 查重与计划：get_tasks 检查重复，再提出待创建清单"
        else:
            text = "③ 用户确认：服务端签发一次性令牌后才调用 create_task 写库"
        seq.append(caption(fit(img), text))

    created = ROOT / "docs" / "ui_created2.png"
    if created.exists():
        end = fit(Image.open(created).convert("RGB"))
        end = caption(end, "④ 写入成功：返回真实任务 ID，记录写入 tool_log")
        seq += [end] * (FPS * 4)

    # 输出 rawvideo 给 ffmpeg
    w, h = seq[0].size
    h -= h % 2
    w -= w % 2
    proc = subprocess.Popen([
        ffmpeg_exe(), "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
        "-s", f"{w}x{h}", "-r", str(FPS), "-i", "-",
        "-an", "-c:v", "libx264", "-preset", "medium", "-crf", "23",
        "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(OUT),
    ], stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    assert proc.stdin
    for img in seq:
        if img.size != (w, h):
            img = img.resize((w, h), Image.LANCZOS)
        proc.stdin.write(img.tobytes())
    proc.stdin.close()
    proc.wait()
    print("saved", OUT, round(OUT.stat().st_size / 1024 / 1024, 1), "MB", len(seq) / FPS, "s")


if __name__ == "__main__":
    main()
