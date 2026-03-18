#!/usr/bin/env python3
import os
import json
import base64
import argparse
from pathlib import Path
from urllib.parse import urlparse
import requests


def join_base_endpoint(base: str, endpoint: str) -> str:
    base = base.rstrip('/')
    # If base already ends with /v1, and endpoint starts with /v1, avoid duplication
    if base.endswith('/v1') and endpoint.startswith('/v1/'):
        return base + endpoint[len('/v1'):]  # keep single /v1
    return base + endpoint


def origin_from_base(base: str) -> str:
    p = urlparse(base)
    if not p.scheme or not p.netloc:
        return base.rstrip('/')
    return f"{p.scheme}://{p.netloc}"


def absolutize_url(base: str, maybe_url: str) -> str:
    """Convert relative url/path into absolute URL.

    This proxy returns image url like `/v1/files/image/xxx.jpg` but the actual
    downloadable route seems to be `/files/image/xxx.jpg` (no /v1), or the API
    can return b64_json when `response_format=b64_json`.
    """
    if not maybe_url:
        return maybe_url
    if maybe_url.startswith('http://') or maybe_url.startswith('https://'):
        return maybe_url

    origin = origin_from_base(base)
    path = maybe_url
    if not path.startswith('/'):
        path = '/' + path

    # If path starts with /v1/, also try without /v1/ later
    return origin + path


def download_with_fallbacks(base: str, key: str, rel_or_abs: str) -> bytes:
    origin = origin_from_base(base)

    candidates = []
    if rel_or_abs.startswith('http://') or rel_or_abs.startswith('https://'):
        candidates.append(rel_or_abs)
    else:
        if not rel_or_abs.startswith('/'):
            rel_or_abs = '/' + rel_or_abs
        candidates.append(origin + rel_or_abs)

    # Fallback: drop leading /v1
    if rel_or_abs.startswith('/v1/'):
        candidates.append(origin + rel_or_abs[len('/v1'):])

    last_err = None
    for u in candidates:
        try:
            r = requests.get(u, headers={'Authorization': f'Bearer {key}'}, timeout=180)
            if r.status_code == 200 and (r.headers.get('content-type','').startswith('image/') or len(r.content) > 4096):
                return r.content
            last_err = (u, r.status_code, r.headers.get('content-type'), r.text[:200])
        except Exception as e:
            last_err = (u, str(e))

    raise SystemExit(f"Failed to download image. Last error: {last_err}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--prompt', required=True)
    ap.add_argument('--size', default='1024x1024')
    ap.add_argument('--n', type=int, default=1)
    ap.add_argument('--output-dir', default='/root/.openclaw/workspace/out')
    args = ap.parse_args()

    base = os.getenv('GROK_API_BASE')
    key = os.getenv('GROK_API_KEY')
    model = os.getenv('GROK_IMAGE_MODEL', 'grok-imagine-1.0')
    endpoint = os.getenv('GROK_IMAGE_ENDPOINT', '/v1/images/generations')

    if not base or not key:
        raise SystemExit('Missing GROK_API_BASE or GROK_API_KEY env var')

    url = join_base_endpoint(base, endpoint)
    headers = {
        'Authorization': f'Bearer {key}',
        'Content-Type': 'application/json'
    }

    payload = {
        'model': model,
        'prompt': args.prompt,
        'n': args.n,
        'size': args.size,
        # Ask for base64 directly to avoid proxy file routes
        'response_format': 'b64_json'
    }

    r = requests.post(url, headers=headers, data=json.dumps(payload), timeout=180)
    if r.status_code >= 400:
        raise SystemExit(f'HTTP {r.status_code}: {r.text}')

    data = r.json()
    items = data.get('data') or []
    if not items:
        raise SystemExit(f'No images in response: {data}')

    outdir = Path(args.output_dir)
    outdir.mkdir(parents=True, exist_ok=True)

    saved = []
    for i, item in enumerate(items, 1):
        b64 = item.get('b64_json')
        url_item = item.get('url')
        if b64:
            img = base64.b64decode(b64)
            path = outdir / f'grok_{i}.jpg'
            path.write_bytes(img)
            saved.append(str(path))
        elif url_item:
            img = download_with_fallbacks(base, key, url_item)
            path = outdir / f'grok_{i}.jpg'
            path.write_bytes(img)
            saved.append(str(path))
        else:
            raise SystemExit(f'Unknown image format: {item}')

    print('\n'.join(saved))


if __name__ == '__main__':
    main()
