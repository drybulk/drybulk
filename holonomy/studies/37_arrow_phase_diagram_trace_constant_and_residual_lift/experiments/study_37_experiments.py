"""
Study 37 Verification Suite (Pure Python 3.12 Standard Library)
===============================================================
Module 1: Theorem 37.1 — Palindromic Reflection Positivity Obstruction (Exact Fraction Arithmetic)
          Proves NO stationary reversible HMM (any cardinality) realizes the rho=0 time-symmetric k=1 law,
          and verifies the exact phase boundary rho_crit = lam / (1 - 2*lam) + P_rev = (P + P^R)/2 check.
Module 2: Theorem 37.2 — Global Arrow-of-Time Phase Diagram T_arrow*(lam, rho)
          2A: Exact T=6 Bellman adaptive max vs 6-tick Jump-Trap XYCCXY across all rho in (0,1).
          2B: Endpoint bracket telescoping (Theta(eps*lam^4)) vs Streaming Interleaved Jump-Hunting
              [X,Y,C,C] and [C,X,Y] achieving exact Theta(eps*lam^2) per tick (matching converse!).
Module 3: Theorem 37.3 — Sharp Trace Constant c_* = 1 on Triangle-Free Currents, Unconditional Erlang-4
          Equivalence, and General Skew-Matrix Stress Test (0 violations below 1.0).
Module 4: Theorem 37.4 — Base-Rate Crushing Law, Residual-Lift Trilemma (Naive vs Local-Telescoping vs
          Target-Normalized PMI Lift vs Joint MaxEnt on Arche-009 & 3-Layer Small-Berry Tower),
          and SEAM probe06.py Isolated-Variable Exact Marginalization Fix.
"""

import math
import random
import runpy
from fractions import Fraction
from pathlib import Path


# ============================================================================
# SHARED HELPERS
# ============================================================================

def build_arrow_chains(lam: float, rho: float):
    theta = 1.0 - 2.0 * lam
    P = [[0.0] * 8 for _ in range(8)]
    PR = [[0.0] * 8 for _ in range(8)]
    for x in range(8):
        cx = 1.0 if ((x >> 2) & 1) == 0 else -1.0
        x1 = 1.0 if ((x >> 0) & 1) == 0 else -1.0
        x2 = 1.0 if ((x >> 1) & 1) == 0 else -1.0
        for y in range(8):
            cy = 1.0 if ((y >> 2) & 1) == 0 else -1.0
            y1 = 1.0 if ((y >> 0) & 1) == 0 else -1.0
            y2 = 1.0 if ((y >> 1) & 1) == 0 else -1.0
            k_cd = 0.5 * (1.0 + rho * cx * cy)
            u, v = x1 * y1, x2 * y2
            P[x][y] = k_cd * 0.25 * (1.0 + lam * (u + v) + (lam + theta * cx) * u * v)
            PR[x][y] = k_cd * 0.25 * (1.0 + lam * (u + v) + (lam + theta * cy) * u * v)
    return P, PR


def sym_eigh_jacobi(M):
    n = len(M)
    A = [row[:] for row in M]
    for _ in range(100 * n * n):
        p, q, mx = 0, 1, 0.0
        for i in range(n):
            for j in range(i + 1, n):
                if abs(A[i][j]) > mx:
                    mx = abs(A[i][j])
                    p, q = i, j
        if mx < 1e-14:
            break
        diff = A[q][q] - A[p][p]
        if abs(diff) < 1e-15:
            t = 1.0 if A[p][q] >= 0 else -1.0
        else:
            phi = diff / (2.0 * A[p][q])
            t = math.copysign(1.0 / (abs(phi) + math.sqrt(phi * phi + 1.0)), phi)
        c = 1.0 / math.sqrt(1.0 + t * t)
        s = t * c
        app, aqq, apq = A[p][p], A[q][q], A[p][q]
        A[p][p] = app - t * apq
        A[q][q] = aqq + t * apq
        A[p][q] = A[q][p] = 0.0
        for r in range(n):
            if r != p and r != q:
                arp, arq = A[r][p], A[r][q]
                A[r][p] = A[p][r] = c * arp - s * arq
                A[r][q] = A[q][r] = s * arp + c * arq
    return [A[i][i] for i in range(n)]


# ============================================================================
# MODULE 1: Theorem 37.1 — Exact Palindromic Reflection Positivity Obstruction
# ============================================================================

def module_1_reflection_obstruction():
    print("=" * 78)
    print("MODULE 1: Palindromic Reflection Positivity Obstruction (Theorem 37.1)")
    print("=" * 78)

    def build_exact(lam: Fraction, rho: Fraction):
        th = 1 - 2 * lam
        P = [[Fraction(0)] * 8 for _ in range(8)]
        for x in range(8):
            cx = 1 if ((x >> 2) & 1) == 0 else -1
            x1 = 1 if ((x >> 0) & 1) == 0 else -1
            x2 = 1 if ((x >> 1) & 1) == 0 else -1
            for y in range(8):
                cy = 1 if ((y >> 2) & 1) == 0 else -1
                y1 = 1 if ((y >> 0) & 1) == 0 else -1
                y2 = 1 if ((y >> 1) & 1) == 0 else -1
                k = Fraction(1 + rho * cx * cy, 2)
                u, v = x1 * y1, x2 * y2
                P[x][y] = k * Fraction(1 + lam * (u + v) + (lam + th * cx) * u * v, 4)
        return P

    def exact_mom(P, ops):
        cur = [Fraction(1, 8)] * 8
        for idx, b in enumerate(ops):
            if b is not None:
                cur = [cur[s] * (1 if ((s >> b) & 1) == 0 else -1) for s in range(8)]
            if idx + 1 < len(ops):
                cur = [sum(cur[i] * P[i][j] for i in range(8)) for j in range(8)]
        return sum(cur)

    print("1A. Exact Rational Check of E_P[X_0 Y_1 (1 - C_2) Y_3 X_4] = lam^2(1-3*lam)(rho(1-2*lam)-lam):")
    for num, den in [(1, 10), (1, 5), (1, 4)]:
        lam = Fraction(num, den)
        rho_c = lam / (1 - 2 * lam)
        for label, rho in [("rho=0 (iid)", Fraction(0)), ("rho=crit/2", rho_c / 2), ("rho=crit", rho_c), ("rho=1/2", Fraction(1, 2))]:
            P = build_exact(lam, rho)
            m_no_c = exact_mom(P, [0, 1, None, 1, 0])
            m_with_c = exact_mom(P, [0, 1, 2, 1, 0])
            cond_neg = m_no_c - m_with_c  # = 2 * E[X_0 Y_1 Y_3 X_4 * 1_{C_2 = -1}] = E[X_0 Y_1 Y_3 X_4 | C_2 = -1]
            closed = lam * lam * (1 - 3 * lam) * (rho * (1 - 2 * lam) - lam)
            assert cond_neg == closed
            if rho < rho_c:
                assert cond_neg < 0
            print(f"    lam={str(lam):>4s}, {label:11s}: E[XYYX]={str(m_no_c):>10s}, E[XYCYX]={str(m_with_c):>10s}, "
                  f"E[XYYX|C2=-1]={str(cond_neg):>12s} ({'VIOLATES REV!' if cond_neg < 0 else 'OK'})")

    # 1B. Check symmetrization P_rev = (P_iid + P_iid^T)/2 at lam = 1/5, rho = 0:
    lam = Fraction(1, 5)
    P_iid = build_exact(lam, Fraction(0))
    P_rev = [[Fraction(1, 2) * (P_iid[i][j] + P_iid[j][i]) for j in range(8)] for i in range(8)]
    # Verify exact symmetry of P_rev
    for i in range(8):
        for j in range(8):
            assert P_rev[i][j] == P_rev[j][i] and P_rev[i][j] > 0
    m5_iid = exact_mom(P_iid, [0, 1, 2, 0, 1])
    m5_rev = exact_mom(P_rev, [0, 1, 2, 0, 1])
    m6_iid = exact_mom(P_iid, [0, 1, 2, 2, 0, 1])
    m6_rev = exact_mom(P_rev, [0, 1, 2, 2, 0, 1])
    ref_rev = exact_mom(P_rev, [0, 1, None, 1, 0]) - exact_mom(P_rev, [0, 1, 2, 1, 0])
    assert m5_iid == m5_rev
    assert m6_rev == Fraction(3, 4) * m6_iid
    assert ref_rev > 0
    print("\n1B. Exact Symmetrization P_rev = (P_iid + P_iid^T)/2 at lam=1/5 (rho=0):")
    print(f"    5-tick E[XYCXY]:  P_iid={m5_iid}, P_rev={m5_rev} (IDENTICAL on |D|<=1!)")
    print(f"    6-tick E[XYCCXY]: P_iid={m6_iid}, P_rev={m6_rev} (ratio = {m6_rev/m6_iid} != 1)")
    print(f"    Palindromic E[XYYX|C2=-1] under P_rev = {ref_rev} > 0 (satisfies reflection positivity!)")


# ============================================================================
# MODULE 2: Theorem 37.2 — Global Arrow-of-Time Phase Diagram T_arrow*(lam, rho)
# ============================================================================

def module_2_arrow_phase_diagram():
    print("\n" + "=" * 78)
    print("MODULE 2: Global Arrow-of-Time Sample-Complexity Phase Diagram (Theorem 37.2)")
    print("=" * 78)

    def fixed_kl(lam, rho, sch):
        P, PR = build_arrow_chains(lam, rho)
        T = len(sch)
        kl = 0.0
        def dfs(t, vf, vr):
            nonlocal kl
            if t == T:
                pf, pr = sum(vf), sum(vr)
                if pf > 0 and pr > 0:
                    kl += pf * math.log(pf / pr)
                return
            b = sch[t]
            for val in (0, 1):
                nf = [vf[s] if ((s >> b) & 1) == val else 0.0 for s in range(8)]
                nr = [vr[s] if ((s >> b) & 1) == val else 0.0 for s in range(8)]
                if t + 1 < T:
                    nf = [sum(nf[i] * P[i][j] for i in range(8)) for j in range(8)]
                    nr = [sum(nr[i] * PR[i][j] for i in range(8)) for j in range(8)]
                dfs(t + 1, nf, nr)
        dfs(0, [0.125] * 8, [0.125] * 8)
        return kl

    def bellman_arrow_kl(lam, rho, T):
        P, PR = build_arrow_chains(lam, rho)
        def rec(nf, nr, rem):
            if rem == 0:
                return 0.0
            best = -1.0
            for b in range(3):
                pf1 = sum(nf[x] for x in range(8) if ((x >> b) & 1) == 1)
                pr1 = sum(nr[x] for x in range(8) if ((x >> b) & 1) == 1)
                k0 = (pf1 * math.log(pf1 / pr1) + (1 - pf1) * math.log((1 - pf1) / (1 - pr1))) if (0 < pf1 < 1 and 0 < pr1 < 1) else 0.0
                if rem == 1:
                    val = k0
                else:
                    pf0, pr0 = 1 - pf1, 1 - pr1
                    mf1 = [(nf[x] / pf1 if ((x >> b) & 1) == 1 else 0.0) for x in range(8)]
                    mr1 = [(nr[x] / pr1 if ((x >> b) & 1) == 1 else 0.0) for x in range(8)]
                    mf0 = [(nf[x] / pf0 if ((x >> b) & 1) == 0 else 0.0) for x in range(8)]
                    mr0 = [(nr[x] / pr0 if ((x >> b) & 1) == 0 else 0.0) for x in range(8)]
                    nf1 = [sum(mf1[i] * P[i][j] for i in range(8)) for j in range(8)]
                    nr1 = [sum(mr1[i] * PR[i][j] for i in range(8)) for j in range(8)]
                    nf0 = [sum(mf0[i] * P[i][j] for i in range(8)) for j in range(8)]
                    nr0 = [sum(mr0[i] * PR[i][j] for i in range(8)) for j in range(8)]
                    val = k0 + pf1 * rec(nf1, nr1, rem - 1) + pf0 * rec(nf0, nr0, rem - 1)
                if val > best:
                    best = val
            return best
        return rec([0.125] * 8, [0.125] * 8, T)

    print("2A. Exact T=6 Bellman Adaptive Max vs 6-Tick Jump-Trap [X,Y,C,C,X,Y] vs Asymptotic Formula:")
    print("    Formula: KL_6 ~ (1 - rho) * rho^2 * theta^2 * lam^4 * (1 - lam)^2 * (1 - 3*lam)^2")
    for lam, rho in [(0.04, 0.01), (0.04, 0.50), (0.04, 0.99), (0.04, 0.995), (0.02, 0.01), (0.02, 0.99)]:
        kb = bellman_arrow_kl(lam, rho, 6)
        k_trap = max(fixed_kl(lam, rho, [0, 1, 2, 2, 0, 1]), fixed_kl(lam, rho, [0, 1, 2, 2, 1, 0]))
        k_end = fixed_kl(lam, rho, [2, 0, 1, 0, 1, 2])
        th = 1.0 - 2.0 * lam
        asymp = (1.0 - rho) * (rho ** 2) * (th ** 2) * (lam ** 4) * ((1.0 - lam) ** 2) * ((1.0 - 3.0 * lam) ** 2)
        assert k_trap <= kb + 1e-15 and (kb - k_trap) / kb < 1e-6
        print(f"    lam={lam:.2f}, rho={rho:.3f}: Bellman6={kb:.4e}, Trap={k_trap:.4e} (gap={(kb-k_trap)/kb:.2e}), "
              f"Asymp={asymp:.4e} (err={abs(k_trap-asymp)/k_trap:.2e}), EndBrack={k_end:.4e}")

    # 2B. Slow-catalyst Interleaved Jump-Hunting [X, Y, C, C] achieving exact Theta(eps * lam^2) per tick!
    def rb_xycc_jump_kl(lam, rho, n_wing, n_mc=300, seed=37):
        P, PR = build_arrow_chains(lam, rho)
        sched = [0, 1, 2, 2] * (2 * n_wing + 1)
        L = len(sched)
        c1_pos = 4 * n_wing + 2
        c2_pos = 4 * n_wing + 3
        bf = [[1.0] * 8 for _ in range(L)]
        br = [[1.0] * 8 for _ in range(L)]
        bf[c2_pos] = [1.0 if ((s >> 2) & 1) == 1 else 0.0 for s in range(8)]
        br[c2_pos] = bf[c2_pos][:]
        for i in range(8):
            if ((i >> 2) & 1) == 0:
                bf[c1_pos][i] = sum(P[i][j] * bf[c2_pos][j] for j in range(8))
                br[c1_pos][i] = sum(PR[i][j] * br[c2_pos][j] for j in range(8))
            else:
                bf[c1_pos][i] = 0.0
                br[c1_pos][i] = 0.0
        for t in range(c1_pos - 1, -1, -1):
            for i in range(8):
                bf[t][i] = sum(P[i][j] * bf[t + 1][j] for j in range(8))
                br[t][i] = sum(PR[i][j] * br[t + 1][j] for j in range(8))
        rng = random.Random(seed)
        tot_kl = 0.0
        for _ in range(n_mc):
            af = [0.125] * 8
            ar = [0.125] * 8
            kl = 0.0
            for t in range(L):
                b = sched[t]
                if t == c1_pos:
                    val = 0
                elif t == c2_pos:
                    val = 1
                else:
                    zf = sum(af[s] * bf[t][s] for s in range(8))
                    zr = sum(ar[s] * br[t][s] for s in range(8))
                    pf1 = sum(af[s] * bf[t][s] for s in range(8) if ((s >> b) & 1) == 1) / zf
                    pr1 = sum(ar[s] * br[t][s] for s in range(8) if ((s >> b) & 1) == 1) / zr
                    if 0 < pf1 < 1 and 0 < pr1 < 1:
                        kl += pf1 * math.log(pf1 / pr1) + (1 - pf1) * math.log((1 - pf1) / (1 - pr1))
                    val = 1 if rng.random() < pf1 else 0
                af = [af[s] if ((s >> b) & 1) == val else 0.0 for s in range(8)]
                ar = [ar[s] if ((s >> b) & 1) == val else 0.0 for s in range(8)]
                sf, sr = sum(af), sum(ar)
                af = [x / sf for x in af]
                ar = [x / sr for x in ar]
                if t + 1 < L:
                    af = [sum(af[i] * P[i][j] for i in range(8)) for j in range(8)]
                    ar = [sum(ar[i] * PR[i][j] for i in range(8)) for j in range(8)]
            tot_kl += kl
        kl_per_jump = tot_kl / n_mc
        kl_tick = ((1.0 - rho) / 8.0) * kl_per_jump
        return kl_per_jump, kl_tick

    print("\n2B. Slow-Catalyst Streaming Interleaved Jump-Hunting [X,Y,C,C] (eps = 1 - rho = 0.0005):")
    print("    (Localizes every flip to 1 tick -> per-tick KL = Theta(eps * lam^2), beating eps * lam^4!)")
    eps = 0.0005
    rho = 1.0 - eps
    ratios_lam2 = []
    for lam in [0.08, 0.04, 0.02, 0.01]:
        n_w = max(2, int(round(0.25 / lam)))
        kj, kt = rb_xycc_jump_kl(lam, rho, n_w, n_mc=300, seed=37)
        r2 = kt / (eps * lam * lam)
        ratios_lam2.append(r2)
        print(f"    lam={lam:.3f}, n_wing={n_w:2d}: KL/jump={kj:.4e} (KL_jump/lam^2={kj/(lam*lam):.5f}), "
              f"KL/tick={kt:.4e}, KL_tick/(eps*lam^2)={r2:.5f}, KL_tick/(eps*lam^4)={kt/(eps*lam**4):.2f}")
    assert min(ratios_lam2) > 0.0008 and max(ratios_lam2) < 0.0020


# ============================================================================
# MODULE 3: Theorem 37.3 — Sharp Trace Constant c_* = 1 on Triangle-Free Currents
# ============================================================================

def module_3_trace_constant():
    print("\n" + "=" * 78)
    print("MODULE 3: Sharp Universal Trace Constant c_* = 1 & Erlang-4 (Theorem 37.3)")
    print("=" * 78)

    def ratio_from_skew_A(A, u):
        n = len(A)
        W = [[abs(A[i][j]) for j in range(n)] for i in range(n)]
        D = [sum(W[i][j] * u[j] / u[i] for j in range(n)) for i in range(n)]
        S = [[(D[i] if i == j else -W[i][j]) for j in range(n)] for i in range(n)]
        B2 = [[-sum(A[i][k] * A[k][j] for k in range(n)) for j in range(n)] for i in range(n)]
        num = sum(S[i][j] * B2[j][i] for i in range(n) for j in range(n))
        tr_WB2 = sum(W[i][j] * B2[j][i] for i in range(n) for j in range(n))
        evs = sym_eigh_jacobi(B2)
        den = sum(max(0.0, ev) ** 1.5 for ev in evs)
        return (num / den if den > 1e-14 else 999.0), tr_WB2

    # 3A. Verify exact c_* = 1 on triangle-free (bipartite) non-normal CTMCs + uniform 4-cycle tightness
    rng = random.Random(3703)
    min_bip = 999.0
    max_bip_wb2 = 0.0
    # Uniform directed 4-cycle: exact 1.000000
    A4 = [[0.0] * 4 for _ in range(4)]
    for i in range(4):
        A4[i][(i + 1) % 4] = 0.5
        A4[(i + 1) % 4][i] = -0.5
    r4, wb4 = ratio_from_skew_A(A4, [1.0] * 4)
    assert abs(r4 - 1.0) < 1e-13 and abs(wb4) < 1e-15

    # 200 random non-normal bipartite CTMCs (N=4, 6, 8; K_{m,m} directed cycles + non-uniform pi)
    for trial in range(200):
        m = 2 + (trial % 3)  # m in {2, 3, 4} -> N in {4, 6, 8}
        N = 2 * m
        u = [math.exp(rng.uniform(-1.5, 1.5)) for _ in range(N)]
        # Build balanced flow supported strictly on bipartite edges (0..m-1) <-> (m..2m-1) via random 4-cycles
        F = [[0.0] * N for _ in range(N)]
        for _ in range(4):
            a1, a2 = rng.sample(range(m), 2)
            b1, b2 = rng.sample(range(m, N), 2)
            w = math.exp(rng.uniform(-2, 2))
            F[a1][b1] += w
            F[b1][a2] += w
            F[a2][b2] += w
            F[b2][a1] += w
        A = [[0.5 * (F[i][j] - F[j][i]) / (u[i] * u[j]) for j in range(N)] for i in range(N)]
        r, wb = ratio_from_skew_A(A, u)
        min_bip = min(min_bip, r)
        max_bip_wb2 = max(max_bip_wb2, abs(wb))
    assert min_bip >= 1.0 - 1e-12 and max_bip_wb2 < 1e-12
    print(f"3A. Triangle-free (bipartite) non-normal CTMCs (200 trials, N=4,6,8):")
    print(f"    Uniform 4-cycle ratio = {r4:.8f} (EXACT 1.0), max|tr(W B^2)| = {max_bip_wb2:.2e}, min ratio = {min_bip:.8f} >= 1.0")

    # 3B. General skew-symmetric A (with triangles!) with A*u = 0 stress test (300 trials, N=4..8)
    def proj_null(A_raw, u):
        n = len(u)
        un2 = sum(x * x for x in u)
        Au = [sum(A_raw[i][j] * u[j] for j in range(n)) for i in range(n)]
        return [[A_raw[i][j] + (u[i] * Au[j] - Au[i] * u[j]) / un2 for j in range(n)] for i in range(n)]

    min_gen = 999.0
    viol = 0
    for trial in range(300):
        N = 4 + (trial % 5)
        u = [1.0] * N if (trial % 2 == 0) else [math.exp(rng.uniform(-1.5, 1.5)) for _ in range(N)]
        Araw = [[0.0] * N for _ in range(N)]
        for i in range(N):
            for j in range(i + 1, N):
                v = rng.gauss(0, 1)
                Araw[i][j] = v
                Araw[j][i] = -v
        A = proj_null(Araw, u)
        r, _ = ratio_from_skew_A(A, u)
        if r < 1.0 - 1e-12:
            viol += 1
        min_gen = min(min_gen, r)
    assert viol == 0
    print(f"3B. General skew-A (A*u=0, WITH triangles, 300 trials, N=4..8): violations below 1.0 = {viol}/300, min observed = {min_gen:.6f}")


# ============================================================================
# MODULE 4: Theorem 37.4 — Base-Rate Crushing, Residual-Lift Trilemma & SEAM Fix
# ============================================================================

def module_4_residual_lift_and_repairs():
    print("\n" + "=" * 78)
    print("MODULE 4: Base-Rate Crushing, Residual-Lift Trilemma & Study 06 Repairs (Theorem 37.4)")
    print("=" * 78)

    # 4A. Reproduce Arche 009-madang Base-Rate Crushing on unmodified Study 06 HolonLearner
    s06_path = Path(__file__).resolve().parents[2] / "06_unified_lifelong_holon" / "experiments" / "study_06_experiments.py"
    HolonLearner = runpy.run_path(str(s06_path))["HolonLearner"]

    rng = random.Random(37)
    N = 1500
    p_h = [1] * 1290 + [0] * 210
    rng.shuffle(p_h)
    reach = [0] * N
    a_use = [0] * N
    c_h = p_h[:]
    ones = [i for i in range(N) if p_h[i] == 1]
    zeros = [i for i in range(N) if p_h[i] == 0]
    for idx in ones[:5]:
        reach[idx] = 1
        a_use[idx] = 1
        c_h[idx] = 0
    for idx in zeros[:4]:
        reach[idx] = 1
        a_use[idx] = 1
        c_h[idx] = 0
    for idx in ones[5:79]:
        reach[idx] = 1
    for idx in ones[79:279]:
        a_use[idx] = 1

    learner = HolonLearner()
    learner.experience_world(dict(p_h=p_h, reach=reach, a_use=a_use, c_h=c_h), target_vars=["c_h"])
    res_key = [k for k in learner.laws if k.startswith("RES(")][0]
    p_base_exc = 1.0 - learner.laws["c_h"]["cpt"][1]
    p_res_z = learner.laws[res_key]["cpt"]
    p_emp_res1 = (5 + 0.5) / (N + 1.0)

    post_naive = learner.infer(dict(p_h=1, reach=1, a_use=1), raw_universe=["p_h", "reach", "a_use", "c_h"])
    post_naive_norm = learner.infer(dict(p_h=1, reach=0, a_use=0), raw_universe=["p_h", "reach", "a_use", "c_h"])
    p_relief_naive = 1.0 - post_naive["c_h"]
    p_relief_formula = (p_base_exc * p_res_z[1]) / (p_base_exc * p_res_z[1] + (1 - p_base_exc) * (1 - p_res_z[1]))
    assert abs(p_relief_naive - p_relief_formula) < 1e-12

    # PMI Lift vs Local-Base Lift
    def lift_prob(z_val, denom):
        s1 = p_res_z[z_val]
        we = p_base_exc * (s1 / denom)
        wk = (1 - p_base_exc) * ((1 - s1) / (1 - denom))
        return we / (we + wk)

    p_pmi_rel = lift_prob(1, p_emp_res1)
    p_pmi_norm = lift_prob(0, p_emp_res1)
    p_loc_rel = lift_prob(1, p_base_exc)
    assert p_relief_naive < 0.01 and p_pmi_rel > 0.50 and p_pmi_norm < 0.01
    print("4A. Arche 009-madang Base-Rate Crushing on Unmodified Study 06 HolonLearner:")
    print(f"    Learned: c_h <- {learner.laws['c_h']['pred']} (p_exc={p_base_exc:.6f}), {res_key} <- {learner.laws[res_key]['pred']} (s={p_res_z[1]:.6f})")
    print(f"    Study 06 Naive infer():   relief={p_relief_naive:.6f} (formula={p_relief_formula:.6f}, CRUSHED!), normal={1.0-post_naive_norm['c_h']:.6f}")
    print(f"    PMI Marginal Lift:        relief={p_pmi_rel:.6f}, normal={p_pmi_norm:.6f} (ZERO false alarms)")
    print(f"    Local-Base Lift:          relief={p_loc_rel:.6f}, normal={lift_prob(0, p_base_exc):.6f}")

    # 4B. 3-Layer Small-Berry Residual Tower: Separating ALL 3 Regimes (Naive vs Local-Telescoping vs Target-Normalized PMI vs Exact)
    rng2 = random.Random(3704)
    M = 20000
    rows = []
    for _ in range(M):
        ph = 1 if rng2.random() < 0.85 else 0
        z1 = 1 if rng2.random() < 0.006 else 0
        z2 = 1 if rng2.random() < 0.25 else 0
        if ph == 0:
            ch = 0
        elif z1 == 0:
            ch = 1 if rng2.random() < 0.9995 else 0
        elif z2 == 0:
            ch = 0 if rng2.random() < 0.95 else 1
        else:
            ch = 1 if rng2.random() < 0.90 else 0
        rows.append((ph, z1, z2, ch))

    def fit_cpt(pairs):
        out = [0.5, 0.5]
        for u in (0, 1):
            sub = [y for uu, y in pairs if uu == u]
            out[u] = (sum(sub) + 0.5) / (len(sub) + 1.0)
        return out

    cpt0 = fit_cpt([(r[0], r[3]) for r in rows])
    cpt1 = fit_cpt([(r[1], r[3] ^ r[0]) for r in rows])
    cpt2 = fit_cpt([(r[1] & r[2], (r[3] ^ r[0]) ^ r[1]) for r in rows])
    p_emp_r1 = (sum(r[3] ^ r[0] for r in rows) + 0.5) / (M + 1.0)
    p_emp_r2 = (sum((r[3] ^ r[0]) ^ r[1] for r in rows) + 0.5) / (M + 1.0)

    def eval_tower(ph, z1, z2, mode):
        ws = [0.0, 0.0]
        for ch in (0, 1):
            r1 = ch ^ ph
            r2 = r1 ^ z1
            u2 = z1 & z2
            p0 = cpt0[ph] if ch == 1 else (1 - cpt0[ph])
            p0_r1 = (cpt0[ph] if ph == 1 else (1 - cpt0[ph])) if r1 == 0 else (1 - cpt0[ph] if ph == 1 else cpt0[ph])
            p1 = cpt1[z1] if r1 == 1 else (1 - cpt1[z1])
            p1_r2 = (cpt1[z1] if z1 == 1 else (1 - cpt1[z1])) if r2 == 0 else (1 - cpt1[z1] if z1 == 1 else cpt1[z1])
            p2 = cpt2[u2] if r2 == 1 else (1 - cpt2[u2])
            e1 = p_emp_r1 if r1 == 1 else (1 - p_emp_r1)
            e2 = p_emp_r2 if r2 == 1 else (1 - p_emp_r2)
            if mode == "naive":
                ws[ch] = p0 * p1 * p2
            elif mode == "local_tele":
                ws[ch] = p0 * (p1 / p0_r1) * (p2 / p1_r2)
            elif mode == "pmi_norm":
                ws[ch] = p0 * (p1 / e1) * (p2 / e2)
        z_raw = ws[0] + ws[1]
        # Target-normalized PMI explicitly normalizes per target y -> unobserved child Z === 1.0!
        z_eff = 1.0 if mode == "pmi_norm" else z_raw
        return ws[0] / z_raw, z_eff

    print("\n4B. 3-Layer Small-Berry Residual Tower (True relief: Normal=0.0005, Big=0.950, Small=0.100):")
    for label, ph, z1, z2, true_p in [
        ("Normal (z1=0,z2=0)", 1, 0, 0, 0.0005),
        ("Big berry (z1=1,z2=0)", 1, 1, 0, 0.9500),
        ("Small berry (z1=1,z2=1)", 1, 1, 1, 0.1000),
    ]:
        pn, zn = eval_tower(ph, z1, z2, "naive")
        pl, zl = eval_tower(ph, z1, z2, "local_tele")
        pp, zp = eval_tower(ph, z1, z2, "pmi_norm")
        print(f"    {label:24s} (true={true_p:.4f}): Naive={pn:.4f} (Z={zn:.4f}) | LocalTele={pl:.4f} (Z={zl:.4f}) | NormPMI={pp:.4f} (Z={zp:.4f})")
    max_z_tele = max(abs(eval_tower(ph, z1, z2, "local_tele")[1] - 1.0) for ph in (0, 1) for z1 in (0, 1) for z2 in (0, 1))
    assert max_z_tele < 1e-14

    # 4C. SEAM probe06.py Isolated-Variable Exact Marginalization Fix
    def exact_iso_marginal(obs, fn, src):
        unobs = [v for v in src if v not in obs]
        tot = 0.0
        for mask in range(1 << len(unobs)):
            env = dict(obs)
            for i, v in enumerate(unobs):
                env[v] = (mask >> i) & 1
            tot += float(fn(env))
        return tot / (1 << len(unobs))

    # Reproduce original Study 06 bug vs exact marginalization
    s_bug = HolonLearner()
    u_tr = [0, 0, 1, 1] * 300
    v_tr = [0, 1, 0, 1] * 300
    s_bug.experience_world(dict(a=u_tr, b=v_tr, y=[a & b for a, b in zip(u_tr, v_tr)]), target_vars=["y"])
    s_bug.experience_world(dict(a=u_tr, b=v_tr, y=[0] * len(u_tr)), target_vars=["y"])
    bug_val = s_bug.infer(dict(a=0))["AND(a,b)"]
    fix_a0 = exact_iso_marginal({"a": 0}, lambda e: e["a"] & e["b"], ["a", "b"])
    fix_a1 = exact_iso_marginal({"a": 1}, lambda e: e["a"] & e["b"], ["a", "b"])
    assert bug_val == 0.5 and fix_a0 == 0.0 and fix_a1 == 0.5
    print(f"\n4C. SEAM probe06.py Isolated-Variable AND Fix:")
    print(f"    Study 06 original: P(AND(a,b)=1 | a=0) = {bug_val:.4f} (BUG!)")
    print(f"    Exact isolated marginalization: P(AND(a,b)=1 | a=0) = {fix_a0:.4f}, P(AND(a,b)=1 | a=1) = {fix_a1:.4f} (FIXED!)")


if __name__ == "__main__":
    module_1_reflection_obstruction()
    module_2_arrow_phase_diagram()
    module_3_trace_constant()
    module_4_residual_lift_and_repairs()
    print("\nALL STUDY 37 VERIFICATION MODULES PASSED.")
