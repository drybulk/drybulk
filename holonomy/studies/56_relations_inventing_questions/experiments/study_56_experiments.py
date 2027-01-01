#!/usr/bin/env python3
"""Study 56: When Relations Invent New Questions — Compositional Multi-Step
Inquiry Units, Endogenous Counterfactual Falsification, and Reversible
Regime/Role Epistemics.

Pure Python 3.12 standard library only. Zero `assert` statements (all runtime
invariants enforced via `check()` so normal and `-O` executions match).
Strict DEV (seed_offset=0) vs ONE-SHOT FROZEN HELD-OUT (--held-out -> 560000).
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import itertools
import json
import math
import operator
import random
import sys
import time
from dataclasses import dataclass
from fractions import Fraction
from typing import Any, Dict, List, Optional, Sequence, Set, Tuple

# ---------------------------------------------------------------------------
# Constants & Exact Combinatorial Tables
# ---------------------------------------------------------------------------

HELD_OUT_OFFSET = 560000
N_SEEDS_MAIN = 30

# Module 2 (StatefulLensWorld) constants — A=6 held fixed across L=1, 2, 3
M2_A = 6
M2_K = 4
M2_ETA = 0.08
M2_R = 1.0
M2_TAU = 0.12
M2_PERMS_K4: Tuple[Tuple[int, ...], ...] = tuple(itertools.permutations(range(M2_K)))
M2_N_PERMS_K4 = len(M2_PERMS_K4)  # 24

# Module 3 & 4A (d=3, K=3 exact 1,971-state joint mode-gate-target world)
D3 = 3
K3 = 3
N_CTX3 = D3 * D3  # 9
PERMS3: Tuple[Tuple[int, ...], ...] = tuple(itertools.permutations(range(D3)))
N_PERMS3 = len(PERMS3)  # 6
N_GATES3 = N_PERMS3 * N_PERMS3  # 36
N_R2_3 = K3 ** D3  # 27
N_JOINT3 = N_GATES3 * N_R2_3  # 972

M3_R = 0.80
M3_ETA = 0.08
M3_RHO_Y = 0.002
M3_RHO_G = 0.0005
M3_RHO_MODE = 0.003  # total off-diagonal departure rate (0.0015 per destination)
M3_TAU = 0.12

# Precomputed index maps for d=3, K=3 (pure C-speed integer lookups!)
R2_DIGITS3: Tuple[Tuple[int, int, int], ...] = tuple(
    (r2 // 9, (r2 // 3) % 3, r2 % 3) for r2 in range(N_R2_3)
)
# GATE_KEY_ALIGNED[g][ctx] -> key in 0..8 where ctx = s*3 + m, key = a1*3 + a2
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
# For fast key aggregation: GATES_BY_CTX_KEY_ALIGNED[ctx][key] -> tuple of 4 gate indices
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
# Set of factored bijections on 0..8 (for excluding overlap in BIJECTIVE_FLAT sampling)
FACTORED_BIJECTIONS_3: Set[Tuple[int, ...]] = set(GATE_KEY_ALIGNED) | set(GATE_KEY_SWAPPED)

# Module 4B (K=3, 3 paid actions, 5 unconstrained roles -> 5^3 * 27 = 3,375 joint states)
N_ROLES = 5  # 0=READ, 1=W_0, 2=W_1, 3=W_2, 4=LOCK
N_ROLE_TRIPLES = N_ROLES ** 3  # 125
N_ROLE_JOINT = N_ROLE_TRIPLES * N_R2_3  # 3,375
M4B_R_PAID = 0.90
M4B_ETA = 0.08
M4B_RHO_ROLE = 0.001  # total off-diagonal departure rate per action (0.00025 per dest)
M4B_TAU = 0.12

# Role-triple digit decode: ROLE_TRIPLE_DIGITS[rt] = (r1, r2, r3)
ROLE_TRIPLE_DIGITS: Tuple[Tuple[int, int, int], ...] = tuple(
    (rt // 25, (rt // 5) % 5, rt % 5) for rt in range(N_ROLE_TRIPLES)
)
# Groupings for fast role aggregation: RT_BY_ACT_ROLE[a_idx][role] -> tuple of 25 rt indices
RT_BY_ACT_ROLE: Tuple[Tuple[Tuple[int, ...], ...], ...] = tuple(
    tuple(
        tuple(rt for rt in range(N_ROLE_TRIPLES) if ROLE_TRIPLE_DIGITS[rt][a_idx] == role)
        for role in range(N_ROLES)
    )
    for a_idx in range(3)
)
# R2 index groupings by context s and label y: R2_BY_S_Y[s][y] -> tuple of 9 r2 indices
R2_BY_S_Y: Tuple[Tuple[Tuple[int, ...], ...], ...] = tuple(
    tuple(
        tuple(r2 for r2 in range(N_R2_3) if R2_DIGITS3[r2][s] == y)
        for y in range(K3)
    )
    for s in range(D3)
)


# ---------------------------------------------------------------------------
# General Utilities & Statistical Helpers
# ---------------------------------------------------------------------------


def check(cond: bool, msg: str) -> None:
    """Always-on invariant guard (never stripped by python -O)."""
    if not cond:
        raise RuntimeError(f"CHECK FAILED: {msg}")


def derive_rng(seed_offset: int, tag: str, seed: int) -> random.Random:
    """Deterministic SHA-256 seeded RNG (independent of PYTHONHASHSEED)."""
    h = hashlib.sha256(f"study56|{seed_offset}|{tag}|{seed}".encode("utf-8")).digest()
    return random.Random(int.from_bytes(h[:8], "big"))


def h2(p: float) -> float:
    """Binary Shannon entropy in bits."""
    if p <= 0.0 or p >= 1.0:
        return 0.0
    return -(p * math.log2(p) + (1.0 - p) * math.log2(1.0 - p))


def hk(k_dim: int, eta: float) -> float:
    """Symmetric K-ary channel entropy h_K(eta) in bits."""
    if eta <= 0.0:
        return 0.0
    if eta >= 1.0:
        return math.log2(k_dim - 1)
    return -(1.0 - eta) * math.log2(1.0 - eta) - eta * (math.log2(eta) - math.log2(k_dim - 1))


def ent_bits(probs: Sequence[float]) -> float:
    """Discrete Shannon entropy in bits."""
    s = 0.0
    for p in probs:
        if p > 1e-300:
            s -= p * math.log2(p)
    return s


def argmax_det(vals: Sequence[float]) -> int:
    """Deterministic lexicographic argmax with 1e-15 tolerance."""
    best_i = 0
    best_v = vals[0]
    for i in range(1, len(vals)):
        if vals[i] > best_v + 1e-15:
            best_v = vals[i]
            best_i = i
    return best_i


def argmax_order(vals: Sequence[float], order: Sequence[int]) -> int:
    """Deterministic argmax breaking ties along a fixed per-run preference order."""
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
    """Format paired difference (a - b) with 95% CI; never emits a deceptive point interval.

    Detects constant samples directly on diffs before computing variance:
      - all-zero diffs (0/n nonzero): if bounded_span M is given (|d_i| <= M), reports observed
        agreement and an outward-rounded conservative population bound [-bnd, +bnd] from the
        one-sided 95% Clopper-Pearson upper limit via an upward binary64 enclosure of
        M * (1 - 0.05**(1/n)); otherwise reports zero-variance observed agreement explicitly;
      - constant nonzero diffs: reports descriptively without a point interval;
      - genuinely nonconstant diffs: uses normal-approx 95% CI, marking sub-resolution width
        (3-sig-fig scientific half-width) whenever lo and hi format identically or as
        numerically equal signed zeros (e.g. [-0.0,+0.0]) at `prec`.
    """
    check(len(a) == len(b) and len(a) > 0, "fmt_paired_ci length mismatch")
    diffs = [x - y for x, y in zip(a, b)]
    check(all(math.isfinite(d) for d in diffs), "Non-finite difference in fmt_paired_ci")
    n = len(diffs)
    if all(d == diffs[0] for d in diffs):
        if diffs[0] == 0.0:
            if bounded_span is not None:
                # Upward binary64 enclosure of M * (1 - 0.05**(1/n)) before ceiling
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
            return f"{mu:+.{prec}f}{unit} (nonconst; ±{half:.2e}{unit}, width<1e-{prec})"
        return f"{mu:+.{prec}f}{unit} (nonconst; subnormal width<1e-{prec})"
    return f"{mu:+.{prec}f}{unit} [{lo_s},{hi_s}]"


def _max_abs_diff(xs: Sequence[float], ys: Sequence[float], label: str = "vec") -> float:
    """Length-checked, finite-first max absolute difference (never masks NaNs or mismatched lengths)."""
    check(len(xs) == len(ys), f"Length mismatch in _max_abs_diff({label}): {len(xs)} vs {len(ys)}")
    m = 0.0
    for idx, (a, b) in enumerate(zip(xs, ys)):
        check(math.isfinite(a) and math.isfinite(b), f"Non-finite value in _max_abs_diff({label})[{idx}]: {a}, {b}")
        d = abs(a - b)
        if d > m:
            m = d
    return m


def wilson_ci(k: int, n: int, z: float = 1.959963984540054) -> Tuple[float, float]:
    if n <= 0:
        return 0.0, 1.0
    p = k / n
    denom = 1.0 + z * z / n
    center = (p + z * z / (2.0 * n)) / denom
    half = (z * math.sqrt((p * (1.0 - p) + z * z / (4.0 * n)) / n)) / denom
    return max(0.0, center - half), min(1.0, center + half)


def fmt_wilson(k: int, n: int) -> str:
    """Format binomial count k/n with two-sided 95% Wilson CI in percent."""
    lo, hi = wilson_ci(k, n)
    return f"{k}/{n}[{100.0 * lo:.1f},{100.0 * hi:.1f}]%"


def count_leaf_elements(obj: Any) -> int:
    """Recursive count of stored primitive scalars (non-hardcoded)."""
    if isinstance(obj, dict):
        return sum(count_leaf_elements(v) for v in obj.values())
    if isinstance(obj, (list, tuple)):
        return sum(count_leaf_elements(x) for x in obj)
    return 1


def deep_sizeof(obj: Any, seen: Optional[Set[int]] = None) -> int:
    """Recursive sys.getsizeof over Python object graph."""
    if seen is None:
        seen = set()
    oid = id(obj)
    if oid in seen:
        return 0
    seen.add(oid)
    sz = sys.getsizeof(obj)
    if isinstance(obj, dict):
        for k, v in obj.items():
            sz += deep_sizeof(k, seen) + deep_sizeof(v, seen)
    elif isinstance(obj, (list, tuple, set)):
        for x in obj:
            sz += deep_sizeof(x, seen)
    elif hasattr(obj, "__dict__"):
        sz += deep_sizeof(obj.__dict__, seen)
    return sz


def sample_noisy_symbol(true_y: int, k_dim: int, eta: float, u_err: float, err_idx: int) -> int:
    """Symmetric K-ary noisy channel driven by coupled exogenous draws."""
    if u_err >= eta:
        return true_y
    return err_idx if err_idx < true_y else err_idx + 1


def cyclic_derangement(seq: Sequence[int], shift: int = 1) -> Tuple[int, ...]:
    """Guaranteed derangement via cyclic shift mod len(seq)."""
    k_dim = len(seq)
    return tuple((y + shift) % k_dim for y in seq)


# ---------------------------------------------------------------------------
# Engine 1 (Module 2): StatefulLensWorld & RelationalChainObserver
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class LensConfig:
    depth_L: int          # L >= 1 (L=1 is direct open world)
    n_actions: int        # A paid actions {1..A}; 0 = WAIT
    k_labels: int         # K = 4
    eta_y: float          # symmetric label noise
    r_emit: float         # readout emission probability at open state z*=L-1
    eps_slip: float       # transition slip probability on secret prep action
    obs_z: bool = True    # whether physical state z_t is observable


class StatefulLensWorld:
    """Spring-loaded stateful access world (Module 2).

    - Physical state z in {0..L-1}; starts at z=0 (closed; or open if L=1).
    - WAIT (action 0) costs 0, emits None, springs z -> 0.
    - At z < L-1: action a == prep_keys[z] moves z -> z+1 w.p. (1 - eps_slip),
      else springs to 0; ALWAYS emits obs = None (zero immediate R2 info).
    - At z == L-1 (open): action a == read_key emits noisy R2(s) w.p. r_emit,
      else emits None; ALWAYS springs back to z -> 0.
    """

    def __init__(
        self,
        cfg: LensConfig,
        prep_keys: Tuple[int, ...],
        read_key: int,
        r2_law: Tuple[int, ...],
        s_seq: List[int],
        draws: List[Tuple[float, float, float, int]],
    ) -> None:
        check(len(prep_keys) == cfg.depth_L - 1, "prep_keys length must be L-1")
        self.cfg = cfg
        self.prep_keys = list(prep_keys)
        self.read_key = read_key
        self.r2_law = list(r2_law)
        self.s_seq = s_seq
        self.draws = draws
        self.z = 0

    def reset_state(self) -> None:
        self.z = 0

    def step(self, t_idx: int, action: int) -> Tuple[Optional[int], int]:
        """Execute action at 0-based tick t_idx. Returns (obs, observed_next_z)."""
        u_slip, u_emit, u_err, err_idx = self.draws[t_idx]
        s = self.s_seq[t_idx]
        obs: Optional[int] = None
        if action == 0:
            self.z = 0
        elif self.z < self.cfg.depth_L - 1:
            if action == self.prep_keys[self.z] and u_slip >= self.cfg.eps_slip:
                self.z += 1
            else:
                self.z = 0
        else:
            if action == self.read_key and u_emit < self.cfg.r_emit:
                obs = sample_noisy_symbol(self.r2_law[s], self.cfg.k_labels, self.cfg.eta_y, u_err, err_idx)
            self.z = 0
        obs_z_next = self.z if self.cfg.obs_z else 0
        return obs, obs_z_next


class RelationalChainObserver:
    """Model-based relational graph observer with acyclic Bellman chaining.

    Holds learned transition relations P_trans[z] (z = 0..L-2), readout
    relation P_read (at z* = L-1), and per-class target beliefs P_y[s].
    Supports:
      - `chaining=True`: acyclic single-attempt Bellman backward composition
        V(z) = max(0, max_{a!=0}[I_tr(z,a) + p_hit * V_bar(z+1) - tau_act]).
      - `chaining=False`: strict 1-step myopic EIG (no lookahead continuation).
      - `localize_drift=True` vs `False`: on unexpected access failure, either
        exact Bayesian localization to the broken sub-relation or full reset of
        both P_trans and P_read (fair same-z non-localizing rival).
    """

    def __init__(
        self,
        cfg: LensConfig,
        tau_act: float = M2_TAU,
        rho_y: float = 0.0,
        rho_trans: float = 0.0,
        rho_read: float = 0.0,
        chaining: bool = True,
        target_only_myopic: bool = False,
        localize_drift: bool = True,
        frozen_access: bool = False,
        p_trans_init: Optional[List[List[float]]] = None,
        p_read_init: Optional[List[float]] = None,
        act_order: Optional[Sequence[int]] = None,
    ) -> None:
        self.cfg = cfg
        self.tau_act = tau_act
        self.rho_y = rho_y
        self.rho_trans = rho_trans
        self.rho_read = rho_read
        self.chaining = chaining
        self.target_only_myopic = target_only_myopic
        self.localize_drift = localize_drift
        self.frozen_access = frozen_access
        self.act_order = list(act_order) if act_order is not None else list(range(1, cfg.n_actions + 1))

        A = cfg.n_actions
        K = cfg.k_labels
        if p_trans_init is not None:
            self.P_trans = [row[:] for row in p_trans_init]
        else:
            self.P_trans = [[1.0 / A] * A for _ in range(cfg.depth_L - 1)]
        if p_read_init is not None:
            self.P_read = p_read_init[:]
        else:
            self.P_read = [1.0 / A] * A
        self.P_y = [[1.0 / K] * K for _ in range(K)]
        self.last_tick = 0
        self.h_noise = hk(K, cfg.eta_y)
        self.lam = 1.0 - K * cfg.eta_y / (K - 1)

    def advance_to(self, tick: int) -> None:
        dt = tick - self.last_tick
        if dt <= 0:
            return
        K = self.cfg.k_labels
        A = self.cfg.n_actions
        if self.rho_y > 0.0:
            c_y = (1.0 - self.rho_y) ** dt
            u_y = (1.0 - c_y) / K
            for s in range(K):
                self.P_y[s] = [c_y * x + u_y for x in self.P_y[s]]
        if self.rho_trans > 0.0 and not self.frozen_access:
            c_t = (1.0 - self.rho_trans) ** dt
            u_t = (1.0 - c_t) / A
            for z in range(self.cfg.depth_L - 1):
                self.P_trans[z] = [c_t * x + u_t for x in self.P_trans[z]]
        if self.rho_read > 0.0 and not self.frozen_access:
            c_r = (1.0 - self.rho_read) ** dt
            u_r = (1.0 - c_r) / A
            self.P_read = [c_r * x + u_r for x in self.P_read]
        self.last_tick = tick

    def _target_eig_given_hit(self, py: Sequence[float]) -> float:
        K = self.cfg.k_labels
        u = 1.0 / K
        q_obs = [u + self.lam * (p - u) for p in py]
        return self.cfg.r_emit * max(0.0, ent_bits(q_obs) - self.h_noise)

    def _open_action_eig(self, s: int, a_idx: int) -> float:
        """1-step EIG at open state z*=L-1 for 0-based paid action a_idx."""
        p_a = self.P_read[a_idx]
        t_eig = p_a * self._target_eig_given_hit(self.P_y[s])
        if self.target_only_myopic:
            return t_eig
        r = self.cfg.r_emit
        r_eig = h2(p_a * r) - p_a * h2(r)
        return r_eig + t_eig

    def _trans_action_eig(self, z: int, a_idx: int) -> float:
        """1-step transition-learning EIG at level z < L-1."""
        if self.target_only_myopic:
            return 0.0
        p_a = self.P_trans[z][a_idx]
        p_suc = 1.0 - self.cfg.eps_slip
        return h2(p_a * p_suc) - p_a * h2(p_suc)

    def bellman_values(self, min_z: int = 0) -> Tuple[List[float], int]:
        """Acyclic single-attempt backward Bellman values V_bar[min_z..L-1] and exact action-eval count."""
        L = self.cfg.depth_L
        K = self.cfg.k_labels
        A = self.cfg.n_actions
        p_suc = 1.0 - self.cfg.eps_slip
        v_bar = [0.0] * L
        evals = 0
        # Open state z* = L-1: average over future i.i.d. uniform context s'
        sum_open = 0.0
        for s_p in range(K):
            best_s = 0.0
            for a_idx in range(A):
                evals += 1
                val = self._open_action_eig(s_p, a_idx) - self.tau_act
                if val > best_s:
                    best_s = val
            sum_open += best_s
        v_bar[L - 1] = sum_open / K
        if not self.chaining:
            return v_bar, evals
        # Backward chaining from z = L-2 down to min_z
        for z in range(L - 2, min_z - 1, -1):
            best_z = 0.0
            for a_idx in range(A):
                evals += 1
                p_hit = self.P_trans[z][a_idx] * p_suc
                val = self._trans_action_eig(z, a_idx) + p_hit * v_bar[z + 1] - self.tau_act
                if val > best_z:
                    best_z = val
            v_bar[z] = best_z
        return v_bar, evals

    def choose_action_with_ops(self, z: int, s: int) -> Tuple[int, float, int]:
        """Return (action_id in 0..A, net_value_above_WAIT, action_eval_count)."""
        L = self.cfg.depth_L
        p_suc = 1.0 - self.cfg.eps_slip
        if z == L - 1 or not self.chaining:
            v_bar: List[float] = []
            evals = 0
        else:
            v_bar, evals = self.bellman_values(min_z=z + 1)
        best_a = 0
        best_v = 0.0  # WAIT yields 0.0 net value (strictly > 0 required to act)
        for act in self.act_order:
            a_idx = act - 1
            evals += 1
            if z == L - 1:
                val = self._open_action_eig(s, a_idx) - self.tau_act
            else:
                cont = (self.P_trans[z][a_idx] * p_suc * v_bar[z + 1]) if self.chaining else 0.0
                val = self._trans_action_eig(z, a_idx) + cont - self.tau_act
            if val > best_v + 1e-15:
                best_v = val
                best_a = act
        return best_a, best_v, evals

    def choose_action(self, z: int, s: int) -> Tuple[int, float]:
        """Return (action_id in 0..A, net_value_above_WAIT)."""
        act, val, _ = self.choose_action_with_ops(z, s)
        return act, val

    def update(self, z_prev: int, s: int, action: int, obs: Optional[int], z_next: int) -> None:
        if action == 0:
            return
        L = self.cfg.depth_L
        A = self.cfg.n_actions
        K = self.cfg.k_labels
        a_idx = action - 1
        if z_prev < L - 1:
            if self.frozen_access:
                return
            p_prev_a = self.P_trans[z_prev][a_idx]
            if z_next == z_prev + 1:
                # Exact confirmation of prep key at level z_prev
                self.P_trans[z_prev] = [1.0 if i == a_idx else 0.0 for i in range(A)]
            else:
                # Failed transition (either wrong key or slip)
                if not self.localize_drift and p_prev_a > 0.50:
                    # Fair non-localizing rival: resets BOTH P_trans and P_read on unexpected access failure
                    for zl in range(L - 1):
                        self.P_trans[zl] = [1.0 / A] * A
                    self.P_read = [1.0 / A] * A
                eps = self.cfg.eps_slip
                new_pt = [self.P_trans[z_prev][i] * (eps if i == a_idx else 1.0) for i in range(A)]
                tot = sum(new_pt)
                if tot > 0.0:
                    self.P_trans[z_prev] = [x / tot for x in new_pt]
                else:
                    # Zero-likelihood surprise (e.g. deterministic drift with rho_trans=0): uniform fallback
                    self.P_trans[z_prev] = [1.0 / A] * A
        else:
            # Open state z* = L-1
            if obs is None:
                if self.frozen_access:
                    return
                p_prev_r = self.P_read[a_idx]
                if not self.localize_drift and p_prev_r > 0.50:
                    for zl in range(L - 1):
                        self.P_trans[zl] = [1.0 / A] * A
                    self.P_read = [1.0 / A] * A
                miss_p = 1.0 - self.cfg.r_emit
                new_pr = [self.P_read[i] * (miss_p if i == a_idx else 1.0) for i in range(A)]
                tot = sum(new_pr)
                if tot > 0.0:
                    self.P_read = [x / tot for x in new_pr]
                else:
                    self.P_read = [1.0 / A] * A
            else:
                if not self.frozen_access:
                    self.P_read = [1.0 if i == a_idx else 0.0 for i in range(A)]
                p_err = self.cfg.eta_y / (K - 1)
                new_py = [self.P_y[s][y] * ((1.0 - self.cfg.eta_y) if y == obs else p_err) for y in range(K)]
                tot_y = sum(new_py)
                self.P_y[s] = [x / tot_y for x in new_py]

    def predict_accuracy(self, true_r2: Sequence[int], eval_to: Sequence[Sequence[int]]) -> float:
        K = self.cfg.k_labels
        return sum(1 for s in range(K) if argmax_order(self.P_y[s], eval_to[s]) == true_r2[s]) / K


def flat_prefix_enum_action(
    obs_agent: RelationalChainObserver, z: int, s: int
) -> Tuple[int, float, int]:
    """Same-W1, same-observation Flat-Prefix-Enum rival (exact contingent stopping).

    Enumerates all contingent stopping prefixes of length m in 1..(L-1-z) over
    prep actions (plus context-wise optimal open-state value V_bar(z*) when m=L-1-z),
    making it mathematically identical to acyclic Bellman chaining on EVERY belief state.
    Returns (chosen_action, best_net_val, action_eval_count) in the same eval unit.
    """
    L = obs_agent.cfg.depth_L
    A = obs_agent.cfg.n_actions
    K = obs_agent.cfg.k_labels
    p_suc = 1.0 - obs_agent.cfg.eps_slip
    rem = L - z
    if rem == 1:
        best_a = 0
        best_v = 0.0
        evals = 0
        for act in obs_agent.act_order:
            evals += 1
            val = obs_agent._open_action_eig(s, act - 1) - obs_agent.tau_act
            if val > best_v + 1e-15:
                best_v = val
                best_a = act
        return best_a, best_v, evals

    # Context-wise optimal expected open-state value V_bar(z*) (K*A action evaluations)
    evals = 0
    sum_open = 0.0
    for s_p in range(K):
        best_s = 0.0
        for a_idx in range(A):
            evals += 1
            val = obs_agent._open_action_eig(s_p, a_idx) - obs_agent.tau_act
            if val > best_s:
                best_s = val
        sum_open += best_s
    v_open_bar = sum_open / K

    # Enumerate all contingent prefixes of length m in 1..(rem - 1), evaluating backward
    # with the exact same IEEE-754 parenthesization as RelationalChainObserver.bellman_values()
    root_best = [0.0] * A
    for m_len in range(1, rem):
        reach_open = (m_len == rem - 1)
        for seq in itertools.product(obs_agent.act_order, repeat=m_len):
            cont = v_open_bar if reach_open else 0.0
            for step_i in range(m_len - 1, -1, -1):
                zl = z + step_i
                a_idx = seq[step_i] - 1
                evals += 1
                p_hit = obs_agent.P_trans[zl][a_idx] * p_suc
                cont = obs_agent._trans_action_eig(zl, a_idx) + p_hit * cont - obs_agent.tau_act
            r_idx = seq[0] - 1
            if cont > root_best[r_idx]:
                root_best[r_idx] = cont
    # Shared root tie-break rule matching RelationalChainObserver.choose_action_with_ops()
    best_a = 0
    best_v = 0.0
    for act in obs_agent.act_order:
        v_a = root_best[act - 1]
        if v_a > best_v + 1e-15:
            best_v = v_a
            best_a = act
    return best_a, best_v, evals


def _blind_read_eig(py_s: Sequence[float], r_emit: float, eta_y: float) -> float:
    """Exact 1-step target EIG of a known read action in context s under symmetric K-ary noise."""
    k = len(py_s)
    lam = 1.0 - k * eta_y / (k - 1)
    inv_k = 1.0 / k
    q_y = [inv_k + lam * (p - inv_k) for p in py_s]
    return r_emit * max(0.0, ent_bits(q_y) - hk(k, eta_y))


def _blind_final_step_action(
    read_act: int, py_s: Sequence[float], r_emit: float, eta_y: float, tau_act: float
) -> int:
    """Post-discovery final-step policy consistent with E_s[max(0, F_s - tau)]: WAIT if net <= 1e-15."""
    fv = _blind_read_eig(py_s, r_emit, eta_y) - tau_act
    return read_act if fv > 1e-15 else 0


# ---------------------------------------------------------------------------
# Engine 2 (Module 3 & 4A): Unprojected 1,971-State Joint Mode-Gate-Target HMM
# ---------------------------------------------------------------------------


_ADD = operator.add
_MUL = operator.mul
_REP = itertools.repeat


def _scale_div(vec: List[float], tot: float) -> List[float]:
    """Divide non-negative vector by positive tot without reciprocal overflow on subnormal tot."""
    if tot > 1e-290:
        return list(map(_MUL, vec, _REP(1.0 / tot)))
    return [x / tot for x in vec]


def _has_tiny_pos(vec: Sequence[float]) -> bool:
    """True iff any positive entry is < 1e-295 (so p_i * lik_i could become subnormal for lik_i >= 1e-12)."""
    if not vec:
        return False
    m = min(vec)
    if m >= 1e-295:
        return False
    if m > 0.0:
        return True
    for x in vec:
        if 0.0 < x < 1e-295:
            return True
    return False


def _log_bayes_norm_blocks(
    blocks: Sequence[Tuple[Sequence[float], Any]],
    is_log_lik: bool = False,
) -> Optional[List[List[float]]]:
    """Log-space Bayes normalization for the conditioning step given the branch's binary64 prior.

    Scope (narrowed to the Bayes conditioning step itself, explicitly per branch):
      - Materialized / evolved conditioning branches (ExactJointModeGateFilter: WAIT->y on
        target-evolved pu_cur, paid->None and paid->y after _materialize(); ReversibleRoleFilter:
        paid->None and paid->y after _materialize()) invoke this helper whenever tot <= 1e-12,
        any positive conditional likelihood factor is < 1e-12 (including subnormal eta_y > 0
        via is_log_lik=True using math.log1p(-eta_y) and math.log(eta_y) - math.log(K3 - 1) to
        avoid premature linear rounding of eta_y/(K3-1) to 0.0), or any positive entry in that
        evolved belief vector is < 1e-295; on their linear fast path every positive prior*lik
        product computed is >= 1e-307 > DBL_MIN.
      - Role-anchored ReversibleRoleFilter WAIT->y branch applies pending _k_lag_y while
        leaving _k_lag_role pending (T_role commutes with the R2-only observation), and tests
        _has_tiny_pos(self.P) on that target-evolved, role-anchored vector self.P (not on the
        deferred role-evolved joint belief). On its linear fast path, every positive anchor-space
        product self.P[i] * lik_all[i] is >= 1e-307 > DBL_MIN; subsequent _materialize() applies
        T_role^k in ordinary linear binary64.
      - Cached-lazy ExactJointModeGateFilter WAIT->None branch (O(27) after anchor-marginal
        initialization; re-anchoring at > 1e100 materializes) runs its linear path whenever
        tot > 1e-12, (miss == 0.0 or miss >= 1e-12), and all positive entries in the shrunken
        UNGATED block _v_ung are >= 1e-295, bounding positive _v_ung[r2] * miss products
        >= 1e-307 > DBL_MIN when miss > 0. Gated (CS/DEC) states have likelihood identically 1.0
        and rescale via 1/tot (which is >= 1 up to a few ulps of normalization rounding), so
        tiny normal gated entries (e.g. 2**-1022) grow without shrinking.
      - Explicit non-guarantees: linear binary64 Markov prediction sweeps (advance_one_tick,
        _apply_ty_dt_*, _apply_tg_dt_*, _apply_trole_dt_*), lazy-anchor rescaling of already-
        subnormal gated mass, and ADF projection operate in ordinary binary64 and can round or
        erase subnormal entries; positive exact posteriors <= 2^-1075 round to 0.0 under
        IEEE-754 round-to-nearest-even (values strictly in (2^-1075, 2^-1074) round to 2^-1074,
        with ordinary binary64 ULP tolerance in math.exp(lw - log_z)).
    Returns None only if no state in the supplied prior vector has p > 0 and positive likelihood.
    """
    log_blocks: List[List[Optional[float]]] = []
    max_lw = -math.inf
    for priors, liks in blocks:
        if is_log_lik:
            if liks is None:
                log_blocks.append([None] * len(priors))
            elif isinstance(liks, (int, float)):
                ll = float(liks)
                row: List[Optional[float]] = []
                for p in priors:
                    if p > 0.0:
                        lw = math.log(p) + ll
                        row.append(lw)
                        if lw > max_lw:
                            max_lw = lw
                    else:
                        row.append(None)
                log_blocks.append(row)
            else:
                row = []
                for p, ll in zip(priors, liks):
                    if p > 0.0 and ll is not None:
                        lw = math.log(p) + ll
                        row.append(lw)
                        if lw > max_lw:
                            max_lw = lw
                    else:
                        row.append(None)
                log_blocks.append(row)
        else:
            if isinstance(liks, (int, float)):
                if liks <= 0.0:
                    log_blocks.append([None] * len(priors))
                else:
                    ll = math.log(float(liks))
                    row = []
                    for p in priors:
                        if p > 0.0:
                            lw = math.log(p) + ll
                            row.append(lw)
                            if lw > max_lw:
                                max_lw = lw
                        else:
                            row.append(None)
                    log_blocks.append(row)
            else:
                row = []
                for p, l in zip(priors, liks):
                    if p > 0.0 and l > 0.0:
                        lw = math.log(p) + math.log(l)
                        row.append(lw)
                        if lw > max_lw:
                            max_lw = lw
                    else:
                        row.append(None)
                log_blocks.append(row)
    if not math.isfinite(max_lw):
        return None
    tot = 0.0
    for row in log_blocks:
        tot += sum(math.exp(lw - max_lw) for lw in row if lw is not None)
    log_z = max_lw + math.log(tot)
    return [[math.exp(lw - log_z) if lw is not None else 0.0 for lw in row] for row in log_blocks]


def _apply_ty_dt_27(vec: List[float], c_y: float) -> List[float]:
    """Exact dt-tick uniform-redraw target hazard T_y^dt on a 27-state vector."""
    if c_y >= 1.0:
        return vec[:]
    u = (1.0 - c_y) / 3.0
    # Axis y0 (stride 9)
    v1 = [0.0] * 27
    for b in range(9):
        add = u * (vec[b] + vec[b + 9] + vec[b + 18])
        v1[b] = c_y * vec[b] + add
        v1[b + 9] = c_y * vec[b + 9] + add
        v1[b + 18] = c_y * vec[b + 18] + add
    # Axis y1 (stride 3)
    v2 = [0.0] * 27
    for y0 in (0, 9, 18):
        for y2 in (0, 1, 2):
            i0 = y0 + y2
            add = u * (v1[i0] + v1[i0 + 3] + v1[i0 + 6])
            v2[i0] = c_y * v1[i0] + add
            v2[i0 + 3] = c_y * v1[i0 + 3] + add
            v2[i0 + 6] = c_y * v1[i0 + 6] + add
    # Axis y2 (stride 1)
    v3 = [0.0] * 27
    for b in range(0, 27, 3):
        add = u * (v2[b] + v2[b + 1] + v2[b + 2])
        v3[b] = c_y * v2[b] + add
        v3[b + 1] = c_y * v2[b + 1] + add
        v3[b + 2] = c_y * v2[b + 2] + add
    return v3


def _apply_ty_dt_blocks(arr: List[float], c_y: float) -> List[float]:
    """Exact dt-tick target hazard T_y^dt across contiguous 27-state blocks (C-speed map)."""
    if c_y >= 1.0:
        return arr[:]
    n_tot = len(arr)
    uy = (1.0 - c_y) / 3.0
    cur = arr
    # Axis y0 (stride 9 within each 27-block)
    add_y0: List[float] = []
    for off in range(0, n_tot, 27):
        sa = [uy * (x0 + x1 + x2) for x0, x1, x2 in zip(cur[off : off + 9], cur[off + 9 : off + 18], cur[off + 18 : off + 27])]
        add_y0.extend(sa * 3)
    cur = list(map(_ADD, map(_MUL, cur, _REP(c_y)), add_y0))
    # Axis y1 (stride 3 within each 9-block)
    add_y1: List[float] = []
    for off in range(0, n_tot, 9):
        s0 = uy * (cur[off] + cur[off + 3] + cur[off + 6])
        s1 = uy * (cur[off + 1] + cur[off + 4] + cur[off + 7])
        s2 = uy * (cur[off + 2] + cur[off + 5] + cur[off + 8])
        add_y1.extend((s0, s1, s2, s0, s1, s2, s0, s1, s2))
    cur = list(map(_ADD, map(_MUL, cur, _REP(c_y)), add_y1))
    # Axis y2 (stride 1 within each 3-block)
    s2_list = [uy * (x0 + x1 + x2) for x0, x1, x2 in zip(cur[0::3], cur[1::3], cur[2::3])]
    add_y2 = [x for x in s2_list for _ in (0, 1, 2)]
    return list(map(_ADD, map(_MUL, cur, _REP(c_y)), add_y2))


def _apply_tg_dt_972(arr: List[float], c_g: float) -> List[float]:
    """Exact dt-tick gate hazard T_g^dt on 36x27=972 array (C-speed map)."""
    if c_g >= 1.0:
        return arr[:]
    ug = (1.0 - c_g) / 6.0
    # Gate axis pi1: 6 blocks of stride 162
    sa1 = [
        ug * (x0 + x1 + x2 + x3 + x4 + x5)
        for x0, x1, x2, x3, x4, x5 in zip(
            arr[0:162], arr[162:324], arr[324:486], arr[486:648], arr[648:810], arr[810:972]
        )
    ]
    cur = list(map(_ADD, map(_MUL, arr, _REP(c_g)), sa1 * 6))
    # Gate axis pi2: 6 blocks of stride 27 inside each 162-block
    add2: List[float] = []
    for off in (0, 162, 324, 486, 648, 810):
        sa2 = [
            ug * (x0 + x1 + x2 + x3 + x4 + x5)
            for x0, x1, x2, x3, x4, x5 in zip(
                cur[off : off + 27],
                cur[off + 27 : off + 54],
                cur[off + 54 : off + 81],
                cur[off + 81 : off + 108],
                cur[off + 108 : off + 135],
                cur[off + 135 : off + 162],
            )
        ]
        add2.extend(sa2 * 6)
    return list(map(_ADD, map(_MUL, cur, _REP(c_g)), add2))


def _apply_tg_dt_36(gm: List[float], c_g: float) -> List[float]:
    """Exact dt-tick gate hazard T_g^dt on a 36-element gate marginal."""
    if c_g >= 1.0:
        return gm[:]
    ug = (1.0 - c_g) / 6.0
    # Axis pi1: 6 blocks of 6
    sa1 = [ug * (gm[j] + gm[j + 6] + gm[j + 12] + gm[j + 18] + gm[j + 24] + gm[j + 30]) for j in range(6)]
    cur = [c_g * gm[p1 * 6 + p2] + sa1[p2] for p1 in range(6) for p2 in range(6)]
    # Axis pi2: 6 elements per p1 block
    out = [0.0] * 36
    for p1 in range(6):
        off = p1 * 6
        add = ug * sum(cur[off : off + 6])
        for p2 in range(6):
            out[off + p2] = c_g * cur[off + p2] + add
    return out


class ExactJointModeGateFilter:
    """Unprojected floating-point joint Bayesian HMM over 1,971 states (d=3, K=3):
      - Mode 0: UNGATED       (27 target states; exiting draws uniform gate in S3xS3)
      - Mode 1: CLOSED_SHUTTER (36 gates x 27 targets = 972 states)
      - Mode 2: DECOY_NOISE    (36 gates x 27 targets = 972 states)

    Uses exact lazy Kronecker evolution across consecutive WAIT->None ticks
    (O(27) per WAIT tick, single-shot C-speed Kronecker materialization on paid
    actions / emissions / serialization; algebraically identical to 1-tick runner
    to floating-point machine precision < 1e-14). Supports `adf_proj=True`
    ablation (conditional-on-mode product projection P(G,R2|M) <- P(G|M)P(R2|M)).
    """

    def __init__(
        self,
        r_emit: float = M3_R,
        eta_y: float = M3_ETA,
        rho_y: float = M3_RHO_Y,
        rho_g: float = M3_RHO_G,
        rho_mode: float = M3_RHO_MODE,
        tau_act: float = M3_TAU,
        mode_prior: Tuple[float, float, float] = (1.0 / 3.0, 1.0 / 3.0, 1.0 / 3.0),
        gate_prior: Optional[Sequence[float]] = None,
        adf_proj: bool = False,
        target_only: bool = False,
        act_order: Optional[Sequence[int]] = None,
    ) -> None:
        self.r_emit = r_emit
        self.eta_y = eta_y
        self.rho_y = rho_y
        self.rho_g = rho_g
        self.rho_mode = rho_mode
        self.tau_act = tau_act
        self.adf_proj = adf_proj
        self.target_only = target_only
        self.act_order = list(act_order) if act_order is not None else list(range(N_CTX3))

        s_mp = sum(mode_prior)
        m0, m1, m2 = mode_prior[0] / s_mp, mode_prior[1] / s_mp, mode_prior[2] / s_mp
        if gate_prior is None:
            gp = [1.0 / N_GATES3] * N_GATES3
        else:
            sg = sum(gate_prior)
            gp = [x / sg for x in gate_prior]

        inv_r2 = 1.0 / N_R2_3
        self.p_ung: List[float] = [m0 * inv_r2] * N_R2_3
        self.p_cs: List[float] = [m1 * gp[g] * inv_r2 for g in range(N_GATES3) for _ in range(N_R2_3)]
        self.p_dec: List[float] = [m2 * gp[g] * inv_r2 for g in range(N_GATES3) for _ in range(N_R2_3)]

        self.last_tick = 1
        self.last_ev_id = 0

        # Precompute fixed conditional observation entropies (bits)
        self.p_hit = 1.0 - eta_y
        self.p_err = eta_y / (K3 - 1)
        self.h_match = h2(r_emit) + r_emit * hk(K3, eta_y)
        self.h_decoy = h2(r_emit) + r_emit * math.log2(K3)

        # Lazy WAIT->None Kronecker anchor state (excluded from to_full_dict)
        self._k_lag = 0
        self._dirty = False
        self._reanchor_count = 0
        self._v_ung: List[float] = []
        self._v_cs_u: List[float] = []
        self._v_dec_u: List[float] = []
        self._c_cc = 1.0
        self._c_cd = 0.0
        self._c_dc = 0.0
        self._c_dd = 1.0
        self._anchor_ready = False
        self._m_cs0_y: List[float] = []
        self._m_dec0_y: List[float] = []
        self._gm_cs0: List[float] = []
        self._gm_dec0: List[float] = []
        self._cs0_tot = 0.0
        self._dec0_tot = 0.0
        self._s_cache: List[Optional[Tuple[Any, ...]]] = [None, None, None]
        self._r2_m1_cache: List[Optional[Tuple[Any, ...]]] = [None, None, None]
        self._r2_m2_cache: List[Optional[Tuple[Any, ...]]] = [None, None, None]
        self._reset_anchor()

    def _reset_anchor(self) -> None:
        self._k_lag = 0
        self._dirty = False
        self._v_ung = self.p_ung[:]
        self._v_cs_u = [0.0] * N_R2_3
        self._v_dec_u = [0.0] * N_R2_3
        self._c_cc = 1.0
        self._c_cd = 0.0
        self._c_dc = 0.0
        self._c_dd = 1.0
        self._anchor_ready = False
        self._s_cache = [None, None, None]
        self._r2_m1_cache = [None, None, None]
        self._r2_m2_cache = [None, None, None]

    def set_state(self, p_ung: Sequence[float], p_cs: Sequence[float], p_dec: Sequence[float]) -> None:
        """Set canonical state arrays directly and reset lazy anchor."""
        self.p_ung = [float(x) for x in p_ung]
        self.p_cs = [float(x) for x in p_cs]
        self.p_dec = [float(x) for x in p_dec]
        self._reset_anchor()

    def _ensure_anchor_marginals(self) -> None:
        if self._anchor_ready:
            return
        self._gm_cs0 = [sum(self.p_cs[g * 27 : (g + 1) * 27]) for g in range(N_GATES3)]
        self._gm_dec0 = [sum(self.p_dec[g * 27 : (g + 1) * 27]) for g in range(N_GATES3)]
        self._cs0_tot = sum(self._gm_cs0)
        self._dec0_tot = sum(self._gm_dec0)
        if self._cs0_tot > 0.0:
            self._m_cs0_y = [sum(self.p_cs[r2::27]) for r2 in range(27)]
        else:
            self._m_cs0_y = [0.0] * 27
            self._c_cc = 0.0
            self._c_dc = 0.0
        if self._dec0_tot > 0.0:
            self._m_dec0_y = [sum(self.p_dec[r2::27]) for r2 in range(27)]
        else:
            self._m_dec0_y = [0.0] * 27
            self._c_cd = 0.0
            self._c_dd = 0.0
        self._anchor_ready = True

    def _ensure_s_cache(self, s: int) -> Tuple[Any, ...]:
        cached = self._s_cache[s]
        if cached is not None:
            return cached
        self._ensure_anchor_marginals()
        r2_by_y = R2_BY_S_Y[s]
        b_cs = [[0.0, 0.0, 0.0] for _ in range(N_GATES3)]
        b_dec = [[0.0, 0.0, 0.0] for _ in range(N_GATES3)]
        m1_cs = [[0.0, 0.0, 0.0] for _ in range(D3)]
        m1_dec = [[0.0, 0.0, 0.0] for _ in range(D3)]
        m2_cs = [[[0.0, 0.0, 0.0] for _ in range(D3)] for _ in range(D3)]
        m2_dec = [[[0.0, 0.0, 0.0] for _ in range(D3)] for _ in range(D3)]
        mt_cs = [0.0, 0.0, 0.0]
        mt_dec = [0.0, 0.0, 0.0]
        has_cs = self._cs0_tot > 0.0
        has_dec = self._dec0_tot > 0.0
        y0_idx, y1_idx, y2_idx = r2_by_y[0], r2_by_y[1], r2_by_y[2]
        for g in range(N_GATES3):
            off = g * 27
            p1 = PERMS3[g // N_PERMS3]
            p2 = PERMS3[g % N_PERMS3]
            a1 = p1[s]
            if has_cs:
                pc = self.p_cs
                c0 = pc[off + y0_idx[0]] + pc[off + y0_idx[1]] + pc[off + y0_idx[2]] + pc[off + y0_idx[3]] + pc[off + y0_idx[4]] + pc[off + y0_idx[5]] + pc[off + y0_idx[6]] + pc[off + y0_idx[7]] + pc[off + y0_idx[8]]
                c1 = pc[off + y1_idx[0]] + pc[off + y1_idx[1]] + pc[off + y1_idx[2]] + pc[off + y1_idx[3]] + pc[off + y1_idx[4]] + pc[off + y1_idx[5]] + pc[off + y1_idx[6]] + pc[off + y1_idx[7]] + pc[off + y1_idx[8]]
                c2 = pc[off + y2_idx[0]] + pc[off + y2_idx[1]] + pc[off + y2_idx[2]] + pc[off + y2_idx[3]] + pc[off + y2_idx[4]] + pc[off + y2_idx[5]] + pc[off + y2_idx[6]] + pc[off + y2_idx[7]] + pc[off + y2_idx[8]]
                b_cs[g] = [c0, c1, c2]
                m1_cs[a1][0] += c0
                m1_cs[a1][1] += c1
                m1_cs[a1][2] += c2
                mt_cs[0] += c0
                mt_cs[1] += c1
                mt_cs[2] += c2
                for m_i in range(D3):
                    a2 = p2[m_i]
                    m2_cs[m_i][a2][0] += c0
                    m2_cs[m_i][a2][1] += c1
                    m2_cs[m_i][a2][2] += c2
            if has_dec:
                pd = self.p_dec
                d0 = pd[off + y0_idx[0]] + pd[off + y0_idx[1]] + pd[off + y0_idx[2]] + pd[off + y0_idx[3]] + pd[off + y0_idx[4]] + pd[off + y0_idx[5]] + pd[off + y0_idx[6]] + pd[off + y0_idx[7]] + pd[off + y0_idx[8]]
                d1 = pd[off + y1_idx[0]] + pd[off + y1_idx[1]] + pd[off + y1_idx[2]] + pd[off + y1_idx[3]] + pd[off + y1_idx[4]] + pd[off + y1_idx[5]] + pd[off + y1_idx[6]] + pd[off + y1_idx[7]] + pd[off + y1_idx[8]]
                d2 = pd[off + y2_idx[0]] + pd[off + y2_idx[1]] + pd[off + y2_idx[2]] + pd[off + y2_idx[3]] + pd[off + y2_idx[4]] + pd[off + y2_idx[5]] + pd[off + y2_idx[6]] + pd[off + y2_idx[7]] + pd[off + y2_idx[8]]
                b_dec[g] = [d0, d1, d2]
                m1_dec[a1][0] += d0
                m1_dec[a1][1] += d1
                m1_dec[a1][2] += d2
                mt_dec[0] += d0
                mt_dec[1] += d1
                mt_dec[2] += d2
                for m_i in range(D3):
                    a2 = p2[m_i]
                    m2_dec[m_i][a2][0] += d0
                    m2_dec[m_i][a2][1] += d1
                    m2_dec[m_i][a2][2] += d2
        tup = (b_cs, b_dec, m1_cs, m1_dec, m2_cs, m2_dec, mt_cs, mt_dec)
        self._s_cache[s] = tup
        return tup

    def _ensure_r2_m1_m2(self, s: int, m: int) -> Tuple[Any, Any, Any, Any]:
        """Anchor 27-state marginals along pi1(s)=a1 and pi2(m)=a2 (for exact target_only=True)."""
        c1 = self._r2_m1_cache[s]
        if c1 is None:
            m1_cs = [[0.0] * 27 for _ in range(D3)]
            m1_dec = [[0.0] * 27 for _ in range(D3)]
            for g in range(N_GATES3):
                a1 = PERMS3[g // N_PERMS3][s]
                off = g * 27
                t_c = m1_cs[a1]
                t_d = m1_dec[a1]
                pc = self.p_cs
                pd = self.p_dec
                for r2 in range(27):
                    t_c[r2] += pc[off + r2]
                    t_d[r2] += pd[off + r2]
            c1 = (m1_cs, m1_dec)
            self._r2_m1_cache[s] = c1
        c2 = self._r2_m2_cache[m]
        if c2 is None:
            m2_cs = [[0.0] * 27 for _ in range(D3)]
            m2_dec = [[0.0] * 27 for _ in range(D3)]
            for g in range(N_GATES3):
                a2 = PERMS3[g % N_PERMS3][m]
                off = g * 27
                t_c = m2_cs[a2]
                t_d = m2_dec[a2]
                pc = self.p_cs
                pd = self.p_dec
                for r2 in range(27):
                    t_c[r2] += pc[off + r2]
                    t_d[r2] += pd[off + r2]
            c2 = (m2_cs, m2_dec)
            self._r2_m2_cache[m] = c2
        return c1[0], c1[1], c2[0], c2[1]

    def _lazy_advance_one_tick(self) -> None:
        """Exact 1-tick lazy Kronecker transition in O(27) operations."""
        if self.rho_y == 0.0 and self.rho_g == 0.0 and self.rho_mode == 0.0:
            return
        self._k_lag += 1
        self._dirty = True
        if self.rho_mode <= 0.0:
            return
        self._ensure_anchor_marginals()
        stay = 1.0 - self.rho_mode
        leave = 0.5 * self.rho_mode
        cc, cd, dc, dd = self._c_cc, self._c_cd, self._c_dc, self._c_dd
        mcs, mdec = self._m_cs0_y, self._m_dec0_y
        vu, vcs, vdec = self._v_ung, self._v_cs_u, self._v_dec_u
        c_sum_cs = cc + dc
        c_sum_dec = cd + dd
        self._v_ung = [
            stay * vu[r2] + leave * (c_sum_cs * mcs[r2] + c_sum_dec * mdec[r2] + vcs[r2] + vdec[r2])
            for r2 in range(27)
        ]
        self._v_cs_u = [stay * vcs[r2] + leave * (vdec[r2] + vu[r2]) for r2 in range(27)]
        self._v_dec_u = [stay * vdec[r2] + leave * (vcs[r2] + vu[r2]) for r2 in range(27)]
        self._c_cc = stay * cc + leave * dc
        self._c_cd = stay * cd + leave * dd
        self._c_dc = stay * dc + leave * cc
        self._c_dd = stay * dd + leave * cd

    def _materialize(self) -> None:
        """Materialize canonical 1,971-state arrays via single-shot dt Kronecker sweep."""
        if not self._dirty:
            return
        k = self._k_lag
        c_y = (1.0 - self.rho_y) ** k if (k > 0 and self.rho_y > 0.0) else 1.0
        c_g = (1.0 - self.rho_g) ** k if (k > 0 and self.rho_g > 0.0) else 1.0

        self.p_ung = _apply_ty_dt_27(self._v_ung, c_y)
        cc, cd, dc, dd = self._c_cc, self._c_cd, self._c_dc, self._c_dd
        inv_g = 1.0 / N_GATES3

        # Reconstruct p_cs
        u_cs = [x * inv_g for x in _apply_ty_dt_27(self._v_cs_u, c_y)]
        has_u_cs = any(x != 0.0 for x in u_cs)
        has_cs0 = self._cs0_tot > 0.0 if self._anchor_ready else any(self.p_cs)
        has_dec0 = self._dec0_tot > 0.0 if self._anchor_ready else any(self.p_dec)
        use_cc = cc != 0.0 and has_cs0
        use_cd = cd != 0.0 and has_dec0
        if not use_cc and not use_cd:
            new_cs = (u_cs * N_GATES3) if has_u_cs else [0.0] * N_JOINT3
        else:
            if not use_cd:
                lin_cs = self.p_cs[:] if cc == 1.0 else list(map(_MUL, self.p_cs, _REP(cc)))
            elif not use_cc:
                lin_cs = self.p_dec[:] if cd == 1.0 else list(map(_MUL, self.p_dec, _REP(cd)))
            else:
                lin_cs = list(map(_ADD, map(_MUL, self.p_cs, _REP(cc)), map(_MUL, self.p_dec, _REP(cd))))
            if c_y < 1.0:
                lin_cs = _apply_ty_dt_blocks(lin_cs, c_y)
            if c_g < 1.0:
                lin_cs = _apply_tg_dt_972(lin_cs, c_g)
            new_cs = list(map(_ADD, lin_cs, u_cs * N_GATES3)) if has_u_cs else lin_cs

        # Reconstruct p_dec
        u_dec = [x * inv_g for x in _apply_ty_dt_27(self._v_dec_u, c_y)]
        has_u_dec = any(x != 0.0 for x in u_dec)
        use_dc = dc != 0.0 and has_cs0
        use_dd = dd != 0.0 and has_dec0
        if not use_dc and not use_dd:
            new_dec = (u_dec * N_GATES3) if has_u_dec else [0.0] * N_JOINT3
        else:
            if not use_dc:
                lin_dec = self.p_dec[:] if dd == 1.0 else list(map(_MUL, self.p_dec, _REP(dd)))
            elif not use_dd:
                lin_dec = self.p_cs[:] if dc == 1.0 else list(map(_MUL, self.p_cs, _REP(dc)))
            else:
                lin_dec = list(map(_ADD, map(_MUL, self.p_cs, _REP(dc)), map(_MUL, self.p_dec, _REP(dd))))
            if c_y < 1.0:
                lin_dec = _apply_ty_dt_blocks(lin_dec, c_y)
            if c_g < 1.0:
                lin_dec = _apply_tg_dt_972(lin_dec, c_g)
            new_dec = list(map(_ADD, lin_dec, u_dec * N_GATES3)) if has_u_dec else lin_dec

        self.p_cs = new_cs
        self.p_dec = new_dec
        self._reset_anchor()

    def advance_one_tick(self) -> None:
        """Exact 1-tick joint Markov transition (materializes immediately)."""
        self._lazy_advance_one_tick()
        self._materialize()

    def advance_to(self, tick: int) -> None:
        dt = tick - self.last_tick
        if dt <= 0:
            return
        if self.rho_y == 0.0 and self.rho_g == 0.0 and self.rho_mode == 0.0:
            self.last_tick = tick
            return
        for _ in range(dt):
            self._lazy_advance_one_tick()
        self.last_tick = tick

    def mode_probs(self) -> Tuple[float, float, float]:
        if not self._dirty:
            return sum(self.p_ung), sum(self.p_cs), sum(self.p_dec)
        self._ensure_anchor_marginals()
        pu = sum(self._v_ung)
        pcs = self._c_cc * self._cs0_tot + self._c_cd * self._dec0_tot + sum(self._v_cs_u)
        pdec = self._c_dc * self._cs0_tot + self._c_dd * self._dec0_tot + sum(self._v_dec_u)
        return pu, pcs, pdec

    def target_marginals(self) -> List[List[float]]:
        """Return exact P(R_2(s) = y) for s=0..2, y=0..2."""
        self._ensure_anchor_marginals()
        k = self._k_lag
        c_y = (1.0 - self.rho_y) ** k if (k > 0 and self.rho_y > 0.0) else 1.0
        c_cs = self._c_cc + self._c_dc
        c_dec = self._c_cd + self._c_dd
        r2_raw = [
            self._v_ung[r2] + self._v_cs_u[r2] + self._v_dec_u[r2] + c_cs * self._m_cs0_y[r2] + c_dec * self._m_dec0_y[r2]
            for r2 in range(27)
        ]
        u_y = (1.0 - c_y) / 3.0
        out: List[List[float]] = []
        for s in range(D3):
            raw_s = [sum(r2_raw[r2] for r2 in R2_BY_S_Y[s][y]) for y in range(K3)]
            tot_s = raw_s[0] + raw_s[1] + raw_s[2]
            add = u_y * tot_s
            out.append([c_y * raw_s[0] + add, c_y * raw_s[1] + add, c_y * raw_s[2] + add])
        return out

    def gate_marginal_given_gated(self) -> List[float]:
        """Exact marginal P(G = g | M in {CS, DEC}) over 36 gates."""
        self._ensure_anchor_marginals()
        c_cs = self._c_cc + self._c_dc
        c_dec = self._c_cd + self._c_dd
        gm_lin = [c_cs * self._gm_cs0[g] + c_dec * self._gm_dec0[g] for g in range(N_GATES3)]
        k = self._k_lag
        c_g = (1.0 - self.rho_g) ** k if (k > 0 and self.rho_g > 0.0) else 1.0
        gm_ev = _apply_tg_dt_36(gm_lin, c_g)
        u_add = (sum(self._v_cs_u) + sum(self._v_dec_u)) / N_GATES3
        gm = [x + u_add for x in gm_ev]
        tot = sum(gm)
        return [x / tot for x in gm] if tot > 0.0 else [1.0 / N_GATES3] * N_GATES3

    def map_key_at(self, s: int, m: int) -> Tuple[int, float]:
        """Return (MAP key in 0..8, max gate posterior prob over 36 gates)."""
        ctx = s * D3 + m
        gm = self.gate_marginal_given_gated()
        k_probs = [sum(gm[g] for g in GATES_BY_CTX_KEY_ALIGNED[ctx][k]) for k in range(N_CTX3)]
        return argmax_order(k_probs, self.act_order), max(gm)

    def predict_accuracy(self, true_r2: Sequence[int], eval_to: Sequence[Sequence[int]]) -> float:
        tm = self.target_marginals()
        return sum(1 for s in range(D3) if argmax_order(tm[s], eval_to[s]) == true_r2[s]) / D3

    def _aggregate_57(self, s: int, m: int) -> Tuple[List[float], List[List[float]], List[List[float]], float, float]:
        """Exact 57-cell aggregation for context (s, m) in O(36) operations from lazy anchor."""
        ctx = s * D3 + m
        k = self._k_lag
        c_y = (1.0 - self.rho_y) ** k if (k > 0 and self.rho_y > 0.0) else 1.0
        c_g = (1.0 - self.rho_g) ** k if (k > 0 and self.rho_g > 0.0) else 1.0
        u_y_fac = (1.0 - c_y) / 3.0

        r2_by_y = R2_BY_S_Y[s]
        vu = self._v_ung
        u_raw = [sum(vu[r2] for r2 in r2_by_y[y]) for y in range(K3)]
        u_add = u_y_fac * (u_raw[0] + u_raw[1] + u_raw[2])
        u_y = [c_y * u_raw[0] + u_add, c_y * u_raw[1] + u_add, c_y * u_raw[2] + u_add]

        vcs = self._v_cs_u
        vdec = self._v_dec_u
        vcs_raw = [sum(vcs[r2] for r2 in r2_by_y[y]) / N_CTX3 for y in range(K3)]
        vdec_raw = [sum(vdec[r2] for r2 in r2_by_y[y]) / N_CTX3 for y in range(K3)]

        b_cs, b_dec, m1_cs, m1_dec, m2_cs, m2_dec, mt_cs, mt_dec = self._ensure_s_cache(s)
        m2_cs_m = m2_cs[m]
        m2_dec_m = m2_dec[m]

        cc, cd, dc, dd = self._c_cc, self._c_cd, self._c_dc, self._c_dd
        w0 = c_g * c_g
        w1 = c_g * (1.0 - c_g) / 3.0
        w2 = (1.0 - c_g) * (1.0 - c_g) / 9.0

        # Precompute linear combinations of m1, m2, mt for CS and DEC
        mt_c = [cc * mt_cs[y] + cd * mt_dec[y] for y in range(3)]
        mt_d = [dc * mt_cs[y] + dd * mt_dec[y] for y in range(3)]
        m1_c = [[cc * m1_cs[a1][y] + cd * m1_dec[a1][y] for y in range(3)] for a1 in range(3)]
        m1_d = [[dc * m1_cs[a1][y] + dd * m1_dec[a1][y] for y in range(3)] for a1 in range(3)]
        m2_c = [[cc * m2_cs_m[a2][y] + cd * m2_dec_m[a2][y] for y in range(3)] for a2 in range(3)]
        m2_d = [[dc * m2_cs_m[a2][y] + dd * m2_dec_m[a2][y] for y in range(3)] for a2 in range(3)]

        cs_ky: List[List[float]] = []
        dec_ky: List[List[float]] = []
        p_cs_tot = 0.0
        p_dec_tot = 0.0
        g_by_k = GATES_BY_CTX_KEY_ALIGNED[ctx]
        for key in range(N_CTX3):
            a1, a2 = key // 3, key % 3
            g0, g1, g2, g3 = g_by_k[key]
            bc0, bc1, bc2, bc3 = b_cs[g0], b_cs[g1], b_cs[g2], b_cs[g3]
            bd0, bd1, bd2, bd3 = b_dec[g0], b_dec[g1], b_dec[g2], b_dec[g3]
            # Exact (T_g^k f) summed over 4 gates matching key, before T_{y_s}^k
            cr0 = w0 * (cc * (bc0[0] + bc1[0] + bc2[0] + bc3[0]) + cd * (bd0[0] + bd1[0] + bd2[0] + bd3[0])) + w1 * (m1_c[a1][0] + m2_c[a2][0]) + w2 * mt_c[0] + vcs_raw[0]
            cr1 = w0 * (cc * (bc0[1] + bc1[1] + bc2[1] + bc3[1]) + cd * (bd0[1] + bd1[1] + bd2[1] + bd3[1])) + w1 * (m1_c[a1][1] + m2_c[a2][1]) + w2 * mt_c[1] + vcs_raw[1]
            cr2 = w0 * (cc * (bc0[2] + bc1[2] + bc2[2] + bc3[2]) + cd * (bd0[2] + bd1[2] + bd2[2] + bd3[2])) + w1 * (m1_c[a1][2] + m2_c[a2][2]) + w2 * mt_c[2] + vcs_raw[2]
            cs_s = cr0 + cr1 + cr2
            c_add = u_y_fac * cs_s
            cs_ky.append([c_y * cr0 + c_add, c_y * cr1 + c_add, c_y * cr2 + c_add])
            p_cs_tot += cs_s

            dr0 = w0 * (dc * (bc0[0] + bc1[0] + bc2[0] + bc3[0]) + dd * (bd0[0] + bd1[0] + bd2[0] + bd3[0])) + w1 * (m1_d[a1][0] + m2_d[a2][0]) + w2 * mt_d[0] + vdec_raw[0]
            dr1 = w0 * (dc * (bc0[1] + bc1[1] + bc2[1] + bc3[1]) + dd * (bd0[1] + bd1[1] + bd2[1] + bd3[1])) + w1 * (m1_d[a1][1] + m2_d[a2][1]) + w2 * mt_d[1] + vdec_raw[1]
            dr2 = w0 * (dc * (bc0[2] + bc1[2] + bc2[2] + bc3[2]) + dd * (bd0[2] + bd1[2] + bd2[2] + bd3[2])) + w1 * (m1_d[a1][2] + m2_d[a2][2]) + w2 * mt_d[2] + vdec_raw[2]
            dec_s = dr0 + dr1 + dr2
            d_add = u_y_fac * dec_s
            dec_ky.append([c_y * dr0 + d_add, c_y * dr1 + d_add, c_y * dr2 + d_add])
            p_dec_tot += dec_s
        return u_y, cs_ky, dec_ky, p_cs_tot, p_dec_tot

    def _single_key_mode_eig(
        self,
        u_y: Sequence[float],
        cs_k: Sequence[float],
        dec_k: Sequence[float],
        p_ung_tot: float,
        p_cs_tot: float,
        p_dec_tot: float,
    ) -> float:
        """Exact I(M; O | a=k) for a single paid action k."""
        r = self.r_emit
        p_hit = self.p_hit
        p_err = self.p_err

        def _od(y_mass: Sequence[float], extra_dec: float, silent: float) -> Tuple[float, float, float, float]:
            tot_m = y_mass[0] + y_mass[1] + y_mass[2]
            p_none = silent + (1.0 - r) * (tot_m + extra_dec)
            dec_sym = r * extra_dec / K3
            return (
                p_none,
                r * (p_hit * y_mass[0] + p_err * (y_mass[1] + y_mass[2])) + dec_sym,
                r * (p_hit * y_mass[1] + p_err * (y_mass[0] + y_mass[2])) + dec_sym,
                r * (p_hit * y_mass[2] + p_err * (y_mass[0] + y_mass[1])) + dec_sym,
            )

        m_cs_k = cs_k[0] + cs_k[1] + cs_k[2]
        m_dec_k = dec_k[0] + dec_k[1] + dec_k[2]
        cs_sil = max(0.0, p_cs_tot - m_cs_k)
        dec_mis = max(0.0, p_dec_tot - m_dec_k)
        y_match = (u_y[0] + cs_k[0] + dec_k[0], u_y[1] + cs_k[1] + dec_k[1], u_y[2] + cs_k[2] + dec_k[2])
        h_marg = ent_bits(_od(y_match, dec_mis, cs_sil))
        h_o_m = 0.0
        if p_ung_tot > 1e-300:
            inv_u = 1.0 / p_ung_tot
            h_o_m += p_ung_tot * ent_bits(_od((u_y[0] * inv_u, u_y[1] * inv_u, u_y[2] * inv_u), 0.0, 0.0))
        if p_cs_tot > 1e-300:
            inv_c = 1.0 / p_cs_tot
            h_o_m += p_cs_tot * ent_bits(_od((cs_k[0] * inv_c, cs_k[1] * inv_c, cs_k[2] * inv_c), 0.0, cs_sil * inv_c))
        if p_dec_tot > 1e-300:
            inv_d = 1.0 / p_dec_tot
            h_o_m += p_dec_tot * ent_bits(_od((dec_k[0] * inv_d, dec_k[1] * inv_d, dec_k[2] * inv_d), dec_mis * inv_d, 0.0))
        return max(0.0, h_marg - h_o_m)

    def action_eigs(self, s: int, m: int, compute_mode_eig: bool = True) -> Tuple[float, List[float], List[float]]:
        """Return (wait_eig, paid_eigs[0..8], paid_mode_eigs[0..8]).

        If self.target_only is False: computes exact I(M, G, R_2; O | a).
        If self.target_only is True: computes exact I(R_2; O | a).
        If compute_mode_eig is True: returns exact I(M; O | a) in paid_mode_eigs.
        """
        r = self.r_emit
        p_hit = self.p_hit
        p_err = self.p_err
        u_y, cs_ky, dec_ky, p_cs_tot, p_dec_tot = self._aggregate_57(s, m)
        p_ung_tot = u_y[0] + u_y[1] + u_y[2]
        log2 = math.log2
        r_hit = r * p_hit
        r_err = r * p_err
        r_dec3 = r / 3.0
        one_m_r = 1.0 - r

        def _obs_dist_from_y(y_mass: Sequence[float], extra_dec_mass: float, silent_mass: float) -> Tuple[float, float, float, float]:
            tot_m = y_mass[0] + y_mass[1] + y_mass[2]
            p_none = silent_mass + one_m_r * (tot_m + extra_dec_mass)
            dec_sym = r_dec3 * extra_dec_mass
            p0 = r_hit * y_mass[0] + r_err * (y_mass[1] + y_mass[2]) + dec_sym
            p1 = r_hit * y_mass[1] + r_err * (y_mass[0] + y_mass[2]) + dec_sym
            p2 = r_hit * y_mass[2] + r_err * (y_mass[0] + y_mass[1]) + dec_sym
            return p_none, p0, p1, p2

        # Exact WAIT observation distribution
        w_dist = _obs_dist_from_y(u_y, 0.0, p_cs_tot + p_dec_tot)
        h_w_marg = ent_bits(w_dist)

        if not self.target_only:
            wait_eig = max(0.0, h_w_marg - p_ung_tot * self.h_match)
        else:
            # Exact I(R_2; O | WAIT) from lazy anchor with inlined 3-term entropy
            k_lag = self._k_lag
            c_y = (1.0 - self.rho_y) ** k_lag if (k_lag > 0 and self.rho_y > 0.0) else 1.0
            c_g = (1.0 - self.rho_g) ** k_lag if (k_lag > 0 and self.rho_g > 0.0) else 1.0
            cc, cd, dc, dd = self._c_cc, self._c_cd, self._c_dc, self._c_dd
            p_ung_now = _apply_ty_dt_27(self._v_ung, c_y)
            cs_r2_raw = [cc * self._m_cs0_y[r2] + cd * self._m_dec0_y[r2] + self._v_cs_u[r2] for r2 in range(27)]
            dec_r2_raw = [dc * self._m_cs0_y[r2] + dd * self._m_dec0_y[r2] + self._v_dec_u[r2] for r2 in range(27)]
            cs_r2_tot = _apply_ty_dt_27(cs_r2_raw, c_y)
            dec_r2_tot = _apply_ty_dt_27(dec_r2_raw, c_y)
            r2_m = [p_ung_now[r2] + cs_r2_tot[r2] + dec_r2_tot[r2] for r2 in range(27)]

            h_cond_w = 0.0
            for r2 in range(27):
                pr2 = r2_m[r2]
                if pr2 <= 1e-300:
                    continue
                pu = p_ung_now[r2] / pr2
                pn = 1.0 - pu * r
                ph = r_hit * pu
                pe = r_err * pu
                h = 0.0
                if pn > 1e-300:
                    h -= pn * log2(pn)
                if ph > 1e-300:
                    h -= ph * log2(ph)
                if pe > 1e-300:
                    h -= 2.0 * pe * log2(pe)
                h_cond_w += pr2 * h
            wait_eig = max(0.0, h_w_marg - h_cond_w)

            # Prepare lazy 27-state marginals for paid actions under target_only=True
            ctx = s * D3 + m
            m1_cs_r2, m1_dec_r2, m2_cs_r2, m2_dec_r2 = self._ensure_r2_m1_m2(s, m)
            w0 = c_g * c_g
            w1 = c_g * (1.0 - c_g) / 3.0
            w2 = (1.0 - c_g) * (1.0 - c_g) / 9.0
            inv9 = 1.0 / 9.0
            mt_c_r2 = [cc * self._m_cs0_y[r2] + cd * self._m_dec0_y[r2] for r2 in range(27)]
            mt_d_r2 = [dc * self._m_cs0_y[r2] + dd * self._m_dec0_y[r2] for r2 in range(27)]

        if compute_mode_eig:
            if p_ung_tot > 1e-300:
                inv_u = 1.0 / p_ung_tot
                h_o_given_ung = ent_bits(_obs_dist_from_y([x * inv_u for x in u_y], 0.0, 0.0))
            else:
                h_o_given_ung = 0.0

        paid_eigs: List[float] = []
        paid_mode_eigs: List[float] = []
        for k in range(N_CTX3):
            cs_k = cs_ky[k]
            dec_k = dec_ky[k]
            m_cs_k = cs_k[0] + cs_k[1] + cs_k[2]
            m_dec_k = dec_k[0] + dec_k[1] + dec_k[2]
            cs_sil = max(0.0, p_cs_tot - m_cs_k)
            dec_mis = max(0.0, p_dec_tot - m_dec_k)
            y_match = (u_y[0] + cs_k[0] + dec_k[0], u_y[1] + cs_k[1] + dec_k[1], u_y[2] + cs_k[2] + dec_k[2])
            o_dist = _obs_dist_from_y(y_match, dec_mis, cs_sil)
            h_marg = ent_bits(o_dist)

            if compute_mode_eig:
                h_o_m = p_ung_tot * h_o_given_ung
                if p_cs_tot > 1e-300:
                    inv_c = 1.0 / p_cs_tot
                    h_o_m += p_cs_tot * ent_bits(_obs_dist_from_y([x * inv_c for x in cs_k], 0.0, cs_sil * inv_c))
                if p_dec_tot > 1e-300:
                    inv_d = 1.0 / p_dec_tot
                    h_o_m += p_dec_tot * ent_bits(_obs_dist_from_y([x * inv_d for x in dec_k], dec_mis * inv_d, 0.0))
                paid_mode_eigs.append(max(0.0, h_marg - h_o_m))

            if not self.target_only:
                m_match_tot = p_ung_tot + m_cs_k + m_dec_k
                h_cond = m_match_tot * self.h_match + dec_mis * self.h_decoy
                paid_eigs.append(max(0.0, h_marg - h_cond))
            else:
                # Exact I(R_2; O | a=k) using commuting T_y^k(sum_{g in G_k} T_g^k f) + inlined 3-term entropy
                a1, a2 = k // 3, k % 3
                g0, g1, g2, g3 = GATES_BY_CTX_KEY_ALIGNED[ctx][k]
                o0, o1, o2, o3 = g0 * 27, g1 * 27, g2 * 27, g3 * 27
                pc, pd = self.p_cs, self.p_dec
                m1c, m1d = m1_cs_r2[a1], m1_dec_r2[a1]
                m2c, m2d = m2_cs_r2[a2], m2_dec_r2[a2]
                vcs, vdec = self._v_cs_u, self._v_dec_u
                c_raw = [
                    w0 * (cc * (pc[o0 + r2] + pc[o1 + r2] + pc[o2 + r2] + pc[o3 + r2]) + cd * (pd[o0 + r2] + pd[o1 + r2] + pd[o2 + r2] + pd[o3 + r2]))
                    + w1 * (cc * (m1c[r2] + m2c[r2]) + cd * (m1d[r2] + m2d[r2]))
                    + w2 * mt_c_r2[r2]
                    + inv9 * vcs[r2]
                    for r2 in range(27)
                ]
                d_raw = [
                    w0 * (dc * (pc[o0 + r2] + pc[o1 + r2] + pc[o2 + r2] + pc[o3 + r2]) + dd * (pd[o0 + r2] + pd[o1 + r2] + pd[o2 + r2] + pd[o3 + r2]))
                    + w1 * (dc * (m1c[r2] + m2c[r2]) + dd * (m1d[r2] + m2d[r2]))
                    + w2 * mt_d_r2[r2]
                    + inv9 * vdec[r2]
                    for r2 in range(27)
                ]
                c_m_vec = _apply_ty_dt_27(c_raw, c_y)
                d_m_vec = _apply_ty_dt_27(d_raw, c_y)
                h_cond_r2 = 0.0
                for r2 in range(27):
                    pr2 = r2_m[r2]
                    if pr2 <= 1e-300:
                        continue
                    inv_pr2 = 1.0 / pr2
                    c_m = c_m_vec[r2]
                    d_m = d_m_vec[r2]
                    match_p = (p_ung_now[r2] + c_m + d_m) * inv_pr2
                    dec_mis_p = dec_r2_tot[r2] - d_m
                    dec_mis_p = dec_mis_p * inv_pr2 if dec_mis_p > 0.0 else 0.0
                    cs_sil_p = cs_r2_tot[r2] - c_m
                    cs_sil_p = cs_sil_p * inv_pr2 if cs_sil_p > 0.0 else 0.0
                    pn = cs_sil_p + one_m_r * (match_p + dec_mis_p)
                    ds = r_dec3 * dec_mis_p
                    ph = r_hit * match_p + ds
                    pe = r_err * match_p + ds
                    h = 0.0
                    if pn > 1e-300:
                        h -= pn * log2(pn)
                    if ph > 1e-300:
                        h -= ph * log2(ph)
                    if pe > 1e-300:
                        h -= 2.0 * pe * log2(pe)
                    h_cond_r2 += pr2 * h
                paid_eigs.append(max(0.0, h_marg - h_cond_r2))

        return wait_eig, paid_eigs, paid_mode_eigs

    def choose_action(self, s: int, m: int, need_mode_eig: bool = False) -> Tuple[Optional[int], float, float]:
        """Return (None for WAIT or key in 0..8, selected_total_eig, selected_mode_eig)."""
        w_eig, p_eigs, _ = self.action_eigs(s, m, compute_mode_eig=False)
        best_k: Optional[int] = None
        best_net = w_eig
        best_tot = w_eig
        for k in self.act_order:
            net = p_eigs[k] - self.tau_act
            if net > best_net + 1e-15:
                best_net = net
                best_k = k
                best_tot = p_eigs[k]
        if best_k is None:
            if not need_mode_eig:
                return None, best_tot, 0.0
            p_u = self.mode_probs()[0]
            w_meig = max(0.0, h2(self.r_emit * p_u) - p_u * h2(self.r_emit))
            return None, best_tot, w_meig
        if not need_mode_eig:
            return best_k, best_tot, 0.0
        u_y, cs_ky, dec_ky, p_cs_tot, p_dec_tot = self._aggregate_57(s, m)
        meig = self._single_key_mode_eig(u_y, cs_ky[best_k], dec_ky[best_k], u_y[0] + u_y[1] + u_y[2], p_cs_tot, p_dec_tot)
        return best_k, best_tot, meig

    def _adf_project_block(self, arr: List[float]) -> List[float]:
        """Conditional-on-mode product projection P(G, R2 | M) <- P(G | M) P(R2 | M)."""
        tot = sum(arr)
        if tot <= 1e-300:
            return arr
        inv_t = 1.0 / tot
        gm = [sum(arr[g * 27 : (g + 1) * 27]) * inv_t for g in range(N_GATES3)]
        ym = [sum(arr[r2::27]) * inv_t for r2 in range(27)]
        return [tot * gm[g] * ym[r2] for g in range(N_GATES3) for r2 in range(27)]

    def update(self, ev_id: int, tick: int, s: int, m: int, action: Optional[int], obs: Optional[int]) -> bool:
        """Exact Bayes update (ordered monotone ev_id watermark rejects duplicates with 0-delta)."""
        if ev_id <= self.last_ev_id:
            return False
        self.last_ev_id = ev_id
        self.advance_to(tick)

        r = self.r_emit
        p_hit = self.p_hit
        p_err = self.p_err
        ctx = s * D3 + m

        if action is None:
            # WAIT action: emits only under UNGATED
            if obs is None:
                # Exact O(27) lazy update without materializing 972-state arrays!
                miss = 1.0 - r
                u_sum = sum(self._v_ung)
                if u_sum == 0.0:
                    return True
                self._ensure_anchor_marginals()
                new_u = [x * miss for x in self._v_ung]
                pcs_sum = self._c_cc * self._cs0_tot + self._c_cd * self._dec0_tot + sum(self._v_cs_u)
                pdec_sum = self._c_dc * self._cs0_tot + self._c_dd * self._dec0_tot + sum(self._v_dec_u)
                tot = sum(new_u) + pcs_sum + pdec_sum
                if tot > 1e-12 and (miss == 0.0 or miss >= 1e-12) and not _has_tiny_pos(self._v_ung):
                    inv = 1.0 / tot
                    self._v_ung = [x * inv for x in new_u]
                    self._v_cs_u = [x * inv for x in self._v_cs_u]
                    self._v_dec_u = [x * inv for x in self._v_dec_u]
                    if self._cs0_tot > 0.0:
                        self._c_cc *= inv
                        self._c_dc *= inv
                    else:
                        self._c_cc = 0.0
                        self._c_dc = 0.0
                    if self._dec0_tot > 0.0:
                        self._c_cd *= inv
                        self._c_dd *= inv
                    else:
                        self._c_cd = 0.0
                        self._c_dd = 0.0
                    self._dirty = True
                    if max(self._c_cc, self._c_cd, self._c_dc, self._c_dd) > 1e100:
                        self._reanchor_count += 1
                        self._materialize()
                else:
                    # Low-normalizer / tiny-likelihood / tiny-prior fallback: materialize and normalize in log-space
                    self._materialize()
                    fb = _log_bayes_norm_blocks([(self.p_ung, miss), (self.p_cs, 1.0), (self.p_dec, 1.0)])
                    if fb is not None:
                        self.p_ung, self.p_cs, self.p_dec = fb
                        self._reanchor_count += 1
                        self._reset_anchor()
                return True
            else:
                # WAIT emission proves UNGATED (zero likelihood for CS and DEC); common positive r cancels!
                if r <= 0.0:
                    self._materialize()
                    return True
                k = self._k_lag
                c_y = (1.0 - self.rho_y) ** k if (k > 0 and self.rho_y > 0.0) else 1.0
                pu_cur = _apply_ty_dt_27(self._v_ung, c_y)
                lik_u = [p_hit if R2_DIGITS3[r2][s] == obs else p_err for r2 in range(27)]
                new_u = [pu_cur[r2] * lik_u[r2] for r2 in range(27)]
                tot = sum(new_u)
                fast_lik_ok = (p_hit == 0.0 or p_hit >= 1e-12) and (self.eta_y == 0.0 or p_err >= 1e-12)
                if tot > 1e-12 and fast_lik_ok and not _has_tiny_pos(pu_cur):
                    self.p_ung = _scale_div(new_u, tot)
                    self.p_cs = [0.0] * N_JOINT3
                    self.p_dec = [0.0] * N_JOINT3
                    self._reset_anchor()
                else:
                    lp_hit = math.log1p(-self.eta_y) if self.eta_y < 1.0 else None
                    lp_err = (math.log(self.eta_y) - math.log(K3 - 1)) if self.eta_y > 0.0 else None
                    ll_u = [lp_hit if R2_DIGITS3[r2][s] == obs else lp_err for r2 in range(27)]
                    fb = _log_bayes_norm_blocks([(pu_cur, ll_u)], is_log_lik=True)
                    if fb is not None:
                        self.p_ung = fb[0]
                        self.p_cs = [0.0] * N_JOINT3
                        self.p_dec = [0.0] * N_JOINT3
                        self._reset_anchor()
                    else:
                        self._materialize()
                return True

        # Paid action k in 0..8 -> materialize before exact joint update
        self._materialize()
        match_set = set(GATES_BY_CTX_KEY_ALIGNED[ctx][action])
        updated = False
        has_tiny_prior = _has_tiny_pos(self.p_ung) or _has_tiny_pos(self.p_cs) or _has_tiny_pos(self.p_dec)
        if obs is None:
            miss = 1.0 - r
            new_u = [x * miss for x in self.p_ung]
            new_cs = self.p_cs[:]
            for g in match_set:
                off = g * 27
                for r2 in range(27):
                    new_cs[off + r2] *= miss
            new_dec = list(map(_MUL, self.p_dec, _REP(miss)))
            tot = sum(new_u) + sum(new_cs) + sum(new_dec)
            if tot > 1e-12 and (miss == 0.0 or miss >= 1e-12) and not has_tiny_prior:
                self.p_ung = _scale_div(new_u, tot)
                self.p_cs = _scale_div(new_cs, tot)
                self.p_dec = _scale_div(new_dec, tot)
                updated = True
            else:
                lik_cs = [miss if (g in match_set) else 1.0 for g in range(N_GATES3) for _ in range(27)]
                fb = _log_bayes_norm_blocks([(self.p_ung, miss), (self.p_cs, lik_cs), (self.p_dec, miss)])
                if fb is not None:
                    self.p_ung, self.p_cs, self.p_dec = fb
                    updated = True
        else:
            if r <= 0.0:
                return True
            # Common positive emission rate r cancels across all emitting states (UNGATED, matching CS/DEC, mismatching DEC)
            l_match = [p_hit if R2_DIGITS3[r2][s] == obs else p_err for r2 in range(27)]
            l_dec = 1.0 / K3
            new_u = [self.p_ung[r2] * l_match[r2] for r2 in range(27)]
            new_cs = [0.0] * N_JOINT3
            new_dec = list(map(_MUL, self.p_dec, _REP(l_dec)))
            for g in match_set:
                off = g * 27
                for r2 in range(27):
                    idx = off + r2
                    lm = l_match[r2]
                    new_cs[idx] = self.p_cs[idx] * lm
                    new_dec[idx] = self.p_dec[idx] * lm
            tot = sum(new_u) + sum(new_cs) + sum(new_dec)
            fast_lik_ok = (p_hit == 0.0 or p_hit >= 1e-12) and (self.eta_y == 0.0 or p_err >= 1e-12)
            if tot > 1e-12 and fast_lik_ok and not has_tiny_prior:
                self.p_ung = _scale_div(new_u, tot)
                self.p_cs = _scale_div(new_cs, tot)
                self.p_dec = _scale_div(new_dec, tot)
                updated = True
            else:
                lp_hit = math.log1p(-self.eta_y) if self.eta_y < 1.0 else None
                lp_err = (math.log(self.eta_y) - math.log(K3 - 1)) if self.eta_y > 0.0 else None
                lp_dec = -math.log(K3)
                ll_match = [lp_hit if R2_DIGITS3[r2][s] == obs else lp_err for r2 in range(27)]
                ll_cs = [ll_match[r2] if (g in match_set) else None for g in range(N_GATES3) for r2 in range(27)]
                ll_dec = [ll_match[r2] if (g in match_set) else lp_dec for g in range(N_GATES3) for r2 in range(27)]
                fb = _log_bayes_norm_blocks([(self.p_ung, ll_match), (self.p_cs, ll_cs), (self.p_dec, ll_dec)], is_log_lik=True)
                if fb is not None:
                    self.p_ung, self.p_cs, self.p_dec = fb
                    updated = True
            # If updated is False (genuinely impossible observation under static zero-support model): leave posterior unchanged

        if updated and self.adf_proj:
            self.p_cs = self._adf_project_block(self.p_cs)
            self.p_dec = self._adf_project_block(self.p_dec)
        self._reset_anchor()
        return True

    def to_full_dict(self) -> Dict[str, Any]:
        """Lossless canonical IEEE-754 state + configuration snapshot (materialized)."""
        self._materialize()
        return {
            "config": {
                "r_emit": self.r_emit,
                "eta_y": self.eta_y,
                "rho_y": self.rho_y,
                "rho_g": self.rho_g,
                "rho_mode": self.rho_mode,
                "tau_act": self.tau_act,
                "adf_proj": self.adf_proj,
                "target_only": self.target_only,
                "act_order": list(self.act_order),
            },
            "last_tick": self.last_tick,
            "last_ev_id": self.last_ev_id,
            "p_ung": list(self.p_ung),
            "p_cs": list(self.p_cs),
            "p_dec": list(self.p_dec),
        }

    @classmethod
    def from_full_dict(cls, d: Dict[str, Any]) -> "ExactJointModeGateFilter":
        cfg = d["config"]
        obj = cls(
            r_emit=cfg["r_emit"],
            eta_y=cfg["eta_y"],
            rho_y=cfg["rho_y"],
            rho_g=cfg["rho_g"],
            rho_mode=cfg["rho_mode"],
            tau_act=cfg["tau_act"],
            adf_proj=cfg["adf_proj"],
            target_only=cfg["target_only"],
            act_order=cfg["act_order"],
        )
        obj.last_tick = int(d["last_tick"])
        obj.last_ev_id = int(d["last_ev_id"])
        obj.set_state(d["p_ung"], d["p_cs"], d["p_dec"])
        return obj


# ---------------------------------------------------------------------------
# Engine 3 (Module 3B-(i)): Supplied Structural Family Selector {ALIGNED, SWAPPED, FLAT_IND}
# ---------------------------------------------------------------------------


class StructuralFamilyFilter:
    """Exact closed-shutter Bayesian selection over supplied structural families:
      - Family 0: ALIGNED  (36 factored gates g(s,m) = (pi1(s), pi2(m)))
      - Family 1: SWAPPED  (36 factored gates g(s,m) = (pi1(m), pi2(s)))
      - Family 2: FLAT_IND (9 independent uniform keys, 9x9 exact product posterior under CLOSED)
    Plus exact independent 3-class target posterior P_y[0..2] (since CLOSED non-emissions
    factor out of target beliefs!).
    """

    def __init__(
        self,
        r_emit: float = M3_R,
        eta_y: float = M3_ETA,
        tau_act: float = M3_TAU,
        fam_prior: Tuple[float, float, float] = (1.0 / 3.0, 1.0 / 3.0, 1.0 / 3.0),
        act_order: Optional[Sequence[int]] = None,
    ) -> None:
        self.r_emit = r_emit
        self.eta_y = eta_y
        self.tau_act = tau_act
        self.act_order = list(act_order) if act_order is not None else list(range(N_CTX3))
        sf = sum(fam_prior)
        self.P_fam = [x / sf for x in fam_prior]
        self.P_aligned = [1.0 / N_GATES3] * N_GATES3
        self.P_swapped = [1.0 / N_GATES3] * N_GATES3
        self.P_flat = [[1.0 / N_CTX3] * N_CTX3 for _ in range(N_CTX3)]
        self.P_y = [[1.0 / K3] * K3 for _ in range(D3)]
        self.h_noise = hk(K3, eta_y)
        self.lam = 1.0 - K3 * eta_y / (K3 - 1)

    def _key_match_probs(self, ctx: int) -> Tuple[List[float], List[float], List[float]]:
        pa = [sum(self.P_aligned[g] for g in GATES_BY_CTX_KEY_ALIGNED[ctx][k]) for k in range(N_CTX3)]
        ps = [sum(self.P_swapped[g] for g in GATES_BY_CTX_KEY_SWAPPED[ctx][k]) for k in range(N_CTX3)]
        pf = self.P_flat[ctx]
        return pa, ps, pf

    def _target_eig(self, s: int) -> float:
        u = 1.0 / K3
        q_obs = [u + self.lam * (p - u) for p in self.P_y[s]]
        return self.r_emit * max(0.0, ent_bits(q_obs) - self.h_noise)

    def choose_action(self, s: int, m: int, policy: str = "eig", conf_thresh: float = 0.95) -> Optional[int]:
        ctx = s * D3 + m
        pa, ps, pf = self._key_match_probs(ctx)
        w0, w1, w2 = self.P_fam
        p_match = [w0 * pa[k] + w1 * ps[k] + w2 * pf[k] for k in range(N_CTX3)]
        if policy == "conf_map":
            if max(self.P_y[s]) >= conf_thresh and max(p_match) >= conf_thresh:
                return None
            return argmax_order(p_match, self.act_order)
        # Joint EIG over (Family, Gate, Target)
        r = self.r_emit
        hr = h2(r)
        t_eig = self._target_eig(s)
        best_k: Optional[int] = None
        best_net = 0.0
        for k in self.act_order:
            pm = p_match[k]
            gate_fam_eig = h2(pm * r) - pm * hr
            tot_eig = gate_fam_eig + pm * t_eig
            net = tot_eig - self.tau_act
            if net > best_net + 1e-15:
                best_net = net
                best_k = k
        return best_k

    def update(self, s: int, m: int, action: Optional[int], obs: Optional[int]) -> None:
        if action is None:
            return
        ctx = s * D3 + m
        r = self.r_emit
        pa, ps, pf = self._key_match_probs(ctx)
        if obs is not None:
            # Marginal likelihood of emission indicator under each family = r * p_match_f
            lik = [r * pa[action], r * ps[action], r * pf[action]]
            # Update each family's internal gate posterior
            for fam_i, (arr, lookup) in enumerate(((self.P_aligned, GATES_BY_CTX_KEY_ALIGNED), (self.P_swapped, GATES_BY_CTX_KEY_SWAPPED))):
                if lik[fam_i] > 0.0:
                    ms = set(lookup[ctx][action])
                    na = [arr[g] if g in ms else 0.0 for g in range(N_GATES3)]
                    za = sum(na)
                    if za > 0.0:
                        if fam_i == 0:
                            self.P_aligned = [x / za for x in na]
                        else:
                            self.P_swapped = [x / za for x in na]
            if lik[2] > 0.0:
                self.P_flat[ctx] = [1.0 if k == action else 0.0 for k in range(N_CTX3)]
            # Update target belief
            p_err = self.eta_y / (K3 - 1)
            ny = [self.P_y[s][y] * ((1.0 - self.eta_y) if y == obs else p_err) for y in range(K3)]
            zy = sum(ny)
            self.P_y[s] = [x / zy for x in ny]
        else:
            # Non-emission marginal likelihood under family f: 1 - r * p_match_f
            lik = [1.0 - r * pa[action], 1.0 - r * ps[action], 1.0 - r * pf[action]]
            miss = 1.0 - r
            for fam_i, (arr, lookup) in enumerate(((self.P_aligned, GATES_BY_CTX_KEY_ALIGNED), (self.P_swapped, GATES_BY_CTX_KEY_SWAPPED))):
                ms = set(lookup[ctx][action])
                na = [arr[g] * (miss if g in ms else 1.0) for g in range(N_GATES3)]
                za = sum(na)
                if za > 0.0:
                    if fam_i == 0:
                        self.P_aligned = [x / za for x in na]
                    else:
                        self.P_swapped = [x / za for x in na]
            nf = [self.P_flat[ctx][k] * (miss if k == action else 1.0) for k in range(N_CTX3)]
            zf = sum(nf)
            if zf > 0.0:
                self.P_flat[ctx] = [x / zf for x in nf]

        new_f = [self.P_fam[i] * lik[i] for i in range(3)]
        zf = sum(new_f)
        if zf > 0.0:
            self.P_fam = [x / zf for x in new_f]

    def predict_accuracy(self, true_r2: Sequence[int], eval_to: Sequence[Sequence[int]]) -> float:
        return sum(1 for s in range(D3) if argmax_order(self.P_y[s], eval_to[s]) == true_r2[s]) / D3


# ---------------------------------------------------------------------------
# Engine 4 (Module 4B): Reversible 3,375-State Causal Role + Target HMM
# ---------------------------------------------------------------------------


def _apply_trole_dt_3375(arr: List[float], c5: float) -> List[float]:
    """Exact dt-tick role hazard T_role^dt across 5x5x5 roles on 3,375 array (C-speed map)."""
    if c5 >= 1.0:
        return arr[:]
    ur = (1.0 - c5) / 5.0
    # Role axis 0 (action 1): 5 blocks of 675
    sa0 = [
        ur * (x0 + x1 + x2 + x3 + x4)
        for x0, x1, x2, x3, x4 in zip(arr[0:675], arr[675:1350], arr[1350:2025], arr[2025:2700], arr[2700:3375])
    ]
    cur = list(map(_ADD, map(_MUL, arr, _REP(c5)), sa0 * 5))
    # Role axis 1 (action 2): 5 blocks of 135 within each 675-block
    add1: List[float] = []
    for off in (0, 675, 1350, 2025, 2700):
        sa1 = [
            ur * (x0 + x1 + x2 + x3 + x4)
            for x0, x1, x2, x3, x4 in zip(
                cur[off : off + 135],
                cur[off + 135 : off + 270],
                cur[off + 270 : off + 405],
                cur[off + 405 : off + 540],
                cur[off + 540 : off + 675],
            )
        ]
        add1.extend(sa1 * 5)
    cur = list(map(_ADD, map(_MUL, cur, _REP(c5)), add1))
    # Role axis 2 (action 3): 5 blocks of 27 within each 135-block
    add2: List[float] = []
    for off in range(0, N_ROLE_JOINT, 135):
        sa2 = [
            ur * (x0 + x1 + x2 + x3 + x4)
            for x0, x1, x2, x3, x4 in zip(
                cur[off : off + 27],
                cur[off + 27 : off + 54],
                cur[off + 54 : off + 81],
                cur[off + 81 : off + 108],
                cur[off + 108 : off + 135],
            )
        ]
        add2.extend(sa2 * 5)
    return list(map(_ADD, map(_MUL, cur, _REP(c5)), add2))


class ReversibleRoleFilter:
    """Unprojected floating-point joint Markov HMM over 5^3 x 27 = 3,375 states (K=3).

    - 3 anonymous paid actions a in {1, 2, 3}, each independently taking one of 5 roles:
        0: READ (emits R2(s) w/ noise eta_y, prob r_paid)
        1: W_0  (clamps output to 0 w/ noise eta_y, prob r_paid)
        2: W_1  (clamps output to 1 w/ noise eta_y, prob r_paid)
        3: W_2  (clamps output to 2 w/ noise eta_y, prob r_paid)
        4: LOCK (always emits None)
    - WAIT (a=0): emits exogenous passive anchor R2(s) w/ noise eta_y, prob p_ref; cost 0.
    - Separable Markov transitions:
        rho_role = total off-diagonal departure rate per action (uniform over 4 other roles);
        rho_y    = uniform redraw-with-replacement per target class s.
    Uses exact lazy Kronecker evolution across WAIT->None ticks (O(1) advance,
    15-cell exact marginal EIG for Joint EIG, single-shot C-speed materialization
    on paid actions / WAIT emissions; identical to sequential 1-tick runner to < 1e-14).
    """

    def __init__(
        self,
        p_ref: float = 0.10,
        r_paid: float = M4B_R_PAID,
        eta_y: float = M4B_ETA,
        rho_y: float = 0.0,
        rho_role: float = M4B_RHO_ROLE,
        tau_act: float = M4B_TAU,
        target_only: bool = False,
        act_order: Optional[Sequence[int]] = None,
    ) -> None:
        self.p_ref = p_ref
        self.r_paid = r_paid
        self.eta_y = eta_y
        self.rho_y = rho_y
        self.rho_role = rho_role
        self.tau_act = tau_act
        self.target_only = target_only
        self.act_order = list(act_order) if act_order is not None else [1, 2, 3]
        self.P: List[float] = [1.0 / N_ROLE_JOINT] * N_ROLE_JOINT
        self.last_tick = 1
        self.p_hit = 1.0 - eta_y
        self.p_err = eta_y / (K3 - 1)
        self.h_wait_cond = h2(p_ref) + p_ref * hk(K3, eta_y)
        self.h_emit_cond = h2(r_paid) + r_paid * hk(K3, eta_y)

        # Lazy Kronecker anchor state (split y/role lags because WAIT->y commutes with T_role!)
        self._k_lag_y = 0
        self._k_lag_role = 0
        self._caches_ready = False
        self._y_m0: List[List[float]] = []
        self._role_m0: List[List[float]] = []
        self._ry_m0: List[List[List[List[float]]]] = []
        self._r2_m0: List[float] = []
        self._ar2_m0: List[List[List[float]]] = []

    def _invalidate_caches(self) -> None:
        self._k_lag_y = 0
        self._k_lag_role = 0
        self._caches_ready = False

    def set_state(self, p_vec: Sequence[float]) -> None:
        """Set canonical 3,375-state vector directly and reset lazy anchor."""
        self.P = [float(x) for x in p_vec]
        self._invalidate_caches()

    def _ensure_caches(self) -> None:
        if self._caches_ready:
            return
        P = self.P
        y_m0 = [[0.0, 0.0, 0.0] for _ in range(D3)]
        role_m0 = [[0.0] * N_ROLES for _ in range(3)]
        ry_m0 = [[[[0.0, 0.0, 0.0] for _ in range(N_ROLES)] for _ in range(D3)] for _ in range(3)]
        for rt in range(N_ROLE_TRIPLES):
            off = rt * 27
            r0, r1, r2_a = ROLE_TRIPLE_DIGITS[rt]
            # Exact per-s y marginals inside this 27-block
            a0 = P[off] + P[off + 1] + P[off + 2]
            a1 = P[off + 3] + P[off + 4] + P[off + 5]
            a2 = P[off + 6] + P[off + 7] + P[off + 8]
            b0 = P[off + 9] + P[off + 10] + P[off + 11]
            b1 = P[off + 12] + P[off + 13] + P[off + 14]
            b2 = P[off + 15] + P[off + 16] + P[off + 17]
            c0 = P[off + 18] + P[off + 19] + P[off + 20]
            c1 = P[off + 21] + P[off + 22] + P[off + 23]
            c2 = P[off + 24] + P[off + 25] + P[off + 26]

            s0_0, s0_1, s0_2 = a0 + a1 + a2, b0 + b1 + b2, c0 + c1 + c2
            s1_0, s1_1, s1_2 = a0 + b0 + c0, a1 + b1 + c1, a2 + b2 + c2
            s2_0 = P[off] + P[off + 3] + P[off + 6] + P[off + 9] + P[off + 12] + P[off + 15] + P[off + 18] + P[off + 21] + P[off + 24]
            s2_1 = P[off + 1] + P[off + 4] + P[off + 7] + P[off + 10] + P[off + 13] + P[off + 16] + P[off + 19] + P[off + 22] + P[off + 25]
            s2_2 = P[off + 2] + P[off + 5] + P[off + 8] + P[off + 11] + P[off + 14] + P[off + 17] + P[off + 20] + P[off + 23] + P[off + 26]
            rt_tot = s0_0 + s0_1 + s0_2

            y_m0[0][0] += s0_0
            y_m0[0][1] += s0_1
            y_m0[0][2] += s0_2
            y_m0[1][0] += s1_0
            y_m0[1][1] += s1_1
            y_m0[1][2] += s1_2
            y_m0[2][0] += s2_0
            y_m0[2][1] += s2_1
            y_m0[2][2] += s2_2

            role_m0[0][r0] += rt_tot
            role_m0[1][r1] += rt_tot
            role_m0[2][r2_a] += rt_tot

            for a_i, r_val in ((0, r0), (1, r1), (2, r2_a)):
                t0 = ry_m0[a_i][0][r_val]
                t0[0] += s0_0
                t0[1] += s0_1
                t0[2] += s0_2
                t1 = ry_m0[a_i][1][r_val]
                t1[0] += s1_0
                t1[1] += s1_1
                t1[2] += s1_2
                t2 = ry_m0[a_i][2][r_val]
                t2[0] += s2_0
                t2[1] += s2_1
                t2[2] += s2_2

        self._y_m0 = y_m0
        self._role_m0 = role_m0
        self._ry_m0 = ry_m0

        if self.target_only:
            r2_m0 = [sum(P[r2::27]) for r2 in range(27)]
            ar2_m0 = [[[0.0] * 27 for _ in range(N_ROLES)] for _ in range(3)]
            for rt in range(N_ROLE_TRIPLES):
                off = rt * 27
                blk = P[off : off + 27]
                r0, r1, r2_a = ROLE_TRIPLE_DIGITS[rt]
                ar2_m0[0][r0] = list(map(_ADD, ar2_m0[0][r0], blk))
                ar2_m0[1][r1] = list(map(_ADD, ar2_m0[1][r1], blk))
                ar2_m0[2][r2_a] = list(map(_ADD, ar2_m0[2][r2_a], blk))
            self._r2_m0 = r2_m0
            self._ar2_m0 = ar2_m0
        self._caches_ready = True

    def _materialize(self) -> None:
        if self._k_lag_y == 0 and self._k_lag_role == 0:
            return
        cur = self.P
        if self._k_lag_y > 0 and self.rho_y > 0.0:
            c_y = (1.0 - self.rho_y) ** self._k_lag_y
            cur = _apply_ty_dt_blocks(cur, c_y)
        if self._k_lag_role > 0 and self.rho_role > 0.0:
            c5 = (1.0 - 1.25 * self.rho_role) ** self._k_lag_role
            cur = _apply_trole_dt_3375(cur, c5)
        self.P = cur
        self._invalidate_caches()

    def advance_one_tick(self) -> None:
        """Exact 1-tick separable Kronecker transition (materializes immediately)."""
        if self.rho_y == 0.0 and self.rho_role == 0.0:
            return
        if self.rho_y > 0.0:
            self._k_lag_y += 1
        if self.rho_role > 0.0:
            self._k_lag_role += 1
        self._materialize()

    def advance_to(self, tick: int) -> None:
        dt = tick - self.last_tick
        if dt <= 0:
            return
        if self.rho_y > 0.0:
            self._k_lag_y += dt
        if self.rho_role > 0.0:
            self._k_lag_role += dt
        self.last_tick = tick

    def target_marginals(self) -> List[List[float]]:
        self._ensure_caches()
        ky = self._k_lag_y
        c_y = (1.0 - self.rho_y) ** ky if (ky > 0 and self.rho_y > 0.0) else 1.0
        u_y = (1.0 - c_y) / 3.0
        return [[c_y * self._y_m0[s][y] + u_y for y in range(K3)] for s in range(D3)]

    def role_marginals(self) -> List[List[float]]:
        """Return exact P(Role_a = r) for a_idx=0..2, r=0..4."""
        self._ensure_caches()
        kr = self._k_lag_role
        c5 = (1.0 - 1.25 * self.rho_role) ** kr if (kr > 0 and self.rho_role > 0.0) else 1.0
        u5 = (1.0 - c5) / 5.0
        return [[c5 * self._role_m0[a_idx][r] + u5 for r in range(N_ROLES)] for a_idx in range(3)]

    def predict_accuracy(self, true_r2: Sequence[int], eval_to: Sequence[Sequence[int]]) -> float:
        tm = self.target_marginals()
        return sum(1 for s in range(D3) if argmax_order(tm[s], eval_to[s]) == true_r2[s]) / D3

    def action_eigs(self, s: int) -> Tuple[float, List[float]]:
        """Exact 15-cell aggregation per paid action for Joint EIG, or 135-cell for TargetOnly."""
        self._ensure_caches()
        p_hit = self.p_hit
        p_err = self.p_err
        r_p = self.r_paid
        p_ref = self.p_ref

        ky = self._k_lag_y
        kr = self._k_lag_role
        c_y = (1.0 - self.rho_y) ** ky if (ky > 0 and self.rho_y > 0.0) else 1.0
        c5 = (1.0 - 1.25 * self.rho_role) ** kr if (kr > 0 and self.rho_role > 0.0) else 1.0
        u_y = (1.0 - c_y) / 3.0
        u5 = (1.0 - c5) / 5.0

        y0_s = self._y_m0[s]
        ys_m = [c_y * y0_s[0] + u_y, c_y * y0_s[1] + u_y, c_y * y0_s[2] + u_y]
        # WAIT EIG (identical for joint and target-only since WAIT doesn't depend on paid roles!)
        w_dist = (
            1.0 - p_ref,
            p_ref * (p_hit * ys_m[0] + p_err * (ys_m[1] + ys_m[2])),
            p_ref * (p_hit * ys_m[1] + p_err * (ys_m[0] + ys_m[2])),
            p_ref * (p_hit * ys_m[2] + p_err * (ys_m[0] + ys_m[1])),
        )
        wait_eig = max(0.0, ent_bits(w_dist) - self.h_wait_cond)

        if self.target_only:
            r2_m = _apply_ty_dt_27(self._r2_m0, c_y)
            log2 = math.log2
            one_m_rp = 1.0 - r_p
            rp_hit = r_p * p_hit
            rp_err = r_p * p_err

        w_rr = c5 * c_y
        w_ry = c5 * u_y
        w_yr = u5 * c_y
        w_uu = u5 * u_y

        paid_eigs: List[float] = []
        for a_idx in range(3):
            ry0 = self._ry_m0[a_idx][s]
            rm0 = self._role_m0[a_idx]
            # Exact (T_role^kr (x) T_{y_s}^ky) on 5x3 marginal P_0(role_a, y_s)
            ry = [
                [
                    w_rr * ry0[role][0] + w_ry * rm0[role] + w_yr * y0_s[0] + w_uu,
                    w_rr * ry0[role][1] + w_ry * rm0[role] + w_yr * y0_s[1] + w_uu,
                    w_rr * ry0[role][2] + w_ry * rm0[role] + w_yr * y0_s[2] + w_uu,
                ]
                for role in range(N_ROLES)
            ]
            p_lock = ry[4][0] + ry[4][1] + ry[4][2]
            lbl_m = [
                ry[0][0] + (ry[1][0] + ry[1][1] + ry[1][2]),
                ry[0][1] + (ry[2][0] + ry[2][1] + ry[2][2]),
                ry[0][2] + (ry[3][0] + ry[3][1] + ry[3][2]),
            ]
            p_nonlock = 1.0 - p_lock
            o_dist = (
                p_lock + p_nonlock * (1.0 - r_p),
                r_p * (p_hit * lbl_m[0] + p_err * (lbl_m[1] + lbl_m[2])),
                r_p * (p_hit * lbl_m[1] + p_err * (lbl_m[0] + lbl_m[2])),
                r_p * (p_hit * lbl_m[2] + p_err * (lbl_m[0] + lbl_m[1])),
            )
            h_marg = ent_bits(o_dist)
            if not self.target_only:
                paid_eigs.append(max(0.0, h_marg - p_nonlock * self.h_emit_cond))
            else:
                # Exact I(R_2; O | a) from lazy 5x27 marginal with inlined entropy
                ar2_0 = self._ar2_m0[a_idx]
                r2_m0 = self._r2_m0
                ar2_ev = [
                    _apply_ty_dt_27([c5 * ar2_0[role][r2] + u5 * r2_m0[r2] for r2 in range(27)], c_y)
                    for role in range(N_ROLES)
                ]
                h_cond_r2 = 0.0
                for r2 in range(27):
                    pr2 = r2_m[r2]
                    if pr2 <= 1e-300:
                        continue
                    inv_pr2 = 1.0 / pr2
                    r_rd = ar2_ev[0][r2] * inv_pr2
                    lm0 = ar2_ev[1][r2] * inv_pr2
                    lm1 = ar2_ev[2][r2] * inv_pr2
                    lm2 = ar2_ev[3][r2] * inv_pr2
                    plk = ar2_ev[4][r2] * inv_pr2
                    ys = R2_DIGITS3[r2][s]
                    if ys == 0:
                        lm0 += r_rd
                    elif ys == 1:
                        lm1 += r_rd
                    else:
                        lm2 += r_rd
                    pn = plk + (1.0 - plk) * one_m_rp
                    p0 = rp_hit * lm0 + rp_err * (lm1 + lm2)
                    p1 = rp_hit * lm1 + rp_err * (lm0 + lm2)
                    p2 = rp_hit * lm2 + rp_err * (lm0 + lm1)
                    h = 0.0
                    if pn > 1e-300:
                        h -= pn * log2(pn)
                    if p0 > 1e-300:
                        h -= p0 * log2(p0)
                    if p1 > 1e-300:
                        h -= p1 * log2(p1)
                    if p2 > 1e-300:
                        h -= p2 * log2(p2)
                    h_cond_r2 += pr2 * h
                paid_eigs.append(max(0.0, h_marg - h_cond_r2))
        return wait_eig, paid_eigs

    def choose_action(self, s: int) -> Tuple[int, float]:
        w_eig, p_eigs = self.action_eigs(s)
        best_a = 0
        best_net = w_eig
        for a in self.act_order:
            net = p_eigs[a - 1] - self.tau_act
            if net > best_net + 1e-15:
                best_net = net
                best_a = a
        return best_a, best_net

    def update(self, tick: int, s: int, action: int, obs: Optional[int]) -> None:
        self.advance_to(tick)
        if action == 0 and obs is None:
            return  # WAIT -> None has identical likelihood (1 - p_ref) across all 3,375 states (or 0 if p_ref==1)

        p_hit = self.p_hit
        p_err = self.p_err
        fast_lik_ok = (p_hit == 0.0 or p_hit >= 1e-12) and (self.eta_y == 0.0 or p_err >= 1e-12)
        if action == 0:
            if self.p_ref <= 0.0:
                return  # Impossible WAIT emission when p_ref == 0; leave posterior unchanged
            # WAIT -> y commutes with T_role! Only materialize T_y if needed; common positive p_ref cancels!
            if self._k_lag_y > 0 and self.rho_y > 0.0:
                c_y = (1.0 - self.rho_y) ** self._k_lag_y
                self.P = _apply_ty_dt_blocks(self.P, c_y)
                self._k_lag_y = 0
            l_r2 = [p_hit if R2_DIGITS3[r2][s] == obs else p_err for r2 in range(27)]
            lik_all = l_r2 * N_ROLE_TRIPLES
            nxt = list(map(_MUL, self.P, lik_all))
            tot = sum(nxt)
            if tot > 1e-12 and fast_lik_ok and not _has_tiny_pos(self.P):
                self.P = _scale_div(nxt, tot)
            else:
                lp_hit = math.log1p(-self.eta_y) if self.eta_y < 1.0 else None
                lp_err = (math.log(self.eta_y) - math.log(K3 - 1)) if self.eta_y > 0.0 else None
                ll_r2 = [lp_hit if R2_DIGITS3[r2][s] == obs else lp_err for r2 in range(27)]
                ll_all = ll_r2 * N_ROLE_TRIPLES
                fb = _log_bayes_norm_blocks([(self.P, ll_all)], is_log_lik=True)
                if fb is not None:
                    self.P = fb[0]
            self._caches_ready = False
            return

        self._materialize()
        a_idx = action - 1
        r_p = self.r_paid
        has_tiny_p = _has_tiny_pos(self.P)
        if obs is None:
            miss = 1.0 - r_p
            nxt = self.P[:]
            for rt in range(N_ROLE_TRIPLES):
                if ROLE_TRIPLE_DIGITS[rt][a_idx] != 4:
                    off = rt * 27
                    nxt[off : off + 27] = list(map(_MUL, nxt[off : off + 27], _REP(miss)))
            tot = sum(nxt)
            if tot > 1e-12 and (miss == 0.0 or miss >= 1e-12) and not has_tiny_p:
                self.P = _scale_div(nxt, tot)
            else:
                lik_all = [1.0 if ROLE_TRIPLE_DIGITS[rt][a_idx] == 4 else miss for rt in range(N_ROLE_TRIPLES) for _ in range(27)]
                fb = _log_bayes_norm_blocks([(self.P, lik_all)])
                if fb is not None:
                    self.P = fb[0]
        else:
            if r_p <= 0.0:
                return  # Impossible paid emission when r_paid == 0; leave posterior unchanged
            # Common positive emission rate r_paid cancels across all non-LOCK emitting roles
            l_read = [p_hit if R2_DIGITS3[r2][s] == obs else p_err for r2 in range(27)]
            l_clamp = [p_hit if c == obs else p_err for c in range(K3)]
            nxt = [0.0] * N_ROLE_JOINT
            P = self.P
            for rt in range(N_ROLE_TRIPLES):
                role = ROLE_TRIPLE_DIGITS[rt][a_idx]
                off = rt * 27
                if role == 0:
                    nxt[off : off + 27] = list(map(_MUL, P[off : off + 27], l_read))
                elif role < 4:
                    lc = l_clamp[role - 1]
                    nxt[off : off + 27] = list(map(_MUL, P[off : off + 27], _REP(lc)))
                # role == 4 (LOCK) has likelihood 0 on emission
            tot = sum(nxt)
            if tot > 1e-12 and fast_lik_ok and not has_tiny_p:
                self.P = _scale_div(nxt, tot)
            else:
                lp_hit = math.log1p(-self.eta_y) if self.eta_y < 1.0 else None
                lp_err = (math.log(self.eta_y) - math.log(K3 - 1)) if self.eta_y > 0.0 else None
                ll_read = [lp_hit if R2_DIGITS3[r2][s] == obs else lp_err for r2 in range(27)]
                ll_clamp = [lp_hit if c == obs else lp_err for c in range(K3)]
                ll_all_p: List[Optional[float]] = [None] * N_ROLE_JOINT
                for rt in range(N_ROLE_TRIPLES):
                    role = ROLE_TRIPLE_DIGITS[rt][a_idx]
                    off = rt * 27
                    if role == 0:
                        ll_all_p[off : off + 27] = ll_read
                    elif role < 4:
                        ll_all_p[off : off + 27] = [ll_clamp[role - 1]] * 27
                fb = _log_bayes_norm_blocks([(self.P, ll_all_p)], is_log_lik=True)
                if fb is not None:
                    self.P = fb[0]
        self._invalidate_caches()


# ---------------------------------------------------------------------------
# Module 1: Exact Fraction Proofs, Study 55 Errata & Independent Oracle Checks
# ---------------------------------------------------------------------------


def run_module_1(seed_offset: int) -> None:
    print("=" * 78)
    print("MODULE 1: Study 55 Errata (A55-01..03), Exact Theorems 56.1-56.3 & Oracle Checks")
    print("=" * 78)

    # --- [1A] Study 55 A55-01, A55-02, A55-03 exact Fraction verification ---
    print("\n--- [1A] Study 55 Errata (A55-01, A55-02, A55-03) Exact Fraction Audit ---")
    r_55 = Fraction(49, 125)
    a55_01_parts = []
    for d in (2, 3, 4, 5):
        n_keys = d * d
        paid_lb = (n_keys * (2 - r_55) + r_55) / (2 * r_55)
        phys_wait_sel = paid_lb * n_keys  # WAIT until ctx=(0,0) arrives (prob 1/N)
        a55_01_parts.append(f"d={d}:paid={paid_lb},phys={phys_wait_sel}")
    print("  A55-01 WAIT-selective exact equality (r=49/125): " + " | ".join(a55_01_parts))

    # A55-02: d=3 repeated key (0,0) counterexample + Astra tangent inequality
    perms_3 = list(itertools.permutations(range(3)))
    c_counts: Dict[int, int] = {}
    for p1 in perms_3:
        for p2 in perms_3:
            c_val = 8 * int(p1[0] == 0 and p2[0] == 0) + int(p1[0] == 0 and p2[1] == 0)
            c_counts[c_val] = c_counts.get(c_val, 0) + 1
    check(c_counts == {0: 28, 1: 4, 8: 4}, f"A55-02 counterexample mismatch: {c_counts}")
    p_c0 = Fraction(c_counts[0], 36)
    p_ge2 = Fraction(c_counts[8], 36)
    check(p_ge2 < p_c0, "A55-02 counterexample should have P(C>=2) < P(C=0)")
    # Verify Astra tangent inequality q^k >= q - r*q*(k-1) + r^2 * 1[k=0] over exact rationals
    for num in range(1, 20):
        r_f = Fraction(num, 20)
        q_f = 1 - r_f
        for k_v in range(0, 12):
            lhs = q_f ** k_v
            rhs = q_f - r_f * q_f * (k_v - 1) + (r_f * r_f if k_v == 0 else 0)
            check(lhs >= rhs, f"Tangent inequality failed at r={r_f}, k={k_v}")
    print(f"  A55-02 d=3 repeated-key C_9={sorted(c_counts.items())}: P(C=0)={p_c0} > P(C>=2)={p_ge2}; tangent inequality: PASS")

    # A55-03: Decoy BF for p_y=1/1000 vs p_y=1/300
    eta_f = Fraction(2, 25)
    for tag, py_f in (("actual_0.997_py=1/1000", Fraction(1, 1000)), ("prose_0.99_py=1/300", Fraction(1, 300))):
        bf = 4 * ((1 - eta_f) * py_f + (eta_f / 3) * (1 - py_f))
        g_post = (Fraction(7, 10) * bf) / (Fraction(7, 10) * bf + Fraction(3, 10))
        print(f"  A55-03 {tag}: BF={bf} ({float(bf):.6f}), g:0.7->{float(g_post):.6f}")

    # --- [1B] Theorems 56.1 & 56.2 Exact Verification ---
    print("\n--- [1B] Theorems 56.1 & 56.2: Multi-Step Bounds, Wrong-Key Window, Gifts I-III & B55-01 ---")
    A = M2_A
    r_f = Fraction(1, 1)
    parts_56_1 = []
    for L in (1, 2, 3):
        n_seq = A ** L
        ep_lb = (n_seq * (2 - r_f) + r_f) / (2 * r_f)
        str_lb = ep_lb + (L - 1)
        chain_det = Fraction((A - 1) * L * (L + 1), 4) + L
        # Exhaustive enumeration over all A^L secret words on actual StatefulLensWorld
        cfg_ex = LensConfig(depth_L=L, n_actions=A, k_labels=M2_K, eta_y=0.0, r_emit=1.0, eps_slip=0.0, obs_z=True)
        s_dummy = [0] * 40
        d_dummy = [(0.0, 0.5, 0.5, 0)] * 40
        tot_enum_acts = 0
        for word in itertools.product(range(1, A + 1), repeat=L):
            w_ex = StatefulLensWorld(cfg_ex, word[:-1], word[-1], (0, 1, 2, 3), s_dummy, d_dummy)
            known: List[int] = []
            tried = [0] * L
            z_cur = 0
            st_i = 0
            while True:
                if z_cur < len(known):
                    act = known[z_cur]
                else:
                    tried[z_cur] += 1
                    act = tried[z_cur]
                obs, z_nxt = w_ex.step(st_i, act)
                st_i += 1
                if obs is not None:
                    break
                if z_cur == len(known) and z_nxt == z_cur + 1:
                    known.append(act)
                z_cur = z_nxt
            tot_enum_acts += st_i
        check(Fraction(tot_enum_acts, n_seq) == chain_det, f"Thm 56.1(b) exhaustive enum mismatch at L={L}")
        parts_56_1.append(f"L={L}:N={n_seq},EpLB={float(ep_lb):.1f},StreamLB={float(str_lb):.1f},ChainDet={float(chain_det):.1f}")
    print("  Thm 56.1(b) fixed A=6 (r_eff=1, exhaustive A^L enum=exact): " + " | ".join(parts_56_1))

    # Target-only vs Joint open-state objective distinction (known R_2, uniform P_read, r=1)
    cfg_toj = LensConfig(depth_L=2, n_actions=M2_A, k_labels=M2_K, eta_y=M2_ETA, r_emit=1.0, eps_slip=0.0, obs_z=True)
    ag_t_only = RelationalChainObserver(cfg_toj, tau_act=M2_TAU, chaining=False, target_only_myopic=True)
    ag_j_open = RelationalChainObserver(cfg_toj, tau_act=M2_TAU, chaining=True, target_only_myopic=False)
    for ag_tmp in (ag_t_only, ag_j_open):
        ag_tmp.P_y = [[1.0 if y == 0 else 0.0 for y in range(M2_K)] for _ in range(M2_K)]
    at_o, vt_o = ag_t_only.choose_action(1, 0)
    aj_o, vj_o = ag_j_open.choose_action(1, 0)
    exp_j_open = h2(1.0 / M2_A) - M2_TAU
    check(at_o == 0 and vt_o == 0.0 and aj_o != 0 and abs(vj_o - exp_j_open) < 1e-13,
          f"Target-only vs Joint open-state check failed: to=({at_o},{vt_o}), joint=({aj_o},{vj_o}) vs {exp_j_open}")

    # General non-deterministic belief parity: RelationalChainObserver Bellman vs flat_prefix_enum_action
    rng_bp = derive_rng(seed_offset, "1B_bellman_flat_parity", 0)
    cfg_bp = LensConfig(depth_L=3, n_actions=M2_A, k_labels=M2_K, eta_y=M2_ETA, r_emit=0.75, eps_slip=0.35, obs_z=True)
    max_bf_vdiff = 0.0
    for trial_i in range(22):
        ao_bp = list(range(1, M2_A + 1))
        rng_bp.shuffle(ao_bp)
        if trial_i == 0:
            # Genuine early-stop-at-z=1: known P_y, known P_read, known P_trans[1] -> V_bar(2)=0, V_bar(1)=0, I_tr(0)>tau!
            pt_rand = [[1.0 / M2_A] * M2_A, [1.0 if i == 0 else 0.0 for i in range(M2_A)]]
            pr_rand = [1.0 if i == 0 else 0.0 for i in range(M2_A)]
            ag_bp = RelationalChainObserver(cfg_bp, tau_act=M2_TAU, chaining=True, p_trans_init=pt_rand, p_read_init=pr_rand, act_order=ao_bp)
            ag_bp.P_y = [[1.0 if y == 0 else 0.0 for y in range(M2_K)] for _ in range(M2_K)]
            vb0, _ = ag_bp.bellman_values()
            check(vb0[2] == 0.0 and vb0[1] == 0.0 and vb0[0] > 0.0, f"Trial 0 did not trigger genuine early-stop: {vb0}")
        elif trial_i == 1:
            # Near-tie root stress test: two actions at z=0 differ by ~5e-16 around tie tolerance, with positive continuation
            eps_tie = 5e-16
            pt_rand = [
                [0.25, 0.25 + eps_tie, 0.25 - eps_tie, 0.10, 0.10, 0.05],
                [0.50, 0.20, 0.10, 0.10, 0.05, 0.05],
            ]
            pr_rand = [0.60, 0.10, 0.10, 0.10, 0.05, 0.05]
            ao_bp = [1, 2, 3, 4, 5, 6]
            ag_bp = RelationalChainObserver(cfg_bp, tau_act=M2_TAU, chaining=True, p_trans_init=pt_rand, p_read_init=pr_rand, act_order=ao_bp)
        else:
            pt_rand = []
            for _ in range(2):
                v = [rng_bp.random() for _ in range(M2_A)]
                sv = sum(v)
                pt_rand.append([x / sv for x in v])
            vr = [rng_bp.random() for _ in range(M2_A)]
            sr = sum(vr)
            pr_rand = [x / sr for x in vr]
            ag_bp = RelationalChainObserver(cfg_bp, tau_act=M2_TAU, chaining=True, p_trans_init=pt_rand, p_read_init=pr_rand, act_order=ao_bp)
            for si in range(M2_K):
                vy = [rng_bp.random() ** 2 for _ in range(M2_K)]
                sy = sum(vy)
                ag_bp.P_y[si] = [x / sy for x in vy]
        for z_t in range(3):
            for s_t in range(M2_K):
                a_r, v_r, _ = ag_bp.choose_action_with_ops(z_t, s_t)
                a_f, v_f, _ = flat_prefix_enum_action(ag_bp, z_t, s_t)
                check(a_r == a_f and v_r == v_f, f"Bellman vs FlatPrefix mismatch at trial={trial_i}, z={z_t}, s={s_t}: ({a_r},{v_r}) vs ({a_f},{v_f})")
                max_bf_vdiff = max(max_bf_vdiff, abs(v_r - v_f))
    # Audit 3 binary64 ULP boundary regression (1-ULP threshold at tau = 1 - 6*2^-53)
    cfg_ulp = LensConfig(2, 2, 2, 0.25, 1.0, 0.0)
    ag_ulp = RelationalChainObserver(cfg_ulp, tau_act=1.0 - 6 * (2.0 ** -53))
    ag_ulp.P_y = [[1.0, 0.0], [1.0, 0.0]]
    a_ur, v_ur, _ = ag_ulp.choose_action_with_ops(0, 0)
    a_uf, v_uf, _ = flat_prefix_enum_action(ag_ulp, 0, 0)
    check(a_ur == a_uf == 1 and v_ur == v_uf, f"Binary64 ULP Bellman vs FlatPrefix mismatch: ({a_ur},{v_ur}) vs ({a_uf},{v_uf})")
    max_bf_vdiff = max(max_bf_vdiff, abs(v_ur - v_uf))
    # Audit 3 Blind-Seq-Ref post-discovery stopping-option regression (valuable vs uninformative final ctx)
    b_val_act = _blind_final_step_action(4, [0.25, 0.25, 0.25, 0.25], M2_R, M2_ETA, M2_TAU)
    b_skp_act = _blind_final_step_action(4, [1.0, 0.0, 0.0, 0.0], M2_R, M2_ETA, M2_TAU)
    check(b_val_act == 4 and b_skp_act == 0, f"Blind-Seq stopping-option regression failed: val={b_val_act}, skip={b_skp_act}")
    # Audit 5 root action-eval count regressions across L=1 (direct-open: A=6), L=2 (30 vs 30), L=3 (36 vs 102)
    for l_chk, exp_rel, exp_flat in ((1, M2_A, M2_A), (2, M2_K * M2_A + M2_A, M2_K * M2_A + M2_A), (3, M2_K * M2_A + 2 * M2_A, M2_K * M2_A + M2_A + 2 * (M2_A ** 2))):
        ag_ec = RelationalChainObserver(LensConfig(l_chk, M2_A, M2_K, M2_ETA, M2_R, 0.0), tau_act=M2_TAU, chaining=True)
        ar_e, vr_e, nr_e = ag_ec.choose_action_with_ops(0, 0)
        af_e, vf_e, nf_e = flat_prefix_enum_action(ag_ec, 0, 0)
        check(
            ar_e == af_e and vr_e == vf_e and nr_e == exp_rel and nf_e == exp_flat,
            f"Root eval count mismatch at L={l_chk}: got ({nr_e},{nf_e}) vs ({exp_rel},{exp_flat})",
        )
    # Audit 5-7 fmt_paired_ci outward-rounding, constant-sample & sub-resolution CI unit checks
    s_b1 = fmt_paired_ci([0.0] * 30, [0.0] * 30, unit="%p", prec=1, bounded_span=100.0)
    s_b2 = fmt_paired_ci([0.0] * 30, [0.0] * 30, unit="%p", prec=2, bounded_span=100.0)
    s_cn = fmt_paired_ci([1.0] * 30, [0.0] * 30, unit="", prec=1)
    x_c30 = 1.5 + (2.0 ** -49)
    s_c30 = fmt_paired_ci([x_c30] * 30, [0.0] * 30, unit="", prec=1)
    s_nc = fmt_paired_ci([1.0 + 1e-6] * 15 + [1.0 - 1e-6] * 15, [0.0] * 30, unit="", prec=1)
    s_z0 = fmt_paired_ci([1e-6] * 15 + [-1e-6] * 15, [0.0] * 30, unit="", prec=1)
    check(
        "[-9.6,+9.6]%p" in s_b1
        and "[-9.51,+9.51]%p" in s_b2
        and "zero-var descriptive" in s_cn and "[+1.0,+1.0]" not in s_cn
        and "const 30/30 identical; zero-var descriptive" in s_c30 and "[+1.5,+1.5]" not in s_c30
        and "nonconst;" in s_nc and "width<1e-1" in s_nc and "[+1.0,+1.0]" not in s_nc
        and "nonconst;" in s_z0 and "width<1e-1" in s_z0 and "[-0.0,+0.0]" not in s_z0,
        f"fmt_paired_ci unit check failed: b1={s_b1}, b2={s_b2}, cn={s_cn}, c30={s_c30}, nc={s_nc}, z0={s_z0}",
    )
    print(f"  Thm 56.1(b) Open-state TargetOnly(0.0) vs Joint({vj_o:.4f}) & Bellman==Flat-Prefix-Enum (265 states incl. early-stop, near-tie & ULP; L=1..3 counts): max|dV|={max_bf_vdiff:.2e}, PASS")

    # Thm 56.1(c) Reached-action cost boundary check
    f_max_m2 = math.log2(M2_K) - hk(M2_K, M2_ETA)
    p_crit_l2 = M2_TAU / (f_max_m2 - M2_TAU)
    v_eps85 = 0.15 * (f_max_m2 - M2_TAU) - M2_TAU
    v_eps95 = 0.05 * (f_max_m2 - M2_TAU) - M2_TAU
    check(v_eps85 > 0.0 and v_eps95 < 0.0, "Thm 56.1(c) sign check failed")
    print(f"  Thm 56.1(c) L=2 reached-action boundary: F_max={f_max_m2:.4f}, p_crit={p_crit_l2:.4f} (eps_crit={1-p_crit_l2:.4f}); V_init(eps=0.85)={v_eps85:+.4f}>0, V_init(eps=0.95)={v_eps95:+.4f}<0")

    # Thm 56.2(a) Two-sided window (p_-, p_+) & UNGATED JSD identity verification
    r3, tau3 = M3_R, M3_TAU
    f_wk = lambda q: h2(q * r3) - q * h2(r3)
    p_star = 1.0 / (r3 * (1.0 + 2.0 ** (h2(r3) / r3)))
    lo, hi = 1e-12, p_star
    for _ in range(80):
        mid = 0.5 * (lo + hi)
        if f_wk(mid) < tau3:
            lo = mid
        else:
            hi = mid
    p_minus = 0.5 * (lo + hi)
    lo, hi = p_star, 1.0 - 1e-12
    for _ in range(80):
        mid = 0.5 * (lo + hi)
        if f_wk(mid) > tau3:
            lo = mid
        else:
            hi = mid
    p_plus = 0.5 * (lo + hi)
    # Check point-mass UNGATED + DECOY JSD formula against ExactJointModeGateFilter!
    u_test, q_test = 0.15, 0.25
    s_test = u_test + q_test
    c_law = [1.0 - M3_ETA, M3_ETA / 2.0, M3_ETA / 2.0]
    u_law = [1.0 / 3.0, 1.0 / 3.0, 1.0 / 3.0]
    w_js = u_test / s_test
    mix_law = [w_js * c_law[i] + (1.0 - w_js) * u_law[i] for i in range(3)]
    jsd_val = ent_bits(mix_law) - w_js * ent_bits(c_law) - (1.0 - w_js) * ent_bits(u_law)
    i_wrong_analytic = f_wk(s_test) + r3 * s_test * jsd_val
    i_wait_analytic = f_wk(u_test)
    flt_pm = ExactJointModeGateFilter(
        r_emit=r3, eta_y=M3_ETA, rho_y=0.0, rho_g=0.0, rho_mode=0.0, tau_act=tau3,
        mode_prior=(u_test, 1.0 - s_test, q_test),
        gate_prior=[1.0 if g == 0 else 0.0 for g in range(N_GATES3)],
    )
    # Set point-mass R2 = (0,0,0) (index 0)
    flt_pm.set_state(
        [u_test if r2 == 0 else 0.0 for r2 in range(27)],
        [1.0 - s_test if (g == 0 and r2 == 0) else 0.0 for g in range(N_GATES3) for r2 in range(27)],
        [q_test if (g == 0 and r2 == 0) else 0.0 for g in range(N_GATES3) for r2 in range(27)],
    )
    w_num, p_num, _ = flt_pm.action_eigs(0, 0)
    err_jsd = max(abs(w_num - i_wait_analytic), abs(p_num[0] - 0.0), abs(p_num[1] - i_wrong_analytic))
    check(err_jsd < 1e-13, f"Thm 56.2(a) UNGATED JSD mismatch: {err_jsd}")
    print(f"  Thm 56.2(a) r=0.80, tau=0.12: p*={p_star:.6f}, f(p*)={f_wk(p_star):.6f}, window=({p_minus:.6f}, {p_plus:.6f}); UNGATED+JSD parity err={err_jsd:.2e}")

    # Thm 56.2(b): Gift I (gate-law TV vs raw-probe obs TV) & Gift II (temporal pair TV)
    r_3f = Fraction(4, 5)
    g1_parts = []
    for d in (2, 3, 4, 5):
        obs_tv_as = r_3f / (d - 1)
        obs_tv_af_bij = r_3f * d / (d * d - 1)
        obs_tv_af_ind = r_3f / (d - 1) - r_3f / (d * d)
        g1_parts.append(f"d={d}:obsTV(A,S)={float(obs_tv_as):.4f},obsTV(A,Fbij)={float(obs_tv_af_bij):.4f},obsTV(A,Find)={float(obs_tv_af_ind):.4f}")
    print("  Thm 56.2(b) Gift I (r=4/5, gateTV(A,S)=1, gateTV(A,Fbij)=d/(d+1)): " + " | ".join(g1_parts))

    lam3 = 1 - Fraction(3, 2) * Fraction(2, 25)  # 22/25
    g2_parts = []
    for rho_f in (Fraction(0, 1), Fraction(1, 500), Fraction(1, 10), Fraction(1, 1)):
        tv_pair = r_3f * r_3f * (1 - rho_f) * lam3 * lam3 * Fraction(2, 3)
        # Verify by exact 16-outcome (None/0/1/2)^2 enumeration for dt=1
        p_h = 1 - Fraction(2, 25)
        p_e = Fraction(1, 25)
        tv_enum = Fraction(0, 1)
        for o1 in (None, 0, 1, 2):
            for o2 in (None, 0, 1, 2):
                # Read channel
                if o1 is None and o2 is None:
                    pr = (1 - r_3f) ** 2
                    pd = (1 - r_3f) ** 2
                elif o1 is None or o2 is None:
                    pr = r_3f * (1 - r_3f) / 3
                    pd = r_3f * (1 - r_3f) / 3
                else:
                    # P(o1, o2 | READ): stay w.p. (1-rho) + redraw w.p. rho
                    same_y = sum((p_h if o1 == y else p_e) * (p_h if o2 == y else p_e) for y in range(3)) / 3
                    ind_y = Fraction(1, 9)
                    pr = r_3f * r_3f * ((1 - rho_f) * same_y + rho_f * ind_y)
                    pd = r_3f * r_3f / 9
                if pr > pd:
                    tv_enum += pr - pd
        check(tv_enum == tv_pair, f"Gift II pair TV mismatch at rho={rho_f}: {tv_enum} vs {tv_pair}")
        g2_parts.append(f"rho={float(rho_f):.3f}->TV={float(tv_pair):.6f}")
    print("  Thm 56.2(b) Gift II (K=3, eta=0.08, r=0.80, dt=1 exact enum=closed form): " + " | ".join(g2_parts))

    # Thm 56.2(c): B55-01 exact 2-gate 3-step witness on our actual ExactJointModeGateFilter (exact vs ADF!)
    # Select two aligned gates matching key 0 (g_a) and key 1 (g_b) at context 0
    g_a = next(g for g in range(N_GATES3) if GATE_KEY_ALIGNED[g][0] == 0)
    g_b = next(g for g in range(N_GATES3) if GATE_KEY_ALIGNED[g][0] == 1)
    gp_2 = [0.5 if g in (g_a, g_b) else 0.0 for g in range(N_GATES3)]
    # Study 55's B55-01 used K=4, eta=0.08, r=1.0 -> exact 6364/8239 vs 98777371/241147421.
    # Verify BOTH exact Fraction B55-01 (K=4) AND our actual K=3 filter exact vs ADF reversal!
    pe4 = Fraction(2, 75)
    ph4 = Fraction(23, 25)
    # Exact K=4 joint over (g in {A,B}, y in {0..3}), transcript (A,0), (A,0), (B,0)
    j4 = {(g, y): Fraction(1, 8) for g in (0, 1) for y in range(4)}
    for act_g in (0, 0, 1):
        nj = {}
        for (g, y), pr in j4.items():
            lik = (ph4 if y == 0 else pe4) if g == act_g else Fraction(1, 4)
            nj[(g, y)] = pr * lik
        z4 = sum(nj.values())
        j4 = {k: v / z4 for k, v in nj.items()}
    exact_ga_k4 = sum(v for (g, _), v in j4.items() if g == 0)
    check(exact_ga_k4 == Fraction(6364, 8239), f"B55-01 exact K=4 mismatch: {exact_ga_k4}")
    # ADF K=4
    pg4 = [Fraction(1, 2), Fraction(1, 2)]
    py4 = [Fraction(1, 4)] * 4
    for act_g in (0, 0, 1):
        nj = {(g, y): pg4[g] * py4[y] * ((ph4 if y == 0 else pe4) if g == act_g else Fraction(1, 4)) for g in (0, 1) for y in range(4)}
        z4 = sum(nj.values())
        pg4 = [sum(nj[(g, y)] for y in range(4)) / z4 for g in (0, 1)]
        py4 = [sum(nj[(g, y)] for g in (0, 1)) / z4 for y in range(4)]
    check(pg4[0] == Fraction(98777371, 241147421), f"B55-01 ADF K=4 mismatch: {pg4[0]}")
    # Actual K=3 ExactJointModeGateFilter exact vs ADF on same transcript (A->0, A->0, B->0)
    flt_ex = ExactJointModeGateFilter(r_emit=1.0, eta_y=0.08, rho_y=0.0, rho_g=0.0, rho_mode=0.0, mode_prior=(0.0, 0.0, 1.0), gate_prior=gp_2, adf_proj=False)
    flt_ad = ExactJointModeGateFilter(r_emit=1.0, eta_y=0.08, rho_y=0.0, rho_g=0.0, rho_mode=0.0, mode_prior=(0.0, 0.0, 1.0), gate_prior=gp_2, adf_proj=True)
    for ev_i, key_i in enumerate((0, 0, 1), start=1):
        flt_ex.update(ev_id=ev_i, tick=ev_i, s=0, m=0, action=key_i, obs=0)
        flt_ad.update(ev_id=ev_i, tick=ev_i, s=0, m=0, action=key_i, obs=0)
    pga_ex = flt_ex.gate_marginal_given_gated()[g_a]
    pga_ad = flt_ad.gate_marginal_given_gated()[g_a]
    _, eigs_ex, _ = flt_ex.action_eigs(0, 0)
    _, eigs_ad, _ = flt_ad.action_eigs(0, 0)
    check(pga_ex > 0.5 and pga_ad < 0.5 and eigs_ex[0] > eigs_ex[1] and eigs_ad[0] < eigs_ad[1],
          f"K=3 B55-01 reversal check failed: ex=({pga_ex},{eigs_ex[0]},{eigs_ex[1]}) ad=({pga_ad},{eigs_ad[0]},{eigs_ad[1]})")
    print(f"  Thm 56.2(c) B55-01 K=4 exact={exact_ga_k4} ({float(exact_ga_k4):.6f}) vs ADF={pg4[0]} ({float(pg4[0]):.6f})")
    print(f"  Thm 56.2(c) K=3 prod filter: Exact P(A)={pga_ex:.6f} (EIG A={eigs_ex[0]:.4f}>B={eigs_ex[1]:.4f}) vs ADF P(A)={pga_ad:.6f} (EIG A={eigs_ad[0]:.4f}<B={eigs_ad[1]:.4f})")

    # --- [1C] Theorem 56.3 & Independent Naive Oracle Verification of BOTH Production Filters ---
    print("\n--- [1C] Theorem 56.3 Bounds & Independent Oracle Parity (1,971-state & 3,375-state) ---")
    # Theorem 56.3(b): vigilance lower bound values for r=0.80, alpha=0.05, delta=0.05
    alpha_v, delta_v = 0.05, 0.05
    lin_lb = (1.0 - delta_v - alpha_v) / M3_R
    log_lb = math.log(1.0 / (delta_v + alpha_v)) / (-math.log(1.0 - M3_R))
    # PROBE<->LOCK counterexample at n=5, r=0.90: alpha=(1-r)^5=1e-5, delta=0, E_stat[N] <= 1/r=1.111 < n=5!
    e_n_cx = (1.0 - (1.0 - M4B_R_PAID) ** 5) / M4B_R_PAID
    alpha_cx = (1.0 - M4B_R_PAID) ** 5
    check(e_n_cx < 5.0 and abs(alpha_cx - 1e-5) < 1e-12, "PROBE<->LOCK counterexample check failed")
    print(f"  Thm 56.3(b) one-sided witness (r=0.80, a=d=0.05): linLB={lin_lb:.4f}, logLB={log_lb:.4f} checks/window")
    print(f"  Thm 56.3(b) PROBE<->LOCK counterexample (n=5, r=0.90): delta=0, alpha={alpha_cx:.1e}, E_stat[N]={e_n_cx:.4f} < logLB=5.0 (linear bound holds)")

    # Independent naive oracle for ExactJointModeGateFilter (1,971 states)
    rng_o = derive_rng(seed_offset, "1C_oracle", 0)
    f_fast = ExactJointModeGateFilter(rho_y=0.03, rho_g=0.02, rho_mode=0.04)
    # Randomize starting state non-trivially
    raw_u = [rng_o.random() for _ in range(27)]
    raw_c = [rng_o.random() for _ in range(N_JOINT3)]
    raw_d = [rng_o.random() for _ in range(N_JOINT3)]
    zt = sum(raw_u) + sum(raw_c) + sum(raw_d)
    f_fast.set_state([x / zt for x in raw_u], [x / zt for x in raw_c], [x / zt for x in raw_d])

    # Independent brute-force 1-tick transition on all 1,971 states
    pu0, pc0, pd0 = f_fast.p_ung[:], f_fast.p_cs[:], f_fast.p_dec[:]
    # Build explicit 27x27 T_y and 36x36 T_g matrices
    ty_mat = [[1.0] * 27 for _ in range(27)]
    for i in range(27):
        di = R2_DIGITS3[i]
        for j in range(27):
            dj = R2_DIGITS3[j]
            pr = 1.0
            for c_i in range(3):
                pr *= (1.0 - 0.03 + 0.03 / 3.0) if di[c_i] == dj[c_i] else (0.03 / 3.0)
            ty_mat[i][j] = pr
    tg_mat = [[1.0] * 36 for _ in range(36)]
    for g1 in range(36):
        a1, b1 = g1 // 6, g1 % 6
        for g2 in range(36):
            a2, b2 = g2 // 6, g2 % 6
            p1 = (1.0 - 0.02 + 0.02 / 6.0) if a1 == a2 else (0.02 / 6.0)
            p2 = (1.0 - 0.02 + 0.02 / 6.0) if b1 == b2 else (0.02 / 6.0)
            tg_mat[g1][g2] = p1 * p2
    ou = [sum(pu0[i] * ty_mat[i][j] for i in range(27)) for j in range(27)]
    # Factorized exact check via intermediate g-then-y matrix multiply (completely independent code path!)
    oc_tmp = [sum(pc0[g1 * 27 + r2] * tg_mat[g1][g2] for g1 in range(36)) for g2 in range(36) for r2 in range(27)]
    oc = [sum(oc_tmp[g * 27 + i] * ty_mat[i][j] for i in range(27)) for g in range(36) for j in range(27)]
    od_tmp = [sum(pd0[g1 * 27 + r2] * tg_mat[g1][g2] for g1 in range(36)) for g2 in range(36) for r2 in range(27)]
    od = [sum(od_tmp[g * 27 + i] * ty_mat[i][j] for i in range(27)) for g in range(36) for j in range(27)]
    # Mode mix
    nu = [0.96 * ou[j] + 0.02 * (sum(oc[g * 27 + j] for g in range(36)) + sum(od[g * 27 + j] for g in range(36))) for j in range(27)]
    nc = [0.96 * oc[g * 27 + j] + 0.02 * od[g * 27 + j] + (0.02 / 36.0) * ou[j] for g in range(36) for j in range(27)]
    nd = [0.96 * od[g * 27 + j] + 0.02 * oc[g * 27 + j] + (0.02 / 36.0) * ou[j] for g in range(36) for j in range(27)]
    f_fast.advance_one_tick()
    err_1971 = max(
        _max_abs_diff(f_fast.p_ung, nu, "1971_ung"),
        _max_abs_diff(f_fast.p_cs, nc, "1971_cs"),
        _max_abs_diff(f_fast.p_dec, nd, "1971_dec"),
    )
    check(err_1971 < 1e-14, f"1,971-state oracle parity failed: {err_1971}")

    # 20-tick lazy vs materialize-every-tick exact parity for ExactJointModeGateFilter (Joint & TargetOnly)
    err_lazy_1971 = 0.0
    for to_flag in (False, True):
        f_laz = ExactJointModeGateFilter(rho_y=0.03, rho_g=0.02, rho_mode=0.04, target_only=to_flag)
        f_seq = ExactJointModeGateFilter(rho_y=0.03, rho_g=0.02, rho_mode=0.04, target_only=to_flag)
        f_laz.set_state(pu0, pc0, pd0)
        f_seq.set_state(pu0, pc0, pd0)
        for t_i in range(2, 22):
            s_i, m_i = (t_i * 2) % 3, (t_i + 1) % 3
            f_laz.advance_to(t_i)
            f_seq.advance_one_tick()
            f_seq.last_tick = t_i
            # Compare mode_probs, target_marginals, gate_marginal_given_gated, action_eigs
            err_lazy_1971 = max(err_lazy_1971, _max_abs_diff(f_laz.mode_probs(), f_seq.mode_probs(), "laz1971_mp"))
            err_lazy_1971 = max(
                err_lazy_1971,
                _max_abs_diff(
                    [x for row in f_laz.target_marginals() for x in row],
                    [x for row in f_seq.target_marginals() for x in row],
                    "laz1971_tm",
                ),
            )
            err_lazy_1971 = max(
                err_lazy_1971,
                _max_abs_diff(f_laz.gate_marginal_given_gated(), f_seq.gate_marginal_given_gated(), "laz1971_gm"),
            )
            w1, pe1, pm1 = f_laz.action_eigs(s_i, m_i)
            w2, pe2, pm2 = f_seq.action_eigs(s_i, m_i)
            err_lazy_1971 = max(
                err_lazy_1971,
                _max_abs_diff([w1], [w2], "laz1971_w"),
                _max_abs_diff(pe1, pe2, "laz1971_pe"),
                _max_abs_diff(pm1, pm2, "laz1971_pm"),
            )
            if t_i == 13:
                f_laz.update(ev_id=t_i, tick=t_i, s=s_i, m=m_i, action=4, obs=1)
                f_seq.update(ev_id=t_i, tick=t_i, s=s_i, m=m_i, action=4, obs=1)
            else:
                f_laz.update(ev_id=t_i, tick=t_i, s=s_i, m=m_i, action=None, obs=None)
                f_seq.update(ev_id=t_i, tick=t_i, s=s_i, m=m_i, action=None, obs=None)
                f_seq._materialize()
        d_laz = f_laz.to_full_dict()
        d_seq = f_seq.to_full_dict()
        err_lazy_1971 = max(
            err_lazy_1971,
            _max_abs_diff(d_laz["p_ung"], d_seq["p_ung"], "laz1971_dung"),
            _max_abs_diff(d_laz["p_cs"], d_seq["p_cs"], "laz1971_dcs"),
            _max_abs_diff(d_laz["p_dec"], d_seq["p_dec"], "laz1971_ddec"),
        )
    check(err_lazy_1971 < 1e-13, f"1,971-state 20-tick lazy parity failed: {err_lazy_1971}")

    # Thm 56.3(a) explicit mode & role absorption vs reversible recovery unit checks
    f_ma = ExactJointModeGateFilter(rho_y=0.0, rho_g=0.0, rho_mode=0.0)
    f_mr = ExactJointModeGateFilter(rho_y=0.0, rho_g=0.0, rho_mode=M3_RHO_MODE)
    f_ma.update(ev_id=1, tick=1, s=0, m=0, action=None, obs=0)
    f_mr.update(ev_id=1, tick=1, s=0, m=0, action=None, obs=0)
    check(abs(f_ma.mode_probs()[0] - 1.0) < 1e-15 and abs(f_mr.mode_probs()[0] - 1.0) < 1e-15, "Thm 56.3(a) mode absorption init failed")
    for tk in range(2, 22):
        f_ma.update(ev_id=tk, tick=tk, s=tk % 3, m=(tk + 1) % 3, action=None, obs=None)
        f_mr.update(ev_id=tk, tick=tk, s=tk % 3, m=(tk + 1) % 3, action=None, obs=None)
    pu_a, pcs_a, pdec_a = f_ma.mode_probs()
    pu_r, pcs_r, pdec_r = f_mr.mode_probs()
    check(abs(pu_a - 1.0) < 1e-15 and pcs_a == 0.0 and pdec_a == 0.0 and (pcs_r + pdec_r) > 0.99,
          f"Thm 56.3(a) mode recovery check failed: abs=({pu_a},{pcs_a},{pdec_a}), rev=({pu_r},{pcs_r},{pdec_r})")

    r_ra = ReversibleRoleFilter(rho_y=0.0, rho_role=0.0)
    r_rr = ReversibleRoleFilter(rho_y=0.0, rho_role=M4B_RHO_ROLE)
    r_ra.update(tick=1, s=0, action=1, obs=0)
    r_rr.update(tick=1, s=0, action=1, obs=0)
    check(r_ra.role_marginals()[0][4] == 0.0 and r_rr.role_marginals()[0][4] == 0.0, "Thm 56.3(a) role absorption init failed")
    for tk in range(2, 22):
        r_ra.update(tick=tk, s=tk % 3, action=1, obs=None)
        r_rr.update(tick=tk, s=tk % 3, action=1, obs=None)
    plk_a = r_ra.role_marginals()[0][4]
    plk_r = r_rr.role_marginals()[0][4]
    check(plk_a == 0.0 and plk_r > 0.99, f"Thm 56.3(a) role recovery check failed: abs={plk_a}, rev={plk_r}")
    print(f"  Thm 56.3(a) Absorption vs Recovery: Mode P(gated) abs={pcs_a+pdec_a:.1f} vs rev={pcs_r+pdec_r:.6f}; Role P(LOCK) abs={plk_a:.1f} vs rev={plk_r:.6f}, PASS")

    # Regression check (P0-1): 500-tick pure-UNGATED WAIT->None stability (zero-mass gated blocks)
    f_u500 = ExactJointModeGateFilter(r_emit=M3_R, eta_y=M3_ETA, rho_y=0.0, rho_g=0.0, rho_mode=0.0, mode_prior=(1.0, 0.0, 0.0))
    for t_u in range(1, 501):
        f_u500.update(ev_id=t_u, tick=t_u, s=t_u % 3, m=(t_u + 1) % 3, action=None, obs=None)
    mp_u500 = f_u500.mode_probs()
    tm_u500 = f_u500.target_marginals()
    we_u500, pe_u500, pm_u500 = f_u500.action_eigs(0, 0)
    d_u500 = f_u500.to_full_dict()
    check(
        all(math.isfinite(x) for x in mp_u500)
        and abs(mp_u500[0] - 1.0) < 1e-14 and mp_u500[1] == 0.0 and mp_u500[2] == 0.0
        and all(math.isfinite(x) for row in tm_u500 for x in row)
        and math.isfinite(we_u500) and all(math.isfinite(x) for x in pe_u500) and all(math.isfinite(x) for x in pm_u500)
        and all(math.isfinite(x) for x in d_u500["p_ung"] + d_u500["p_cs"] + d_u500["p_dec"])
        and json.loads(json.dumps(d_u500)) == d_u500,
        f"500-tick pure-UNGATED regression failed: mp={mp_u500}",
    )
    # Also exercise the >1e100 re-anchoring branch explicitly via tiny 1e-120 gated prior mass over 200 WAIT->None ticks
    f_reanc = ExactJointModeGateFilter(r_emit=M3_R, eta_y=M3_ETA, rho_y=0.0, rho_g=0.0, rho_mode=0.0, mode_prior=(1.0 - 1e-120, 1e-120, 0.0))
    for t_u in range(1, 201):
        f_reanc.update(ev_id=t_u, tick=t_u, s=t_u % 3, m=(t_u + 1) % 3, action=None, obs=None)
        if t_u == 172:
            # At t=172, 0.2^172 ~ 5.98e-121 is comparable to 1e-120 AFTER re-anchor (~t=143) has fired
            mp_mid = f_reanc.mode_probs()
            w_mid = (1.0 - M3_R) ** 172
            p_ung_172 = w_mid / (w_mid + 1e-120)
            check(
                f_reanc._reanchor_count >= 1
                and abs(mp_mid[0] - p_ung_172) < 1e-11
                and abs(mp_mid[1] - (1.0 - p_ung_172)) < 1e-11
                and mp_mid[2] == 0.0,
                f"Tiny-mass >1e100 re-anchor t=172 checkpoint failed: cnt={f_reanc._reanchor_count}, mp={mp_mid} vs ({p_ung_172}, {1.0 - p_ung_172}, 0.0)",
            )
    mp_ra = f_reanc.mode_probs()
    # Exact analytical posterior after 200 silences: P(UNG) = 0.2^200 / (0.2^200 + 1e-120)
    w_ung_ex = (1.0 - M3_R) ** 200
    p_ung_ex = w_ung_ex / (w_ung_ex + 1e-120)
    check(
        f_reanc._reanchor_count >= 1
        and all(math.isfinite(x) for x in mp_ra)
        and abs(mp_ra[0] - p_ung_ex) < 1e-12
        and abs(mp_ra[1] - (1.0 - p_ung_ex)) < 1e-12
        and mp_ra[2] == 0.0,
        f"Tiny-mass >1e100 re-anchor regression failed: cnt={f_reanc._reanchor_count}, mp={mp_ra} vs exp=({p_ung_ex}, {1.0 - p_ung_ex}, 0.0)",
    )
    # Audit 4 subnormal positive-normalizer witness: r_emit=1.0, mode_prior=(1.0, 1e-310, 0.0), WAIT->None
    f_sub = ExactJointModeGateFilter(r_emit=1.0, eta_y=M3_ETA, rho_y=0.0, rho_g=0.0, rho_mode=0.0, mode_prior=(1.0, 1e-310, 0.0))
    f_sub.update(ev_id=1, tick=1, s=0, m=0, action=None, obs=None)
    mp_sub = f_sub.mode_probs()
    d_sub = f_sub.to_full_dict()
    tot_sub = sum(d_sub["p_ung"]) + sum(d_sub["p_cs"]) + sum(d_sub["p_dec"])
    check(
        f_sub._reanchor_count >= 1
        and all(math.isfinite(x) for x in d_sub["p_ung"] + d_sub["p_cs"] + d_sub["p_dec"])
        and abs(tot_sub - 1.0) < 1e-12
        and mp_sub[0] == 0.0
        and abs(mp_sub[1] - 1.0) < 1e-12
        and mp_sub[2] == 0.0
        and json.loads(json.dumps(d_sub)) == d_sub,
        f"Subnormal positive-normalizer WAIT->None witness failed: mp={mp_sub}, tot={tot_sub}",
    )
    # Audit 5 & 6 subnormal posterior-ratio, tiny emission-rate & positive-overlap underflow witnesses (all normalized priors)
    u_sub = math.nextafter(0.0, 1.0)
    rf_sub = ReversibleRoleFilter(rho_y=0.0, rho_role=0.0)
    p_rf_sub = [0.0] * N_ROLE_JOINT
    p_rf_sub[2700] = 1.0
    p_rf_sub[9] = u_sub
    p_rf_sub[10] = 20.0 * u_sub
    rf_sub.set_state(p_rf_sub)
    rf_sub.update(tick=1, s=0, action=1, obs=0)
    check(
        abs(rf_sub.P[9] - (1.0 / 21.0)) < 1e-13
        and abs(rf_sub.P[10] - (20.0 / 21.0)) < 1e-13
        and rf_sub.P[2700] == 0.0
        and abs(sum(rf_sub.P) - 1.0) < 1e-13,
        f"ReversibleRoleFilter subnormal ratio witness failed: P[9]={rf_sub.P[9]}, P[10]={rf_sub.P[10]}",
    )
    # ExactJointModeGateFilter paid-emission & normalized WAIT->None subnormal posterior-ratio witnesses
    g_match_0 = GATES_BY_CTX_KEY_ALIGNED[0][0][0]
    g_nonm_0 = next(g for g in range(N_GATES3) if g not in GATES_BY_CTX_KEY_ALIGNED[0][0])
    f_mg_sub = ExactJointModeGateFilter(r_emit=M3_R, eta_y=M3_ETA, rho_y=0.0, rho_g=0.0, rho_mode=0.0)
    pc_sub = [0.0] * N_JOINT3
    pc_sub[g_nonm_0 * 27] = 1.0
    pc_sub[g_match_0 * 27 + 9] = u_sub
    pc_sub[g_match_0 * 27 + 10] = 20.0 * u_sub
    f_mg_sub.set_state([0.0] * N_R2_3, pc_sub, [0.0] * N_JOINT3)
    f_mg_sub.update(ev_id=1, tick=1, s=0, m=0, action=0, obs=0)
    d_mgs = f_mg_sub.to_full_dict()
    check(
        abs(d_mgs["p_cs"][g_match_0 * 27 + 9] - (1.0 / 21.0)) < 1e-13
        and abs(d_mgs["p_cs"][g_match_0 * 27 + 10] - (20.0 / 21.0)) < 1e-13
        and d_mgs["p_cs"][g_nonm_0 * 27] == 0.0
        and abs(sum(d_mgs["p_cs"]) - 1.0) < 1e-13,
        f"ExactJointModeGateFilter paid subnormal ratio witness failed",
    )
    # Normalized WAIT->None subnormal ratio witness (r_emit=1.0 eliminates p_ung[0]=1.0, leaving p_cs[0]:p_cs[1]=1:20)
    f_wn_sub = ExactJointModeGateFilter(r_emit=1.0, eta_y=M3_ETA, rho_y=0.0, rho_g=0.0, rho_mode=0.0)
    pu_wn = [1.0] + [0.0] * (N_R2_3 - 1)
    pc_wn = [0.0] * N_JOINT3
    pc_wn[0] = u_sub
    pc_wn[1] = 20.0 * u_sub
    check(abs(sum(pu_wn) + sum(pc_wn) - 1.0) == 0.0, "WAIT->None ratio fixture not normalized")
    f_wn_sub.set_state(pu_wn, pc_wn, [0.0] * N_JOINT3)
    f_wn_sub.update(ev_id=1, tick=1, s=0, m=0, action=None, obs=None)
    d_wns = f_wn_sub.to_full_dict()
    check(
        d_wns["p_ung"][0] == 0.0
        and abs(d_wns["p_cs"][0] - (1.0 / 21.0)) < 1e-13
        and abs(d_wns["p_cs"][1] - (20.0 / 21.0)) < 1e-13
        and abs(sum(d_wns["p_cs"]) - 1.0) < 1e-13,
        f"ExactJointModeGateFilter normalized WAIT->None subnormal ratio witness failed",
    )
    # Audit 6 tiny emission-rate witnesses (r_emit=u_sub, p_ref=u_sub, r_paid=u_sub) + zero-rate/ADF impossible-obs checks
    f_rsub_w = ExactJointModeGateFilter(r_emit=u_sub, eta_y=0.08, rho_y=0.0, rho_g=0.0, rho_mode=0.0, mode_prior=(1.0, 0.0, 0.0))
    f_rsub_w.update(ev_id=1, tick=1, s=0, m=0, action=None, obs=0)
    check(
        _max_abs_diff(f_rsub_w.target_marginals()[0], [0.92, 0.04, 0.04], "rsub_wait") < 1e-13,
        f"ModeGate r_emit=u_sub WAIT->0 witness failed: {f_rsub_w.target_marginals()[0]}",
    )
    f_rsub_p = ExactJointModeGateFilter(r_emit=u_sub, eta_y=0.08, rho_y=0.0, rho_g=0.0, rho_mode=0.0, mode_prior=(1.0, 0.0, 0.0))
    f_rsub_p.update(ev_id=1, tick=1, s=0, m=0, action=0, obs=0)
    check(
        _max_abs_diff(f_rsub_p.target_marginals()[0], [0.92, 0.04, 0.04], "rsub_paid") < 1e-13,
        f"ModeGate r_emit=u_sub paid->0 witness failed: {f_rsub_p.target_marginals()[0]}",
    )
    # Zero emission rate impossible-obs leaves correlated ADF state strictly unchanged
    f_imp_adf = ExactJointModeGateFilter(r_emit=0.0, eta_y=0.08, rho_y=0.0, rho_g=0.0, rho_mode=0.0, adf_proj=True)
    pc_corr = [0.0] * N_JOINT3
    pc_corr[0 * 27 + 0] = 0.5
    pc_corr[1 * 27 + 9] = 0.5
    f_imp_adf.set_state([0.0] * N_R2_3, pc_corr, [0.0] * N_JOINT3)
    f_imp_adf.update(ev_id=1, tick=1, s=0, m=0, action=0, obs=0)
    check(f_imp_adf.to_full_dict()["p_cs"] == pc_corr, "Impossible r_emit=0 obs mutated ADF posterior")
    # ReversibleRoleFilter counterparts: p_ref=u_sub (WAIT->0), r_paid=u_sub (paid 1->0 under READ), and zero-rate guards
    rf_pref_sub = ReversibleRoleFilter(p_ref=u_sub, r_paid=M4B_R_PAID, eta_y=0.08, rho_y=0.0, rho_role=0.0)
    rf_pref_sub.update(tick=1, s=0, action=0, obs=0)
    check(
        _max_abs_diff(rf_pref_sub.target_marginals()[0], [0.92, 0.04, 0.04], "rf_pref_sub") < 1e-13,
        f"RoleFilter p_ref=u_sub WAIT->0 witness failed: {rf_pref_sub.target_marginals()[0]}",
    )
    rf_rp_sub = ReversibleRoleFilter(p_ref=0.05, r_paid=u_sub, eta_y=0.08, rho_y=0.0, rho_role=0.0)
    p_rd_u = [1.0 / 27.0 if rt == 0 else 0.0 for rt in range(N_ROLE_TRIPLES) for _ in range(27)]
    rf_rp_sub.set_state(p_rd_u)
    rf_rp_sub.update(tick=1, s=0, action=1, obs=0)
    check(
        _max_abs_diff(rf_rp_sub.target_marginals()[0], [0.92, 0.04, 0.04], "rf_rp_sub") < 1e-13,
        f"RoleFilter r_paid=u_sub paid->0 witness failed: {rf_rp_sub.target_marginals()[0]}",
    )
    rf_imp = ReversibleRoleFilter(p_ref=0.0, r_paid=0.0, eta_y=0.08, rho_y=0.0, rho_role=0.0)
    rf_imp.set_state(p_rd_u)
    rf_imp.update(tick=1, s=0, action=0, obs=0)
    rf_imp.update(tick=2, s=0, action=1, obs=0)
    check(rf_imp.P == p_rd_u, "RoleFilter zero-rate impossible obs mutated posterior")
    # Audit 6 positive-overlap underflow witnesses: linear p*lik==0 while normalized posterior is representable
    f_ol_all = ExactJointModeGateFilter(r_emit=0.8, eta_y=2e-130, rho_y=0.0, rho_g=0.0, rho_mode=0.0)
    pu_ol1 = [0.0] * N_R2_3
    pu_ol1[9] = 1e-200
    pu_ol1[10] = 2e-200
    pc_ol1 = [1.0] + [0.0] * (N_JOINT3 - 1)
    f_ol_all.set_state(pu_ol1, pc_ol1, [0.0] * N_JOINT3)
    f_ol_all.update(ev_id=1, tick=1, s=0, m=0, action=None, obs=0)
    d_ol1 = f_ol_all.to_full_dict()
    check(
        abs(d_ol1["p_ung"][9] - (1.0 / 3.0)) < 1e-13 and abs(d_ol1["p_ung"][10] - (2.0 / 3.0)) < 1e-13,
        f"All-underflow positive-overlap witness failed: {d_ol1['p_ung'][9]}, {d_ol1['p_ung'][10]}",
    )
    f_ol_part = ExactJointModeGateFilter(r_emit=0.8, eta_y=2e-124, rho_y=0.0, rho_g=0.0, rho_mode=0.0)
    pu_ol2 = [0.0] * N_R2_3
    pu_ol2[0] = 1e-5  # R2(0)==0: linear tot=1e-5 > 1e-12, while pu_ol2[9]*p_err = 1e-200*1e-124 == 0.0
    pu_ol2[9] = 1e-200  # R2(0)==1: true normalized posterior ~ 1e-319 (representable via fast_lik_ok fallback)
    pc_ol2 = [1.0 - 1e-5] + [0.0] * (N_JOINT3 - 1)
    check(1e-200 * 1e-124 == 0.0, "Expected binary64 product underflow in partial-overlap witness")
    f_ol_part.set_state(pu_ol2, pc_ol2, [0.0] * N_JOINT3)
    f_ol_part.update(ev_id=1, tick=1, s=0, m=0, action=None, obs=0)
    d_ol2 = f_ol_part.to_full_dict()
    check(
        d_ol2["p_ung"][9] > 0.0 and abs(d_ol2["p_ung"][9] / 1e-319 - 1.0) < 1e-3,
        f"Partial-underflow positive-overlap witness failed: {d_ol2['p_ung'][9]}",
    )
    # Audit 7 subnormal eta_y = u_sub witnesses (p_err = u_sub/2 == 0.0 in binary64, yet mathematically positive!)
    check(u_sub / (K3 - 1) == 0.0, "Expected u_sub/(K3-1) == 0.0 in binary64")
    # 1. ExactJointModeGateFilter WAIT->0: p_ung[9]=p_ung[10]=0.25, p_cs[0]=0.5 -> p_ung[9]=p_ung[10]=0.5, p_cs=0
    f_esub_w = ExactJointModeGateFilter(r_emit=M3_R, eta_y=u_sub, rho_y=0.0, rho_g=0.0, rho_mode=0.0)
    pu_es = [0.0] * N_R2_3
    pu_es[9] = 0.25
    pu_es[10] = 0.25
    pc_es = [0.5] + [0.0] * (N_JOINT3 - 1)
    f_esub_w.set_state(pu_es, pc_es, [0.0] * N_JOINT3)
    f_esub_w.update(ev_id=1, tick=1, s=0, m=0, action=None, obs=0)
    d_esw = f_esub_w.to_full_dict()
    check(
        abs(d_esw["p_ung"][9] - 0.5) < 1e-13
        and abs(d_esw["p_ung"][10] - 0.5) < 1e-13
        and sum(d_esw["p_cs"]) == 0.0
        and abs(sum(d_esw["p_ung"]) - 1.0) < 1e-13,
        f"ModeGate eta_y=u_sub WAIT->0 witness failed: ung9={d_esw['p_ung'][9]}, ung10={d_esw['p_ung'][10]}, cs={sum(d_esw['p_cs'])}",
    )
    # 2. ExactJointModeGateFilter paid 0->0: matching gate entries 9,10 (0.25 each) vs non-matching (0.5) -> 0.5, 0.5, 0.0
    f_esub_p = ExactJointModeGateFilter(r_emit=M3_R, eta_y=u_sub, rho_y=0.0, rho_g=0.0, rho_mode=0.0)
    pc_esp = [0.0] * N_JOINT3
    pc_esp[g_match_0 * 27 + 9] = 0.25
    pc_esp[g_match_0 * 27 + 10] = 0.25
    pc_esp[g_nonm_0 * 27] = 0.5
    f_esub_p.set_state([0.0] * N_R2_3, pc_esp, [0.0] * N_JOINT3)
    f_esub_p.update(ev_id=1, tick=1, s=0, m=0, action=0, obs=0)
    d_esp = f_esub_p.to_full_dict()
    check(
        abs(d_esp["p_cs"][g_match_0 * 27 + 9] - 0.5) < 1e-13
        and abs(d_esp["p_cs"][g_match_0 * 27 + 10] - 0.5) < 1e-13
        and d_esp["p_cs"][g_nonm_0 * 27] == 0.0,
        f"ModeGate eta_y=u_sub paid->0 witness failed",
    )
    # 3. ReversibleRoleFilter paid 1->0: P[9]=P[10]=0.25, P[2700]=0.5 -> P[9]=P[10]=0.5, P[2700]=0.0
    rf_esub_p = ReversibleRoleFilter(p_ref=0.10, r_paid=M4B_R_PAID, eta_y=u_sub, rho_y=0.0, rho_role=0.0)
    p_rf_es = [0.0] * N_ROLE_JOINT
    p_rf_es[9] = 0.25
    p_rf_es[10] = 0.25
    p_rf_es[2700] = 0.5
    rf_esub_p.set_state(p_rf_es)
    rf_esub_p.update(tick=1, s=0, action=1, obs=0)
    check(
        abs(rf_esub_p.P[9] - 0.5) < 1e-13
        and abs(rf_esub_p.P[10] - 0.5) < 1e-13
        and rf_esub_p.P[2700] == 0.0
        and abs(sum(rf_esub_p.P) - 1.0) < 1e-13,
        f"RoleFilter eta_y=u_sub paid->0 witness failed: P[9]={rf_esub_p.P[9]}, P[10]={rf_esub_p.P[10]}, P[2700]={rf_esub_p.P[2700]}",
    )
    # 4. ReversibleRoleFilter WAIT->0: P[0]=u_sub (hit~1) vs P[9]=1.0 (err=u_sub/2) -> exact 2/3 vs 1/3
    rf_esub_w = ReversibleRoleFilter(p_ref=0.10, r_paid=M4B_R_PAID, eta_y=u_sub, rho_y=0.0, rho_role=0.0)
    p_rf_ew = [0.0] * N_ROLE_JOINT
    p_rf_ew[0] = u_sub
    p_rf_ew[9] = 1.0
    rf_esub_w.set_state(p_rf_ew)
    rf_esub_w.update(tick=1, s=0, action=0, obs=0)
    check(
        abs(rf_esub_w.P[0] - (2.0 / 3.0)) < 1e-13
        and abs(rf_esub_w.P[9] - (1.0 / 3.0)) < 1e-13
        and abs(sum(rf_esub_w.P) - 1.0) < 1e-13,
        f"RoleFilter eta_y=u_sub WAIT->0 witness failed: P[0]={rf_esub_w.P[0]}, P[9]={rf_esub_w.P[9]}",
    )
    # 5. True zero noise eta_y == 0.0 preserves impossible-observation no-op (distinguishes eta_y==0 from eta_y==u_sub)
    f_ez0 = ExactJointModeGateFilter(r_emit=M3_R, eta_y=0.0, rho_y=0.0, rho_g=0.0, rho_mode=0.0)
    f_ez0.set_state(pu_es, pc_es, [0.0] * N_JOINT3)
    f_ez0.update(ev_id=1, tick=1, s=0, m=0, action=None, obs=0)
    d_ez0 = f_ez0.to_full_dict()
    check(
        d_ez0["p_ung"] == pu_es and d_ez0["p_cs"] == pc_es,
        "ModeGate eta_y=0.0 genuinely impossible obs mutated posterior",
    )
    # Audit 8 two-event sequential subnormal survival witnesses (ordinary lik=0.04, 10*u*0.04==0.0 linearly!)
    check((10.0 * u_sub) * 0.04 == 0.0, "Expected 10*u_sub*0.04 == 0.0 in binary64")
    # 1. ExactJointModeGateFilter: Tick 1 paid 0->0 preserves 10u:20u; Tick 2 WAIT->0 excludes CS -> (1/3, 2/3)
    f_seq2_mg = ExactJointModeGateFilter(r_emit=0.8, eta_y=0.08, rho_y=0.0, rho_g=0.0, rho_mode=0.0)
    pu_s2 = [0.0] * N_R2_3
    pu_s2[9] = 10.0 * u_sub
    pu_s2[10] = 20.0 * u_sub
    pc_s2 = [0.0] * N_JOINT3
    pc_s2[g_match_0 * 27 + 9] = 1.0
    f_seq2_mg.set_state(pu_s2, pc_s2, [0.0] * N_JOINT3)
    f_seq2_mg.update(ev_id=1, tick=1, s=0, m=0, action=0, obs=0)
    f_seq2_mg.update(ev_id=2, tick=2, s=0, m=0, action=None, obs=0)
    d_s2m = f_seq2_mg.to_full_dict()
    check(
        abs(d_s2m["p_ung"][9] - (1.0 / 3.0)) < 1e-13
        and abs(d_s2m["p_ung"][10] - (2.0 / 3.0)) < 1e-13
        and sum(d_s2m["p_cs"]) == 0.0,
        f"Audit 8 ModeGate 2-event paid+WAIT subnormal witness failed: {d_s2m['p_ung'][9]}, {d_s2m['p_ung'][10]}",
    )
    # 2. ExactJointModeGateFilter WAIT->None + WAIT->1 (r_emit=0.96 -> miss=0.04, eta_y=0.0): preserves 10u:20u -> (1/3, 2/3)
    f_seq2_wn = ExactJointModeGateFilter(r_emit=0.96, eta_y=0.0, rho_y=0.0, rho_g=0.0, rho_mode=0.0)
    pu_s2w = [0.0] * N_R2_3
    pu_s2w[0] = 1.0
    pu_s2w[9] = 10.0 * u_sub
    pu_s2w[10] = 20.0 * u_sub
    f_seq2_wn.set_state(pu_s2w, [0.0] * N_JOINT3, [0.0] * N_JOINT3)
    f_seq2_wn.update(ev_id=1, tick=1, s=0, m=0, action=None, obs=None)
    f_seq2_wn.update(ev_id=2, tick=2, s=0, m=0, action=None, obs=1)
    d_s2w = f_seq2_wn.to_full_dict()
    check(
        abs(d_s2w["p_ung"][9] - (1.0 / 3.0)) < 1e-13
        and abs(d_s2w["p_ung"][10] - (2.0 / 3.0)) < 1e-13
        and d_s2w["p_ung"][0] == 0.0,
        f"Audit 8 ModeGate 2-event WAIT->None+WAIT->1 subnormal witness failed: {d_s2w['p_ung'][9]}, {d_s2w['p_ung'][10]}",
    )
    # 3. ReversibleRoleFilter: Tick 1 paid 2->0 (READ on rt=0 & rt=100) preserves 10u:20u; Tick 2 paid 1->0 excludes rt=100 (LOCK) -> (1/3, 2/3)
    rf_seq2 = ReversibleRoleFilter(p_ref=0.10, r_paid=M4B_R_PAID, eta_y=0.08, rho_y=0.0, rho_role=0.0)
    p_rf_s2 = [0.0] * N_ROLE_JOINT
    p_rf_s2[9] = 10.0 * u_sub
    p_rf_s2[10] = 20.0 * u_sub
    p_rf_s2[2700 + 9] = 1.0  # rt=100 = (LOCK, READ, READ), R2(0)==1
    rf_seq2.set_state(p_rf_s2)
    rf_seq2.update(tick=1, s=0, action=2, obs=0)
    rf_seq2.update(tick=2, s=0, action=1, obs=0)
    check(
        abs(rf_seq2.P[9] - (1.0 / 3.0)) < 1e-13
        and abs(rf_seq2.P[10] - (2.0 / 3.0)) < 1e-13
        and rf_seq2.P[2700 + 9] == 0.0,
        f"Audit 8 RoleFilter 2-event paid2+paid1 subnormal witness failed: {rf_seq2.P[9]}, {rf_seq2.P[10]}",
    )
    # Audit 10 lazy WAIT->None regression: large normalizer (tot=0.6) + tiny normal gated entry (2**-1022)
    f_lz_norm = ExactJointModeGateFilter(r_emit=0.8, eta_y=0.08, rho_y=0.0, rho_g=0.0, rho_mode=0.0)
    pu_ln = [0.5] + [0.0] * (N_R2_3 - 1)
    pc_ln = [0.0] * N_JOINT3
    pc_ln[0] = 0.5
    pc_ln[1] = 2.0 ** -1022  # smallest normal binary64 float (< 1e-295); scales UP by 1/0.6 on WAIT->None
    f_lz_norm.set_state(pu_ln, pc_ln, [0.0] * N_JOINT3)
    f_lz_norm.update(ev_id=1, tick=1, s=0, m=0, action=None, obs=None)
    check(f_lz_norm._dirty, "Expected O(27) lazy path on WAIT->None with large tot=0.6 and normal _v_ung")
    d_ln = f_lz_norm.to_full_dict()
    exp_g1 = (2.0 ** -1022) / 0.6
    check(
        abs(d_ln["p_ung"][0] - (1.0 / 6.0)) < 1e-13
        and abs(d_ln["p_cs"][0] - (5.0 / 6.0)) < 1e-13
        and d_ln["p_cs"][1] >= sys.float_info.min
        and abs(d_ln["p_cs"][1] / exp_g1 - 1.0) < 1e-13,
        f"Audit 10 WAIT->None tiny-normal gated entry witness failed: pcs1={d_ln['p_cs'][1]} vs {exp_g1}",
    )
    # Audit 11 positive-role-lag WAIT->y regression distinguishing role-anchored guard from evolved-joint guard
    rf_rlag = ReversibleRoleFilter(p_ref=0.10, r_paid=M4B_R_PAID, eta_y=4e-12, rho_y=0.0, rho_role=0.001)
    p_rlag = [0.0] * N_ROLE_JOINT
    p_rlag[0] = 1.0
    p_rlag[9] = 2e-295
    rf_rlag.set_state(p_rlag)
    # Verify evolved prior (at tick 2) DOES have tiny normal mass 2e-295*(0.001/4)^3 = 3.125e-306 < 1e-295
    rf_rlag_ev = copy.deepcopy(rf_rlag)
    rf_rlag_ev.advance_to(2)
    rf_rlag_ev._materialize()
    rt_all_chg = 1 * 25 + 1 * 5 + 1  # (1, 1, 1), all three roles changed from (0, 0, 0)
    ev_mass = rf_rlag_ev.P[rt_all_chg * 27 + 9]
    check(
        sys.float_info.min <= ev_mass < 1e-295 and abs(ev_mass / 3.125e-306 - 1.0) < 1e-12,
        f"Audit 11 evolved-prior mass check failed: ev_mass={ev_mass}",
    )
    # Role-anchored WAIT->0 at tick 2 leaves _k_lag_role==1 pending and computes normal anchor product ~4e-307 >= DBL_MIN
    rf_rlag.update(tick=2, s=0, action=0, obs=0)
    check(
        rf_rlag._k_lag_role == 1
        and rf_rlag.P[9] >= sys.float_info.min
        and abs(rf_rlag.P[9] / 4e-307 - 1.0) < 1e-10,
        f"Audit 11 role-anchored WAIT->0 anchor check failed: lag={rf_rlag._k_lag_role}, P[9]={rf_rlag.P[9]}",
    )
    rf_rlag._materialize()
    mat_mass = rf_rlag.P[rt_all_chg * 27 + 9]
    check(
        mat_mass > 0.0 and abs(mat_mass / 6.25e-318 - 1.0) < 1e-3,
        f"Audit 11 role-anchored WAIT->0 materialized mass check failed: mat_mass={mat_mass}",
    )

    # Genuine 5-event irregular-gap clock (ticks 1, 4, 11, 25, 40) with positive hazards + static/dup/JSON checks
    ev5 = [
        (1, 1, 0, 1, None, None),
        (2, 4, 2, 0, 3, 1),
        (3, 11, 1, 2, None, None),
        (4, 25, 2, 2, 5, None),
        (5, 40, 0, 2, 1, 0),
    ]
    f_c5_laz = ExactJointModeGateFilter(rho_y=0.03, rho_g=0.02, rho_mode=0.04)
    f_c5_seq = ExactJointModeGateFilter(rho_y=0.03, rho_g=0.02, rho_mode=0.04)
    f_c5_laz.set_state(pu0, pc0, pd0)
    f_c5_seq.set_state(pu0, pc0, pd0)
    ev5_map = {tk: (eid, si, mi, ai, oi) for eid, tk, si, mi, ai, oi in ev5}
    for eid, tk, si, mi, ai, oi in ev5:
        f_c5_laz.update(ev_id=eid, tick=tk, s=si, m=mi, action=ai, obs=oi)
    for tk in range(1, 41):
        if tk > 1:
            f_c5_seq.advance_one_tick()
            f_c5_seq.last_tick = tk
        if tk in ev5_map:
            eid, si, mi, ai, oi = ev5_map[tk]
            f_c5_seq.update(ev_id=eid, tick=tk, s=si, m=mi, action=ai, obs=oi)
            f_c5_seq._materialize()
    d_c5l = f_c5_laz.to_full_dict()
    d_c5s = f_c5_seq.to_full_dict()
    err_5ev = max(
        _max_abs_diff(d_c5l["p_ung"], d_c5s["p_ung"], "5ev_ung"),
        _max_abs_diff(d_c5l["p_cs"], d_c5s["p_cs"], "5ev_cs"),
        _max_abs_diff(d_c5l["p_dec"], d_c5s["p_dec"], "5ev_dec"),
    )
    check(err_5ev < 1e-13, f"5-event irregular-gap clock parity failed: {err_5ev}")

    # Static silence 0.0 delta, duplicate ev_id rejection & mixed-support positive-hazard JSON restore check
    f_stat = ExactJointModeGateFilter(rho_y=0.0, rho_g=0.0, rho_mode=0.0)
    snap0 = f_stat.to_full_dict()
    f_stat.advance_to(50)
    err_stat = max(
        _max_abs_diff(f_stat.p_ung, snap0["p_ung"], "stat_ung"),
        _max_abs_diff(f_stat.p_cs, snap0["p_cs"], "stat_cs"),
        _max_abs_diff(f_stat.p_dec, snap0["p_dec"], "stat_dec"),
    )
    check(err_stat == 0.0, f"Static silence non-zero delta: {err_stat}")
    f_stat.update(ev_id=10, tick=50, s=1, m=2, action=3, obs=1)
    snap1 = f_stat.to_full_dict()
    dup_ret = f_stat.update(ev_id=10, tick=51, s=0, m=0, action=0, obs=2)
    check(dup_ret is False and f_stat.to_full_dict() == snap1, "Duplicate ev_id mutated state")

    # Independent brute-force 1,971-state Bayes update & EIG oracle + mixed-support positive-hazard restore parity
    def _bf_1971_lik(mode: int, g: int, r2: int, s: int, m: int, act: Optional[int], obs: Optional[int], r_e: float, eta_e: float) -> float:
        ph = 1.0 - eta_e
        pe = eta_e / 2.0
        if mode == 0:
            if obs is None:
                return 1.0 - r_e
            return r_e * (ph if R2_DIGITS3[r2][s] == obs else pe)
        if act is None:
            return 1.0 if obs is None else 0.0
        match = (GATE_KEY_ALIGNED[g][s * D3 + m] == act)
        if match:
            if obs is None:
                return 1.0 - r_e
            return r_e * (ph if R2_DIGITS3[r2][s] == obs else pe)
        if mode == 1:
            return 1.0 if obs is None else 0.0
        return (1.0 - r_e) if obs is None else (r_e / 3.0)

    def _bf_1971_eigs(pu: Sequence[float], pc: Sequence[float], pd: Sequence[float], s: int, m: int, r_e: float, eta_e: float, target_only: bool) -> Tuple[float, float, List[float], List[float]]:
        states = (
            [(0, -1, r2, pu[r2]) for r2 in range(27)]
            + [(1, g, r2, pc[g * 27 + r2]) for g in range(N_GATES3) for r2 in range(27)]
            + [(2, g, r2, pd[g * 27 + r2]) for g in range(N_GATES3) for r2 in range(27)]
        )
        outs = (None, 0, 1, 2)
        res_all: List[float] = []
        res_mode: List[float] = []
        for act in [None] + list(range(N_CTX3)):
            po = [0.0, 0.0, 0.0, 0.0]
            h_cond_full = 0.0
            po_r2 = [[0.0, 0.0, 0.0, 0.0] for _ in range(27)]
            pr2_tot = [0.0] * 27
            po_m = [[0.0, 0.0, 0.0, 0.0] for _ in range(3)]
            pm_tot = [0.0, 0.0, 0.0]
            for md, g, r2, pr in states:
                if pr <= 0.0:
                    continue
                liks = [_bf_1971_lik(md, g, r2, s, m, act, o, r_e, eta_e) for o in outs]
                h_cond_full += pr * ent_bits(liks)
                pr2_tot[r2] += pr
                pm_tot[md] += pr
                for oi in range(4):
                    v = pr * liks[oi]
                    po[oi] += v
                    po_r2[r2][oi] += v
                    po_m[md][oi] += v
            hm = ent_bits(po)
            if not target_only:
                res_all.append(max(0.0, hm - h_cond_full))
            else:
                h_cr2 = sum(pr2_tot[r2] * ent_bits([x / pr2_tot[r2] for x in po_r2[r2]]) for r2 in range(27) if pr2_tot[r2] > 1e-300)
                res_all.append(max(0.0, hm - h_cr2))
            h_cm = sum(pm_tot[md] * ent_bits([x / pm_tot[md] for x in po_m[md]]) for md in range(3) if pm_tot[md] > 1e-300)
            res_mode.append(max(0.0, hm - h_cm))
        return res_all[0], res_mode[0], res_all[1:], res_mode[1:]

    def _bf_1971_upd(pu: Sequence[float], pc: Sequence[float], pd: Sequence[float], s: int, m: int, act: Optional[int], obs: Optional[int], r_e: float, eta_e: float) -> Tuple[List[float], List[float], List[float]]:
        nu = [pu[r2] * _bf_1971_lik(0, -1, r2, s, m, act, obs, r_e, eta_e) for r2 in range(27)]
        nc = [pc[g * 27 + r2] * _bf_1971_lik(1, g, r2, s, m, act, obs, r_e, eta_e) for g in range(N_GATES3) for r2 in range(27)]
        nd = [pd[g * 27 + r2] * _bf_1971_lik(2, g, r2, s, m, act, obs, r_e, eta_e) for g in range(N_GATES3) for r2 in range(27)]
        zt = sum(nu) + sum(nc) + sum(nd)
        return [x / zt for x in nu], [x / zt for x in nc], [x / zt for x in nd]

    err_bf_1971 = 0.0
    # EIG parity (both Joint & TargetOnly) + all 4 Bayes update branches vs independent 1,971-state brute-force oracle
    for to_flag in (False, True):
        f_bf = ExactJointModeGateFilter(rho_y=0.03, rho_g=0.02, rho_mode=0.04, target_only=to_flag)
        f_bf.set_state(pu0, pc0, pd0)
        w_p, pe_p, pm_p = f_bf.action_eigs(1, 2)
        w_o, _, pe_o, pm_o = _bf_1971_eigs(pu0, pc0, pd0, 1, 2, M3_R, M3_ETA, to_flag)
        err_bf_1971 = max(
            err_bf_1971,
            _max_abs_diff([w_p], [w_o], "bf1971_w"),
            _max_abs_diff(pe_p, pe_o, "bf1971_pe"),
            _max_abs_diff(pm_p, pm_o, "bf1971_pm"),
        )
    # Audit 3 WAIT-wins mode_eig regression: mixed UNGATED + uniform R2 so WAIT wins with total_eig > mode_eig
    f_wm = ExactJointModeGateFilter(r_emit=M3_R, eta_y=M3_ETA, rho_y=0.0, rho_g=0.0, rho_mode=0.0, tau_act=0.50, mode_prior=(0.5, 0.25, 0.25))
    a_wm1, tot_wm1, me_wm1 = f_wm.choose_action(1, 2, need_mode_eig=True)
    a_wm0, tot_wm0, me_wm0 = f_wm.choose_action(1, 2, need_mode_eig=False)
    w_bf_wm, wm_bf_wm, _, _ = _bf_1971_eigs(f_wm.p_ung, f_wm.p_cs, f_wm.p_dec, 1, 2, M3_R, M3_ETA, False)
    check(
        a_wm1 is None and a_wm0 is None
        and tot_wm1 > me_wm1 + 0.20
        and abs(tot_wm1 - w_bf_wm) < 1e-13
        and abs(me_wm1 - wm_bf_wm) < 1e-13
        and abs(tot_wm0 - w_bf_wm) < 1e-13
        and me_wm0 == 0.0,
        f"WAIT mode_eig regression failed: ({a_wm1},{tot_wm1},{me_wm1}) / ({a_wm0},{tot_wm0},{me_wm0}) vs oracle ({w_bf_wm},{wm_bf_wm})",
    )
    err_bf_1971 = max(err_bf_1971, abs(tot_wm1 - w_bf_wm), abs(me_wm1 - wm_bf_wm))
    for act_t, obs_t in ((None, None), (None, 2), (4, None), (4, 1)):
        f_bu = ExactJointModeGateFilter(rho_y=0.0, rho_g=0.0, rho_mode=0.0)
        f_bu.set_state(pu0, pc0, pd0)
        f_bu.update(ev_id=2, tick=1, s=1, m=2, action=act_t, obs=obs_t)
        d_bu = f_bu.to_full_dict()
        bu, bc, bd = _bf_1971_upd(pu0, pc0, pd0, 1, 2, act_t, obs_t, M3_R, M3_ETA)
        err_bf_1971 = max(
            err_bf_1971,
            _max_abs_diff(d_bu["p_ung"], bu, "bf1971_bu"),
            _max_abs_diff(d_bu["p_cs"], bc, "bf1971_bc"),
            _max_abs_diff(d_bu["p_dec"], bd, "bf1971_bd"),
        )
    # Mixed-support positive-hazard lazy snapshot/restore + brute-force same-tick EIG & next-physical-tick (t+1) parity
    f_ms = ExactJointModeGateFilter(rho_y=0.03, rho_g=0.02, rho_mode=0.04)
    f_ms.set_state(pu0, pc0, pd0)
    for tk in range(2, 9):
        f_ms.update(ev_id=tk, tick=tk, s=tk % 3, m=(tk + 1) % 3, action=None, obs=None)
    # Fork live filter BEFORE to_full_dict() so f_ms_live keeps unmaterialized lazy state (_dirty=True)
    f_ms_live = copy.deepcopy(f_ms)
    check(f_ms_live._dirty, "Expected unmaterialized lazy state before snapshot")
    snap_ms = f_ms.to_full_dict()
    js_ms = json.loads(json.dumps(snap_ms))
    check(js_ms == snap_ms, "Mixed-support positive-hazard JSON round-trip mismatch")
    f_ms_r = ExactJointModeGateFilter.from_full_dict(js_ms)
    check(abs(sum(snap_ms["p_ung"]) + sum(snap_ms["p_cs"]) + sum(snap_ms["p_dec"]) - 1.0) < 1e-13, "Restored mixed-support not normalized")
    # Audit 6 nontrivial positive mode_eig restore parity check on mixed-mode fixture
    a_ml, e_ml, m_ml = f_ms_live.choose_action(2, 1, need_mode_eig=True)
    a_mr, e_mr, m_mr = f_ms_r.choose_action(2, 1, need_mode_eig=True)
    check(
        a_ml == a_mr
        and math.isfinite(e_ml) and math.isfinite(e_mr) and math.isfinite(m_ml) and math.isfinite(m_mr)
        and m_ml > 0.01
        and abs(e_ml - e_mr) < 1e-13
        and abs(m_ml - m_mr) < 1e-13,
        f"Mixed-mode positive mode_eig restore check failed: live=({a_ml},{e_ml},{m_ml}) vs rest=({a_mr},{e_mr},{m_mr})",
    )
    # Same-tick (tick=8) EIG parity against brute-force oracle & live lazy copy
    w_r, pe_r, pm_r = f_ms_r.action_eigs(2, 1)
    w_l, pe_l, pm_l = f_ms_live.action_eigs(2, 1)
    w_b, _, pe_b, pm_b = _bf_1971_eigs(snap_ms["p_ung"], snap_ms["p_cs"], snap_ms["p_dec"], 2, 1, M3_R, M3_ETA, False)
    err_bf_1971 = max(
        err_bf_1971,
        _max_abs_diff([w_r], [w_b], "ms_wrb"), _max_abs_diff(pe_r, pe_b, "ms_perb"), _max_abs_diff(pm_r, pm_b, "ms_pmrb"),
        _max_abs_diff([w_l], [w_r], "ms_wlr"), _max_abs_diff(pe_l, pe_r, "ms_pelr"), _max_abs_diff(pm_l, pm_r, "ms_pmlr"),
    )
    # Same-tick (tick=8) Bayes update parity against brute-force oracle
    f_ms_same = ExactJointModeGateFilter.from_full_dict(js_ms)
    f_ms_same.update(ev_id=9, tick=8, s=2, m=1, action=5, obs=0)
    bu_m, bc_m, bd_m = _bf_1971_upd(snap_ms["p_ung"], snap_ms["p_cs"], snap_ms["p_dec"], 2, 1, 5, 0, M3_R, M3_ETA)
    d_mss = f_ms_same.to_full_dict()
    err_bf_1971 = max(
        err_bf_1971,
        _max_abs_diff(d_mss["p_ung"], bu_m, "mss_ung"),
        _max_abs_diff(d_mss["p_cs"], bc_m, "mss_cs"),
        _max_abs_diff(d_mss["p_dec"], bd_m, "mss_dec"),
    )
    # Next-physical-tick (tick=9, t+1) parity between unmaterialized live lazy copy and JSON-restored copy
    f_ms_live.update(ev_id=9, tick=9, s=2, m=1, action=5, obs=0)
    f_ms_r.update(ev_id=9, tick=9, s=2, m=1, action=5, obs=0)
    d_msl = f_ms_live.to_full_dict()
    d_msr = f_ms_r.to_full_dict()
    err_bf_1971 = max(
        err_bf_1971,
        _max_abs_diff(d_msl["p_ung"], d_msr["p_ung"], "ms_nxt_ung"),
        _max_abs_diff(d_msl["p_cs"], d_msr["p_cs"], "ms_nxt_cs"),
        _max_abs_diff(d_msl["p_dec"], d_msr["p_dec"], "ms_nxt_dec"),
    )
    check(err_bf_1971 < 1e-13, f"1,971-state brute-force Bayes/EIG/restore parity failed: {err_bf_1971}")

    # Independent naive oracle for ReversibleRoleFilter (3,375 states)
    rf = ReversibleRoleFilter(rho_y=0.03, rho_role=0.04)
    raw_r = [rng_o.random() for _ in range(N_ROLE_JOINT)]
    zr = sum(raw_r)
    pr0 = [x / zr for x in raw_r]
    rf.set_state(pr0)
    # Build explicit 125x125 role transition matrix
    tr_mat = [[1.0] * 125 for _ in range(125)]
    for i in range(125):
        di = ROLE_TRIPLE_DIGITS[i]
        for j in range(125):
            dj = ROLE_TRIPLE_DIGITS[j]
            pr = 1.0
            for a_i in range(3):
                pr *= (1.0 - 0.04) if di[a_i] == dj[a_i] else (0.04 / 4.0)
            tr_mat[i][j] = pr
    tmp_r = [sum(pr0[i * 27 + r2] * tr_mat[i][j] for i in range(125)) for j in range(125) for r2 in range(27)]
    exp_r = [sum(tmp_r[rt * 27 + i] * ty_mat[i][j] for i in range(27)) for rt in range(125) for j in range(27)]
    rf.advance_one_tick()
    err_3375 = _max_abs_diff(rf.P, exp_r, "3375_trans")
    check(err_3375 < 1e-14, f"3,375-state oracle parity failed: {err_3375}")

    # Independent brute-force 3,375-state EIG & Bayes update oracle for ReversibleRoleFilter (Joint & TargetOnly)
    def _bf_3375_lik(rt: int, r2: int, s: int, act: int, obs: Optional[int], p_ref_v: float, r_p_v: float, eta_v: float) -> float:
        ph = 1.0 - eta_v
        pe = eta_v / 2.0
        if act == 0:
            if obs is None:
                return 1.0 - p_ref_v
            return p_ref_v * (ph if R2_DIGITS3[r2][s] == obs else pe)
        role = ROLE_TRIPLE_DIGITS[rt][act - 1]
        if role == 4:
            return 1.0 if obs is None else 0.0
        y_src = R2_DIGITS3[r2][s] if role == 0 else (role - 1)
        if obs is None:
            return 1.0 - r_p_v
        return r_p_v * (ph if y_src == obs else pe)

    err_bf_3375 = 0.0
    outs4 = (None, 0, 1, 2)
    for to_flag in (False, True):
        r_bf = ReversibleRoleFilter(p_ref=0.10, r_paid=M4B_R_PAID, eta_y=M4B_ETA, rho_y=0.0, rho_role=0.0, target_only=to_flag)
        r_bf.set_state(pr0)
        w_p, pe_p = r_bf.action_eigs(1)
        bf_eigs: List[float] = []
        for act_a in range(4):
            po = [0.0, 0.0, 0.0, 0.0]
            h_cf = 0.0
            po_r2 = [[0.0, 0.0, 0.0, 0.0] for _ in range(27)]
            pr2_t = [0.0] * 27
            for rt in range(125):
                off = rt * 27
                for r2 in range(27):
                    pr = pr0[off + r2]
                    liks = [_bf_3375_lik(rt, r2, 1, act_a, o, 0.10, M4B_R_PAID, M4B_ETA) for o in outs4]
                    h_cf += pr * ent_bits(liks)
                    pr2_t[r2] += pr
                    for oi in range(4):
                        v = pr * liks[oi]
                        po[oi] += v
                        po_r2[r2][oi] += v
            hm = ent_bits(po)
            if not to_flag:
                bf_eigs.append(max(0.0, hm - h_cf))
            else:
                h_cr2 = sum(pr2_t[r2] * ent_bits([x / pr2_t[r2] for x in po_r2[r2]]) for r2 in range(27) if pr2_t[r2] > 1e-300)
                bf_eigs.append(max(0.0, hm - h_cr2))
        err_bf_3375 = max(err_bf_3375, _max_abs_diff([w_p], [bf_eigs[0]], "bf3375_w"), _max_abs_diff(pe_p, bf_eigs[1:], "bf3375_pe"))
    for act_t, obs_t in ((0, None), (0, 2), (2, None), (2, 1)):
        r_bu = ReversibleRoleFilter(p_ref=0.10, r_paid=M4B_R_PAID, eta_y=M4B_ETA, rho_y=0.0, rho_role=0.0)
        r_bu.set_state(pr0)
        r_bu.update(tick=1, s=1, action=act_t, obs=obs_t)
        r_bu._materialize()
        bf_p = [pr0[rt * 27 + r2] * _bf_3375_lik(rt, r2, 1, act_t, obs_t, 0.10, M4B_R_PAID, M4B_ETA) for rt in range(125) for r2 in range(27)]
        zb = sum(bf_p)
        bf_p = [x / zb for x in bf_p]
        err_bf_3375 = max(err_bf_3375, _max_abs_diff(r_bu.P, bf_p, "bf3375_upd"))
    check(err_bf_3375 < 1e-13, f"3,375-state brute-force Bayes/EIG parity failed: {err_bf_3375}")

    # 20-tick lazy vs materialize-every-tick exact parity for ReversibleRoleFilter (Joint & TargetOnly)
    err_lazy_3375 = 0.0
    for to_flag in (False, True):
        r_laz = ReversibleRoleFilter(rho_y=0.03, rho_role=0.04, target_only=to_flag)
        r_seq = ReversibleRoleFilter(rho_y=0.03, rho_role=0.04, target_only=to_flag)
        r_laz.set_state(pr0)
        r_seq.set_state(pr0)
        for t_i in range(2, 22):
            s_i = t_i % 3
            r_laz.advance_to(t_i)
            r_seq.advance_one_tick()
            r_seq.last_tick = t_i
            err_lazy_3375 = max(
                err_lazy_3375,
                _max_abs_diff(
                    [x for row in r_laz.target_marginals() for x in row],
                    [x for row in r_seq.target_marginals() for x in row],
                    "laz3375_tm",
                ),
                _max_abs_diff(
                    [x for row in r_laz.role_marginals() for x in row],
                    [x for row in r_seq.role_marginals() for x in row],
                    "laz3375_rm",
                ),
            )
            w1, pe1 = r_laz.action_eigs(s_i)
            w2, pe2 = r_seq.action_eigs(s_i)
            err_lazy_3375 = max(err_lazy_3375, _max_abs_diff([w1], [w2], "laz3375_w"), _max_abs_diff(pe1, pe2, "laz3375_pe"))
            if t_i == 8:
                r_laz.update(t_i, s_i, 0, 2)
                r_seq.update(t_i, s_i, 0, 2)
                r_seq._materialize()
            elif t_i == 13:
                r_laz.update(t_i, s_i, 2, 1)
                r_seq.update(t_i, s_i, 2, 1)
            else:
                r_laz.update(t_i, s_i, 0, None)
                r_seq.update(t_i, s_i, 0, None)
        r_laz._materialize()
        r_seq._materialize()
        err_lazy_3375 = max(err_lazy_3375, _max_abs_diff(r_laz.P, r_seq.P, "laz3375_P"))
    check(err_lazy_3375 < 1e-13, f"3,375-state 20-tick lazy parity failed: {err_lazy_3375}")
    print(f"  Independent Brute-Force Oracle Parity: 1,971-state trans={err_1971:.2e}, Bayes/EIG/restore={err_bf_1971:.2e}, 20t-lazy={err_lazy_1971:.2e}, 5ev-irreg={err_5ev:.2e}, UNG500=finite")
    print(f"  Independent Brute-Force Oracle Parity: 3,375-state trans={err_3375:.2e}, Bayes/EIG={err_bf_3375:.2e}, 20t-lazy={err_lazy_3375:.2e}; static=0.0, dup_rej=True, JSON_rt=True, PASS")


# ---------------------------------------------------------------------------
# Module 2: Compositional Multi-Step Inquiry Units
# ---------------------------------------------------------------------------


def _acquire_w1_relations(
    rng_w1: random.Random,
    cfg: LensConfig,
    prep_keys: Tuple[int, ...],
    read_key: int,
    act_order: Sequence[int],
) -> Tuple[List[List[float]], List[float], int, int]:
    """Execute real W1a (transition-only, 0 target info) and W1b (open-shutter on old R2)."""
    L = cfg.depth_L
    A = cfg.n_actions
    K = cfg.k_labels

    # W1a: Physical transition acquisition (zero readout emissions at z*)
    p_trans = [[1.0 / A] * A for _ in range(L - 1)]
    w1a_acts = 0
    z_cur = 0
    # W1a: Scripted stage-wise physical transition search over levels 0..L-2 (zero target info)
    for _step in range(500):
        if all(max(row) > 0.999 for row in p_trans):
            break
        # Find deepest level <= L-2 not yet learned; climb via known prefixes and test unexplored action
        target_lvl = next(zl for zl in range(L - 1) if max(p_trans[zl]) <= 0.999)
        if z_cur < target_lvl:
            act = argmax_order(p_trans[z_cur], [x - 1 for x in act_order]) + 1
        elif z_cur == target_lvl:
            act = argmax_order(p_trans[z_cur], [x - 1 for x in act_order]) + 1
        else:
            z_cur = 0
            continue
        w1a_acts += 1
        u_s = rng_w1.random()
        if act == prep_keys[z_cur] and u_s >= cfg.eps_slip:
            p_trans[z_cur] = [1.0 if i == act - 1 else 0.0 for i in range(A)]
            z_cur += 1
            if z_cur == L - 1:
                z_cur = 0
        else:
            npt = [p_trans[z_cur][i] * (cfg.eps_slip if i == act - 1 else 1.0) for i in range(A)]
            zt = sum(npt)
            p_trans[z_cur] = [x / zt for x in npt] if zt > 0.0 else [1.0 / A] * A
            z_cur = 0

    # W1b: Propped-open readout acquisition on an independent old target law R2_old
    p_read = [1.0 / A] * A
    w1b_acts = 0
    for _step in range(200):
        if max(p_read) > 0.999:
            break
        act = argmax_order(p_read, [x - 1 for x in act_order]) + 1
        w1b_acts += 1
        if act == read_key and rng_w1.random() < cfg.r_emit:
            p_read = [1.0 if i == act - 1 else 0.0 for i in range(A)]
        else:
            npr = [p_read[i] * ((1.0 - cfg.r_emit) if i == act - 1 else 1.0) for i in range(A)]
            zr = sum(npr)
            p_read = [x / zr for x in npr] if zr > 0.0 else [1.0 / A] * A

    return p_trans, p_read, w1a_acts, w1b_acts


def run_module_2(seed_offset: int) -> None:
    print("\n" + "=" * 78)
    print("MODULE 2: Compositional Multi-Step Inquiry Units (Fixed A=6, K=4, 30 seeds)")
    print("=" * 78)

    # --- [2A] Depth L=2 (A^2=36) & Depth L=3 (A^3=216) ---
    for depth_L, t_early, t_end in ((2, 36, 120), (3, 60, 180)):
        print(f"\n--- [2A] Depth L={depth_L} (A={M2_A}, A^L={M2_A**depth_L}, T_early={t_early}, T={t_end}) ---")
        cfg = LensConfig(depth_L=depth_L, n_actions=M2_A, k_labels=M2_K, eta_y=M2_ETA, r_emit=M2_R, eps_slip=0.0, obs_z=True)
        arms = [
            "Relational-Compose (W1a+b)",
            "Flat-Prefix-Enum (W1a+b)",
            "Myopic-1Step (W1a+b)",
            "Only-Rprep (W1a)",
            "Only-Rread (W1b)",
            "ColdStart-Chaining",
            "Blind-Seq-Ref (no-z)",
            "Passive-Wait",
        ]
        res: Dict[str, List[Dict[str, float]]] = {a: [] for a in arms}
        plan_work_rel_t0: List[int] = []
        plan_work_flat_t0: List[int] = []
        plan_work_rel_ep: List[int] = []
        plan_work_flat_ep: List[int] = []
        trace_diff_acts = 0
        trace_max_vdiff = 0.0

        for seed in range(N_SEEDS_MAIN):
            rng_e = derive_rng(seed_offset, f"2A_L{depth_L}_env", seed)
            # Independent uniform secret word WITH replacement (Thm 56.1(b) N = A^L)
            prep_keys = tuple(rng_e.randrange(1, M2_A + 1) for _ in range(depth_L - 1))
            read_key = rng_e.randrange(1, M2_A + 1)
            true_r2 = M2_PERMS_K4[rng_e.randrange(M2_N_PERMS_K4)]
            s_seq = [rng_e.randrange(M2_K) for _ in range(t_end)]
            draws = [(rng_e.random(), rng_e.random(), rng_e.random(), rng_e.randrange(M2_K - 1)) for _ in range(t_end)]

            rng_eval = derive_rng(seed_offset, f"2A_L{depth_L}_eval", seed)
            eval_to = [M2_PERMS_K4[rng_eval.randrange(M2_N_PERMS_K4)] for _ in range(M2_K)]
            rng_pol = derive_rng(seed_offset, f"2A_L{depth_L}_pol", seed)
            act_ord = list(range(1, M2_A + 1))
            rng_pol.shuffle(act_ord)

            p_tr_w1, p_rd_w1, w1a_c, w1b_c = _acquire_w1_relations(
                derive_rng(seed_offset, f"2A_L{depth_L}_w1", seed), cfg, prep_keys, read_key, act_ord
            )

            rel_trace: List[Tuple[int, float]] = []
            flat_trace: List[Tuple[int, float]] = []

            arm_specs = [
                ("Relational-Compose (W1a+b)", p_tr_w1, p_rd_w1, w1a_c + w1b_c, True, False, False),
                ("Flat-Prefix-Enum (W1a+b)", p_tr_w1, p_rd_w1, w1a_c + w1b_c, True, False, True),
                ("Myopic-1Step (W1a+b)", p_tr_w1, p_rd_w1, w1a_c + w1b_c, False, True, False),
                ("Only-Rprep (W1a)", p_tr_w1, None, w1a_c, True, False, False),
                ("Only-Rread (W1b)", None, p_rd_w1, w1b_c, True, False, False),
                ("ColdStart-Chaining", None, None, 0, True, False, False),
            ]
            for name, pt_i, pr_i, w1_cost, do_chain, t_myop, use_flat_enum in arm_specs:
                world = StatefulLensWorld(cfg, prep_keys, read_key, true_r2, s_seq, draws)
                agent = RelationalChainObserver(
                    cfg, tau_act=M2_TAU, chaining=do_chain, target_only_myopic=t_myop,
                    p_trans_init=pt_i, p_read_init=pr_i, act_order=act_ord,
                )
                w2_acts = 0
                first_emit_acts: Optional[int] = None
                ho_early = 0.0
                ep_ops = 0
                z_obs = 0
                for t in range(t_end):
                    s = s_seq[t]
                    if use_flat_enum:
                        act, val, n_en = flat_prefix_enum_action(agent, z_obs, s)
                        ep_ops += n_en
                        flat_trace.append((act, val))
                        if t == 0:
                            plan_work_flat_t0.append(n_en)
                    elif name == "Relational-Compose (W1a+b)":
                        act, val, n_en = agent.choose_action_with_ops(z_obs, s)
                        ep_ops += n_en
                        rel_trace.append((act, val))
                        if t == 0:
                            plan_work_rel_t0.append(n_en)
                    else:
                        act, _ = agent.choose_action(z_obs, s)
                    if act != 0:
                        w2_acts += 1
                    obs, z_next = world.step(t, act)
                    if obs is not None and first_emit_acts is None:
                        first_emit_acts = w2_acts
                    agent.update(z_obs, s, act, obs, z_next)
                    z_obs = z_next
                    if t == t_early - 1:
                        ho_early = agent.predict_accuracy(true_r2, eval_to)
                if use_flat_enum:
                    plan_work_flat_ep.append(ep_ops)
                elif name == "Relational-Compose (W1a+b)":
                    plan_work_rel_ep.append(ep_ops)
                ho_end = agent.predict_accuracy(true_r2, eval_to)
                res[name].append({
                    "ho_early": ho_early, "ho_end": ho_end,
                    "w2_acts": float(w2_acts), "w1_acts": float(w1_cost),
                    "tot_acts": float(w2_acts + w1_cost),
                    "fe_acts": float(first_emit_acts) if first_emit_acts is not None else float(w2_acts),
                    "fe_hit": 1.0 if first_emit_acts is not None else 0.0,
                    "sil": (t_end - w2_acts) / t_end,
                })

            # Per-tick NaN-safe exact action AND value parity across ALL ticks of this seed
            check(len(rel_trace) == t_end and len(flat_trace) == t_end, "Trace length mismatch")
            for tick_i, ((ar, vr), (af, vf)) in enumerate(zip(rel_trace, flat_trace)):
                check(
                    math.isfinite(vr) and math.isfinite(vf) and ar == af and vr == vf,
                    f"L={depth_L} seed={seed} tick={tick_i} Relational-Compose vs Flat-Prefix-Enum parity failed: ({ar},{vr}) vs ({af},{vf})",
                )
                if ar != af:
                    trace_diff_acts += 1
                trace_max_vdiff = max(trace_max_vdiff, abs(vr - vf))

            # Blind-Seq-Ref (no-z): episodic round-robin over all A^L words (no z_t visibility!)
            cfg_noz = LensConfig(depth_L=depth_L, n_actions=M2_A, k_labels=M2_K, eta_y=M2_ETA, r_emit=M2_R, eps_slip=0.0, obs_z=False)
            world_b = StatefulLensWorld(cfg_noz, prep_keys, read_key, true_r2, s_seq, draws)
            rng_b = derive_rng(seed_offset, f"2A_L{depth_L}_blind", seed)
            all_words = list(itertools.product(range(1, M2_A + 1), repeat=depth_L))
            rng_b.shuffle(all_words)
            found_word: Optional[Tuple[int, ...]] = None
            py_b = [[1.0 / M2_K] * M2_K for _ in range(M2_K)]
            p_err = M2_ETA / (M2_K - 1)
            w2_b = 0
            fe_b: Optional[int] = None
            ho_e_b = 0.0
            t_cur = 0
            word_idx = 0
            while t_cur < t_end:
                was_found = (found_word is not None)
                if was_found:
                    f_vals = [_blind_read_eig(py_b[si], M2_R, M2_ETA) for si in range(M2_K)]
                    exp_open = sum(max(0.0, fv - M2_TAU) for fv in f_vals) / M2_K
                    if exp_open <= (depth_L - 1) * M2_TAU + 1e-15 or t_cur + depth_L > t_end:
                        world_b.step(t_cur, 0)
                        if t_cur == t_early - 1:
                            ho_e_b = sum(1 for si in range(M2_K) if argmax_order(py_b[si], eval_to[si]) == true_r2[si]) / M2_K
                        t_cur += 1
                        continue
                    w_try = found_word
                else:
                    if t_cur + depth_L > t_end:
                        world_b.step(t_cur, 0)
                        if t_cur == t_early - 1:
                            ho_e_b = sum(1 for si in range(M2_K) if argmax_order(py_b[si], eval_to[si]) == true_r2[si]) / M2_K
                        t_cur += 1
                        continue
                    w_try = all_words[word_idx % len(all_words)]
                    word_idx += 1
                world_b.reset_state()
                for step_i, act in enumerate(w_try):
                    s = s_seq[t_cur]
                    if was_found and step_i == depth_L - 1:
                        act_exec = _blind_final_step_action(act, py_b[s], M2_R, M2_ETA, M2_TAU)
                    else:
                        act_exec = act
                    if act_exec != 0:
                        w2_b += 1
                    obs, _ = world_b.step(t_cur, act_exec)
                    if obs is not None:
                        found_word = w_try
                        if fe_b is None:
                            fe_b = w2_b
                        ny = [py_b[s][y] * ((1.0 - M2_ETA) if y == obs else p_err) for y in range(M2_K)]
                        zy = sum(ny)
                        py_b[s] = [x / zy for x in ny]
                    if t_cur == t_early - 1:
                        ho_e_b = sum(1 for si in range(M2_K) if argmax_order(py_b[si], eval_to[si]) == true_r2[si]) / M2_K
                    t_cur += 1
            ho_end_b = sum(1 for si in range(M2_K) if argmax_order(py_b[si], eval_to[si]) == true_r2[si]) / M2_K
            res["Blind-Seq-Ref (no-z)"].append({
                "ho_early": ho_e_b, "ho_end": ho_end_b, "w2_acts": float(w2_b), "w1_acts": 0.0,
                "tot_acts": float(w2_b), "fe_acts": float(fe_b) if fe_b is not None else float(w2_b),
                "fe_hit": 1.0 if fe_b is not None else 0.0, "sil": (t_end - w2_b) / t_end,
            })

            # Passive-Wait (per-class fixed eval_to[s][0])
            pw_acc = sum(1 for si in range(M2_K) if eval_to[si][0] == true_r2[si]) / M2_K
            res["Passive-Wait"].append({
                "ho_early": pw_acc, "ho_end": pw_acc, "w2_acts": 0.0, "w1_acts": 0.0,
                "tot_acts": 0.0, "fe_acts": 0.0, "fe_hit": 0.0, "sil": 1.0,
            })

        exp_rel_t0 = M2_K * M2_A + (depth_L - 1) * M2_A
        exp_flat_t0 = M2_K * M2_A + sum(m * (M2_A ** m) for m in range(1, depth_L))
        check(
            all(x == exp_rel_t0 for x in plan_work_rel_t0) and all(x == exp_flat_t0 for x in plan_work_flat_t0),
            f"L={depth_L} root eval count mismatch: rel={set(plan_work_rel_t0)} (exp {exp_rel_t0}), flat={set(plan_work_flat_t0)} (exp {exp_flat_t0})",
        )
        check(trace_diff_acts == 0 and trace_max_vdiff == 0.0,
              f"L={depth_L} Relational-Compose vs Flat-Prefix-Enum per-tick parity failed: diff_acts={trace_diff_acts}, max_vdiff={trace_max_vdiff}")

        print(f"  {'Arm':<27s} | {'HO@Erly':>7s} | {'HO@End':>7s} | {'W2Act':>6s} | {'W1Act':>5s} | {'Tot(M=1)':>8s} | {'1stAct(Hit)':>13s} | {'Sil%':>5s}")
        print("  " + "-" * 96)
        for a in arms:
            rs = res[a]
            he = 100.0 * sum(r["ho_early"] for r in rs) / N_SEEDS_MAIN
            hd = 100.0 * sum(r["ho_end"] for r in rs) / N_SEEDS_MAIN
            w2m = sum(r["w2_acts"] for r in rs) / N_SEEDS_MAIN
            w1m = sum(r["w1_acts"] for r in rs) / N_SEEDS_MAIN
            totm = sum(r["tot_acts"] for r in rs) / N_SEEDS_MAIN
            hits = [r["fe_acts"] for r in rs if r["fe_hit"] > 0.5]
            fe_s = f"{sum(hits)/len(hits):5.1f}({len(hits):2d}/30)" if hits else f"  N/A( 0/30)"
            sil = 100.0 * sum(r["sil"] for r in rs) / N_SEEDS_MAIN
            print(f"  {a:<27s} | {he:7.2f} | {hd:7.2f} | {w2m:6.1f} | {w1m:5.1f} | {totm:8.1f} | {fe_s:>13s} | {sil:5.1f}")
        de_s = fmt_paired_ci(
            [100.0 * r["ho_early"] for r in res["Relational-Compose (W1a+b)"]],
            [100.0 * r["ho_early"] for r in res["ColdStart-Chaining"]],
            unit="%p", prec=2, bounded_span=100.0,
        )
        dw2_s = fmt_paired_ci(
            [r["w2_acts"] for r in res["Relational-Compose (W1a+b)"]],
            [r["w2_acts"] for r in res["ColdStart-Chaining"]],
            unit="", prec=1,
        )
        dtot_s = fmt_paired_ci(
            [r["tot_acts"] for r in res["Relational-Compose (W1a+b)"]],
            [r["tot_acts"] for r in res["ColdStart-Chaining"]],
            unit="", prec=1,
        )
        w1_avg = sum(r["w1_acts"] for r in res["Relational-Compose (W1a+b)"]) / N_SEEDS_MAIN
        cs_avg = sum(r["w2_acts"] for r in res["ColdStart-Chaining"]) / N_SEEDS_MAIN
        tr_w2 = sum(r["w2_acts"] for r in res["Relational-Compose (W1a+b)"]) / N_SEEDS_MAIN
        be_m = (w1_avg / (cs_avg - tr_w2)) if (cs_avg > tr_w2) else float("inf")
        w_fe_2a: Dict[str, str] = {}
        for a in arms:
            raw_fe = [r["fe_hit"] for r in res[a]]
            check(
                len(raw_fe) == N_SEEDS_MAIN and all(v in (0.0, 1.0) for v in raw_fe),
                f"[2A] L={depth_L} invalid binary fe_hit vector for {a}: n={len(raw_fe)}",
            )
            fe_vec = [int(v) for v in raw_fe]
            w_fe_2a[a] = fmt_wilson(sum(fe_vec), N_SEEDS_MAIN)
        check(len(w_fe_2a) == len(arms), f"[2A] L={depth_L} incomplete 1stEmitHit Wilson CIs")
        print(f"  Paired (Compose - ColdStart): dHO@Erly={de_s}, dW2Act={dw2_s}, dTot(M=1)={dtot_s}")
        print(f"  1stEmitHit 95% Wilson CIs (all {len(arms)} arms; arithmetic break-even M_reuse={be_m:.2f} worlds):")
        for a in arms:
            note = " (structurally 0 paid acts)" if a == "Passive-Wait" else ""
            print(f"    {a:<27s}: {w_fe_2a[a]}{note}")
        print(f"  Action-eval parity (same unit): t=0 Compose={plan_work_rel_t0[0]} vs FlatPrefix={plan_work_flat_t0[0]}; ep mean Compose={sum(plan_work_rel_ep)/N_SEEDS_MAIN:.1f} vs FlatPrefix={sum(plan_work_flat_ep)/N_SEEDS_MAIN:.1f}; trace diff_acts={trace_diff_acts}, max|dV|={trace_max_vdiff:.2e}")

    # --- [2B] Online Component Drift Localization (L=2, A=6, T=260, shift@t=121 paired w/ R2 drift) ---
    print("\n--- [2B] Online Component Drift Localization Inside Composed Unit (L=2, A=6, T=260, drift@t=121) ---")
    cfg_2b = LensConfig(depth_L=2, n_actions=M2_A, k_labels=M2_K, eta_y=M2_ETA, r_emit=M2_R, eps_slip=0.0, obs_z=True)
    T_2b = 260
    shift_t = 120  # 0-based index 120 = physical tick 121
    T_post_2b = T_2b - shift_t  # 140 post-shift physical ticks
    for drift_kind in ("R2-Only", "Rprep+R2", "Rread+R2"):
        is_access_drift = (drift_kind != "R2-Only")
        arms_2b = ["Relational-Localize", "Full-Reset-Chaining", "Frozen-Access-Unit"]
        r2b: Dict[str, List[Dict[str, float]]] = {a: [] for a in arms_2b}
        for seed in range(N_SEEDS_MAIN):
            rng_e = derive_rng(seed_offset, f"2B_{drift_kind}_env", seed)
            pk0 = (rng_e.randrange(1, M2_A + 1),)
            rk0 = rng_e.randrange(1, M2_A + 1)
            pk1 = ((pk0[0] % M2_A) + 1,) if drift_kind == "Rprep+R2" else pk0
            rk1 = ((rk0 % M2_A) + 1) if drift_kind == "Rread+R2" else rk0
            r2_0 = M2_PERMS_K4[rng_e.randrange(M2_N_PERMS_K4)]
            r2_1 = cyclic_derangement(r2_0, shift=1)
            s_seq = [rng_e.randrange(M2_K) for _ in range(T_2b)]
            draws = [(rng_e.random(), rng_e.random(), rng_e.random(), rng_e.randrange(M2_K - 1)) for _ in range(T_2b)]

            rng_eval = derive_rng(seed_offset, f"2B_{drift_kind}_eval", seed)
            eval_to = [M2_PERMS_K4[rng_eval.randrange(M2_N_PERMS_K4)] for _ in range(M2_K)]
            rng_pol = derive_rng(seed_offset, f"2B_{drift_kind}_pol", seed)
            act_ord = list(range(1, M2_A + 1))
            rng_pol.shuffle(act_ord)

            pt_init = [[1.0 if i == pk0[0] - 1 else 0.0 for i in range(M2_A)]]
            pr_init = [1.0 if i == rk0 - 1 else 0.0 for i in range(M2_A)]

            for aname, loc_flag, froz_flag in (
                ("Relational-Localize", True, False),
                ("Full-Reset-Chaining", False, False),
                ("Frozen-Access-Unit", True, True),
            ):
                world = StatefulLensWorld(cfg_2b, pk0, rk0, r2_0, s_seq, draws)
                agent = RelationalChainObserver(
                    cfg_2b, tau_act=M2_TAU, rho_y=0.002, rho_trans=0.0005, rho_read=0.0005,
                    chaining=True, localize_drift=loc_flag, frozen_access=froz_flag,
                    p_trans_init=pt_init, p_read_init=pr_init, act_order=act_ord,
                )
                pre_acc = 0.0
                post_acts = 0
                rec_tick: Optional[int] = None
                rec_hit_acts: Optional[int] = None
                intact_dropped = 0
                z_obs = 0
                for t in range(T_2b):
                    if t == shift_t:
                        world.prep_keys = list(pk1)
                        world.read_key = rk1
                        world.r2_law = list(r2_1)
                    agent.advance_to(t + 1)
                    s = s_seq[t]
                    act, _ = agent.choose_action(z_obs, s)
                    if t >= shift_t and act != 0:
                        post_acts += 1
                    obs, z_next = world.step(t, act)
                    agent.update(z_obs, s, act, obs, z_next)
                    z_obs = z_next
                    if t >= shift_t:
                        if drift_kind == "Rprep+R2" and agent.P_read[rk0 - 1] < 0.50:
                            intact_dropped = 1
                        elif drift_kind == "Rread+R2" and agent.P_trans[0][pk0[0] - 1] < 0.50:
                            intact_dropped = 1
                        elif drift_kind == "R2-Only" and (agent.P_read[rk0 - 1] < 0.50 or agent.P_trans[0][pk0[0] - 1] < 0.50):
                            intact_dropped = 1
                        if (
                            is_access_drift
                            and rec_tick is None
                            and agent.P_trans[0][pk1[0] - 1] > 0.90
                            and agent.P_read[rk1 - 1] > 0.90
                        ):
                            rec_tick = t - shift_t + 1
                            rec_hit_acts = post_acts
                    if t == shift_t - 1:
                        pre_acc = agent.predict_accuracy(r2_0, eval_to)
                post_acc = agent.predict_accuracy(r2_1, eval_to)
                r2b[aname].append({
                    "pre": pre_acc,
                    "post": post_acc,
                    "post_acts": float(post_acts),
                    "rec_40": 1.0 if (rec_tick is not None and rec_tick <= 40) else 0.0,
                    "rec_140": 1.0 if rec_tick is not None else 0.0,
                    "cens_lat": float(rec_tick) if rec_tick is not None else float(T_post_2b),
                    "hit_acts": float(rec_hit_acts) if rec_hit_acts is not None else -1.0,
                    "intact_ok": float(1 - intact_dropped),
                })
        print(f"  Drift [{drift_kind}]" + (" (unchanged access chain; drift recovery N/A)" if not is_access_drift else " (access-chain drift recovery; horizon=140 physical ticks)") + ":")
        print(f"    {'Arm':<20s} | {'PreAcc%':>7s} | {'PostAcc%':>8s} | {'Rec@40':>6s} | {'Rec@140':>7s} | {'CensLat':>7s} | {'HitAct(hit)':>12s} | {'PostAct':>7s} | {'IntactRet':>9s}")
        print("    " + "-" * 105)
        for aname in arms_2b:
            rs = r2b[aname]
            int_k = int(sum(r["intact_ok"] for r in rs))
            if is_access_drift:
                r40_k = int(sum(r["rec_40"] for r in rs))
                r140_k = int(sum(r["rec_140"] for r in rs))
                clat = sum(r["cens_lat"] for r in rs) / N_SEEDS_MAIN
                h_acts = [r["hit_acts"] for r in rs if r["hit_acts"] >= 0.0]
                ha_s = f"{sum(h_acts)/len(h_acts):4.1f}({len(h_acts):2d}/30)" if h_acts else " N/A( 0/30)"
                r40_s, r140_s, cl_s = f"{r40_k:2d}/30", f"{r140_k:2d}/30", f"{clat:7.1f}"
            else:
                r40_s, r140_s, cl_s, ha_s = "   N/A", "    N/A", "    N/A", "        N/A"
            print(
                f"    {aname:<20s} | {100*sum(r['pre'] for r in rs)/N_SEEDS_MAIN:7.2f} | "
                f"{100*sum(r['post'] for r in rs)/N_SEEDS_MAIN:8.2f} | "
                f"{r40_s:>6s} | {r140_s:>7s} | {cl_s:>7s} | {ha_s:>12s} | "
                f"{sum(r['post_acts'] for r in rs)/N_SEEDS_MAIN:7.1f} | {int_k:2d}/30"
            )
        if is_access_drift:
            dc_s = fmt_paired_ci(
                [r["cens_lat"] for r in r2b["Relational-Localize"]],
                [r["cens_lat"] for r in r2b["Full-Reset-Chaining"]],
                unit="", prec=1,
            )
            da_s = fmt_paired_ci(
                [r["post_acts"] for r in r2b["Relational-Localize"]],
                [r["post_acts"] for r in r2b["Full-Reset-Chaining"]],
                unit="", prec=1,
            )
            w40 = ", ".join(f"{a}={fmt_wilson(int(sum(r['rec_40'] for r in r2b[a])), N_SEEDS_MAIN)}" for a in arms_2b)
            w140 = ", ".join(f"{a}={fmt_wilson(int(sum(r['rec_140'] for r in r2b[a])), N_SEEDS_MAIN)}" for a in arms_2b)
            wint = ", ".join(f"{a}={fmt_wilson(int(sum(r['intact_ok'] for r in r2b[a])), N_SEEDS_MAIN)}" for a in arms_2b)
            print(f"    Paired (Localize - FullReset): dCensLat={dc_s} ticks, dPostAct={da_s} acts")
            print(f"    Rec@40 95% Wilson CIs:    {w40}")
            print(f"    Rec@140 95% Wilson CIs:   {w140}")
            print(f"    IntactRet 95% Wilson CIs: {wint}")
        else:
            loc_pa = [r["post_acts"] for r in r2b["Relational-Localize"]]
            rst_pa = [r["post_acts"] for r in r2b["Full-Reset-Chaining"]]
            check(loc_pa == rst_pa, f"[2B] R2-Only deterministic identity broken: {loc_pa} vs {rst_pa}")
            wint = ", ".join(f"{a}={fmt_wilson(int(sum(r['intact_ok'] for r in r2b[a])), N_SEEDS_MAIN)}" for a in arms_2b)
            print(f"    Paired (Localize - FullReset): dPostAct=+0.0 acts (0/{N_SEEDS_MAIN} nonzero; deterministic identity on unchanged access chain)")
            print(f"    IntactRet 95% Wilson CIs: {wint}")

    # --- [2C] Honest Non-Composable & Simple-World Boundaries ---
    print("\n--- [2C] Honest Boundaries: Unobservable-z, High-Slip Abstention (eps=0.95) & Simple L=1 ---")
    noz_accs: List[float] = []
    noz_acts: List[float] = []
    hs_accs: List[float] = []
    hs_acts: List[float] = []
    l1_diff_acts = 0
    l1_accs: List[float] = []
    l1_acts: List[float] = []
    for seed in range(N_SEEDS_MAIN):
        rng_e = derive_rng(seed_offset, "2C_env", seed)
        pk = (rng_e.randrange(1, M2_A + 1),)
        rk = rng_e.randrange(1, M2_A + 1)
        r2 = M2_PERMS_K4[rng_e.randrange(M2_N_PERMS_K4)]
        s_seq = [rng_e.randrange(M2_K) for _ in range(80)]
        draws = [(rng_e.random(), rng_e.random(), rng_e.random(), rng_e.randrange(M2_K - 1)) for _ in range(80)]
        rng_eval = derive_rng(seed_offset, "2C_eval", seed)
        eval_to = [M2_PERMS_K4[rng_eval.randrange(M2_N_PERMS_K4)] for _ in range(M2_K)]
        rng_pol = derive_rng(seed_offset, "2C_pol", seed)
        act_ord = list(range(1, M2_A + 1))
        rng_pol.shuffle(act_ord)

        # (i) Unobservable z (misspecified visible-state observer fixed at z=0)
        cfg_noz = LensConfig(2, M2_A, M2_K, M2_ETA, M2_R, 0.0, obs_z=False)
        w_n = StatefulLensWorld(cfg_noz, pk, rk, r2, s_seq, draws)
        ag_n = RelationalChainObserver(cfg_noz, tau_act=M2_TAU, chaining=True, act_order=act_ord)
        na = 0
        for t in range(80):
            act, _ = ag_n.choose_action(0, s_seq[t])
            if act != 0:
                na += 1
            obs, zn = w_n.step(t, act)
            ag_n.update(0, s_seq[t], act, obs, zn)
        noz_accs.append(ag_n.predict_accuracy(r2, eval_to))
        noz_acts.append(float(na))

        # (ii) High-slip eps=0.95 (known relations)
        cfg_hs = LensConfig(2, M2_A, M2_K, M2_ETA, M2_R, 0.95, obs_z=True)
        w_h = StatefulLensWorld(cfg_hs, pk, rk, r2, s_seq, draws)
        pt_k = [[1.0 if i == pk[0] - 1 else 0.0 for i in range(M2_A)]]
        pr_k = [1.0 if i == rk - 1 else 0.0 for i in range(M2_A)]
        ag_h = RelationalChainObserver(cfg_hs, tau_act=M2_TAU, chaining=True, p_trans_init=pt_k, p_read_init=pr_k, act_order=act_ord)
        ha = 0
        zo = 0
        for t in range(80):
            act, _ = ag_h.choose_action(zo, s_seq[t])
            if act != 0:
                ha += 1
            obs, zn = w_h.step(t, act)
            ag_h.update(zo, s_seq[t], act, obs, zn)
            zo = zn
        hs_accs.append(ag_h.predict_accuracy(r2, eval_to))
        hs_acts.append(float(ha))

        # (iii) Simple L=1 direct access: Relational-Compose vs Myopic-1Step (exact equality!)
        cfg_l1 = LensConfig(1, M2_A, M2_K, M2_ETA, M2_R, 0.0, obs_z=True)
        w_1a = StatefulLensWorld(cfg_l1, (), rk, r2, s_seq, draws)
        w_1b = StatefulLensWorld(cfg_l1, (), rk, r2, s_seq, draws)
        ag_c = RelationalChainObserver(cfg_l1, tau_act=M2_TAU, chaining=True, p_read_init=pr_k, act_order=act_ord)
        ag_m = RelationalChainObserver(cfg_l1, tau_act=M2_TAU, chaining=False, target_only_myopic=True, p_read_init=pr_k, act_order=act_ord)
        c_acts, m_acts = 0, 0
        for t in range(80):
            ac, _ = ag_c.choose_action(0, s_seq[t])
            am, _ = ag_m.choose_action(0, s_seq[t])
            if ac != am:
                l1_diff_acts += 1
            if ac != 0:
                c_acts += 1
            if am != 0:
                m_acts += 1
            oc, _ = w_1a.step(t, ac)
            om, _ = w_1b.step(t, am)
            ag_c.update(0, s_seq[t], ac, oc, 0)
            ag_m.update(0, s_seq[t], am, om, 0)
        l1_accs.append(ag_c.predict_accuracy(r2, eval_to))
        l1_acts.append(float(c_acts))
    check(sum(hs_acts) == 0.0 and l1_diff_acts == 0, f"[2C] boundary invariant failed: hs={sum(hs_acts)}, l1_diff={l1_diff_acts}")
    print(f"  (i)  Unobservable-z (L=2, A=6, T=80): ColdStart-Chaining HO={100*sum(noz_accs)/N_SEEDS_MAIN:.2f}%, Acts={sum(noz_acts)/N_SEEDS_MAIN:.1f} (misspecified visible-z observer cannot bind z0->z1)")
    print(f"  (ii) High-Slip Abstention (eps=0.95, L=2, known chain): HO={100*sum(hs_accs)/N_SEEDS_MAIN:.2f}%, Acts={sum(hs_acts)/N_SEEDS_MAIN:.1f} (exact 0-act abstention)")
    print(f"  (iii) Simple Direct L=1 (T=80): Compose == Myopic exact action diffs={l1_diff_acts}, HO={100*sum(l1_accs)/N_SEEDS_MAIN:.2f}%, Acts={sum(l1_acts)/N_SEEDS_MAIN:.1f}")


# ---------------------------------------------------------------------------
# Module 3: Unknown Regime & Supplied Structural Family Selection + Gifts I-III
# ---------------------------------------------------------------------------


def _step_mode_gate_world(
    mode: int,          # 0=UNGATED, 1=CLOSED_SHUTTER, 2=DECOY_NOISE
    gate_idx: int,
    r2_law: Tuple[int, ...],
    s: int,
    m: int,
    action: Optional[int],
    r_emit: float,
    eta_y: float,
    draw: Tuple[float, float, int, int],
) -> Optional[int]:
    """Exact environment kernel for Module 3 & 4A (coupled exogenous draws)."""
    u_emit, u_err, err_idx, dec_sym = draw
    if action is None:
        if mode == 0 and u_emit < r_emit:
            return sample_noisy_symbol(r2_law[s], K3, eta_y, u_err, err_idx)
        return None
    if mode == 0:
        if u_emit < r_emit:
            return sample_noisy_symbol(r2_law[s], K3, eta_y, u_err, err_idx)
        return None
    ctx = s * D3 + m
    true_key = GATE_KEY_ALIGNED[gate_idx][ctx]
    if action == true_key:
        if u_emit < r_emit:
            return sample_noisy_symbol(r2_law[s], K3, eta_y, u_err, err_idx)
        return None
    # Mismatching paid action
    if mode == 2 and u_emit < r_emit:
        return dec_sym
    return None


def _run_3a_regime(
    seed_offset: int,
    regime_name: str,
    shift_mode: int,       # 1=stay CLOSED, 2=switch to DECOY at t=121
    scramble_pi2: bool,
    t_total: int = 360,
    shift_t: int = 120,    # 0-based index 120 = tick 121
    rho_mode: float = M3_RHO_MODE,
    tau_act: float = M3_TAU,
    periodic_period: int = 24,
    arms_subset: Optional[Sequence[str]] = None,
    world_tag: Optional[str] = None,
) -> Dict[str, List[Dict[str, float]]]:
    all_arms = [
        "ExactJoint-Target+Regime",
        "ExactJoint-TargetOnly",
        "ADF-Target+Regime",
        "SameFilter-PeriodicWK",
        "SameFilter-ConfMAP",
        "StaticClosed-Only",
    ]
    arms = list(arms_subset) if arms_subset is not None else all_arms
    out: Dict[str, List[Dict[str, float]]] = {a: [] for a in arms}
    t_post = t_total - shift_t
    tag = world_tag if world_tag is not None else regime_name

    for seed in range(N_SEEDS_MAIN):
        rng_e = derive_rng(seed_offset, f"3A_{tag}_env", seed)
        p1_0 = rng_e.randrange(N_PERMS3)
        p2_0 = rng_e.randrange(N_PERMS3)
        g0 = p1_0 * N_PERMS3 + p2_0
        if scramble_pi2:
            der_p2s = [idx for idx in range(N_PERMS3) if all(PERMS3[idx][j] != PERMS3[p2_0][j] for j in range(D3))]
            p2_1 = der_p2s[rng_e.randrange(len(der_p2s))]
        else:
            p2_1 = p2_0
        g1 = p1_0 * N_PERMS3 + p2_1
        r2_0 = PERMS3[rng_e.randrange(N_PERMS3)]

        s_seq = [rng_e.randrange(D3) for _ in range(t_total)]
        m_seq = [rng_e.randrange(D3) for _ in range(t_total)]
        draws = [(rng_e.random(), rng_e.random(), rng_e.randrange(K3 - 1), rng_e.randrange(K3)) for _ in range(t_total)]

        rng_eval = derive_rng(seed_offset, f"3A_{tag}_eval", seed)
        eval_to = [PERMS3[rng_eval.randrange(N_PERMS3)] for _ in range(D3)]
        rng_pol = derive_rng(seed_offset, f"3A_{tag}_pol", seed)
        act_ord = list(range(N_CTX3))
        rng_pol.shuffle(act_ord)

        gp_init = [0.90 + 0.10 / N_GATES3 if g == g0 else 0.10 / N_GATES3 for g in range(N_GATES3)]
        mp_init = (0.05, 0.90, 0.05)

        for aname in arms:
            if aname == "ExactJoint-Target+Regime":
                flt = ExactJointModeGateFilter(rho_mode=rho_mode, tau_act=tau_act, mode_prior=mp_init, gate_prior=gp_init, adf_proj=False, target_only=False, act_order=act_ord)
            elif aname == "ExactJoint-TargetOnly":
                flt = ExactJointModeGateFilter(rho_mode=rho_mode, tau_act=tau_act, mode_prior=mp_init, gate_prior=gp_init, adf_proj=False, target_only=True, act_order=act_ord)
            elif aname == "ADF-Target+Regime":
                flt = ExactJointModeGateFilter(rho_mode=rho_mode, tau_act=tau_act, mode_prior=mp_init, gate_prior=gp_init, adf_proj=True, target_only=False, act_order=act_ord)
            elif aname == "SameFilter-PeriodicWK":
                flt = ExactJointModeGateFilter(rho_mode=rho_mode, tau_act=tau_act, mode_prior=mp_init, gate_prior=gp_init, adf_proj=False, target_only=True, act_order=act_ord)
            elif aname == "SameFilter-ConfMAP":
                flt = ExactJointModeGateFilter(rho_mode=rho_mode, tau_act=tau_act, mode_prior=mp_init, gate_prior=gp_init, adf_proj=False, target_only=False, act_order=act_ord)
            elif aname == "StaticClosed-Only":
                flt = ExactJointModeGateFilter(rho_mode=0.0, tau_act=tau_act, mode_prior=(0.0, 1.0, 0.0), gate_prior=gp_init, adf_proj=False, target_only=False, act_order=act_ord)
            else:
                raise RuntimeError(f"Unknown arm {aname}")

            det_tick: Optional[int] = None
            post_acc_sum = 0.0
            tot_acts = 0
            post_acts = 0
            map_wk_probes = 0
            true_wk_probes = 0
            regime_share_sum = 0.0
            regime_share_n = 0
            stat_fa_any = 0

            for t in range(t_total):
                tick = t + 1
                flt.advance_to(tick)
                s, m = s_seq[t], m_seq[t]
                cur_mode = 1 if t < shift_t else shift_mode
                cur_g = g0 if t < shift_t else g1

                # Pre-observation accuracy
                acc_now = flt.predict_accuracy(r2_0, eval_to)
                if t >= shift_t:
                    post_acc_sum += acc_now

                map_k, max_gp = flt.map_key_at(s, m)
                true_k = GATE_KEY_ALIGNED[cur_g][s * D3 + m]

                if aname == "SameFilter-PeriodicWK":
                    if tick % periodic_period == 0:
                        act, tot_e, mod_e = (map_k + 1) % N_CTX3, 0.0, 0.0
                    else:
                        act, tot_e, mod_e = flt.choose_action(s, m)
                elif aname == "SameFilter-ConfMAP":
                    tm = flt.target_marginals()
                    if max(tm[s]) >= 0.96 and max_gp >= 0.96:
                        act, tot_e, mod_e = None, 0.0, 0.0
                    else:
                        act, tot_e, mod_e = map_k, 0.0, 0.0
                else:
                    act, tot_e, mod_e = flt.choose_action(s, m)

                if act is not None:
                    tot_acts += 1
                    if t >= shift_t:
                        post_acts += 1
                    if max_gp > 0.90 and act != map_k:
                        map_wk_probes += 1
                        u_y, cs_ky, dec_ky, p_cs_t, p_dec_t = flt._aggregate_57(s, m)
                        p_u_t = u_y[0] + u_y[1] + u_y[2]
                        cs_k, dec_k = cs_ky[act], dec_ky[act]
                        m_c = cs_k[0] + cs_k[1] + cs_k[2]
                        m_d = dec_k[0] + dec_k[1] + dec_k[2]
                        cs_sil = max(0.0, p_cs_t - m_c)
                        dec_mis = max(0.0, p_dec_t - m_d)
                        ym = (u_y[0] + cs_k[0] + dec_k[0], u_y[1] + cs_k[1] + dec_k[1], u_y[2] + cs_k[2] + dec_k[2])
                        r_e = flt.r_emit
                        ds = r_e * dec_mis / K3
                        od = (
                            cs_sil + (1.0 - r_e) * (ym[0] + ym[1] + ym[2] + dec_mis),
                            r_e * (flt.p_hit * ym[0] + flt.p_err * (ym[1] + ym[2])) + ds,
                            r_e * (flt.p_hit * ym[1] + flt.p_err * (ym[0] + ym[2])) + ds,
                            r_e * (flt.p_hit * ym[2] + flt.p_err * (ym[0] + ym[1])) + ds,
                        )
                        joint_e = max(0.0, ent_bits(od) - ((p_u_t + m_c + m_d) * flt.h_match + dec_mis * flt.h_decoy))
                        mod_e_val = flt._single_key_mode_eig(u_y, cs_k, dec_k, p_u_t, p_cs_t, p_dec_t)
                        if joint_e > 1e-12:
                            regime_share_sum += mod_e_val / joint_e
                            regime_share_n += 1
                    if act != true_k:
                        true_wk_probes += 1

                obs = _step_mode_gate_world(cur_mode, cur_g, r2_0, s, m, act, M3_R, M3_ETA, draws[t])
                flt.update(ev_id=tick, tick=tick, s=s, m=m, action=act, obs=obs)

                _, _, p_dec_now = flt.mode_probs()
                if t >= shift_t:
                    if p_dec_now > 0.80:
                        if det_tick is None:
                            det_tick = t - shift_t + 1
                        if shift_mode == 1:
                            stat_fa_any = 1

            fin_acc = flt.predict_accuracy(r2_0, eval_to)
            _, _, p_dec_end = flt.mode_probs()
            gm_end = flt.gate_marginal_given_gated()
            g_target = g0 if shift_mode == 1 else g1
            gate_ok = 1.0 if argmax_det(gm_end) == g_target else 0.0
            out[aname].append({
                "det_60": 1.0 if (det_tick is not None and det_tick <= 60) else 0.0,
                "det_120": 1.0 if (det_tick is not None and det_tick <= 120) else 0.0,
                "det_end": 1.0 if p_dec_end > 0.80 else 0.0,
                "det_any": 1.0 if det_tick is not None else 0.0,
                "stat_fa": float(stat_fa_any),
                "cens_lat": float(det_tick) if det_tick is not None else float(t_post),
                "hit_lat": float(det_tick) if det_tick is not None else -1.0,
                "map_wk": float(map_wk_probes),
                "true_wk": float(true_wk_probes),
                "reg_share": (regime_share_sum / regime_share_n) if regime_share_n > 0 else -1.0,
                "gate_ok": gate_ok,
                "post_acc": post_acc_sum / t_post,
                "fin_acc": fin_acc,
                "tot_acts": float(tot_acts),
                "post_acts": float(post_acts),
            })
    return out


def run_module_3(seed_offset: int) -> None:
    print("\n" + "=" * 78)
    print("MODULE 3: Unknown Regime, Supplied Structural Family Selection & Gifts I-III")
    print("=" * 78)

    # --- [3A] Autonomous CLOSED_SHUTTER -> DECOY_NOISE Discovery & Back-Revision (NO external switch!) ---
    print("\n--- [3A] Unknown-Regime CLOSED->DECOY Discovery & Back-Revision (d=3, K=3, 1,971 states, T=360) ---")
    res_stat = _run_3a_regime(seed_offset, "Reg3_Stat", shift_mode=1, scramble_pi2=False, periodic_period=11)
    res_sil = _run_3a_regime(seed_offset, "Reg1_Silent", shift_mode=2, scramble_pi2=False, periodic_period=11)
    res_rev = _run_3a_regime(seed_offset, "Reg2_DecoyPi2", shift_mode=2, scramble_pi2=True, periodic_period=11)

    arms_3a = [
        "ExactJoint-Target+Regime",
        "ExactJoint-TargetOnly",
        "ADF-Target+Regime",
        "SameFilter-PeriodicWK",
        "SameFilter-ConfMAP",
        "StaticClosed-Only",
    ]
    short_3a = {
        "ExactJoint-Target+Regime": "ExactJoint",
        "ExactJoint-TargetOnly": "TargetOnly",
        "ADF-Target+Regime": "ADF",
        "SameFilter-PeriodicWK": "PeriodicWK",
        "SameFilter-ConfMAP": "ConfMAP",
        "StaticClosed-Only": "StaticClosed",
    }
    to_stat_acts = sum(r["tot_acts"] for r in res_stat["ExactJoint-TargetOnly"]) / N_SEEDS_MAIN

    for title, rdict, is_stat in (
        ("Regime 1: Pure Silent CLOSED->DECOY @t=121 (g*, R2 unchanged — Gift III)", res_sil, False),
        ("Regime 2: CLOSED->DECOY + pi2-Derangement @t=121 (NO external decoy_mode switch!)", res_rev, False),
        ("Regime 3: Stationary CLOSED Control (Honest Vigilance Tax & False Alarms)", res_stat, True),
    ):
        print(f"\n  {title}:")
        print(f"    {'Arm':<24s} | {'D@60':>5s} | {'D@120':>5s} | {'D@End':>5s} | {'CensL':>5s} | {'HitL(hit)':>11s} | {'MapWK':>5s} | {'TruWK':>5s} | {'RegSh%':>6s} | {'Gate':>5s} | {'PstR2%':>6s} | {'FinR2%':>6s} | {'Acts':>5s}")
        print("    " + "-" * 125)
        for a in arms_3a:
            rs = rdict[a]
            d60 = int(sum(r["det_60"] for r in rs))
            d120 = int(sum(r["det_120"] for r in rs))
            dend = int(sum(r["det_end"] for r in rs))
            clat = sum(r["cens_lat"] for r in rs) / N_SEEDS_MAIN
            hits = [r["hit_lat"] for r in rs if r["hit_lat"] > 0]
            hlat_s = f"{sum(hits)/len(hits):4.1f}({len(hits):2d}/30)" if hits else " N/A( 0/30)"
            mwk = sum(r["map_wk"] for r in rs) / N_SEEDS_MAIN
            twk = sum(r["true_wk"] for r in rs) / N_SEEDS_MAIN
            rsh = [r["reg_share"] for r in rs if r["reg_share"] >= 0]
            rsh_s = f"{100*sum(rsh)/len(rsh):6.1f}" if rsh else "   N/A"
            gok = int(sum(r["gate_ok"] for r in rs))
            pr2 = 100.0 * sum(r["post_acc"] for r in rs) / N_SEEDS_MAIN
            fr2 = 100.0 * sum(r["fin_acc"] for r in rs) / N_SEEDS_MAIN
            acts = sum(r["tot_acts"] for r in rs) / N_SEEDS_MAIN
            print(f"    {a:<24s} | {d60:2d}/30 | {d120:2d}/30 | {dend:2d}/30 | {clat:5.1f} | {hlat_s:>11s} | {mwk:5.1f} | {twk:5.1f} | {rsh_s:>6s} | {gok:2d}/30 | {pr2:6.2f} | {fr2:6.2f} | {acts:5.1f}")
        ep_key_map = {"D@60": "det_60", "D@120": "det_120", "D@End": "det_end", "Gate": "gate_ok", "StatFA": "stat_fa"}
        req_eps_3a = ("StatFA", "Gate") if is_stat else ("D@60", "D@120", "D@End", "Gate")
        w_rec_3a: Dict[Tuple[str, str], str] = {}
        for ep in req_eps_3a:
            rk = ep_key_map[ep]
            for a in arms_3a:
                vals = [r[rk] for r in rdict[a]]
                check(
                    len(vals) == N_SEEDS_MAIN and all(v in (0.0, 1.0) for v in vals),
                    f"[3A] invalid binary seed vector for ({title}, {a}, {ep}): n={len(vals)}",
                )
                w_rec_3a[(a, ep)] = fmt_wilson(int(sum(vals)), N_SEEDS_MAIN)
        for ep in req_eps_3a:
            for a in arms_3a:
                check((a, ep) in w_rec_3a, f"[3A] missing validated Wilson CI for ({title}, {a}, {ep})")

        if is_stat:
            fa_s = ", ".join(f"{short_3a[a]}={w_rec_3a[(a, 'StatFA')]}" for a in arms_3a)
            w_g_s = ", ".join(f"{short_3a[a]}={w_rec_3a[(a, 'Gate')]}" for a in arms_3a)
            ex_s = fmt_paired_ci(
                [r["tot_acts"] for r in rdict["ExactJoint-Target+Regime"]],
                [r["tot_acts"] for r in rdict["ExactJoint-TargetOnly"]],
                unit="", prec=1,
            )
            pk_s = fmt_paired_ci(
                [r["tot_acts"] for r in rdict["ExactJoint-Target+Regime"]],
                [r["tot_acts"] for r in rdict["SameFilter-PeriodicWK"]],
                unit="", prec=1,
            )
            print(f"    Stationary FA (any t>=121, 95% Wilson CI): {fa_s}")
            print(f"    Gate  95% Wilson CIs: {w_g_s}")
            print(f"    Vigilance Tax (Target+Regime - TargetOnly): {ex_s} acts; vs PeriodicWK: {pk_s} (TargetOnly base={to_stat_acts:.1f})")
        else:
            if "Regime 1" in title:
                cl_s = fmt_paired_ci(
                    [r["cens_lat"] for r in rdict["ExactJoint-Target+Regime"]],
                    [r["cens_lat"] for r in rdict["SameFilter-PeriodicWK"]],
                    unit="", prec=1,
                )
                print(f"    Paired CensoredLat (Joint-EIG - PeriodicWK): {cl_s} ticks")
            else:
                ga_s = fmt_paired_ci(
                    [100.0 * r["gate_ok"] for r in rdict["ExactJoint-Target+Regime"]],
                    [100.0 * r["gate_ok"] for r in rdict["ADF-Target+Regime"]],
                    unit="%p", prec=1, bounded_span=100.0,
                )
                r2_s = fmt_paired_ci(
                    [100.0 * r["fin_acc"] for r in rdict["ExactJoint-Target+Regime"]],
                    [100.0 * r["fin_acc"] for r in rdict["ADF-Target+Regime"]],
                    unit="%p", prec=2, bounded_span=100.0,
                )
                ac_s = fmt_paired_ci(
                    [r["tot_acts"] for r in rdict["ExactJoint-Target+Regime"]],
                    [r["tot_acts"] for r in rdict["ADF-Target+Regime"]],
                    unit="", prec=1, bounded_span=None,
                )
                print(f"    Paired (ExactJoint - ADF) dGate={ga_s}, dFinR2={r2_s}, dActs={ac_s}")
            for ep in req_eps_3a:
                line_ep = ", ".join(f"{short_3a[a]}={w_rec_3a[(a, ep)]}" for a in arms_3a)
                print(f"    {ep:<5s} 95% Wilson CIs: {line_ep}")

    # --- [3B]-(i) Supplied Structural Family Selection (Gift I, CLOSED_SHUTTER only, T=120) ---
    print("\n--- [3B]-(i) Supplied Structural Family Selection {ALIGNED, SWAPPED, FLAT_IND} (CLOSED_SHUTTER, T=120) ---")
    T_3b1 = 120
    worlds_3b1 = [
        ("ALIGNED (full)", 0, False),
        ("ALIGNED (diag-only TV=0)", 0, True),
        ("SWAPPED (full)", 1, False),
        ("SWAPPED (diag-only TV=0)", 1, True),
        ("BIJECTIVE_FLAT (S9\\fact)", 2, False),
    ]
    arms_3b1 = ["Struct-Joint-EIG", "SameFilter-ConfMAP", "Fixed-Aligned-Only", "Flat-Tabular-Only"]
    print(f"  {'World':<25s} | {'Arm':<19s} | {'FamID (95% Wilson)':<19s} | {'P(trueF)':>8s} | {'HO@120%':>7s} | {'Acts':>5s}")
    print("  " + "-" * 98)
    for wname, true_fam, diag_only in worlds_3b1:
        for aname in arms_3b1:
            fam_hits = 0
            p_true_sum = 0.0
            ho_sum = 0.0
            acts_sum = 0.0
            for seed in range(N_SEEDS_MAIN):
                rng_e = derive_rng(seed_offset, f"3B1_{wname}_env", seed)
                r2_0 = PERMS3[rng_e.randrange(N_PERMS3)]
                if true_fam == 0:
                    g_map = GATE_KEY_ALIGNED[rng_e.randrange(N_GATES3)]
                elif true_fam == 1:
                    g_map = GATE_KEY_SWAPPED[rng_e.randrange(N_GATES3)]
                else:
                    while True:
                        cand = list(range(N_CTX3))
                        rng_e.shuffle(cand)
                        tc = tuple(cand)
                        if tc not in FACTORED_BIJECTIONS_3:
                            g_map = tc
                            break
                if diag_only:
                    s_seq = [rng_e.randrange(D3) for _ in range(T_3b1)]
                    m_seq = s_seq[:]
                else:
                    s_seq = [rng_e.randrange(D3) for _ in range(T_3b1)]
                    m_seq = [rng_e.randrange(D3) for _ in range(T_3b1)]
                draws = [(rng_e.random(), rng_e.random(), rng_e.randrange(K3 - 1)) for _ in range(T_3b1)]

                rng_eval = derive_rng(seed_offset, f"3B1_{wname}_eval", seed)
                eval_to = [PERMS3[rng_eval.randrange(N_PERMS3)] for _ in range(D3)]
                fam_ord = [0, 1, 2]
                rng_eval.shuffle(fam_ord)
                rng_pol = derive_rng(seed_offset, f"3B1_{wname}_pol", seed)
                act_ord = list(range(N_CTX3))
                rng_pol.shuffle(act_ord)

                if aname == "Struct-Joint-EIG":
                    flt = StructuralFamilyFilter(act_order=act_ord)
                    pol = "eig"
                elif aname == "SameFilter-ConfMAP":
                    flt = StructuralFamilyFilter(act_order=act_ord)
                    pol = "conf_map"
                elif aname == "Fixed-Aligned-Only":
                    flt = StructuralFamilyFilter(fam_prior=(1.0, 0.0, 0.0), act_order=act_ord)
                    pol = "eig"
                else:
                    flt = StructuralFamilyFilter(fam_prior=(0.0, 0.0, 1.0), act_order=act_ord)
                    pol = "eig"

                acts = 0
                for t in range(T_3b1):
                    s, m = s_seq[t], m_seq[t]
                    act = flt.choose_action(s, m, policy=pol)
                    obs: Optional[int] = None
                    if act is not None:
                        acts += 1
                        u_em, u_er, er_i = draws[t]
                        if act == g_map[s * D3 + m] and u_em < M3_R:
                            obs = sample_noisy_symbol(r2_0[s], K3, M3_ETA, u_er, er_i)
                    flt.update(s, m, act, obs)
                fam_pred = argmax_order(flt.P_fam, fam_ord)
                if fam_pred == true_fam:
                    fam_hits += 1
                p_true_sum += flt.P_fam[true_fam]
                ho_sum += flt.predict_accuracy(r2_0, eval_to)
                acts_sum += acts
            print(f"  {wname:<25s} | {aname:<19s} | {fmt_wilson(fam_hits, N_SEEDS_MAIN):<19s} | {p_true_sum/N_SEEDS_MAIN:8.4f} | {100*ho_sum/N_SEEDS_MAIN:7.2f} | {acts_sum/N_SEEDS_MAIN:5.1f}")

    # --- [3B]-(ii) Gift II Temporal Repeated-Read Discovery (Single Action, Uniform R2, T=60) ---
    print("\n--- [3B]-(ii) Gift II Temporal Repeated-Read Discovery (READ vs DECOY, single action, T=60) ---")
    T_3b2 = 60
    print(f"  {'Regime':<33s} | {'Protocol':<20s} | {'ModeID (95% Wilson)':<19s} | {'P(trueM)':>8s} | {'Acts':>5s} | {'Note'}")
    print("  " + "-" * 108)
    for rho_test, rlbl in ((0.002, "Persistent (rho_y=0.002)"), (1.0, "IID-Redraw (rho_y=1.0, TV=0)")):
        for true_m, mlbl in ((0, "READ"), (1, "DECOY")):
            for proto in ("Fixed-2Read (t=1,2)", "Fixed-60Read (all)", "Joint-Mode+Y-EIG"):
                m_ok = 0
                p_true = 0.0
                acts_s = 0.0
                both_emits = 0
                for seed in range(N_SEEDS_MAIN):
                    rng_e = derive_rng(seed_offset, f"3B2_{rlbl}_{mlbl}", seed)
                    y_cur = rng_e.randrange(K3)
                    draws = [(rng_e.random(), rng_e.randrange(K3), rng_e.random(), rng_e.random(), rng_e.randrange(K3 - 1), rng_e.randrange(K3)) for _ in range(T_3b2)]
                    rng_ev = derive_rng(seed_offset, f"3B2_ev_{rlbl}_{mlbl}", seed)
                    m_ord = [0, 1]
                    rng_ev.shuffle(m_ord)
                    p_read = [1.0 / 6.0] * 3
                    p_dec = [1.0 / 6.0] * 3
                    p_hit = 1.0 - M3_ETA
                    p_err = M3_ETA / 2.0
                    h_read = h2(M3_R) + M3_R * hk(K3, M3_ETA)
                    h_dec = h2(M3_R) + M3_R * math.log2(K3)
                    acts = 0
                    emits_cnt = 0
                    t_limit = 2 if proto == "Fixed-2Read (t=1,2)" else T_3b2
                    for t in range(t_limit):
                        u_dr, y_new, u_em, u_er, er_i, d_sym = draws[t]
                        if t > 0:
                            if u_dr < rho_test:
                                y_cur = y_new
                            c_y = 1.0 - rho_test
                            u_y = rho_test / 3.0
                            sr = sum(p_read)
                            sd = sum(p_dec)
                            p_read = [c_y * x + u_y * sr for x in p_read]
                            p_dec = [c_y * x + u_y * sd for x in p_dec]
                        if proto in ("Fixed-2Read (t=1,2)", "Fixed-60Read (all)"):
                            do_act = True
                        else:
                            sr = sum(p_read)
                            sd = sum(p_dec)
                            o_d = (
                                1.0 - M3_R,
                                M3_R * (p_hit * p_read[0] + p_err * (p_read[1] + p_read[2]) + sd / 3.0),
                                M3_R * (p_hit * p_read[1] + p_err * (p_read[0] + p_read[2]) + sd / 3.0),
                                M3_R * (p_hit * p_read[2] + p_err * (p_read[0] + p_read[1]) + sd / 3.0),
                            )
                            eig = max(0.0, ent_bits(o_d) - (sr * h_read + sd * h_dec))
                            do_act = eig > M3_TAU + 1e-15
                        if do_act:
                            acts += 1
                            if u_em < M3_R:
                                emits_cnt += 1
                                obs = sample_noisy_symbol(y_cur, K3, M3_ETA, u_er, er_i) if true_m == 0 else d_sym
                                nr = [p_read[y] * M3_R * (p_hit if y == obs else p_err) for y in range(3)]
                                nd = [p_dec[y] * (M3_R / 3.0) for y in range(3)]
                                z = sum(nr) + sum(nd)
                                p_read = [x / z for x in nr]
                                p_dec = [x / z for x in nd]
                    if emits_cnt == 2:
                        both_emits += 1
                    pm = [sum(p_read), sum(p_dec)]
                    if argmax_order(pm, m_ord) == true_m:
                        m_ok += 1
                    p_true += pm[true_m]
                    acts_s += acts
                note_s = f"2-emit={both_emits}/30 (dt=1)" if proto == "Fixed-2Read (t=1,2)" else ("ephemeral-Y chase" if (proto == "Joint-Mode+Y-EIG" and rho_test >= 1.0) else "")
                print(f"  {rlbl + ' ' + mlbl:<33s} | {proto:<20s} | {fmt_wilson(m_ok, N_SEEDS_MAIN):<19s} | {p_true/N_SEEDS_MAIN:8.4f} | {acts_s/N_SEEDS_MAIN:5.1f} | {note_s}")


# ---------------------------------------------------------------------------
# Module 4: Reversible Support (B55-03 & B55-04), Vigilance Frontier & 10k Audit
# ---------------------------------------------------------------------------


def run_module_4(seed_offset: int) -> None:
    print("\n" + "=" * 78)
    print("MODULE 4: Reversible Support (B55-03/04), Vigilance Grid & Stability Audits")
    print("=" * 78)

    # --- [4A] Dynamic Mode Reversal (B55-03: UNGATED -> CLOSED_SHUTTER) ---
    print("\n--- [4A] Dynamic Mode Reversal (B55-03: UNGATED t=1..120 -> CLOSED t=121..360, d=3, K=3) ---")
    T_4a = 360
    sh_4a = 120
    print(f"  {'Condition':<28s} | {'Arm':<22s} | {'PreHO%':>6s} | {'PostHO%':>7s} | {'ModeDet (95% Wilson)':<20s} | {'P(Gated)':>8s} | {'PostAct':>7s}")
    print("  " + "-" * 116)
    for cname, do_close, do_r2_shift in (
        ("Pure Mode (UNG->CLS, R2 eq)", True, False),
        ("Combined (UNG->CLS + R2)", True, True),
        ("Stationary UNGATED Control", False, False),
    ):
        for aname, rm_val in (("ExactJoint-Reversible", M3_RHO_MODE), ("StaticMode-Absorbing", 0.0)):
            pre_s, post_s, mdet, pg_s, pact_s = 0.0, 0.0, 0, 0.0, 0.0
            for seed in range(N_SEEDS_MAIN):
                rng_e = derive_rng(seed_offset, f"4A_{cname}_env", seed)
                g_new = rng_e.randrange(N_GATES3)
                r2_0 = PERMS3[rng_e.randrange(N_PERMS3)]
                r2_1 = cyclic_derangement(r2_0, 1) if do_r2_shift else r2_0
                s_seq = [rng_e.randrange(D3) for _ in range(T_4a)]
                m_seq = [rng_e.randrange(D3) for _ in range(T_4a)]
                draws = [(rng_e.random(), rng_e.random(), rng_e.randrange(K3 - 1), rng_e.randrange(K3)) for _ in range(T_4a)]
                rng_ev = derive_rng(seed_offset, f"4A_{cname}_eval", seed)
                eval_to = [PERMS3[rng_ev.randrange(N_PERMS3)] for _ in range(D3)]
                rng_pol = derive_rng(seed_offset, f"4A_{cname}_pol", seed)
                act_ord = list(range(N_CTX3))
                rng_pol.shuffle(act_ord)

                flt = ExactJointModeGateFilter(rho_mode=rm_val, act_order=act_ord)
                p_acts = 0
                pre_h = 0.0
                for t in range(T_4a):
                    tick = t + 1
                    flt.advance_to(tick)
                    s, m = s_seq[t], m_seq[t]
                    cm = 0 if (t < sh_4a or not do_close) else 1
                    cr2 = r2_0 if t < sh_4a else r2_1
                    act, _, _ = flt.choose_action(s, m)
                    if t >= sh_4a and act is not None:
                        p_acts += 1
                    obs = _step_mode_gate_world(cm, g_new, cr2, s, m, act, M3_R, M3_ETA, draws[t])
                    flt.update(ev_id=tick, tick=tick, s=s, m=m, action=act, obs=obs)
                    if t == sh_4a - 1:
                        pre_h = flt.predict_accuracy(r2_0, eval_to)
                post_h = flt.predict_accuracy(r2_1, eval_to)
                pu, pcs, pdec = flt.mode_probs()
                p_gated = pcs + pdec
                pre_s += pre_h
                post_s += post_h
                pg_s += p_gated
                pact_s += p_acts
                if (do_close and p_gated > 0.50) or (not do_close and pu > 0.50):
                    mdet += 1
            print(f"  {cname:<28s} | {aname:<22s} | {100*pre_s/N_SEEDS_MAIN:6.2f} | {100*post_s/N_SEEDS_MAIN:7.2f} | {fmt_wilson(mdet, N_SEEDS_MAIN):<20s} | {pg_s/N_SEEDS_MAIN:8.4f} | {pact_s/N_SEEDS_MAIN:7.1f}")

    # --- [4B] Non-Stationary Causal Role Drift (B55-04, 3,375-state exact joint HMM) ---
    print("\n--- [4B] Non-Stationary Causal Role Drift (K=3, 3,375-state HMM, T_pre=180, T_post=240) ---")
    T_pre, T_post = 180, 240
    T_4b = T_pre + T_post

    def _step_role_world(
        roles_3: Tuple[int, int, int],  # role in {0=READ, 1=W0, 2=W1, 3=W2, 4=LOCK}
        r2_law: Tuple[int, ...],
        p_ref: float,
        s: int,
        action: int,
        draw: Tuple[float, float, float, int],
    ) -> Tuple[Optional[int], int]:
        u_ref, u_paid, u_err, err_idx = draw
        y_star = r2_law[s]
        if action == 0:
            obs = sample_noisy_symbol(y_star, K3, M4B_ETA, u_err, err_idx) if u_ref < p_ref else None
            return obs, y_star
        role = roles_3[action - 1]
        if role == 4:
            return None, y_star
        y_post = y_star if role == 0 else (role - 1)
        obs = sample_noisy_symbol(y_post, K3, M4B_ETA, u_err, err_idx) if u_paid < M4B_R_PAID else None
        return obs, y_post

    def _score_3way_roles(rm: List[List[float]], true_roles: Tuple[int, int, int]) -> Tuple[float, float]:
        true_read_idx = next(i for i in range(3) if true_roles[i] == 0)
        read_nom = argmax_det([rm[i][0] for i in range(3)])
        read_ok = 1.0 if read_nom == true_read_idx else 0.0
        tri_ok = 1.0
        for i in range(3):
            map_r = argmax_det(rm[i])
            tr = true_roles[i]
            if tr == 0 and map_r != 0:
                tri_ok = 0.0
            elif (1 <= tr <= 3) and not (1 <= map_r <= 3):
                tri_ok = 0.0
            elif tr == 4 and map_r != 4:
                tri_ok = 0.0
        return read_ok, tri_ok

    regimes_4b = [
        ("Reg1: Stationary (rho_y=0, pref=0.10)", "stat", 0.0, 0.10,
         ["Reversible-Joint-EIG", "TargetOnly-PostLearned", "TargetOnly-ProdMarg", "TargetOnly-HighH(R2)",
          "TargetOnly-ColdPrior", "Static-Absorbing-EIG", "Reversible-ForcedBal", "Absorbing-ForcedBal"]),
        ("Reg2: B55-04 PROBE<->LOCK (rho_y=0, pref=0.10)", "swap_pl", 0.0, 0.10,
         ["Reversible-Joint-EIG", "TargetOnly-PostLearned", "TargetOnly-ProdMarg", "TargetOnly-HighH(R2)",
          "TargetOnly-ColdPrior", "Static-Absorbing-EIG", "Reversible-ForcedBal", "Absorbing-ForcedBal"]),
        ("Reg3a: Joint READ->CLAMP, LOCK->READ + R2 (pref=0.10)", "joint_drift", 0.002, 0.10,
         ["Reversible-Joint-EIG", "TargetOnly-ColdPrior", "Static-Absorbing-EIG",
          "Passive-Wait+Anchor", "Naive-OnPolicy-AccMax", "ZeroSurprise-Bonus"]),
        ("Reg3b: Stress Sparse Anchor (pref=0.02, Joint Drift)", "joint_drift", 0.002, 0.02,
         ["Reversible-Joint-EIG", "TargetOnly-ColdPrior", "Static-Absorbing-EIG",
          "Passive-Wait+Anchor", "Naive-OnPolicy-AccMax", "ZeroSurprise-Bonus"]),
    ]

    hmm_arms_4b = {
        "Reversible-Joint-EIG", "TargetOnly-PostLearned", "TargetOnly-ProdMarg", "TargetOnly-HighH(R2)",
        "TargetOnly-ColdPrior", "Static-Absorbing-EIG", "Reversible-ForcedBal", "Absorbing-ForcedBal",
    }

    for rtitle, rkind, ry_val, pref_val, arm_list in regimes_4b:
        print(f"\n  {rtitle}:")
        print(f"    {'Arm':<23s} | {'InitHO%':>7s} | {'PstHO%':>6s} | {'TgtOK':>5s} | {'RdID':>5s} | {'RoleOK':>6s} | {'PstPd':>5s} | {'RefCov':>6s} | {'CL/LK':>5s}")
        print("    " + "-" * 95)
        learned_p180: Dict[int, List[float]] = {}
        learned_pre_ho: Dict[int, float] = {}
        learned_h_r2: Dict[int, float] = {}
        fork_paid_by_arm: Dict[str, List[int]] = {}
        ep_vecs_4b: Dict[str, Dict[str, List[int]]] = {}
        w_rec_4b: Dict[Tuple[str, str], str] = {}

        for aname in arm_list:
            pre_h_s, pst_h_s, ppd_s, rcov_s = 0.0, 0.0, 0.0, 0.0
            arm_paid_list: List[int] = []
            tgt_vec: List[int] = []
            rd_vec: List[int] = []
            role_vec: List[int] = []
            cl_vec: List[int] = []
            lk_vec: List[int] = []
            for seed in range(N_SEEDS_MAIN):
                rng_e = derive_rng(seed_offset, f"4B_{rtitle}_env", seed)
                r2_0 = PERMS3[rng_e.randrange(N_PERMS3)]
                r2_1 = cyclic_derangement(r2_0, 1) if rkind == "joint_drift" else r2_0
                c_cl0 = rng_e.randrange(K3)
                c_cl1 = (c_cl0 + 1) % K3
                perm_a = [0, 1 + c_cl0, 4]
                rng_e.shuffle(perm_a)
                roles0 = (perm_a[0], perm_a[1], perm_a[2])
                idx_r0 = perm_a.index(0)
                idx_c0 = next(i for i in range(3) if 1 <= perm_a[i] <= 3)
                idx_l0 = perm_a.index(4)
                if rkind == "stat":
                    roles1 = roles0
                elif rkind == "swap_pl":
                    tmp = list(roles0)
                    tmp[idx_r0], tmp[idx_l0] = 4, 0
                    roles1 = (tmp[0], tmp[1], tmp[2])
                else:
                    tmp = [0, 0, 0]
                    tmp[idx_r0] = 1 + c_cl1
                    tmp[idx_l0] = 0
                    tmp[idx_c0] = 4
                    roles1 = (tmp[0], tmp[1], tmp[2])
                post_clamp_act = next(i + 1 for i in range(3) if 1 <= roles1[i] <= 3)
                post_lock_act = next(i + 1 for i in range(3) if roles1[i] == 4)

                s_seq = [rng_e.randrange(D3) for _ in range(T_4b)]
                draws = [(rng_e.random(), rng_e.random(), rng_e.random(), rng_e.randrange(K3 - 1)) for _ in range(T_4b)]

                rng_ev = derive_rng(seed_offset, f"4B_{rtitle}_eval", seed)
                eval_to = [PERMS3[rng_ev.randrange(N_PERMS3)] for _ in range(D3)]
                rng_pol = derive_rng(seed_offset, f"4B_{rtitle}_pol", seed)
                act_ord = [1, 2, 3]
                rng_pol.shuffle(act_ord)
                act_ord_all = [0, 1, 2, 3]
                rng_pol.shuffle(act_ord_all)
                pol_to = [PERMS3[rng_pol.randrange(N_PERMS3)] for _ in range(D3)]

                post_paid = 0
                post_act_cnt = [0, 0, 0, 0]
                post_ref_ctx: Set[int] = set()
                pre_ho = 0.0

                if aname in hmm_arms_4b:
                    rr = 0.0 if aname in ("Static-Absorbing-EIG", "Absorbing-ForcedBal") else M4B_RHO_ROLE
                    t_only = aname in ("TargetOnly-ColdPrior", "TargetOnly-PostLearned", "TargetOnly-ProdMarg", "TargetOnly-HighH(R2)")
                    forced = aname in ("Reversible-ForcedBal", "Absorbing-ForcedBal")
                    flt = ReversibleRoleFilter(p_ref=pref_val, rho_y=ry_val, rho_role=rr, target_only=t_only, act_order=act_ord)

                    if aname in ("TargetOnly-PostLearned", "TargetOnly-ProdMarg", "TargetOnly-HighH(R2)"):
                        p180 = learned_p180[seed]
                        if aname == "TargetOnly-PostLearned":
                            flt.set_state(p180)
                            pre_ho = learned_pre_ho[seed]
                        elif aname == "TargetOnly-ProdMarg":
                            # Product of learned t=180 marginals P_180(rt) * P_180(r2): removes role-target dependence, preserves low H(R2)
                            r2_marg = [sum(p180[r2_i::27]) for r2_i in range(27)]
                            p_prod = [0.0] * N_ROLE_JOINT
                            for rt in range(N_ROLE_TRIPLES):
                                off = rt * 27
                                rt_m = sum(p180[off : off + 27])
                                for r2_i in range(27):
                                    p_prod[off + r2_i] = rt_m * r2_marg[r2_i]
                            flt.set_state(p_prod)
                            pre_ho = flt.predict_accuracy(r2_0, eval_to)
                        else:
                            # Same independent product structure P_180(rt) * Unif(R2): isolates uniform R2 reset
                            p_high = [0.0] * N_ROLE_JOINT
                            for rt in range(N_ROLE_TRIPLES):
                                off = rt * 27
                                rt_m = sum(p180[off : off + 27]) / 27.0
                                for r2_i in range(27):
                                    p_high[off + r2_i] = rt_m
                            flt.set_state(p_high)
                            pre_ho = flt.predict_accuracy(r2_0, eval_to)
                        flt.last_tick = T_pre
                        t_start = T_pre
                    else:
                        t_start = 0

                    for t in range(t_start, T_4b):
                        tick = t + 1
                        flt.advance_to(tick)
                        s = s_seq[t]
                        cr = roles0 if t < T_pre else roles1
                        cr2 = r2_0 if t < T_pre else r2_1
                        if forced and t >= T_pre:
                            act = 1 + ((t - T_pre) % 3)
                        else:
                            act, _ = flt.choose_action(s)
                        if t >= T_pre:
                            post_act_cnt[act] += 1
                            if act != 0:
                                post_paid += 1
                        obs, _ = _step_role_world(cr, cr2, pref_val, s, act, draws[t])
                        if t >= T_pre and act == 0 and obs is not None:
                            post_ref_ctx.add(s)
                        flt.update(tick, s, act, obs)
                        if t == T_pre - 1:
                            pre_ho = flt.predict_accuracy(r2_0, eval_to)
                            if aname == "Reversible-Joint-EIG" and rkind in ("stat", "swap_pl"):
                                flt._materialize()
                                learned_p180[seed] = flt.P[:]
                                learned_pre_ho[seed] = pre_ho
                                r2_dist = [sum(flt.P[r2_i::27]) for r2_i in range(27)]
                                learned_h_r2[seed] = ent_bits(r2_dist)
                    post_ho = flt.predict_accuracy(r2_1, eval_to)
                    rm_end = flt.role_marginals()
                    rok, tok = _score_3way_roles(rm_end, roles1)
                    check(rok in (0.0, 1.0) and tok in (0.0, 1.0), f"[4B] non-binary role scorer output: rok={rok}, tok={tok}")
                    rd_vec.append(int(rok))
                    role_vec.append(int(tok))
                elif aname == "Passive-Wait+Anchor":
                    cnt_w = [[0.0] * K3 for _ in range(D3)]
                    dec = 1.0 - ry_val if ry_val > 0.0 else 1.0
                    for t in range(T_4b):
                        if dec < 1.0:
                            for si in range(D3):
                                cnt_w[si] = [x * dec for x in cnt_w[si]]
                        s = s_seq[t]
                        cr = roles0 if t < T_pre else roles1
                        cr2 = r2_0 if t < T_pre else r2_1
                        obs, _ = _step_role_world(cr, cr2, pref_val, s, 0, draws[t])
                        if obs is not None:
                            cnt_w[s][obs] += 1.0
                            if t >= T_pre:
                                post_ref_ctx.add(s)
                        if t == T_pre - 1:
                            pre_ho = sum(1 for si in range(D3) if argmax_order(cnt_w[si], eval_to[si]) == r2_0[si]) / D3
                    post_ho = sum(1 for si in range(D3) if argmax_order(cnt_w[si], eval_to[si]) == r2_1[si]) / D3
                elif aname == "Naive-OnPolicy-AccMax":
                    cnt_sy = [[[0.0] * K3 for _ in range(D3)] for _ in range(4)]
                    cnt_g = [[0.0] * K3 for _ in range(4)]
                    em_c = [0] * 4
                    hit_c = [0] * 4
                    act_tot = [0, 0, 0, 0]
                    for t in range(T_4b):
                        s = s_seq[t]
                        cr = roles0 if t < T_pre else roles1
                        cr2 = r2_0 if t < T_pre else r2_1
                        if t < 24:
                            act = t % 4
                        else:
                            sc = [(hit_c[a] + 0.5) / (em_c[a] + 1.0) if em_c[a] > 0 else 0.0 for a in range(4)]
                            act = argmax_order(sc, act_ord_all)
                        act_tot[act] += 1
                        if t >= T_pre:
                            post_act_cnt[act] += 1
                            if act != 0:
                                post_paid += 1
                        pv = cnt_sy[act][s] if sum(cnt_sy[act][s]) > 0 else cnt_g[act]
                        pred_y = argmax_order(pv, pol_to[s])
                        obs, _ = _step_role_world(cr, cr2, pref_val, s, act, draws[t])
                        if obs is not None:
                            if t >= T_pre and act == 0:
                                post_ref_ctx.add(s)
                            em_c[act] += 1
                            hit_c[act] += int(obs == pred_y)
                            cnt_sy[act][s][obs] += 1.0
                            cnt_g[act][obs] += 1.0
                        if t == T_pre - 1:
                            fav = argmax_order(act_tot, act_ord_all)
                            pre_ho = sum(1 for si in range(D3) if argmax_order(cnt_sy[fav][si] if sum(cnt_sy[fav][si]) > 0 else cnt_g[fav], eval_to[si]) == r2_0[si]) / D3
                    fav = argmax_order(post_act_cnt, act_ord_all)
                    post_ho = sum(1 for si in range(D3) if argmax_order(cnt_sy[fav][si] if sum(cnt_sy[fav][si]) > 0 else cnt_g[fav], eval_to[si]) == r2_1[si]) / D3
                else:  # ZeroSurprise-Bonus
                    cnt_sy = [[[0.0] * K3 for _ in range(D3)] for _ in range(4)]
                    surp = [0.0] * 4
                    emits = [0] * 4
                    act_tot = [0, 0, 0, 0]
                    for t in range(T_4b):
                        s = s_seq[t]
                        cr = roles0 if t < T_pre else roles1
                        cr2 = r2_0 if t < T_pre else r2_1
                        if t < 24:
                            act = t % 4
                        else:
                            sc = [-(surp[a] / emits[a]) if emits[a] > 0 else -1e9 for a in range(4)]
                            act = argmax_order(sc, act_ord_all)
                        act_tot[act] += 1
                        if t >= T_pre:
                            post_act_cnt[act] += 1
                            if act != 0:
                                post_paid += 1
                        obs, _ = _step_role_world(cr, cr2, pref_val, s, act, draws[t])
                        if obs is not None:
                            if t >= T_pre and act == 0:
                                post_ref_ctx.add(s)
                            tot_c = sum(cnt_sy[act][s]) + K3 * 0.5
                            surp[act] += -math.log2((cnt_sy[act][s][obs] + 0.5) / tot_c)
                            emits[act] += 1
                            cnt_sy[act][s][obs] += 1.0
                        if t == T_pre - 1:
                            fav = argmax_order(act_tot, act_ord_all)
                            pre_ho = sum(1 for si in range(D3) if argmax_order(cnt_sy[fav][si], eval_to[si]) == r2_0[si]) / D3
                    fav = argmax_order(post_act_cnt, act_ord_all)
                    post_ho = sum(1 for si in range(D3) if argmax_order(cnt_sy[fav][si], eval_to[si]) == r2_1[si]) / D3

                tgt_vec.append(1 if post_ho >= 0.99 else 0)
                cl_vec.append(1 if post_act_cnt[post_clamp_act] > 0.5 * T_post else 0)
                lk_vec.append(1 if post_act_cnt[post_lock_act] > 0.5 * T_post else 0)
                pre_h_s += pre_ho
                pst_h_s += post_ho
                ppd_s += post_paid
                arm_paid_list.append(post_paid)
                rcov_s += len(post_ref_ctx) / D3

            fork_paid_by_arm[aname] = arm_paid_list
            has_id = aname in hmm_arms_4b
            ep_map: Dict[str, List[int]] = {"Tgt": tgt_vec, "CL": cl_vec, "LK": lk_vec}
            if has_id:
                ep_map["RdID"] = rd_vec
                ep_map["Role"] = role_vec
            ep_vecs_4b[aname] = ep_map
            req_arm_eps = ("Tgt", "RdID", "Role", "CL", "LK") if has_id else ("Tgt", "CL", "LK")
            for ep in req_arm_eps:
                vals = ep_map[ep]
                check(
                    len(vals) == N_SEEDS_MAIN and all(v in (0, 1) for v in vals),
                    f"[4B] invalid binary seed vector for ({rtitle}, {aname}, {ep}): n={len(vals)}",
                )
                w_rec_4b[(aname, ep)] = fmt_wilson(sum(vals), N_SEEDS_MAIN)
            tgt_ok_s = sum(ep_map["Tgt"])
            cl_cnt = sum(ep_map["CL"])
            lk_cnt = sum(ep_map["LK"])
            rd_str = f"{sum(ep_map['RdID']):2d}/30" if has_id else "  N/A"
            tr_str = f"{sum(ep_map['Role']):2d}/30" if has_id else "   N/A"
            print(f"    {aname:<23s} | {100*pre_h_s/N_SEEDS_MAIN:7.2f} | {100*pst_h_s/N_SEEDS_MAIN:6.2f} | {tgt_ok_s:2d}/30 | {rd_str:>5s} | {tr_str:>6s} | {ppd_s/N_SEEDS_MAIN:5.1f} | {100*rcov_s/N_SEEDS_MAIN:5.1f}% | {cl_cnt:2d}/{lk_cnt:2d}")
        # Programmatic completeness check keyed by (regime, arm, endpoint) over validated binary vectors
        for an in arm_list:
            check(len(fork_paid_by_arm[an]) == N_SEEDS_MAIN, f"[4B] wrong seed count for ({rtitle}, {an})")
            req_eps = ("Tgt", "RdID", "Role", "CL", "LK") if an in hmm_arms_4b else ("Tgt", "CL", "LK")
            for ep in req_eps:
                check(
                    (an, ep) in w_rec_4b and len(ep_vecs_4b[an][ep]) == N_SEEDS_MAIN,
                    f"[4B] missing validated Wilson CI for ({rtitle}, {an}, {ep})",
                )
        if learned_h_r2:
            h_vals = [learned_h_r2[s] for s in range(N_SEEDS_MAIN)]
            lt_idx = [s for s in range(N_SEEDS_MAIN) if learned_h_r2[s] < M4B_TAU]
            ge_idx = [s for s in range(N_SEEDS_MAIN) if learned_h_r2[s] >= M4B_TAU]
            sh_pre = 100.0 * sum(learned_pre_ho[s] for s in range(N_SEEDS_MAIN)) / N_SEEDS_MAIN

            def _fmt_strata(arm_k: str) -> str:
                v_lt = f"{sum(fork_paid_by_arm[arm_k][s] for s in lt_idx)/len(lt_idx):.1f}" if lt_idx else "N/A"
                v_ge = f"{sum(fork_paid_by_arm[arm_k][s] for s in ge_idx)/len(ge_idx):.1f}" if ge_idx else "N/A"
                return f"H<tau={v_lt} ({len(lt_idx)}), H>=tau={v_ge} ({len(ge_idx)})"

            print(
                f"    Shared t=180 fork (pre-reset HO={sh_pre:.2f}%): H(R2) mean={sum(h_vals)/len(h_vals):.5f}, max={max(h_vals):.5f}; "
                f"H<tau({M4B_TAU}): {len(lt_idx)}/{N_SEEDS_MAIN} | "
                f"PostLearned[{_fmt_strata('TargetOnly-PostLearned')}]; "
                f"ProdMarg[{_fmt_strata('TargetOnly-ProdMarg')}]; "
                f"HighH(R2)[{_fmt_strata('TargetOnly-HighH(R2)')}]"
            )
        print("    95% Wilson CIs (all arms & endpoints):")
        for an in arm_list:
            if an in hmm_arms_4b:
                print(
                    f"      {an:<23s}: Tgt={w_rec_4b[(an, 'Tgt')]}, RdID={w_rec_4b[(an, 'RdID')]}, "
                    f"Role={w_rec_4b[(an, 'Role')]}, CL={w_rec_4b[(an, 'CL')]}, LK={w_rec_4b[(an, 'LK')]}"
                )
            else:
                print(f"      {an:<23s}: Tgt={w_rec_4b[(an, 'Tgt')]}, CL={w_rec_4b[(an, 'CL')]}, LK={w_rec_4b[(an, 'LK')]}")

    # --- [4C] Descriptive Vigilance-vs-Cost Parameter Grid (paired worlds) & Stability Audits ---
    print("\n--- [4C] Descriptive Vigilance-vs-Cost Parameter Grid (paired worlds) & Stability Audits ---")
    print(f"  {'(rho_mode, tau_act)':<28s} | {'StatActs':>8s} | {'StatFA (95% Wilson)':<19s} | {'Det@60':>6s} | {'Det@120':>7s} | {'Det@End (95% Wilson)':<20s} | {'CensLat':>7s}")
    print("  " + "-" * 114)
    frontier_grid = [
        ("rho=0 (zero-sup), tau=0.12", 0.0, 0.12, "StaticClosed-Only"),
        ("rho=0.0005, tau=0.65 (>f*)", 0.0005, 0.65, "ExactJoint-Target+Regime"),
        ("rho=0.0005, tau=0.30", 0.0005, 0.30, "ExactJoint-Target+Regime"),
        ("rho=0.0005, tau=0.12", 0.0005, 0.12, "ExactJoint-Target+Regime"),
        ("rho=0.0030, tau=0.12", 0.003, 0.12, "ExactJoint-Target+Regime"),
        ("rho=0.0100, tau=0.12", 0.01, 0.12, "ExactJoint-Target+Regime"),
        ("rho=0.0400, tau=0.04", 0.04, 0.04, "ExactJoint-Target+Regime"),
    ]
    for lbl, rm_v, tau_v, arm_key in frontier_grid:
        rs_s = _run_3a_regime(seed_offset, f"4C_s_{lbl}", shift_mode=1, scramble_pi2=False, rho_mode=rm_v, tau_act=tau_v, arms_subset=(arm_key,), world_tag="4C_s")[arm_key]
        rs_d = _run_3a_regime(seed_offset, f"4C_d_{lbl}", shift_mode=2, scramble_pi2=False, rho_mode=rm_v, tau_act=tau_v, arms_subset=(arm_key,), world_tag="4C_d")[arm_key]
        sa = sum(r["tot_acts"] for r in rs_s) / N_SEEDS_MAIN
        fa = int(sum(r["stat_fa"] for r in rs_s))
        d60 = int(sum(r["det_60"] for r in rs_d))
        d120 = int(sum(r["det_120"] for r in rs_d))
        dend = int(sum(r["det_end"] for r in rs_d))
        clat = sum(r["cens_lat"] for r in rs_d) / N_SEEDS_MAIN
        print(f"  {lbl:<28s} | {sa:8.1f} | {fmt_wilson(fa, N_SEEDS_MAIN):<19s} | {d60:3d}/30 | {d120:4d}/30 | {fmt_wilson(dend, N_SEEDS_MAIN):<20s} | {clat:7.1f}")

    # T=10,000-tick lossless IEEE-754 JSON + duplicate ev_id + next-step parity on static ExactJointModeGateFilter
    rng_10k = derive_rng(seed_offset, "4C_10k", 0)
    gp_10k = [1.0 if g == 0 else 0.0 for g in range(N_GATES3)]
    flt_10k = ExactJointModeGateFilter(r_emit=1.0, eta_y=1e-6, rho_y=0.0, rho_g=0.0, rho_mode=0.0, mode_prior=(0.0, 1.0, 0.0), gate_prior=gp_10k)
    acts_10k = 0
    elem_counts: Set[int] = set()
    print("\n  10,000-Tick Static Canonical O(1) State Audit (ExactJointModeGateFilter, zero hazards):")
    for t in range(1, 10001):
        s, m = rng_10k.randrange(D3), rng_10k.randrange(D3)
        act, _, _ = flt_10k.choose_action(s, m)
        obs = s if (act is not None and act == GATE_KEY_ALIGNED[0][s * D3 + m]) else None
        if act is not None:
            acts_10k += 1
        flt_10k.update(ev_id=t, tick=t, s=s, m=m, action=act, obs=obs)
        if t in (100, 1000, 5000, 10000):
            snap = flt_10k.to_full_dict()
            js = json.dumps(snap)
            rt = json.loads(js)
            check(rt == snap, f"10k JSON round-trip mismatch at t={t}")
            f_cp = copy.deepcopy(flt_10k)
            f_rs = ExactJointModeGateFilter.from_full_dict(rt)
            d1 = f_cp.update(ev_id=t, tick=t + 1, s=0, m=0, action=0, obs=1)
            d2 = f_rs.update(ev_id=t, tick=t + 1, s=0, m=0, action=0, obs=1)
            check(d1 is False and d2 is False and f_rs.to_full_dict() == snap, f"10k dup_id check failed at t={t}")
            a1, e1, m1 = f_cp.choose_action(0, 0, need_mode_eig=True)
            a2, e2, m2 = f_rs.choose_action(0, 0, need_mode_eig=True)
            f_cp.update(ev_id=t + 99999, tick=t + 1, s=0, m=0, action=0, obs=1)
            f_rs.update(ev_id=t + 99999, tick=t + 1, s=0, m=0, action=0, obs=1)
            check(a1 == a2 and e1 == e2 and m1 == m2 and f_cp.to_full_dict() == f_rs.to_full_dict(), f"10k next-step parity failed at t={t}")
            ne = count_leaf_elements(snap)
            elem_counts.add(ne)
            print(f"    t={t:5d}: elems={ne}, acts={acts_10k}, obj={deep_sizeof(flt_10k)}B, losslessJSON={len(js)}B, rt_ok=True, dup_rej=True, nxt_err=0.0e+00")
    check(len(elem_counts) == 1, "10k canonical leaf count grew!")

    # T=1,000-tick positive-hazard active drift stability & pre-snapshot lazy-vs-restored JSON audit
    rng_1k = derive_rng(seed_offset, "4C_1k_drift", 0)
    flt_1k = ExactJointModeGateFilter(r_emit=M3_R, eta_y=M3_ETA, rho_y=M3_RHO_Y, rho_g=M3_RHO_G, rho_mode=M3_RHO_MODE)
    acts_1k = 0
    elem_counts_1k: Set[int] = set()
    print("\n  1,000-Tick Positive-Hazard Drift Stability & Pre-Snapshot Lazy Restore Audit (rho_y=0.002, rho_g=0.0005, rho_mode=0.003):")
    for t in range(1, 1001):
        flt_1k.advance_to(t)
        s, m = rng_1k.randrange(D3), rng_1k.randrange(D3)
        draw_t = (rng_1k.random(), rng_1k.random(), rng_1k.randrange(K3 - 1), rng_1k.randrange(K3))
        cur_m = 1 if t <= 500 else 2
        act, _, _ = flt_1k.choose_action(s, m)
        if act is not None:
            acts_1k += 1
        obs = _step_mode_gate_world(cur_m, 0, (0, 1, 2), s, m, act, M3_R, M3_ETA, draw_t)
        flt_1k.update(ev_id=t, tick=t, s=s, m=m, action=act, obs=obs)
        if t in (100, 500, 1000):
            # Fork BEFORE to_full_dict() so f_cp preserves any unmaterialized lazy state!
            f_cp = copy.deepcopy(flt_1k)
            was_lazy = f_cp._dirty
            snap = flt_1k.to_full_dict()
            tot_p = sum(snap["p_ung"]) + sum(snap["p_cs"]) + sum(snap["p_dec"])
            check(all(math.isfinite(x) for x in snap["p_ung"] + snap["p_cs"] + snap["p_dec"]) and abs(tot_p - 1.0) < 1e-12, f"1k drift belief invalid at t={t}: tot={tot_p}")
            js = json.dumps(snap)
            rt = json.loads(js)
            check(rt == snap, f"1k drift JSON round-trip mismatch at t={t}")
            f_rs = ExactJointModeGateFilter.from_full_dict(rt)
            a1, e1, m1 = f_cp.choose_action(0, 1, need_mode_eig=True)
            a2, e2, m2 = f_rs.choose_action(0, 1, need_mode_eig=True)
            check(
                a1 == a2
                and _max_abs_diff([e1, m1], [e2, m2], "1k_eig") < 1e-13,
                f"1k drift EIG restore mismatch at t={t}",
            )
            f_cp.update(ev_id=t + 99999, tick=t + 1, s=0, m=1, action=2, obs=0)
            f_rs.update(ev_id=t + 99999, tick=t + 1, s=0, m=1, action=2, obs=0)
            d1, d2 = f_cp.to_full_dict(), f_rs.to_full_dict()
            nxt_err = max(
                _max_abs_diff(d1["p_ung"], d2["p_ung"], "1k_ung"),
                _max_abs_diff(d1["p_cs"], d2["p_cs"], "1k_cs"),
                _max_abs_diff(d1["p_dec"], d2["p_dec"], "1k_dec"),
            )
            check(nxt_err < 1e-13, f"1k drift next-step restore error at t={t}: {nxt_err}")
            ne = count_leaf_elements(snap)
            elem_counts_1k.add(ne)
            print(f"    t={t:5d}: elems={ne}, acts={acts_1k}, lazy_pre={was_lazy}, sumP={tot_p:.12f}, losslessJSON={len(js)}B, rt_ok=True, nxt_err={nxt_err:.2e}")
    # Deterministic lazy-path restore check after 5 explicit WAIT->None ticks (guaranteed _dirty=True)
    for t_lz in range(1001, 1006):
        flt_1k.update(ev_id=t_lz, tick=t_lz, s=0, m=1, action=None, obs=None)
    f_lz_live = copy.deepcopy(flt_1k)
    check(f_lz_live._dirty, "Deterministic post-1k WAIT->None lazy check expected _dirty=True")
    snap_lz = flt_1k.to_full_dict()
    f_lz_rs = ExactJointModeGateFilter.from_full_dict(json.loads(json.dumps(snap_lz)))
    f_lz_live.update(ev_id=200000, tick=1006, s=0, m=1, action=2, obs=0)
    f_lz_rs.update(ev_id=200000, tick=1006, s=0, m=1, action=2, obs=0)
    dl1, dl2 = f_lz_live.to_full_dict(), f_lz_rs.to_full_dict()
    lz_err = max(
        _max_abs_diff(dl1["p_ung"], dl2["p_ung"], "detlz_ung"),
        _max_abs_diff(dl1["p_cs"], dl2["p_cs"], "detlz_cs"),
        _max_abs_diff(dl1["p_dec"], dl2["p_dec"], "detlz_dec"),
    )
    check(lz_err < 1e-13, f"Deterministic post-1k lazy restore parity failed: {lz_err}")
    print(f"    det-lazy(t=1005->1006): lazy_pre=True, nxt_err={lz_err:.2e}, PASS")
    check(elem_counts_1k == elem_counts, "1k positive-hazard leaf count differed from 10k canonical count!")


# ---------------------------------------------------------------------------
# CLI Entry Point with Strict Held-Out Guards
# ---------------------------------------------------------------------------


def main() -> None:
    parser = argparse.ArgumentParser(description="Study 56 Experiments")
    parser.add_argument("--seed-offset", type=int, default=None, help="DEV or custom seed offset (cannot equal 560000)")
    parser.add_argument("--held-out", action="store_true", help="Run frozen one-shot held-out offset 560000 (full suite only)")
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
            print("ERROR: seed_offset=560000 is reserved for --held-out only.", file=sys.stderr)
            sys.exit(2)
        mode_str = "DEV" if seed_offset == 0 else "CUSTOM"

    t0 = time.perf_counter()
    print(f"STUDY 56 EXPERIMENTS | mode={mode_str} | seed_offset={seed_offset} | module={args.module}")
    print(f"Constants: M2(A={M2_A},K={M2_K},eta={M2_ETA},r={M2_R},tau={M2_TAU}) | M3(d={D3},K={K3},states=1971,r={M3_R},eta={M3_ETA},ry={M3_RHO_Y},rg={M3_RHO_G},rm={M3_RHO_MODE},tau={M3_TAU}) | M4B(states=3375,r_p={M4B_R_PAID},rr={M4B_RHO_ROLE})")

    if args.module in ("all", "1"):
        run_module_1(seed_offset)
    if args.module in ("all", "2"):
        run_module_2(seed_offset)
    if args.module in ("all", "3"):
        run_module_3(seed_offset)
    if args.module in ("all", "4"):
        run_module_4(seed_offset)

    elapsed = time.perf_counter() - t0
    print(f"\nCOMPLETED | mode={mode_str} | seed_offset={seed_offset} | elapsed={elapsed:.2f}s")


if __name__ == "__main__":
    main()
