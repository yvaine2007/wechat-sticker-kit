#!/usr/bin/env python3
"""回弹闭环：把 16 帧精灵图重排成「首尾同帧」的循环，消掉跳帧。

问题：AI 出图几乎从不兑现「最后一帧接回第一帧」，直接合 GIF 循环会跳一下。
做法（零额度修法）：取动作中段一段连续窗口 a..b → 倒放回弹 → 剩余格用起帧定格。
结果首尾差严格为 0，动作看起来是「去-回-停」的自然呼吸。

用法：
  # 窗口模式：取第 2..9 帧
  python bounce.py <pack_dir> --sheet 03 --window 2,9

  # 定制顺序（16 个 1-based 帧号，首尾必须相同）
  python bounce.py <pack_dir> --sheet 07 --order 1,2,3,4,7,8,11,12,11,8,7,4,3,2,1,1

  # 批量：bounce.json 里写 {"01": [2,9], "07": [1,2,...]}
  python bounce.py <pack_dir> --config bounce.json

  # 只看会生成什么，不写文件
  python bounce.py <pack_dir> --sheet 03 --window 2,9 --dry-run

输入默认 sheets_clean/，输出默认 sheets/（build 读的就是这里）。
"""
import argparse
import json
import sys
from pathlib import Path

from PIL import Image

GRID = 4


def cells_of(src_path):
    src = Image.open(src_path)
    w, h = src.width // GRID, src.height // GRID
    return [src.crop((c * w, r * h, (c + 1) * w, (r + 1) * h))
            for r in range(GRID) for c in range(GRID)]


def compose(cells, order, cell):
    """按 1-based 帧号顺序铺成 4×4 画布：保比例、水平居中、贴底。"""
    canvas = Image.new("RGBA", (GRID * cell, GRID * cell), (0, 0, 0, 0))
    for idx, f in enumerate(order):
        c = cells[f - 1]
        s = min(cell / c.width, cell / c.height)
        nw, nh = int(c.width * s), int(c.height * s)
        if (nw, nh) != c.size:
            c = c.resize((nw, nh), Image.LANCZOS)
        x = (idx % GRID) * cell + (cell - nw) // 2
        y = (idx // GRID) * cell + (cell - nh)
        canvas.alpha_composite(c, (x, y))
    return canvas


def window_order(a, b):
    """a..b 正放，再 b-1..a+1 倒放，剩余格用起帧 a 定格。"""
    if not (1 <= a < b <= GRID * GRID):
        sys.exit(f"窗口非法：{a},{b}（要 1 ≤ a < b ≤ 16）")
    if b - a > 8:
        sys.exit(f"窗口跨度太大：{a}..{b}，回弹需要 b-a ≤ 8")
    order = list(range(a, b + 1)) + list(range(b - 1, a, -1))
    order += [a] * (GRID * GRID - len(order))
    return order


def parse_order(text):
    nums = [int(x) for x in text.replace(" ", "").split(",") if x]
    if len(nums) != GRID * GRID:
        sys.exit(f"--order 需要 {GRID * GRID} 个帧号，现在是 {len(nums)} 个")
    if not all(1 <= n <= GRID * GRID for n in nums):
        sys.exit("--order 帧号要在 1..16")
    if nums[0] != nums[-1]:
        sys.exit(f"--order 首尾帧必须相同（现在 {nums[0]} vs {nums[-1]}），否则循环会跳")
    return nums


def run(pack, nn, order, cell, dry_run):
    src = pack / "sheets_clean" / f"{nn}.png"
    if not src.exists():
        print(f"{nn}: 缺 {src}，先跑 clean.py")
        return False
    if dry_run:
        print(f"{nn}: 顺序 {order}")
        return True
    out = pack / "sheets" / f"{nn}.png"
    out.parent.mkdir(parents=True, exist_ok=True)
    compose(cells_of(src), order, cell).save(out)
    print(f"{nn}: -> {out}（首尾同为第 {order[0]} 帧）")
    return True


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("pack")
    ap.add_argument("--sheet", help="要处理的编号，如 03；配合 --window 或 --order")
    ap.add_argument("--window", help="连续窗口 a,b，如 2,9")
    ap.add_argument("--order", help="16 个 1-based 帧号，首尾相同")
    ap.add_argument("--config", help="JSON：{\"01\": [2,9], \"07\": [16 个帧号]}")
    ap.add_argument("--src", default="sheets_clean")
    ap.add_argument("--dst", default="sheets")
    ap.add_argument("--cell", type=int, default=313, help="每格边长，默认 313")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()

    pack = Path(a.pack)
    jobs = []

    if a.config:
        cfg = json.loads(Path(a.config).read_text(encoding="utf-8-sig"))
        for k, v in cfg.items():
            if str(k).startswith("_"):  # 文档键，跳过
                continue
            v = [int(x) for x in v] if isinstance(v, list) else v
            if isinstance(v, list) and len(v) == 2:
                jobs.append((str(k).zfill(2), window_order(v[0], v[1])))
            elif isinstance(v, list) and len(v) == GRID * GRID:
                jobs.append((str(k).zfill(2), parse_order(",".join(map(str, v)))))
            elif isinstance(v, str) and "," in v and len(v.split(",")) == 2:
                x, y = [int(t) for t in v.split(",")]
                jobs.append((str(k).zfill(2), window_order(x, y)))
            else:
                sys.exit(f"bounce.json 里 {k} 的写法看不懂：{v!r}")

    if a.sheet:
        nn = str(a.sheet).zfill(2)
        if a.order:
            jobs.append((nn, parse_order(a.order)))
        elif a.window:
            x, y = [int(t) for t in a.window.split(",")]
            jobs.append((nn, window_order(x, y)))
        else:
            sys.exit("给了 --sheet 就要配 --window 或 --order")

    if not jobs:
        sys.exit("没有任务：用 --sheet 配 --window/--order，或用 --config")

    ok = 0
    for nn, order in jobs:
        src = pack / a.src / f"{nn}.png"
        if not src.exists():
            print(f"{nn}: 缺 {src}，先跑 clean.py")
            continue
        if a.dry_run:
            print(f"{nn}: {order}")
            ok += 1
            continue
        out = pack / a.dst / f"{nn}.png"
        out.parent.mkdir(parents=True, exist_ok=True)
        compose(cells_of(src), order, a.cell).save(out)
        print(f"{nn}: -> {out}（首尾同为第 {order[0]} 帧）")
        ok += 1

    print(f"完成 {ok}/{len(jobs)} 张")
    sys.exit(0 if ok == len(jobs) else 1)


if __name__ == "__main__":
    main()
