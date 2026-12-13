# 归属与致谢

## 上游

本仓库的 `scripts/sticker.py` 源自 **ray-sticker-shop**，MIT 协议：

- 作者：Ray Wang
- 仓库：https://github.com/imraywang/ray-sticker-shop
- 许可证：MIT（见 `LICENSE`，保留原始版权声明）

原始代码提供了整条主干：`prompts / build / check` 三个命令、4×4 精灵图切帧、
全局调色板 GIF 压缩、投稿素材规格化、上架文案生成。

## 本仓库做了什么

| 文件 | 来源 | 说明 |
|---|---|---|
| `scripts/sticker.py` | 上游 + 扩展版 | **移除了需要 API Key 的 `gen` / `character` 命令**，只保留免费网页版路线；保留扩展版新增的 `review/motion-NN.png` 逐帧目检；修掉了 `_motion_review` 的重复取帧；`prompts` 增加 `--breakdown` |
| `scripts/clean.py` | 本仓库新增 | 棋盘格/白底假透明 → 真 alpha，4×4 重排等格画布 |
| `scripts/bounce.py` | 本仓库新增 | 回弹闭环：首尾同帧，消灭循环跳帧；CLI 化，不再硬编码某一套的窗口 |
| `scripts/asset_fix.py` | 本仓库新增 | 素材图抠透（Gemini/豆包常见棋盘格 JPG） |
| `scripts/cross_pack.py` | 本仓库新增 | 跨套撞脸检查（上游只在套内查） |
| `scripts/doctor.py` | 本仓库新增 | 环境自检 |
| `tests/make_demo.py` | 本仓库新增 | 离线合成素材，跑通 build + check |
| `references/*.md` | 本仓库新增 | 微信规范速查、完整流程、提示词库、踩坑记录 |

## 差异说明

上游的定位是「有 API Key 时全自动出图」，本仓库的定位是
**「零 API、只用免费网页版」**：出图这一步交给人，脚本负责提示词、
切帧、合规检查、撞脸检查和交付打包。

如果你有 API Key 并想要全自动，请直接用上游仓库。

## 商标与内容

微信、腾讯等名称归其权利人所有。本仓库只处理格式与流程，
不包含任何第三方角色素材；`examples/` 与 `tests/` 里都是纯合成图形。
