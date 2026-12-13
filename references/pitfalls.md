# 踩坑记录

> 这些都是真做过几套之后攒下来的，按「痛感」排序。
> 新开一套前读一遍，能省掉大量重抽额度。

---

## 1. 循环跳帧（最大的坑）

**症状**：`check` 报 `WARN 首尾帧差别大，循环可能跳一下`；播放时能看到一下抽搐。

**原因**：提示词里写了 `The last frame must flow smoothly back to the first`，
但模型几乎从不兑现 —— 它画的是「一段动作」，不是「一个循环」。

**零额度修法：回弹闭环**

```bash
python scripts/bounce.py my_pack --sheet 03 --window 2,9
```

原理：取动作中段 `a..b` 正放 → `b-1..a+1` 倒放 → 剩余格全用起帧 `a` 定格。
首尾严格同帧，画面变成「去 → 回 → 停」的自然呼吸。

三个细节，错了就白干：

1. **窗口跨度要 ≤8**，否则塞不满 16 格。
2. **剩余格一定用起帧填**，用止帧填会中途跳一下，而且终点仍不对。
3. **画布宽度必须恰好 4×每格宽**。多 1–2px 就会切格错位，帧混进邻格
   （`bounce.py` 已经保证这点，自己改脚本时别破坏）。

重构之前先把原始 sheet 备份进 `sheets_orig/`，方便换窗口再试。

**别直接改 GIF**：下次 `build` 会覆盖，问题又回来。

---

## 2. 撞脸（套内、套间都要防）

**症状**：微信判「表达差异不足」，或你自己看预览觉得「这两张一模一样」。

`check` 用**中间帧** dHash 距离判断，< 6 就 WARN。

**套内撞脸的真正原因不是词重复，而是动作重复。**
回弹窗口只留「动作最深的那一段」时，两张不同含义词会落到同一个姿势上：

- 「晚安」只留团睡段 → 和「熬夜」撞
- 解法：换成有叙事的窗口，比如「打哈欠 → 扑倒」，窗口 `[1,8]`

**第二套起还要防跨套**：

```bash
python scripts/cross_pack.py my_pack --threshold 8
```

- 上一套「困了」如果是团成一团，这一套就别只画团球，保留打盹前置动作
- 上一套「等一下」是挥爪，这一套就改成亮掌不挥
- 判据：`<6` 必须改，`6–7` 留意，`≥8` 安全

改不动动作时，改回弹窗口是成本最低的办法。

---

## 3. 透明底毛刺 / 「内容压到格子边」

**症状**：`build` 打出 `⚠ 内容压到格子边，重点看这张`；
深色聊天背景下一圈灰白噪点。

**原因**：ChatGPT 给的「透明底」其实带半透明灰点，alpha 在 0–40 之间飘。

**修法**：对每张 sheet 做 alpha 阈值清理，出图后立刻做，再进 build。

```bash
python scripts/clean.py my_pack
```

内部就是把 `alpha < 24` 一律归零（`--alpha-min` 可调）。

真·构图太满（角色真的压线）时，只能重抽，提示词加：

```text
keep the character fully inside its cell with at least 8% margin
```

---

## 4. 假透明：棋盘格 / 纯白底

**症状**：封面或图标传上去被判「不能有背景」；
或者 `check` 报 `要透明背景`。

**原因**：豆包、即梦、Gemini 经常直出 JPG，
所谓「透明」其实是画上去的灰白棋盘格或纯白。

**修法**：

```bash
python scripts/asset_fix.py my_pack cover icon
```

从图像四边向内洪水填充低饱和背景（所以角色内部的眼白、牙齿不会被误伤），
再收缩毛边、清孤立碎点。

> ⚠ **横幅 / 赞赏引导图 / 赞赏致谢图不要抠。** 这三张要求彩色不透明背景。
> 抠透了反而 FAIL。提示词里已经写了 `bright saturated colorful background (never white or near-white)`。

---

## 5. 封面和图标用同一张

**症状**：被判「封面图与聊天面板图标重复」。

**原因**：图省事把封面缩成 50×50 当图标。

**修法**：分开出。

- 封面：半身像 / 有动作，240×240 下好看
- 图标：只要头部，50×50 下还认得出

提示词见 `prompts.md`，两段本来就不一样。

---

## 6. 「裂开了」这类词会被拒

**症状**：整套被打回，理由含「画面不适」或「含恐怖元素」。

**原因**：含义词「裂开了」会诱导模型画**头裂开 + 空洞眼窝**。这是审核红线。

**修法**：

- 换词：「破防了」「崩溃了」
- 换画面：哭崩、蹲下抱头，但**头身始终完整**
- 提示词里明确写：

```text
CRITICAL: head and body must stay COMPLETELY intact in every frame —
no splitting, cracking, hollow eye sockets, skull, blood or horror elements.
```

同类要注意的还有：尖牙、骷髅、僵尸感、血腥。可爱风角色也会被模型「加戏」。

---

## 7. 只出了 8~12 格 / 两格复制粘贴

**症状**：切出来有空格、或者 GIF 看着不动。

**修法**：

- 提示词重申 `16 equal square cells, precisely a 4x4 grid, read left to right top to bottom`
- 加 `--breakdown`，让模型先讲 16 帧计划再出图
- 加 `every cell must be a different pose, no duplicated frames`
- 还是不行就重抽 —— 不要拿 12 格的图硬凑

「看着不动」也可能是动作幅度太小：

```text
exaggerate the motion: limbs move at least a third of the cell width
```

---

## 8. 角色在 16 格里大小忽大忽小

**症状**：GIF 播放时角色像在「呼吸缩放」，很廉价。

**修法**：提示词加

```text
identical character size and identical ground line in all 16 cells
```

`clean.py` 会把每格**水平居中、贴底**，能修掉一部分，
但每格画的比例本来就不同时修不回来，只能重抽。

---

## 9. 配字乱码 / 抄进参考图的水印

**症状**：格子里多了奇怪的英文标签、网址、或参考图上的字。

**原因**：上传的角色参考图本身带文字/水印/标签，模型照抄了。

**修法**：

- 只传**干净**的 `character.png`（透明底、无字、无边框、无水印）
- 保留提示词里的 `No other text.`
- 配字写进 `caption` 字段，让提示词自己带；不要让模型「自由发挥写标语」

配字 2–4 字最清楚，字多了 240px 下糊成一团。

---

## 10. 文件名用错了

**症状**：`build` 说「缺 03.png」。

**原因**：把文件存成了 `摸鱼中.png`。

**规则**：`sheets/01.png` … `08.png`，编号对应 `pack.json` 里 `stickers` 的顺序。
含义词只写在 json 里。

---

## 11. Windows 环境

| 症状 | 修法 |
|---|---|
| 控制台中文报 `UnicodeEncodeError` | `$env:PYTHONIOENCODING="utf-8"` |
| `python3` 不认 | Windows 用 `python` |
| 读 json 报编码错 | 存成 UTF-8；脚本按 `utf-8-sig` 读，带 BOM 也行 |

---

## 12. 节奏：别攒到最后才 check

出满一批（比如 3 张）就先 `build` + `check` 一次。原因：

- 早期发现「切格错位」「角色跑形」，能少浪费后面几天的额度
- WARN 是逐张的，越早修越省事
- 到 8 张齐了再一次性 `check`，一次冒出 20 条问题会很难定位

**交付判定**：`FAIL = 0`，WARN 逐条确认过，`review/` 和 `预览.html` 都人眼看过，
再去投稿。审核一般 5 个工作日。
