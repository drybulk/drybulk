"""
Study 22 Experiments (Holonomy Branch — Revised & Strengthened after Adversarial Review by OpenAI gpt-6.2-astra):
  Exploring the Jordan Canonical Structure of Linear/Bilinear Temporal Substrates:
    1. Damped / Near-Nilpotent Block  -> Finite-Window Sensory Delay
    2. Near-Compact Group Block       -> Finite-State Non-Abelian Automata (S_3)
    3. Unipotent Jordan Shear         -> Infinite-State Non-Compact Integer Counter (Z, +) / Dyck-1

  Module 1: Spontaneous Functional Subspace Segregation Inside ONE Unstructured Substrate (R^7, 5 seeds)
    * Single unstructured bilinear substrate z_t = A_{u_t} z_{t-1} + b x_t (d=7, ZERO block prior!).
    * Jointly solves sensory delay (x_{t-1..t-3}, MSE) and non-abelian S_3 (y_t = 1[g_t = e], balanced BCE).
    * Strengthened diagnostics (addressing gpt-6.2-astra's referee critique):
        - 5 independent seeds with mean +/- std.
        - S_3 balanced accuracy (identity TPR & non-identity TNR), NOT raw accuracy alone.
        - Sensory exact MSE alongside sign accuracy.
        - Coordinate-invariant sensory-to-S_3 logit perturbation max_t |logit(+x) - logit(-x)| vs. S_3 margin.
        - Impulse-response tails beyond the 3-step window (lags k=1..3 vs. k=4,5,6,8).
        - Spectra of ALL THREE generators (A_I, A_R, A_F) + orbit-restricted S_3 group-relation residuals
          (||A_I z - z||, ||A_R^3 z - z||, ||A_F^2 z - z||, ||A_F A_R A_F z - A_R^2 z||).

  Module 2: Infinite-State Integer Counter / Dyck-1 (Train max_depth <= 4 -> Test OOD depth = 10, 20, 35)
    * Compares 6 regimes across all 5 seeds (reporting EVERY seed, train fit, spectra, inverse residuals):
        (1) L2 Sphere-Norm (max_d=4)
        (2) Unnormalized Free (max_d=4)
        (3) Unnormalized + Energy Reg (max_d=4)
        (4) Unnormalized + Energy + Inv(A+A-=I) (max_d=4)
        (5) Planted-Shear Positive Control (initialized near exact J_1 shear, trained with free vs. energy reg)
        (6) Deeper Training Control (Unnormalized + Energy Reg, max_d=10, seq_len=32)
    * Evaluates beyond symmetric push^D pop^D excursions:
        - Interleaved nested excursions (e.g., multiple push/pop oscillations reaching depth D)
        - Nonzero-ending sequences (depth > 0 at final step)
        - Explicit prefix-underflow distinction: linear (Z, +) counters track net count c_t = 0 on '())('
          unless paired with a prefix non-negativity violation detector (c_t < 0).

  Module 3: Noise-Only vs. Cap-Only Failure Modes — Dyck-1 (Shear vs. Hyperbolic) vs. Dyck-2 (Sanov F_2)
    * Cleanly separates (A) Pure Additive Noise (NO cap, R_cap = inf) from (B) Pure Dynamic-Range Cap (sig = 0, R_cap = 1e4),
      using matched optimal 1-step separation margins AND testing both valid LIFO acceptance AND 1-step/1-swap rejection.
    * Explicitly separates the Sanov F_2 simulation from the independent deterministic Volume-Packing Lower Bound
      R >= sig * (2^{D/d} - 1) in fixed dimension d.

Pure Python 3.12 (zero external dependencies) for exact reproducibility.
"""

from __future__ import annotations
import random
import math


# =============================================================================
# SHARED LINEAR ALGEBRA & COMPLEX EIGENVALUE SOLVER
# =============================================================================
def mat_mul(A: list[list[float]], B: list[list[float]]) -> list[list[float]]:
    r, k, c = len(A), len(B), len(B[0])
    return [[sum(A[i][m] * B[m][j] for m in range(k)) for j in range(c)] for i in range(r)]


def mat_vec(A: list[list[float]], v: list[float]) -> list[float]:
    return [sum(row[j] * v[j] for j in range(len(v))) for row in A]


def mat_T_vec(A: list[list[float]], v: list[float]) -> list[float]:
    n = len(A)
    return [sum(A[i][j] * v[i] for i in range(n)) for j in range(len(A[0]))]


def dot(u: list[float], v: list[float]) -> float:
    return sum(a * b for a, b in zip(u, v))


def norm2(u: list[float]) -> float:
    return math.sqrt(sum(a * a for a in u))


def vec_sub(u: list[float], v: list[float]) -> list[float]:
    return [a - b for a, b in zip(u, v)]


def sigmoid(x: float) -> float:
    if x >= 0.0:
        return 1.0 / (1.0 + math.exp(-x))
    ex = math.exp(x)
    return ex / (1.0 + ex)


def mean_std(vals: list[float]) -> tuple[float, float]:
    m = sum(vals) / len(vals)
    v = sum((x - m) ** 2 for x in vals) / len(vals)
    return m, math.sqrt(v)


def real_matrix_eigenvalues(M_in: list[list[float]], max_iter: int = 1200) -> list[complex]:
    n = len(M_in)
    A = [list(row) for row in M_in]
    for k in range(n - 2):
        x = [A[i][k] for i in range(k + 1, n)]
        nx = math.sqrt(sum(v * v for v in x))
        if nx < 1e-15:
            continue
        sgn = 1.0 if x[0] >= 0.0 else -1.0
        v = list(x)
        v[0] += sgn * nx
        v2 = sum(u * u for u in v)
        if v2 < 1e-18:
            continue
        for j in range(k, n):
            fac = 2.0 * sum(v[i] * A[k + 1 + i][j] for i in range(len(v))) / v2
            for i in range(len(v)):
                A[k + 1 + i][j] -= fac * v[i]
        for i in range(n):
            fac = 2.0 * sum(A[i][k + 1 + j] * v[j] for j in range(len(v))) / v2
            for j in range(len(v)):
                A[i][k + 1 + j] -= fac * v[j]

    eigs: list[complex] = []
    m = n
    it = 0
    while m > 0 and it < max_iter:
        it += 1
        if m == 1:
            eigs.append(complex(A[0][0], 0.0))
            break
        l = m - 1
        while l > 0:
            if abs(A[l][l - 1]) <= 1e-11 * (abs(A[l - 1][l - 1]) + abs(A[l][l]) + 1e-12):
                A[l][l - 1] = 0.0
                break
            l -= 1

        if l == m - 1:
            eigs.append(complex(A[m - 1][m - 1], 0.0))
            m -= 1
            continue
        if l == m - 2:
            a, b = A[m - 2][m - 2], A[m - 2][m - 1]
            c, d = A[m - 1][m - 2], A[m - 1][m - 1]
            tr, dt = a + d, a * d - b * c
            disc = tr * tr - 4.0 * dt
            if disc >= 0.0:
                sq = math.sqrt(disc)
                eigs.append(complex(0.5 * (tr + sq), 0.0))
                eigs.append(complex(0.5 * (tr - sq), 0.0))
            else:
                sq = math.sqrt(-disc)
                eigs.append(complex(0.5 * tr, 0.5 * sq))
                eigs.append(complex(0.5 * tr, -0.5 * sq))
            m -= 2
            continue

        s_tr = A[m - 2][m - 2] + A[m - 1][m - 1]
        t_det = A[m - 2][m - 2] * A[m - 1][m - 1] - A[m - 2][m - 1] * A[m - 1][m - 2]
        if it % 25 == 0:
            w_s = abs(A[m - 1][m - 2]) + abs(A[m - 2][m - 3])
            s_tr = 1.5 * w_s
            t_det = w_s * w_s

        x0 = A[l][l] * A[l][l] + A[l][l + 1] * A[l + 1][l] - s_tr * A[l][l] + t_det
        y0 = A[l + 1][l] * (A[l][l] + A[l + 1][l + 1] - s_tr)
        z0 = A[l + 1][l] * A[l + 2][l + 1]
        for k in range(l, m - 2):
            vec = [x0, y0, z0]
            nv = math.sqrt(sum(u * u for u in vec))
            if nv > 1e-18:
                sgn = 1.0 if vec[0] >= 0.0 else -1.0
                v = list(vec)
                v[0] += sgn * nv
                v2 = sum(u * u for u in v)
                if v2 > 1e-18:
                    r_lo = max(l, k - 1)
                    for j in range(r_lo, m):
                        fac = 2.0 * sum(v[i] * A[k + i][j] for i in range(3)) / v2
                        for i in range(3):
                            A[k + i][j] -= fac * v[i]
                    c_hi = min(m, k + 4)
                    for i in range(l, c_hi):
                        fac = 2.0 * sum(A[i][k + j] * v[j] for j in range(3)) / v2
                        for j in range(3):
                            A[i][k + j] -= fac * v[j]
            if k + 1 < m - 2:
                x0, y0 = A[k + 1][k], A[k + 2][k]
                z0 = A[k + 3][k] if k + 3 < m else 0.0
        x0, y0 = A[m - 2][m - 3], A[m - 1][m - 3]
        nv = math.sqrt(x0 * x0 + y0 * y0)
        if nv > 1e-18:
            c, s = x0 / nv, y0 / nv
            for j in range(m - 3, m):
                t1, t2 = A[m - 2][j], A[m - 1][j]
                A[m - 2][j] = c * t1 + s * t2
                A[m - 1][j] = -s * t1 + c * t2
            for i in range(l, m):
                t1, t2 = A[i][m - 2], A[i][m - 1]
                A[i][m - 2] = c * t1 + s * t2
                A[i][m - 1] = -s * t1 + c * t2
    if len(eigs) < n:
        for i in range(m):
            eigs.append(complex(A[i][i], 0.0))
    return eigs


def orthonormal_basis(vecs: list[list[float]]) -> list[list[float]]:
    basis = []
    for v in vecs:
        u = list(v)
        for q in basis:
            c = dot(u, q)
            u = [u[i] - c * q[i] for i in range(len(u))]
        nu = norm2(u)
        if nu > 1e-9:
            basis.append([x / nu for x in u])
    return basis


def fmt_spec(M: list[list[float]]) -> str:
    eigs = sorted(real_matrix_eigenvalues(M), key=lambda z: -abs(z))
    return "[" + ", ".join(f"{abs(z):.2f}∠{math.degrees(math.atan2(z.imag, z.real)):+.0f}°" for z in eigs) + "]"


# =============================================================================
# MODULE 1: Spontaneous Functional Subspace Segregation in ONE Matrix (R^7, 5 seeds)
# =============================================================================
def run_module_1():
    print("=" * 98)
    print("MODULE 1: Spontaneous Subspace Segregation in ONE Unstructured Substrate (R^7, 5 seeds)")
    print("=" * 98)

    cayley_s3 = [
        [0, 1, 2, 3, 4, 5],  # I
        [1, 2, 0, 4, 5, 3],  # R (order 3)
        [3, 5, 4, 0, 2, 1],  # F (order 2, F R F = R^2)
    ]
    dim = 7
    n_act = 3
    seeds = [2201, 2202, 2203, 2204, 2205]

    seed_results = []
    for s_idx, seed in enumerate(seeds):
        rng = random.Random(seed)
        As = [[[(0.55 if i == j else 0.0) + rng.gauss(0.0, 0.25) for j in range(dim)] for i in range(dim)] for _ in range(n_act)]
        b_in = [rng.gauss(0.0, 0.4) for _ in range(dim)]
        z0 = [rng.gauss(0.0, 0.5) for _ in range(dim)]
        W_sens = [[rng.gauss(0.0, 0.3) for _ in range(dim)] for _ in range(3)]
        w_s3 = [rng.gauss(0.0, 0.5) for _ in range(dim)]
        b_s3 = 0.0

        def z_like_mat(): return [[0.0] * dim for _ in range(dim)]
        mA = [z_like_mat() for _ in range(n_act)]
        vA = [z_like_mat() for _ in range(n_act)]
        mb_in, vb_in = [0.0] * dim, [0.0] * dim
        mz0, vz0 = [0.0] * dim, [0.0] * dim
        mWs = [[0.0] * dim for _ in range(3)]
        vWs = [[0.0] * dim for _ in range(3)]
        mws3, vws3 = [0.0] * dim, [0.0] * dim
        mbs3, vbs3 = 0.0, 0.0

        n_epochs = 2400
        seq_len = 18
        lr = 0.022

        for step in range(1, n_epochs + 1):
            gA = [z_like_mat() for _ in range(n_act)]
            gb_in = [0.0] * dim
            gz0 = [0.0] * dim
            gWs = [[0.0] * dim for _ in range(3)]
            gws3 = [0.0] * dim
            gbs3 = 0.0

            for _ in range(3):
                us = [rng.randint(0, 2) for _ in range(seq_len)]
                xs = [1.0 if rng.randint(0, 1) == 1 else -1.0 for _ in range(seq_len)]
                s_gt = 0
                ys_s3 = []
                for u in us:
                    s_gt = cayley_s3[u][s_gt]
                    ys_s3.append(1.0 if s_gt == 0 else 0.0)

                zs = [list(z0)]
                ps_s3 = []
                preds_sens = []
                for t in range(seq_len):
                    Au = As[us[t]]
                    zp = zs[-1]
                    xt = xs[t]
                    zn = [sum(Au[i][j] * zp[j] for j in range(dim)) + b_in[i] * xt for i in range(dim)]
                    zs.append(zn)
                    ps_s3.append(sigmoid(dot(w_s3, zn) + b_s3))
                    preds_sens.append([dot(W_sens[k], zn) for k in range(3)])

                dz_next = [0.0] * dim
                norm_fac = 1.0 / (3 * seq_len)
                for t in range(seq_len - 1, -1, -1):
                    zt = zs[t + 1]
                    zp = zs[t]
                    dz = list(dz_next)
                    wt = 4.0 if ys_s3[t] > 0.5 else 1.0
                    e_s3 = 1.4 * wt * (ps_s3[t] - ys_s3[t]) * norm_fac
                    for i in range(dim):
                        gws3[i] += e_s3 * zt[i]
                        dz[i] += e_s3 * w_s3[i]
                    gbs3 += e_s3

                    for k in range(3):
                        lag = k + 1
                        if t >= lag:
                            e_sk = 0.6 * (preds_sens[t][k] - xs[t - lag]) * norm_fac
                            for i in range(dim):
                                gWs[k][i] += e_sk * zt[i]
                                dz[i] += e_sk * W_sens[k][i]

                    r2 = sum(v * v for v in zt)
                    if r2 > 16.0:
                        rf = 0.02 * (r2 - 16.0) * norm_fac
                        for i in range(dim):
                            dz[i] += 2.0 * rf * zt[i]

                    u = us[t]
                    Au = As[u]
                    xt = xs[t]
                    for i in range(dim):
                        gb_in[i] += dz[i] * xt
                        for j in range(dim):
                            gA[u][i][j] += dz[i] * zp[j]
                    dz_next = [sum(Au[i][j] * dz[i] for i in range(dim)) for j in range(dim)]
                for i in range(dim):
                    gz0[i] += dz_next[i]

            lr_t = lr * (0.05 + 0.95 * 0.5 * (1.0 + math.cos(math.pi * step / n_epochs)))
            b1, b2 = 0.9, 0.999
            c1, c2 = 1.0 - b1 ** step, 1.0 - b2 ** step
            for u in range(n_act):
                for i in range(dim):
                    for j in range(dim):
                        g = max(-2.0, min(2.0, gA[u][i][j]))
                        mA[u][i][j] = b1 * mA[u][i][j] + (1 - b1) * g
                        vA[u][i][j] = b2 * vA[u][i][j] + (1 - b2) * g * g
                        As[u][i][j] -= lr_t * (mA[u][i][j] / c1) / (math.sqrt(vA[u][i][j] / c2) + 1e-8)
            for i in range(dim):
                for arr, grd, mm, vv in [
                    (b_in, gb_in, mb_in, vb_in),
                    (z0, gz0, mz0, vz0),
                    (w_s3, gws3, mws3, vws3),
                ]:
                    g = max(-2.0, min(2.0, grd[i]))
                    mm[i] = b1 * mm[i] + (1 - b1) * g
                    vv[i] = b2 * vv[i] + (1 - b2) * g * g
                    arr[i] -= lr_t * (mm[i] / c1) / (math.sqrt(vv[i] / c2) + 1e-8)
                for k in range(3):
                    g = max(-2.0, min(2.0, gWs[k][i]))
                    mWs[k][i] = b1 * mWs[k][i] + (1 - b1) * g
                    vWs[k][i] = b2 * vWs[k][i] + (1 - b2) * g * g
                    W_sens[k][i] -= lr_t * (mWs[k][i] / c1) / (math.sqrt(vWs[k][i] / c2) + 1e-8)
            g = max(-2.0, min(2.0, gbs3))
            mbs3 = b1 * mbs3 + (1 - b1) * g
            vbs3 = b2 * vbs3 + (1 - b2) * g * g
            b_s3 -= lr_t * (mbs3 / c1) / (math.sqrt(vbs3 / c2) + 1e-8)

        # ---- Rigorous Held-Out & Coordinate-Invariant Diagnostics ----
        eval_rng = random.Random(9000 + seed)

        def eval_mixed(horizon: int, n_ep: int = 25):
            tp = fp = tn = fn = 0
            sens_se = [0.0, 0.0, 0.0]
            sens_sign_ok = [0, 0, 0]
            sens_n = [0, 0, 0]
            # Coordinate-invariant perturbation test: run SAME u-sequence with +x vs -x!
            logit_diffs = []
            logit_margins = []
            for _ in range(n_ep):
                z_pos = list(z0)
                z_neg = list(z0)
                s_gt = 0
                xs = []
                for t in range(horizon):
                    u = eval_rng.randint(0, 2)
                    x = 1.0 if eval_rng.randint(0, 1) == 1 else -1.0
                    xs.append(x)
                    s_gt = cayley_s3[u][s_gt]
                    Au = As[u]
                    z_pos = [sum(Au[i][j] * z_pos[j] for j in range(dim)) + b_in[i] * x for i in range(dim)]
                    z_neg = [sum(Au[i][j] * z_neg[j] for j in range(dim)) - b_in[i] * x for i in range(dim)]
                    l_pos = dot(w_s3, z_pos) + b_s3
                    l_neg = dot(w_s3, z_neg) + b_s3
                    logit_diffs.append(abs(l_pos - l_neg))
                    logit_margins.append(abs(l_pos))
                    y_hat = 1 if l_pos >= 0.0 else 0
                    y_true = 1 if s_gt == 0 else 0
                    if y_true == 1:
                        if y_hat == 1: tp += 1
                        else: fn += 1
                    else:
                        if y_hat == 0: tn += 1
                        else: fp += 1
                    for k in range(3):
                        if t >= k + 1:
                            pred = dot(W_sens[k], z_pos)
                            tgt = xs[t - (k + 1)]
                            sens_se[k] += (pred - tgt) ** 2
                            if (1.0 if pred >= 0.0 else -1.0) == tgt:
                                sens_sign_ok[k] += 1
                            sens_n[k] += 1
            tpr = tp / max(1, tp + fn)
            tnr = tn / max(1, tn + fp)
            bal = 0.5 * (tpr + tnr)
            raw = (tp + tn) / max(1, tp + tn + fp + fn)
            mse = [sens_se[k] / sens_n[k] for k in range(3)]
            s_acc = [sens_sign_ok[k] / sens_n[k] for k in range(3)]
            mean_dlogit = sum(logit_diffs) / len(logit_diffs)
            max_dlogit = max(logit_diffs)
            mean_margin = sum(logit_margins) / len(logit_margins)
            return raw, bal, tpr, tnr, mse, s_acc, mean_dlogit, max_dlogit, mean_margin

        r50 = eval_mixed(50)
        r200 = eval_mixed(200)

        # Impulse-response tail beyond the 3-step window (inject x_0 = +1, then x_t = 0 for t >= 1, subtract zero-input baseline!)
        ir_lags = [1, 2, 3, 4, 5, 6, 8]
        ir_abs = {lag: 0.0 for lag in ir_lags}
        n_ir = 40
        for _ in range(n_ir):
            us_ir = [eval_rng.randint(0, 2) for _ in range(9)]
            z_imp = list(b_in)  # pure linear impulse delta_z_0 = b_in * 1
            for lag in range(1, 9):
                z_imp = mat_vec(As[us_ir[lag]], z_imp)
                if lag in ir_abs:
                    # Peak readout response across the 3 sensory heads (for lag<=3, check matching head; for lag>=4, max over all 3 heads!)
                    if lag <= 3:
                        ir_abs[lag] += abs(dot(W_sens[lag - 1], z_imp)) / n_ir
                    else:
                        ir_abs[lag] += max(abs(dot(W_sens[k], z_imp)) for k in range(3)) / n_ir

        # Orbit-restricted S_3 group relation residuals on the 6 group-orbit states (x=0):
        # Orbit states starting from z0 (with zero sensory input)
        orbit = [
            z0,
            mat_vec(As[1], z0),
            mat_vec(As[1], mat_vec(As[1], z0)),
            mat_vec(As[2], z0),
            mat_vec(As[1], mat_vec(As[2], z0)),
            mat_vec(As[2], mat_vec(As[1], z0)),
        ]
        AI, AR, AF = As[0], As[1], As[2]
        def rel_res(M_lhs, M_rhs):
            errs = []
            for v in orbit:
                lv = mat_vec(M_lhs, v)
                rv = mat_vec(M_rhs, v)
                errs.append(norm2(vec_sub(lv, rv)) / (norm2(v) + 1e-12))
            return sum(errs) / len(errs)

        I7 = [[1.0 if i == j else 0.0 for j in range(dim)] for i in range(dim)]
        AR2 = mat_mul(AR, AR)
        AR3 = mat_mul(AR2, AR)
        AF2 = mat_mul(AF, AF)
        FRF = mat_mul(AF, mat_mul(AR, AF))
        res_I = rel_res(AI, I7)
        res_R3 = rel_res(AR3, I7)
        res_F2 = rel_res(AF2, I7)
        res_FRF = rel_res(FRF, AR2)

        # Dual projection leakage (coordinate-dependent, reported alongside coordinate-invariant logit perturbation)
        s3_dual = [w_s3, mat_T_vec(AR, w_s3), mat_T_vec(AF, w_s3), mat_T_vec(AR2, w_s3)]
        Q_s3 = orthonormal_basis(s3_dual)
        b_u = [x / (norm2(b_in) + 1e-12) for x in b_in]
        leak_proj = math.sqrt(sum(dot(b_u, q) ** 2 for q in Q_s3))

        seed_results.append({
            "seed": seed, "r50": r50, "r200": r200, "ir": ir_abs,
            "res": (res_I, res_R3, res_F2, res_FRF), "leak_proj": leak_proj,
            "specs": (fmt_spec(AI), fmt_spec(AR), fmt_spec(AF)),
        })

        print(f"  Seed {seed}: T=50 S3_bal={100*r50[1]:5.1f}% (TPR={100*r50[2]:5.1f}%,TNR={100*r50[3]:5.1f}%) | "
              f"T=200 S3_bal={100*r200[1]:5.1f}% | Sens MSE(d1..3)={[round(x,4) for x in r50[4]]} | "
              f"|dLogit|/Margin={r50[6]/max(1e-9,r50[8]):.4f} (max={r50[7]:.3f})")
        print(f"             S3 orbit residuals: I={res_I:.3f}, R^3=I:{res_R3:.3f}, F^2=I:{res_F2:.3f}, FRF=R^2:{res_FRF:.3f} | "
              f"IR(d1..3)={[round(ir_abs[k],2) for k in (1,2,3)]} -> tail(d4,5,6,8)={[round(ir_abs[k],3) for k in (4,5,6,8)]}")

    # Aggregate 5-seed summary + full 3-generator spectra of best seed
    m_b50, s_b50 = mean_std([100 * x["r50"][1] for x in seed_results])
    m_b200, s_b200 = mean_std([100 * x["r200"][1] for x in seed_results])
    m_mse = [mean_std([x["r50"][4][k] for x in seed_results])[0] for k in range(3)]
    m_dl, s_dl = mean_std([x["r50"][6] / max(1e-9, x["r50"][8]) for x in seed_results])
    m_tail4 = mean_std([x["ir"][4] for x in seed_results])[0]
    m_tail6 = mean_std([x["ir"][6] for x in seed_results])[0]
    m_res = [mean_std([x["res"][k] for x in seed_results])[0] for k in range(4)]

    best_s = max(seed_results, key=lambda x: x["r200"][1])
    print(f"\n  [5-Seed Summary]")
    print(f"    * S_3 Balanced Acc: T=50: {m_b50:.1f}% +/- {s_b50:.1f}% | T=200: {m_b200:.1f}% +/- {s_b200:.1f}%")
    print(f"    * Sensory MSE (d=1,2,3): {[round(x, 4) for x in m_mse]} | Impulse tail: d=4:{m_tail4:.4f}, d=6:{m_tail6:.4f}")
    print(f"    * Coordinate-invariant sensory->S_3 leakage (mean |dLogit| / mean |Logit|): {m_dl:.4f} +/- {s_dl:.4f}")
    print(f"    * Mean S_3 orbit residuals: ||A_I-I||={m_res[0]:.3f}, ||A_R^3-I||={m_res[1]:.3f}, ||A_F^2-I||={m_res[2]:.3f}, ||FRF-R^2||={m_res[3]:.3f}")
    print(f"    * Best seed ({best_s['seed']}) FULL 3-generator spectra (shared 7x7 substrate):")
    print(f"        A_I: {best_s['specs'][0]}")
    print(f"        A_R: {best_s['specs'][1]}")
    print(f"        A_F: {best_s['specs'][2]}\n")


# =============================================================================
# MODULE 2: Dyck-1 / Integer Counter (Z, +) — All Seeds, Planted Control & Depth Sweep
# =============================================================================
def run_module_2():
    print("=" * 98)
    print("MODULE 2: Infinite-State Counter / Dyck-1 — All 5 Seeds, Planted-Shear Control & Deeper Training")
    print("=" * 98)

    def sample_dyck1(rng: random.Random, seq_len: int, max_d: int):
        us, ys = [], []
        depth = 0
        for _ in range(seq_len):
            if depth == 0:
                u = 0
            elif depth >= max_d:
                u = 1
            else:
                u = 0 if rng.random() < 0.5 else 1
            depth += 1 if u == 0 else -1
            us.append(u)
            ys.append(1.0 if depth == 0 else 0.0)
        return us, ys

    def train_dyck1(mode: str, seed: int, max_d: int = 4, seq_len: int = 16, n_epochs: int = 2400):
        rng = random.Random(seed)
        if mode.startswith("planted_shear"):
            # Planted positive control: initialize right near exact unipotent shear J_1 + tiny noise 0.02!
            # z_0 = [0.0, 1.0], A+ = [[1, 1], [0, 1]], A- = [[1, -1], [0, 1]] => z_t = [depth_t, 1]
            # Exact linear readout for depth >= 0: w = [-3.0, 0.0], bias = +1.5 => +1.5 at d=0, <= -1.5 at d>=1!
            As = [
                [[1.0 + rng.gauss(0, 0.02), 1.0 + rng.gauss(0, 0.02)], [rng.gauss(0, 0.02), 1.0 + rng.gauss(0, 0.02)]],
                [[1.0 + rng.gauss(0, 0.02), -1.0 + rng.gauss(0, 0.02)], [rng.gauss(0, 0.02), 1.0 + rng.gauss(0, 0.02)]],
            ]
            z0 = [0.0, 1.0]
            w = [-3.0 + rng.gauss(0, 0.05), rng.gauss(0, 0.05)]
            bias = 1.5
        else:
            As = [[[(0.9 if i == j else 0.0) + rng.gauss(0.0, 0.25) for j in range(2)] for i in range(2)] for _ in range(2)]
            z0 = [1.0, 0.0]
            w = [rng.gauss(0.0, 0.8), rng.gauss(0.0, 0.8)]
            bias = 0.0

        mA = [[[0.0, 0.0], [0.0, 0.0]] for _ in range(2)]
        vA = [[[0.0, 0.0], [0.0, 0.0]] for _ in range(2)]
        mw, vw = [0.0, 0.0], [0.0, 0.0]
        mb, vb = 0.0, 0.0

        use_sphere = (mode == "sphere_norm")
        reg_energy = 0.008 if mode in ("unnorm_energy_reg", "unnorm_inv_energy", "planted_shear_energy", "unnorm_energy_deep") else 0.0
        reg_inv = 0.05 if mode == "unnorm_inv_energy" else 0.0
        lr = 0.025 if not mode.startswith("planted_shear") else 0.01

        for step in range(1, n_epochs + 1):
            gA = [[[0.0, 0.0], [0.0, 0.0]] for _ in range(2)]
            gw, gb = [0.0, 0.0], 0.0
            for _ in range(4):
                us, ys = sample_dyck1(rng, seq_len=seq_len, max_d=max_d)
                zs = [list(z0)]
                norms = []
                ps = []
                for t in range(seq_len):
                    Au = As[us[t]]
                    zp = zs[-1]
                    r0 = Au[0][0] * zp[0] + Au[0][1] * zp[1]
                    r1 = Au[1][0] * zp[0] + Au[1][1] * zp[1]
                    if use_sphere:
                        nr = math.sqrt(r0 * r0 + r1 * r1) + 1e-8
                        norms.append(nr)
                        zn = [r0 / nr, r1 / nr]
                    else:
                        norms.append(1.0)
                        zn = [max(-1e4, min(1e4, r0)), max(-1e4, min(1e4, r1))]
                    zs.append(zn)
                    ps.append(sigmoid(w[0] * zn[0] + w[1] * zn[1] + bias))

                dz_next = [0.0, 0.0]
                for t in range(seq_len - 1, -1, -1):
                    zt = zs[t + 1]
                    zp = zs[t]
                    wt = 2.0 if ys[t] > 0.5 else 1.0
                    err = wt * (ps[t] - ys[t]) / (4 * seq_len)
                    gw[0] += err * zt[0]
                    gw[1] += err * zt[1]
                    gb += err
                    dz = [
                        dz_next[0] + err * w[0] + 2.0 * reg_energy * zt[0] / (4 * seq_len),
                        dz_next[1] + err * w[1] + 2.0 * reg_energy * zt[1] / (4 * seq_len),
                    ]
                    if use_sphere:
                        nr = norms[t]
                        dt_p = dz[0] * zt[0] + dz[1] * zt[1]
                        dr = [(dz[0] - dt_p * zt[0]) / nr, (dz[1] - dt_p * zt[1]) / nr]
                    else:
                        dr = dz
                    u = us[t]
                    Au = As[u]
                    gA[u][0][0] += dr[0] * zp[0]
                    gA[u][0][1] += dr[0] * zp[1]
                    gA[u][1][0] += dr[1] * zp[0]
                    gA[u][1][1] += dr[1] * zp[1]
                    dz_next = [
                        Au[0][0] * dr[0] + Au[1][0] * dr[1],
                        Au[0][1] * dr[0] + Au[1][1] * dr[1],
                    ]

            if reg_inv > 0.0:
                Ap, Am = As[0], As[1]
                P = mat_mul(Ap, Am)
                E = [[P[0][0] - 1.0, P[0][1]], [P[1][0], P[1][1] - 1.0]]
                for i in range(2):
                    for j in range(2):
                        gA[0][i][j] += 2.0 * reg_inv * (E[i][0] * Am[j][0] + E[i][1] * Am[j][1])
                        gA[1][i][j] += 2.0 * reg_inv * (Ap[0][i] * E[0][j] + Ap[1][i] * E[1][j])

            lr_t = lr * (0.05 + 0.95 * 0.5 * (1.0 + math.cos(math.pi * step / n_epochs)))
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
                mw[i] = 0.9 * mw[i] + 0.1 * g
                vw[i] = 0.999 * vw[i] + 0.001 * g * g
                w[i] -= lr_t * (mw[i] / c1) / (math.sqrt(vw[i] / c2) + 1e-8)
            g = max(-2.0, min(2.0, gb))
            mb = 0.9 * mb + 0.1 * g
            vb = 0.999 * vb + 0.001 * g * g
            bias -= lr_t * (mb / c1) / (math.sqrt(vb / c2) + 1e-8)

        # Test suite: (a) train-dist fit, (b) symmetric push^D pop^D, (c) interleaved nested, (d) nonzero ending, (e) premature pop
        def eval_seq(us: list[int], ys_true: list[int]) -> bool:
            z = list(z0)
            for u, yt in zip(us, ys_true):
                Au = As[u]
                r0 = Au[0][0] * z[0] + Au[0][1] * z[1]
                r1 = Au[1][0] * z[0] + Au[1][1] * z[1]
                if use_sphere:
                    nr = math.sqrt(r0 * r0 + r1 * r1) + 1e-8
                    z = [r0 / nr, r1 / nr]
                else:
                    z = [max(-1e9, min(1e9, r0)), max(-1e9, min(1e9, r1))]
                yh = 1 if (w[0] * z[0] + w[1] * z[1] + bias) >= 0.0 else 0
                if yh != yt:
                    return False
            return True

        # (a) Train-distribution exact sequence pass rate (40 random shallow sequences)
        erng = random.Random(777)
        train_ok = 0
        for _ in range(40):
            us, ys = sample_dyck1(erng, seq_len=seq_len, max_d=max_d)
            if eval_seq(us, [int(y) for y in ys]):
                train_ok += 1

        # (b) Symmetric excursions D in {4, 10, 20, 35}
        sym_res = {}
        for D in [4, 10, 20, 35]:
            us = [0] * D + [1] * D
            ys = [0] * (2 * D - 1) + [1]
            sym_res[D] = eval_seq(us, ys)

        # (c) Interleaved OOD excursion reaching depth 12: push^6, pop^3, push^9, pop^6, push^4, pop^10 (zero ONLY at very end!)
        us_int = [0]*6 + [1]*3 + [0]*9 + [1]*6 + [0]*4 + [1]*10
        ys_int = []
        d_cur = 0
        for u in us_int:
            d_cur += 1 if u == 0 else -1
            ys_int.append(1 if d_cur == 0 else 0)
        interleaved_ok = eval_seq(us_int, ys_int)

        # (d) Nonzero ending OOD (depth 15 -> 5, never returns to 0)
        us_nz = [0]*15 + [1]*10
        nz_ok = eval_seq(us_nz, [0]*25)

        # (e) Premature pop test: '())(' = [0, 1, 1, 0] -> net count hits 0 at step 4 (valid Z-counter, INVALID Dyck-1!)
        # Check whether model predicts 1 at step 4 (meaning it behaves as a signed Z-counter, not a prefix-clamped Dyck-1!)
        z_pp = list(z0)
        pp_preds = []
        for u in [0, 1, 1, 0]:
            Au = As[u]
            r0 = Au[0][0] * z_pp[0] + Au[0][1] * z_pp[1]
            r1 = Au[1][0] * z_pp[0] + Au[1][1] * z_pp[1]
            if use_sphere:
                nr = math.sqrt(r0 * r0 + r1 * r1) + 1e-8
                z_pp = [r0 / nr, r1 / nr]
            else:
                z_pp = [r0, r1]
            pp_preds.append(1 if (w[0] * z_pp[0] + w[1] * z_pp[1] + bias) >= 0.0 else 0)

        Ap, Am = As[0], As[1]
        eigs_p = real_matrix_eigenvalues(Ap)
        tr_p = Ap[0][0] + Ap[1][1]
        det_p = Ap[0][0] * Ap[1][1] - Ap[0][1] * Ap[1][0]
        prod = mat_mul(Ap, Am)
        inv_err = math.sqrt((prod[0][0] - 1.0) ** 2 + prod[0][1] ** 2 + prod[1][0] ** 2 + (prod[1][1] - 1.0) ** 2)
        return {
            "seed": seed, "train_ok": train_ok / 40.0, "sym": sym_res,
            "interleaved": interleaved_ok, "nonzero_end": nz_ok, "pp_preds": pp_preds,
            "tr": tr_p, "det": det_p, "inv_err": inv_err, "eigs": eigs_p,
        }

    configs = [
        ("sphere_norm",          "L2 Sphere-Norm (max_d=4)",        4, 16),
        ("unnorm_free",          "Unnorm Free (max_d=4)",           4, 16),
        ("unnorm_energy_reg",    "Unnorm + Energy (max_d=4)",       4, 16),
        ("unnorm_inv_energy",    "Unnorm + Energy + Inv (max_d=4)", 4, 16),
        ("planted_shear_free",   "Planted Shear + Free (max_d=4)",  4, 16),
        ("planted_shear_energy", "Planted Shear + Energy(max_d=4)", 4, 16),
        ("unnorm_energy_deep",   "Unnorm + Energy (DEEP max_d=10)", 10, 32),
    ]

    for mode, label, md, sl in configs:
        runs = [train_dyck1(mode, 2210 + k, max_d=md, seq_len=sl) for k in range(5)]
        pc = {D: sum(1 for r in runs if r["sym"][D]) for D in [4, 10, 20, 35]}
        int_c = sum(1 for r in runs if r["interleaved"])
        nz_c = sum(1 for r in runs if r["nonzero_end"])
        print(f"\n  [{label}]  Pass(5 seeds): D4={pc[4]}/5 D10={pc[10]}/5 D20={pc[20]}/5 D35={pc[35]}/5 | Interleaved={int_c}/5 | NonZeroEnd={nz_c}/5")
        for r in runs:
            es = ", ".join(f"{z.real:.2f}{z.imag:+.2f}i" if abs(z.imag) > 1e-2 else f"{z.real:.2f}" for z in r["eigs"])
            p_str = "".join("1" if r["sym"][D] else "." for D in [4, 10, 20, 35])
            print(f"    s={r['seed']}: tr_fit={100*r['train_ok']:5.1f}% sym[4,10,20,35]={p_str} int={int(r['interleaved'])} nz={int(r['nonzero_end'])} "
                  f"pp(0110)={r['pp_preds']} | tr={r['tr']:5.2f} det={r['det']:5.2f} ||A+A--I||={r['inv_err']:.3f} eigs=[{es}]")
    print()


# =============================================================================
# MODULE 3: Noise-Only vs. Cap-Only Failure Modes — Dyck-1 vs. Dyck-2 (Sanov F_2)
# =============================================================================
def run_module_3():
    print("=" * 98)
    print("MODULE 3: Decoupled Noise-Only vs. Cap-Only Failure Modes + Matched Margins & Mismatch Rejection")
    print("=" * 98)
    rng = random.Random(2203)
    depths = [4, 8, 12, 20, 35]
    n_trials = 300
    sig_step = 1e-3
    R_cap = 1e4

    # Optimal 1-step separation half-margins (half the Euclidean distance from depth-0 to nearest depth-1 state!):
    #   - Dyck-1 Unipotent Shear: z0=[0,1], depth-1=[1,1] -> d_min = 1.0 -> tau = 0.500
    #   - Dyck-1 Hyperbolic (r=1.45): z0=[1,1], nearest depth-1 is [1/1.45,1]=[0.690,1] -> d_min = 0.310 -> tau = 0.155
    #   - Dyck-2 Sanov F_2: z0=[1,1], nearest depth-1 states [3,1],[1,3] -> d_min = 2.0 -> tau = 1.000
    # For EVERY encoding, we test BOTH:
    #   (i)  Valid balanced LIFO excursion (must accept!)
    #   (ii) Invalid 1-mismatch excursion:
    #        - Dyck-1: push^D then pop^{D-1} (ends at depth 1, must reject!)
    #        - Dyck-2: push random D-bracket string, then pop with the LAST pop mismatched (flip bottom bracket, must reject!)
    # Reported accuracy = 0.5 * (valid_accept_rate + invalid_reject_rate) = balanced accuracy!

    def eval_regime(noise_sig: float, cap: float | None):
        sh_bal, hy_bal, d2_bal = {}, {}, {}
        hy_peak, d2_peak = {}, {}
        for D in depths:
            sh_tp = sh_tn = 0
            hy_tp = hy_tn = 0
            d2_tp = d2_tn = 0
            max_hy = 0.0
            max_d2 = 0.0
            for _ in range(n_trials):
                # --- (1) Dyck-1 Unipotent Shear (tau = 0.500) ---
                for is_valid in (True, False):
                    z = [0.0, 1.0]
                    capped = False
                    for _ in range(D):
                        z = [z[0] + z[1] + rng.gauss(0, noise_sig), z[1] + rng.gauss(0, noise_sig)]
                        if cap is not None and norm2(z) > cap:
                            capped = True
                    n_pop = D if is_valid else (D - 1)
                    for _ in range(n_pop):
                        z = [z[0] - z[1] + rng.gauss(0, noise_sig), z[1] + rng.gauss(0, noise_sig)]
                        if cap is not None and norm2(z) > cap:
                            capped = True
                    pred_accept = (not capped) and (abs(z[0]) < 0.500)
                    if is_valid and pred_accept: sh_tp += 1
                    if (not is_valid) and (not pred_accept): sh_tn += 1

                # --- (2) Dyck-1 Hyperbolic r=1.45 (tau = 0.155) ---
                for is_valid in (True, False):
                    z = [1.0, 1.0]
                    capped = False
                    for _ in range(D):
                        z = [1.45 * z[0] + rng.gauss(0, noise_sig), z[1] + rng.gauss(0, noise_sig)]
                        r = norm2(z)
                        if r > max_hy: max_hy = r
                        if cap is not None and r > cap:
                            capped = True
                    n_pop = D if is_valid else (D - 1)
                    for _ in range(n_pop):
                        z = [(z[0] / 1.45) + rng.gauss(0, noise_sig), z[1] + rng.gauss(0, noise_sig)]
                        if cap is not None and norm2(z) > cap:
                            capped = True
                    pred_accept = (not capped) and (abs(z[0] - 1.0) < 0.155)
                    if is_valid and pred_accept: hy_tp += 1
                    if (not is_valid) and (not pred_accept): hy_tn += 1

                # --- (3) Dyck-2 Sanov F_2 (tau = 1.000) ---
                seq = [rng.randint(0, 1) for _ in range(D)]
                for is_valid in (True, False):
                    z = [1.0, 1.0]
                    capped = False
                    for b in seq:
                        if b == 0:
                            z = [z[0] + 2.0 * z[1] + rng.gauss(0, noise_sig), z[1] + rng.gauss(0, noise_sig)]
                        else:
                            z = [z[0] + rng.gauss(0, noise_sig), 2.0 * z[0] + z[1] + rng.gauss(0, noise_sig)]
                        r = norm2(z)
                        if r > max_d2: max_d2 = r
                        if cap is not None and r > cap:
                            capped = True
                    pop_seq = list(reversed(seq))
                    if not is_valid:
                        pop_seq[-1] = 1 - pop_seq[-1]  # flip bottom-most closing bracket!
                    for b in pop_seq:
                        if b == 0:
                            z = [z[0] - 2.0 * z[1] + rng.gauss(0, noise_sig), z[1] + rng.gauss(0, noise_sig)]
                        else:
                            z = [z[0] + rng.gauss(0, noise_sig), -2.0 * z[0] + z[1] + rng.gauss(0, noise_sig)]
                        if cap is not None and norm2(z) > cap:
                            capped = True
                    err = math.sqrt((z[0] - 1.0) ** 2 + (z[1] - 1.0) ** 2)
                    pred_accept = (not capped) and (err < 1.000)
                    if is_valid and pred_accept: d2_tp += 1
                    if (not is_valid) and (not pred_accept): d2_tn += 1

            sh_bal[D] = 50.0 * (sh_tp + sh_tn) / n_trials
            hy_bal[D] = 50.0 * (hy_tp + hy_tn) / n_trials
            d2_bal[D] = 50.0 * (d2_tp + d2_tn) / n_trials
            hy_peak[D] = max_hy
            d2_peak[D] = max_d2
        return sh_bal, hy_bal, d2_bal, hy_peak, d2_peak

    fmt = lambda dct: " | ".join(f"D={D:2d}:{dct[D]:5.1f}%" for D in depths)

    sh_n, hy_n, d2_n, hyp_pk, d2_pk = eval_regime(noise_sig=sig_step, cap=None)
    print(f"[3A] PURE NOISE-ONLY (sig={sig_step}, R_cap=INF — Balanced Acc: 50% Valid LIFO + 50% 1-Mismatch Reject):")
    print(f"     * Dyck-1 Unipotent Shear (tau=0.500):     {fmt(sh_n)}")
    print(f"     * Dyck-1 Hyperbolic 1.45^n (tau=0.155):   {fmt(hy_n)}  (contractive pop keeps noise bounded!)")
    print(f"     * Dyck-2 Sanov F_2 (tau=1.000):           {fmt(d2_n)}  (SL(2,Z) inverse amplifies noise exponentially!)")

    sh_c, hy_c, d2_c, _, _ = eval_regime(noise_sig=0.0, cap=R_cap)
    print(f"\n[3B] PURE CAP-ONLY (sig=0.0, R_cap={R_cap:.0e} — Balanced Acc: 50% Valid + 50% 1-Mismatch):")
    print(f"     * Dyck-1 Unipotent Shear (O(n) norm):     {fmt(sh_c)}")
    print(f"     * Dyck-1 Hyperbolic 1.45^n (cap hit D>26):{fmt(hy_c)}  (peak ||z||@D35 = {hyp_pk[35]:.2e})")
    print(f"     * Dyck-2 Sanov F_2 (cap hit D>=12):       {fmt(d2_c)}  (peak ||z||@D35 = {d2_pk[35]:.2e})")

    print("\n[3C] Independent Geometric Lower Bound (Deterministic Worst-Case Packing):")
    print("     * If 2^D distinct depth-D Dyck-2 stacks in fixed R^d must each tolerate every radius-sig")
    print("       perturbation (disjoint open balls B(z_w, sig) centered inside B(0, R)), then balls lie in")
    print("       B(0, R + sig), forcing volume ratio ((R+sig)/sig)^d >= 2^D  ==>  R >= sig * (2^{D/d} - 1).")
    print("     * Note: Sanov F_2 collapse above illustrates one linear SL(2,Z) encoding; the volume bound")
    print("       applies to ANY fixed-R^d encoding satisfying uniform worst-case sig-ball separation.\n")


if __name__ == "__main__":
    run_module_1()
    run_module_2()
    run_module_3()
