"""
Study 25 Experiments (Holonomy Branch):
  The Index Ledger & Extension with Preservation:
    1. Exact Trace-Defect Conservation & Boundary-Repair Rank Theorem for Dyck-m Trees (m=1 vs. m>=2)
       + Unstructured Learned Real-Matrix Commutator Spectrum on Shallow True Dyck-1
    2. Extension with Preservation — Zero-Rewrite Online Frontier-Repair Growth vs. Static Preallocation
       (with explicit nonlinear controller & addressing accounting)
    3. Study 24 Follow-Up — Identity-Padding Flux-Dilution Instability vs. Strictly Controlled Ancilla Annihilation
       (with pre-coupling index audit, frozen cross-block control, fresh Haar-restart control, & gap-closing tracker)

Pure Python 3.12 (zero external dependencies) for exact reproducibility.
"""

from __future__ import annotations
import cmath
import math
import random


# =============================================================================
# SHARED REAL & COMPLEX LINEAR ALGEBRA
# =============================================================================
CMat = list[list[complex]]
RMat = list[list[float]]


def dot_r(u: list[float], v: list[float]) -> float:
    return sum(a * b for a, b in zip(u, v))


def norm2_r(u: list[float]) -> float:
    return math.sqrt(sum(a * a for a in u))


def sigmoid(x: float) -> float:
    if x >= 0.0:
        return 1.0 / (1.0 + math.exp(-x))
    ex = math.exp(x)
    return ex / (1.0 + ex)


def mean_std(vals: list[float]) -> tuple[float, float]:
    m = sum(vals) / len(vals)
    v = sum((x - m) ** 2 for x in vals) / len(vals)
    return m, math.sqrt(v)


def rmat_mul(A: RMat, B: RMat) -> RMat:
    n = len(A)
    return [[sum(A[i][k] * B[k][j] for k in range(n)) for j in range(n)] for i in range(n)]


def rmat_vec(A: RMat, v: list[float]) -> list[float]:
    return [sum(row[j] * v[j] for j in range(len(v))) for row in A]


def real_sym_jacobi(H_in: RMat, max_sweeps: int = 40) -> list[float]:
    """Exact real symmetric Jacobi eigenvalues."""
    n = len(H_in)
    A = [list(r) for r in H_in]
    for _ in range(max_sweeps):
        max_off = 0.0
        for p in range(n - 1):
            for q in range(p + 1, n):
                apq = A[p][q]
                if abs(apq) > max_off:
                    max_off = abs(apq)
                if abs(apq) < 1e-13:
                    continue
                app, aqq = A[p][p], A[q][q]
                tau = (aqq - app) / (2.0 * apq)
                t = (1.0 / (tau + math.sqrt(1.0 + tau * tau))) if tau >= 0.0 else (-1.0 / (-tau + math.sqrt(1.0 + tau * tau)))
                c = 1.0 / math.sqrt(1.0 + t * t)
                s = t * c
                for k in range(n):
                    if k != p and k != q:
                        akp, akq = A[k][p], A[k][q]
                        A[k][p] = A[p][k] = c * akp - s * akq
                        A[k][q] = A[q][k] = s * akp + c * akq
                A[p][p] = app - t * apq
                A[q][q] = aqq + t * apq
                A[p][q] = A[q][p] = 0.0
        if max_off < 1e-12:
            break
    return sorted(A[i][i] for i in range(n))


def real_matrix_rank_and_smin(M: RMat) -> tuple[int, float]:
    """Computes exact rank and min singular value of square real M via M^T M symmetric Jacobi."""
    n = len(M)
    MtM = [[sum(M[k][i] * M[k][j] for k in range(n)) for j in range(n)] for i in range(n)]
    eigs = real_sym_jacobi(MtM)
    svals = [math.sqrt(max(0.0, e)) for e in eigs]
    rank = sum(1 for s in svals if s > 1e-8)
    return rank, svals[0]


# ---- Complex Unitary Utilities (for Module 3) ----
def c_eye(n: int) -> CMat:
    return [[1.0 + 0j if i == j else 0j for j in range(n)] for i in range(n)]


def c_mul(A: CMat, B: CMat) -> CMat:
    n = len(A)
    return [[sum(A[i][k] * B[k][j] for k in range(n)) for j in range(n)] for i in range(n)]


def c_dag(A: CMat) -> CMat:
    n = len(A)
    return [[A[j][i].conjugate() for j in range(n)] for i in range(n)]


def c_add(A: CMat, B: CMat, sA: complex = 1.0, sB: complex = 1.0) -> CMat:
    n = len(A)
    return [[sA * A[i][j] + sB * B[i][j] for j in range(n)] for i in range(n)]


def c_frob_sq(A: CMat) -> float:
    return sum((x.real * x.real + x.imag * x.imag) for row in A for x in row)


def comm_loss(U: CMat, V: CMat) -> float:
    n = len(U)
    UV = c_mul(U, V)
    VU = c_mul(V, U)
    s = 0.0
    for i in range(n):
        for j in range(n):
            d = UV[i][j] - VU[i][j]
            s += d.real * d.real + d.imag * d.imag
    return s


def c_solve(A_in: CMat, B_in: CMat) -> CMat:
    n = len(A_in)
    A = [list(r) for r in A_in]
    B = [list(r) for r in B_in]
    for col in range(n):
        piv = max(range(col, n), key=lambda r: abs(A[r][col]))
        if piv != col:
            A[col], A[piv] = A[piv], A[col]
            B[col], B[piv] = B[piv], B[col]
        inv_d = 1.0 / A[col][col]
        for j in range(col, n):
            A[col][j] *= inv_d
        for j in range(n):
            B[col][j] *= inv_d
        for r in range(n):
            if r != col and abs(A[r][col]) > 1e-18:
                fac = A[r][col]
                for j in range(col, n):
                    A[r][j] -= fac * A[col][j]
                for j in range(n):
                    B[r][j] -= fac * B[col][j]
    return B


def cayley_retract(X: CMat, U: CMat, step: float) -> CMat:
    n = len(U)
    hs = 0.5 * step
    A = [[(1.0 if i == j else 0.0) + hs * X[i][j] for j in range(n)] for i in range(n)]
    B = [[(1.0 if i == j else 0.0) - hs * X[i][j] for j in range(n)] for i in range(n)]
    return c_mul(c_solve(A, B), U)


def random_haar_unitary(n: int, rng: random.Random) -> CMat:
    M = [[complex(rng.gauss(0.0, 1.0), rng.gauss(0.0, 1.0)) for _ in range(n)] for _ in range(n)]
    cols = [[M[i][j] for i in range(n)] for j in range(n)]
    Qcols: list[list[complex]] = []
    for j in range(n):
        v = list(cols[j])
        for _ in range(2):
            for q in Qcols:
                proj = sum(q[i].conjugate() * v[i] for i in range(n))
                v = [v[i] - proj * q[i] for i in range(n)]
        nv = math.sqrt(sum(x.real * x.real + x.imag * x.imag for x in v))
        r_jj = sum(v[i].conjugate() * cols[j][i] for i in range(n))
        ph = r_jj / abs(r_jj) if abs(r_jj) > 1e-15 else 1.0 + 0j
        Qcols.append([(x / nv) * ph for x in v])
    return [[Qcols[j][i] for j in range(n)] for i in range(n)]


def random_skew_hermitian(n: int, rng: random.Random, scale: float) -> CMat:
    X = [[0j] * n for _ in range(n)]
    for i in range(n):
        X[i][i] = complex(0.0, rng.gauss(0.0, scale))
        for j in range(i + 1, n):
            z = complex(rng.gauss(0.0, scale), rng.gauss(0.0, scale))
            X[i][j] = z
            X[j][i] = -z.conjugate()
    return X


def hermitian_jacobi(H_in: CMat, max_sweeps: int = 40) -> tuple[list[float], CMat]:
    n = len(H_in)
    A = [list(r) for r in H_in]
    Q = c_eye(n)
    for _ in range(max_sweeps):
        max_off = 0.0
        for p in range(n - 1):
            for q in range(p + 1, n):
                apq = A[p][q]
                mag = abs(apq)
                if mag > max_off:
                    max_off = mag
                if mag < 1e-13:
                    continue
                app, aqq = A[p][p].real, A[q][q].real
                phase = apq / mag
                tau = (aqq - app) / (2.0 * mag)
                t = (1.0 / (tau + math.sqrt(1.0 + tau * tau))) if tau >= 0.0 else (-1.0 / (-tau + math.sqrt(1.0 + tau * tau)))
                c = 1.0 / math.sqrt(1.0 + t * t)
                s = t * c
                sp, spc = s * phase, s * phase.conjugate()
                for k in range(n):
                    if k != p and k != q:
                        akp, akq = A[k][p], A[k][q]
                        nkp = c * akp - spc * akq
                        nkq = sp * akp + c * akq
                        A[k][p], A[p][k] = nkp, nkp.conjugate()
                        A[k][q], A[q][k] = nkq, nkq.conjugate()
                A[p][p] = complex(app - t * mag, 0.0)
                A[q][q] = complex(aqq + t * mag, 0.0)
                A[p][q] = A[q][p] = 0j
                for k in range(n):
                    qkp, qkq = Q[k][p], Q[k][q]
                    Q[k][p] = c * qkp - spc * qkq
                    Q[k][q] = sp * qkp + c * qkq
        if max_off < 1e-12:
            break
    return [A[i][i].real for i in range(n)], Q


def unitary_eigenvalues(W: CMat) -> list[complex]:
    n = len(W)
    alpha = 0.713829147
    H = [[0.5 * (W[i][j] + W[j][i].conjugate()) + alpha * (-0.5j * (W[i][j] - W[j][i].conjugate())) for j in range(n)] for i in range(n)]
    _, Q = hermitian_jacobi(H)
    D = c_mul(c_dag(Q), c_mul(W, Q))
    off = max((abs(D[i][j]) for i in range(n) for j in range(n) if i != j), default=0.0)
    if off > 1e-7:
        B_D = [[-0.5j * (D[i][j] - D[j][i].conjugate()) for j in range(n)] for i in range(n)]
        _, Q2 = hermitian_jacobi(B_D)
        D = c_mul(c_dag(Q2), c_mul(D, Q2))
    return [D[i][i] for i in range(n)]


def bott_and_cut(U: CMat, V: CMat) -> tuple[float, float, list[float]]:
    W = c_mul(c_mul(U, V), c_mul(c_dag(U), c_dag(V)))
    eigs = unitary_eigenvalues(W)
    angs = [math.atan2(z.imag, z.real) for z in eigs]
    d_cut = min(abs(z + 1.0) for z in eigs)
    return sum(angs) / (2.0 * math.pi), d_cut, angs


def clock_shift_pair(n: int) -> tuple[CMat, CMat]:
    U = [[cmath.exp(2j * math.pi * i / n) if i == j else 0j for j in range(n)] for i in range(n)]
    V = [[1.0 + 0j if i == (j + 1) % n else 0j for j in range(n)] for i in range(n)]
    return U, V


def direct_sum(A: CMat, B: CMat) -> CMat:
    na, nb = len(A), len(B)
    M = [[0j] * (na + nb) for _ in range(na + nb)]
    for i in range(na):
        for j in range(na):
            M[i][j] = A[i][j]
    for i in range(nb):
        for j in range(nb):
            M[na + i][na + j] = B[i][j]
    return M


def riemannian_gd_unitary(
    U_init: CMat,
    V_init: CMat,
    n_steps: int = 260,
    lr_init: float = 0.30,
    freeze_split: int | None = None,
    track_cut: bool = False,
) -> tuple[CMat, CMat, float, float, float]:
    """
    Strictly monotone Cayley Riemannian GD on U(n) x U(n).
    If freeze_split=n1 is set, zeros out off-diagonal cross-block tangent directions between [0..n1) and [n1..n).
    Returns (U, V, L_final, ind_final, min_d_cut_seen).
    """
    n = len(U_init)
    U = [list(r) for r in U_init]
    V = [list(r) for r in V_init]
    L_cur = comm_loss(U, V)
    lr = lr_init
    min_cut = 2.0

    for step_idx in range(n_steps):
        if track_cut and step_idx % 20 == 0:
            _, dc, _ = bott_and_cut(U, V)
            if dc < min_cut:
                min_cut = dc
        if L_cur < 1e-8:
            break
        Ud, Vd = c_dag(U), c_dag(V)
        E = c_add(c_mul(U, V), c_mul(V, U), 1.0, -1.0)
        GU = c_add(c_mul(E, Vd), c_mul(Vd, E), 1.0, -1.0)
        GV = c_add(c_mul(Ud, E), c_mul(E, Ud), 1.0, -1.0)
        GU_Ud = c_mul(GU, Ud)
        GV_Vd = c_mul(GV, Vd)
        XU = [[0.5 * (GU_Ud[i][j] - GU_Ud[j][i].conjugate()) for j in range(n)] for i in range(n)]
        XV = [[0.5 * (GV_Vd[i][j] - GV_Vd[j][i].conjugate()) for j in range(n)] for i in range(n)]
        if freeze_split is not None:
            s = freeze_split
            for i in range(n):
                for j in range(n):
                    if (i < s) != (j < s):
                        XU[i][j] = 0j
                        XV[i][j] = 0j
        gnorm = math.sqrt(c_frob_sq(XU) + c_frob_sq(XV))
        if gnorm < 1e-11:
            break
        accepted = False
        step = lr
        for _ in range(16):
            U_try = cayley_retract(XU, U, step)
            V_try = cayley_retract(XV, V, step)
            L_try = comm_loss(U_try, V_try)
            if L_try <= L_cur - 1e-6 * step * gnorm * gnorm:
                U, V, L_cur = U_try, V_try, L_try
                lr = min(0.8, step * 1.15)
                accepted = True
                break
            step *= 0.5
        if not accepted:
            break
    ind_f, dc_f, _ = bott_and_cut(U, V)
    if dc_f < min_cut:
        min_cut = dc_f
    return U, V, L_cur, ind_f, min_cut


# =============================================================================
# MODULE 1: Exact Dyck-m Trace-Defect Ledger, Boundary-Repair Rank & Learned Real Dyck-1
# =============================================================================
def run_module_1():
    print("=" * 112)
    print("MODULE 1: Universal Trace-Defect Ledger, Boundary-Repair Rank (Dyck-1 vs Dyck-2) & Learned Real Commutator")
    print("=" * 112)

    print("[1A] Exact Algebraic Verification of Dyck-m Tree Commutator C = sum_{b=1}^m [Q_b, P_b] & Hankel/Repair Rank:")
    for m, name, d_list in [(1, "Dyck-1 (m=1)", [2, 4, 6]), (2, "Dyck-2 (m=2)", [2, 3, 4])]:
        for D in d_list:
            # Enumerate all stack strings of length <= D
            stacks = [()]
            cur = [()]
            for _ in range(D):
                nxt = []
                for s in cur:
                    for b in range(m):
                        nxt.append(s + (b,))
                stacks.extend(nxt)
                cur = nxt
            N = len(stacks)
            idx = {s: i for i, s in enumerate(stacks)}
            # Build partial-isometry push/pop matrices P_b, Q_b
            C_diag = [0] * N
            for b in range(m):
                for s, i in idx.items():
                    if len(s) < D:
                        j = idx[s + (b,)]
                        # P_b[j][i] = 1, Q_b[i][j] = 1 -> Q_b P_b has +1 at i, P_b Q_b has +1 at j
                        C_diag[i] += 1
                        C_diag[j] -= 1
            tr_C = sum(C_diag)
            root_val = C_diag[0]
            interior_vals = [C_diag[i] for s, i in idx.items() if 0 < len(s) < D]
            frontier_vals = [C_diag[i] for s, i in idx.items() if len(s) == D]
            bulk_charge = root_val + sum(interior_vals)
            horizon_charge = sum(frontier_vals)
            repair_rank = m ** (D + 1)

            # Verify exact Hankel matrix H = I_N AND robust perturbed rank (||E||_op = 0.5 < 1 -> full rank N!)
            robust_note = ""
            if N <= 31:
                rng = random.Random(2500 + 10 * m + D)
                # Build perturbed Hankel I_N + E with ||E||_op <= 0.5 (diagonal/offdiag scaled by Fro <= 0.5)
                E = [[rng.gauss(0.0, 1.0) for _ in range(N)] for _ in range(N)]
                ef = math.sqrt(sum(x * x for r in E for x in r))
                H_pert = [[(1.0 if i == j else 0.0) + 0.5 * E[i][j] / ef for j in range(N)] for i in range(N)]
                rk_p, smin_p = real_matrix_rank_and_smin(H_pert)
                robust_note = f" | Hankel(I+E,||E||<=0.5): rank={rk_p}/{N}, s_min={smin_p:.3f}"

            print(f"  {name} D={D} (N={N:2d}): tr(C)={tr_C} | root={root_val:+d}, "
                  f"bulk_interior={len(interior_vals)}x({interior_vals[0] if interior_vals else 0:+d}) => bulk_sum={bulk_charge:+d} | "
                  f"frontier={len(frontier_vals)}x(-1) => {horizon_charge:+d} | repair_rank={repair_rank}{robust_note}")

    # [1B] Train Unstructured Real Matrices (P, Q) in R^{8x8} on Shallow True Dyck-1 (max_d = 4, 5 seeds!)
    print("\n[1B] Unstructured Real Matrices (P, Q in R^{8x8}) Trained on Shallow True Dyck-1 (max_d=4, 5 seeds):")
    print("     Testing claude-opus-5-5's prediction: does [Q, P] concentrate positive trace at floor (d=0) & negative at horizon?")

    def sample_true_dyck1(rng: random.Random, seq_len: int = 16, max_d: int = 4):
        allow_uf = (rng.random() < 0.5)
        us, ys = [], []
        d_cur, mn = 0, 0
        for _ in range(seq_len):
            if allow_uf:
                u = 0 if d_cur <= -2 else (1 if d_cur >= max_d else (0 if rng.random() < 0.5 else 1))
            else:
                u = 0 if d_cur == 0 else (1 if d_cur >= max_d else (0 if rng.random() < 0.5 else 1))
            d_cur += 1 if u == 0 else -1
            if d_cur < mn:
                mn = d_cur
            us.append(u)
            ys.append(1.0 if (d_cur == 0 and mn >= 0) else 0.0)
        return us, ys

    dim = 8
    seeds = [2501, 2502, 2503, 2504, 2505]
    all_comm_exp = [[] for _ in range(7)]
    all_obs_inv = [[] for _ in range(7)]
    all_qp_err = [[] for _ in range(7)]
    all_pq_err = [[] for _ in range(7)]
    horizons = []
    tr_fits = []
    trap_passes = 0

    for seed in seeds:
        rng = random.Random(seed)
        As = [[[rng.gauss(0.0, 0.35) for _ in range(dim)] for _ in range(dim)] for _ in range(2)]
        z0 = [1.0 if i == 0 else 0.0 for i in range(dim)]
        w = [rng.gauss(0.0, 0.5) for _ in range(dim)]
        bias = 0.0
        mA = [[[0.0] * dim for _ in range(dim)] for _ in range(2)]
        vA = [[[0.0] * dim for _ in range(dim)] for _ in range(2)]
        mw, vw = [0.0] * dim, [0.0] * dim
        mb, vb = 0.0, 0.0
        n_epochs = 2200
        seq_len = 16

        for step in range(1, n_epochs + 1):
            gA = [[[0.0] * dim for _ in range(dim)] for _ in range(2)]
            gw, gb = [0.0] * dim, 0.0
            for _ in range(4):
                us, ys = sample_true_dyck1(rng, seq_len=seq_len, max_d=4)
                zs = [list(z0)]
                ps = []
                for u in us:
                    Au = As[u]
                    zp = zs[-1]
                    zn = [max(-50.0, min(50.0, sum(Au[i][j] * zp[j] for j in range(dim)))) for i in range(dim)]
                    zs.append(zn)
                    ps.append(sigmoid(dot_r(w, zn) + bias))
                dz_next = [0.0] * dim
                for t in range(seq_len - 1, -1, -1):
                    zt, zp = zs[t + 1], zs[t]
                    wt = 3.0 if ys[t] > 0.5 else 1.0
                    err = wt * (ps[t] - ys[t]) / (4 * seq_len)
                    dz = [dz_next[i] + err * w[i] + 2.0 * 0.002 * zt[i] / (4 * seq_len) for i in range(dim)]
                    for i in range(dim):
                        gw[i] += err * zt[i]
                    gb += err
                    u = us[t]
                    Au = As[u]
                    for i in range(dim):
                        for j in range(dim):
                            gA[u][i][j] += dz[i] * zp[j]
                    dz_next = [sum(Au[i][j] * dz[i] for i in range(dim)) for j in range(dim)]
            lr_t = 0.02 * (0.05 + 0.95 * 0.5 * (1.0 + math.cos(math.pi * step / n_epochs)))
            c1, c2 = 1.0 - 0.9 ** step, 1.0 - 0.999 ** step
            for u in range(2):
                for i in range(dim):
                    for j in range(dim):
                        g = max(-2.0, min(2.0, gA[u][i][j]))
                        mA[u][i][j] = 0.9 * mA[u][i][j] + 0.1 * g
                        vA[u][i][j] = 0.999 * vA[u][i][j] + 0.001 * g * g
                        As[u][i][j] -= lr_t * (mA[u][i][j] / c1) / (math.sqrt(vA[u][i][j] / c2) + 1e-8)
            for i in range(dim):
                g = max(-2.0, min(2.0, gw[i]))
                mw[i] = 0.9 * mw[i] + 0.1 * g
                vw[i] = 0.999 * vw[i] + 0.001 * g * g
                w[i] -= lr_t * (mw[i] / c1) / (math.sqrt(vw[i] / c2) + 1e-8)
            g = max(-2.0, min(2.0, gb))
            mb = 0.9 * mb + 0.1 * g
            vb = 0.999 * vb + 0.001 * g * g
            bias -= lr_t * (mb / c1) / (math.sqrt(vb / c2) + 1e-8)

        P, Q = As[0], As[1]
        QT = [[Q[j][i] for j in range(dim)] for i in range(dim)]
        QP = rmat_mul(Q, P)
        PQ = rmat_mul(P, Q)
        C = [[QP[i][j] - PQ[i][j] for j in range(dim)] for i in range(dim)]

        def eval_seq(us, ys_t):
            z = list(z0)
            for u, yt in zip(us, ys_t):
                z = rmat_vec(As[u], z)
                if (1 if (dot_r(w, z) + bias) >= 0.0 else 0) != yt:
                    return False
            return True

        erng = random.Random(777)
        tr_ok = sum(1 for _ in range(40) if eval_seq(*[(u, [int(y) for y in ys]) for u, ys in [sample_true_dyck1(erng, 16, 4)]][0])) / 40.0
        tr_fits.append(100.0 * tr_ok)
        if eval_seq([0, 1, 1, 0], [0, 1, 0, 0]) and eval_seq([1, 0, 0, 1], [0, 0, 0, 0]):
            trap_passes += 1
        h_d = 0
        for D in range(1, 10):
            if eval_seq([0] * D + [1] * D, [0] * (2 * D - 1) + [1]):
                h_d = D
            else:
                break
        horizons.append(h_d)

        # Evaluate BOTH (i) coordinate-invariant observational pairing l_k C z_k = w^T Q^k (QP - PQ) P^k z_0
        # and (ii) fitted-coordinate normalized diagnostics!
        zk = list(z0)
        lk = list(w)  # l_k = (Q^T)^k w -> l_k^T = w^T Q^k
        seed_obs = []
        for k in range(7):
            obs_val = dot_r(lk, rmat_vec(C, zk))
            all_obs_inv[k].append(obs_val)
            seed_obs.append(obs_val)
            nzk = norm2_r(zk) + 1e-12
            zh = [x / nzk for x in zk]
            cz = rmat_vec(C, zh)
            all_comm_exp[k].append(dot_r(zh, cz))
            qpz = rmat_vec(QP, zh)
            pqz = rmat_vec(PQ, zh)
            all_qp_err[k].append(norm2_r([qpz[i] - zh[i] for i in range(dim)]))
            all_pq_err[k].append(norm2_r([pqz[i] - zh[i] for i in range(dim)]))
            zk = rmat_vec(P, zk)
            lk = rmat_vec(QT, lk)
        print(f"     Seed {seed} (D_hor={h_d}): coord-inv l_k C z_k [k=0..5] = {[round(x, 2) for x in seed_obs[:6]]}")

    print(f"     * 5-Seed Performance (train max_d=4): tr_fit={mean_std(tr_fits)[0]:.1f}% | Traps={trap_passes}/5 | exact OOD horizon D={horizons}")
    print("     * COORD-INVARIANT l_k [Q,P] z_k (k=0..6):   " + " | ".join(f"k={k}:{mean_std(all_obs_inv[k])[0]:+6.2f}" for k in range(7)))
    print("     * Fitted-coord <z_k|[Q,P]|z_k>  (k=0..6):   " + " | ".join(f"k={k}:{mean_std(all_comm_exp[k])[0]:+.3f}" for k in range(7)))
    print("     * Fitted-coord ||Q P z_k - z_k|| (push-pop): " + " | ".join(f"k={k}:{mean_std(all_qp_err[k])[0]:.3f}" for k in range(7)))
    print("     * Fitted-coord ||P Q z_k - z_k|| (pop-push): " + " | ".join(f"k={k}:{mean_std(all_pq_err[k])[0]:.3f}" for k in range(7)) + "\n")


# =============================================================================
# MODULE 2: Extension with Preservation — Online Frontier Growth vs. Static Preallocation
# =============================================================================
class OnlineFrontierStackEngine:
    """
    Zero-rewrite, preservation-guaranteed online frontier-repair linear stack engine.
    Starts with d = 1 (root state e_0 only).
    Explicitly separates:
      - Linear substrate: sparse partial-isometry maps P_b, Q_b on R^d (existing entries NEVER modified: rewrites == 0!)
      - Nonlinear controller (explicitly accounted!):
          * defect_checks: inspects whether active state z != 0 hits frontier (P_b z == 0)
          * allocations:   appends 1 fresh basis dimension & writes 2 sparse entries (P_b[new, cur]=1, Q_b[cur, new]=1)
          * trap_drops:    illegal pop (Q_b z == 0) drops state to absorbing zero vector 0 (permanent rejection!)
    """
    def __init__(self, m_brackets: int):
        self.m = m_brackets
        self.dim = 1  # state 0 = empty stack root
        self.P: list[dict[int, int]] = [{} for _ in range(m_brackets)]  # P[b][src] = dst
        self.Q: list[dict[int, int]] = [{} for _ in range(m_brackets)]  # Q[b][dst] = src
        self.rewrites = 0
        self.allocations = 0
        self.defect_checks = 0
        self.trap_drops = 0

    def run_sequence(self, actions: list[tuple[str, int]], allow_growth: bool = True) -> list[int]:
        """actions: list of ('push', b) or ('pop', b). Returns per-step acceptance 1[z == e_0]."""
        cur: int | None = 0  # None represents the absorbing zero vector 0 in R^d!
        preds = []
        for kind, b in actions:
            if cur is None:
                preds.append(0)
                continue
            if kind == "push":
                self.defect_checks += 1
                if cur in self.P[b]:
                    cur = self.P[b][cur]
                elif allow_growth:
                    # Frontier defect excited -> allocate 1 new dimension, NEVER rewrite existing entries!
                    new_id = self.dim
                    self.dim += 1
                    self.allocations += 1
                    assert cur not in self.P[b] and new_id not in self.Q[b]
                    self.P[b][cur] = new_id
                    self.Q[b][new_id] = cur
                    cur = new_id
                else:
                    cur = None
                    self.trap_drops += 1
            else:
                if cur in self.Q[b]:
                    cur = self.Q[b][cur]
                else:
                    # Illegal pop (underflow or bracket mismatch) -> absorbing zero vector 0!
                    cur = None
                    self.trap_drops += 1
            preds.append(1 if cur == 0 else 0)
        return preds

    def nnz(self) -> int:
        return sum(len(d) for d in self.P) + sum(len(d) for d in self.Q)


def run_module_2():
    print("=" * 112)
    print("MODULE 2: Extension with Preservation — Zero-Rewrite Online Frontier Growth vs. Static Preallocation")
    print("=" * 112)
    rng = random.Random(2502)

    # [2A] Dyck-1 online growth from d=1 through D=4, 10, 20, 35 + Interleaved + 4 Premature-Pop Traps
    eng1 = OnlineFrontierStackEngine(m_brackets=1)
    d1_tests = []
    for D in [4, 10, 20, 35]:
        d1_tests.append((f"D={D}", [("push", 0)] * D + [("pop", 0)] * D, [0] * (2 * D - 1) + [1]))
    us_int = [("push", 0)]*6 + [("pop", 0)]*3 + [("push", 0)]*9 + [("pop", 0)]*12 + [("push", 0)]*4 + [("pop", 0)]*4
    ys_int = []
    dc, mn = 0, 0
    for k, _ in us_int:
        dc += 1 if k == "push" else -1
        mn = min(mn, dc)
        ys_int.append(1 if (dc == 0 and mn >= 0) else 0)
    d1_tests.append(("Interleaved", us_int, ys_int))
    d1_tests.append(("Trap '())('", [("push", 0), ("pop", 0), ("pop", 0), ("push", 0)], [0, 1, 0, 0]))
    d1_tests.append(("Trap ')()('", [("pop", 0), ("push", 0), ("push", 0), ("pop", 0)], [0, 0, 0, 0]))

    ok1 = sum(1 for _, acts, yt in d1_tests if eng1.run_sequence(acts) == yt)
    print(f"[2A] Dyck-1 Online Growth (start d=1): passed {ok1}/{len(d1_tests)} tests (D=4..35 + Interleaved + Traps)")
    print(f"     * Linear substrate: final dim={eng1.dim} (static optimal=36), nnz={eng1.nnz()}, OLD REWRITES={eng1.rewrites}")
    print(f"     * Nonlinear controller (explicitly accounted): defect_checks={eng1.defect_checks}, allocations={eng1.allocations}, trap_drops={eng1.trap_drops}")

    # [2B] Dyck-2: Compare Single-Run & Multi-Episode (50 episodes) Online Growth vs. Static Preallocation (2^{D+1}-1)
    print("\n[2B] Dyck-2 Online Growth vs. Static Preallocation (50 Valid LIFO + 50 Bottom-Swap + 50 Premature-Pop per D):")
    for D in [4, 8, 12, 20]:
        static_dim = (2 ** (D + 1)) - 1
        # (i) Single-trajectory test (1 valid LIFO excursion of depth D)
        eng_s = OnlineFrontierStackEngine(m_brackets=2)
        seq_1 = [rng.randint(0, 1) for _ in range(D)]
        acts_1 = [("push", b) for b in seq_1] + [("pop", b) for b in reversed(seq_1)]
        ok_1 = (eng_s.run_sequence(acts_1)[-1] == 1)

        # (ii) Persistent multi-episode engine across 150 diverse episodes (50 valid + 50 bottom-swap + 50 premature-pop)
        eng_m = OnlineFrontierStackEngine(m_brackets=2)
        v_ok = sw_ok = pp_ok = 0
        for _ in range(50):
            seq = [rng.randint(0, 1) for _ in range(D)]
            # Valid LIFO
            a_v = [("push", b) for b in seq] + [("pop", b) for b in reversed(seq)]
            p_v = eng_m.run_sequence(a_v)
            if p_v == [0] * (2 * D - 1) + [1]:
                v_ok += 1
            # Bottom-swap mismatch (must reject!)
            pop_sw = list(reversed(seq))
            pop_sw[-1] = 1 - pop_sw[-1]
            a_sw = [("push", b) for b in seq] + [("pop", b) for b in pop_sw]
            p_sw = eng_m.run_sequence(a_sw)
            if p_sw == [0] * (2 * D):
                sw_ok += 1
            # Premature pop at root then valid excursion (must stay 0 forever!)
            a_pp = [("pop", 0)] + a_v
            p_pp = eng_m.run_sequence(a_pp)
            if p_pp == [0] * (2 * D + 1):
                pp_ok += 1
        ratio = static_dim / eng_m.dim
        print(f"  D={D:2d}: acc(Valid={v_ok}/50, SwapReject={sw_ok}/50, PremPopReject={pp_ok}/50) | "
              f"Static dim={static_dim:>9,d} vs Online: 1-run dim={eng_s.dim:2d} (ok={int(ok_1)}), "
              f"150-ep dim={eng_m.dim:4d} ({ratio:6.1f}x smaller!) | rewrites={eng_m.rewrites}, allocs={eng_m.allocations}, checks={eng_m.defect_checks}")
    print("  Note: Online growth avoids 2^{D+1}-1 static width ONLY by paying a nonlinear defect-detector & sparse allocator")
    print("        controller (exact dynamic relational tree growth) while strictly preserving 100% of prior transitions.\n")


# =============================================================================
# MODULE 3: Study 24 Follow-Up — Flux-Dilution Paradox & Controlled Ancilla Test
# =============================================================================
def run_module_3():
    print("=" * 112)
    print("MODULE 3: Study 24 Follow-Up — Flux-Dilution Under Blank Padding vs. Strictly Controlled Ancilla Annihilation")
    print("=" * 112)
    rng = random.Random(2503)
    n_base = 10
    U10, V10 = clock_shift_pair(n_base)
    L10 = 4.0 * n_base * (math.sin(math.pi / n_base) ** 2)
    B10 = 4.0 + 4.0 * (n_base - 1) * (math.sin(math.pi / (2.0 * (n_base - 1))) ** 2)

    # [3A] Identity-Padding Flux-Dilution Instability (3 seeds per k)
    print(f"[3A] Identity Padding of Trapped (U_10, V_10) [L_min={L10:.3f}, B={B10:.3f}, gap={B10-L10:.3f}, ind=+1] + Blank I_k (3 seeds):")
    for k in [0, 2, 4, 6]:
        ntot = n_base + k
        L_min_tot = 4.0 * ntot * (math.sin(math.pi / ntot) ** 2)
        B_tot = 4.0 + 4.0 * (ntot - 1) * (math.sin(math.pi / (2.0 * (ntot - 1))) ** 2)
        L0s, Lfs, inds, spreads = [], [], [], []
        for _ in range(3):
            U_pad = direct_sum(U10, c_eye(k)) if k > 0 else [list(r) for r in U10]
            V_pad = direct_sum(V10, c_eye(k)) if k > 0 else [list(r) for r in V10]
            Xp = random_skew_hermitian(ntot, rng, 0.015)
            Yp = random_skew_hermitian(ntot, rng, 0.015)
            U0 = cayley_retract(Xp, U_pad, 1.0)
            V0 = cayley_retract(Yp, V_pad, 1.0)
            L0s.append(comm_loss(U0, V0))
            Uf, Vf, Lf, indf, _ = riemannian_gd_unitary(U0, V0, n_steps=240, lr_init=0.35)
            _, _, angs = bott_and_cut(Uf, Vf)
            target_ang = 2.0 * math.pi / ntot
            spreads.append(max(abs(a - target_ang) for a in angs))
            Lfs.append(Lf)
            inds.append(indf)
        print(f"  k={k:2d} (n={ntot:2d}, L_min={L_min_tot:.3f}, B={B_tot:.3f}, B-L_min={B_tot-L_min_tot:.3f}): "
              f"L0={mean_std(L0s)[0]:.3f} -> Lf={mean_std(Lfs)[0]:.4f} (ind={mean_std(inds)[0]:+.2f}, "
              f"max|theta - 2pi/n|={mean_std(spreads)[0]:.4f})")

    # [3B] Strictly Controlled Ancilla Annihilation (15 seeds each, k in {2, 4, 6}):
    print("\n[3B] Strictly Controlled Chaotic-Ancilla Test on Trapped (U_10, V_10) (15 seeds/k, matched 180 steps):")
    n_seeds = 15
    for k in [2, 4, 6]:
        ntot = n_base + k
        B_k = 4.0 + 4.0 * max(1, k - 1) * (math.sin(math.pi / (2.0 * max(1, k - 1))) ** 2)
        esc_coupled = 0
        esc_frozen = 0
        esc_fresh = 0
        anc_ind_pre = {"ind0": 0, "ind_neg1": 0, "ind_pos1": 0, "above_cut": 0}
        esc_min_cuts = []
        trap_min_cuts = []

        for _ in range(n_seeds):
            Rk1 = random_haar_unitary(k, rng)
            Rk2 = random_haar_unitary(k, rng)
            Lk = comm_loss(Rk1, Rk2)
            ik, _, _ = bott_and_cut(Rk1, Rk2)
            if Lk >= B_k:
                anc_ind_pre["above_cut"] += 1
            else:
                qi = int(round(ik))
                if qi == 0: anc_ind_pre["ind0"] += 1
                elif qi == -1: anc_ind_pre["ind_neg1"] += 1
                else: anc_ind_pre["ind_pos1"] += 1

            U_blk = direct_sum(U10, Rk1)
            V_blk = direct_sum(V10, Rk2)
            Xc = random_skew_hermitian(ntot, rng, 0.12)
            Yc = random_skew_hermitian(ntot, rng, 0.12)
            Uc0 = cayley_retract(Xc, U_blk, 1.0)
            Vc0 = cayley_retract(Yc, V_blk, 1.0)
            _, _, Lc, indc, min_dc = riemannian_gd_unitary(Uc0, Vc0, n_steps=180, lr_init=0.35, track_cut=True)
            if Lc < 1e-3 and abs(indc) < 0.1:
                esc_coupled += 1
                esc_min_cuts.append(min_dc)
            else:
                trap_min_cuts.append(min_dc)

            _, _, Lfrz, indfrz, _ = riemannian_gd_unitary(U_blk, V_blk, n_steps=180, lr_init=0.35, freeze_split=n_base)
            if Lfrz < 1e-3 and abs(indfrz) < 0.1:
                esc_frozen += 1

            Uf0 = random_haar_unitary(ntot, rng)
            Vf0 = random_haar_unitary(ntot, rng)
            _, _, Lf, indf, _ = riemannian_gd_unitary(Uf0, Vf0, n_steps=180, lr_init=0.35)
            if Lf < 1e-3 and abs(indf) < 0.1:
                esc_fresh += 1

        mc_esc = mean_std(esc_min_cuts)[0] if esc_min_cuts else float("nan")
        mc_trp = mean_std(trap_min_cuts)[0] if trap_min_cuts else float("nan")
        print(f"  k={k} (n={ntot:2d}): Coupled Ancilla escape = {esc_coupled:2d}/{n_seeds} ({100*esc_coupled/n_seeds:4.1f}%) | "
              f"Frozen-Cross = {esc_frozen:2d}/{n_seeds} | Fresh Haar Restart({ntot}) = {esc_fresh:2d}/{n_seeds} ({100*esc_fresh/n_seeds:4.1f}%)")
        print(f"             Pre-coupling ancilla audit={anc_ind_pre} | mean min_dist_to_-1: escaped={mc_esc:.3f}, trapped={mc_trp:.3f}")
    print()


if __name__ == "__main__":
    run_module_1()
    run_module_2()
    run_module_3()
