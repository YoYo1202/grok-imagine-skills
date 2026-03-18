#!/usr/bin/env python3
import os
import json
import base64
import argparse
from pathlib import Path
from urllib.parse import urlparse
import time
import requests


def join_base_endpoint(base: str, endpoint: str) -> str:
    base = base.rstrip('/')
    if base.endswith('/v1') and endpoint.startswith('/v1/'):
        return base + endpoint[len('/v1'):]
    return base + endpoint


def origin_from_base(base: str) -> str:
    p = urlparse(base)
    if not p.scheme or not p.netloc:
        return base.rstrip('/')
    return f"{p.scheme}://{p.netloc}"


def absolutize(base: str, maybe_url: str) -> str:
    if not maybe_url:
        return maybe_url
    if maybe_url.startswith('http://') or maybe_url.startswith('https://'):
        return maybe_url
    origin = origin_from_base(base)
    if not maybe_url.startswith('/'):
        maybe_url = '/' + maybe_url
    # also support dropping /v1 later if needed
    return origin + maybe_url


def download_with_fallbacks(base: str, key: str, rel_or_abs: str) -> bytes:
    origin = origin_from_base(base)

    candidates = []
    if rel_or_abs.startswith('http://') or rel_or_abs.startswith('https://'):
        candidates.append(rel_or_abs)
        parsed = urlparse(rel_or_abs)
        if parsed.path.startswith('/v1/'):
            candidates.append(f"{parsed.scheme}://{parsed.netloc}" + parsed.path[len('/v1'):])
    else:
        if not rel_or_abs.startswith('/'):
            rel_or_abs = '/' + rel_or_abs
        candidates.append(origin + rel_or_abs)
        if rel_or_abs.startswith('/v1/'):
            candidates.append(origin + rel_or_abs[len('/v1'):])

    last = None
    for u in candidates:
        r = requests.get(u, headers={'Authorization': f'Bearer {key}'}, timeout=300)
        ct = (r.headers.get('content-type') or '').lower()
        if r.status_code == 200 and ('video/' in ct or u.lower().endswith(('.mp4','.webm','.mov')) or len(r.content) > 1024*50):
            return r.content
        last = (u, r.status_code, r.headers.get('content-type'), r.text[:200])

    raise SystemExit(f"Failed to download video. Last error: {last}")


def try_post_json(url: str, key: str, payload: dict):
    r = requests.post(url, headers={'Authorization': f'Bearer {key}', 'Content-Type': 'application/json'}, data=json.dumps(payload), timeout=600)
    return r


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--prompt', required=True)
    ap.add_argument('--size', default='1280x720')
    ap.add_argument('--duration', type=int, default=4)
    ap.add_argument('--n', type=int, default=1)
    ap.add_argument('--output-dir', default='/root/.openclaw/workspace/out')
    ap.add_argument('--poll-seconds', type=int, default=2)
    ap.add_argument('--timeout-seconds', type=int, default=600)
    args = ap.parse_args()

    base = os.getenv('GROK_API_BASE')
    key = os.getenv('GROK_API_KEY')
    model = os.getenv('GROK_VIDEO_MODEL', 'grok-imagine-1.0-video')

    if not base or not key:
        raise SystemExit('Missing GROK_API_BASE or GROK_API_KEY env var')

    # Endpoint candidates (many proxies differ)
    endpoint_env = os.getenv('GROK_VIDEO_ENDPOINT')
    candidates = [endpoint_env] if endpoint_env else []
    candidates += ['/v1/videos/generations', '/v1/video/generations', '/v1/videos/create']

    payload = {
        'model': model,
        'prompt': args.prompt,
        'n': args.n,
        'size': args.size,
        'duration': args.duration,
    }

    last_err = None
    resp = None
    used_url = None

    for ep in [c for c in candidates if c]:
        url = join_base_endpoint(base, ep)
        r = try_post_json(url, key, payload)
        if r.status_code < 400:
            resp = r
            used_url = url
            break
        last_err = (url, r.status_code, r.text[:300])

    if resp is None:
        raise SystemExit(f"All endpoints failed. Last error: {last_err}")

    data = resp.json() if resp.headers.get('content-type','').startswith('application/json') else {}

    outdir = Path(args.output_dir)
    outdir.mkdir(parents=True, exist_ok=True)

    # 1) Direct base64
    if isinstance(data, dict):
        # common: { data: [ { b64_json: ... } ] }
        items = data.get('data')
        if items and isinstance(items, list) and items[0].get('b64_json'):
            b = base64.b64decode(items[0]['b64_json'])
            path = outdir / 'grok_video_1.mp4'
            path.write_bytes(b)
            print(str(path))
            return
        # common: { data: [ { url: ... } ] }
        if items and isinstance(items, list) and items[0].get('url'):
            vid = download_with_fallbacks(base, key, items[0]['url'])
            path = outdir / 'grok_video_1.mp4'
            path.write_bytes(vid)
            print(str(path))
            return

        # 2) Async task id
        task_id = data.get('id') or data.get('task_id') or data.get('taskId')
        status_tpl = os.getenv('GROK_VIDEO_STATUS_ENDPOINT_TEMPLATE', '/v1/tasks/{id}')
        if task_id:
            status_url = join_base_endpoint(base, status_tpl.replace('{id}', str(task_id)))
            start = time.time()
            while time.time() - start < args.timeout_seconds:
                sr = requests.get(status_url, headers={'Authorization': f'Bearer {key}'}, timeout=120)
                if sr.status_code >= 400:
                    raise SystemExit(f"Status poll failed HTTP {sr.status_code}: {sr.text[:300]}")
                sd = sr.json()
                # try find output
                items = sd.get('data') or sd.get('output') or sd.get('result')
                if isinstance(items, list) and items and isinstance(items[0], dict):
                    if items[0].get('url'):
                        vid = download_with_fallbacks(base, key, items[0]['url'])
                        path = outdir / 'grok_video_1.mp4'
                        path.write_bytes(vid)
                        print(str(path))
                        return
                    if items[0].get('b64_json'):
                        vid = base64.b64decode(items[0]['b64_json'])
                        path = outdir / 'grok_video_1.mp4'
                        path.write_bytes(vid)
                        print(str(path))
                        return
                # also check top-level url
                for k in ['url','video_url','videoUrl']:
                    if sd.get(k):
                        vid = download_with_fallbacks(base, key, sd[k])
                        path = outdir / 'grok_video_1.mp4'
                        path.write_bytes(vid)
                        print(str(path))
                        return
                time.sleep(args.poll_seconds)

            raise SystemExit(f"Timed out waiting for video task {task_id}. Endpoint used: {used_url}")

    raise SystemExit(f"Unrecognized response format from {used_url}: {resp.text[:500]}")


if __name__ == '__main__':
    main()
