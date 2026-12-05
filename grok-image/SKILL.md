---
name: grok-image
description: "使用你的 Grok/xAI 反代（OpenAI 兼容）接口进行文生图、编辑重绘与视频生成：生成图片/视频并保存到本地文件。"
---

# Grok Imagine 生图 / 编辑重绘 / 视频（通过反代）

你当前反代：`https://YOUR_GROK_PROXY`（OpenAI 兼容）

## 0) 环境变量（写入 ~/.openclaw/.env）

```bash
GROK_API_BASE="https://YOUR_GROK_PROXY"   # 推荐不带 /v1
GROK_API_KEY="<你的密钥>"

# 模型
GROK_IMAGE_MODEL="grok-imagine-1.0"        # 文生图
GROK_EDIT_MODEL="grok-imagine-1.0-edit"    # 编辑/重绘
GROK_VIDEO_MODEL="grok-imagine-1.0-video"  # 视频生成
```

重启：

```bash
openclaw gateway restart
```

## 1) 文生图（images/generations）

```bash
python3 ~/.openclaw/workspace/skills/grok-image/scripts/generate.py \
  --prompt "一张极简风白底产品海报，金色标题YoYo，科技感，高清" \
  --size 1024x1024
```

## 2) 编辑/重绘（images/edits）

```bash
python3 ~/.openclaw/workspace/skills/grok-image/scripts/edit.py \
  --image ~/.openclaw/workspace/in.jpg \
  --prompt "在画面中央添加金色标题 YoYo，科技感" \
  --size 1024x1024
```

## 3) 视频生成（video）

> 视频接口在不同反代上路径可能不同，常见有：
> - `/v1/videos/generations`
> - `/v1/video/generations`
> - `/v1/videos/create`
>
> 脚本会按顺序探测；也可以用环境变量指定：
>
> ```bash
> GROK_VIDEO_ENDPOINT="/v1/videos/generations"
> ```

```bash
python3 ~/.openclaw/workspace/skills/grok-image/scripts/video.py \
  --prompt "一个发光的金色 YoYo 标志缓慢旋转，极简白底，科技感" \
  --size 1280x720 \
  --duration 4
```

输出文件会在：`~/.openclaw/workspace/out/`，例如 `grok_video_1.mp4`。

### 可选环境变量（视频）

```bash
# 指定唯一 endpoint（否则脚本会自动探测）
# GROK_VIDEO_ENDPOINT="/v1/videos/generations"

# 如果服务是异步任务，可指定状态查询模板（{id} 会替换）
# GROK_VIDEO_STATUS_ENDPOINT_TEMPLATE="/v1/tasks/{id}"
```

## 常见报错

- `401` / `auth_unavailable`：没读到 `GROK_API_KEY` 或 key 无效
- `404`：endpoint 不对（视频尤其常见）
- `400`：参数不支持（size、duration、fps 等）
- `insufficient balance`：上游余额/额度不足
--
name: grok-image
description: "使用你的 Grok/xAI 反代（OpenAI 兼容）接口进行文生图、编辑重绘与视频生成：生成图片/视频并保存到本地文件。"
---

# Grok Imagine 生图 / 编辑重绘 / 视频（通过反代）

你当前反代：`https://openai.good.hidns.vip`（OpenAI 兼容）

## 0) 环境变量（写入 /root/.openclaw/.env）

```bash
GROK_API_BASE="https://openai.good.hidns.vip"   # 推荐不带 /v1
GROK_API_KEY="<你的密钥>"

# 模型
GROK_IMAGE_MODEL="grok-imagine-1.0"          # 文生图
GROK_EDIT_MODEL="grok-imagine-1.0-edit"      # 编辑/重绘
GROK_VIDEO_MODEL="grok-imagine-1.0-video"    # 视频生成
```

重启：

```bash
openclaw gateway restart
```

## 1) 文生图（images/generations）

```bash
python3 /root/.openclaw/workspace/skills/grok-image/scripts/generate.py \
  --prompt "一张极简风白底产品海报，金色标题YoYo，科技感，高清" \
  --size 1024x1024
```

## 2) 编辑/重绘（images/edits）

```bash
python3 /root/.openclaw/workspace/skills/grok-image/scripts/edit.py \
  --image /root/.openclaw/workspace/in.jpg \
  --prompt "在画面中央添加金色标题 YoYo，科技感" \
  --size 1024x1024
```

## 3) 视频生成（video）

> 视频接口在不同反代上不完全一致，因此脚本支持**自动尝试多个 endpoint**。
> 默认会尝试：
> - `/v1/videos/generations`
> - `/v1/video/generations`
> - `/v1/videos/create`
>
> 如你的反代有固定路径，可用 `GROK_VIDEO_ENDPOINT` 指定。

```bash
python3 /root/.openclaw/workspace/skills/grok-image/scripts/video.py \
  --prompt "一个发光的金色 YoYo 标志缓慢旋转，极简白底，科技感" \
  --size 1280x720 \
  --duration 4
```

输出文件会在：`/root/.openclaw/workspace/out/`，例如 `grok_video_1.mp4`。

### 可选环境变量（视频）

```bash
# 指定唯一 endpoint（否则脚本会自动探测）
# GROK_VIDEO_ENDPOINT="/v1/videos/generations"

# 如果服务是异步任务，可指定状态查询模板（{id} 会替换）
# GROK_VIDEO_STATUS_ENDPOINT_TEMPLATE="/v1/tasks/{id}"
```

## 常见报错

- 401 / auth_unavailable：没读到 `GROK_API_KEY` 或 key 无效
- 404：endpoint 不对（视频尤其常见）
- 400：参数不支持（size、duration、fps 等）
- insufficient balance：上游余额/额度不足
