#!/usr/bin/env python3
"""Certify the four remaining finite connected-still-life exclusions: n=26, 27, 28, 34.

Proves in pure Python + NumPy (no SAT solver):
  - C(26) <= 351 (excludes P=352, W=48 at depth 7, straight side L=12: min_4cyc=52 > 48)
  - C(27) <= 377 (excludes P=378, W=54 at depth 9, straight side L=9:  min_4cyc=56 > 54)
  - C(28) <= 406 (excludes P=407, W=52 at depth 14, terminal L=0 join: disjoint endpoints)
  - C(34) <= 596 (excludes P=597, W=60 at depth 17, terminal L=0 join: min_4cyc=64 > 60)

Together with the dual-verified connected witnesses in constructions/n26.json (351),
constructions/n27.json (377), constructions/n28.json (406), constructions/n30.json (465 = U(30)),
and constructions/n34.json (596), this closes every remaining finite size below the n >= 35
all-n closed-form threshold.
"""
from __future__ import annotations

import argparse
from collections import defaultdict
import hashlib
from itertools import product
import json
from pathlib import Path
import sys
from typing import Any, Sequence

import numpy as np

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
for directory in (ROOT / "verifiers", ROOT / "src", ROOT / "scripts" / "boundary"):
    if str(directory) not in sys.path:
        sys.path.insert(0, str(directory))

import depth4_boundary_census as kernel  # noqa: E402
from certify_depth4_ring import side_transfer  # noqa: E402
from certify_depth5_ring import INF, path_matrix  # noqa: E402
from certify_residue7_depth6_ring import configure_depth, enumerate_d5_patches  # noqa: E402
from csl_verify import verify_grid as verify_grid_src  # noqa: E402
from cycle_join import supported_arcs  # noqa: E402
from life import verify_file as verify_file_life  # noqa: E402

SHORT_INF = np.int16(1000)

TARGETS: dict[int, tuple[int, int]] = {
    26: (351, 352),
    27: (377, 378),
    28: (406, 407),
    34: (596, 597),
}


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def digest_json(value: Any) -> str:
    return hashlib.sha256(
        json.dumps(value, sort_keys=True, separators=(",", ":")).encode("ascii")
    ).hexdigest()


def edge_payload_list(edges: Sequence[kernel.Edge]) -> list[list[int]]:
    return [[int(e.source[0]), int(e.source[1]), int(e.target[1]), int(e.weight)] for e in edges]


def full_corner_valid_depth(rows: Sequence[int], d: int) -> bool:
    if len(rows) != d + 1:
        return False
    if not kernel.north_exterior_valid(rows[0]):
        return False
    if any(kernel.rows_have_block(rows[i], rows[i + 1]) for i in range(d)):
        return False
    return all(kernel.completed_center_row_valid(rows, c) for c in range(d))


def min_four_cycle_from_transfer(transfer: np.ndarray, target: int) -> tuple[int | None, set[tuple[int, int]]]:
    """Compute the exact four-cycle minimum (when <= target, or true min if small) and exact supported arcs."""
    rs, cs = np.nonzero(transfer <= target)
    sparse_T = {(int(r), int(c)): int(transfer[int(r), int(c)]) for r, c in zip(rs, cs)}
    supp_arcs = supported_arcs(sparse_T, target)
    if supp_arcs:
        active = sorted({u for arc in supp_arcs for u in arc})
        a_idx = {u: i for i, u in enumerate(active)}
        ma = len(active)
        sub = np.full((ma, ma), SHORT_INF, dtype=np.int16)
        for u, v in supp_arcs:
            sub[a_idx[u], a_idx[v]] = sparse_T[(u, v)]
        sub2 = np.full((ma, ma), SHORT_INF, dtype=np.int16)
        for k in range(ma):
            np.minimum(sub2, sub[:, k, None] + sub[k, None, :], out=sub2)
        min_4cyc = int(np.min(sub2.astype(np.int32) + sub2.T.astype(np.int32)))
        return min_4cyc, supp_arcs

    # No cycle <= target exists; compute true exact minimum if matrix is small (<= 512 states)
    m = transfer.shape[0]
    if m == 0:
        return None, set()
    if m <= 512:
        big = np.int32(100_000_000)
        mat = transfer.astype(np.int32, copy=True)
        mat[mat >= INF] = big
        t2 = np.full((m, m), big, dtype=np.int32)
        for k in range(m):
            np.minimum(t2, mat[:, k, None] + mat[k, None, :], out=t2)
        best = int(np.min(t2.astype(np.int64) + t2.T.astype(np.int64)))
        return (best if best < int(big) else None), set()
    return None, set()


def extract_stage_and_support(
    n: int,
    d: int,
    target: int,
    nodes: list[tuple[int, int]],
    edges: list[kernel.Edge],
    rel: list[dict[str, Any]],
    sources: list[tuple[int, int]],
    patches_by_key: dict[tuple[tuple[int, int], tuple[int, int]], list[tuple[list[int], int]]] | None,
):
    configure_depth(d)
    L = n - 2 * d
    if not sources or not edges:
        stage = {
            "depth": d,
            "straight_side_length": L,
            "edge_state_count": len(nodes),
            "edge_transition_count": len(edges),
            "edge_sha256": digest_json(edge_payload_list(edges)),
            "corner_mapping_count": len(rel),
            "corner_output_state_count": len(sources),
            "minimum_relation_sha256": digest_json(rel),
            "supported_arc_count": 0,
            "minimum_four_cycle_cost": None,
            "global_slack": None,
            "target_survives": False,
        }
        return stage, None, {}, {}, {}, {}

    paths = path_matrix(nodes, edges, sources, L)
    transfer = side_transfer(paths, rel, nodes, sources)
    min_4cyc, supp_arcs = min_four_cycle_from_transfer(transfer, target)

    if not supp_arcs or min_4cyc is None or min_4cyc > target:
        stage = {
            "depth": d,
            "straight_side_length": L,
            "edge_state_count": len(nodes),
            "edge_transition_count": len(edges),
            "edge_sha256": digest_json(edge_payload_list(edges)),
            "corner_mapping_count": len(rel),
            "corner_output_state_count": len(sources),
            "minimum_relation_sha256": digest_json(rel),
            "supported_arc_count": 0,
            "minimum_four_cycle_cost": min_4cyc,
            "global_slack": None,
            "target_survives": False,
        }
        return stage, min_4cyc, {}, {}, {}, {}

    active = sorted({u for arc in supp_arcs for u in arc})
    a_idx = {u: i for i, u in enumerate(active)}
    ma = len(active)
    sub = np.full((ma, ma), SHORT_INF, dtype=np.int16)
    for u, v in supp_arcs:
        sub[a_idx[u], a_idx[v]] = int(transfer[u, v])
    sub2 = np.full((ma, ma), SHORT_INF, dtype=np.int16)
    for k in range(ma):
        np.minimum(sub2, sub[:, k, None] + sub[k, None, :], out=sub2)
    sub3 = np.full((ma, ma), SHORT_INF, dtype=np.int16)
    for k in range(ma):
        np.minimum(sub3, sub2[:, k, None] + sub[k, None, :], out=sub3)

    arc_mc = {(u, v): target - int(sub3[a_idx[v], a_idx[u]]) for u, v in supp_arcs}

    node_idx = {s: i for i, s in enumerate(nodes)}
    rel_by_out = defaultdict(list)
    src_idx = {s: i for i, s in enumerate(sources)}
    for row in rel:
        rel_by_out[src_idx[tuple(row["outgoing"])]].append((tuple(row["incoming"]), int(row["cost"])))
    corner_mc: dict[tuple[tuple[int, int], tuple[int, int]], int] = {}
    path_mc: dict[tuple[int, int], int] = {}
    for (u, v), max_arc in arc_mc.items():
        for inc, c_min in rel_by_out[v]:
            inc_i = node_idx[inc]
            p_min = int(paths[u, inc_i])
            if p_min + c_min <= max_arc:
                corner_mc[(inc, sources[v])] = max(corner_mc.get((inc, sources[v]), -1), max_arc - p_min)
                path_mc[(u, inc_i)] = max(path_mc.get((u, inc_i), -1), max_arc - c_min)

    u_set = sorted({u for u, _ in path_mc})
    inc_set = sorted({inc_i for _, inc_i in path_mc})
    fwd = [np.full((len(u_set), len(nodes)), INF, dtype=np.int16)]
    for ui, u in enumerate(u_set):
        fwd[0][ui, node_idx[sources[u]]] = 0
    inc_by_tgt: list[list[tuple[int, int]]] = [[] for _ in nodes]
    out_by_src: list[list[tuple[int, int]]] = [[] for _ in nodes]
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

    u_pm = {u: i for i, u in enumerate(u_set)}
    i_pm = {inc_i: i for i, inc_i in enumerate(inc_set)}
    d_edges: dict[tuple[tuple[int, int], tuple[int, int]], int] = {}
    d_first: dict[tuple[int, int], set[tuple[int, int, int, int]]] = defaultdict(set)
    d_last: dict[tuple[int, int], set[tuple[int, int, int, int]]] = defaultdict(set)
    E_si = np.array([node_idx[e.source] for e in edges], dtype=np.int32)
    E_ti = np.array([node_idx[e.target] for e in edges], dtype=np.int32)
    E_w = np.array([e.weight for e in edges], dtype=np.int32)
    incs_by_u = defaultdict(list)
    for (u, inc_i), pa in path_mc.items():
        incs_by_u[u].append((i_pm[inc_i], pa))
    for u, ip_pa_list in incs_by_u.items():
        up = u_pm[u]
        ips = np.array([x[0] for x in ip_pa_list], dtype=np.int32)
        pas = np.array([x[1] for x in ip_pa_list], dtype=np.int32)[:, None]
        for step in range(L):
            fr = fwd[step][up].astype(np.int32)
            best_br = np.min(bwd[L - 1 - step][ips].astype(np.int32) - pas, axis=0)
            for ei in np.flatnonzero(fr[E_si] + E_w + best_br[E_ti] <= 0):
                e = edges[int(ei)]
                d_edges[(e.source, e.target)] = int(e.weight)
                if step == 0:
                    d_first[e.source].add((e.source[0], e.source[1], e.target[1], int(e.weight)))
                if step == L - 1:
                    d_last[e.target].add((e.source[0], e.source[1], e.target[1], int(e.weight)))

    phys_count = (
        sum(len([1 for _, c in patches_by_key[k] if c <= mc]) for k, mc in corner_mc.items())
        if patches_by_key is not None
        else None
    )
    stage = {
        "depth": d,
        "straight_side_length": L,
        "edge_state_count": len(nodes),
        "edge_transition_count": len(edges),
        "edge_sha256": digest_json(edge_payload_list(edges)),
        "corner_mapping_count": len(rel),
        "corner_output_state_count": len(sources),
        "minimum_relation_sha256": digest_json(rel),
        "supported_arc_count": len(supp_arcs),
        "supported_corner_key_count": len(corner_mc),
        "supported_edge_transition_count": len(d_edges),
        "retained_physical_patch_count": phys_count,
        "minimum_four_cycle_cost": min_4cyc,
        "global_slack": target - min_4cyc,
        "target_survives": True,
    }
    return stage, min_4cyc, corner_mc, d_edges, d_first, d_last


def bounded_lift_one_depth(
    d_from: int,
    global_slack: int,
    corner_mc: dict[tuple[tuple[int, int], tuple[int, int]], int],
    d_edges: dict[tuple[tuple[int, int], tuple[int, int]], int],
    d_first: dict[tuple[int, int], set[tuple[int, int, int, int]]],
    d_last: dict[tuple[int, int], set[tuple[int, int, int, int]]],
    prev_patches_by_key: dict[tuple[tuple[int, int], tuple[int, int]], list[tuple[list[int], int]]] | None,
):
    d_to = d_from + 1
    next_patches_by_key: dict[tuple[tuple[int, int], tuple[int, int]], list[tuple[tuple[int, ...], int]]] = defaultdict(list)
    next_corner_min: dict[tuple[tuple[int, int], tuple[int, int]], int] = {}

    for (inc_prev, out_prev), max_c_prev in sorted(corner_mc.items()):
        if d_from == 5:
            p_list = enumerate_d5_patches(inc_prev, out_prev, max_c_prev)
        else:
            assert prev_patches_by_key is not None
            p_list = [(rows, c) for (rows, c) in prev_patches_by_key[(inc_prev, out_prev)] if c <= max_c_prev]
        configure_depth(d_to)
        last_list = sorted(d_last[inc_prev])
        first_list = sorted(d_first[out_prev])
        for rows_prev, cp in p_list:
            for l_left, _, _, w_last in last_list:
                for _, _, f_right, w_first in first_list:
                    for diag in (0, 1):
                        rows_next = [rows_prev[r] | (((f_right >> r) & 1) << d_to) for r in range(d_to)]
                        rows_next.append(l_left | (diag << d_to))
                        if not full_corner_valid_depth(rows_next, d_to):
                            continue
                        added = int(kernel.chu_wastage(kernel.patch_pattern(rows_next, d_from, d_from)))
                        if added > global_slack:
                            continue
                        c_next = int(cp) + int(w_last) + int(w_first) + added
                        inc_next, out_next = kernel.corner_states(rows_next)
                        key = (inc_next, out_next)
                        next_patches_by_key[key].append((tuple(rows_next), c_next))
                        if key not in next_corner_min or c_next < next_corner_min[key]:
                            next_corner_min[key] = c_next

    dedup_patches: dict[tuple[tuple[int, int], tuple[int, int]], list[tuple[list[int], int]]] = {}
    for k, items in next_patches_by_key.items():
        dedup_patches[k] = [(list(r), c) for r, c in sorted(set(items))]

    configure_depth(d_to)
    lifted_edge_set: set[tuple[tuple[int, int], tuple[int, int], int]] = set()
    for (s_prev, t_prev), w_prev in sorted(d_edges.items()):
        a_p, b_p = s_prev
        _, c_p = t_prev
        for ba, bb, bc in product((0, 1), repeat=3):
            a_n = a_p | (ba << d_to)
            b_n = b_p | (bb << d_to)
            c_n = c_p | (bc << d_to)
            if kernel.rows_have_block(a_n, b_n) or kernel.rows_have_block(b_n, c_n):
                continue
            pat_n = kernel.local_pattern(a_n, b_n, c_n, d_to)
            if not kernel.is_stable_pattern(pat_n):
                continue
            added = int(kernel.chu_wastage(pat_n))
            if added > global_slack:
                continue
            lifted_edge_set.add(((a_n, b_n), (b_n, c_n), int(w_prev) + added))

    next_edges = [kernel.Edge(s, t, w) for s, t, w in sorted(lifted_edge_set)]
    next_nodes = sorted({e.source for e in next_edges} | {e.target for e in next_edges})
    next_nodes_set = set(next_nodes)
    # At L == 0 (d_to == n // 2), adjacent corners join directly without intermediate straight edges,
    # so retain all valid lifted corner mappings in next_corner_min when next_edges is only for L > 0!
    next_rel_all = [
        {"incoming": [int(k[0][0]), int(k[0][1])], "outgoing": [int(k[1][0]), int(k[1][1])], "cost": int(c)}
        for k, c in sorted(next_corner_min.items())
    ]
    next_rel_edge_filtered = [
        r for r in next_rel_all if tuple(r["incoming"]) in next_nodes_set and tuple(r["outgoing"]) in next_nodes_set
    ]
    next_sources = sorted({tuple(r["outgoing"]) for r in next_rel_edge_filtered})
    return next_nodes, next_edges, next_rel_edge_filtered, next_rel_all, next_sources, dedup_patches


def verify_terminal_certificate(record: dict[str, Any]) -> dict[str, Any]:
    """Fast independent mathematical check of a stored terminal exclusion certificate."""
    scope = record["scope"]
    n = int(scope["n"])
    target_pop = int(scope["target_population_excluded"])
    target_w = int(scope["target_wastage"])
    if 2 * n * n + 4 * n - 4 * target_pop != target_w:
        raise AssertionError(f"wastage identity mismatch for n={n}")

    term = record["terminal_certificate"]
    d = int(term["depth"])
    L = int(term["straight_side_length"])
    if L != n - 2 * d:
        raise AssertionError(f"terminal straight side length mismatch for n={n}")

    if term["kind"] == "positive_length_ring_exceeds_target":
        edges = [kernel.Edge((int(a), int(b)), (int(b), int(c)), int(w)) for a, b, c, w in term["edges"]]
        rel = term["minimum_relation"]
        nodes = sorted({e.source for e in edges} | {e.target for e in edges})
        valid = set(nodes)
        rel_f = [r for r in rel if tuple(r["incoming"]) in valid and tuple(r["outgoing"]) in valid]
        sources = sorted({tuple(r["outgoing"]) for r in rel_f})
        if sources and edges:
            paths = path_matrix(nodes, edges, sources, L)
            transfer = side_transfer(paths, rel_f, nodes, sources)
            min_4cyc, supp = min_four_cycle_from_transfer(transfer, target_w)
        else:
            min_4cyc, supp = None, set()
        if supp or (min_4cyc is not None and min_4cyc <= target_w):
            raise AssertionError(f"terminal positive-length ring for n={n} does not exclude target {target_w}")
        return {"n": n, "terminal_depth": d, "kind": term["kind"], "recomputed_minimum": min_4cyc}

    if term["kind"] == "zero_length_corner_join_exceeds_target":
        if L != 0:
            raise AssertionError(f"zero-length join requires L=0, got L={L}")
        rel_all = term["endpoint_minima"]
        verts = sorted({tuple(row[0]) for row in rel_all} | {tuple(row[1]) for row in rel_all})
        v_idx = {v: i for i, v in enumerate(verts)}
        m = len(verts)
        transfer = np.full((m, m), INF, dtype=np.int32)
        for inc, out, cost in rel_all:
            u, v = v_idx[tuple(inc)], v_idx[tuple(out)]
            if int(cost) < transfer[u, v]:
                transfer[u, v] = int(cost)
        min_4cyc, supp = min_four_cycle_from_transfer(transfer, target_w)
        if supp or (min_4cyc is not None and min_4cyc <= target_w):
            raise AssertionError(f"terminal L=0 join for n={n} does not exclude target {target_w}")
        return {"n": n, "terminal_depth": d, "kind": term["kind"], "recomputed_minimum": min_4cyc}

    raise AssertionError(f"unknown terminal certificate kind: {term['kind']}")


def build_for_n(
    n: int,
    base5: tuple[list[tuple[int, int]], list[kernel.Edge], list[dict[str, Any]], list[tuple[int, int]]],
) -> dict[str, Any]:
    opt_pop, target_pop = TARGETS[n]
    target_w = 2 * n * n + 4 * n - 4 * target_pop

    witness_path = ROOT / f"constructions/n{n:02d}.json"
    w_payload = json.loads(witness_path.read_text(encoding="utf-8"))
    va = verify_file_life(witness_path)
    vb = verify_grid_src(w_payload["grid"], claimed_cells=opt_pop)
    if not (va.valid and vb.valid and va.n == vb.n == n and va.population == vb.population == opt_pop):
        raise AssertionError(f"lower witness check failed for n={n}")

    nodes, edges, rel, sources = base5
    rel_all = rel
    patches_by_key = None
    max_d = n // 2
    stages: list[dict[str, Any]] = []
    terminal_cert: dict[str, Any] | None = None

    for d in range(5, max_d + 1):
        L = n - 2 * d
        if L > 0:
            stage, min_4cyc, corner_mc, d_edges, d_first, d_last = extract_stage_and_support(
                n, d, target_w, nodes, edges, rel, sources, patches_by_key
            )
            stages.append(stage)
            if not stage["target_survives"]:
                terminal_cert = {
                    "kind": "positive_length_ring_exceeds_target",
                    "depth": d,
                    "straight_side_length": L,
                    "edges": edge_payload_list(edges),
                    "minimum_relation": rel,
                    "minimum_four_cycle_cost": min_4cyc,
                }
                break
            assert min_4cyc is not None
            slack = target_w - min_4cyc
            nodes, edges, rel, rel_all, sources, patches_by_key = bounded_lift_one_depth(
                d, slack, corner_mc, d_edges, d_first, d_last, patches_by_key
            )
        else:
            # Terminal L == 0 direct four-corner join!
            endpoint_minima = [
                [r["incoming"], r["outgoing"], int(r["cost"])]
                for r in rel_all
            ]
            verts = sorted({tuple(r[0]) for r in endpoint_minima} | {tuple(r[1]) for r in endpoint_minima})
            v_idx = {v: i for i, v in enumerate(verts)}
            m = len(verts)
            transfer = np.full((m, m), INF, dtype=np.int32)
            for inc, out, cost in endpoint_minima:
                u, v = v_idx[tuple(inc)], v_idx[tuple(out)]
                if cost < transfer[u, v]:
                    transfer[u, v] = cost
            min_4cyc, supp_arcs = min_four_cycle_from_transfer(transfer, target_w)
            if supp_arcs or (min_4cyc is not None and min_4cyc <= target_w):
                raise AssertionError(f"n={n} target survived to L=0!")
            ins = {tuple(r[0]) for r in endpoint_minima}
            outs = {tuple(r[1]) for r in endpoint_minima}
            stages.append(
                {
                    "depth": d,
                    "straight_side_length": 0,
                    "corner_mapping_count": len(endpoint_minima),
                    "distinct_incoming_state_count": len(ins),
                    "distinct_outgoing_state_count": len(outs),
                    "incoming_outgoing_intersection_count": len(ins & outs),
                    "supported_arc_count": 0,
                    "minimum_four_cycle_cost": min_4cyc,
                    "global_slack": None,
                    "target_survives": False,
                }
            )
            terminal_cert = {
                "kind": "zero_length_corner_join_exceeds_target",
                "depth": d,
                "straight_side_length": 0,
                "endpoint_minima": endpoint_minima,
                "distinct_incoming_state_count": len(ins),
                "distinct_outgoing_state_count": len(outs),
                "incoming_outgoing_intersection_count": len(ins & outs),
                "minimum_four_cycle_cost": min_4cyc,
            }
            break

    if terminal_cert is None:
        raise AssertionError(f"n={n} did not terminate by max_d={max_d}")

    dep_files = [
        f"constructions/n{n:02d}.json",
        "scripts/closures/certify_late_transients.py",
        "scripts/boundary/depth4_boundary_census.py",
        "scripts/boundary/certify_depth4_ring.py",
        "scripts/boundary/certify_depth5_ring.py",
        "scripts/boundary/certify_residue7_depth6_ring.py",
        "src/cycle_join.py",
    ]
    record: dict[str, Any] = {
        "schema": "late-transient-boundary-exclusion-v1",
        "claim": f"C({n})={opt_pop}",
        "theorem": f"C({n})<={opt_pop}",
        "scope": {
            "n": n,
            "proved_optimum": opt_pop,
            "target_population_excluded": target_pop,
            "target_wastage": target_w,
            "start_depth": 5,
            "terminal_depth": terminal_cert["depth"],
            "pure_blockfree_boundary_exclusion": True,
        },
        "completeness_invariant": (
            "Every connected still life of population > 4 is block-free. At each depth d, "
            "every directed four-cycle of side transfers with total wastage <= W_target is "
            "retained via exact bitset cycle joins, and every physical corner and straight-edge "
            "extension within the exact per-arc and global slack budget W_target - min_4cyc(d) "
            "is lifted to depth d+1. By induction on d, the projection of every block-free n x n "
            "still life of population >= P_target lies in the retained language."
        ),
        "lower_bound_witness": {
            "path": f"constructions/n{n:02d}.json",
            "population": opt_pop,
            "wastage": 2 * n * n + 4 * n - 4 * opt_pop,
            "dual_verifier_accepted": True,
            "sha256": sha256_file(witness_path),
        },
        "stages": stages,
        "terminal_certificate": terminal_cert,
        "conclusion": {
            "target_population_excluded": target_pop,
            "target_survives": False,
            "connected_upper_bound": opt_pop,
            "exact_value": opt_pop,
            "excluded_at_depth": terminal_cert["depth"],
        },
        "file_sha256": {rel_p: sha256_file(ROOT / rel_p) for rel_p in dep_files},
        "record_sha256_excluding_this_field": None,
    }
    verify_terminal_certificate(record)
    canonical = json.dumps(record, sort_keys=True, separators=(",", ":")).encode("utf-8")
    record["record_sha256_excluding_this_field"] = hashlib.sha256(canonical).hexdigest()
    return record


def cert_path_for_n(n: int) -> Path:
    _, target_pop = TARGETS[n]
    return ROOT / "certificates" / "exact_closures" / f"n{n}" / f"population{target_pop}_exclusion.json"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--n", type=int, choices=sorted(TARGETS.keys()), nargs="*", help="sizes to certify (default: all 4)")
    parser.add_argument("--verify", action="store_true", help="regenerate and verify exact match with stored certificates")
    args = parser.parse_args()

    selected = sorted(args.n) if args.n else sorted(TARGETS.keys())
    configure_depth(5)
    nodes5, edges5 = kernel.build_edge_graph()
    rel5, _ = kernel.build_corner_relation(set(nodes5))
    sources5 = sorted({tuple(row["outgoing"]) for row in rel5})
    base5 = (nodes5, edges5, rel5, sources5)

    for n in selected:
        record = build_for_n(n, base5)
        out_path = cert_path_for_n(n)
        if args.verify:
            stored = json.loads(out_path.read_text(encoding="utf-8"))
            if stored != record:
                raise SystemExit(f"stored closure certificate differs for n={n}: {out_path}")
            print("VERIFIED", record["claim"], f"depth={record['conclusion']['excluded_at_depth']}", record["record_sha256_excluding_this_field"], flush=True)
        else:
            out_path.parent.mkdir(parents=True, exist_ok=True)
            out_path.write_text(json.dumps(record, sort_keys=True, separators=(",", ":")) + "\n", encoding="utf-8")
            print("CERTIFIED", record["claim"], f"depth={record['conclusion']['excluded_at_depth']}", record["record_sha256_excluding_this_field"], flush=True)


if __name__ == "__main__":
    main()
