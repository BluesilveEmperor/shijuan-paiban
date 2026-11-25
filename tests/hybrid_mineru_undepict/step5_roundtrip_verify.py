# -*- coding: utf-8 -*-
"""Step 5: closed-loop verification of the LaTeX-rendered structures.

For each standalone PDF (mol_XX.pdf):
  1. pymupdf -> PNG (300 dpi)
  2. send PNG back to UnDepict /v1/recognize
  3. canonicalize both SMILES with RDKit and compare

A matching round-trip (render -> re-recognize -> same molecule) proves the
LaTeX rendering is chemically faithful.
"""
import json
import sys
import time
from pathlib import Path

import fitz  # pymupdf
import requests
from rdkit import Chem
from rdkit.Chem import rdmolops

HERE = Path(__file__).resolve().parent
PDF_DIR = HERE / "smiles_pdf"
PNG_DIR = HERE / "smiles_png"
RESULTS_JSON = HERE / "undepict_results.json"

API_BASE = "https://chemlabagent.xmu.edu.cn/undepict/api"
API_KEY = "ud_live_2b7d193bed39949b775f357c4a7efba246a4846f6330da90"
HEADERS = {"Authorization": f"Bearer {API_KEY}"}


def collect_smiles() -> list:
    """Reuse step4's collector so PDF index <-> SMILES alignment is guaranteed."""
    sys.path.insert(0, str(HERE))
    from step4_smiles_to_tex import collect_smiles as collect_pairs
    return [smi for _ctx, smi in collect_pairs()]


def pdf_to_png(pdf_path: Path, png_path: Path, dpi: int = 300) -> None:
    doc = fitz.open(pdf_path)
    page = doc[0]
    pix = page.get_pixmap(dpi=dpi)
    pix.save(png_path)
    doc.close()


def recognize_png(png_path: Path) -> str:
    with png_path.open("rb") as fh:
        resp = requests.post(
            f"{API_BASE}/v1/recognize",
            headers=HEADERS,
            files={"file": (png_path.name, fh, "application/octet-stream")},
            data={"model": "UnDepict", "include_molfile": "false"},
            timeout=120,
        )
    resp.raise_for_status()
    return resp.json()["smiles"]


def canon(smi: str):
    m = Chem.MolFromSmiles(smi)
    return Chem.MolToSmiles(m) if m else None


def canon_nostereo(smi: str):
    m = Chem.MolFromSmiles(smi)
    if m is None:
        return None
    Chem.rdmolops.RemoveStereochemistry(m)
    return Chem.MolToSmiles(m)


def main() -> None:
    PNG_DIR.mkdir(exist_ok=True)
    originals = collect_smiles()
    pdfs = sorted(PDF_DIR.glob("mol_*.pdf"))
    print(f"[INFO] {len(pdfs)} PDFs, {len(originals)} original SMILES")

    results = []
    for pdf in pdfs:
        idx = int(pdf.stem.split("_")[1])
        orig = originals[idx - 1]
        png = PNG_DIR / f"{pdf.stem}.png"
        pdf_to_png(pdf, png)
        try:
            rt = recognize_png(png)
        except Exception as e:  # noqa: BLE001
            print(f"[{idx:02d}] {pdf.stem} RECOGNIZE-ERR {e}")
            results.append((pdf.stem, orig, None, "ERROR"))
            continue
        c_orig, c_rt = canon(orig), canon(rt)
        if c_orig == c_rt:
            match = "MATCH"
        elif canon_nostereo(orig) == canon_nostereo(rt):
            match = "MATCH*"  # chemically equivalent, differs only in stereo annotation
        else:
            match = "DIFF"
        results.append((pdf.stem, orig, rt, match))
        print(f"[{idx:02d}] {pdf.stem} {match}\n     orig: {orig}\n     rt  : {rt}")
        time.sleep(1.2)

    n_match = sum(1 for r in results if r[3] == "MATCH")
    print(f"\n[RESULT] {n_match}/{len(results)} round-trip MATCH")

    # dump for report
    out = [{"file": f, "original": o, "roundtrip": rt, "verdict": v}
           for f, o, rt, v in results]
    (HERE / "roundtrip_results.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
