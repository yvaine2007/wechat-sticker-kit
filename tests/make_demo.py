#!/usr/bin/env python3
"""离线自测：生成一套纯合成的示例素材，跑通 build + check。

不依赖任何 AI 出图，用来验证脚本本身没坏、以及给 CI 用。

用法：
  python tests/make_demo.py                # 只造素材到 demo_pack/
  python tests/make_demo.py --build        # 造完直接跑 build + check
  python tests/make_demo.py --out D:/tmp/x --build
"""
import argparse
import json
import math
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw

GRID = 4
CELL = 120
SIZE = GRID * CELL

WORDS = ["收到", "不想上班", "摸鱼中", "干饭中", "困了", "在忙", "稍等", "下班了"]


C = (215, 150, 60, 255)


def draw_shape(d, kind, cx, cy, r):
    """按 kind 画一个以 (cx,cy) 为中心、半径 r 的对称形状。"""
    if kind == 1:
        d.rectangle([cx - r, cy - r, cx + r, cy + r], fill=C)
    elif kind == 2:
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=C)
        ri = int(r * 0.55)
        d.ellipse([cx - ri, cy - ri, cx + ri, cy + ri], fill=(0, 0, 0, 0))
    elif kind == 3:
        t = int(r * 0.35)
        d.rectangle([cx - r, cy - t, cx + r, cy + t], fill=C)
        d.rectangle([cx - t, cy - r, cx + t, cy + r], fill=C)
    elif kind == 4:
        w = max(4, int(r * 0.5))
        d.line([cx - r, cy - r, cx + r, cy + r], fill=C, width=w)
        d.line([cx - r, cy + r, cx + r, cy - r], fill=C, width=w)
    elif kind == 5:
        d.polygon([(cx, cy - r), (cx - r, cy + r), (cx + r, cy + r)], fill=C)
    elif kind == 6:
        b = (r * 2) // 3
        for a in range(3):
            for bb in range(3):
                if (a + bb) % 2 == 0:
                    d.rectangle([cx - r + a * b, cy - r + bb * b,
                                 cx - r + (a + 1) * b, cy - r + (bb + 1) * b], fill=C)
    elif kind == 7:
        w = max(3, (r * 2) // 9)
        for idx in range(3):
            x0 = cx - r + idx * 3 * w
            d.rectangle([x0, cy - r, x0 + w, cy + r], fill=C)
    else:
        w = max(3, (r * 2) // 9)
        for idx in range(3):
            y0 = cy - r + idx * 3 * w
            d.rectangle([cx - r, y0, cx + r, y0 + w], fill=C)


def make_sheet(path, i):
    """合成一张 4×4 精灵图：形状原地「呼吸」缩放，第 16 帧回到第 1 帧。

    注意：sticker.py 的智能切格会跟着内容质心挪裁切窗口，
    所以这里刻意用对称形状原地缩放，避免裁切窗口抖动。
    """
    im = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    kind = i
    for k in range(GRID * GRID):
        r0, c0 = divmod(k, GRID)
        cx, cy = c0 * CELL + CELL // 2, r0 * CELL + CELL // 2
        # 整数半径、每帧固定 3px：逐帧差均匀，首尾同帧
        r = 20 + 3 * k if k <= 7 else 41 - 3 * (k - 7)
        draw_shape(d, kind, cx, cy, r)
        # 每个格子右下角固定小方块，尺寸随张数变化
        d.rectangle([c0 * CELL + CELL - 22, r0 * CELL + CELL - 22,
                     c0 * CELL + CELL - 22 + 4 + i, r0 * CELL + CELL - 22 + 4 + i], fill=(25, 25, 25, 255))
    im.save(path)


def make_assets(raw):
    raw.mkdir(parents=True, exist_ok=True)

    cover = Image.new("RGBA", (1024, 1024), (0, 0, 0, 0))
    ImageDraw.Draw(cover).ellipse([212, 212, 812, 812], fill=(230, 160, 60, 255))
    cover.save(raw / "cover.png")

    icon = Image.new("RGBA", (1024, 1024), (0, 0, 0, 0))
    ImageDraw.Draw(icon).ellipse([262, 262, 762, 762], fill=(230, 160, 60, 255))
    icon.save(raw / "icon.png")

    banner = Image.new("RGB", (1504, 800), (30, 60, 120))
    d = ImageDraw.Draw(banner)
    d.ellipse([200, 150, 700, 650], fill=(240, 180, 70))
    d.rectangle([800, 300, 1300, 500], fill=(220, 90, 90))
    banner.save(raw / "banner.png")


def write_pack(pack_dir):
    stickers = []
    for w in WORDS:
        stickers.append({
            "word": w,
            "caption": w,
            "action": f"demo action for cell {w}",
        })
    pack = {
        "name": "熊样上班",
        "intro": "合成自测用：验证流水线能跑通，不是真表情包。",
        "copyright": "示例工作室",
        "reward_line": "",
        "character": "character.png",
        "style": "thick clean dark outlines, flat colors",
        "frame_ms": 120,
        "background": "transparent",
        "stickers": stickers,
    }
    (pack_dir / "pack.json").write_text(
        json.dumps(pack, ensure_ascii=False, indent=2), encoding="utf-8"
    )


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="demo_pack")
    ap.add_argument("--build", action="store_true")
    a = ap.parse_args()

    root = Path(__file__).resolve().parent.parent
    pack_dir = Path(a.out)
    sheets = pack_dir / "sheets"
    sheets.mkdir(parents=True, exist_ok=True)

    for i in range(1, len(WORDS) + 1):
        make_sheet(sheets / f"{i:02d}.png", i)
    make_assets(pack_dir / "assets_raw")
    write_pack(pack_dir)
    print(f"合成素材已生成：{pack_dir.resolve()}")

    if not a.build:
        print("提示：自测只要求 check 的 FAIL=0；合成素材出现 WARN 属正常，它不是真表情包。")
        return

    sticker = root / "scripts" / "sticker.py"
    for cmd in ("build", "check"):
        print(f"\n$ python scripts/sticker.py {cmd} {pack_dir}")
        r = subprocess.run([sys.executable, str(sticker), cmd, str(pack_dir)])
        if cmd == "check":
            sys.exit(r.returncode)


if __name__ == "__main__":
    main()
