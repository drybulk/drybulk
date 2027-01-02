#!/usr/bin/env python3
"""Study 57: When Relations Reshape the Questions They Invent —
Experience-Born Question Languages Without Named States, Contradiction-Triggered
Hypothesis Birth/Activation, and the Value-Cost Boundaries of Sustaining Questions.

Pure Python 3.12 standard library only. Zero `assert` statements (all runtime
invariants enforced via `check()` so normal and `-O` executions match).
Strict DEV (seed_offset=0) vs ONE-SHOT FROZEN HELD-OUT (--held-out -> 570000).
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import itertools
import json
import math
import random
import sys
import time
from dataclasses import dataclass
from fractions import Fraction
from typing import Any, Dict, List, Optional, Sequence, Set, Tuple

# ---------------------------------------------------------------------------
# Constants & Exact Combinatorial Tables
# ---------------------------------------------------------------------------

HELD_OUT_OFFSET = 570000
N_SEEDS_MAIN = 30
N_SEEDS_NULL = 80  # 0/80 gives Wilson 95% upper bound 4.6% < 5%

# Module 2 / 3A defaults
M2_K = 4
M2_ETA = 0.08
M2_TAU = 0.08
M2_ALPHA = 0.05
M2_T1_BUDGET = 10000
M2_T2_CLEAN = 100
M2_T2_BRANCH = 160
M2_PERMS_K4: Tuple[Tuple[int, ...], ...] = tuple(itertools.permutations(range(M2_K)))
M2_N_PERMS_K4 = len(M2_PERMS_K4)  # 24

# Module 3B (d=3, K=3 dial-gate geometry from Study 56 §2.3)
D3 = 3
K3 = 3
N_CTX3 = D3 * D3  # 9
PERMS3: Tuple[Tuple[int, ...], ...] = tuple(itertools.permutations(range(D3)))
N_PERMS3 = len(PERMS3)  # 6
N_GATES3 = N_PERMS3 * N_PERMS3  # 36
M3B_R = 0.80
M3B_ETA = 0.08
M3B_TAU = 0.12

GATE_KEY_ALIGNED: Tuple[Tuple[int, ...], ...] = tuple(
    tuple(
        PERMS3[g // N_PERMS3][s] * D3 + PERMS3[g % N_PERMS3][m]
        for s in range(D3)
        for m in range(D3)
    )
    for g in range(N_GATES3)
)
GATE_KEY_SWAPPED: Tuple[Tuple[int, ...], ...] = tuple(
    tuple(
        PERMS3[g // N_PERMS3][m] * D3 + PERMS3[g % N_PERMS3][s]
        for s in range(D3)
        for m in range(D3)
    )
    for g in range(N_GATES3)
)
GATES_BY_CTX_KEY_ALIGNED: Tuple[Tuple[Tuple[int, ...], ...], ...] = tuple(
    tuple(
        tuple(g for g in range(N_GATES3) if GATE_KEY_ALIGNED[g][ctx] == key)
        for key in range(N_CTX3)
    )
    for ctx in range(N_CTX3)
)
GATES_BY_CTX_KEY_SWAPPED: Tuple[Tuple[Tuple[int, ...], ...], ...] = tuple(
    tuple(
        tuple(g for g in range(N_GATES3) if GATE_KEY_SWAPPED[g][ctx] == key)
        for key in range(N_CTX3)
    )
    for ctx in range(N_CTX3)
)
FACTORED_BIJECTIONS_3: Set[Tuple[int, ...]] = set(GATE_KEY_ALIGNED) | set(GATE_KEY_SWAPPED)


# ---------------------------------------------------------------------------
# General Utilities & Statistical Helpers (Hardened per Study 56 Audit 12)
# ---------------------------------------------------------------------------


def check(cond: bool, msg: str) -> None:
    """Always-on invariant guard (never stripped by python -O)."""
    if not cond:
        raise RuntimeError(f"CHECK FAILED: {msg}")


def derive_rng(seed_offset: int, tag: str, seed: int) -> random.Random:
    """Deterministic SHA-256 seeded RNG (independent of PYTHONHASHSEED)."""
    h = hashlib.sha256(f"study57|{seed_offset}|{tag}|{seed}".encode("utf-8")).digest()
    return random.Random(int.from_bytes(h[:8], "big"))


def h2(p: float) -> float:
    if p <= 0.0 or p >= 1.0:
        return 0.0
    return -(p * math.log2(p) + (1.0 - p) * math.log2(1.0 - p))


def hk(k_dim: int, eta: float) -> float:
    if eta <= 0.0:
        return 0.0
    if eta >= 1.0:
        return math.log2(k_dim - 1)
    return -(1.0 - eta) * math.log2(1.0 - eta) - eta * (math.log2(eta) - math.log2(k_dim - 1))


def ent_bits(probs: Sequence[float]) -> float:
    s = 0.0
    for p in probs:
        if p > 1e-300:
            s -= p * math.log2(p)
    return s


def argmax_order(vals: Sequence[float], order: Sequence[int]) -> int:
    best_c = order[0]
    best_v = vals[best_c]
    for c in order[1:]:
        if vals[c] > best_v + 1e-15:
            best_v = vals[c]
            best_c = c
    return best_c


def mean_se(xs: Sequence[float]) -> Tuple[float, float]:
    n = len(xs)
    if n == 0:
        return 0.0, 0.0
    mu = sum(xs) / n
    if n == 1:
        return mu, 0.0
    var = sum((x - mu) ** 2 for x in xs) / (n - 1)
    return mu, math.sqrt(var / n)


def fmt_paired_ci(
    a: Sequence[float],
    b: Sequence[float],
    unit: str = "",
    prec: int = 1,
    bounded_span: Optional[float] = None,
) -> str:
    """Format paired difference (a - b) with 95% CI; never emits a deceptive point interval."""
    check(len(a) == len(b) and len(a) > 0, "fmt_paired_ci length mismatch")
    diffs = [x - y for x, y in zip(a, b)]
    check(all(math.isfinite(d) for d in diffs), "Non-finite difference in fmt_paired_ci")
    n = len(diffs)
    if all(d == diffs[0] for d in diffs):
        if diffs[0] == 0.0:
            if bounded_span is not None:
                inv_n_hi = math.nextafter(1.0 / n, math.inf)
                p_lo = math.nextafter(0.05 ** inv_n_hi, 0.0)
                q95_hi = math.nextafter(1.0 - p_lo, 1.0)
                scale = 10 ** prec
                prod1_hi = math.nextafter(bounded_span * q95_hi, math.inf)
                raw_hi = math.nextafter(prod1_hi * scale, math.inf)
                bnd = math.ceil(raw_hi) / scale
                return f"{0.0:+.{prec}f}{unit} (0/{n} nonzero; cons95% [{-bnd:+.{prec}f},{+bnd:+.{prec}f}]{unit})"
            return f"{0.0:+.{prec}f}{unit} (0/{n} nonzero; zero-var agreement)"
        return f"{diffs[0]:+.{prec}f}{unit} (const {n}/{n} identical; zero-var descriptive)"
    mu, se = mean_se(diffs)
    half = 1.96 * se
    lo, hi = mu - half, mu + half
    lo_s, hi_s = f"{lo:+.{prec}f}", f"{hi:+.{prec}f}"
    if lo_s == hi_s or float(lo_s) == float(hi_s):
        if half > 0.0:
            return f"{mu:+.{prec}f}{unit} (nonconst; +/-{half:.2e}{unit}, width<1e-{prec})"
        return f"{mu:+.{prec}f}{unit} (nonconst; subnormal width<1e-{prec})"
    return f"{mu:+.{prec}f}{unit} [{lo_s},{hi_s}]"


def wilson_ci(k: int, n: int, z: float = 1.959963984540054) -> Tuple[float, float]:
    if n <= 0:
        return 0.0, 1.0
    p = k / n
    denom = 1.0 + z * z / n
    center = (p + z * z / (2.0 * n)) / denom
    half = (z * math.sqrt((p * (1.0 - p) + z * z / (4.0 * n)) / n)) / denom
    return max(0.0, center - half), min(1.0, center + half)


def fmt_wilson(k: int, n: int) -> str:
    lo, hi = wilson_ci(k, n)
    return f"{k}/{n}[{100.0 * lo:.1f},{100.0 * hi:.1f}]%"


def _rng_to_json(rng: random.Random) -> List[Any]:
    ver, internal, gauss_next = rng.getstate()
    return [ver, list(internal), gauss_next]


def _rng_from_json(obj: Sequence[Any]) -> random.Random:
    r = random.Random()
    r.setstate((int(obj[0]), tuple(int(x) for x in obj[1]), obj[2]))
    return r


def _max_abs_diff(xs: Sequence[float], ys: Sequence[float], label: str = "vec") -> float:
    check(len(xs) == len(ys), f"Length mismatch in _max_abs_diff({label}): {len(xs)} vs {len(ys)}")
    m = 0.0
    for idx, (a, b) in enumerate(zip(xs, ys)):
        check(math.isfinite(a) and math.isfinite(b), f"Non-finite in _max_abs_diff({label})[{idx}]")
        d = abs(a - b)
        if d > m:
            m = d
    return m


# ---------------------------------------------------------------------------
# Exact Distribution-Free Martingale & Composite-Null Changepoint E-Process
# ---------------------------------------------------------------------------


def log_laplace_martingale(m: int, k: int) -> float:
    """Exact log of Beta(1,1)/Laplace discordant-pair martingale M(m, k) = 2^m / ((m+1)*C(m,k))."""
    if m == 0:
        return 0.0
    return m * math.log(2.0) - math.log(m + 1) - (
        math.lgamma(m + 1) - math.lgamma(k + 1) - math.lgamma(m - k + 1)
    )


def log_avg_symbol_martingale(ms: Sequence[int], ks: Sequence[int]) -> float:
    """Exact log of uniform average (1/|Omega|) * sum_v M(m_v, k_v)."""
    n_sym = len(ms)
    lvs = [log_laplace_martingale(m, k) for m, k in zip(ms, ks)]
    mx = max(lvs)
    return mx + math.log(sum(math.exp(v - mx) for v in lvs) / n_sym)


def _log_bern_mle(n: int, k: int) -> float:
    if k <= 0 or k >= n:
        return 0.0
    p = k / n
    return k * math.log(p) + (n - k) * math.log(1.0 - p)


class CompositeChangepointAlarm:
    """Exact composite-null anytime-valid Bernoulli changepoint e-process:
        E_tilde_t = inf_{theta in [0,1]} Q(Y_{1:t}) / P_theta(Y_{1:t})
    where Q = 0.5 * Q_Jeffreys + 0.5 * Q_EMA is an exact probability measure over {0,1}^t.
    Guaranteed sup_{theta in [0,1]} P_theta(exists t >= 1: E_tilde_t >= A) <= 1/A.
    """

    def __init__(self, alpha_thr: float = 0.025) -> None:
        self.log_a = math.log(1.0 / alpha_thr)
        self.t = 0
        self.k_tot = 0
        self.log_q_jef = 0.0
        self.log_q_ema = 0.0
        self.ema = 0.5
        self.fired = False

    def reset_epoch(self, alpha_thr: float) -> None:
        self.log_a = math.log(1.0 / alpha_thr)
        self.t = 0
        self.k_tot = 0
        self.log_q_jef = 0.0
        self.log_q_ema = 0.0
        self.ema = 0.5
        self.fired = False

    def update(self, y: int) -> bool:
        check(y in (0, 1), f"Binary observation required, got {y}")
        p_jef = (self.k_tot + 0.5) / (self.t + 1.0)
        p_ema = min(0.98, max(0.02, self.ema))
        self.log_q_jef += math.log(p_jef if y == 1 else (1.0 - p_jef))
        self.log_q_ema += math.log(p_ema if y == 1 else (1.0 - p_ema))
        self.ema = 0.75 * self.ema + 0.25 * float(y)
        self.t += 1
        self.k_tot += y
        mm = max(self.log_q_jef, self.log_q_ema)
        log_q = mm + math.log(0.5 * math.exp(self.log_q_jef - mm) + 0.5 * math.exp(self.log_q_ema - mm))
        log_den = _log_bern_mle(self.t, self.k_tot)
        if log_q - log_den >= self.log_a:
            self.fired = True
        return self.fired

    def to_dict(self) -> Dict[str, Any]:
        return {
            "log_a": self.log_a,
            "t": self.t,
            "k_tot": self.k_tot,
            "log_q_jef": self.log_q_jef,
            "log_q_ema": self.log_q_ema,
            "ema": self.ema,
            "fired": self.fired,
        }

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> "CompositeChangepointAlarm":
        obj = cls()
        obj.log_a = float(d["log_a"])
        obj.t = int(d["t"])
        obj.k_tot = int(d["k_tot"])
        obj.log_q_jef = float(d["log_q_jef"])
        obj.log_q_ema = float(d["log_q_ema"])
        obj.ema = float(d["ema"])
        obj.fired = bool(d["fired"])
        return obj


# ---------------------------------------------------------------------------
# Module 1: Study 56 Errata & Exact Formal Verification (Theorems 57.1-57.3)
# ---------------------------------------------------------------------------


def _survival_fraction(actions: Sequence[int], word: Sequence[int], p: Fraction, r: Fraction) -> Fraction:
    L = len(word)
    masses = [Fraction(1)] + [Fraction(0)] * (L - 1)
    for a in actions:
        nxt = [Fraction(0)] * L
        for z, v in enumerate(masses):
            if z < L - 1 and a == word[z]:
                nxt[z + 1] += v * p
                nxt[0] += v * (1 - p)
            elif z == L - 1 and a == word[z]:
                nxt[0] += v * (1 - r)
            else:
                nxt[0] += v
        masses = nxt
    return sum(masses)


def _solve_kl_q(p: float, c: float) -> float:
    """Solve (q - p) / (q*(1-q)) = c  <=>  c*q^2 + (1-c)*q - p = 0 for q in (0,1)."""
    if abs(c) < 1e-15:
        return p
    a_coef = c
    b_coef = 1.0 - c
    c_coef = -p
    disc = b_coef * b_coef - 4.0 * a_coef * c_coef
    check(disc >= 0.0, "Negative discriminant in KKT solver")
    r1 = (-b_coef + math.sqrt(disc)) / (2.0 * a_coef)
    r2 = (-b_coef - math.sqrt(disc)) / (2.0 * a_coef)
    if 0.0 < r1 < 1.0:
        return r1
    check(0.0 < r2 < 1.0, "No root in (0,1)")
    return r2


def _bernoulli_kl_bits(p: float, q: float) -> float:
    return p * math.log2(p / q) + (1.0 - p) * math.log2((1.0 - p) / (1.0 - q))


def _exact_k_ary_survival_eig(k_dim: int, r: float, eta: float, rho: float) -> Tuple[float, float]:
    """Exact 1-tick Myopic I(M,Y_t;O_t) and Survival I(M,Y_{t+1};O_t) for READ/DECOY."""
    p_o = [0.0] * (k_dim + 1)
    p_my_o: Dict[Tuple[int, int, int], float] = {}
    p_my1_o: Dict[Tuple[int, int, int], float] = {}
    for m in (0, 1):
        for yt in range(k_dim):
            for o in range(k_dim + 1):
                if o == 0:
                    po = 1.0 - r
                elif m == 1:
                    po = r / k_dim
                else:
                    po = r * ((1.0 - eta) if (o - 1 == yt) else eta / (k_dim - 1))
                w = 0.5 * (1.0 / k_dim) * po
                p_o[o] += w
                p_my_o[(m, yt, o)] = p_my_o.get((m, yt, o), 0.0) + w
                for yn in range(k_dim):
                    tr = (1.0 - rho) * (1.0 if yn == yt else 0.0) + rho / k_dim
                    p_my1_o[(m, yn, o)] = p_my1_o.get((m, yn, o), 0.0) + w * tr
    h_prior = math.log2(2 * k_dim)
    h_my_cond = 0.0
    h_my1_cond = 0.0
    for o in range(k_dim + 1):
        if p_o[o] <= 0.0:
            continue
        c_my = [p_my_o[(m, y, o)] / p_o[o] for m in (0, 1) for y in range(k_dim)]
        c_my1 = [p_my1_o[(m, y, o)] / p_o[o] for m in (0, 1) for y in range(k_dim)]
        h_my_cond += p_o[o] * ent_bits(c_my)
        h_my1_cond += p_o[o] * ent_bits(c_my1)
    return h_prior - h_my_cond, h_prior - h_my1_cond


def run_module_1(seed_offset: int) -> None:
    print("=" * 78)
    print("MODULE 1: Study 56 Errata (A56-03/04), Gift III & Exact Theorems 57.1-57.3")
    print("=" * 78)

    # --- [1A] Study 56 Errata & Hallway Gift III Strengthened Bounds ---
    print("\n--- [1A] Study 56 Audit Carryovers (A56-03/04) & Gift III Exact Fractions ---")
    # A56-03: Harris/FKG overlapping suffix survival
    tests = strict = agg = 0
    for L in (2, 3):
        words = list(itertools.product(range(2), repeat=L))
        n_w = len(words)
        for p, r in ((Fraction(1), Fraction(1)), (Fraction(2, 3), Fraction(3, 4)), (Fraction(1, 3), Fraction(1, 2))):
            u = (p ** (L - 1)) * r
            q = 1 - u
            for T in range(9):
                m_cnt = max(0, T - L + 1)
                k_q, j_r = divmod(m_cnt, n_w)
                floor_s = (q ** k_q) * (1 - u * Fraction(j_r, n_w))
                for acts in itertools.product(range(2), repeat=T):
                    surv = Fraction(0)
                    for w in words:
                        c_occ = sum(1 for t in range(m_cnt) if acts[t : t + L] == w)
                        s_val = _survival_fraction(acts, w, p, r)
                        lb = q ** c_occ
                        check(s_val >= lb, "FKG survival inequality failed")
                        if s_val > lb:
                            strict += 1
                        tests += 1
                        surv += s_val
                    check(surv / n_w >= floor_s, "Aggregate survival floor failed")
                    agg += 1
    ex_s = _survival_fraction((0, 0, 0), (0, 0), Fraction(2, 3), Fraction(3, 4))
    ex_lb = (1 - Fraction(2, 3) * Fraction(3, 4)) ** 2
    check(tests == 18396 and strict == 4774 and agg == 3066, "A56-03 check counts mismatch")
    check(ex_s == Fraction(1, 3) and ex_lb == Fraction(1, 4), "AAA/AA witness mismatch")
    print(f"  A56-03 Harris/FKG overlap: word_checks={tests} (strict={strict}), agg={agg}, AAA/AA={ex_s}>{ex_lb}, PASS")

    # A56-04: Permutation posterior vs independent row; READ vs CLAMP_0 TV
    eta_f = Fraction(2, 25)
    ws_p = [(perm, (1 - eta_f) if perm[0] == 0 else eta_f / 3) for perm in itertools.permutations(range(4))]
    p_row1_0 = sum(wt for perm, wt in ws_p if perm[1] == 0) / sum(wt for _, wt in ws_p)
    check(p_row1_0 == Fraction(2, 75), "Permutation posterior mismatch")

    def _role_ch(y: int, r_f: Fraction = Fraction(9, 10), e_f: Fraction = Fraction(2, 25)) -> Tuple[Fraction, ...]:
        return (1 - r_f,) + tuple(r_f * ((1 - e_f) if o == y else e_f / 2) for o in range(3))

    def _tv_f(pa: Sequence[Fraction], pb: Sequence[Fraction]) -> Fraction:
        return sum(abs(x - y) for x, y in zip(pa, pb)) / 2

    tv_const = [_tv_f(_role_ch(0), _role_ch(0)) for _ in range(3)]
    tv_perm = [_tv_f(_role_ch(y), _role_ch(0)) for y in range(3)]
    check(all(v == 0 for v in tv_const) and tv_perm == [Fraction(0), Fraction(99, 125), Fraction(99, 125)], "A56-04 TV mismatch")
    print(f"  A56-04 Scope: perm P(row1=0)={p_row1_0} vs ind={Fraction(1,4)} | READ vs CLAMP_0 const TV=0, perm TV={[str(x) for x in tv_perm]}, PASS")

    # Gift III strengthened single-window bound & sparse watch
    r_g, alp_g, del_g = Fraction(4, 5), Fraction(1, 20), Fraction(1, 20)
    q_g = 1 - r_g
    old_j = math.log(1.0 / float(alp_g + del_g)) / (-math.log(float(q_g)))
    cond_j = float(1 - alp_g) * math.log(float((1 - alp_g) / del_g)) / (-math.log(float(q_g)))
    tgt = del_g / (1 - alp_g)
    m_opt = 0
    while q_g ** (m_opt + 1) > tgt:
        m_opt += 1
    w_opt = (q_g ** m_opt - tgt) / (q_g ** m_opt - q_g ** (m_opt + 1))
    int_opt = (1 - alp_g) * (m_opt + w_opt)
    d2_req = (1 - alp_g) * (q_g ** 2)
    check(int_opt == Fraction(73, 40) and d2_req == Fraction(19, 500), "Gift III exact optimum mismatch")
    # Quadratic watch exact expected calendar delay
    ek1 = q_g / r_g
    ek2 = q_g * (1 + q_g) / (r_g * r_g)
    q_delays = {}
    for t0 in (100, 1000, 10000):
        n0 = math.isqrt(t0)
        if n0 * n0 < t0:
            n0 += 1
        q_delays[t0] = Fraction(n0 * n0 - t0) + 2 * n0 * ek1 + ek2
    check(q_delays[100] == Fraction(43, 8) and q_delays[1000] == Fraction(323, 8) and q_delays[10000] == Fraction(403, 8), "Quadratic delay mismatch")
    print(f"  Gift III: oldJ={old_j:.6f}, condJ={cond_j:.6f}, intOpt={int_opt} ({float(int_opt):.3f}), D=2 req>={d2_req}; quad(100/1k/10k)={q_delays[100]}/{q_delays[1000]}/{q_delays[10000]}, PASS")

    # --- [1B] Theorem 57.1 Exact Checks ---
    print("\n--- [1B] Theorem 57.1: Pullback Closure, 3-vs-6 Lift, Exact 4-Outcome Martingale DP & Wrong-Home ---")
    # Pullback closure d=2,3,4,5,8
    def _step_lock(s: int, a: int, d: int) -> Tuple[int, int]:
        return (min(s + 1, d - 1), 0) if a == 0 else (0, 1 if s == d - 1 else 0)

    def _run_term(s: int, word: Tuple[int, ...], d: int) -> int:
        out = 0
        for a in word:
            s, out = _step_lock(s, a, d)
        return out

    pb_summary = []
    for d in (2, 3, 4, 5, 8):
        e_set: List[Tuple[int, ...]] = [(0,), (1,)]
        while True:
            part_b = sorted(tuple(sorted(g)) for g in _group_by_sig(d, e_set, _run_term))
            added = False
            for a, w in itertools.product((0, 1), tuple(e_set)):
                cand = (a,) + w
                if cand in e_set:
                    continue
                part_a = sorted(tuple(sorted(g)) for g in _group_by_sig(d, e_set + [cand], _run_term))
                if part_a != part_b:
                    e_set.append(cand)
                    added = True
                    break
            if not added:
                break
        final_p = _group_by_sig(d, e_set, _run_term)
        check(len(final_p) == d and max(len(w) for w in e_set) == d - 1, f"Pullback closure failed at d={d}")
        pb_summary.append(f"d={d}:|E|={len(e_set)},maxD={d-1}")
    print("  Thm 57.1(a) Pullback closure: " + " | ".join(pb_summary) + ", PASS")

    # 3-vs-6 duplicate-bit observational equivalence (4,840 pairs) & horizon-m inseparability
    def _resp36(hist: str, test: str, dup: bool) -> Tuple[str, ...]:
        z = 0
        bit = 0
        out = []
        for idx, ch in enumerate(hist + test):
            if ch == "a":
                z = min(z + 1, 2)
                o = "."
            elif ch == "x":
                o = "."
            else:
                o = str(1 if z == 2 else 0)
                z = 0
            if dup:
                bit ^= 1
            if idx >= len(hist):
                out.append(o)
        return tuple(out)

    all_h = ["".join(s) for n in range(5) for s in itertools.product("axr", repeat=n)]
    all_t = ["".join(s) for n in range(4) for s in itertools.product("axr", repeat=n)]
    n_eq = 0
    for h_s, t_s in itertools.product(all_h, all_t):
        check(_resp36(h_s, t_s, False) == _resp36(h_s, t_s, True), "3-vs-6 lift mismatch")
        n_eq += 1
    check(n_eq == 4840, "3-vs-6 pair count mismatch")
    # Horizon m inseparability (m=1,2,4,8)
    for m_h in (1, 2, 4, 8):
        for k_l in range(m_h + 1):
            for w_b in itertools.product((0, 1), repeat=k_l):
                if k_l == 0:
                    continue
                check(_run_term(0, w_b, m_h + 1) == _run_term(0, w_b, m_h + 2), f"Horizon {m_h} leaked")
        wit = (0,) * m_h + (1,)
        check(_run_term(0, wit, m_h + 1) == 1 and _run_term(0, wit, m_h + 2) == 0, "Horizon witness failed")
    eta_h = Fraction(2, 25)
    tv_h = abs((1 - eta_h) - eta_h)
    check(tv_h == 1 - 2 * eta_h == Fraction(21, 25), "Horizon noisy TV mismatch")
    print(f"  Thm 57.1(a) 3-vs-6 lift eq={n_eq} pairs (TV=0); horizon m=1,2,4,8 agree<=m & wit TV={tv_h}, PASS")

    # Exact 4-outcome (m, k) Fraction DP for Beta(1,1) discordant-pair martingale (T=15, A=40)
    def _m_exact(m_c: int, k_c: int) -> Fraction:
        return Fraction(1 << m_c, (m_c + 1) * math.comb(m_c, k_c))

    T_dp = 15
    A_dp = Fraction(40)
    dp_strs = []
    for p_null in (Fraction(1, 10), Fraction(1, 3), Fraction(1, 2)):
        p_same = p_null * p_null + (1 - p_null) * (1 - p_null)
        p_disc = p_null * (1 - p_null)  # prob of (1,0), equal to prob of (0,1)
        # Track active (not yet hit A) distribution over (m, k) AND stopped mass/expectation
        active: Dict[Tuple[int, int], Fraction] = {(0, 0): Fraction(1)}
        hit_prob = Fraction(0)
        e_stopped = Fraction(0)
        # Also track unstopped distribution for E[M_T]
        unstopped: Dict[Tuple[int, int], Fraction] = {(0, 0): Fraction(1)}
        for _step in range(T_dp):
            nxt_u: Dict[Tuple[int, int], Fraction] = {}
            for (mc, kc), pr in unstopped.items():
                nxt_u[(mc, kc)] = nxt_u.get((mc, kc), Fraction(0)) + pr * p_same
                nxt_u[(mc + 1, kc + 1)] = nxt_u.get((mc + 1, kc + 1), Fraction(0)) + pr * p_disc
                nxt_u[(mc + 1, kc)] = nxt_u.get((mc + 1, kc), Fraction(0)) + pr * p_disc
            unstopped = nxt_u

            nxt_a: Dict[Tuple[int, int], Fraction] = {}
            for (mc, kc), pr in active.items():
                for dm, dk, tr_p in ((0, 0, p_same), (1, 1, p_disc), (1, 0, p_disc)):
                    nm, nk = mc + dm, kc + dk
                    val = _m_exact(nm, nk)
                    if val >= A_dp:
                        hit_prob += pr * tr_p
                        e_stopped += pr * tr_p * val
                    else:
                        nxt_a[(nm, nk)] = nxt_a.get((nm, nk), Fraction(0)) + pr * tr_p
            active = nxt_a
        e_unstopped = sum(pr * _m_exact(mc, kc) for (mc, kc), pr in unstopped.items())
        e_stopped_tot = e_stopped + sum(pr * _m_exact(mc, kc) for (mc, kc), pr in active.items())
        check(e_unstopped == Fraction(1), f"E[M_T] != 1: {e_unstopped}")
        check(e_stopped_tot == Fraction(1), f"E[M_tau] != 1: {e_stopped_tot}")
        check(Fraction(0) < hit_prob <= Fraction(1) / A_dp, f"Non-vacuous Ville check failed: {hit_prob}")
        dp_strs.append(f"p={p_null}:P_hit={float(hit_prob):.6f}<=0.025")
    print(f"  Thm 57.1(b) Exact 4-outcome DP (T={T_dp}, A={A_dp}, E[M_T]=E[M_tau]=1): " + " | ".join(dp_strs) + ", PASS")

    # Opus P0-4 wrong-homing counterexample: S:z->0, R:emit z then z->1, N:no-op (N mistaken for home)
    # Routes r1=(S,), r2=() are equivalent from base z=0, yet after first R, N.S.R emits 0 while N.R emits 1 ALWAYS!
    rng_wh = derive_rng(seed_offset, "1B_wrong_home", 0)
    z_wh = 0
    # Warmup 1 step of R to move z->1 (now z!=0)
    z_wh = 1
    ms_wh = [0, 0]
    ks_wh = [0, 0]
    hit_wh = False
    for _i in range(25):
        if rng_wh.random() < 0.5:
            # r1 = S then R (preceded by bogus home N)
            z_wh = 0  # S
            o1 = z_wh; z_wh = 1  # R
            # r2 = () then R (preceded by bogus home N)
            o2 = z_wh; z_wh = 1  # R
        else:
            o2 = z_wh; z_wh = 1
            z_wh = 0
            o1 = z_wh; z_wh = 1
        for v in (0, 1):
            x, y = (1 if o1 == v else 0), (1 if o2 == v else 0)
            if x != y:
                ms_wh[v] += 1
                if x > y:
                    ks_wh[v] += 1
        if log_avg_symbol_martingale(ms_wh, ks_wh) >= math.log(40.0):
            hit_wh = True
            break
    check(hit_wh, "Wrong-homing counterexample should trigger false split")
    print(f"  Thm 57.1(c) Wrong-homing counterexample (N mistaken for home, coin-flipped): false_split={hit_wh} at m={ms_wh[0]}, PASS")

    # --- [1C] Theorems 57.2 & 57.3 Exact Checks ---
    print("\n--- [1C] Theorems 57.2 & 57.3: 2-State KL Bounds, Exact Bernstein Ville, §2.3 Witness & Doubling ---")
    # Exact 2-state stochastic reset-to-0 inequality q2 <= q0 + 2*q1 (valid non-sharp relaxation LB;
    # equality face forces q1=0) vs exact attained deterministic 2-state optimum q*=(1/3,1/3,2/3)
    rng_kl = derive_rng(seed_offset, "1C_2state_kl", 0)
    max_v_2st = -1e9
    for _ in range(10000):
        al, be = rng_kl.random(), rng_kl.random()
        p0, p1 = rng_kl.random(), rng_kl.random()
        x2 = al * (2.0 - al - be)
        q0, q1, q2 = p0, (1.0 - al) * p0 + al * p1, (1.0 - x2) * p0 + x2 * p1
        viol = q2 - (q0 + 2.0 * q1)
        if viol > max_v_2st:
            max_v_2st = viol
    check(max_v_2st <= 1e-15, f"2-state inequality violated: {max_v_2st}")

    # Direct transition/output verification over ALL 16 single-action deterministic 2-state reset-to-0 automata
    # (t0, t1, p0, p1) in {0,1}^4: proves q2 <= q0 + q1 (i.e. aar open => r or ar open; and if p=(0,1), aar => ar)
    def _sim_2st_det(t0: int, t1: int, p0: int, p1: int) -> Tuple[int, int, int]:
        z0 = 0
        z1 = t0
        z2 = t0 if z1 == 0 else t1
        em = (p0, p1)
        return (em[z0], em[z1], em[z2])

    for t0_d, t1_d, p0_d, p1_d in itertools.product((0, 1), repeat=4):
        q0_d, q1_d, q2_d = _sim_2st_det(t0_d, t1_d, p0_d, p1_d)
        check(q2_d <= q0_d + q1_d, f"Det 2-state violated q2<=q0+q1: {(t0_d,t1_d,p0_d,p1_d)} -> {(q0_d,q1_d,q2_d)}")
        if (p0_d, p1_d) == (0, 1):
            check(q2_d <= q1_d, "Open-at-1 deterministic 2-state violated q2<=q1")

    # Verify explicit deterministic 2-state realization of q* = (1/3, 1/3, 2/3) directly from transition/output tuples:
    det_witness_models = [(1, 1, 0, 1), (1, 0, 1, 0), (0, 0, 0, 0)]
    det_pts = [tuple(Fraction(v) for v in _sim_2st_det(*m)) for m in det_witness_models]
    check(det_pts == [(Fraction(0), Fraction(1), Fraction(1)), (Fraction(1), Fraction(0), Fraction(1)), (Fraction(0), Fraction(0), Fraction(0))], "Det witness simulation mismatch")
    q_star_det = tuple(sum(pt[i] for pt in det_pts) / 3 for i in range(3))
    check(q_star_det == (Fraction(1, 3), Fraction(1, 3), Fraction(2, 3)), f"Det mixture mismatch: {q_star_det}")

    eta_m = 0.08
    tp0, tp1, tp2 = eta_m, eta_m, 1.0 - eta_m
    lo, hi = 0.0, 50.0
    for _ in range(100):
        mid = 0.5 * (lo + hi)
        qs0, qs1, qs2 = _solve_kl_q(tp0, mid), _solve_kl_q(tp1, 2.0 * mid), _solve_kl_q(tp2, -mid)
        if qs2 > qs0 + 2.0 * qs1:
            lo = mid
        else:
            hi = mid
    kl_stoch_lb = (_bernoulli_kl_bits(tp0, qs0) + _bernoulli_kl_bits(tp1, qs1) + _bernoulli_kl_bits(tp2, qs2)) / 3.0
    kl_det_exact = (_bernoulli_kl_bits(tp0, 1.0 / 3.0) + _bernoulli_kl_bits(tp1, 1.0 / 3.0) + _bernoulli_kl_bits(tp2, 2.0 / 3.0)) / 3.0
    check(abs(qs2 - (qs0 + 2.0 * qs1)) < 1e-13 and kl_stoch_lb > 0.118 and kl_det_exact > 0.262, "KL floor mismatch")
    print(f"  Thm 57.2(a) 2-state fixed-weight KL (eta=0.08): all16_det=PASS, max_viol={max_v_2st:.2e}<=0 | stoch_relax_LB={kl_stoch_lb:.6f}b (non-sharp), det_exact={kl_det_exact:.6f}b at (1/3,1/3,2/3), PASS")

    # Exact Fraction normalization of composite-null Q over all 2^8 = 256 paths
    sum_q_exact = Fraction(0)
    for bits in itertools.product((0, 1), repeat=8):
        p_j = Fraction(1)
        p_e = Fraction(1)
        k_s = 0
        ema_f = Fraction(1, 2)
        for idx, b in enumerate(bits):
            pj = Fraction(2 * k_s + 1, 2 * (idx + 1))
            pe = min(Fraction(49, 50), max(Fraction(1, 50), ema_f))
            p_j *= pj if b == 1 else (1 - pj)
            p_e *= pe if b == 1 else (1 - pe)
            ema_f = (3 * ema_f + b) / 4
            k_s += b
        sum_q_exact += (p_j + p_e) / 2
    check(sum_q_exact == Fraction(1, 1), f"Composite Q sum != 1: {sum_q_exact}")

    # Exact Fraction non-vacuous Bernstein-basis supremum certificate over ALL theta in [0,1] at T=14, A=2
    T_cp = 14
    A_cp = Fraction(2, 1)
    mle_exact: Dict[Tuple[int, int], Fraction] = {}
    for tt in range(1, T_cp + 1):
        for kk in range(tt + 1):
            mle_exact[(tt, kk)] = Fraction(1) if (kk == 0 or kk == tt) else (Fraction(kk, tt) ** kk) * (Fraction(tt - kk, tt) ** (tt - kk))
    stopped_cp: Dict[Tuple[int, int], int] = {}

    def _dfs_cp(t_c: int, k_c: int, qj: Fraction, qe: Fraction, ema_c: Fraction) -> None:
        if t_c == T_cp:
            return
        pj = Fraction(2 * k_c + 1, 2 * t_c + 2)
        pe = min(Fraction(49, 50), max(Fraction(1, 50), ema_c))
        for yb in (0, 1):
            nj = qj * (pj if yb == 1 else (1 - pj))
            nqe = qe * (pe if yb == 1 else (1 - pe))
            nema = (3 * ema_c + yb) / 4
            nt, nk = t_c + 1, k_c + yb
            if (nj + nqe) / 2 >= A_cp * mle_exact[(nt, nk)]:
                stopped_cp[(nt, nk)] = stopped_cp.get((nt, nk), 0) + 1
            else:
                _dfs_cp(nt, nk, nj, nqe, nema)

    _dfs_cp(0, 0, Fraction(1), Fraction(1), Fraction(1, 2))
    # Elevate stopped prefixes to degree-T_cp exact rational Bernstein basis:
    # sup_{theta in [0,1]} F(theta) <= max_j bern[j], and F(0)=bern[0]=0, F(1)=bern[T_cp]=0
    bern = [Fraction(0) for _ in range(T_cp + 1)]
    for (tt, kk), cnt in stopped_cp.items():
        for r_idx in range(T_cp - tt + 1):
            j_idx = kk + r_idx
            bern[j_idx] += Fraction(cnt * math.comb(T_cp - tt, r_idx), math.comb(T_cp, j_idx))
    f_half_cp = sum(Fraction(cnt, 2 ** tt) for (tt, kk), cnt in stopped_cp.items())
    max_bern_cp = max(bern)
    n_stop_cp = sum(stopped_cp.values())
    check(bern[0] == 0 and bern[T_cp] == 0, f"Endpoint supermartingale violated: {bern[0]}, {bern[T_cp]}")
    check(Fraction(0) < f_half_cp <= max_bern_cp <= Fraction(1) / A_cp, f"Non-vacuous Bernstein Ville failed: {f_half_cp}, {max_bern_cp}")
    print(f"  Thm 57.2(b) Composite Q norm(2^8)={sum_q_exact}; exact T={T_cp},A={A_cp} Bernstein: stop={n_stop_cp}, F(0)=F(1)=0, 0<F(1/2)={float(f_half_cp):.6f}<=sup<=maxB={float(max_bern_cp):.6f}<={float(1/A_cp):.6f}, PASS")

    # Exact Fraction recurrence & crossing check for [3B] PredictiveDeficitEProcess supermartingale W_n = R_n + 1/(n+1)
    T_def, beta_f, A_def = 10, Fraction(7, 10), Fraction(4)
    p_sched = [Fraction(3, 4) if (i % 2 == 0) else Fraction(1, 2) for i in range(T_def)]
    e_w_end = Fraction(0)
    p_hit_def = Fraction(0)
    for bits in itertools.product((0, 1), repeat=T_def):
        prob = Fraction(1)
        r_cur = Fraction(0)
        hit = False
        for n_idx, eb in enumerate(bits, 1):
            pn = p_sched[n_idx - 1]
            prob *= pn if eb == 1 else (1 - pn)
            fn = 1 + beta_f * (pn - eb)
            r_cur = fn * (r_cur + Fraction(1, n_idx * (n_idx + 1)))
            if r_cur >= A_def:
                hit = True
        w_end = r_cur + Fraction(1, T_def + 1)
        e_w_end += prob * w_end
        if hit:
            p_hit_def += prob
    check(e_w_end == Fraction(1), f"W_n supermartingale exact E[W_T] != 1: {e_w_end}")
    check(Fraction(0) < p_hit_def <= Fraction(1) / A_def, f"W_n Ville bound violated: {p_hit_def}")
    print(f"  Thm 57.2(b) Deficit supermartingale W_n=R_n+1/(n+1) (T={T_def},A={A_def}): E[W_T]={e_w_end}, 0<P(sup R_n>=4)={float(p_hit_def):.6f}<=0.250000, PASS")

    # Study 56 §2.3 witness: explicitly verify structural gate zero-support from GATE_KEY_ALIGNED,
    # then verify exact fallback posterior overconfidence on s=0 (3 contexts share s=0 in 3x3 grid)
    g_al0 = GATE_KEY_ALIGNED[0]  # (0,1,2, 3,4,5, 6,7,8)
    # After identifying g_al0 with certainty (P(g_al0)=1), observing an emission at ctx=1 (s=0,m=1)
    # on a SWAPPED key a=3 (from swapped gate where m=1 -> 3) has ZERO structural support under g_al0:
    p_gate_support = Fraction(1 if g_al0[1] == 3 else 0)
    check(p_gate_support == Fraction(0) and 0 not in GATES_BY_CTX_KEY_ALIGNED[1][3], "§2.3 zero-support witness failed")
    w0 = Fraction(23, 25) ** 3
    w1 = Fraction(1, 25) ** 3
    p_pre = w0 / (w0 + 2 * w1)
    w0_post = w0 * Fraction(23, 25)
    w1_post = w1 * Fraction(1, 25)
    p_post = w0_post / (w0_post + 2 * w1_post)
    check(p_pre == Fraction(12167, 12169) and p_post == Fraction(279841, 279843) and p_post > p_pre, "§2.3 witness mismatch")
    print(f"  Thm 57.2(a) Study56 §2.3 witness (GATE_KEY_ALIGNED[0] support={p_gate_support}): P(Y0=0) {p_pre} ({float(p_pre):.8f}) -> {p_post} ({float(p_post):.8f}), PASS")

    # Thm 57.3(a): Survival EIG & Door counterexample
    s_eigs = []
    for rh in (0.0, 0.002, 0.5, 1.0):
        myo, srv = _exact_k_ary_survival_eig(3, 0.80, 0.08, rh)
        if rh == 1.0:
            check(abs(srv) < 1e-15 and myo > 0.44, "rho=1 survival EIG check failed")
        s_eigs.append(f"rho={rh:g}:M={myo:.4f}/S={srv:.4f}")
    door_gain = (1.0 - 2.0 * 0.05) / 2.0
    check(abs(door_gain - 0.45) < 1e-15, "Door gain mismatch")
    print("  Thm 57.3(a) K=3 EIG: " + " | ".join(s_eigs) + f"; Door(eta=0.05) passive=0, ctrl_gain={door_gain:.2f}, PASS")

    # Thm 57.3(b): Float truncated doubling expectations at r=0.40 (t0=200) & exact Fraction noisy repeat-read
    r_d = 0.40
    q_d = 1.0 - r_d
    trunc_strs = []
    for T_h in (2000, 10000, 100000, 1000000):
        checks_after = [1 << k for k in range(30) if 200 <= (1 << k) <= T_h]
        e_del = 0.0
        p_rem = 1.0
        for tk in checks_after:
            e_del += p_rem * r_d * (tk - 200)
            p_rem *= q_d
        e_del += p_rem * (T_h - 200)
        trunc_strs.append(f"T={T_h}:E[d]={e_del:.1f}(miss={p_rem:.3f})")
    eta_rr = Fraction(2, 25)
    for rh_rr in (Fraction(1, 50), Fraction(1, 2)):
        for dt_rr in (1, 4):
            c_corr = (1 - rh_rr) ** dt_rr
            p_same = Fraction(0)
            for y0, yd in itertools.product((0, 1), repeat=2):
                py = Fraction(1, 2) * (c_corr * (1 if y0 == yd else 0) + (1 - c_corr) * Fraction(1, 2))
                for o0, od in itertools.product((0, 1), repeat=2):
                    if o0 == od:
                        po0 = (1 - eta_rr) if o0 == y0 else eta_rr
                        pod = (1 - eta_rr) if od == yd else eta_rr
                        p_same += py * po0 * pod
            closed = (1 + ((1 - 2 * eta_rr) ** 2) * c_corr) / 2
            check(p_same == closed, "Noisy repeat-read coincidence mismatch")
    print("  Thm 57.3(b) Doubling(r=0.40, t0=200) float-trunc: " + " | ".join(trunc_strs) + "; noisy repeat-read exact=PASS")


def _group_by_sig(d: int, tests: Sequence[Tuple[int, ...]], fn: Any) -> List[List[int]]:
    groups: Dict[Tuple[int, ...], List[int]] = {}
    for s in range(d):
        sig = tuple(fn(s, w, d) for w in tests)
        groups.setdefault(sig, []).append(s)
    return list(groups.values())


# ---------------------------------------------------------------------------
# Module 2 & 3A: Hidden Mechanism World & Reset-Free OpenQuotientLearner
# ---------------------------------------------------------------------------


class HiddenMechanismWorld:
    """Controlled finite-state transducer with ZERO visible state names, ZERO reset() API,
    and anonymous permuted primitive actions.

    Modes:
      - 'chain': d in {1,2,3,4}, A=3 logical {0=ADV, 1=NOOP, 2=READ(resets z->0)}, optional dup_bit
      - 'order': d=3, A=4 logical {0=ADV1(0->1,else 0), 1=ADV2(1->2,2->2,0->0), 2=NOOP, 3=READ(resets z->0)}
                 optional branch_alt=True swaps stage-2 advance from logical 1 to logical 2 (NOOP becomes ADV2', old ADV2 becomes NOOP')!
      - 'sep_home': d=3, A=4 logical {0=ADV, 1=NOOP, 2=READ_NORST(z unchanged), 3=HOME_SILENT(z->0)}
      - 'trap': 3-state irreversible one-way door s0 -a-> s1 <-> s2 (no return to s0!)
    """

    def __init__(
        self,
        mode: str,
        d: int,
        eta: float,
        rng: random.Random,
        dup_bit: bool = False,
        target_law: Optional[Tuple[int, ...]] = None,
        perm: Optional[List[int]] = None,
        branch_alt: bool = False,
    ) -> None:
        self.mode = mode
        self.d = d
        self.eta = eta
        self.rng = rng
        self.dup_bit = dup_bit
        self.target_law = target_law  # None => Phase 1 binary {0,1}; Tuple => Phase 2 {0, 1..K}
        self.branch_alt = branch_alt
        self.n_actions = 3 if mode in ("chain", "trap") else 4
        if perm is None:
            self.perm = list(range(self.n_actions))
            self.rng.shuffle(self.perm)
        else:
            self.perm = list(perm)
        self.inv = {p: l for l, p in enumerate(self.perm)}
        self.z = 0
        self.bit = 0
        self.ticks = 0
        self.visited_s0_after_exit = False
        self._left_s0 = False

    def true_transition(self, z: int, phys_a: int) -> Tuple[int, bool]:
        """Ground-truth deterministic transition (EVALUATOR ONLY; never exposed to learner)."""
        la = self.inv[phys_a]
        if self.mode == "chain":
            if la == 0:
                return min(z + 1, self.d - 1), False
            if la == 1:
                return z, False
            return 0, (z == self.d - 1)
        if self.mode == "order":
            if not self.branch_alt:
                # 0=ADV1, 1=ADV2, 2=NOOP, 3=READ
                if la == 0:
                    return (1 if z == 0 else 0), False
                if la == 1:
                    return (2 if z >= 1 else 0), False
                if la == 2:
                    return z, False
                return 0, (z == 2)
            else:
                # Shared prefix z0 -ADV1(0)-> z1, NEW stage-2 action is logical 2 (old NOOP); logical 1 is now NOOP!
                if la == 0:
                    return (1 if z == 0 else 0), False
                if la == 2:
                    return (2 if z >= 1 else 0), False
                if la == 1:
                    return z, False
                return 0, (z == 2)
        if self.mode == "sep_home":
            # 0=ADV, 1=NOOP, 2=READ_NORST, 3=HOME_SILENT
            if la == 0:
                return min(z + 1, self.d - 1), False
            if la == 1:
                return z, False
            if la == 2:
                return z, (z == self.d - 1)
            return 0, False
        if self.mode == "trap":
            # s0: la=0 -> s1, else s0; s1 <-> s2 via la=0, la=2 reads s2, NEVER returns to s0!
            if z == 0:
                if la == 0:
                    return 1, False
                return 0, False
            if z == 1:
                if la == 0:
                    return 2, False
                return 1, False
            # z == 2
            if la == 0:
                return 1, False
            if la == 2:
                return 1, True
            return 2, False
        raise ValueError(f"Unknown mode {self.mode}")

    def true_home_action(self) -> Optional[int]:
        """Ground-truth homing physical action (EVALUATOR ONLY)."""
        if self.mode == "chain":
            return self.perm[2]
        if self.mode == "order":
            return self.perm[3]
        if self.mode == "sep_home":
            return self.perm[3]
        return None

    def true_read_action(self) -> int:
        if self.mode in ("chain", "trap"):
            return self.perm[2]
        if self.mode == "order":
            return self.perm[3]
        return self.perm[2]

    def true_adv_action(self) -> int:
        return self.perm[0]

    def step(self, phys_a: int, s_ctx: int = 0) -> int:
        """Advance stream by 1 tick; returns observation in {0,1} (Phase 1) or {0,1..K} (Phase 2)."""
        self.ticks += 1
        if self.dup_bit:
            self.bit ^= 1
        la = self.inv[phys_a]
        nz, is_open_read = self.true_transition(self.z, phys_a)
        is_read_act = (
            (self.mode in ("chain", "trap") and la == 2)
            or (self.mode == "order" and la == 3)
            or (self.mode == "sep_home" and la == 2)
        )
        self.z = nz
        if self.z != 0:
            self._left_s0 = True
        elif self._left_s0:
            self.visited_s0_after_exit = True

        if not is_read_act:
            return 0
        if self.target_law is None:
            true_y = 1 if is_open_read else 0
            if self.eta > 0.0 and self.rng.random() < self.eta:
                return 1 - true_y
            return true_y
        else:
            # Phase 2: 0=closed/silent, 1..K=target symbols
            k_dim = len(self.target_law)
            if not is_open_read:
                # Off-state emits 0 w.p. 1-eta, or uniform random symbol 1..K w.p. eta/K
                if self.eta > 0.0 and self.rng.random() < self.eta:
                    return 1 + self.rng.randrange(k_dim)
                return 0
            true_sym = (self.target_law[s_ctx] if s_ctx is not None else 0) + 1  # 1..K
            if self.eta > 0.0 and self.rng.random() < self.eta:
                # Symmetric noise across remaining K-1 symbols (or 0? Keep on 1..K for clean target channel)
                alt = self.rng.randrange(k_dim - 1)
                if alt >= (true_sym - 1):
                    alt += 1
                return alt + 1
            return true_sym


def evaluate_quotient_graph(
    world: HiddenMechanismWorld,
    s_rep: Sequence[Tuple[int, ...]],
    delta: Dict[Tuple[int, int], int],
    open_classes: Set[int],
    home: Optional[int],
) -> Tuple[bool, bool, bool, bool]:
    """Evaluator-ONLY scoring: returns (home_ok, exact_min_q, over_split, under_merge)."""
    home_ok = (home is not None and home == world.true_home_action())
    d_min = world.d
    if not s_rep:
        return home_ok, False, False, True
    # Map each representative word from true z=0 to its true observable state
    mapped: List[int] = []
    for w in s_rep:
        z = 0
        for a in w:
            z, _ = world.true_transition(z, a)
        mapped.append(z)
    uniq = set(mapped)
    over_split = len(uniq) < len(s_rep)
    under_merge = len(uniq) < d_min
    if not home_ok or over_split or under_merge or len(s_rep) != d_min:
        return home_ok, False, over_split, under_merge
    # Verify exact transition & open-state isomorphism using the induced bijection pi(q) = mapped[q]
    if mapped[0] != 0:
        return home_ok, False, over_split, under_merge
    for q in range(d_min):
        z_q = mapped[q]
        if (z_q == d_min - 1) != (q in open_classes):
            return home_ok, False, over_split, under_merge
        for a in range(world.n_actions):
            if (q, a) not in delta:
                return home_ok, False, over_split, under_merge
            z_nxt, _ = world.true_transition(z_q, a)
            if mapped[delta[(q, a)]] != z_nxt:
                return home_ok, False, over_split, under_merge
    return home_ok, True, False, False


def evaluate_cert_audit_log(
    world: HiddenMechanismWorld,
    cert_log: Sequence[Dict[str, Any]],
) -> Tuple[int, bool, int, int]:
    """Evaluator-ONLY test-level audit across EVERY begun certification test (incl. unresolved & both parallel halves).
    Returns (n_tests, all_homes_valid, lfr_valid_home, n_invalid_home).
    Explicitly distinguishes n_tests==0 from all_homes_valid (n_tests>0 and n_invalid_home==0).
    """
    true_h = world.true_home_action()
    n_tests = len(cert_log)
    n_invalid_home = 0
    lfr_valid = 0
    for rec in cert_log:
        is_valid_h = (rec["home"] == true_h)
        if not is_valid_h:
            n_invalid_home += 1
        if rec.get("rejected", False) and is_valid_h:
            def _term_open(pref: Sequence[int], test: Sequence[int]) -> bool:
                z = 0
                for a in pref:
                    z, _ = world.true_transition(z, a)
                em = False
                for a in test:
                    z, em = world.true_transition(z, a)
                return em
            if _term_open(rec["p1"], rec["e1"]) == _term_open(rec["p2"], rec["e2"]):
                lfr_valid += 1
    all_valid_home = (n_tests > 0 and n_invalid_home == 0)
    return n_tests, all_valid_home, lfr_valid, n_invalid_home


class OpenQuotientLearner:
    """Reset-free online experience-born question-language & quotient learner.

    Starts with ZERO latent state names, ZERO state count d, ZERO action semantics.
    Uses:
      - Optional screening (screen_gap) -> fresh post-selection coin-flipped discordant-pair martingale M_bar_t
      - Single monotone harmonic alpha-ledger (alpha_j = alpha / [j(j+1)]) shared across
        all splits, births, and composite-null surprise alarms (or constant alpha when use_harmonic_ledger=False)
      - Rivest-Schapire parallel both-halves breakpoint pullback inventing new suffix questions
      - Step-wise resumable standalone pair certification (`pending_pair`), transactional discovery
        with explicit unknown-cursor (`tracked_q=None`) rollback/commit contract,
        and strict monotonic `ev_id` + `tick` intake guard (`ev_id <= last_ev_id or tick <= last_tick`)
    """

    def __init__(
        self,
        n_actions: int,
        rng: random.Random,
        alpha: float = M2_ALPHA,
        depth_cap: Optional[int] = None,
        uncertified_ztest: bool = False,
        n_screen: int = 7,
        screen_gap: float = 0.30,
        use_harmonic_ledger: bool = True,
    ) -> None:
        self.n_actions = n_actions
        self.rng = rng
        self.alpha = alpha
        self.depth_cap = depth_cap  # None = unbounded; 1 = pure suffix-depth-1 ablation
        self.uncertified_ztest = uncertified_ztest  # True = fixed-sample n=12 z-test (alpha=0.05) ablation
        self.n_screen = n_screen
        self.screen_gap = screen_gap  # 0.30 = 2-stage screen; 0.0 = direct candidate testing
        self.use_harmonic_ledger = use_harmonic_ledger  # False = unadjusted constant alpha=0.05 ledger ablation

        # Strictly monotonic interface & audit ledger
        self.last_tick = 0
        self.last_ev_id = -1
        self.alpha_slot = 0
        self.epoch = 1
        self.unresolved_count = 0
        self.last_disc_reason: str = "none"

        # Experience-grown quotient state (initially empty until first transactional commit)
        self.home_action: Optional[int] = None
        self.read_action: Optional[int] = None
        self.raw_hit_prefix: Optional[Tuple[int, ...]] = None
        self.s_rep: List[Tuple[int, ...]] = []
        self.tests: List[Tuple[int, ...]] = []
        self.rep_rates: List[List[float]] = []
        self.delta: Dict[Tuple[int, int], int] = {}
        self.open_classes: Set[int] = set()
        self.tracked_q: Optional[int] = 0  # None = physical state unknown -> must charge home_action before reuse

        # Real resumable standalone pair-certification state & complete audit log
        self.pending_pair: Optional[Dict[str, Any]] = None
        self.cert_log: List[Dict[str, Any]] = []
        self.alarm = CompositeChangepointAlarm(alpha_thr=alpha / 2.0)

        # Target-law posterior P_y[s][y] for Phase 2 / Module 3A
        self.k_labels = M2_K
        self.p_y: List[List[float]] = [[1.0 / M2_K] * M2_K for _ in range(M2_K)]

    def reset_world_clock(self) -> None:
        """Reset stream clock ONLY when moving to a separate fresh Phase-2 evaluation world."""
        self.last_tick = 0
        self.last_ev_id = -1

    def observe_event(self, ev_id: int, tick: int, action: int, obs: int) -> bool:
        """Strictly monotonic event intake guard used across production steps and [4C].
        Rejects ANY non-increasing ev_id <= last_ev_id OR tick <= last_tick non-mutatingly (0-delta).
        """
        if ev_id <= self.last_ev_id or tick <= self.last_tick:
            return False
        self.last_ev_id = ev_id
        self.last_tick = tick
        if self.tracked_q is None and self.home_action is not None and action == self.home_action and self.s_rep:
            self.tracked_q = 0
        elif self.tracked_q is not None and self.s_rep and (self.tracked_q, action) in self.delta:
            self.tracked_q = self.delta[(self.tracked_q, action)]
        return True

    def _step_world(self, world: HiddenMechanismWorld, action: int, s_ctx: Optional[int] = None) -> int:
        out = world.step(action, s_ctx)
        ok = self.observe_event(world.ticks, world.ticks, action, out)
        check(ok, f"Monotonic intake rejected live tick {world.ticks} (last={self.last_tick}, ev={self.last_ev_id})")
        return out

    def next_alpha(self) -> float:
        self.alpha_slot += 1
        if not self.use_harmonic_ledger:
            return self.alpha
        return self.alpha / (self.alpha_slot * (self.alpha_slot + 1))

    def _harmonic_cap_alpha(self, slot: int) -> float:
        return self.alpha / (slot * (slot + 1))

    def _run_word(
        self,
        world: HiddenMechanismWorld,
        home: int,
        prefix: Tuple[int, ...],
        test: Tuple[int, ...],
        budget_end: int,
    ) -> Optional[int]:
        need = 1 + len(prefix) + len(test)
        if world.ticks + need > budget_end:
            return None
        out = self._step_world(world, home)
        for a in prefix:
            out = self._step_world(world, a)
        for a in test:
            out = self._step_world(world, a)
        return 1 if out != 0 else 0

    def _screen_rate(
        self,
        world: HiddenMechanismWorld,
        home: int,
        prefix: Tuple[int, ...],
        test: Tuple[int, ...],
        budget_end: int,
        n_tr: Optional[int] = None,
    ) -> Optional[float]:
        """Complete-sample screening rate: returns None unless ALL n_use trials complete within budget_end."""
        n_use = self.n_screen if n_tr is None else n_tr
        hits = 0
        done = 0
        for _ in range(n_use):
            o = self._run_word(world, home, prefix, test, budget_end)
            if o is None:
                return None
            hits += o
            done += 1
        if done < n_use:
            return None
        return hits / done

    def start_certify_diff(
        self,
        home: int,
        p1: Tuple[int, ...],
        e1: Tuple[int, ...],
        p2: Tuple[int, ...],
        e2: Tuple[int, ...],
    ) -> None:
        """Initialize a real resumable mid-pair standalone certification protocol on self.pending_pair."""
        if self.uncertified_ztest:
            self.pending_pair = {
                "mode": "ztest",
                "home": home,
                "p1": list(p1),
                "e1": list(e1),
                "p2": list(p2),
                "e2": list(e2),
                "max_pairs": 12,
                "pair_idx": 0,
                "phase": 0,
                "order": 0,
                "first_out": 0,
                "s1": 0,
                "s2": 0,
            }
        else:
            alp_slot = self.next_alpha()
            alp_cap = self._harmonic_cap_alpha(self.alpha_slot)
            log_a = math.log(1.0 / alp_slot)
            # Match max_pairs across harmonic-ledger vs constant-alpha ablations (Opus P1-1)
            max_pairs = max(24, int(math.ceil(4.5 * math.log2(1.0 / alp_cap))))
            self.pending_pair = {
                "mode": "martingale",
                "home": home,
                "p1": list(p1),
                "e1": list(e1),
                "p2": list(p2),
                "e2": list(e2),
                "log_a": log_a,
                "max_pairs": max_pairs,
                "pair_idx": 0,
                "phase": 0,
                "order": 0,
                "first_out": 0,
                "ms": [0, 0],
                "ks": [0, 0],
            }

    def step_certify_diff(
        self,
        world: HiddenMechanismWorld,
        budget_end: int,
    ) -> Tuple[bool, Tuple[bool, bool]]:
        """Execute ONE half-pair step of self.pending_pair.
        Returns (finished, (certified_different, resolved)).
        Logs EVERY begun test (rejected, not_rejected, or unresolved on budget exhaustion).
        Outcome-independent budget guard checked BEFORE starting phase 0 of each pair.
        """
        st = self.pending_pair
        check(st is not None, "step_certify_diff called without pending_pair")
        home = int(st["home"])
        p1, e1 = tuple(st["p1"]), tuple(st["e1"])
        p2, e2 = tuple(st["p2"]), tuple(st["e2"])
        need_pair = 2 + len(p1) + len(e1) + len(p2) + len(e2)

        if st["phase"] == 0:
            if world.ticks + need_pair > budget_end:
                self.unresolved_count += 1
                self.cert_log.append({
                    "home": home, "p1": list(p1), "e1": list(e1), "p2": list(p2), "e2": list(e2),
                    "pairs": int(st["pair_idx"]), "status": "unresolved", "rejected": False,
                })
                self.pending_pair = None
                return True, (False, False)
            order = 0 if self.rng.random() < 0.5 else 1
            st["order"] = order
            if order == 0:
                o_first = self._run_word(world, home, p1, e1, budget_end)
            else:
                o_first = self._run_word(world, home, p2, e2, budget_end)
            check(o_first is not None, "Completed pair phase-0 violated")
            st["first_out"] = int(o_first)
            st["phase"] = 1
            return False, (False, False)

        # phase == 1: execute second side of the already-budgeted pair
        if st["order"] == 0:
            o1 = int(st["first_out"])
            o2 = self._run_word(world, home, p2, e2, budget_end)
        else:
            o2 = int(st["first_out"])
            o1 = self._run_word(world, home, p1, e1, budget_end)
        check(o1 is not None and o2 is not None, "Completed pair phase-1 violated")
        st["phase"] = 0
        st["pair_idx"] = int(st["pair_idx"]) + 1

        if st["mode"] == "ztest":
            st["s1"] = int(st["s1"]) + int(o1)
            st["s2"] = int(st["s2"]) + int(o2)
            if st["pair_idx"] >= st["max_pairs"]:
                n_fix = int(st["max_pairs"])
                s1, s2 = int(st["s1"]), int(st["s2"])
                p_pool = (s1 + s2) / (2.0 * n_fix)
                rej = False
                if 0.0 < p_pool < 1.0:
                    se = math.sqrt(2.0 * p_pool * (1.0 - p_pool) / n_fix)
                    rej = (abs((s1 - s2) / n_fix) / se) >= 1.96
                self.cert_log.append({
                    "home": home, "p1": list(p1), "e1": list(e1), "p2": list(p2), "e2": list(e2),
                    "pairs": n_fix, "status": "rejected" if rej else "not_rejected", "rejected": rej,
                })
                self.pending_pair = None
                return True, (rej, True)
            return False, (False, False)

        # Martingale mode
        if o1 != o2:
            ms = st["ms"]
            ks = st["ks"]
            for v in (0, 1):
                x = 1 if o1 == v else 0
                y = 1 if o2 == v else 0
                if x != y:
                    ms[v] += 1
                    if x > y:
                        ks[v] += 1
            if log_avg_symbol_martingale(ms, ks) >= float(st["log_a"]):
                self.cert_log.append({
                    "home": home, "p1": list(p1), "e1": list(e1), "p2": list(p2), "e2": list(e2),
                    "pairs": int(st["pair_idx"]), "status": "rejected", "rejected": True,
                })
                self.pending_pair = None
                return True, (True, True)
        if st["pair_idx"] >= st["max_pairs"]:
            self.cert_log.append({
                "home": home, "p1": list(p1), "e1": list(e1), "p2": list(p2), "e2": list(e2),
                "pairs": int(st["pair_idx"]), "status": "not_rejected", "rejected": False,
            })
            self.pending_pair = None
            return True, (False, True)
        return False, (False, False)

    def _certify_diff(
        self,
        world: HiddenMechanismWorld,
        home: int,
        p1: Tuple[int, ...],
        e1: Tuple[int, ...],
        p2: Tuple[int, ...],
        e2: Tuple[int, ...],
        budget_end: int,
    ) -> Tuple[bool, bool]:
        """Fresh post-selection coin-flipped certification via resumable pending_pair state machine."""
        self.start_certify_diff(home, p1, e1, p2, e2)
        while self.pending_pair is not None:
            done, res = self.step_certify_diff(world, budget_end)
            if done:
                return res
        return False, False

    def _certify_parallel_halves(
        self,
        world: HiddenMechanismWorld,
        home: int,
        p_mid: Tuple[int, ...],
        e_mid: Tuple[int, ...],
        p_lo: Tuple[int, ...],
        e_lo: Tuple[int, ...],
        p_hi: Tuple[int, ...],
        e_hi: Tuple[int, ...],
        budget_end: int,
    ) -> str:
        """Audit 0/2/3: At Rivest-Schapire midpoint, interleave BOTH (mid vs hi) and (mid vs lo)
        symmetrically for both martingale and z-test modes, and log BOTH streams unconditionally.
        Returns 'hi' | 'lo' | 'budget_exhausted' | 'unresolved_midpoint'.
        """
        need_hi = 2 + len(p_mid) + len(e_mid) + len(p_hi) + len(e_hi)
        need_lo = 2 + len(p_mid) + len(e_mid) + len(p_lo) + len(e_lo)

        if self.uncertified_ztest:
            n_fix = 12
            s_m1 = s_h = s_m2 = s_l = 0
            p_done = 0
            for _ in range(n_fix):
                if world.ticks + need_hi + need_lo > budget_end:
                    self.unresolved_count += 1
                    self.cert_log.append({"home": home, "p1": list(p_mid), "e1": list(e_mid), "p2": list(p_hi), "e2": list(e_hi), "pairs": p_done, "status": "unresolved", "rejected": False})
                    self.cert_log.append({"home": home, "p1": list(p_mid), "e1": list(e_mid), "p2": list(p_lo), "e2": list(e_lo), "pairs": p_done, "status": "unresolved", "rejected": False})
                    return "budget_exhausted"
                if self.rng.random() < 0.5:
                    om = self._run_word(world, home, p_mid, e_mid, budget_end)
                    oh = self._run_word(world, home, p_hi, e_hi, budget_end)
                else:
                    oh = self._run_word(world, home, p_hi, e_hi, budget_end)
                    om = self._run_word(world, home, p_mid, e_mid, budget_end)
                if self.rng.random() < 0.5:
                    om2 = self._run_word(world, home, p_mid, e_mid, budget_end)
                    ol = self._run_word(world, home, p_lo, e_lo, budget_end)
                else:
                    ol = self._run_word(world, home, p_lo, e_lo, budget_end)
                    om2 = self._run_word(world, home, p_mid, e_mid, budget_end)
                check(om is not None and oh is not None and om2 is not None and ol is not None, "Parallel ztest incomplete")
                s_m1 += om; s_h += oh; s_m2 += om2; s_l += ol
                p_done += 1
            def _zval(a_s: int, b_s: int) -> float:
                pp = (a_s + b_s) / (2.0 * n_fix)
                if 0.0 < pp < 1.0:
                    return abs((a_s - b_s) / n_fix) / math.sqrt(2.0 * pp * (1.0 - pp) / n_fix)
                return 0.0
            z_hi, z_lo = _zval(s_m1, s_h), _zval(s_m2, s_l)
            r_hi, r_lo = (z_hi >= 1.96), (z_lo >= 1.96)
            self.cert_log.append({"home": home, "p1": list(p_mid), "e1": list(e_mid), "p2": list(p_hi), "e2": list(e_hi), "pairs": n_fix, "status": "rejected" if r_hi else "not_rejected", "rejected": r_hi})
            self.cert_log.append({"home": home, "p1": list(p_mid), "e1": list(e_mid), "p2": list(p_lo), "e2": list(e_lo), "pairs": n_fix, "status": "rejected" if r_lo else "not_rejected", "rejected": r_lo})
            if r_hi and (not r_lo or z_hi >= z_lo):
                return "hi"
            if r_lo:
                return "lo"
            self.unresolved_count += 1
            return "unresolved_midpoint"

        alp_hi = self.next_alpha()
        cap_hi = self._harmonic_cap_alpha(self.alpha_slot)
        alp_lo = self.next_alpha()
        cap_lo = self._harmonic_cap_alpha(self.alpha_slot)
        log_a_hi = math.log(1.0 / alp_hi)
        log_a_lo = math.log(1.0 / alp_lo)
        # Match max_pairs across harmonic-ledger vs constant-alpha ablations (Opus P1-1)
        max_pairs = max(28, int(math.ceil(6.5 * math.log2(1.0 / min(cap_hi, cap_lo)))))
        ms_hi, ks_hi = [0, 0], [0, 0]
        ms_lo, ks_lo = [0, 0], [0, 0]
        p_hi_cnt = 0
        p_lo_cnt = 0
        for _ in range(max_pairs):
            if world.ticks + need_hi + need_lo > budget_end:
                self.unresolved_count += 1
                self.cert_log.append({"home": home, "p1": list(p_mid), "e1": list(e_mid), "p2": list(p_hi), "e2": list(e_hi), "pairs": p_hi_cnt, "status": "unresolved", "rejected": False})
                self.cert_log.append({"home": home, "p1": list(p_mid), "e1": list(e_mid), "p2": list(p_lo), "e2": list(e_lo), "pairs": p_lo_cnt, "status": "unresolved", "rejected": False})
                return "budget_exhausted"
            if self.rng.random() < 0.5:
                om = self._run_word(world, home, p_mid, e_mid, budget_end)
                oh = self._run_word(world, home, p_hi, e_hi, budget_end)
            else:
                oh = self._run_word(world, home, p_hi, e_hi, budget_end)
                om = self._run_word(world, home, p_mid, e_mid, budget_end)
            check(om is not None and oh is not None, "Mid-hi pair incomplete")
            p_hi_cnt += 1
            if om != oh:
                for v in (0, 1):
                    x, y = (1 if om == v else 0), (1 if oh == v else 0)
                    if x != y:
                        ms_hi[v] += 1
                        if x > y:
                            ks_hi[v] += 1
                if log_avg_symbol_martingale(ms_hi, ks_hi) >= log_a_hi:
                    self.cert_log.append({"home": home, "p1": list(p_mid), "e1": list(e_mid), "p2": list(p_hi), "e2": list(e_hi), "pairs": p_hi_cnt, "status": "rejected", "rejected": True})
                    self.cert_log.append({"home": home, "p1": list(p_mid), "e1": list(e_mid), "p2": list(p_lo), "e2": list(e_lo), "pairs": p_lo_cnt, "status": "stopped_sibling_rejected", "rejected": False})
                    return "hi"
            if self.rng.random() < 0.5:
                om2 = self._run_word(world, home, p_mid, e_mid, budget_end)
                ol = self._run_word(world, home, p_lo, e_lo, budget_end)
            else:
                ol = self._run_word(world, home, p_lo, e_lo, budget_end)
                om2 = self._run_word(world, home, p_mid, e_mid, budget_end)
            check(om2 is not None and ol is not None, "Mid-lo pair incomplete")
            p_lo_cnt += 1
            if om2 != ol:
                for v in (0, 1):
                    x, y = (1 if om2 == v else 0), (1 if ol == v else 0)
                    if x != y:
                        ms_lo[v] += 1
                        if x > y:
                            ks_lo[v] += 1
                if log_avg_symbol_martingale(ms_lo, ks_lo) >= log_a_lo:
                    self.cert_log.append({"home": home, "p1": list(p_mid), "e1": list(e_mid), "p2": list(p_hi), "e2": list(e_hi), "pairs": p_hi_cnt, "status": "stopped_sibling_rejected", "rejected": False})
                    self.cert_log.append({"home": home, "p1": list(p_mid), "e1": list(e_mid), "p2": list(p_lo), "e2": list(e_lo), "pairs": p_lo_cnt, "status": "rejected", "rejected": True})
                    return "lo"
        self.unresolved_count += 1
        self.cert_log.append({"home": home, "p1": list(p_mid), "e1": list(e_mid), "p2": list(p_hi), "e2": list(e_hi), "pairs": p_hi_cnt, "status": "unresolved", "rejected": False})
        self.cert_log.append({"home": home, "p1": list(p_mid), "e1": list(e_mid), "p2": list(p_lo), "e2": list(e_lo), "pairs": p_lo_cnt, "status": "unresolved", "rejected": False})
        return "unresolved_midpoint"

    def discover_mechanism(
        self,
        world: HiddenMechanismWorld,
        budget_ticks: int = M2_T1_BUDGET,
        reuse_existing: bool = False,
    ) -> Tuple[bool, List[Tuple[int, int]]]:
        """100% Transactional reset-free online mechanism discovery (or anchor-reusing revision).
        Builds candidate quotient locally and commits atomically ONLY on valid complete closure;
        on failure/budget-exhaustion rolls back live quotient intact while retaining ledger/clock
        and recording explicit termination reason on self.last_disc_reason.
        """
        snap_q = (
            self.home_action,
            self.read_action,
            self.raw_hit_prefix,
            list(self.s_rep),
            list(self.tests),
            [list(r) for r in self.rep_rates],
            dict(self.delta),
            set(self.open_classes),
        )
        start_ticks = world.ticks

        def _rollback(reason: str) -> Tuple[bool, List[Tuple[int, int]]]:
            (
                self.home_action,
                self.read_action,
                self.raw_hit_prefix,
                self.s_rep,
                self.tests,
                self.rep_rates,
                self.delta,
                self.open_classes,
            ) = snap_q
            if self.home_action is not None and world.ticks > start_ticks:
                self.tracked_q = None
            self.pending_pair = None
            self.last_disc_reason = reason
            return False, []

        budget_end = world.ticks + budget_ticks
        A = self.n_actions
        max_len = 5  # Identical Stage-1 search depth for ALL arms (including DepthCap-1Step!)
        screen_cache: Dict[Tuple[Tuple[int, ...], Tuple[int, ...]], float] = {}

        def cached_screen(home_a: int, pref: Tuple[int, ...], test_w: Tuple[int, ...], n_tr: Optional[int] = None) -> Optional[float]:
            key = (pref, test_w)
            if key in screen_cache:
                return screen_cache[key]
            rt = self._screen_rate(world, home_a, pref, test_w, budget_end, n_tr)
            if rt is not None:
                screen_cache[key] = rt
            return rt

        cand_home: Optional[int] = None
        cand_read: Optional[int] = None
        cand_w_hit: Optional[Tuple[int, ...]] = None
        cand_s_rep: List[Tuple[int, ...]] = []
        cand_tests: List[Tuple[int, ...]] = []
        cand_rep_rates: List[List[float]] = []
        cand_delta: Dict[Tuple[int, int], int] = {}

        need_full_stage1 = not (reuse_existing and self.home_action is not None and self.read_action is not None)
        if not need_full_stage1:
            home = self.home_action
            read_a = self.read_action
            prev_open = [self.s_rep[q] for q in sorted(self.open_classes)] if self.open_classes else []
            prev_other = [self.s_rep[q] for q in range(len(self.s_rep)) if q not in self.open_classes]
            ext_tiers: List[List[Tuple[int, ...]]] = [
                [bw + (a,) for bw in prev_open for a in range(A)],
                [bw + (a,) for bw in prev_other for a in range(A)],
                [bw + (a1, a2) for bw in (prev_open + prev_other) for a1, a2 in itertools.product(range(A), repeat=2)],
            ]
            seen_ext: Set[Tuple[int, ...]] = set()
            for tier in ext_tiers:
                self.rng.shuffle(tier)
                for pref in tier:
                    if pref in seen_ext:
                        continue
                    seen_ext.add(pref)
                    if world.ticks + len(pref) + 2 > budget_end:
                        break
                    o_hit = self._run_word(world, home, pref, (read_a,), budget_end)
                    if o_hit == 1:
                        is_diff, _ = self._certify_diff(world, home, pref, (read_a,), (), (read_a,), budget_end)
                        if is_diff:
                            cand_home, cand_read, cand_w_hit = home, read_a, pref
                            break
                if cand_w_hit is not None:
                    break
            if cand_w_hit is None:
                need_full_stage1 = True
            else:
                cand_s_rep = [()]
                cand_tests = [(cand_read,)]
                r0 = cached_screen(cand_home, (), (cand_read,), self.n_screen)
                if r0 is None:
                    return _rollback("budget_exhausted")
                cand_rep_rates = [[r0]]
                cand_delta = {}

        if need_full_stage1:
            one_step_rates: Dict[int, float] = {}
            for a in range(A):
                hits = 0
                cnt = 0
                for _ in range(4):
                    if world.ticks + 1 > budget_end:
                        return _rollback("budget_exhausted")
                    hits += 1 if self._step_world(world, a) != 0 else 0
                    cnt += 1
                if cnt < 4:
                    return _rollback("budget_exhausted")
                one_step_rates[a] = hits / cnt
            high_1 = [a for a, rt in one_step_rates.items() if rt >= 0.65]
            if high_1:
                ar = high_1[0]
                found_sep_home = None
                for h_cand in range(A):
                    if h_cand == ar:
                        continue
                    r_after = self._screen_rate(world, h_cand, (), (ar,), budget_end, 4)
                    if r_after is None:
                        return _rollback("budget_exhausted")
                    if r_after < 0.35:
                        found_sep_home = h_cand
                        break
                if found_sep_home is None:
                    self.home_action = ar
                    self.read_action = ar
                    self.raw_hit_prefix = ()
                    self.s_rep = [()]
                    self.tests = [(ar,)]
                    self.rep_rates = [[one_step_rates[ar]]]
                    self.delta = {(0, a): 0 for a in range(A)}
                    self.open_classes = {0}
                    if world.ticks + 1 <= budget_end:
                        self._step_world(world, ar)
                        self.tracked_q = 0
                    else:
                        self.tracked_q = None
                    self.last_disc_reason = "ok"
                    return True, []

            s1_hit_budget = False
            for L in range(2, max_len + 1):
                cands = list(itertools.product(range(A), repeat=L))
                self.rng.shuffle(cands)
                for word in cands:
                    pref, ar = word[:-1], word[-1]
                    if world.ticks + len(word) + 2 > budget_end:
                        s1_hit_budget = True
                        break
                    self._step_world(world, ar)
                    for step_a in pref:
                        self._step_world(world, step_a)
                    o_hit = 1 if self._step_world(world, ar) != 0 else 0
                    if o_hit == 0:
                        continue
                    r_self = self._screen_rate(world, ar, (), (ar,), budget_end, 8)
                    if r_self is None:
                        s1_hit_budget = True
                        break
                    if r_self < 0.55:
                        r_pref = self._screen_rate(world, ar, pref, (ar,), budget_end, 4)
                        if r_pref is None:
                            s1_hit_budget = True
                            break
                        if r_pref >= 0.60:
                            is_diff, res_s1 = self._certify_diff(world, ar, pref, (ar,), (), (ar,), budget_end)
                            if not res_s1:
                                s1_hit_budget = True
                                break
                            if is_diff:
                                cand_home, cand_read, cand_w_hit = ar, ar, pref
                                break
                    else:
                        h_found = None
                        for h_cand in range(A):
                            if h_cand == ar:
                                continue
                            if world.ticks + len(pref) + 8 > budget_end:
                                s1_hit_budget = True
                                break
                            for step_a in pref:
                                self._step_world(world, step_a)
                            r_low = self._screen_rate(world, h_cand, (), (ar,), budget_end, 4)
                            if r_low is None:
                                s1_hit_budget = True
                                break
                            if r_low < 0.35:
                                r_pref = self._screen_rate(world, h_cand, pref, (ar,), budget_end, 4)
                                if r_pref is None:
                                    s1_hit_budget = True
                                    break
                                if r_pref >= 0.60:
                                    is_diff, res_s1 = self._certify_diff(world, h_cand, pref, (ar,), (), (ar,), budget_end)
                                    if not res_s1:
                                        s1_hit_budget = True
                                        break
                                    if is_diff:
                                        h_found = h_cand
                                        break
                        if h_found is not None:
                            cand_home, cand_read, cand_w_hit = h_found, ar, pref
                            break
                        if s1_hit_budget:
                            break
                if cand_home is not None or s1_hit_budget:
                    break
            if cand_home is None or cand_read is None or cand_w_hit is None:
                return _rollback("budget_exhausted" if s1_hit_budget else "stage1_no_hit")
            cand_s_rep = [()]
            cand_tests = [(cand_read,)]
            r0 = cached_screen(cand_home, (), (cand_read,), self.n_screen)
            if r0 is None:
                return _rollback("budget_exhausted")
            cand_rep_rates = [[r0]]
            cand_delta = {}

        # Stage 2: Closure + Rivest-Schapire Pullback Loop (building locally for atomic commit!)
        e1 = cand_tests[0]
        max_outer = 10
        for _outer in range(max_outer):
            changed = True
            while changed and world.ticks < budget_end:
                changed = False
                for qi in range(len(cand_s_rep)):
                    for a in range(A):
                        if (qi, a) in cand_delta:
                            continue
                        cand = cand_s_rep[qi] + (a,)
                        c_rates: List[float] = []
                        ok_sc = True
                        for e_t in cand_tests:
                            rt = cached_screen(cand_home, cand, e_t, self.n_screen)
                            if rt is None:
                                ok_sc = False
                                break
                            c_rates.append(rt)
                        if not ok_sc:
                            return _rollback("budget_exhausted")
                        rep_order = sorted(
                            range(len(cand_s_rep)),
                            key=lambda r: max(abs(c_rates[j] - cand_rep_rates[r][j]) for j in range(len(cand_tests))),
                        )
                        best_r = rep_order[0]
                        best_gap = max(abs(c_rates[j] - cand_rep_rates[best_r][j]) for j in range(len(cand_tests)))
                        if best_gap >= self.screen_gap - 1e-12:
                            all_diff = True
                            for r in rep_order:
                                j_wit = max(
                                    range(len(cand_tests)),
                                    key=lambda j: abs(c_rates[j] - cand_rep_rates[r][j]),
                                )
                                is_d, resolved = self._certify_diff(
                                    world, cand_home, cand, cand_tests[j_wit], cand_s_rep[r], cand_tests[j_wit], budget_end
                                )
                                if not resolved:
                                    return _rollback("budget_exhausted")
                                if not is_d:
                                    all_diff = False
                                    best_r = r
                                    break
                            if all_diff:
                                new_idx = len(cand_s_rep)
                                cand_s_rep.append(cand)
                                cand_rep_rates.append(list(c_rates))
                                cand_delta[(qi, a)] = new_idx
                                changed = True
                                continue
                        cand_delta[(qi, a)] = best_r

            if any((qi, a) not in cand_delta for qi in range(len(cand_s_rep)) for a in range(A)):
                return _rollback("budget_exhausted")

            if self.depth_cap is not None and self.depth_cap <= 1:
                break

            q_trace = [0]
            cur = 0
            for u in cand_w_hit:
                cur = cand_delta[(cur, u)]
                q_trace.append(cur)
            r_pred = cand_rep_rates[q_trace[-1]][0]
            r_act = cached_screen(cand_home, cand_w_hit, e1, self.n_screen)
            if r_act is None:
                return _rollback("budget_exhausted")
            if r_pred >= 0.50 and abs(r_act - r_pred) < 0.30:
                break
            is_contr, resolved = self._certify_diff(
                world, cand_home, cand_w_hit, e1, cand_s_rep[q_trace[-1]], e1, budget_end
            )
            if not resolved:
                return _rollback("budget_exhausted")
            if not is_contr:
                break

            lo, hi = 0, len(cand_w_hit)
            while hi - lo > 1:
                mid = (lo + hi) // 2
                suf_lo = cand_w_hit[lo:] + e1
                suf_mid = cand_w_hit[mid:] + e1
                suf_hi = cand_w_hit[hi:] + e1
                side = self._certify_parallel_halves(
                    world,
                    cand_home,
                    cand_s_rep[q_trace[mid]],
                    suf_mid,
                    cand_s_rep[q_trace[lo]],
                    suf_lo,
                    cand_s_rep[q_trace[hi]],
                    suf_hi,
                    budget_end,
                )
                if side == "hi":
                    lo = mid
                elif side == "lo":
                    hi = mid
                else:
                    return _rollback(side)
            if hi - lo != 1:
                break
            e_new = cand_w_hit[lo + 1 :] + e1
            if self.depth_cap is not None and len(e_new) > self.depth_cap:
                break
            if e_new in cand_tests:
                break
            cand_tests.append(e_new)
            for r in range(len(cand_s_rep)):
                rt = cached_screen(cand_home, cand_s_rep[r], e_new, self.n_screen)
                if rt is None:
                    return _rollback("budget_exhausted")
                cand_rep_rates[r].append(rt)
            cand_delta = {}

        cand_open = {q for q in range(len(cand_s_rep)) if cand_rep_rates[q][0] >= 0.50}
        allow_empty_open = (self.depth_cap is not None and self.depth_cap <= 1)
        if (not cand_open and not allow_empty_open) or any((qi, a) not in cand_delta for qi in range(len(cand_s_rep)) for a in range(A)):
            return _rollback("closure_incomplete")

        self.home_action = cand_home
        self.read_action = cand_read
        self.raw_hit_prefix = cand_w_hit
        self.s_rep = cand_s_rep
        self.tests = cand_tests
        self.rep_rates = cand_rep_rates
        self.delta = cand_delta
        self.open_classes = cand_open
        if world.ticks + 1 <= budget_end:
            self._step_world(world, self.home_action)
            self.tracked_q = 0
        else:
            self.tracked_q = None
        self.last_disc_reason = "ok"
        return True, []

    def contract_quotient_to_prefix(self, short_pref: Tuple[int, ...]) -> bool:
        """Chain-specific horizon-relative quotient contraction rule (Module 3A-Contract):
        Preconditions: valid self-resetting chain quotient (read_action == home_action, |Q| >= 3)
        and length-1 non-home/non-read prefix short_pref = (adv_a,) empirically verified open.
        Installs a 2-state chain quotient {0: (), 1: (adv_a,)} reopenable on contradiction.
        """
        if (
            self.read_action is None
            or self.home_action is None
            or self.read_action != self.home_action
            or len(self.s_rep) < 3
            or len(short_pref) != 1
        ):
            return False
        adv_a = short_pref[0]
        if adv_a == self.home_action or adv_a == self.read_action or adv_a < 0 or adv_a >= self.n_actions:
            return False
        self.s_rep = [(), (adv_a,)]
        self.tests = [(self.read_action,)]
        self.rep_rates = [[0.08], [0.92]]
        new_delta: Dict[Tuple[int, int], int] = {}
        for a in range(self.n_actions):
            if a == self.home_action or a == self.read_action:
                new_delta[(0, a)] = 0
                new_delta[(1, a)] = 0
            elif a == adv_a:
                new_delta[(0, a)] = 1
                new_delta[(1, a)] = 1
            else:
                new_delta[(0, a)] = 0
                new_delta[(1, a)] = 1
        self.delta = new_delta
        self.open_classes = {1}
        self.raw_hit_prefix = (adv_a,)
        self.tracked_q = 0 if self.tracked_q == 0 else None
        self.epoch += 1
        return True

    def shortest_path_to_open(self, start_q: Optional[int] = None) -> Optional[List[int]]:
        """BFS shortest action sequence from start_q to any open class in self.delta.
        If start_q is None and self.tracked_q is None (unknown physical cursor), prepends charged home_action.
        """
        if not self.open_classes or not self.s_rep:
            return None
        sq = self.tracked_q if start_q is None else start_q
        prefix_h: List[int] = []
        if sq is None:
            if self.home_action is None:
                return None
            prefix_h = [self.home_action]
            sq = 0
        if sq in self.open_classes:
            return prefix_h
        queue: List[Tuple[int, List[int]]] = [(sq, [])]
        visited: Set[int] = {sq}
        while queue:
            q, path = queue.pop(0)
            for a in range(self.n_actions):
                nq = self.delta.get((q, a))
                if nq is None or nq in visited:
                    continue
                npath = path + [a]
                if nq in self.open_classes:
                    return prefix_h + npath
                visited.add(nq)
                queue.append((nq, npath))
        return None

    def reset_target_belief(self, k_labels: int = M2_K) -> None:
        self.k_labels = k_labels
        self.p_y = [[1.0 / k_labels] * k_labels for _ in range(k_labels)]

    def update_target_belief(self, s_ctx: int, obs: int, eta: float = M2_ETA) -> None:
        """Update target posterior P_y[s_ctx] given non-zero emission obs in 1..K."""
        if obs <= 0 or obs > self.k_labels:
            return
        y_obs = obs - 1
        p_err = eta / (self.k_labels - 1)
        row = [self.p_y[s_ctx][y] * ((1.0 - eta) if y == y_obs else p_err) for y in range(self.k_labels)]
        z = sum(row)
        if z > 0.0:
            self.p_y[s_ctx] = [v / z for v in row]

    def target_eig_open(self, s_ctx: int, eta: float = M2_ETA) -> float:
        """Expected information gain (bits) of reading s_ctx at open state."""
        p_err = eta / (self.k_labels - 1)
        p_o = [
            sum(self.p_y[s_ctx][y] * ((1.0 - eta) if o == y else p_err) for y in range(self.k_labels))
            for o in range(self.k_labels)
        ]
        return max(0.0, ent_bits(p_o) - hk(self.k_labels, eta))

    def mean_target_eig_open(self, eta: float = M2_ETA) -> float:
        """Uniform expected EIG over unknown future context (strictly zero-lookahead)."""
        return sum(self.target_eig_open(sc, eta=eta) for sc in range(self.k_labels)) / self.k_labels

    def predict_accuracy(self, true_law: Tuple[int, ...], eval_to: Sequence[Sequence[int]]) -> float:
        return sum(1 for s in range(len(true_law)) if argmax_order(self.p_y[s], eval_to[s]) == true_law[s]) / len(true_law)

    def to_full_dict(self) -> Dict[str, Any]:
        return {
            "n_actions": self.n_actions,
            "rng": _rng_to_json(self.rng),
            "alpha": self.alpha,
            "depth_cap": self.depth_cap,
            "uncertified_ztest": self.uncertified_ztest,
            "n_screen": self.n_screen,
            "screen_gap": self.screen_gap,
            "use_harmonic_ledger": self.use_harmonic_ledger,
            "last_tick": self.last_tick,
            "last_ev_id": self.last_ev_id,
            "alpha_slot": self.alpha_slot,
            "epoch": self.epoch,
            "unresolved_count": self.unresolved_count,
            "last_disc_reason": self.last_disc_reason,
            "home_action": self.home_action,
            "read_action": self.read_action,
            "raw_hit_prefix": list(self.raw_hit_prefix) if self.raw_hit_prefix is not None else None,
            "s_rep": [list(w) for w in self.s_rep],
            "tests": [list(w) for w in self.tests],
            "rep_rates": [list(r) for r in self.rep_rates],
            "delta": [[q, a, nq] for (q, a), nq in sorted(self.delta.items())],
            "open_classes": sorted(self.open_classes),
            "tracked_q": self.tracked_q,
            "pending_pair": copy.deepcopy(self.pending_pair),
            "cert_log": copy.deepcopy(self.cert_log),
            "alarm": self.alarm.to_dict(),
            "k_labels": self.k_labels,
            "p_y": [list(r) for r in self.p_y],
        }

    @classmethod
    def from_full_dict(cls, d: Dict[str, Any]) -> "OpenQuotientLearner":
        obj = cls(
            n_actions=int(d["n_actions"]),
            rng=_rng_from_json(d["rng"]),
            alpha=float(d["alpha"]),
            depth_cap=d["depth_cap"],
            uncertified_ztest=bool(d["uncertified_ztest"]),
            n_screen=int(d["n_screen"]),
            screen_gap=float(d["screen_gap"]),
            use_harmonic_ledger=bool(d.get("use_harmonic_ledger", True)),
        )
        obj.last_tick = int(d["last_tick"])
        obj.last_ev_id = int(d["last_ev_id"])
        obj.alpha_slot = int(d["alpha_slot"])
        obj.epoch = int(d["epoch"])
        obj.unresolved_count = int(d["unresolved_count"])
        obj.last_disc_reason = str(d.get("last_disc_reason", "none"))
        obj.home_action = d["home_action"]
        obj.read_action = d["read_action"]
        obj.raw_hit_prefix = tuple(d["raw_hit_prefix"]) if d["raw_hit_prefix"] is not None else None
        obj.s_rep = [tuple(w) for w in d["s_rep"]]
        obj.tests = [tuple(w) for w in d["tests"]]
        obj.rep_rates = [list(r) for r in d["rep_rates"]]
        obj.delta = {(int(q), int(a)): int(nq) for q, a, nq in d["delta"]}
        obj.open_classes = set(int(x) for x in d["open_classes"])
        obj.tracked_q = int(d["tracked_q"]) if d["tracked_q"] is not None else None
        obj.pending_pair = copy.deepcopy(d["pending_pair"])
        obj.cert_log = copy.deepcopy(d["cert_log"])
        obj.alarm = CompositeChangepointAlarm.from_dict(d["alarm"])
        obj.k_labels = int(d["k_labels"])
        obj.p_y = [list(r) for r in d["p_y"]]
        return obj


def _run_phase2_inquiry(
    world: HiddenMechanismWorld,
    sseq: Sequence[int],
    learner_mode: str,
    agent: OpenQuotientLearner,
    macro_word: Optional[Tuple[int, ...]],
    exog_period: Optional[int],
    exog_action: int,
    tau: float = M2_TAU,
) -> Tuple[int, int]:
    """Unified per-tick Phase 2 contextual target inquiry over len(sseq) ticks.
    ZERO future context lookahead: each tick t exposes ONLY current sseq[t].
    Exogenous action executes at identical ticks (t > 0 and t % exog_period == 0; e.g. t in {10,20,...,90}) for ALL modes.
    Modes:
      - 'quotient': tracks agent.tracked_q across own & exogenous actions via observe_event; plans BFS shortest path.
      - 'macro_no_track': fixed macro_word + read_action with fair 1-bit dirty flag (prepends home ONLY when disturbed or READ!=HOME).
      - 'direct_search': cold-start Phase 2 search inside the exact same tick & exogenous schedule, with 2-hit confirmation.
    """
    T2 = len(sseq)
    A = world.n_actions
    paid = 0
    reads = 0

    # State for 'quotient'
    plan_q: List[int] = []
    # State for 'macro_no_track'
    macro_plan: List[int] = []
    dirty = False
    at_open = False

    # State for 'direct_search'
    ds_stage = "search"  # "search" | "confirm" | "inquire"
    ds_found_word: Optional[Tuple[int, ...]] = None
    ds_found_home: Optional[int] = None
    ds_found_read: Optional[int] = None
    ds_cands: List[Tuple[Tuple[int, ...], int]] = []
    if learner_mode == "direct_search":
        # L=1 first (honest simple-win on d=1!), then shuffled L=2..4
        l1 = [((), a) for a in range(A)]
        agent.rng.shuffle(l1)
        ds_cands.extend(l1)
        for L in range(2, 5):
            w_list = list(itertools.product(range(A), repeat=L))
            agent.rng.shuffle(w_list)
            for w in w_list:
                ds_cands.append((w[:-1], w[-1]))
    ds_cand_idx = 0
    ds_cur_cand: Optional[Tuple[Tuple[int, ...], int]] = None
    ds_buf: List[int] = []
    ds_retry_cur = False
    ds_first_hit: Optional[Tuple[int, int]] = None  # (s_ctx, obs) buffered until confirmed!
    ds_inq_plan: List[int] = []
    ds_at_open = False

    inactive_arm = (learner_mode != "direct_search" and (agent.home_action is None or agent.read_action is None))
    if learner_mode != "direct_search" and not inactive_arm:
        read_a = agent.read_action
        home_a = agent.home_action
        need_home_after_read = (read_a != home_a)
    else:
        read_a = -1
        home_a = -1
        need_home_after_read = False

    for t in range(T2):
        s_now = sseq[t]
        # Identical exogenous event calendar (t > 0 and t % exog_period == 0, i.e. t in {10,20,...,90}) for EVERY arm!
        if exog_period is not None and t > 0 and (t % exog_period == 0):
            o_ex = world.step(exog_action, s_now)
            if inactive_arm:
                continue
            if learner_mode == "quotient":
                ok_ex = agent.observe_event(world.ticks, world.ticks, exog_action, o_ex)
                check(ok_ex, "Exogenous monotonic intake failed")
                plan_q = []
            elif learner_mode == "macro_no_track":
                dirty = True
                at_open = False
                macro_plan = []
            else:
                dirty = True
                ds_at_open = False
                if ds_stage == "search" and ds_buf and ds_cur_cand is not None:
                    # Retain and cleanly retry interrupted search candidate instead of silently dropping it!
                    ds_retry_cur = True
                ds_buf = []
                ds_inq_plan = []
            continue

        if inactive_arm:
            continue

        if learner_mode == "quotient":
            if not plan_q:
                path = agent.shortest_path_to_open(agent.tracked_q)
                if path is None:
                    continue
                if len(path) == 0:
                    # Already at open class! Decide using CURRENT s_now (zero lookahead!)
                    if agent.target_eig_open(s_now, eta=world.eta) - tau > 1e-15:
                        plan_q = [read_a]
                    else:
                        continue
                else:
                    # Not yet open: decide using UNIFORM expected EIG over unknown future context (zero lookahead!)
                    seq_len = len(path) + 1
                    if t + seq_len <= T2 and agent.mean_target_eig_open(eta=world.eta) - seq_len * tau > 1e-15:
                        plan_q = list(path)
                    else:
                        continue
            a_now = plan_q.pop(0)
            was_open = (agent.tracked_q is not None and agent.tracked_q in agent.open_classes)
            o = agent._step_world(world, a_now, s_now)
            paid += 1
            if a_now == read_a and was_open and o != 0:
                agent.update_target_belief(s_now, o, eta=world.eta)
                reads += 1
        elif learner_mode == "macro_no_track":
            if macro_word is None:
                continue
            if not macro_plan:
                if at_open:
                    # Already prepared and undisturbed: hold at open state for CURRENT s_now (identical to OpenQuotient!)
                    if agent.target_eig_open(s_now, eta=world.eta) - tau > 1e-15:
                        macro_plan = [read_a]
                    else:
                        continue
                else:
                    prefix_home = [home_a] if (dirty or need_home_after_read) else []
                    prep_seq = prefix_home + list(macro_word)
                    if len(prep_seq) == 0:
                        if agent.target_eig_open(s_now, eta=world.eta) - tau > 1e-15:
                            macro_plan = [read_a]
                        else:
                            continue
                    else:
                        seq_len = len(prep_seq) + 1
                        if t + seq_len <= T2 and agent.mean_target_eig_open(eta=world.eta) - seq_len * tau > 1e-15:
                            macro_plan = prep_seq
                        else:
                            continue
            a_now = macro_plan.pop(0)
            o = world.step(a_now, s_now)
            paid += 1
            if a_now == home_a:
                dirty = False
            if not macro_plan:
                if at_open and a_now == read_a:
                    at_open = False
                    if not need_home_after_read:
                        dirty = False
                    if o != 0:
                        agent.update_target_belief(s_now, o, eta=world.eta)
                        reads += 1
                elif (not at_open) and len(macro_word) == 0 and a_now == read_a:
                    if not need_home_after_read:
                        dirty = False
                    if o != 0:
                        agent.update_target_belief(s_now, o, eta=world.eta)
                        reads += 1
                else:
                    at_open = True
        else:
            # 'direct_search': step-by-step cold search (with interrupted-candidate retry) + 2-hit confirmation + open-hold
            if ds_stage in ("search", "confirm"):
                if not ds_buf:
                    if ds_stage == "confirm" and ds_cur_cand is not None:
                        pref, ar = ds_cur_cand
                        ds_buf = ([ar] if (len(pref) > 0 or dirty) else []) + list(pref) + [ar]
                    elif ds_retry_cur and ds_cur_cand is not None:
                        ds_retry_cur = False
                        pref, ar = ds_cur_cand
                        ds_buf = ([ar] if (len(pref) > 0 or dirty) else []) + list(pref) + [ar]
                    else:
                        if ds_cand_idx >= len(ds_cands):
                            continue
                        ds_cur_cand = ds_cands[ds_cand_idx]
                        ds_cand_idx += 1
                        pref, ar = ds_cur_cand
                        ds_buf = ([ar] if (len(pref) > 0 or dirty) else []) + list(pref) + [ar]
                a_now = ds_buf.pop(0)
                o = world.step(a_now, s_now)
                paid += 1
                if not ds_buf and ds_cur_cand is not None:
                    pref, ar = ds_cur_cand
                    if o != 0:
                        dirty = False
                        if ds_stage == "search":
                            ds_stage = "confirm"
                            ds_first_hit = (s_now, o)
                        else:
                            # Confirmed 2nd hit! Now safely update target belief with both confirmed reads
                            if ds_first_hit is not None:
                                agent.update_target_belief(ds_first_hit[0], ds_first_hit[1], eta=world.eta)
                                reads += 1
                            agent.update_target_belief(s_now, o, eta=world.eta)
                            reads += 1
                            ds_found_word = pref
                            ds_found_home = ar
                            ds_found_read = ar
                            ds_at_open = False
                            ds_stage = "inquire"
                    else:
                        # Non-emitting action may have moved physical state (e.g., ADV); force homing before next candidate!
                        dirty = True
                        ds_stage = "search"
                        ds_first_hit = None
            else:
                if ds_found_word is None or ds_found_read is None or ds_found_home is None:
                    continue
                if not ds_inq_plan:
                    if ds_at_open:
                        if agent.target_eig_open(s_now, eta=world.eta) - tau > 1e-15:
                            ds_inq_plan = [ds_found_read]
                        else:
                            continue
                    else:
                        prefix_home = [ds_found_home] if dirty else []
                        prep_seq = prefix_home + list(ds_found_word)
                        if len(prep_seq) == 0:
                            if agent.target_eig_open(s_now, eta=world.eta) - tau > 1e-15:
                                ds_inq_plan = [ds_found_read]
                            else:
                                continue
                        else:
                            seq_len = len(prep_seq) + 1
                            if t + seq_len <= T2 and agent.mean_target_eig_open(eta=world.eta) - seq_len * tau > 1e-15:
                                ds_inq_plan = prep_seq
                            else:
                                continue
                a_now = ds_inq_plan.pop(0)
                o = world.step(a_now, s_now)
                paid += 1
                if a_now == ds_found_home:
                    dirty = False
                if not ds_inq_plan:
                    if ds_at_open and a_now == ds_found_read:
                        ds_at_open = False
                        dirty = False
                        if o != 0:
                            agent.update_target_belief(s_now, o, eta=world.eta)
                            reads += 1
                    elif (not ds_at_open) and len(ds_found_word) == 0 and a_now == ds_found_read:
                        dirty = False
                        if o != 0:
                            agent.update_target_belief(s_now, o, eta=world.eta)
                            reads += 1
                    else:
                        ds_at_open = True
    return paid, reads


def _greedy_minimize_word(
    world: HiddenMechanismWorld,
    home: int,
    read_a: int,
    raw_word: Tuple[int, ...],
    budget_end: int,
) -> Tuple[int, ...]:
    """MinimizeOnly-HitWord baseline: greedy symbol deletion on raw_word requiring ALL 6 completed trials
    (>=2/3 hit rate) within the SAME Phase-1 stream and SAME budget_end cap.
    """
    cur = list(raw_word)
    i = 0
    while i < len(cur):
        cand = cur[:i] + cur[i + 1 :]
        hits = 0
        done = 0
        for _ in range(6):
            if world.ticks + 2 + len(cand) > budget_end:
                break
            world.step(home)
            for a in cand:
                world.step(a)
            hits += 1 if world.step(read_a) != 0 else 0
            done += 1
        if done == 6 and (hits / done) >= (2.0 / 3.0 - 1e-12):
            cur = cand
        else:
            i += 1
    return tuple(cur)


def run_module_2(seed_offset: int) -> None:
    print("\n" + "=" * 78)
    print("MODULE 2: Reset-Free Experience-Born Question Invention & Minimal Interventions")
    print("=" * 78)

    # --- [2A-1] Hidden Depth Chain (d=2,3,4 at eta=0.08; d=3 at eta=0.00) ---
    print("\n--- [2A-1] Hidden Depth Chain (Zero State Names/Count, Permuted Actions, Zero-Lookahead P2, 30 seeds) ---")
    for d, eta in ((2, 0.08), (3, 0.00), (3, 0.08), (4, 0.08)):
        arms = [
            "OpenQuotient-Pullback",
            "MinimizeOnly-HitWord",
            "EraseDist-RawReplay",
            "DepthCap-1Step",
            "FixedZTest5pct-NoLedger",
            "Simple-DirectSearch",
        ]
        stats: Dict[str, Dict[str, List[float]]] = {
            nm: {k: [] for k in ("home_ok", "all_h", "exact_q", "over", "under", "lfr", "p1_act", "ho_clean", "act_clean", "ho_track", "act_track")}
            for nm in arms
        }
        for seed in range(N_SEEDS_MAIN):
            e_rng = derive_rng(seed_offset, f"2A1_d{d}_e{int(eta*100)}_env", seed)
            perm = list(range(3))
            e_rng.shuffle(perm)
            law = M2_PERMS_K4[e_rng.randrange(M2_N_PERMS_K4)]
            sseq = [e_rng.randrange(M2_K) for _ in range(M2_T2_CLEAN)]
            ev_rng = derive_rng(seed_offset, f"2A1_d{d}_e{int(eta*100)}_eval", seed)
            eval_to = [M2_PERMS_K4[ev_rng.randrange(M2_N_PERMS_K4)] for _ in range(M2_K)]

            # 1) OpenQuotient-Pullback discovery (2-stage screen_gap=0.30 + harmonic martingale)
            w_p1 = HiddenMechanismWorld("chain", d, eta, derive_rng(seed_offset, f"2A1_d{d}_e{int(eta*100)}_w1", seed), perm=perm)
            ag_oq = OpenQuotientLearner(3, derive_rng(seed_offset, f"2A1_d{d}_e{int(eta*100)}_pol", seed), screen_gap=0.30)
            ag_oq.discover_mechanism(w_p1, M2_T1_BUDGET)
            p1_ticks_oq = w_p1.ticks
            h_ok, ex_q, ov_s, un_m = evaluate_quotient_graph(w_p1, ag_oq.s_rep, ag_oq.delta, ag_oq.open_classes, ag_oq.home_action)
            _, all_h, lfr_oq, _ = evaluate_cert_audit_log(w_p1, ag_oq.cert_log)
            raw_w = ag_oq.raw_hit_prefix if ag_oq.raw_hit_prefix is not None else ()
            for task_k, exog_p in (("clean", None), ("track", 10)):
                w2 = HiddenMechanismWorld("chain", d, eta, derive_rng(seed_offset, f"2A1_d{d}_e{int(eta*100)}_w2_{task_k}", seed), target_law=law, perm=perm)
                ag_c = OpenQuotientLearner.from_full_dict(ag_oq.to_full_dict())
                ag_c.reset_world_clock()
                ag_c.reset_target_belief(M2_K)
                ag_c.tracked_q = 0
                pa, _ = _run_phase2_inquiry(w2, sseq, "quotient", ag_c, None, exog_p, w2.true_adv_action())
                stats["OpenQuotient-Pullback"][f"ho_{task_k}"].append(100.0 * ag_c.predict_accuracy(law, eval_to))
                stats["OpenQuotient-Pullback"][f"act_{task_k}"].append(float(pa))
            stats["OpenQuotient-Pullback"]["home_ok"].append(float(h_ok))
            stats["OpenQuotient-Pullback"]["all_h"].append(float(all_h))
            stats["OpenQuotient-Pullback"]["exact_q"].append(float(ex_q))
            stats["OpenQuotient-Pullback"]["over"].append(float(ov_s))
            stats["OpenQuotient-Pullback"]["under"].append(float(un_m))
            stats["OpenQuotient-Pullback"]["lfr"].append(float(lfr_oq > 0))
            stats["OpenQuotient-Pullback"]["p1_act"].append(float(p1_ticks_oq))

            # 2) MinimizeOnly-HitWord: continues on the SAME w_p1 stream within the SAME M2_T1_BUDGET cap!
            min_w = _greedy_minimize_word(w_p1, ag_oq.home_action, ag_oq.read_action, raw_w, M2_T1_BUDGET) if ag_oq.home_action is not None else ()
            min_p1_cost = w_p1.ticks
            for task_k, exog_p in (("clean", None), ("track", 10)):
                w2 = HiddenMechanismWorld("chain", d, eta, derive_rng(seed_offset, f"2A1_d{d}_e{int(eta*100)}_w2_{task_k}", seed), target_law=law, perm=perm)
                ag_m = OpenQuotientLearner.from_full_dict(ag_oq.to_full_dict())
                ag_m.reset_world_clock()
                ag_m.reset_target_belief(M2_K)
                pa, _ = _run_phase2_inquiry(w2, sseq, "macro_no_track", ag_m, min_w, exog_p, w2.true_adv_action())
                stats["MinimizeOnly-HitWord"][f"ho_{task_k}"].append(100.0 * ag_m.predict_accuracy(law, eval_to))
                stats["MinimizeOnly-HitWord"][f"act_{task_k}"].append(float(pa))
            stats["MinimizeOnly-HitWord"]["home_ok"].append(float(h_ok))
            stats["MinimizeOnly-HitWord"]["all_h"].append(float(all_h))
            stats["MinimizeOnly-HitWord"]["exact_q"].append(0.0)
            stats["MinimizeOnly-HitWord"]["over"].append(0.0)
            stats["MinimizeOnly-HitWord"]["under"].append(1.0)
            stats["MinimizeOnly-HitWord"]["lfr"].append(0.0)
            stats["MinimizeOnly-HitWord"]["p1_act"].append(float(min_p1_cost))

            # 3) EraseDist-RawReplay (same Phase 1 raw_w, no minimization, fair 1-bit dirty flag)
            for task_k, exog_p in (("clean", None), ("track", 10)):
                w2 = HiddenMechanismWorld("chain", d, eta, derive_rng(seed_offset, f"2A1_d{d}_e{int(eta*100)}_w2_{task_k}", seed), target_law=law, perm=perm)
                ag_e = OpenQuotientLearner.from_full_dict(ag_oq.to_full_dict())
                ag_e.reset_world_clock()
                ag_e.reset_target_belief(M2_K)
                pa, _ = _run_phase2_inquiry(w2, sseq, "macro_no_track", ag_e, raw_w, exog_p, w2.true_adv_action())
                stats["EraseDist-RawReplay"][f"ho_{task_k}"].append(100.0 * ag_e.predict_accuracy(law, eval_to))
                stats["EraseDist-RawReplay"][f"act_{task_k}"].append(float(pa))
            stats["EraseDist-RawReplay"]["home_ok"].append(float(h_ok))
            stats["EraseDist-RawReplay"]["all_h"].append(float(all_h))
            stats["EraseDist-RawReplay"]["exact_q"].append(0.0)
            stats["EraseDist-RawReplay"]["over"].append(0.0)
            stats["EraseDist-RawReplay"]["under"].append(1.0)
            stats["EraseDist-RawReplay"]["lfr"].append(0.0)
            stats["EraseDist-RawReplay"]["p1_act"].append(float(p1_ticks_oq))

            # 4) DepthCap-1Step (pure suffix-depth-1 ablation: identical Stage-1 max_len=5, no pullback > 1)
            w_dc = HiddenMechanismWorld("chain", d, eta, derive_rng(seed_offset, f"2A1_d{d}_e{int(eta*100)}_w1", seed), perm=perm)
            ag_dc = OpenQuotientLearner(3, derive_rng(seed_offset, f"2A1_d{d}_e{int(eta*100)}_pol", seed), depth_cap=1, screen_gap=0.30)
            ag_dc.discover_mechanism(w_dc, M2_T1_BUDGET)
            h_dc, ex_dc, ov_dc, un_dc = evaluate_quotient_graph(w_dc, ag_dc.s_rep, ag_dc.delta, ag_dc.open_classes, ag_dc.home_action)
            _, all_h_dc, lfr_dc, _ = evaluate_cert_audit_log(w_dc, ag_dc.cert_log)
            for task_k, exog_p in (("clean", None), ("track", 10)):
                w2 = HiddenMechanismWorld("chain", d, eta, derive_rng(seed_offset, f"2A1_d{d}_e{int(eta*100)}_w2_{task_k}", seed), target_law=law, perm=perm)
                ag_c = OpenQuotientLearner.from_full_dict(ag_dc.to_full_dict())
                ag_c.reset_world_clock()
                ag_c.reset_target_belief(M2_K)
                ag_c.tracked_q = 0
                pa, _ = _run_phase2_inquiry(w2, sseq, "quotient", ag_c, None, exog_p, w2.true_adv_action())
                stats["DepthCap-1Step"][f"ho_{task_k}"].append(100.0 * ag_c.predict_accuracy(law, eval_to))
                stats["DepthCap-1Step"][f"act_{task_k}"].append(float(pa))
            stats["DepthCap-1Step"]["home_ok"].append(float(h_dc))
            stats["DepthCap-1Step"]["all_h"].append(float(all_h_dc))
            stats["DepthCap-1Step"]["exact_q"].append(float(ex_dc))
            stats["DepthCap-1Step"]["over"].append(float(ov_dc))
            stats["DepthCap-1Step"]["under"].append(float(un_dc))
            stats["DepthCap-1Step"]["lfr"].append(float(lfr_dc > 0))
            stats["DepthCap-1Step"]["p1_act"].append(float(w_dc.ticks))

            # 5) FixedZTest5pct-NoLedger (bundled direct n=12 z-test, alpha=0.05, screen_gap=0.0)
            w_uz = HiddenMechanismWorld("chain", d, eta, derive_rng(seed_offset, f"2A1_d{d}_e{int(eta*100)}_w1", seed), perm=perm)
            ag_uz = OpenQuotientLearner(3, derive_rng(seed_offset, f"2A1_d{d}_e{int(eta*100)}_pol", seed), uncertified_ztest=True, screen_gap=0.0)
            ag_uz.discover_mechanism(w_uz, M2_T1_BUDGET)
            h_uz, ex_uz, ov_uz, un_uz = evaluate_quotient_graph(w_uz, ag_uz.s_rep, ag_uz.delta, ag_uz.open_classes, ag_uz.home_action)
            _, all_h_uz, lfr_uz, _ = evaluate_cert_audit_log(w_uz, ag_uz.cert_log)
            for task_k, exog_p in (("clean", None), ("track", 10)):
                w2 = HiddenMechanismWorld("chain", d, eta, derive_rng(seed_offset, f"2A1_d{d}_e{int(eta*100)}_w2_{task_k}", seed), target_law=law, perm=perm)
                ag_c = OpenQuotientLearner.from_full_dict(ag_uz.to_full_dict())
                ag_c.reset_world_clock()
                ag_c.reset_target_belief(M2_K)
                ag_c.tracked_q = 0
                pa, _ = _run_phase2_inquiry(w2, sseq, "quotient", ag_c, None, exog_p, w2.true_adv_action())
                stats["FixedZTest5pct-NoLedger"][f"ho_{task_k}"].append(100.0 * ag_c.predict_accuracy(law, eval_to))
                stats["FixedZTest5pct-NoLedger"][f"act_{task_k}"].append(float(pa))
            stats["FixedZTest5pct-NoLedger"]["home_ok"].append(float(h_uz))
            stats["FixedZTest5pct-NoLedger"]["all_h"].append(float(all_h_uz))
            stats["FixedZTest5pct-NoLedger"]["exact_q"].append(float(ex_uz))
            stats["FixedZTest5pct-NoLedger"]["over"].append(float(ov_uz))
            stats["FixedZTest5pct-NoLedger"]["under"].append(float(un_uz))
            stats["FixedZTest5pct-NoLedger"]["lfr"].append(float(lfr_uz > 0))
            stats["FixedZTest5pct-NoLedger"]["p1_act"].append(float(w_uz.ticks))

            # 6) Simple-DirectSearch (0 Phase-1 discovery; confirmed direct search inside unified Phase-2 tick/exog loop)
            for task_k, exog_p in (("clean", None), ("track", 10)):
                w2 = HiddenMechanismWorld("chain", d, eta, derive_rng(seed_offset, f"2A1_d{d}_e{int(eta*100)}_w2_{task_k}", seed), target_law=law, perm=perm)
                ag_s = OpenQuotientLearner(3, derive_rng(seed_offset, f"2A1_d{d}_e{int(eta*100)}_sim", seed))
                ag_s.reset_target_belief(M2_K)
                pa, _ = _run_phase2_inquiry(w2, sseq, "direct_search", ag_s, None, exog_p, w2.true_adv_action())
                stats["Simple-DirectSearch"][f"ho_{task_k}"].append(100.0 * ag_s.predict_accuracy(law, eval_to))
                stats["Simple-DirectSearch"][f"act_{task_k}"].append(float(pa))
            for k_z in ("home_ok", "all_h", "exact_q", "over", "lfr", "p1_act"):
                stats["Simple-DirectSearch"][k_z].append(0.0)
            stats["Simple-DirectSearch"]["under"].append(1.0)

        print(f"\n  Depth d={d}, eta={eta:.2f} (T1_cap={M2_T1_BUDGET}, T2={M2_T2_CLEAN}, tau={M2_TAU}):")
        print("    Arm                     | Home/AllH | ExactMinQ (Wilson)  | Ov/Un/LFR | P1Act  | ClnHO% | ClnAct | TrkHO% | TrkAct")
        print("    " + "-" * 114)
        for nm in arms:
            st = stats[nm]
            hok, ahk = int(sum(st["home_ok"])), int(sum(st["all_h"]))
            exq, ovs, unm, lfr = int(sum(st["exact_q"])), int(sum(st["over"])), int(sum(st["under"])), int(sum(st["lfr"]))
            p1a = sum(st["p1_act"]) / N_SEEDS_MAIN
            cho, cac = sum(st["ho_clean"]) / N_SEEDS_MAIN, sum(st["act_clean"]) / N_SEEDS_MAIN
            tho, tac = sum(st["ho_track"]) / N_SEEDS_MAIN, sum(st["act_track"]) / N_SEEDS_MAIN
            no_q = nm in ("MinimizeOnly-HitWord", "EraseDist-RawReplay", "Simple-DirectSearch")
            ex_str = fmt_wilson(exq, N_SEEDS_MAIN) if not no_q else "N/A (no-quotient)"
            ho_str = f"{hok:2d}/{ahk:2d}" if nm != "Simple-DirectSearch" else "  N/A"
            ou_str = f"{ovs:2d}/{unm:2d}/{lfr:2d}" if not no_q else "   N/A"
            print(f"    {nm:23s} | {ho_str:9s} | {ex_str:19s} | {ou_str:9s} | {p1a:6.1f} | {cho:6.2f} | {cac:6.1f} | {tho:6.2f} | {tac:6.1f}")
        ci_trk = fmt_paired_ci(stats["OpenQuotient-Pullback"]["act_track"], stats["MinimizeOnly-HitWord"]["act_track"], " acts")
        ci_tho = fmt_paired_ci(stats["OpenQuotient-Pullback"]["ho_track"], stats["MinimizeOnly-HitWord"]["ho_track"], "%p", prec=2, bounded_span=100.0)
        ci_dc = fmt_paired_ci(stats["OpenQuotient-Pullback"]["ho_clean"], stats["DepthCap-1Step"]["ho_clean"], "%p", prec=2, bounded_span=100.0)
        print(f"    Paired TrkAct(OQ-MinOnly)={ci_trk} | TrkHO(OQ-MinOnly)={ci_tho} | ClnHO(OQ-DepthCap)={ci_dc}")

    # --- [2A-2] Order-Sensitive Non-Commutative World (d=3, A=4) + P2-Branch Reuse ---
    print("\n--- [2A-2] Non-Commutative Order-Sensitive World (d=3, A=4, eta=0.08) + P2-Branch Reuse ---")
    arms_ord = [
        "OpenQuotient-Pullback",
        "MinimizeOnly-SuffixEdit",
        "Blind-Depth2-Search",
        "OrderBlind-BagCounts",
        "DepthCap-1Step",
        "Simple-DirectSearch",
    ]
    st_ord: Dict[str, Dict[str, List[float]]] = {
        nm: {k: [] for k in ("exact_q", "p1_act", "br_acc", "br_exact", "br_act", "br_ho")} for nm in arms_ord
    }
    for seed in range(N_SEEDS_MAIN):
        e_rng = derive_rng(seed_offset, "2A2_order_env", seed)
        perm = list(range(4))
        e_rng.shuffle(perm)
        law = M2_PERMS_K4[e_rng.randrange(M2_N_PERMS_K4)]
        sseq = [e_rng.randrange(M2_K) for _ in range(M2_T2_BRANCH)]
        ev_rng = derive_rng(seed_offset, "2A2_order_eval", seed)
        eval_to = [M2_PERMS_K4[ev_rng.randrange(M2_N_PERMS_K4)] for _ in range(M2_K)]

        # Phase 1 on original order-sensitive world
        w1 = HiddenMechanismWorld("order", 3, M2_ETA, derive_rng(seed_offset, "2A2_w1", seed), perm=perm, branch_alt=False)
        ag_oq = OpenQuotientLearner(4, derive_rng(seed_offset, "2A2_pol", seed))
        ag_oq.discover_mechanism(w1, M2_T1_BUDGET)
        p1_oq_ticks = w1.ticks
        _, ex_q, _, _ = evaluate_quotient_graph(w1, ag_oq.s_rep, ag_oq.delta, ag_oq.open_classes, ag_oq.home_action)
        # In-cap greedy minimization for MinimizeOnly-SuffixEdit
        raw_ord = ag_oq.raw_hit_prefix if ag_oq.raw_hit_prefix is not None else ()
        min_ord = _greedy_minimize_word(w1, ag_oq.home_action, ag_oq.read_action, raw_ord, M2_T1_BUDGET) if ag_oq.home_action is not None else ()
        p1_min_ticks = w1.ticks

        # 1) OpenQuotient-Pullback: probes A actions from each discovered intermediate rep s in s_rep
        w2_oq = HiddenMechanismWorld("order", 3, M2_ETA, derive_rng(seed_offset, "2A2_w2", seed), target_law=law, perm=perm, branch_alt=True)
        ag2 = OpenQuotientLearner.from_full_dict(ag_oq.to_full_dict()); ag2.reset_world_clock(); ag2.reset_target_belief(M2_K)
        pa_oq, acc_oq, exb_oq, ho_oq = _run_p2_branch(w2_oq, sseq, ag2, "quotient_reuse", law, eval_to, min_ord)
        st_ord["OpenQuotient-Pullback"]["exact_q"].append(float(ex_q))
        st_ord["OpenQuotient-Pullback"]["p1_act"].append(float(p1_oq_ticks))
        st_ord["OpenQuotient-Pullback"]["br_acc"].append(float(acc_oq))
        st_ord["OpenQuotient-Pullback"]["br_exact"].append(float(exb_oq))
        st_ord["OpenQuotient-Pullback"]["br_act"].append(float(pa_oq))
        st_ord["OpenQuotient-Pullback"]["br_ho"].append(ho_oq)

        # 2) MinimizeOnly-SuffixEdit: retains minimized word (a1,a2), tries 1-symbol edits (no latent states!)
        w2_se = HiddenMechanismWorld("order", 3, M2_ETA, derive_rng(seed_offset, "2A2_w2", seed), target_law=law, perm=perm, branch_alt=True)
        ag_se = OpenQuotientLearner.from_full_dict(ag_oq.to_full_dict()); ag_se.reset_world_clock(); ag_se.reset_target_belief(M2_K)
        pa_se, acc_se, exb_se, ho_se = _run_p2_branch(w2_se, sseq, ag_se, "suffix_edit", law, eval_to, min_ord)
        st_ord["MinimizeOnly-SuffixEdit"]["exact_q"].append(0.0)
        st_ord["MinimizeOnly-SuffixEdit"]["p1_act"].append(float(p1_min_ticks))
        st_ord["MinimizeOnly-SuffixEdit"]["br_acc"].append(float(acc_se))
        st_ord["MinimizeOnly-SuffixEdit"]["br_exact"].append(float(exb_se))
        st_ord["MinimizeOnly-SuffixEdit"]["br_act"].append(float(pa_se))
        st_ord["MinimizeOnly-SuffixEdit"]["br_ho"].append(ho_se)

        # 3) Blind-Depth2-Search: knows (home, read), searches all depth-2 pairs from home
        w2_mn = HiddenMechanismWorld("order", 3, M2_ETA, derive_rng(seed_offset, "2A2_w2", seed), target_law=law, perm=perm, branch_alt=True)
        ag_mn = OpenQuotientLearner.from_full_dict(ag_oq.to_full_dict()); ag_mn.reset_world_clock(); ag_mn.reset_target_belief(M2_K)
        pa_mn, acc_mn, exb_mn, ho_mn = _run_p2_branch(w2_mn, sseq, ag_mn, "blind_depth2", law, eval_to, min_ord)
        st_ord["Blind-Depth2-Search"]["exact_q"].append(0.0)
        st_ord["Blind-Depth2-Search"]["p1_act"].append(float(p1_oq_ticks))
        st_ord["Blind-Depth2-Search"]["br_acc"].append(float(acc_mn))
        st_ord["Blind-Depth2-Search"]["br_exact"].append(float(exb_mn))
        st_ord["Blind-Depth2-Search"]["br_act"].append(float(pa_mn))
        st_ord["Blind-Depth2-Search"]["br_ho"].append(ho_mn)

        # 4) OrderBlind-BagCounts
        w2_bg = HiddenMechanismWorld("order", 3, M2_ETA, derive_rng(seed_offset, "2A2_w2", seed), target_law=law, perm=perm, branch_alt=True)
        ag_bg = OpenQuotientLearner.from_full_dict(ag_oq.to_full_dict()); ag_bg.reset_world_clock(); ag_bg.reset_target_belief(M2_K)
        pa_bg, acc_bg, exb_bg, ho_bg = _run_p2_branch(w2_bg, sseq, ag_bg, "order_blind_bag", law, eval_to, min_ord)
        st_ord["OrderBlind-BagCounts"]["exact_q"].append(0.0)
        st_ord["OrderBlind-BagCounts"]["p1_act"].append(float(p1_oq_ticks))
        st_ord["OrderBlind-BagCounts"]["br_acc"].append(float(acc_bg))
        st_ord["OrderBlind-BagCounts"]["br_exact"].append(float(exb_bg))
        st_ord["OrderBlind-BagCounts"]["br_act"].append(float(pa_bg))
        st_ord["OrderBlind-BagCounts"]["br_ho"].append(ho_bg)

        # 5) DepthCap-1Step
        w1_dc = HiddenMechanismWorld("order", 3, M2_ETA, derive_rng(seed_offset, "2A2_w1", seed), perm=perm, branch_alt=False)
        ag_dc = OpenQuotientLearner(4, derive_rng(seed_offset, "2A2_pol", seed), depth_cap=1)
        ag_dc.discover_mechanism(w1_dc, M2_T1_BUDGET)
        _, ex_dc, _, _ = evaluate_quotient_graph(w1_dc, ag_dc.s_rep, ag_dc.delta, ag_dc.open_classes, ag_dc.home_action)
        w2_dc = HiddenMechanismWorld("order", 3, M2_ETA, derive_rng(seed_offset, "2A2_w2", seed), target_law=law, perm=perm, branch_alt=True)
        ag_dc.reset_world_clock(); ag_dc.reset_target_belief(M2_K)
        pa_dc, acc_dc, exb_dc, ho_dc = _run_p2_branch(w2_dc, sseq, ag_dc, "depth1_only", law, eval_to, ())
        st_ord["DepthCap-1Step"]["exact_q"].append(float(ex_dc))
        st_ord["DepthCap-1Step"]["p1_act"].append(float(w1_dc.ticks))
        st_ord["DepthCap-1Step"]["br_acc"].append(float(acc_dc))
        st_ord["DepthCap-1Step"]["br_exact"].append(float(exb_dc))
        st_ord["DepthCap-1Step"]["br_act"].append(float(pa_dc))
        st_ord["DepthCap-1Step"]["br_ho"].append(ho_dc)

        # 6) Simple-DirectSearch (0 Phase-1)
        w2_sd = HiddenMechanismWorld("order", 3, M2_ETA, derive_rng(seed_offset, "2A2_w2", seed), target_law=law, perm=perm, branch_alt=True)
        ag_sd = OpenQuotientLearner(4, derive_rng(seed_offset, "2A2_sim", seed)); ag_sd.reset_target_belief(M2_K)
        pa_sd, acc_sd, exb_sd, ho_sd = _run_p2_branch(w2_sd, sseq, ag_sd, "direct_cold", law, eval_to, ())
        st_ord["Simple-DirectSearch"]["exact_q"].append(0.0)
        st_ord["Simple-DirectSearch"]["p1_act"].append(0.0)
        st_ord["Simple-DirectSearch"]["br_acc"].append(float(acc_sd))
        st_ord["Simple-DirectSearch"]["br_exact"].append(float(exb_sd))
        st_ord["Simple-DirectSearch"]["br_act"].append(float(pa_sd))
        st_ord["Simple-DirectSearch"]["br_ho"].append(ho_sd)

    print("    Arm                     | P1 ExactMinQ        | P1Act  | BrAcc | ExactBrOK (Wilson)  | P2Act | P2HO%")
    print("    " + "-" * 102)
    for nm in arms_ord:
        st = st_ord[nm]
        ex_s = fmt_wilson(int(sum(st["exact_q"])), N_SEEDS_MAIN) if nm in ("OpenQuotient-Pullback", "DepthCap-1Step") else "N/A"
        br_a = f"{int(sum(st['br_acc'])):2d}/30"
        br_e = fmt_wilson(int(sum(st["br_exact"])), N_SEEDS_MAIN)
        print(f"    {nm:23s} | {ex_s:19s} | {sum(st['p1_act'])/N_SEEDS_MAIN:6.1f} | {br_a:5s} | {br_e:19s} | {sum(st['br_act'])/N_SEEDS_MAIN:5.1f} | {sum(st['br_ho'])/N_SEEDS_MAIN:6.2f}")
    print(f"    Paired P2Act(OQ-SuffixEdit)={fmt_paired_ci(st_ord['OpenQuotient-Pullback']['br_act'], st_ord['MinimizeOnly-SuffixEdit']['br_act'], ' acts')} | P2Act(OQ-BlindD2)={fmt_paired_ci(st_ord['OpenQuotient-Pullback']['br_act'], st_ord['Blind-Depth2-Search']['br_act'], ' acts')}")

    # --- [2A-3] Separate-Home World (READ != HOME, d=3, A=4, eta=0.08) ---
    print("\n--- [2A-3] Separate-Home World (READ does NOT reset; separate silent HOME, d=3, A=4, eta=0.08) ---")
    sh_hok = sh_ah = sh_inv = sh_nt = sh_exq = sh_ov = sh_un = sh_lfr = 0
    sh_p1, sh_ho = [], []
    for seed in range(N_SEEDS_MAIN):
        e_rng = derive_rng(seed_offset, "2A3_env", seed)
        perm = list(range(4))
        e_rng.shuffle(perm)
        law = M2_PERMS_K4[e_rng.randrange(M2_N_PERMS_K4)]
        sseq = [e_rng.randrange(M2_K) for _ in range(M2_T2_CLEAN)]
        ev_rng = derive_rng(seed_offset, "2A3_eval", seed)
        eval_to = [M2_PERMS_K4[ev_rng.randrange(M2_N_PERMS_K4)] for _ in range(M2_K)]
        w1 = HiddenMechanismWorld("sep_home", 3, M2_ETA, derive_rng(seed_offset, "2A3_w1", seed), perm=perm)
        ag = OpenQuotientLearner(4, derive_rng(seed_offset, "2A3_pol", seed))
        ag.discover_mechanism(w1, M2_T1_BUDGET)
        hok, exq, ovs, unm = evaluate_quotient_graph(w1, ag.s_rep, ag.delta, ag.open_classes, ag.home_action)
        nt_i, ah_i, lfr_i, ninv_i = evaluate_cert_audit_log(w1, ag.cert_log)
        sh_hok += int(hok); sh_ah += int(ah_i); sh_inv += int(ninv_i > 0); sh_nt += int(nt_i == 0)
        sh_exq += int(exq); sh_ov += int(ovs); sh_un += int(unm); sh_lfr += int(lfr_i > 0)
        sh_p1.append(float(w1.ticks))
        w2 = HiddenMechanismWorld("sep_home", 3, M2_ETA, derive_rng(seed_offset, "2A3_w2", seed), target_law=law, perm=perm)
        ag.reset_world_clock(); ag.reset_target_belief(M2_K); ag.tracked_q = 0
        _run_phase2_inquiry(w2, sseq, "quotient", ag, None, None, w2.true_adv_action())
        sh_ho.append(100.0 * ag.predict_accuracy(law, eval_to))
    print(f"    OpenQuotient-Pullback: HomeOK={fmt_wilson(sh_hok, N_SEEDS_MAIN)}, AllH={sh_ah}/30 (InvH={sh_inv}, NoT={sh_nt}), ExactMinQ={fmt_wilson(sh_exq, N_SEEDS_MAIN)}, Ov/Un/LFR={sh_ov}/{sh_un}/{sh_lfr}, P1Act={sum(sh_p1)/N_SEEDS_MAIN:.1f}, P2HO={sum(sh_ho)/N_SEEDS_MAIN:.2f}%")

    # --- [2B] Observational Equivalence (n=80: 3-state vs 6-state Duplicate-Bit; Threshold-Only & Bundled Direct Ablations) & Simple-Wins d=1 ---
    M2_T1_2B = 25000
    print(f"\n--- [2B] Noisy False-Split Audit (n={N_SEEDS_NULL}: 3-State vs 6-State DupBit, eta=0.08, T1_cap={M2_T1_2B}; Matched-Cap Ledger & Bundled Ablations) & d=1 Simple-Wins ---")
    for label, dup_flag in (("3-State Noisy (base)", False), ("6-State Duplicate-Bit", True)):
        for arm_nm, z_flag, sg_val, ledg_flag in (
            ("OpenQuotient-Pullback", False, 0.30, True),
            ("OpenQuotient-Direct", False, 0.0, True),
            ("OpenQuotient-Direct-NoLedger", False, 0.0, False),
            ("FixedZTest5pct-Direct", True, 0.0, False),
        ):
            hok_c = ah_c = inv_c = nt0_c = exq_c = ov_c = un_c = lfr_c = fail_c = exh_c = 0
            tot_tests = tot_unres = 0
            q_sizes = []
            for seed in range(N_SEEDS_NULL):
                e_rng = derive_rng(seed_offset, f"2B_{int(dup_flag)}_env", seed)
                perm = list(range(3))
                e_rng.shuffle(perm)
                w = HiddenMechanismWorld("chain", 3, M2_ETA, derive_rng(seed_offset, f"2B_{int(dup_flag)}_w", seed), dup_bit=dup_flag, perm=perm)
                ag = OpenQuotientLearner(
                    3,
                    derive_rng(seed_offset, f"2B_{int(dup_flag)}_pol", seed),
                    uncertified_ztest=z_flag,
                    screen_gap=sg_val,
                    use_harmonic_ledger=ledg_flag,
                )
                ok_d, _ = ag.discover_mechanism(w, M2_T1_2B)
                hok, exq, ovs, unm = evaluate_quotient_graph(w, ag.s_rep, ag.delta, ag.open_classes, ag.home_action)
                nt_i, ah_i, lfr_i, ninv_i = evaluate_cert_audit_log(w, ag.cert_log)
                hok_c += int(hok); ah_c += int(ah_i); inv_c += int(ninv_i > 0); nt0_c += int(nt_i == 0)
                exq_c += int(exq); ov_c += int(ovs)
                # Count UnM strictly on committed non-empty quotients; separate discovery Fail & budget Exh!
                un_c += int(ok_d and unm)
                lfr_c += int(lfr_i > 0)
                fail_c += int(not ok_d)
                exh_c += int((not ok_d) and ag.last_disc_reason == "budget_exhausted")
                tot_tests += nt_i
                tot_unres += sum(1 for rec in ag.cert_log if rec.get("status") == "unresolved")
                q_sizes.append(len(ag.s_rep))
            print(
                f"    {label:22s} | {arm_nm:28s} | ExactMinQ={fmt_wilson(exq_c, N_SEEDS_NULL)} | OverSplit={fmt_wilson(ov_c, N_SEEDS_NULL)} "
                f"| UnM={un_c:2d} | Fail(Exh)={fail_c:2d}({exh_c:2d}) | LFR={lfr_c:2d} | AllH/Inv/NoT={ah_c:2d}/{inv_c:2d}/{nt0_c:2d} "
                f"| Tests={tot_tests/N_SEEDS_NULL:5.1f} | Unres={tot_unres:3d} | mean|Q|={sum(q_sizes)/N_SEEDS_NULL:.2f}"
            )

    # Simple-Wins d=1 (n=30)
    d1_oq_tot, d1_sd_tot, d1_oq_ho, d1_sd_ho = [], [], [], []
    for seed in range(N_SEEDS_MAIN):
        e_rng = derive_rng(seed_offset, "2B_d1_env", seed)
        perm = list(range(3))
        e_rng.shuffle(perm)
        law = M2_PERMS_K4[e_rng.randrange(M2_N_PERMS_K4)]
        sseq = [e_rng.randrange(M2_K) for _ in range(M2_T2_CLEAN)]
        ev_rng = derive_rng(seed_offset, "2B_d1_eval", seed)
        eval_to = [M2_PERMS_K4[ev_rng.randrange(M2_N_PERMS_K4)] for _ in range(M2_K)]
        w1 = HiddenMechanismWorld("chain", 1, M2_ETA, derive_rng(seed_offset, "2B_d1_w1", seed), perm=perm)
        ag_oq = OpenQuotientLearner(3, derive_rng(seed_offset, "2B_d1_pol", seed))
        ag_oq.discover_mechanism(w1, M2_T1_BUDGET)
        w2a = HiddenMechanismWorld("chain", 1, M2_ETA, derive_rng(seed_offset, "2B_d1_w2", seed), target_law=law, perm=perm)
        ag_oq.reset_world_clock(); ag_oq.reset_target_belief(M2_K); ag_oq.tracked_q = 0
        pa_a, _ = _run_phase2_inquiry(w2a, sseq, "quotient", ag_oq, None, None, w2a.true_adv_action())
        d1_oq_tot.append(float(w1.ticks + pa_a))
        d1_oq_ho.append(100.0 * ag_oq.predict_accuracy(law, eval_to))

        w2b = HiddenMechanismWorld("chain", 1, M2_ETA, derive_rng(seed_offset, "2B_d1_w2", seed), target_law=law, perm=perm)
        ag_sd = OpenQuotientLearner(3, derive_rng(seed_offset, "2B_d1_sim", seed))
        ag_sd.reset_target_belief(M2_K)
        pa_b, _ = _run_phase2_inquiry(w2b, sseq, "direct_search", ag_sd, None, None, w2b.true_adv_action())
        d1_sd_tot.append(float(pa_b))
        d1_sd_ho.append(100.0 * ag_sd.predict_accuracy(law, eval_to))
    print(f"    Honest Simple-Wins (d=1, eta=0.08): OpenQuotient TotAct={sum(d1_oq_tot)/N_SEEDS_MAIN:.1f} (HO {sum(d1_oq_ho)/N_SEEDS_MAIN:.2f}%) vs Simple-DirectSearch TotAct={sum(d1_sd_tot)/N_SEEDS_MAIN:.1f} (HO {sum(d1_sd_ho)/N_SEEDS_MAIN:.2f}%); dTot={fmt_paired_ci(d1_oq_tot, d1_sd_tot, ' acts')}")

    # --- [2C] Irreversible One-Way Trap Boundary (deterministic reachability + 30 random trajectories) ---
    print("\n--- [2C] Irreversible One-Way Trap Boundary (s0 -> s1 <-> s2, deterministic + 30 seeds) ---")
    # Deterministic forced-exit structural non-return check (independent of random seed!)
    wt_det = HiddenMechanismWorld("trap", 3, 0.0, random.Random(0), perm=[0, 1, 2])
    wt_det.step(0)  # Forced exit s0 -> s1
    check(wt_det._left_s0 and wt_det.z == 1, "Deterministic trap exit failed")
    for a_seq in itertools.product(range(3), repeat=4):
        for a_i in a_seq:
            wt_det.step(a_i)
    check(not wt_det.visited_s0_after_exit, "Deterministic trap non-return invariant violated")
    revisit = 0
    left = 0
    for seed in range(N_SEEDS_MAIN):
        rng_t = derive_rng(seed_offset, "2C_trap", seed)
        wt = HiddenMechanismWorld("trap", 3, 0.0, rng_t)
        for _ in range(120):
            wt.step(rng_t.randrange(3))
        if wt._left_s0:
            left += 1
        if wt.visited_s0_after_exit:
            revisit += 1
    # Only enforce the structural non-return invariant; random exit count 'left' is descriptive (GPT P0-1)!
    check(revisit == 0, "Trap non-return invariant violated")
    print(f"    Det forced-exit non-return=PASS | Random(30 seeds): Exited s0={left}/{N_SEEDS_MAIN}, Re-entered s0 after exit={fmt_wilson(revisit, N_SEEDS_MAIN)} (exact reset-free boundary)")


def _run_p2_branch(
    world: HiddenMechanismWorld,
    sseq: Sequence[int],
    agent: OpenQuotientLearner,
    strategy: str,
    law: Tuple[int, ...],
    eval_to: Sequence[Sequence[int]],
    min_word: Tuple[int, ...],
) -> Tuple[int, bool, bool, float]:
    """Phase 2 Branch Discovery + Target Inquiry on Order-Sensitive World (branch_alt=True).
    Zero future lookahead; confirms 2 consecutive hits BEFORE updating p_y;
    returns (paid_actions, accepted_branch, evaluator_verified_exact_branch, accuracy_pct).
    """
    T2 = len(sseq)
    A = world.n_actions
    paid = 0
    t = 0
    found_pref: Optional[Tuple[int, ...]] = None
    if strategy != "direct_cold" and (agent.home_action is None or agent.read_action is None):
        return 0, False, False, 100.0 * agent.predict_accuracy(law, eval_to)
    home_a = agent.home_action if agent.home_action is not None else 0
    read_a = agent.read_action if agent.read_action is not None else 0

    def _probe_cands(cands_list: List[Tuple[Tuple[int, ...], int, int]]) -> Optional[Tuple[Tuple[int, ...], int, int]]:
        nonlocal t, paid
        for pref, ha, ra in cands_list:
            need = 2 + len(pref)
            if t + need > T2:
                break
            world.step(ha, sseq[t]); paid += 1; t += 1
            for a in pref:
                world.step(a, sseq[t]); paid += 1; t += 1
            s1_ctx = sseq[t]
            o1 = world.step(ra, s1_ctx); paid += 1; t += 1
            if o1 != 0 and t + need <= T2:
                # Confirm BEFORE updating p_y so off-state false emissions do not pollute target belief!
                world.step(ha, sseq[t]); paid += 1; t += 1
                for a in pref:
                    world.step(a, sseq[t]); paid += 1; t += 1
                s2_ctx = sseq[t]
                o2 = world.step(ra, s2_ctx); paid += 1; t += 1
                if o2 != 0:
                    agent.update_target_belief(s1_ctx, o1, eta=world.eta)
                    agent.update_target_belief(s2_ctx, o2, eta=world.eta)
                    return pref, ha, ra
        return None

    if strategy == "quotient_reuse" and agent.s_rep:
        cands_q: List[Tuple[Tuple[int, ...], int, int]] = []
        for q, rep_w in enumerate(agent.s_rep):
            if q == 0 or q in agent.open_classes:
                continue
            for a in range(A):
                if a != read_a:
                    cands_q.append((rep_w + (a,), home_a, read_a))
        agent.rng.shuffle(cands_q)
        res = _probe_cands(cands_q)
        if res is not None:
            found_pref, home_a, read_a = res
    elif strategy == "suffix_edit":
        # MinimizeOnly-SuffixEdit: retains minimized word, tries all 1-symbol edits (no latent states, no [0,0] fallback!)
        non_read_a = [a for a in range(A) if a != read_a]
        if len(min_word) == 2:
            base_w = list(min_word)
        elif len(min_word) > 2:
            base_w = list(min_word[-2:])
        elif len(min_word) == 1 and non_read_a:
            base_w = [min_word[0], non_read_a[0]]
        else:
            base_w = []
        seen_se: Set[Tuple[int, ...]] = set()
        cands_se: List[Tuple[Tuple[int, ...], int, int]] = []
        for pos in range(len(base_w)):
            for a in range(A):
                if a == read_a:
                    continue
                nw = tuple(base_w[:pos] + [a] + base_w[pos + 1 :])
                if nw not in seen_se:
                    seen_se.add(nw)
                    cands_se.append((nw, home_a, read_a))
        agent.rng.shuffle(cands_se)
        res = _probe_cands(cands_se)
        if res is not None:
            found_pref, home_a, read_a = res
    elif strategy == "blind_depth2":
        cands_b = [((a1, a2), home_a, read_a) for a1 in range(A) for a2 in range(A) if a1 != read_a and a2 != read_a]
        agent.rng.shuffle(cands_b)
        res = _probe_cands(cands_b)
        if res is not None:
            found_pref, home_a, read_a = res
    elif strategy == "order_blind_bag":
        bags = [((a1, a2), home_a, read_a) for a1 in range(A) for a2 in range(a1, A) if a1 != read_a and a2 != read_a]
        agent.rng.shuffle(bags)
        res = _probe_cands(bags)
        if res is not None:
            found_pref, home_a, read_a = res
    elif strategy == "depth1_only":
        cands_d1 = [((a1,), home_a, read_a) for a1 in range(A) if a1 != read_a]
        agent.rng.shuffle(cands_d1)
        res = _probe_cands(cands_d1)
        if res is not None:
            found_pref, home_a, read_a = res
    elif strategy == "direct_cold":
        cands_dc = [((a1, a2), ar, ar) for a1 in range(A) for a2 in range(A) for ar in range(A)]
        agent.rng.shuffle(cands_dc)
        res = _probe_cands(cands_dc)
        if res is not None:
            found_pref, home_a, read_a = res

    # Evaluator-ONLY exact branch check on the ACTUAL routine (home_a, found_pref, read_a)
    # from ALL reachable states z0 in range(world.d), including post-read reset repeatability!
    exact_branch_ok = False
    if found_pref is not None:
        all_ok = True
        need_h = (home_a != read_a)
        for z0 in range(world.d):
            z_c, _ = world.true_transition(z0, home_a)
            for a in found_pref:
                z_c, _ = world.true_transition(z_c, a)
            z_post, em1 = world.true_transition(z_c, read_a)
            if not em1:
                all_ok = False
                break
            # Check repeated post-acceptance execution from z_post under the same dirty/reset contract
            z_r = z_post
            if need_h:
                z_r, _ = world.true_transition(z_r, home_a)
            for a in found_pref:
                z_r, _ = world.true_transition(z_r, a)
            _, em2 = world.true_transition(z_r, read_a)
            if not em2:
                all_ok = False
                break
        exact_branch_ok = all_ok

    # Unified zero-lookahead per-tick open-hold target inquiry (IDENTICAL rule to [2A-1]!)
    if found_pref is not None:
        need_home_after_read = (home_a != read_a)
        dirty = need_home_after_read
        at_open = False
        inq_plan: List[int] = []
        while t < T2:
            s_now = sseq[t]
            if not inq_plan:
                if at_open:
                    if agent.target_eig_open(s_now, eta=world.eta) - M2_TAU > 1e-15:
                        inq_plan = [read_a]
                    else:
                        t += 1
                        continue
                else:
                    prep_seq = ([home_a] if dirty else []) + list(found_pref)
                    if len(prep_seq) == 0:
                        if agent.target_eig_open(s_now, eta=world.eta) - M2_TAU > 1e-15:
                            inq_plan = [read_a]
                        else:
                            t += 1
                            continue
                    else:
                        seq_len = len(prep_seq) + 1
                        if t + seq_len <= T2 and agent.mean_target_eig_open(eta=world.eta) - seq_len * M2_TAU > 1e-15:
                            inq_plan = prep_seq
                        else:
                            t += 1
                            continue
            a_now = inq_plan.pop(0)
            o = world.step(a_now, s_now)
            paid += 1
            t += 1
            if a_now == home_a:
                dirty = False
            if not inq_plan:
                if at_open and a_now == read_a:
                    at_open = False
                    dirty = need_home_after_read
                    if o != 0:
                        agent.update_target_belief(s_now, o, eta=world.eta)
                elif (not at_open) and len(found_pref) == 0 and a_now == read_a:
                    dirty = need_home_after_read
                    if o != 0:
                        agent.update_target_belief(s_now, o, eta=world.eta)
                else:
                    at_open = True
    return paid, (found_pref is not None), exact_branch_ok, 100.0 * agent.predict_accuracy(law, eval_to)


# ---------------------------------------------------------------------------
# Module 3A: Runtime Depth Expansion & Contraction (Factorized Shifts)
# ---------------------------------------------------------------------------


M3A_Y_HAZARD = 0.008  # Constant target hazard shared identically across ALL arms & ALL reads (pre and post!)


class Closed2StateReversibleObserver:
    """Assumed-density factorized-marginal 16-model deterministic 2-state reset-to-0 Bayesian observer
    on A=3 actions (all (t00, t01, t10, t11) in {0,1}^4 for the 2 non-read actions, knowing read_a=home_a).
    NOT an exact multi-step joint (model, target) filter: each step performs exact 1-step Bayesian
    marginal updates from the current product prior p_mod(m)*prod_s p_y(s,y), discarding cross-step
    model-target correlation.
      - max_probe_len=1: probe-horizon-1 ablation {(), (a0,), (a1,)} (consults t00, t10 only; 4 obs groups).
      - max_probe_len=2: all 7 length <= 2 words including repeated actions (a0,a0), (a1,a1) (consults all 4 bits).
    Includes strict monotonic ev_id/tick intake guard & lossless JSON serialization for [4C].
    """

    def __init__(
        self,
        n_actions: int,
        read_a: int,
        eta: float = M2_ETA,
        rho: float = 0.01,
        y_hazard: float = M3A_Y_HAZARD,
        max_probe_len: int = 1,
    ) -> None:
        self.n_actions = n_actions
        self.read_a = read_a
        self.eta = eta
        self.rho = rho
        self.y_hazard = y_hazard
        check(max_probe_len in (1, 2), f"Closed2State max_probe_len must be 1 or 2, got {max_probe_len}")
        self.max_probe_len = max_probe_len
        self.non_read = [a for a in range(n_actions) if a != read_a]
        check(len(self.non_read) == 2, f"Closed2State expects A=3, got {n_actions}")
        # Full 16 deterministic 2-state reset-to-0 models: (t_a0_0, t_a0_1, t_a1_0, t_a1_1)
        self.models: List[Tuple[int, int, int, int]] = list(itertools.product((0, 1), repeat=4))
        self.n_models = len(self.models)  # 16
        a0, a1 = self.non_read[0], self.non_read[1]
        if max_probe_len == 1:
            self.seq_cands: List[Tuple[int, ...]] = [(), (a0,), (a1,)]
        else:
            self.seq_cands = [(), (a0,), (a1,), (a0, a0), (a0, a1), (a1, a0), (a1, a1)]
        self.p_mod: List[float] = [1.0 / self.n_models] * self.n_models
        self.p_y: List[List[float]] = [[1.0 / M2_K] * M2_K for _ in range(M2_K)]
        self.last_tick = 0
        self.last_ev_id = -1

    def _model_open_after(self, m_idx: int, seq: Tuple[int, ...]) -> int:
        t00, t01, t10, t11 = self.models[m_idx]
        z = 0
        for a in seq:
            if a == self.non_read[0]:
                z = t00 if z == 0 else t01
            else:
                z = t10 if z == 0 else t11
        return z

    def _target_eig(self, s_ctx: int) -> float:
        p_err = self.eta / (M2_K - 1)
        p_o = [sum(self.p_y[s_ctx][y] * ((1.0 - self.eta) if o == y else p_err) for y in range(M2_K)) for o in range(M2_K)]
        return max(0.0, ent_bits(p_o) - hk(M2_K, self.eta))

    def choose_sequence(self, s_ctx: int) -> Tuple[int, ...]:
        """Non-absorbing information-seeking sequence selector: maximizes EIG_model(seq) + P_open(seq)*EIG_target(s)."""
        best_seq = self.seq_cands[1]
        best_val = -1.0
        t_eig = self._target_eig(s_ctx)
        h_closed = h2(self.eta)
        for seq in self.seq_cands:
            p_open = sum(self.p_mod[i] for i in range(self.n_models) if self._model_open_after(i, seq) == 1)
            # Binary emitted-vs-silent mutual information about model state z_end
            # P(emitted | open)=1.0 (H=0), P(emitted | closed)=eta (H=h2(eta))
            p_em = p_open * 1.0 + (1.0 - p_open) * self.eta
            eig_mod = max(0.0, h2(p_em) - (1.0 - p_open) * h_closed)
            val = eig_mod + p_open * t_eig
            if val > best_val + 1e-15:
                best_val = val
                best_seq = seq
        return best_seq

    def observe_read_outcome(self, ev_id: int, tick: int, seq: Tuple[int, ...], s_ctx: int, obs: int) -> bool:
        """Strictly monotonic update guard: rejects ev_id <= last_ev_id or tick <= last_tick (0-delta).
        Computes exact 1-step marginals from the current factorized product prior p_mod * prod_s p_y.
        """
        if ev_id <= self.last_ev_id or tick <= self.last_tick:
            return False
        self.last_ev_id = ev_id
        self.last_tick = tick

        # Advance constant reversible hazards
        self.p_mod = [(1.0 - self.rho) * p + self.rho / self.n_models for p in self.p_mod]
        yh = self.y_hazard
        for s in range(M2_K):
            self.p_y[s] = [(1.0 - yh) * p + yh / M2_K for p in self.p_y[s]]

        p_err = self.eta / (M2_K - 1)
        if obs == 0:
            lik_open = 0.0
            lik_closed = 1.0 - self.eta
        else:
            y_o = obs - 1
            lik_open = sum(self.p_y[s_ctx][y] * ((1.0 - self.eta) if y == y_o else p_err) for y in range(M2_K))
            lik_closed = self.eta / M2_K

        p_open_prior = sum(self.p_mod[i] for i in range(self.n_models) if self._model_open_after(i, seq) == 1)

        # 1-step marginal Bayesian model posterior update
        nw = [self.p_mod[i] * (lik_open if self._model_open_after(i, seq) == 1 else lik_closed) for i in range(self.n_models)]
        zm = sum(nw)
        if zm > 0.0:
            self.p_mod = [v / zm for v in nw]

        # 1-step marginal Bayesian target posterior update (exact given product prior)
        if obs > 0:
            y_o = obs - 1
            row = [
                self.p_y[s_ctx][y]
                * (p_open_prior * ((1.0 - self.eta) if y == y_o else p_err) + (1.0 - p_open_prior) * (self.eta / M2_K))
                for y in range(M2_K)
            ]
            zy = sum(row)
            if zy > 0.0:
                self.p_y[s_ctx] = [v / zy for v in row]
        return True

    def step_and_update(self, world: HiddenMechanismWorld, s_ctx: int) -> int:
        seq = self.choose_sequence(s_ctx)
        acts = 0
        for a in seq:
            world.step(a, s_ctx); acts += 1
        o = world.step(self.read_a, s_ctx); acts += 1
        ok = self.observe_read_outcome(world.ticks, world.ticks, seq, s_ctx, o)
        check(ok, "Closed2State monotonic intake violated")
        return acts

    def predict_accuracy(self, law: Tuple[int, ...], eval_to: Sequence[Sequence[int]]) -> float:
        return sum(1 for s in range(M2_K) if argmax_order(self.p_y[s], eval_to[s]) == law[s]) / M2_K

    def to_full_dict(self) -> Dict[str, Any]:
        return {
            "n_actions": self.n_actions,
            "read_a": self.read_a,
            "eta": self.eta,
            "rho": self.rho,
            "y_hazard": self.y_hazard,
            "max_probe_len": self.max_probe_len,
            "last_tick": self.last_tick,
            "last_ev_id": self.last_ev_id,
            "p_mod": list(self.p_mod),
            "p_y": [list(r) for r in self.p_y],
        }

    @classmethod
    def from_full_dict(cls, d: Dict[str, Any]) -> "Closed2StateReversibleObserver":
        obj = cls(
            n_actions=int(d["n_actions"]),
            read_a=int(d["read_a"]),
            eta=float(d["eta"]),
            rho=float(d["rho"]),
            y_hazard=float(d["y_hazard"]),
            max_probe_len=int(d.get("max_probe_len", 1)),
        )
        obj.last_tick = int(d["last_tick"])
        obj.last_ev_id = int(d["last_ev_id"])
        obj.p_mod = [float(x) for x in d["p_mod"]]
        obj.p_y = [[float(x) for x in r] for r in d["p_y"]]
        return obj


def _run_3a_operational_epoch(
    ag: OpenQuotientLearner,
    w: HiddenMechanismWorld,
    s: int,
) -> Optional[Tuple[int, List[int]]]:
    """Execute ONE live operational epoch in [3A]/[3A-Contract]/Reopen honoring ag.tracked_q.
    Prepend charged home_action whenever tracked_q is None; distinguish None (skip) from [] (already open).
    """
    if ag.read_action is None:
        return None
    cur_path = ag.shortest_path_to_open()
    if cur_path is None:
        return None
    exec_acts: List[int] = []
    for a in cur_path:
        ag._step_world(w, a, s)
        exec_acts.append(a)
    o = ag._step_world(w, ag.read_action, s)
    exec_acts.append(ag.read_action)
    return o, exec_acts


def _score_3a_lifetime(
    shift_d: bool,
    init_exact_q2: bool,
    post_birth_commit: bool,
    life_false_birth: bool,
    ex_end: bool,
    final_n_states: int,
) -> Tuple[bool, bool, bool]:
    """Separate verified 2->3 lifetime birth commits from end-of-life graph exactness (Audit 3/5 GPT P0).
    Returns (birth_ok, false_birth, end_exact_q):
      - birth_ok: requires verified exact initial |Q|==2 (init_exact_q2=True), an actual post-shift
        2->3 revision commit (pre_rev_n==2, ok_rev=True, post_n==3), AND exact final |Q|==3.
        Inherited 3->3 revisions or unverified initializations return birth_ok=False while end_exact_q=True.
      - false_birth: requires an actual lifetime revision commit (ok_rev=True) with |Q|>2 or oversplit;
        inherited Phase-1 oversplits with 0 revisions give false_birth=False while end_exact_q=False.
    """
    birth_ok = bool(shift_d and init_exact_q2 and post_birth_commit and ex_end and final_n_states == 3)
    false_birth = bool((not shift_d) and life_false_birth)
    return birth_ok, false_birth, bool(ex_end)


def run_module_3a(seed_offset: int) -> None:
    print("\n" + "=" * 78)
    print("MODULE 3: Runtime Depth Birth/Contraction [3A] & Lazy Grammar Activation [3B]")
    print("=" * 78)
    print(f"\n--- [3A] Factorized Single-Life Shifts (d=2 init, eta=0.08, unified boundary-blind 160-epoch life, y_haz={M3A_Y_HAZARD}) ---")

    T_PRE_READS = 40
    T_TOT_READS = 160  # 40 pre + 120 post decision epochs, IDENTICAL for ALL 6 arms!
    regimes = [
        ("Depth-Only (d=2->3, R2 eq)", True, False, N_SEEDS_MAIN),
        ("Target-Only (d=2, R2->R2')", False, True, N_SEEDS_MAIN),
        ("Joint-Shift (d=2->3 + R2')", True, True, N_SEEDS_MAIN),
        (f"Stationary (d=2, n={N_SEEDS_NULL})", False, False, N_SEEDS_NULL),
    ]
    arms_3a = [
        "OpenQuotient-BirthRevise",
        "Restart-DirectSearch",
        "Closed-2State-Factored1",
        "Closed-2State-Len2Probes",
        "CatchAll-Hother-Only",
        "Frozen-Quotient",
    ]

    for reg_name, shift_d, shift_r2, n_sd in regimes:
        st: Dict[str, Dict[str, List[float]]] = {
            nm: {k: [] for k in ("pre_fa", "post_det", "birth_ok", "false_birth", "end_q", "post_ho", "post_reads", "post_act")}
            for nm in arms_3a
        }
        init_q2_ok = 0
        for seed in range(n_sd):
            e_rng = derive_rng(seed_offset, f"3A_{reg_name}_env", seed)
            perm = list(range(3))
            e_rng.shuffle(perm)
            law1 = M2_PERMS_K4[e_rng.randrange(M2_N_PERMS_K4)]
            law2 = tuple((x + 1) % M2_K for x in law1) if shift_r2 else law1
            sseq_all = [e_rng.randrange(M2_K) for _ in range(T_TOT_READS)]
            ev_rng = derive_rng(seed_offset, f"3A_{reg_name}_eval", seed)
            eval_to = [M2_PERMS_K4[ev_rng.randrange(M2_N_PERMS_K4)] for _ in range(M2_K)]

            # Common Phase 1 discovery on d=2
            w_init = HiddenMechanismWorld("chain", 2, M2_ETA, derive_rng(seed_offset, f"3A_{reg_name}_w1", seed), perm=perm)
            ag_base = OpenQuotientLearner(3, derive_rng(seed_offset, f"3A_{reg_name}_pol", seed))
            ok_init, _ = ag_base.discover_mechanism(w_init, M2_T1_BUDGET)
            _, ex_init, _, _ = evaluate_quotient_graph(w_init, ag_base.s_rep, ag_base.delta, ag_base.open_classes, ag_base.home_action)
            init_exact_q2 = bool(ok_init and ex_init and len(ag_base.s_rep) == 2)
            init_q2_ok += int(init_exact_q2)
            snap_base = ag_base.to_full_dict()

            for arm_nm in arms_3a:
                # Shared world RNG across paired arms for variance-reduced paired comparisons!
                w = HiddenMechanismWorld("chain", 2, M2_ETA, derive_rng(seed_offset, f"3A_{reg_name}_life_shared", seed), target_law=law1, perm=perm)
                if arm_nm in ("Closed-2State-Factored1", "Closed-2State-Len2Probes"):
                    if not ok_init or ag_base.read_action is None:
                        st[arm_nm]["pre_fa"].append(0.0); st[arm_nm]["post_det"].append(0.0)
                        st[arm_nm]["birth_ok"].append(0.0); st[arm_nm]["false_birth"].append(0.0)
                        st[arm_nm]["end_q"].append(0.0)
                        st[arm_nm]["post_ho"].append(25.0); st[arm_nm]["post_reads"].append(0.0); st[arm_nm]["post_act"].append(0.0)
                        continue
                    mpl = 1 if arm_nm == "Closed-2State-Factored1" else 2
                    c2 = Closed2StateReversibleObserver(3, ag_base.read_action, eta=M2_ETA, rho=0.01, y_hazard=M3A_Y_HAZARD, max_probe_len=mpl)
                    t_start_post = 0
                    p_rds = 0
                    for r_idx, s in enumerate(sseq_all):
                        if r_idx == T_PRE_READS:
                            w.d = 3 if shift_d else 2
                            w.target_law = law2
                            # Preserve physical w.z untouched across unannounced shift!
                            t_start_post = w.ticks
                        c2.step_and_update(w, s)
                        if r_idx >= T_PRE_READS:
                            p_rds += 1
                    st[arm_nm]["pre_fa"].append(0.0)
                    st[arm_nm]["post_det"].append(0.0)
                    st[arm_nm]["birth_ok"].append(0.0)
                    st[arm_nm]["false_birth"].append(0.0)
                    st[arm_nm]["end_q"].append(0.0)
                    st[arm_nm]["post_ho"].append(100.0 * c2.predict_accuracy(law2, eval_to))
                    st[arm_nm]["post_reads"].append(float(p_rds))
                    st[arm_nm]["post_act"].append(float(w.ticks - t_start_post))
                    continue

                ag = OpenQuotientLearner.from_full_dict(snap_base)
                ag.reset_world_clock()
                ag.reset_target_belief(M2_K)
                ag.tracked_q = 0 if (ag.home_action is not None and ag.s_rep) else None
                ag.alarm.reset_epoch(ag.next_alpha())
                pre_fa = False
                post_det = False
                catchall_active = False
                post_birth_commit = False
                life_false_birth = False
                t_start_post = 0
                p_rds = 0

                # ONE UNIFIED BOUNDARY-BLIND LIFE LOOP (epochs 0..159, constant hazard, identical alarm handler!)
                for r_idx, s in enumerate(sseq_all):
                    if r_idx == T_PRE_READS:
                        w.d = 3 if shift_d else 2
                        w.target_law = law2
                        # Preserve physical w.z untouched across unannounced shift!
                        t_start_post = w.ticks

                    # Constant target hazard for EVERY epoch (zero boundary leak!)
                    for sc in range(M2_K):
                        ag.p_y[sc] = [(1.0 - M3A_Y_HAZARD) * p + M3A_Y_HAZARD / M2_K for p in ag.p_y[sc]]

                    if ag.read_action is None:
                        continue

                    if catchall_active:
                        a_rnd = ag.rng.randrange(3)
                        o = ag._step_world(w, a_rnd, s)
                        if r_idx >= T_PRE_READS and a_rnd == ag.read_action:
                            p_rds += 1
                        if o != 0:
                            ag.update_target_belief(s, o)
                        continue

                    res_ep = _run_3a_operational_epoch(ag, w, s)
                    if res_ep is None:
                        continue
                    o, _ = res_ep
                    if r_idx >= T_PRE_READS:
                        p_rds += 1
                    em = 1 if o != 0 else 0
                    if em:
                        ag.update_target_belief(s, o)

                    # Identical alarm handling at EVERY epoch (pre-shift AND post-shift, AND continued after rediscovery!)
                    if arm_nm != "Frozen-Quotient":
                        if ag.alarm.update(em):
                            if r_idx < T_PRE_READS:
                                pre_fa = True
                            else:
                                post_det = True
                            ag.epoch += 1
                            if arm_nm == "CatchAll-Hother-Only":
                                catchall_active = True
                            elif arm_nm in ("OpenQuotient-BirthRevise", "Restart-DirectSearch"):
                                pre_rev_n = len(ag.s_rep)
                                ok_rev, _ = ag.discover_mechanism(
                                    w,
                                    budget_ticks=4500,
                                    reuse_existing=(arm_nm == "OpenQuotient-BirthRevise"),
                                )
                                ag.alarm.reset_epoch(ag.next_alpha())
                                if ok_rev:
                                    if shift_d and r_idx >= T_PRE_READS and pre_rev_n == 2 and len(ag.s_rep) == 3:
                                        post_birth_commit = True
                                    if not shift_d:
                                        _, _, ov_n, _ = evaluate_quotient_graph(w, ag.s_rep, ag.delta, ag.open_classes, ag.home_action)
                                        if len(ag.s_rep) > 2 or ov_n:
                                            life_false_birth = True

                # Evaluate final quotient graph separately from verified 2->3 birth/false-birth commits (Audit 3/5 GPT P0)
                birth_ok = False
                false_birth = False
                end_q = False
                if arm_nm in ("OpenQuotient-BirthRevise", "Restart-DirectSearch"):
                    _, ex_end, _, _ = evaluate_quotient_graph(w, ag.s_rep, ag.delta, ag.open_classes, ag.home_action)
                    birth_ok, false_birth, end_q = _score_3a_lifetime(
                        shift_d, init_exact_q2, post_birth_commit, life_false_birth, ex_end, len(ag.s_rep)
                    )

                st[arm_nm]["pre_fa"].append(float(pre_fa))
                st[arm_nm]["post_det"].append(float(post_det))
                st[arm_nm]["birth_ok"].append(float(birth_ok))
                st[arm_nm]["false_birth"].append(float(false_birth))
                st[arm_nm]["end_q"].append(float(end_q))
                st[arm_nm]["post_ho"].append(100.0 * ag.predict_accuracy(law2, eval_to))
                st[arm_nm]["post_reads"].append(float(p_rds))
                st[arm_nm]["post_act"].append(float(w.ticks - t_start_post))

        print(f"\n  Regime: {reg_name} (InitQ2={init_q2_ok}/{n_sd}):")
        col_b = "BirthOK (Wilson)    " if shift_d else "FalseBirth (Wilson) "
        print(f"    Arm                      | PreFA | PostDet (Wilson)    | {col_b}| EndQ  | PostHO% | PostRd | PostAct")
        print("    " + "-" * 114)
        for nm in arms_3a:
            s_d = st[nm]
            is_c2 = nm in ("Closed-2State-Factored1", "Closed-2State-Len2Probes")
            is_rev = nm in ("OpenQuotient-BirthRevise", "Restart-DirectSearch")
            pfa_s = f"{int(sum(s_d['pre_fa'])):2d}/{n_sd:<2d}" if not is_c2 else " N/A "
            det_s = fmt_wilson(int(sum(s_d["post_det"])), n_sd) if not is_c2 else "N/A (no-alarm)"
            b_k = "birth_ok" if shift_d else "false_birth"
            b_s = fmt_wilson(int(sum(s_d[b_k])), n_sd) if is_rev else "N/A"
            eq_s = f"{int(sum(s_d['end_q'])):2d}/{n_sd:<2d}" if is_rev else " N/A "
            print(f"    {nm:24s} | {pfa_s:5s} | {det_s:19s} | {b_s:19s} | {eq_s:5s} | {sum(s_d['post_ho'])/n_sd:7.2f} | {sum(s_d['post_reads'])/n_sd:6.1f} | {sum(s_d['post_act'])/n_sd:7.1f}")
        if shift_d:
            print(f"    Paired PostAct(BirthRevise - Restart)={fmt_paired_ci(st['OpenQuotient-BirthRevise']['post_act'], st['Restart-DirectSearch']['post_act'], ' acts')}")

    # --- [3A-Contract] Chain-Specific Depth Contraction (d=3->2), Stationary d=3, NoProbe-Keep3 Net Cost, & Reopen (d=3->2->3) ---
    print("\n--- [3A-Contract] Chain-Specific Depth Contraction (d=3->2 vs Stationary d=3 vs NoProbe-Keep3) & Reopen (3->2->3), 30 seeds ---")
    for c_label, do_collapse in (("Collapse d=3->2", True), ("Stationary d=3 (control)", False)):
        c_det = c_q2_exact = 0
        act_con, act_keep, act_nop = [], [], []
        ho_con_l, ho_keep_l, ho_nop_l = [], [], []
        for seed in range(N_SEEDS_MAIN):
            e_rng = derive_rng(seed_offset, f"3AC_{int(do_collapse)}_env", seed)
            perm = list(range(3))
            e_rng.shuffle(perm)
            law = M2_PERMS_K4[e_rng.randrange(M2_N_PERMS_K4)]
            sseq = [e_rng.randrange(M2_K) for _ in range(240)]
            ev_rng = derive_rng(seed_offset, f"3AC_{int(do_collapse)}_eval", seed)
            eval_to = [M2_PERMS_K4[ev_rng.randrange(M2_N_PERMS_K4)] for _ in range(M2_K)]

            w1 = HiddenMechanismWorld("chain", 3, M2_ETA, derive_rng(seed_offset, f"3AC_{int(do_collapse)}_w1", seed), perm=perm)
            ag_b = OpenQuotientLearner(3, derive_rng(seed_offset, f"3AC_{int(do_collapse)}_pol", seed))
            ag_b.discover_mechanism(w1, M2_T1_BUDGET)
            snap = ag_b.to_full_dict()

            for arm_k in ("contract", "keep3_probe", "keep3_noprobe"):
                w = HiddenMechanismWorld("chain", 3, M2_ETA, derive_rng(seed_offset, f"3AC_{int(do_collapse)}_w2_shared", seed), target_law=law, perm=perm)
                ag = OpenQuotientLearner.from_full_dict(snap)
                ag.reset_world_clock()
                ag.reset_target_belief(M2_K)
                ag.tracked_q = 0 if (ag.home_action is not None and ag.s_rep) else None
                path3 = ag.shortest_path_to_open(0)
                path2 = path3[:-1] if (path3 is not None and len(path3) >= 2) else []
                maint_al = CompositeChangepointAlarm(alpha_thr=ag.next_alpha())
                contracted = False
                con_exact_at_commit = False
                acts = 0
                if ag.read_action is not None:
                    for idx, s in enumerate(sseq):
                        if idx == 60 and do_collapse:
                            w.d = 2  # Preserve physical w.z untouched!
                        if arm_k != "keep3_noprobe" and not contracted and path2 and (idx % 5 == 0):
                            if ag.tracked_q != 0 and ag.home_action is not None:
                                ag._step_world(w, ag.home_action, s); acts += 1
                            for a in path2:
                                ag._step_world(w, a, s); acts += 1
                            om = ag._step_world(w, ag.read_action, s); acts += 1
                            em_m = 1 if om != 0 else 0
                            if em_m:
                                ag.update_target_belief(s, om)
                            if arm_k == "contract" and maint_al.update(em_m) and maint_al.ema > 0.5:
                                # Chain-specific contraction rule: set contracted=True ONLY on verified commit!
                                if ag.contract_quotient_to_prefix(tuple(path2)):
                                    ag.alarm.reset_epoch(ag.next_alpha())
                                    contracted = True
                                    _, ex_con_now, _, _ = evaluate_quotient_graph(w, ag.s_rep, ag.delta, ag.open_classes, ag.home_action)
                                    con_exact_at_commit = bool(ex_con_now and len(ag.s_rep) == 2 and (not do_collapse or idx >= 60))
                        res_ep = _run_3a_operational_epoch(ag, w, s)
                        if res_ep is None:
                            continue
                        o, exec_acts = res_ep
                        acts += len(exec_acts)
                        if o != 0:
                            ag.update_target_belief(s, o)
                        if contracted:
                            ag.alarm.update(1 if o != 0 else 0)
                acc = 100.0 * ag.predict_accuracy(law, eval_to)
                if arm_k == "contract":
                    c_det += int(contracted)
                    c_q2_exact += int(con_exact_at_commit if do_collapse else contracted)
                    act_con.append(float(acts))
                    ho_con_l.append(acc)
                elif arm_k == "keep3_probe":
                    act_keep.append(float(acts))
                    ho_keep_l.append(acc)
                else:
                    act_nop.append(float(acts))
                    ho_nop_l.append(acc)
        c_tag = "ConExact(|Q|=2)" if do_collapse else "FalseCon       "
        print(
            f"    {c_label:24s} | {c_tag}={fmt_wilson(c_q2_exact, N_SEEDS_MAIN)} "
            f"| Act(Con/Keep/NoP)={sum(act_con)/N_SEEDS_MAIN:.1f}/{sum(act_keep)/N_SEEDS_MAIN:.1f}/{sum(act_nop)/N_SEEDS_MAIN:.1f} "
            f"| dNet(Con-NoP)={fmt_paired_ci(act_con, act_nop, ' acts')} "
            f"| HO(Con/Keep/NoP)={sum(ho_con_l)/N_SEEDS_MAIN:.2f}/{sum(ho_keep_l)/N_SEEDS_MAIN:.2f}/{sum(ho_nop_l)/N_SEEDS_MAIN:.2f}%"
        )

    # Reopen test: d=3 -> d=2 (idx=60) -> d=3 (idx=200) over 360 reads (verifies BOTH transitions at their exact times!)
    re_con_exact = re_pre_al = re_post_al = re_open_exact = 0
    t_con_list: List[float] = []
    t_re_list: List[float] = []
    for seed in range(N_SEEDS_MAIN):
        e_rng = derive_rng(seed_offset, "3AC_reopen_env", seed)
        perm = list(range(3)); e_rng.shuffle(perm)
        law = M2_PERMS_K4[e_rng.randrange(M2_N_PERMS_K4)]
        sseq = [e_rng.randrange(M2_K) for _ in range(360)]
        w1 = HiddenMechanismWorld("chain", 3, M2_ETA, derive_rng(seed_offset, "3AC_reopen_w1", seed), perm=perm)
        ag = OpenQuotientLearner(3, derive_rng(seed_offset, "3AC_reopen_pol", seed))
        ag.discover_mechanism(w1, M2_T1_BUDGET)
        w = HiddenMechanismWorld("chain", 3, M2_ETA, derive_rng(seed_offset, "3AC_reopen_w2", seed), target_law=law, perm=perm)
        ag.reset_world_clock(); ag.reset_target_belief(M2_K)
        ag.tracked_q = 0 if (ag.home_action is not None and ag.s_rep) else None
        path3 = ag.shortest_path_to_open(0)
        path2 = path3[:-1] if (path3 is not None and len(path3) >= 2) else []
        maint_al = CompositeChangepointAlarm(alpha_thr=ag.next_alpha())
        contracted = False
        con_exact_win = False
        pre_rev_al = False
        post_rev_al = False
        reopened = False
        t_con = -1
        t_re = -1
        if ag.read_action is not None:
            for idx, s in enumerate(sseq):
                if idx == 60:
                    w.d = 2
                elif idx == 200:
                    w.d = 3
                if not contracted and path2 and (idx % 5 == 0):
                    if ag.tracked_q != 0 and ag.home_action is not None:
                        ag._step_world(w, ag.home_action, s)
                    for a in path2:
                        ag._step_world(w, a, s)
                    om = ag._step_world(w, ag.read_action, s)
                    if maint_al.update(1 if om != 0 else 0) and maint_al.ema > 0.5:
                        if ag.contract_quotient_to_prefix(tuple(path2)):
                            ag.alarm.reset_epoch(ag.next_alpha())
                            contracted = True
                            t_con = idx
                            _, ex_c2, _, _ = evaluate_quotient_graph(w, ag.s_rep, ag.delta, ag.open_classes, ag.home_action)
                            con_exact_win = bool(60 <= idx < 200 and ex_c2 and len(ag.s_rep) == 2)
                res_ep = _run_3a_operational_epoch(ag, w, s)
                if res_ep is None:
                    continue
                o, _ = res_ep
                em = 1 if o != 0 else 0
                if contracted and not reopened:
                    if ag.alarm.update(em):
                        if idx < 200:
                            pre_rev_al = True
                        else:
                            post_rev_al = True
                        ag.epoch += 1
                        ok_red, _ = ag.discover_mechanism(w, budget_ticks=4500, reuse_existing=True)
                        ag.alarm.reset_epoch(ag.next_alpha())
                        if ok_red and len(ag.s_rep) >= 3:
                            reopened = True
                            t_re = idx
        re_con_exact += int(con_exact_win)
        re_pre_al += int(pre_rev_al)
        re_post_al += int(post_rev_al)
        if t_con >= 0:
            t_con_list.append(float(t_con))
        if t_re >= 0:
            t_re_list.append(float(t_re))
        _, ex_re, _, _ = evaluate_quotient_graph(w, ag.s_rep, ag.delta, ag.open_classes, ag.home_action)
        re_open_exact += int(con_exact_win and (not pre_rev_al) and reopened and (t_re >= 200) and ex_re and len(ag.s_rep) == 3)
    tc_s = f"{sum(t_con_list)/len(t_con_list):.1f}" if t_con_list else "N/A"
    tr_s = f"{sum(t_re_list)/len(t_re_list):.1f}" if t_re_list else "N/A"
    print(f"    Reopen d=3->2->3 (360r)  | ConExact(60..199)={fmt_wilson(re_con_exact, N_SEEDS_MAIN)} | PreRevAl={re_pre_al}/30 | PostRevAl={re_post_al}/30 | ReopenExact(|Q|=3)={fmt_wilson(re_open_exact, N_SEEDS_MAIN)} | mean(t_con,t_re)=({tc_s},{tr_s})")


# ---------------------------------------------------------------------------
# Module 3B: Contradiction-Triggered Activation Within Supplied Grammar (Study 56 §2.3)
# ---------------------------------------------------------------------------


class PredictiveDeficitEProcess:
    """Harmonic start-time mixture of predictable-probability deficit bets:
        R_n = (1 + beta * (p_n - E_n)) * (R_{n-1} + 1 / (n * (n + 1))),  R_0 = 0,  beta in (0, 1),
        W_n = R_n + 1 / (n + 1),  W_0 = 1.
    Note that R_n itself is NOT a supermartingale (E[R_n | F_{n-1}] = R_{n-1} + 1/(n(n+1)) under E[E_n|F_{n-1}]=p_n);
    the exact nonnegative supermartingale is W_n = R_n + 1/(n+1) (including the unspent harmonic start-time weight).
    Whenever E[E_n | F_{n-1}] >= p_n (including the active Bayesian generative null where E[E_n | F_{n-1}] = p_n),
    E[W_n | F_{n-1}] <= W_{n-1} with W_0 = 1 and R_n <= W_n, so Ville's inequality gives
        P(sup_{n >= 1} R_n >= 1 / alpha_thr) <= P(sup_{n >= 1} W_n >= 1 / alpha_thr) <= alpha_thr.
    Fixed-gate early-learning transients outside the Bayesian generative null are audited empirically (n=80).
    """

    def __init__(self, alpha_thr: float = 0.025, beta: float = 0.7) -> None:
        self.alpha_thr = alpha_thr
        self.thr = 1.0 / alpha_thr
        self.beta = beta
        self.n = 0
        self.r_val = 0.0
        self.w_val = 1.0
        self.fired = False

    def update(self, p_pred: float, emitted: int) -> bool:
        self.n += 1
        f_u = 1.0 + self.beta * (p_pred - float(emitted))
        self.r_val = f_u * (self.r_val + 1.0 / (self.n * (self.n + 1)))
        self.w_val = self.r_val + 1.0 / (self.n + 1)
        if self.r_val >= self.thr:
            self.fired = True
            return True
        return False

    def to_dict(self) -> Dict[str, Any]:
        return {
            "alpha_thr": self.alpha_thr,
            "beta": self.beta,
            "n": self.n,
            "r_val": self.r_val,
            "w_val": self.w_val,
            "fired": self.fired,
        }

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> "PredictiveDeficitEProcess":
        obj = cls(alpha_thr=float(d["alpha_thr"]), beta=float(d["beta"]))
        obj.n = int(d["n"])
        obj.r_val = float(d["r_val"])
        obj.w_val = float(d.get("w_val", obj.r_val + 1.0 / (obj.n + 1)))
        obj.fired = bool(d["fired"])
        return obj


class OpenStructureObserver:
    """Dial-gate observer (d=3, K=3, r=0.80, eta=0.08) supporting:
      - 'lazy_grammar': starts with ONLY {ALIGNED} active! Monitors logical zero-support
        (z_tot_pre == 0.0; inoperative when rho_g > 0 keeps all aligned keys positive) and
        harmonic-ledger predictive-deficit e-process (W_n = R_n + 1/(n+1), slot 1 thr=40.0),
        lazily activating supplied coordinate-projection grammar (SWAPPED) + FLAT_IND.
      - 'eager_full': decisive baseline — ALL 3 families eagerly active from t=0 with identical rho_g!
      - 'flat_fallback': starts {ALIGNED}, on contradiction activates FLAT_IND only (prior 0.2/0.8).
      - 'closed_aligned_rev': reversible hazard within ALIGNED permutations only.
      - 'study56_freeze': reproduces Study 56 §2.3 zero-support freeze + P_y overconfidence.
    Includes strict monotonic tick + ev_id dedup & lossless JSON serialization for [4C].
    """

    def __init__(
        self,
        variant: str,
        act_order: Sequence[int],
        r_emit: float = M3B_R,
        eta_y: float = M3B_ETA,
        tau_act: float = M3B_TAU,
        rho_g: float = 0.002,
        rho_fam: float = 0.003,
        alpha: float = M2_ALPHA,
    ) -> None:
        self.variant = variant
        self.act_order = list(act_order)
        self.r_emit = r_emit
        self.eta_y = eta_y
        self.tau_act = tau_act
        self.rho_g = rho_g
        self.rho_fam = rho_fam
        self.alpha = alpha
        self.alpha_slot = 0

        # Monotonic interface state
        self.last_tick = 0
        self.last_ev_id = -1
        self.hazards_prepared = False
        self.epoch = 1
        self.activated_grammar = (variant == "eager_full")
        self.activation_trigger = "eager" if variant == "eager_full" else "none"
        self.activation_tick = 0 if variant == "eager_full" else -1
        self.contradiction_count = 0

        # Active family set: 0=ALIGNED, 1=SWAPPED, 2=FLAT_IND
        if variant == "eager_full":
            self.active_fams = [0, 1, 2]
            self.p_fam = [1.0 / 3.0, 1.0 / 3.0, 1.0 / 3.0]
        else:
            self.active_fams = [0]
            self.p_fam = [1.0, 0.0, 0.0]

        self.p_aligned = [1.0 / N_GATES3] * N_GATES3
        self.p_swapped = [1.0 / N_GATES3] * N_GATES3
        self.p_flat = [[1.0 / N_CTX3] * N_CTX3 for _ in range(N_CTX3)]
        self.p_y = [[1.0 / K3] * K3 for _ in range(D3)]
        # Charge statistical activation test to slot 1 of the harmonic alpha ledger (alpha_1 = alpha/2 = 0.025)
        self.deficit_eproc = PredictiveDeficitEProcess(alpha_thr=self.next_alpha(), beta=0.7)

    def next_alpha(self) -> float:
        self.alpha_slot += 1
        return self.alpha / (self.alpha_slot * (self.alpha_slot + 1))

    def _key_match_probs(self, ctx: int) -> Tuple[List[float], List[float], List[float]]:
        pa = [sum(self.p_aligned[g] for g in GATES_BY_CTX_KEY_ALIGNED[ctx][k]) for k in range(N_CTX3)]
        ps = [sum(self.p_swapped[g] for g in GATES_BY_CTX_KEY_SWAPPED[ctx][k]) for k in range(N_CTX3)]
        pf = self.p_flat[ctx][:]
        return pa, ps, pf

    def _target_eig(self, s: int) -> float:
        p_err = self.eta_y / (K3 - 1)
        p_o = [sum(self.p_y[s][y] * ((1.0 - self.eta_y) if o == y else p_err) for y in range(K3)) for o in range(K3)]
        return max(0.0, ent_bits(p_o) - hk(K3, self.eta_y))

    def advance_hazards(self) -> None:
        # Gentle target hazard shared across all 5 arms so R2-only shifts can be relearned cleanly
        for s in range(D3):
            self.p_y[s] = [(1.0 - 0.005) * v + 0.005 / K3 for v in self.p_y[s]]
        if self.variant == "study56_freeze":
            # Study 56 §2.3 structural freeze: zero gate/family hazard, closed {ALIGNED} only
            return
        # Identical gate hazard on active families for ALL non-freeze arms
        rg = self.rho_g
        self.p_aligned = [(1.0 - rg) * v + rg / N_GATES3 for v in self.p_aligned]
        if 1 in self.active_fams:
            self.p_swapped = [(1.0 - rg) * v + rg / N_GATES3 for v in self.p_swapped]
        if 2 in self.active_fams:
            for c in range(N_CTX3):
                self.p_flat[c] = [(1.0 - rg) * v + rg / N_CTX3 for v in self.p_flat[c]]
        if len(self.active_fams) > 1:
            rf = self.rho_fam
            n_a = len(self.active_fams)
            tot_a = sum(self.p_fam[i] for i in self.active_fams)
            for i in self.active_fams:
                self.p_fam[i] = (1.0 - rf) * self.p_fam[i] + rf * tot_a / n_a

    def _ensure_tick_hazards(self) -> None:
        """Advance reversible hazards ONCE per tick so choose_action() and update()
        use the bit-identical predictive distribution for the current tick (GPT P0-4).
        """
        if not self.hazards_prepared:
            self.advance_hazards()
            self.hazards_prepared = True

    def choose_action(self, s: int, m: int) -> Optional[int]:
        self._ensure_tick_hazards()
        ctx = s * D3 + m
        pa, ps, pf = self._key_match_probs(ctx)
        p_match = [self.p_fam[0] * pa[k] + self.p_fam[1] * ps[k] + self.p_fam[2] * pf[k] for k in range(N_CTX3)]
        r = self.r_emit
        hr = h2(r)
        t_eig = self._target_eig(s)
        best_k: Optional[int] = None
        best_net = 0.0
        for k in self.act_order:
            pm = p_match[k]
            gate_eig = h2(pm * r) - pm * hr
            # Exact conditional expected target EIG on the tick's post-hazard predictive distribution!
            net = gate_eig + (r * pm) * t_eig - self.tau_act
            if net > best_net + 1e-15:
                best_net = net
                best_k = k
        return best_k

    def _activate_on_contradiction(self, trigger_kind: str, tick: int) -> None:
        if self.activated_grammar:
            return
        self.activated_grammar = True
        self.activation_trigger = trigger_kind
        self.activation_tick = tick
        self.epoch += 1
        # Preserve existing p_aligned posterior intact; initialize ONLY newly activated family priors
        self.p_swapped = [1.0 / N_GATES3] * N_GATES3
        self.p_flat = [[1.0 / N_CTX3] * N_CTX3 for _ in range(N_CTX3)]
        if self.variant == "lazy_grammar":
            self.active_fams = [0, 1, 2]
            self.p_fam = [1.0 / 3.0, 1.0 / 3.0, 1.0 / 3.0]
        elif self.variant == "flat_fallback":
            self.active_fams = [0, 2]
            self.p_fam = [0.2, 0.0, 0.8]

    def update(self, ev_id: int, tick: int, s: int, m: int, action: Optional[int], obs: Optional[int]) -> bool:
        """Strictly monotonic update; rejects ANY ev_id <= last_ev_id or tick <= last_tick (0-delta)."""
        if ev_id <= self.last_ev_id or tick <= self.last_tick:
            return False
        self.last_ev_id = ev_id
        self.last_tick = tick
        self._ensure_tick_hazards()
        self.hazards_prepared = False
        if action is None:
            return True

        ctx = s * D3 + m
        r = self.r_emit
        pa, ps, pf = self._key_match_probs(ctx)
        p_match_cur = self.p_fam[0] * pa[action] + self.p_fam[1] * ps[action] + self.p_fam[2] * pf[action]

        # Contradiction check on the pre-activation post-hazard predictive distribution:
        # (1) Logical structural zero-support (z_tot_pre == 0.0; inoperative under rho_g > 0), OR
        # (2) Predictable-probability deficit e-process charged to harmonic alpha ledger (slot 1: thr=40.0).
        # Expansion is applied AFTER assimilating this tick's observation under the pre-activation model
        # (taking effect on the next tick) so choose_action(), deficit_eproc, and the likelihood update
        # share the bit-identical predictive distribution on EVERY tick (Audit 4 GPT P0-1).
        trigger_to_activate: Optional[str] = None
        if self.variant in ("lazy_grammar", "flat_fallback") and not self.activated_grammar:
            lik_pre = [r * pa[action], r * ps[action], r * pf[action]]
            z_tot_pre = sum(self.p_fam[i] * lik_pre[i] for i in self.active_fams)
            if obs is not None and z_tot_pre == 0.0:
                self.contradiction_count += 1
                trigger_to_activate = "zero_support"
            else:
                p_pred = r * p_match_cur
                emitted_ind = 1 if obs is not None else 0
                if self.deficit_eproc.update(p_pred, emitted_ind):
                    self.contradiction_count += 1
                    trigger_to_activate = "eproc"

        if obs is not None:
            lik = [r * pa[action], r * ps[action], r * pf[action]]
            z_tot = sum(self.p_fam[i] * lik[i] for i in self.active_fams)
            if z_tot <= 0.0:
                if self.variant == "study56_freeze":
                    # Reproduces Study 56 §2.3 bug: leaves P_fam frozen while still overconfidently updating P_y!
                    p_err = self.eta_y / (K3 - 1)
                    ny = [self.p_y[s][y] * ((1.0 - self.eta_y) if y == obs else p_err) for y in range(K3)]
                    zy = sum(ny)
                    if zy > 0.0:
                        self.p_y[s] = [v / zy for v in ny]
            else:
                if 0 in self.active_fams and lik[0] > 0.0:
                    ms = set(GATES_BY_CTX_KEY_ALIGNED[ctx][action])
                    na = [self.p_aligned[g] if g in ms else 0.0 for g in range(N_GATES3)]
                    za = sum(na)
                    if za > 0.0:
                        self.p_aligned = [v / za for v in na]
                if 1 in self.active_fams and lik[1] > 0.0:
                    ms = set(GATES_BY_CTX_KEY_SWAPPED[ctx][action])
                    ns = [self.p_swapped[g] if g in ms else 0.0 for g in range(N_GATES3)]
                    zs = sum(ns)
                    if zs > 0.0:
                        self.p_swapped = [v / zs for v in ns]
                if 2 in self.active_fams and lik[2] > 0.0:
                    self.p_flat[ctx] = [1.0 if k == action else 0.0 for k in range(N_CTX3)]
                nf = [self.p_fam[i] * lik[i] if i in self.active_fams else 0.0 for i in range(3)]
                zf = sum(nf)
                if zf > 0.0:
                    self.p_fam = [v / zf for v in nf]
                p_err = self.eta_y / (K3 - 1)
                ny = [self.p_y[s][y] * ((1.0 - self.eta_y) if y == obs else p_err) for y in range(K3)]
                zy = sum(ny)
                if zy > 0.0:
                    self.p_y[s] = [v / zy for v in ny]
        else:
            # Full non-emission Bayesian likelihood under the pre-activation predictive distribution
            lik = [1.0 - r * pa[action], 1.0 - r * ps[action], 1.0 - r * pf[action]]
            miss = 1.0 - r
            if 0 in self.active_fams:
                ms = set(GATES_BY_CTX_KEY_ALIGNED[ctx][action])
                na = [self.p_aligned[g] * (miss if g in ms else 1.0) for g in range(N_GATES3)]
                za = sum(na)
                if za > 0.0:
                    self.p_aligned = [v / za for v in na]
            if 1 in self.active_fams:
                ms = set(GATES_BY_CTX_KEY_SWAPPED[ctx][action])
                ns = [self.p_swapped[g] * (miss if g in ms else 1.0) for g in range(N_GATES3)]
                zs = sum(ns)
                if zs > 0.0:
                    self.p_swapped = [v / zs for v in ns]
            if 2 in self.active_fams:
                nf_c = [self.p_flat[ctx][k] * (miss if k == action else 1.0) for k in range(N_CTX3)]
                zf_c = sum(nf_c)
                if zf_c > 0.0:
                    self.p_flat[ctx] = [v / zf_c for v in nf_c]
            nf = [self.p_fam[i] * lik[i] if i in self.active_fams else 0.0 for i in range(3)]
            zf = sum(nf)
            if zf > 0.0:
                self.p_fam = [v / zf for v in nf]

        if trigger_to_activate is not None:
            self._activate_on_contradiction(trigger_to_activate, tick)
        return True

    def predict_accuracy(self, true_r2: Sequence[int], eval_to: Sequence[Sequence[int]]) -> float:
        return sum(1 for s in range(D3) if argmax_order(self.p_y[s], eval_to[s]) == true_r2[s]) / D3

    def to_full_dict(self) -> Dict[str, Any]:
        return {
            "variant": self.variant,
            "act_order": list(self.act_order),
            "r_emit": self.r_emit,
            "eta_y": self.eta_y,
            "tau_act": self.tau_act,
            "rho_g": self.rho_g,
            "rho_fam": self.rho_fam,
            "alpha": self.alpha,
            "alpha_slot": self.alpha_slot,
            "last_tick": self.last_tick,
            "last_ev_id": self.last_ev_id,
            "hazards_prepared": self.hazards_prepared,
            "epoch": self.epoch,
            "activated_grammar": self.activated_grammar,
            "activation_trigger": self.activation_trigger,
            "activation_tick": self.activation_tick,
            "contradiction_count": self.contradiction_count,
            "active_fams": list(self.active_fams),
            "p_fam": list(self.p_fam),
            "p_aligned": list(self.p_aligned),
            "p_swapped": list(self.p_swapped),
            "p_flat": [list(r) for r in self.p_flat],
            "p_y": [list(r) for r in self.p_y],
            "deficit_eproc": self.deficit_eproc.to_dict(),
        }

    @classmethod
    def from_full_dict(cls, d: Dict[str, Any]) -> "OpenStructureObserver":
        obj = cls(
            variant=str(d["variant"]),
            act_order=list(d["act_order"]),
            r_emit=float(d["r_emit"]),
            eta_y=float(d["eta_y"]),
            tau_act=float(d["tau_act"]),
            rho_g=float(d["rho_g"]),
            rho_fam=float(d["rho_fam"]),
            alpha=float(d["alpha"]),
        )
        obj.alpha_slot = int(d["alpha_slot"])
        obj.last_tick = int(d["last_tick"])
        obj.last_ev_id = int(d["last_ev_id"])
        obj.hazards_prepared = bool(d.get("hazards_prepared", False))
        obj.epoch = int(d["epoch"])
        obj.activated_grammar = bool(d["activated_grammar"])
        obj.activation_trigger = str(d.get("activation_trigger", "none"))
        obj.activation_tick = int(d.get("activation_tick", -1))
        obj.contradiction_count = int(d["contradiction_count"])
        obj.active_fams = [int(x) for x in d["active_fams"]]
        obj.p_fam = [float(x) for x in d["p_fam"]]
        obj.p_aligned = [float(x) for x in d["p_aligned"]]
        obj.p_swapped = [float(x) for x in d["p_swapped"]]
        obj.p_flat = [[float(x) for x in r] for r in d["p_flat"]]
        obj.p_y = [[float(x) for x in r] for r in d["p_y"]]
        obj.deficit_eproc = PredictiveDeficitEProcess.from_dict(d["deficit_eproc"])
        return obj


def _sample_nonfactored_bijection(rng: random.Random) -> Tuple[int, ...]:
    while True:
        arr = list(range(N_CTX3))
        rng.shuffle(arr)
        tup = tuple(arr)
        if tup not in FACTORED_BIJECTIONS_3:
            return tup


def run_module_3b(seed_offset: int) -> None:
    print("\n--- [3B] Contradiction-Triggered Activation Within Supplied Grammar (Study 56 §2.3, d=3, K=3) ---")
    T_pre, T_post = 90, 180
    regimes = [
        ("ALIGNED->SWAPPED + R2", "swapped", True, N_SEEDS_MAIN),
        ("ALIGNED->BIJECTIVE_FLAT + R2", "flat", True, N_SEEDS_MAIN),
        ("ALIGNED + R2-Only (no fam shift)", "aligned", True, N_SEEDS_MAIN),
        (f"Stationary ALIGNED (n={N_SEEDS_NULL})", "aligned", False, N_SEEDS_NULL),
    ]
    arms = [
        ("OpenStructure-LazyGrammar", "lazy_grammar"),
        ("Eager-FullMenu-Reversible", "eager_full"),
        ("CatchAll-FlatFallback", "flat_fallback"),
        ("Closed-Aligned-Reversible", "closed_aligned_rev"),
        ("Study56-ClosedFreeze", "study56_freeze"),
    ]
    for reg_name, post_fam, shift_r2, n_sd in regimes:
        st: Dict[str, Dict[str, List[float]]] = {
            nm: {k: [] for k in ("fam_ok", "false_act", "pre_act", "trig_z", "trig_e", "post_ho", "post_acts", "tot_acts")} for nm, _ in arms
        }
        for seed in range(n_sd):
            erng = derive_rng(seed_offset, f"3B_{reg_name}_env", seed)
            g_pre = GATE_KEY_ALIGNED[erng.randrange(N_GATES3)]
            r2_pre = PERMS3[erng.randrange(N_PERMS3)]
            if post_fam == "swapped":
                while True:
                    g_post = GATE_KEY_SWAPPED[erng.randrange(N_GATES3)]
                    if g_post != g_pre:
                        break
                true_fam_idx = 1
            elif post_fam == "flat":
                g_post = _sample_nonfactored_bijection(erng)
                true_fam_idx = 2
            else:
                g_post = g_pre
                true_fam_idx = 0
            r2_post = tuple((x + 1) % K3 for x in r2_pre) if shift_r2 else r2_pre
            ctxs = [(erng.randrange(D3), erng.randrange(D3)) for _ in range(T_pre + T_post)]
            draws = [(erng.random(), erng.random(), erng.randrange(K3 - 1)) for _ in range(T_pre + T_post)]
            prng = derive_rng(seed_offset, f"3B_{reg_name}_pol", seed)
            act_ord = list(range(N_CTX3))
            prng.shuffle(act_ord)
            evrng = derive_rng(seed_offset, f"3B_{reg_name}_eval", seed)
            eval_to = [PERMS3[evrng.randrange(N_PERMS3)] for _ in range(D3)]

            for nm, var in arms:
                obs_f = OpenStructureObserver(var, act_ord)
                p_acts = 0
                t_acts = 0
                for t_idx in range(T_pre + T_post):
                    tick = t_idx + 1
                    s, m = ctxs[t_idx]
                    g_cur = g_pre if tick <= T_pre else g_post
                    r2_cur = r2_pre if tick <= T_pre else r2_post
                    a = obs_f.choose_action(s, m)
                    if a is not None:
                        t_acts += 1
                        if tick > T_pre:
                            p_acts += 1
                        u_em, u_no, u_alt = draws[t_idx]
                        ctx = s * D3 + m
                        if a == g_cur[ctx] and u_em < M3B_R:
                            y_t = r2_cur[s]
                            if u_no < M3B_ETA:
                                y_out = u_alt + (1 if u_alt >= y_t else 0)
                            else:
                                y_out = y_t
                            o_val: Optional[int] = y_out
                        else:
                            o_val = None
                    else:
                        o_val = None
                    obs_f.update(ev_id=tick, tick=tick, s=s, m=m, action=a, obs=o_val)
                pred_fam = max(range(3), key=lambda i: obs_f.p_fam[i])
                st[nm]["fam_ok"].append(float(pred_fam == true_fam_idx))
                st[nm]["false_act"].append(float(obs_f.activated_grammar and post_fam == "aligned"))
                st[nm]["pre_act"].append(float(obs_f.activated_grammar and 0 < obs_f.activation_tick <= T_pre))
                st[nm]["trig_z"].append(float(obs_f.activation_trigger == "zero_support"))
                st[nm]["trig_e"].append(float(obs_f.activation_trigger == "eproc"))
                st[nm]["post_ho"].append(100.0 * obs_f.predict_accuracy(r2_post, eval_to))
                st[nm]["post_acts"].append(float(p_acts))
                st[nm]["tot_acts"].append(float(t_acts))

        print(f"\n  Regime: {reg_name} (T_pre={T_pre}, T_post={T_post}):")
        col_f = "FamID (Wilson)      " if post_fam != "aligned" else "FalseActiv (Wilson) "
        print(f"    Arm                        | {col_f}| PreAct | Trig(Z,E)  | PostHO% | PostAct | TotAct")
        print("    " + "-" * 102)
        for nm, _ in arms:
            sd_d = st[nm]
            is_lazy = nm in ("OpenStructure-LazyGrammar", "CatchAll-FlatFallback")
            if post_fam != "aligned":
                f_s = fmt_wilson(int(sum(sd_d["fam_ok"])), n_sd)
            else:
                f_s = fmt_wilson(int(sum(sd_d["false_act"])), n_sd) if is_lazy else "N/A"
            pa_s = f"{int(sum(sd_d['pre_act'])):2d}/{n_sd:<2d}" if is_lazy else "  N/A "
            tr_s = f"Z={int(sum(sd_d['trig_z'])):d},E={int(sum(sd_d['trig_e'])):d}" if is_lazy else "   N/A    "
            print(f"    {nm:26s} | {f_s:19s} | {pa_s:6s} | {tr_s:10s} | {sum(sd_d['post_ho'])/n_sd:7.2f} | {sum(sd_d['post_acts'])/n_sd:7.1f} | {sum(sd_d['tot_acts'])/n_sd:6.1f}")
        if post_fam != "aligned":
            c_ea = fmt_paired_ci(st["OpenStructure-LazyGrammar"]["post_ho"], st["Eager-FullMenu-Reversible"]["post_ho"], "%p", prec=2, bounded_span=100.0)
            c_fl = fmt_paired_ci(st["OpenStructure-LazyGrammar"]["post_acts"], st["CatchAll-FlatFallback"]["post_acts"], " acts")
            print(f"    Paired dHO(Lazy - Eager)={c_ea} | dPostAct(Lazy - FlatFallback)={c_fl}")


# ---------------------------------------------------------------------------
# Module 4: Value Trichotomy (3x2), Vigilance Bounds (6-Arm), & 1:1 Audits
# ---------------------------------------------------------------------------


def _sim_read_decoy_4a(objective: str, rho_y: float, true_m: int, seed_offset: int, seed: int) -> Tuple[int, float, int]:
    """Single-action READ(0) vs DECOY(1) mode world (K=3, r=0.80, eta=0.08, T=60, tau=0.12)."""
    rng = derive_rng(seed_offset, f"4A1_r{int(rho_y*1000)}_m{true_m}", seed)
    K, r, eta, tau, T = 3, 0.80, 0.08, 0.12, 60
    y_true = rng.randrange(K)
    # Exact 6-state joint belief P(m in {0,1}, y in {0,1,2})
    P = [1.0 / 6.0] * 6
    acts = 0
    for _t in range(T):
        # 1-tick target refresh on world & filter
        if rng.random() < rho_y:
            y_true = rng.randrange(K)
        if rho_y > 0.0:
            np_ = [0.0] * 6
            for m in (0, 1):
                sm = sum(P[m * K + y] for y in range(K))
                for y in range(K):
                    np_[m * K + y] = (1.0 - rho_y) * P[m * K + y] + rho_y * sm / K
            P = np_
        # Compute score under objective:
        # 'myopic': I(M, Y_t; O_t)
        # 'survival': I(M, Y_{t+1}; O_t)
        # 'control_voi': since Y_t affects NO immediate reward in READ/DECOY, equals I(M, Y_{t+1}; O_t)
        p_o = [0.0] * (K + 1)
        p_my_o = [[0.0] * 6 for _ in range(K + 1)]
        p_my1_o = [[0.0] * 6 for _ in range(K + 1)]
        for m in (0, 1):
            for y in range(K):
                w0 = P[m * K + y]
                for o in range(K + 1):
                    if o == 0:
                        po = 1.0 - r
                    elif m == 1:
                        po = r / K
                    else:
                        po = r * ((1.0 - eta) if (o - 1 == y) else eta / (K - 1))
                    w = w0 * po
                    p_o[o] += w
                    p_my_o[o][m * K + y] += w
                    for yn in range(K):
                        tr = (1.0 - rho_y) * (1.0 if yn == y else 0.0) + rho_y / K
                        p_my1_o[o][m * K + yn] += w * tr
        h_now = ent_bits(P)
        # Marginal over (M, Y_{t+1}) before O_t
        p_next = [0.0] * 6
        for m in (0, 1):
            sm = sum(P[m * K + y] for y in range(K))
            for yn in range(K):
                p_next[m * K + yn] = (1.0 - rho_y) * P[m * K + yn] + rho_y * sm / K
        h_next = ent_bits(p_next)
        h_cond_now = sum(p_o[o] * ent_bits([v / p_o[o] for v in p_my_o[o]]) for o in range(K + 1) if p_o[o] > 0.0)
        h_cond_nxt = sum(p_o[o] * ent_bits([v / p_o[o] for v in p_my1_o[o]]) for o in range(K + 1) if p_o[o] > 0.0)
        score = (h_now - h_cond_now) if objective == "myopic" else (h_next - h_cond_nxt)
        if score - tau > 1e-15:
            acts += 1
            if rng.random() < r:
                if true_m == 1:
                    obs_i = 1 + rng.randrange(K)
                else:
                    if rng.random() < eta:
                        alt = rng.randrange(K - 1)
                        obs_i = 1 + (alt + (1 if alt >= y_true else 0))
                    else:
                        obs_i = 1 + y_true
            else:
                obs_i = 0
            z = p_o[obs_i]
            if z > 0.0:
                P = [v / z for v in p_my_o[obs_i]]
    p_true = sum(P[true_m * K + y] for y in range(K))
    p_other = 1.0 - p_true
    pred_ok = 1 if (p_true > p_other + 1e-15 or (abs(p_true - p_other) <= 1e-15 and true_m == 0)) else 0
    return pred_ok, p_true, acts


def _sim_door_4a(objective: str, seed_offset: int, seed: int) -> Tuple[float, float, int]:
    """Gift II Ephemeral Door World (rho_X=1.0, eta=0.05, T=60, read cost tau=0.20, door reward=1.0)."""
    rng = derive_rng(seed_offset, "4A2_door", seed)
    eta, tau, T = 0.05, 0.20, 60
    opens = 0
    reads = 0
    for _t in range(T):
        x_true = rng.randrange(2)  # Fresh i.i.d. uniform key every tick (I(Z_{t+1}; O_t) = 0!)
        # Exact scores:
        # 'myopic': I(X_t; O_t) = 1 - h2(eta) = 0.7136 bits > 0.20
        # 'survival': I(Z_{t+1}; O_t) = 0.0 < 0.20
        # 'control_voi': expected immediate door reward gain = (1 - 2*eta)/2 = 0.45 > 0.20
        if objective == "myopic":
            score = 1.0 - h2(eta)
        elif objective == "survival":
            score = 0.0
        else:
            score = (1.0 - 2.0 * eta) / 2.0
        if score - tau > 1e-15:
            reads += 1
            o = (1 - x_true) if rng.random() < eta else x_true
            u = o
        else:
            u = rng.randrange(2)
        if u == x_true:
            opens += 1
    net_val = (opens - tau * reads) / T
    return 100.0 * opens / T, net_val, reads


def _sim_vigilance_4b(schedule: str, t0: Optional[int], r: float, T: int, seed_offset: int, seed: int) -> Tuple[int, Optional[int]]:
    """Simulate 6 vigilance schedules on one-sided silent witness world (common r=0.80, T=2000)."""
    rng = derive_rng(seed_offset, f"4B1_{schedule}_t{t0}", seed)
    checks = 0
    det_lat: Optional[int] = None
    quad_set = {k * k for k in range(1, math.isqrt(T) + 2)}
    doub_set = {1 << k for k in range(25) if (1 << k) <= T}
    # Exact 8-state joint HMM over (rho_i, shifted in {0,1}) for hierarchical arms
    rhos = (0.0, 0.0005, 0.005, 0.05)
    n_r = len(rhos)
    p_q = [1.0 / n_r] * n_r
    p_s = [0.0] * n_r
    rho_meta = 0.0005 if schedule == "Hier-MetaFloor" else 0.0
    # OpenLoop-SqrtGap (deterministic open-loop calendar schedule matching Gift III rho_hat = 1/(t+2))
    next_sqrt_t = 1
    for t in range(1, T + 1):
        do_chk = False
        if schedule == "Uniform-Fixed(P=20)":
            do_chk = (t % 20 == 0)
        elif schedule == "Quadratic-Sparse(k^2)":
            do_chk = (t in quad_set)
        elif schedule == "OpenLoop-SqrtGap":
            if t >= next_sqrt_t:
                do_chk = True
                rho_hat = 1.0 / (t + 2.0)
                gap = max(1, int(round(1.8 / math.sqrt(rho_hat))))
                next_sqrt_t = t + gap
        elif schedule == "Doubling-Gap(2^k)":
            do_chk = (t in doub_set)
        elif schedule in ("Hier-FixedThr-NoFloor", "Hier-MetaFloor"):
            if rho_meta > 0.0:
                sq = sum(p_q)
                ss = sum(p_s)
                p_q = [(1.0 - rho_meta) * x + rho_meta * sq / n_r for x in p_q]
                p_s = [(1.0 - rho_meta) * x + rho_meta * ss / n_r for x in p_s]
            nq = [p_q[i] * (1.0 - rhos[i]) for i in range(n_r)]
            ns = [p_s[i] + p_q[i] * rhos[i] for i in range(n_r)]
            p_q, p_s = nq, ns
            if sum(p_s) >= 0.08:
                do_chk = True
        if do_chk:
            checks += 1
            if t0 is not None and t >= t0 and rng.random() < r:
                det_lat = t - t0
                break
            elif schedule in ("Hier-FixedThr-NoFloor", "Hier-MetaFloor"):
                p_s = [x * (1.0 - r) for x in p_s]
                z = sum(p_q) + sum(p_s)
                p_q = [x / z for x in p_q]
                p_s = [x / z for x in p_s]
    return checks, det_lat


def run_module_4(seed_offset: int) -> None:
    print("\n" + "=" * 78)
    print("MODULE 4: Value Trichotomy (3x2), Vigilance Bounds (6-Arm) & 1:1 Class Audits")
    print("=" * 78)

    # --- [4A] Full 3-Objective x 2-World Separation Matrix ---
    print("\n--- [4A] Information-Value Trichotomy: Full 3-Objective x 2-World Matrix (30 seeds) ---")
    objs = [("Myopic-EIG", "myopic"), ("Pure-Survival-EIG", "survival"), ("Control-Aware-VOI", "control_voi")]
    print("  World 4A-1: READ vs DECOY (K=3, r=0.80, eta=0.08, T=60, tau=0.12; no immediate Y_t payoff):")
    print("    Regime                  | Objective          | ModeID (Wilson)     | P(trueM) | Acts")
    print("    " + "-" * 85)
    for r_lbl, rh in (("Persistent (rho=0.002)", 0.002), ("IID-Redraw (rho=1.000)", 1.0)):
        for nm, key in objs:
            ok_c = 0
            ps, acs = [], []
            for seed in range(N_SEEDS_MAIN):
                tm = seed % 2  # Balanced 15 READ / 15 DECOY strata
                ok, pt, ac = _sim_read_decoy_4a(key, rh, tm, seed_offset, seed)
                ok_c += ok; ps.append(pt); acs.append(float(ac))
            print(f"    {r_lbl:23s} | {nm:18s} | {fmt_wilson(ok_c, N_SEEDS_MAIN):19s} | {sum(ps)/N_SEEDS_MAIN:8.4f} | {sum(acs)/N_SEEDS_MAIN:5.1f}")

    print("\n  World 4A-2: Ephemeral Control Door (rho_X=1.0, eta=0.05, T=60, read tau=0.20, door reward=1.0):")
    print("    Objective          | DoorOpen% | NetPayoff/Tick | Reads")
    print("    " + "-" * 58)
    door_res: Dict[str, List[float]] = {}
    for nm, key in objs:
        ops, nets, rds = [], [], []
        for seed in range(N_SEEDS_MAIN):
            op, nv, rd = _sim_door_4a(key, seed_offset, seed)
            ops.append(op); nets.append(nv); rds.append(float(rd))
        door_res[nm] = ops
        print(f"    {nm:18s} | {sum(ops)/N_SEEDS_MAIN:9.2f} | {sum(nets)/N_SEEDS_MAIN:14.4f} | {sum(rds)/N_SEEDS_MAIN:5.1f}")
    print(f"    Paired DoorOpen(Control - Survival)={fmt_paired_ci(door_res['Control-Aware-VOI'], door_res['Pure-Survival-EIG'], '%p', prec=2)}")

    # --- [4B-1] 6-Arm Vigilance Comparison at Common r=0.80 (T=2000) ---
    print("\n--- [4B-1] Vigilance Schedules at Common r=0.80 (T=2,000, Stationary + Early t0=200 + Late t0=1,500) ---")
    scheds = [
        "Uniform-Fixed(P=20)",
        "Quadratic-Sparse(k^2)",
        "OpenLoop-SqrtGap",
        "Hier-FixedThr-NoFloor",
        "Hier-MetaFloor",
        "Doubling-Gap(2^k)",
    ]
    print("    Schedule               | StatChk | E200 Det (Wilson)   | E200 Cens/Hit  | L1500 Det (Wilson)  | L1500 Cens/Hit")
    print("    " + "-" * 112)
    for sc in scheds:
        st_c = [_sim_vigilance_4b(sc, None, 0.80, 2000, seed_offset, s)[0] for s in range(N_SEEDS_MAIN)]
        e_l = [_sim_vigilance_4b(sc, 200, 0.80, 2000, seed_offset, s)[1] for s in range(N_SEEDS_MAIN)]
        l_l = [_sim_vigilance_4b(sc, 1500, 0.80, 2000, seed_offset, s)[1] for s in range(N_SEEDS_MAIN)]
        e_hits = [x for x in e_l if x is not None]
        l_hits = [x for x in l_l if x is not None]
        e_cens = sum(x if x is not None else 1800 for x in e_l) / N_SEEDS_MAIN
        l_cens = sum(x if x is not None else 500 for x in l_l) / N_SEEDS_MAIN
        e_hit_s = f"{sum(e_hits)/len(e_hits):5.1f}" if e_hits else "  N/A"
        l_hit_s = f"{sum(l_hits)/len(l_hits):5.1f}" if l_hits else "  N/A"
        print(
            f"    {sc:22s} | {sum(st_c)/N_SEEDS_MAIN:7.1f} | {fmt_wilson(len(e_hits), N_SEEDS_MAIN):19s} | {e_cens:6.1f}/{e_hit_s:5s}   | "
            f"{fmt_wilson(len(l_hits), N_SEEDS_MAIN):19s} | {l_cens:6.1f}/{l_hit_s:5s}"
        )

    # --- [4B-2] Repeat-Read vs Fresh-Sites Hazard Identification (rho in {0.02, 0.50}, eta=0.08, T=120) ---
    print("\n--- [4B-2] Repeat-Read vs Fresh-Sites Hazard Identification (rho in {0.02, 0.50}, eta=0.08, T=120, 30 seeds) ---")
    eta_rr = 0.08
    p_coinc = {rh: 0.5 * (1.0 + ((1.0 - 2.0 * eta_rr) ** 2) * (1.0 - rh)) for rh in (0.02, 0.50)}
    for proto in ("Repeat-Read-Pairs (dt=1)", "Fresh-Sites-Only (TV=0)"):
        ok_id = 0
        p_post_l = []
        for seed in range(N_SEEDS_MAIN):
            true_rho = 0.02 if (seed % 2 == 0) else 0.50
            rng_r = derive_rng(seed_offset, f"4B2_{proto}", seed)
            lp = {0.02: 0.0, 0.50: 0.0}
            if proto.startswith("Repeat"):
                for _ in range(60):
                    y0 = rng_r.randrange(2)
                    y1 = rng_r.randrange(2) if rng_r.random() < true_rho else y0
                    o0 = (1 - y0) if rng_r.random() < eta_rr else y0
                    o1 = (1 - y1) if rng_r.random() < eta_rr else y1
                    same = (o0 == o1)
                    for rh in (0.02, 0.50):
                        pc = p_coinc[rh]
                        lp[rh] += math.log(pc if same else (1.0 - pc))
            else:
                for _ in range(120):
                    y = rng_r.randrange(2)
                    _o = (1 - y) if rng_r.random() < eta_rr else y
                    for rh in (0.02, 0.50):
                        lp[rh] += math.log(0.5)
            mx = max(lp.values())
            w_02 = math.exp(lp[0.02] - mx)
            w_50 = math.exp(lp[0.50] - mx)
            p_true = (w_02 if true_rho == 0.02 else w_50) / (w_02 + w_50)
            p_post_l.append(p_true)
            pred = 0.02 if w_02 > w_50 + 1e-15 else (0.50 if w_50 > w_02 + 1e-15 else 0.02)
            if pred == true_rho:
                ok_id += 1
        print(f"    {proto:25s} | RhoID={fmt_wilson(ok_id, N_SEEDS_MAIN)} | P(trueRho)={sum(p_post_l)/N_SEEDS_MAIN:.4f}")

    # --- [4C] Deterministic Software Regression Suite (fixed audit_offset=9999; NOT held-out statistical evidence) ---
    AUDIT_4C_OFFSET = 9999
    print(f"\n--- [4C] Deterministic Software Regression Suite (fixed audit_offset={AUDIT_4C_OFFSET}; NOT held-out statistical evidence) ---")

    # [Class 1] OpenQuotientLearner: 0-delta guards + standalone mid-pair resume (rejection & exhaustion under fixed budget_end)
    # + stationary no-revision 5k footprint + Opus P0-2 / GPT P0 #3/#5 failure regressions
    w_a1 = HiddenMechanismWorld("chain", 3, 0.0, derive_rng(AUDIT_4C_OFFSET, "4C_oq_w", 0), perm=[0, 1, 2])
    oq = OpenQuotientLearner(3, derive_rng(AUDIT_4C_OFFSET, "4C_oq_pol", 0))
    ok_d1, _ = oq.discover_mechanism(w_a1, M2_T1_BUDGET)
    check(ok_d1 and len(oq.s_rep) == 3, "4C deterministic d=3 eta=0 fixture init failed")

    # (a) Non-adjacent duplicate ev_id AND stale tick guards (0-delta!)
    base_t = oq.last_tick
    check(oq.observe_event(base_t + 1, base_t + 1, 0, 0) is True, "OQ step +1 failed")
    check(oq.observe_event(base_t + 2, base_t + 2, 1, 0) is True, "OQ step +2 failed")
    snap_g1 = oq.to_full_dict()
    check(oq.observe_event(base_t + 2, base_t + 3, 2, 1) is False and oq.to_full_dict() == snap_g1, "OQ adj dup mutated")
    check(oq.observe_event(base_t + 1, base_t + 4, 2, 1) is False and oq.to_full_dict() == snap_g1, "OQ non-adj dup mutated")
    check(oq.observe_event(base_t + 5, base_t + 2, 2, 1) is False and oq.to_full_dict() == snap_g1, "OQ stale tick mutated")
    check(oq.observe_event(base_t + 6, base_t + 1, 2, 1) is False and oq.to_full_dict() == snap_g1, "OQ older tick mutated")

    # (b1) Standalone mid-pair certification JSON resume — REJECTION path under FIXED absolute budget_end + 20 alarm+p_y reads!
    w_c1 = HiddenMechanismWorld("chain", 3, M2_ETA, derive_rng(AUDIT_4C_OFFSET, "4C_oq_cert", 0), target_law=(0, 1, 2, 3), perm=list(w_a1.perm))
    w_c1.ticks = oq.last_tick
    open_pref = tuple(oq.shortest_path_to_open(0) or ())
    check(len(open_pref) == 2, f"4C OQ expected depth-3 open prefix of len 2, got {open_pref}")
    abs_end_rej = w_c1.ticks + 5000  # FIXED absolute budget cap (never renewed!)
    oq.start_certify_diff(oq.home_action, open_pref, (oq.read_action,), (), (oq.read_action,))
    for _ in range(5):
        done_c, _ = oq.step_certify_diff(w_c1, abs_end_rej)
        check(not done_c, "Expected mid-pair interrupt before decision")
    check(oq.pending_pair is not None and oq.pending_pair["phase"] == 1 and oq.pending_pair["pair_idx"] == 2, "Mid-pair state invalid")
    oq_rt = OpenQuotientLearner.from_full_dict(json.loads(json.dumps(oq.to_full_dict())))
    w_c2 = HiddenMechanismWorld("chain", 3, M2_ETA, random.Random(), target_law=(0, 1, 2, 3), perm=list(w_c1.perm))
    w_c2.rng.setstate(w_c1.rng.getstate())
    w_c2.z, w_c2.bit, w_c2.ticks = w_c1.z, w_c1.bit, w_c1.ticks
    res1 = res2 = (False, False)
    while oq.pending_pair is not None:
        d1, res1 = oq.step_certify_diff(w_c1, abs_end_rej)
        d2, res2 = oq_rt.step_certify_diff(w_c2, abs_end_rej)
        check(
            d1 == d2 and res1 == res2 and w_c1.ticks == w_c2.ticks
            and oq.pending_pair == oq_rt.pending_pair and oq.cert_log == oq_rt.cert_log,
            "Step-by-step standalone mid-pair resume parity failed (rejection path)",
        )
    check(res1 == (True, True) and oq.pending_pair is None and oq_rt.pending_pair is None, f"Mid-pair rejection fixture unexpected: {res1}")
    # Continue 20 operational reads updating BOTH alarm AND target belief p_y on BOTH clones!
    oq.alarm.reset_epoch(oq.next_alpha()); oq_rt.alarm.reset_epoch(oq_rt.next_alpha())
    path_c = oq.shortest_path_to_open(0) or []
    for st_i in range(20):
        s_ctx = st_i % M2_K
        for a_p in path_c:
            oq._step_world(w_c1, a_p, s_ctx)
            oq_rt._step_world(w_c2, a_p, s_ctx)
        o1 = oq._step_world(w_c1, oq.read_action, s_ctx)
        o2 = oq_rt._step_world(w_c2, oq_rt.read_action, s_ctx)
        check(o1 == o2, "Post-resume operational obs mismatch")
        if o1 != 0:
            oq.update_target_belief(s_ctx, o1, eta=w_c1.eta)
            oq_rt.update_target_belief(s_ctx, o2, eta=w_c2.eta)
        check(oq.alarm.update(1 if o1 != 0 else 0) == oq_rt.alarm.update(1 if o2 != 0 else 0), "Alarm parity failed")
        check(oq.p_y == oq_rt.p_y, "Target posterior p_y parity failed")
    check(oq.to_full_dict() == oq_rt.to_full_dict(), "OQ full state mismatch after mid-pair JSON resume + 20 alarm+p_y reads")

    # (b2) Standalone mid-pair certification JSON resume — BUDGET-EXHAUSTION path under FIXED tight abs_end_exh!
    oq_ex1 = OpenQuotientLearner.from_full_dict(json.loads(json.dumps(oq.to_full_dict())))
    w_ex1 = HiddenMechanismWorld("chain", 3, M2_ETA, derive_rng(AUDIT_4C_OFFSET, "4C_oq_exh", 0), perm=list(w_a1.perm))
    w_ex1.ticks = oq_ex1.last_tick
    need_p = 2 + len(open_pref) + 1 + 0 + 1  # exact ticks per pair = 6
    abs_end_exh = w_ex1.ticks + 2 * need_p + 1  # strictly allows 2 pairs, exhausts before pair #3!
    oq_ex1.start_certify_diff(oq_ex1.home_action, open_pref, (oq_ex1.read_action,), (), (oq_ex1.read_action,))
    for _ in range(3):
        d_ex, _ = oq_ex1.step_certify_diff(w_ex1, abs_end_exh)
        check(not d_ex, "Expected mid-pair interrupt before exhaustion")
    check(oq_ex1.pending_pair is not None and oq_ex1.pending_pair["phase"] == 1 and oq_ex1.pending_pair["pair_idx"] == 1, "Exh mid-pair state invalid")
    oq_ex2 = OpenQuotientLearner.from_full_dict(json.loads(json.dumps(oq_ex1.to_full_dict())))
    w_ex2 = HiddenMechanismWorld("chain", 3, M2_ETA, random.Random(), perm=list(w_ex1.perm))
    w_ex2.rng.setstate(w_ex1.rng.getstate())
    w_ex2.z, w_ex2.bit, w_ex2.ticks = w_ex1.z, w_ex1.bit, w_ex1.ticks
    re1 = re2 = (True, True)
    while oq_ex1.pending_pair is not None:
        de1, re1 = oq_ex1.step_certify_diff(w_ex1, abs_end_exh)
        de2, re2 = oq_ex2.step_certify_diff(w_ex2, abs_end_exh)
        check(
            de1 == de2 and re1 == re2 and w_ex1.ticks == w_ex2.ticks
            and oq_ex1.pending_pair == oq_ex2.pending_pair and oq_ex1.cert_log == oq_ex2.cert_log,
            "Step-by-step mid-pair resume parity failed (exhaustion path)",
        )
    check(
        re1 == (False, False) and oq_ex1.pending_pair is None
        and oq_ex1.cert_log[-1]["status"] == "unresolved" and oq_ex1.cert_log[-1]["pairs"] == 2
        and oq_ex1.to_full_dict() == oq_ex2.to_full_dict(),
        "Mid-pair exhaustion path contract failed",
    )

    # (c) Stationary no-revision 5,000-read footprint check (operational reads only; alarm-revision path not triggered)
    w_5k = HiddenMechanismWorld("chain", 3, 0.0, derive_rng(AUDIT_4C_OFFSET, "4C_oq_5k", 0), perm=[0, 1, 2])
    oq_5k = OpenQuotientLearner(3, derive_rng(AUDIT_4C_OFFSET, "4C_oq_5k_pol", 0))
    check(oq_5k.discover_mechanism(w_5k, M2_T1_BUDGET)[0], "4C 5k deterministic fixture init failed")
    oq_5k.alarm.reset_epoch(oq_5k.next_alpha())
    path_5k = oq_5k.shortest_path_to_open(0) or []
    fp_oq = []
    n_keys_0 = len(oq_5k.to_full_dict())
    n_tests_0 = len(oq_5k.tests)
    n_cl_0 = len(oq_5k.cert_log)
    for t_5 in range(1, 5001):
        for a_p in path_5k:
            oq_5k._step_world(w_5k, a_p)
        o_5 = oq_5k._step_world(w_5k, oq_5k.read_action)
        oq_5k.alarm.update(1 if o_5 != 0 else 0)
        if t_5 in (100, 1000, 5000):
            d5 = oq_5k.to_full_dict()
            check(len(d5["s_rep"]) == 3 and len(d5["tests"]) == n_tests_0 and len(d5) == n_keys_0 and len(d5["cert_log"]) == n_cl_0, "OQ 5k structural growth detected")
            fp_oq.append(f"r={t_5}:|Q|={len(d5['s_rep'])},|E|={len(d5['tests'])},keys={len(d5)},al={oq_5k.alarm.fired}")

    # (d1) Warm rollback cursor contract + quotient preservation + LIVE [3A] DRIVER-LEVEL fail-and-resume test (GPT P0-2)
    snap_live = oq_5k.to_full_dict()
    w_fail = HiddenMechanismWorld("chain", 4, M2_ETA, derive_rng(AUDIT_4C_OFFSET, "4C_fail_w", 0), perm=[0, 1, 2])
    w_fail.ticks = oq_5k.last_tick
    ok_exh, _ = oq_5k.discover_mechanism(w_fail, budget_ticks=25, reuse_existing=True)
    p_after_rb = oq_5k.shortest_path_to_open()
    check(
        (not ok_exh) and oq_5k.last_disc_reason == "budget_exhausted"
        and oq_5k.s_rep == [tuple(x) for x in snap_live["s_rep"]]
        and oq_5k.open_classes == set(snap_live["open_classes"]) and oq_5k.pending_pair is None
        and oq_5k.tracked_q is None and p_after_rb is not None and p_after_rb[0] == oq_5k.home_action,
        "Warm rollback quotient or unknown-cursor contract failed",
    )
    t_before_rec = w_fail.ticks
    res_rec = _run_3a_operational_epoch(oq_5k, w_fail, 0)
    check(res_rec is not None, "Driver-level fail-and-resume returned None")
    _, rec_acts = res_rec
    check(
        len(rec_acts) == 4 and rec_acts[0] == oq_5k.home_action and rec_acts[-1] == oq_5k.read_action
        and w_fail.ticks == t_before_rec + len(rec_acts) and oq_5k.tracked_q == 0,
        f"Driver-level fail-and-resume did not execute charged home_action first: acts={rec_acts}, tracked_q={oq_5k.tracked_q}",
    )
    res_rec2 = _run_3a_operational_epoch(oq_5k, w_fail, 0)
    check(res_rec2 is not None and len(res_rec2[1]) == 3 and oq_5k.tracked_q == 0, "Post-recovery driver epoch unexpected")

    # (d2) Cold homing failure rollback
    oq_cold_fail = OpenQuotientLearner(3, derive_rng(AUDIT_4C_OFFSET, "4C_fail_cold", 0))
    w_cf = HiddenMechanismWorld("chain", 4, M2_ETA, derive_rng(AUDIT_4C_OFFSET, "4C_fail_cf", 0), perm=[0, 1, 2])
    ok_cf, _ = oq_cold_fail.discover_mechanism(w_cf, budget_ticks=15)
    check(not ok_cf and oq_cold_fail.home_action is None and oq_cold_fail.s_rep == [] and oq_cold_fail.delta == {}, "Cold rollback failed")

    # (d3) Opus P0-2 deterministic 1-tick-left forced noisy hit & incomplete d=1 disambiguation regressions!
    # perm=[1, 2, 0] => physical action 0 IS READ (perm[2]==0); eta=1.0 => forced noisy hit on closed state z=0!
    oq_1t = OpenQuotientLearner.from_full_dict(json.loads(json.dumps(snap_live)))
    w_1t = HiddenMechanismWorld("chain", 3, 1.0, derive_rng(AUDIT_4C_OFFSET, "4C_1tick", 0), perm=[1, 2, 0])
    check(w_1t.true_home_action() == 0, "Expected physical action 0 to be READ/HOME")
    w_1t.ticks = oq_1t.last_tick
    ok_1t, _ = oq_1t.discover_mechanism(w_1t, budget_ticks=1, reuse_existing=False)
    check(
        (not ok_1t) and oq_1t.s_rep == [tuple(x) for x in snap_live["s_rep"]]
        and oq_1t.open_classes == set(snap_live["open_classes"]) and oq_1t.tracked_q is None,
        "Opus P0-2 1-tick-left forced noisy hit overwrote live quotient",
    )
    oq_13t = OpenQuotientLearner.from_full_dict(json.loads(json.dumps(snap_live)))
    w_13t = HiddenMechanismWorld("chain", 3, 1.0, derive_rng(AUDIT_4C_OFFSET, "4C_13tick", 0), perm=[1, 2, 0])
    w_13t.ticks = oq_13t.last_tick
    ok_13t, _ = oq_13t.discover_mechanism(w_13t, budget_ticks=13, reuse_existing=False)  # 12 ticks one_step + 1 tick left for disambig
    check(
        (not ok_13t) and oq_13t.s_rep == [tuple(x) for x in snap_live["s_rep"]]
        and oq_13t.open_classes == set(snap_live["open_classes"]) and oq_13t.tracked_q is None,
        "Incomplete d=1 separate-home disambiguation overwrote live quotient",
    )

    # (d4) GPT P0 #5 exact budget exhaustion at Stage-2 commit (0 ticks left for final home -> tracked_q=None!)
    w_ed1 = HiddenMechanismWorld("chain", 2, 0.0, derive_rng(AUDIT_4C_OFFSET, "4C_edge_w", 0), perm=[0, 1, 2])
    oq_ed1 = OpenQuotientLearner(3, derive_rng(AUDIT_4C_OFFSET, "4C_edge_pol", 0))
    ok_ed1, _ = oq_ed1.discover_mechanism(w_ed1, M2_T1_BUDGET)
    check(ok_ed1 and oq_ed1.tracked_q == 0, "Commit edge reference run failed")
    n_exact_full = w_ed1.ticks
    w_ed2 = HiddenMechanismWorld("chain", 2, 0.0, derive_rng(AUDIT_4C_OFFSET, "4C_edge_w", 0), perm=[0, 1, 2])
    oq_ed2 = OpenQuotientLearner(3, derive_rng(AUDIT_4C_OFFSET, "4C_edge_pol", 0))
    ok_ed2, _ = oq_ed2.discover_mechanism(w_ed2, budget_ticks=n_exact_full - 1)
    p_ed2 = oq_ed2.shortest_path_to_open()
    check(
        ok_ed2 and len(oq_ed2.s_rep) == 2 and oq_ed2.tracked_q is None
        and p_ed2 is not None and p_ed2[0] == oq_ed2.home_action,
        "Exact budget exhaustion at commit failed unknown-cursor contract",
    )

    # (d5) GPT P0 #5 partial sampling under an INVALID home logged & caught by evaluate_cert_audit_log
    w_inv = HiddenMechanismWorld("chain", 3, M2_ETA, derive_rng(AUDIT_4C_OFFSET, "4C_invh", 0), perm=[0, 1, 2])
    oq_inv = OpenQuotientLearner(3, derive_rng(AUDIT_4C_OFFSET, "4C_invh_pol", 0))
    bad_h = (w_inv.true_home_action() + 1) % 3
    oq_inv.start_certify_diff(bad_h, (0,), (2,), (), (2,))
    abs_inv_end = w_inv.ticks + 6  # allows 1 pair (5 ticks), exhausts before pair 2
    while oq_inv.pending_pair is not None:
        oq_inv.step_certify_diff(w_inv, abs_inv_end)
    nt_inv, all_h_inv, _, n_bad_inv = evaluate_cert_audit_log(w_inv, oq_inv.cert_log)
    check(
        nt_inv == 1 and (not all_h_inv) and n_bad_inv == 1 and oq_inv.cert_log[0]["status"] == "unresolved",
        "Partial invalid-home certification was not audited properly",
    )

    # (d6) GPT P0 #3 + Opus P1-2 Phase-2 deterministic regressions:
    # direct_search dirty=True after ADV prevents false empty-prefix hit AND exog_period=7 interrupts ((0,),2) at tick 7 -> retried!
    retry_seed = -1
    for s_try in range(1000):
        trng = derive_rng(AUDIT_4C_OFFSET, "4C_ds_retry", s_try)
        l1_t = [((), a) for a in range(3)]
        trng.shuffle(l1_t)
        l2_t = list(itertools.product(range(3), repeat=2))
        trng.shuffle(l2_t)
        if l1_t == [((), 0), ((), 2), ((), 1)] and (l2_t[0][:-1], l2_t[0][-1]) == ((0,), 2):
            retry_seed = s_try
            break
    check(retry_seed >= 0, "Could not locate deterministic direct_search dirty+retry seed")
    w_dsr = HiddenMechanismWorld("chain", 2, 0.0, derive_rng(AUDIT_4C_OFFSET, "4C_ds_w", retry_seed), target_law=(0, 1, 2, 3), perm=[0, 1, 2])
    ag_dsr = OpenQuotientLearner(3, derive_rng(AUDIT_4C_OFFSET, "4C_ds_retry", retry_seed))
    ag_dsr.reset_target_belief(M2_K)
    _, rds_dsr = _run_phase2_inquiry(w_dsr, [0, 1, 2, 3] * 4, "direct_search", ag_dsr, None, 7, w_dsr.true_adv_action())
    check(rds_dsr == 2, f"direct_search dirty+retry fixture expected exact 2 confirmed reads, got {rds_dsr}")

    # P2-Branch false 2-hit acceptance under eta=1.0 on depth1_only (cannot open d=3!)
    w_fb = HiddenMechanismWorld("order", 3, 1.0, derive_rng(AUDIT_4C_OFFSET, "4C_false2hit", 0), target_law=(0, 1, 2, 3), perm=[0, 1, 2, 3], branch_alt=True)
    ag_fb = OpenQuotientLearner(4, derive_rng(AUDIT_4C_OFFSET, "4C_false2hit_pol", 0))
    ag_fb.home_action = 3; ag_fb.read_action = 3; ag_fb.reset_target_belief(M2_K)
    _, fb_acc, fb_exact, _ = _run_p2_branch(w_fb, [0, 1, 2, 3] * 5, ag_fb, "depth1_only", (0, 1, 2, 3), [(0, 1, 2, 3)] * 4, ())
    check(fb_acc is True and fb_exact is False, f"P2-Branch false 2-hit evaluator check failed: acc={fb_acc}, exact={fb_exact}")

    # (d7) Audit 3/5 GPT P0 [3A] birth & false-birth scoring fixtures:
    # Fixture 1: inherited Phase-1 oversplit on stationary d=2 with 0 lifetime revisions -> FalseBirth=False, EndQ=False
    w_ov = HiddenMechanismWorld("chain", 2, 0.0, derive_rng(AUDIT_4C_OFFSET, "4C_ov_w", 0), perm=[0, 1, 2])
    ov_reps = [(), (0,), (1,)]
    ov_delta = {(0, 0): 1, (0, 1): 2, (0, 2): 0, (1, 0): 1, (1, 1): 1, (1, 2): 0, (2, 0): 1, (2, 1): 2, (2, 2): 0}
    _, ex_ov, ov_ov, _ = evaluate_quotient_graph(w_ov, ov_reps, ov_delta, {1}, 2)
    check((not ex_ov) and ov_ov, "Inherited oversplit fixture did not evaluate as oversplit")
    b1, fb1, eq1 = _score_3a_lifetime(False, False, False, False, ex_ov, len(ov_reps))
    _, fb1_rev, _ = _score_3a_lifetime(False, False, False, True, ex_ov, len(ov_reps))
    check((not b1) and (not fb1) and (not eq1) and fb1_rev, "Inherited oversplit vs lifetime false-birth scoring failed")

    # Fixture 2: post-shift alarm followed by failed revision rollback on d=2->3 -> BirthOK=False, live quotient intact
    w_rb2 = HiddenMechanismWorld("chain", 2, 0.0, derive_rng(AUDIT_4C_OFFSET, "4C_rb_birth_w", 0), perm=[0, 1, 2])
    ag_rb2 = OpenQuotientLearner(3, derive_rng(AUDIT_4C_OFFSET, "4C_rb_birth_pol", 0))
    ok_rb_init, _ = ag_rb2.discover_mechanism(w_rb2, M2_T1_BUDGET)
    check(ok_rb_init and len(ag_rb2.s_rep) == 2, "Birth-rollback fixture init failed")
    w_rb2.d = 3
    pre_rb_n = len(ag_rb2.s_rep)
    ok_rb_rev, _ = ag_rb2.discover_mechanism(w_rb2, budget_ticks=25, reuse_existing=True)
    pbc_rb = bool(ok_rb_rev and pre_rb_n == 2 and len(ag_rb2.s_rep) == 3)
    _, ex_rb2, _, _ = evaluate_quotient_graph(w_rb2, ag_rb2.s_rep, ag_rb2.delta, ag_rb2.open_classes, ag_rb2.home_action)
    b2, fb2, eq2 = _score_3a_lifetime(True, True, pbc_rb, False, ex_rb2, len(ag_rb2.s_rep))
    b_nocommit, _, eq_nocommit = _score_3a_lifetime(True, True, False, False, True, 3)
    check(
        (not ok_rb_rev) and (not pbc_rb) and (not b2) and (not fb2) and (not eq2)
        and len(ag_rb2.s_rep) == 2 and ag_rb2.tracked_q is None
        and (not b_nocommit) and eq_nocommit,
        "Post-shift alarm rollback / no-commit birth scoring fixture failed",
    )

    # Fixture 3 (Audit 5 GPT P0): inherited 3-class oversplit revising 3->3 on shifted d=3 -> BirthOK=False, EndQ=True!
    w_33 = HiddenMechanismWorld("chain", 3, 0.0, derive_rng(AUDIT_4C_OFFSET, "4C_33_birth_w", 0), perm=[0, 1, 2])
    ag_33 = OpenQuotientLearner(3, derive_rng(AUDIT_4C_OFFSET, "4C_33_birth_pol", 0))
    ag_33.home_action = 2; ag_33.read_action = 2; ag_33.s_rep = list(ov_reps); ag_33.delta = dict(ov_delta); ag_33.open_classes = {1}
    pre_33_n = len(ag_33.s_rep)
    ok_33, _ = ag_33.discover_mechanism(w_33, budget_ticks=4500, reuse_existing=True)
    pbc_33 = bool(ok_33 and pre_33_n == 2 and len(ag_33.s_rep) == 3)
    _, ex_33, _, _ = evaluate_quotient_graph(w_33, ag_33.s_rep, ag_33.delta, ag_33.open_classes, ag_33.home_action)
    b33, fb33, eq33 = _score_3a_lifetime(True, False, pbc_33, False, ex_33, len(ag_33.s_rep))
    b_badinit, _, eq_badinit = _score_3a_lifetime(True, False, True, False, True, 3)
    b_true23, _, eq_true23 = _score_3a_lifetime(True, True, True, False, True, 3)
    check(
        pre_33_n == 3 and ok_33 and ex_33 and (not pbc_33) and (not b33) and (not fb33) and eq33
        and (not b_badinit) and eq_badinit and b_true23 and eq_true23,
        "Inherited 3->3 / unverified-init rejection birth fixture failed",
    )

    print("  [Class 1] OpenQuotientLearner: nonadj_dup=0-delta, stale_tick=0-delta, standalone_midpair_JSON(rej+exh+20p_y)=exact,")
    print("            tx_rollback+driver_home_rec+1tick_noisy+commit_edge+invh_audit+ds_dirty_retry+false2hit+birth_fixtures=PASS")
    print(f"    5k stationary no-revision footprint (|Q|=3,|E|={n_tests_0}): " + " | ".join(fp_oq))

    # [Class 2] OpenStructureObserver: 0-delta + non-uniform predictive timing parity (GPT P0-4) + mid-life JSON + 5k
    os_obs = OpenStructureObserver("lazy_grammar", list(range(N_CTX3)))
    rng_osc = derive_rng(AUDIT_4C_OFFSET, "4C_os_cont", 0)
    g_al_c, g_sw_c = GATE_KEY_ALIGNED[0], GATE_KEY_SWAPPED[7]
    r2_c1, r2_c2 = (0, 1, 2), (1, 2, 0)
    snap_os_early: Optional[Dict[str, Any]] = None
    for tk in range(1, 71):
        si, mi = rng_osc.randrange(D3), rng_osc.randrange(D3)
        ai = os_obs.choose_action(si, mi)
        oi: Optional[int] = None
        if ai is not None and ai == g_al_c[si * D3 + mi] and rng_osc.random() < M3B_R:
            if rng_osc.random() < M3B_ETA:
                alt = rng_osc.randrange(K3 - 1)
                oi = alt + (1 if alt >= r2_c1[si] else 0)
            else:
                oi = r2_c1[si]
        check(os_obs.update(tk, tk, si, mi, ai, oi) is True, "OS pre-shift update failed")
        if tk == 10:
            snap_os_early = os_obs.to_full_dict()
    check(snap_os_early is not None, "Early non-uniform snapshot missing")
    check(os_obs.deficit_eproc.n > 0 and not os_obs.activated_grammar, "OS deterministic pre-shift fixture unexpected")

    # Non-uniform-belief predictive-timing parity (GPT P0-4): choose_action() & update() use identical post-hazard belief
    os_tm1 = OpenStructureObserver.from_full_dict(json.loads(json.dumps(snap_os_early)))
    os_ref = OpenStructureObserver.from_full_dict(json.loads(json.dumps(snap_os_early)))
    os_ref.advance_hazards()
    check(
        (not os_tm1.hazards_prepared) and os_tm1.p_aligned != os_ref.p_aligned and os_tm1.p_y != os_ref.p_y,
        "Non-uniform timing fixture did not change under hazard advance",
    )
    s_tm, m_tm, a_tm = 0, 0, None
    for s_c in range(D3):
        for m_c in range(D3):
            a_cand = os_tm1.choose_action(s_c, m_c)
            if a_cand is not None:
                s_tm, m_tm, a_tm = s_c, m_c, a_cand
                break
        if a_tm is not None:
            break
    check(a_tm is not None, "Non-uniform timing fixture found no active action")
    check(
        os_tm1.hazards_prepared is True and os_tm1.p_aligned == os_ref.p_aligned and os_tm1.p_y == os_ref.p_y
        and os_tm1.choose_action(s_tm, m_tm) == a_tm and os_tm1.p_aligned == os_ref.p_aligned,
        "choose_action single-advance or idempotency failed",
    )
    # Mid-tick JSON round-trip & 0-delta stale guard while hazards_prepared == True
    snap_mid_tm = os_tm1.to_full_dict()
    check(os_tm1.update(10, 11, s_tm, m_tm, a_tm, None) is False and os_tm1.to_full_dict() == snap_mid_tm, "OS mid-tick dup mutated")
    os_tm2 = OpenStructureObserver.from_full_dict(json.loads(json.dumps(snap_mid_tm)))
    check(os_tm2.hazards_prepared is True, "OS mid-tick JSON lost hazards_prepared")
    ctx_tm = s_tm * D3 + m_tm
    pa_r, ps_r, pf_r = os_ref._key_match_probs(ctx_tm)
    p_pred_ref = M3B_R * (os_ref.p_fam[0] * pa_r[a_tm] + os_ref.p_fam[1] * ps_r[a_tm] + os_ref.p_fam[2] * pf_r[a_tm])
    n_next_r = os_ref.deficit_eproc.n + 1
    r_val_ref = (1.0 + 0.7 * p_pred_ref) * (os_ref.deficit_eproc.r_val + 1.0 / (n_next_r * (n_next_r + 1)))
    ms_r = set(GATES_BY_CTX_KEY_ALIGNED[ctx_tm][a_tm])
    na_r = [os_ref.p_aligned[g] * ((1.0 - M3B_R) if g in ms_r else 1.0) for g in range(N_GATES3)]
    za_r = sum(na_r)
    pa_post_ref = [v / za_r for v in na_r]
    check(os_tm1.update(11, 11, s_tm, m_tm, a_tm, None) is True, "OS timing update 1 failed")
    check(os_tm2.update(11, 11, s_tm, m_tm, a_tm, None) is True, "OS timing update 2 failed")
    check(
        (not os_tm1.hazards_prepared) and os_tm1.to_full_dict() == os_tm2.to_full_dict()
        and abs(os_tm1.deficit_eproc.r_val - r_val_ref) < 1e-15
        and _max_abs_diff(os_tm1.p_aligned, pa_post_ref) < 1e-15
        and os_tm1.p_y == os_ref.p_y,
        "OpenStructureObserver choose_action/update predictive-timing parity failed (double-advance or mismatch)",
    )

    snap_os = os_obs.to_full_dict()
    check(os_obs.update(70, 71, 0, 0, 0, 0) is False and os_obs.to_full_dict() == snap_os, "OS adj dup mutated")
    check(os_obs.update(69, 72, 0, 0, 0, 0) is False and os_obs.to_full_dict() == snap_os, "OS non-adj dup mutated")
    check(os_obs.update(71, 70, 0, 0, 0, 0) is False and os_obs.to_full_dict() == snap_os, "OS stale tick mutated")
    os_rt = OpenStructureObserver.from_full_dict(json.loads(json.dumps(snap_os)))
    eproc_cross_checked = False
    for tk in range(71, 221):
        si, mi = rng_osc.randrange(D3), rng_osc.randrange(D3)
        was_act = os_obs.activated_grammar
        a1, a2 = os_obs.choose_action(si, mi), os_rt.choose_action(si, mi)
        check(a1 == a2, f"OS cross-activation action diff at tk={tk}")
        # Capture post-choose_action (already hazard-advanced) aligned belief before update for crossing-tick check
        pa_pre_cross = list(os_obs.p_aligned) if not was_act else []
        oi = None
        if a1 is not None and a1 == g_sw_c[si * D3 + mi] and rng_osc.random() < M3B_R:
            if rng_osc.random() < M3B_ETA:
                alt = rng_osc.randrange(K3 - 1)
                oi = alt + (1 if alt >= r2_c2[si] else 0)
            else:
                oi = r2_c2[si]
        os_obs.update(tk, tk, si, mi, a1, oi)
        os_rt.update(tk, tk, si, mi, a2, oi)
        check(os_obs.to_full_dict() == os_rt.to_full_dict(), f"OS step-by-step parity failed at tk={tk}")
        if (not was_act) and os_obs.activated_grammar:
            # Verify crossing tick assimilated obs under pre-activation {ALIGNED} and deferred expansion to next tick!
            check(a1 is not None and oi is None and os_obs.activation_trigger == "eproc", "Unexpected eproc crossing-tick obs")
            ctx_cr = si * D3 + mi
            ms_cr = set(GATES_BY_CTX_KEY_ALIGNED[ctx_cr][a1])
            na_cr = [pa_pre_cross[g] * ((1.0 - M3B_R) if g in ms_cr else 1.0) for g in range(N_GATES3)]
            za_cr = sum(na_cr)
            pa_exp_cr = [v / za_cr for v in na_cr]
            check(
                _max_abs_diff(os_obs.p_aligned, pa_exp_cr) < 1e-15
                and os_obs.p_swapped == [1.0 / N_GATES3] * N_GATES3
                and os_obs.p_flat == [[1.0 / N_CTX3] * N_CTX3 for _ in range(N_CTX3)]
                and os_obs.p_fam == [1.0 / 3.0, 1.0 / 3.0, 1.0 / 3.0],
                "Eproc crossing-tick reprocessed trigger obs under newly expanded prior",
            )
            eproc_cross_checked = True
    check(os_obs.activated_grammar and os_rt.activated_grammar and eproc_cross_checked, "OS deterministic SWAPPED crossing fixture failed")

    # Dormant zero_support (rho_g=0.0) crossing-tick fixture: undefined 0/0 pre-activation update skipped, expansion takes effect next tick!
    os_zs = OpenStructureObserver("lazy_grammar", list(range(N_CTX3)), rho_g=0.0)
    os_zs.p_aligned = [1.0 if g == 0 else 0.0 for g in range(N_GATES3)]
    py_zs_before = [list(r) for r in os_zs.p_y]
    os_zs.choose_action(0, 1)  # advances target hazard only (rho_g=0)
    py_zs_post_haz = [list(r) for r in os_zs.p_y]
    check(os_zs.update(1, 1, 0, 1, 3, 0) is True, "Zero-support crossing update failed")
    check(
        os_zs.activated_grammar and os_zs.activation_trigger == "zero_support"
        and os_zs.p_aligned == [1.0 if g == 0 else 0.0 for g in range(N_GATES3)]
        and os_zs.p_y == py_zs_post_haz and os_zs.p_y == [[(1.0 - 0.005) * v + 0.005 / K3 for v in r] for r in py_zs_before]
        and os_zs.p_swapped == [1.0 / N_GATES3] * N_GATES3
        and os_zs.p_flat == [[1.0 / N_CTX3] * N_CTX3 for _ in range(N_CTX3)]
        and os_zs.p_fam == [1.0 / 3.0, 1.0 / 3.0, 1.0 / 3.0],
        "Zero-support crossing-tick did not defer expansion to next tick",
    )

    d_o1, d_o2 = os_obs.to_full_dict(), os_rt.to_full_dict()
    os_err = max(_max_abs_diff(d_o1["p_fam"], d_o2["p_fam"]), _max_abs_diff(d_o1["p_aligned"], d_o2["p_aligned"]), _max_abs_diff(d_o1["p_swapped"], d_o2["p_swapped"]))

    # 5,000-tick stationary run (symmetric K=3 noise): invariant structural bound len(active_fams) <= 3; activation reported, not fatal!
    os_5k = OpenStructureObserver("lazy_grammar", list(range(N_CTX3)))
    rng_os5 = derive_rng(AUDIT_4C_OFFSET, "4C_os_5k", 0)
    fp_os = []
    n_os_keys = len(os_5k.to_full_dict())
    for t_5 in range(1, 5001):
        si, mi = rng_os5.randrange(D3), rng_os5.randrange(D3)
        ai = os_5k.choose_action(si, mi)
        oi = None
        if ai is not None and ai == g_al_c[si * D3 + mi] and rng_os5.random() < M3B_R:
            if rng_os5.random() < M3B_ETA:
                alt = rng_os5.randrange(K3 - 1)
                oi = alt + (1 if alt >= r2_c1[si] else 0)
            else:
                oi = r2_c1[si]
        os_5k.update(t_5, t_5, si, mi, ai, oi)
        if t_5 in (100, 1000, 5000):
            d5 = os_5k.to_full_dict()
            check(1 <= len(d5["active_fams"]) <= 3 and len(d5) == n_os_keys and len(d5["p_aligned"]) == N_GATES3, "OS 5k structural growth")
            fp_os.append(f"t={t_5}:fams={len(d5['active_fams'])},keys={len(d5)},act={os_5k.activated_grammar}")
    print(f"  [Class 2] OpenStructureObserver: nonadj_dup=0-delta, stale_tick=0-delta, nonunif_timing+crossing_tick=PASS, midlife_JSON_across_activ=exact({os_err:.1e}), PASS")
    print("    5k stationary footprint (symmetric K=3, structural bound fams<=3): " + " | ".join(fp_os))

    # [Class 3] Closed2StateReversibleObserver (mpl=1,2): INDEPENDENT brute-force 1-step marginal + transition check + 0-delta + JSON + 5k
    bf_max_err = 0.0
    for mpl_bf, test_seq in ((1, (0,)), (2, (0, 0)), (2, (0, 1)), (2, (1, 1))):
        for test_obs in (0, 2):
            c_bf = Closed2StateReversibleObserver(3, 2, eta=M2_ETA, rho=0.01, y_hazard=M3A_Y_HAZARD, max_probe_len=mpl_bf)
            # Arbitrary non-uniform product prior
            raw_m = [0.5 + ((i * 7 + 3) % 11) for i in range(16)]
            sm_r = sum(raw_m)
            c_bf.p_mod = [v / sm_r for v in raw_m]
            c_bf.p_y = [[0.10, 0.20, 0.30, 0.40], [0.40, 0.30, 0.20, 0.10], [0.25, 0.25, 0.25, 0.25], [0.50, 0.10, 0.15, 0.25]]
            # Exact brute-force 1-step joint enumeration over 16 x 4 = 64 states with INDEPENDENT inline transition sim!
            pm_h = [(1.0 - c_bf.rho) * p + c_bf.rho / 16.0 for p in c_bf.p_mod]
            py_h = [[(1.0 - c_bf.y_hazard) * p + c_bf.y_hazard / M2_K for p in row] for row in c_bf.p_y]
            s_test = 1
            p_err_bf = M2_ETA / (M2_K - 1)
            joint = [[0.0] * M2_K for _ in range(16)]
            for m_i in range(16):
                t00_b, t01_b, t10_b, t11_b = (m_i >> 3) & 1, (m_i >> 2) & 1, (m_i >> 1) & 1, m_i & 1
                z_ind = 0
                for a_s in test_seq:
                    z_ind = (t00_b if z_ind == 0 else t01_b) if a_s == 0 else (t10_b if z_ind == 0 else t11_b)
                is_op = (z_ind == 1)
                for y_i in range(M2_K):
                    if test_obs == 0:
                        lik_my = 0.0 if is_op else (1.0 - M2_ETA)
                    else:
                        lik_my = ((1.0 - M2_ETA) if (test_obs - 1 == y_i) else p_err_bf) if is_op else (M2_ETA / M2_K)
                    joint[m_i][y_i] = pm_h[m_i] * py_h[s_test][y_i] * lik_my
            z_j = sum(sum(r) for r in joint)
            pm_bf = [sum(joint[m_i]) / z_j for m_i in range(16)]
            py_bf = [sum(joint[m_i][y_i] for m_i in range(16)) / z_j for y_i in range(M2_K)]
            check(c_bf.observe_read_outcome(1, 1, test_seq, s_test, test_obs) is True, "BF step failed")
            bf_max_err = max(bf_max_err, _max_abs_diff(c_bf.p_mod, pm_bf), _max_abs_diff(c_bf.p_y[s_test], py_bf))
    check(bf_max_err < 1e-14, f"Closed2State 1-step marginal vs independent brute-force joint error {bf_max_err}")

    c2_err = 0.0
    fp_c2 = []
    for mpl_rt in (1, 2):
        c2_obs = Closed2StateReversibleObserver(3, 2, max_probe_len=mpl_rt)
        w_c2a = HiddenMechanismWorld("chain", 2, M2_ETA, derive_rng(AUDIT_4C_OFFSET, f"4C_c2_w_{mpl_rt}", 0), target_law=(0, 1, 2, 3), perm=[0, 1, 2])
        for i_c2 in range(1, 11):
            c2_obs.step_and_update(w_c2a, i_c2 % M2_K)
        snap_c2 = c2_obs.to_full_dict()
        t_c2 = c2_obs.last_tick
        check(c2_obs.observe_read_outcome(t_c2, t_c2 + 1, (0,), 0, 1) is False and c2_obs.to_full_dict() == snap_c2, "C2 adj dup mutated")
        check(c2_obs.observe_read_outcome(t_c2 - 2, t_c2 + 2, (0,), 0, 1) is False and c2_obs.to_full_dict() == snap_c2, "C2 non-adj dup mutated")
        check(c2_obs.observe_read_outcome(t_c2 + 5, t_c2, (0,), 0, 1) is False and c2_obs.to_full_dict() == snap_c2, "C2 stale tick mutated")
        c2_rt = Closed2StateReversibleObserver.from_full_dict(json.loads(json.dumps(snap_c2)))
        w_c2b = HiddenMechanismWorld("chain", 2, M2_ETA, random.Random(), target_law=(0, 1, 2, 3), perm=list(w_c2a.perm))
        w_c2b.rng.setstate(w_c2a.rng.getstate()); w_c2b.z, w_c2b.ticks = w_c2a.z, w_c2a.ticks
        for i_c2 in range(20):
            check(c2_obs.step_and_update(w_c2a, i_c2 % M2_K) == c2_rt.step_and_update(w_c2b, i_c2 % M2_K), "C2 20-step act diff")
            check(c2_obs.to_full_dict() == c2_rt.to_full_dict(), "C2 step-by-step parity diff")
        c2_err = max(c2_err, _max_abs_diff(c2_obs.p_mod, c2_rt.p_mod, "c2_mod"))
        if mpl_rt == 2:
            n_c2_k = len(c2_obs.to_full_dict())
            for t_5 in range(1, 5001):
                c2_obs.step_and_update(w_c2a, t_5 % M2_K)
                if t_5 in (100, 1000, 5000):
                    d5 = c2_obs.to_full_dict()
                    check(len(d5["p_mod"]) == 16 and len(d5) == n_c2_k, "C2 5k structural growth")
                    fp_c2.append(f"r={t_5}:mods={len(d5['p_mod'])},keys={len(d5)}")
    print(f"  [Class 3] Closed2StateReversibleObserver (mpl=1,2): indep_1step_BF_err={bf_max_err:.1e}, nonadj_dup=0-delta, stale_tick=0-delta, JSON+20step=exact({c2_err:.1e}), PASS")
    print("    5k stationary footprint (mpl=2, bounded mods=16): " + " | ".join(fp_c2))


# ---------------------------------------------------------------------------
# CLI Entry Point with Strict Held-Out Guards
# ---------------------------------------------------------------------------


def main() -> None:
    parser = argparse.ArgumentParser(description="Study 57 Experiments", allow_abbrev=False)
    parser.add_argument("--seed-offset", type=int, default=None, help="DEV or custom seed offset (cannot equal 570000)")
    parser.add_argument("--held-out", action="store_true", help="Run frozen one-shot held-out offset 570000 (full suite only)")
    parser.add_argument("--module", type=str, default="all", choices=("all", "1", "2", "3", "4"), help="Module selector (must be 'all' with --held-out)")
    args = parser.parse_args()

    if args.held_out:
        if args.seed_offset is not None:
            print("ERROR: --held-out cannot be combined with --seed-offset.", file=sys.stderr)
            sys.exit(2)
        if args.module != "all":
            print("ERROR: --held-out requires --module all (partial held-out runs forbidden).", file=sys.stderr)
            sys.exit(2)
        seed_offset = HELD_OUT_OFFSET
        mode_str = "HELD-OUT (FROZEN)"
    else:
        seed_offset = 0 if args.seed_offset is None else args.seed_offset
        if seed_offset < 0:
            print("ERROR: seed_offset must be non-negative.", file=sys.stderr)
            sys.exit(2)
        if seed_offset == HELD_OUT_OFFSET:
            print("ERROR: seed_offset=570000 is reserved for --held-out only.", file=sys.stderr)
            sys.exit(2)
        mode_str = "DEV" if seed_offset == 0 else "CUSTOM"

    t0 = time.perf_counter()
    print(f"STUDY 57 EXPERIMENTS | mode={mode_str} | seed_offset={seed_offset} | module={args.module}")
    print(f"Constants: M2(K={M2_K},eta={M2_ETA},tau={M2_TAU},alpha={M2_ALPHA},T1={M2_T1_BUDGET},T2={M2_T2_CLEAN}/{M2_T2_BRANCH}) | M3B(d={D3},K={K3},r={M3B_R},eta={M3B_ETA},tau={M3B_TAU}) | n_main={N_SEEDS_MAIN}, n_null={N_SEEDS_NULL}")

    if args.module in ("all", "1"):
        run_module_1(seed_offset)
    if args.module in ("all", "2"):
        run_module_2(seed_offset)
    if args.module in ("all", "3"):
        run_module_3a(seed_offset)
        run_module_3b(seed_offset)
    if args.module in ("all", "4"):
        run_module_4(seed_offset)

    elapsed = time.perf_counter() - t0
    print(f"\nCOMPLETED | mode={mode_str} | seed_offset={seed_offset} | elapsed={elapsed:.2f}s")


if __name__ == "__main__":
    main()
