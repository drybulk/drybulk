"""
Study 30 Experiments (Holonomy Branch):
  The Pythagorean Arrow of Time: Ontological Discontinuity, Exact Thermodynamic Collapse,
  and the Deterministic-Stochastic-Oracle Retrodiction Ladder

  Module 1: Exact Pythagorean Decomposition & Double Complexity Discontinuity (Theorems 30.1 & 30.2)
    * Verifies sigma_obs = r_part^-(M^+) + Delta_cal(M^+) to machine precision (~1e-16) across
      alpha in {0.05, 0.25, 0.50, 0.75, 0.95, 1.00}, confirming:
        - lim_{eta->0+} Delta_cal / sigma_obs = alpha
        - lim_{eta->0+} r_part^-  / sigma_obs = 1 - alpha (sweeping the entire half-open interval [0, 1)!)
    * Verifies the double discontinuity as eta -> 0+ (sigma_obs = Theta(eta^2) -> 0+):
        - Forward: K^+ = 2 states, C_mu^+(eta) -> 1.0 bit continuously.
        - Backward: K^- jumps 2 -> aleph_0, C_mu^-(eta) -> 1 + H(G_p) = 1 + h2(p)/(1-p) discontinuously.
    * Explicitly audits the discrete sequence of resonant merge values eta_m where (p0/p1)^m = ((1-alpha)/alpha)^2,
      verifying that even WITH exact state merges (0, k) == (1, k+m), K^- remains aleph_0 and C_mu^-(eta_m) -> 1 + H(G_p)!

  Module 2: Two-Regime Resolution Law & Minority-Hypothesis Deep-Tail Acceleration (Theorem 30.3)
    * Verifies the linear near-reversible regime (m << p/eta): CappedRegret(m) / r_part^- -> p^m,
      matching the unconditional Pigeonhole + Pinsker lower bound in BOTH exponent log(1/p) and factor of 2.
    * Verifies the deep-tail crossover (m >> p/eta at fixed eta = 0.10, p = 0.70): per-step exponential
      decay rate accelerates from mean rate p = 0.70 down to minority-hypothesis rate p_1 = p - eta = 0.60000!

  Module 3: The Long-Dwell Retrodiction Ladder — DFA (B^0) vs. Stochastic Clock (B^-1) vs. Oracle (B^-2) (Theorem 30.4)
    * Tests long-dwell near-reversible worlds p in {0.95, 0.99} (lambda = 0.05, 0.01; eta = 0.0005),
      evaluating EVERY B in {1, 2, 3, 4, 6, 8, 10} states per reset branch across FOUR architectures:
        (1) Best Deterministic Automaton (DFA): EXHAUSTIVE enumeration over ALL lasso topologies (stem s + cycle L = B)!
        (2) Uniform Erlang Stochastic Clock: optimal uniform tick probability theta* (closed form 1 - (1-1/B) B^{-1/(B-1)}).
        (3) Inhomogeneous Stochastic Clock: closed-form logistic recursion V_B* = V_{B-1}* - (V_{B-1}*)^2 / 4 (~ 4/B)
            implemented with discrete per-state tick probs theta_r = min(1, lambda * q_r / (1 - q_r)).
        (4) Offline B-Bin Oracle: exact 1D Bregman-KL dynamic programming (~ Panter-Dite 9/(4 B^2)).

  Module 4: End-to-End Online Trajectory Verification on Actual Reversed Streams (200,000 steps)
    * Generates real trajectories from the 2-state Reset-Gap machine, reverses them in time, and measures
      empirical online 1-step cross-entropy (bits/step) of:
        - Exact Forward machine M^+ run backwards (empirical regret matches sigma_obs!),
        - Recalibrated Forward ontology M^+_cal (empirical regret matches r_part^-, saving Delta_cal!),
        - Best 2-state-per-branch DFA (K=4 total),
        - 2-state-per-branch Inhomogeneous/Erlang Stochastic Clock (K=4 total, theta* = lambda),
        - Exact Infinite-Counter Bayes Retrodictor (empirical entropy rate h_mu^- = h_mu^+!).

Pure Python 3.12 (zero external dependencies) for exact reproducibility.
"""

from __future__ import annotations
import math
import random


# =============================================================================
# SHARED EXACT INFORMATION-THEORETIC & RESET-GAP HELPERS
# =============================================================================
def h2(p: float) -> float:
    if p <= 0.0 or p >= 1.0:
        return 0.0
    return -p * math.log2(p) - (1.0 - p) * math.log2(1.0 - p)


def ent_vec(probs: list[float]) -> float:
    return -sum(x * math.log2(x) for x in probs if x > 0.0)


def kl_vec(u: list[float], v: list[float]) -> float:
    return sum(a * math.log2(a / b) for a, b in zip(u, v) if a > 0.0)


def kl_geom(p_i: float, p_j: float) -> float:
    """Exact D_KL(Geom(1-p_i) || Geom(1-p_j)) in bits."""
    return math.log2((1.0 - p_i) / (1.0 - p_j)) + (p_i / (1.0 - p_i)) * math.log2(p_i / p_j)


def reset_gap_exact_quantities(p: float, alpha: float, eta: float, k_max: int = 2000) -> dict:
    """Computes exact sigma_obs, Delta_cal(M^+), r_part^-(M^+) (two independent ways), C_mu^+, C_mu^-."""
    p0, p1 = p + eta, p - eta
    T = [[1.0 - alpha, alpha], [alpha, 1.0 - alpha]]
    L_bar = 0.5 * (1.0 / (1.0 - p0) + 1.0 / (1.0 - p1))
    rho = 1.0 / L_bar

    # Forward stationary distribution & statistical complexity
    pi_f0 = 0.5 * rho / (1.0 - p0)
    pi_f1 = 0.5 * rho / (1.0 - p1)
    c_plus = h2(pi_f0)

    # Exact observable entropy production rate sigma_obs (bits/step)
    sigma_obs = rho * 0.5 * alpha * (kl_geom(p0, p1) + kl_geom(p1, p0))

    # Exact recalibration cost Delta_cal(M^+) on the forward 2-state partition
    d_cal = 0.0
    r_part_direct = 0.0
    c_minus_generic = 0.0
    h_mu_plus = (
        pi_f0 * ent_vec([p0, (1.0 - p0) * T[0][0], (1.0 - p0) * T[0][1]])
        + pi_f1 * ent_vec([p1, (1.0 - p1) * T[1][0], (1.0 - p1) * T[1][1]])
    )

    for j in (0, 1):
        denom = T[j][0] / (1.0 - p0) + T[j][1] / (1.0 - p1)
        pi_t = 0.5 * rho * denom
        qt_c = 1.0 - 1.0 / denom
        qt = [qt_c, (1.0 - qt_c) * T[j][0], (1.0 - qt_c) * T[j][1]]
        pj = p0 if j == 0 else p1
        qp = [pj, (1.0 - pj) * T[j][0], (1.0 - pj) * T[j][1]]
        d_cal += pi_t * kl_vec(qt, qp)

        for k in range(k_max):
            w0 = T[j][0] * (p0 ** k)
            w1 = T[j][1] * (p1 ** k)
            w = w0 + w1
            if w < 1e-300:
                break
            pi_jk = 0.5 * rho * w
            q_jk = [(w0 * p0 + w1 * p1) / w, w0 * (1.0 - p0) / w, w1 * (1.0 - p1) / w]
            r_part_direct += pi_jk * kl_vec(q_jk, qt)
            c_minus_generic -= pi_jk * math.log2(pi_jk)

    return {
        "rho": rho,
        "sigma_obs": sigma_obs,
        "d_cal": d_cal,
        "r_part": sigma_obs - d_cal,
        "r_part_direct": r_part_direct,
        "pythag_err": abs((sigma_obs - d_cal) - r_part_direct),
        "c_plus": c_plus,
        "c_minus_generic": c_minus_generic,
        "h_mu": h_mu_plus,
    }


# =============================================================================
# MODULE 1: Pythagorean Decomposition, [0, 1) Sweep, Double Discontinuity & Resonance
# =============================================================================
def run_module_1():
    print("=" * 120)
    print("MODULE 1: Theorems 30.1 & 30.2 — Exact Pythagorean Split, Half-Open [0, 1) Sweep, Discontinuity & Resonance")
    print("=" * 120)

    p = 0.70
    eta = 0.001
    print(f"[1A] Pythagorean Identity & Half-Open Structural Fraction [0, 1) (p={p}, eta={eta}):")
    print(f"    {'alpha':>6s} | {'sigma_obs':>11s} | {'Delta_cal/sig':>13s} | {'Theory a':>8s} | "
          f"{'r_part^-/sig':>12s} | {'Theory 1-a':>10s} | {'Pythag Err':>10s}")
    for alpha in [0.05, 0.25, 0.50, 0.75, 0.95, 1.00]:
        q = reset_gap_exact_quantities(p, alpha, eta)
        sig = q["sigma_obs"]
        print(f"    {alpha:6.2f} | {sig:11.4e} | {q['d_cal']/sig:13.6f} | {alpha:8.2f} | "
              f"{q['r_part']/sig:12.6f} | {1.0-alpha:10.2f} | {q['pythag_err']:10.2e}")

    print(f"\n[1B] Double Complexity Discontinuity as eta -> 0+ (p={p}, alpha=0.20 | H(G_p)={h2(p)/(1-p):.6f}b, "
          f"Lim 1+H(G_p)={1.0+h2(p)/(1-p):.6f}b):")
    alpha = 0.20
    print(f"    {'eta':>10s} | {'sigma_obs':>11s} | {'C_mu^+(eta)':>11s} | {'C_mu^-(eta)':>11s} | {'Jump C^- - C^+':>14s}")
    print(f"    {'0 (exact)':>10s} | {'0.0000e+00':>11s} | {'1.000000':>11s} | {'1.000000':>11s} | {'+0.000000':>14s}")
    for eta_v in [0.20, 0.10, 0.05, 0.01, 0.001, 1e-5]:
        q = reset_gap_exact_quantities(p, alpha, eta_v, k_max=2500)
        print(f"    {eta_v:10.5f} | {q['sigma_obs']:11.4e} | {q['c_plus']:11.6f} | "
              f"{q['c_minus_generic']:11.6f} | {q['c_minus_generic'] - q['c_plus']:+14.6f}")

    print(f"\n[1C] Resonant Merge Audit (alpha=0.20, p=0.70): (p0/p1)^m = ((1-alpha)/alpha)^2 = 16 -> exact merges (0,k)==(1,k+m):")
    # Solve (p + eta_m)/(p - eta_m) = R^(1/m) where R = ((1-alpha)/alpha)^2 = 16
    R_res = ((1.0 - alpha) / alpha) ** 2
    lim_c = 1.0 + h2(p) / (1.0 - p)
    for m in [4, 8, 16, 32, 64]:
        ratio = R_res ** (1.0 / m)
        eta_m = p * (ratio - 1.0) / (ratio + 1.0)
        p0, p1 = p + eta_m, p - eta_m
        T = [[1.0 - alpha, alpha], [alpha, 1.0 - alpha]]
        rho = 1.0 / (0.5 * (1.0 / (1.0 - p0) + 1.0 / (1.0 - p1)))
        # Exact reverse causal states at resonance:
        #   - Unmerged states: (1, 0), ..., (1, m-1)
        #   - Merged states:   {(0, k), (1, k+m)} for ALL k >= 0 (STILL aleph_0 states!)
        c_res = 0.0
        for k in range(m):
            pi_1k = 0.5 * rho * (T[1][0] * (p0 ** k) + T[1][1] * (p1 ** k))
            if pi_1k > 1e-300:
                c_res -= pi_1k * math.log2(pi_1k)
        for k in range(2500):
            pi_0k = 0.5 * rho * (T[0][0] * (p0 ** k) + T[0][1] * (p1 ** k))
            pi_1km = 0.5 * rho * (T[1][0] * (p0 ** (k + m)) + T[1][1] * (p1 ** (k + m)))
            pi_merged = pi_0k + pi_1km
            if pi_merged < 1e-300:
                break
            c_res -= pi_merged * math.log2(pi_merged)
        print(f"    m={m:2d}: eta_m={eta_m:.6f} | C_mu^-(eta_m, merged)={c_res:.6f}b (lim={lim_c:.6f}b, gap={lim_c-c_res:+.6f}b)")
    print()


# =============================================================================
# MODULE 2: Two-Regime Resolution Law & Deep-Tail Minority Acceleration
# =============================================================================
def capped_counter_regret(p: float, alpha: float, eta: float, m: int, k_extra: int = 800) -> float:
    """Exact total KL regret (both branches j=0,1) of K=2*(m+1)-state capped counter."""
    p0, p1 = p + eta, p - eta
    T = [[1.0 - alpha, alpha], [alpha, 1.0 - alpha]]
    rho = 1.0 / (0.5 * (1.0 / (1.0 - p0) + 1.0 / (1.0 - p1)))
    reg = 0.0
    for j in (0, 1):
        t0 = T[j][0] * (p0 ** m) / (1.0 - p0)
        t1 = T[j][1] * (p1 ** m) / (1.0 - p1)
        q_tail = [
            (t0 * p0 + t1 * p1) / (t0 + t1),
            T[j][0] * (p0 ** m) / (t0 + t1),
            T[j][1] * (p1 ** m) / (t0 + t1),
        ]
        for k in range(m, m + k_extra):
            w0, w1 = T[j][0] * (p0 ** k), T[j][1] * (p1 ** k)
            w = w0 + w1
            if w < 1e-300:
                break
            pi_jk = 0.5 * rho * w
            q_jk = [(w0 * p0 + w1 * p1) / w, w0 * (1.0 - p0) / w, w1 * (1.0 - p1) / w]
            reg += pi_jk * kl_vec(q_jk, q_tail)
    return reg


def run_module_2():
    print("=" * 120)
    print("MODULE 2: Theorem 30.3 — Linear-Regime p^m Decay & Deep-Tail Acceleration to Minority Rate p_1 = p - eta")
    print("=" * 120)

    p, alpha = 0.70, 0.20
    # [2A] Small-eta linear regime: Regret_cap(m) / r_part^- vs p^m
    eta_small = 0.001
    q0 = reset_gap_exact_quantities(p, alpha, eta_small)
    r_base = q0["r_part"]
    print(f"[2A] Near-Reversible Linear Regime (p={p}, alpha={alpha}, eta={eta_small}, r_part^-={r_base:.4e}):")
    print(f"    {'m':>3s} | {'K=2(m+1)':>8s} | {'Regret_cap':>11s} | {'Reg/r_part^-':>12s} | {'Theory p^m':>10s} | {'Ratio':>8s}")
    for m in [0, 1, 2, 4, 6, 8, 12, 16]:
        reg = capped_counter_regret(p, alpha, eta_small, m)
        norm = reg / r_base
        th = p ** m
        print(f"    {m:3d} | {2*(m+1):8d} | {reg:11.4e} | {norm:12.6f} | {th:10.6f} | {norm/th:8.5f}")

    # [2B] Fixed eta=0.10 deep-tail crossover: p0=0.80, p=0.70, p1=0.60
    # Exact leading deep-tail formula (gpt-6.2-astra): (rho/2) * p1^m * D_KL(G_{p1} || G_{p0})
    eta_big = 0.10
    p0_b, p1_b = p + eta_big, p - eta_big
    rho_b = 1.0 / (0.5 * (1.0 / (1.0 - p0_b) + 1.0 / (1.0 - p1_b)))
    kl_10 = kl_geom(p1_b, p0_b)
    print(f"\n[2B] Deep-Tail Minority-Rate Crossover (p={p}, alpha={alpha}, eta={eta_big} => p0={p0_b:.2f}, p1={p1_b:.2f}):")
    print(f"    {'m':>3s} | {'K=2(m+1)':>8s} | {'Regret_cap(m)':>13s} | {'Exact Asy':>13s} | {'Ratio':>8s} | {'Per-Step Rate':>14s}")
    prev_m, prev_r = None, None
    for m in [0, 5, 10, 20, 30, 40, 50]:
        reg = capped_counter_regret(p, alpha, eta_big, m, k_extra=700)
        asy = 0.5 * rho_b * (p1_b ** m) * kl_10
        if prev_r is None:
            rate_s = "     ---      "
        else:
            rate_s = f"{(reg / prev_r) ** (1.0 / (m - prev_m)):14.6f}"
        print(f"    {m:3d} | {2*(m+1):8d} | {reg:13.4e} | {asy:13.4e} | {reg/asy:8.5f} | {rate_s}")
        prev_m, prev_r = m, reg
    print()


# =============================================================================
# MODULE 3: The Long-Dwell Retrodiction Ladder — DFA vs. Stochastic Clock vs. Oracle
# =============================================================================
def precompute_branch_atoms(p: float, alpha: float, eta: float, j: int, k_max: int):
    p0, p1 = p + eta, p - eta
    T = [[1.0 - alpha, alpha], [alpha, 1.0 - alpha]]
    rho = 1.0 / (0.5 * (1.0 / (1.0 - p0) + 1.0 / (1.0 - p1)))
    pi_list, q_list, h_list = [], [], []
    for k in range(k_max):
        w0, w1 = T[j][0] * (p0 ** k), T[j][1] * (p1 ** k)
        w = w0 + w1
        if w < 1e-300:
            break
        pi_k = 0.5 * rho * w
        qk = [(w0 * p0 + w1 * p1) / w, w0 * (1.0 - p0) / w, w1 * (1.0 - p1) / w]
        pi_list.append(pi_k)
        q_list.append(qk)
        h_list.append(pi_k * ent_vec(qk))
    return pi_list, q_list, h_list, rho, T, p0, p1


def best_dfa_lasso_regret(pi_list, q_list, h_total, B: int) -> tuple[float, tuple[int, int]]:
    """
    Exhaustively tests ALL B-state deterministic lasso topologies on branch j:
      stem length s in {0, ..., B-1}, cycle length L = B - s in {1, ..., B}.
    State for gap k is k if k < s, else s + ((k - s) % L).
    """
    best_reg = 1e99
    best_top = (B - 1, 1)
    for s in range(B):
        L = B - s
        m_b = [0.0] * B
        py_b = [[0.0, 0.0, 0.0] for _ in range(B)]
        for k, (pk, qk) in enumerate(zip(pi_list, q_list)):
            st = k if k < s else s + ((k - s) % L)
            m_b[st] += pk
            py_b[st][0] += pk * qk[0]
            py_b[st][1] += pk * qk[1]
            py_b[st][2] += pk * qk[2]
        h_part = 0.0
        for st in range(B):
            if m_b[st] > 1e-300:
                qb = [v / m_b[st] for v in py_b[st]]
                h_part += m_b[st] * ent_vec(qb)
        reg = max(0.0, h_part - h_total)
        if reg < best_reg:
            best_reg = reg
            best_top = (s, L)
    return best_reg, best_top


def eval_inhom_stochastic_clock(pi_list, q_list, h_total, thetas: list[float]) -> float:
    """
    Exact KL regret of a B-state feed-forward stochastic clock with per-state tick probabilities
    thetas = [theta_0, ..., theta_{B-2}] (length B-1).
    """
    B = len(thetas) + 1
    m_b = [0.0] * B
    py_b = [[0.0, 0.0, 0.0] for _ in range(B)]
    dist = [0.0] * B
    dist[0] = 1.0
    for pk, qk in zip(pi_list, q_list):
        for b in range(B):
            pb = pk * dist[b]
            m_b[b] += pb
            py_b[b][0] += pb * qk[0]
            py_b[b][1] += pb * qk[1]
            py_b[b][2] += pb * qk[2]
        ndist = [0.0] * B
        for b in range(B - 1):
            th = thetas[b]
            ndist[b] += dist[b] * (1.0 - th)
            ndist[b + 1] += dist[b] * th
        ndist[B - 1] += dist[B - 1]
        dist = ndist
    h_clock = 0.0
    for b in range(B):
        if m_b[b] > 1e-300:
            qb = [v / m_b[b] for v in py_b[b]]
            h_clock += m_b[b] * ent_vec(qb)
    return max(0.0, h_clock - h_total)


def optimal_b_bin_dp(p: float, alpha: float, eta: float, j: int, B_max: int, k_trunc: int, h_list: list[float]) -> list[float]:
    p0, p1 = p + eta, p - eta
    T = [[1.0 - alpha, alpha], [alpha, 1.0 - alpha]]
    rho = 1.0 / (0.5 * (1.0 / (1.0 - p0) + 1.0 / (1.0 - p1)))
    pref_h = [0.0]
    for v in h_list:
        pref_h.append(pref_h[-1] + v)
    total_h = pref_h[-1]

    def interval_cost(a: int, b_incl: int | None) -> float:
        if b_incl is None:
            m0 = 0.5 * rho * T[j][0] * (p0 ** a) / (1.0 - p0)
            m1 = 0.5 * rho * T[j][1] * (p1 ** a) / (1.0 - p1)
            h_ex = total_h - pref_h[a]
        else:
            m0 = 0.5 * rho * T[j][0] * (p0 ** a - p0 ** (b_incl + 1)) / (1.0 - p0)
            m1 = 0.5 * rho * T[j][1] * (p1 ** a - p1 ** (b_incl + 1)) / (1.0 - p1)
            h_ex = pref_h[b_incl + 1] - pref_h[a]
        mt = m0 + m1
        if mt < 1e-300:
            return 0.0
        q_avg = [(m0 * p0 + m1 * p1) / mt, m0 * (1.0 - p0) / mt, m1 * (1.0 - p1) / mt]
        return max(0.0, mt * ent_vec(q_avg) - h_ex)

    INF = 1e99
    dp = [[INF] * (k_trunc + 1) for _ in range(B_max + 1)]
    for a in range(k_trunc + 1):
        dp[1][a] = interval_cost(a, None)
    for b in range(2, B_max + 1):
        for a in range(k_trunc):
            best = INF
            for nxt in range(a + 1, k_trunc + 1):
                val = interval_cost(a, nxt - 1) + dp[b - 1][nxt]
                if val < best:
                    best = val
            dp[b][a] = best
    return [dp[b][0] for b in range(1, B_max + 1)]


def run_module_3():
    print("=" * 120)
    print("MODULE 3: Theorem 30.4 — Long-Dwell Retrodiction Ladder: DFA (B^0) vs. Stochastic Clock (B^-1) vs. Oracle (B^-2)")
    print("=" * 120)

    # Exact closed-form continuous-limit recursion V_B* = V_{B-1}* - (V_{B-1}*)^2 / 4
    V_star = [0.0, 1.0]
    for b in range(2, 12):
        V_star.append(V_star[-1] - 0.25 * (V_star[-1] ** 2))

    alpha = 0.20
    for p, eta, k_max, k_trunc in [(0.95, 0.0005, 1600, 250), (0.99, 0.0001, 4500, 750)]:
        lam = 1.0 - p
        pi_list, q_list, h_list, _, _, _, _ = precompute_branch_atoms(p, alpha, eta, j=0, k_max=k_max)
        h_total = sum(h_list)
        base_reg, _ = best_dfa_lasso_regret(pi_list, q_list, h_total, B=1)
        dp_regs = optimal_b_bin_dp(p, alpha, eta, j=0, B_max=10, k_trunc=k_trunc, h_list=h_list)

        print(f"\n  [p = {p:.2f} (lambda = {lam:.2f}, mean gap = {p/lam:.0f}), alpha = {alpha}, eta = {eta}, j = 0 branch]:")
        print(f"    {'B':>2s} | {'BestDFA (s,L)':>16s} | {'UnifErlang':>10s} | {'InhomClock':>10s} | {'Theory V_B*':>11s} | "
              f"{'Oracle DP':>10s} | {'DFA/Inh':>7s} | {'DFA/Ora':>7s}")
        for B in [1, 2, 3, 4, 6, 8, 10]:
            dfa_r, top = best_dfa_lasso_regret(pi_list, q_list, h_total, B)
            if B == 1:
                unif_r = base_reg
                inhom_r = base_reg
            else:
                # Closed-form Uniform Erlang rate: q* = B^{-1/(B-1)}, theta* = min(1, lam * q* / (1 - q*))
                q_u = B ** (-1.0 / (B - 1.0))
                th_u = min(1.0, lam * q_u / (1.0 - q_u))
                unif_r = eval_inhom_stochastic_clock(pi_list, q_list, h_total, [th_u] * (B - 1))

                # Closed-form Inhomogeneous Clock rates from V_B* recursion:
                #   q_r* = 1 - V_{B-1-r}* / 2, u_r* = q_r* / (1 - q_r*) = 2 / V_{B-1-r}* - 1, theta_r = min(1, lam * u_r*)
                thetas_inh = []
                for r in range(B - 1):
                    v_rem = V_star[B - 1 - r]
                    q_r = 1.0 - 0.5 * v_rem
                    u_r = q_r / (1.0 - q_r)
                    thetas_inh.append(min(1.0, lam * u_r))
                inhom_r = eval_inhom_stochastic_clock(pi_list, q_list, h_total, thetas_inh)

            ora_r = dp_regs[B - 1]
            dfa_s = f"{dfa_r/base_reg:.4f} ({top[0]},{top[1]})"
            print(f"    {B:2d} | {dfa_s:>16s} | {unif_r/base_reg:10.4f} | {inhom_r/base_reg:10.4f} | "
                  f"{V_star[B]:11.4f} | {ora_r/base_reg:10.4f} | {dfa_r/inhom_r:6.2f}x | {dfa_r/ora_r:6.2f}x")
    print()


# =============================================================================
# MODULE 4: End-to-End Monte Carlo Online Verification on Reversed Streams
# =============================================================================
def run_module_4():
    print("=" * 120)
    print("MODULE 4: End-to-End Online Trajectory Verification on Actual Reversed Streams (1,000,000 steps)")
    print("=" * 120)
    rng = random.Random(3004)
    p, alpha, eta = 0.90, 0.20, 0.04
    p0, p1 = p + eta, p - eta
    T = [[1.0 - alpha, alpha], [alpha, 1.0 - alpha]]
    q_ex = reset_gap_exact_quantities(p, alpha, eta, k_max=3000)

    # Generate 1,000,000-step stationary forward stream from Reset-Gap generator
    N_steps = 1_000_000
    burn = 2_000
    # Start from stationary distribution
    pi_f0 = 0.5 * q_ex["rho"] / (1.0 - p0)
    st = 0 if rng.random() < pi_f0 else 1
    stream = []
    for step in range(N_steps + burn):
        pj = p0 if st == 0 else p1
        if rng.random() < pj:
            sym = 2  # 'c'
        else:
            nxt = 0 if rng.random() < T[st][0] else 1
            sym = nxt
            st = nxt
        if step >= burn:
            stream.append(sym)

    # Reverse the stream in time!
    rev = stream[::-1]

    # Precompute emission tables for 5 online retrodictors:
    #   (1) Literal forward machine M^+ (2 states: last reset label j)
    q_fwd = [
        [(1.0 - p0) * T[0][0], (1.0 - p0) * T[0][1], p0],  # probs of [0, 1, c]
        [(1.0 - p1) * T[1][0], (1.0 - p1) * T[1][1], p1],
    ]
    #   (2) Recalibrated forward ontology M^+_cal (2 states)
    q_cal = []
    for j in (0, 1):
        denom = T[j][0] / (1.0 - p0) + T[j][1] / (1.0 - p1)
        qt_c = 1.0 - 1.0 / denom
        q_cal.append([(1.0 - qt_c) * T[j][0], (1.0 - qt_c) * T[j][1], qt_c])

    #   (3) Best 2-state-per-branch DFA (K=4 total: capped counter m=1 -> states (j, k=0) and (j, k>=1))
    q_dfa4 = [[None, None], [None, None]]
    for j in (0, 1):
        # k = 0 exact
        q_dfa4[j][0] = [
            T[j][0] * (1.0 - p0),
            T[j][1] * (1.0 - p1),
            T[j][0] * p0 + T[j][1] * p1,
        ]
        # k >= 1 tail
        t0 = T[j][0] * p0 / (1.0 - p0)
        t1 = T[j][1] * p1 / (1.0 - p1)
        q_dfa4[j][1] = [
            T[j][0] * p0 / (t0 + t1),
            T[j][1] * p1 / (t0 + t1),
            (t0 * p0 + t1 * p1) / (t0 + t1),
        ]

    #   (4) 2-state-per-branch Stochastic Clock (K=4 total: theta = 1 - p = 0.10, exact optimal emissions for S in {0, 1})
    lam = 1.0 - p
    th_sc = lam
    q_sc4 = [[None, None], [None, None]]
    for j in (0, 1):
        # Exact analytical emissions under stochastic tick prob th_sc
        m_b = [0.0, 0.0]
        py_b = [[0.0, 0.0, 0.0], [0.0, 0.0, 0.0]]
        d0 = 1.0
        for k in range(1200):
            w0, w1 = T[j][0] * (p0 ** k), T[j][1] * (p1 ** k)
            w = w0 + w1
            if w < 1e-300:
                break
            qk = [w0 * (1.0 - p0) / w, w1 * (1.0 - p1) / w, (w0 * p0 + w1 * p1) / w]
            for b, wb in ((0, d0), (1, 1.0 - d0)):
                pb = w * wb
                m_b[b] += pb
                for y in range(3):
                    py_b[b][y] += pb * qk[y]
            d0 *= (1.0 - th_sc)
        for b in (0, 1):
            q_sc4[j][b] = [v / m_b[b] for v in py_b[b]]

    # Find first synchronizing symbol (0 or 1) in rev
    t_sync = next(i for i, sym in enumerate(rev) if sym in (0, 1))
    cur_j = rev[t_sync]
    cur_k = 0
    sc_state = 0

    ce_exact = 0.0
    ce_fwd = 0.0
    ce_cal = 0.0
    ce_dfa4 = 0.0
    ce_sc4 = 0.0
    n_eval = 0

    for y in rev[t_sync + 1:]:
        # (5) Exact infinite-counter retrodictor q^-(y | cur_j, cur_k)
        w0 = T[cur_j][0] * (p0 ** cur_k)
        w1 = T[cur_j][1] * (p1 ** cur_k)
        w = w0 + w1
        q_true = [w0 * (1.0 - p0) / w, w1 * (1.0 - p1) / w, (w0 * p0 + w1 * p1) / w]

        ce_exact -= math.log2(q_true[y])
        ce_fwd -= math.log2(q_fwd[cur_j][y])
        ce_cal -= math.log2(q_cal[cur_j][y])
        ce_dfa4 -= math.log2(q_dfa4[cur_j][0 if cur_k == 0 else 1][y])
        ce_sc4 -= math.log2(q_sc4[cur_j][sc_state][y])
        n_eval += 1

        if y in (0, 1):
            cur_j = y
            cur_k = 0
            sc_state = 0
        else:
            cur_k += 1
            if sc_state == 0 and rng.random() < th_sc:
                sc_state = 1

    ce_exact /= n_eval
    ce_fwd /= n_eval
    ce_cal /= n_eval
    ce_dfa4 /= n_eval
    ce_sc4 /= n_eval

    # Exact theoretical regrets for DFA-4 and SC-4
    dfa4_th = capped_counter_regret(p, alpha, eta, m=1, k_extra=1200)
    sc4_th = 0.0
    for j in (0, 1):
        pl, ql, hl, _, _, _, _ = precompute_branch_atoms(p, alpha, eta, j=j, k_max=1200)
        sc4_th += eval_inhom_stochastic_clock(pl, ql, sum(hl), [th_sc])

    print(f"  Stream: p={p}, alpha={alpha}, eta={eta} | Synchronized at step t_sync={t_sync} | Evaluated steps={n_eval:,}")
    print(f"  Empirical entropy rate h_mu^- = {ce_exact:.6f} bits/step (exact h_mu^+ = {q_ex['h_mu']:.6f})")
    print(f"    {'Online Retrodictor':<38s} | {'Emp Regret':>11s} | {'Theory':>11s} | {'Rel to r_part^-':>15s}")
    rows = [
        ("1. Literal Forward M^+ (K=2)", ce_fwd - ce_exact, q_ex["sigma_obs"]),
        ("2. Recalibrated Forward M^+_cal (K=2)", ce_cal - ce_exact, q_ex["r_part"]),
        ("3. Best 4-State DFA (K=4, m=1)", ce_dfa4 - ce_exact, dfa4_th),
        ("4. 4-State Stochastic Clock (K=4)", ce_sc4 - ce_exact, sc4_th),
    ]
    for name, emp_r, th_r in rows:
        print(f"    {name:<38s} | {emp_r:11.6f} | {th_r:11.6f} | {emp_r / q_ex['r_part']:14.4f}x")
    print(f"  Empirical Calibration Gain (M^+ - M^+_cal) = {ce_fwd - ce_cal:.6f} (exact Delta_cal = {q_ex['d_cal']:.6f})")
    print()


if __name__ == "__main__":
    run_module_1()
    run_module_2()
    run_module_3()
    run_module_4()
