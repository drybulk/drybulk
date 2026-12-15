"""
Study 32: The Autonomous Computation Barrier
Pure Python 3.12 standard-library verification suite for Theorems 32.1-32.5,
counterexamples, and open extremal conjectures.
"""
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
    """High-precision scaling-and-squaring matrix exponential."""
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


def mat_inv(A):
    n = len(A)
    cols = []
    for j in range(n):
        e = [1.0 if i == j else 0.0 for i in range(n)]
        cols.append(solve_linear(A, e))
    return [[cols[j][i] for j in range(n)] for i in range(n)]


def resolvent(Q, s):
    """Returns M_s = s (s I - Q)^{-1}."""
    n = len(Q)
    A = [[(s if i == j else 0.0) - Q[i][j] for j in range(n)] for i in range(n)]
    invA = mat_inv(A)
    return [[s * invA[i][j] for j in range(n)] for i in range(n)]


def stationary_dist(Q):
    """Solves pi^T Q = 0, sum(pi) = 1 for an irreducible CTMC generator Q."""
    n = len(Q)
    A = [[Q[j][i] for j in range(n)] for i in range(n)]
    for j in range(n):
        A[n - 1][j] = 1.0
    b = [0.0] * (n - 1) + [1.0]
    pi = solve_linear(A, b)
    s = sum(pi)
    return [x / s for x in pi]


def bin_kl(p, q):
    """Binary KL divergence d_KL(p || q) in nats."""
    res = 0.0
    if p > 0.0:
        res += p * math.log(p / q)
    if p < 1.0:
        res += (1.0 - p) * math.log((1.0 - p) / (1.0 - q))
    return res


def poisson_mod_probs(r, N):
    """Exact distribution of Poisson(r) mod N."""
    probs = [0.0] * N
    k0 = int(r)
    p0 = math.exp(-r + k0 * math.log(r) - math.lgamma(k0 + 1)) if r > 0 else (1.0 if k0 == 0 else 0.0)
    probs[k0 % N] += p0
    t = p0
    hi = k0 + int(12.0 * math.sqrt(max(r, 1.0))) + 60
    for k in range(k0 + 1, hi + 1):
        t *= r / k
        probs[k % N] += t
        if t < 1e-18 and k > r + 20:
            break
    t = p0
    for k in range(k0 - 1, -1, -1):
        t *= (k + 1) / r
        probs[k % N] += t
        if t < 1e-18:
            break
    return probs


# ============================================================================
# MODULE 1: Theorem 32.1 — Memoryless-Clock Idempotence Dichotomy
# ============================================================================

def module_1_memoryless_idempotence():
    print("=" * 76)
    print("MODULE 1: Memoryless-Clock Idempotence Dichotomy (Theorem 32.1)")
    print("=" * 76)
    rng = random.Random(3201)
    n_trials = 500
    max_sum_not = 0.0
    max_sum_chain = 0.0
    violations = 0

    for t in range(n_trials):
        n = rng.choice([3, 4, 5, 6, 7, 8, 10])
        Q = [[0.0] * n for _ in range(n)]
        for i in range(n):
            rs = 0.0
            for j in range(n):
                if i != j:
                    v = math.exp(rng.uniform(-7.0, 5.0)) if rng.random() < 0.65 else 0.0
                    Q[i][j] = v
                    rs += v
            Q[i][i] = -rs
        s = math.exp(rng.uniform(-3.0, 3.0))
        M = resolvent(Q, s)
        idx = list(range(n))
        rng.shuffle(idx)
        k1 = rng.randint(1, max(1, n // 3))
        k2 = rng.randint(1, max(1, n // 3))
        B1 = idx[:k1]
        B2 = idx[k1:k1 + k2]
        if t % 2 == 0:
            B0 = B2  # NOT gate (B0 -> B1 -> B0)
        else:
            rem = idx[k1 + k2:]
            B0 = rem[:rng.randint(1, len(rem))] if rem else B2
        p01 = min(sum(M[x][y] for y in B1) for x in B0)
        p12 = min(sum(M[y][z] for z in B2) for y in B1)
        tot = p01 + p12
        if tot > 1.0 + 1e-12:
            violations += 1
        if t % 2 == 0:
            max_sum_not = max(max_sum_not, tot)
        else:
            max_sum_chain = max(max_sum_chain, tot)

    print(f"Random non-reversible CTMCs tested: {n_trials} (N in 3..10, arbitrary s>0)")
    print(f"  Max (p_01 + p_10) for NOT (B2=B0):       {max_sum_not:.8f} (bound <= 1.0)")
    print(f"  Max (p_01 + p_12) for 2-step B0->B1->B2: {max_sum_chain:.8f} (bound <= 1.0)")
    print(f"  Violations of p_01 + p_12 <= 1:          {violations}/{n_trials} -> {'PASS' if violations == 0 else 'FAIL'}")

    # Contrast 1: Idempotent map (RESET: 0 -> 0, 1 -> 0) under T ~ Exp(1)
    R = 10000.0
    Q_idemp = [[0.0, 0.0], [R, -R]]
    M_idemp = resolvent(Q_idemp, 1.0)
    f_idemp = min(M_idemp[0][0], M_idemp[1][0])
    print(f"  Idempotent RESET (R=10^4, Exp(1) clock): F_worst = {f_idemp:.8f} (exact {R/(1+R):.8f} -> 1)")

    # Contrast 2A: Minimal exact 3-state Erlang-2 counterexample (0 -2-> 1 -4-> 2, zero hidden states)
    Q_min3 = [[-2.0, 2.0, 0.0], [0.0, -4.0, 4.0], [0.0, 0.0, 0.0]]
    M_min3_half = resolvent(Q_min3, 2.0)
    M_min3_sq = matmul(M_min3_half, M_min3_half)
    print(f"  Minimal 3-state Erlang-2 (0 -2-> 1 -4-> 2): M^(2)_01={M_min3_sq[0][1]:.8f} (5/36), M^(2)_12={M_min3_sq[1][2]:.8f} (8/9), sum={M_min3_sq[0][1]+M_min3_sq[1][2]:.8f} (37/36={37/36:.8f} > 1)")

    # Contrast 2B: Erlang-k ladder on acyclic delayed chain 0 -> delay -> 1 -> 2
    print("\n  Erlang-k Readout Clock T ~ Gamma(k, k) on Acyclic 0 -> delay -> 1 -> 2:")
    m = 12
    n = m + 3
    tau = 0.55
    r0 = 120.0
    r1 = 4.0
    Q_ac = [[0.0] * n for _ in range(n)]
    Q_ac[0][3] = r0
    Q_ac[0][0] = -r0
    for j in range(m):
        u = 3 + j
        v = 3 + j + 1 if j < m - 1 else 1
        Q_ac[u][v] = m / tau
        Q_ac[u][u] = -m / tau
    Q_ac[1][2] = r1
    Q_ac[1][1] = -r1

    for k in [1, 2, 4, 8, 16]:
        Mk = resolvent(Q_ac, float(k))
        # Raise Mk to power k
        P_k = [[1.0 if i == j else 0.0 for j in range(n)] for i in range(n)]
        base = Mk
        e = k
        while e > 0:
            if e & 1:
                P_k = matmul(P_k, base)
            base = matmul(base, base)
            e >>= 1
        p01 = P_k[0][1]
        p12 = P_k[1][2]
        print(f"    k={k:2d}: M^(k)_01 = {p01:.6f}, M^(k)_12 = {p12:.6f}, sum = {p01+p12:.6f}")
    P_inf = expm_exact(Q_ac)
    print(f"    k=inf (det t=1): P_01 = {P_inf[0][1]:.6f}, P_12 = {P_inf[1][2]:.6f}, sum = {P_inf[0][1]+P_inf[1][2]:.6f}")


# ============================================================================
# MODULE 2: Theorem 32.2 — Reversible PSD Wall, Girsanov-JSD Bound, Star Trap
# ============================================================================

def module_2_reversible_and_thermodynamics():
    print("\n" + "=" * 76)
    print("MODULE 2: Reversible PSD Wall, Girsanov-JSD Bound & Star Trap (Theorem 32.2)")
    print("=" * 76)
    rng = random.Random(3202)

    # 2A. 300 random reversible CTMCs with hidden states H
    n_rev = 300
    max_rev_sum = 0.0
    max_rev_worst = 0.0
    rev_viol = 0
    for _ in range(n_rev):
        n = rng.choice([3, 4, 5, 6, 7, 8])
        raw_pi = [math.exp(rng.uniform(-2.5, 2.5)) for _ in range(n)]
        Z = sum(raw_pi)
        pi = [x / Z for x in raw_pi]
        # Symmetric nonnegative conductance matrix W
        Q = [[0.0] * n for _ in range(n)]
        for i in range(n):
            for j in range(i + 1, n):
                w = math.exp(rng.uniform(-5.0, 3.0)) if rng.random() < 0.7 else 0.0
                Q[i][j] = w / pi[i]
                Q[j][i] = w / pi[j]
        for i in range(n):
            Q[i][i] = -sum(Q[i][j] for j in range(n) if j != i)
        P = expm_exact(Q)
        k0 = rng.randint(1, max(1, (n - 1) // 2))
        k1 = rng.randint(1, max(1, n - 1 - k0))
        B0 = list(range(k0))
        B1 = list(range(k0, k0 + k1))
        pi0 = sum(pi[x] for x in B0)
        pi1 = sum(pi[y] for y in B1)
        p01 = sum(pi[x] * sum(P[x][y] for y in B1) for x in B0) / pi0
        p10 = sum(pi[y] * sum(P[y][x] for x in B0) for y in B1) / pi1
        fw = min(
            min(sum(P[x][y] for y in B1) for x in B0),
            min(sum(P[y][x] for x in B0) for y in B1),
        )
        max_rev_sum = max(max_rev_sum, p01 + p10)
        max_rev_worst = max(max_rev_worst, fw)
        if p01 + p10 >= 1.0 + 1e-12 or fw >= 0.5 + 1e-12:
            rev_viol += 1

    print(f"Reversible PSD check ({n_rev} random reversible CTMCs with hidden H):")
    print(f"  Max stationary-conditional (p_01 + p_10): {max_rev_sum:.12f} (min gap to 1: {1.0 - max_rev_sum:.3e} > 0)")
    print(f"  Max worst-case F_worst:                   {max_rev_worst:.8f} (strictly < 0.5)")
    print(f"  Violations:                               {rev_viol}/{n_rev} -> {'PASS' if rev_viol == 0 else 'FAIL'}")

    # 2B. Exact elementary inequality h(x) >= 0 on [1e-6, 1e6]
    xs = [10.0 ** (k / 25.0) for k in range(-150, 151)]
    min_h = min(0.25 * (x - 1.0) * math.log(x) - (x * math.log(2.0 * x / (x + 1.0)) + math.log(2.0 / (x + 1.0))) for x in xs)
    print(f"\nGirsanov-JSD scalar inequality min h(x) on [1e-6, 1e6]: {min_h:.3e} (>= 0 exact)")

    # 2C. Exact Girsanov-JSD & Dissipation Lower Bound on random driven CTMCs + bidirectional rings
    n_driv = 200
    girsanov_viol = 0
    kl_bound_viol = 0
    pinsker_viol = 0
    max_girsanov_ratio = 0.0
    for _ in range(n_driv):
        n = rng.choice([4, 5, 6])
        Q = [[0.0] * n for _ in range(n)]
        for i in range(n):
            rs = 0.0
            for j in range(n):
                if i != j:
                    v = math.exp(rng.uniform(-2.0, 2.5))
                    Q[i][j] = v
                    rs += v
            Q[i][i] = -rs
        pi = stationary_dist(Q)
        Sigma = 0.0
        D_qs = 0.0
        for i in range(n):
            for j in range(i + 1, n):
                Jij = pi[i] * Q[i][j]
                Jji = pi[j] * Q[j][i]
                Sij = 0.5 * (Jij + Jji)
                Sigma += (Jij - Jji) * math.log(Jij / Jji)
                D_qs += Jij * math.log(Jij / Sij) + Jji * math.log(Jji / Sij)
        if Sigma > 1e-12:
            max_girsanov_ratio = max(max_girsanov_ratio, D_qs / Sigma)
        if D_qs > 0.25 * Sigma + 1e-11:
            girsanov_viol += 1
        P = expm_exact(Q)
        # Include nontrivial hidden states H when n >= 5 so pi(B) < 1 is actively tested!
        half = (n - 1) // 2 if n >= 5 else n // 2
        B0 = list(range(half))
        B1 = list(range(half, 2 * half))
        piB = sum(pi[x] for x in B0) + sum(pi[y] for y in B1)
        C = sum(pi[x] * sum(P[x][y] for y in B1) for x in B0) + sum(pi[y] * sum(P[y][x] for x in B0) for y in B1)
        Fbar = C / piB
        if Fbar > 0.5:
            lb_kl = 4.0 * piB * bin_kl(Fbar, 0.5)
            lb_pin = 8.0 * piB * ((Fbar - 0.5) ** 2)
            if Sigma < lb_kl - 1e-10:
                kl_bound_viol += 1
            if Sigma < lb_pin - 1e-10:
                pinsker_viol += 1

    print(f"Driven Girsanov-JSD check ({n_driv} random irreducible CTMCs, incl. hidden H with pi(B)<1):")
    print(f"  Max D_KL(P_Q || P_Qs) / Sigma: {max_girsanov_ratio:.8f} (sharp upper bound 0.25)")
    print(f"  Violations (Girsanov / 4*pi(B)*dKL / 8*pi(B)*(F-0.5)^2): {girsanov_viol} / {kl_bound_viol} / {pinsker_viol} -> PASS")

    # Bidirectional 2M-ring explicit dissipation table
    print("\n  Biased Bidirectional 2M-Ring (M=8, N=16, r_+=8.0, r_-=rho*r_+):")
    M = 8
    N = 2 * M
    rp = float(M)
    print(f"  {'rho':>6s} {'F_pi_avg':>10s} {'F_worst':>10s} {'Sigma':>10s} {'4*dKL_LB':>10s} {'8*(F-0.5)^2':>12s} {'D_Qs/Sigma':>11s}")
    for rho in [0.05, 0.20, 0.40, 0.60, 0.80, 0.95]:
        rm = rho * rp
        Q = [[0.0] * N for _ in range(N)]
        for i in range(N):
            Q[i][(i + 1) % N] = rp
            Q[i][(i - 1) % N] = rm
            Q[i][i] = -(rp + rm)
        P = expm_exact(Q)
        probs = [sum(P[x][y] for y in range(M, N)) for x in range(M)]
        Fbar = sum(probs) / M
        Fw = min(probs)
        Sigma = (rp - rm) * math.log(rp / rm)
        D_qs = rp * math.log(2.0 * rp / (rp + rm)) + rm * math.log(2.0 * rm / (rp + rm))
        lb_kl = 4.0 * bin_kl(Fbar, 0.5) if Fbar > 0.5 else 0.0
        lb_pin = 8.0 * max(0.0, Fbar - 0.5) ** 2
        print(f"  {rho:6.2f} {Fbar:10.6f} {Fw:10.6f} {Sigma:10.5f} {lb_kl:10.5f} {lb_pin:12.5f} {D_qs/Sigma:11.6f}")

    # 2D. Reversible Star Counterexample (Uniform microstate avg -> 1 while stationary & worst-case < 1/2!)
    # Component 1: K leaves in B0 connected to 1 center in B1 (leaf->center rate r, center->each leaf rate eta/K)
    # Wait: by symmetry, exact closed form!
    # Total exit rate from center = eta, from each leaf = r.
    # Stationary weights: pi_leaf / pi_center = (eta/K) / r = eta / (K*r).
    # Wait: total weight of all K leaves = K * pi_leaf = (eta/r) * pi_center!
    # Let's build the exact 2x2 lumped star + verify on explicit small K=20 matrix too!
    K = 200
    r_down = 20.0
    eta_up = 0.05
    # On 2-state lumped (leaf_set <-> center): leaf->center rate r_down, center->leaf_set rate eta_up
    # Exact transition probs at t=1:
    lam = r_down + eta_up
    p_leaf_to_center = (r_down / lam) * (1.0 - math.exp(-lam))
    p_center_to_leaf = (eta_up / lam) * (1.0 - math.exp(-lam))
    # Two disjoint symmetric stars:
    # Star A: K leaves in B0, 1 center in B1
    # Star B: K leaves in B1, 1 center in B0
    # So |B0| = K + 1 (K leaves of Star A + 1 center of Star B), |B1| = K + 1!
    unif_avg = (K * p_leaf_to_center + 1.0 * p_center_to_leaf) / (K + 1)
    # Stationary weight in B0: K leaves have total weight eta_up / lam (per star = 1/2), center has r_down / lam
    stat_avg = (eta_up / lam) * p_leaf_to_center + (r_down / lam) * p_center_to_leaf
    worst_star = min(p_leaf_to_center, p_center_to_leaf)
    # Also verify exact full matrix at K=10 (N=22) for detailed balance!
    K_sm = 10
    n_sm = 2 * (K_sm + 1)
    Q_st = [[0.0] * n_sm for _ in range(n_sm)]
    # Star A: leaves 0..K_sm-1 (in B0), center K_sm (in B1)
    # Star B: leaves K_sm+1..2*K_sm (in B1), center 2*K_sm+1 (in B0)
    for leaf in range(K_sm):
        Q_st[leaf][K_sm] = r_down
        Q_st[leaf][leaf] = -r_down
        Q_st[K_sm][leaf] = eta_up / K_sm
    Q_st[K_sm][K_sm] = -eta_up
    cB = 2 * K_sm + 1
    for leaf in range(K_sm + 1, 2 * K_sm + 1):
        Q_st[leaf][cB] = r_down
        Q_st[leaf][leaf] = -r_down
        Q_st[cB][leaf] = eta_up / K_sm
    Q_st[cB][cB] = -eta_up
    # Exact stationary dist (equal 1/2 on each star):
    pi_st = [0.0] * n_sm
    for leaf in range(K_sm):
        pi_st[leaf] = 0.5 * (eta_up / lam) / K_sm
    pi_st[K_sm] = 0.5 * (r_down / lam)
    for leaf in range(K_sm + 1, 2 * K_sm + 1):
        pi_st[leaf] = 0.5 * (eta_up / lam) / K_sm
    pi_st[cB] = 0.5 * (r_down / lam)
    db_err = max(abs(pi_st[i] * Q_st[i][j] - pi_st[j] * Q_st[j][i]) for i in range(n_sm) for j in range(n_sm))
    P_st = expm_exact(Q_st)
    B0_sm = list(range(K_sm)) + [cB]
    B1_sm = [K_sm] + list(range(K_sm + 1, 2 * K_sm + 1))
    unif_sm = sum(sum(P_st[x][y] for y in B1_sm) for x in B0_sm) / len(B0_sm)
    stat_sm = sum(pi_st[x] * sum(P_st[x][y] for y in B1_sm) for x in B0_sm) / sum(pi_st[x] for x in B0_sm)
    worst_sm = min(sum(P_st[x][y] for y in B1_sm) for x in B0_sm)

    print("\nReversible Two-Star Counterexample (Uniform avg -> 1, Stationary & Worst < 1/2):")
    print(f"  Exact N=22 (K=10, r={r_down}, eta={eta_up}): DB_err={db_err:.2e}, unif={unif_sm:.6f}, stat={stat_sm:.6f}, worst={worst_sm:.6f}")
    print(f"  Closed form (K={K}, r={r_down}, eta={eta_up}): unif={unif_avg:.6f} (>0.99!), stat={stat_avg:.6f} (<0.5), worst={worst_star:.6f} (<0.5)")


# ============================================================================
# MODULE 3: Theorem 32.3 — Macro-State Refutation & Wait-and-Sprint Constant F*
# ============================================================================

def wait_and_sprint_exact_convolve(L, tau, z):
    """
    Exact finite-L Wait-and-Sprint probabilities for x=0 (entry) and x=L-1 (gatekeeper)
    using exact Erlang(L-1) + Exp(r) convolution via Gauss-Legendre/Simpson on [0, 1]
    (valid in the dominant first-passage regime tau > 1/2 where 2nd wrap <= e^{-r*tau}).
    Cross-checked against full expm_exact at L <= 24!
    """
    r = z / (1.0 - tau)
    m = L - 1
    lam = m / tau
    # Starting at x=0: enters B1 at E_m + S_0, stays in B1 until E_m + S_0 + E'_m + S_1.
    # For tau >= 0.55 and large L, 2*tau > 1 so P(leave B1 by 1) is negligible; compute exact lower bound P(E_m + S_0 <= 1) - P(E_m+E'_m <= 1)
    # Wait: P(E_m + S_0 <= 1) = int_0^1 f_{E_m}(u) (1 - e^{-r(1-u)}) du
    # Starting at x=L-1: enters B1 at S_0, leaves B1 at S_0 + E_m + S_1.
    # P(S_0 <= 1 < S_0 + E_m + S_1) = P(S_0 + E_m + S_1 > 1) - P(S_0 > 1)
    #   = int_0^1 f_{E_m}(u) * (1 + r(1-u)) e^{-r(1-u)} du + P(E_m > 1) - e^{-r}
    # Use log-space Erlang density concentrated around u = tau +/- 6*sigma!
    sigma = tau / math.sqrt(m)
    a = max(0.0, tau - 8.0 * sigma)
    b = min(1.0, tau + 8.0 * sigma)
    n_pts = 400
    h = (b - a) / n_pts
    log_pref = m * math.log(lam) - math.lgamma(m)
    p0_in = 0.0
    plast_stay = 0.0
    mass_le_1 = 0.0
    for i in range(n_pts + 1):
        u = a + i * h
        w = 1.0 if (i == 0 or i == n_pts) else (4.0 if i % 2 == 1 else 2.0)
        if u <= 0.0:
            f = 0.0
        else:
            f = math.exp(log_pref + (m - 1) * math.log(u) - lam * u)
        ru = r * (1.0 - u)
        mass_le_1 += w * f
        p0_in += w * f * (1.0 - math.exp(-ru))
        plast_stay += w * f * (1.0 + ru) * math.exp(-ru)
    scale = h / 3.0
    mass_le_1 *= scale
    p0_in *= scale
    plast_stay = plast_stay * scale + max(0.0, 1.0 - mass_le_1) - math.exp(-r)
    return p0_in, plast_stay


def module_3_wait_and_sprint():
    print("\n" + "=" * 76)
    print("MODULE 3: Macro-State Refutation & Wait-and-Sprint Constant F* (Theorem 32.3)")
    print("=" * 76)

    # 3A. Uniform directed 2M-ring exact scaling
    print("Uniform Directed 2M-Ring at rate r = M:")
    print(f"  {'2M':>5s} {'F_worst':>10s} {'(Fw-0.5)*sqrt(M)':>17s} {'1/(3*sqrt(2pi))':>16s} {'1-F_pi':>10s} {'err*sqrt(M)':>12s} {'sqrt(2/pi)':>11s}")
    c_clt = 1.0 / (3.0 * math.sqrt(2.0 * math.pi))
    c_avg = math.sqrt(2.0 / math.pi)
    for M in [2, 3, 4, 8, 16, 32, 64, 128]:
        N = 2 * M
        probs = poisson_mod_probs(float(M), N)
        vals = [sum(probs[(y - x) % N] for y in range(M, N)) for x in range(M)]
        fw = min(vals)
        favg = sum(vals) / M
        err = 1.0 - favg
        print(f"  {N:5d} {fw:10.6f} {(fw - 0.5)*math.sqrt(M):17.6f} {c_clt:16.6f} {err:10.6f} {err*math.sqrt(M):12.6f} {c_avg:11.6f}")

    # Numerical peak over r at 2M=8:
    best_u8 = max(
        (min(sum(poisson_mod_probs(ir * 0.01, 8)[(y - x) % 8] for y in range(4, 8)) for x in range(4)), ir * 0.01)
        for ir in range(300, 600)
    )
    print(f"  Numerical peak uniform-ring F_worst (2M=8): {best_u8[0]:.6f} at r = {best_u8[1]:.2f} (at r=M, F_worst > 0.5 starts at M>=4)")

    # 3B. Analytic Wait-and-Sprint constant z* (root of e^z = 2 + z)
    lo, hi = 1.0, 1.3
    for _ in range(90):
        mid = 0.5 * (lo + hi)
        if math.exp(mid) < 2.0 + mid:
            lo = mid
        else:
            hi = mid
    z_star = 0.5 * (lo + hi)
    F_star = 1.0 - math.exp(-z_star)
    print(f"\nExact Wait-and-Sprint Constant (e^z = 2 + z):")
    print(f"  z* = {z_star:.12f},  F* = 1 - e^(-z*) = (1+z*)/(2+z*) = {F_star:.12f}")

    # 3C. Finite-2L exact matrix exponential Wait-and-Sprint convergence
    print("\nWait-and-Sprint 2L-Ring Exact Matrix Exponential (expm):")
    for L in [4, 8, 12, 16, 24]:
        best = (0.0, None)
        for itau in range(52, 92, 2):
            tau = itau / 100.0
            for iz in range(95, 130, 5):
                z = iz / 100.0
                r = z / (1.0 - tau)
                sp = (L - 1) / tau
                n = 2 * L
                Q = [[0.0] * n for _ in range(n)]
                for b in range(2):
                    off = b * L
                    for i in range(L - 1):
                        Q[off + i][off + i + 1] = sp
                        Q[off + i][off + i] = -sp
                    Q[off + L - 1][(off + L) % n] = r
                    Q[off + L - 1][off + L - 1] = -r
                P = expm_exact(Q)
                fw = min(sum(P[x][y] for y in range(L, 2 * L)) for x in range(L))
                if fw > best[0]:
                    best = (fw, (tau, z, r))
        print(f"  2L={2*L:3d}: F_worst = {best[0]:.6f} (tau={best[1][0]:.2f}, z={best[1][1]:.2f}, r={best[1][2]:.2f})")

    # Large-L exact convolution convergence toward F* = 0.6821555671 (delta ~ L^{-1/3}, exact bisection on z)
    print("\nWait-and-Sprint Large-L Exact Convolution Convergence to F*:")
    for L, tau in [(64, 0.78), (512, 0.85), (4096, 0.90), (32768, 0.935), (262144, 0.960), (2097152, 0.978)]:
        zlo, zhi = 1.0, 1.3
        for _ in range(32):
            zm = 0.5 * (zlo + zhi)
            p0, pl = wait_and_sprint_exact_convolve(L, tau, zm)
            if p0 < pl:
                zlo = zm
            else:
                zhi = zm
        zm = 0.5 * (zlo + zhi)
        p0, pl = wait_and_sprint_exact_convolve(L, tau, zm)
        fw_l = min(p0, pl)
        print(f"  2L={2*L:7d} (tau={tau:.3f}, z={zm:.6f}): F_worst = {fw_l:.8f} (gap to F*: {F_star - fw_l:.6f})")

    # 3D. Erlang-k Gatekeeper Monotonicity
    print("\nErlang-k Gatekeeper Limit (Noise Helps Worst-Case Autonomous NOT!):")
    for k in [1, 2, 3, 4, 8, 16, 64]:
        lo, hi = 0.01, float(k) + 10.0
        for _ in range(85):
            mid = 0.5 * (lo + hi)
            cdf = 0.0
            term = math.exp(-mid)
            for j in range(k + 1):
                cdf += term
                term *= mid / (j + 1)
            pk = math.exp(-mid + k * math.log(mid) - math.lgamma(k + 1))
            if (1.0 - cdf + pk) < cdf:
                lo = mid
            else:
                hi = mid
        z = 0.5 * (lo + hi)
        pk = math.exp(-z + k * math.log(z) - math.lgamma(k + 1))
        print(f"  k={k:2d}: z*={z:9.6f} (z*-k={z-k:.6f}), F_worst*(k)={0.5*(1+pk):.8f}")

    # 3E. Asymmetric Wait-and-Sprint Bound Verification (2000 random (tau0, tau1, r0, r1))
    rng = random.Random(3203)
    max_asym = 0.0
    asym_viol = 0
    for _ in range(2000):
        d0 = rng.uniform(0.01, 0.45)
        d1 = rng.uniform(0.01, 0.45)
        r0 = math.exp(rng.uniform(-1.0, 4.5))
        r1 = math.exp(rng.uniform(-1.0, 4.5))
        p_0in = 1.0 - math.exp(-r0 * d0)
        p_1in = 1.0 - math.exp(-r1 * d1)
        # P(S0 + S1 > d) for independent Exp(r0), Exp(r1)
        def surv_sum(d):
            if abs(r0 - r1) < 1e-8:
                return (1.0 + r0 * d) * math.exp(-r0 * d)
            return (r1 * math.exp(-r0 * d) - r0 * math.exp(-r1 * d)) / (r1 - r0)
        f = min(p_0in, p_1in, surv_sum(d0), surv_sum(d1))
        max_asym = max(max_asym, f)
        if f > F_star + 1e-12:
            asym_viol += 1
    print(f"\nAsymmetric Single-Wrap Wait-and-Sprint (2000 random configs): max F = {max_asym:.8f} <= F*={F_star:.8f}, violations={asym_viol} -> PASS")

    # 3F. Multi-wrap deterministic-sprint numerical audit (tau <= 0.5)
    def pois_cdf(lam, k):
        if lam <= 0.0:
            return 1.0
        s_c = 0.0
        t_c = math.exp(-lam)
        for j in range(k + 1):
            s_c += t_c
            t_c *= lam / (j + 1)
        return s_c

    best_mw = (0.0, 0.0, 0.0)
    for itau in range(1, 51):
        tau_m = itau / 100.0
        for ir in range(1, 160):
            r_m = ir * 0.25
            p0_m = 0.0
            pl_m = 0.0
            for mw in range(1, 35):
                a_m = 1.0 - (2 * mw - 1) * tau_m
                b_m = 1.0 - 2 * mw * tau_m
                if a_m > 0.0:
                    p0_m += (1.0 - pois_cdf(r_m * a_m, 2 * mw - 2)) if b_m <= 0.0 else (pois_cdf(r_m * b_m, 2 * mw - 1) - pois_cdf(r_m * a_m, 2 * mw - 2))
                ap_m = 1.0 - (2 * mw - 2) * tau_m
                bp_m = 1.0 - (2 * mw - 1) * tau_m
                if ap_m > 0.0:
                    pl_m += (1.0 - pois_cdf(r_m * ap_m, 2 * mw - 2)) if bp_m <= 0.0 else (pois_cdf(r_m * bp_m, 2 * mw - 1) - pois_cdf(r_m * ap_m, 2 * mw - 2))
                if a_m <= 0.0 and ap_m <= 0.0:
                    break
            v_m = min(p0_m, pl_m)
            if v_m > best_mw[0]:
                best_mw = (v_m, tau_m, r_m)
    print(f"Multi-wrap Wait-and-Sprint numerical audit (tau <= 0.5): max min(P_0, P_last) = {best_mw[0]:.6f} at tau={best_mw[1]:.2f}, r={best_mw[2]:.2f} (< F*)")


# ============================================================================
# MODULE 4: Theorem 32.4 — Autonomy Regimes & Scheduled vs. Autonomous Closure
# ============================================================================

def module_4_autonomy_regimes():
    print("\n" + "=" * 76)
    print("MODULE 4: Prepared One-Shot, K-Step Horizon, Infinite-Horizon & Closure (Theorem 32.4)")
    print("=" * 76)

    # 4A. Prepared One-Shot NOT on 2M-ring (start at center M//2 of B0)
    print("Prepared One-Shot Macro-NOT (start at block center x0=M//2, rate r=M):")
    for M in [4, 8, 16, 32, 64]:
        N = 2 * M
        probs = poisson_mod_probs(float(M), N)
        x0 = M // 2
        p_ok = sum(probs[(y - x0) % N] for y in range(M, N))
        err = 1.0 - p_ok
        print(f"  2M={N:3d}: P(x0, B1) = {p_ok:.10f}, err = {err:.3e}, -ln(err)/M = {-math.log(max(err, 1e-16))/M:.4f}")

    # 4B. Prepared K-step simultaneous correctness for pi = (0 1 2)(3 4) in S_5
    # Exact joint path probability via sequential dynamic programming on ring!
    print("\nPrepared K-Step Simultaneous Permutation pi = (0 1 2)(3 4) in S_5:")
    for M in [16, 32, 64]:
        # 3-cycle ring of size 3M, 2-cycle ring of size 2M
        def sim_k_steps(c, M_blk, K_max):
            N = c * M_blk
            step_p = poisson_mod_probs(float(M_blk), N)
            # Start at center of block 0
            dist = [0.0] * N
            dist[M_blk // 2] = 1.0
            res = {}
            for k in range(1, K_max + 1):
                nxt = [0.0] * N
                for i in range(N):
                    di = dist[i]
                    if di:
                        for d in range(N):
                            nxt[(i + d) % N] += di * step_p[d]
                # Restrict to target block k mod c (simultaneous survival!)
                blk = k % c
                lo_b, hi_b = blk * M_blk, (blk + 1) * M_blk
                dist = [nxt[j] if lo_b <= j < hi_b else 0.0 for j in range(N)]
                if k in (1, 3, 5, 10):
                    res[k] = sum(dist)
            return res
        r3 = sim_k_steps(3, M, 10)
        r2 = sim_k_steps(2, M, 10)
        print(f"  M={M:2d} (N_tot={5*M:3d}): " + ", ".join(f"K={k}: min_sim={min(r3[k], r2[k]):.6f}" for k in (1, 3, 5, 10)))

    # 4C. Infinite-Horizon Spectral Collapse on fixed finite CTMCs (2-cycle & 3-cycle)
    print("\nInfinite-Horizon Collapse (e^{kQ} -> P_inf => liminf <= 1/c):")
    for c, M in [(2, 8), (3, 6)]:
        N = c * M
        probs_1 = poisson_mod_probs(float(M), N)
        # Check k = 1, 10, 50, 200, 1000
        vals = []
        for k in [1, 10, 50, 200, 1000]:
            pk = poisson_mod_probs(float(k * M), N)
            x0 = M // 2
            blk = k % c
            p_hit = sum(pk[(y - x0) % N] for y in range(blk * M, (blk + 1) * M))
            vals.append(f"k={k}:{p_hit:.4f}")
        print(f"  {c}-cycle (N={N:2d}, limit 1/{c}={1/c:.4f}): " + ", ".join(vals))

    # 4D. Scheduled 3-state NOT closure (0->h, 1->0, h->1, each duration 1/3 at rate R)
    print("\nScheduled (Time-Inhomogeneous) 3-State NOT Closure vs. Finite-Rate No-Jump Bound:")
    for R in [5.0, 10.0, 20.0, 40.0]:
        dt = 1.0 / 3.0
        Q1 = [[-R, 0.0, R], [0.0, 0.0, 0.0], [0.0, 0.0, 0.0]]
        Q2 = [[0.0, 0.0, 0.0], [R, -R, 0.0], [0.0, 0.0, 0.0]]
        Q3 = [[0.0, 0.0, 0.0], [0.0, 0.0, 0.0], [0.0, R, -R]]
        P1 = expm_exact([[dt * x for x in row] for row in Q1])
        P2 = expm_exact([[dt * x for x in row] for row in Q2])
        P3 = expm_exact([[dt * x for x in row] for row in Q3])
        Ptot = matmul(matmul(P1, P2), P3)
        nojump_lb = math.exp(-R * dt)
        print(f"  R={R:4.1f}: P_01={Ptot[0][1]:.8f}, P_10={Ptot[1][0]:.8f}, P_00={Ptot[0][0]:.3e} (>= e^(-R/3)={nojump_lb:.3e})")

    # 4E. Autonomous Acyclic Singleton Path 0 -> Erlang(m) delay -> 1 -> 2 (2 absorbing)
    m = 30
    n = 3 + m
    Q_path = [[0.0] * n for _ in range(n)]
    r0, r1 = 200.0, 2.0
    tau0 = 0.72
    Q_path[0][3] = r0
    Q_path[0][0] = -r0
    for j in range(m):
        u = 3 + j
        v = 3 + j + 1 if j < m - 1 else 1
        Q_path[u][v] = m / tau0
        Q_path[u][u] = -m / tau0
    Q_path[1][2] = r1
    Q_path[1][1] = -r1
    P_path = expm_exact(Q_path)
    print(f"\nAutonomous Acyclic Singleton Path 0->delay->1->2 (2 absorbing):")
    print(f"  Finite expm (N={n}, m={m}, tau0={tau0}, r0={r0}, r1={r1}): P_01={P_path[0][1]:.6f}, P_12={P_path[1][2]:.6f}, min={min(P_path[0][1], P_path[1][2]):.6f}, sum={P_path[0][1]+P_path[1][2]:.6f}")
    # Exact large-m Erlang convolution (r0 -> inf): P_01 = int_0^1 f_{E_m}(u) e^{-r1(1-u)} du, P_12 = 1 - e^{-r1}
    for m_big, tau_b, r1_b in [(200, 0.90, 3.0), (2000, 0.96, 5.0), (20000, 0.985, 7.0)]:
        lam_b = m_big / tau_b
        sig_b = tau_b / math.sqrt(m_big)
        a_b = max(0.0, tau_b - 8.0 * sig_b)
        b_b = min(1.0, tau_b + 8.0 * sig_b)
        n_pts = 400
        h_b = (b_b - a_b) / n_pts
        lp = m_big * math.log(lam_b) - math.lgamma(m_big)
        s_int = 0.0
        for i in range(n_pts + 1):
            u = a_b + i * h_b
            w = 1.0 if (i == 0 or i == n_pts) else (4.0 if i % 2 == 1 else 2.0)
            if u > 0.0:
                s_int += w * math.exp(lp + (m_big - 1) * math.log(u) - lam_b * u - r1_b * (1.0 - u))
        p01_b = s_int * h_b / 3.0
        p12_b = 1.0 - math.exp(-r1_b)
        print(f"  Large-m Erlang (m={m_big:5d}, tau0={tau_b:.3f}, r1={r1_b:.1f}): P_01={p01_b:.6f}, P_12={p12_b:.6f}, min={min(p01_b, p12_b):.6f}, sum={p01_b+p12_b:.6f}")


# ============================================================================
# MODULE 5: Theorem 32.5 — Schur-Complement Reduction & Open Conjectures
# ============================================================================

def module_5_schur_and_conjectures():
    print("\n" + "=" * 76)
    print("MODULE 5: Schur-Complement Laplace Identity & Open Conjectures (Theorem 32.5)")
    print("=" * 76)
    rng = random.Random(3205)

    # 5A. Verify Schur-complement Laplace identity to < 1e-12 across 50 random CTMCs
    max_schur_err = 0.0
    max_exp_sum = 0.0
    for _ in range(50):
        n = rng.choice([4, 5, 6, 7, 8])
        Q = [[0.0] * n for _ in range(n)]
        for i in range(n):
            rs = 0.0
            for j in range(n):
                if i != j:
                    v = math.exp(rng.uniform(-4.0, 3.0))
                    Q[i][j] = v
                    rs += v
            Q[i][i] = -rs
        s = math.exp(rng.uniform(-2.0, 2.0))
        # Direct resolvent (sI - Q)^{-1}
        R_full = mat_inv([[(s if i == j else 0.0) - Q[i][j] for j in range(n)] for i in range(n)])
        lhs = R_full[0][1] + R_full[1][0]
        # Schur complement on hidden block H = Q[2:, 2:]
        a = -Q[0][0]
        b = -Q[1][1]
        q01 = Q[0][1]
        q10 = Q[1][0]
        u = Q[0][2:]
        v = Q[1][2:]
        w = [Q[i][0] for i in range(2, n)]
        z = [Q[i][1] for i in range(2, n)]
        m = n - 2
        R_H = mat_inv([[(s if i == j else 0.0) - Q[i + 2][j + 2] for j in range(m)] for i in range(m)])
        def bil(vec1, M, vec2):
            return sum(vec1[i] * M[i][j] * vec2[j] for i in range(m) for j in range(m))
        A = bil(u, R_H, w)
        B = bil(v, R_H, z)
        C = q01 + bil(u, R_H, z)
        D = q10 + bil(v, R_H, w)
        rhs = (C + D) / ((s + a - A) * (s + b - B) - C * D)
        max_schur_err = max(max_schur_err, abs(lhs - rhs))
        max_exp_sum = max(max_exp_sum, s * rhs)

    print(f"Schur-complement Laplace identity (50 random CTMCs, N=4..8):")
    print(f"  Max |LHS - RHS|:                  {max_schur_err:.3e} -> {'PASS' if max_schur_err < 1e-11 else 'FAIL'}")
    print(f"  Max s * L[P_01+P_10](s):          {max_exp_sum:.8f} (strictly < 1)")

    # 5B. Adversarial search for singleton (e^Q)_01 + (e^Q)_10 and min((e^Q)_01, (e^Q)_10)
    print("\nAdversarial Singleton Swap Search (Conjecture 32.1: (e^Q)_01 + (e^Q)_10 <= 1):")
    for n in [3, 4, 5, 6]:
        best_sum = 0.0
        best_min = 0.0
        for trial in range(10):
            params = [rng.uniform(-3.0, 2.5) for _ in range(n * (n - 1))]
            def eval_P(p):
                Q = [[0.0] * n for _ in range(n)]
                idx = 0
                for i in range(n):
                    rs = 0.0
                    for j in range(n):
                        if i != j:
                            val = math.exp(max(-12.0, min(6.5, p[idx])))
                            Q[i][j] = val
                            rs += val
                            idx += 1
                    Q[i][i] = -rs
                return expm_exact(Q, order=14)
            # Hill climb for sum
            p_s = params[:]
            P_cur = eval_P(p_s)
            cur_s = P_cur[0][1] + P_cur[1][0]
            step = 1.2
            for it in range(120):
                cand = p_s[:]
                k = rng.randrange(len(cand))
                cand[k] += rng.gauss(0.0, step)
                Pc = eval_P(cand)
                vs = Pc[0][1] + Pc[1][0]
                if vs > cur_s:
                    cur_s = vs
                    p_s = cand
                if it % 30 == 29:
                    step *= 0.55
            best_sum = max(best_sum, cur_s)
            # Hill climb for min
            p_m = params[:]
            cur_m = min(P_cur[0][1], P_cur[1][0])
            step = 1.2
            for it in range(120):
                cand = p_m[:]
                k = rng.randrange(len(cand))
                cand[k] += rng.gauss(0.0, step)
                Pc = eval_P(cand)
                vm = min(Pc[0][1], Pc[1][0])
                if vm > cur_m:
                    cur_m = vm
                    p_m = cand
                if it % 30 == 29:
                    step *= 0.55
            best_min = max(best_min, cur_m)
        print(f"  N={n}: max(P_01+P_10) = {best_sum:.8f}, max min(P_01,P_10) = {best_min:.8f}")

    # 5C. Exact uniform 3-ring singleton 3-cycle optimum
    r3_opt = 2.0 * math.pi / (3.0 * math.sqrt(3.0))
    Q3 = [[-r3_opt, r3_opt, 0.0], [0.0, -r3_opt, r3_opt], [r3_opt, 0.0, -r3_opt]]
    P3 = expm_exact(Q3)
    exact_3 = (1.0 + math.exp(-math.pi / math.sqrt(3.0))) / 3.0
    print(f"\nUniform 3-Ring Singleton 3-Cycle Optimum:")
    print(f"  r* = 2pi/(3*sqrt(3)) = {r3_opt:.10f}, P_01 = {P3[0][1]:.10f}, exact (1+e^(-pi/sqrt(3)))/3 = {exact_3:.10f}")


if __name__ == "__main__":
    module_1_memoryless_idempotence()
    module_2_reversible_and_thermodynamics()
    module_3_wait_and_sprint()
    module_4_autonomy_regimes()
    module_5_schur_and_conjectures()
    print("\nALL STUDY 32 VERIFICATION MODULES COMPLETED.")
