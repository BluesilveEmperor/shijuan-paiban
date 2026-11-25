# -*- coding: utf-8 -*-
"""Step 4: render UnDepict SMILES results as LaTeX standalone documents.

Pipeline (all local):
  undepict_results.json -> RDKit 2D coords + Kekule -> TikZ code
  -> one standalone .tex per molecule -> xelatex -> cropped PDF
  -> catalog.tex overview (question context + SMILES + structure)

Style: skeletal formulas (implicit carbons, heteroatom labels OH/NH2/F/...,
Kekule rings = alternating double bonds, matches Chinese exam conventions).
"""
import json
import re
import subprocess
import sys
from pathlib import Path

from rdkit import Chem
from rdkit.Chem import AllChem

HERE = Path(__file__).resolve().parent
RESULTS_JSON = HERE / "undepict_results.json"
TEX_DIR = HERE / "smiles_tex"
PDF_DIR = HERE / "smiles_pdf"

SCALE = 0.55  # cm per coord unit (RDKit bond ~1.5 units -> ~0.83 cm)
LINE_W = 0.9
DOUBLE_DIST = 2.2
LABEL_SHORTEN = 3.5  # pt, shorten bond at labeled-atom end


def collect_smiles() -> list:
    """Flatten undepict_results.json -> [(question_ctx, smiles), ...]."""
    data = json.loads(RESULTS_JSON.read_text(encoding="utf-8"))
    md_text = (HERE / "mineru_out" / "full.md").read_text(encoding="utf-8")
    sys.path.insert(0, str(HERE))
    from step3_batch_pipeline import build_question_map
    qmap = build_question_map(md_text)

    out = []
    for img_name, res in sorted(data.items()):
        if "error" in res:
            continue
        q = qmap.get(img_name, "?")
        for reg in res.get("regions", []) or []:
            rec = reg.get("recognition") or {}
            smi = rec.get("smiles")
            if smi and rec.get("structure", {}).get("smiles_complete", True):
                out.append((f"{q}", smi))
    # dedupe preserving order
    seen = set()
    uniq = []
    for ctx, smi in out:
        if smi not in seen:
            seen.add(smi)
            uniq.append((ctx, smi))
    return uniq


def atom_label(atom: Chem.Atom) -> str:
    """Skeletal-style label: '' for implicit carbons, else element + H + charge.

    Correct skeletal convention: N with 2 H -> "NH2", O with 1 H -> "OH", etc.
    """
    sym = atom.GetSymbol()
    charge = atom.GetFormalCharge()
    if sym == "C" and charge == 0:
        return ""  # hidden carbon (skeletal)
    n_h = atom.GetTotalNumHs()
    label = sym
    if n_h >= 1:
        label += "H" + (f"$_{{{n_h}}}$" if n_h > 1 else "")
    if charge != 0:
        sign = "+" if charge > 0 else "-"
        mag = str(abs(charge)) if abs(charge) > 1 else ""
        label += f"$^{{{mag}{sign}}}$"
    return label


def mol_to_tikz(smi: str) -> str:
    """SMILES -> tikzpicture code (skeletal, Kekule bonds)."""
    mol = Chem.MolFromSmiles(smi)
    if mol is None:
        raise ValueError(f"cannot parse SMILES: {smi}")
    AllChem.Compute2DCoords(mol)
    kek = Chem.Mol(mol)
    Chem.Kekulize(kek, clearAromaticFlags=True)

    conf = mol.GetConformer()
    n = mol.GetNumAtoms()
    coords = [(conf.GetAtomPosition(i).x, conf.GetAtomPosition(i).y) for i in range(n)]
    labels = [atom_label(mol.GetAtomWithIdx(i)) for i in range(n)]

    # normalize: center at origin, keep y-up (TikZ y-up matches RDKit screen coords)
    xs = [c[0] for c in coords]
    ys = [c[1] for c in coords]
    cx, cy = sum(xs) / n, sum(ys) / n

    lines = []
    # atoms
    for i in range(n):
        x = (coords[i][0] - cx) * SCALE
        y = (coords[i][1] - cy) * SCALE
        if labels[i]:
            lines.append(f"  \\node[atom] (a{i}) at ({x:.2f},{y:.2f}) {{{labels[i]}}};")
        else:
            lines.append(f"  \\coordinate (a{i}) at ({x:.2f},{y:.2f});")
    # bonds
    for b in kek.GetBonds():
        i, j = b.GetBeginAtomIdx(), b.GetEndAtomIdx()
        bt = b.GetBondTypeAsDouble()
        # TikZ: "shorten <" = path START (atom i), "shorten >" = path END (atom j)
        si = "shorten <=%.1fpt" % LABEL_SHORTEN if labels[i] else ""
        sj = "shorten >=%.1fpt" % LABEL_SHORTEN if labels[j] else ""
        opts = [f"line width={LINE_W}pt"]
        if si:
            opts.append(si)
        if sj:
            opts.append(sj)
        if bt == 2.0:
            opts.append(f"double, double distance={DOUBLE_DIST}pt")
        elif bt == 3.0:
            opts.append(f"double, double distance={DOUBLE_DIST}pt")
        style = f"[{', '.join(opts)}]"
        lines.append(f"  \\draw{style} (a{i}) -- (a{j});")
        if bt == 3.0:  # center line for triple bonds
            opts2 = [f"line width={LINE_W}pt"]
            if si:
                opts2.append(si)
            if sj:
                opts2.append(sj)
            lines.append(f"  \\draw[{', '.join(opts2)}] (a{i}) -- (a{j});")
    body = "\n".join(lines)
    return ("\\begin{tikzpicture}[atom/.style={font=\\small, inner sep=0.6pt}]\n"
            f"{body}\n"
            "\\end{tikzpicture}")


STANDALONE_TEMPLATE = """\\documentclass{{standalone}}
\\usepackage{{tikz}}
\\usepackage{{amsmath}}
\\begin{{document}}
{tikz}
\\end{{document}}
"""


def compile_tex(tex_path: Path, out_dir: Path) -> bool:
    cmd = ["xelatex", "-interaction=nonstopmode",
           "-output-directory", str(out_dir), str(tex_path)]
    r = subprocess.run(cmd, capture_output=True, cwd=str(out_dir), timeout=120)
    pdf = out_dir / (tex_path.stem + ".pdf")
    ok = pdf.exists() and b"Fatal error" not in r.stdout[-2000:]
    if not ok:
        log = (out_dir / (tex_path.stem + ".log"))
        if log.exists():
            err = [l for l in log.read_text(errors="ignore").splitlines()
                   if l.startswith("!")]
            print(f"    [LATEX ERR] {err[:3]}")
    return ok


def main() -> None:
    TEX_DIR.mkdir(exist_ok=True)
    PDF_DIR.mkdir(exist_ok=True)

    entries = collect_smiles()
    print(f"[INFO] {len(entries)} unique SMILES to render")

    catalog_rows = []
    ok_count = 0
    for idx, (ctx, smi) in enumerate(entries, 1):
        name = f"mol_{idx:02d}"
        try:
            tikz = mol_to_tikz(smi)
        except Exception as e:  # noqa: BLE001
            print(f"[{idx}] {name} SKIP ({e})")
            catalog_rows.append((ctx, smi, None))
            continue
        tex = TEX_DIR / f"{name}.tex"
        tex.write_text(STANDALONE_TEMPLATE.format(tikz=tikz), encoding="utf-8")
        # also save bare tikz fragment for the catalog
        (TEX_DIR / f"{name}.tikz.tex").write_text(tikz, encoding="utf-8")
        ok = compile_tex(tex, PDF_DIR)
        status = "OK" if ok else "FAIL"
        if ok:
            ok_count += 1
        print(f"[{idx}/{len(entries)}] {name} {ctx} {status}  {smi}")
        catalog_rows.append((ctx, smi, name if ok else None))

    # catalog overview
    rows = []
    for i, (ctx, smi, name) in enumerate(catalog_rows, 1):
        struct = (f"\\input{{{name}.tikz.tex}}" if name
                  else "\\textit{(render failed)}")
        rows.append(
            f"\\section*{{{i}. {ctx}}}\n"
            f"\\noindent SMILES: \\verb|{smi}|\n\n"
            f"{{\\centering {struct}\\par}}\n\\medskip\n")
    catalog = (
        "\\documentclass[11pt]{article}\n"
        "\\usepackage[margin=2cm]{geometry}\n"
        "\\usepackage{tikz}\n\\usepackage{amsmath}\n"
        "\\usepackage{array}\n"
        "\\tikzset{atom/.style={font=\\small, inner sep=0.6pt}}\n"
        "\\title{mineru + unidepict: SMILES \\LaTeX{} rendering catalog}\n"
        "\\date{\\today}\n"
        "\\begin{document}\n\\maketitle\n" + "\n".join(rows) + "\n\\end{document}\n")
    (TEX_DIR / "catalog.tex").write_text(catalog, encoding="utf-8")
    # compile catalog with cwd=TEX_DIR so \input{...tikz.tex} fragments resolve
    cmd = ["xelatex", "-interaction=nonstopmode",
           "-output-directory", str(PDF_DIR), str(TEX_DIR / "catalog.tex")]
    r = subprocess.run(cmd, capture_output=True, cwd=str(TEX_DIR), timeout=180)
    ok = (PDF_DIR / "catalog.pdf").exists() and b"Fatal error" not in r.stdout[-2000:]
    if not ok:
        log = PDF_DIR / "catalog.log"
        if log.exists():
            err = [l for l in log.read_text(errors="ignore").splitlines()
                   if l.startswith("!")]
            print(f"    [LATEX ERR] {err[:3]}")
    print(f"[INFO] standalone PDFs: {ok_count}/{len(entries)} in {PDF_DIR}")
    print(f"[INFO] catalog: {'OK' if ok else 'FAIL'} -> {PDF_DIR / 'catalog.pdf'}")


if __name__ == "__main__":
    main()
