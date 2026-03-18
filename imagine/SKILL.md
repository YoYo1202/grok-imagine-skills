---
name: imagine
description: "在 Telegram 里一条指令生成图片或编辑重绘：/imagine 文生图；/imagine edit 基于图片重绘/改字。使用已配置的 Grok Imagine 反代（grok-imagine-1.0 / grok-imagine-1.0-edit）输出到本地并返回图片。触发词：imagine、生图、画图、生成图片、重绘、改图、edit。"
---

# Imagine（Telegram 一条命令生图/改图）

本技能封装了你已接入的 Grok Imagine 反代能力。

## 依赖

- 你已配置好 `/root/.openclaw/.env`：
  - `GROK_API_BASE`
  - `GROK_API_KEY`
  - `GROK_IMAGE_MODEL`（建议 grok-imagine-1.0）
  - `GROK_EDIT_MODEL`（建议 grok-imagine-1.0-edit）

## 用法

### 1) 文生图

在聊天里：

- `/imagine 一只戴墨镜的柴犬，赛博朋克，霓虹灯，高清`

等价于调用：

```bash
python3 /root/.openclaw/workspace/skills/grok-image/scripts/generate.py --prompt "..." --size 1024x1024
```

### 2) 编辑/重绘

在聊天里（你需要同时发一张图作为输入）：

- `/imagine edit 把胸前文字改成 YoYo助手，其他不变`

等价于调用：

```bash
python3 /root/.openclaw/workspace/skills/grok-image/scripts/edit.py --image <input> --prompt "..." --size 1024x1024
```

## 输出

- 图片输出到：`/root/.openclaw/workspace/out/`
- 助手会把生成的图片回发到当前 TG 对话。

## 备注

- size 默认 1024x1024（你这家反代支持的 size 是枚举值）。
- 如需支持 mask 局部重绘和视频，后续可扩展子命令。
