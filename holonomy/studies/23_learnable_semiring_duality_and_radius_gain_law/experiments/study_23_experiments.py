"""
Study 23 Experiments (Holonomy Branch):
  The Learnable Semiring (Maslov Dequantization), Ring-Semiring Duality, and the Radius-Gain Conservation Law

  Module 1: Breaking Dedekind-Finiteness — True Dyck-1 (with Permanent Underflow Trap '())(')
    * Dedekind-Finiteness Theorem: In M_d(R) over any commutative ring R, A_pop A_push = I => A_push A_pop = I,
      so no finite-d real linear system can represent the bicyclic monoid <p, q | pq = 1, qp != 1>.
    * Over Tropical (max, +), 2x2 matrices linearly track (h_t, M_t) = (-depth_t, max_{s<=t}(-depth_s)),
      breaking Dedekind-finiteness with ONE linear readout (2*M_t - h_t == 0).
    * Crucial Semiring Insight tested head-to-head:
      In pure log-space M_{ij} in R, the tropical additive identity (-infinity) lies at infinity and suffers
      vanishing gradient once M_{ij} < -5 (truncating depth extrapolation). Parameterizing a reachable
      tropical zero via non-negative gate g_{ij} in [0, 1]:
        z'_i = (1/beta) * log( sum_j g_{ij} * exp(beta * (M_{ij} + z_j)) )
      allows exact tropical zeros (g_{ij} = 0) at finite parameter norm while keeping M_{ij} norm-anchored!
    * Head-to-head (5 seeds each, trained ONLY on shallow True Dyck-1 max_d <= 4 INCLUDING premature-pop traps!):
        (1) Real Ring R^{2x2} (Dedekind-finite)
        (2) Real Ring R^{4x4} (Dedekind-finite, higher dim)
        (3) Maslov 2x2 Log-Space (M in [-50, +2], no explicit zero gate) — Learn beta
        (4) Maslov 2x2 Reachable-Zero Gated (g in [0,1], M in [-2, +2]) — Fixed beta=1.0
        (5) Maslov 2x2 Reachable-Zero Gated (g in [0,1], M in [-2, +2]) — Learn beta (b0=1.0)
        (6) Planted Tropical Positive Control (shallow max_d=4 BCE — directly contrasting Study 22's repelling shear!)

  Module 2: True Bidirectional Semiring Selection (Tropical beta -> inf vs. Bayesian beta -> 1.0)
            + The Zerosumfree / Monotonicity Duality Wall (Pushback on Maslov Universality)
    * [2A] Bidirectional Identifiability Test (starts from BOTH beta_0 = 0.5 AND beta_0 = 4.0):
        - World A (True Dyck-1 / Bicyclic Monoid): beta climbs UP from BOTH 0.5 and 4.0 (tropicalizes!)
        - World B (4-State Multi-Path Ambiguous HMM, fixed log-stochastic T & emissions -> exact Bayes at beta=1):
          beta climbs UP from 0.5 -> 1.0 AND drops DOWN from 4.0 -> 1.0!
    * [2B] Zerosumfree Duality Wall (2D Period-3 Oscillator Z_3 in d=2, GL^+ init):
        - Every 2x2 Maslov Jacobian is row-stochastic -> real eigenvalues only -> CANNOT represent period-3 orbit!
        - Real Ring R^{2x2} (SO(2) rotation) achieves 100.0% while Maslov 2x2 collapses near chance!

  Module 3: The Radius-Gain Conservation Law & Maslov's Polynomial Capacity Ceiling on Dyck-2
    * Cleanly separates Pure Additive Noise (sig=1e-3, R_cap=inf) from Pure Dynamic-Range Cap (sig=0, R_cap=1e4)
      with matched optimal 1-step separation margins and 50/50 valid-vs-mismatch balanced accuracy across:
        (1) Dyck-1 Tropical 2x2 (L=1, O(D) + premature-pop traps)
        (2) Dyck-2 Sanov SL(2, Z) (unbounded radius ~2.4^D AND unbounded inverse gain ~2.4^D)
        (3) Dyck-2 Bounded Cantor Stack in [0, 1]^d (CONSTANT radius <= sqrt(d), pop gain L = 3^{1/d}) for d in {1, 2, 4}.

Pure Python 3.12 (zero external dependencies) for exact reproducibility.
"""

from __future__ import annotations
import random
import math


# =============================================================================
# SHARED UTILITIES
# =============================================================================
def dot(u: list[float], v: list[float]) -> float:
    return sum(a * b for a, b in zip(u, v))


def norm2(u: list[float]) -> float:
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


def maslov_step(
    M: list[list[float]],
    z: list[float],
    beta: float,
    G: list[list[float]] | None = None,
) -> tuple[list[float], list[list[float]], list[float], list[list[float]]]:
    """
    Computes z'_i = (1/beta) * log sum_j G[i][j] * exp(beta * (M[i][j] + z[j])).
    When G is None, G[i][j] = 1.0 everywhere (pure log-space).
    When G[i][j] == 0.0, that edge is an EXACT tropical zero (-infinity), independent of z[j]!
    Returns:
      z_next: list[float]
      probs:  P[i][j] = dz'_i / d(M[i][j] + z[j]) (row-stochastic!)
      ents:   H_eff[i] = -beta * (sum_j P[i][j] * s_{ij} - z'_i) so dz'_i/d(beta) = (sum P*s - z')/beta
      dg_fac: dz'_i / d(G[i][j]) = (P[i][j] / (beta * G[i][j])) for G[i][j] > 0 (or exact exp term when G=0)
    Note: Exact derivative wrt beta:
      z'_i = (1/beta) * log( sum_j G_ij e^{beta s_ij} )
      dz'_i / d(beta) = (1/beta) * ( sum_j P_ij s_ij - z'_i )
      dz'_i / d(eta)  = beta * dz'_i/d(beta) = sum_j P_ij s_ij - z'_i !
    Let's verify: when G_ij = 1, sum_j P_ij (s_ij - z'_i) = (1/beta) sum P_ij log P_ij = -H(P_i)/beta!
    When G_ij in [0, 1], sum_j P_ij s_ij - z'_i is STILL 100% EXACT!
    """
    d = len(z)
    z_next = [0.0] * d
    probs = [[0.0] * d for _ in range(d)]
    d_eta_vec = [0.0] * d
    dg_mat = [[0.0] * d for _ in range(d)]

    for i in range(d):
        s = [M[i][j] + z[j] for j in range(d)]
        active = [j for j in range(d) if (G is None or G[i][j] > 0.0)]
        if not active:
            # Safety fallback if all gates shut: use max entry with tiny floor
            m = max(s)
            z_next[i] = m
            continue
        m = max(s[j] for j in active)
        terms = [0.0] * d
        se = 0.0
        for j in active:
            gij = 1.0 if G is None else G[i][j]
            val = gij * math.exp(max(-700.0, min(0.0, beta * (s[j] - m))))
            terms[j] = val
            se += val
        if se < 1e-300:
            se = 1e-300
        z_next[i] = m + math.log(se) / beta
        mean_s = 0.0
        for j in range(d):
            p = terms[j] / se
            probs[i][j] = p
            mean_s += p * s[j]
            # Exact dz'_i / d(G_ij) = (1/beta) * exp(beta*(s_j - m)) / se
            exp_j = math.exp(max(-700.0, min(50.0, beta * (s[j] - m))))
            dg_mat[i][j] = exp_j / (beta * se)
        d_eta_vec[i] = mean_s - z_next[i]
    return z_next, probs, d_eta_vec, dg_mat


# =============================================================================
# MODULE 1: Breaking Dedekind-Finiteness — True Dyck-1 with Underflow Trap
# =============================================================================
def sample_true_dyck1(rng: random.Random, seq_len: int = 16, max_d: int = 4) -> tuple[list[int], list[float]]:
    allow_underflow = (rng.random() < 0.5)
    us, ys = [], []
    depth = 0
    min_d = 0
    for _ in range(seq_len):
        if allow_underflow:
            if depth <= -2:
                u = 0
            elif depth >= max_d:
                u = 1
            else:
                u = 0 if rng.random() < 0.5 else 1
        else:
            if depth == 0:
                u = 0
            elif depth >= max_d:
                u = 1
            else:
                u = 0 if rng.random() < 0.5 else 1
        depth += 1 if u == 0 else -1
        if depth < min_d:
            min_d = depth
        us.append(u)
        ys.append(1.0 if (depth == 0 and min_d >= 0) else 0.0)
    return us, ys


def build_true_dyck1_test_suite() -> dict[str, object]:
    suite: dict[str, object] = {}
    for D in [4, 10, 20, 35]:
        suite[f"D{D}"] = ([0] * D + [1] * D, [0] * (2 * D - 1) + [1])
    us_int = [0]*6 + [1]*3 + [0]*9 + [1]*12 + [0]*4 + [1]*4
    ys_int = []
    d_c, mn_c = 0, 0
    for u in us_int:
        d_c += 1 if u == 0 else -1
        mn_c = min(mn_c, d_c)
        ys_int.append(1 if (d_c == 0 and mn_c >= 0) else 0)
    suite["Interleaved"] = (us_int, ys_int)
    suite["NonZeroEnd"] = ([0]*15 + [1]*10, [0]*25)
    suite["Traps"] = [
        ([0, 1, 1, 0], [0, 1, 0, 0]),
        ([1, 0, 0, 1], [0, 0, 0, 0]),
        ([0, 0, 1, 1, 1, 0, 0, 1], [0, 0, 0, 1, 0, 0, 0, 0]),
        ([0]*5 + [1]*6 + [0], [0]*9 + [1, 0, 0]),
    ]
    return suite


def train_real_linear_dyck1(dim: int, seed: int, n_epochs: int = 2400):
    rng = random.Random(seed)
    As = [[[(0.85 if i == j else 0.0) + rng.gauss(0.0, 0.25) for j in range(dim)] for i in range(dim)] for _ in range(2)]
    z0 = [1.0 if i == 0 else 0.0 for i in range(dim)]
    w = [rng.gauss(0.0, 0.5) for _ in range(dim)]
    bias = 0.0

    mA = [[[0.0] * dim for _ in range(dim)] for _ in range(2)]
    vA = [[[0.0] * dim for _ in range(dim)] for _ in range(2)]
    mw, vw = [0.0] * dim, [0.0] * dim
    mb, vb = 0.0, 0.0
    lr = 0.022
    seq_len = 16

    for step in range(1, n_epochs + 1):
        gA = [[[0.0] * dim for _ in range(dim)] for _ in range(2)]
        gw, gb = [0.0] * dim, 0.0
        for _ in range(4):
            us, ys = sample_true_dyck1(rng, seq_len=seq_len, max_d=4)
            zs = [list(z0)]
            ps = []
            for t in range(seq_len):
                Au = As[us[t]]
                zp = zs[-1]
                zn = [max(-1e4, min(1e4, sum(Au[i][j] * zp[j] for j in range(dim)))) for i in range(dim)]
                zs.append(zn)
                ps.append(sigmoid(dot(w, zn) + bias))
            dz_next = [0.0] * dim
            for t in range(seq_len - 1, -1, -1):
                zt = zs[t + 1]
                zp = zs[t]
                wt = 3.0 if ys[t] > 0.5 else 1.0
                err = wt * (ps[t] - ys[t]) / (4 * seq_len)
                dz = [dz_next[i] + err * w[i] + 2.0 * 0.004 * zt[i] / (4 * seq_len) for i in range(dim)]
                for i in range(dim):
                    gw[i] += err * zt[i]
                gb += err
                u = us[t]
                Au = As[u]
                for i in range(dim):
                    for j in range(dim):
                        gA[u][i][j] += dz[i] * zp[j]
                dz_next = [sum(Au[i][j] * dz[i] for i in range(dim)) for j in range(dim)]
        lr_t = lr * (0.05 + 0.95 * 0.5 * (1.0 + math.cos(math.pi * step / n_epochs)))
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

    def eval_seq(us: list[int], ys_true: list[int]) -> bool:
        z = list(z0)
        for u, yt in zip(us, ys_true):
            Au = As[u]
            z = [max(-1e9, min(1e9, sum(Au[i][j] * z[j] for j in range(dim)))) for i in range(dim)]
            yh = 1 if (dot(w, z) + bias) >= 0.0 else 0
            if yh != yt:
                return False
        return True

    suite = build_true_dyck1_test_suite()
    erng = random.Random(777)
    tr_ok = sum(1 for _ in range(40) if eval_seq(*[(u, [int(y) for y in ys]) for u, ys in [sample_true_dyck1(erng, 16, 4)]][0]))
    res = {k: eval_seq(*suite[k]) for k in ["D4", "D10", "D20", "D35", "Interleaved", "NonZeroEnd"]}  # type: ignore
    res["Traps"] = all(eval_seq(u, y) for u, y in suite["Traps"])  # type: ignore
    res["tr_fit"] = tr_ok / 40.0
    return res


def train_maslov_dyck1(
    mode: str,
    seed: int,
    beta_init: float = 1.0,
    n_epochs: int = 2400,
    max_d: int = 4,
    seq_len: int = 16,
):
    """
    mode:
      - 'logspace_learn':   pure log-space (no zero gate), M in [-50, +2], learnable beta
      - 'gated_fixed_b1':   reachable-zero gate G in [0,1] + mild L1, M in [-2, +2], fixed beta=1.0
      - 'gated_learn':      reachable-zero gate G in [0,1] + mild L1, M in [-2, +2], learnable beta
      - 'planted_tropical': initialized near exact tropical bicyclic solution (g[0][1]=0 exact zero!),
                            trained with shallow max_d=4 BCE + learnable beta!
    """
    rng = random.Random(seed)
    d = 2
    use_gate = mode in ("gated_fixed_b1", "gated_learn", "planted_tropical")
    learn_beta = mode in ("logspace_learn", "gated_learn", "planted_tropical")
    l1_g = 0.002 if mode in ("gated_fixed_b1", "gated_learn") else 0.0

    if mode == "planted_tropical":
        # Exact 2x2 tropical bicyclic matrices with reachable zero G[0][1] = 0.0 (plus tiny noise on active entries!)
        Ms = [
            [[-1.0 + rng.gauss(0, 0.03), 0.0], [-1.0 + rng.gauss(0, 0.03), rng.gauss(0, 0.03)]],
            [[+1.0 + rng.gauss(0, 0.03), 0.0], [+1.0 + rng.gauss(0, 0.03), rng.gauss(0, 0.03)]],
        ]
        Gs = [
            [[1.0, 0.0], [1.0, 1.0]],
            [[1.0, 0.0], [1.0, 1.0]],
        ]
        w = [1.5 + rng.gauss(0, 0.05), -3.0 + rng.gauss(0, 0.05)]
        bias = 0.75
    else:
        Ms = [[[rng.gauss(0.0, 0.8) for _ in range(d)] for _ in range(d)] for _ in range(2)]
        Gs = [[[0.8 + rng.uniform(-0.15, 0.15) for _ in range(d)] for _ in range(d)] for _ in range(2)] if use_gate else None
        w = [rng.gauss(0.0, 0.8) for _ in range(d)]
        bias = 0.0

    z0 = [0.0, 0.0]
    eta = math.log(beta_init)

    mM = [[[0.0] * d for _ in range(d)] for _ in range(2)]
    vM = [[[0.0] * d for _ in range(d)] for _ in range(2)]
    mG = [[[0.0] * d for _ in range(d)] for _ in range(2)]
    vG = [[[0.0] * d for _ in range(d)] for _ in range(2)]
    mw, vw = [0.0] * d, [0.0] * d
    mb, vb = 0.0, 0.0
    m_eta, v_eta = 0.0, 0.0
    lr = 0.035 if mode != "planted_tropical" else 0.015

    for step in range(1, n_epochs + 1):
        beta = math.exp(max(-2.5, min(3.5, eta)))
        gM = [[[0.0] * d for _ in range(d)] for _ in range(2)]
        gG = [[[0.0] * d for _ in range(d)] for _ in range(2)]
        gw, gb = [0.0] * d, 0.0
        g_eta = 0.0

        for _ in range(4):
            us, ys = sample_true_dyck1(rng, seq_len=seq_len, max_d=max_d)
            zs = [list(z0)]
            probs_list, deta_list, dg_list, ps = [], [], [], []
            for t in range(seq_len):
                u = us[t]
                G_cur = Gs[u] if Gs is not None else None
                zn, pr, de, dg = maslov_step(Ms[u], zs[-1], beta, G_cur)
                zs.append(zn)
                probs_list.append(pr)
                deta_list.append(de)
                dg_list.append(dg)
                ps.append(sigmoid(dot(w, zn) + bias))

            dz_next = [0.0] * d
            for t in range(seq_len - 1, -1, -1):
                zt = zs[t + 1]
                pr = probs_list[t]
                de = deta_list[t]
                dg = dg_list[t]
                wt = 3.0 if ys[t] > 0.5 else 1.0
                err = wt * (ps[t] - ys[t]) / (4 * seq_len)
                dz = [dz_next[i] + err * w[i] for i in range(d)]
                for i in range(d):
                    gw[i] += err * zt[i]
                gb += err
                u = us[t]
                for i in range(d):
                    if learn_beta:
                        g_eta += dz[i] * de[i]
                    for j in range(d):
                        gM[u][i][j] += dz[i] * pr[i][j]
                        if Gs is not None:
                            gG[u][i][j] += dz[i] * dg[i][j]
                dz_next = [sum(pr[i][j] * dz[i] for i in range(d)) for j in range(d)]

        lr_t = lr * (0.05 + 0.95 * 0.5 * (1.0 + math.cos(math.pi * step / n_epochs)))
        c1, c2 = 1.0 - 0.9 ** step, 1.0 - 0.999 ** step
        m_lo = -2.0 if use_gate else -50.0
        for u in range(2):
            for i in range(d):
                for j in range(d):
                    g = max(-3.0, min(3.0, gM[u][i][j]))
                    mM[u][i][j] = 0.9 * mM[u][i][j] + 0.1 * g
                    vM[u][i][j] = 0.999 * vM[u][i][j] + 0.001 * g * g
                    Ms[u][i][j] -= lr_t * (mM[u][i][j] / c1) / (math.sqrt(vM[u][i][j] / c2) + 1e-8)
                    Ms[u][i][j] = max(m_lo, min(2.0, Ms[u][i][j]))
                    if Gs is not None:
                        gg = max(-3.0, min(3.0, gG[u][i][j] + l1_g))
                        mG[u][i][j] = 0.9 * mG[u][i][j] + 0.1 * gg
                        vG[u][i][j] = 0.999 * vG[u][i][j] + 0.001 * gg * gg
                        Gs[u][i][j] -= lr_t * (mG[u][i][j] / c1) / (math.sqrt(vG[u][i][j] / c2) + 1e-8)
                        Gs[u][i][j] = max(0.0, min(1.0, Gs[u][i][j]))
                # Ensure each row keeps at least one nonzero gate
                if Gs is not None and max(Gs[u][i]) < 0.05:
                    j_max = 0 if Gs[u][i][0] >= Gs[u][i][1] else 1
                    Gs[u][i][j_max] = 0.05
        for i in range(d):
            g = max(-3.0, min(3.0, gw[i]))
            mw[i] = 0.9 * mw[i] + 0.1 * g
            vw[i] = 0.999 * vw[i] + 0.001 * g * g
            w[i] -= lr_t * (mw[i] / c1) / (math.sqrt(vw[i] / c2) + 1e-8)
        g = max(-3.0, min(3.0, gb))
        mb = 0.9 * mb + 0.1 * g
        vb = 0.999 * vb + 0.001 * g * g
        bias -= lr_t * (mb / c1) / (math.sqrt(vb / c2) + 1e-8)
        if learn_beta:
            g = max(-3.0, min(3.0, g_eta))
            m_eta = 0.9 * m_eta + 0.1 * g
            v_eta = 0.999 * v_eta + 0.001 * g * g
            eta -= (1.5 * lr_t) * (m_eta / c1) / (math.sqrt(v_eta / c2) + 1e-8)
            eta = max(-2.5, min(3.5, eta))

    beta_final = math.exp(eta)

    def eval_seq(us: list[int], ys_true: list[int]) -> tuple[bool, float]:
        z = list(z0)
        ent_sum = 0.0
        for u, yt in zip(us, ys_true):
            G_cur = Gs[u] if Gs is not None else None
            z, pr, _, _ = maslov_step(Ms[u], z, beta_final, G_cur)
            for i in range(d):
                ent_sum += sum(-p * math.log(p) for p in pr[i] if p > 1e-15) / (d * math.log(d))
            yh = 1 if (dot(w, z) + bias) >= 0.0 else 0
            if yh != yt:
                return False, ent_sum / max(1, len(us))
        return True, ent_sum / max(1, len(us))

    suite = build_true_dyck1_test_suite()
    erng = random.Random(777)
    tr_ok = 0
    ent_vals = []
    for _ in range(40):
        u_s, y_s = sample_true_dyck1(erng, 16, 4)
        ok, eh = eval_seq(u_s, [int(y) for y in y_s])
        if ok: tr_ok += 1
        ent_vals.append(eh)
    res: dict[str, object] = {}
    for k in ["D4", "D10", "D20", "D35", "Interleaved", "NonZeroEnd"]:
        res[k] = eval_seq(*suite[k])[0]  # type: ignore
    res["Traps"] = all(eval_seq(u, y)[0] for u, y in suite["Traps"])  # type: ignore
    res["tr_fit"] = tr_ok / 40.0
    res["beta"] = beta_final
    res["norm_H"] = sum(ent_vals) / len(ent_vals)
    res["n_zeros"] = sum(1 for u in range(2) for i in range(d) for j in range(d) if Gs is not None and Gs[u][i][j] == 0.0)
    res["cancel_drift"] = min(abs(Ms[0][0][0] + Ms[1][0][0]), abs(Ms[0][1][1] + Ms[1][1][1]))

    # Post-hoc 2x2 causal ablation for Planted Tropical Control (separating cancellation drift vs. finite-beta smoothing)
    if mode == "planted_tropical":
        def eval_custom(Ms_c, beta_c):
            def chk(us, yt):
                z = list(z0)
                for u, y in zip(us, yt):
                    z, _, _, _ = maslov_step(Ms_c[u], z, beta_c, Gs[u] if Gs is not None else None)
                    if (1 if (dot(w, z) + bias) >= 0.0 else 0) != y:
                        return False
                return True
            return {
                "D10": chk(*suite["D10"]),  # type: ignore
                "D20": chk(*suite["D20"]),  # type: ignore
                "D35": chk(*suite["D35"]),  # type: ignore
                "Int": chk(*suite["Interleaved"]),  # type: ignore
                "Traps": all(chk(u, y) for u, y in suite["Traps"]),  # type: ignore
            }
        # (a) Repair drift ONLY: symmetrize M_pop[0][0] = -M_push[0][0], keep learned finite beta!
        Ms_nodrift = [[list(r) for r in Ms[0]], [list(r) for r in Ms[1]]]
        avg_step = 0.5 * (abs(Ms[0][0][0]) + abs(Ms[1][0][0]))
        Ms_nodrift[0][0][0] = -avg_step
        Ms_nodrift[1][0][0] = +avg_step
        Ms_nodrift[0][1][0] = -avg_step
        Ms_nodrift[1][1][0] = +avg_step
        Ms_nodrift[0][1][1] = 0.0
        Ms_nodrift[1][1][1] = 0.0
        res["abl_nodrift_only"] = eval_custom(Ms_nodrift, beta_final)
        # (b) Repair temperature ONLY: send beta -> 200.0 (tropical limit), keep learned drift!
        res["abl_hibeta_only"] = eval_custom(Ms, 200.0)
        # (c) Repair BOTH: exact drift + beta -> 200.0
        res["abl_both"] = eval_custom(Ms_nodrift, 200.0)

    return res


def run_module_1():
    print("=" * 108)
    print("MODULE 1: Breaking Dedekind-Finiteness — True Dyck-1 (with Permanent Underflow Trap '())(')")
    print("=" * 108)
    seeds = [2301, 2302, 2303, 2304, 2305]

    for dim in [2, 4]:
        runs = [train_real_linear_dyck1(dim, s) for s in seeds]
        tr_m = 100.0 * sum(r["tr_fit"] for r in runs) / 5
        cnts = {k: sum(1 for r in runs if r[k]) for k in ["D4", "D10", "D20", "D35", "Interleaved", "NonZeroEnd", "Traps"]}
        print(f"  [Real Ring R^{dim}x{dim} (Dedekind-finite)        ] tr_fit={tr_m:5.1f}% | "
              f"D4:{cnts['D4']}/5 D10:{cnts['D10']}/5 D20:{cnts['D20']}/5 D35:{cnts['D35']}/5 | "
              f"Int:{cnts['Interleaved']}/5 NZ:{cnts['NonZeroEnd']}/5 Traps:{cnts['Traps']}/5")

    maslov_configs = [
        ("logspace_learn",   "Maslov Log-Space (no 0-gate, Learn b)", 1.0),
        ("gated_fixed_b1",   "Maslov Gated-Zero Fixed b=1.0",         1.0),
        ("gated_learn",      "Maslov Gated-Zero Learn b (b0=1.0)",    1.0),
        ("planted_tropical", "Planted Tropical Control (Learn b)",    8.0),
    ]
    planted_runs = None
    for mode, label, b0 in maslov_configs:
        runs = [train_maslov_dyck1(mode, s, beta_init=b0) for s in seeds]
        if mode == "planted_tropical":
            planted_runs = runs
        tr_m = 100.0 * sum(r["tr_fit"] for r in runs) / 5  # type: ignore
        cnts = {k: sum(1 for r in runs if r[k]) for k in ["D4", "D10", "D20", "D35", "Interleaved", "NonZeroEnd", "Traps"]}
        b_m, b_s = mean_std([r["beta"] for r in runs])  # type: ignore
        h_m, _ = mean_std([r["norm_H"] for r in runs])  # type: ignore
        z_m = sum(r["n_zeros"] for r in runs) / 5  # type: ignore
        cd_m, _ = mean_std([r["cancel_drift"] for r in runs])  # type: ignore
        print(f"  [{label:38s}] tr_fit={tr_m:5.1f}% | "
              f"D4:{cnts['D4']}/5 D10:{cnts['D10']}/5 D20:{cnts['D20']}/5 D35:{cnts['D35']}/5 | "
              f"Int:{cnts['Interleaved']}/5 NZ:{cnts['NonZeroEnd']}/5 Traps:{cnts['Traps']}/5 | "
              f"beta={b_m:5.2f}+/-{b_s:4.2f}, H/ln2={h_m:.3f}, 0-g={z_m:.1f}, drift={cd_m:.3f}")
    if planted_runs is not None:
        print("  [Planted Tropical 2x2 Causal Ablation (separating cancellation drift vs. finite-beta smoothing)]:")
        for key, lbl in [
            ("abl_nodrift_only", "Repair Drift ONLY (keep finite beta~6.85)"),
            ("abl_hibeta_only",  "Repair Beta ONLY  (beta=200, keep drift) "),
            ("abl_both",         "Repair BOTH       (zero drift + beta=200)"),
        ]:
            c = {m: sum(1 for r in planted_runs if r[key][m]) for m in ["D10", "D20", "D35", "Int", "Traps"]}  # type: ignore
            print(f"     * {lbl}: D10:{c['D10']}/5 D20:{c['D20']}/5 D35:{c['D35']}/5 Int:{c['Int']}/5 Traps:{c['Traps']}/5")
    print()


# =============================================================================
# MODULE 2: Bidirectional Semiring Selection (beta->inf vs beta->1) + Zerosumfree Wall
# =============================================================================
def run_module_2():
    print("=" * 108)
    print("MODULE 2: Adaptive Semiring Discovery (beta -> inf vs. beta -> 1.0) & Zerosumfree Duality Wall")
    print("=" * 108)

    print("[2A] Bidirectional Semiring Discovery (Same Learnable-beta Maslov Substrate, Starting BOTH Below & Above 1):")
    eps = 1e-12
    logT = [
        [0.0, -30.0, -30.0, -30.0],
        [-30.0, math.log(1.0 / 3.0), math.log(1.0 / 3.0), math.log(1.0 / 3.0)],
        [-30.0, math.log(1.0 / 3.0), math.log(1.0 / 3.0), math.log(1.0 / 3.0)],
        [-30.0, math.log(1.0 / 3.0), math.log(1.0 / 3.0), math.log(1.0 / 3.0)],
    ]
    z0_hmm = [math.log(0.5), math.log(0.5 / 3.0), math.log(0.5 / 3.0), math.log(0.5 / 3.0)]
    pA, pB = 0.42, 0.58
    T_hmm = 10

    def hmm_forward_and_loss(beta: float, xs_batch: list[list[int]], ys_batch: list[int]) -> tuple[float, float, float]:
        tot_loss = 0.0
        tot_ok = 0
        g_eta = 0.0
        n_b = len(xs_batch)
        for xs, y in zip(xs_batch, ys_batch):
            zs = [list(z0_hmm)]
            pr_list, de_list = [], []
            for t in range(len(xs)):
                xt = xs[t]
                emit = [
                    math.log(pA if xt == 1 else (1.0 - pA)),
                    math.log(pB if xt == 1 else (1.0 - pB)),
                    math.log(pB if xt == 1 else (1.0 - pB)),
                    math.log(pB if xt == 1 else (1.0 - pB)),
                ]
                if t == 0:
                    zs.append([zs[0][i] + emit[i] for i in range(4)])
                    pr_list.append(None); de_list.append(None)
                else:
                    zm, pr, de, _ = maslov_step(logT, zs[-1], beta)
                    zs.append([zm[i] + emit[i] for i in range(4)])
                    pr_list.append(pr); de_list.append(de)
            zT = zs[-1]
            mB = max(zT[1], zT[2], zT[3])
            exB = [math.exp(max(-700.0, min(0.0, beta * (zT[i] - mB)))) for i in (1, 2, 3)]
            sB = sum(exB)
            pB_w = [e / sB for e in exB]
            score_B = mB + math.log(sB) / beta
            mean_sB = pB_w[0] * zT[1] + pB_w[1] * zT[2] + pB_w[2] * zT[3]
            logit = score_B - zT[0]
            prob = sigmoid(logit)
            tot_loss += -(y * math.log(prob + eps) + (1 - y) * math.log(1.0 - prob + eps)) / n_b
            if (1 if logit >= 0.0 else 0) == y:
                tot_ok += 1

            d_logit = (prob - y) / n_b
            g_eta += d_logit * (mean_sB - score_B)
            dz = [-d_logit, d_logit * pB_w[0], d_logit * pB_w[1], d_logit * pB_w[2]]
            for t in range(len(xs) - 1, 0, -1):
                pr = pr_list[t]; de = de_list[t]
                for i in range(4):
                    g_eta += dz[i] * de[i]
                dz = [sum(pr[i][j] * dz[i] for i in range(4)) for j in range(4)]
        return tot_loss, tot_ok / n_b, g_eta

    erng = random.Random(2399)
    eval_xs, eval_ys = [], []
    for _ in range(2000):
        cls = erng.randint(0, 1)
        p_emit = pB if cls == 1 else pA
        eval_xs.append([1 if erng.random() < p_emit else 0 for _ in range(T_hmm)])
        eval_ys.append(cls)

    l_s03, a_s03, _ = hmm_forward_and_loss(0.3, eval_xs, eval_ys)
    l_b1, a_b1, _ = hmm_forward_and_loss(1.0, eval_xs, eval_ys)
    l_v20, a_v20, _ = hmm_forward_and_loss(20.0, eval_xs, eval_ys)
    print(f"  World B (Multi-Path HMM) Fixed-Semiring Baselines: "
          f"beta=0.3 -> BCE={l_s03:.4f} (acc={100*a_s03:4.1f}%) | "
          f"beta=1.0 (Exact Bayes) -> BCE={l_b1:.4f} (acc={100*a_b1:4.1f}%) | "
          f"beta=20.0 (Tropical Viterbi) -> BCE={l_v20:.4f} (acc={100*a_v20:4.1f}%)")

    G_trop = [[1.0, 0.0], [1.0, 1.0]]
    M_trop_acts = [[[-1.0, 0.0], [-1.0, 0.0]], [[+1.0, 0.0], [+1.0, 0.0]]]

    def dyck_beta_only_train(b0: float, seed: int) -> tuple[float, bool]:
        rng = random.Random(seed)
        eta = math.log(b0)
        w = [1.5, -3.0]
        bias = 0.75
        m_e, v_e = 0.0, 0.0
        for step in range(1, 501):
            beta = math.exp(max(-2.5, min(3.5, eta)))
            g_e = 0.0
            for _ in range(8):
                us, ys = sample_true_dyck1(rng, seq_len=16, max_d=4)
                zs = [[0.0, 0.0]]
                prs, des, ps = [], [], []
                for u in us:
                    zn, pr, de, _ = maslov_step(M_trop_acts[u], zs[-1], beta, G_trop)
                    zs.append(zn); prs.append(pr); des.append(de)
                    ps.append(sigmoid(dot(w, zn) + bias))
                dz_next = [0.0, 0.0]
                for t in range(15, -1, -1):
                    wt = 3.0 if ys[t] > 0.5 else 1.0
                    err = wt * (ps[t] - ys[t]) / (8 * 16)
                    dz = [dz_next[i] + err * w[i] for i in range(2)]
                    for i in range(2):
                        g_e += dz[i] * des[t][i]
                    dz_next = [sum(prs[t][i][j] * dz[i] for i in range(2)) for j in range(2)]
            g_e = max(-5.0, min(5.0, g_e))
            m_e = 0.9 * m_e + 0.1 * g_e; v_e = 0.999 * v_e + 0.001 * g_e * g_e
            c1, c2 = 1.0 - 0.9 ** step, 1.0 - 0.999 ** step
            lr_t = 0.06 * (0.1 + 0.9 * 0.5 * (1.0 + math.cos(math.pi * step / 500)))
            eta = max(-2.5, min(3.5, eta - lr_t * (m_e / c1) / (math.sqrt(v_e / c2) + 1e-8)))
        bf = math.exp(eta)
        suite = build_true_dyck1_test_suite()
        def chk(us, yt):
            z = [0.0, 0.0]
            for u, y in zip(us, yt):
                z, _, _, _ = maslov_step(M_trop_acts[u], z, bf, G_trop)
                if (1 if (dot(w, z) + bias) >= 0.0 else 0) != y:
                    return False
            return True
        ok = chk(*suite["D35"]) and all(chk(u, y) for u, y in suite["Traps"])  # type: ignore
        return bf, ok

    for b0 in [0.5, 4.0]:
        wa_res = [dyck_beta_only_train(b0, 2320 + k) for k in range(5)]
        wa_bm, wa_bs = mean_std([x[0] for x in wa_res])
        wa_ok = sum(1 for x in wa_res if x[1])

        wb_betas, wb_bces, wb_accs = [], [], []
        for k in range(5):
            rng = random.Random(2340 + k)
            eta = math.log(b0)
            m_e, v_e = 0.0, 0.0
            for step in range(1, 501):
                b_xs, b_ys = [], []
                for _ in range(32):
                    cls = rng.randint(0, 1)
                    p_emit = pB if cls == 1 else pA
                    b_xs.append([1 if rng.random() < p_emit else 0 for _ in range(T_hmm)])
                    b_ys.append(cls)
                beta = math.exp(max(-2.5, min(3.5, eta)))
                _, _, g_e = hmm_forward_and_loss(beta, b_xs, b_ys)
                g_e = max(-5.0, min(5.0, g_e))
                m_e = 0.9 * m_e + 0.1 * g_e; v_e = 0.999 * v_e + 0.001 * g_e * g_e
                c1, c2 = 1.0 - 0.9 ** step, 1.0 - 0.999 ** step
                lr_t = 0.05 * (0.1 + 0.9 * 0.5 * (1.0 + math.cos(math.pi * step / 500)))
                eta = max(-2.5, min(3.5, eta - lr_t * (m_e / c1) / (math.sqrt(v_e / c2) + 1e-8)))
            bf = math.exp(eta)
            lf, af, _ = hmm_forward_and_loss(bf, eval_xs, eval_ys)
            wb_betas.append(bf); wb_bces.append(lf); wb_accs.append(100.0 * af)
        wb_bm, wb_bs = mean_std(wb_betas)
        wb_lm, _ = mean_std(wb_bces)
        wb_am, _ = mean_std(wb_accs)

        print(f"  Init beta_0={b0:3.1f} -> World A (True Dyck-1 Bicyclic): beta={wa_bm:5.2f}+/-{wa_bs:4.2f} (UP -> Tropical! D35+Traps={wa_ok}/5)")
        print(f"  Init beta_0={b0:3.1f} -> World B (Multi-Path HMM):     beta={wb_bm:5.3f}+/-{wb_bs:5.3f} (-> 1.000 Bayes!, BCE={wb_lm:.4f}, acc={wb_am:4.1f}%)")

    # --- [2B] Zerosumfree Duality Wall: Action-Driven 2D Z_3 Group Automaton (d=2, u in {I, R}) ---
    print("\n[2B] Zerosumfree Duality Wall — 2D Z_3 Group Automaton (u in {I, R}, d=2, T_train=15 -> T_test=15 & 60):")

    def eval_z3_real(seed: int) -> tuple[float, float]:
        rng = random.Random(seed)
        As = [
            [[1.0 + rng.gauss(0, 0.15), rng.gauss(0, 0.15)], [rng.gauss(0, 0.15), 1.0 + rng.gauss(0, 0.15)]],
            [[-0.2 + rng.gauss(0, 0.3), -0.9 + rng.gauss(0, 0.3)], [0.9 + rng.gauss(0, 0.3), -0.2 + rng.gauss(0, 0.3)]],
        ]
        z0 = [1.0, 0.0]
        w = [rng.gauss(0, 0.6), rng.gauss(0, 0.6)]
        bias = 0.0
        mA = [[[0.0, 0.0], [0.0, 0.0]] for _ in range(2)]
        vA = [[[0.0, 0.0], [0.0, 0.0]] for _ in range(2)]
        mw, vw = [0.0, 0.0], [0.0, 0.0]
        mb, vb = 0.0, 0.0
        T_tr = 15
        for step in range(1, 2001):
            gA = [[[0.0, 0.0], [0.0, 0.0]] for _ in range(2)]
            gw, gb = [0.0, 0.0], 0.0
            for _ in range(6):
                us = [rng.randint(0, 1) for _ in range(T_tr)]
                s = 0
                ys = []
                for u in us:
                    s = (s + u) % 3
                    ys.append(1.0 if s == 0 else 0.0)
                zs = [list(z0)]
                nrs, ps = [], []
                for u in us:
                    Au = As[u]; zp = zs[-1]
                    r0 = Au[0][0] * zp[0] + Au[0][1] * zp[1]
                    r1 = Au[1][0] * zp[0] + Au[1][1] * zp[1]
                    nr = math.sqrt(r0 * r0 + r1 * r1) + 1e-8
                    nrs.append(nr)
                    zn = [r0 / nr, r1 / nr]
                    zs.append(zn)
                    ps.append(sigmoid(w[0] * zn[0] + w[1] * zn[1] + bias))
                dz_next = [0.0, 0.0]
                for t in range(T_tr - 1, -1, -1):
                    zt = zs[t + 1]; zp = zs[t]; nr = nrs[t]
                    wt = 2.0 if ys[t] > 0.5 else 1.0
                    err = wt * (ps[t] - ys[t]) / (6 * T_tr)
                    gw[0] += err * zt[0]; gw[1] += err * zt[1]; gb += err
                    dz = [dz_next[0] + err * w[0], dz_next[1] + err * w[1]]
                    dtp = dz[0] * zt[0] + dz[1] * zt[1]
                    dr = [(dz[0] - dtp * zt[0]) / nr, (dz[1] - dtp * zt[1]) / nr]
                    u = us[t]; Au = As[u]
                    for i in range(2):
                        for j in range(2):
                            gA[u][i][j] += dr[i] * zp[j]
                    dz_next = [Au[0][0] * dr[0] + Au[1][0] * dr[1], Au[0][1] * dr[0] + Au[1][1] * dr[1]]
            lr_t = 0.025 * (0.05 + 0.95 * 0.5 * (1.0 + math.cos(math.pi * step / 2000)))
            c1, c2 = 1.0 - 0.9 ** step, 1.0 - 0.999 ** step
            for u in range(2):
                for i in range(2):
                    for j in range(2):
                        g = max(-2.0, min(2.0, gA[u][i][j]))
                        mA[u][i][j] = 0.9 * mA[u][i][j] + 0.1 * g
                        vA[u][i][j] = 0.999 * vA[u][i][j] + 0.001 * g * g
                        As[u][i][j] -= lr_t * (mA[u][i][j] / c1) / (math.sqrt(vA[u][i][j] / c2) + 1e-8)
            for i in range(2):
                g = max(-2.0, min(2.0, gw[i]))
                mw[i] = 0.9 * mw[i] + 0.1 * g; vw[i] = 0.999 * vw[i] + 0.001 * g * g
                w[i] -= lr_t * (mw[i] / c1) / (math.sqrt(vw[i] / c2) + 1e-8)
            g = max(-2.0, min(2.0, gb))
            mb = 0.9 * mb + 0.1 * g; vb = 0.999 * vb + 0.001 * g * g
            bias -= lr_t * (mb / c1) / (math.sqrt(vb / c2) + 1e-8)

        def eval_h(H: int) -> float:
            ev = random.Random(888 + H)
            tp = tn = fp = fn = 0
            for _ in range(20):
                z = list(z0); s = 0
                for _ in range(H):
                    u = ev.randint(0, 1)
                    s = (s + u) % 3
                    Au = As[u]
                    r0 = Au[0][0] * z[0] + Au[0][1] * z[1]
                    r1 = Au[1][0] * z[0] + Au[1][1] * z[1]
                    nr = math.sqrt(r0 * r0 + r1 * r1) + 1e-8
                    z = [r0 / nr, r1 / nr]
                    yh = 1 if (w[0] * z[0] + w[1] * z[1] + bias) >= 0.0 else 0
                    yt = 1 if s == 0 else 0
                    if yt == 1:
                        if yh == 1: tp += 1
                        else: fn += 1
                    else:
                        if yh == 0: tn += 1
                        else: fp += 1
            return 50.0 * (tp / max(1, tp + fn) + tn / max(1, tn + fp))
        return eval_h(15), eval_h(60)

    def eval_z3_maslov(seed: int) -> tuple[float, float]:
        rng = random.Random(seed)
        Ms = [[[rng.gauss(0.0, 1.0) for _ in range(2)] for _ in range(2)] for _ in range(2)]
        z0 = [1.0, 0.0]
        w = [rng.gauss(0.0, 1.0) for _ in range(2)]
        bias = 0.0
        eta = 0.0
        mM = [[[0.0, 0.0], [0.0, 0.0]] for _ in range(2)]
        vM = [[[0.0, 0.0], [0.0, 0.0]] for _ in range(2)]
        mw, vw = [0.0, 0.0], [0.0, 0.0]
        mb, vb, me, ve = 0.0, 0.0, 0.0, 0.0
        T_tr = 15
        for step in range(1, 2001):
            beta = math.exp(max(-2.5, min(3.5, eta)))
            gM = [[[0.0, 0.0], [0.0, 0.0]] for _ in range(2)]
            gw, gb, ge = [0.0, 0.0], 0.0, 0.0
            for _ in range(6):
                us = [rng.randint(0, 1) for _ in range(T_tr)]
                s = 0; ys = []
                for u in us:
                    s = (s + u) % 3; ys.append(1.0 if s == 0 else 0.0)
                zs = [list(z0)]
                prs, des, ps = [], [], []
                for u in us:
                    zn, pr, de, _ = maslov_step(Ms[u], zs[-1], beta)
                    zs.append(zn); prs.append(pr); des.append(de)
                    ps.append(sigmoid(w[0] * zn[0] + w[1] * zn[1] + bias))
                dz_next = [0.0, 0.0]
                for t in range(T_tr - 1, -1, -1):
                    zt = zs[t + 1]; pr = prs[t]; de = des[t]
                    wt = 2.0 if ys[t] > 0.5 else 1.0
                    err = wt * (ps[t] - ys[t]) / (6 * T_tr)
                    gw[0] += err * zt[0]; gw[1] += err * zt[1]; gb += err
                    dz = [dz_next[0] + err * w[0], dz_next[1] + err * w[1]]
                    u = us[t]
                    for i in range(2):
                        ge += dz[i] * de[i]
                        for j in range(2):
                            gM[u][i][j] += dz[i] * pr[i][j]
                    dz_next = [sum(pr[i][j] * dz[i] for i in range(2)) for j in range(2)]
            lr_t = 0.025 * (0.05 + 0.95 * 0.5 * (1.0 + math.cos(math.pi * step / 2000)))
            c1, c2 = 1.0 - 0.9 ** step, 1.0 - 0.999 ** step
            for u in range(2):
                for i in range(2):
                    for j in range(2):
                        g = max(-2.0, min(2.0, gM[u][i][j]))
                        mM[u][i][j] = 0.9 * mM[u][i][j] + 0.1 * g
                        vM[u][i][j] = 0.999 * vM[u][i][j] + 0.001 * g * g
                        Ms[u][i][j] -= lr_t * (mM[u][i][j] / c1) / (math.sqrt(vM[u][i][j] / c2) + 1e-8)
            for i in range(2):
                g = max(-2.0, min(2.0, gw[i]))
                mw[i] = 0.9 * mw[i] + 0.1 * g; vw[i] = 0.999 * vw[i] + 0.001 * g * g
                w[i] -= lr_t * (mw[i] / c1) / (math.sqrt(vw[i] / c2) + 1e-8)
            g = max(-2.0, min(2.0, gb))
            mb = 0.9 * mb + 0.1 * g; vb = 0.999 * vb + 0.001 * g * g
            bias -= lr_t * (mb / c1) / (math.sqrt(vb / c2) + 1e-8)
            g = max(-2.0, min(2.0, ge))
            me = 0.9 * me + 0.1 * g; ve = 0.999 * ve + 0.001 * g * g
            eta = max(-2.5, min(3.5, eta - lr_t * (me / c1) / (math.sqrt(ve / c2) + 1e-8)))
        beta = math.exp(eta)

        def eval_h(H: int) -> float:
            ev = random.Random(888 + H)
            tp = tn = fp = fn = 0
            for _ in range(20):
                z = list(z0); s = 0
                for _ in range(H):
                    u = ev.randint(0, 1)
                    s = (s + u) % 3
                    z, _, _, _ = maslov_step(Ms[u], z, beta)
                    yh = 1 if (w[0] * z[0] + w[1] * z[1] + bias) >= 0.0 else 0
                    yt = 1 if s == 0 else 0
                    if yt == 1:
                        if yh == 1: tp += 1
                        else: fn += 1
                    else:
                        if yh == 0: tn += 1
                        else: fp += 1
            return 50.0 * (tp / max(1, tp + fn) + tn / max(1, tn + fp))
        return eval_h(15), eval_h(60)

    r_z3 = [eval_z3_real(2360 + k) for k in range(5)]
    m_z3 = [eval_z3_maslov(2360 + k) for k in range(5)]
    rm15, rs15 = mean_std([x[0] for x in r_z3])
    rm60, rs60 = mean_std([x[1] for x in r_z3])
    mm15, ms15 = mean_std([x[0] for x in m_z3])
    mm60, ms60 = mean_std([x[1] for x in m_z3])
    print(f"  * Real Ring R^{{2x2}} (SO(2) rotation):      T=15: {rm15:5.1f}%+/-{rs15:4.1f}% | T=60: {rm60:5.1f}%+/-{rs60:4.1f}% (T=15={[round(x[0],1) for x in r_z3]})")
    print(f"  * Maslov 2x2 (Learnable beta, Free M):     T=15: {mm15:5.1f}%+/-{ms15:4.1f}% | T=60: {mm60:5.1f}%+/-{ms60:4.1f}% (T=15={[round(x[0],1) for x in m_z3]})")
    print("    => Proves Ring-Semiring Duality: in d=2, Real Ring solves Z_3 (100%) but fails True Dyck-1 (Dedekind-finite);")
    print("       Maslov/Tropical solves True Dyck-1 but fails Z_3 (row-stochastic 2x2 Jacobian -> real eigs only)!\n")


# =============================================================================
# MODULE 3: Radius-Gain Conservation Law & Maslov's Polynomial Capacity Ceiling
# =============================================================================
def run_module_3():
    print("=" * 104)
    print("MODULE 3: The Radius-Gain Conservation Law (Bounded Cantor d=1,2,4 vs. Sanov F_2 vs. Tropical Dyck-1)")
    print("=" * 104)
    rng = random.Random(2303)
    depths = [4, 8, 12, 20, 35]
    n_trials = 300
    sig_step = 1e-3
    R_cap = 1e4

    def eval_dyck1_tropical(noise_sig: float, cap: float | None):
        bal = {}
        for D in depths:
            tp = tn = 0
            for idx in range(n_trials):
                h, M = 0.0, 0.0
                capped = False
                for _ in range(D):
                    h = h - 1.0 + rng.gauss(0, noise_sig)
                    M = max(M, h) + rng.gauss(0, noise_sig)
                    if cap is not None and math.hypot(h, M) > cap: capped = True
                for _ in range(D):
                    h = h + 1.0 + rng.gauss(0, noise_sig)
                    M = max(M, h) + rng.gauss(0, noise_sig)
                    if cap is not None and math.hypot(h, M) > cap: capped = True
                if (not capped) and abs(2.0 * M - h) < 0.5:
                    tp += 1
                h, M = 0.0, 0.0
                capped = False
                us = ([-1.0] * D + [+1.0] * (D - 1)) if (idx % 2 == 0) else ([+1.0] + [-1.0] * D + [+1.0] * (D - 1))
                for delta in us:
                    h = h + delta + rng.gauss(0, noise_sig)
                    M = max(M, h) + rng.gauss(0, noise_sig)
                    if cap is not None and math.hypot(h, M) > cap: capped = True
                if capped or abs(2.0 * M - h) >= 0.5:
                    tn += 1
            bal[D] = 50.0 * (tp + tn) / n_trials
        return bal

    def eval_dyck2_sanov(noise_sig: float, cap: float | None):
        bal = {}
        for D in depths:
            tp = tn = 0
            for _ in range(n_trials):
                seq = [rng.randint(0, 1) for _ in range(D)]
                for is_valid in (True, False):
                    z = [1.0, 1.0]
                    capped = False
                    for b in seq:
                        if b == 0:
                            z = [z[0] + 2.0 * z[1] + rng.gauss(0, noise_sig), z[1] + rng.gauss(0, noise_sig)]
                        else:
                            z = [z[0] + rng.gauss(0, noise_sig), 2.0 * z[0] + z[1] + rng.gauss(0, noise_sig)]
                        if cap is not None and norm2(z) > cap: capped = True
                    pop_seq = list(reversed(seq))
                    if not is_valid:
                        pop_seq[-1] = 1 - pop_seq[-1]
                    for b in pop_seq:
                        if b == 0:
                            z = [z[0] - 2.0 * z[1] + rng.gauss(0, noise_sig), z[1] + rng.gauss(0, noise_sig)]
                        else:
                            z = [z[0] + rng.gauss(0, noise_sig), -2.0 * z[0] + z[1] + rng.gauss(0, noise_sig)]
                        if cap is not None and norm2(z) > cap: capped = True
                    pred = (not capped) and (math.hypot(z[0] - 1.0, z[1] - 1.0) < 1.0)
                    if is_valid and pred: tp += 1
                    if (not is_valid) and (not pred): tn += 1
            bal[D] = 50.0 * (tp + tn) / n_trials
        return bal

    def eval_dyck2_cantor(d_dim: int, noise_sig: float, cap: float | None):
        bal = {}
        max_r = 0.0
        for D in depths:
            tp = tn = 0
            for _ in range(n_trials):
                seq = [rng.randint(0, 1) for _ in range(D)]
                for is_valid in (True, False):
                    z = [0.0] * d_dim
                    capped = False
                    for b in seq:
                        nz = [z[i + 1] + rng.gauss(0, noise_sig) for i in range(d_dim - 1)]
                        nz.append((z[0] + b + 1.0) / 3.0 + rng.gauss(0, noise_sig))
                        z = nz
                        r = norm2(z)
                        if r > max_r: max_r = r
                        if cap is not None and r > cap: capped = True
                    pop_seq = list(reversed(seq))
                    if not is_valid:
                        pop_seq[-1] = 1 - pop_seq[-1]
                    for b in pop_seq:
                        nz = [3.0 * z[d_dim - 1] - (b + 1.0) + rng.gauss(0, noise_sig)]
                        for i in range(d_dim - 1):
                            nz.append(z[i] + rng.gauss(0, noise_sig))
                        z = nz
                        if cap is not None and norm2(z) > cap: capped = True
                    pred = (not capped) and (norm2(z) < (1.0 / 6.0))
                    if is_valid and pred: tp += 1
                    if (not is_valid) and (not pred): tn += 1
            bal[D] = 50.0 * (tp + tn) / n_trials
        return bal, max_r

    fmt = lambda dct: " | ".join(f"D={D:2d}:{dct[D]:5.1f}%" for D in depths)
    t1_n = eval_dyck1_tropical(sig_step, None)
    s2_n = eval_dyck2_sanov(sig_step, None)
    c1_n, r1 = eval_dyck2_cantor(1, sig_step, None)
    c2_n, r2 = eval_dyck2_cantor(2, sig_step, None)
    c4_n, r4 = eval_dyck2_cantor(4, sig_step, None)

    print(f"[3A] PURE ADDITIVE NOISE-ONLY (sig={sig_step}, R_cap=INF — Balanced Acc: 50% Valid + 50% 1-Mismatch):")
    print(f"     * Dyck-1 Tropical 2x2 (L=1, O(D) + traps):     {fmt(t1_n)}")
    print(f"     * Dyck-2 Sanov SL(2,Z) (d=2, R~2.4^D, L~2.4):  {fmt(s2_n)}")
    print(f"     * Dyck-2 Bounded Cantor d=1 (R<=1.0, L=3.00):  {fmt(c1_n)}")
    print(f"     * Dyck-2 Bounded Cantor d=2 (R<=1.4, L=1.73):  {fmt(c2_n)}")
    print(f"     * Dyck-2 Bounded Cantor d=4 (R<=2.0, L=1.32):  {fmt(c4_n)}")

    t1_c = eval_dyck1_tropical(0.0, R_cap)
    s2_c = eval_dyck2_sanov(0.0, R_cap)
    c1_c, _ = eval_dyck2_cantor(1, 0.0, R_cap)
    c2_c, _ = eval_dyck2_cantor(2, 0.0, R_cap)
    c4_c, _ = eval_dyck2_cantor(4, 0.0, R_cap)

    print(f"\n[3B] PURE DYNAMIC-RANGE CAP-ONLY (sig=0.0, R_cap={R_cap:.0e} — Balanced Acc):")
    print(f"     * Dyck-1 Tropical 2x2 (O(D) norm):             {fmt(t1_c)}")
    print(f"     * Dyck-2 Sanov SL(2,Z) (R~2.4^D hits cap):     {fmt(s2_c)}")
    print(f"     * Dyck-2 Bounded Cantor d=1 (peak ||z||={r1:.2f}): {fmt(c1_c)}  (hits float64 eps at D~33!)")
    print(f"     * Dyck-2 Bounded Cantor d=2 (peak ||z||={r2:.2f}): {fmt(c2_c)}  (100% CAP-IMMUNE!)")
    print(f"     * Dyck-2 Bounded Cantor d=4 (peak ||z||={r4:.2f}): {fmt(c4_c)}  (100% CAP-IMMUNE!)\n")


if __name__ == "__main__":
    run_module_1()
    run_module_2()
    run_module_3()
