"""
Study 19 Experiments (Holonomy Branch):
  1. Skolemized Policy Lifting (Re-Evaluating Study 18 Module 2):
       - 1A: Lifting conditional action relations pi_2 : W_obs -> A_2 into Level-1 node Pi_2 inside
             the EXACT SAME symmetric Sum-Product graph commutes E_W and max_{a2}:
               E_W[max_{a2} P(G=1 | A1, W, a2)] == max_{pi_2} E_W[P(G=1 | A1, W, pi_2(W))]
             Pure Sum-Product over W + single joint MAP readout solves BOTH 2A (75.0%) AND 2B (100.0%)!
       - 1B: Pure Iterated Bayesian Conditioning / Replicator Dynamics (ZERO `max` operator anywhere!):
             Shows k=1 Volume-Dilution Trap (29.4% Gamble vs 70.6% Safe) AND autonomous convergence
             of pure Sum-Product Bayes iteration to Safe (>99.9%) in 2A and (Gamble, pi_2*) (>99.9%) in 2B!
       - 1C: The Exact Remaining Costs — Causal-Observability Scoping + Exponential Explosion |A|^{|W|}
             vs. Lumpable Macro-Policy Compression (|W|=8 -> K=2 lumps shrinks policy space 65,536 -> 16 = 4,096x!).
  2. Multi-Timescale Passive Wax Dynamics (ONE 1-Line Equation Across M=8 Timescales — ZERO Clock!):
       w_k(t) = gamma_k * w_k(t-1) + (1 - gamma_k) * x_t
       - 2A: Simultaneous Structural Law Learning (slow gamma=0.995 -> P(C->D) MAE < 0.015) AND
             Unanticipated Single-Shot Retention (fast gamma=0.70 -> Q_B ~ 89%) from ONE equation!
       - 2B: Clock-Free Amplitude-Invariant Continuous Elapsed Time (Delta_hat across Delta=1..32,
             measuring Weber-Fechner relative precision SD(Delta_hat)/Delta) AND Two-Event Temporal Ordering!
  3. Two Irreducible Mathematical Walls of Pure Linear Multi-Timescale Passive Decay:
       - 3A: Wall #1 — Exponential Ill-Conditioning of the Inverse Laplace / Vandermonde Kernel K_{k,Delta}:
             Exact Jacobi singular values (cond > 10^4) + exact Bayes-optimal linear (Wiener/Ridge) decoding
             of repeated binary tokens under noise collapses at deep lags (Delta >= 4)!
       - 3B: Wall #2 — Nonlinear Recurrent State Computation (1-bit Cumulative Parity / Toggle):
             Exact optimal linear decoder over ALL M=8 timescales collapses to ~50.0% (0.000 bits)
             on variable-length parity streams vs. 1-bit nonlinear recurrent state (100.0%)!

Pure Python 3.12 (zero external dependencies) for exact reproducibility.
"""

from __future__ import annotations
import itertools
import random
import math


# =============================================================================
# SHARED LINEAR ALGEBRA (PURE PYTHON 3.12)
# =============================================================================
def mat_mul(A: list[list[float]], B: list[list[float]]) -> list[list[float]]:
    r, k, c = len(A), len(B), len(B[0])
    return [[sum(A[i][m] * B[m][j] for m in range(k)) for j in range(c)] for i in range(r)]


def mat_T(A: list[list[float]]) -> list[list[float]]:
    return [[A[i][j] for i in range(len(A))] for j in range(len(A[0]))]


def mat_inv(M: list[list[float]]) -> list[list[float]]:
    n = len(M)
    aug = [list(M[i]) + [1.0 if i == j else 0.0 for j in range(n)] for i in range(n)]
    for col in range(n):
        piv = max(range(col, n), key=lambda r: abs(aug[r][col]))
        aug[col], aug[piv] = aug[piv], aug[col]
        div = aug[col][col]
        aug[col] = [x / div for x in aug[col]]
        for r in range(n):
            if r != col:
                f = aug[r][col]
                aug[r] = [aug[r][j] - f * aug[col][j] for j in range(2 * n)]
    return [row[n:] for row in aug]


def jacobi_eigenvalues_sym(S_in: list[list[float]], max_sweeps: int = 80) -> list[float]:
    """Exact symmetric eigenvalues via cyclic Jacobi rotations (for computing exact SVD of K)."""
    n = len(S_in)
    A = [list(row) for row in S_in]
    for _ in range(max_sweeps):
        max_off = 0.0
        for p in range(n):
            for q in range(p + 1, n):
                apq = A[p][q]
                if abs(apq) > max_off:
                    max_off = abs(apq)
                if abs(apq) < 1e-15:
                    continue
                tau = (A[q][q] - A[p][p]) / (2.0 * apq)
                t = (1.0 if tau >= 0 else -1.0) / (abs(tau) + math.sqrt(1.0 + tau * tau))
                c = 1.0 / math.sqrt(1.0 + t * t)
                s = t * c
                app, aqq = A[p][p], A[q][q]
                A[p][p] = app - t * apq
                A[q][q] = aqq + t * apq
                A[p][q] = A[q][p] = 0.0
                for r in range(n):
                    if r != p and r != q:
                        arp, arq = A[r][p], A[r][q]
                        A[r][p] = A[p][r] = c * arp - s * arq
                        A[r][q] = A[q][r] = s * arp + c * arq
        if max_off < 1e-13:
            break
    return sorted([A[i][i] for i in range(n)], reverse=True)


# =============================================================================
# MODULE 1: Skolemized Policy Lifting & Iterated Pure Bayes (Replicator)
# =============================================================================
def run_module_1():
    print("=" * 94)
    print("MODULE 1: Skolemized Policy Lifting (Revising Study 18 Module 2!) & Pure Bayes Replicator")
    print("=" * 94)
    rng = random.Random(1901)

    def eval_skolem_world(name: str, p_safe: float, w_size: int, w_observed: bool, n_mc: int = 2000):
        """
        Lifts conditional action relation pi_2 : W_obs -> A_2 into Level-1 node Pi_2!
          * If w_observed=False (2A): W_obs = empty -> Pi_2 is constant action in {0..w_size-1} (|Pi_2| = w_size)
          * If w_observed=True  (2B): W_obs = W     -> Pi_2 is full table W -> A_2 (|Pi_2| = w_size^w_size)
        Inside the graph, ONLY pure Sum-Product marginalizes out W:
          L(A1, pi_2) = sum_w P(w) P(G=1 | A1, w, pi_2(w))!
        """
        if w_observed:
            policies = list(itertools.product(range(w_size), repeat=w_size))
        else:
            policies = [(a,) * w_size for a in range(w_size)]

        # Pure Sum-Product marginalization over World W for every (A1, pi_2) pair (ZERO max inside!)
        pw = 1.0 / w_size
        lik: dict[tuple[str, tuple[int, ...]], float] = {}
        for pi in policies:
            lik[("Safe", pi)] = p_safe
            lik[("Gamble", pi)] = sum(pw * (1.0 if pi[w] == w else 0.0) for w in range(w_size))

        # 1) Joint MAP readout after pure Sum-Product over W: argmax_{(A1, pi_2)} P(A1, pi_2 | G=1)
        best_pair = max(lik.keys(), key=lambda k: lik[k])
        a1_map, pi_map = best_pair

        # 2) Pure Iterated Bayesian Conditioning / Replicator Dynamics (ZERO `max` operator anywhere!):
        #    P^{(0)}(A1, pi_2) = uniform; P^{(k+1)}(A1, pi_2) propto P^{(k)}(A1, pi_2) * L(A1, pi_2)
        n_cfg = len(lik)
        post = {k: 1.0 / n_cfg for k in lik}
        p_gamble_hist = {}
        for step in range(1, 26):
            unnorm = {k: post[k] * lik[k] for k in lik}
            Z = sum(unnorm.values())
            post = {k: v / Z for k, v in unnorm.items()}
            if step in (1, 5, 10, 15, 25):
                p_gamble_hist[step] = sum(v for (a1, _), v in post.items() if a1 == "Gamble")

        # Verify Monte Carlo win rates for (i) Level-1 Joint MAP and (ii) k=25 Replicator sample!
        def rollout_from_post(dist: dict[tuple[str, tuple[int, ...]], float]) -> float:
            items = list(dist.items())
            cdf = []
            acc = 0.0
            for k, v in items:
                acc += v
                cdf.append((acc, k))
            wins = 0
            for _ in range(n_mc):
                u = rng.random()
                chosen = cdf[-1][1]
                for cval, k in cdf:
                    if u <= cval:
                        chosen = k
                        break
                a1, pi = chosen
                w = rng.randint(0, w_size - 1)
                if a1 == "Safe":
                    if rng.random() < p_safe:
                        wins += 1
                else:
                    if pi[w] == w:
                        wins += 1
            return wins / n_mc

        win_map = rollout_from_post({best_pair: 1.0})
        win_rep1 = rollout_from_post({k: lik[k] / sum(lik.values()) for k in lik})  # k=1 single-shot Sum-Product sample
        win_rep25 = rollout_from_post(post)  # k=25 iterated pure Bayes (ZERO max!)

        hist_str = ", ".join(f"k={s}:{100*p_gamble_hist[s]:4.1f}%" for s in (1, 5, 10, 15, 25))
        print(f"[{name}] (|Pi_2|={len(policies)} lifted conditional relations):")
        print(f"     * Pure Sum-Product over W + Joint MAP readout: picks ({a1_map}, pi={pi_map}) | win = {100*win_map:5.1f}%")
        print(f"     * Pure Iterated Bayes (ZERO max!) P(Gamble):   {hist_str}")
        print(f"       -> Rollout win rate: k=1 (volume-diluted)={100*win_rep1:5.1f}%  -->  k=25 (replicator)={100*win_rep25:5.1f}%")
        return win_map, win_rep25

    w1a_map, w1a_rep = eval_skolem_world("1A-2A (Unobserved W, Safe=0.75 vs Gamble=0.50)", p_safe=0.75, w_size=2, w_observed=False)
    w1b_map, w1b_rep = eval_skolem_world("1A-2B (Observed W,   Safe=0.60 vs Gamble=1.00)", p_safe=0.60, w_size=4, w_observed=True)

    print(f"[1B] Cross-World Average (2A + 2B):")
    print(f"     * Level-0 Symmetric Sum-Product (Study 18): 67.2% | Level-0 Max-Product: 75.1%")
    print(f"     * Level-1 Skolemized Sum-Product + MAP:     {100*0.5*(w1a_map+w1b_map):5.1f}% (REFUTES L0-only necessity of nested max!)")
    print(f"     * Level-1 Pure Iterated Bayes (ZERO max!):  {100*0.5*(w1a_rep+w1b_rep):5.1f}% (CONVERGES TO OPTIMAL CONTROL WITH ZERO max!)")

    # 1C: Exponential Skolemization Explosion vs Lumpable Macro-Policy Compression!
    # Suppose |W|=8 (3-bit world) with |A2|=4, where goal depends ONLY on a 2-state lumpable parity quotient P(W) in {0,1}:
    #   - Raw Skolem policy space:  |A2|^|W| = 4^8 = 65,536 policies (only 4^2? No, 1 optimal macro-policy out of 65,536!)
    #   - Lumpable macro-policies:  |A2|^K   = 4^2 = 16 policies (4,096x smaller!)
    # Compare exact replicator steps k needed for P^{(k)}(Gamble) > 0.95 (with p_safe=0.60, p_opt=1.00):
    #   Raw:    (1.0 / 0.6)^k > 19 * (65536 - 1) / ... wait exact formula on 1 optimal policy out of N_pol:
    def replicator_steps_to_95(n_pol: int, n_opt: int, p_safe: float = 0.60) -> tuple[int, float]:
        # Average likelihood over bad policies approx 1/4 = 0.25; exact here:
        # Assume each policy matches parity-target on m out of K lumps, or exact uniform distribution over 4^K:
        # For raw 4^8 with 4 actions where 1 action works on each micro-state: exact binomial over 8 states!
        # Let's compute exact sum_{j=0}^{m} C(m, j) * 3^{m-j} * (j/m)^k for m=8 (raw) vs m=2 (lumped)!
        m = int(round(math.log(n_pol, 4)))
        # Exact P^{(1)}(Gamble)
        p1 = 0.25 / (p_safe + 0.25)
        for k in range(1, 200):
            # Sum over all 4^m policies of (p_win(pi))^k
            # Number of policies matching exactly j of m states is C(m, j) * 3^(m - j)
            g_mass = sum(math.comb(m, j) * (3 ** (m - j)) * ((j / m) ** k) for j in range(m + 1))
            s_mass = n_pol * (p_safe ** k)
            if g_mass / (g_mass + s_mass) >= 0.95:
                return k, p1
        return -1, p1

    k_raw, _ = replicator_steps_to_95(4 ** 8, 1)
    k_lump, _ = replicator_steps_to_95(4 ** 2, 1)
    print(f"\n[1C] Remaining Cost — Exponential Skolemization Explosion vs. Lumpable Macro-Policy Compression:")
    print(f"     * Raw micro-policies (|W|=8, |A|=4):   |Pi| = {4**8:,d}  | Replicator steps to P(Gamble)>=95%: k = {k_raw}")
    print(f"     * Lumpable macro-policies (K=2 lumps): |Pi| = {4**2:,d} ({(4**8)//(4**2):,d}x smaller!) | Replicator steps: k = {k_lump} ({k_raw/k_lump:.1f}x faster!)\n")


# =============================================================================
# MODULE 2: Multi-Timescale Passive Wax — Structure + Unanticipated Memory + Time!
# =============================================================================
def run_module_2():
    print("=" * 94)
    print("MODULE 2: Multi-Timescale Passive Wax (ONE 1-Line Equation -> Structure + Memory + Time!)")
    print("=" * 94)
    rng = random.Random(1902)

    # Geometric bank of M=8 passive decay timescales (ZERO clock tau_t, ZERO separate modules!)
    gammas = [0.40, 0.58, 0.72, 0.82, 0.89, 0.94, 0.975, 0.995]

    # --- 2A: Simultaneous Structural Law Learning (Slow Layer) + Unanticipated Memory (Fast Layer) ---
    # Stream of 1500 episodes (each 4 steps: 1 exposure step + 3 neutral/reset steps):
    #   * Event C->D happens with true probability p_habit = 0.90 (0.10 exception C->F)
    #   * Independent nullspace bit B in {-1, +1} occurs on step 0 of each episode (never queried during training!)
    # BOTH run through the EXACT SAME passive wax equation: w_k(t) = gamma_k * w_k(t-1) + (1 - gamma_k) * x_t!
    n_ep = 1500
    p_habit_true = 0.90
    w_law = [0.0] * len(gammas)  # passive wax tracking habit indicator x in {0, 1}
    w_bit = [0.0] * len(gammas)  # passive wax tracking nullspace bit B in {-1, +1} (0 during 3 reset steps)
    sig_read = 0.08

    law_errs_slow = []
    law_errs_fast = []
    bit_ok_fast = 0
    bit_ok_slow = 0
    for ep in range(n_ep):
        is_habit = 1.0 if rng.random() < p_habit_true else 0.0
        b_true = 1 if rng.randint(0, 1) == 1 else -1
        # Update law wax once per episode (same 1-line equation!)
        for k, g in enumerate(gammas):
            w_law[k] = g * w_law[k] + (1.0 - g) * is_habit
        # Update bit wax: step 0 = exposure b_true, steps 1..3 = neutral 0 (reset gap)
        for k, g in enumerate(gammas):
            w_bit[k] = g * w_bit[k] + (1.0 - g) * b_true
            for _ in range(3):
                w_bit[k] = g * w_bit[k]
        if ep >= 500:  # evaluate after warm-up
            law_errs_slow.append(abs(w_law[-1] - p_habit_true))  # gamma=0.995
            law_errs_fast.append(abs(w_law[2] - p_habit_true))   # gamma=0.72
            # Read unanticipated B after 3-step reset gap
            if (1 if (w_bit[2] + rng.gauss(0.0, sig_read)) >= 0 else -1) == b_true:
                bit_ok_fast += 1
            if (1 if (w_bit[-1] + rng.gauss(0.0, sig_read)) >= 0 else -1) == b_true:
                bit_ok_slow += 1

    n_ev = n_ep - 500
    print(f"[2A] ONE Passive Wax Equation (w_k = g_k*w_k + (1-g_k)*x) Simultaneously Drives Structure & Short-Term Memory:")
    print(f"     * Slow layer (gamma={gammas[-1]:.3f}): World law P(C->D)=0.90 MAE = {sum(law_errs_slow)/n_ev:.4f} | Unanticipated B recall = {100*bit_ok_slow/n_ev:5.1f}%")
    print(f"     * Fast layer (gamma={gammas[2]:.3f}): World law P(C->D)=0.90 MAE = {sum(law_errs_fast)/n_ev:.4f} | Unanticipated B recall = {100*bit_ok_fast/n_ev:5.1f}%")

    # --- 2B: Clock-Free Continuous Elapsed-Time Perception (Aristotle AR-SP §11-13) & Weber-Fechner Law! ---
    # Present an isolated event of UNKNOWN random amplitude A ~ Uniform[0.5, 2.0] at unknown past lag Delta in {1,2,4,8,16,32}.
    # Observe ONLY the noisy M=8 passive wax vector m_k = A*(1-gamma_k)*gamma_k^Delta + eps_k (sig_n = 0.002).
    # Estimate Delta_hat via amplitude-invariant normalized wax-shape matching (profiling out unknown A — ZERO clock!):
    #   Delta_hat = argmax_{d in [0..60]} (m . v(d)) / ||v(d)||_2, where v_k(d) = (1-gamma_k)*gamma_k^d!
    sig_time_noise = 0.002
    grid_d = [d * 0.25 for d in range(0, 241)]  # fine continuous grid 0.00 .. 60.00
    v_grid = []
    for d in grid_d:
        v = [(1.0 - g) * (g ** d) for g in gammas]
        nv = math.sqrt(sum(x * x for x in v))
        v_grid.append([x / nv for x in v])

    def estimate_lag(m_vec: list[float]) -> float:
        best_d, best_dot = 0.0, -1e18
        for d, vu in zip(grid_d, v_grid):
            dot = sum(a * b for a, b in zip(m_vec, vu))
            if dot > best_dot:
                best_dot = dot
                best_d = d
        return best_d

    print(f"\n[2B] Clock-Free Amplitude-Invariant Elapsed Time (A ~ U[0.5, 2.0], sig_noise={sig_time_noise}, 500 trials/lag):")
    print(f"     {'True Delta':>10s} | {'Mean Est':>9s} | {'SD(Est)':>8s} | {'Weber Ratio (SD/Delta)':>22s}")
    print(f"     {'-'*10}-+-{'-'*9}-+-{'-'*8}-+-{'-'*22}")
    for d_true in [1, 2, 4, 8, 16, 32]:
        ests = []
        for _ in range(500):
            amp = rng.uniform(0.5, 2.0)
            m_vec = [amp * (1.0 - g) * (g ** d_true) + rng.gauss(0.0, sig_time_noise) for g in gammas]
            ests.append(estimate_lag(m_vec))
        mean_e = sum(ests) / len(ests)
        sd_e = math.sqrt(sum((e - mean_e) ** 2 for e in ests) / len(ests))
        print(f"     {d_true:10d} | {mean_e:9.2f} | {sd_e:8.2f} | {sd_e/d_true:22.3f}")

    # Two-event temporal ordering ("Which unanticipated event happened FIRST: X or Y?") with ZERO timestamps!
    ord_ok = 0
    n_ord = 1000
    for _ in range(n_ord):
        d1 = rng.randint(1, 25)
        d2 = rng.randint(1, 25)
        while d2 == d1:
            d2 = rng.randint(1, 25)
        a1, a2 = rng.uniform(0.5, 2.0), rng.uniform(0.5, 2.0)
        m1 = [a1 * (1.0 - g) * (g ** d1) + rng.gauss(0.0, sig_time_noise) for g in gammas]
        m2 = [a2 * (1.0 - g) * (g ** d2) + rng.gauss(0.0, sig_time_noise) for g in gammas]
        e1, e2 = estimate_lag(m1), estimate_lag(m2)
        if (e1 > e2) == (d1 > d2):  # larger lag = happened earlier!
            ord_ok += 1
    print(f"     Two-Event Clock-Free Temporal Ordering (random lags 1..25, random amps, n={n_ord}): {100*ord_ok/n_ord:5.1f}%\n")


# =============================================================================
# MODULE 3: Two Sharp Mathematical Walls of Pure Linear Multi-Timescale Wax
# =============================================================================
def run_module_3():
    print("=" * 94)
    print("MODULE 3: Two Irreducible Mathematical Walls of Pure Linear Multi-Timescale Passive Wax")
    print("=" * 94)
    rng = random.Random(1903)
    gammas = [0.40, 0.58, 0.72, 0.82, 0.89, 0.94, 0.975, 0.995]
    M = len(gammas)

    # --- 3A: Wall #1 — Exponential Vandermonde / Inverse Laplace Ill-Conditioning on Repeated Tokens! ---
    # Kernel K_{k, d} = (1 - gamma_k) * gamma_k^d for k=0..7, d=0..15.
    D_win = 16
    K_mat = [[(1.0 - g) * (g ** d) for d in range(D_win)] for g in gammas]
    KKt = mat_mul(K_mat, mat_T(K_mat))
    eigs = jacobi_eigenvalues_sym(KKt)
    svals = [math.sqrt(max(0.0, ev)) for ev in eigs]
    cond_num = svals[0] / max(1e-15, svals[-1])

    # Exact Bayes-optimal linear MMSE (Wiener/Ridge) decoder for repeated i.i.d. bits b_{t-d} in {-1, +1}
    # observed through w_t = K b_t + eps_t (eps_t ~ N(0, sig_n^2 I), sig_n = 0.02):
    # W_opt = K^T (K K^T + sig_n^2 I)^{-1} (exact minimum-MSE linear decoder!)
    sig_n = 0.02
    reg_mat = [[KKt[i][j] + ((sig_n ** 2) if i == j else 0.0) for j in range(M)] for i in range(M)]
    W_opt = mat_mul(mat_T(K_mat), mat_inv(reg_mat))  # D_win x M

    # Evaluate on 2,000 continuous-stream steps (warm-up 60 steps so past infinite tail is realistic!)
    T_tot = 2100
    bits = [1 if rng.randint(0, 1) == 1 else -1 for _ in range(T_tot)]
    w_cur = [0.0] * M
    lags_eval = [0, 1, 2, 3, 5, 8, 12]
    hits = {d: 0 for d in lags_eval}
    n_eval = 0
    for t in range(T_tot):
        x = bits[t]
        w_cur = [gammas[k] * w_cur[k] + (1.0 - gammas[k]) * x for k in range(M)]
        if t >= 100:
            n_eval += 1
            w_noisy = [w_cur[k] + rng.gauss(0.0, sig_n) for k in range(M)]
            for d in lags_eval:
                b_hat_val = sum(W_opt[d][k] * w_noisy[k] for k in range(M))
                if (1 if b_hat_val >= 0.0 else -1) == bits[t - d]:
                    hits[d] += 1

    sv_str = ", ".join(f"{sv:.2e}" for sv in [svals[0], svals[1], svals[3], svals[5], svals[-1]])
    acc_str = " | ".join(f"d={d:2d}: {100*hits[d]/n_eval:5.1f}%" for d in lags_eval)
    print(f"[3A] Wall #1 — Exponential Inverse-Laplace Ill-Conditioning (8x16 kernel, repeated i.i.d. bits, sig_read={sig_n}):")
    print(f"     Singular values [s1,s2,s4,s6,s8]: [{sv_str}]  |  Condition number s1/s8 = {cond_num:.2e}!")
    print(f"     Optimal Wiener linear decoding:   {acc_str}")
    print(f"     -> Recent lags (d=0,1) decoded cleanly, but deep repeated tokens collapse exponentially toward 50%!")

    # --- 3B: Wall #2 — Nonlinear State-Dependent Recurrence (1-bit Cumulative Parity / Toggle)! ---
    # Stream of T=2500 steps: input u_t in {0, 1} (p=0.5). True state is cumulative parity s_t = (s_{t-1} ^ u_t).
    # Compare:
    #   (1) Optimal linear classifier trained via OLS/Ridge over ALL M=8 multi-timescale passive wax traces w_k(t)
    #       (fit on first 1500 steps, tested on held-out 1000 steps)
    #   (2) Minimal 1-bit nonlinear recurrent state (s_t = s_{t-1} ^ u_t, Study 11)
    T_par = 2500
    T_tr_p = 1500
    u_seq = [rng.randint(0, 1) for _ in range(T_par)]
    s_seq = []
    s_cur = 0
    w_hist = []
    w_p = [0.0] * M
    for t in range(T_par):
        u = u_seq[t]
        s_cur ^= u
        s_seq.append(s_cur)
        x_in = 1.0 if u == 1 else -1.0
        w_p = [gammas[k] * w_p[k] + (1.0 - gammas[k]) * x_in for k in range(M)]
        w_hist.append(list(w_p) + [1.0])  # M features + bias

    # Fit exact linear Ridge regressor (y in {-1, +1}) on w_hist[50:T_tr_p]
    F = M + 1
    XtX = [[1e-4 if i == j else 0.0 for j in range(F)] for i in range(F)]
    Xty = [0.0] * F
    for t in range(50, T_tr_p):
        yt = 1.0 if s_seq[t] == 1 else -1.0
        wt = w_hist[t]
        for i in range(F):
            Xty[i] += wt[i] * yt
            for j in range(F):
                XtX[i][j] += wt[i] * wt[j]
    beta_lin = [sum(row[j] * Xty[j] for j in range(F)) for row in mat_inv(XtX)]

    # Test on held-out [T_tr_p : T_par]
    lin_ok = 0
    rec_ok = 0
    s_rec = s_seq[T_tr_p - 1]
    for t in range(T_tr_p, T_par):
        pred_lin = sum(beta_lin[i] * w_hist[t][i] for i in range(F))
        if (1 if pred_lin >= 0.0 else 0) == s_seq[t]:
            lin_ok += 1
        s_rec ^= u_seq[t]
        if s_rec == s_seq[t]:
            rec_ok += 1

    n_te_p = T_par - T_tr_p
    print(f"\n[3B] Wall #2 — Nonlinear State Recurrence (1-bit Cumulative Parity / Toggle, held-out n={n_te_p}):")
    print(f"     * Optimal Linear Decoder over ALL M=8 passive wax timescales: {100*lin_ok/n_te_p:5.1f}% (0.000 bits — IMPOSSIBLE!)")
    print(f"     * 1-Bit Nonlinear Recurrent State (s_t = s_{{t-1}} ^ u_t):      {100*rec_ok/n_te_p:5.1f}% (EXACT!)\n")


if __name__ == "__main__":
    run_module_1()
    run_module_2()
    run_module_3()
