#!/usr/bin/env python3
"""跨套撞脸检查：本套的真实帧 vs 其他已发布套的中帧，找姿势重复。

为什么需要：含义词不重复 ≠ 姿势不重复。微信会判「表达差异不足」，
同一角色第二套开始尤其容易撞上一套的某个动作。

算法与 sticker.py check 相同：9×8 灰度相邻比较，汉明距离；
距离 < 阈值 = 真撞脸，必须改动作或换回弹窗口。

用法：
  # 自动扫描同级目录里其他套的成品 GIF
  python cross_pack.py <pack_dir>

  # 指定对比对象
  python cross_pack.py <pack_dir> --vs ../第二套_xxx ../第三套_yyy

  # 更严格 + 机器可读
  python cross_pack.py <pack_dir> --threshold 8 --json
"""
import argparse
import json
import sys
from pathlib import Path

from PIL import Image

GRID = 4
GIF_PATTERNS = ("submit/表情图/*.gif", "上架成品/表情图/*.gif")


def dhash(im):
    g = im.convert("L").resize((9, 8), Image.LANCZOS)
    px = g.load()
    return sum(1 << (x + y * 8) for y in range(8) for x in range(8) if px[x, y] > px[x + 1, y])


def flat(im, n):
    im.seek(n)
    fr = im.convert("RGBA")
    base = Image.new("RGBA", fr.size, "white")
    base.alpha_composite(fr)
    return base.convert("RGB")


def pack_tag(path):
    name = path.name
    return name[:12] if len(name) > 12 else name


def collect_mine(pack):
    """本套：优先回弹后的 sheets（全 16 格），退回 sheets_clean（前 8 格），再退成品 GIF 中帧。"""
    tag = pack_tag(pack)
    for sub, ncells in (("sheets", 16), ("sheets_clean", 8)):
        files = sorted((pack / sub).glob("*.png"))
        if not files:
            continue
        out = []
        for f in files:
            im = Image.open(f)
            w, h = im.width // GRID, im.height // GRID
            for idx in range(ncells):
                r, c = divmod(idx, GRID)
                cell = im.crop((c * w, r * h, (c + 1) * w, (r + 1) * h))
                base = Image.new("RGBA", cell.size, "white")
                base.alpha_composite(cell)
                out.append((f"{tag}-{f.stem}-{idx + 1:02d}", dhash(base.convert("RGB"))))
        return out, "sheets" if ncells == 16 else "sheets_clean"

    gifs = gifs_of(pack)
    if gifs:
        return [(f"{tag}-{f.stem}", dhash(flat(Image.open(f), Image.open(f).n_frames // 2))) for f in gifs], "gif"
    return [], "none"


def gifs_of(pack):
    for pat in GIF_PATTERNS:
        g = sorted(pack.glob(pat))
        if g:
            return g
    return []


def collect_other(pack):
    """其他套：只认成品 GIF 中帧（已上架的代表帧才是正当基准）。"""
    tag = pack_tag(pack)
    out = []
    for f in gifs_of(pack):
        im = Image.open(f)
        out.append((f"{tag}-{f.stem}", dhash(flat(im, im.n_frames // 2))))
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("pack")
    ap.add_argument("--vs", nargs="*", help="对比的目录；不给就扫同级里其他套")
    ap.add_argument("--threshold", type=int, default=6, help="小于该距离算撞脸，默认 6；8 更严格")
    ap.add_argument("--json", action="store_true", help="输出 JSON")
    a = ap.parse_args()

    pack = Path(a.pack)
    if not pack.exists():
        sys.exit(f"找不到 {pack}")

    mine, src_used = collect_mine(pack)
    if not mine:
        sys.exit("本套还没有 sheets / sheets_clean / 成品 GIF，先出图并 build")

    if a.vs:
        others_dirs = [Path(x) for x in a.vs]
    else:
        others_dirs = [d for d in pack.parent.iterdir()
                       if d.is_dir() and d != pack and gifs_of(d)]

    others = []
    base_report = []
    for d in others_dirs:
        h = collect_other(d)
        if h:
            base_report.append((d.name, len(h)))
            others += h

    risks = []
    for ta, ha in mine:
        for tb, hb in others:
            dist = bin(ha ^ hb).count("1")
            if dist < a.threshold:
                risks.append({"mine": ta, "other": tb, "distance": dist})

    if a.json:
        print(json.dumps({
            "pack": pack.name,
            "source": src_used,
            "mine": len(mine),
            "bases": [{"name": n, "frames": c} for n, c in base_report],
            "threshold": a.threshold,
            "risks": risks,
        }, ensure_ascii=False, indent=2))
    else:
        for n, c in base_report:
            print(f"对比基准：{n}（{c} 张中帧）")
        print(f"\n本套 {len(mine)} 张（取 {src_used}） vs 其他套 {len(others)} 张，阈值 {a.threshold}")
        if risks:
            for r in sorted(risks, key=lambda x: x["distance"]):
                print(f"  ⚠ 撞脸：本套 {r['mine']} ↔ {r['other']}，距离 {r['distance']}")
            print("结论：有跨套撞脸风险，改动作或换回弹窗口。")
        else:
            print("结论：无跨套撞脸风险（全部 ≥ 阈值）。")

    sys.exit(1 if risks else 0)


if __name__ == "__main__":
    main()
