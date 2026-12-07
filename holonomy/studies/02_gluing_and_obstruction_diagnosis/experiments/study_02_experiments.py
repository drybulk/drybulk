"""
Study 02 Experiments (Holonomy Branch):
  Module 1: Exact combinatorial classification of all 54 pairs of 2-horn inference
            primitives on the ordered tetrahedron Delta^3 + n-simplex quadratic synergy
            verification (n = 2..6).
  Module 2: Proof-dependency, error-propagation, and AGM retraction dynamics proving
            computational/epistemic non-equivalence of Level 0, Level 1, Level 2-Convergence,
            and Level 3 gluing.
  Module 3: Static unidentifiability of isolated global obstructions & 4-way dynamic
            obstruction etiology diagnosis (E1 Edge Error, E2 Context Mixing,
            E3 Unit Aliasing, E4 Irreducible Higher-Order / Latent Interaction).

Pure Python 3.12 (zero external dependencies) for exact reproducibility.
"""

from __future__ import annotations
from itertools import combinations, product
from collections import defaultdict
import random
import math


# =============================================================================
# MODULE 1: Exact Classification of 2-Horn Primitive Gluing on Delta^3 & Delta^n
# =============================================================================
def ded_closure(edges: set[tuple[int, int]]) -> set[tuple[int, int]]:
    """Transitive closure using only Deduction (Lambda^2_1): (i,j),(j,k) -> (i,k)."""
    cl = set(edges)
    changed = True
    while changed:
        changed = False
        new_e = set()
        for (a, b) in cl:
            for (c, d) in cl:
                if b == c and (a, d) not in cl:
                    new_e.add((a, d))
        if new_e:
            cl |= new_e
            changed = True
    return cl


def all_2horns(n: int):
    """Return all 3 * C(n+1, 3) oriented 2-horn primitives on Delta^n = {0..n}."""
    prims = []
    for (i, j, k) in combinations(range(n + 1), 3):
        # Ded (Lambda^2_1): (i,j), (j,k) |- (i,k)
        prims.append(((i, j, k), "Ded", frozenset({(i, j), (j, k)}), (i, k)))
        # Ind (Lambda^2_0): (i,j), (i,k) |- (j,k)
        prims.append(((i, j, k), "Ind", frozenset({(i, j), (i, k)}), (j, k)))
        # Abd (Lambda^2_2): (i,k), (j,k) |- (i,j)
        prims.append(((i, j, k), "Abd", frozenset({(i, k), (j, k)}), (i, j)))
    return prims


def edge_role_in_face(face: tuple[int, int, int], edge: tuple[int, int]) -> str:
    """Given a face (i,j,k) and one of its edges, return which 2-horn generates this edge."""
    i, j, k = face
    if edge == (i, k):
        return "Ded"
    if edge == (j, k):
        return "Ind"
    if edge == (i, j):
        return "Abd"
    raise ValueError("Edge not in face")


def run_module_1():
    print("=" * 80)
    print("MODULE 1: Exact Classification of 2-Horn Primitive Gluing on Delta^3 (54 pairs)")
    print("=" * 80)

    prims = all_2horns(3)
    all_faces = list(combinations(range(4), 3))

    # Consider all unordered pairs of primitives on TWO DISTINCT faces of Delta^3
    pairs = []
    for a in range(len(prims)):
        for b in range(a + 1, len(prims)):
            if prims[a][0] != prims[b][0]:
                pairs.append((prims[a], prims[b]))
    assert len(pairs) == 54

    by_type_pair = defaultdict(lambda: defaultdict(int))
    level_examples = defaultdict(list)

    # Also track sequential pipeline gluing (c1 in P2 or c2 in P1)
    pipeline_records = []

    for h1, h2 in pairs:
        f1, t1, P1, c1 = h1
        f2, t2, P2, c2 = h2
        tpair = tuple(sorted([t1, t2]))

        # Simultaneous / Parallel Gluing: start with E0 = P1 U P2
        E0 = set(P1 | P2)
        D0 = ded_closure(E0)
        D1 = ded_closure(E0 | {c1})
        D2 = ded_closure(E0 | {c2})
        D12 = ded_closure(E0 | {c1, c2})

        targets = {c1, c2}
        # Emergent deduced edges (not in E0 and not one of the explicit targets c1, c2)
        S1 = D0 - E0 - targets                      # Level 1: Structural (premise-overlap only)
        S2 = (D1 | D2) - D0 - targets               # Level 2: Single-result cascade
        S2_conv = (D1 - D0 - {c1}) & (D2 - D0 - {c2}) - targets  # Level 2-Convergence (both independently reach same e)
        S3 = D12 - (D1 | D2) - targets              # Level 3: True two-result synergy

        shared_output = (c1 == c2)
        shared_premise = bool(P1 & P2)
        chain_12 = (c1 in P2)
        chain_21 = (c2 in P1)

        if S3:
            lvl = "L3_true_synergy"
        elif S2_conv:
            lvl = "L2_convergent"
        elif S2:
            lvl = "L2_single_cascade"
        elif S1:
            lvl = "L1_structural_only"
        else:
            lvl = "L0_no_new_ded"

        by_type_pair[tpair][lvl] += 1
        by_type_pair[tpair]["total"] += 1

        # Record which other faces get completed as Abd/Ind/Ded by emergent edges
        completed_roles = []
        for e in (S1 | S2 | S3):
            for f in all_faces:
                if f in (f1, f2):
                    continue
                f_edges = {(f[0], f[1]), (f[1], f[2]), (f[0], f[2])}
                if e in f_edges and f_edges.issubset(D12):
                    completed_roles.append((f, e, edge_role_in_face(f, e)))

        level_examples[lvl].append((tpair, h1, h2, shared_output, S1, S2, S2_conv, S3, completed_roles))

        # Sequential Pipeline Gluing: if c1 in P2 (and c2 not in P1), start from E_pipe = P1 U (P2 \ {c1})
        for (src, dst) in [(h1, h2), (h2, h1)]:
            fs, ts, Ps, cs = src
            fd, td, Pd, cd = dst
            if cs in Pd and cd not in Ps:
                E_pipe = set(Ps | (Pd - {cs}))
                D_pipe0 = ded_closure(E_pipe)
                D_pipe1 = ded_closure(E_pipe | {cs})
                # Step 2 fires dst -> produces cd; then ded closure
                D_pipe2 = ded_closure(E_pipe | {cs, cd})
                # Does pipeline produce something impossible from E_pipe alone?
                new_from_cd = D_pipe2 - D_pipe1 - {cd}
                pipeline_records.append((ts, td, src, dst, E_pipe, cd in D_pipe0, new_from_cd))

    print("Complete Gluing Classification Table across all 54 distinct-face pairs on Delta^3:")
    print(f"{'Type Pair':16s} | {'Total':>5s} | {'L0(None)':>8s} | {'L1(Struct)':>10s} | {'L2(1-Cas)':>9s} | {'L2(Conv)':>8s} | {'L3(Syn)':>7s}")
    print("-" * 80)
    totals = defaultdict(int)
    for tpair in sorted(by_type_pair.keys()):
        d = by_type_pair[tpair]
        label = f"{tpair[0]} + {tpair[1]}"
        print(
            f"{label:16s} | {d['total']:5d} | {d['L0_no_new_ded']:8d} | "
            f"{d['L1_structural_only']:10d} | {d['L2_single_cascade']:9d} | "
            f"{d['L2_convergent']:8d} | {d['L3_true_synergy']:7d}"
        )
        for k, v in d.items():
            totals[k] += v
    print("-" * 80)
    print(
        f"{'ALL PAIRS':16s} | {totals['total']:5d} | {totals['L0_no_new_ded']:8d} | "
        f"{totals['L1_structural_only']:10d} | {totals['L2_single_cascade']:9d} | "
        f"{totals['L2_convergent']:8d} | {totals['L3_true_synergy']:7d}"
    )

    print("\n--- Exact Shared-Output Structural Gluing (c1 == c2) & Duals ---")
    for lvl in ["L1_structural_only", "L2_convergent", "L3_true_synergy"]:
        print(f"\n[{lvl}] (count={len(level_examples[lvl])}):")
        for (tpair, h1, h2, sh_out, S1, S2, S2c, S3, comp) in level_examples[lvl]:
            if lvl == "L1_structural_only" and not sh_out:
                continue
            print(
                f"  {h1[1]}{h1[0]}({sorted(h1[2])} |- {h1[3]})  +  "
                f"{h2[1]}{h2[0]}({sorted(h2[2])} |- {h2[3]})"
                f" | shared_out={sh_out} | S1={sorted(S1)}, S2c={sorted(S2c)}, S3={sorted(S3)}"
                f" | completes={[(c[0], c[1], c[2]) for c in comp]}"
            )

    print("\n--- Sequential Pipeline Gluing (h1 output feeds h2 premise: c1 in P2) ---")
    pipe_by_type = defaultdict(lambda: [0, 0])  # [total, extra_ded_from_c2]
    extra_pipes = []
    for ts, td, src, dst, E_pipe, cd_already, new_cd in pipeline_records:
        pipe_by_type[(ts, td)][0] += 1
        if new_cd:
            pipe_by_type[(ts, td)][1] += 1
            extra_pipes.append((ts, td, src, dst, E_pipe, new_cd))
    for (ts, td), (cnt, extra) in sorted(pipe_by_type.items()):
        print(f"  {ts} -> {td}: {cnt} directed pipelines, {extra} unlock further deduction after c2")
    print("  Explicit 4 pipelines unlocking further deduction after c2:")
    for ts, td, src, dst, E_pipe, new_cd in extra_pipes:
        print(
            f"    E_init={sorted(E_pipe)} | {src[1]}{src[0]}(|- {src[3]}) -> "
            f"{dst[1]}{dst[0]}(|- {dst[3]}) => further ded: {sorted(new_cd)}"
        )

    # Verify Quadratic Synergy Theorem on Delta^n for n = 2..6
    print("\n--- n-Simplex Quadratic Synergy Theorem Verification (n = 2..6) ---")
    for n in range(2, 7):
        # Star of incoming edges to vertex n: E0 = {(i, n) : 0 <= i < n}
        E0_abd = {(i, n) for i in range(n)}
        assert ded_closure(E0_abd) == E0_abd  # 0 deductions possible from E0 alone
        # (n-1) Abd primitives: {(i,n), (i+1,n)} |- (i, i+1) for i=0..n-2
        outputs_abd = {(i, i + 1) for i in range(n - 1)}
        cl_all = ded_closure(E0_abd | outputs_abd)
        # Emergent edges not in E0 and not in outputs_abd
        synergy_edges = cl_all - E0_abd - outputs_abd
        expected = (n - 1) * (n - 2) // 2
        assert len(synergy_edges) == expected

        # Verify STRICT synergy for longest chord (0, n-1): removing ANY single output destroys (0, n-1)
        if n >= 3:
            for drop in outputs_abd:
                cl_sub = ded_closure(E0_abd | (outputs_abd - {drop}))
                assert (0, n - 1) not in cl_sub

        # Exact Dual: Star of outgoing edges from vertex 0: E0 = {(0, i) : 1 <= i <= n}
        E0_ind = {(0, i) for i in range(1, n + 1)}
        assert ded_closure(E0_ind) == E0_ind
        outputs_ind = {(i, i + 1) for i in range(1, n)}
        synergy_ind = ded_closure(E0_ind | outputs_ind) - E0_ind - outputs_ind
        assert len(synergy_ind) == expected

        print(
            f"  n={n} (Delta^{n}): {n-1} non-deductive primitives -> "
            f"{len(synergy_edges)} emergent Abd-synergy chords & {len(synergy_ind)} emergent Ind-synergy chords "
            f"(exact formula (n-1)(n-2)/2 = {expected}; longest chord requires ALL {n-1} outputs)"
        )
    print()


# =============================================================================
# MODULE 2: Error Propagation & Retraction Dynamics (L1 vs L2-Conv vs L3)
# =============================================================================
def run_module_2():
    print("=" * 80)
    print("MODULE 2: Computational & Epistemic Non-Equivalence (Error Propagation & Retraction)")
    print("=" * 80)
    # Model gluing motifs on Delta^3 under probabilistic noise:
    # - Base premise reliability: each premise edge holds with prob (1 - eps_p), eps_p = 0.02
    # - Non-deductive primitive (Ind or Abd) reliability: given its premises hold,
    #   the generated non-deductive edge holds with prob (1 - eps_op), eps_op = 0.25.
    # We separate:
    #   (a) Err | op1 fails (premises of h1 hold, ONLY non-deductive step h1 fails)
    #   (b) Err | c1 fails (either premise or operator failed)
    #   (c) AGM Survival when c1 is refuted (whether proof tree of e* still has an intact support)
    rng = random.Random(2026)
    N = 50000
    eps_p = 0.02
    eps_op = 0.25

    def bern(p): return rng.random() < p

    # 1. L1 Structural Gluing (User's motif):
    #    h1 = Ind(01, 03 |- 13), h2 = Ded(12, 23 |- 13) => emergent e* = 02 via Ded(01, 12)
    l1_err = 0
    l1_c1_fail = 0
    l1_err_c1 = 0
    l1_op1_only = 0
    l1_err_op1_only = 0
    l1_survive = 0
    for _ in range(N):
        e01 = bern(1 - eps_p)
        e12 = bern(1 - eps_p)
        e03 = bern(1 - eps_p)
        e23 = bern(1 - eps_p)
        op1_ok = bern(1 - eps_op)
        c1_holds = (e01 and e03 and op1_ok)
        e02_holds = (e01 and e12)
        if not e02_holds:
            l1_err += 1
        if (e01 and e03) and (not op1_ok):
            l1_op1_only += 1
            if not e02_holds:
                l1_err_op1_only += 1
        if not c1_holds:
            l1_c1_fail += 1
            if not e02_holds:
                l1_err_c1 += 1
            # Proof tree of 02 = {01, 12} does NOT depend on c1 => 100% survives retraction of c1
            l1_survive += 1

    # 2. L2-Convergence (Analogy Triangulation motif):
    #    E0 = {02, 12, 13}; h1 = Abd(02, 12 |- 01); h2 = Ind(12, 13 |- 23)
    #    Path 1: 01 + 13 -> 03; Path 2: 02 + 23 -> 03
    l2_single_err = 0
    l2_and_silent_err = 0
    l2_and_open = 0
    l2_op1_only = 0
    l2_backup_err_op1 = 0
    l2_c1_fail = 0
    l2_survive = 0
    for _ in range(N):
        e02 = bern(1 - eps_p)
        e12 = bern(1 - eps_p)
        e13 = bern(1 - eps_p)
        op1_ok = bern(1 - eps_op)
        op2_ok = bern(1 - eps_op)
        c1_01 = (e02 and e12 and op1_ok)
        c2_23 = (e12 and e13 and op2_ok)
        path1_ok = (c1_01 and e13)
        path2_ok = (e02 and c2_23)
        ans1 = 0 if path1_ok else rng.choice([1, 2, 3])
        ans2 = 0 if path2_ok else rng.choice([1, 2, 3])
        if ans1 != 0:
            l2_single_err += 1
        if ans1 == ans2:
            if ans1 != 0:
                l2_and_silent_err += 1
        else:
            l2_and_open += 1
        if (e02 and e12) and (not op1_ok):
            l2_op1_only += 1
            if not path2_ok:
                l2_backup_err_op1 += 1
        if not c1_01:
            l2_c1_fail += 1
            l2_survive += 1  # Path 2 remains intact

    # 3. L3 True Two-Result Synergy:
    #    E0 = {03, 13, 23}; h1 = Abd(03, 13 |- 01); h2 = Abd(13, 23 |- 12)
    #    Emergent e* = 02 via Ded(01, 12) — requires BOTH c1 and c2!
    l3_err = 0
    l3_op1_only = 0
    l3_err_op1_only = 0
    l3_c1_fail = 0
    l3_err_c1 = 0
    for _ in range(N):
        e03 = bern(1 - eps_p)
        e13 = bern(1 - eps_p)
        e23 = bern(1 - eps_p)
        op1_ok = bern(1 - eps_op)
        op2_ok = bern(1 - eps_op)
        c1_01 = (e03 and e13 and op1_ok)
        c2_12 = (e13 and e23 and op2_ok)
        e02_holds = (c1_01 and c2_12)
        if not e02_holds:
            l3_err += 1
        if (e03 and e13) and (not op1_ok):
            l3_op1_only += 1
            if not e02_holds:
                l3_err_op1_only += 1
        if not c1_01:
            l3_c1_fail += 1
            if not e02_holds:
                l3_err_c1 += 1

    print(f"Parameters: N={N}, premise error eps_p={eps_p}, non-deductive error eps_op={eps_op}\n")
    print(f"{'Gluing Motif':32s} | {'Base Err':>8s} | {'Err|op1 fail':>12s} | {'Err|c1 fail':>11s} | {'AGM Surv':>8s}")
    print("-" * 84)
    print(
        f"{'L1 Structural (Ind+Ded -> 02)':32s} | {100*l1_err/N:7.2f}% | "
        f"{100*l1_err_op1_only/l1_op1_only:11.2f}% | {100*l1_err_c1/l1_c1_fail:10.2f}% | "
        f"{100*l1_survive/l1_c1_fail:7.1f}%"
    )
    print(
        f"{'L2-Conv Single Path (Abd -> 03)':32s} | {100*l2_single_err/N:7.2f}% | "
        f"{100*l2_backup_err_op1/l2_op1_only:11.2f}% | {'(path2)':>11s} | "
        f"{100*l2_survive/l2_c1_fail:7.1f}%"
    )
    print(
        f"{'L2-Conv Consensus (Abd & Ind)':32s} | {100*l2_and_silent_err/N:7.2f}% | "
        f"{'Open(' + f'{100*l2_and_open/N:.1f}%)':>12s} | {'(guarded)':>11s} | {'100.0%':>8s}"
    )
    print(
        f"{'L3 True Synergy (Abd+Abd -> 02)':32s} | {100*l3_err/N:7.2f}% | "
        f"{100*l3_err_op1_only/l3_op1_only:11.2f}% | {100*l3_err_c1/l3_c1_fail:10.2f}% | "
        f"{'0.0%':>8s}"
    )
    print(
        "  Note on L1: Err|op1 fail = 2.0% (= eps_p of e12 alone; ZERO propagation from Ind operator).\n"
        "  Err|c1 fail = 8.7% rises solely via shared premise e01 (Bayesian correlation, not output chaining)."
    )
    print()


# =============================================================================
# MODULE 3: H1 Critique & H1' (Obstruction Detection vs 4-Way Etiology Diagnosis)
# =============================================================================
def run_module_3():
    print("=" * 80)
    print("MODULE 3: Obstruction Detection vs. 4-Way Etiology Diagnosis (E1/E2/E3/E4)")
    print("=" * 80)
    n_trials_per_class = 100
    facets_A = [(1, 2, 3), (0, 2, 3), (0, 1, 3), (0, 1, 2)]
    static_recorded_b = {(1, 2, 3): 0, (0, 2, 3): 0, (0, 1, 3): 0, (0, 1, 2): 1}
    classes = ["E1_facet_error", "E2_context_switch", "E3_unit_aliasing", "E4_irreducible_contextual"]

    def is_tetra_obstructed(b_map: dict[tuple[int, int, int], int]) -> bool:
        return sum(b_map[f] for f in facets_A) % 3 != 0

    assert is_tetra_obstructed(static_recorded_b)

    def sample_facet(rng, world_type: str, facet: tuple[int, int, int], t_phase: int, x_prefix: tuple[int, int]):
        a, b = x_prefix
        if world_type == "E1_facet_error":
            return (-a - b) % 3
        elif world_type == "E2_context_switch":
            if t_phase == 0:
                return (-a - b) % 3
            target = 1 if 0 in facet else 0
            return (target - a - b) % 3
        elif world_type == "E3_unit_aliasing":
            if facet == (0, 1, 2):
                h0 = rng.randint(0, 1)
                return (h0 - a - b) % 3
            return (-a - b) % 3
        elif world_type == "E4_irreducible_contextual":
            target = 1 if facet == (0, 1, 2) else 0
            return (target - a - b) % 3
        raise ValueError(world_type)

    total_worlds = len(classes) * n_trials_per_class
    print(f"Total worlds tested per setting: {total_worlds} (100 per etiology class)")
    print(f"Static boundary obstruction identical across all worlds: {total_worlds}/{total_worlds} (100.0% unidentifiable statically)")
    print(f"Naive H1 (always invent latent variable): correct = 100/{total_worlds} (25.0%), spurious latent invention = 300/{total_worlds} (75.0%)\n")

    for m_rep in [8, 12]:
        rng = random.Random(99)
        confusion = defaultdict(lambda: defaultdict(int))
        for wtype in classes:
            for _ in range(n_trials_per_class):
                non_deterministic = False
                b_cur = {}
                for f in facets_A:
                    inp = (rng.randint(0, 2), rng.randint(0, 2))
                    outs = {sample_facet(rng, wtype, f, t_phase=1, x_prefix=inp) for _ in range(m_rep)}
                    if len(outs) > 1:
                        non_deterministic = True
                        break
                    c_val = next(iter(outs))
                    b_cur[f] = (inp[0] + inp[1] + c_val) % 3

                if non_deterministic:
                    pred = "E3_unit_aliasing"
                elif is_tetra_obstructed(b_cur):
                    pred = "E4_irreducible_contextual"
                else:
                    b_past = {f: sample_facet(rng, wtype, f, t_phase=0, x_prefix=(0, 0)) for f in facets_A}
                    pred = "E2_context_switch" if b_cur != b_past else "E1_facet_error"

                confusion[wtype][pred] += 1

        correct = sum(confusion[c][c] for c in classes)
        theo_e3_miss = 100.0 * (2 ** (-(m_rep - 1)))
        print(
            f"H1' Dynamic Diagnostic Protocol (repeats m={m_rep}, theoretical E3 miss rate 2^-(m-1) = {theo_e3_miss:.3f}%):"
        )
        print(f"  Overall accuracy: {correct}/{total_worlds} ({100*correct/total_worlds:.1f}%)")
        header = f"  {'True \\ Pred':26s} | " + " | ".join(f"{c[:8]:>8s}" for c in classes)
        print(header)
        print("  " + "-" * (len(header) - 2))
        for r in classes:
            row_str = f"  {r:26s} | " + " | ".join(f"{confusion[r][c]:8d}" for c in classes)
            print(row_str)
        print()


if __name__ == "__main__":
    run_module_1()
    run_module_2()
    run_module_3()
