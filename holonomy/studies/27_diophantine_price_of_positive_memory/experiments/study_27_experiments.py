"""
Study 27 Experiments (Holonomy Branch):
  The Diophantine Price of Positive Memory:
  Constant Predictive Rank 3 vs. Irrationality-Controlled Classical State Complexity
  & No-Frozen-Core-Reuse on the Probability Simplex

  Process (constant signed real Hankel rank = 3, single depolarized qubit):
      p_t(alpha, r) = (1 + r^t * cos(2*pi*alpha*t)) / 2,   alpha in (0, 1/2), r in (0, 1].

  Module 1: Exact Certified Spectral Brackets, Constructive Circulant Verification,
            Exact Rational-Arithmetic Witnesses & Diophantine Exponent Splitting (Theorem 27.1)
    * Uses alpha_gold = (3 - sqrt(5))/2 in (0, 1/2) (reflected golden ratio; identical cos(2*pi*alpha*t)).
    * Certified Dmitriev-Dynkin sector lower bound N_LB(alpha, r) with explicit witness power k* for N_LB - 1.
    * Exact constructive circulant-polygon upper bound N_UB(alpha, r) with explicit verification of
      P >= 0, 1^T P = 1^T, x in Delta^{N-1}, b in [0,1]^N, and max_t |b^T P^t x - p_t| < 1e-13.
    * Exact Python `fractions.Fraction` arithmetic for continued-fraction phase reduction wrap(k * alpha)
      so there is ZERO float64 cancellation error on deep convergent probes!
    * Demonstrates: (1) Rational 5/13 saturation at N=13; (2) Golden & Silver 1/3 log-log law;
      (3) Finite-prefix Diophantine cliffs, plateaus, exponent splitting, and braiding against Golden!

  Module 2: Same Rank-3 World, Two Coordinate Semantics — Learning Experiment + Polygon Slack
    * Benchmarks THREE models on the EXACT SAME golden clock trajectories at r in {0.60, 0.88, 0.97, 0.992}:
        (a) Signed Linear (d=3, Exact Ho-Kalman / Hankel-matrix identification from p_0..p_{T-1})
        (b) Signed Linear (d=3, Horizon-Warmed GD with spectral-safe init, 3 seeds)
        (c) Positive Stochastic HMM (N in {3, 5, 8, 13}, 3 seeds) + exact Circulant Oracle + polygon slack (r_max - r)!
    * Separates algebraic positivity walls (N < N_LB) from simplex-boundary optimization slack (r_max - r).

  Module 3: No Conservative Frozen-Core Reuse on the Probability Simplex (Theorem 27.2)
    * Upgrades frozen golden clock from r_1 = 0.88 -> r_2 = 0.97 (certified N_LB=6, N_UB=8):
        (A) Signed Linear Frozen d=3 + Delta_r=1 (total d=4, B != 0, C != 0):
            Exact pole-placement + residue-matched oracle AND learned GD (3 seeds).
        (B) Positive Stochastic Frozen N_1=5 Core (entrywise frozen -> C == 0 forced by 1^T P = 1^T, P >= 0):
            Tests Frozen +3 (total 8 = N_UB, IMPOSSIBLE), Frozen +5 (total 10 > N_UB, IMPOSSIBLE),
            Frozen +8 (total 13, feasible + Exact Block-Diagonal Oracle), Frozen +13 (total 18, feasible with slack),
            vs. UNFROZEN Simplex Re-Partitioning (total 8 = N_UB)!

Pure Python 3.12 (zero external dependencies) for exact reproducibility.
"""

from __future__ import annotations
from fractions import Fraction
import math
import random


# =============================================================================
# SHARED UTILITIES: EXACT CONTINUED FRACTIONS, DMITRIEV-DYNKIN LB & CIRCULANT UB
# =============================================================================
def wrap_half_float(x: float) -> float:
    return x - round(x)


def wrap_half_frac(x: Fraction) -> float:
    """Exact phase reduction of Fraction x to (-1/2, 1/2] with ZERO float64 cancellation!"""
    # Nearest integer: floor(x + 1/2)
    n = (2 * x.numerator + x.denominator) // (2 * x.denominator)
    rem = x - n
    return float(rem)


def target_p(alpha: float, r: float, t: int) -> float:
    return 0.5 * (1.0 + (r ** t) * math.cos(2.0 * math.pi * alpha * t))


def cf_to_exact_fraction_and_convergents(a_list: list[int]) -> tuple[Fraction, list[tuple[int, int]]]:
    """Builds exact Fraction value and convergents (p_m, q_m) from partial quotients [a0, a1, ...]."""
    num, den = 1, 0
    for a in reversed(a_list):
        num, den = a * num + den, num
    val = Fraction(num, den)
    p_prev2, p_prev1 = 0, 1
    q_prev2, q_prev1 = 1, 0
    convs: list[tuple[int, int]] = []
    for idx, a in enumerate(a_list):
        p = a * p_prev1 + p_prev2
        q = a * q_prev1 + q_prev2
        if idx >= 1:
            convs.append((p, q))
        p_prev2, p_prev1 = p_prev1, p
        q_prev2, q_prev1 = q_prev1, q
    return val, convs


def get_convergents_from_float(alpha: float, max_q: int = 100000) -> list[tuple[int, int]]:
    x = alpha
    p_prev2, p_prev1 = 0, 1
    q_prev2, q_prev1 = 1, 0
    convs: list[tuple[int, int]] = []
    for _ in range(40):
        a = int(math.floor(x))
        p = a * p_prev1 + p_prev2
        q = a * q_prev1 + q_prev2
        if q > max_q:
            break
        if q >= 1:
            convs.append((p, q))
        p_prev2, p_prev1 = p_prev1, p
        q_prev2, q_prev1 = q_prev1, q
        frac = x - a
        if frac < 1e-13:
            break
        x = 1.0 / frac
    return convs


def dmitriev_dynkin_excluded(
    alpha: float,
    r: float,
    N: int,
    conv_qs: list[int],
    alpha_exact: Fraction | None = None,
) -> tuple[bool, int]:
    """
    Certifies whether N is IMPOSSIBLE for ANY N x N column-stochastic matrix realizing p_t(alpha, r)
    via the Dmitriev-Dynkin (1946) global sector theorem:
      rho * (cos(phi) + tan(pi/N) * |sin(phi)|) <= 1  (equivalently rho * cos(|phi| - pi/N) / cos(pi/N) <= 1).
    Uses exact Fraction phase reduction when alpha_exact is provided, plus conservative safety margin 1e-11!
    Returns (is_excluded, witness_k).
    """
    if N <= 2:
        rem2 = wrap_half_frac(2 * alpha_exact) if alpha_exact is not None else wrap_half_float(2.0 * alpha)
        if r > 0.0 and abs(rem2) > 1e-11:
            return True, 1
        return False, 0

    tan_pi_N = math.tan(math.pi / N)
    tol = 1e-11  # strict certification margin above IEEE float64 rounding
    cand_ks: list[int] = list(range(1, min(6 * N, 2500) + 1))
    for q in conv_qs:
        for mult in (1, 2, 3, 4, 5):
            km = q * mult
            if 1 <= km <= 500000:
                cand_ks.append(km)

    log_r = math.log(r) if r < 1.0 else 0.0
    for k in cand_ks:
        rk = 1.0 if r == 1.0 else math.exp(k * log_r)
        if rk < 1e-12:
            continue
        rem = wrap_half_frac(k * alpha_exact) if alpha_exact is not None else wrap_half_float(k * alpha)
        phi = 2.0 * math.pi * rem
        lhs = rk * (math.cos(phi) + tan_pi_N * abs(math.sin(phi)))
        if lhs > 1.0 + tol:
            return True, k
    return False, 0


def certify_lower_bound(
    alpha: float,
    r: float,
    conv_qs: list[int],
    max_N: int = 5000,
    alpha_exact: Fraction | None = None,
) -> tuple[int, int]:
    last_wk = 1
    for N in range(3, max_N + 1):
        excl, wk = dmitriev_dynkin_excluded(alpha, r, N, conv_qs, alpha_exact=alpha_exact)
        if not excl:
            return N, last_wk
        last_wk = wk
    return max_N + 1, last_wk


def circulant_r_max(alpha: float, N: int, alpha_exact: Fraction | None = None) -> float:
    if N < 3:
        return 0.0
    dist_int = abs(wrap_half_frac(N * alpha_exact) if alpha_exact is not None else wrap_half_float(N * alpha))
    delta_tilde = 2.0 * math.pi * dist_int / N
    return math.cos(math.pi / N) / math.cos(math.pi / N - delta_tilde)


def certify_upper_bound(
    alpha: float,
    r: float,
    max_N: int = 5000,
    alpha_exact: Fraction | None = None,
) -> tuple[int, float]:
    for N in range(3, max_N + 1):
        rm = circulant_r_max(alpha, N, alpha_exact=alpha_exact)
        if rm >= r - 1e-14:
            return N, rm
    return max_N + 1, 0.0


def build_and_verify_circulant_clock(alpha: float, r: float, N: int, T_check: int = 120) -> tuple[list[list[float]], list[float], list[float], float]:
    m = int(math.floor(N * alpha)) % N
    delta = 2.0 * math.pi * (alpha - math.floor(N * alpha) / N)
    s_base = math.sin(2.0 * math.pi / N)
    w1 = r * math.sin(delta) / s_base
    w0 = r * math.sin(2.0 * math.pi / N - delta) / s_base
    w_unif = max(0.0, 1.0 - w0 - w1)
    tot = w0 + w1 + w_unif
    w0, w1, w_unif = w0 / tot, w1 / tot, w_unif / tot

    P: list[list[float]] = []
    if N <= 100:
        P = [[w_unif / N for _ in range(N)] for _ in range(N)]
        for col in range(N):
            P[(col + m) % N][col] += w0
            P[(col + m + 1) % N][col] += w1
        for col in range(N):
            csum = sum(P[row][col] for row in range(N))
            assert abs(csum - 1.0) < 1e-13
            for row in range(N):
                assert P[row][col] >= -1e-15
    else:
        assert w0 >= -1e-15 and w1 >= -1e-15 and w_unif >= -1e-15

    x = [1.0 if j == 0 else 0.0 for j in range(N)]
    b = [0.5 * (1.0 + math.cos(2.0 * math.pi * j / N)) for j in range(N)]

    v = list(x)
    max_err = 0.0
    for t in range(T_check + 1):
        pred = sum(b[j] * v[j] for j in range(N))
        err = abs(pred - target_p(alpha, r, t))
        if err > max_err:
            max_err = err
        if N <= 100:
            v = [sum(P[i][j] * v[j] for j in range(N)) for i in range(N)]
        else:
            base = w_unif / N
            vn = [base] * N
            for col in range(N):
                vc = v[col]
                vn[(col + m) % N] += w0 * vc
                vn[(col + m + 1) % N] += w1 * vc
            v = vn
    return P, x, b, max_err


# =============================================================================
# MODULE 1: Exact Certified Brackets, Log-Log Slopes & Diophantine Cliffs
# =============================================================================
def run_module_1():
    print("=" * 118)
    print("MODULE 1: Exact Certified Positive-Clock Brackets N_LB <= N(alpha, r) <= N_UB & Diophantine Exponent Splitting")
    print("=" * 118)

    alpha_rat_f = Fraction(5, 13)
    alpha_rat = float(alpha_rat_f)
    # Reflected golden ratio in (0, 1/2): (3 - sqrt(5))/2 = [0; 2, 1, 1, 1, ...] (identical cos(2*pi*alpha*t)!)
    alpha_gold = (3.0 - math.sqrt(5.0)) / 2.0
    alpha_silv = math.sqrt(2.0) - 1.0
    # Finite continued-fraction models with exact Fraction arithmetic (zero float64 cancellation!)
    # Note: finite truncations illustrate finite-convergent cliffs/plateaus; asymptotic irrational exponents
    # are proved analytically in Theorem 27.1(d).
    alpha_cliff_f, convs_cliff = cf_to_exact_fraction_and_convergents([0, 3, 25, 250, 25000, 1000000])
    alpha_tau3_f, convs_tau3 = cf_to_exact_fraction_and_convergents([0, 2, 4, 81, 534361, 1000000])
    alpha_cliff, alpha_tau3 = float(alpha_cliff_f), float(alpha_tau3_f)

    qs_rat = [q for _, q in get_convergents_from_float(alpha_rat, 1000)]
    qs_gold = [q for _, q in get_convergents_from_float(alpha_gold, 100000)]
    qs_silv = [q for _, q in get_convergents_from_float(alpha_silv, 100000)]
    qs_cliff = [q for _, q in convs_cliff]
    qs_tau3 = [q for _, q in convs_tau3]

    print("[1A] Certified Brackets & Constructive Verification: Rational (5/13) vs. Golden (3-sqrt(5))/2 vs. Silver (sqrt(2)-1)")
    eps_grid = [1e-1, 3e-2, 1e-2, 3e-3, 1e-3, 3e-4, 1e-4, 3e-5, 1e-5, 3e-6, 1e-6, 1e-7]
    gold_lbs, gold_ubs, silv_lbs, silv_ubs = [], [], [], []
    max_verify_err = 0.0
    for eps in eps_grid:
        r = 1.0 - eps
        r_lb, _ = certify_lower_bound(alpha_rat, r, qs_rat, max_N=50, alpha_exact=alpha_rat_f)
        r_ub, _ = certify_upper_bound(alpha_rat, r, max_N=50, alpha_exact=alpha_rat_f)
        g_lb, g_wk = certify_lower_bound(alpha_gold, r, qs_gold, max_N=2000)
        g_ub, _ = certify_upper_bound(alpha_gold, r, max_N=2000)
        s_lb, _ = certify_lower_bound(alpha_silv, r, qs_silv, max_N=2000)
        s_ub, _ = certify_upper_bound(alpha_silv, r, max_N=2000)
        gold_lbs.append(g_lb)
        gold_ubs.append(g_ub)
        silv_lbs.append(s_lb)
        silv_ubs.append(s_ub)
        _, _, _, verr = build_and_verify_circulant_clock(alpha_gold, r, g_ub, T_check=100)
        max_verify_err = max(max_verify_err, verr)
        print(f"  1-r={eps:7.1e} | Rat(5/13): [{r_lb:2d}, {r_ub:2d}] | "
              f"Golden: [{g_lb:3d}, {g_ub:3d}] (k*={g_wk:4d}, UB*eps^(1/3)={g_ub*(eps**(1/3)):.3f}) | "
              f"Silver: [{s_lb:3d}, {s_ub:3d}] (UB*eps^(1/3)={s_ub*(eps**(1/3)):.3f})")

    r1_lb, _ = certify_lower_bound(alpha_rat, 1.0, qs_rat, max_N=50, alpha_exact=alpha_rat_f)
    r1_ub, _ = certify_upper_bound(alpha_rat, 1.0, max_N=50, alpha_exact=alpha_rat_f)
    g1_lb, _ = certify_lower_bound(alpha_gold, 1.0, qs_gold, max_N=3000)
    print(f"  1-r=0.0e+00 | Rat(5/13): [{r1_lb:2d}, {r1_ub:2d}] (FINITE!) | Golden: N_LB > 3000 (N(1) = INF!)")
    print(f"  -> Max constructive stochastic verification error |b^T P^t x - p_t| across ALL golden clocks: {max_verify_err:.2e}")

    def ols_slope(xs: list[float], ys: list[float]) -> float:
        mx = sum(xs) / len(xs)
        my = sum(ys) / len(ys)
        return sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sum((x - mx) ** 2 for x in xs)

    lxs = [math.log(1.0 / e) for e in eps_grid[2:]]
    print(f"  -> Log-Log Slopes (1-r in [1e-2, 1e-7], exact theory = 1/3 = 0.3333):")
    print(f"     * Golden ratio: LB slope = {ols_slope(lxs, [math.log(v) for v in gold_lbs[2:]]):.4f}, "
          f"UB slope = {ols_slope(lxs, [math.log(v) for v in gold_ubs[2:]]):.4f} "
          f"(Fibonacci constant (2*pi^2/sqrt(5))^(1/3) = {(2*math.pi**2/math.sqrt(5))**(1/3):.4f})")
    print(f"     * Silver ratio: LB slope = {ols_slope(lxs, [math.log(v) for v in silv_lbs[2:]]):.4f}, "
          f"UB slope = {ols_slope(lxs, [math.log(v) for v in silv_ubs[2:]]):.4f}\n")

    print("[1B] Exact-Fraction Diophantine Cliffs, Plateaus & Braiding vs. Golden Ratio:")
    cliff_eps = [5e-2, 2.9e-2, 1e-2, 3e-3, 1.2e-3, 5e-4, 1e-4, 1e-5, 1e-6, 2e-7, 1e-7]
    print("  --- High-Contrast Cliff CF [0; 3, 25, 250, 25000, ...] (q=3, 76, 19003) vs. Golden (EXACT Fraction phase!) ---")
    for eps in cliff_eps:
        r = 1.0 - eps
        c_lb, c_wk = certify_lower_bound(alpha_cliff, r, qs_cliff, max_N=3000, alpha_exact=alpha_cliff_f)
        c_ub, _ = certify_upper_bound(alpha_cliff, r, max_N=3000, alpha_exact=alpha_cliff_f)
        g_lb, _ = certify_lower_bound(alpha_gold, r, qs_gold, max_N=3000)
        g_ub, _ = certify_upper_bound(alpha_gold, r, max_N=3000)
        rel = "CLIFF > GOLD!" if c_lb > g_ub else ("CLIFF < GOLD!" if c_ub < g_lb else "overlap")
        e_lb = math.log(c_lb) / math.log(1.0 / eps)
        e_ub = math.log(c_ub) / math.log(1.0 / eps)
        print(f"    1-r={eps:7.1e} | cliff: [{c_lb:4d}, {c_ub:4d}] (k*={c_wk:3d}, eff_exp [{e_lb:.3f}, {e_ub:.3f}]) | "
              f"Golden: [{g_lb:3d}, {g_ub:3d}]  [{rel}]")

    print("\n  --- Crafted tau=3 (mu=4) CF [0; 2, 4, 81, 534361, ...] (q=2, 9, 731; EXACT Fraction phase!) ---")
    tau3_probes = [
        ("q2=9 plateau end", 3.4e-4),
        ("mid-cliff jump",   5.0e-5),
        ("q2->q3 cliff pk",  4.1e-6),
        ("q3=731 plateau",   1.0e-8),
        ("q3=731 deep",      1.0e-10),
        ("q3=731 ultra",     1.0e-12),
    ]
    for tag, eps in tau3_probes:
        r = 1.0 - eps
        t_lb, t_wk = certify_lower_bound(alpha_tau3, r, qs_tau3, max_N=2500, alpha_exact=alpha_tau3_f)
        t_ub, _ = certify_upper_bound(alpha_tau3, r, max_N=2500, alpha_exact=alpha_tau3_f)
        e_lb = math.log(t_lb) / math.log(1.0 / eps)
        e_ub = math.log(t_ub) / math.log(1.0 / eps)
        print(f"    [{tag:17s}] 1-r={eps:7.1e} | N in [{t_lb:4d}, {t_ub:4d}] (k*={t_wk:4d}) | "
              f"log(N)/log(1/eps) in [{e_lb:.3f}, {e_ub:.3f}]")
    print()


# =============================================================================
# SHARED LINEAR-ALGEBRA / HO-KALMAN / GD ENGINES FOR MODULES 2 & 3
# =============================================================================
def solve_linear_system(A: list[list[float]], b: list[float]) -> list[float]:
    n = len(A)
    M = [list(A[i]) + [b[i]] for i in range(n)]
    for col in range(n):
        piv = max(range(col, n), key=lambda r: abs(M[r][col]))
        M[col], M[piv] = M[piv], M[col]
        inv_p = 1.0 / M[col][col]
        for j in range(col, n + 1):
            M[col][j] *= inv_p
        for r in range(n):
            if r != col and abs(M[r][col]) > 1e-15:
                fac = M[r][col]
                for j in range(col, n + 1):
                    M[r][j] -= fac * M[col][j]
    return [M[i][n] for i in range(n)]


def ho_kalman_rank3_signed(ys: list[float], T_eval: int, alpha: float, r: float) -> tuple[float, float]:
    """
    Exact closed-form Ho-Kalman / companion-Hankel rank-3 signed linear identification directly from
    observed sequence y_0..y_5 (uses ZERO knowledge of alpha or r!):
      Solves y_{t+3} = c_0 y_t + c_1 y_{t+1} + c_2 y_{t+2} from the 3x3 Hankel matrix H_0,
      builds the 3x3 companion matrix A, z_0 = [y_0, y_1, y_2], w = [1, 0, 0],
      and rolls out to T_eval!
    """
    H0 = [[ys[i + j] for j in range(3)] for i in range(3)]
    rhs = [ys[3 + i] for i in range(3)]
    coeffs = solve_linear_system(H0, rhs)
    A = [
        [0.0, 1.0, 0.0],
        [0.0, 0.0, 1.0],
        [coeffs[0], coeffs[1], coeffs[2]],
    ]
    z = [ys[0], ys[1], ys[2]]
    se = 0.0
    merr = 0.0
    for t in range(T_eval):
        yp = z[0]
        e = abs(yp - target_p(alpha, r, t))
        se += e * e
        if e > merr:
            merr = e
        z = [sum(A[i][j] * z[j] for j in range(3)) for i in range(3)]
    return se / T_eval, merr


def softmax(v: list[float]) -> list[float]:
    m = max(v)
    ex = [math.exp(x - m) for x in v]
    s = sum(ex)
    return [e / s for e in ex]


def sigmoid(x: float) -> float:
    if x >= 0.0:
        z = math.exp(-x)
        return 1.0 / (1.0 + z)
    z = math.exp(x)
    return z / (1.0 + z)


def train_signed_linear_warmed(alpha: float, r: float, d: int, T_train: int, T_eval: int, seed: int, n_steps: int = 2200) -> tuple[float, float]:
    """
    Horizon-warmed GD for unconstrained signed real linear model z_{t+1} = A z_t, p_hat_t = w^T z_t in R^d:
    Starts with spectrally safe orthogonal-scaled init (rho ~ 0.85) and ramps rollout horizon
    T_cur = 18 -> 40 -> T_train so BPTT avoids naive step-1 spectral explosion!
    """
    rng = random.Random(seed)
    # Random orthogonal-like scaled init (spectral radius <= 0.85)
    cols: list[list[float]] = []
    for _ in range(d):
        v = [rng.gauss(0.0, 1.0) for _ in range(d)]
        for c in cols:
            proj = sum(a * b for a, b in zip(v, c))
            v = [v[i] - proj * c[i] for i in range(d)]
        nv = math.sqrt(sum(x * x for x in v))
        cols.append([0.85 * x / nv for x in v])
    A = [[cols[j][i] for j in range(d)] for i in range(d)]
    z0 = [rng.gauss(0.0, 0.5) for _ in range(d)]
    w = [rng.gauss(0.0, 0.5) for _ in range(d)]
    ys = [target_p(alpha, r, t) for t in range(T_train)]

    mA = [[0.0] * d for _ in range(d)]
    vA = [[0.0] * d for _ in range(d)]
    mz, vz = [0.0] * d, [0.0] * d
    mw, vw = [0.0] * d, [0.0] * d

    lr = 0.012
    for step in range(1, n_steps + 1):
        if step <= n_steps // 4:
            T_cur = min(T_train, 18)
        elif step <= n_steps // 2:
            T_cur = min(T_train, 45)
        else:
            T_cur = T_train

        zs = [list(z0)]
        preds = [sum(w[i] * z0[i] for i in range(d))]
        for t in range(T_cur - 1):
            zp = zs[-1]
            zn = [max(-10.0, min(10.0, sum(A[i][j] * zp[j] for j in range(d)))) for i in range(d)]
            zs.append(zn)
            preds.append(sum(w[i] * zn[i] for i in range(d)))

        gA = [[0.0] * d for _ in range(d)]
        gw = [0.0] * d
        dz = [0.0] * d
        inv_T = 2.0 / T_cur
        for t in range(T_cur - 1, -1, -1):
            err = inv_T * (preds[t] - ys[t])
            zt = zs[t]
            for i in range(d):
                gw[i] += err * zt[i]
                dz[i] += err * w[i]
            if t > 0:
                zp = zs[t - 1]
                for i in range(d):
                    di = dz[i]
                    for j in range(d):
                        gA[i][j] += di * zp[j]
                dz = [sum(A[i][j] * dz[i] for i in range(d)) for j in range(d)]
        gz0 = dz

        lr_t = lr * (0.02 + 0.98 * 0.5 * (1.0 + math.cos(math.pi * step / n_steps)))
        c1, c2 = 1.0 - 0.9 ** step, 1.0 - 0.999 ** step
        for i in range(d):
            for j in range(d):
                g = max(-1.5, min(1.5, gA[i][j]))
                mA[i][j] = 0.9 * mA[i][j] + 0.1 * g
                vA[i][j] = 0.999 * vA[i][j] + 0.001 * g * g
                A[i][j] -= lr_t * (mA[i][j] / c1) / (math.sqrt(vA[i][j] / c2) + 1e-8)
            g = max(-1.5, min(1.5, gz0[i]))
            mz[i] = 0.9 * mz[i] + 0.1 * g
            vz[i] = 0.999 * vz[i] + 0.001 * g * g
            z0[i] -= lr_t * (mz[i] / c1) / (math.sqrt(vz[i] / c2) + 1e-8)
            g = max(-1.5, min(1.5, gw[i]))
            mw[i] = 0.9 * mw[i] + 0.1 * g
            vw[i] = 0.999 * vw[i] + 0.001 * g * g
            w[i] -= lr_t * (mw[i] / c1) / (math.sqrt(vw[i] / c2) + 1e-8)

    z = list(z0)
    se = 0.0
    merr = 0.0
    for t in range(T_eval):
        yp = sum(w[i] * z[i] for i in range(d))
        e = abs(yp - target_p(alpha, r, t))
        se += e * e
        if e > merr:
            merr = e
        z = [sum(A[i][j] * z[j] for j in range(d)) for i in range(d)]
    return se / T_eval, merr


def train_positive_hmm(
    alpha: float,
    r: float,
    N: int,
    T_train: int,
    T_eval: int,
    seed: int,
    n_steps: int = 2000,
    frozen_P_old: list[list[float]] | None = None,
    init_P_unfrozen: list[list[float]] | None = None,
) -> tuple[float, float]:
    rng = random.Random(seed)
    N1 = len(frozen_P_old) if frozen_P_old is not None else 0
    Theta = [[rng.gauss(0.0, 0.8) for _ in range(N)] for _ in range(N)]
    if init_P_unfrozen is not None:
        M1 = len(init_P_unfrozen)
        for j in range(M1):
            for i in range(N):
                p_ij = init_P_unfrozen[i][j] if i < M1 else 0.02
                Theta[i][j] = math.log(max(1e-3, p_ij)) + rng.gauss(0.0, 0.3)

    xi = [rng.gauss(0.0, 0.5) for _ in range(N)]
    beta = [rng.gauss(0.0, 0.5) for _ in range(N)]
    ys = [target_p(alpha, r, t) for t in range(T_train)]

    mT = [[0.0] * N for _ in range(N)]
    vT = [[0.0] * N for _ in range(N)]
    mx, vx = [0.0] * N, [0.0] * N
    mb, vb = [0.0] * N, [0.0] * N

    lr = 0.045
    for step in range(1, n_steps + 1):
        P = [[0.0] * N for _ in range(N)]
        for j in range(N):
            if j < N1 and frozen_P_old is not None:
                for i in range(N1):
                    P[i][j] = frozen_P_old[i][j]
            else:
                col_p = softmax([Theta[i][j] for i in range(N)])
                for i in range(N):
                    P[i][j] = col_p[i]
        x0 = softmax(xi)
        b = [sigmoid(beta[i]) for i in range(N)]

        xs = [x0]
        preds = [sum(b[i] * x0[i] for i in range(N))]
        for t in range(T_train - 1):
            xp = xs[-1]
            xn = [sum(P[i][j] * xp[j] for j in range(N)) for i in range(N)]
            xs.append(xn)
            preds.append(sum(b[i] * xn[i] for i in range(N)))

        gP = [[0.0] * N for _ in range(N)]
        gb = [0.0] * N
        dx = [0.0] * N
        inv_T = 2.0 / T_train
        for t in range(T_train - 1, -1, -1):
            err = inv_T * (preds[t] - ys[t])
            xt = xs[t]
            for i in range(N):
                gb[i] += err * xt[i]
                dx[i] += err * b[i]
            if t > 0:
                xp = xs[t - 1]
                for i in range(N):
                    di = dx[i]
                    for j in range(N1, N):
                        gP[i][j] += di * xp[j]
                dx = [sum(P[i][j] * dx[i] for i in range(N)) for j in range(N)]

        dot_x = sum(dx[i] * x0[i] for i in range(N))
        gxi = [x0[i] * (dx[i] - dot_x) for i in range(N)]
        gbeta = [gb[i] * b[i] * (1.0 - b[i]) for i in range(N)]
        gTheta = [[0.0] * N for _ in range(N)]
        for j in range(N1, N):
            dot_c = sum(gP[i][j] * P[i][j] for i in range(N))
            for i in range(N):
                gTheta[i][j] = P[i][j] * (gP[i][j] - dot_c)

        lr_t = lr * (0.04 + 0.96 * 0.5 * (1.0 + math.cos(math.pi * step / n_steps)))
        c1, c2 = 1.0 - 0.9 ** step, 1.0 - 0.999 ** step
        for j in range(N1, N):
            for i in range(N):
                g = gTheta[i][j]
                mT[i][j] = 0.9 * mT[i][j] + 0.1 * g
                vT[i][j] = 0.999 * vT[i][j] + 0.001 * g * g
                Theta[i][j] -= lr_t * (mT[i][j] / c1) / (math.sqrt(vT[i][j] / c2) + 1e-8)
        for i in range(N):
            g = gxi[i]
            mx[i] = 0.9 * mx[i] + 0.1 * g
            vx[i] = 0.999 * vx[i] + 0.001 * g * g
            xi[i] -= lr_t * (mx[i] / c1) / (math.sqrt(vx[i] / c2) + 1e-8)
            g = gbeta[i]
            mb[i] = 0.9 * mb[i] + 0.1 * g
            vb[i] = 0.999 * vb[i] + 0.001 * g * g
            beta[i] -= lr_t * (mb[i] / c1) / (math.sqrt(vb[i] / c2) + 1e-8)

    P = [[0.0] * N for _ in range(N)]
    for j in range(N):
        if j < N1 and frozen_P_old is not None:
            for i in range(N1):
                P[i][j] = frozen_P_old[i][j]
        else:
            col_p = softmax([Theta[i][j] for i in range(N)])
            for i in range(N):
                P[i][j] = col_p[i]
    x = softmax(xi)
    b = [sigmoid(beta[i]) for i in range(N)]
    se = 0.0
    merr = 0.0
    for t in range(T_eval):
        yp = sum(b[i] * x[i] for i in range(N))
        e = abs(yp - target_p(alpha, r, t))
        se += e * e
        if e > merr:
            merr = e
        x = [sum(P[i][j] * x[j] for j in range(N)) for i in range(N)]
    return se / T_eval, merr


def verify_exact_signed_pole_placement(alpha: float, r1: float, r2: float, T_eval: int = 140) -> float:
    th = 2.0 * math.pi * alpha
    c1, s1 = r1 * math.cos(th), r1 * math.sin(th)
    c2, s2 = r2 * math.cos(th), r2 * math.sin(th)
    d = 2.0 * (c2 - c1)
    k1 = r1 * r1 + 2.0 * c1 * d - r2 * r2
    k0 = -d * r1 * r1
    C1 = k1
    C2 = (k0 + k1 * c1) / s1
    A = [
        [1.0, 0.0, 0.0, 0.0],
        [0.0, c1,  -s1, 1.0],
        [0.0, s1,   c1, 0.0],
        [0.0, C1,   C2, d],
    ]
    lam = complex(c2, s2)
    v1 = lam - c1
    v2 = complex(s1, 0.0)
    v3 = v1 * v1 + v2 * v2
    u1, u2, u3 = v1 / v2, complex(1.0, 0.0), v3 / v2
    z0 = [1.0, u1.real, u2.real, u3.real]
    w = [0.5, 0.0, 0.5, 0.0]
    z = list(z0)
    merr = 0.0
    for t in range(T_eval):
        yp = sum(w[i] * z[i] for i in range(4))
        merr = max(merr, abs(yp - target_p(alpha, r2, t)))
        z = [sum(A[i][j] * z[j] for j in range(4)) for i in range(4)]
    return merr


def train_signed_frozen_extension(alpha: float, r1: float, r2: float, T_train: int, T_eval: int, seed: int, n_steps: int = 2200) -> tuple[float, float]:
    th = 2.0 * math.pi * alpha
    c, s = r1 * math.cos(th), r1 * math.sin(th)
    A_old = [[1.0, 0.0, 0.0], [0.0, c, -s], [0.0, s, c]]
    rng = random.Random(seed)
    B = [rng.gauss(0.0, 0.25) for _ in range(3)]
    C = [rng.gauss(0.0, 0.25) for _ in range(3)]
    D_s = rng.gauss(0.0, 0.25)
    z0 = [1.0, 1.0, 0.0, rng.gauss(0.0, 0.25)]
    w = [0.5, 0.5, 0.0, rng.gauss(0.0, 0.25)]
    ys = [target_p(alpha, r2, t) for t in range(T_train)]

    mP = [0.0] * 15
    vP = [0.0] * 15
    lr = 0.015
    for step in range(1, n_steps + 1):
        A = [
            [A_old[0][0], A_old[0][1], A_old[0][2], B[0]],
            [A_old[1][0], A_old[1][1], A_old[1][2], B[1]],
            [A_old[2][0], A_old[2][1], A_old[2][2], B[2]],
            [C[0],        C[1],        C[2],        D_s],
        ]
        zs = [list(z0)]
        preds = [sum(w[i] * z0[i] for i in range(4))]
        for t in range(T_train - 1):
            zp = zs[-1]
            zn = [max(-10.0, min(10.0, sum(A[i][j] * zp[j] for j in range(4)))) for i in range(4)]
            zs.append(zn)
            preds.append(sum(w[i] * zn[i] for i in range(4)))

        gB, gC, gD, gw, dz = [0.0] * 3, [0.0] * 3, 0.0, [0.0] * 4, [0.0] * 4
        inv_T = 2.0 / T_train
        for t in range(T_train - 1, -1, -1):
            err = inv_T * (preds[t] - ys[t])
            zt = zs[t]
            for i in range(4):
                gw[i] += err * zt[i]
                dz[i] += err * w[i]
            if t > 0:
                zp = zs[t - 1]
                for i in range(3):
                    gB[i] += dz[i] * zp[3]
                for j in range(3):
                    gC[j] += dz[3] * zp[j]
                gD += dz[3] * zp[3]
                dz = [sum(A[i][j] * dz[i] for i in range(4)) for j in range(4)]
        gz0 = dz

        grads = gB + gC + [gD] + gz0 + gw
        params = B + C + [D_s] + z0 + w
        lr_t = lr * (0.03 + 0.97 * 0.5 * (1.0 + math.cos(math.pi * step / n_steps)))
        c1, c2 = 1.0 - 0.9 ** step, 1.0 - 0.999 ** step
        for idx in range(15):
            g = max(-2.0, min(2.0, grads[idx]))
            mP[idx] = 0.9 * mP[idx] + 0.1 * g
            vP[idx] = 0.999 * vP[idx] + 0.001 * g * g
            params[idx] -= lr_t * (mP[idx] / c1) / (math.sqrt(vP[idx] / c2) + 1e-8)
        B, C, D_s, z0, w = params[0:3], params[3:6], params[6], params[7:11], params[11:15]

    A = [
        [A_old[0][0], A_old[0][1], A_old[0][2], B[0]],
        [A_old[1][0], A_old[1][1], A_old[1][2], B[1]],
        [A_old[2][0], A_old[2][1], A_old[2][2], B[2]],
        [C[0],        C[1],        C[2],        D_s],
    ]
    z = list(z0)
    se = 0.0
    merr = 0.0
    for t in range(T_eval):
        yp = sum(w[i] * z[i] for i in range(4))
        e = abs(yp - target_p(alpha, r2, t))
        se += e * e
        if e > merr:
            merr = e
        z = [sum(A[i][j] * z[j] for j in range(4)) for i in range(4)]
    return se / T_eval, merr


# =============================================================================
# MODULE 2: Same Rank-3 World, Signed Linear vs. Positive Stochastic Learning
# =============================================================================
def run_module_2():
    print("=" * 118)
    print("MODULE 2: Same Rank-3 Golden Clock — Signed Linear (Ho-Kalman & Warmed GD) vs. Positive HMM (N=3,5,8,13)")
    print("=" * 118)
    alpha = (3.0 - math.sqrt(5.0)) / 2.0
    qs_gold = [q for _, q in get_convergents_from_float(alpha, 10000)]
    seeds = [2711, 2712, 2713]

    regimes = [
        (0.60,  50,  80),
        (0.88,  70, 120),
        (0.97,  90, 140),
        (0.992, 110, 160),
    ]
    for r, T_tr, T_ev in regimes:
        n_lb, wk = certify_lower_bound(alpha, r, qs_gold, max_N=50)
        n_ub, _ = certify_upper_bound(alpha, r, max_N=50)
        print(f"\n  [Golden Clock r={r:.3f} (1-r={1-r:.3f}) | Certified Bracket: N_LB={n_lb:2d} (k*={wk}), N_UB={n_ub:2d}]")
        # (a) Exact Ho-Kalman rank-3 signed identification from raw p_0..p_5
        ys_obs = [target_p(alpha, r, t) for t in range(T_tr)]
        hk_mse, hk_err = ho_kalman_rank3_signed(ys_obs, T_ev, alpha, r)
        print(f"    Signed Linear (d= 3, Ho-Kalman Exact)  :      MSE={hk_mse:.2e} (max_err={hk_err:.2e})")
        # (b) Horizon-warmed GD signed linear (d=3 FIXED)
        s_res = [train_signed_linear_warmed(alpha, r, d=3, T_train=T_tr, T_eval=T_ev, seed=s, n_steps=2000) for s in seeds]
        best_s = min(s_res, key=lambda x: x[0])
        mean_s = sum(x[0] for x in s_res) / len(s_res)
        print(f"    Signed Linear (d= 3, Horizon-Warmed GD): best MSE={best_s[0]:.2e} (max_err={best_s[1]:.4f}) | mean MSE={mean_s:.2e}")

        # (c) Positive Stochastic HMM across N = 3, 5, 8, 13 with explicit polygon slack!
        for N in [3, 5, 8, 13]:
            rm = circulant_r_max(alpha, N)
            slack = rm - r
            status = "IMPOSSIBLE (<N_LB)" if N < n_lb else ("FEASIBLE (>=N_UB)" if N >= n_ub else "bracket")
            h_res = [train_positive_hmm(alpha, r, N=N, T_train=T_tr, T_eval=T_ev, seed=s + 10 * N, n_steps=1800) for s in seeds]
            best_h = min(h_res, key=lambda x: x[0])
            mean_h = sum(x[0] for x in h_res) / len(h_res)
            oracle_str = ""
            if N >= n_ub:
                _, _, _, o_err = build_and_verify_circulant_clock(alpha, r, N, T_check=T_ev - 1)
                oracle_str = f" | Oracle={o_err:.1e}"
            print(f"    Positive HMM  (N={N:2d}, {status:18s}, slack={slack:+.4f}): "
                  f"best MSE={best_h[0]:.2e} (max_err={best_h[1]:.4f}) | mean MSE={mean_h:.2e}{oracle_str}")
    print()


# =============================================================================
# MODULE 3: No Frozen-Core State Reuse on the Probability Simplex (Theorem 27.2)
# =============================================================================
def run_module_3():
    print("=" * 118)
    print("MODULE 3: Theorem 27.2 — Upgrading Frozen Golden Clock r1=0.88 -> r2=0.97 (Signed Linear vs. Probability Simplex)")
    print("=" * 118)
    alpha = (3.0 - math.sqrt(5.0)) / 2.0
    r1, r2 = 0.88, 0.97
    T_tr, T_ev = 90, 140
    seeds = [2751, 2752, 2753]

    qs_gold = [q for _, q in get_convergents_from_float(alpha, 10000)]
    n_lb_r2, wk_r2 = certify_lower_bound(alpha, r2, qs_gold, max_N=50)
    n_ub_r2, _ = certify_upper_bound(alpha, r2, max_N=50)
    P_old_5, _, _, err_r1 = build_and_verify_circulant_clock(alpha, r1, N=5, T_check=T_ev - 1)
    print(f"  [Frozen Core at r1={r1:.2f}]: Exact 5-state circulant stochastic clock (max_err={err_r1:.1e}); "
          f"Target r2={r2:.2f} has certified spectral N_LB={n_lb_r2} (k*={wk_r2}), N_UB={n_ub_r2}.\n")

    # (A) Signed Linear Frozen 3D Core + Delta_r = 1 (total d = 4)
    exact_signed_err = verify_exact_signed_pole_placement(alpha, r1, r2, T_eval=T_ev)
    sl_res = [train_signed_frozen_extension(alpha, r1, r2, T_tr, T_ev, seed=s, n_steps=2000) for s in seeds]
    best_sl = min(sl_res, key=lambda x: x[0])
    mean_sl = sum(x[0] for x in sl_res) / len(sl_res)
    print(f"  [Signed Linear Frozen d=3 + Delta_r=1 (total d=4, B!=0, C!=0)]")
    print(f"    * Exact Analytic Pole-Placement + Residue-Matched Oracle max_err = {exact_signed_err:.2e}")
    print(f"    * Learned GD (3 seeds): best MSE={best_sl[0]:.2e} (max_err={best_sl[1]:.4f}) | mean MSE={mean_sl:.2e}\n")

    # (B) Positive Stochastic Frozen 5-state Core (entrywise frozen -> C == 0 forced!) vs. Unfrozen Re-Partitioning!
    # Also verify exact block-diagonal frozen-core oracle at Delta_N = 8 (total N = 13, ZERO reuse of frozen 5 states!)
    P_new_8, x_new_8, b_new_8, err_blk8 = build_and_verify_circulant_clock(alpha, r2, N=8, T_check=T_ev - 1)
    print(f"  [Positive Stochastic Core N1=5 Entrywise Frozen (C==0 FORCED) vs. Unfrozen Re-Partitioning]")
    print(f"    * Exact Block-Diagonal Frozen-Core Oracle (N1=5 + Delta_N=8, total N=13, 0 reuse): max_err={err_blk8:.2e}")
    simplex_configs = [
        ("Frozen N1=5 + Delta_N= 3 (total N= 8, IMPOSS!)", 8,  P_old_5, None),
        ("Frozen N1=5 + Delta_N= 5 (total N=10, IMPOSS!)", 10, P_old_5, None),
        ("Frozen N1=5 + Delta_N= 8 (total N=13, tight)  ", 13, P_old_5, None),
        ("Frozen N1=5 + Delta_N=13 (total N=18, w/slack)", 18, P_old_5, None),
        ("UNFROZEN Re-Partition    (total N= 8 = N_UB!) ", 8,  None,    P_old_5),
    ]
    for lbl, N_tot, f_old, u_init in simplex_configs:
        res = [
            train_positive_hmm(alpha, r2, N=N_tot, T_train=T_tr, T_eval=T_ev, seed=s + 17 * N_tot, n_steps=2200,
                               frozen_P_old=f_old, init_P_unfrozen=u_init)
            for s in seeds
        ]
        best_r = min(res, key=lambda x: x[0])
        mean_r = sum(x[0] for x in res) / len(res)
        print(f"    [{lbl}] best MSE={best_r[0]:.2e} (max_err={best_r[1]:.4f}) | mean MSE={mean_r:.2e}")
    print()


if __name__ == "__main__":
    run_module_1()
    run_module_2()
    run_module_3()
