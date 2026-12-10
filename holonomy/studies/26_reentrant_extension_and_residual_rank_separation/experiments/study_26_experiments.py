"""
Study 26 Experiments (Holonomy Branch):
  Residual-Rank vs. Reuse-Cost Separation in Conservative Structural Extension:
  One-Way Feed-Forward Stacking (B_u = 0) vs. Two-Sided Re-Entrant Coupling (B_u != 0)

  Module 1: Exact Algebraic Proof Verification & Limit Cases (Theorem 26.1)
    * [1A] Bounded Dyck-1 (f_D -> f_{D+1}, D in {2, 4, 6, 8}):
           - Verifies FULL residual Hankel rank rank(H_g) = 2D + 3 (minimal direct-sum difference realization).
           - Verifies killed-core submatrix H_g(p^{D+1} q^i, q^j) = anti-identity of exact rank D + 2,
             which factors purely through R^{Delta r} because z^{old}(p^{D+1}) = 0, forcing Delta r >= D + 2
             for ANY one-way lower-triangular (B_u = 0) extension.
           - Verifies EXACT One-Way Difference-State Oracle (Delta r = D + 2, B_u = 0, xi_t = x^{new}_t - J x^{old}_t):
             attains 0.0e+00 raw error on f_{D+1} AND 0.0e+00 padded state drift on all adm(f_D) prefixes!
           - Verifies dim Alg(P_{D+1}, Q_{D+1}) = (D+2)^2 (full matrix algebra M_{D+2}(R) => simple/irreducible =>
             ZERO proper common invariant subspaces => rules out BOTH lower- AND upper-triangular Delta r = 1,
             and via Jordan-Holder composition factors proves UNCONDITIONAL quadratic cumulative lower bound
             sum_{k=D_0}^D (k+1) = Theta(D^2) for ANY iterated triangular chain!).
           - Verifies Two-Sided Re-Entrant Oracle (Delta r = 1, B_u != 0): 0.0e+00 drift & 0.0e+00 raw error!
    * [1B] Control #1 — Acyclic Delay Line (D=4 -> D=5): one-way B=0 achieves exact Delta r = 1.
    * [1C] Control #2 — Independent Reversible Factor (Z_3 -> Z_3 x Z_2 with explicit additive functional
           y(w) = 1[s_3=0] + s_2, where s_2 in {+1,-1}): one-way B_u=0 achieves exact Delta r = 1, proving
           reversibility alone does NOT force B_u != 0 (re-entry into frozen states does).

  Module 2: The Learning Test — Discovering WHERE to Reconnect With Frozen Core & Zero Push/Pop Priors
    * [2A] Canonical Frozen f_4 Core (d=5 -> f_5, 5 seeds/regime, 6 regimes including BOTH Exact Oracles):
           (1) One-Way B=0 (Delta_r=1, IMPOSSIBLE)
           (2) One-Way B=0 (Delta_r=6, learned — exact tight one-way width)
           (3) Exact One-Way Difference-State Oracle (Delta_r=6, B=0) — separates capacity from optimization!
           (4) Two-Sided Free (Delta_r=1, pres_reg=0) — tests functional vs. state preservation!
           (5) Two-Sided Preserved (Delta_r=1, gauge-invariant old-projection + padded state reg)
           (6) Exact Two-Sided Re-Entrant Oracle (Delta_r=1)
           Evaluates SEPARATELY: old-projection drift, padded-state drift, f_4 exact raw max error & acc,
           and STRICT held-out f_5 suite: symmetric, repeated unequal interleaved excursions, depth-6 overflow,
           top-wait trap p^5 q^6 (catches nonzero D_pop!), underflow continuations, and raw max output error!
    * [2B] Coordinate-Free Conjugated Frozen Core Test (5 seeds each):
           Conjugates frozen f_4 core by (i) random orthogonal Q in O(5) and (ii) condition-controlled
           invertible S in GL(5) (kappa(S) ~ 4), transforming (A_old, z0_old, w_old) consistently.
           Maps learned couplings back via (C_u S, S^{-1} B_u) and checks invariant reconnection!

  Module 3: Independent Unselected End-to-End 4-Stage Conservative Growth Chains (D = 2 -> 3 -> 4 -> 5 -> 6)
    * Runs 5 COMPLETELY INDEPENDENT end-to-end chains (ZERO best-seed cherry-picking: 1 seed per stage!).
    * Freezes the previous stage's learned matrices before adding Delta_r = 1 (d: 3 -> 4 -> 5 -> 6 -> 7, linear
      Theta(D), vs. unconditional Jordan-Holder triangular lower bound 3+4+5+6+7 = 25, Theta(D^2)).
    * Reports full chain pass rate (strict raw error & trap criteria), per-stage old-projection drift,
      padded drift, and raw max error on held-out test suites.

Pure Python 3.12 (zero external dependencies) for exact reproducibility.
"""

from __future__ import annotations
import math
import random


# =============================================================================
# SHARED LINEAR ALGEBRA UTILITIES
# =============================================================================
RMat = list[list[float]]


def mat_mul(A: RMat, B: RMat) -> RMat:
    nr, nk, nc = len(A), len(A[0]), len(B[0])
    return [[sum(A[i][k] * B[k][j] for k in range(nk)) for j in range(nc)] for i in range(nr)]


def mat_vec(A: RMat, v: list[float]) -> list[float]:
    return [sum(row[j] * v[j] for j in range(len(v))) for row in A]


def mat_T(A: RMat) -> RMat:
    nr, nc = len(A), len(A[0])
    return [[A[i][j] for i in range(nr)] for j in range(nc)]


def dot(u: list[float], v: list[float]) -> float:
    return sum(a * b for a, b in zip(u, v))


def norm2(u: list[float]) -> float:
    return math.sqrt(sum(a * a for a in u))


def mean_std(vals: list[float]) -> tuple[float, float]:
    m = sum(vals) / len(vals)
    v = sum((x - m) ** 2 for x in vals) / len(vals)
    return m, math.sqrt(v)


def mat_inv(M: RMat) -> RMat:
    n = len(M)
    A = [list(M[i]) + [1.0 if i == j else 0.0 for j in range(n)] for i in range(n)]
    for col in range(n):
        piv = max(range(col, n), key=lambda r: abs(A[r][col]))
        A[col], A[piv] = A[piv], A[col]
        inv_p = 1.0 / A[col][col]
        for j in range(2 * n):
            A[col][j] *= inv_p
        for r in range(n):
            if r != col and abs(A[r][col]) > 1e-15:
                fac = A[r][col]
                for j in range(2 * n):
                    A[r][j] -= fac * A[col][j]
    return [row[n:] for row in A]


def random_orthogonal(n: int, rng: random.Random) -> RMat:
    """Gram-Schmidt orthonormalization of i.i.d. Gaussian columns -> Haar-like O(n)."""
    cols: list[list[float]] = []
    for _ in range(n):
        v = [rng.gauss(0.0, 1.0) for _ in range(n)]
        for c in cols:
            proj = dot(v, c)
            v = [v[i] - proj * c[i] for i in range(n)]
        nv = norm2(v)
        cols.append([x / nv for x in v])
    return [[cols[j][i] for j in range(n)] for i in range(n)]


def random_conditioned_gl(n: int, kappa: float, rng: random.Random) -> tuple[RMat, RMat]:
    """Constructs S = U diag(s_0..s_{n-1}) V^T with exact singular values spanning [1/sqrt(kappa), sqrt(kappa)]."""
    U = random_orthogonal(n, rng)
    V = random_orthogonal(n, rng)
    lo = 1.0 / math.sqrt(kappa)
    hi = math.sqrt(kappa)
    svs = [lo * ((hi / lo) ** (i / max(1, n - 1))) for i in range(n)]
    D = [[svs[i] if i == j else 0.0 for j in range(n)] for i in range(n)]
    Dinv = [[(1.0 / svs[i]) if i == j else 0.0 for j in range(n)] for i in range(n)]
    S = mat_mul(U, mat_mul(D, mat_T(V)))
    Sinv = mat_mul(V, mat_mul(Dinv, mat_T(U)))
    return S, Sinv


def rref_rank(rows: list[list[float]], tol: float = 1e-9) -> int:
    """Exact Gaussian-elimination rank of a list of real vectors."""
    if not rows:
        return 0
    M = [list(r) for r in rows]
    nr, nc = len(M), len(M[0])
    rk = 0
    for col in range(nc):
        piv = None
        best = tol
        for r in range(rk, nr):
            if abs(M[r][col]) > best:
                best = abs(M[r][col])
                piv = r
        if piv is None:
            continue
        M[rk], M[piv] = M[piv], M[rk]
        inv_p = 1.0 / M[rk][col]
        for j in range(col, nc):
            M[rk][j] *= inv_p
        for r in range(nr):
            if r != rk and abs(M[r][col]) > tol:
                fac = M[r][col]
                for j in range(col, nc):
                    M[r][j] -= fac * M[rk][j]
        rk += 1
        if rk == nr:
            break
    return rk


def canonical_bounded_dyck1(D: int) -> tuple[RMat, RMat, list[float], list[float]]:
    """
    Canonical minimal (D+1)-dimensional realization of bounded Dyck-1 f_D (depth in [0, D]):
      P e_k = e_{k+1} (k < D), P e_D = 0;  Q e_{k+1} = e_k (k < D), Q e_0 = 0.
      z_0 = e_0, w = e_0.
    """
    d = D + 1
    P = [[1.0 if i == j + 1 else 0.0 for j in range(d)] for i in range(d)]
    Q = [[1.0 if i + 1 == j else 0.0 for j in range(d)] for i in range(d)]
    z0 = [1.0 if i == 0 else 0.0 for i in range(d)]
    w = [1.0 if i == 0 else 0.0 for i in range(d)]
    return P, Q, z0, w


def exact_oneway_diff_oracle(D: int) -> tuple[list[RMat], list[float], list[float]]:
    """
    Exact tight One-Way Lower-Triangular (B_u = 0, Delta r = D+2) Difference-State Oracle for f_D -> f_{D+1}:
      xi_t = x^{new}_t - J x^{old}_t in R^{D+2} (J: R^{D+1} -> R^{D+2} canonical inclusion).
      A_u = [[A_u^{old}, 0], [A_u^{new} J - J A_u^{old}, A_u^{new}]], z0 = [e_0, 0], w = [e_0, e_0].
      - C_push = E_{D+1, D} (only reads e_D into new e_{D+1}); C_pop = 0!
      - On every admissible f_D prefix: xi_t = 0 identically (0.0 padded state drift!).
      - On every word w: w^T z_t = f_{D+1}(w) with 0.0 raw error!
    """
    P0, Q0, z00, w0 = canonical_bounded_dyck1(D)
    P1, Q1, _, w1 = canonical_bounded_dyck1(D + 1)
    d0, dr = D + 1, D + 2
    d_tot = d0 + dr
    A_ow = []
    for A0, A1 in [(P0, P1), (Q0, Q1)]:
        M = [[0.0] * d_tot for _ in range(d_tot)]
        for i in range(d0):
            for j in range(d0):
                M[i][j] = A0[i][j]
        # C = A1 * J - J * A0 (size dr x d0)
        for i in range(dr):
            for j in range(d0):
                aj = A1[i][j]
                ja = A0[i][j] if i < d0 else 0.0
                M[d0 + i][j] = aj - ja
        # D = A1 (size dr x dr)
        for i in range(dr):
            for j in range(dr):
                M[d0 + i][d0 + j] = A1[i][j]
        A_ow.append(M)
    z0_ow = list(z00) + [0.0] * dr
    w_ow = list(w0) + list(w1)
    return A_ow, z0_ow, w_ow


def f_bounded_dyck1(word: list[int], max_d: int) -> int:
    """Exact membership in f_{max_d}: balanced Dyck-1 staying within 0 <= depth <= max_d at every prefix."""
    depth = 0
    for u in word:
        depth += 1 if u == 0 else -1
        if depth < 0 or depth > max_d:
            return 0
    return 1 if depth == 0 else 0


# =============================================================================
# MODULE 1: Exact Algebraic Proof Verification & Limit Cases
# =============================================================================
def run_module_1():
    print("=" * 114)
    print("MODULE 1: Residual-Rank (2D+3) vs. One-Way Reuse Cost (D+2) vs. Two-Sided Cost (1) — Exact Verification")
    print("=" * 114)

    print("[1A] Bounded Dyck-1 (f_D -> f_{D+1}): Full Residual Rank, Killed-Core Submatrix, Irreducibility & Exact Oracles:")
    for D in [2, 4, 6, 8]:
        sz = D + 2
        # 1) Full residual Hankel rank rank(H_g) = 2D + 3:
        #    Prefixes: {p^k : 0 <= k <= D} U {p^{D+1} q^i : 0 <= i <= D+1}  (total 2D+3)
        #    Suffixes: {q^j : 0 <= j <= D+1} U {p^k q^{D+1} : 1 <= k <= D+1} (total 2D+3)
        prefs_full = [[0] * k for k in range(D + 1)] + [[0] * (D + 1) + [1] * i for i in range(sz)]
        suffs_full = [[1] * j for j in range(sz)] + [[0] * k + [1] * (D + 1) for k in range(1, sz)]
        Hg_full = [
            [float(f_bounded_dyck1(u + v, D + 1) - f_bounded_dyck1(u + v, D)) for v in suffs_full]
            for u in prefs_full
        ]
        rk_full = rref_rank(Hg_full)

        # 2) Killed-core submatrix H_g(p^{D+1} q^i, q^j) = anti-identity of exact rank D + 2
        #    (on all these prefixes, z^{old}(p^{D+1} q^i) = 0 identically => factors purely through R^{Delta r}!)
        Hg_killed = [
            [float(f_bounded_dyck1([0] * (D + 1) + [1] * (i + j), D + 1) - f_bounded_dyck1([0] * (D + 1) + [1] * (i + j), D))
             for j in range(sz)]
            for i in range(sz)
        ]
        rk_killed = rref_rank(Hg_killed)

        # 3) Full matrix-algebra irreducibility Alg(P_{D+1}, Q_{D+1}) = M_{D+2}(R)
        P1, Q1, z01, w1 = canonical_bounded_dyck1(D + 1)
        def mpow(M: RMat, k: int) -> RMat:
            n = len(M)
            R = [[1.0 if r == c else 0.0 for c in range(n)] for r in range(n)]
            for _ in range(k):
                R = mat_mul(R, M)
            return R

        P_pows = [mpow(P1, k) for k in range(sz)]
        Q_pows = [mpow(Q1, k) for k in range(sz)]
        E_top = mat_mul(P_pows[D + 1], Q_pows[D + 1])
        alg_vecs = []
        for a in range(sz):
            for b in range(sz):
                Eab = mat_mul(Q_pows[D + 1 - a], mat_mul(E_top, P_pows[D + 1 - b]))
                alg_vecs.append([x for row in Eab for x in row])
        dim_alg = rref_rank(alg_vecs)

        # 4) Verify BOTH Exact One-Way Difference-State Oracle (B=0, Delta_r=D+2) AND Two-Sided Oracle (B!=0, Delta_r=1)
        P0, Q0, z00, _ = canonical_bounded_dyck1(D)
        A_ow, z0_ow, w_ow = exact_oneway_diff_oracle(D)
        rng = random.Random(2600 + D)
        ow_drift = ts_drift = ow_yerr = ts_yerr = 0.0
        for _ in range(60):
            # Admissible f_D trajectory
            depth = 0
            z_o = list(z00)
            z_ow = list(z0_ow)
            z_ts = list(z01)
            for _ in range(20):
                u = 0 if depth == 0 else (1 if depth == D else rng.randint(0, 1))
                depth += 1 if u == 0 else -1
                z_o = mat_vec(P0 if u == 0 else Q0, z_o)
                z_ow = mat_vec(A_ow[u], z_ow)
                z_ts = mat_vec(P1 if u == 0 else Q1, z_ts)
                ow_drift = max(ow_drift, math.sqrt(sum((z_ow[i] - z_o[i]) ** 2 for i in range(D + 1)) + sum(x * x for x in z_ow[D + 1:])))
                ts_drift = max(ts_drift, math.sqrt(sum((z_ts[i] - z_o[i]) ** 2 for i in range(D + 1)) + z_ts[D + 1] ** 2))
            # Arbitrary mixed f_{D+1} word (incl. overflow & underflow)
            w_rand = [0] * (D + 1) + [1] * rng.randint(1, D) + [0] * rng.randint(0, 2) + [1] * (D + 2)
            z_ow = list(z0_ow)
            z_ts = list(z01)
            d_tr = 0
            alive = True
            for u in w_rand:
                d_tr += 1 if u == 0 else -1
                if d_tr < 0 or d_tr > D + 1:
                    alive = False
                yt = 1.0 if (alive and d_tr == 0) else 0.0
                z_ow = mat_vec(A_ow[u], z_ow)
                z_ts = mat_vec(P1 if u == 0 else Q1, z_ts)
                ow_yerr = max(ow_yerr, abs(dot(w_ow, z_ow) - yt))
                ts_yerr = max(ts_yerr, abs(dot(w1, z_ts) - yt))

        print(f"  D={D}->{D+1}: full rank(H_g)={rk_full:2d} (2D+3={2*D+3:2d}) | killed-core lb={rk_killed:2d} (D+2={D+2:2d}) | "
              f"dim Alg={dim_alg:3d}/{(D+2)**2:3d} | OW(dr={D+2}) err/drift={ow_yerr:.0e}/{ow_drift:.0e} | "
              f"TS(dr=1) err/drift={ts_yerr:.0e}/{ts_drift:.0e}")

    # [1B] Control #1: Acyclic Delay Line (D=4 -> D=5): one-way B = 0 achieves exact Delta r = 1!
    S5 = [[1.0 if i == j + 1 else 0.0 for j in range(5)] for i in range(5)]
    b5 = [1.0, 0.0, 0.0, 0.0, 0.0]
    rng = random.Random(2601)
    xs = [1.0 if rng.randint(0, 1) == 1 else -1.0 for _ in range(30)]
    z4, z5 = [0.0] * 4, [0.0] * 5
    d_err_old = d_err_new = 0.0
    for t, x in enumerate(xs):
        z4 = [x] + z4[:3]
        z5 = [sum(S5[i][j] * z5[j] for j in range(5)) + b5[i] * x for i in range(5)]
        d_err_old = max(d_err_old, norm2([z5[i] - z4[i] for i in range(4)]))
        if t >= 4:
            d_err_new = max(d_err_new, abs(z5[4] - xs[t - 4]))
    print(f"\n[1B] Control #1 — Acyclic Delay Line (D=4 -> D=5, ONE-WAY B=0, Delta_r=1): "
          f"old_4tap_drift={d_err_old:.1e}, new_tap5_err={d_err_new:.1e}")

    # [1C] Control #2: Reversible Finite-Automaton Limit Case (explicit additive functional y(w) = 1[s_3=0] + s_2)
    #   Old world: Z_3 on R^3 (u=0: I, u=1: 3-cycle R3, u=2: I), z0=[1,0,0], w_old=[1,0,0] (outputs 1[s_3=0]).
    #   Extended world: u=2 also flips an independent reversible Z_2 sign bit s_2 in {+1,-1} (D_2=-1, D_0=D_1=+1, z0_aux=1).
    #   Explicit extended functional: y_new(w) = 1[s_3(w)=0] + s_2(w) via w_new = [1,0,0,1], B_u = 0, C_u = 0, Delta_r = 1!
    R3 = [[0.0, 0.0, 1.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]]
    I3 = [[1.0 if i == j else 0.0 for j in range(3)] for i in range(3)]
    A_ext = [
        [[I3[i][j] if i < 3 and j < 3 else (1.0 if i == 3 and j == 3 else 0.0) for j in range(4)] for i in range(4)],
        [[R3[i][j] if i < 3 and j < 3 else (1.0 if i == 3 and j == 3 else 0.0) for j in range(4)] for i in range(4)],
        [[I3[i][j] if i < 3 and j < 3 else (-1.0 if i == 3 and j == 3 else 0.0) for j in range(4)] for i in range(4)],
    ]
    z_a = [1.0, 0.0, 0.0, 1.0]
    s3, s2 = 0, 1.0
    max_z3_err = 0.0
    for _ in range(50):
        u = rng.randint(0, 2)
        if u == 1: s3 = (s3 + 1) % 3
        if u == 2: s2 = -s2
        z_a = mat_vec(A_ext[u], z_a)
        y_true = (1.0 if s3 == 0 else 0.0) + s2
        y_pred = z_a[0] + z_a[3]
        max_z3_err = max(max_z3_err, abs(y_pred - y_true))
    print(f"[1C] Control #2 — Independent Reversible Factor (Z_3 -> Z_3 x Z_2, additive y=1[s_3=0]+s_2, ONE-WAY B_u=0, Delta_r=1): "
          f"max_err={max_z3_err:.1e}\n")


# =============================================================================
# MODULE 2 & 3 SHARED TRAINING & STRICT HELD-OUT EVALUATION ENGINE
# =============================================================================
def sample_bounded_dyck1_batch(rng: random.Random, max_d: int, seq_len: int = 18) -> tuple[list[int], list[float], list[bool]]:
    """
    Training distribution for extension f_{max_d - 1} -> f_{max_d}:
      - 30% strictly admissible f_{max_d - 1} sequences (tests preservation)
      - 35% valid f_{max_d} excursions reaching max_d (incl. repeated unequal interleaved re-entry!)
      - 15% overflow sequences reaching max_d + 1 then popping back (must reject)
      - 20% underflow & top-wait-underflow sequences (incl. p^{max_d} q^{max_d+1} p, q p, p q q p!)
    """
    r = rng.random()
    us: list[int] = []
    if r < 0.30:
        d = 0
        for _ in range(seq_len):
            u = 0 if d == 0 else (1 if d >= max_d - 1 else rng.randint(0, 1))
            d += 1 if u == 0 else -1
            us.append(u)
    elif r < 0.65:
        mode = rng.random()
        if mode < 0.4:
            us.extend([0] * max_d)
            d = max_d
            while len(us) < seq_len:
                u = 0 if d == 0 else (1 if d >= max_d else (1 if rng.random() < 0.6 else 0))
                d += 1 if u == 0 else -1
                us.append(u)
        elif mode < 0.75:
            # Unequal interleaved re-entry (e.g. drop k1, climb k2, drop rest)
            us.extend([0] * max_d)
            k1 = rng.randint(1, max(1, max_d - 1))
            k2 = rng.randint(1, k1)
            us.extend([1] * k1 + [0] * k2)
            d = max_d - k1 + k2
            while len(us) < seq_len:
                u = 1 if d > 0 else 0
                d += 1 if u == 0 else -1
                us.append(u)
        else:
            # Repeated top visits + complete return
            us.extend([0] * max_d + [1] + [0] + [1] * max_d)
            d = 0
            while len(us) < seq_len:
                u = 0 if d == 0 else (1 if d >= max_d else rng.randint(0, 1))
                d += 1 if u == 0 else -1
                us.append(u)
        us = us[:seq_len]
    elif r < 0.80:
        us.extend([0] * (max_d + 1) + [1] * (max_d + 1))
        while len(us) < seq_len:
            us.append(rng.randint(0, 1))
        us = us[:seq_len]
    else:
        if rng.random() < 0.5:
            # Top-excursion followed by extra pop (directly probes D_pop!) and push continuation
            us.extend([0] * max_d + [1] * (max_d + 1) + [0, 1, 0])
        else:
            # Early underflow + continuations (directly probes C_pop[0]!)
            k_pre = rng.randint(0, max(1, max_d - 1))
            us.extend([0] * k_pre + [1] * (k_pre + 1) + [0, 1, 0, 0, 1])
        while len(us) < seq_len:
            us.append(rng.randint(0, 1))
        us = us[:seq_len]

    ys: list[float] = []
    old_adm: list[bool] = []
    d = 0
    alive_new = True
    alive_old = True
    for u in us:
        d += 1 if u == 0 else -1
        if d < 0 or d > max_d:
            alive_new = False
        if d < 0 or d > max_d - 1:
            alive_old = False
        ys.append(1.0 if (alive_new and d == 0) else 0.0)
        old_adm.append(alive_old)
    return us, ys, old_adm


def evaluate_extension(
    A_old: list[RMat],
    z0_old: list[float],
    w_old: list[float],
    A_fin: list[RMat],
    z0_fin: list[float],
    w_fin: list[float],
    D_target: int,
    eval_seed: int,
) -> dict:
    """
    Strict separated evaluation reporting:
      (a) Preservation on 60 held-out strictly admissible f_{D_target-1} words (len 20):
          - old_proj_drift: max ||z_new[:d_old] - z_old||_2 (pure frozen-subspace preservation!)
          - padded_drift:   max ||z_new - [z_old, 0]||_2    (full zero-padded state preservation!)
          - f_old_acc, f_old_max_err (raw |y_hat - y| on all 60*20 prefixes)
      (b) New f_{D_target} strict held-out suite (all evaluated across EVERY prefix, threshold 0.5 + raw max err):
          - sym: p^D q^D
          - interlv: 20 unequal/repeated interleaved excursions (e.g. p^D q^{k1} p^{k2} q^{...} p^{...} q^D)
          - ovf_rej: 20 overflow words p^{D+1} q^{D+1} (+ continuations)
          - traps: 6 strict traps including top-wait p^D q^{D+1}, p^D q^{D+1} p, q p, p q q p, q p p q, p^D q^{D+2} p^2!
          - max_raw_err: worst |y_hat - y| across ALL test words above (exactness certificate!)
    """
    d_old = len(z0_old)
    erng = random.Random(eval_seed)

    def run_word_metrics(us: list[int], max_d: int) -> tuple[bool, float]:
        z = list(z0_fin)
        d = 0
        alive = True
        ok = True
        merr = 0.0
        for u in us:
            d += 1 if u == 0 else -1
            if d < 0 or d > max_d:
                alive = False
            yt = 1.0 if (alive and d == 0) else 0.0
            z = mat_vec(A_fin[u], z)
            yp = dot(w_fin, z)
            e = abs(yp - yt)
            if e > merr:
                merr = e
            if (1.0 if yp >= 0.5 else 0.0) != yt:
                ok = False
        return ok, merr

    # (a) Preservation on 60 held-out strictly admissible f_{D_target-1} trajectories
    max_proj_drift = 0.0
    max_pad_drift = 0.0
    f_old_ok = 0
    f_old_err = 0.0
    for _ in range(60):
        d = 0
        us_o = []
        for _ in range(20):
            u = 0 if d == 0 else (1 if d >= D_target - 1 else erng.randint(0, 1))
            d += 1 if u == 0 else -1
            us_o.append(u)
        z_o = list(z0_old)
        z_n = list(z0_fin)
        seq_ok = True
        d2 = 0
        for u in us_o:
            d2 += 1 if u == 0 else -1
            z_o = mat_vec(A_old[u], z_o)
            z_n = mat_vec(A_fin[u], z_n)
            p_dr = math.sqrt(sum((z_n[i] - z_o[i]) ** 2 for i in range(d_old)))
            f_dr = math.sqrt(p_dr * p_dr + sum(x * x for x in z_n[d_old:]))
            if p_dr > max_proj_drift:
                max_proj_drift = p_dr
            if f_dr > max_pad_drift:
                max_pad_drift = f_dr
            yt = 1.0 if d2 == 0 else 0.0
            yp = dot(w_fin, z_n)
            e = abs(yp - yt)
            if e > f_old_err:
                f_old_err = e
            if (1.0 if yp >= 0.5 else 0.0) != yt:
                seq_ok = False
        if seq_ok:
            f_old_ok += 1

    # (b) Held-out f_{D_target} suite
    sym_ok, m_sym = run_word_metrics([0] * D_target + [1] * D_target, D_target)
    max_new_err = m_sym

    int_ok = 0
    for _ in range(20):
        k1 = erng.randint(1, max(1, D_target - 1))
        k2 = erng.randint(1, k1)
        k3 = erng.randint(1, max(1, D_target - k1 + k2 - 1)) if (D_target - k1 + k2) > 1 else 1
        d_mid = D_target - k1 + k2 - k3
        # Two unequal excursions + final return to 0
        us_i = [0] * D_target + [1] * k1 + [0] * k2 + [1] * k3 + [0] * (D_target - d_mid) + [1] * D_target
        ok_i, ei = run_word_metrics(us_i, D_target)
        if ok_i:
            int_ok += 1
        max_new_err = max(max_new_err, ei)

    ovf_ok = 0
    for k in range(20):
        tail = [0, 1] if k % 2 == 0 else [1, 0]
        us_ov = [0] * (D_target + 1) + [1] * (D_target + 1) + tail
        ok_o, eo = run_word_metrics(us_ov, D_target)
        if ok_o:
            ovf_ok += 1
        max_new_err = max(max_new_err, eo)

    traps = [
        [1, 0],
        [0, 1, 1, 0],
        [1, 0, 0, 1],
        [0] * D_target + [1] * (D_target + 1),                 # p^D q^{D+1}: directly catches nonzero D_pop!
        [0] * D_target + [1] * (D_target + 1) + [0],           # top-excursion underflow + push continuation!
        [0] * D_target + [1] * (D_target + 2) + [0, 0],        # deep underflow + double push!
    ]
    trap_ok = True
    for tw in traps:
        ok_t, et = run_word_metrics(tw, D_target)
        if not ok_t:
            trap_ok = False
        max_new_err = max(max_new_err, et)

    return {
        "proj_drift": max_proj_drift,
        "pad_drift": max_pad_drift,
        "f_old_acc": f_old_ok / 60.0,
        "f_old_err": f_old_err,
        "sym": sym_ok,
        "int_acc": int_ok / 20.0,
        "ovf_acc": ovf_ok / 20.0,
        "traps": trap_ok,
        "max_raw_err": max(f_old_err, max_new_err),
    }


def train_extension_step(
    A_old: list[RMat],
    z0_old: list[float],
    w_old: list[float],
    D_target: int,
    delta_r: int,
    allow_feedback: bool,
    pres_reg: float,
    seed: int,
    oracle_mode: str = "none",
    n_epochs: int = 2600,
):
    """
    Freezes (A_old, z0_old, w_old) in R^{d_old} and extends to d_new = d_old + delta_r:
      A_u = [[A_old[u], B[u]], [C[u], D[u]]],   z0 = [z0_old, 0],   w = [w_old, v].
    When pres_reg > 0, penalizes BOTH the gauge-invariant old-projection drift ||z_t[:d_old] - z_old_t||^2
    AND the auxiliary spill ||z_t[d_old:]||^2 on previously admissible f_{D_target-1} prefixes!
    ZERO push/pop semantics or basis indices are hardcoded!
    """
    d_old = len(z0_old)
    d_tot = d_old + delta_r
    rng = random.Random(seed)

    if oracle_mode == "two_sided":
        assert delta_r == 1 and allow_feedback
        C = [[[1.0 if j == d_old - 1 else 0.0 for j in range(d_old)]], [[0.0] * d_old]]
        B = [[[0.0] for _ in range(d_old)], [[1.0 if i == d_old - 1 else 0.0] for i in range(d_old)]]
        D_blk = [[[0.0]], [[0.0]]]
        v_ro = [0.0]
    elif oracle_mode == "one_way_diff":
        assert not allow_feedback and delta_r == D_target + 1
        A_ow, z0_ow, w_ow = exact_oneway_diff_oracle(D_target - 1)
        ev = evaluate_extension(A_old, z0_old, w_old, A_ow, z0_ow, w_ow, D_target, eval_seed=9900 + D_target)
        ev.update({"A_fin": A_ow, "z0_fin": z0_ow, "w_fin": w_ow, "C": None, "B": None, "D": None, "v": None})
        return ev
    else:
        sc = 0.12
        C = [[[rng.gauss(0.0, sc) for _ in range(d_old)] for _ in range(delta_r)] for _ in range(2)]
        B = [[[rng.gauss(0.0, sc) if allow_feedback else 0.0 for _ in range(delta_r)] for _ in range(d_old)] for _ in range(2)]
        D_blk = [[[rng.gauss(0.0, sc) for _ in range(delta_r)] for _ in range(delta_r)] for _ in range(2)]
        v_ro = [rng.gauss(0.0, sc) for _ in range(delta_r)]

        mC = [[[0.0] * d_old for _ in range(delta_r)] for _ in range(2)]
        vC = [[[0.0] * d_old for _ in range(delta_r)] for _ in range(2)]
        mB = [[[0.0] * delta_r for _ in range(d_old)] for _ in range(2)]
        vB = [[[0.0] * delta_r for _ in range(d_old)] for _ in range(2)]
        mD = [[[0.0] * delta_r for _ in range(delta_r)] for _ in range(2)]
        vD = [[[0.0] * delta_r for _ in range(delta_r)] for _ in range(2)]
        mv, vv = [0.0] * delta_r, [0.0] * delta_r

        seq_len = max(18, 2 * D_target + 8)
        lr = 0.025
        for step in range(1, n_epochs + 1):
            gC = [[[0.0] * d_old for _ in range(delta_r)] for _ in range(2)]
            gB = [[[0.0] * delta_r for _ in range(d_old)] for _ in range(2)]
            gD = [[[0.0] * delta_r for _ in range(delta_r)] for _ in range(2)]
            gv = [0.0] * delta_r

            A_cur = []
            for u in range(2):
                M = [[0.0] * d_tot for _ in range(d_tot)]
                for i in range(d_old):
                    for j in range(d_old):
                        M[i][j] = A_old[u][i][j]
                    for j in range(delta_r):
                        M[i][d_old + j] = B[u][i][j]
                for i in range(delta_r):
                    for j in range(d_old):
                        M[d_old + i][j] = C[u][i][j]
                    for j in range(delta_r):
                        M[d_old + i][d_old + j] = D_blk[u][i][j]
                A_cur.append(M)
            w_cur = list(w_old) + list(v_ro)
            z0_cur = list(z0_old) + [0.0] * delta_r

            batch_sz = 6
            for _ in range(batch_sz):
                us, ys, old_adm = sample_bounded_dyck1_batch(rng, max_d=D_target, seq_len=seq_len)
                zs = [list(z0_cur)]
                z_olds = [list(z0_old)]
                preds = []
                for u in us:
                    zp = zs[-1]
                    Au = A_cur[u]
                    zn = [max(-20.0, min(20.0, sum(Au[i][j] * zp[j] for j in range(d_tot)))) for i in range(d_tot)]
                    zs.append(zn)
                    preds.append(dot(w_cur, zn))
                    if pres_reg > 0.0:
                        z_olds.append(mat_vec(A_old[u], z_olds[-1]))

                dz_next = [0.0] * d_tot
                nf = 1.0 / (batch_sz * seq_len)
                for t in range(seq_len - 1, -1, -1):
                    zt = zs[t + 1]
                    zp = zs[t]
                    wt = 4.0 if ys[t] > 0.5 else 1.0
                    err = 2.0 * wt * (preds[t] - ys[t]) * nf
                    dz = [dz_next[i] + err * w_cur[i] for i in range(d_tot)]
                    # Gauge-invariant old-projection preservation + padded-state preservation on adm(f_{D-1})!
                    if pres_reg > 0.0 and old_adm[t]:
                        zot = z_olds[t + 1]
                        for i in range(d_old):
                            dz[i] += 2.0 * pres_reg * (zt[i] - zot[i]) * nf
                        for i in range(delta_r):
                            dz[d_old + i] += 2.0 * pres_reg * zt[d_old + i] * nf
                    for i in range(delta_r):
                        gv[i] += err * zt[d_old + i]
                    u = us[t]
                    Au = A_cur[u]
                    for i in range(delta_r):
                        di = dz[d_old + i]
                        for j in range(d_old):
                            gC[u][i][j] += di * zp[j]
                        for j in range(delta_r):
                            gD[u][i][j] += di * zp[d_old + j]
                    if allow_feedback:
                        for i in range(d_old):
                            di = dz[i]
                            for j in range(delta_r):
                                gB[u][i][j] += di * zp[d_old + j]
                    dz_next = [sum(Au[i][j] * dz[i] for i in range(d_tot)) for j in range(d_tot)]

            lr_t = lr * (0.02 + 0.98 * 0.5 * (1.0 + math.cos(math.pi * step / n_epochs)))
            c1, c2 = 1.0 - 0.9 ** step, 1.0 - 0.999 ** step
            wd = 1.5e-4
            for u in range(2):
                for i in range(delta_r):
                    for j in range(d_old):
                        g = max(-2.0, min(2.0, gC[u][i][j] + wd * C[u][i][j]))
                        mC[u][i][j] = 0.9 * mC[u][i][j] + 0.1 * g
                        vC[u][i][j] = 0.999 * vC[u][i][j] + 0.001 * g * g
                        C[u][i][j] -= lr_t * (mC[u][i][j] / c1) / (math.sqrt(vC[u][i][j] / c2) + 1e-8)
                    for j in range(delta_r):
                        g = max(-2.0, min(2.0, gD[u][i][j] + wd * D_blk[u][i][j]))
                        mD[u][i][j] = 0.9 * mD[u][i][j] + 0.1 * g
                        vD[u][i][j] = 0.999 * vD[u][i][j] + 0.001 * g * g
                        D_blk[u][i][j] -= lr_t * (mD[u][i][j] / c1) / (math.sqrt(vD[u][i][j] / c2) + 1e-8)
                if allow_feedback:
                    for i in range(d_old):
                        for j in range(delta_r):
                            g = max(-2.0, min(2.0, gB[u][i][j] + wd * B[u][i][j]))
                            mB[u][i][j] = 0.9 * mB[u][i][j] + 0.1 * g
                            vB[u][i][j] = 0.999 * vB[u][i][j] + 0.001 * g * g
                            B[u][i][j] -= lr_t * (mB[u][i][j] / c1) / (math.sqrt(vB[u][i][j] / c2) + 1e-8)
            for i in range(delta_r):
                g = max(-2.0, min(2.0, gv[i] + wd * v_ro[i]))
                mv[i] = 0.9 * mv[i] + 0.1 * g
                vv[i] = 0.999 * vv[i] + 0.001 * g * g
                v_ro[i] -= lr_t * (mv[i] / c1) / (math.sqrt(vv[i] / c2) + 1e-8)

    A_fin = []
    for u in range(2):
        M = [[0.0] * d_tot for _ in range(d_tot)]
        for i in range(d_old):
            for j in range(d_old):
                M[i][j] = A_old[u][i][j]
            for j in range(delta_r):
                M[i][d_old + j] = B[u][i][j]
        for i in range(delta_r):
            for j in range(d_old):
                M[d_old + i][j] = C[u][i][j]
            for j in range(delta_r):
                M[d_old + i][d_old + j] = D_blk[u][i][j]
        A_fin.append(M)
    z0_fin = list(z0_old) + [0.0] * delta_r
    w_fin = list(w_old) + list(v_ro)

    ev = evaluate_extension(A_old, z0_old, w_old, A_fin, z0_fin, w_fin, D_target, eval_seed=9900 + D_target)
    ev.update({"A_fin": A_fin, "z0_fin": z0_fin, "w_fin": w_fin, "C": C, "B": B, "D": D_blk, "v": v_ro})
    return ev


def run_module_2():
    print("=" * 114)
    print("MODULE 2A: Learning WHERE to Reconnect on Canonical Frozen f_4 Core (d=5 -> f_5, ZERO Priors, 5 Seeds)")
    print("=" * 114)
    P4, Q4, z04, w4 = canonical_bounded_dyck1(4)
    A4 = [P4, Q4]
    seeds = [2611, 2612, 2613, 2614, 2615]

    configs = [
        ("One-Way B=0 (Delta_r=1, IMPOSSIBLE)",      1, False, 0.0, "none"),
        ("One-Way B=0 (Delta_r=6, learned)",         6, False, 1.0, "none"),
        ("Oracle One-Way Diff-State (Delta_r=6)",    6, False, 0.0, "one_way_diff"),
        ("Two-Sided Free (Delta_r=1, pres_reg=0)",   1, True,  0.0, "none"),
        ("Two-Sided Preserved (Delta_r=1, reg=2.0)", 1, True,  2.0, "none"),
        ("Oracle Two-Sided Re-Entrant (Delta_r=1)",  1, True,  0.0, "two_sided"),
    ]

    pres_runs = []
    for lbl, dr, fb, preg, omode in configs:
        use_seeds = seeds[:1] if omode != "none" else seeds
        runs = [train_extension_step(A4, z04, w4, 5, dr, fb, preg, s, oracle_mode=omode) for s in use_seeds]
        n_r = len(runs)
        pdr = mean_std([r["proj_drift"] for r in runs])[0]
        fdr = mean_std([r["pad_drift"] for r in runs])[0]
        fo_m = 100.0 * mean_std([r["f_old_acc"] for r in runs])[0]
        sy_c = sum(1 for r in runs if r["sym"])
        in_m = 100.0 * mean_std([r["int_acc"] for r in runs])[0]
        ov_m = 100.0 * mean_std([r["ovf_acc"] for r in runs])[0]
        tr_c = sum(1 for r in runs if r["traps"])
        raw_m = mean_std([r["max_raw_err"] for r in runs])[0]
        print(f"  [{lbl:40s}] proj/pad_dr={pdr:.4f}/{fdr:.4f} | f4={fo_m:5.1f}% | "
              f"sym={sy_c}/{n_r} | int={in_m:5.1f}% | ovf={ov_m:5.1f}% | Traps={tr_c}/{n_r} | raw_err={raw_m:.4f}")
        if lbl.startswith("Two-Sided Preserved"):
            pres_runs = runs

    if pres_runs:
        best = min(pres_runs, key=lambda r: (0 if (r["sym"] and r["traps"]) else 1, r["max_raw_err"], r["pad_drift"]))
        C, B, D, v = best["C"], best["B"], best["D"], best["v"]
        print("\n  [Learned Reconnection Geometry — Best Two-Sided Preserved Seed (Canonical Basis e_0..e_4)]:")
        print(f"    * C_push (reads e_0..e_4 -> e_5): {[round(x, 4) for x in C[0][0]]}")
        print(f"    * C_pop  (reads e_0..e_4 -> e_5): {[round(x, 4) for x in C[1][0]]}")
        print(f"    * B_push (writes e_5 -> e_0..e_4): {[round(B[0][i][0], 4) for i in range(5)]}")
        print(f"    * B_pop  (writes e_5 -> e_0..e_4): {[round(B[1][i][0], 4) for i in range(5)]}")
        print(f"    * D_push={D[0][0][0]:+.4f}, D_pop={D[1][0][0]:+.4f}, v={v[0]:+.4f} | "
              f"C_push[4]*B_pop[4]={C[0][0][4]*B[1][4][0]:.5f} | max_raw_err={best['max_raw_err']:.4f}\n")

    # ---- MODULE 2B: Coordinate-Free Basis-Conjugated Frozen Core Test ----
    print("=" * 114)
    print("MODULE 2B: Coordinate-Free Test — Frozen f_4 Conjugated by Random O(5) & GL(5, kappa=4) (5 Seeds Each)")
    print("=" * 114)
    for tag, kappa in [("Random Orthogonal Q in O(5) (kappa=1.0)", 1.0), ("Random Invertible S in GL(5) (kappa=4.0)", 4.0)]:
        runs_cf = []
        prods = []
        off_frontiers = []
        for idx, s in enumerate(seeds):
            brng = random.Random(2680 + int(kappa * 10) + idx)
            if kappa == 1.0:
                S = random_orthogonal(5, brng)
                Sinv = mat_T(S)
            else:
                S, Sinv = random_conditioned_gl(5, kappa, brng)
            # Conjugate frozen core consistently: A_tilde = S A S^{-1}, z0_tilde = S z0, w_tilde = (S^{-1})^T w
            A4_t = [mat_mul(S, mat_mul(A4[u], Sinv)) for u in range(2)]
            z0_t = mat_vec(S, z04)
            w_t = mat_vec(mat_T(Sinv), w4)
            r = train_extension_step(A4_t, z0_t, w_t, 5, delta_r=1, allow_feedback=True, pres_reg=2.0, seed=s + 100)
            runs_cf.append(r)
            # Map learned couplings BACK to canonical coordinates: C_can = C_tilde * S, B_can = S^{-1} * B_tilde
            C_p_can = [sum(r["C"][0][0][k] * S[k][j] for k in range(5)) for j in range(5)]
            B_q_can = mat_vec(Sinv, [r["B"][1][i][0] for i in range(5)])
            prods.append(C_p_can[4] * B_q_can[4])
            # Relative off-frontier energy in canonical pullback
            off_c = norm2(C_p_can[:4]) / (norm2(C_p_can) + 1e-12)
            off_b = norm2(B_q_can[:4]) / (norm2(B_q_can) + 1e-12)
            off_frontiers.append(max(off_c, off_b))

        pdr = mean_std([r["proj_drift"] for r in runs_cf])[0]
        fdr = mean_std([r["pad_drift"] for r in runs_cf])[0]
        fo_m = 100.0 * mean_std([r["f_old_acc"] for r in runs_cf])[0]
        sy_c = sum(1 for r in runs_cf if r["sym"])
        in_m = 100.0 * mean_std([r["int_acc"] for r in runs_cf])[0]
        ov_m = 100.0 * mean_std([r["ovf_acc"] for r in runs_cf])[0]
        tr_c = sum(1 for r in runs_cf if r["traps"])
        raw_m = mean_std([r["max_raw_err"] for r in runs_cf])[0]
        pm, ps = mean_std(prods)
        om = mean_std(off_frontiers)[0]
        print(f"  [{tag:41s}] proj/pad_dr={pdr:.4f}/{fdr:.4f} | f4={fo_m:5.1f}% | "
              f"sym={sy_c}/5 | int={in_m:5.1f}% | ovf={ov_m:5.1f}% | Traps={tr_c}/5 | raw_err={raw_m:.4f}")
        print(f"      -> Mapped-back invariant (C_p S)[4]*(S^-1 B_q)[4] = {pm:.4f} +- {ps:.4f} (ideal 1.0000) | "
              f"max off-frontier ratio = {om:.4f}")
    print()


# =============================================================================
# MODULE 3: Independent UNSELECTED 4-Stage End-to-End Chains (D = 2 -> 3 -> 4 -> 5 -> 6)
# =============================================================================
def run_module_3():
    print("=" * 114)
    print("MODULE 3: 5 Independent UNSELECTED End-to-End 4-Stage Chains (D = 2 -> 3 -> 4 -> 5 -> 6, ZERO Cherry-Picking)")
    print("=" * 114)
    P2, Q2, z02, w2 = canonical_bounded_dyck1(2)
    n_chains = 5
    stage_stats = {D_tgt: [] for D_tgt in [3, 4, 5, 6]}
    full_chain_pass = 0

    for c_idx in range(n_chains):
        A_cur = [P2, Q2]
        z0_cur = list(z02)
        w_cur = list(w2)
        chain_ok = True
        stage_summary = []
        for stage, D_tgt in enumerate([3, 4, 5, 6], start=1):
            r = train_extension_step(
                A_cur, z0_cur, w_cur, D_tgt,
                delta_r=1, allow_feedback=True, pres_reg=2.0,
                seed=2700 + 100 * c_idx + stage, n_epochs=2800,
            )
            passed = (r["f_old_acc"] == 1.0 and r["sym"] and r["int_acc"] == 1.0 and r["ovf_acc"] == 1.0 and r["traps"])
            if not passed:
                chain_ok = False
            stage_stats[D_tgt].append((passed, r["proj_drift"], r["pad_drift"], r["max_raw_err"]))
            stage_summary.append(
                f"D{D_tgt}:{'PASS' if passed else 'FAIL'}(dr={r['proj_drift']:.3f}/{r['pad_drift']:.3f},err={r['max_raw_err']:.3f})"
            )
            A_cur, z0_cur, w_cur = r["A_fin"], r["z0_fin"], r["w_fin"]
        if chain_ok:
            full_chain_pass += 1
        print(f"  Chain {c_idx+1}: {' | '.join(stage_summary)}")

    print("\n  [Per-Stage Aggregate Across All 5 Independent Unselected Chains (Linear dim vs. Jordan-Holder Triangular LB)]:")
    jh_lb = 3
    for D_tgt in [3, 4, 5, 6]:
        jh_lb += (D_tgt + 1)
        st = stage_stats[D_tgt]
        np_c = sum(1 for x in st if x[0])
        pdr = mean_std([x[1] for x in st])[0]
        fdr = mean_std([x[2] for x in st])[0]
        err = mean_std([x[3] for x in st])[0]
        print(f"    Stage D={D_tgt-1}->{D_tgt} (dim={D_tgt+1} vs Unconditional Triangular LB={jh_lb:2d}): "
              f"pass={np_c}/{n_chains} | mean proj/pad_drift={pdr:.4f}/{fdr:.4f} | mean max_raw_err={err:.4f}")
    print(f"  => COMPLETE 4-STAGE END-TO-END PASS RATE (ZERO SEED SELECTION): {full_chain_pass}/{n_chains} chains "
          f"(final dim=7 vs. Jordan-Holder Triangular Lower Bound=25)!\n")


if __name__ == "__main__":
    run_module_1()
    run_module_2()
    run_module_3()
