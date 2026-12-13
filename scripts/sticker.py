#!/usr/bin/env python3
"""微信表情包流水线：精灵图 → 240×240 GIF → 投稿素材包。

免费网页版路线（不需要任何 API Key）：

  1. prompts  从 pack.json 生成提示词
  2. 到 ChatGPT / 豆包 / Gemini 网页版出图，放回 sheets/ 与 assets_raw/
  3. build    切帧、合 GIF、出封面图标横幅、生成预览与上架文案
  4. check    按微信表情开放平台规范体检

依赖 Python 3.10+ 和 Pillow。用法见 README.md。
"""
import argparse
import json
import re
import sys
import zipfile
from pathlib import Path

from PIL import Image, ImageChops, ImageOps, ImageStat

GRID = 4
GIF_SIZE = 240
MAX_GIF = 500 * 1024
BANNED = ["微信", "wechat", "腾讯", "官方", "认证", "正版"]


# ---------- 提示词 ----------

def _prompt_sheet(pack, s):
    style = pack.get("style", "").strip()
    caption = (s.get("caption") or "").strip()
    cap = (
        f'Add one big bold hand-lettered caption at the bottom of every cell, identical in every frame, reading exactly: "{caption}". '
        "Give the caption and the character a clean thick white sticker outline. No other text."
        if caption
        else "No text anywhere. Give the character a clean thick white sticker outline."
    )
    return (
        "Use the character in the input image exactly: same face, body shape, colors, clothing and line style. "
        + (f"Style notes: {style}. " if style else "")
        + "Draw a 4x4 animation sprite sheet of one short looping chat-sticker animation: 16 equal square cells, "
        "read left to right, top to bottom, each cell is the next frame. "
        "No grid lines, no borders, no cell numbers, fully transparent background. "
        "Same character size and same ground position in every cell, keep everything fully inside its cell with margin. "
        "Exaggerated, readable facial expression at small size. All shapes solid and crisp: no motion blur, no dust clouds, no semi-transparent effects. The last frame must flow smoothly back to the first. "
        f"Action: {s['action']}. {cap}"
    )


ASSET_PROMPTS = {
    "cover": (
        "1024x1024", "transparent",
        "Use the character in the input image exactly. Clean front-facing half-body portrait, centered, filling the frame, "
        "friendly expression, fully transparent background, no text, no white outline, no border.",
    ),
    "icon": (
        "1024x1024", "transparent",
        "Use the character in the input image exactly. Only the head, front-facing, centered, filling the frame, "
        "simple and bold so it reads at very small size, fully transparent background, no text, no white outline, no border.",
    ),
    "banner": (
        "1504x800", "opaque",
        "Use the character in the input image exactly. A rich, lively wide scene that tells a tiny story about this character, "
        "bright saturated colorful background (never white or near-white), absolutely no text, letters, logos or watermarks.",
    ),
    "reward_guide": (
        "1504x1120", "opaque",
        "Use the character in the input image exactly. The character cutely asks for a little tip, holding out both hands, "
        "bright saturated colorful background (never white or near-white), absolutely no text, letters, logos, QR codes or watermarks.",
    ),
    "reward_thanks": (
        "1024x1024", "opaque",
        "Use the character in the input image exactly. The character bows and blows hearts to say thank you, "
        "bright saturated colorful background (never white or near-white), absolutely no text, letters, logos, QR codes or watermarks.",
    ),
}

BREAKDOWN_HINT = "First describe your 16-frame action breakdown, then generate the image."


def load_pack(pack_dir):
    p = Path(pack_dir)
    path = p / "pack.json"
    if not path.exists():
        sys.exit(f"找不到 {path}，先按 examples/pack.example.json 写一份。")
    pack = json.loads(path.read_text(encoding="utf-8-sig"))
    return p, pack


def cmd_prompts(a):
    """打印提示词，复制到网页版出图。"""
    p, pack = load_pack(a.pack)
    tail = f"\n\n{BREAKDOWN_HINT}" if a.breakdown else ""
    for i, s in enumerate(pack["stickers"], 1):
        print(f"--- sheets/{i:02d}.png（上传角色图，要 1:1 透明底）---\n{_prompt_sheet(pack, s)}{tail}\n")
    for name, (size, _, prompt) in ASSET_PROMPTS.items():
        print(f"--- assets_raw/{name}.png（{size}）---\n{prompt}\n")


# ---------- 合成 ----------

def _slice(sheet_path):
    """智能切格：按连通块质心分配格子，而不是刚性网格裁切。

    出图时格子常常不齐、角色压线，刚性裁切会把内容切断。
    这里先找出所有连通块（alpha > 128），按质心归到 4×4 的某格，
    再把裁切窗口往质心方向挪一点，尽量保住完整角色。
    """
    from collections import deque

    s = Image.open(sheet_path).convert("RGBA")
    w, h = s.width, s.height
    cw, ch = w // GRID, h // GRID

    mask = s.getchannel("A").point(lambda a: 255 if a > 128 else 0)
    mw, mh = mask.size

    labels = [[0] * mw for _ in range(mh)]
    blobs = []
    label_id = 0

    for py in range(mh):
        for px in range(mw):
            if mask.getpixel((px, py)) == 255 and labels[py][px] == 0:
                label_id += 1
                queue = deque([(px, py)])
                pixels = []
                labels[py][px] = label_id
                while queue:
                    cx, cy = queue.popleft()
                    pixels.append((cx, cy))
                    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, 1), (1, -1), (-1, -1)):
                        nx, ny = cx + dx, cy + dy
                        if 0 <= nx < mw and 0 <= ny < mh and mask.getpixel((nx, ny)) == 255 and labels[ny][nx] == 0:
                            labels[ny][nx] = label_id
                            queue.append((nx, ny))
                if len(pixels) >= 20:  # 丢掉碎点
                    blobs.append(pixels)

    cells = [[] for _ in range(GRID * GRID)]
    for pixels in blobs:
        xs = [p[0] for p in pixels]
        ys = [p[1] for p in pixels]
        cx = sum(xs) / len(xs)
        cy = sum(ys) / len(ys)
        col = min(int(cx // cw), GRID - 1)
        row = min(int(cy // ch), GRID - 1)
        cells[row * GRID + col].append(pixels)

    frames = []
    border = 0
    for idx in range(GRID * GRID):
        row, col = divmod(idx, GRID)
        ideal_cx, ideal_cy = (col + 0.5) * cw, (row + 0.5) * ch

        if cells[idx]:
            all_px = [p for blob in cells[idx] for p in blob]
            blob_cx = sum(p[0] for p in all_px) / len(all_px)
            blob_cy = sum(p[1] for p in all_px) / len(all_px)
            dx = blob_cx - ideal_cx
            dy = blob_cy - ideal_cy
            left = max(0, min(col * cw + int(dx), w - cw))
            top = max(0, min(row * ch + int(dy), h - ch))
        else:
            left, top = col * cw, row * ch

        crop = s.crop((left, top, left + cw, top + ch))
        frames.append(crop.resize((GIF_SIZE, GIF_SIZE), Image.LANCZOS))

    # 连通块横跨超过 90% 格子 → 说明出图格子不齐，内容可能被切
    for blob in blobs:
        xs = [p[0] for p in blob]
        ys = [p[1] for p in blob]
        if max(xs) - min(xs) > cw * 0.9 or max(ys) - min(ys) > ch * 0.9:
            border = 10

    return frames, border


def _encode(frames, path, ms, colors, bg):
    """全局调色板编码：相邻帧复用像素，GIF 体积明显更小。"""
    flat = []
    for f in frames:
        base = Image.new("RGBA", f.size, "white")
        base.alpha_composite(f)
        flat.append(base.convert("RGB"))
    strip = Image.new("RGB", (GIF_SIZE * len(flat), GIF_SIZE))
    for i, f in enumerate(flat):
        strip.paste(f, (i * GIF_SIZE, 0))
    pal = strip.quantize(colors=colors - 1 if bg == "transparent" else colors, method=Image.MEDIANCUT, dither=Image.Dither.NONE)
    out = []
    for f, rgb in zip(frames, flat):
        q = rgb.quantize(palette=pal, dither=Image.Dither.NONE)
        if bg == "transparent":
            mask = f.getchannel("A").point(lambda a: 255 if a < 128 else 0)
            q.paste(colors - 1, (0, 0), mask)
        out.append(q)
    kw = {"save_all": True, "append_images": out[1:], "duration": ms, "loop": 0, "optimize": False}
    if bg == "transparent":
        kw.update(transparency=colors - 1, disposal=2)
    out[0].save(path, **kw)


def build_gif(sheet, path, ms, bg, keep=None):
    frames, border = _slice(sheet)
    if keep:  # 循环接不上时只留一段帧；写进 pack.json 才不会被下次 build 覆盖
        frames = frames[keep[0] - 1:keep[1]]
    for frs, dur in ((frames, ms), (frames[::2], ms * 2)):  # 压不下去再抽一半帧
        for colors in (128, 96, 64, 48):
            _encode(frs, path, dur, colors, bg)
            if path.stat().st_size <= MAX_GIF:
                return path.stat().st_size, colors, len(frs), border
    return path.stat().st_size, colors, len(frs), border


def _fit_png(src, size, dst, limit, keep_alpha):
    im = Image.open(src).convert("RGBA")
    if keep_alpha:
        bbox = im.getchannel("A").point(lambda a: 255 if a > 8 else 0).getbbox()
        if bbox:
            im = im.crop(bbox)
        side = max(im.size)
        square = Image.new("RGBA", (side, side), (0, 0, 0, 0))
        square.paste(im, ((side - im.width) // 2, (side - im.height) // 2))
        im = square.resize(size, Image.LANCZOS)
        im.save(dst, optimize=True)
    else:
        im = ImageOps.fit(im.convert("RGB"), size, Image.LANCZOS)
        im.save(dst, optimize=True)
        if dst.stat().st_size > limit:
            im.quantize(colors=200).save(dst, optimize=True)


def cmd_build(a):
    p, pack = load_pack(a.pack)
    sub = p / "submit"
    gifs = sub / "表情图"
    gifs.mkdir(parents=True, exist_ok=True)
    ms = pack.get("frame_ms", 120)
    bg = pack.get("background", "transparent")
    rows = []
    for i, s in enumerate(pack["stickers"], 1):
        sheet = p / "sheets" / f"{i:02d}.png"
        if not sheet.exists():
            print(f"缺 {sheet.name}，把图放进 sheets/ 再跑")
            continue
        size, colors, n, border = build_gif(sheet, gifs / f"{i:02d}.gif", ms, bg, s.get("keep_frames"))
        flag = "  ⚠ 内容压到格子边，重点看这张" if border > 8 else ""
        print(f"{i:02d} {s['word']}: {size // 1024}KB {n}帧 {colors}色{flag}")
        rows.append(gifs / f"{i:02d}.gif")

    raw = p / "assets_raw"
    specs = [
        ("cover", (240, 240), "封面图.png", 500, True),
        ("icon", (50, 50), "聊天面板图标.png", 100, True),
        ("banner", (750, 400), "详情页横幅.png", 500, False),
        ("reward_guide", (750, 560), "赞赏引导图.png", 500, False),
        ("reward_thanks", (750, 750), "赞赏致谢图.png", 500, False),
    ]
    for name, size, fn, kb, alpha in specs:
        if (raw / f"{name}.png").exists():
            _fit_png(raw / f"{name}.png", size, sub / fn, kb * 1024, alpha)

    _contact_sheet(rows, p / "预览.png")
    _preview_html(pack, p)
    _listing(pack, p)
    with zipfile.ZipFile(p / "交付给客户.zip", "w", zipfile.ZIP_STORED) as z:
        for g in rows:
            z.write(g, f"{pack['stickers'][int(g.stem) - 1]['word']}.gif")
    print("输出：", sub, "；预览.png / 预览.html / 上架文案.md / 交付给客户.zip")


def _contact_sheet(gifs, dst):
    if not gifs:
        return
    cols = min(4, len(gifs))
    rows = (len(gifs) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * GIF_SIZE, rows * GIF_SIZE), "#e9ecef")
    for i, g in enumerate(gifs):
        im = Image.open(g)
        im.seek(im.n_frames // 2)
        fr = im.convert("RGBA")
        sheet.paste(fr, ((i % cols) * GIF_SIZE, (i // cols) * GIF_SIZE), fr)
    sheet.save(dst)


def _preview_html(pack, p):
    cells = "".join(
        f'<figure><img src="submit/表情图/{i:02d}.gif"><figcaption>{s["word"]}</figcaption></figure>'
        for i, s in enumerate(pack["stickers"], 1)
    )
    (p / "预览.html").write_text(
        f"""<!doctype html><meta charset="utf-8"><title>{pack.get('name','表情包')}</title>
<style>body{{font:14px -apple-system,sans-serif;margin:24px;background:#ededed}}main{{display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:16px}}
figure{{margin:0;text-align:center}}img{{width:120px;height:120px;background:#fff;border-radius:8px}}
.dark img{{background:#191919}}button{{margin-bottom:16px}}</style>
<h2>{pack.get('name','')}</h2><button onclick="document.body.classList.toggle('dark')">切换深色聊天背景</button>
<main>{cells}</main>""",
        encoding="utf-8",
    )


def _listing(pack, p):
    lines = [
        f"# {pack.get('name','')} 上架文案\n",
        f"- 表情名称：{pack.get('name','')}",
        f"- 表情介绍：{pack.get('intro','')}",
        f"- 版权信息：{pack.get('copyright','')}",
        f"- 赞赏引导语：{pack.get('reward_line','')}\n",
        "| 序号 | 含义词 |",
        "|---|---|",
    ]
    lines += [f"| {i:02d} | {s['word']} |" for i, s in enumerate(pack["stickers"], 1)]
    (p / "上架文案.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


# ---------- 检查 ----------

def _dhash(im):
    g = im.convert("L").resize((9, 8), Image.LANCZOS)
    px = g.load()
    return sum(1 << (x + y * 8) for y in range(8) for x in range(8) if px[x, y] > px[x + 1, y])


def _flat_frame(im, n):
    im.seek(n)
    fr = im.convert("RGBA")
    base = Image.new("RGBA", fr.size, "white")
    base.alpha_composite(fr)
    return base.convert("RGB")


def _chars(s):
    return len(s)


def _motion_review(gif_path, pack_idx, out_dir):
    """每张表情出一张 4 帧并排目检图，并检测异常跳帧。

    输出 review/motion-NN.png：上排白底、下排黑底，
    方便人眼同时看循环连贯性和深色背景下的白边。
    """
    from statistics import median

    out_dir.mkdir(parents=True, exist_ok=True)
    im = Image.open(gif_path)
    n = im.n_frames
    if n < 2:
        return []

    frames = []
    for i in range(n):
        im.seek(i)
        fr = im.convert("RGBA")
        matte = Image.new("RGB", im.size, (255, 255, 255))
        matte.paste(fr, (0, 0), fr.getchannel("A"))
        frames.append(matte)

    changes = []
    for i, cur in enumerate(frames):
        prev = frames[i - 1]  # index 0 回绕到最后一帧，等于检查循环接缝
        diff = ImageChops.difference(cur, prev)
        changes.append(sum(ImageStat.Stat(diff).mean) / (3 * 255))

    typical = median(changes)
    glitch_frames = [i for i, c in enumerate(changes) if c > max(0.04, typical * 2.5)]

    indices = sorted({0, n // 4, n // 2, (3 * n) // 4})
    while len(indices) < 4:
        indices.append(indices[-1])
    cell = GIF_SIZE
    strip = Image.new("RGB", (cell * 4, cell * 2), "#606060")
    for i, frame_idx in enumerate(indices[:4]):
        im.seek(frame_idx)
        fr = im.convert("RGBA")
        for row, bg_color in enumerate([(255, 255, 255, 255), (40, 40, 40, 255)]):
            bg = Image.new("RGBA", (cell, cell), bg_color)
            bg.alpha_composite(fr.resize((cell, cell), Image.LANCZOS))
            strip.paste(bg.convert("RGB"), (i * cell, row * cell))

    if glitch_frames:
        from PIL import ImageDraw
        d = ImageDraw.Draw(strip)
        d.text((8, cell * 2 - 18), f"jump: {glitch_frames}", fill="#FF4040")
    strip.save(out_dir / f"motion-{pack_idx:02d}.png")
    return glitch_frames


def cmd_check(a):
    p, pack = load_pack(a.pack)
    sub = p / "submit"
    fails, warns = [], []
    F = fails.append
    W = warns.append

    name, intro, cr, line = pack.get("name", ""), pack.get("intro", ""), pack.get("copyright", ""), pack.get("reward_line", "")
    if not 1 <= _chars(name) <= 8 or re.search(r"[\s，。！？、,.!?]", name):
        F(f"表情名称要 1–8 字、无标点无空格：{name!r}")
    if _chars(intro) > 80:
        F(f"表情介绍超过 80 字：{_chars(intro)}")
    if _chars(cr) > 10:
        F(f"版权信息超过 10 字：{cr!r}")
    if line and not 5 <= _chars(line) <= 15:
        F(f"赞赏引导语要 5–15 字：{line!r}")
    for field, text in (("名称", name), ("介绍", intro), ("引导语", line)):
        for b in BANNED:
            if b.lower() in text.lower():
                F(f"{field}里有「{b}」，容易被驳回")

    stickers = pack["stickers"]
    if not 8 <= len(stickers) <= 24:
        F(f"一套要 8–24 张，现在 {len(stickers)} 张")
    words = [s["word"] for s in stickers]
    for w in words:
        if _chars(w) > 4 or re.search(r"[^\w]", w):
            F(f"含义词要 ≤4 字、不带符号：{w!r}")
    for w in {x for x in words if words.count(x) > 1}:
        F(f"含义词重复：{w}")
    for s in stickers:
        for b in BANNED:
            if b.lower() in (s.get("caption") or "").lower():
                F(f"配字里有「{b}」：{s['caption']}")

    hashes = []
    review_dir = p / "review"
    for i, s in enumerate(stickers, 1):
        g = sub / "表情图" / f"{i:02d}.gif"
        tag = f"{i:02d} {s['word']}"
        if not g.exists():
            F(f"{tag} 缺 GIF")
            continue
        im = Image.open(g)
        if im.size != (GIF_SIZE, GIF_SIZE):
            F(f"{tag} 尺寸 {im.size}")
        kb = g.stat().st_size / 1024
        if kb > 500:
            F(f"{tag} 体积 {kb:.0f}KB 超 500KB")
        if getattr(im, "n_frames", 1) < 2:
            F(f"{tag} 不是动图")
            continue
        if im.info.get("loop") != 0:
            F(f"{tag} 没设无限循环")
        n = im.n_frames
        first, mid = _flat_frame(im, 0), _flat_frame(im, n // 2)
        diff = ImageStat.Stat(ImageChops.difference(first, mid).convert("L")).mean[0]
        if diff < 1.0:
            W(f"{tag} 动作太小（帧差 {diff:.1f}），可能看着不动")
        last = _flat_frame(im, n - 1)
        if ImageStat.Stat(ImageChops.difference(first, last).convert("L")).mean[0] > 18:
            W(f"{tag} 首尾帧差别大，循环可能跳一下")
        glitches = _motion_review(g, i, review_dir)
        if glitches:
            W(f"{tag} 跳帧异常帧号 {glitches}（看 review/motion-{i:02d}.png）")
        hashes.append((tag, _dhash(mid)))

    for x in range(len(hashes)):
        for y in range(x + 1, len(hashes)):
            d = bin(hashes[x][1] ^ hashes[y][1]).count("1")
            if d < 6:
                W(f"{hashes[x][0]} 和 {hashes[y][0]} 太像（距离 {d}），官方要求差异足够")

    for fn, size, kb, alpha in (
        ("封面图.png", (240, 240), 500, True),
        ("聊天面板图标.png", (50, 50), 100, True),
        ("详情页横幅.png", (750, 400), 500, False),
    ):
        f = sub / fn
        if not f.exists():
            F(f"缺 {fn}")
            continue
        _check_img(f, fn, size, kb, alpha, F, W)
    for fn, size in (("赞赏引导图.png", (750, 560)), ("赞赏致谢图.png", (750, 750))):
        f = sub / fn
        if f.exists():
            _check_img(f, fn, size, 500, False, F, W)
        elif line:
            F(f"写了赞赏引导语但缺 {fn}")

    for x in warns:
        print("WARN", x)
    for x in fails:
        print("FAIL", x)
    print(f"结果：{len(fails)} 个必须改，{len(warns)} 个要人看。")
    if review_dir.exists() and any(review_dir.iterdir()):
        print("逐帧审查：打开 review/ 目录，每张 4 帧并排（上排白底、下排黑底），看循环是否连贯。")
    print("机器看不了的，交给人：配字有没有错别字、角色有没有变形、横幅有没有文字、权利是否清楚。")
    sys.exit(min(len(fails), 100))


def _check_img(f, fn, size, kb, alpha, F, W):
    im = Image.open(f)
    if im.size != size:
        F(f"{fn} 尺寸 {im.size}，要 {size}")
    if f.stat().st_size > kb * 1024:
        F(f"{fn} 超过 {kb}KB")
    rgba = im.convert("RGBA")
    lo = rgba.getchannel("A").getextrema()[0]
    if alpha and lo > 8:
        F(f"{fn} 要透明背景")
    if not alpha:
        if lo < 250:
            F(f"{fn} 不能用透明背景")
        if min(ImageStat.Stat(rgba.convert("RGB")).mean) > 235:
            W(f"{fn} 背景太接近白色")


# ---------- 入口 ----------

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)

    pr = sp.add_parser("prompts", help="打印出图提示词（免费网页版路线）")
    pr.add_argument("pack")
    pr.add_argument("--breakdown", action="store_true", help="额外加一句：先讲 16 帧计划再出图")
    pr.set_defaults(fn=cmd_prompts)

    for name, fn, h in (
        ("build", cmd_build, "切帧、合 GIF、出投稿包"),
        ("check", cmd_check, "按微信规范检查"),
    ):
        s = sp.add_parser(name, help=h)
        s.add_argument("pack")
        s.set_defaults(fn=fn)

    a = ap.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
