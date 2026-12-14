# Maximum connected still lifes

Let C(n) be the maximum population of a Conway still life contained in an n × n
square, with all live cells connected by king moves (diagonals included) and
an infinite dead exterior. Empty margins are allowed. Set C(1)=0 because no
nonempty still life fits.

The proven consecutive terms, n=1,...,50, are

```text
0,4,6,8,11,18,28,32,43,53,63,76,88,102,119,134,151,170,188,210,230,251,276,299,325,
351,377,406,435,465,497,528,562,596,631,668,704,742,782,821,863,906,948,993,1037,1083,1131,1178,1228,1279
```

Together with the closed-form formula and period-16 generator for all n ≥ 35,
**C(n) is completely solved for every positive integer n ∈ ℕ** (zero remaining
open sizes; every finite size has both a dual-verifier-checked optimal board and
a machine-checked upper-bound proof).

![All 25 proven optima](docs/optima_1_25.svg)

[Open the full-resolution vector plate](docs/optima_1_25.svg).

## Complete all-n closed solution

For **every** integer n ≥ 35 (and this threshold is sharp since C(34) = 596 < 597 = U(34)),

```text
C(n) = floor((4n² + 5n − d[n mod 8])/8),
d = [26,23,18,23,20,23,26,19].
```

- **Upper bound (all n ≥ 14)**: proved by depth-4 boundary automata (all
  residues), depth-5 (residue 5), and sound depth-6 lifted ring certificates
  for residue 0 ([corrected_depth6_ring_certificate.json](certificates/upper_bounds/corrected_depth6_ring_certificate.json))
  and residue 7 ([residue7_depth6_ring_certificate.json](certificates/upper_bounds/residue7_depth6_ring_certificate.json),
  [certify_residue7_depth6_ring.py](scripts/boundary/certify_residue7_depth6_ring.py)),
  intersected with the unrestricted maximum and nine pure-boundary finite closures
  (n = 14, 17, 18, 19, 22, 26, 27, 28, 34; see
  [certify_late_transients.py](scripts/closures/certify_late_transients.py)).
- **Matching lower bound (all n ≥ 35)**: sixteen finitely certified period-16
  9-macrotile families
  ([data/period16_families.json](data/period16_families.json),
  [scripts/period16_generator.py](scripts/period16_generator.py),
  [certificates/claims/period16_all_n_certificate.json](certificates/claims/period16_all_n_certificate.json)),
  built around a single transpose-symmetric 16 × 16 zero-wastage connected bulk
  (128/256 live cells) and zero-wastage adapters to optimal charge-6 edges,
  match the exact upper bound with **zero gap in all 16 residues mod 16**
  (together with the 12 verified bridge boards in `constructions/bridge/`).
- **Exact second-order asymptotics**: `C(n) = n²/2 + (5/8)n + O(1)` for all n.

Every one of the 16 families is certified for all repetition counts k ≥ 1 via
`k = 2` full dead-ring stability and `R = 1` (30-context) local macrotile
connectivity. The repository also retains earlier pond, capped period-8 brick,
and period-54 lower-bound generators. See
[the mathematics and formulas](docs/MATHEMATICS.md),
[all bounds through 50](docs/RESULTS.md), and the
[proof index](data/proof_index.json).

## Verify

Use Python 3.11+, NumPy, and a C++20 compiler for row-proof regeneration.

```sh
python -m pip install -r requirements.txt
python -B scripts/audit_release.py --replay-small
python -B scripts/period16_generator.py --certify
```

This checks all 49 boards with two verifiers, the bound ledger, certificates,
checksums, and complete small row proofs. Larger exhaustive proofs have separate
[reproduction commands](docs/REPRODUCING.md). A quick certificate audit is not a
substitute for those full computations. See [validation scope](docs/VALIDATION.md).

## Repository contents

| Folder | Purpose |
|:---|:---|
| `constructions/` | One board per size, serving as the lower-bound certificate |
| `certificates/` | Row, boundary, finite-exclusion and generator certificates |
| `scripts/`, `src/`, `verifiers/` | Regeneration algorithms, shared boundary engines and board checks |
| `data/` | Bounds, exact-prefix b-file, proof index and generator seeds |
| `docs/` | Mathematics, reproduction, references, OEIS draft and the illustrated plate |
| `tests/` | Verifier, row-enumeration and cycle-support regression tests |

This folder is the repository root to publish. Generated files go in ignored
`build/`. No manuscript or external verifier service is required.
The [OEIS draft](docs/OEIS_DRAFT.md) needs human review and the final repository URL.

## Acknowledgments

Siddhartha Mahajan found the Connected Maximum-density Still Life problem on
the [Fourth ASP Competition's 2013 problem page](https://www.mat.unical.it/aspcomp2013/ConnectedMaximumDensityStillLife),
recognized it as a candidate integer sequence, and directed a computational
investigation with AI assistance that established most of the optimal values
reported in this release. Siddhartha remains responsible for checking and
presenting the results.

We thank [Dr. Ankan Pal](https://www.linkedin.com/in/ankanpal21/)
([Google Scholar](https://scholar.google.com/citations?user=Xb7FSjUAAAAJ&hl=en))
for reviewing the connected-still-life problem page for CAISc.

We acknowledge the [CAISc 2026](https://caisc2026.github.io/) team:

- Organizing committee: [Dr. Dhruv Kumar](https://www.linkedin.com/in/dhruv-kumar-87082b335/),
  [Dhruv Trehan](https://www.linkedin.com/in/dhruvtrehan/),
  [Paras Chopra](https://www.linkedin.com/in/paraschopra/),
  [Siddhartha Mahajan](https://www.linkedin.com/in/siddharthamahajan03/), and
  [Devansh Agarwal](https://www.linkedin.com/in/devansh-agarwal-874605180/).
- Program chairs: [Dr. Pratik Narang](https://www.linkedin.com/in/pratik-narang/)
  and [Dr. Murari Mandal](https://www.linkedin.com/in/murari-mandal/).
- Co-organizers: [Lossfunk](https://lossfunk.com/) and
  [BITS Pilani](https://www.bits-pilani.ac.in/).

These roles and profile links follow the official
[CAISc team page](https://caisc2026.github.io/team.html). We thank the
participating researchers whose papers informed this work.
[References and attribution](docs/REFERENCES.md) link the papers with their
verified authors. Acknowledgment does not imply authorship or endorsement.
