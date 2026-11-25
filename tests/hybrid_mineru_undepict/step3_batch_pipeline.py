# -*- coding: utf-8 -*-
"""Step 3: batch hybrid pipeline - all mineru images -> UnDepict -> SMILES report.

For every image extracted by mineru:
  POST /v1/segment (recognize_crops=true, model=UnDepict)
  -> regions with SMILES (empty for non-molecule figures: apparatus, plots, cells...)

Outputs:
  undepict_results.json  - raw slim results per image
  report.md              - human-readable summary (image -> question context -> SMILES)
"""
import json
import re
import time
from pathlib import Path

import requests

HERE = Path(__file__).resolve().parent
MINERU_OUT = HERE / "mineru_out"
IMAGES_DIR = MINERU_OUT / "images"
MD_PATH = MINERU_OUT / "full.md"

API_BASE = "https://chemlabagent.xmu.edu.cn/undepict/api"
API_KEY = "ud_live_2b7d193bed39949b775f357c4a7efba246a4846f6330da90"
HEADERS = {"Authorization": f"Bearer {API_KEY}"}

MAX_RETRIES = 3
PAUSE_BETWEEN = 1.5  # keep well below 20 RPM


def segment_image(image_path: Path, confidence: float = 0.5) -> dict:
    """POST /v1/segment with retries on 429/503 (per docs Retry-After)."""
    for attempt in range(MAX_RETRIES + 1):
        with image_path.open("rb") as fh:
            resp = requests.post(
                f"{API_BASE}/v1/segment",
                headers=HEADERS,
                files={"file": (image_path.name, fh, "application/octet-stream")},
                data={"confidence": str(confidence),
                      "recognize_crops": "true",
                      "model": "UnDepict"},
                timeout=180,
            )
        if resp.status_code in (429, 503) and attempt < MAX_RETRIES:
            wait = int(resp.headers.get("Retry-After", 2 ** (attempt + 1)))
            time.sleep(min(wait, 30))
            continue
        resp.raise_for_status()
        return resp.json()
    raise RuntimeError(f"max retries exceeded for {image_path.name}")


def slim_result(result: dict) -> dict:
    """Drop base64 crops, keep everything else."""
    slim = json.loads(json.dumps(result))
    for r in slim.get("regions", []) or []:
        r.pop("crop_base64", None)
    return slim


def build_question_map(md_text: str) -> dict:
    """Map image filename -> owning question number in the markdown.

    Rules (exam figures usually sit right before the stem of the question they
    belong to, or inside the question body):
      1. caption line right after the image ("第18题图3") wins;
      2. else if a question header starts within 2 lines after the image -> next;
      3. else -> the question we are currently inside (preceding header).
    """
    lines = md_text.splitlines()
    img_pattern = re.compile(r"!\[\]\(images/([0-9a-f]+\.jpg)\)")
    q_header = re.compile(r"^(\d{1,2})[.．（(]")
    caption = re.compile(r"第\s*(\d{1,2})\s*题")

    images_at: list = []  # (line_idx, filename)
    headers_at: list = []  # line_idx
    for i, line in enumerate(lines):
        m = q_header.match(line.strip())
        if m:
            headers_at.append(i)
        for img in img_pattern.findall(line):
            images_at.append((i, img))

    qmap: dict = {}
    for i, img in images_at:
        # rule 1: caption within 2 lines after the image
        owner = None
        for j in range(i + 1, min(i + 3, len(lines))):
            cm = caption.search(lines[j])
            if cm:
                owner = f"第{cm.group(1)}题"
                break
        # rule 2: next question header within 2 lines after the image
        if owner is None:
            for h in headers_at:
                if i < h <= i + 2:
                    owner = f"第{q_header.match(lines[h].strip()).group(1)}题"
                    break
        # rule 3: preceding header
        if owner is None:
            prev = [h for h in headers_at if h < i]
            owner = f"第{q_header.match(lines[prev[-1]].strip()).group(1)}题" if prev else "前言"
        qmap[img] = owner
    return qmap


def main() -> None:
    import sys
    from_cache = "--from-cache" in sys.argv

    md_text = MD_PATH.read_text(encoding="utf-8")
    qmap = build_question_map(md_text)

    images = sorted(IMAGES_DIR.glob("*.jpg"))

    if from_cache:
        out_json = HERE / "undepict_results.json"
        all_results = json.loads(out_json.read_text(encoding="utf-8"))
        print(f"[INFO] cached mode, {len(all_results)} results loaded")
    else:
        print(f"[INFO] {len(images)} images to process")
        all_results: dict = {}
        for idx, img in enumerate(images, 1):
            t0 = time.time()
            try:
                raw = segment_image(img)
            except Exception as e:  # noqa: BLE001
                print(f"[{idx}/{len(images)}] {img.name} ERROR: {e}")
                all_results[img.name] = {"error": str(e)}
                continue
            slim = slim_result(raw)
            regions = slim.get("regions") or []
            smiles_list = [
                (r.get("recognition") or {}).get("smiles")
                for r in regions
            ]
            all_results[img.name] = slim
            print(f"[{idx}/{len(images)}] {img.name[:16]}... "
                  f"regions={len(regions)} smiles={smiles_list} ({time.time() - t0:.1f}s)")
            time.sleep(PAUSE_BETWEEN)

        # save raw slim json
        out_json = HERE / "undepict_results.json"
        out_json.write_text(json.dumps(all_results, ensure_ascii=False, indent=2),
                            encoding="utf-8")

    # build report
    lines = ["# Hybrid pipeline test report: mineru + unidepict",
             "",
             f"- Source PDF: 化学卷-2504湖丽衢三地市.pdf",
             f"- Images processed: {len(images)}",
             f"- Generated: {time.strftime('%Y-%m-%d %H:%M:%S')}",
             "",
             "| # | image (context) | regions | SMILES |",
             "|---|---|---|---|"]
    for i, img in enumerate(images, 1):
        r = all_results.get(img.name, {})
        if "error" in r:
            lines.append(f"| {i} | {img.name[:20]}… ({qmap.get(img.name, '?')}) | ERR | {r['error'][:60]} |")
            continue
        regions = r.get("regions") or []
        smiles = "; ".join(
            (reg.get("recognition") or {}).get("smiles") or "?"
            for reg in regions
        ) or "—"
        lines.append(f"| {i} | {qmap.get(img.name, '?')} ({img.name[:12]}…) "
                     f"| {len(regions)} | `{smiles}` |")
    lines += ["", f"Raw JSON: {out_json.name}"]
    (HERE / "report.md").write_text("\n".join(lines), encoding="utf-8")
    print(f"[OK] report -> {HERE / 'report.md'}")


if __name__ == "__main__":
    main()
