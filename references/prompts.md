# 提示词库与平台分工

`sticker.py prompts` 会按 `pack.json` 自动拼好下面这些串。
这一页是它们拆开的样子，方便你手动改写或重抽。

---

## 1. 照片 → 角色锚图

上传 1–3 张清晰正面照，然后：

```text
Turn the subject of this photo into an original, heavily stylized cute cartoon sticker character:
{cute chibi, two-head-tall, thick clean dark outlines, flat soft colors}.
Keep the identifying features (hairstyle, glasses, markings, signature clothing or fur pattern).
It must clearly read as a drawing, never photorealistic. Front-facing full body, centered,
fully transparent background, no text, no border.
```

输出 1:1 透明底 PNG，存成 `character.png`。
**不满意就重抽**：这张是整套一致性的锚。

---

## 2. 精灵图（每张一段）

每张精灵图＝16 帧动画，所以动作描述要能拆成 16 个递进小步。

```text
Use the character in the input image exactly: same face, body shape, colors, clothing and line style.
Style notes: {style}.
Draw a 4x4 animation sprite sheet of one short looping chat-sticker animation:
16 equal square cells, read left to right, top to bottom, each cell is the next frame.
No grid lines, no borders, no cell numbers, fully transparent background.
Same character size and same ground position in every cell,
keep everything fully inside its cell with margin.
Exaggerated, readable facial expression at small size.
All shapes solid and crisp: no motion blur, no dust clouds, no semi-transparent effects.
The last frame must flow smoothly back to the first.
Action: {action}.
Add one big bold hand-lettered caption at the bottom of every cell,
identical in every frame, reading exactly: "{caption}".
Give the caption and the character a clean thick white sticker outline.
No other text.
```

末尾加一句（`--breakdown` 会自动加）：

```text
First describe your 16-frame action breakdown, then generate the image.
```

先让模型讲 16 帧计划，能明显减少「两格复制粘贴」。

---

## 3. 动作怎么写

差：

```text
happy and cute
```

好：

```text
ears perk up and eyes open bright, gives two crisp nods,
tail flicks once, returns to neutral standing
```

要点：

- 一句一个节拍，能数出 16 步
- 写**具体身体部位**：耳朵、前爪、尾巴、眼睛、重心
- 末尾写 `returns to neutral standing`，给循环留接口
- 同类动画**换姿势方向**（左/右/背对/蹲/趴），别只换表情

---

## 4. 常用重抽变体

出图不对时，不要只重抽，把问题写进提示词。

| 问题 | 追加句 |
|---|---|
| 配字乱码 / 抄进参考图标签 | 只传干净的 `character.png`，保留 `No other text.` |
| 只画了 8~12 格 | `16 equal square cells, precisely a 4x4 grid, read left to right top to bottom` |
| 两格一模一样 | `every cell must be a different pose, no duplicated frames` |
| 角色大小忽大忽小 | `identical character size and identical ground line in all 16 cells` |
| 压到格子边被切 | `keep the character fully inside its cell with at least 8% margin` |
| 循环接不上 | `the last frame must be nearly identical to the first frame` |
| 假笑画成咧嘴大笑 | `mouth must stay CLOSED every frame — a thin upward curve only; NO open mouth, NO teeth, NO tongue` |
| 出现惊悚/裂开画面 | `CRITICAL: head and body must stay COMPLETELY intact in every frame — no splitting, cracking, hollow eye sockets, skull, blood or horror elements` |
| 第二套动作和第一套撞 | `use a different body orientation from a front-facing standing pose — e.g. crouching, back turned, profile view` |
| 动作太小看着不动 | `exaggerate the motion: limbs move at least a third of the cell width` |

---

## 5. 配套素材（5 张）

```text
# cover  1024x1024 透明
Use the character in the input image exactly. Clean front-facing half-body portrait,
centered, filling the frame, friendly expression, fully transparent background,
no text, no white outline, no border.

# icon  1024x1024 透明
Use the character in the input image exactly. Only the head, front-facing, centered,
filling the frame, simple and bold so it reads at very small size,
fully transparent background, no text, no white outline, no border.

# banner  1504x800 不透明
Use the character in the input image exactly. A rich, lively wide scene that tells
a tiny story about this character, bright saturated colorful background
(never white or near-white), absolutely no text, letters, logos or watermarks.

# reward_guide  1504x1120 不透明
Use the character in the input image exactly. The character cutely asks for a little tip,
holding out both hands, bright saturated colorful background (never white or near-white),
absolutely no text, letters, logos, QR codes or watermarks.

# reward_thanks  1024x1024 不透明
Use the character in the input image exactly. The character bows and blows hearts to say
thank you, bright saturated colorful background (never white or near-white),
absolutely no text, letters, logos, QR codes or watermarks.
```

封面和图标**必须不同款**，否则会被判重复。可以让封面用全身动作、
图标只用头部。

---

## 6. 平台分工

| 出什么 | 首选 | 备选 | 备注 |
|---|---|---|---|
| 角色图、8 张精灵图 | ChatGPT（GPT Image） | Gemini | 角色一致性最好 |
| 封面 / 图标（要透明） | ChatGPT | Gemini | 单帧、要求透明 |
| 横幅 / 赞赏图（彩色不透明） | 豆包 | 千问 / Gemini | 额度宽松，别抠透 |

**免费额度（2026 年实测，会变）**：

| 平台 | 限制 |
|---|---|
| ChatGPT 免费版 | 约 3 张 4×4 精灵图 / 天，8 张要分 3 天 |
| 豆包免费版 | 较宽松，适合出素材 |
| Gemini / 千问 / 即梦 | 以当日实际为准 |

所以典型节奏：

- Day 1：ChatGPT 出 01–03 + 豆包出 cover/icon/banner
- Day 2：ChatGPT 出 04–06 + 豆包出 reward 两张
- Day 3：ChatGPT 出 07–08 + 补抽

**精灵图最好全部出自同一个平台**，换平台角色容易跑形。

---

## 7. 半透明假透明的兜底

豆包/即梦经常直出 JPG，背景是棋盘格或纯白：

```bash
python scripts/asset_fix.py my_pack cover icon     # 素材抠透
python scripts/clean.py my_pack                    # 精灵图清洗
```

横幅和两张赞赏图**不要**抠——它们要彩色不透明背景。
