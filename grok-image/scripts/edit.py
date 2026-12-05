import argparse
import json
import mimetypes
import os
import random
import sys
import time
from urllib.parse import urljoin, urlparse

import requests

BASE = os.environ.get("GROK_API_BASE", "")
API_KEY = os.environ.get("GROK_API_KEY", "")
MODEL = os.environ.get("GROK_EDIT_MODEL", "grok-imagine-1.0-edit")


def join_base_endpoint(base: str, path: str) -> str:
    if not base:
        raise RuntimeError("GROK_API_BASE 未设置")
    base = base.rstrip("/")
    path = path.strip()
    if not path.startswith("/"):
        path = "/" + path
    if path.startswith("/v1/"):
        import re
        base = re.sub(r"/v1$", "", base)
        return base + path
    if base.endswith("/v1"):
        return base + path
    return base + "/v1" + path


def save_b64_image(data: str, outdir: str, prefix: str) -> str:
    os.makedirs(outdir, exist_ok=True)
    ts = time.strftime("%Y%m%d_%H%M%S")
    rand = random.randint(1000, 9999)
    path = os.path.join(outdir, f"{prefix}_{ts}_{rand}.png")
    with open(path, "wb") as f:
        import base64
        f.write(base64.b64decode(data))
    return path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--image", required=True)
    ap.add_argument("--prompt", required=True)
    ap.add_argument("--size", default="1024x1024")
    ap.add_argument("--output-dir", default=os.path.expanduser("~/.openclaw/workspace/out"))
    args = ap.parse_args()

    if not BASE or not API_KEY:
        print("GROK_API_BASE 或 GROK_API_KEY 未设置", file=sys.stderr)
        sys.exit(2)
    if not os.path.isfile(args.image):
        print(f"图片不存在：{args.image}", file=sys.stderr)
        sys.exit(2)

    url = join_base_endpoint(BASE, "images/edits")
    headers = {"Authorization": f"Bearer {API_KEY}"}
    mime, _ = mimetypes.guess_type(args.image)
    files = {"image": (os.path.basename(args.image), open(args.image, "rb"), mime or "image/jpeg")}
    data = {
        "model": MODEL,
        "prompt": args.prompt,
        "size": args.size,
    }
    try:
        resp = requests.post(url, headers=headers, files=files, data=data, timeout=180)
    except Exception as e:
        print(f"请求失败：{e}", file=sys.stderr)
        sys.exit(3)

    if resp.status_code != 200:
        print(f"HTTP {resp.status_code}：{resp.text[:500]}", file=sys.stderr)
        sys.exit(4)

    try:
        j = resp.json()
    except Exception:
        print("返回不是 JSON：" + resp.text[:500], file=sys.stderr)
        sys.exit(5)

    data_list = j.get("data") if isinstance(j, dict) else None
    if not isinstance(data_list, list) or not data_list:
        print("未解析到图片数据：" + resp.text[:500], file=sys.stderr)
        sys.exit(5)
    first = data_list[0]
    if not isinstance(first, dict):
        print("未解析到图片数据：" + resp.text[:500], file=sys.stderr)
        sys.exit(5)

    if first.get("b64_json"):
        path = save_b64_image(first["b64_json"], args.output_dir, "grok_edit")
        print(json.dumps({"path": path}, ensure_ascii=False))
        return
    if first.get("url"):
        print(json.dumps({"url": first["url"]}, ensure_ascii=False))
        return
    print("未解析到图片数据：" + resp.text[:500], file=sys.stderr)
    sys.exit(5)


if __name__ == "__main__":
    main()
