---
name: wechat-sticker-kit
description: 用免费网页版 AI 出图，把一张角色图做成一整套微信动态表情包（240×240 GIF）和投稿素材包。当用户说「做一套微信表情包」「把这只猫做成动态表情」「上架微信表情」「表情包过审被打回了」「循环老跳」「第二套和第一套撞脸」时使用。
---

# 微信表情包工具箱

一条流水线：**提示词 → 网页版出图 → 清洗 → 回弹闭环 → 合成 → 合规体检 → 投稿**。
不需要 API Key。

脚本在 `scripts/`，规范与踩坑在 `references/`。

---

## 1. 先确权，这一步不能跳

确认素材属于下面哪一种，不是就停下来说明原因：

- 用户自己的原创角色、自家宠物
- 用户本人，或已取得同意的成年人，且做成明显卡通形象
- 客户下单提供、且客户能确认有权使用

**不做**：明星、影视动漫游戏角色、网络二创形象、他人画作。
微信明确不收未授权的二次创作和同人。未成年人肖像不做投稿。

## 2. 建项目

```bash
mkdir <pack>
cp examples/pack.example.json <pack>/pack.json
mkdir <pack>/sheets <pack>/assets_raw
cp <角色图> <pack>/character.png
```

`character.png` 是整套一致性的锚：1:1、正面全身、透明底、干净无字。
只有照片时，先用网页版把它转成卡通角色（提示词见 `references/prompts.md`），
给用户看一眼确认，不满意就重抽——这张歪，一套全歪。

## 3. 定 8 个含义词

改 `pack.json` 的 `stickers`。规则：

- `word` ≤4 字、不带符号、8 张不重复
- `caption` 2–4 字最清楚，禁「微信/腾讯/官方/认证/正版」
- `action` 英文、具体身体动作、一句一个节拍、末段回起始姿势
- 每张动作必须真的不同，只换字会被判「表达差异不足」

先把 8 句话给用户过一遍，定了再出图。

## 4. 出提示词，人去网页版出图

```bash
python scripts/sticker.py prompts <pack> --breakdown
```

逐段复制到 ChatGPT / 豆包 / Gemini，上传 `character.png`，下载后按编号放回：

- `sheets/01.png` … `08.png`
- `assets_raw/cover.png`、`icon.png`、`banner.png`、`reward_guide.png`、`reward_thanks.png`

额度与分工见 `references/prompts.md`。放回后**必须人眼验收**：
真 4×4=16 格、每格动作不同、角色不变形、配字没错别字。

## 5. 清洗与修循环

```bash
python scripts/clean.py <pack>
python scripts/bounce.py <pack> --sheet 03 --window 2,9
python scripts/bounce.py <pack> --config bounce.json
```

- AI 出图几乎从不兑现「最后一帧接回第一帧」→ 用 `bounce.py` 回弹闭环，首尾同帧。
- 窗口取「动作中段连续段」，跨度 ≤8；不想重抽时这是零成本修法。
- 修图只走 `bounce.py` 或重抽，**不要直接改 GIF**，下次 `build` 会覆盖。

## 6. 合成 + 体检 + 交付

```bash
python scripts/sticker.py build <pack>
python scripts/sticker.py check <pack>
python scripts/cross_pack.py <pack> --threshold 8
```

- `check` 的 **FAIL 必须清零**；WARN 逐条看。
- 然后亲眼看：`review/motion-NN.png`（循环 + 白边）、`预览.html`（播放 + 深色背景）、`预览.png`（8 张封面是否撞）。
- `submit/` 就是投稿素材，`上架文案.md` 照填。

投稿注册与提交必须用户本人实名操作，步骤见 `references/wechat-spec.md`。

---

## 边界

- 不承诺过审和收入，审核由微信决定。
- 交付前提醒：表情归用户自用；投稿到微信，权利和实名由投稿人自己负责。
- 角色一致性只能靠重抽解决，脚本不会「修好看」。

## 参考

| 文件 | 内容 |
|---|---|
| `references/wechat-spec.md` | 尺寸、体积、字数、禁用词、审核红线 |
| `references/workflow.md` | 从 0 到投稿的完整步骤与验收清单 |
| `references/prompts.md` | 提示词库、平台分工、重抽变体 |
| `references/pitfalls.md` | 循环跳帧、白边、撞脸、白底事故等踩坑 |
