import argparse
import json
import os
import random
import re
import sys
import time
from urllib.parse import urljoin, urlparse

import requests

# --- ENV ---
BASE = os.environ.get("GROK_API_BASE", "")
API_KEY = os.environ.get("GROK_API_KEY", "")
MODEL = os.environ.get("GROK_IMAGE_MODEL", "grok-imagine-1.0")


def join_base_endpoint(base: str, path: str) -> str:
    """
    正确拼接 base 与 endpoint：
    - 兼容 base 带 /v1 / 不带 /v1
    - path 可能是 images/generations 或 /v1/images/generations
    """
    if not base:
        raise RuntimeError("GROK_API_BASE 未设置（请检查 ~/.openclaw/.env）")
    base = base.rstrip("/")
    path = path.strip()
    if not path.startswith("/"):
        path = "/" + path
    if path.startswith("/v1/"):
        base = re.sub(r"/v1$", "", base)
        return base + path
    if base.endswith("/v1"):
        return base + path
    return base + "/v1" + path


def origin_from_base(base: str) -> str:
    if not base:
        return ""
    u = urlparse(base)
    return f"{u.scheme}://{u.netloc}"


def absolutize_url(url: str, base: str) -> str:
    if not url:
        return url
    if url.startswith("http://") or url.startswith("https://"):
        return url
    if url.startswith("/"):
        return urljoin(origin_from_base(base) + "/", url.lstrip("/"))
    return urljoin(base.rstrip("/") + "/", url)


def save_b64_image(data: str, outdir: str, prefix: str) -> str:
    os.makedirs(outdir, exist_ok=True)
    ts = time.strftime("%Y%m%d_%H%M%S")
    rand = random.randint(1000, 9999)
    path = os.path.join(outdir, f"{prefix}_{ts}_{rand}.png")
    with open(path, "wb") as f:
        import base64
        f.write(base64.b64decode(data))
    return path


def save_url_image(url: str, outdir: str, prefix: str) -> str:
    os.makedirs(outdir, exist_ok=True)
    ts = time.strftime("%Y%m%d_%H%M%S")
    rand = random.randint(1000, 9999)
    ext = ".png"
    low = url.lower().split("?")[0]
    if low.endswith((".jpg", ".jpeg")):
        ext = ".jpg"
    elif low.endswith(".webp"):
        ext = ".webp"
    path = os.path.join(outdir, f"{prefix}_{ts}_{rand}{ext}")
    r = requests.get(url, timeout=120)
    r.raise_for_status()
    with open(path, "wb") as f:
        f.write(r.content)
    return path


def try_b64_json(resp) -> str | None:
    try:
        j = resp.json()
    except Exception:
        return None
    data = j.get("data") if isinstance(j, dict) else None
    if isinstance(data, list) and data:
        first = data[0]
        if isinstance(first, dict):
            if first.get("b64_json"):
                return first["b64_json"]
            if first.get("url"):
                return "URL:" + first["url"]
    if isinstance(j, dict) and j.get("b64_json"):
        return j["b64_json"]
    if isinstance(j, dict) and j.get("url"):
        return "URL:" + j["url"]
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--prompt", required=True)
    ap.add_argument("--size", default="1024x1024")
    ap.add_argument("--output-dir", default=os.path.expanduser("~/.openclaw/workspace/out"))
    args = ap.parse_args()

    if not BASE or not API_KEY:
        print("GROK_API_BASE 或 GROK_API_KEY 未设置", file=sys.stderr)
        sys.exit(2)

    url = join_base_endpoint(BASE, "images/generations")
    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": MODEL,
        "prompt": args.prompt,
        "size": args.size,
    }
    try:
        resp = requests.post(url, headers=headers, json=payload, timeout=180)
    except Exception as e:
        print(f"请求失败：{e}", file=sys.stderr)
        sys.exit(3)

    if resp.status_code != 200:
        print(f"HTTP {resp.status_code}：{resp.text[:500]}", file=sys.stderr)
        sys.exit(4)

    result = try_b64_json(resp)
    if result is None:
        print("未解析到图片数据：" + resp.text[:500], file=sys.stderr)
        sys.exit(5)

    if result.startswith("URL:"):
        path = save_url_image(absolutize_url(result[4:], BASE), args.output_dir, "grok_image")
    else:
        path = save_b64_image(result, args.output_dir, "grok_image")

    print(json.dumps({"path": path}, ensure_ascii=False))


if __name__ == "__main__":
    main()
