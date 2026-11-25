# -*- coding: utf-8 -*-
"""Step 1: MinerU PDF -> Markdown + images (hybrid pipeline test)."""
import sys
import time
from pathlib import Path

from mineru import MinerU

PDF_DIR = Path(r"D:\Documents\01_Study_Research\高中化学\Test_ps")
OUT_DIR = Path(r"D:\Documents\02_Programming\Skill-Projects\shijuan-paiban\tests\hybrid_mineru_undepict")
TOKEN = "sk-HcyZud2juThAaH4sVmL8GnCQVQo61fkD6KL1Bm83WaJLr3Kj"

# 单卷测试：湖丽衢三地市
PDF_NAME = "化学卷-2504湖丽衢三地市.pdf"


def main() -> None:
    pdf_path = PDF_DIR / PDF_NAME
    if not pdf_path.exists():
        print(f"[ERR] not found: {pdf_path}")
        sys.exit(1)

    target_dir = OUT_DIR / "mineru_out"
    target_dir.mkdir(parents=True, exist_ok=True)

    client = MinerU(token=TOKEN)
    t0 = time.time()
    print(f"[INFO] extracting: {pdf_path.name} ({pdf_path.stat().st_size} bytes)")
    results = list(
        client.extract_batch(
            sources=[str(pdf_path)],
            model="vlm",      # 精准模式
            ocr=True,
            formula=True,
            timeout=1800,
        )
    )
    print(f"[INFO] extract done in {time.time() - t0:.1f}s, results: {len(results)}")

    for r in results:
        if r.error:
            print(f"[ERR] {r.filename}: {r.error}")
            continue
        saved = r.save_all(str(target_dir))
        print(f"[OK] {r.filename} -> {saved}")
        # save_all 解压后的结构打印
        for p in sorted(target_dir.rglob("*")):
            if p.is_file():
                print(f"    {p.relative_to(target_dir)} ({p.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
