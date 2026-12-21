#!/usr/bin/env python3
"""Generate the TikZ/pgfplots sources of the figures, the atlas, and the tables.

Standard library only.  Output goes to ``manuscript/figures`` and
``manuscript/tables``.  Run ``verify_manuscript.py`` first: it writes
``ancillary/data/ledger.json`` that this script reads.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ANC = HERE.parent
MAN = ANC.parent
REPO = MAN.parent
sys.path.insert(0, str(REPO / "scripts" / "boundary"))
from upper_bounds import ORDINARY_MAXIMUM as M  # noqa: E402

DCORR = (26, 23, 18, 23, 20, 23, 26, 19)
LED = json.loads((ANC / "data" / "ledger.json").read_text())
LOW = {int(k): v for k, v in LED["lower"].items()}
UPP = {int(k): v for k, v in LED["upper"].items()}
SPECIAL = {int(k): v for k, v in LED["special_upper"].items()}
BRIDGE = {int(k): v for k, v in LED["bridge"].items()}


def U(n):
    return (4 * n * n + 5 * n - DCORR[n % 8]) // 8


def board(n):
    if n <= 50:
        p = REPO / "constructions" / f"n{n:02d}.json"
    else:
        p = REPO / "constructions" / "bridge" / f"n{n}.json"
    return json.loads(p.read_text())["grid"]


def tikz_board(grid, unit, bands=None, band_color="black!14"):
    """Rows of live cells as merged rectangles; optional shaded index bands."""
    n = len(grid)
    out = [f"\\begin{{scope}}[x={unit}cm,y={unit}cm]"]
    out.append(f"\\fill[black!7] (-1,-1) rectangle ({n + 1},{n + 1});")
    out.append(f"\\fill[white] (0,0) rectangle ({n},{n});")
    if bands:
        (r0, r1), (c0, c1) = bands
        out.append(f"\\fill[{band_color}] (0,{n - r1}) rectangle ({n},{n - r0});")
        out.append(f"\\fill[{band_color}] ({c0},0) rectangle ({c1},{n});")
    out.append(f"\\draw[black,line width=.35pt] (0,0) rectangle ({n},{n});")
    for i, row in enumerate(grid):
        y = n - 1 - i
        j = 0
        while j < n:
            if row[j]:
                k = j
                while k + 1 < n and row[k + 1]:
                    k += 1
                out.append(f"\\fill ({j},{y}) rectangle ({k + 1},{y + 1});")
                j = k + 1
            else:
                j += 1
    out.append("\\end{scope}")
    return "\n".join(out)


def figure_boards(name, sizes, labels, unit_cm=4.0):
    parts = ["\\begin{tikzpicture}"]
    x = 0.0
    for n, lab in zip(sizes, labels):
        unit = unit_cm / (n + 2)
        parts.append(f"\\begin{{scope}}[xshift={x:.3f}cm]")
        parts.append(tikz_board(board(n), f"{unit:.4f}"))
        parts.append(f"\\node[align=center,font=\\footnotesize] at ({unit_cm / 2 - unit:.3f},-0.45) {{{lab}}};")
        parts.append("\\end{scope}")
        x += unit_cm + 0.35
    parts.append("\\end{tikzpicture}")
    (MAN / "figures" / name).write_text("\n".join(parts) + "\n")


def figure_density():
    ns = range(7, 51)
    m = " ".join(f"({n},{M[n] / n ** 2:.5f})" for n in ns)
    u = " ".join(f"({n},{U(n) / n ** 2:.5f})" for n in range(14, 51))
    at_u = " ".join(f"({n},{LOW[n] / n ** 2:.5f})" for n in ns if n < 14 or LOW[n] == U(n))
    below = " ".join(f"({n},{LOW[n] / n ** 2:.5f})" for n in ns if n >= 14 and LOW[n] < U(n))
    tex = rf"""\begin{{tikzpicture}}
\begin{{axis}}[width=.93\textwidth,height=6.4cm,xlabel={{$n$}},ylabel={{population$/n^2$}},
 xmin=6,xmax=51,ymin=0.495,ymax=0.585,grid=both,grid style={{black!10}},
 legend style={{font=\footnotesize,at={{(0.98,0.97)}},anchor=north east,draw=black!30}},
 tick label style={{font=\footnotesize}},label style={{font=\small}}]
\addplot[black!55,thick,mark=none] coordinates {{{m}}};
\addlegendentry{{unrestricted optimum $M(n)$}}
\addplot[black,thick,dashed,mark=none] coordinates {{{u}}};
\addlegendentry{{boundary bound $U(n)$}}
\addplot[only marks,mark=*,mark size=1.5pt,black] coordinates {{{at_u}}};
\addlegendentry{{$C(n)$}}
\addplot[only marks,mark=o,mark size=1.6pt,black] coordinates {{{below}}};
\addlegendentry{{$C(n)=U(n)-1$}}
\end{{axis}}
\end{{tikzpicture}}
"""
    (MAN / "figures" / "fig_bounds_density.tex").write_text(tex)


def figure_excess():
    vals = {1: 0, **LOW, **BRIDGE}
    pts = " ".join(f"({n},{vals[n] - n * (n + 1) // 2})" for n in sorted(vals))
    line = " ".join(f"({n},{n / 8 - 3.25:.3f})" for n in (35, 65))
    tex = rf"""\begin{{tikzpicture}}
\begin{{axis}}[width=.88\textwidth,height=5.2cm,xlabel={{$n$}},
 ylabel={{$C(n)-n(n+1)/2$}},xmin=0,xmax=66,ymin=-5,ymax=6,
 ytick={{-4,-2,0,2,4}},xtick={{1,10,20,...,60}},grid=both,grid style={{black!10}},
 tick label style={{font=\footnotesize}},label style={{font=\small}}]
\addplot[black!45,thick,mark=none] coordinates {{{line}}};
\addplot[only marks,mark=*,mark size=1.3pt,black] coordinates {{{pts}}};
\end{{axis}}
\end{{tikzpicture}}
"""
    (MAN / "figures" / "fig_excess.tex").write_text(tex)


def figure_band(data="families.json", fam_id="base_r5", out="fig_band_family.tex", sizes=((1, 5.6), (2, 6.6))):
    fams = json.loads((ANC / "data" / data).read_text())
    fam = next(f for f in fams if f["id"] == fam_id)
    seed = [[1 if ch == "#" else 0 for ch in r] for r in fam["seed_rows"]]
    rs, cs, p = fam["row_start"], fam["column_start"], fam["period"]

    def f(i, h, k):
        return i if i < h else (h + ((i - h) % p) if i < h + p * k else i - p * (k - 1))

    def build(k):
        n = len(seed) + p * (k - 1)
        return [[seed[f(i, rs, k)][f(j, cs, k)] for j in range(n)] for i in range(n)]

    parts = ["\\begin{tikzpicture}"]
    x = 0.0
    for k, unit_cm in sizes:
        g = build(k)
        n = len(g)
        unit = unit_cm / (n + 2)
        band = ((rs, rs + p * k), (cs, cs + p * k))
        parts.append(f"\\begin{{scope}}[xshift={x:.3f}cm]")
        parts.append(tikz_board(g, f"{unit:.4f}", bands=band))
        lab = f"$k={k}$, $n={n}$, population ${sum(map(sum, g))}$"
        parts.append(f"\\node[font=\\footnotesize] at ({unit_cm / 2 - unit:.3f},-0.45) {{{lab}}};")
        parts.append("\\end{scope}")
        x += unit_cm + 0.6
    parts.append("\\end{tikzpicture}")
    (MAN / "figures" / out).write_text("\n".join(parts) + "\n")


def table_ledger():
    def row(n):
        mark = "$^{\\dagger}$" if n in SPECIAL else ""
        assert LOW[n] == UPP[n]
        return f"{n} & {LOW[n]}{mark} & {M[n]} & {U(n)}"
    left = list(range(18, 35))
    right = list(range(35, 51))
    lines = []
    for i, n in enumerate(left):
        r = row(right[i]) if i < len(right) else "& & &"
        lines.append(row(n) + " & & " + r + " \\\\")
    head = "$n$ & $C(n)$ & $M(n)$ & $U(n)$"
    tex = ("\\begin{tabular}{@{}rlrr@{\\hspace{2.4em}}c@{\\hspace{2.4em}}rlrr@{}}\n\\toprule\n"
           + head + " & & " + head + " \\\\\n\\midrule\n" + "\n".join(lines)
           + "\n\\bottomrule\n\\end{tabular}\n")
    (MAN / "tables" / "bounds_18_50.tex").write_text(tex)


def tile_counts(f):
    seed = [[1 if ch == "#" else 0 for ch in r] for r in f["seed_rows"]]
    p, rs, cs, n0 = f["period"], f["row_start"], f["column_start"], f["seed_n"]
    rr = {"T": (0, rs), "I": (rs, rs + p), "B": (rs + p, n0)}
    cc = {"L": (0, cs), "I": (cs, cs + p), "R": (cs + p, n0)}
    pop = {a + b: sum(seed[i][j] for i in range(*rr[a]) for j in range(*cc[b])) for a in rr for b in cc}
    return (pop["II"], sum(pop[s] for s in ("TI", "IL", "IR", "BI")),
            sum(pop[s] for s in ("TL", "TR", "BL", "BR")))


def table_families16():
    fams = json.loads((ANC / "data" / "families16.json").read_text())
    cells = []
    for f in fams:
        A, B, C = tile_counts(f)
        assert A == 128
        cells.append(f"{f['residue']} & {f['seed_n']} & {f['row_start']} & {B} & {C}")
    lines = [cells[i] + " & & " + cells[i + 8] + " \\\\" for i in range(8)]
    head = "$r$ & $n_0$ & $h$ & $B$ & $C$"
    tex = ("\\begin{tabular}{@{}ccrrr@{\\hspace{2.4em}}c@{\\hspace{2.4em}}ccrrr@{}}\n\\toprule\n"
           + head + " & & " + head + " \\\\\n\\midrule\n" + "\n".join(lines)
           + "\n\\bottomrule\n\\end{tabular}\n")
    (MAN / "tables" / "period16_families.tex").write_text(tex)


def table_families():
    fams = json.loads((ANC / "data" / "families.json").read_text())
    rows = []
    for f in fams:
        seed = [[1 if ch == "#" else 0 for ch in r] for r in f["seed_rows"]]
        p, rs, cs, n0 = f["period"], f["row_start"], f["column_start"], f["seed_n"]
        rr = {"T": (0, rs), "I": (rs, rs + p), "B": (rs + p, n0)}
        cc = {"L": (0, cs), "I": (cs, cs + p), "R": (cs + p, n0)}
        pop = {a + b: sum(seed[i][j] for i in range(*rr[a]) for j in range(*cc[b])) for a in rr for b in cc}
        A = pop["II"]
        B = sum(pop[s] for s in ("TI", "IL", "IR", "BI"))
        C = sum(pop[s] for s in ("TL", "TR", "BL", "BR"))
        name = {"base": "residue", "large": "residue"}[f["id"].split("_")[0]]
        tag = f"{f['residue']}" + ("$'$" if f["id"].startswith("large") else "")
        rows.append(f"{tag} & {n0} & {rs} & {A} & {B} & {C} & {f['deficit']} & "
                    f"{f['local_radius']} \\\\")
    body = "\n".join(rows)
    tex = ("\\begin{tabular}{@{}ccccrrcc@{}}\n\\toprule\n"
           "$r$ & $n_0$ & $h$ & $A$ & $B$ & $C$ & $a_r$ & $R$ \\\\\n\\midrule\n" + body +
           "\n\\bottomrule\n\\end{tabular}\n")
    (MAN / "tables" / "band_families.tex").write_text(tex)


def board_pdf(grid, path, exact):
    """Write a one-page vector PDF of a board (standard library only)."""
    n = len(grid)
    c = 10
    pad = 3
    size = n * c + 2 * pad
    ops = ["0 0 0 rg"]
    for i, r in enumerate(grid):
        y = pad + (n - 1 - i) * c
        j = 0
        while j < n:
            if r[j]:
                k = j
                while k + 1 < n and r[k + 1]:
                    k += 1
                ops.append(f"{pad + j * c} {y} {(k - j + 1) * c} {c} re f")
                j = k + 1
            else:
                j += 1
    lw = 0.014 * size
    if exact:
        ops.append(f"0.086 0.306 0.388 RG {lw:.3f} w [] 0 d")
    else:
        ops.append(f"0.4 0.4 0.4 RG {0.9 * lw:.3f} w [{3 * lw:.2f} {2 * lw:.2f}] 0 d")
    ops.append(f"{pad} {pad} {n * c} {n * c} re S")
    content = "\n".join(ops).encode()
    objs = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {size} {size}] /Contents 4 0 R /Resources << >> >>".encode(),
        b"<< /Length " + str(len(content)).encode() + b" >>\nstream\n" + content + b"\nendstream",
    ]
    out = bytearray(b"%PDF-1.4\n")
    offsets = []
    for i, o in enumerate(objs, 1):
        offsets.append(len(out))
        out += f"{i} 0 obj\n".encode() + o + b"\nendobj\n"
    xref = len(out)
    out += f"xref\n0 {len(objs) + 1}\n0000000000 65535 f \n".encode()
    for off in offsets:
        out += f"{off:010d} 00000 n \n".encode()
    out += f"trailer\n<< /Size {len(objs) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode()
    path.write_bytes(bytes(out))


def figure_atlas():
    """The optimal boards for n = 2..50 and the twelve bridge boards."""
    sizes = list(range(2, 51)) + sorted(BRIDGE)
    folder = MAN / "figures" / "atlas"
    folder.mkdir(parents=True, exist_ok=True)
    for old in folder.glob("n*.pdf"):
        old.unlink()
    lines = []
    for idx, n in enumerate(sizes):
        g = board(n)
        pop = sum(map(sum, g))
        assert pop == (LOW[n] if n <= 50 else U(n))
        board_pdf(g, folder / f"n{n:02d}.pdf", True)
        lab = f"$n={n}$: $C(n)={pop}$"
        lines.append("\\begin{minipage}[t]{.235\\textwidth}\\centering"
                     f"\\includegraphics[width=.92\\linewidth]{{atlas/n{n:02d}.pdf}}\\\\[1pt]"
                     f"{{\\scriptsize {lab}}}\\end{{minipage}}%")
        lines.append("\\par\\medskip\\noindent" if idx % 4 == 3 else "\\hfill%")
    (MAN / "figures" / "atlas.tex").write_text("\\noindent\n" + "\n".join(lines) + "\n")


def main():
    (MAN / "figures").mkdir(exist_ok=True)
    (MAN / "tables").mkdir(exist_ok=True)
    for stale in ("fig_open.tex", "fig_gaps.tex"):
        (MAN / "figures" / stale).unlink(missing_ok=True)
    figure_boards("fig_new_exact.tex", [18, 19, 22, 29],
                  ["$n=18$, $170$", "$n=19$, $188$", "$n=22$, $251$", "$n=29$, $435$"], unit_cm=3.9)
    figure_boards("fig_late.tex", [26, 27, 28, 34],
                  [f"$n={n}$, ${LOW[n]}$" for n in (26, 27, 28, 34)], unit_cm=3.9)
    figure_density()
    figure_excess()
    figure_band()
    figure_band("families16.json", "p16_r9", "fig_band16_family.tex", sizes=((1, 6.0), (2, 7.2)))
    table_ledger()
    figure_atlas()
    table_families()
    table_families16()
    print("figures and tables written to", MAN)


if __name__ == "__main__":
    main()
