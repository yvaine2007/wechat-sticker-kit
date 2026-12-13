#!/usr/bin/env python3
"""把 AI 出图的「假透明」变成真 alpha，并重排成等格 4×4 画布。

网页版 AI 常给出三种问题图：
  · 棋盘格假透明（导出成 JPG/PNG 但其实是灰白格子）
  · 纯白底（没有 alpha）
  · RGBA 但边缘带半透明灰点，触发「内容压到格子边」警告

本脚本统一处理，输出到 sheets_clean/NN.png，供 bounce.py 使用。

用法：
  python clean.py <pack_dir>                  # 处理 sheets/ 下全部
  python clean.py <pack_dir> --sheets 01,03   # 只处理指定几张
  python clean.py <pack_dir> --cell 313       # 自定义格宽（默认 313 → 1252²）
  python clean.py <pack_dir> --alpha-min 24   # 半透明阈值
"""
import argparse
import sys
from pathlib import Path

import numpy as np
from PIL import Image

GRID = 4


def checker_flood(rgb):
    """从图像四周向内洪水填充「低饱和中灰/近白」区域，识别棋盘格或白底。

    只从边缘出发，所以角色内部的眼白、牙齿不会被误伤。
    """
    a = rgb.astype(int)
    lum = a.mean(axis=2)
    mx = a.max(axis=2)
    mn = a.min(axis=2)
    checker = (mx - mn < 26) & (lum >= 145) & (lum <= 246)

    cleared = np.zeros_like(checker)
    cleared[0, :] = True
    cleared[-1, :] = True
    cleared[:, 0] = True
    cleared[:, -1] = True
    cleared &= checker

    for _ in range(800):
        grow = np.zeros_like(cleared)
        grow[1:, :] |= cleared[:-1, :]
        grow[:-1, :] |= cleared[1:, :]
        grow[:, 1:] |= cleared[:, :-1]
        grow[:, :-1] |= cleared[:, 1:]
        new = (grow & checker) | cleared
        if np.array_equal(new, cleared):
            break
        cleared = new

    # 背景与角色交界的一圈浅色毛边也清掉，避免白晕
    edge = np.zeros_like(cleared)
    edge[1:, :] |= cleared[:-1, :]
    edge[:-1, :] |= cleared[1:, :]
    edge[:, 1:] |= cleared[:, :-1]
    edge[:, :-1] |= cleared[:, 1:]
    fringe = edge & (mx - mn < 40) & (lum < 252)
    return cleared | fringe


def rebuild(im, cw, ch, cell):
    """把原图 4×4 重排到等格画布：保比例、居中、贴底。"""
    W = GRID * cell
    canvas = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    for r in range(GRID):
        for c in range(GRID):
            box = (
                int(round(c * cw)), int(round(r * ch)),
                int(round((c + 1) * cw)), int(round((r + 1) * ch)),
            )
            cellim = im.crop(box)
            s = min(cell / cellim.width, cell / cellim.height)
            nw, nh = int(cellim.width * s), int(cellim.height * s)
            if (nw, nh) != cellim.size:
                cellim = cellim.resize((nw, nh), Image.LANCZOS)
            x = c * cell + (cell - nw) // 2
            y = r * cell + (cell - nh)
            canvas.alpha_composite(cellim, (x, y))
    return canvas


def to_alpha(src, alpha_min):
    """统一转成 RGBA：已有 alpha 直接用，否则做棋盘格/白底洪水填充。"""
    if src.mode == "RGBA":
        return src.convert("RGBA")
    rgb = np.array(src.convert("RGB"))
    mask = checker_flood(rgb)
    rgba = np.dstack([rgb, np.where(mask, 0, 255)])
    return Image.fromarray(rgba.astype(np.uint8), "RGBA")


def process(src_path, dst_path, cell, alpha_min):
    src = Image.open(src_path)
    base = to_alpha(src, alpha_min)
    fixed = rebuild(base, src.width / GRID, src.height / GRID, cell)
    r, g, b, al = fixed.split()
    al = al.point(lambda v: 0 if v < alpha_min else v)
    fixed = Image.merge("RGBA", (r, g, b, al))
    dst_path.parent.mkdir(parents=True, exist_ok=True)
    fixed.save(dst_path)
    return src.size, src.mode, fixed.size


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("pack")
    ap.add_argument("--sheets", help="只处理这几张，如 01,03")
    ap.add_argument("--src", default="sheets")
    ap.add_argument("--out", default="sheets_clean")
    ap.add_argument("--cell", type=int, default=313, help="每格边长，默认 313（4×313=1252）")
    ap.add_argument("--alpha-min", type=int, default=24, help="小于该 alpha 值一律归零，默认 24")
    a = ap.parse_args()

    p = Path(a.pack)
    src_dir, out_dir = p / a.src, p / a.out
    if not src_dir.exists():
        sys.exit(f"找不到 {src_dir}")

    if a.sheets:
        targets = [x.strip().zfill(2) for x in a.sheets.split(",") if x.strip()]
    else:
        targets = sorted(f.stem for f in src_dir.glob("*.png"))

    done = 0
    for nn in targets:
        sp = src_dir / f"{nn}.png"
        if not sp.exists():
            print(f"{nn}: 缺 {sp}")
            continue
        size, mode, outsize = process(sp, out_dir / f"{nn}.png", a.cell, a.alpha_min)
        print(f"{nn} {size} {mode} -> {outsize} RGBA")
        done += 1
    print(f"完成 {done} 张 → {out_dir}")


if __name__ == "__main__":
    main()
