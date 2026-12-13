# 从 0 到投稿：完整流程

> 目标：一张角色图 → 8 张 240×240 透明底 GIF + 4 张配套图 → 通过 `check` → 投稿。
> 全程零 API，出图在网页版手动完成。

---

## 0. 环境

```bash
pip install -r requirements.txt   # Pillow + numpy
python scripts/doctor.py
```

Windows 控制台中文乱码时：

```powershell
$env:PYTHONIOENCODING="utf-8"
```

---

## 1. 确权（不可跳过）

可用：自己的原创角色、自家宠物、客户授权素材、本人或已同意的成年人（做成明显卡通）。
不可用：明星、动漫游戏角色、网络二创、他人画作、未成年人投稿。

---

## 2. 角色锚图 `character.png`

- 1:1 正方形、正面全身、居中
- 透明背景、无文字、无边框、无水印
- 风格统一（`pack.json` 的 `style` 要和它对得上）

只有照片时，用网页版转卡通（提示词见 `prompts.md`），**让用户确认**再往下走。

---

## 3. 项目骨架

```bash
mkdir my_pack
cp examples/pack.example.json my_pack/pack.json
mkdir my_pack/sheets my_pack/assets_raw
cp character.png my_pack/character.png
```

---

## 4. 写 `pack.json`

8 个含义词，每个绑一个**不同的身体动作**。

- 含义词 ≤4 字、不带符号、互不重复
- 配字 2–4 字最清楚
- 动作英文描述：一句一个节拍，最后回到起始姿势
- 跨套做第二套时，先列出上一套的 8 个词和动作，主动避开

写完先给用户过一遍词表。

---

## 5. 出提示词

```bash
python scripts/sticker.py prompts my_pack --breakdown
```

`--breakdown` 会追加一句「先讲 16 帧计划再出图」——实测能显著减少
「两格复制粘贴」的问题。

**逐张验收**（这一步只能人看）：

1. 放大 100% 数格子：真 4×4 = 16 格
2. 每格动作**真的不一样**
3. 角色没有大小忽变、没有压到格子边
4. 配字没有错别字

不合格就重抽那一张，不要凑合。

---

## 6. 清洗

```bash
python scripts/clean.py my_pack                # 全部
python scripts/clean.py my_pack --sheets 03    # 单张
```

处理三件事：

- 棋盘格假透明 → 真 alpha（从四边洪水填充，不动眼白牙齿）
- 纯白底 → 真 alpha
- 4×4 重排到等格画布（默认 313×4 = 1252²），消除格子不齐

输出到 `sheets_clean/`。

---

## 7. 回弹闭环（修循环跳帧）

```bash
python scripts/bounce.py my_pack --sheet 03 --window 2,9
```

原理：取动作中段 `a..b` → 倒放回弹 → 剩余格用起帧定格 → 首尾严格同帧。

- 跨度限制 `b - a ≤ 8`
- 想看会生成什么顺序：加 `--dry-run`
- 一次改多张：写 `bounce.json`

```json
{ "01": [2, 9], "03": [3, 11], "07": [1, 2, 3, 4, 7, 8, 11, 12, 11, 8, 7, 4, 3, 2, 1, 1] }
```

模板见 `examples/bounce.example.json`（带说明，`_` 开头的键会被跳过）。

```bash
python scripts/bounce.py my_pack --config bounce.json
```

自定义顺序要求：16 个 1-based 帧号，`首 == 尾`。

> 只想截断、不做回弹时，也可以在 `pack.json` 里给该张加 `"keep_frames": [1, 13]`。
> 但 `keep_frames` 不保证首尾同帧，回弹才保证。

---

## 8. 合成

```bash
python scripts/sticker.py build my_pack
```

产出：

- `submit/表情图/01..08.gif`（240×240、≤500KB、透明、无限循环）
- `submit/封面图.png`、`聊天面板图标.png`、`详情页横幅.png`、`赞赏*.png`
- `预览.png`、`预览.html`、`上架文案.md`、`交付给客户.zip`

看到 `⚠ 内容压到格子边` 就打开那张原图看看，可能构图太满。

---

## 9. 体检

```bash
python scripts/sticker.py check my_pack
```

- **FAIL**：必须清零
- **WARN**：逐条看

常见 WARN 处理：

| WARN | 处理 |
|---|---|
| 首尾帧差别大 | `bounce.py` 回弹；或换窗口 |
| 动作太小 | 16 帧里有重复帧，重抽 |
| 两张太像 | 换动作，或换回弹窗口（只留动作最深段容易撞） |
| 跳帧异常帧号 | 打开 `review/motion-NN.png` 看那几帧 |

---

## 10. 跨套查重（第二套起必做）

```bash
python scripts/cross_pack.py my_pack --threshold 8
```

和已上架的其他套比中帧 dHash 距离：

- `< 6` 真撞脸，必须改
- `6–7` 留意
- `≥ 8` 安全

不加 `--vs` 时自动扫同级目录里带 `submit/表情图/` 的套。

---

## 11. 人眼终检

1. `review/motion-01.png` … 4 帧并排，上排白底下排黑底
   - 循环连不连、有没有断肢、深色背景有没有白边
2. `预览.html` 点「切换深色聊天背景」逐张播放
3. `预览.png` 8 张封面是否互相像
4. 配字逐张念一遍

---

## 12. 投稿

`submit/` + `上架文案.md` → [sticker.weixin.qq.com](https://sticker.weixin.qq.com)
（本人实名，审核约 5 个工作日）。

---

## 一页速记

```
角色图 → pack.json（8 句先过一遍）
       → prompts → 网页版出 8 精灵图 + 5 素材
       → clean → bounce → build → check（FAIL=0）
       → cross_pack（第二套起）→ 人眼看 review/ + 预览
       → submit/ + 上架文案.md → 投稿
```
