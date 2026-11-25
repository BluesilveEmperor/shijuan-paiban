# -*- coding: utf-8 -*-
"""Step 2: send mineru-extracted images to UnDepict -> SMILES.

Usage:
    python step2_undepict_recognize.py <image_path> [--model UnDepict]
    # single image test via /v1/segment (recognize_crops=true)
"""
import argparse
import json
import sys
import time
from pathlib import Path

import requests

API_BASE = "https://chemlabagent.xmu.edu.cn/undepict/api"
API_KEY = "ud_live_2b7d193bed39949b775f357c4a7efba246a4846f6330da90"

HEADERS = {"Authorization": f"Bearer {API_KEY}"}


def segment_and_recognize(image_path: Path, model: str = "UnDepict",
                          confidence: float = 0.5, timeout: float = 180.0) -> dict:
    with image_path.open("rb") as fh:
        resp = requests.post(
            f"{API_BASE}/v1/segment",
            headers=HEADERS,
            files={"file": (image_path.name, fh, "application/octet-stream")},
            data={
                "confidence": str(confidence),
                "recognize_crops": "true",
                "model": model,
            },
            timeout=timeout,
        )
    resp.raise_for_status()
    return resp.json()


def recognize_direct(image_path: Path, model: str = "UnDepict", timeout: float = 120.0) -> dict:
    """POST /v1/recognize - bypass detection, treat whole image as one molecule."""
    with image_path.open("rb") as fh:
        resp = requests.post(
            f"{API_BASE}/v1/recognize",
            headers=HEADERS,
            files={"file": (image_path.name, fh, "application/octet-stream")},
            data={"model": model, "include_molfile": "false"},
            timeout=timeout,
        )
    resp.raise_for_status()
    return resp.json()


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("image", help="path to image file")
    ap.add_argument("--model", default="UnDepict")
    ap.add_argument("--confidence", type=float, default=0.5)
    ap.add_argument("--mode", choices=["segment", "recognize"], default="segment",
                    help="segment: detect+recognize (default); recognize: whole image as one molecule")
    args = ap.parse_args()

    image_path = Path(args.image)
    if not image_path.exists():
        print(f"[ERR] not found: {image_path}")
        sys.exit(1)

    t0 = time.time()
    try:
        if args.mode == "recognize":
            result = recognize_direct(image_path, args.model)
        else:
            result = segment_and_recognize(image_path, args.model, args.confidence)
    except requests.HTTPError as e:
        body = e.response.text[:2000]
        print(f"[ERR] HTTP {e.response.status_code}: {body}")
        sys.exit(2)

    elapsed = time.time() - t0
    # pretty print without crop_base64 payloads
    slim = json.loads(json.dumps(result))
    for r in slim.get("regions", []) or []:
        r.pop("crop_base64", None)
    slim.pop("crops_base64", None)
    print(json.dumps(slim, ensure_ascii=False, indent=2))
    print(f"[INFO] elapsed: {elapsed:.1f}s, regions: {len(slim.get('regions') or [])}")


if __name__ == "__main__":
    main()
