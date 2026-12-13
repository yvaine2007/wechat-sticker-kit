# 微信表情包工具箱 · wechat-sticker-kit

[简体中文](README.md) · [English](README.en.md)

[![self-test](https://github.com/yvaine2007/wechat-sticker-kit/actions/workflows/self-test.yml/badge.svg)](https://github.com/yvaine2007/wechat-sticker-kit/actions/workflows/self-test.yml)

一张角色图，做出一整套能过检、能投稿的微信动态表情包。
**全程零 API Key**：出图用 ChatGPT / 豆包 / Gemini 网页版，剩下的交给脚本。

> 这个仓库解决的不是「怎么画」，而是「画完之后那一堆麻烦事」：
> 4×4 精灵图怎么切、循环为什么跳、GIF 怎么压到 500KB 以内、封面和图标为什么被打回、第二套为什么和第一套撞脸。

![本橘今天很忙 · 8 张微信动态表情](docs/showcase.gif)

<sub>上面这套《本橘今天很忙》是作者本人作品，已通过微信表情开放平台审核。8 张 240×240 动图，全部由本仓库的 `build` 从 4×4 精灵图生成，`check` 的 FAIL 为 0。</sub>

---

## 它做什么

| 步骤 | 命令 | 产出 |
|---|---|---|
| 1. 出提示词 | `sticker.py prompts` | 8 段精灵图提示词 + 5 段素材提示词 |
| 2. 网页版出图 | 人来做 | `sheets/01..08.png`、`assets_raw/*.png` |
| 3. 清洗 | `clean.py` | 假透明 → 真 alpha，4×4 等格 |
| 4. 修循环 | `bounce.py` | 首尾同帧，循环不跳 |
| 5. 合成 | `sticker.py build` | 240×240 GIF、封面、图标、横幅、赞赏图、预览、上架文案、交付包 |
| 6. 体检 | `sticker.py check` | 按微信规范逐条验，FAIL 清零才能交 |
| 7. 查重 | `cross_pack.py` | 和已上架的其他套比姿势，防撞脸 |

---

## 快速开始

```bash
git clone https://github.com/<you>/wechat-sticker-kit
cd wechat-sticker-kit
pip install -r requirements.txt
python scripts/doctor.py          # 环境自检
```

需要 Python 3.10+。CI 在 Windows / macOS / Linux × 3.10 / 3.13 上跑通离线自测。

### 1. 建一个表情包项目

```bash
mkdir my_pack
cp examples/pack.example.json my_pack/pack.json
mkdir my_pack/sheets my_pack/assets_raw
cp 你的角色图.png my_pack/character.png
```

改 `pack.json`：名称、简介、版权、8 个含义词和对应动作。
字段规则见 [`references/wechat-spec.md`](references/wechat-spec.md)。

### 2. 拿提示词去网页版出图

```bash
python scripts/sticker.py prompts my_pack --breakdown
```

把每段字符复制到 **ChatGPT / 豆包 / Gemini**，上传 `character.png`，出图后：

- 精灵图存成 `my_pack/sheets/01.png` … `08.png`（编号对应 `pack.json` 里的顺序）
- 封面/图标存成 `my_pack/assets_raw/cover.png`、`icon.png`
- 横幅/赞赏图存成 `banner.png`、`reward_guide.png`、`reward_thanks.png`

平台分工和每日额度见 [`references/prompts.md`](references/prompts.md)。
实测额度：ChatGPT 免费版 **3 张/天**（硬顶），豆包、Gemini 各 **12 张/天** 无压力。

### 3. 清洗 + 修循环

```bash
python scripts/clean.py my_pack                 # → my_pack/sheets_clean/
python scripts/clean.py my_pack --sheets 03
python scripts/bounce.py my_pack --sheet 03 --window 2,9   # → my_pack/sheets/03.png
```

不知道窗口取哪段？先 `build` 一次，看 `check` 报不报「首尾帧差别大」，
再打开贴出的 `review/motion-NN.png` 目检。

### 4. 合成 + 体检

```bash
python scripts/sticker.py build my_pack
python scripts/sticker.py check my_pack
```

`check` 输出两类：

- **FAIL** —— 硬性不合规，必须清零（尺寸、体积、帧数、循环、名称字数、透明底…）
- **WARN** —— 要人看（循环跳、动作太小、两张太像）

然后**亲眼看**：

1. `review/motion-01.png` … 每张 4 帧并排，上排白底下排黑底 —— 看循环、看白边
2. `预览.html` —— 点按钮切深色背景，逐张播放
3. `预览.png` —— 一眼扫完 8 张封面是否撞

### 5. 投标

`my_pack/submit/` 里就是投稿素材，按 `上架文案.md` 的字段填到
[sticker.weixin.qq.com](https://sticker.weixin.qq.com)（需本人实名）。
审核通常 5 个工作日。

---

## 命令速查

| 命令 | 作用 |
|---|---|
| `python scripts/doctor.py` | 检查 Python / Pillow / numpy / 控制台编码 |
| `python scripts/sticker.py prompts <pack> [--breakdown]` | 打印出图提示词 |
| `python scripts/sticker.py build <pack>` | 切帧、合 GIF、出全套素材与预览 |
| `python scripts/sticker.py check <pack>` | 按微信规范体检 |
| `python scripts/clean.py <pack> [--sheets 01,03] [--cell 313]` | 假透明清洗 + 等格重排 |
| `python scripts/bounce.py <pack> --sheet 03 --window 2,9` | 回弹闭环（窗口模式） |
| `python scripts/bounce.py <pack> --sheet 07 --order 1,2,…,1` | 回弹闭环（自定义帧序） |
| `python scripts/bounce.py <pack> --config bounce.json` | 批量 |
| `python scripts/asset_fix.py <pack> --all` | 素材抠透 |
| `python scripts/cross_pack.py <pack> [--vs ../other_pack] [--threshold 8]` | 跨套撞脸 |
| `python tests/make_demo.py --build` | 离线自测（纯合成素材） |

---

## 目录结构

```
wechat-sticker-kit/
├── scripts/
│   ├── sticker.py        prompts / build / check 主干
│   ├── clean.py          假透明清洗
│   ├── bounce.py         回弹闭环
│   ├── asset_fix.py      素材抠透
│   ├── cross_pack.py     跨套撞脸
│   └── doctor.py         环境自检
├── references/
│   ├── wechat-spec.md    微信规范速查
│   ├── workflow.md       从 0 到投稿的完整流程
│   ├── prompts.md        提示词库 + 平台分工
│   └── pitfalls.md       踩坑记录
├── examples/
│   ├── pack.example.json
│   └── bounce.example.json
├── tests/
│   └── make_demo.py      合成素材自测
├── docs/
│   └── showcase.gif      README 展示图
├── .github/workflows/
│   └── self-test.yml     三个系统 × 两个 Python 版本的 CI
└── SKILL.md              给 Agent 用的入口
```

一个表情包项目跑起来之后长这样：

```
my_pack/
├── pack.json             配置：名称、含义词、动作
├── character.png         角色锚图（出图时上传的参考）
├── sheets/               精灵图（build 读这里）
├── sheets_clean/         清洗后（bounce 读这里）
├── assets_raw/           封面/图标/横幅/赞赏原图
├── submit/               ← 投稿素材，最终产物
├── review/               逐帧目检图
├── 预览.png / 预览.html
├── 上架文案.md
└── 交付给客户.zip
```

---

## pack.json

```jsonc
{
  "name": "熊样上班",              // 1–8 字，无标点无空格
  "intro": "一只被迫上班的小熊……",    // ≤80 字
  "copyright": "示例工作室",         // ≤10 字
  "reward_line": "请小熊喝杯蜂蜜吧",  // 5–15 字；不填就不出赞赏图
  "character": "character.png",
  "style": "thick clean dark outlines, flat colors",
  "frame_ms": 120,
  "background": "transparent",
  "stickers": [
    {
      "word": "收到",              // 含义词 ≤4 字，不带符号
      "caption": "收到",            // 图上配字，2–4 字最清楚
      "action": "ears perk up, ...", // 英文，具体身体动作，末段回起始姿势
      "keep_frames": [1, 13]      // 可选：只留第 1–13 帧
    }
  ]
}
```

**必须有 8–24 张**，每张的动作要真的不同 —— 只换字不换动作会被判「表达差异不足」。

---

## 常见问题

| 症状 | 处理 |
|---|---|
| 循环会跳一下 | `bounce.py` 回弹闭环，或给该张加 `keep_frames`；别直接改 GIF，下次 `build` 会覆盖 |
| 切出来格子错位、人物被切成两半 | 让模型重出，强调 `exactly 4x4 equal square cells, no grid lines` |
| GIF 看着不动 | 16 帧里有重复帧，重抽那张 |
| 深色背景有白边 | 提示词保留 `clean thick white sticker outline`；或重抽 |
| 封面/图标报「要透明底」 | 跑 `asset_fix.py`；横幅和赞赏图反而是**要彩色不透明**，别抠 |
| 素材报「不能用透明背景」 | 说明抠多了，横幅/赞赏三张必须不透明 |
| 含义词超 4 字 FAIL | 直接改短，别加符号 |
| 第二套被判「差异不足」 | 跑 `cross_pack.py`，把撞脸的那张换动作或换回弹窗口 |
| Windows 控制台中文报编码错 | `$env:PYTHONIOENCODING="utf-8"` |
| `python3` 不认 | Windows 用 `python` |

更多踩坑见 [`references/pitfalls.md`](references/pitfalls.md)。

---

## 自测

```bash
python tests/make_demo.py --build
```

会造一套纯合成的 8 张素材到 `demo_pack/`，跑完 `build` + `check`。
只要求 **FAIL = 0**；合成素材出现的 WARN 属正常。

---

## 版权与免责

`scripts/sticker.py` 源自 [ray-sticker-shop](https://github.com/imraywang/ray-sticker-shop)
（MIT，© 2026 Ray Wang），本仓库保留其版权声明并做了免费路线改造。
详细分工见 [`CREDITS.md`](CREDITS.md)。

只做你有权使用的形象：自己的原创角色、自家宠物、客户授权的素材。
微信不接受未授权的二次创作和同人。过审由微信决定，本工具不保证过审与收入。

MIT License。
