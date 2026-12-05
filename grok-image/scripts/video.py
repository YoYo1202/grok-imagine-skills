import argparse
import json
import os
import random
import re
import sys
import time
from urllib.parse import urljoin, urlparse

import requests

BASE = os.environ.get("GROK_API_BASE", "")
API_KEY = os.environ.get("GROK_API_KEY", "")
MODEL = os.environ.get("GROK_VIDEO_MODEL", "grok-imagine-1.0-video")

VIDEO_ENDPOINTS = [
    "/v1/videos/generations",
    "/v1/video/generations",
    "/v1/videos/create",
]


def join_base_endpoint(base: str, path: str) -> str:
    if not base:
        raise RuntimeError("GROK_API_BASE 未设置")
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
    u = urlparse(base)
    return f"{u.scheme}://{u.netloc}"


def absolutize_url(url: str, base: str) -> str:
    if not url:
        return url
    if url.startswith(("http://", "https://")):
        return url
    if url.startswith("/"):
        return urljoin(origin_from_base(base) + "/", url.lstrip("/"))
    return urljoin(base.rstrip("/") + "/", url)


def save_bytes(data: bytes, outdir: str, ext: str, prefix: str) -> str:
    os.makedirs(outdir, exist_ok=True)
    ts = time.strftime("%Y%m%d_%H%M%S")
    rand = random.randint(1000, 9999)
    path = os.path.join(outdir, f"{prefix}_{ts}_{rand}{ext}")
    with open(path, "wb") as f:
        f.write(data)
    return path


def find_url_in_json(obj, depth=0):
    if depth > 4:
        return None
    if isinstance(obj, dict):
        for key in ("video_url", "url", "video", "result_url", "download_url"):
            v = obj.get(key)
            if isinstance(v, str) and v:
                return v
        for v in obj.values():
            r = find_url_in_json(v, depth + 1)
            if r:
                return r
    if isinstance(obj, list):
        for v in obj:
            r = find_url_in_json(v, depth + 1)
            if r:
                return r
    return None


def extract_result(resp, base: str):
    ctype = resp.headers.get("Content-Type", "")
    if "video" in ctype or "octet-stream" in ctype:
        return ("bytes", resp.content, ctype)
    try:
        j = resp.json()
    except Exception:
        return ("raw", resp.content, ctype)
    if isinstance(j, dict):
        for key in ("video_base64", "b64_video", "b64_json", "video", "data"):
            v = j.get(key)
            if isinstance(v, str) and len(v) > 100:
                import base64
                try:
                    return ("bytes", base64.b64decode(v), ctype)
                except Exception:
                    pass
        url = find_url_in_json(j)
        if url:
            return ("url", url, ctype)
        if isinstance(j.get("data"), list) and j["data"]:
            first = j["data"][0]
            if isinstance(first, dict) and first.get("url"):
                return ("url", first["url"], ctype)
    return ("json", j, ctype)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--prompt", required=True)
    ap.add_argument("--size", default="1280x720")
    ap.add_argument("--duration", type=int, default=4)
    ap.add_argument("--fps", type=int, default=0)
    ap.add_argument("--output-dir", default=os.path.expanduser("~/.openclaw/workspace/out"))
    args = ap.parse_args()

    if not BASE or not API_KEY:
        print("GROK_API_BASE 或 GROK_API_KEY 未设置", file=sys.stderr)
        sys.exit(2)

    fixed = os.environ.get("GROK_VIDEO_ENDPOINT", "").strip()
    endpoints = [fixed] if fixed else VIDEO_ENDPOINTS
    status_template = os.environ.get("GROK_VIDEO_STATUS_ENDPOINT_TEMPLATE", "").strip()

    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": MODEL,
        "prompt": args.prompt,
        "size": args.size,
        "duration": args.duration,
    }
    if args.fps:
        payload["fps"] = args.fps

    last_err = ""
    for path in endpoints:
        url = join_base_endpoint(BASE, path)
        try:
            resp = requests.post(url, headers=headers, json=payload, timeout=180)
        except Exception as e:
            last_err = f"请求失败：{e}"
            continue
        if resp.status_code == 404:
            last_err = f"HTTP 404：{resp.text[:300]}"
            continue
        if resp.status_code != 200:
            print(f"HTTP {resp.status_code}：{resp.text[:500]}", file=sys.stderr)
            sys.exit(4)
        kind, data, ctype = extract_result(resp, BASE)
        if kind == "bytes":
            ext = ".mp4"
            if "webm" in ctype:
                ext = ".webm"
            path_out = save_bytes(data, args.output_dir, ext, "grok_video")
            print(json.dumps({"path": path_out}, ensure_ascii=False))
            return
        if kind == "url":
            full = absolutize_url(data, BASE)
            r = requests.get(full, timeout=180)
            if r.status_code == 200:
                path_out = save_bytes(r.content, args.output_dir, ".mp4", "grok_video")
                print(json.dumps({"path": path_out}, ensure_ascii=False))
                return
            print(json.dumps({"url": full}, ensure_ascii=False))
            return
        if kind == "json" and isinstance(data, dict) and data.get("id") and status_template:
            task_id = data["id"]
            status_url = join_base_endpoint(BASE, status_template.replace("{id}", str(task_id)))
            for _ in range(30):
                time.sleep(10)
                s = requests.get(status_url, headers=headers, timeout=30)
                if s.status_code != 200:
                    continue
                kind2, data2, _ = extract_result(s, BASE)
                if kind2 == "bytes":
                    path_out = save_bytes(data2, args.output_dir, ".mp4", "grok_video")
                    print(json.dumps({"path": path_out}, ensure_ascii=False))
                    return
                if kind2 == "url":
                    full = absolutize_url(data2, BASE)
                    r = requests.get(full, timeout=180)
                    if r.status_code == 200:
                        path_out = save_bytes(r.content, args.output_dir, ".mp4", "grok_video")
                        print(json.dumps({"path": path_out}, ensure_ascii=False))
                        return
            print("视频任务超时未完成：" + json.dumps(data, ensure_ascii=False)[:500], file=sys.stderr)
            sys.exit(5)
        print("未解析到视频结果：" + (resp.text[:500] if isinstance(resp.text, str) else ""), file=sys.stderr)
        sys.exit(5)

    print(last_err or "所有视频 endpoint 均不可用", file=sys.stderr)
    sys.exit(4)


if __name__ == "__main__":
    main()
