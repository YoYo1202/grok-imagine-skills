# OpenClaw Grok Imagine Skills

给 OpenClaw 用的自定义技能集合，核心是 grok-image 技能：调用 Grok Imagine 做文生图、图片编辑重绘和视频生成；另外还有 imagine（在 Telegram 里一条指令生成图片）和 update-tg-menu（更新 Telegram Bot 菜单命令）。

## Included

- **grok-image**：核心技能，使用 Grok Imagine（OpenAI 兼容接口）进行文生图、图片编辑重绘与视频生成，生成结果保存到本地文件。
- **imagine**：在 Telegram 里一条指令生成图片：`/imagine` 文生图，`/imagine edit` 基于图片重绘/改字。
- **update-tg-menu**：更新 Telegram Bot 菜单命令（/start、/image、/video、/help）。

## Notes

Private environment files are intentionally excluded. Use `.env.example` where provided as the template for local configuration.
