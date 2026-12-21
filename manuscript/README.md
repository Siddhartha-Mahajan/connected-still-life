# Extremal Connected Still Lifes in Square Boards (updated manuscript)

This folder holds an updated version of the paper. The original manuscript
(`connected_still_life_final_release/`, August 2026) was not modified.

## Layout of the paper

* Main text, pages 1 to 12: results, model, boundary upper bound, exact values
  through n = 34, values through n = 50, period-eight band families and the
  uniform lower bound, period-sixteen families and the exact formula for
  n >= 35, remarks, acknowledgments, AI declaration, references.
* Appendices: A CAISc 2026 challenge and submissions; B boundary certificate
  data; C details of the specialized closures (n <= 11, 13, 14, 16, 17, 18, 19,
  22, 26, 27, 28, 34); D construction and repair methods; E earlier periodic
  families (pond, capped brick, period 54); F computational certificates; G
  atlas of the optimal boards for n = 2..50 and the bridge boards at
  n = 51..60, 63, 65.

## Contents

| Path | Purpose |
|:--|:--|
| `main.tex`, `main.pdf` | The paper (single author; December 2026) |
| `figures/` | `fig_*.tex` (TikZ/pgfplots), `atlas.tex` and `atlas/*.pdf` (one vector PDF per board), all generated; `periodic_families.pdf` is reused from the first version |
| `tables/` | `bounds_18_50.tex`, `band_families.tex` and `period16_families.tex`, all generated |
| `ancillary/data/families.json` | The nine period-eight band-family seeds |
| `ancillary/data/families16.json` | The sixteen period-sixteen seeds, converted from `../data/period16_families.json` |
| `ancillary/data/ledger.json` | Values for 2 <= n <= 50 and the bridge boards (written by the audit script) |
| `ancillary/scripts/verify_manuscript.py` | Independent audit (standard library only) |
| `ancillary/scripts/make_figures.py` | Regenerates figures, the atlas, and tables from the ledger |
| `ancillary/AUDIT_RESULTS.txt` | Output of the last audit run |
| `MANIFEST.sha256` | SHA-256 of every file in this folder except itself |

The boards are read from the repository (`../constructions/` and
`../constructions/bridge/`). The copies that earlier versions kept under
`ancillary/constructions/` were removed because the repository boards now
equal or exceed all of them.

## Build and audit

```sh
cd manuscript
python3 ancillary/scripts/verify_manuscript.py   # boards, ledger, band families
python3 ancillary/scripts/make_figures.py        # figures, atlas, tables
tectonic main.tex                                # or: pdflatex main.tex (twice)
```

The paper needs the packages of the first version plus `pgfplots`.

## What changed in the December 2026 version

* C(n) is determined for every n. The values through n = 50 are all exact,
  and C(n) = floor((4n^2 + 5n - d[n mod 8])/8) for every n >= 35, with
  d = (26, 23, 18, 23, 20, 23, 26, 19).
* The residue-seven correction d_7 moves from 11 to 19 (a depth-six lift with
  positive slack).
* New finite closures at n = 26, 27, 28, 34. C(34) = 596 is one below the
  formula, so the threshold n >= 35 is sharp.
* Sixteen period-sixteen band families, one for each residue modulo sixteen,
  attain the upper bound. The paper's connectivity lemma and stability argument
  are reused with period 16, and the audit script certifies all sixteen.
* The AI declaration now names Google's Gemini (Neon, Hydrogen, and Carbon),
  run in Google Antigravity, for completing the proof in this version.
* The open-interval ledger, the gap figure and the figure of boards at open
  sizes were removed. The section of open questions is now a short section of
  remarks.

## What changed in the October 2026 version, relative to the first version

* One author. Paras Chopra (Lossfunk mentor), Dr. Ankan Pal (reviewer), and
  the CAISc 2026 organizing team (Dhruv Trehan, Dhruv Kumar, Sasank Tripathi,
  Devansh Agarwal) are acknowledged. A short AI declaration names OpenAI's
  ChatGPT (Sol 5.6 and 6 Astra) for the search programs and proofs and
  Anthropic's Claude for help with the manuscript.
* Exact values: n = 1..25 (adds 18, 19, 22, 23, 24, 25), plus 29, 31, 32, 33,
  37, 39, 41, 45, 49, 53, 57, 65. The first open case was 350 <= C(26) <= 352.
* New closures at n = 18, 19, 22, and closure whenever a verified board meets
  the proved upper bound U(n).
* New lower bounds: the band families give C(n) >= n(n+1)/2 - 4 for every n,
  sharp at n = 5 and 8, with a connectivity argument for every repetition count.
* Shorter main text; technical details moved to appendices; the board atlas
  is now inside the paper and regenerated from the current boards.
* CAISc references: the vague "submission archive" entries were replaced by
  proper citations (authors, titles, OpenReview links); the home-page and
  call-for-papers entries were dropped. The brick motif is credited to Jaswal.
* The ASP competition citation now says Fourth (2013), not Third.

Left out on purpose: the band-period theorem and the width-eight strip-graph
obstruction from the continuation bundle.

## Scope of verification

The audit script recomputes board validity, the ledger arithmetic, the
statements about the exact values, the nine sizes with C(n) = U(n) - 1, the
increments 8n + 37 on the stored boards for n >= 35, the comparisons with the
capped bricks and the period-eight band families, and the full certification
of the nine period-eight and the sixteen period-sixteen families. It reads the
upper bounds from the repository ledger (`../data/bounds.json`) and does not
replay the boundary, row, or closure certificates; those are audited and
regenerated by the repository's own scripts. The numbers quoted for the
residue-seven lift and for the closures at n = 19, 22, 26, 27, 28, 34 were
taken from `../certificates/`. The published unrestricted maxima M(n) are
cited, not recomputed.
