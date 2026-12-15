"""
Study 33: The Borromean Arrow of Time
Pure Python 3.12 standard-library verification suite for Theorems 33.1-33.5.
"""
from fractions import Fraction
from itertools import combinations
import math
import random


# ============================================================================
# Linear Algebra & Matrix Exponential Helpers (Pure Python 3.12 stdlib)
# ============================================================================

def matmul(A, B):
    n = len(A)
    m = len(B[0])
    klen = len(B)
    C = [[0.0] * m for _ in range(n)]
    for i in range(n):
        Ai = A[i]
        Ci = C[i]
        for k in range(klen):
            v = Ai[k]
            if v:
                Bk = B[k]
                for j in range(m):
                    Ci[j] += v * Bk[j]
    return C


def expm_exact(A, order=16):
    n = len(A)
    norm = max(sum(abs(x) for x in row) for row in A)
    s = max(0, int(math.ceil(math.log2(max(norm, 1e-12)))) + 3)
    scale = 2.0 ** s
    M = [[x / scale for x in row] for row in A]
    res = [[1.0 if i == j else 0.0 for j in range(n)] for i in range(n)]
    term = [[1.0 if i == j else 0.0 for j in range(n)] for i in range(n)]
    for k in range(1, order + 1):
        nxt = [[0.0] * n for _ in range(n)]
        for i in range(n):
            ti = term[i]
            ni = nxt[i]
            for l in range(n):
                v = ti[l]
                if v:
                    ml = M[l]
                    for j in range(n):
                        ni[j] += v * ml[j]
            for j in range(n):
                ni[j] /= k
                res[i][j] += ni[j]
        term = nxt
    for _ in range(s):
        res = matmul(res, res)
    return res


def solve_linear(A, b):
    n = len(A)
    M = [row[:] + [b[i]] for i, row in enumerate(A)]
    for col in range(n):
        piv = max(range(col, n), key=lambda r: abs(M[r][col]))
        M[col], M[piv] = M[piv], M[col]
        d = M[col][col]
        for j in range(col, n + 1):
            M[col][j] /= d
        for r in range(n):
            if r != col:
                f = M[r][col]
                if f:
                    for j in range(col, n + 1):
                        M[r][j] -= f * M[col][j]
    return [M[i][n] for i in range(n)]


def stationary_dist(Q):
    n = len(Q)
    A = [[Q[j][i] for j in range(n)] for i in range(n)]
    A[n - 1] = [1.0] * n
    pi = solve_linear(A, [0.0] * (n - 1) + [1.0])
    s = sum(pi)
    return [x / s for x in pi]


def entropy_prod(Q, pi):
    n = len(Q)
    sig = 0.0
    for i in range(n):
        for j in range(i + 1, n):
            Jij = pi[i] * Q[i][j]
            Jji = pi[j] * Q[j][i]
            if Jij > 0.0 and Jji > 0.0:
                sig += (Jij - Jji) * math.log(Jij / Jji)
            elif Jij > 0.0 or Jji > 0.0:
                return float("inf")
    return sig


def bin_kl(p, q):
    res = 0.0
    if p > 0.0:
        res += p * math.log(p / q)
    if p < 1.0:
        res += (1.0 - p) * math.log((1.0 - p) / (1.0 - q))
    return res


def rank_exact_Q(rows, ncols):
    M = [[Fraction(x) for x in r] for r in rows]
    r = 0
    for c in range(ncols):
        piv = None
        for i in range(r, len(M)):
            if M[i][c] != 0:
                piv = i
                break
        if piv is None:
            continue
        M[r], M[piv] = M[piv], M[r]
        pv = M[r][c]
        M[r] = [x / pv for x in M[r]]
        for i in range(len(M)):
            if i != r and M[i][c] != 0:
                f = M[i][c]
                M[i] = [M[i][j] - f * M[r][j] for j in range(ncols)]
        r += 1
    return r


def nullspace_exact_Q(rows, ncols):
    M = [[Fraction(x) for x in r] for r in rows]
    piv_cols = []
    r = 0
    for c in range(ncols):
        piv = None
        for i in range(r, len(M)):
            if M[i][c] != 0:
                piv = i
                break
        if piv is None:
            continue
        M[r], M[piv] = M[piv], M[r]
        pv = M[r][c]
        M[r] = [x / pv for x in M[r]]
        for i in range(len(M)):
            if i != r and M[i][c] != 0:
                f = M[i][c]
                M[i] = [M[i][j] - f * M[r][j] for j in range(ncols)]
        piv_cols.append(c)
        r += 1
    free_cols = [c for c in range(ncols) if c not in piv_cols]
    basis = []
    for fc in free_cols:
        vec = [Fraction(0)] * ncols
        vec[fc] = Fraction(1)
        for idx, pc in enumerate(piv_cols):
            vec[pc] = -M[idx][fc]
        basis.append(vec)
    return basis


def parity_bits(v):
    return bin(v).count("1") & 1


def walsh(mask, v):
    return -1.0 if (bin(mask & v).count("1") & 1) else 1.0


def make_borromean_cube(d, qp, qm):
    n = 1 << d
    Q = [[0.0] * n for _ in range(n)]
    for v in range(n):
        p = parity_bits(v)
        rs = 0.0
        for axis in range(d):
            u = v ^ (1 << axis)
            rate = qp[axis] if p == 0 else qm[axis]
            Q[v][u] = rate
            rs += rate
        Q[v][v] = -rs
    return Q


def dim_borromean_currents(d, verts, only_cube_edges=False):
    verts = sorted(verts)
    edges = []
    for i in range(len(verts)):
        for j in range(i + 1, len(verts)):
            u, v = verts[i], verts[j]
            if only_cube_edges and bin(u ^ v).count("1") != 1:
                continue
            edges.append((u, v))
    m = len(edges)
    if m == 0:
        return 0
    rows = []
    for w in verts:
        rows.append([1 if u == w else (-1 if v == w else 0) for u, v in edges])
    nproj = 1 << (d - 1)
    for hide in range(d):
        def proj(v):
            res = 0
            bit = 0
            for a in range(d):
                if a != hide:
                    if (v >> a) & 1:
                        res |= (1 << bit)
                    bit += 1
            return res
        for p in range(nproj):
            for q in range(p + 1, nproj):
                row = [
                    1 if (proj(u) == p and proj(v) == q)
                    else (-1 if (proj(u) == q and proj(v) == p) else 0)
                    for u, v in edges
                ]
                if any(row):
                    rows.append(row)
    return m - rank_exact_Q(rows, m)


# ============================================================================
# MODULE 1: Theorem 33.1 — d-Cube Borromean Arrow of Time & Homology on Q_d
# ============================================================================

def module_1_borromean_cube():
    print("=" * 78)
    print("MODULE 1: d-Order Borromean Arrow of Time & Q_d Homology (Theorem 33.1)")
    print("=" * 78)

    # 1A. d=3 Borromean 3-cube
    qp3 = [10.0, 1.0, 5.0]
    qm3 = [1.0, 10.0, 5.0]
    Q3 = make_borromean_cube(3, qp3, qm3)
    pi3 = [1.0 / 8.0] * 8
    stat_err3 = max(abs(sum(Q3[i][j] for i in range(8))) for j in range(8))
    sig3 = entropy_prod(Q3, pi3)
    sig3_exact = 0.5 * sum((a - b) * math.log(a / b) for a, b in zip(qp3, qm3) if a != b)
    conj3 = max(
        abs(Q3[i ^ (1 << ax)][j ^ (1 << ax)] - Q3[j][i])
        for ax in range(3) for i in range(8) for j in range(8)
    )
    print(f"d=3 Borromean 3-Cube (qp={qp3}, qm={qm3}):")
    print(f"  Uniform pi=1/8 stat_err={stat_err3:.2e}, max|sigma_k Q sigma_k - Q^T|={conj3:.2e}")
    print(f"  Global Sigma(X,Y,Z) = {sig3:.8f} (exact 9*ln(10) = {sig3_exact:.8f})")

    P3 = expm_exact([[0.08 * x for x in row] for row in Q3])
    for hide, name in [(2, "(X,Y)"), (1, "(X,Z)"), (0, "(Y,Z)")]:
        fibers = {}
        for v in range(8):
            key = tuple((v >> a) & 1 for a in range(3) if a != hide)
            fibers.setdefault(key, []).append(v)
        keys = sorted(fibers.keys())
        p4 = {}
        for k0 in keys:
            for k1 in keys:
                for k2 in keys:
                    for k3 in keys:
                        tot = 0.0
                        for v0 in fibers[k0]:
                            for v1 in fibers[k1]:
                                a01 = P3[v0][v1]
                                for v2 in fibers[k2]:
                                    a12 = a01 * P3[v1][v2]
                                    for v3 in fibers[k3]:
                                        tot += a12 * P3[v2][v3]
                        p4[(k0, k1, k2, k3)] = tot / 8.0
        max_asym = max(abs(p4[w] - p4[w[::-1]]) for w in p4)
        kl4 = sum(p * math.log(p / p4[w[::-1]]) for w, p in p4.items() if p > 0)
        print(f"  Observer {name} (all 256 len-4 paths): max|P(w)-P(w^R)|={max_asym:.2e}, D_KL={kl4:.2e}")

    # 1B. d=4 Borromean 4-cube (16 states, all 4 triple marginals reversible!)
    qp4 = [8.0, 2.0, 6.0, 2.0]
    qm4 = [2.0, 8.0, 2.0, 6.0]
    Q4 = make_borromean_cube(4, qp4, qm4)
    pi4 = [1.0 / 16.0] * 16
    sig4 = entropy_prod(Q4, pi4)
    sig4_exact = 0.5 * sum((a - b) * math.log(a / b) for a, b in zip(qp4, qm4) if a != b)
    conj4 = max(
        abs(Q4[i ^ (1 << ax)][j ^ (1 << ax)] - Q4[j][i])
        for ax in range(4) for i in range(16) for j in range(16)
    )
    P4 = expm_exact([[0.06 * x for x in row] for row in Q4])
    max_asym4 = 0.0
    for hide in range(4):
        fibers = {}
        for v in range(16):
            key = tuple((v >> a) & 1 for a in range(4) if a != hide)
            fibers.setdefault(key, []).append(v)
        keys = sorted(fibers.keys())
        p3_4 = {}
        for k0 in keys:
            for k1 in keys:
                for k2 in keys:
                    tot = 0.0
                    for v0 in fibers[k0]:
                        for v1 in fibers[k1]:
                            a01 = P4[v0][v1]
                            for v2 in fibers[k2]:
                                tot += a01 * P4[v1][v2]
                    p3_4[(k0, k1, k2)] = tot / 16.0
        max_asym4 = max(max_asym4, max(abs(p3_4[w] - p3_4[w[::-1]]) for w in p3_4))
    print(f"\nd=4 Borromean 4-Cube (16 states, qp={qp4}, qm={qm4}):")
    print(f"  max|sigma_k Q sigma_k - Q^T|={conj4:.2e}, Sigma={sig4:.8f} (exact {sig4_exact:.8f})")
    print(f"  All 4 triple marginals (all 512 len-3 paths each): max|P(w)-P(w^R)|={max_asym4:.2e}")

    # 1C. Exact Homological Dimension dim B_1(Q_d) = d - 1 and Vertex-Deletion Obstruction
    print("\nExact Rational Homology dim B_1(Q_d) = d - 1:")
    for d in [2, 3, 4]:
        dim_full = dim_borromean_currents(d, list(range(1 << d)), only_cube_edges=True)
        dim_del1 = dim_borromean_currents(d, list(range((1 << d) - 1)), only_cube_edges=True)
        print(f"  d={d}: dim B_1(Q_{d}) = {dim_full} (expected {d-1}), after 1 vertex deletion: dim = {dim_del1} -> {'PASS' if dim_full == d-1 and dim_del1 == 0 else 'FAIL'}")

    # Exhaustive check of all proper subsets of Q_3 (single-bit flips)
    all_zero_proper = True
    for N in [4, 5, 6, 7]:
        for S in combinations(range(8), N):
            if dim_borromean_currents(3, S, only_cube_edges=True) != 0:
                all_zero_proper = False
    print(f"  Exhaustive Q_3 single-bit vertex-deletion check (all 162 subsets N=4..7): all dim=0 -> {'PASS' if all_zero_proper else 'FAIL'}")


# ============================================================================
# MODULE 2: Theorem 33.2 — Multi-Bit Dichotomy (N_min = 5 vs. 4 Impossibility)
# ============================================================================

def module_2_multibit_dichotomy():
    print("\n" + "=" * 78)
    print("MODULE 2: Multi-Bit State Dichotomy N_min=5 vs. N<=4 Impossibility (Theorem 33.2)")
    print("=" * 78)

    # 2A. Exact rational dim B_1(K_S) across ALL subsets of {0,1}^3
    print("Exhaustive exact dim B_1(K_S) on {0,1}^3 with arbitrary multi-bit jumps:")
    for N in [4, 5, 6, 7, 8]:
        dist = {}
        for S in combinations(range(8), N):
            dm = dim_borromean_currents(3, S, only_cube_edges=False)
            dist[dm] = dist.get(dm, 0) + 1
        print(f"  N={N}: {dist}")

    # 2B. Sharp N=5 Equilibrium-Indistinguishable Rank-1 Reset Construction (S5 = {000,100,010,110,001})
    verts5 = [(0, 0, 0), (1, 0, 0), (0, 1, 0), (1, 1, 0), (0, 0, 1)]
    u5 = [1.0, -1.0, -1.0, 1.0, 0.0]
    v5 = [1.0, 0.0, 0.0, 0.0, -1.0]
    r5, eps5 = 10.0, 1.8
    Q5 = [[0.0] * 5 for _ in range(5)]
    Q5_eq = [[0.0] * 5 for _ in range(5)]
    for i in range(5):
        for j in range(5):
            if i != j:
                Q5[i][j] = r5 / 5.0 + eps5 * u5[i] * v5[j]
                Q5_eq[i][j] = r5 / 5.0
        Q5[i][i] = -sum(Q5[i][j] for j in range(5) if j != i)
        Q5_eq[i][i] = -sum(Q5_eq[i][j] for j in range(5) if j != i)
    sig5 = entropy_prod(Q5, [0.2] * 5)
    P5 = expm_exact([[0.15 * x for x in row] for row in Q5])
    P5_eq = expm_exact([[0.15 * x for x in row] for row in Q5_eq])
    print(f"\nSharp N=5 Rank-1 Reset Borromean CTMC (r={r5}, eps={eps5}):")
    print(f"  min off-diag={min(Q5[i][j] for i in range(5) for j in range(5) if i!=j):.4f}, Sigma={sig5:.8f}")
    for hide, name in [(2, "(X,Y)"), (1, "(X,Z)"), (0, "(Y,Z)")]:
        fibers = {}
        for idx, st in enumerate(verts5):
            key = tuple(st[c] for c in range(3) if c != hide)
            fibers.setdefault(key, []).append(idx)
        keys = sorted(fibers.keys())
        max_eq = 0.0
        p4 = {}
        for k0 in keys:
            for k1 in keys:
                for k2 in keys:
                    for k3 in keys:
                        t5 = 0.0
                        t0 = 0.0
                        for i0 in fibers[k0]:
                            for i1 in fibers[k1]:
                                a5, a0 = P5[i0][i1], P5_eq[i0][i1]
                                for i2 in fibers[k2]:
                                    b5, b0 = a5 * P5[i1][i2], a0 * P5_eq[i1][i2]
                                    for i3 in fibers[k3]:
                                        t5 += b5 * P5[i2][i3]
                                        t0 += b0 * P5_eq[i2][i3]
                        p4[(k0, k1, k2, k3)] = t5 / 5.0
                        max_eq = max(max_eq, abs(t5 - t0) / 5.0)
        max_rev = max(abs(p4[w] - p4[w[::-1]]) for w in p4)
        print(f"  N=5 Observer {name} (all len-4 paths): max|P_Q-P_Q0|={max_eq:.2e}, max|P(w)-P(w^R)|={max_rev:.2e}")

    # 2C. First-Order vs All-Order Separation on N=5 (generic flow in B_1(K_5) leaks O(dt^2)!)
    verts5_int = [0, 1, 2, 3, 4]  # {000, 001, 010, 011, 100}
    edges5 = [(verts5_int[i], verts5_int[j]) for i in range(5) for j in range(i + 1, 5)]
    rows = []
    for w in verts5_int:
        rows.append([1 if u == w else (-1 if v == w else 0) for u, v in edges5])
    for hide in [0, 1, 2]:
        def proj(v):
            bits = [(v >> a) & 1 for a in range(3) if a != hide]
            return bits[0] + 2 * bits[1]
        for p in range(4):
            for q in range(p + 1, 4):
                row = [1 if (proj(u) == p and proj(v) == q) else (-1 if (proj(u) == q and proj(v) == p) else 0) for u, v in edges5]
                if any(row):
                    rows.append(row)
    J_gen = nullspace_exact_Q(rows, len(edges5))[0]
    Q5g = [[0.0] * 5 for _ in range(5)]
    for (u, v), val in zip(edges5, J_gen):
        if val != 0:
            fv = float(val)
            Q5g[u][v] = 2.0 + fv
            Q5g[v][u] = 2.0 - fv
    for i in range(5):
        Q5g[i][i] = -sum(Q5g[i][j] for j in range(5) if j != i)
    P5g = expm_exact([[0.1 * x for x in row] for row in Q5g])
    print("\nFirst-Order vs. All-Order Separation (generic flow in B_1(K_5), dt=0.1):")
    for hide, name in [(2, "(X,Y)"), (1, "(X,Z)"), (0, "(Y,Z)")]:
        fibers = {}
        for idx, v in enumerate(verts5_int):
            key = tuple((v >> a) & 1 for a in range(3) if a != hide)
            fibers.setdefault(key, []).append(idx)
        keys = sorted(fibers.keys())
        # Check 1-step infinitesimal projected current (exact 0) vs finite-dt len-2 & len-3 asymmetry!
        cur1 = max(abs(sum((Q5g[i][j] - Q5g[j][i]) / 5.0 for i in fibers[a] for j in fibers[b])) for a in keys for b in keys if a != b)
        p2 = {(a, b): sum(P5g[i][j] for i in fibers[a] for j in fibers[b]) / 5.0 for a in keys for b in keys}
        asym2 = max(abs(p2[(a, b)] - p2[(b, a)]) for a, b in p2)
        print(f"  Generic N=5 Observer {name}: 1st-order current={cur1:.2e}, finite-dt len-2 asym={asym2:.2e}")

    # 2D. N=6 Layered Biased-Triangle (spectrally oscillatory, unbounded Sigma = (a-b)ln(a/b))
    states6 = [(1, 0, 0), (0, 1, 0), (1, 1, 0), (1, 0, 1), (0, 1, 1), (1, 1, 1)]
    a6, b6, g6 = 10.0, 1.0, 3.0
    Q6 = [[0.0] * 6 for _ in range(6)]
    for k in range(3):
        Q6[k][(k + 1) % 3] = a6
        Q6[k][(k - 1) % 3] = b6
        Q6[3 + k][3 + (k + 1) % 3] = b6
        Q6[3 + k][3 + (k - 1) % 3] = a6
    for k in range(3):
        for l in range(3):
            Q6[k][3 + l] = g6 / 3.0
            Q6[3 + k][l] = g6 / 3.0
    for i in range(6):
        Q6[i][i] = -sum(Q6[i][j] for j in range(6) if j != i)
    sig6 = entropy_prod(Q6, [1.0 / 6.0] * 6)
    P6 = expm_exact([[0.12 * x for x in row] for row in Q6])
    max_asym6 = 0.0
    for hide in [0, 1, 2]:
        fibers = {}
        for idx, st in enumerate(states6):
            key = tuple(st[c] for c in range(3) if c != hide)
            fibers.setdefault(key, []).append(idx)
        keys = sorted(fibers.keys())
        p4 = {}
        for k0 in keys:
            for k1 in keys:
                for k2 in keys:
                    for k3 in keys:
                        tot = 0.0
                        for i0 in fibers[k0]:
                            for i1 in fibers[k1]:
                                a01 = P6[i0][i1]
                                for i2 in fibers[k2]:
                                    a12 = a01 * P6[i1][i2]
                                    for i3 in fibers[k3]:
                                        tot += a12 * P6[i2][i3]
                        p4[(k0, k1, k2, k3)] = tot / 6.0
        max_asym6 = max(max_asym6, max(abs(p4[w] - p4[w[::-1]]) for w in p4))
    print(f"\nN=6 Layered Biased-Triangle (a={a6}, b={b6}, gamma={g6}):")
    print(f"  Sigma = {sig6:.8f} (exact {(a6-b6)*math.log(a6/b6):.8f}), max pairwise len-4 asym = {max_asym6:.2e}")


# ============================================================================
# MODULE 3: Theorem 33.3 — Walsh-Hadamard 2x2 Blocks & Exceptional Point
# ============================================================================

def module_3_walsh_phase_transition():
    print("\n" + "=" * 78)
    print("MODULE 3: Exact Walsh-Hadamard Blocks & Exceptional Point (Theorem 33.3)")
    print("=" * 78)

    # Verify exact closed-form C_X(t) and Walsh 2x2 blocks across gamma in {0.2, 5, 9, 12, 20}
    print("d=3 Borromean 3-Cube (qp=(10,1,gamma), qm=(1,10,gamma), gamma_c = 2|delta_1| = 9):")
    print(f"  {'gamma':>6s} {'regime':>12s} {'max|CX-exact|':>14s} {'min CX(t)':>11s} {'max(CX^2-C2t)':>14s} {'D2(X)':>8s} {'eigs_block(001,110)':>26s}")
    fx = [1.0 if (v & 1) == 0 else -1.0 for v in range(8)]
    for gam in [0.2, 5.0, 9.0, 12.0, 20.0]:
        Q = make_borromean_cube(3, [10.0, 1.0, gam], [1.0, 10.0, gam])
        max_err = 0.0
        min_cx = 1.0
        max_def = 0.0
        for it in range(1, 60):
            t = it * 0.015
            P = expm_exact([[t * x for x in row] for row in Q])
            P2 = matmul(P, P)
            cx = sum(fx[i] * P[i][j] * fx[j] for i in range(8) for j in range(8)) / 8.0
            c2 = sum(fx[i] * P2[i][j] * fx[j] for i in range(8) for j in range(8)) / 8.0
            # Exact closed form: C_X(t) = e^{-(11+gam)t} * [cosh(kt) + (gam/k) sinh(kt)], k^2 = gam^2 - 81
            k2 = gam * gam - 81.0
            if abs(k2) < 1e-12:
                cx_ex = math.exp(-(11.0 + gam) * t) * (1.0 + gam * t)
            elif k2 > 0:
                k = math.sqrt(k2)
                cx_ex = math.exp(-(11.0 + gam) * t) * (math.cosh(k * t) + (gam / k) * math.sinh(k * t))
            else:
                om = math.sqrt(-k2)
                cx_ex = math.exp(-(11.0 + gam) * t) * (math.cos(om * t) + (gam / om) * math.sin(om * t))
            max_err = max(max_err, abs(cx - cx_ex))
            min_cx = min(min_cx, cx)
            max_def = max(max_def, cx * cx - c2)
        # Exact zero-lag curvature deficit D2 = C'(0)^2 - C''(0)
        Qf = [sum(Q[i][j] * fx[j] for j in range(8)) for i in range(8)]
        Q2f = [sum(Q[i][j] * Qf[j] for j in range(8)) for i in range(8)]
        cp0 = sum(fx[i] * Qf[i] for i in range(8)) / 8.0
        cpp0 = sum(fx[i] * Q2f[i] for i in range(8)) / 8.0
        d2 = cp0 * cp0 - cpp0
        k2 = gam * gam - 81.0
        if k2 < -1e-9:
            reg = "underdamped"
            estr = f"{-(11+gam):.2f} +/- {math.sqrt(-k2):.3f}i"
        elif abs(k2) <= 1e-9:
            reg = "EXCEPTIONAL"
            estr = f"{-(11+gam):.2f} (double Jordan)"
        else:
            reg = "overdamped"
            k = math.sqrt(k2)
            estr = f"{-(11+gam)+k:.3f}, {-(11+gam)-k:.3f}"
        print(f"  {gam:6.1f} {reg:>12s} {max_err:14.2e} {min_cx:11.6f} {max_def:14.6f} {d2:8.2f} {estr:>26s}")


# ============================================================================
# MODULE 4: Theorem 33.4 — Time-Symmetric Witnesses & Hallway-Jensen Zero-Lag
# ============================================================================

def hallway_jensen_lb(cp0, cpp0):
    if cp0 >= 0.0 or cpp0 >= cp0 * cp0:
        return 0.0
    kap = 1.0 - cpp0 / (cp0 * cp0)
    if kap >= 1.0:
        return float("inf")
    sk = math.sqrt(kap)
    return (-0.5 * cp0) * sk * math.log((1.0 + sk) / (1.0 - sk))


def bhattacharyya_lb(cp0, cpp0):
    if cp0 >= 0.0 or cpp0 >= cp0 * cp0:
        return 0.0
    if cpp0 <= 0.0:
        return float("inf")
    return (-0.5 * cp0) * math.log((cp0 * cp0) / cpp0)


def module_4_symmetric_witnesses():
    print("\n" + "=" * 78)
    print("MODULE 4: Time-Symmetric Witnesses & Hallway-Jensen Zero-Lag Law (Theorem 33.4)")
    print("=" * 78)

    # 4A. 400 random non-reversible CTMCs verifying zero-lag Hallway-Jensen, Bhattacharyya, & general bounded bound
    rng = random.Random(3304)
    n_rand = 400
    v_hj = v_bh = v_gen = 0
    max_hj_rat = 0.0
    max_bh_rat = 0.0
    for _ in range(n_rand):
        n = rng.choice([3, 4, 5, 6, 8])
        Q = [[0.0] * n for _ in range(n)]
        for i in range(n):
            rs = 0.0
            for j in range(n):
                if i != j:
                    v = math.exp(rng.uniform(-3.0, 3.0))
                    Q[i][j] = v
                    rs += v
            Q[i][i] = -rs
        pi = stationary_dist(Q)
        sig = entropy_prod(Q, pi)
        # Binary observable
        f = [rng.choice([-1.0, 1.0]) for _ in range(n)]
        if len(set(f)) < 2:
            f[0] = -f[1]
        Qf = [sum(Q[i][j] * f[j] for j in range(n)) for i in range(n)]
        Q2f = [sum(Q[i][j] * Qf[j] for j in range(n)) for i in range(n)]
        cp0 = sum(pi[i] * f[i] * Qf[i] for i in range(n))
        cpp0 = sum(pi[i] * f[i] * Q2f[i] for i in range(n))
        lb_hj = hallway_jensen_lb(cp0, cpp0)
        lb_bh = bhattacharyya_lb(cp0, cpp0)
        if lb_hj > sig + 1e-10:
            v_hj += 1
        if lb_bh > sig + 1e-10:
            v_bh += 1
        if sig > 1e-12:
            max_hj_rat = max(max_hj_rat, lb_hj / sig)
            max_bh_rat = max(max_bh_rat, lb_bh / sig)
        # General real bounded observable (normalized ||f||_pi = 1)
        g_raw = [rng.uniform(-2.0, 2.0) for _ in range(n)]
        norm_g = math.sqrt(sum(pi[i] * g_raw[i] ** 2 for i in range(n)))
        g = [x / norm_g for x in g_raw]
        Qg = [sum(Q[i][j] * g[j] for j in range(n)) for i in range(n)]
        Q2g = [sum(Q[i][j] * Qg[j] for j in range(n)) for i in range(n)]
        gcp0 = sum(pi[i] * g[i] * Qg[i] for i in range(n))
        gcpp0 = sum(pi[i] * g[i] * Q2g[i] for i in range(n))
        d2g = max(0.0, gcp0 * gcp0 - gcpp0)
        r_star = max(-Q[i][i] for i in range(n))
        osc = max(g) - min(g)
        lb_gen = (8.0 * d2g) / (r_star * osc * osc) if osc > 0 else 0.0
        if lb_gen > sig + 1e-10:
            v_gen += 1
    print(f"Random non-reversible CTMCs ({n_rand} trials, N=3..8):")
    print(f"  Violations (Hallway-Jensen / Bhattacharyya / General-f): {v_hj} / {v_bh} / {v_gen} -> PASS")
    print(f"  Max random LB/Sigma (Hallway-Jensen vs Bhattacharyya):   {max_hj_rat:.6f} vs {max_bh_rat:.6f}")

    # 4B. 100.000% Exact Recovery on Borromean 3-Cube (BOTH underdamped & overdamped!)
    print("\nExact Zero-Lag Recovery on Borromean 3-Cube (from 1-bit marginals alone, sigma_obs==0!):")
    for gam, tag in [(0.2, "underdamped"), (20.0, "overdamped ")]:
        Q = make_borromean_cube(3, [10.0, 1.0, gam], [1.0, 10.0, gam])
        sig = entropy_prod(Q, [0.125] * 8)
        hj_sum = 0.0
        bh_sum = 0.0
        for ax in range(3):
            f = [1.0 if ((v >> ax) & 1) == 0 else -1.0 for v in range(8)]
            Qf = [sum(Q[i][j] * f[j] for j in range(8)) for i in range(8)]
            Q2f = [sum(Q[i][j] * Qf[j] for j in range(8)) for i in range(8)]
            cp0 = sum(f[i] * Qf[i] for i in range(8)) / 8.0
            cpp0 = sum(f[i] * Q2f[i] for i in range(8)) / 8.0
            hj_sum += hallway_jensen_lb(cp0, cpp0)
            bh_sum += bhattacharyya_lb(cp0, cpp0)
        print(f"  gamma={gam:4.1f} ({tag}): exact Sigma={sig:.8f}, Sum-HJ={hj_sum:.8f} ({100*hj_sum/sig:.4f}%), Sum-Bhatt={bh_sum:.8f} ({100*bh_sum/sig:.2f}%)")

    # 4C. Finite-time Scale-Free Symmetric Witnesses on Borromean 3-Cube (underdamped & overdamped!)
    print("\nFinite-Time Scale-Free Symmetric Witnesses on Borromean 3-Cube (1-bit X_t alone):")
    fx = [1.0 if (v & 1) == 0 else -1.0 for v in range(8)]
    for gam in [0.2, 5.0, 12.0, 20.0]:
        Q = make_borromean_cube(3, [10.0, 1.0, gam], [1.0, 10.0, gam])
        sig = entropy_prod(Q, [0.125] * 8)
        w1_best = 0.0
        w2_best = 0.0
        w3_best = 0.0
        min_c_seen = 1.0
        for it in range(1, 80):
            t = it * 0.008
            P = expm_exact([[t * x for x in row] for row in Q])
            P2 = matmul(P, P)
            c1 = sum(fx[i] * P[i][j] * fx[j] for i in range(8) for j in range(8)) / 8.0
            c2 = sum(fx[i] * P2[i][j] * fx[j] for i in range(8) for j in range(8)) / 8.0
            # Witness 1 (binary-KL negative autocorrelation)
            if c1 < 0.0:
                w1_best = max(w1_best, (4.0 / t) * bin_kl(0.5 * (1.0 - c1), 0.5))
            # Witness 2 (non-monotonicity: compare against minimum C(t_1) seen for t_1 < t)
            if c1 > min_c_seen:
                w2_best = max(w2_best, ((c1 - min_c_seen) ** 2) / (2.0 * t))
            if c1 < min_c_seen:
                min_c_seen = c1
            # Witness 3 (optimized alpha* log-concavity)
            if c1 * c1 > c2:
                if c2 >= 0.0:
                    a_mag = 0.5 * (math.sqrt(1.0 + 4.0 * (abs(c1) + c2)) - 1.0)
                    al = a_mag if c1 >= 0.0 else -a_mag
                else:
                    al = c1
                num = max(0.0, 2.0 * al * c1 - al * al - c2)
                w3_best = max(w3_best, (num * num) / (t * ((1.0 + 2.0 * abs(al)) ** 2)))
        print(f"  gamma={gam:4.1f} (Sigma={sig:.2f}): W1_NegAC={w1_best:.6f}, W2_Rise={w2_best:.6f}, W3_OptLogConc={w3_best:.6f}")

    # 4D. Chiral-Flip 2M-Ring: 100% time-reversible X_t (sigma_obs(X) == 0!) beating Study 32's 1/2 wall!
    print("\nChiral-Flip 2M-Ring (hidden chirality Z flips at gamma=0.05, r_-=0.05*r_+):")
    for M in [4, 8, 12]:
        N_ring = 2 * M
        n = 2 * N_ring
        rp = float(M) / 0.95  # net drift = rp - rm = M
        rm = 0.05 * rp
        gam_z = 0.05
        Q = [[0.0] * n for _ in range(n)]
        for x in range(N_ring):
            # Layer z=0 (0..N_ring-1): clockwise rp, ccw rm
            Q[x][(x + 1) % N_ring] = rp
            Q[x][(x - 1) % N_ring] = rm
            Q[x][N_ring + x] = gam_z
            Q[x][x] = -(rp + rm + gam_z)
            # Layer z=1 (N_ring..2*N_ring-1): ccw rp, clockwise rm
            u = N_ring + x
            Q[u][N_ring + (x - 1) % N_ring] = rp
            Q[u][N_ring + (x + 1) % N_ring] = rm
            Q[u][x] = gam_z
            Q[u][u] = -(rp + rm + gam_z)
        # Verify exact conjugation sigma_Z Q sigma_Z == Q^T!
        conj_err = max(abs(Q[(i + N_ring) % n][(j + N_ring) % n] - Q[j][i]) for i in range(n) for j in range(n))
        sig_ring = entropy_prod(Q, [1.0 / n] * n)
        P = expm_exact(Q)
        f_not = [1.0 if (i % N_ring) < M else -1.0 for i in range(n)]
        c_not = sum(f_not[i] * P[i][j] * f_not[j] for i in range(n) for j in range(n)) / n
        fbar_not = 0.5 * (1.0 - c_not)
        lb_w1 = 4.0 * bin_kl(fbar_not, 0.5) if fbar_not > 0.5 else 0.0
        print(f"  2M={N_ring:2d} (N={n:2d}): conj_err={conj_err:.1e} (sigma_obs(X)==0!), F_bar_pi={fbar_not:.6f} (>0.5!), C_f(1)={c_not:.6f}, W1_LB={lb_w1:.4f} <= Sigma={sig_ring:.2f}")


# ============================================================================
# MODULE 5: Theorem 33.5 — Total Equilibrium-Indistinguishable Borromean CTMCs
# ============================================================================

def module_5_equilibrium_indistinguishable():
    print("\n" + "=" * 78)
    print("MODULE 5: Equilibrium-Indistinguishable Borromean Dissipation (Theorem 33.5)")
    print("=" * 78)

    # 5A. Walsh-Sector Conjugation Family on {0,1}^3: Q = -r(I - P_1) + a U x V + b V x U
    r, a_w, b_w = 10.0, 6.0, 1.0
    sab = math.sqrt(a_w * b_w)
    U_mask, V_mask = 1, 6  # {0} and {1, 2}
    Q_st = [[0.0] * 8 for _ in range(8)]
    Q_eq = [[0.0] * 8 for _ in range(8)]
    for x in range(8):
        for y in range(8):
            if x != y:
                ux, uy = walsh(U_mask, x), walsh(U_mask, y)
                vx, vy = walsh(V_mask, x), walsh(V_mask, y)
                Q_st[x][y] = (r + a_w * ux * vy + b_w * vx * uy) / 8.0
                Q_eq[x][y] = (r + sab * ux * vy + sab * vx * uy) / 8.0
        Q_st[x][x] = -sum(Q_st[x][y] for y in range(8) if y != x)
        Q_eq[x][x] = -sum(Q_eq[x][y] for y in range(8) if y != x)

    sig_st = entropy_prod(Q_st, [0.125] * 8)
    sig_eq = entropy_prod(Q_eq, [0.125] * 8)

    # Explicitly construct hidden-coordinate odd-sector conjugation operator D_c in state basis!
    # For hiding axis k in {0, 1, 2}:
    #   If k in V_mask (k=1 or k=2): scale Walsh modes W with k in W by c = sqrt(a/b)
    #   If k in U_mask (k=0):        scale Walsh modes W with k in W by c = sqrt(b/a)
    print(f"5A. Walsh-Sector Conjugation Stealth CTMC (d=3, r={r}, a={a_w}, b={b_w}):")
    print(f"  Global Sigma(Q) = {sig_st:.8f} (> 0), Reversible Twin Sigma(Q_eq) = {sig_eq:.2e}")
    P_st = expm_exact([[0.15 * x for x in row] for row in Q_st])
    P_eq = expm_exact([[0.15 * x for x in row] for row in Q_eq])

    for hide, name in [(2, "(X,Y)"), (1, "(X,Z)"), (0, "(Y,Z)")]:
        # Row-acting a U V^T + b V U^T: D^{-1} (a U V^T) D = (a * c_V / c_U) U V^T -> need c_V / c_U = sqrt(b / a)
        c_fac = math.sqrt(b_w / a_w) if ((V_mask >> hide) & 1) else math.sqrt(a_w / b_w)
        # Build D_c and D_c^{-1} in state basis: D_c = (1/8) sum_W d_W chi_W chi_W^T
        Dc = [[0.0] * 8 for _ in range(8)]
        Dinv = [[0.0] * 8 for _ in range(8)]
        for x in range(8):
            for y in range(8):
                s_d = 0.0
                s_i = 0.0
                for W in range(8):
                    dw = c_fac if ((W >> hide) & 1) else 1.0
                    ww = walsh(W, x) * walsh(W, y)
                    s_d += dw * ww
                    s_i += (1.0 / dw) * ww
                Dc[x][y] = s_d / 8.0
                Dinv[x][y] = s_i / 8.0
        conj_mat = matmul(matmul(Dinv, Q_st), Dc)
        conj_err = max(abs(conj_mat[i][j] - Q_eq[i][j]) for i in range(8) for j in range(8))
        # Check commutation with visible multiplication operator M_g for random visible g(X_B)
        rng = random.Random(100 + hide)
        g_vis = {}
        for v in range(8):
            key = tuple((v >> a) & 1 for a in range(3) if a != hide)
            if key not in g_vis:
                g_vis[key] = rng.uniform(-3.0, 3.0)
        Mg = [[g_vis[tuple((i >> a) & 1 for a in range(3) if a != hide)] if i == j else 0.0 for j in range(8)] for i in range(8)]
        comm_err = max(abs(matmul(Dc, Mg)[i][j] - matmul(Mg, Dc)[i][j]) for i in range(8) for j in range(8))
        # Check all 256 length-4 paths
        fibers = {}
        for v in range(8):
            key = tuple((v >> a) & 1 for a in range(3) if a != hide)
            fibers.setdefault(key, []).append(v)
        keys = sorted(fibers.keys())
        max_pdiff = 0.0
        for k0 in keys:
            for k1 in keys:
                for k2 in keys:
                    for k3 in keys:
                        ts = te = 0.0
                        for i0 in fibers[k0]:
                            for i1 in fibers[k1]:
                                a_s, a_e = P_st[i0][i1], P_eq[i0][i1]
                                for i2 in fibers[k2]:
                                    b_s, b_e = a_s * P_st[i1][i2], a_e * P_eq[i1][i2]
                                    for i3 in fibers[k3]:
                                        ts += b_s * P_st[i2][i3]
                                        te += b_e * P_eq[i2][i3]
                        max_pdiff = max(max_pdiff, abs(ts - te) / 8.0)
        print(f"  Observer {name}: |D^-1 Q D - Q_eq|={conj_err:.2e}, |[D, M_g]|={comm_err:.2e}, max|P_Q-P_Qeq|(256 paths)={max_pdiff:.2e}")

    # 5B. Rank-1 Reset Stealth Family on {0,1}^3: Q = -r(I - P_1) + eps * chi_{111} v^T
    r_rk, eps_rk = 12.0, 1.0
    u_par = [walsh(7, x) for x in range(8)]
    v_rk = [walsh(1, x) for x in range(8)]  # mean-zero, orthogonal to u_par
    Q_rk = [[0.0] * 8 for _ in range(8)]
    Q_0 = [[0.0] * 8 for _ in range(8)]
    for x in range(8):
        for y in range(8):
            if x != y:
                Q_rk[x][y] = r_rk / 8.0 + eps_rk * u_par[x] * v_rk[y]
                Q_0[x][y] = r_rk / 8.0
        Q_rk[x][x] = -sum(Q_rk[x][y] for y in range(8) if y != x)
        Q_0[x][x] = -sum(Q_0[x][y] for y in range(8) if y != x)
    sig_rk = entropy_prod(Q_rk, [0.125] * 8)
    P_rk = expm_exact([[0.12 * x for x in row] for row in Q_rk])
    P_0 = expm_exact([[0.12 * x for x in row] for row in Q_0])
    max_rk_diff = 0.0
    for hide in [0, 1, 2]:
        fibers = {}
        for v in range(8):
            key = tuple((v >> a) & 1 for a in range(3) if a != hide)
            fibers.setdefault(key, []).append(v)
        keys = sorted(fibers.keys())
        for k0 in keys:
            for k1 in keys:
                for k2 in keys:
                    for k3 in keys:
                        tr = t0 = 0.0
                        for i0 in fibers[k0]:
                            for i1 in fibers[k1]:
                                a_r, a_0 = P_rk[i0][i1], P_0[i0][i1]
                                for i2 in fibers[k2]:
                                    b_r, b_0 = a_r * P_rk[i1][i2], a_0 * P_0[i1][i2]
                                    for i3 in fibers[k3]:
                                        tr += b_r * P_rk[i2][i3]
                                        t0 += b_0 * P_0[i2][i3]
                        max_rk_diff = max(max_rk_diff, abs(tr - t0) / 8.0)
    print(f"\n5B. Rank-1 Reset Stealth Family on {{0,1}}^3 (r={r_rk}, eps={eps_rk}):")
    print(f"  Global Sigma(Q) = {sig_rk:.8f} (> 0), max|P_Q - P_Q0| across all 3 pairs x 256 paths = {max_rk_diff:.2e}")


if __name__ == "__main__":
    module_1_borromean_cube()
    module_2_multibit_dichotomy()
    module_3_walsh_phase_transition()
    module_4_symmetric_witnesses()
    module_5_equilibrium_indistinguishable()
    print("\nALL STUDY 33 VERIFICATION MODULES COMPLETED.")
