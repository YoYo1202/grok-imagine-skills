---
name: update-tg-menu
description: 自动更新 Telegram 机器人的命令菜单。
---

# 更新 Telegram 菜单技能

**目标:** 自动化获取、汉化、排序并推送 Telegram 机器人命令菜单的完整流程。

## 使用方法

当需要更新 Telegram 菜单时，直接运行此技能的 `update_tg_menu.py` 脚本。

```bash
python3 /root/.openclaw/workspace/skills/update-tg-menu/scripts/update_tg_menu.py
```

## 前置条件

在运行脚本前，必须确保在 `/root/.openclaw/workspace/skills/update-tg-menu/` 目录下存在一个 `.env` 文件，且其中包含你的 Telegram Bot Token。

**`.env` 文件内容示例:**
```env
TG_BOT_TOKEN="123456:ABC-DEF1234ghIkl-zyx57W2v1u123ew11"
```
