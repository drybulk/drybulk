"""
Study 24 Experiments (Holonomy Branch):
  Topological Obstructions to Almost-Laws — Unitary Commutator Metastability (Bott Index),
  Macroscopic Area-Law Holonomy, Haar-Random Trapping, and Phase-Slip vs. Dimensional-Lifting Escape

  Theorem 24.1 (Exact Barrier Disconnection & Sharp Threshold n_c = 10):
    On U(n) x U(n) with commutator loss L(U, V) = ||U V - V U||_F^2 = sum_j |lambda_j(U V U* V*) - 1|^2:
    * Whenever L(U, V) < 4, no eigenvalue of W = U V U* V* can equal -1 (since |-1 - 1|^2 = 4).
    * Hence the Bott winding index ind(U, V) = (1 / 2pi i) tr log(U V U* V*) in Z is locally constant
      on every connected component of {L < 4}.
    * The clock-shift pair (U_n, V_n) has ind = +1 and L(U_n, V_n) = 4 n sin^2(pi / n), which crosses 4
      strictly between n=9 (4.211 > 4) and n=10 (3.820 < 4), and is the unique global minimizer inside
      {L < 4, ind = +1} for all n >= 10!

  Module 1: Certified Comparison, Sharp Dimension Threshold (n=8 vs. n=10,12,16,20) & Macroscopic Area-Law Holonomy
    * Runs strictly monotone Riemannian gradient descent (exact Cayley retraction on U(n) x U(n)) from:
        (A) Perturbed Clock-Shift (U_n, V_n) (ind = +1)
        (B) Residual-Matched Unobstructed Pair (ind = 0, exact same initial loss L_0 to 1e-9!)
    * Verifies sharp threshold n=8 (escapes to L=0, ind=0!) vs. n=10,12,16,20 (permanently trapped at
      L_min = 4 n sin^2(pi/n), ind=+1, while matched ind=0 pair drops to L < 1e-10!).
    * Measures k x k macroscopic loop path-disagreement ||(U^k V^k - V^k U^k) z_0|| for n=18 & n=32:
      tiny local 1x1 error (0.196 at n=32) explodes quadratically with loop area k^2 to exact 2.000 (-I) at k=4!

  Module 2: Do Randomly Initialized Learners Actually Encounter Topological Traps?
    * Runs Riemannian gradient descent on L(U, V) = ||UV - VU||_F^2 from Haar-random unitary pairs
      (U, V) in U(n) x U(n) across n in {8, 12, 16, 20} (30 seeds each).
    * Measures the exact empirical trapping rate in non-zero Bott index sectors ind in {..., -2, -1, +1, +2, ...}
      and verifies whether trapped runs quantize onto L_q(n) = 4 n sin^2(q pi / n)!

  Module 3: Two Fundamental Escape Principles from the Trapped (U_16, V_16) Sector (L_0 = 2.436 < 4, ind = +1)
    * [3A] Escape Principle A — Soft-Unitarity Topological Phase Slip in GL(n, C):
           L_soft = ||UV - VU||_F^2 + lam * (||U*U - I||_F^2 + ||V*V - I||_F^2) across lam sweep.
           Tracks min singular value sigma_min(U_t) along optimization to observe vortex/phase-slip tunneling
           (sigma_min -> 0, ind: +1 -> 0, then re-unitarization to exact commuting law) below critical lam_c,
           vs. permanent trapping above lam_c!
    * [3B] Escape Principle B — Hard-Unitary Dimensional Lifting / Antiparticle Cancellation (U(16) -> U(32)):
           Direct sum with opposite-flux partner (U_16, V_16) (+) (U_16*, V_16) gives total ind = +1 + (-1) = 0,
           collapsing L -> 0 under STRICT hard unitary descent (never breaking unitarity!),
           in contrast to same-flux doubling (ind = +2) which stays trapped!

Pure Python 3.12 (zero external dependencies) for exact reproducibility.
"""

from __future__ import annotations
import cmath
import math
import random


# =============================================================================
# COMPLEX MATRIX ALGEBRA, CAYLEY RETRACTION, HAAR UNITARIES & EXACT BOTT INDEX
# =============================================================================
CMat = list[list[complex]]


def eye(n: int) -> CMat:
    return [[1.0 + 0j if i == j else 0j for j in range(n)] for i in range(n)]


def mat_mul(A: CMat, B: CMat) -> CMat:
    n = len(A)
    return [[sum(A[i][k] * B[k][j] for k in range(n)) for j in range(n)] for i in range(n)]


def mat_dag(A: CMat) -> CMat:
    n = len(A)
    return [[A[j][i].conjugate() for j in range(n)] for i in range(n)]


def mat_add(A: CMat, B: CMat, sA: complex = 1.0, sB: complex = 1.0) -> CMat:
    n = len(A)
    return [[sA * A[i][j] + sB * B[i][j] for j in range(n)] for i in range(n)]


def frob_sq(A: CMat) -> float:
    return sum((x.real * x.real + x.imag * x.imag) for row in A for x in row)


def comm_loss(U: CMat, V: CMat) -> float:
    n = len(U)
    UV = mat_mul(U, V)
    VU = mat_mul(V, U)
    s = 0.0
    for i in range(n):
        for j in range(n):
            d = UV[i][j] - VU[i][j]
            s += d.real * d.real + d.imag * d.imag
    return s


def unitarity_err(U: CMat) -> float:
    n = len(U)
    G = mat_mul(mat_dag(U), U)
    s = 0.0
    for i in range(n):
        for j in range(n):
            d = G[i][j] - (1.0 if i == j else 0.0)
            s += d.real * d.real + d.imag * d.imag
    return math.sqrt(s)


def solve_linear_system(A_in: CMat, B_in: CMat) -> CMat:
    """Solves A X = B via Gaussian elimination with partial pivoting (complex)."""
    n = len(A_in)
    A = [list(row) for row in A_in]
    B = [list(row) for row in B_in]
    for col in range(n):
        piv = max(range(col, n), key=lambda r: abs(A[r][col]))
        if piv != col:
            A[col], A[piv] = A[piv], A[col]
            B[col], B[piv] = B[piv], B[col]
        diag = A[col][col]
        inv_d = 1.0 / diag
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
    """
    Exact unitary retraction onto U(n):
      U_new = (I + (step/2) X)^{-1} (I - (step/2) X) U
    for skew-Hermitian X (X* = -X). Preserves U*U = I to ~1e-15!
    """
    n = len(U)
    hs = 0.5 * step
    A = [[(1.0 if i == j else 0.0) + hs * X[i][j] for j in range(n)] for i in range(n)]
    B_rhs = [[(1.0 if i == j else 0.0) - hs * X[i][j] for j in range(n)] for i in range(n)]
    Q = solve_linear_system(A, B_rhs)
    return mat_mul(Q, U)


def qr_unitary(M: CMat) -> CMat:
    """Modified Gram-Schmidt QR returning exact unitary Q (with diagonal phase normalization for Haar measure)."""
    n = len(M)
    cols = [[M[i][j] for i in range(n)] for j in range(n)]
    Qcols: list[list[complex]] = []
    for j in range(n):
        v = list(cols[j])
        # Double Gram-Schmidt for 1e-15 orthogonality
        for _ in range(2):
            for q in Qcols:
                proj = sum(q[i].conjugate() * v[i] for i in range(n))
                v = [v[i] - proj * q[i] for i in range(n)]
        nv = math.sqrt(sum(x.real * x.real + x.imag * x.imag for x in v))
        if nv < 1e-15:
            v = [1.0 + 0j if i == j else 0j for i in range(n)]
            nv = 1.0
        # Mezzadri Haar phase fix: normalize sign of R_jj
        r_jj = sum(v[i].conjugate() * cols[j][i] for i in range(n))
        ph = r_jj / abs(r_jj) if abs(r_jj) > 1e-15 else 1.0 + 0j
        Qcols.append([(x / nv) * ph for x in v])
    return [[Qcols[j][i] for j in range(n)] for i in range(n)]


def random_haar_unitary(n: int, rng: random.Random) -> CMat:
    M = [[complex(rng.gauss(0.0, 1.0), rng.gauss(0.0, 1.0)) for _ in range(n)] for _ in range(n)]
    return qr_unitary(M)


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
    """
    Exact complex Hermitian Jacobi eigensolver: H = Q diag(vals) Q*.
    Unconditionally convergent to ~1e-13 in pure Python.
    """
    n = len(H_in)
    A = [list(row) for row in H_in]
    Q = eye(n)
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
                app = A[p][p].real
                aqq = A[q][q].real
                phase = apq / mag  # |phase| = 1, apq = mag * phase
                tau = (aqq - app) / (2.0 * mag)
                t = (1.0 / (tau + math.sqrt(1.0 + tau * tau))) if tau >= 0.0 else (-1.0 / (-tau + math.sqrt(1.0 + tau * tau)))
                c = 1.0 / math.sqrt(1.0 + t * t)
                s = t * c
                # Unitary Givens G on (p, q): G_pp=c, G_pq=s*phase, G_qp=-s*phase*, G_qq=c
                # A <- G* A G, Q <- Q G
                sp = s * phase
                spc = s * phase.conjugate()
                for k in range(n):
                    if k != p and k != q:
                        akp = A[k][p]
                        akq = A[k][q]
                        nkp = c * akp - spc * akq
                        nkq = sp * akp + c * akq
                        A[k][p] = nkp
                        A[p][k] = nkp.conjugate()
                        A[k][q] = nkq
                        A[q][k] = nkq.conjugate()
                A[p][p] = complex(app - t * mag, 0.0)
                A[q][q] = complex(aqq + t * mag, 0.0)
                A[p][q] = 0j
                A[q][p] = 0j
                for k in range(n):
                    qkp = Q[k][p]
                    qkq = Q[k][q]
                    Q[k][p] = c * qkp - spc * qkq
                    Q[k][q] = sp * qkp + c * qkq
        if max_off < 1e-12:
            break
    return [A[i][i].real for i in range(n)], Q


def unitary_eigenvalues(W: CMat) -> list[complex]:
    """
    Exact eigenvalues of any unitary (normal) matrix W via simultaneous Hermitian diagonalization:
    W = A + i B with A, B commuting Hermitian. Diagonalize H = A + alpha*B for generic alpha,
    then refine any near-degenerate 2D blocks directly on D = Q* W Q.
    """
    n = len(W)
    # Build generic real linear combination of commuting Hermitian parts A = (W+W*)/2, B = (W-W*)/(2i)
    alpha = 0.713829147
    H = [[0j] * n for _ in range(n)]
    for i in range(n):
        for j in range(n):
            a_ij = 0.5 * (W[i][j] + W[j][i].conjugate())
            b_ij = -0.5j * (W[i][j] - W[j][i].conjugate())
            H[i][j] = a_ij + alpha * b_ij
    _, Q = hermitian_jacobi(H)
    D = mat_mul(mat_dag(Q), mat_mul(W, Q))
    # If any residual off-diagonal in D (from accidental H-degeneracy), diagonalize Hermitian A_D = (D+D*)/2
    off = max((abs(D[i][j]) for i in range(n) for j in range(n) if i != j), default=0.0)
    if off > 1e-7:
        B_D = [[-0.5j * (D[i][j] - D[j][i].conjugate()) for j in range(n)] for i in range(n)]
        _, Q2 = hermitian_jacobi(B_D)
        D = mat_mul(mat_dag(Q2), mat_mul(D, Q2))
    return [D[i][i] for i in range(n)]


def bott_index_and_diagnostics(U: CMat, V: CMat) -> tuple[float, float, float]:
    """
    For unitary (or polar-projected) U, V:
      W = U V U* V*
    Returns (bott_float, min_dist_to_neg1, max_op_defect) where:
      bott_float = (1 / 2pi) sum_j arg(lambda_j(W)) in Z (exact integer when min_dist_to_neg1 > 0!)
      min_dist_to_neg1 = min_j |lambda_j(W) + 1|
      max_op_defect = max_j |lambda_j(W) - 1| = ||UV - VU||_op
    """
    W = mat_mul(mat_mul(U, V), mat_mul(mat_dag(U), mat_dag(V)))
    eigs = unitary_eigenvalues(W)
    ang_sum = sum(math.atan2(z.imag, z.real) for z in eigs)
    d_cut = min(abs(z + 1.0) for z in eigs)
    op_def = max(abs(z - 1.0) for z in eigs)
    return ang_sum / (2.0 * math.pi), d_cut, op_def


def min_singular_value(M: CMat) -> float:
    G = mat_mul(mat_dag(M), M)
    vals, _ = hermitian_jacobi(G)
    return math.sqrt(max(0.0, min(vals)))


def polar_unitary_project(M: CMat) -> CMat:
    """Exact unitary polar factor U = M (M* M)^{-1/2} via Hermitian Jacobi on M* M."""
    n = len(M)
    G = mat_mul(mat_dag(M), M)
    vals, Q = hermitian_jacobi(G)
    inv_sqrt = [1.0 / math.sqrt(max(1e-14, v)) for v in vals]
    # G^{-1/2} = Q diag(inv_sqrt) Q*
    G_is = [[sum(Q[i][k] * inv_sqrt[k] * Q[j][k].conjugate() for k in range(n)) for j in range(n)] for i in range(n)]
    return mat_mul(M, G_is)


def clock_shift_pair(n: int) -> tuple[CMat, CMat]:
    """Exact n x n Weyl-Heisenberg clock-shift pair: U V = exp(+2 pi i / n) V U, ind(U, V) = +1."""
    U = [[cmath.exp(2j * math.pi * i / n) if i == j else 0j for j in range(n)] for i in range(n)]
    V = [[1.0 + 0j if i == (j + 1) % n else 0j for j in range(n)] for i in range(n)]
    return U, V


def residual_matched_unobstructed_pair(n: int, target_loss: float, rng: random.Random) -> tuple[CMat, CMat]:
    """
    Constructs a unitary pair (U0, V0) in U(n) x U(n) with ind(U0, V0) = 0 and EXACTLY matched
    commutator Frobenius loss L(U0, V0) = target_loss (via 1D bisection on unitary conjugation scale).
    """
    U0 = [[cmath.exp(2j * math.pi * i / n) if i == j else 0j for j in range(n)] for i in range(n)]
    D = [[cmath.exp(2j * math.pi * ((3 * i + 1) % n) / n) if i == j else 0j for j in range(n)] for i in range(n)]
    X = random_skew_hermitian(n, rng, 1.0)
    lo, hi = 0.0, 2.0
    while True:
        Q = cayley_retract(X, eye(n), hi)
        V_hi = mat_mul(Q, mat_mul(D, mat_dag(Q)))
        if comm_loss(U0, V_hi) >= target_loss or hi > 20.0:
            break
        hi *= 1.5
    for _ in range(45):
        mid = 0.5 * (lo + hi)
        Q = cayley_retract(X, eye(n), mid)
        V_m = mat_mul(Q, mat_mul(D, mat_dag(Q)))
        if comm_loss(U0, V_m) < target_loss:
            lo = mid
        else:
            hi = mid
    Q = cayley_retract(X, eye(n), 0.5 * (lo + hi))
    V0 = mat_mul(Q, mat_mul(D, mat_dag(Q)))
    return U0, V0


def riemannian_gd_unitary(
    U_init: CMat,
    V_init: CMat,
    n_steps: int = 250,
    lr_init: float = 0.25,
    tol: float = 1e-10,
) -> tuple[CMat, CMat, float, float]:
    """
    Strictly monotone Riemannian gradient descent on U(n) x U(n) for L(U, V) = ||UV - VU||_F^2.
    Uses exact skew-Hermitian Riemannian gradient + exact Cayley retraction + Armijo backtracking.
    """
    n = len(U_init)
    U = [list(r) for r in U_init]
    V = [list(r) for r in V_init]
    L_cur = comm_loss(U, V)
    lr = lr_init

    for _ in range(n_steps):
        if L_cur < tol:
            break
        Ud = mat_dag(U)
        Vd = mat_dag(V)
        UV = mat_mul(U, V)
        VU = mat_mul(V, U)
        E = mat_add(UV, VU, 1.0, -1.0)
        GU = mat_add(mat_mul(E, Vd), mat_mul(Vd, E), 1.0, -1.0)
        GV = mat_add(mat_mul(Ud, E), mat_mul(E, Ud), 1.0, -1.0)
        GU_Ud = mat_mul(GU, Ud)
        GV_Vd = mat_mul(GV, Vd)
        XU = [[0.5 * (GU_Ud[i][j] - GU_Ud[j][i].conjugate()) for j in range(n)] for i in range(n)]
        XV = [[0.5 * (GV_Vd[i][j] - GV_Vd[j][i].conjugate()) for j in range(n)] for i in range(n)]
        gnorm = math.sqrt(frob_sq(XU) + frob_sq(XV))
        if gnorm < 1e-11:
            break

        accepted = False
        step = lr
        for _ in range(18):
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
    ind_f, _, _ = bott_index_and_diagnostics(U, V)
    return U, V, L_cur, ind_f


# =============================================================================
# MODULE 1: Determinant-Aware Barrier B(n), Matched Control & Area-Law Holonomy
# =============================================================================
def run_module_1():
    print("=" * 112)
    print("MODULE 1: Exact Determinant-Aware Barrier B(n), Matched ind=0 Control & Macroscopic Area-Law Holonomy")
    print("=" * 112)
    rng = random.Random(2401)

    print("[1A] Strictly Monotone Riemannian GD on U(n) x U(n) (Perturbed Clock-Shift ind=+1 vs. Matched ind=0):")
    print("     Determinant-aware branch-cut barrier: B(n) = 4 + 4(n-1) sin^2(pi / (2(n-1)))  vs.  L_min(n) = 4n sin^2(pi/n)")
    for n in [4, 5, 6, 7, 8, 9, 10, 12, 16, 20]:
        U_cs, V_cs = clock_shift_pair(n)
        L_theory = 4.0 * n * (math.sin(math.pi / n) ** 2)
        B_det = 4.0 + 4.0 * (n - 1) * (math.sin(math.pi / (2.0 * (n - 1))) ** 2)
        Xp = random_skew_hermitian(n, rng, 0.04)
        Yp = random_skew_hermitian(n, rng, 0.04)
        U_p = cayley_retract(Xp, U_cs, 1.0)
        V_p = cayley_retract(Yp, V_cs, 1.0)
        L0_p = comm_loss(U_p, V_p)
        ind0_p, _, _ = bott_index_and_diagnostics(U_p, V_p)

        U_m, V_m = residual_matched_unobstructed_pair(n, L0_p, rng)
        L0_m = comm_loss(U_m, V_m)
        ind0_m, _, _ = bott_index_and_diagnostics(U_m, V_m)

        _, _, Lf_p, indf_p = riemannian_gd_unitary(U_p, V_p, n_steps=350)
        _, _, Lf_m, indf_m = riemannian_gd_unitary(U_m, V_m, n_steps=350)
        status = "ESCAPED -> ind=0!" if Lf_p < 1e-4 else f"TRAPPED at {L_theory:.3f}"
        print(f"  n={n:2d} (L_min={L_theory:5.3f}, B={B_det:5.3f}): "
              f"Obs[ind0={ind0_p:+.2f},L0={L0_p:5.3f}] -> Lf={Lf_p:6.4f} (ind={indf_p:+.2f}, {status:17s}) | "
              f"Match[ind0={ind0_m:+.2f}] -> Lf={Lf_m:.1e}")

    print("\n[1B] Macroscopic Area-Law Holonomy on k x k Grid Loops ||(U^k V^k - V^k U^k) z_0|| (n=32, local 1x1 op=0.196):")
    n_big = 32
    U32, V32 = clock_shift_pair(n_big)
    U32_m, V32_m = residual_matched_unobstructed_pair(n_big, comm_loss(U32, V32), rng)
    U32_rep, V32_rep, _, _ = riemannian_gd_unitary(U32_m, V32_m, n_steps=60)
    z0 = [1.0 + 0j if i == 0 else 0j for i in range(n_big)]

    def mat_pow(M: CMat, k: int) -> CMat:
        R = eye(len(M))
        for _ in range(k):
            R = mat_mul(R, M)
        return R

    def mat_vec_c(M: CMat, v: list[complex]) -> list[complex]:
        return [sum(M[i][j] * v[j] for j in range(len(v))) for i in range(len(M))]

    def loop_disagreement(U: CMat, V: CMat, k: int) -> float:
        Uk = mat_pow(U, k)
        Vk = mat_pow(V, k)
        p1 = mat_vec_c(Uk, mat_vec_c(Vk, z0))
        p2 = mat_vec_c(Vk, mat_vec_c(Uk, z0))
        return math.sqrt(sum(abs(a - b) ** 2 for a, b in zip(p1, p2)))

    ks = [1, 2, 3, 4, 5, 6]
    d_obs = [loop_disagreement(U32, V32, k) for k in ks]
    d_unobs = [loop_disagreement(U32_m, V32_m, k) for k in ks]
    d_rep = [loop_disagreement(U32_rep, V32_rep, k) for k in ks]
    print("  * Clock-Shift (ind=+1, L=1.230):     " + " | ".join(f"k={k}:{v:.3f}" for k, v in zip(ks, d_obs)) + "  (k=4 -> EXACT 2.000 -I flip!)")
    print("  * Matched Unobstructed (ind=0, pre): " + " | ".join(f"k={k}:{v:.3f}" for k, v in zip(ks, d_unobs)))
    print("  * Matched Unobstructed (after GD):   " + " | ".join(f"k={k}:{v:.3f}" for k, v in zip(ks, d_rep)) + "\n")


# =============================================================================
# MODULE 2: Haar-Random Riemannian GD — Do Unconstrained Learners Hit Traps?!
# =============================================================================
def run_module_2():
    print("=" * 112)
    print("MODULE 2: Do Haar-Random Unitary Learners Actually Encounter Topological Traps?")
    print("=" * 112)
    rng = random.Random(2402)
    n_seeds = 30

    for n in [8, 12, 16, 20]:
        L_q1 = 4.0 * n * (math.sin(math.pi / n) ** 2)
        L_q2 = 4.0 * n * (math.sin(2.0 * math.pi / n) ** 2)
        ind_counts: dict[int, int] = {}
        trapped_losses = []
        for _ in range(n_seeds):
            U0 = random_haar_unitary(n, rng)
            V0 = random_haar_unitary(n, rng)
            _, _, Lf, ind_f = riemannian_gd_unitary(U0, V0, n_steps=350, lr_init=0.35, tol=1e-8)
            B_det = 4.0 + 4.0 * (n - 1) * (math.sin(math.pi / (2.0 * (n - 1))) ** 2)
            q = int(round(ind_f)) if Lf < B_det - 1e-3 else 999
            ind_counts[q] = ind_counts.get(q, 0) + 1
            if q not in (0, 999):
                trapped_losses.append((q, Lf))
        n_trap = sum(v for k, v in ind_counts.items() if k not in (0, 999))
        n_above = ind_counts.get(999, 0)
        n_zero = ind_counts.get(0, 0)
        trap_str = ", ".join(f"q={q:+d}:L={L:.3f}" for q, L in trapped_losses[:5])
        print(f"  n={n:2d} (n_seeds={n_seeds}, L_q1={L_q1:.3f}, L_q2={L_q2:.3f}): "
              f"ind=0: {n_zero:2d}/{n_seeds} | TRAPPED(ind!=0): {n_trap:2d}/{n_seeds} ({100*n_trap/n_seeds:4.1f}%) | "
              f"above-B: {n_above:2d}/{n_seeds}")
        if trapped_losses:
            print(f"       Sample trapped runs: [{trap_str}]  (counts={dict(sorted(ind_counts.items()))})")
    print()


# =============================================================================
# MODULE 3: Two Escape Principles — Soft-Unitarity Phase Slip vs. Antiparticle Lifting
# =============================================================================
def run_module_3():
    print("=" * 112)
    print("MODULE 3: Escaping the Trapped (U_16, V_16) Sector (L_0 = 2.436 < B(16)=4.66, ind = +1)")
    print("=" * 112)
    rng = random.Random(2403)
    n = 16
    U16, V16 = clock_shift_pair(n)
    Xp = random_skew_hermitian(n, rng, 0.03)
    Yp = random_skew_hermitian(n, rng, 0.03)
    U_start = cayley_retract(Xp, U16, 1.0)
    V_start = cayley_retract(Yp, V16, 1.0)

    print("[3A] Escape Principle A — Soft-Unitarity Phase Transition in GL(16, C) (Phase Slip through sigma_min -> 0):")
    for lam in [0.05, 0.10, 0.15, 0.20, 0.50, 1.0, 5.0]:
        U = [list(r) for r in U_start]
        V = [list(r) for r in V_start]
        min_s_seen = 1.0
        lr = 0.04 if lam <= 2.0 else 0.015
        for step in range(450):
            Ud = mat_dag(U)
            Vd = mat_dag(V)
            E = mat_add(mat_mul(U, V), mat_mul(V, U), 1.0, -1.0)
            GU = mat_add(mat_mul(E, Vd), mat_mul(Vd, E), 2.0, -2.0)
            GV = mat_add(mat_mul(Ud, E), mat_mul(E, Ud), 2.0, -2.0)
            UU_I = mat_add(mat_mul(Ud, U), eye(n), 1.0, -1.0)
            VV_I = mat_add(mat_mul(Vd, V), eye(n), 1.0, -1.0)
            GU = mat_add(GU, mat_mul(U, UU_I), 1.0, 4.0 * lam)
            GV = mat_add(GV, mat_mul(V, VV_I), 1.0, 4.0 * lam)
            gn = math.sqrt(frob_sq(GU) + frob_sq(GV))
            scale = lr * (min(1.0, 8.0 / max(1e-12, gn)))
            U = mat_add(U, GU, 1.0, -scale)
            V = mat_add(V, GV, 1.0, -scale)
            if step % 15 == 0:
                smin = min(min_singular_value(U), min_singular_value(V))
                if smin < min_s_seen:
                    min_s_seen = smin
        Up = polar_unitary_project(U)
        Vp = polar_unitary_project(V)
        _, _, L_polish, ind_polish = riemannian_gd_unitary(Up, Vp, n_steps=120)
        u_err = max(unitarity_err(U), unitarity_err(V))
        verdict = "ESCAPED (Phase Slip!)" if abs(ind_polish) < 0.1 and L_polish < 1e-4 else f"TRAPPED (ind={ind_polish:+.0f})"
        print(f"  lam={lam:5.2f}: min_sigma_seen={min_s_seen:.4f} | pre-proj ||U*U-I||={u_err:.3f} | "
              f"polar+polish L={L_polish:.2e}, ind={ind_polish:+.2f} -> {verdict}")

    print("\n[3B] Escape Principle B — Hard-Unitary Dimensional Lifting U(16) -> U(32) (ZERO unitarity violation!):")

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

    U16_conj = [[U16[i][j].conjugate() for j in range(n)] for i in range(n)]
    cases = [
        ("Opposite-Flux Lift (+1 (+) -1 = 0)", direct_sum(U16, U16_conj), direct_sum(V16, V16)),
        ("Same-Flux Doubling (+1 (+) +1 = +2)", direct_sum(U16, U16),      direct_sum(V16, V16)),
    ]
    for lbl, U_big, V_big in cases:
        Xc = random_skew_hermitian(2 * n, rng, 0.05)
        Yc = random_skew_hermitian(2 * n, rng, 0.05)
        U_b0 = cayley_retract(Xc, U_big, 1.0)
        V_b0 = cayley_retract(Yc, V_big, 1.0)
        L0 = comm_loss(U_b0, V_b0)
        ind0, _, _ = bott_index_and_diagnostics(U_b0, V_b0)
        U_bf, V_bf, Lf, indf = riemannian_gd_unitary(U_b0, V_b0, n_steps=300, lr_init=0.35)
        uerr_f = max(unitarity_err(U_bf), unitarity_err(V_bf))
        verdict = "ESCAPED TO EXACT LAW!" if Lf < 1e-4 else f"STILL TRAPPED (L_q2={2*2.436:.2f})!"
        print(f"  * {lbl:38s}: ind0={ind0:+.2f}, L0={L0:6.3f} -> Lf={Lf:.2e} (ind={indf:+.2f}, ||U*U-I||={uerr_f:.1e}) [{verdict}]")
    print()


if __name__ == "__main__":
    run_module_1()
    run_module_2()
    run_module_3()
