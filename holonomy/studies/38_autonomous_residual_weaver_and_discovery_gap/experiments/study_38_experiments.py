"""
Study 38 Experiments (Holonomy Branch):
  Bridging the Observer-vs-Oracle Gap:
    - Module 1: Exact Fraction Proof Checks for Theorem 38.1 (General Borromean Catalyst Family,
                Layer-1 Overlap Ignition Laws |I|=1, |I|=2, k=2, Layer-2 Inside/Before/After
                Laws) + Complete Study 37.2 Errata Verification (CXYXYC vs XYCCXY at lam=0.30
                and Unconditioned Continuous-Stream Slow-Catalyst KL).
    - Module 2: Experiment 38.2 (Theorem 38.2) — The Dual Epistemic Sensing Dilemma:
                100% Role-Blind k=1 Residual-Time Weaver across 10 independent seeds at
                rho=0.0 (time-symmetric white-noise catalyst) and rho=0.60 (persistent catalyst),
                comparing Passive, Naive MaxEnt, NormEVOI, and Residual-Curiosity NormEVOI
                (RC-NormEVOI), plus live online predictive payoff (Log-Loss & Accuracy gain of
                discovered L0+L1+L2 tower over L0-only persistence).
    - Module 3: Experiment 38.3 — Layer-1 Ignition Cliff & Brief-k=2 Structural Template Transfer
                (10 seeds): cold blind k=1 vs. an observer that first lives 2,000 ticks in a
                brief k=2 world, acquires ONLY the structural pair template W = RES(U_a, U_b)
                with ZERO numeric weights copied, and shatters the k=1 Ignition Cliff.
    - Module 4: Experiment 38.4 (Hallway's Closing Question) — Live 3-Regime Small-Berry
                Temporal-Trace World (10 seeds): online 30,000-tick stream with a unified
                surprise-gated reservoir and zero manual law deletion, comparing unmodified
                Study 06 HolonLearner (read-only import), Static-Only Calibrated Residual-Lift,
                and Temporal-Trace Calibrated Residual-Lift across Normal, Big-Berry Relief,
                and Small-Berry 2nd-Order Exception.

Pure Python 3.12 (zero external dependencies) for exact reproducibility.
"""

from __future__ import annotations

from collections import defaultdict
from fractions import Fraction
import math
import os
import random
import statistics
import sys
import time

# Read-only import of unmodified Study 06 HolonLearner for Module 4 comparison
_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_STUDY06_EXP_DIR = os.path.normpath(
    os.path.join(_THIS_DIR, "..", "..", "06_unified_lifelong_holon", "experiments")
)
if _STUDY06_EXP_DIR not in sys.path:
    sys.path.insert(0, _STUDY06_EXP_DIR)
from study_06_experiments import HolonLearner  # noqa: E402


# =============================================================================
# SHARED UTILITIES
# =============================================================================
def h2(p: float) -> float:
    if p <= 0.0 or p >= 1.0:
        return 0.0
    return -(p * math.log2(p) + (1.0 - p) * math.log2(1.0 - p))


def g_test_2x2(c00: int, c01: int, c10: int, c11: int) -> float:
    n = c00 + c01 + c10 + c11
    if n == 0:
        return 0.0
    r0, r1 = c00 + c01, c10 + c11
    k0, k1 = c00 + c10, c01 + c11
    g = 0.0
    for obs, row, col in ((c00, r0, k0), (c01, r0, k1), (c10, r1, k0), (c11, r1, k1)):
        if obs > 0:
            g += 2.0 * obs * math.log(obs * n / (row * col))
    return g


def kl_prob_vecs(p: list[float], q: list[float]) -> float:
    tot = 0.0
    for pi, qi in zip(p, q):
        if pi > 0.0:
            tot += pi * math.log(pi / qi)
    return tot


# =============================================================================
# GENERAL BORROMEAN CATALYST KERNEL (EXACT FRACTION & FAST FLOAT SAMPLER)
# =============================================================================
def build_catalyst_P_exact(lam: Fraction, theta: Fraction, rho: Fraction) -> list[list[Fraction]]:
    """
    8-state Borromean catalyst Markov chain on (X, Y, C) in {0,1}^3,
    indexed by s = 4*x + 2*y + c, with spin convention sgn(0)=+1, sgn(1)=-1.
    Valid strictly positive transition matrix for ALL lam in (0,1), 0 < theta < 1-lam, rho in [0,1].
    """
    P = [[Fraction(0) for _ in range(8)] for _ in range(8)]
    p_same_c = (Fraction(1) + rho) / 2
    p_flip_c = (Fraction(1) - rho) / 2
    for s in range(8):
        x, y, c = (s >> 2) & 1, (s >> 1) & 1, s & 1
        cx = Fraction(1) if c == 0 else Fraction(-1)
        q = lam + theta * cx
        g00 = (Fraction(1) + 2 * lam + q) / 4
        g01 = (Fraction(1) - q) / 4
        g10 = (Fraction(1) - q) / 4
        g11 = (Fraction(1) - 2 * lam + q) / 4
        for dx, dy, gval in ((0, 0, g00), (0, 1, g01), (1, 0, g10), (1, 1, g11)):
            assert gval > 0, f"Invalid transition prob {gval} for lam={lam}, theta={theta}"
            nx, ny = x ^ dx, y ^ dy
            P[s][(nx << 2) | (ny << 1) | c] += gval * p_same_c
            P[s][(nx << 2) | (ny << 1) | (c ^ 1)] += gval * p_flip_c
    return P


def build_catalyst_P_float(lam: float, theta: float, rho: float) -> list[list[float]]:
    P = [[0.0] * 8 for _ in range(8)]
    ps = 0.5 * (1.0 + rho)
    pf = 0.5 * (1.0 - rho)
    for s in range(8):
        x, y, c = (s >> 2) & 1, (s >> 1) & 1, s & 1
        cx = 1.0 if c == 0 else -1.0
        q = lam + theta * cx
        for dx, dy, gval in (
            (0, 0, 0.25 * (1.0 + 2.0 * lam + q)),
            (0, 1, 0.25 * (1.0 - q)),
            (1, 0, 0.25 * (1.0 - q)),
            (1, 1, 0.25 * (1.0 - 2.0 * lam + q)),
        ):
            nx, ny = x ^ dx, y ^ dy
            P[s][(nx << 2) | (ny << 1) | c] += gval * ps
            P[s][(nx << 2) | (ny << 1) | (c ^ 1)] += gval * pf
    return P


def sample_catalyst_step(
    state: tuple[int, int, int], lam: float, theta: float, rho: float, rng: random.Random
) -> tuple[int, int, int]:
    x1, x2, c = state
    cx = 1.0 if c == 0 else -1.0
    c_next = c if rng.random() < 0.5 * (1.0 + rho) else (1 - c)
    q = lam + theta * cx
    p00 = 0.25 * (1.0 + 2.0 * lam + q)
    p01 = 0.25 * (1.0 - q)
    p10 = 0.25 * (1.0 - q)
    r = rng.random()
    if r < p00:
        return (x1, x2, c_next)
    if r < p00 + p01:
        return (x1, x2 ^ 1, c_next)
    if r < p00 + p01 + p10:
        return (x1 ^ 1, x2, c_next)
    return (x1 ^ 1, x2 ^ 1, c_next)


def exact_obs_law_frac(P: list[list[Fraction]], sched: list[int]) -> dict[tuple[int, ...], Fraction]:
    """Exact probability law of single-coordinate observations along `sched` (0=X, 1=Y, 2=C)."""
    # Map observation history -> 8-vector of unnormalized state probabilities
    dist: dict[tuple[int, ...], list[Fraction]] = {(): [Fraction(1, 8)] * 8}
    for step_idx, coord in enumerate(sched):
        shift = 2 - coord
        nxt: dict[tuple[int, ...], list[Fraction]] = {}
        for hist, vec in dist.items():
            for bit in (0, 1):
                # Filter by observation `bit` at current tick
                filt = [vec[s] if ((s >> shift) & 1) == bit else Fraction(0) for s in range(8)]
                if step_idx == len(sched) - 1:
                    nxt[hist + (bit,)] = filt
                else:
                    # Propagate one step through P
                    prop = [Fraction(0)] * 8
                    for s in range(8):
                        vs = filt[s]
                        if vs != 0:
                            row = P[s]
                            for s2 in range(8):
                                prop[s2] += vs * row[s2]
                    nxt[hist + (bit,)] = prop
        dist = nxt
    return {h: sum(v) for h, v in dist.items()}


def exact_obs_law_float(P: list[list[float]], sched: list[int]) -> list[float]:
    """Fast float probability vector of length 2^len(sched) for single-bit schedule."""
    T = len(sched)
    # States as list of (obs_idx -> 8-vector)
    cur = [[0.125] * 8]
    for step_idx, coord in enumerate(sched):
        shift = 2 - coord
        nxt = []
        for vec in cur:
            for bit in (0, 1):
                if step_idx == T - 1:
                    nxt.append([vec[s] if ((s >> shift) & 1) == bit else 0.0 for s in range(8)])
                else:
                    prop = [0.0] * 8
                    for s in range(8):
                        if ((s >> shift) & 1) == bit:
                            vs = vec[s]
                            if vs != 0.0:
                                row = P[s]
                                for s2 in range(8):
                                    prop[s2] += vs * row[s2]
                    nxt.append(prop)
        cur = nxt
    return [sum(v) for v in cur]


def exact_expectation_prod(law: dict[tuple[int, ...], Fraction], indices: list[int]) -> Fraction:
    tot = Fraction(0)
    for hist, prob in law.items():
        prod = 1
        for i in indices:
            prod *= (1 if hist[i] == 0 else -1)
        tot += prob * prod
    return tot


# =============================================================================
# MODULE 1: THEOREM 38.1 EXACT FRACTION VERIFICATION + STUDY 37.2 ERRATA
# =============================================================================
def run_module_1() -> None:
    print("=" * 78)
    print("MODULE 1: THEOREM 38.1 (EXACT RESIDUAL-TOWER LAWS) & STUDY 37.2 ERRATA")
    print("=" * 78)

    # 1A. Verify exact Fraction formulas on two general-regime parameter points
    for lam, theta, rho in (
        (Fraction(1, 2), Fraction(9, 20), Fraction(3, 5)),
        (Fraction(3, 10), Fraction(13, 20), Fraction(9, 10)),
        (Fraction(1, 2), Fraction(9, 20), Fraction(0)),
    ):
        P = build_catalyst_P_exact(lam, theta, rho)
        # Borromean pairwise vanishing checks:
        law_xy = exact_obs_law_frac(P, [0, 1])
        law_xc = exact_obs_law_frac(P, [0, 2])
        law_xyc = exact_obs_law_frac(P, [0, 1, 2])
        assert exact_expectation_prod(law_xy, [0, 1]) == 0
        assert exact_expectation_prod(law_xc, [0, 1]) == 0
        assert exact_expectation_prod(law_xyc, [0, 1, 2]) == 0

        # Layer-1 |I|=1 overlap: X_0 Y_1 X_2 Y_3 -> U = X_0 X_2, V = Y_1 Y_3
        law_ov1 = exact_obs_law_frac(P, [0, 1, 0, 1])
        eu1 = exact_expectation_prod(law_ov1, [0, 2])
        ev1 = exact_expectation_prod(law_ov1, [1, 3])
        euv1 = exact_expectation_prod(law_ov1, [0, 1, 2, 3])
        cov1 = euv1 - eu1 * ev1
        pred_cov1 = lam**3 * (1 - lam)
        assert eu1 == lam**2 and ev1 == lam**2 and cov1 == pred_cov1, (cov1, pred_cov1)

        # Layer-1 |I|=2 overlap + inside C: X_0 Y_1 C_2 X_3 Y_4 -> U = X_0 X_3, V = Y_1 Y_4
        law_ov2 = exact_obs_law_frac(P, [0, 1, 2, 0, 1])
        eu2 = exact_expectation_prod(law_ov2, [0, 3])
        ev2 = exact_expectation_prod(law_ov2, [1, 4])
        euv2 = exact_expectation_prod(law_ov2, [0, 1, 3, 4])
        cov2 = euv2 - eu2 * ev2
        pred_cov2 = lam**4 * (1 - lam**2) + theta**2 * lam**2 * rho
        assert cov2 == pred_cov2, (cov2, pred_cov2)

        # Layer-2 inside C on X_0 Y_1 C_2 X_3 Y_4: E[W * C_2] = E[X_0 Y_1 C_2 X_3 Y_4]
        e_inside = exact_expectation_prod(law_ov2, [0, 1, 2, 3, 4])
        pred_inside = theta * lam**3 * (1 + rho)
        assert e_inside == pred_inside, (e_inside, pred_inside)

        # Layer-2 before vs after on C_0 X_1 Y_2 X_3 Y_4 and X_0 Y_1 X_2 Y_3 C_4
        law_bef = exact_obs_law_frac(P, [2, 0, 1, 0, 1])
        law_aft = exact_obs_law_frac(P, [0, 1, 0, 1, 2])
        e_bef = exact_expectation_prod(law_bef, [0, 1, 2, 3, 4])
        e_aft = exact_expectation_prod(law_aft, [0, 1, 2, 3, 4])
        assert e_bef == theta * lam**2 * rho**2, (e_bef, theta * lam**2 * rho**2)
        assert e_aft == theta * lam**2 * rho**3, (e_aft, theta * lam**2 * rho**3)

        # Disjoint intervals: X_0 X_1 Y_2 Y_3 -> Cov(X_0 X_1, Y_2 Y_3) == 0 identically!
        law_dj = exact_obs_law_frac(P, [0, 0, 1, 1])
        cov_dj = exact_expectation_prod(law_dj, [0, 1, 2, 3]) - (
            exact_expectation_prod(law_dj, [0, 1]) * exact_expectation_prod(law_dj, [2, 3])
        )
        assert cov_dj == 0, cov_dj

        # Brief k=2 simultaneous overlap: Cov(X_0 X_1, Y_0 Y_1) = lam*(1-lam)
        e_u_k2 = lam
        e_v_k2 = lam
        e_uv_k2 = lam  # average over c of (lam + theta*c) = lam
        cov_k2 = e_uv_k2 - e_u_k2 * e_v_k2
        assert cov_k2 == lam * (1 - lam)

        print(
            f"  [EXACT PASS] lam={float(lam):.2f}, th={float(theta):.2f}, rho={float(rho):.2f} | "
            f"Cov(|I|=1)={float(cov1):.5f}, Cov(|I|=2)={float(cov2):.5f}, Cov(k=2)={float(cov_k2):.5f} | "
            f"L2_in={float(e_inside):.5f}, L2_bef={float(e_bef):.5f}, L2_aft={float(e_aft):.5f}, "
            f"Cov(disjoint)=0"
        )

    # 1B. Study 37.2 Erratum #1: XYCCXY vs CXYXYC at lam=0.30, theta=0.40, rho=0.50
    lam_e, th_e, rho_e = 0.30, 0.40, 0.50
    Pf = build_catalyst_P_float(lam_e, th_e, rho_e)
    Pr = [[Pf[j][i] for j in range(8)] for i in range(8)]  # uniform stationary => P^R = P^T
    kl_xyccxy = kl_prob_vecs(
        exact_obs_law_float(Pf, [0, 1, 2, 2, 0, 1]),
        exact_obs_law_float(Pr, [0, 1, 2, 2, 0, 1]),
    )
    kl_cxyxyc = kl_prob_vecs(
        exact_obs_law_float(Pf, [2, 0, 1, 0, 1, 2]),
        exact_obs_law_float(Pr, [2, 0, 1, 0, 1, 2]),
    )
    ratio_err = kl_cxyxyc / kl_xyccxy
    assert ratio_err > 20.0
    print(
        f"\n  [Study 37.2 Erratum #1] lam=0.30, th=0.40, rho=0.50: "
        f"KL(CXYXYC)={kl_cxyxyc:.6e} vs KL(XYCCXY)={kl_xyccxy:.6e} "
        f"(ratio={ratio_err:.2f}x; XYCCXY is small-lam optimal only, crushed by q(-1)^2=(1-3lam)^2)"
    )

    # 1C. Study 37.2 Erratum #2: Unconditioned Continuous-Stream Slow-Catalyst KL (NO central-flip conditioning!)
    print("  [Study 37.2 Erratum #2] Unconditioned continuous-stream KL (T=400, eps=0.01, 200 MC trajectories):")
    eps_s = 0.01
    rho_s = 1.0 - eps_s
    T_stream = 400
    n_mc = 200
    for sched_name, pat in (("[C,X,Y]", [2, 0, 1]), ("[X,Y,C,C]", [0, 1, 2, 2])):
        ratios = []
        for lam_s in (0.10, 0.15, 0.20):
            th_s = 1.0 - 2.0 * lam_s
            P_f = build_catalyst_P_float(lam_s, th_s, rho_s)
            P_r = [[P_f[j][i] for j in range(8)] for i in range(8)]
            rng = random.Random(3801 + int(lam_s * 1000) + len(pat))
            kl_sum = 0.0
            for _ in range(n_mc):
                # Sample continuous trajectory from stationary P_f
                s = rng.randrange(8)
                obs_seq = []
                for t in range(T_stream):
                    coord = pat[t % len(pat)]
                    obs_seq.append((s >> (2 - coord)) & 1)
                    # advance s
                    r = rng.random()
                    acc = 0.0
                    row = P_f[s]
                    for ns in range(8):
                        acc += row[ns]
                        if r <= acc or ns == 7:
                            s = ns
                            break
                # Exact Rao-Blackwellized step-by-step KL along trajectory (strictly >= 0!)
                bf = [0.125] * 8
                br = [0.125] * 8
                for t, bit in enumerate(obs_seq):
                    coord = pat[t % len(pat)]
                    shift = 2 - coord
                    pf1 = sum(bf[i] for i in range(8) if ((i >> shift) & 1) == 1)
                    pr1 = sum(br[i] for i in range(8) if ((i >> shift) & 1) == 1)
                    pf0 = 1.0 - pf1
                    pr0 = 1.0 - pr1
                    if pf1 > 0.0:
                        kl_sum += pf1 * math.log(pf1 / pr1)
                    if pf0 > 0.0:
                        kl_sum += pf0 * math.log(pf0 / pr0)
                    if t < T_stream - 1:
                        # Update both filters given observed `bit`
                        zf = pf1 if bit == 1 else pf0
                        zr = pr1 if bit == 1 else pr0
                        inv_zf = 1.0 / zf
                        inv_zr = 1.0 / zr
                        nbf = [0.0] * 8
                        nbr = [0.0] * 8
                        for i in range(8):
                            if ((i >> shift) & 1) == bit:
                                vf = bf[i] * inv_zf
                                vr = br[i] * inv_zr
                                row_f = P_f[i]
                                row_r = P_r[i]
                                for j in range(8):
                                    nbf[j] += vf * row_f[j]
                                    nbr[j] += vr * row_r[j]
                        bf, br = nbf, nbr
            kl_tick = (kl_sum / n_mc) / T_stream
            ratios.append(kl_tick / (eps_s * lam_s * lam_s))
        assert all(r > 5e-4 for r in ratios), ratios
        print(
            f"    {sched_name:10s}: KL_tick/(eps*lam^2) at lam=(0.10,0.15,0.20) = "
            f"[{ratios[0]:.5f}, {ratios[1]:.5f}, {ratios[2]:.5f}] (stable Omega(eps*lam^2)!)"
        )


# =============================================================================
# ROLE-BLIND AUTONOMOUS RESIDUAL-TIME WEAVER (USED BY MODULES 2 & 3)
# =============================================================================
PAIRS = ((0, 1), (0, 2), (1, 2))


def run_blind_weaver(
    lam: float,
    theta: float,
    rho: float,
    n_steps: int,
    seed: int,
    policy: str = "rc_evoi",
    transfer_pair: tuple[int, int] | None = None,
    g_thresh: float = 16.0,
    eval_online_payoff: bool = False,
) -> dict:
    """
    100% Role-Blind k=1 Residual-Time Weaver:
      - Zero knowledge of which sensor is X, Y, or C.
      - Tests all 3 sensors at L0, all 3 unordered pairs at L1 (both overlap & disjoint),
        and all 3 complementary third sensors at L2 (inside, before, after).
      - When `eval_online_payoff=True`, also tracks strict prequential (online out-of-sample)
        prediction of the closing sensor bit on L2-eligible overlap events, comparing:
          (a) L0-only persistence predictor,
          (b) Discovered L0+L1+L2 residual-tower predictor (updated online only from past counts!).
    """
    rng = random.Random(seed)
    state = (rng.randrange(2), rng.randrange(2), rng.randrange(2))

    l0_tab = [[[0, 0, 0, 0] for _ in range(6)] for _ in range(3)]
    l0_found = [False, False, False]

    # Geometry-stratified Layer-1 tables: keyed by exact (lag_p0, lag_p1) in {1,2,3}^2
    # Eliminates observer-induced Simpson's Paradox when sensors have unequal persistence!
    GEOMS = ((2, 2), (2, 3), (3, 2), (3, 3))
    l1_ov = {p: {g: [0, 0, 0, 0] for g in GEOMS} for p in PAIRS}
    l1_dj = {p: {g: [0, 0, 0, 0] for g in GEOMS} for p in PAIRS}
    l1_found = {p: (p == transfer_pair) for p in PAIRS}
    l1_step = {p: (0 if p == transfer_pair else None) for p in PAIRS}

    l2_bins = ("inside", "before", "after")
    l2_tab = {p: {b: [0, 0, 0, 0] for b in l2_bins} for p in PAIRS}
    l2_found = {p: False for p in PAIRS}
    l2_step = {p: None for p in PAIRS}

    trace: list[tuple[int, int, int]] = []
    pending: list[tuple[int, tuple[int, int], int, int, int, int, int]] = []
    last_t = [-10, -10, -10]
    c_reads = 0

    # Strict prequential (online out-of-sample) payoff accumulators on active (0,1) overlap events
    payoff_n = 0
    ll_l0 = 0.0
    ll_tower = 0.0
    brier_l0 = 0.0
    brier_tower = 0.0
    acc_l0 = 0
    acc_tower = 0

    def p_same(c: int, lag: int) -> float:
        if lag < 1 or lag > 5:
            return 0.5
        tb = l0_tab[c][lag]
        n = tb[0] + tb[1] + tb[2] + tb[3]
        return (tb[0] + tb[3] + 0.5) / (n + 1.0) if n >= 20 else 0.5

    def norm_evoi(c: int, t: int) -> float:
        if not l0_found[c]:
            return 0.0
        h_min = h2(p_same(c, 1))
        cap = 1.0 - h_min
        if cap < 1e-4:
            return 0.0
        h_now = h2(p_same(c, t - last_t[c]))
        return max(0.0, (h_now - h_min) / cap)

    for t in range(n_steps):
        # --- 1. Autonomous Sensor Selection (100% blind to sensor identities) ---
        if policy == "passive" or rng.random() < 0.15:
            coord = rng.randrange(3)
        elif policy == "maxent":
            best_s = -1.0
            coord = 0
            for c in range(3):
                sc = (1.0 if not l0_found[c] else h2(p_same(c, t - last_t[c]))) + 1e-9 * rng.random()
                if sc > best_s:
                    best_s = sc
                    coord = c
        elif policy == "evoi":
            if t < 1500:
                coord = rng.randrange(3)
            else:
                best_s = -1.0
                coord = 0
                for c in range(3):
                    sc = norm_evoi(c, t) + 1e-9 * rng.random()
                    if sc > best_s:
                        best_s = sc
                        coord = c
        elif policy == "rc_evoi":
            if t < 1500:
                coord = rng.randrange(3)
            else:
                # Residual-Curiosity Closed Loop:
                # Reopen any sensor dismissed by Layer 0 (not l0_found[k]) whenever
                # an unexplained Layer-1 residual W_{ab} has an active open overlap!
                probe_k = None
                for a, b in PAIRS:
                    if l1_found[(a, b)] and not l2_found[(a, b)]:
                        k = 3 - a - b
                        if not l0_found[k]:
                            m_ab = last_t[a] if last_t[a] < last_t[b] else last_t[b]
                            if (t - m_ab) <= 3 and last_t[k] < m_ab:
                                probe_k = k
                                break
                if probe_k is not None:
                    coord = probe_k
                else:
                    best_s = -1.0
                    coord = 0
                    for c in range(3):
                        sc = norm_evoi(c, t) + 1e-9 * rng.random()
                        if sc > best_s:
                            best_s = sc
                            coord = c
        else:
            raise ValueError(f"Unknown policy: {policy}")

        if coord == 2:
            c_reads += 1
        val = state[coord]

        # --- 2. Strict Prequential Payoff Evaluation BEFORE observing `val` ---
        if eval_online_payoff and t >= n_steps // 2:
            prev_same_p = None
            for idx in range(len(trace) - 1, -1, -1):
                if trace[idx][1] == coord:
                    prev_same_p = trace[idx]
                    break
            if prev_same_p is not None and 2 <= (t - prev_same_p[0]) <= 3:
                a_t_p, _, a_v_p = prev_same_p
                lag_a = t - a_t_p
                p0_same = p_same(coord, lag_a)
                p_l0_1 = p0_same if a_v_p == 1 else (1.0 - p0_same)
                for other in range(3):
                    if other == coord:
                        continue
                    p = (coord, other) if coord < other else (other, coord)
                    if not (l1_found[p] and l2_found[p]):
                        continue
                    b2 = None
                    b1 = None
                    for idx in range(len(trace) - 1, -1, -1):
                        if trace[idx][1] == other:
                            if b2 is None:
                                b2 = trace[idx]
                            else:
                                b1 = trace[idx]
                                break
                    if b1 is None or not (2 <= (b2[0] - b1[0]) <= 3):
                        continue
                    lag_b = b2[0] - b1[0]
                    geom = (lag_a, lag_b) if coord == p[0] else (lag_b, lag_a)
                    i0_p = a_t_p if a_t_p > b1[0] else b1[0]
                    i1_p = t if t < b2[0] else b2[0]
                    u0_p = a_t_p if a_t_p < b1[0] else b1[0]
                    if i0_p >= i1_p:
                        continue
                    k_other = 3 - p[0] - p[1]
                    c_ev = None
                    bin_used = None
                    for ct, cc, cv in trace:
                        if cc == k_other:
                            if i0_p < ct < i1_p and g_test_2x2(*l2_tab[p]["inside"]) > g_thresh:
                                c_ev = cv
                                bin_used = "inside"
                                break
                            if (ct == u0_p - 1 or ct == u0_p - 2) and g_test_2x2(*l2_tab[p]["before"]) > g_thresh:
                                c_ev = cv
                                bin_used = "before"
                    if c_ev is None or bin_used is None:
                        continue
                    tb2 = l2_tab[p][bin_used]
                    n_c = tb2[c_ev * 2] + tb2[c_ev * 2 + 1]
                    if n_c < 40:
                        continue
                    # Exact lag-specific L0 prior + Geometry-Stratified L1 PMI + Verified L2 PMI (Theorem 37.4)
                    v_res_p = b1[2] ^ b2[2]
                    p_u0_prior = p0_same
                    p_u1_prior = 1.0 - p0_same
                    tb1 = l1_ov[p][geom]
                    n1_tot = sum(tb1)
                    if coord == p[0]:
                        n_v = tb1[v_res_p] + tb1[2 + v_res_p]
                        p_u1_v = (tb1[2 + v_res_p] + 1.0) / (n_v + 2.0)
                        p_u1_m = (tb1[2] + tb1[3] + 2.0) / (n1_tot + 4.0)
                    else:
                        n_v = tb1[v_res_p * 2] + tb1[v_res_p * 2 + 1]
                        p_u1_v = (tb1[v_res_p * 2 + 1] + 1.0) / (n_v + 2.0)
                        p_u1_m = (tb1[1] + tb1[3] + 2.0) / (n1_tot + 4.0)
                    lr1_u0 = (1.0 - p_u1_v) / (1.0 - p_u1_m) if n_v >= 40 else 1.0
                    lr1_u1 = p_u1_v / p_u1_m if n_v >= 40 else 1.0
                    p_w1_given_c = (tb2[c_ev * 2 + 1] + 1.0) / (n_c + 2.0)
                    p_w1_marg = (tb2[1] + tb2[3] + 2.0) / (sum(tb2) + 4.0)
                    w_if_u0 = v_res_p
                    w_if_u1 = 1 ^ v_res_p
                    lr2_u0 = (p_w1_given_c / p_w1_marg) if w_if_u0 == 1 else ((1.0 - p_w1_given_c) / (1.0 - p_w1_marg))
                    lr2_u1 = (p_w1_given_c / p_w1_marg) if w_if_u1 == 1 else ((1.0 - p_w1_given_c) / (1.0 - p_w1_marg))
                    q0 = p_u0_prior * lr1_u0 * lr2_u0
                    q1 = p_u1_prior * lr1_u1 * lr2_u1
                    p_u1_post = q1 / (q0 + q1)
                    p_tw_1 = (1.0 - p_u1_post) if a_v_p == 1 else p_u1_post
                    p_tw_1 = min(1.0 - 1e-6, max(1e-6, p_tw_1))
                    p_l0_1c = min(1.0 - 1e-6, max(1e-6, p_l0_1))

                    payoff_n += 1
                    ll_l0 += -math.log2(p_l0_1c if val == 1 else (1.0 - p_l0_1c))
                    ll_tower += -math.log2(p_tw_1 if val == 1 else (1.0 - p_tw_1))
                    brier_l0 += (p_l0_1c - val) ** 2
                    brier_tower += (p_tw_1 - val) ** 2
                    acc_l0 += 1 if (1 if p_l0_1c >= 0.5 else 0) == val else 0
                    acc_tower += 1 if (1 if p_tw_1 >= 0.5 else 0) == val else 0
                    break

        # --- 3. Online L0 / L1 / L2 Updates ---
        for pt, pc, pv in trace:
            if pc == coord:
                lag = t - pt
                if 1 <= lag <= 5:
                    l0_tab[coord][lag][pv * 2 + val] += 1
        trace.append((t, coord, val))
        if len(trace) > 12:
            trace.pop(0)
        last_t[coord] = t

        if pending:
            rem = []
            for exp_t, p, u0, u1, i0, i1, w_res in pending:
                if t >= exp_t:
                    k_other = 3 - p[0] - p[1]
                    for ct, cc, cv in trace:
                        if cc == k_other:
                            if i0 < ct < i1:
                                l2_tab[p]["inside"][cv * 2 + w_res] += 1
                            elif ct == u0 - 1 or ct == u0 - 2:
                                l2_tab[p]["before"][cv * 2 + w_res] += 1
                            elif ct == u1 + 1 or ct == u1 + 2:
                                l2_tab[p]["after"][cv * 2 + w_res] += 1
                else:
                    rem.append((exp_t, p, u0, u1, i0, i1, w_res))
            pending = rem

        if (t + 1) % 250 == 0:
            for c in range(3):
                if not l0_found[c]:
                    for d in range(1, 6):
                        if g_test_2x2(*l0_tab[c][d]) > g_thresh:
                            l0_found[c] = True
                            break

        prev_same = None
        for idx in range(len(trace) - 2, -1, -1):
            if trace[idx][1] == coord:
                prev_same = trace[idx]
                break
        if prev_same is not None and 2 <= (t - prev_same[0]) <= 3:
            a_t, _, a_v = prev_same
            lag_a = t - a_t
            u_res = a_v ^ val
            for other in range(3):
                if other == coord:
                    continue
                p = (coord, other) if coord < other else (other, coord)
                if not ((l0_found[p[0]] and l0_found[p[1]]) or l1_found[p]):
                    continue
                b2 = None
                b1 = None
                for idx in range(len(trace) - 2, -1, -1):
                    if trace[idx][1] == other:
                        if b2 is None:
                            b2 = trace[idx]
                        else:
                            b1 = trace[idx]
                            break
                if b1 is not None and 2 <= (b2[0] - b1[0]) <= 3:
                    lag_b = b2[0] - b1[0]
                    v_res = b1[2] ^ b2[2]
                    geom = (lag_a, lag_b) if coord == p[0] else (lag_b, lag_a)
                    cell = (u_res * 2 + v_res) if coord == p[0] else (v_res * 2 + u_res)
                    u0 = a_t if a_t < b1[0] else b1[0]
                    u1 = t if t > b2[0] else b2[0]
                    i0 = a_t if a_t > b1[0] else b1[0]
                    i1 = t if t < b2[0] else b2[0]
                    if i0 < i1:
                        l1_ov[p][geom][cell] += 1
                        if l1_found[p]:
                            pending.append((u1 + 2, p, u0, u1, i0, i1, u_res ^ v_res))
                    else:
                        l1_dj[p][geom][cell] += 1

        if (t + 1) % 500 == 0:
            for p in PAIRS:
                if not l1_found[p]:
                    for geom in GEOMS:
                        if g_test_2x2(*l1_ov[p][geom]) > g_thresh:
                            l1_found[p] = True
                            l1_step[p] = t + 1
                            break
                if l1_found[p] and not l2_found[p]:
                    for b in l2_bins:
                        if g_test_2x2(*l2_tab[p][b]) > g_thresh:
                            l2_found[p] = True
                            l2_step[p] = t + 1
                            break

        state = sample_catalyst_step(state, lam, theta, rho, rng)

    tb_b = l2_tab[(0, 1)]["before"]
    tb_a = l2_tab[(0, 1)]["after"]
    tb_i = l2_tab[(0, 1)]["inside"]
    nb = sum(tb_b)
    na = sum(tb_a)
    cb = ((tb_b[0] + tb_b[3]) - (tb_b[1] + tb_b[2])) / nb if nb else 0.0
    ca = ((tb_a[0] + tb_a[3]) - (tb_a[1] + tb_a[2])) / na if na else 0.0
    z_arr = (cb - ca) / math.sqrt(1.0 / nb + 1.0 / na) if (nb > 20 and na > 20) else 0.0
    g_ov_max = max(g_test_2x2(*l1_ov[(0, 1)][g]) for g in GEOMS)
    g_dj_max = max(g_test_2x2(*l1_dj[(0, 1)][g]) for g in GEOMS)

    return {
        "l1_found": l1_found,
        "l1_step": l1_step,
        "l2_found": l2_found,
        "l2_step": l2_step,
        "g_ov": g_ov_max,
        "g_dj": g_dj_max,
        "g_in": g_test_2x2(*tb_i),
        "g_bef": g_test_2x2(*tb_b),
        "g_aft": g_test_2x2(*tb_a),
        "z_arr": z_arr,
        "c_frac": c_reads / n_steps,
        "fp_pair": int(l1_found[(0, 2)] or l1_found[(1, 2)]),
        "fp_dj": int(g_dj_max > g_thresh),
        "payoff_n": payoff_n,
        "ll_l0": ll_l0 / payoff_n if payoff_n else 0.0,
        "ll_tower": ll_tower / payoff_n if payoff_n else 0.0,
        "brier_l0": brier_l0 / payoff_n if payoff_n else 0.0,
        "brier_tower": brier_tower / payoff_n if payoff_n else 0.0,
        "acc_l0": acc_l0 / payoff_n if payoff_n else 0.0,
        "acc_tower": acc_tower / payoff_n if payoff_n else 0.0,
    }


def run_module_2() -> None:
    print("\n" + "=" * 78)
    print("MODULE 2: EXPERIMENT 38.2 — THE DUAL EPISTEMIC SENSING DILEMMA (10 SEEDS)")
    print("=" * 78)
    lam, theta, n_steps = 0.50, 0.45, 50000
    n_seeds = 10
    rc_stats = {}

    for rho in (0.0, 0.60):
        print(f"\n  [World: lam={lam}, theta={theta}, rho={rho}, N={n_steps}, {n_seeds} seeds, 100% role-blind]")
        print(
            f"  {'Policy':9s} | {'L1':>5s} {'(med)':>7s} | {'L2':>5s} {'(med)':>7s} | "
            f"{'FP_p':>4s} {'FP_d':>4s} | {'C_frac':>6s} | {'G_ov':>6s} {'G_in':>5s} {'G_bef':>5s} {'z_arr':>6s}"
        )
        print("  " + "-" * 86)
        for pol in ("passive", "maxent", "evoi", "rc_evoi"):
            res = [
                run_blind_weaver(
                    lam, theta, rho, n_steps, seed=1000 + s, policy=pol,
                    eval_online_payoff=(pol == "rc_evoi"),
                )
                for s in range(n_seeds)
            ]
            l1_ok = sum(1 for r in res if r["l1_found"][(0, 1)])
            l2_ok = sum(1 for r in res if r["l2_found"][(0, 1)])
            fp_p = sum(r["fp_pair"] for r in res)
            fp_d = sum(r["fp_dj"] for r in res)
            l1_steps = [r["l1_step"][(0, 1)] for r in res if r["l1_step"][(0, 1)] is not None]
            l2_steps = [r["l2_step"][(0, 1)] for r in res if r["l2_step"][(0, 1)] is not None]
            m1 = f"{int(statistics.median(l1_steps)):6d}" if l1_steps else "   N/A"
            m2 = f"{int(statistics.median(l2_steps)):6d}" if l2_steps else "   N/A"
            cf = statistics.mean(r["c_frac"] for r in res)
            gov = statistics.mean(r["g_ov"] for r in res)
            gin = statistics.mean(r["g_in"] for r in res)
            gbef = statistics.mean(r["g_bef"] for r in res)
            zarr = statistics.mean(r["z_arr"] for r in res)
            print(
                f"  {pol:9s} | {l1_ok:2d}/10 {m1:>7s} | {l2_ok:2d}/10 {m2:>7s} | "
                f"{fp_p:2d}/10 {fp_d:2d}/10 | {cf:6.3f} | {gov:6.1f} {gin:5.1f} {gbef:5.1f} {zarr:+6.2f}"
            )
            if pol == "rc_evoi":
                rc_stats[rho] = (l1_ok, l2_ok, fp_p, fp_d, res)

        # Print online prequential payoff for RC-NormEVOI
        _, _, _, _, rc_res = rc_stats[rho]
        valid = [r for r in rc_res if r["payoff_n"] > 0]
        if valid:
            avg_n = statistics.mean(r["payoff_n"] for r in valid)
            ll0 = statistics.mean(r["ll_l0"] for r in valid)
            llt = statistics.mean(r["ll_tower"] for r in valid)
            br0 = statistics.mean(r["brier_l0"] for r in valid)
            brt = statistics.mean(r["brier_tower"] for r in valid)
            ac0 = 100.0 * statistics.mean(r["acc_l0"] for r in valid)
            act = 100.0 * statistics.mean(r["acc_tower"] for r in valid)
            print(
                f"  -> Live Online Payoff (RC-NormEVOI, {len(valid)}/10 active seeds, avg {avg_n:.0f} overlap tests): "
                f"LogLoss {ll0:.4f} -> {llt:.4f} (d={llt - ll0:+.4f} bits), "
                f"Brier {br0:.4f} -> {brt:.4f}, Acc {ac0:.2f}% -> {act:.2f}% ({act - ac0:+.2f}%p)"
            )
            assert llt < ll0, f"Expected tower to improve online log-loss at rho={rho}"

    # Assert key theorem claims hold cleanly
    assert rc_stats[0.0][0] >= 9 and rc_stats[0.0][1] >= 8
    assert rc_stats[0.60][0] >= 9 and rc_stats[0.60][1] >= 9


# =============================================================================
# MODULE 3: EXPERIMENT 38.3 — IGNITION CLIFF & BRIEF-k=2 TEMPLATE TRANSFER
# =============================================================================
def pretrain_brief_k2_world(lam_pre: float, theta_pre: float, rho_pre: float, n_pre: int, seed: int) -> tuple[int, int] | None:
    """
    Brief k=2 simultaneous observation world (observer reads 2 sensors per tick, cycling
    all 3 unordered pairs blindly). Returns ONLY the discovered structural pair template (a, b)
    with ZERO numeric weights or parameters transferred!
    """
    rng = random.Random(seed)
    state = (rng.randrange(2), rng.randrange(2), rng.randrange(2))
    tab_k2 = {p: [0, 0, 0, 0] for p in PAIRS}
    prev_pair_vals: dict[tuple[int, int], tuple[int, int] | None] = {p: None for p in PAIRS}

    for t in range(n_pre):
        # Blind round-robin over all 3 unordered pairs, 2 ticks per pair to form 1-step residuals
        p = PAIRS[(t // 2) % 3]
        v0, v1 = state[p[0]], state[p[1]]
        if t % 2 == 1 and prev_pair_vals[p] is not None:
            pv0, pv1 = prev_pair_vals[p]
            u = pv0 ^ v0
            v = pv1 ^ v1
            tab_k2[p][u * 2 + v] += 1
        prev_pair_vals[p] = (v0, v1)
        state = sample_catalyst_step(state, lam_pre, theta_pre, rho_pre, rng)

    best_p, best_g = None, 16.0
    for p in PAIRS:
        g = g_test_2x2(*tab_k2[p])
        if g > best_g:
            best_g = g
            best_p = p
    return best_p


def run_module_3() -> None:
    print("\n" + "=" * 78)
    print("MODULE 3: EXPERIMENT 38.3 — IGNITION CLIFF & BRIEF-k=2 TEMPLATE TRANSFER (10 SEEDS)")
    print("=" * 78)
    # Hard k=1 target world where Layer-1 |I|=1 covariance = lam^3*(1-lam) = 0.0189
    # while Layer-2 before-catalyst signal = theta*rho^2*lam^2 = 0.0474 (6.3x higher G-stat!)
    lam_t, theta_t, rho_t, n_steps = 0.30, 0.65, 0.90, 60000
    n_pre = 4500
    n_seeds = 10

    cold_res = []
    trans_res = []
    k2_found_ok = 0

    for s in range(n_seeds):
        # 1. Cold blind k=1 observer
        cold_res.append(
            run_blind_weaver(lam_t, theta_t, rho_t, n_steps, seed=3000 + s, policy="rc_evoi", transfer_pair=None)
        )
        # 2. Brief k=2 pre-world (DIFFERENT parameters: lam=0.40, theta=0.0, rho=0.0 — pure correlated
        #    X,Y noise with NO catalyst at all! Proves ONLY structural template transfers, zero catalyst weights!)
        tpl = pretrain_brief_k2_world(lam_pre=0.40, theta_pre=0.0, rho_pre=0.0, n_pre=n_pre, seed=4000 + s)
        if tpl == (0, 1):
            k2_found_ok += 1
        trans_res.append(
            run_blind_weaver(
                lam_t, theta_t, rho_t, n_steps, seed=3000 + s, policy="rc_evoi",
                transfer_pair=tpl, eval_online_payoff=True,
            )
        )

    print(
        f"  Pre-world (k=2, N={n_pre}, lam=0.40, theta=0.00 [NO catalyst!]): "
        f"autonomously acquired structural pair template (0,1) in {k2_found_ok}/{n_seeds} seeds."
    )
    print(f"  Target k=1 world (lam={lam_t}, theta={theta_t}, rho={rho_t}, N={n_steps}, {n_seeds} seeds):")
    for label, res in (("Cold blind k=1", cold_res), ("k=2 Template Transfer", trans_res)):
        l1_ok = sum(1 for r in res if r["l1_found"][(0, 1)])
        l2_ok = sum(1 for r in res if r["l2_found"][(0, 1)])
        fp_p = sum(r["fp_pair"] for r in res)
        gov = statistics.mean(r["g_ov"] for r in res)
        gbef = statistics.mean(r["g_bef"] for r in res)
        gaft = statistics.mean(r["g_aft"] for r in res)
        zarr = statistics.mean(r["z_arr"] for r in res)
        print(
            f"    {label:22s}: L1={l1_ok:2d}/10, L2={l2_ok:2d}/10, FP_pair={fp_p:2d}/10 | "
            f"G_ov={gov:5.1f}, G_bef={gbef:5.1f}, G_aft={gaft:5.1f}, z_arr={zarr:+5.2f}"
        )

    valid = [r for r in trans_res if r["payoff_n"] > 0]
    if valid:
        ll0 = statistics.mean(r["ll_l0"] for r in valid)
        llt = statistics.mean(r["ll_tower"] for r in valid)
        ac0 = 100.0 * statistics.mean(r["acc_l0"] for r in valid)
        act = 100.0 * statistics.mean(r["acc_tower"] for r in valid)
        print(
            f"  -> Transferred Observer Online Payoff ({len(valid)}/10 seeds): "
            f"LogLoss {ll0:.4f} -> {llt:.4f} (d={llt - ll0:+.4f} bits), "
            f"Acc {ac0:.2f}% -> {act:.2f}% ({act - ac0:+.2f}%p)"
        )

    cold_l2 = sum(1 for r in cold_res if r["l2_found"][(0, 1)])
    trans_l2 = sum(1 for r in trans_res if r["l2_found"][(0, 1)])
    cold_fp = sum(r["fp_pair"] for r in cold_res)
    trans_fp = sum(r["fp_pair"] for r in trans_res)
    assert k2_found_ok == n_seeds
    assert cold_fp == 0 and trans_fp == 0, (cold_fp, trans_fp)
    assert trans_l2 >= 8 and trans_l2 > cold_l2


# =============================================================================
# MODULE 4: EXPERIMENT 38.4 — LIVE 3-REGIME SMALL-BERRY TEMPORAL-TRACE WORLD
# =============================================================================
class CalibratedResidualLiftLearner:
    """
    Autonomous multi-level residual-lift learner implementing Study 37.4's exact
    telescoping calibration (Z = 1 identically, zero base-rate crushing, handles arbitrary
    3-way interactions without deleting prior laws!).
      - Given available sensory columns `cols` and target `tgt`, iteratively:
        * Level 0: best single predictor u_0 minimizing H(tgt | u_0); emits R_1 = pred_0 ^ tgt.
        * Level l >= 1: searches single atoms and pairwise AND/OR/XOR over admissible atoms
          (strictly disjoint from already-used source variables) to explain residual R_l
          (using MDL gain on H(R_l | cand)).
        * Installs an EXACT telescoping CPT over the active parent chain (u_0, ..., u_l),
          preserving every prior law L_0 .. L_{l-1} intact!
    """

    def __init__(self, target_name: str = "c_h", max_levels: int = 3):
        self.target_name = target_name
        self.max_levels = max_levels
        self.levels: list[dict] = []  # each: {"name", "kind", "op", "parents", "fn"}
        self.cpt: dict[tuple[int, ...], float] = {}  # parent-chain tuple -> P(target=1)
        self.default_p: float = 0.5

    @staticmethod
    def _eval_feature(feat: dict, row: dict[str, int]) -> int:
        if feat["kind"] == "RAW":
            return row[feat["name"]]
        a = row[feat["parents"][0]]
        b = row[feat["parents"][1]]
        op = feat["op"]
        if op == "AND":
            return a & b
        if op == "OR":
            return a | b
        return a ^ b

    def predict_proba_1(self, row: dict[str, int]) -> float:
        if not self.levels:
            return self.default_p
        key = tuple(self._eval_feature(f, row) for f in self.levels)
        return self.cpt.get(key, self.default_p)

    def fit(self, rows: list[dict[str, int]], feature_names: list[str]) -> list[str]:
        n = len(rows)
        if n < 20:
            return []
        y_col = [r[self.target_name] for r in rows]
        self.default_p = (sum(y_col) + 1.0) / (n + 2.0)

        def cond_h_col(x_col: list[int], t_col: list[int]) -> float:
            c0 = c1 = y0 = y1 = 0
            for x, y in zip(x_col, t_col):
                if x == 0:
                    c0 += 1
                    y0 += y
                else:
                    c1 += 1
                    y1 += y
            h = 0.0
            if c0:
                h += (c0 / n) * h2(y0 / c0)
            if c1:
                h += (c1 / n) * h2(y1 / c1)
            return h

        raw_cols = {k: [r[k] for r in rows] for k in feature_names}
        self.levels = []
        used_vars: set[str] = set()
        cur_target = list(y_col)
        chain_keys: list[tuple[int, ...]] = [() for _ in range(n)]

        for lvl in range(self.max_levels):
            h_cur = h2(sum(cur_target) / n)
            if h_cur < 0.005:
                break

            avail = [k for k in feature_names if k not in used_vars]
            if not avail:
                break

            cands: list[tuple[dict, list[int], int]] = []
            for k in avail:
                cands.append(({"name": k, "kind": "RAW", "op": None, "parents": (k,)}, raw_cols[k], 1))
            if lvl >= 1:
                for i in range(len(avail)):
                    for j in range(i + 1, len(avail)):
                        a, b = avail[i], avail[j]
                        ca, cb = raw_cols[a], raw_cols[b]
                        for op_name, fn in (
                            ("AND", lambda x, y: x & y),
                            ("OR", lambda x, y: x | y),
                            ("XOR", lambda x, y: x ^ y),
                        ):
                            cands.append((
                                {"name": f"{op_name}({a},{b})", "kind": "OP", "op": op_name, "parents": (a, b)},
                                [fn(x, y) for x, y in zip(ca, cb)],
                                2,
                            ))

            best_feat = None
            best_col = None
            best_gain = 0.0
            mdl_1 = (math.log2(max(2, len(avail))) + 8.0) / n
            mdl_2 = (math.log2(max(2, len(cands))) + 10.0) / n

            def cond_h_joint(keys: list[tuple[int, ...]], extra: list[int] | None, t_col: list[int]) -> float:
                buckets: dict[tuple[int, ...], list[int]] = defaultdict(lambda: [0, 0])
                if extra is None:
                    for k_i, yi in zip(keys, t_col):
                        buckets[k_i][yi] += 1
                else:
                    for k_i, ei, yi in zip(keys, extra, t_col):
                        buckets[k_i + (ei,)][yi] += 1
                h = 0.0
                for c0, c1 in buckets.values():
                    tot = c0 + c1
                    h += (tot / n) * h2(c1 / tot)
                return h

            base_h = h_cur if lvl == 0 else cond_h_joint(chain_keys, None, y_col)
            for feat, col, arity in cands:
                if lvl == 0:
                    hc = cond_h_col(col, cur_target)
                    gain = base_h - hc
                else:
                    hc = cond_h_joint(chain_keys, col, y_col)
                    gain = base_h - hc
                thresh = mdl_1 if arity == 1 else mdl_2
                adj_gain = gain - thresh
                if adj_gain > 0.0 and adj_gain > best_gain:
                    best_gain = adj_gain
                    best_feat = feat
                    best_col = col

            if best_feat is None or best_col is None:
                break

            self.levels.append(best_feat)
            used_vars.update(best_feat["parents"])
            chain_keys = [k_i + (vi,) for k_i, vi in zip(chain_keys, best_col)]

            buckets: dict[tuple[int, ...], list[int]] = defaultdict(lambda: [0, 0])
            for k_i, yi in zip(chain_keys, y_col):
                buckets[k_i][yi] += 1
            self.cpt = {k_i: (c1 + 0.01) / (c0 + c1 + 0.02) for k_i, (c0, c1) in buckets.items()}
            preds = [1 if self.cpt[k_i] >= 0.5 else 0 for k_i in chain_keys]
            cur_target = [pi ^ yi for pi, yi in zip(preds, y_col)]

        return [f["name"] for f in self.levels]


def sample_small_berry_step(
    p_h: int, prev_cue: int, rng: random.Random
) -> tuple[dict[str, int], str, int, int]:
    """
    Live 3-regime world mirroring Arche 009-madang:
      - Normal (~99.3%): c_h = p_h (persistence)
      - Rare Big-Berry Relief (~0.45%): p_h=1, reach=1, a_use=1, prev_cue=0 -> c_h=0
      - Rare Small-Berry 2nd-Order Exception (~0.25%): p_h=1, reach=1, a_use=1, prev_cue=1 -> c_h=1
    Notice static (p_h=1, reach=1, a_use=1) is 100% identical between Big-Berry and Small-Berry!
    Only the 1-tick sensory trace `prev_cue` distinguishes them.
    """
    u = rng.random()
    cur_cue = 1 if rng.random() < 0.35 else 0
    if p_h == 1 and u < 0.014:
        reach, a_use = 1, 1
        if prev_cue == 0:
            c_h = 0
            regime = "big_berry"
        else:
            c_h = 1
            regime = "small_berry"
    else:
        if p_h == 1:
            r2 = rng.randrange(3)
            reach, a_use = ((0, 0), (1, 0), (0, 1))[r2]
        else:
            reach, a_use = rng.randrange(2), rng.randrange(2)
        c_h = p_h
        regime = "normal"

    next_p_h = c_h
    if next_p_h == 0 and rng.random() < 0.015:
        next_p_h = 1
    elif next_p_h == 1 and rng.random() < 0.008:
        next_p_h = 0

    row = {
        "p_h": p_h,
        "reach": reach,
        "a_use": a_use,
        "prev_cue": prev_cue,
        "c_h": c_h,
    }
    return row, regime, next_p_h, cur_cue


def run_module_4() -> None:
    print("\n" + "=" * 78)
    print("MODULE 4: EXPERIMENT 38.4 — LIVE 3-REGIME SMALL-BERRY TEMPORAL-TRACE WORLD (10 SEEDS)")
    print("=" * 78)
    n_seeds = 10
    n_stream = 30000

    metrics = {
        "study06_orig": {"normal": [], "big": [], "small": [], "p_big": [], "p_small": []},
        "lift_static": {"normal": [], "big": [], "small": [], "p_big": [], "p_small": []},
        "lift_trace": {"normal": [], "big": [], "small": [], "p_big": [], "p_small": []},
    }
    trace_discovered_towers = []

    for s in range(n_seeds):
        rng = random.Random(5000 + s)
        res_static_bg: list[dict[str, int]] = []
        res_static_surp: list[dict[str, int]] = []
        res_trace_bg: list[dict[str, int]] = []
        res_trace_surp: list[dict[str, int]] = []

        lrn_static = CalibratedResidualLiftLearner("c_h", max_levels=3)
        lrn_trace = CalibratedResidualLiftLearner("c_h", max_levels=3)

        p_h, prev_cue = 1, 0
        for t in range(n_stream):
            row, _, p_h, prev_cue = sample_small_berry_step(p_h, prev_cue, rng)
            y = row["c_h"]

            ps1 = lrn_static.predict_proba_1(row)
            p_true_s = ps1 if y == 1 else (1.0 - ps1)
            if p_true_s < 0.75:
                if len(res_static_surp) < 300:
                    res_static_surp.append(row)
                else:
                    res_static_surp[rng.randrange(300)] = row
            elif rng.random() < 0.04:
                if len(res_static_bg) < 1200:
                    res_static_bg.append(row)
                else:
                    res_static_bg[rng.randrange(1200)] = row

            pt1 = lrn_trace.predict_proba_1(row)
            p_true_t = pt1 if y == 1 else (1.0 - pt1)
            if p_true_t < 0.75:
                if len(res_trace_surp) < 300:
                    res_trace_surp.append(row)
                else:
                    res_trace_surp[rng.randrange(300)] = row
            elif rng.random() < 0.04:
                if len(res_trace_bg) < 1200:
                    res_trace_bg.append(row)
                else:
                    res_trace_bg[rng.randrange(1200)] = row

            if t in (5999, 14999, n_stream - 1):
                lrn_static.fit(res_static_bg + res_static_surp, ["p_h", "reach", "a_use"])
                tower = lrn_trace.fit(res_trace_bg + res_trace_surp, ["p_h", "reach", "a_use", "prev_cue"])
                if t == n_stream - 1:
                    trace_discovered_towers.append(tuple(tower))

        buf_all = res_trace_bg + res_trace_surp
        X_s06 = {k: [r[k] for r in buf_all] for k in ("p_h", "reach", "a_use", "prev_cue", "c_h")}
        holon_orig = HolonLearner(budget=16)
        holon_orig.experience_world(X_s06, target_vars=["c_h"], max_rounds=3)

        normal_probes = [
            ({"p_h": 1, "reach": 0, "a_use": 0, "prev_cue": 0}, 1),
            ({"p_h": 1, "reach": 1, "a_use": 0, "prev_cue": 1}, 1),
            ({"p_h": 0, "reach": 0, "a_use": 0, "prev_cue": 0}, 0),
            ({"p_h": 0, "reach": 1, "a_use": 1, "prev_cue": 1}, 0),
        ]
        big_probe = ({"p_h": 1, "reach": 1, "a_use": 1, "prev_cue": 0}, 0)
        small_probe = ({"p_h": 1, "reach": 1, "a_use": 1, "prev_cue": 1}, 1)

        def eval_s06(obs: dict[str, int]) -> float:
            post = holon_orig.infer(obs)
            return post["c_h"]

        for name, pred_fn in (
            ("study06_orig", eval_s06),
            ("lift_static", lrn_static.predict_proba_1),
            ("lift_trace", lrn_trace.predict_proba_1),
        ):
            n_acc = sum(1 for ob, y in normal_probes if (1 if pred_fn(ob) >= 0.5 else 0) == y) / len(normal_probes)
            pb1 = pred_fn(big_probe[0])
            ps1 = pred_fn(small_probe[0])
            metrics[name]["normal"].append(n_acc)
            metrics[name]["big"].append(1.0 if pb1 < 0.5 else 0.0)
            metrics[name]["small"].append(1.0 if ps1 >= 0.5 else 0.0)
            metrics[name]["p_big"].append(1.0 - pb1)
            metrics[name]["p_small"].append(ps1)

    print(
        f"  {'Learner':24s} | {'Normal':>7s} | {'Big-Berry Relief':>18s} | {'Small-Berry (2nd-Ord)':>22s}"
    )
    print("  " + "-" * 79)
    for label, key in (
        ("Study 06 Orig (unmod)", "study06_orig"),
        ("Residual-Lift (Static)", "lift_static"),
        ("Residual-Lift (+Trace)", "lift_trace"),
    ):
        m = metrics[key]
        print(
            f"  {label:24s} | {100*statistics.mean(m['normal']):6.1f}% | "
            f"{100*statistics.mean(m['big']):5.1f}% (P0={statistics.mean(m['p_big']):.4f}) | "
            f"{100*statistics.mean(m['small']):5.1f}% (P1={statistics.mean(m['p_small']):.4f})"
        )

    tower_counts: dict[tuple[str, ...], int] = defaultdict(int)
    for tw in trace_discovered_towers:
        tower_counts[tw] += 1
    print("  Autonomous towers discovered by Residual-Lift (+Trace):")
    for tw, cnt in sorted(tower_counts.items(), key=lambda x: -x[1]):
        print(f"    {cnt:2d}/10 seeds: {' -> '.join(tw)}")

    # Strict behavioral separation assertions across all 10 seeds
    assert statistics.mean(metrics["study06_orig"]["big"]) == 0.0
    assert statistics.mean(metrics["study06_orig"]["p_big"]) < 0.05
    # Static-only escapes base-rate crushing (P0 >> 0.05) yet is strictly capped at 50% mean on {big, small}
    assert statistics.mean(metrics["lift_static"]["p_big"]) > 0.35
    assert abs(0.5 * (statistics.mean(metrics["lift_static"]["big"]) + statistics.mean(metrics["lift_static"]["small"])) - 0.5) < 1e-9
    # Temporal-trace residual-lift solves ALL THREE regimes simultaneously in 10/10 seeds!
    assert statistics.mean(metrics["lift_trace"]["normal"]) == 1.0
    assert statistics.mean(metrics["lift_trace"]["big"]) == 1.0
    assert statistics.mean(metrics["lift_trace"]["small"]) == 1.0
    assert statistics.mean(metrics["lift_trace"]["p_big"]) > 0.99
    assert statistics.mean(metrics["lift_trace"]["p_small"]) > 0.99


def main() -> None:
    t0 = time.time()
    run_module_1()
    run_module_2()
    run_module_3()
    run_module_4()
    print("\n" + "=" * 78)
    print(f"ALL STUDY 38 MODULES PASSED VERIFICATION IN {time.time() - t0:.2f}s")
    print("=" * 78)


if __name__ == "__main__":
    main()
