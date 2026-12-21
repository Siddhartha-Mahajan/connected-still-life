#!/usr/bin/env python3
"""Independent audit of the numerical and structural claims of the manuscript.

Standard library only.  Run from this directory or from anywhere:

    python3 manuscript/ancillary/scripts/verify_manuscript.py

The script never trusts a stored population, component count, or bound.  It

1. re-verifies every lower-bound board (stability on the board and its full
   dead exterior ring, one Moore component, population);
2. rebuilds the ledger for 2 <= n <= 50 and checks the statements about the
   exact values made in the paper;
3. certifies the nine period-eight band families and the sixteen
   period-sixteen families for every repetition count k >= 1 (population
   polynomial, stability windows, finite connectivity contexts);
4. checks that every n >= 35 is covered by a board of population U(n): a
   ledger board, a bridge board, or a member of a period-sixteen family;
5. checks the arithmetic of the uniform bound C(n) >= n(n+1)/2 - 4.

Upper bounds come from the repository ledger ``data/bounds.json`` (its
certificates are audited by ``scripts/audit_release.py``) and from the closed
formulas of the paper.  This script does not replay those certificates.
"""
from __future__ import annotations

import glob
import json
import sys
from collections import deque
from pathlib import Path

HERE = Path(__file__).resolve().parent
ANC = HERE.parent
REPO = ANC.parent.parent
sys.path.insert(0, str(REPO / "scripts" / "boundary"))
from upper_bounds import ORDINARY_MAXIMUM as M  # Chu-Stuckey (2012), Table 7

D8 = [(a, b) for a in (-1, 0, 1) for b in (-1, 0, 1) if a or b]
DCORR = (26, 23, 18, 23, 20, 23, 26, 19)
LOG: list[str] = []


def say(msg: str) -> None:
    LOG.append(msg)
    print(msg)


# Life checks
def check_board(grid):
    """Return (population, stable, components, live_2x2_blocks)."""
    n = len(grid)
    assert all(len(r) == n for r in grid), "grid must be square"
    assert all(v in (0, 1) for r in grid for v in r), "grid must be binary"

    def cell(r, c):
        return grid[r][c] if 0 <= r < n and 0 <= c < n else 0

    stable = True
    for r in range(-1, n + 1):
        for c in range(-1, n + 1):
            k = sum(cell(r + a, c + b) for a, b in D8)
            if cell(r, c):
                if k not in (2, 3):
                    stable = False
            elif k == 3:
                stable = False
    pop = sum(map(sum, grid))
    seen = set()
    comps = 0
    for r in range(n):
        for c in range(n):
            if grid[r][c] and (r, c) not in seen:
                comps += 1
                seen.add((r, c))
                q = deque([(r, c)])
                while q:
                    x, y = q.popleft()
                    for a, b in D8:
                        u, v = x + a, y + b
                        if cell(u, v) and (u, v) not in seen:
                            seen.add((u, v))
                            q.append((u, v))
    blocks = sum(
        1
        for r in range(n - 1)
        for c in range(n - 1)
        if grid[r][c] and grid[r][c + 1] and grid[r + 1][c] and grid[r + 1][c + 1]
    )
    return pop, stable, comps, blocks


BRIDGE = sorted(int(Path(q).stem[1:]) for q in glob.glob(str(REPO / "constructions" / "bridge" / "n*.json")))


def board_path(n: int) -> Path:
    if n <= 50:
        return REPO / "constructions" / f"n{n:02d}.json"
    return REPO / "constructions" / "bridge" / f"n{n}.json"


def load_board(n: int):
    d = json.loads(board_path(n).read_text())
    assert d["n"] == n and len(d["grid"]) == n
    return d


# the ledger
def U(n: int) -> int:
    return (4 * n * n + 5 * n - DCORR[n % 8]) // 8


def audit_ledger():
    repo_ledger = {r["n"]: r for r in json.loads((REPO / "data" / "bounds.json").read_text())["bounds"]}
    lower = {}
    for n in range(2, 51):
        d = load_board(n)
        pop, stable, comps, blocks = check_board(d["grid"])
        assert stable and comps == 1, f"n={n}: board invalid"
        assert pop == d["claimed_cells"] == repo_ledger[n]["lower_bound"], f"n={n}: population mismatch"
        assert blocks == 0 or pop <= 4, f"n={n}: a connected board with a live block"
        lower[n] = pop
    upper, specials = {}, {}
    for n in range(2, 51):
        up = repo_ledger[n]["upper_bound"]
        base = M[n] if n < 14 else min(M[n], U(n))
        assert up <= base, f"n={n}: repository upper bound exceeds min(M,U)"
        if up < base:
            specials[n] = (base, up)
        upper[n] = up
    exact = [n for n in range(2, 51) if lower[n] == upper[n]]
    say(f"boards verified: all 49 ledger boards, 2 <= n <= 50")
    say(f"exact values, 1 <= n <= 50: count {1 + len(exact)}")
    assert exact == list(range(2, 51)), "every size through 50 must be exact"
    say(f"sizes with upper bound below min(M,U): {sorted(specials)}")
    assert sorted(specials) == [5, 8, 10, 11, 13, 14, 17, 18, 19, 22, 26, 27, 28, 34]
    below_m = [n for n in range(14, 51) if M[n] < U(n)]
    say(f"sizes 14 <= n <= 50 with M(n) < U(n): {below_m}")
    assert below_m == []
    at_m = [n for n in range(2, 51) if lower[n] == M[n]]
    say(f"sizes n <= 50 with C(n) = M(n): {at_m}")
    assert at_m == [2, 3, 4, 6, 7, 9, 12, 15, 20, 23, 31, 36, 39, 44]
    # Claims of the paper: C(n) = U(n) for 35 <= n <= 50, and the exceptions below 35.
    short = [n for n in range(14, 51) if lower[n] < U(n)]
    say(f"sizes 14 <= n <= 50 with C(n) < U(n): {short}")
    assert short == [14, 17, 18, 19, 22, 26, 27, 28, 34]
    assert all(U(n) - lower[n] == 1 for n in short)
    assert all(lower[n] == U(n) for n in range(35, 51))
    meet = [n for n in range(14, 35) if lower[n] == U(n)]
    say(f"sizes 14 <= n <= 34 with C(n) = U(n): {meet}")
    assert meet == [15, 16, 20, 21, 23, 24, 25, 29, 30, 31, 32, 33]
    # bridge boards beyond the ledger
    bridge = {}
    for n in BRIDGE:
        d = load_board(n)
        pop, stable, comps, _ = check_board(d["grid"])
        assert stable and comps == 1 and pop == d["claimed_cells"] == U(n), f"n={n}"
        bridge[n] = pop
    say(f"bridge boards of population U(n): n = {sorted(bridge)}")
    assert sorted(bridge) == list(range(51, 61)) + [63, 65]
    allv = {**lower, **bridge}
    pairs = [n for n in sorted(allv) if n >= 35 and n + 8 in allv]
    for n in pairs:
        assert allv[n + 8] - allv[n] == 8 * n + 37, n
    say(f"C(n+8) - C(n) = 8n+37 on the {len(pairs)} pairs available among the stored boards, n >= 35")
    assert allv[42] - lower[34] == 8 * 34 + 38, "the recurrence fails at n = 34 by one cell"
    cn = dict(lower)
    cn[1] = 0
    worst = {n: cn[n] - n * (n + 1) // 2 for n in cn}
    assert min(worst.values()) == -4 and [n for n in worst if worst[n] == -4] == [5, 8]
    say("C(n) - n(n+1)/2 >= -4 for 1 <= n <= 50, with equality exactly at n = 5 and n = 8")
    assert all(U(n) >= n * (n + 1) // 2 - 4 for n in range(14, 2000))
    # Comparison with the capped bricks (Table 6 of the paper) and the period-eight band families.
    from fractions import Fraction as Fr
    brick = {0: (Fr(-3), Fr(13)), 1: (Fr(-9, 2), Fr(5)), 2: (Fr(-5, 8), Fr(-23, 4)),
             3: (Fr(-23, 8), Fr(-87, 8)), 4: (Fr(-19, 8), Fr(19, 2)), 5: (Fr(-11, 8), Fr(51, 8)),
             6: (Fr(-3), Fr(12)), 7: (Fr(-3, 4), Fr(19, 4))}
    a = (4, 3, 4, 3, 4, 1, 3, 2)

    def brick_pop(n):
        b, c = brick[n % 8]
        v = Fr(n * n, 2) + b * n + c
        assert v.denominator == 1
        return int(v)

    def family_pop(n):
        return n * (n + 1) // 2 - (3 if n % 8 == 0 and n >= 40 else a[n % 8])

    assert all(lower[n] > brick_pop(n) for n in range(22, 51))
    better = [n for n in range(24, 51) if lower[n] > family_pop(n)]
    equal = [n for n in range(24, 51) if lower[n] == family_pop(n)]
    assert not [n for n in range(24, 51) if lower[n] < family_pop(n)]
    say("optimal boards exceed the capped-brick polynomial at all 29 sizes 22..50; they exceed the period-eight "
        f"band-family value at {len(better)} of the 27 sizes 24..50 and equal it at {equal}")
    out = {"lower": lower, "upper": upper,
           "special_upper": {str(k): v for k, v in specials.items()},
           "bridge": bridge}
    (ANC / "data" / "ledger.json").write_text(json.dumps(out, indent=1, sort_keys=True))
    return lower, upper


# band families
def f_index(i: int, h: int, k: int, p: int = 8) -> int:
    if i < h:
        return i
    if i < h + p * k:
        return h + ((i - h) % p)
    return i - p * (k - 1)


def build(seed, rs, cs, k, p=8):
    n = len(seed) + p * (k - 1)
    return [[seed[f_index(i, rs, k, p)][f_index(j, cs, k, p)] for j in range(n)] for i in range(n)]


def components_of(tile):
    h, w = len(tile), len(tile[0])
    seen, comps = set(), []
    for r in range(h):
        for c in range(w):
            if tile[r][c] and (r, c) not in seen:
                seen.add((r, c))
                comp, q = [(r, c)], deque([(r, c)])
                while q:
                    x, y = q.popleft()
                    for a, b in D8:
                        u, v = x + a, y + b
                        if 0 <= u < h and 0 <= v < w and tile[u][v] and (u, v) not in seen:
                            seen.add((u, v))
                            q.append((u, v))
                            comp.append((u, v))
                comps.append(comp)
    comps.sort(key=lambda cmp: (-len(cmp), min(cmp)))
    return comps


def windows(grid):
    n = len(grid)
    pad = [[0] * (n + 6) for _ in range(n + 6)]
    for r in range(n):
        for c in range(n):
            pad[r + 3][c + 3] = grid[r][c]
    out = set()
    for r in range(1, n + 5):
        for c in range(1, n + 5):
            out.add(tuple(tuple(pad[r + a][c + b] for b in (-1, 0, 1)) for a in (-1, 0, 1)))
    return out


def certify_family(fam):
    seed, p = fam["seed_rows"], fam["period"]
    seed = [[1 if ch == "#" else 0 for ch in row] for row in seed]
    n0, rs, cs, R = fam["seed_n"], fam["row_start"], fam["column_start"], fam["local_radius"]
    assert len(seed) == n0 and p in (8, 16)
    assert min(rs, cs, p, n0 - rs - p, n0 - cs - p) >= 2, "every segment must have length >= 2"
    # population polynomial P(k) = A k^2 + B k + C and the deficit
    rr = {"T": (0, rs), "I": (rs, rs + p), "B": (rs + p, n0)}
    cc = {"L": (0, cs), "I": (cs, cs + p), "R": (cs + p, n0)}
    pops = {r + c: sum(seed[i][j] for i in range(*rr[r]) for j in range(*cc[c])) for r in rr for c in cc}
    A = pops["II"]
    B = sum(pops[s] for s in ("TI", "IL", "IR", "BI"))
    C = sum(pops[s] for s in ("TL", "TR", "BL", "BR"))
    assert A == p * p // 2, "bulk tile must have density 1/2"
    for k in range(1, 7):
        g = build(seed, rs, cs, k, p)
        n = n0 + p * (k - 1)
        pop, stable, comps, blocks = check_board(g)
        assert (pop, stable, comps) == (A * k * k + B * k + C, True, 1), (fam["id"], k)
        if "deficit" in fam:
            assert pop == n * (n + 1) // 2 - fam["deficit"], (fam["id"], k, pop)
        else:
            # U is a quadratic polynomial in k on a fixed residue class, so
            # agreement at three values of k is agreement for every k.
            assert pop == U(n), (fam["id"], k, pop, U(n))
    # stability for every k: all 3x3 windows of larger members occur at k = 2
    w2 = windows(build(seed, rs, cs, 2, p))
    for k in range(3, 9):
        assert windows(build(seed, rs, cs, k, p)) <= w2, (fam["id"], k)
    # connectivity for every k: finite contexts, k = 1 .. 2R+1
    tile_comps = {}
    for r in rr:
        for c in cc:
            sub = [row[cc[c][0]: cc[c][1]] for row in seed[rr[r][0]: rr[r][1]]]
            tile_comps[r + c] = components_of(sub)
    all_contexts = {}
    for k in range(1, 2 * R + 5):
        g = build(seed, rs, cs, k, p)
        n = len(g)
        rl = ["T"] + ["I"] * k + ["B"]
        cl = ["L"] + ["I"] * k + ["R"]
        rstart = [0, ] + [rs + p * t for t in range(k)] + [rs + p * k]
        cstart = [0, ] + [cs + p * t for t in range(k)] + [cs + p * k]
        rend = rstart[1:] + [n]
        cend = cstart[1:] + [n]
        label = {}
        for r in range(k + 2):
            for c in range(k + 2):
                name = rl[r] + cl[c]
                for j, comp in enumerate(tile_comps[name]):
                    for (x, y) in comp:
                        label[(rstart[r] + x, cstart[c] + y)] = (r, c, j)
        assert len(label) == sum(map(sum, g))
        adj = {}
        for (x, y), u in label.items():
            adj.setdefault(u, set())
            for a, b in D8:
                v = label.get((x + a, y + b))
                if v is not None and v != u:
                    adj[u].add(v)
        s = k + 2
        ctxs = {}
        for r in range(s):
            for c in range(s):
                key = tuple((ar - r, ac - c, rl[ar] + cl[ac])
                            for ar in range(max(0, r - R), min(s, r + R + 1))
                            for ac in range(max(0, c - R), min(s, c + R + 1)))
                ctxs.setdefault(key, (r, c))
                if k <= 2 * R + 1:
                    if key in all_contexts:
                        continue
                    all_contexts[key] = (k, r, c)
                    root = (r, c, 0)
                    seen, q = {root}, deque([root])
                    while q:
                        u = q.popleft()
                        for v in adj[u]:
                            if abs(v[0] - r) <= R and abs(v[1] - c) <= R and v not in seen:
                                seen.add(v)
                                q.append(v)
                    need = {(r, c, j) for j in range(len(tile_comps[rl[r] + cl[c]]))}
                    for dr, dc in ((0, 1), (1, 0), (0, -1), (-1, 0)):
                        if 0 <= r + dr < s and 0 <= c + dc < s:
                            need.add((r + dr, c + dc, 0))
                    assert need <= seen, (fam["id"], "context failure", k, r, c)
        if k >= 2 * R + 1:
            assert set(ctxs) <= set(all_contexts), (fam["id"], "new context at k=", k)
        # also the whole member is connected, directly
    return dict(id=fam["id"], n0=n0, residue=fam["residue"], A=A, B=B, C=C,
                deficit=fam.get("deficit"), R=R, contexts=len(all_contexts), h=rs)


def audit_families():
    fams = json.loads((ANC / "data" / "families.json").read_text())
    rows = []
    for fam in fams:
        rec = certify_family(fam)
        rows.append(rec)
        say(f"family {rec['id']:9s} n0={rec['n0']:2d} (A,B,C)=({rec['A']},{rec['B']},{rec['C']}) "
            f"deficit={rec['deficit']} radius={rec['R']} contexts={rec['contexts']}  CERTIFIED")
    # Residue table: deficit a_r for n >= 24; the ninth family improves r=0 from n >= 40.
    a = {}
    for rec in rows:
        if rec["id"].startswith("base"):
            a[rec["residue"]] = rec["deficit"]
    say(f"deficit vector a = {[a[r] for r in range(8)]}; improved residue-zero deficit: "
        f"{[r['deficit'] for r in rows if r['id'].startswith('large')]}")
    assert [a[r] for r in range(8)] == [4, 3, 4, 3, 4, 1, 3, 2]
    assert max(a.values()) == 4
    return rows


def audit_families16():
    fams = json.loads((ANC / "data" / "families16.json").read_text())
    rows = []
    for fam in fams:
        assert fam["period"] == 16 and fam["seed_n"] % 16 == fam["residue"]
        rec = certify_family(fam)
        rows.append(rec)
        say(f"family {rec['id']:7s} n0={rec['n0']:2d} h={rec['h']:2d} (A,B,C)=({rec['A']},{rec['B']},{rec['C']}) "
            f"population=U(n) radius={rec['R']} contexts={rec['contexts']}  CERTIFIED")
    assert sorted(r["residue"] for r in rows) == list(range(16))
    first = {r["residue"]: r["n0"] for r in rows}
    family_sizes = lambda n: n >= first[n % 16]
    ledger = json.loads((ANC / "data" / "ledger.json").read_text())
    bridge = {int(n) for n in ledger["bridge"]}
    top = max(first.values())
    missing = [n for n in range(35, top + 17) if not (n <= 50 or n in bridge or family_sizes(n))]
    assert not missing, missing
    by_family = [n for n in range(51, top + 1) if family_sizes(n)]
    need_bridge = [n for n in range(51, top + 1) if not family_sizes(n)]
    say(f"least member of each period-sixteen family: {sorted(first.values())}")
    say(f"sizes 51 <= n <= {top} not in a family, covered by bridge boards: {need_bridge}")
    assert set(need_bridge) <= bridge
    say(f"every n >= 35 has a board of population U(n): ledger boards for 35..50, bridge boards, "
        f"and the families for n = 57, 61, 62 and every n >= 64")
    assert by_family[:3] == [57, 61, 62] and all(family_sizes(n) for n in range(64, 64 + 160))
    return rows


def main() -> None:
    say("== ledger ==")
    audit_ledger()
    say("== period-eight band families ==")
    audit_families()
    say("== period-sixteen families ==")
    audit_families16()
    say("ALL CHECKS PASSED")
    (ANC / "AUDIT_RESULTS.txt").write_text("\n".join(LOG) + "\n")


if __name__ == "__main__":
    main()
