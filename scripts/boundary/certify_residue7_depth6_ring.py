#!/usr/bin/env python3
"""Certify the sound positive-slack depth-six ring upper bound for residue 7 mod 8.

Proves that for every n >= 23 with n mod 8 == 7:
    W(S) > W_target_depth4(n),  equivalently  C(n) <= U_4(n) - 1 = floor((4n^2 + 5n - 19)/8).

Method (100% sound overapproximation):
1. At depth 5, verify the entrywise restricted path-matrix recurrence
   D_5[L+8] = D_5[L] + 3 (from n=39->47->55), and enumerate the COMPLETE
   positive-slack support (all depth-5 states, arcs, (inc, out) corners, and
   directed edges participating in ANY four-cycle of cost <= W_target_depth4(n)).
   Because D_5[L+8] = D_5[L] + 3 entrywise with identical finite support, this
   depth-5 support is identical for every n = 47 + 8k (k >= 0).
2. Exhaustively enumerate EVERY valid block-free 6x6 depth-5 corner patch for
   each supported (inc, out) pair up to its maximum allowed depth-5 cost, and
   lift each to ALL valid block-free 7x7 depth-6 corner patches (keeping all
   nonnegative depth-6 wastages).
3. Lift EVERY supported depth-5 edge to ALL valid block-free depth-6 edges.
4. Compute the exact depth-6 min-plus four-cycle minimum B_6(n) for
   n = 23, 31, 39, 47, 55, verify B_6(n) > W_target_depth4(n) at every base,
   and verify the entrywise depth-6 restricted path-matrix recurrence
   D_6[L+8] = D_6[L] + 3 (propagating B_6(n) > W_target_depth4(n) to all
   n = 47 + 8k, k >= 0).
"""
from __future__ import annotations

import argparse
from collections import defaultdict
import hashlib
from itertools import product
import json
from pathlib import Path
import sys
import time
from typing import Any

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUTPUT = ROOT / "certificates" / "upper_bounds" / "residue7_depth6_ring_certificate.json"
INF = 30_000
SHORT_INF = np.int16(1000)

import depth4_boundary_census as kernel  # noqa: E402
from certify_depth4_ring import side_transfer  # noqa: E402
from certify_depth5_ring import depth4_wastage, path_matrix  # noqa: E402


def configure_depth(d: int) -> None:
    kernel.CHARGED_DEPTH = d
    kernel.MASK_BITS = d + 1
    kernel.MASK_LIMIT = 1 << (d + 1)
    kernel.PATCH_SIZE = d + 1


def get_r7_depth5_support(n: int, nodes, edges, relation, sources):
    configure_depth(5)
    target = depth4_wastage(n)
    L = n - 10
    paths = path_matrix(nodes, edges, sources, L)
    transfer = side_transfer(paths, relation, nodes, sources)
    compact = np.where(transfer < INF, transfer, SHORT_INF).astype(np.int16)

    thr = target // 4
    a_src, a_tgt = np.nonzero(compact <= thr)
    src_sub = np.unique(a_src)
    tgt_sub = np.unique(a_tgt)
    src_pos = {int(s): i for i, s in enumerate(src_sub)}
    tgt_pos = {int(s): i for i, s in enumerate(tgt_sub)}

    two_step = np.full((len(tgt_sub), len(sources)), SHORT_INF, dtype=np.int16)
    for m in range(len(sources)):
        np.minimum(two_step, compact[tgt_sub, m, None] + compact[m, None, :], out=two_step)
    three_step = np.full((len(tgt_sub), len(src_sub)), SHORT_INF, dtype=np.int16)
    for m in range(len(sources)):
        np.minimum(three_step, two_step[:, m, None] + compact[m, src_sub][None, :], out=three_step)

    valid_anchors = []
    for u, v in zip(a_src, a_tgt):
        u, v = int(u), int(v)
        tot = int(compact[u, v]) + int(three_step[tgt_pos[v], src_pos[u]])
        if tot <= target:
            valid_anchors.append((u, v, int(compact[u, v])))

    unique_u = sorted({u for u, _, _ in valid_anchors})
    arc_max_cost: dict[tuple[int, int], int] = {}
    for u in unique_u:
        col_u = compact[:, u]
        two_to_u = np.min(compact + col_u[None, :], axis=1)
        for uu, v, w_uv in valid_anchors:
            if uu != u:
                continue
            budget = target - w_uv
            for c in np.flatnonzero(compact[v] + two_to_u <= budget):
                c = int(c)
                w_vc = int(compact[v, c])
                rem = budget - w_vc
                for d in np.flatnonzero(compact[c] + col_u <= rem):
                    d = int(d)
                    w_cd = int(compact[c, d])
                    w_du = int(col_u[d])
                    slack = target - (w_uv + w_vc + w_cd + w_du)
                    for (x, y, w) in ((u, v, w_uv), (v, c, w_vc), (c, d, w_cd), (d, u, w_du)):
                        mc = w + slack
                        if (x, y) not in arc_max_cost or mc > arc_max_cost[(x, y)]:
                            arc_max_cost[(x, y)] = mc

    node_idx = {s: i for i, s in enumerate(nodes)}
    rel_by_out = defaultdict(list)
    src_idx = {s: i for i, s in enumerate(sources)}
    for row in relation:
        rel_by_out[src_idx[tuple(row["outgoing"])]].append((tuple(row["incoming"]), int(row["cost"])))

    corner_max_cost: dict[tuple[tuple[int, int], tuple[int, int]], int] = {}
    path_max_cost: dict[tuple[int, int], int] = {}
    for (u, v), max_arc in arc_max_cost.items():
        for inc, c_min in rel_by_out[v]:
            inc_i = node_idx[inc]
            p_min = int(paths[u, inc_i])
            if p_min + c_min <= max_arc:
                c_allow = max_arc - p_min
                p_allow = max_arc - c_min
                key_c = (inc, sources[v])
                if key_c not in corner_max_cost or c_allow > corner_max_cost[key_c]:
                    corner_max_cost[key_c] = c_allow
                key_p = (u, inc_i)
                if key_p not in path_max_cost or p_allow > path_max_cost[key_p]:
                    path_max_cost[key_p] = p_allow

    u_set = sorted({u for u, _ in path_max_cost})
    inc_set = sorted({inc_i for _, inc_i in path_max_cost})
    fwd = [np.full((len(u_set), len(nodes)), INF, dtype=np.int16)]
    for ui, u in enumerate(u_set):
        fwd[0][ui, node_idx[sources[u]]] = 0
    inc_by_tgt = [[] for _ in nodes]
    out_by_src = [[] for _ in nodes]
    for e in edges:
        si, ti = node_idx[e.source], node_idx[e.target]
        inc_by_tgt[ti].append((si, e.weight))
        out_by_src[si].append((ti, e.weight))
    for _ in range(L):
        nxt = np.full_like(fwd[-1], INF)
        for ti, incs in enumerate(inc_by_tgt):
            for si, w in incs:
                np.minimum(nxt[:, ti], fwd[-1][:, si] + w, out=nxt[:, ti])
        fwd.append(nxt)

    bwd = [np.full((len(inc_set), len(nodes)), INF, dtype=np.int16)]
    for ii, inc_i in enumerate(inc_set):
        bwd[0][ii, inc_i] = 0
    for _ in range(L):
        nxt = np.full_like(bwd[-1], INF)
        for si, outs in enumerate(out_by_src):
            for ti, w in outs:
                np.minimum(nxt[:, si], bwd[-1][:, ti] + w, out=nxt[:, si])
        bwd.append(nxt)

    u_pos_map = {u: i for i, u in enumerate(u_set)}
    inc_pos_map = {inc_i: i for i, inc_i in enumerate(inc_set)}
    supported_d5_edges = set()
    supported_d5_first = defaultdict(set)
    supported_d5_last = defaultdict(set)
    for (u, inc_i), p_allow in path_max_cost.items():
        up = u_pos_map[u]
        ip = inc_pos_map[inc_i]
        for step in range(L):
            f_row = fwd[step][up]
            b_row = bwd[L - 1 - step][ip]
            for e in edges:
                si, ti = node_idx[e.source], node_idx[e.target]
                if int(f_row[si]) + e.weight + int(b_row[ti]) <= p_allow:
                    supported_d5_edges.add((e.source, e.target))
                    if step == 0:
                        supported_d5_first[e.source].add((e.source[0], e.source[1], e.target[1], e.weight))
                    if step == L - 1:
                        supported_d5_last[e.target].add((e.source[0], e.source[1], e.target[1], e.weight))

    return target, paths, corner_max_cost, supported_d5_edges, supported_d5_first, supported_d5_last


def enumerate_d5_patches(inc5, out5, max_cost5: int):
    configure_depth(5)
    r5, r4 = inc5
    c4, c5 = out5
    if ((r4 >> 4) & 1) != ((c4 >> 4) & 1) or ((r4 >> 5) & 1) != ((c5 >> 4) & 1):
        return []
    if ((r5 >> 4) & 1) != ((c4 >> 5) & 1) or ((r5 >> 5) & 1) != ((c5 >> 5) & 1):
        return []
    hi = [(((c4 >> r) & 1) << 4) | (((c5 >> r) & 1) << 5) for r in range(4)]
    patches = []
    valid_r0 = [m | hi[0] for m in range(16) if kernel.north_exterior_valid(m | hi[0])]
    for row0 in valid_r0:
        for m1 in range(16):
            row1 = m1 | hi[1]
            if kernel.rows_have_block(row0, row1):
                continue
            if not kernel.completed_center_row_valid([row0, row1, 0, 0, 0, 0], 0):
                continue
            for m2 in range(16):
                row2 = m2 | hi[2]
                if kernel.rows_have_block(row1, row2):
                    continue
                if not kernel.completed_center_row_valid([row0, row1, row2, 0, 0, 0], 1):
                    continue
                for m3 in range(16):
                    row3 = m3 | hi[3]
                    if kernel.rows_have_block(row2, row3) or kernel.rows_have_block(row3, r4):
                        continue
                    rows = [row0, row1, row2, row3, r4, r5]
                    if not kernel.completed_center_row_valid(rows, 2):
                        continue
                    if not kernel.completed_center_row_valid(rows, 3):
                        continue
                    if not kernel.completed_center_row_valid(rows, 4):
                        continue
                    c = kernel.patch_cost(rows)
                    if c <= max_cost5:
                        patches.append((rows, c))
    return patches


def full_corner_valid_d6(rows) -> bool:
    if not kernel.north_exterior_valid(rows[0]):
        return False
    if any(kernel.rows_have_block(rows[i], rows[i + 1]) for i in range(6)):
        return False
    return all(kernel.completed_center_row_valid(rows, c) for c in range(6))


def matrix_plus_3_equal(prev: np.ndarray, curr: np.ndarray) -> bool:
    if prev.shape != curr.shape:
        return False
    p_fin = prev < INF
    c_fin = curr < INF
    if not np.array_equal(p_fin, c_fin):
        return False
    return bool(np.array_equal(curr[c_fin], prev[p_fin] + 3))


def build(sizes: list[int] | None = None) -> dict[str, Any]:
    if sizes is None:
        sizes = [23, 31, 39, 47, 55, 63]
    configure_depth(5)
    nodes5, edges5 = kernel.build_edge_graph()
    rel5, _ = kernel.build_corner_relation(set(nodes5))
    sources5 = sorted({tuple(row["outgoing"]) for row in rel5})

    rows_out = []
    prev_p5 = None
    prev_p6 = None
    prev_d6_key = None
    d5_rec_ok = False
    d6_rec_ok = False
    rec_pair = None

    for n in sizes:
        target, paths5, corner_mc, d5_edges, d5_first, d5_last = get_r7_depth5_support(
            n, nodes5, edges5, rel5, sources5
        )
        d5_step_eq = (prev_p5 is not None and matrix_plus_3_equal(prev_p5, paths5))

        d6_corner_min: dict[tuple[tuple[int, int], tuple[int, int]], int] = {}
        total_d5_patches = 0
        total_d6_patches = 0
        for (inc5, out5), max_c5 in corner_mc.items():
            p5_list = enumerate_d5_patches(inc5, out5, max_c5)
            total_d5_patches += len(p5_list)
            configure_depth(6)
            last_list = list(d5_last[inc5])
            first_list = list(d5_first[out5])
            for rows5, _c5 in p5_list:
                for (l_left, _l_mid, _l_right, _l_w) in last_list:
                    for (_f_left, _f_mid, f_right, _f_w) in first_list:
                        for diag in (0, 1):
                            rows6 = [rows5[r] | (((f_right >> r) & 1) << 6) for r in range(6)]
                            rows6.append(l_left | (diag << 6))
                            if not full_corner_valid_d6(rows6):
                                continue
                            c6 = kernel.patch_cost(rows6)
                            inc6, out6 = kernel.corner_states(rows6)
                            total_d6_patches += 1
                            key = (inc6, out6)
                            if key not in d6_corner_min or c6 < d6_corner_min[key]:
                                d6_corner_min[key] = c6

        configure_depth(6)
        d6_edges = []
        d6_nodes_set = set()
        for (s5, t5) in sorted(d5_edges):
            a5, b5 = s5
            _, c5 = t5
            for ba, bb, bc in product((0, 1), repeat=3):
                a6 = a5 | (ba << 6)
                b6 = b5 | (bb << 6)
                c6 = c5 | (bc << 6)
                if not kernel.transition_valid(a6, b6, c6):
                    continue
                w6 = kernel.transition_weight(a6, b6, c6)
                s6, t6 = (a6, b6), (b6, c6)
                d6_edges.append(kernel.Edge(s6, t6, w6))
                d6_nodes_set.add(s6)
                d6_nodes_set.add(t6)

        d6_rel = [
            {"incoming": list(k[0]), "outgoing": list(k[1]), "cost": c}
            for k, c in sorted(d6_corner_min.items())
            if k[0] in d6_nodes_set and k[1] in d6_nodes_set
        ]
        d6_nodes = sorted(d6_nodes_set)
        d6_sources = sorted({tuple(r["outgoing"]) for r in d6_rel})
        d6_key = (tuple(d6_nodes), tuple((e.source, e.target, e.weight) for e in d6_edges), tuple((tuple(r["incoming"]), tuple(r["outgoing"]), r["cost"]) for r in d6_rel))

        L6 = n - 12
        paths6 = path_matrix(d6_nodes, d6_edges, d6_sources, L6)
        transfer6 = side_transfer(paths6, d6_rel, d6_nodes, d6_sources)
        compact6 = np.where(transfer6 < INF, transfer6, SHORT_INF).astype(np.int16)

        thr = target // 4
        a_src, a_tgt = np.nonzero(compact6 <= thr)
        if len(a_src) == 0:
            min_4cyc = None
            excluded = True
        else:
            src_sub = np.unique(a_src)
            tgt_sub = np.unique(a_tgt)
            src_pos = {int(s): i for i, s in enumerate(src_sub)}
            tgt_pos = {int(s): i for i, s in enumerate(tgt_sub)}
            two_step = np.full((len(tgt_sub), len(d6_sources)), SHORT_INF, dtype=np.int16)
            for m in range(len(d6_sources)):
                np.minimum(two_step, compact6[tgt_sub, m, None] + compact6[m, None, :], out=two_step)
            three_step = np.full((len(tgt_sub), len(src_sub)), SHORT_INF, dtype=np.int16)
            for m in range(len(d6_sources)):
                np.minimum(three_step, two_step[:, m, None] + compact6[m, src_sub][None, :], out=three_step)
            min_4cyc = min(
                int(compact6[int(u), int(v)]) + int(three_step[tgt_pos[int(v)], src_pos[int(u)]])
                for u, v in zip(a_src, a_tgt)
            )
            excluded = min_4cyc > target

        d6_step_eq = (
            prev_p6 is not None
            and prev_d6_key == d6_key
            and matrix_plus_3_equal(prev_p6, paths6)
        )
        if d5_step_eq and d6_step_eq and not d6_rec_ok:
            d5_rec_ok = True
            d6_rec_ok = True
            rec_pair = [n - 8, n]

        rows_out.append({
            "n": n,
            "depth4_wastage_target": target,
            "d5_patches": total_d5_patches,
            "d6_patches": total_d6_patches,
            "d6_corner_transitions": len(d6_rel),
            "d6_nodes": len(d6_nodes),
            "d6_edges": len(d6_edges),
            "d6_sources": len(d6_sources),
            "depth6_minimum_four_cycle": min_4cyc,
            "target_excluded": excluded,
            "d5_path_matrix_plus_3_from_n_minus_8": d5_step_eq,
            "d6_graph_and_path_matrix_plus_3_from_n_minus_8": d6_step_eq,
            "d6_paths_sha256": hashlib.sha256(paths6.tobytes()).hexdigest(),
        })
        prev_p5 = paths5
        prev_p6 = paths6
        prev_d6_key = d6_key

    all_excluded = all(r["target_excluded"] for r in rows_out)
    certified = all_excluded and d5_rec_ok and d6_rec_ok
    record = {
        "schema": "residue7-depth6-ring-certificate-v1",
        "domain": "n >= 23 and n mod 8 == 7",
        "consequence": "C(n) <= U_4(n) - 1 = floor((4n^2 + 5n - 19)/8) for all n >= 23 with n mod 8 == 7",
        "certified": certified,
        "all_finite_bases_excluded": all_excluded,
        "matrix_recurrence_pair": rec_pair,
        "d5_matrix_recurrence_verified": d5_rec_ok,
        "d6_matrix_recurrence_verified": d6_rec_ok,
        "file_sha256": {
            "scripts/boundary/certify_residue7_depth6_ring.py": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        },
        "rows": rows_out,
        "record_sha256_excluding_this_field": None,
    }
    canonical = json.dumps(record, sort_keys=True, separators=(",", ":")).encode()
    record["record_sha256_excluding_this_field"] = hashlib.sha256(canonical).hexdigest()
    return record


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    parser.add_argument("--verify", action="store_true")
    args = parser.parse_args()
    t0 = time.time()
    rec = build()
    if args.verify:
        existing = json.loads(args.output.read_text(encoding="utf-8"))
        if existing != rec:
            raise SystemExit("stored residue7 depth-six certificate differs")
        print(f"VERIFIED {args.output} in {time.time()-t0:.2f}s")
        return
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(rec, sort_keys=True, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "certified": rec["certified"],
        "matrix_recurrence_pair": rec["matrix_recurrence_pair"],
        "rows": [(r["n"], r["depth4_wastage_target"], r["depth6_minimum_four_cycle"], r["target_excluded"], r["d5_path_matrix_plus_3_from_n_minus_8"], r["d6_graph_and_path_matrix_plus_3_from_n_minus_8"]) for r in rec["rows"]],
        "seconds": round(time.time() - t0, 2),
    }, indent=2))


if __name__ == "__main__":
    main()
