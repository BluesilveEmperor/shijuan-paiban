# -*- coding: utf-8 -*-
"""Step 6: control experiment - RDKit native depiction vs my TikZ depiction.

For the two round-trip DIFF molecules (mol_05 lactam, mol_10 gem-dimethyl),
render the same SMILES with RDKit MolDraw2DCairo (professional depiction),
send to UnDepict, and compare. Distinguishes:
  - OCSR-side limitation (RDKit depiction also misread) vs
  - my TikZ style issue (RDKit depiction round-trips fine).
"""
import time
from pathlib import Path

import requests
from rdkit import Chem
from rdkit.Chem import AllChem
from rdkit.Chem.Draw import rdMolDraw2D

HERE = Path(__file__).resolve().parent
PNG_DIR = HERE / "smiles_png"
CTRL_DIR = HERE / "rdkit_control"

API_BASE = "https://chemlabagent.xmu.edu.cn/undepict/api"
API_KEY = "ud_live_2b7d193bed39949b775f357c4a7efba246a4846f6330da90"
HEADERS = {"Authorization": f"Bearer {API_KEY}"}

CASES = {
    "mol_05": "O=C1CC(c2ccc(F)cc2)C(COc2ccc3c(c2)OCO3)CN1",
    "mol_10": "CC1(C)CCCCC1CO",
}


def rdkit_png(smi: str, path: Path) -> None:
    mol = Chem.MolFromSmiles(smi)
    AllChem.Compute2DCoords(mol)
    d = rdMolDraw2D.MolDraw2DCairo(600, 400)
    rdMolDraw2D.PrepareAndDrawMolecule(d, mol)
    d.FinishDrawing()
    path.write_bytes(d.GetDrawingText())


def recognize(png: Path) -> str:
    with png.open("rb") as fh:
        r = requests.post(
            f"{API_BASE}/v1/recognize",
            headers=HEADERS,
            files={"file": (png.name, fh, "application/octet-stream")},
            data={"model": "UnDepict", "include_molfile": "false"},
            timeout=120,
        )
    r.raise_for_status()
    return r.json()["smiles"]


def canon(smi: str):
    m = Chem.MolFromSmiles(smi)
    return Chem.MolToSmiles(m) if m else None


def main() -> None:
    CTRL_DIR.mkdir(exist_ok=True)
    for name, smi in CASES.items():
        png = CTRL_DIR / f"{name}_rdkit.png"
        rdkit_png(smi, png)
        rt = recognize(png)
        match = "MATCH" if canon(smi) == canon(rt) else "DIFF"
        # my TikZ version's round-trip result for comparison
        mine = recognize(PNG_DIR / f"{name}.png")
        mine_match = "MATCH" if canon(smi) == canon(mine) else "DIFF"
        print(f"{name}: {smi}")
        print(f"  RDKit depiction -> {mine_match if False else match}: {rt}")
        print(f"  TikZ  depiction -> {mine_match}: {mine}\n")
        time.sleep(1.2)


if __name__ == "__main__":
    main()
