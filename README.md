# Grok Imagine Skills

Grok Imagine 生图、改图、视频生成的技能与 Python 脚本：调用 Grok Imagine 做文生图、图片编辑重绘和视频生成。既可以用在 OpenClaw 里，也能独立运行、适配其他 AI Agent。

## Included

- **grok-image**：核心技能与 Python 脚本（`scripts/generate.py`、`edit.py`、`video.py`），使用 Grok Imagine（OpenAI 兼容接口）进行文生图、图片编辑重绘与视频生成，生成结果保存到本地文件。
- **imagine**：在 Telegram 里一条指令生成图片：`/imagine` 文生图，`/imagine edit` 基于图片重绘/改字。
- **update-tg-menu**：更新 Telegram Bot 菜单命令（/start、/image、/video、/help）。

## Notes

Private environment files are intentionally excluded. Use `.env.example` where provided as the template for local configuration.
