#!/usr/bin/env python3
"""素材抠透：把网页版出的「假透明」素材图变成真 alpha PNG。

典型场景：豆包 / Gemini 给的封面或图标是 JPG，背景是双色棋盘格或纯白，
直接传到微信会被判「不能有背景」。本脚本从图像四周洪水填充背景，
再收缩毛边、清孤立碎点，输出同名 .png。

用法：
  python asset_fix.py <pack_dir> --all
  python asset_fix.py <pack_dir> cover icon
  python asset_fix.py <pack_dir> --all --threshold 120

注意：横幅 / 赞赏引导 / 赞赏致谢三张**要彩色不透明背景**，不要跑这个脚本。
"""
import argparse
import sys
from pathlib import Path

import numpy as np
from PIL import Image

EXTS = (".jpg", ".jpeg", ".png", ".webp")


def flood_background(rgb, lum_min):
    """从四边向内扩张低饱和背景（棋盘格/白底）。"""
    a = rgb.astype(int)
    lum = a.mean(axis=2)
    sat = a.max(axis=2) - a.min(axis=2)

    band = (sat < 26) & (lum >= lum_min)
    cleared = np.zeros_like(band)
    cleared[0, :] = True
    cleared[-1, :] = True
    cleared[:, 0] = True
    cleared[:, -1] = True
    cleared &= band

    for _ in range(1200):
        grow = np.zeros_like(cleared)
        grow[1:, :] |= cleared[:-1, :]
        grow[:-1, :] |= cleared[1:, :]
        grow[:, 1:] |= cleared[:, :-1]
        grow[:, :-1] |= cleared[:, 1:]
        new = grow & band
        if not new.any():
            break
        cleared = new | cleared
    return cleared, sat, lum


def shrink_edges(alpha, sat, lum, lum_min, rounds=12):
    """收缩 12 圈，吃掉背景与角色之间的浅色过渡带。"""
    solid = alpha  # True = 背景
    for _ in range(rounds):
        grow = np.zeros_like(solid)
        grow[1:, :] |= solid[:-1, :]
        grow[:-1, :] |= solid[1:, :]
        grow[:, 1:] |= solid[:, :-1]
        grow[:, :-1] |= solid[:, 1:]
        eat = grow & ~solid & (sat < 60) & (lum >= lum_min)
        solid = solid | eat
    return solid


def drop_specks(alpha, sat, lum, lum_min):
    """5×5 邻域里孤立的前景像素归零。"""
    p = np.pad((~alpha).astype(np.uint8), 2)
    nb = np.zeros(alpha.shape, dtype=np.uint8)
    for i in range(5):
        for j in range(5):
            nb += p[i:i + alpha.shape[0], j:j + alpha.shape[1]]
    return alpha | ((nb <= 4) & ~alpha & (sat < 60) & (lum >= lum_min))


def fix_one(src_path, dst_path, lum_min, alpha_min):
    src = Image.open(src_path)
    if src.mode == "RGBA":
        al = np.array(src.getchannel("A"))
        if (al < 200).mean() > 0.05:
            src.convert("RGBA").save(dst_path, optimize=True)
            return src.size, float((al < 200).mean()), "已是透明底，直接转换"

    rgb = np.array(src.convert("RGB"))
    cleared, sat, lum = flood_background(rgb, lum_min)
    cleared = shrink_edges(cleared, sat, lum, lum_min)
    cleared = drop_specks(cleared, sat, lum, lum_min)

    alpha = np.where(cleared, 0, 255).astype(np.uint8)
    im = Image.fromarray(np.dstack([rgb, alpha]), "RGBA")
    r, g, b, a = im.split()
    a = a.point(lambda v: 0 if v < alpha_min else v)
    im = Image.merge("RGBA", (r, g, b, a))
    im.save(dst_path, optimize=True)
    ratio = float((np.array(im)[:, :, 3] < 200).mean())
    return src.size, ratio, "抠透完成"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("pack")
    ap.add_argument("names", nargs="*", help="素材名，如 cover icon")
    ap.add_argument("--all", action="store_true", help="处理 assets_raw 下所有图片")
    ap.add_argument("--dir", default="assets_raw")
    ap.add_argument("--threshold", type=int, default=120, help="背景亮度下限，默认 120")
    ap.add_argument("--alpha-min", type=int, default=24, help="小于该 alpha 归零，默认 24")
    a = ap.parse_args()

    raw = Path(a.pack) / a.dir
    if not raw.exists():
        sys.exit(f"找不到 {raw}")

    if a.all:
        targets = [f for f in raw.iterdir() if f.suffix.lower() in EXTS and f.suffix.lower() != ".png"]
        targets += [f for f in raw.iterdir() if f.suffix.lower() == ".png" and f.is_file()]
    else:
        if not a.names:
            sys.exit("给素材名，或用 --all")
        targets = []
        for name in a.names:
            hit = next((raw / f"{name}{e}" for e in EXTS if (raw / f"{name}{e}").exists()), None)
            if hit is None:
                print(f"{name}: 在 {raw} 下没找到图片")
                continue
            targets.append(hit)

    done = 0
    for src in sorted(set(targets)):
        dst = raw / f"{src.stem}.png"
        size, ratio, note = fix_one(src, dst, a.threshold, a.alpha_min)
        print(f"{src.name}: {size} 透明占比 {ratio:.2f} — {note}")
        done += 1
    print(f"完成 {done} 张 → {raw}")


if __name__ == "__main__":
    main()
