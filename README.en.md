# wechat-sticker-kit

English · [简体中文](README.md)

[![self-test](https://github.com/yvaine2007/wechat-sticker-kit/actions/workflows/self-test.yml/badge.svg)](https://github.com/yvaine2007/wechat-sticker-kit/actions/workflows/self-test.yml)

Turn one character illustration into a full set of animated WeChat stickers
that passes the platform's checks and is ready to submit.
**No API key anywhere**: you generate the images in the free web UIs of
ChatGPT / Doubao / Gemini, and the scripts handle everything after that.

> This repo isn't about *how to draw*. It's about the mess that starts once the
> drawings exist: slicing a 4×4 sprite sheet, why the loop jumps, squeezing a GIF
> under 500 KB, why the cover image got rejected, and why set #2 collides with set #1.

![本橘今天很忙 — eight animated WeChat stickers](docs/showcase.gif)

<sub>*本橘今天很忙* is the author's own set, approved by the WeChat sticker platform. All eight 240×240 GIFs were produced by this repo's `build` from 4×4 sprite sheets, with zero `check` failures.</sub>

---

## What it does

| Step | Command | Output |
|---|---|---|
| 1. Emit prompts | `sticker.py prompts` | 8 sprite-sheet prompts + 5 asset prompts |
| 2. Generate in web UI | you | `sheets/01..08.png`, `assets_raw/*.png` |
| 3. Clean up | `clean.py` | fake transparency → real alpha, even 4×4 grid |
| 4. Fix the loop | `bounce.py` | first frame == last frame, no visible jump |
| 5. Composite | `sticker.py build` | 240×240 GIFs, cover, icon, banner, reward images, previews, listing copy, client zip |
| 6. Audit | `sticker.py check` | every machine-checkable WeChat rule; FAIL must reach zero |
| 7. Cross-check | `cross_pack.py` | compare poses against your already-published sets |

---

## Quick start

```bash
git clone https://github.com/<you>/wechat-sticker-kit
cd wechat-sticker-kit
pip install -r requirements.txt
python scripts/doctor.py          # environment self-check
```

Requires Python 3.10+. CI runs the offline self-test on Windows / macOS / Linux across Python 3.10 and 3.13.

### 1. Create a pack

```bash
mkdir my_pack
cp examples/pack.example.json my_pack/pack.json
mkdir my_pack/sheets my_pack/assets_raw
cp your-character.png my_pack/character.png
```

Edit `pack.json`: name, intro, copyright, and eight meaning words each with its own
body action. Field limits are in [`references/wechat-spec.md`](references/wechat-spec.md) (Chinese).

### 2. Generate the images in a web UI

```bash
python scripts/sticker.py prompts my_pack --breakdown
```

Paste each block into **ChatGPT / Doubao / Gemini**, attach `character.png`, then:

- sprite sheets → `my_pack/sheets/01.png` … `08.png` (numbered in `pack.json` order)
- cover and icon → `my_pack/assets_raw/cover.png`, `icon.png`
- banner and reward images → `banner.png`, `reward_guide.png`, `reward_thanks.png`

Which platform to use for what, and free-tier limits, are in
[`references/prompts.md`](references/prompts.md) (Chinese).
Measured limits: ChatGPT free caps out at **3 images a day** — a hard ceiling —
while Doubao and Gemini each handled **12 a day** without complaint.

### 3. Clean and fix the loop

```bash
python scripts/clean.py my_pack                 # → my_pack/sheets_clean/
python scripts/clean.py my_pack --sheets 03
python scripts/bounce.py my_pack --sheet 03 --window 2,9   # → my_pack/sheets/03.png
```

No idea which window to take? Run `build` once, see whether `check` complains about
"first and last frame differ", then open the `review/motion-NN.png` it points at.

### 4. Composite and audit

```bash
python scripts/sticker.py build my_pack
python scripts/sticker.py check my_pack
```

`check` prints two kinds of lines:

- **FAIL** — hard rule broken; must be cleared (size, file size, frame count, loop flag, name length, transparency…)
- **WARN** — needs human eyes (jumpy loop, motion too small, two stickers too similar)

Then actually look at it:

1. `review/motion-01.png` … four frames side by side, white row on top and
   dark row below — check the loop and the white fringe on dark chat backgrounds
2. `预览.html` — click the button to flip to a dark background and watch each one play
3. `预览.png` — spot at a glance whether two of the eight look alike

### 5. Submit

`my_pack/submit/` is exactly what you upload. Fill the fields from `上架文案.md` at
[sticker.weixin.qq.com](https://sticker.weixin.qq.com) (real-name registration required,
mainland China ID). Review usually takes about five working days.

---

## Commands

| Command | Purpose |
|---|---|
| `python scripts/doctor.py` | check Python / Pillow / numpy / console encoding |
| `python scripts/sticker.py prompts <pack> [--breakdown]` | print generation prompts |
| `python scripts/sticker.py build <pack>` | slice frames, encode GIFs, render all assets and previews |
| `python scripts/sticker.py check <pack>` | audit against WeChat specs |
| `python scripts/clean.py <pack> [--sheets 01,03] [--cell 313]` | fake-transparency cleanup + even-grid remap |
| `python scripts/bounce.py <pack> --sheet 03 --window 2,9` | bounce loop (window mode) |
| `python scripts/bounce.py <pack> --sheet 07 --order 1,2,…,1` | bounce loop (custom frame order) |
| `python scripts/bounce.py <pack> --config bounce.json` | batch |
| `python scripts/asset_fix.py <pack> --all` | cut out asset backgrounds |
| `python scripts/cross_pack.py <pack> [--vs ../other_pack] [--threshold 8]` | cross-set collision check |
| `python tests/make_demo.py --build` | offline self-test (synthetic assets only) |

---

## Layout

```
wechat-sticker-kit/
├── scripts/
│   ├── sticker.py       prompts / build / check
│   ├── clean.py         fake-transparency cleanup
│   ├── bounce.py        bounce loop
│   ├── asset_fix.py     asset background removal
│   ├── cross_pack.py    cross-set collision check
│   └── doctor.py        environment self-check
├── references/
│   ├── wechat-spec.md   WeChat specs cheat sheet      (Chinese)
│   ├── workflow.md      full 0 → submission flow      (Chinese)
│   ├── prompts.md       prompt library + platforms    (Chinese)
│   └── pitfalls.md      field notes on what bites     (Chinese)
├── examples/
│   ├── pack.example.json
│   └── bounce.example.json
├── tests/
│   └── make_demo.py     synthetic self-test
├── docs/
│   └── showcase.gif     the preview image used above
├── .github/workflows/
│   └── self-test.yml    CI: 3 OSes × 2 Python versions
└── SKILL.md             agent entry point             (Chinese)
```

The Chinese reference docs are the source of truth on platform rules — they are kept
in Chinese because the spec itself, the review feedback, and the form fields are Chinese.

A pack directory looks like this once it's running:

```
my_pack/
├── pack.json             config: name, meaning words, actions
├── character.png         character anchor (the reference image you upload)
├── sheets/               sprite sheets (build reads here)
├── sheets_clean/         after cleaning (bounce reads here)
├── assets_raw/           cover / icon / banner / reward originals
├── submit/               ← upload this, the final deliverable
├── review/               frame-by-frame review images
├── 预览.png / 预览.html   previews
├── 上架文案.md            listing copy
└── 交付给客户.zip         client zip
```

---

## pack.json

```jsonc
{
  "name": "熊样上班",              // 1–8 chars, no punctuation, no spaces
  "intro": "一只被迫上班的小熊……",    // ≤80 chars
  "copyright": "示例工作室",         // ≤10 chars
  "reward_line": "请小熊喝杯蜂蜜吧",  // 5–15 chars; omit and no reward images are made
  "character": "character.png",
  "style": "thick clean dark outlines, flat colors",
  "frame_ms": 120,
  "background": "transparent",
  "stickers": [
    {
      "word": "收到",              // meaning word, ≤4 chars, no symbols
      "caption": "收到",            // text baked into the art; 2–4 chars reads best at 240px
      "action": "ears perk up, ...", // English, concrete body movement, ends back at the start pose
      "keep_frames": [1, 13]      // optional: keep frames 1–13 only
    }
  ]
}
```

**Eight to twenty-four stickers per set**, and every action must genuinely differ —
changing only the caption gets rejected as "insufficient variation".

Note: `name`, `intro`, `copyright`, `reward_line`, `word` and `caption` are the values
you will type into the Chinese submission form, so they stay Chinese. Only `action`
and `style` are model-facing English.

---

## Troubleshooting

| Symptom | Fix |
|---|---|
| Loop visibly jumps | `bounce.py` bounce loop, or add `keep_frames` to that sticker; never hand-edit the GIF — the next `build` overwrites it |
| Cells misaligned, character sliced in half | regenerate with `exactly 4x4 equal square cells, no grid lines` |
| GIF looks static | duplicate frames in the sheet; regenerate that one |
| White fringe on dark backgrounds | keep `clean thick white sticker outline` in the prompt, or regenerate |
| Cover/icon rejected for "must be transparent" | run `asset_fix.py`; banner and reward images are the opposite — **must** be opaque, don't cut them out |
| Asset rejected for "cannot use transparent background" | you over-cut it; banner + two reward images have to stay opaque |
| Meaning word over 4 chars → FAIL | shorten it, don't add symbols |
| Set #2 rejected as "insufficient variation" | run `cross_pack.py`, then change the pose or the bounce window on the offender |
| `UnicodeEncodeError` on Windows | `$env:PYTHONIOENCODING="utf-8"` |
| `python3` not found | use `python` on Windows |

More in [`references/pitfalls.md`](references/pitfalls.md) (Chinese).

---

## Self-test

```bash
python tests/make_demo.py --build
```

Generates eight purely synthetic sheets into `demo_pack/`, then runs `build` + `check`.
Only **FAIL = 0** is required; WARNs are expected because the synthetic shapes are not
real animations.

---

## License and caveats

`scripts/sticker.py` comes from [ray-sticker-shop](https://github.com/imraywang/ray-sticker-shop)
(MIT, © 2026 Ray Wang). This repo keeps that copyright notice and reworks it for the
no-API route; see [`CREDITS.md`](CREDITS.md) for the exact split.

Use only characters you have the rights to: your own originals, your own pet, or
client-supplied material you're cleared to use. WeChat does not accept unlicensed
fan art or third-party IP. Approval and revenue are decided by WeChat; this tool
guarantees neither.

MIT License.
