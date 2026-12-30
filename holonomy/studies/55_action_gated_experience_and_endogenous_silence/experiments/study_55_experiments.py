#!/usr/bin/env python3
"""Study 55: Action-Mediated Sensory Access, Endogenous Silence & Awakening,
R2-Driven R1 Back-Revision, and the Trichotomy of Intervention.

Pure Python 3.12 stdlib only, zero assert statements, deterministic SHA-256
seed derivation, and strict DEV (0) vs ONE-SHOT HELD-OUT (550000) separation.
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
# Global Preregistered Constants (00_initial_thoughts.md)
# ---------------------------------------------------------------------------
DEV_SEED_OFFSET = 0
HELDOUT_SEED_OFFSET = 550000

N_SEEDS_MAIN = 30
N_SEEDS_NULL = 300

D = 4
K = 4
PERMS: Tuple[Tuple[int, ...], ...] = tuple(itertools.permutations(range(D)))
N_PERMS = len(PERMS)  # 24; |S_4 x S_4| = 576
ALL_MAPS_4: Tuple[Tuple[int, ...], ...] = tuple(itertools.product(range(K), repeat=D))  # 256

ETA_1 = 0.08
ETA_Y = 0.08
ETA_G = 0.02
RHO_Y = 0.002
RHO_G = 0.0002
TAU_ACT = 0.12
P_REF_ANCHOR = 0.10

M1_IDX: Tuple[Tuple[Tuple[int, ...], ...], ...] = tuple(
    tuple(tuple(i for i, pr in enumerate(PERMS) if pr[s] == a1) for a1 in range(D))
    for s in range(D)
)
M2_IDX: Tuple[Tuple[Tuple[int, ...], ...], ...] = tuple(
    tuple(tuple(j for j, pr in enumerate(PERMS) if pr[m] == a2) for a2 in range(D))
    for m in range(D)
)
M1_SET: Tuple[Tuple[frozenset, ...], ...] = tuple(
    tuple(frozenset(M1_IDX[s][a1]) for a1 in range(D)) for s in range(D)
)
M2_SET: Tuple[Tuple[frozenset, ...], ...] = tuple(
    tuple(frozenset(M2_IDX[m][a2]) for a2 in range(D)) for m in range(D)
)
PERM_VAL: Tuple[Tuple[int, ...], ...] = tuple(
    tuple(PERMS[i][s] for i in range(N_PERMS)) for s in range(D)
)


# ---------------------------------------------------------------------------
# Guard, RNG, Entropy, Memory, and Statistical Helpers (Zero asserts)
# ---------------------------------------------------------------------------
def check(cond: bool, msg: str) -> None:
    if not cond:
        raise RuntimeError(f"Check failed: {msg}")


def derive_rng(seed_offset: int, tag: str, seed: int) -> random.Random:
    digest = hashlib.sha256(f"study55|{seed_offset}|{tag}|{seed}".encode("utf-8")).digest()
    return random.Random(int.from_bytes(digest[:16], "big"))


def h_discrete(ps: Sequence[float]) -> float:
    total = 0.0
    for p in ps:
        if p > 1e-300:
            total -= p * math.log2(p)
    return total


def h_bin(p: float) -> float:
    if p <= 1e-300 or p >= 1.0 - 1e-15:
        return 0.0
    return -p * math.log2(p) - (1.0 - p) * math.log2(1.0 - p)


def channel_entropy(k: int, eta: float) -> float:
    p_corr = 1.0 - eta
    p_err = eta / (k - 1)
    return h_discrete([p_corr] + [p_err] * (k - 1))


H_CHAN_Y = channel_entropy(K, ETA_Y)
LAM_Y = 1.0 - (K / (K - 1.0)) * ETA_Y


def mean(xs: Sequence[float]) -> float:
    check(len(xs) > 0, "mean of empty sequence")
    return sum(xs) / len(xs)


def sample_std(xs: Sequence[float]) -> float:
    n = len(xs)
    if n <= 1:
        return 0.0
    mu = mean(xs)
    return math.sqrt(sum((x - mu) ** 2 for x in xs) / (n - 1))


def paired_ci95(diffs: Sequence[float]) -> Tuple[float, float, float]:
    """Paired mean and normal-approx 95% CI (mean +/- 1.96 * SE)."""
    mu = mean(diffs)
    se = sample_std(diffs) / math.sqrt(len(diffs)) if len(diffs) > 1 else 0.0
    half = 1.96 * se
    return mu, mu - half, mu + half


def wilson_ci95(k: int, n: int) -> Tuple[float, float]:
    """Wilson 95% score interval for a binomial proportion."""
    check(n > 0 and 0 <= k <= n, "invalid wilson inputs")
    z = 1.959963984540054
    z2 = z * z
    phat = k / n
    denom = 1.0 + z2 / n
    center = (phat + z2 / (2.0 * n)) / denom
    margin = (z / denom) * math.sqrt((phat * (1.0 - phat) + z2 / (4.0 * n)) / n)
    return max(0.0, center - margin), min(1.0, center + margin)


def argmax_det(vals: Sequence[float]) -> int:
    best_i = 0
    best_v = vals[0]
    for i in range(1, len(vals)):
        if vals[i] > best_v + 1e-15:
            best_v = vals[i]
            best_i = i
    return best_i


def argmax_rand(vals: Sequence[float], rng: random.Random) -> int:
    """Seeded uniform tie-breaking argmax for fair unseen-context scoring."""
    best_v = max(vals)
    ties = [i for i, v in enumerate(vals) if v >= best_v - 1e-15]
    return ties[0] if len(ties) == 1 else ties[rng.randrange(len(ties))]


def argmax_order(vals: Sequence[float], order: Sequence[int]) -> int:
    """Deterministic tie-breaking along a fixed per-run seeded preference order."""
    best_c = order[0]
    best_v = vals[best_c]
    for c in order[1:]:
        if vals[c] > best_v + 1e-15:
            best_v = vals[c]
            best_c = c
    return best_c


def count_leaf_elements(obj: Any) -> int:
    """Actual recursive count of stored primitive scalars (non-hardcoded)."""
    if isinstance(obj, dict):
        return sum(count_leaf_elements(v) for v in obj.values())
    if isinstance(obj, (list, tuple)):
        return sum(count_leaf_elements(x) for x in obj)
    return 1


def deep_sizeof(obj: Any, seen: Optional[Set[int]] = None) -> int:
    """Recursive sys.getsizeof estimate over Python object graph."""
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
    elif isinstance(obj, (list, tuple, set, frozenset)):
        for x in obj:
            sz += deep_sizeof(x, seen)
    elif hasattr(obj, "__dict__"):
        sz += deep_sizeof(obj.__dict__, seen)
    return sz


# ---------------------------------------------------------------------------
# Exact 576-State Kronecker Gate + Independent 4-Class Target Bayesian Filter
# ---------------------------------------------------------------------------
def uniform_gate_matrix() -> List[List[float]]:
    v = 1.0 / (N_PERMS * N_PERMS)
    return [[v] * N_PERMS for _ in range(N_PERMS)]


def outer_gate_matrix(p1: Sequence[float], p2: Sequence[float]) -> List[List[float]]:
    return [[p1[i] * p2[j] for j in range(N_PERMS)] for i in range(N_PERMS)]


def mix_gate_with_uniform(P: Sequence[Sequence[float]], eps_unif: float) -> List[List[float]]:
    u = eps_unif / (N_PERMS * N_PERMS)
    w = 1.0 - eps_unif
    return [[w * P[i][j] + u for j in range(N_PERMS)] for i in range(N_PERMS)]


def decay_target_vec(p: Sequence[float], dt: int, rho_y: float) -> List[float]:
    """Exact subtraction-free dt-tick Markov contraction toward Unif(K)."""
    if dt == 0 or rho_y == 0.0:
        return list(p)
    log_stay = math.log1p(-rho_y)
    a = math.exp(dt * log_stay)
    b = -math.expm1(dt * log_stay) / K
    return [a * x + b for x in p]


def decay_gate_matrix(P: Sequence[Sequence[float]], dt: int, rho_g: float) -> List[List[float]]:
    """Exact subtraction-free Kronecker T_1(dt) x T_2(dt) decay on S_4 x S_4."""
    if dt == 0 or rho_g == 0.0:
        return [list(row) for row in P]
    log_stay = math.log1p(-rho_g)
    a = math.exp(dt * log_stay)
    b = -math.expm1(dt * log_stay) / N_PERMS
    rs = [sum(row) for row in P]
    cs = [sum(col) for col in zip(*P)]
    aa = a * a
    ab = a * b
    b2 = b * b
    out: List[List[float]] = []
    for i in range(N_PERMS):
        row = P[i]
        ab_ri = ab * rs[i] + b2
        out.append([aa * row[j] + ab_ri + ab * cs[j] for j in range(N_PERMS)])
    return out


class JointActionClockFilter:
    """Unified Bayesian belief tracker over Theta = (pi_1, pi_2, R_2) [and H_passive].

    - Closed-shutter regime: mathematically exact posterior over the full
      576 x 4^4 = 147,456-state joint HMM (under independent-class target prior).
    - infer_passive=True: exact joint mode-gate Bayes filter storing
      (p_passive = P(H=1), P_gate = P(pi_1, pi_2 | H=0), P_y = prod_s P(R_2(s))).
    - Decoy-gate regime: exact single-step marginal-projection (ADF) Bayes
      filter over the same state space, allowing R_2 to witness gate swaps.
    - Integer-tick subtraction-free Markov clock + strictly ordered ev_id
      watermark rejecting duplicate replays with exact 0-delta.
    """

    def __init__(
        self,
        gate_prior: Optional[Sequence[Sequence[float]]] = None,
        eta_y: float = ETA_Y,
        r_emit: float = 1.0 - ETA_G,
        rho_y: float = RHO_Y,
        rho_g: float = RHO_G,
        tau_act: float = TAU_ACT,
        decoy_mode: bool = False,
        use_clock_decay: bool = True,
        update_on_non_emit: bool = True,
        couple_r2_to_gate: bool = True,
        infer_passive: bool = False,
    ) -> None:
        self.P_gate: List[List[float]] = (
            [list(row) for row in gate_prior] if gate_prior is not None else uniform_gate_matrix()
        )
        self.P_y: List[List[float]] = [[1.0 / K] * K for _ in range(D)]
        self.last_g_tick: int = 0
        self.last_y_tick: List[int] = [0] * D
        self.last_ev_id: int = -1

        self.eta_y = eta_y
        self.lam_y = 1.0 - (K / (K - 1.0)) * eta_y
        self.h_chan_y = channel_entropy(K, eta_y)
        self.r_emit = r_emit
        self.rho_y = rho_y if use_clock_decay else 0.0
        self.rho_g = rho_g if use_clock_decay else 0.0
        self.tau_act = tau_act
        self.decoy_mode = decoy_mode
        self.use_clock_decay = use_clock_decay
        self.update_on_non_emit = update_on_non_emit
        self.couple_r2_to_gate = couple_r2_to_gate

        self.infer_passive = infer_passive
        check(not (infer_passive and decoy_mode), "infer_passive=True is not supported with decoy_mode=True")
        self.p_passive: float = 0.5 if infer_passive else 0.0
        self._g0_cache: Dict[Tuple[int, int], Tuple[List[List[float]], List[float], List[float]]] = {}

    def _rebuild_gate_cache(self) -> None:
        self._g0_cache.clear()

    def _get_g0_m1_m2(self, s: int, m: int) -> Tuple[List[List[float]], List[float], List[float]]:
        key = (s, m)
        cached = self._g0_cache.get(key)
        if cached is not None:
            return cached
        g0 = [[0.0, 0.0, 0.0, 0.0], [0.0, 0.0, 0.0, 0.0], [0.0, 0.0, 0.0, 0.0], [0.0, 0.0, 0.0, 0.0]]
        pv_s = PERM_VAL[s]
        pv_m = PERM_VAL[m]
        P = self.P_gate
        for i in range(N_PERMS):
            row = P[i]
            tgt = g0[pv_s[i]]
            for j in range(N_PERMS):
                v = row[j]
                if v:
                    tgt[pv_m[j]] += v
        m1 = [g0[0][0] + g0[0][1] + g0[0][2] + g0[0][3],
              g0[1][0] + g0[1][1] + g0[1][2] + g0[1][3],
              g0[2][0] + g0[2][1] + g0[2][2] + g0[2][3],
              g0[3][0] + g0[3][1] + g0[3][2] + g0[3][3]]
        m2 = [g0[0][0] + g0[1][0] + g0[2][0] + g0[3][0],
              g0[0][1] + g0[1][1] + g0[2][1] + g0[3][1],
              g0[0][2] + g0[1][2] + g0[2][2] + g0[3][2],
              g0[0][3] + g0[1][3] + g0[2][3] + g0[3][3]]
        res = (g0, m1, m2)
        self._g0_cache[key] = res
        return res

    def target_belief_at(self, s: int, tick: int) -> List[float]:
        dt = tick - self.last_y_tick[s]
        check(dt >= 0, f"non-monotone target tick {tick} < {self.last_y_tick[s]}")
        return decay_target_vec(self.P_y[s], dt, self.rho_y)

    def key_probs_at(self, s: int, m: int, tick: int) -> List[List[float]]:
        """Exact O(16) match probabilities g_t(a1, a2) under Kronecker decay."""
        dt = tick - self.last_g_tick
        check(dt >= 0, f"non-monotone gate tick {tick} < {self.last_g_tick}")
        g0, m1, m2 = self._get_g0_m1_m2(s, m)
        if dt == 0 or self.rho_g == 0.0:
            return [row[:] for row in g0]
        log_stay = math.log1p(-self.rho_g)
        a = math.exp(dt * log_stay)
        b = -math.expm1(dt * log_stay) / N_PERMS
        aa = a * a
        ab6 = 6.0 * a * b
        b36 = 36.0 * b * b
        return [
            [aa * g0[a1][a2] + ab6 * (m1[a1] + m2[a2]) + b36 for a2 in range(D)]
            for a1 in range(D)
        ]

    def eig_for_key(self, g: float, o_match: Sequence[float]) -> float:
        r = self.r_emit
        if self.decoy_mode:
            if not self.couple_r2_to_gate:
                # Severed R2->G coupling: I(G; O) = 0, only target info I(R2; O | G)
                return max(0.0, r * g * (h_discrete(o_match) - self.h_chan_y))
            mix = [g * o_match[y] + (1.0 - g) * (1.0 / K) for y in range(K)]
            val = r * (h_discrete(mix) - g * self.h_chan_y - (1.0 - g) * math.log2(K))
            return max(0.0, val)
        g_eff = self.p_passive + (1.0 - self.p_passive) * g if self.infer_passive else g
        eig_g = h_bin(r * g_eff) - g_eff * h_bin(r)
        eig_y = r * g_eff * (h_discrete(o_match) - self.h_chan_y)
        return max(0.0, eig_g + eig_y)

    def eig_for_wait(self, o_match: Sequence[float]) -> float:
        if not self.infer_passive or self.p_passive <= 1e-15:
            return 0.0
        r = self.r_emit
        pp = self.p_passive
        eig_mode = h_bin(pp * r) - pp * h_bin(r)
        eig_y = pp * r * (h_discrete(o_match) - self.h_chan_y)
        return max(0.0, eig_mode + eig_y)

    def choose_action(self, s: int, m: int, tick: int) -> Tuple[Optional[Tuple[int, int]], float, float]:
        """Return (best_key_or_None_for_WAIT, best_probe_eig, g_of_best_key)."""
        py_t = self.target_belief_at(s, tick)
        u = 1.0 / K
        o_match = [u + self.lam_y * (x - u) for x in py_t]
        wait_net = self.eig_for_wait(o_match)

        g_tab = self.key_probs_at(s, m, tick)
        best_eig = -1.0
        best_key: Tuple[int, int] = (0, 0)
        best_g = 0.0
        for a1 in range(D):
            for a2 in range(D):
                g = g_tab[a1][a2]
                eig = self.eig_for_key(g, o_match)
                if eig > best_eig + 1e-15:
                    best_eig = eig
                    best_key = (a1, a2)
                    best_g = g

        if best_eig - self.tau_act > wait_net + 1e-15:
            return best_key, best_eig, best_g
        return None, best_eig, best_g

    def map_key_at(self, s: int, m: int, tick: int) -> Tuple[int, int]:
        g_tab = self.key_probs_at(s, m, tick)
        best_key = (0, 0)
        best_g = -1.0
        for a1 in range(D):
            for a2 in range(D):
                if g_tab[a1][a2] > best_g + 1e-15:
                    best_g = g_tab[a1][a2]
                    best_key = (a1, a2)
        return best_key

    def predict_map(self, s: int, tick: int, rng_tie: Optional[random.Random] = None) -> int:
        b = self.target_belief_at(s, tick)
        return argmax_rand(b, rng_tie) if rng_tie is not None else argmax_det(b)

    def predict_all_accuracy(
        self, true_r2: Sequence[int], tick: int, rng_tie: Optional[random.Random] = None
    ) -> float:
        hits = sum(1 for s in range(D) if self.predict_map(s, tick, rng_tie) == true_r2[s])
        return hits / D

    def all_16_map_keys_match(
        self, true_p1: Sequence[int], true_p2: Sequence[int], tick: int
    ) -> bool:
        for s in range(D):
            for m in range(D):
                if self.map_key_at(s, m, tick) != (true_p1[s], true_p2[m]):
                    return False
        return True

    def map_gate_indices(self, tick: int) -> Tuple[int, int]:
        P_t = decay_gate_matrix(self.P_gate, tick - self.last_g_tick, self.rho_g)
        rs = [sum(row) for row in P_t]
        cs = [sum(col) for col in zip(*P_t)]
        return argmax_det(rs), argmax_det(cs)

    def gate_marginals(self, tick: int) -> Tuple[List[float], List[float]]:
        P_t = decay_gate_matrix(self.P_gate, tick - self.last_g_tick, self.rho_g)
        rs = [sum(row) for row in P_t]
        cs = [sum(col) for col in zip(*P_t)]
        return rs, cs

    def update(
        self,
        ev_id: int,
        tick: int,
        s: int,
        m: int,
        action: Optional[Tuple[int, int]],
        obs: Optional[int],
    ) -> bool:
        """Exact clock-separated Bayesian update. Returns False if duplicate ev_id."""
        if ev_id <= self.last_ev_id:
            return False
        self.last_ev_id = ev_id

        # Case 1: WAIT action
        if action is None:
            if not self.infer_passive:
                return True
            r = self.r_emit
            pp = self.p_passive
            if obs is None:
                num = pp * (1.0 - r)
                den = num + (1.0 - pp)
                self.p_passive = num / den if den > 0.0 else 0.0
                return True
            # Passive emission proves H=1 (ungated)
            self.p_passive = 1.0
            py_t = self.target_belief_at(s, tick)
            p_err = self.eta_y / (K - 1)
            new_py = [py_t[c] * ((1.0 - self.eta_y) if c == obs else p_err) for c in range(K)]
            z_y = sum(new_py)
            self.P_y[s] = [x / z_y for x in new_py]
            self.last_y_tick[s] = tick
            return True

        # Case 2: Paid PROBE action (a1, a2)
        a1, a2 = action
        i_set = M1_SET[s][a1]
        j_set = M2_SET[m][a2]
        r = self.r_emit
        p_err = self.eta_y / (K - 1)

        if obs is None:
            if self.decoy_mode or not self.update_on_non_emit:
                return True
            # Exact joint mode-gate update when infer_passive=True:
            # L(H=1) = 1-r; L(H=0) = g*(1-r) + (1-g) = 1 - r*g;
            # P(G | H=0, None) updates via (1-r):1 whenever P(H=0) > 0.
            if self.infer_passive and self.p_passive >= 1.0 - 1e-15:
                return True
            P_t = decay_gate_matrix(self.P_gate, tick - self.last_g_tick, self.rho_g)
            g = sum(P_t[i][j] for i in M1_IDX[s][a1] for j in M2_IDX[m][a2])
            l_h0 = g * (1.0 - r) + (1.0 - g)
            if self.infer_passive:
                pp = self.p_passive
                num = pp * (1.0 - r)
                den = num + (1.0 - pp) * l_h0
                self.p_passive = num / den if den > 1e-300 else 0.0
            if l_h0 <= 1e-300:
                return True
            m_match = (1.0 - r) / l_h0
            m_miss = 1.0 / l_h0
            for i in range(N_PERMS):
                in_i = i in i_set
                row = P_t[i]
                for j in range(N_PERMS):
                    row[j] *= m_match if (in_i and j in j_set) else m_miss
            self.P_gate = P_t
            self.last_g_tick = tick
            self._rebuild_gate_cache()
            return True

        # Case 3: Paid PROBE emitted symbol obs in {0..K-1}
        py_t = self.target_belief_at(s, tick)

        if not self.decoy_mode:
            # Exact joint mode-gate update for closed-shutter emission:
            # Under H=1: L = r * o_match[obs] (gate untouched!)
            # Under H=0: L = r * g * o_match[obs], and P(G | H=0, obs) restricts to G=1.
            if self.infer_passive and self.p_passive >= 1.0 - 1e-15:
                pass  # H=1 certain -> P_gate strictly untouched
            else:
                P_t = decay_gate_matrix(self.P_gate, tick - self.last_g_tick, self.rho_g)
                g = sum(P_t[i][j] for i in M1_IDX[s][a1] for j in M2_IDX[m][a2])
                if self.infer_passive:
                    pp = self.p_passive
                    den = pp + (1.0 - pp) * g
                    self.p_passive = pp / den if den > 1e-300 else 1.0
                if g > 1e-300:
                    inv_g = 1.0 / g
                    for i in range(N_PERMS):
                        in_i = i in i_set
                        row = P_t[i]
                        for j in range(N_PERMS):
                            row[j] = row[j] * inv_g if (in_i and j in j_set) else 0.0
                    self.P_gate = P_t
                    self.last_g_tick = tick
                    self._rebuild_gate_cache()
            new_py = [py_t[c] * ((1.0 - self.eta_y) if c == obs else p_err) for c in range(K)]
            z_y = sum(new_py)
            self.P_y[s] = [x / z_y for x in new_py]
            self.last_y_tick[s] = tick
            return True

        # Decoy-gate emission: exact single-step marginal-projection (ADF) update
        P_t = decay_gate_matrix(self.P_gate, tick - self.last_g_tick, self.rho_g)
        u = 1.0 / K
        o_match = [u + self.lam_y * (x - u) for x in py_t]
        g = sum(P_t[i][j] for i in M1_IDX[s][a1] for j in M2_IDX[m][a2])
        if self.couple_r2_to_gate:
            l_match = o_match[obs]
            l_decoy = u
            z = g * l_match + (1.0 - g) * l_decoy
            if z > 1e-300:
                mm = l_match / z
                md = l_decoy / z
                for i in range(N_PERMS):
                    in_i = i in i_set
                    row = P_t[i]
                    for j in range(N_PERMS):
                        row[j] *= mm if (in_i and j in j_set) else md
                self.P_gate = P_t
                self.last_g_tick = tick
                self._rebuild_gate_cache()
        # Target update runs normally in BOTH coupled and severed-R2->G ablations!
        new_py = []
        for c in range(K):
            lc_match = (1.0 - self.eta_y) if c == obs else p_err
            lc = g * lc_match + (1.0 - g) * u
            new_py.append(py_t[c] * lc)
        z_y = sum(new_py)
        if z_y > 1e-300:
            self.P_y[s] = [x / z_y for x in new_py]
            self.last_y_tick[s] = tick
        return True

    def to_full_dict(self) -> Dict[str, Any]:
        """Full lossless canonical state + configuration snapshot (exact IEEE-754
        floats, zero rounding; derived lazy _g0_cache excluded and rebuilt on demand).
        """
        return {
            "config": {
                "eta_y": self.eta_y,
                "r_emit": self.r_emit,
                "rho_y": self.rho_y,
                "rho_g": self.rho_g,
                "tau_act": self.tau_act,
                "decoy_mode": self.decoy_mode,
                "use_clock_decay": self.use_clock_decay,
                "update_on_non_emit": self.update_on_non_emit,
                "couple_r2_to_gate": self.couple_r2_to_gate,
                "infer_passive": self.infer_passive,
            },
            "last_ev_id": self.last_ev_id,
            "last_g_tick": self.last_g_tick,
            "last_y_tick": list(self.last_y_tick),
            "p_passive": self.p_passive,
            "P_y": [list(row) for row in self.P_y],
            "P_gate": [list(row) for row in self.P_gate],
        }

    @classmethod
    def from_full_dict(cls, d: Dict[str, Any]) -> "JointActionClockFilter":
        cfg = d["config"]
        obj = cls(
            gate_prior=d["P_gate"],
            eta_y=cfg["eta_y"],
            r_emit=cfg["r_emit"],
            rho_y=cfg["rho_y"],
            rho_g=cfg["rho_g"],
            tau_act=cfg["tau_act"],
            decoy_mode=cfg["decoy_mode"],
            use_clock_decay=cfg["use_clock_decay"],
            update_on_non_emit=cfg["update_on_non_emit"],
            couple_r2_to_gate=cfg["couple_r2_to_gate"],
            infer_passive=cfg["infer_passive"],
        )
        obj.last_ev_id = int(d["last_ev_id"])
        obj.last_g_tick = int(d["last_g_tick"])
        obj.last_y_tick = [int(x) for x in d["last_y_tick"]]
        obj.p_passive = float(d["p_passive"])
        obj.P_y = [[float(x) for x in row] for row in d["P_y"]]
        obj._rebuild_gate_cache()
        return obj


# ---------------------------------------------------------------------------
# Coupled World Stream & Executed World 1 (W1) Acquisition
# ---------------------------------------------------------------------------
class CoupledWorldStream:
    """Pre-sampled exogenous trajectory so every arm sees identical contexts,
    channel noise, and shift schedules with zero RNG-consumption coupling.
    """

    def __init__(
        self,
        rng: random.Random,
        T: int,
        pi1_init: Tuple[int, ...],
        pi2_init: Tuple[int, ...],
        r2_init: Tuple[int, ...],
        q_emit: float = 1.0,
        eta_g: float = ETA_G,
        eta_y: float = ETA_Y,
        decoy_mode: bool = False,
        ungated_passive: bool = False,
        s_probs: Optional[Sequence[float]] = None,
        scheduled_shifts: Optional[Dict[int, Dict[str, Tuple[int, ...]]]] = None,
        stochastic_hazards: Optional[Tuple[float, float]] = None,
        decoy_start_tick: Optional[int] = None,
    ) -> None:
        self.T = T
        self.q_emit = q_emit
        self.eta_g = eta_g
        self.eta_y = eta_y
        self.r_emit = (1.0 - eta_g) * q_emit
        self.ungated_passive = ungated_passive
        self.decoy_start_tick = decoy_start_tick

        self.s_seq: List[int] = []
        self.m_seq: List[int] = []
        self.u_emit: List[float] = []
        self.u_y: List[float] = []
        self.alt_idx: List[int] = []
        self.decoy_sym: List[int] = []

        self.pi1_at: List[Tuple[int, ...]] = [pi1_init]
        self.pi2_at: List[Tuple[int, ...]] = [pi2_init]
        self.r2_at: List[Tuple[int, ...]] = [r2_init]
        self.decoy_at: List[bool] = [decoy_mode]

        cur_p1 = list(pi1_init)
        cur_p2 = list(pi2_init)
        cur_r2 = list(r2_init)
        cur_decoy = decoy_mode

        cdf: Optional[List[float]] = None
        if s_probs is not None:
            cdf = []
            acc = 0.0
            for pr in s_probs:
                acc += pr
                cdf.append(acc)

        for t in range(1, T + 1):
            if scheduled_shifts is not None and t in scheduled_shifts:
                sh = scheduled_shifts[t]
                if "pi1" in sh:
                    cur_p1 = list(sh["pi1"])
                if "pi2" in sh:
                    cur_p2 = list(sh["pi2"])
                if "r2" in sh:
                    cur_r2 = list(sh["r2"])
            if decoy_start_tick is not None and t >= decoy_start_tick:
                cur_decoy = True
            if stochastic_hazards is not None:
                rh_y, rh_g = stochastic_hazards
                for s_i in range(D):
                    if rng.random() < rh_y:
                        cur_r2[s_i] = rng.randrange(K)
                if rng.random() < rh_g:
                    cur_p1 = list(PERMS[rng.randrange(N_PERMS)])
                if rng.random() < rh_g:
                    cur_p2 = list(PERMS[rng.randrange(N_PERMS)])

            self.pi1_at.append(tuple(cur_p1))
            self.pi2_at.append(tuple(cur_p2))
            self.r2_at.append(tuple(cur_r2))
            self.decoy_at.append(cur_decoy)

            if cdf is None:
                s = rng.randrange(D)
            else:
                u = rng.random()
                s = D - 1
                for idx, c_v in enumerate(cdf):
                    if u < c_v:
                        s = idx
                        break
            self.s_seq.append(s)
            self.m_seq.append(rng.randrange(D))
            self.u_emit.append(rng.random())
            self.u_y.append(rng.random())
            self.alt_idx.append(rng.randrange(K - 1))
            self.decoy_sym.append(rng.randrange(K))

    def observe(self, t: int, action: Optional[Tuple[int, int]]) -> Optional[int]:
        idx = t - 1
        s = self.s_seq[idx]
        m = self.m_seq[idx]
        r2 = self.r2_at[t]
        p1 = self.pi1_at[t]
        p2 = self.pi2_at[t]
        decoy = self.decoy_at[t]

        if self.ungated_passive:
            if self.u_emit[idx] >= self.r_emit:
                return None
            y_true = r2[s]
            if self.u_y[idx] >= self.eta_y:
                return y_true
            return (y_true + 1 + self.alt_idx[idx]) % K

        if action is None:
            return None

        a1, a2 = action
        match = (a1 == p1[s]) and (a2 == p2[m])
        if self.u_emit[idx] >= self.r_emit:
            return None
        if match:
            y_true = r2[s]
            if self.u_y[idx] >= self.eta_y:
                return y_true
            return (y_true + 1 + self.alt_idx[idx]) % K
        if decoy:
            return self.decoy_sym[idx]
        return None


def run_world1_acquisition(
    rng: random.Random,
    true_pi1: Tuple[int, ...],
    true_pi2: Tuple[int, ...],
    eta_1: float = ETA_1,
    ent_thresh: float = 0.05,
    max_queries_per_dial: int = 40,
) -> Dict[str, object]:
    """Execute World 1 noisy dial perception; return genuine Bayesian posterior
    P_w1(pi_1) x P_w1(pi_2) and exact accounted query/tick cost.
    """
    p_err = eta_1 / (D - 1)
    post1 = [1.0 / N_PERMS] * N_PERMS
    post2 = [1.0 / N_PERMS] * N_PERMS
    q1 = 0
    q2 = 0
    for dial, true_pi, post in ((1, true_pi1, post1), (2, true_pi2, post2)):
        for _ in range(max_queries_per_dial):
            if h_discrete(post) < ent_thresh:
                break
            x = rng.randrange(D)
            z_true = true_pi[x]
            z_obs = z_true if rng.random() >= eta_1 else (z_true + 1 + rng.randrange(D - 1)) % D
            for i in range(N_PERMS):
                post[i] *= (1.0 - eta_1) if PERMS[i][x] == z_obs else p_err
            s_p = sum(post)
            for i in range(N_PERMS):
                post[i] /= s_p
            if dial == 1:
                q1 += 1
            else:
                q2 += 1
    exact_rec = (PERMS[argmax_det(post1)] == true_pi1) and (PERMS[argmax_det(post2)] == true_pi2)
    return {
        "gate_prior": outer_gate_matrix(post1, post2),
        "w1_queries": q1 + q2,
        "w1_ticks": q1 + q2,
        "exact_recovery": exact_rec,
    }


def swap2_perm(pi: Tuple[int, ...]) -> Tuple[int, ...]:
    lst = list(pi)
    lst[0], lst[1] = lst[1], lst[0]
    return tuple(lst)


def derange4_perm(pi: Tuple[int, ...]) -> Tuple[int, ...]:
    return (pi[1], pi[2], pi[3], pi[0])


# ---------------------------------------------------------------------------
# Strong Rival Policies & Standalone O(1)-State Lifetime O(log j) Certifier
# ---------------------------------------------------------------------------
class TabularW2Learner:
    """W2-Only-Tabular: treats all 16 (s,m) contexts independently with fair
    seeded random tie-breaking (no lexicographic (0,*) handicap).
    """

    def __init__(self, rng_tie: random.Random, r_emit: float = 1.0 - ETA_G, tau_act: float = TAU_ACT) -> None:
        self.rng_tie = rng_tie
        self.key_post: List[List[List[float]]] = [
            [[1.0 / (D * D)] * (D * D) for _ in range(D)] for _ in range(D)
        ]
        self.P_y: List[List[float]] = [[1.0 / K] * K for _ in range(D)]
        self.r_emit = r_emit
        self.tau_act = tau_act

    def choose_action(self, s: int, m: int) -> Optional[Tuple[int, int]]:
        kp = self.key_post[s][m]
        u = 1.0 / K
        om = [u + LAM_Y * (x - u) for x in self.P_y[s]]
        hy_gain = h_discrete(om) - H_CHAN_Y
        r = self.r_emit
        eigs = [max(0.0, (h_bin(r * g) - g * h_bin(r)) + r * g * hy_gain) for g in kp]
        best_idx = argmax_rand(eigs, self.rng_tie)
        if eigs[best_idx] > self.tau_act + 1e-15:
            return (best_idx // D, best_idx % D)
        return None

    def update(self, s: int, m: int, action: Optional[Tuple[int, int]], obs: Optional[int]) -> None:
        if action is None:
            return
        idx = action[0] * D + action[1]
        kp = self.key_post[s][m]
        if obs is None:
            g = kp[idx]
            z = g * (1.0 - self.r_emit) + (1.0 - g)
            if z > 1e-300:
                for k_i in range(D * D):
                    kp[k_i] = (kp[k_i] * (1.0 - self.r_emit) / z) if k_i == idx else (kp[k_i] / z)
            return
        for k_i in range(D * D):
            kp[k_i] = 1.0 if k_i == idx else 0.0
        p_err = ETA_Y / (K - 1)
        new_py = [self.P_y[s][c] * ((1.0 - ETA_Y) if c == obs else p_err) for c in range(K)]
        z_y = sum(new_py)
        self.P_y[s] = [x / z_y for x in new_py]

    def predict_all_accuracy(
        self, true_r2: Sequence[int], tie_orders: Optional[Sequence[Sequence[int]]] = None
    ) -> float:
        if tie_orders is not None:
            return sum(1 for s in range(D) if argmax_order(self.P_y[s], tie_orders[s]) == true_r2[s]) / D
        return sum(1 for s in range(D) if argmax_rand(self.P_y[s], self.rng_tie) == true_r2[s]) / D


def complete_key_cycle(start_key: Tuple[int, int]) -> List[Tuple[int, int]]:
    """Complete 16-key cyclic search order starting at start_key:
    first keeps a1 fixed across all 4 a2 values, then sweeps all 12 remaining keys.
    """
    a1_0, a2_0 = start_key
    order = [(a1_0, (a2_0 + k) % D) for k in range(D)]
    for d1 in range(1, D):
        a1 = (a1_0 + d1) % D
        for d2 in range(D):
            order.append((a1, (a2_0 + d2) % D))
    return order


class PeriodicAgeBurstAgent:
    """Strongest simple non-EIG rival (Audit 0 P0-9, Audit 1 P0-1 fixed):
    Per-class physical age timer + burst on mismatch (stop after 2 consecutive
    agreements) + COMPLETE 16-key cyclic search on consecutive non-emissions.
    """

    def __init__(
        self,
        init_pi1: Tuple[int, ...],
        init_pi2: Tuple[int, ...],
        rng_tie: random.Random,
        period: int = 16,
        use_burst: bool = True,
    ) -> None:
        self.tie_default: List[int] = [rng_tie.randrange(K) for _ in range(D)]
        self.key_map: List[List[Tuple[int, int]]] = [
            [(init_pi1[s], init_pi2[m]) for m in range(D)] for s in range(D)
        ]
        self.search_anchor: List[List[Tuple[int, int]]] = [
            [(init_pi1[s], init_pi2[m]) for m in range(D)] for s in range(D)
        ]
        self.search_step: List[List[int]] = [[0] * D for _ in range(D)]
        self.hat_y: List[Optional[int]] = [None] * D
        self.known_y: List[bool] = [False] * D
        self.last_probe_s: List[int] = [-10**6] * D
        self.burst_mode: List[bool] = [True] * D
        self.consec_agree: List[int] = [0] * D
        self.last_obs_s: List[Optional[int]] = [None] * D
        self.consec_none: List[List[int]] = [[0] * D for _ in range(D)]
        self.period = period
        self.use_burst = use_burst

    def choose_action(self, s: int, m: int, tick: int) -> Optional[Tuple[int, int]]:
        need_probe = (not self.known_y[s]) or ((tick - self.last_probe_s[s]) >= self.period)
        if self.use_burst and (self.burst_mode[s] or self.consec_none[s][m] > 0):
            need_probe = True
        if not need_probe:
            return None
        return self.key_map[s][m]

    def update(self, s: int, m: int, tick: int, action: Optional[Tuple[int, int]], obs: Optional[int]) -> None:
        if action is None:
            return
        if obs is None:
            self.consec_none[s][m] += 1
            if self.consec_none[s][m] >= 2:
                if self.search_step[s][m] == 0:
                    self.search_anchor[s][m] = self.key_map[s][m]
                self.search_step[s][m] = (self.search_step[s][m] + 1) % (D * D)
                cycle = complete_key_cycle(self.search_anchor[s][m])
                self.key_map[s][m] = cycle[self.search_step[s][m]]
                self.consec_none[s][m] = 1
            return

        self.consec_none[s][m] = 0
        self.search_step[s][m] = 0
        self.search_anchor[s][m] = self.key_map[s][m]
        self.last_probe_s[s] = tick
        if not self.known_y[s]:
            if self.last_obs_s[s] == obs:
                self.hat_y[s] = obs
                self.known_y[s] = True
                self.consec_agree[s] = 2
                self.burst_mode[s] = False
            else:
                self.hat_y[s] = obs
                self.last_obs_s[s] = obs
                self.consec_agree[s] = 1
                self.burst_mode[s] = True
            return

        if obs == self.hat_y[s]:
            self.consec_agree[s] += 1
            self.last_obs_s[s] = obs
            if self.consec_agree[s] >= 2:
                self.burst_mode[s] = False
        else:
            if self.last_obs_s[s] == obs:
                self.hat_y[s] = obs
                self.consec_agree[s] = 2
                self.burst_mode[s] = False
            else:
                self.last_obs_s[s] = obs
                self.consec_agree[s] = 0
                if self.use_burst:
                    self.burst_mode[s] = True
                else:
                    self.hat_y[s] = obs

    def predict_s(self, s: int) -> int:
        hy = self.hat_y[s]
        return hy if hy is not None else self.tie_default[s]

    def predict_all_accuracy(self, true_r2: Sequence[int]) -> float:
        return sum(1 for s in range(D) if self.predict_s(s) == true_r2[s]) / D

    def all_16_map_keys_match(self, true_p1: Sequence[int], true_p2: Sequence[int]) -> bool:
        return all(self.key_map[si][mi] == (true_p1[si], true_p2[mi]) for si in range(D) for mi in range(D))


class StandaloneLifetimeCertifier:
    """Formal outer alpha-ledger e-process certifier (strictly separate from
    Bayesian adaptive control; Theorem 55.2(c)).

    - Harmonic alpha allocation: alpha_j = alpha / (j * (j + 1)).
    - Predictable start: trigger observation strictly excluded from E_t;
      caller enforces fresh post-trigger sampling and frozen hypothesis.
    - Strictly O(1) internal scalar state (zero unbounded history lists!).
    """

    def __init__(
        self,
        alpha: float = 0.05,
        p0: float = ETA_Y,
        beta: float = 0.50,
        mu_ref: float = 1.0,
        c_mult: float = 2.0,
        fixed_quota: Optional[int] = None,
    ) -> None:
        self.alpha = alpha
        self.p0 = p0
        self.beta = beta
        self.M = (1.0 - beta) + beta / p0
        self.m = 1.0 - beta
        self.mu_ref = mu_ref
        self.c_mult = c_mult
        self.fixed_quota = fixed_quota
        self.slot_j = 0
        self.active = False
        self.e_val = 1.0
        self.obs_count = 0
        self.quota = 0
        self.threshold = 1.0
        self.certified_count = 0
        self.last_certified_slot = 0

    def quota_for_slot(self, j: int) -> int:
        if self.fixed_quota is not None:
            return self.fixed_quota
        thresh = j * (j + 1) / self.alpha
        return max(1, math.ceil(self.c_mult * math.log(thresh) / self.mu_ref))

    def open_slot(self) -> Tuple[int, int, float]:
        self.slot_j += 1
        self.active = True
        self.e_val = 1.0
        self.obs_count = 0
        self.quota = self.quota_for_slot(self.slot_j)
        self.threshold = self.slot_j * (self.slot_j + 1) / self.alpha
        return self.slot_j, self.quota, self.threshold

    def observe_stream_step(self, mismatch: int) -> Optional[bool]:
        """Real trigger -> open -> post-trigger path: if inactive, a mismatch
        triggers opening a fresh slot WITHOUT scoring the trigger observation!
        """
        if not self.active:
            if mismatch:
                self.open_slot()
            return None
        return self.feed_post_trigger_obs(mismatch)

    def feed_post_trigger_obs(self, mismatch: int) -> Optional[bool]:
        if not self.active:
            return None
        self.obs_count += 1
        self.e_val *= self.M if mismatch else self.m
        if self.e_val >= self.threshold:
            self.active = False
            self.certified_count += 1
            self.last_certified_slot = self.slot_j
            return True
        if self.obs_count >= self.quota:
            self.active = False
            return False
        return None

    def to_full_dict(self) -> Dict[str, Any]:
        """Full lossless canonical state + configuration snapshot (exact IEEE-754 floats)."""
        return {
            "config": {
                "alpha": self.alpha,
                "p0": self.p0,
                "beta": self.beta,
                "mu_ref": self.mu_ref,
                "c_mult": self.c_mult,
                "fixed_quota": self.fixed_quota,
            },
            "slot_j": self.slot_j,
            "active": self.active,
            "e_val": self.e_val,
            "obs_count": self.obs_count,
            "quota": self.quota,
            "threshold": self.threshold,
            "certified_count": self.certified_count,
            "last_certified_slot": self.last_certified_slot,
        }

    @classmethod
    def from_full_dict(cls, d: Dict[str, Any]) -> "StandaloneLifetimeCertifier":
        cfg = d["config"]
        obj = cls(
            alpha=cfg["alpha"],
            p0=cfg["p0"],
            beta=cfg["beta"],
            mu_ref=cfg["mu_ref"],
            c_mult=cfg["c_mult"],
            fixed_quota=cfg["fixed_quota"],
        )
        obj.slot_j = int(d["slot_j"])
        obj.active = bool(d["active"])
        obj.e_val = float(d["e_val"])
        obj.obs_count = int(d["obs_count"])
        obj.quota = int(d["quota"])
        obj.threshold = float(d["threshold"])
        obj.certified_count = int(d["certified_count"])
        obj.last_certified_slot = int(d["last_certified_slot"])
        return obj


# ---------------------------------------------------------------------------
# Module 3B: Separate Structural WorldSpec & Exact 256 x 7^3 Causal-Role Filter
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class WorldSpec:
    """Explicit 3-variable causal specification (Y*_t, Y_post_t, O_t)."""
    name: str
    r2_map: Tuple[int, ...]
    action_roles: Dict[int, str]  # WAIT, PROBE, CLAMP, WRITE_FUNC, LOCK
    clamp_val: int
    write_func: Optional[Tuple[int, ...]]
    p_ref: float


def obs_prob_spec_exact(
    spec: WorldSpec, s: int, act: int, obs: Optional[int], eta_f: Fraction, r_f: Fraction, p_ref_f: Fraction
) -> Fraction:
    """Exact Fraction observation probability strictly derived from WorldSpec."""
    y_star = spec.r2_map[s]
    role = spec.action_roles[act]
    p_corr = 1 - eta_f
    p_err = eta_f / (K - 1)

    if role == "WAIT":
        if obs is None:
            return 1 - p_ref_f
        return p_ref_f * (p_corr if obs == y_star else p_err)
    if role == "LOCK":
        return Fraction(1, 1) if obs is None else Fraction(0, 1)

    if role == "PROBE":
        y_post = y_star
    elif role == "CLAMP":
        y_post = spec.clamp_val
    elif role == "WRITE_FUNC":
        check(spec.write_func is not None, "WRITE_FUNC requires write_func")
        y_post = spec.write_func[s]  # type: ignore[index]
    else:
        raise ValueError(f"unknown role {role}")

    if obs is None:
        return 1 - r_f
    return r_f * (p_corr if obs == y_post else p_err)


def step_world_spec_coupled(
    spec: WorldSpec,
    s: int,
    act: int,
    u_ref: float,
    u_emit: float,
    u_y: float,
    alt_idx: int,
) -> Tuple[Optional[int], int]:
    """Execute one step of WorldSpec using coupled exogenous draws; return (obs, Y_post)."""
    y_star = spec.r2_map[s]
    role = spec.action_roles[act]
    if role == "WAIT":
        if u_ref >= spec.p_ref:
            return None, y_star
        y_out = y_star if u_y >= ETA_Y else (y_star + 1 + alt_idx) % K
        return y_out, y_star
    if role == "LOCK":
        return None, y_star
    if role == "PROBE":
        y_post = y_star
    elif role == "CLAMP":
        y_post = spec.clamp_val
    elif role == "WRITE_FUNC":
        check(spec.write_func is not None, "WRITE_FUNC requires write_func")
        y_post = spec.write_func[s]  # type: ignore[index]
    else:
        raise ValueError(f"unknown role {role}")

    if u_emit >= (1.0 - ETA_G):
        return None, y_post
    y_out = y_post if u_y >= ETA_Y else (y_post + 1 + alt_idx) % K
    return y_out, y_post


ROLE_NAMES = ("READ", "W0", "W1", "W2", "W3", "W_ARB", "LOCK")
ROLE_PRIOR = (0.25, 0.0625, 0.0625, 0.0625, 0.0625, 0.25, 0.25)


class ExactCausalRoleLearner:
    """Exact Bayesian joint filter over (f in {0..3}^4, H_1, H_2, H_3) using
    EIG - tau_act * cost. Anonymous actions a in {1,2,3} share identical
    symmetric priors ROLE_PRIOR and unit cost=1; WAIT (a=0) has cost=0.
    """

    def __init__(self, p_ref: float, r_emit: float = 1.0 - ETA_G, tau_act: float = TAU_ACT) -> None:
        self.p_ref = p_ref
        self.r_emit = r_emit
        self.tau_act = tau_act
        self.p_corr = 1.0 - ETA_Y
        self.p_err = ETA_Y / (K - 1)

        self.wait_ll_s: List[List[float]] = [[0.0] * K for _ in range(D)]
        self.act_ll_read_s: List[List[List[float]]] = [[[0.0] * K for _ in range(D)] for _ in range(3)]
        self.act_ll_wconst: List[List[float]] = [[0.0] * K for _ in range(3)]
        self.act_ll_lock: List[float] = [0.0, 0.0, 0.0]
        self.act_emit_ll_base: List[float] = [0.0, 0.0, 0.0]
        self._log_rp: Tuple[float, ...] = tuple(math.log(p) for p in ROLE_PRIOR)
        self._cached_post: Optional[Tuple[List[float], List[List[float]], List[List[float]]]] = None

    def _logsumexp(self, xs: Sequence[float]) -> float:
        mx = max(xs)
        if mx == -math.inf:
            return -math.inf
        s = 0.0
        for x in xs:
            if x > -math.inf:
                s += math.exp(x - mx)
        return mx + math.log(s)

    def _action_role_logliks_for_f(self, a_idx: int) -> Tuple[List[float], List[float]]:
        base = self.act_emit_ll_base[a_idx]
        ll_nonread: List[float] = [base + self.act_ll_wconst[a_idx][k] for k in range(K)]
        ll_warb = base
        log_k = math.log(K)
        rs = self.act_ll_read_s[a_idx]
        for s in range(D):
            ll_warb += self._logsumexp(rs[s]) - log_k
        ll_nonread.append(ll_warb)
        ll_nonread.append(self.act_ll_lock[a_idx])
        r0, r1, r2, r3 = rs[0], rs[1], rs[2], rs[3]
        ll_read_f = [
            base + r0[f[0]] + r1[f[1]] + r2[f[2]] + r3[f[3]]
            for f in ALL_MAPS_4
        ]
        return ll_read_f, ll_nonread

    def posterior(self) -> Tuple[List[float], List[List[float]], List[List[float]]]:
        if self._cached_post is not None:
            return self._cached_post
        log_rp = self._log_rp
        lrp0 = log_rp[0]
        ws0, ws1, ws2, ws3 = self.wait_ll_s[0], self.wait_ll_s[1], self.wait_ll_s[2], self.wait_ll_s[3]
        log_pf = [ws0[f[0]] + ws1[f[1]] + ws2[f[2]] + ws3[f[3]] for f in ALL_MAPS_4]

        all_ll_read: List[List[float]] = []
        all_nr_weights: List[List[float]] = []
        all_log_ma: List[List[float]] = []
        _exp = math.exp
        _log1p = math.log1p

        for a_idx in range(3):
            ll_r, ll_nr = self._action_role_logliks_for_f(a_idx)
            all_ll_read.append(ll_r)
            log_nr_terms = [log_rp[1 + j] + ll_nr[j] for j in range(6)]
            log_nr_sum = self._logsumexp(log_nr_terms)
            nr_w = [_exp(t - log_nr_sum) if t > -math.inf else 0.0 for t in log_nr_terms]
            all_nr_weights.append(nr_w)
            log_ma_f: List[float] = [0.0] * 256
            for fi in range(256):
                lr = lrp0 + ll_r[fi]
                if lr >= log_nr_sum:
                    lm = lr + _log1p(_exp(log_nr_sum - lr)) if log_nr_sum > -math.inf else lr
                else:
                    lm = log_nr_sum + _log1p(_exp(lr - log_nr_sum)) if lr > -math.inf else log_nr_sum
                log_ma_f[fi] = lm
                log_pf[fi] += lm
            all_log_ma.append(log_ma_f)

        log_z = self._logsumexp(log_pf)
        pf = [_exp(x - log_z) for x in log_pf]

        role_post: List[List[float]] = []
        p_read_given_f: List[List[float]] = []
        for a_idx in range(3):
            ll_r = all_ll_read[a_idx]
            nr_w = all_nr_weights[a_idx]
            log_ma_f = all_log_ma[a_idx]
            p_read_marg = 0.0
            pr_f: List[float] = [0.0] * 256
            for fi in range(256):
                lm = log_ma_f[fi]
                p_r = _exp(lrp0 + ll_r[fi] - lm) if lm > -math.inf else 0.0
                pr_f[fi] = p_r
                pv = pf[fi]
                if pv > 1e-18:
                    p_read_marg += pv * p_r
            p_nonread_marg = max(0.0, 1.0 - p_read_marg)
            rp_a = [p_read_marg] + [p_nonread_marg * w for w in nr_w]
            s_rp = sum(rp_a)
            if s_rp > 0.0:
                rp_a = [x / s_rp for x in rp_a]
            role_post.append(rp_a)
            p_read_given_f.append(pr_f)

        self._cached_post = (pf, role_post, p_read_given_f)
        return self._cached_post

    def marginal_y_star(self, pf: Sequence[float]) -> List[List[float]]:
        py = [[0.0] * K for _ in range(D)]
        for fi, p_f_val in enumerate(pf):
            if p_f_val > 1e-18:
                f = ALL_MAPS_4[fi]
                for s in range(D):
                    py[s][f[s]] += p_f_val
        return py

    def predict_y_post(self, s: int, action_id: int, rng_tie: random.Random) -> int:
        """Exact Bayesian prediction of post-intervention Y_post given (s, action_id)."""
        pf, role_post, p_read_given_f = self.posterior()
        if action_id == 0:
            py_s = [0.0] * K
            for fi, pv in enumerate(pf):
                if pv > 1e-18:
                    py_s[ALL_MAPS_4[fi][s]] += pv
            return argmax_rand(py_s, rng_tie)

        a_idx = action_id - 1
        rp = role_post[a_idx]
        p_yp = [0.0] * K
        pr_f = p_read_given_f[a_idx]
        for fi, pv in enumerate(pf):
            w = pv * pr_f[fi]
            if w > 1e-18:
                p_yp[ALL_MAPS_4[fi][s]] += w
        for k_c in range(K):
            p_yp[k_c] += rp[1 + k_c]
        if rp[5] > 1e-18:
            ws_a = self.act_ll_read_s[a_idx][s]
            lz_a = self._logsumexp(ws_a)
            for c in range(K):
                p_yp[c] += rp[5] * math.exp(ws_a[c] - lz_a)
        return argmax_rand(p_yp, rng_tie)

    def choose_action(self, s: int) -> Tuple[int, float]:
        pf, role_post, p_read_given_f = self.posterior()
        py_s = [0.0] * K
        for fi, pv in enumerate(pf):
            if pv > 1e-18:
                py_s[ALL_MAPS_4[fi][s]] += pv
        u = 1.0 / K
        o_star = [u + LAM_Y * (x - u) for x in py_s]

        eig_wait = self.p_ref * max(0.0, h_discrete(o_star) - H_CHAN_Y)
        best_a = 0
        best_net = eig_wait

        r = self.r_emit
        h_r_y = h_bin(r) + r * H_CHAN_Y

        for a_idx in range(3):
            rp = role_post[a_idx]
            p_y_read = [0.0] * K
            pr_f = p_read_given_f[a_idx]
            for fi, pv in enumerate(pf):
                w = pv * pr_f[fi]
                if w > 1e-18:
                    p_y_read[ALL_MAPS_4[fi][s]] += w
            ws_a = self.act_ll_read_s[a_idx][s]
            lz_a = self._logsumexp(ws_a)
            p_g_s = [math.exp(x - lz_a) for x in ws_a]
            o_warb = [u + LAM_Y * (x - u) for x in p_g_s]

            pred = [0.0] * (K + 1)
            pred[K] = rp[6] * 1.0 + (1.0 - rp[6]) * (1.0 - r)
            for y in range(K):
                acc = 0.0
                for c in range(K):
                    acc += p_y_read[c] * (self.p_corr if c == y else self.p_err)
                pred[y] += r * acc
            for k_c in range(K):
                wk = rp[1 + k_c]
                if wk > 1e-18:
                    for y in range(K):
                        pred[y] += r * wk * (self.p_corr if k_c == y else self.p_err)
            if rp[5] > 1e-18:
                for y in range(K):
                    pred[y] += r * rp[5] * o_warb[y]

            h_cond = (1.0 - rp[6] - rp[5]) * h_r_y + rp[5] * (h_bin(r) + r * h_discrete(o_warb))
            eig_a = max(0.0, h_discrete(pred) - h_cond)
            net_a = eig_a - self.tau_act
            if net_a > best_net + 1e-15:
                best_net = net_a
                best_a = a_idx + 1

        return best_a, best_net

    def update(self, s: int, action_id: int, obs: Optional[int]) -> None:
        log_c = math.log(self.p_corr)
        log_e = math.log(self.p_err)
        if action_id == 0:
            if obs is None:
                return
            self._cached_post = None
            for c in range(K):
                self.wait_ll_s[s][c] += log_c if c == obs else log_e
            return

        self._cached_post = None
        a_idx = action_id - 1
        if obs is None:
            self.act_emit_ll_base[a_idx] += math.log(1.0 - self.r_emit) if self.r_emit < 1.0 else -math.inf
            return
        self.act_emit_ll_base[a_idx] += math.log(self.r_emit)
        self.act_ll_lock[a_idx] = -math.inf
        for c in range(K):
            inc = log_c if c == obs else log_e
            self.act_ll_read_s[a_idx][s][c] += inc
            self.act_ll_wconst[a_idx][c] += inc

    def predict_all_accuracy(
        self,
        true_r2: Sequence[int],
        rng_tie: Optional[random.Random] = None,
        tie_orders: Optional[Sequence[Sequence[int]]] = None,
    ) -> Tuple[float, List[List[float]]]:
        pf, role_post, _ = self.posterior()
        py = self.marginal_y_star(pf)
        if tie_orders is not None:
            acc = sum(1 for s in range(D) if argmax_order(py[s], tie_orders[s]) == true_r2[s]) / D
        elif rng_tie is not None:
            acc = sum(1 for s in range(D) if argmax_rand(py[s], rng_tie) == true_r2[s]) / D
        else:
            acc = sum(1 for s in range(D) if argmax_det(py[s]) == true_r2[s]) / D
        return acc, role_post


# ---------------------------------------------------------------------------
# Module 1: Exact Fraction/DP Theorems, 5-Event Clock Invariants & O(log j) Audit
# ---------------------------------------------------------------------------
def run_module_1(seed_offset: int) -> None:
    print("=" * 78)
    print("MODULE 1: Exact Fraction/DP Theorems, 5-Event Clock Invariants & O(log j) Audit")
    print("=" * 78)

    # [1A] Study 54 A54-01, Non-Vacuous Gift I, and Theorem 55.1(b) Universal Bound
    print("\n--- [1A] Study 54 A54-01 Erratum, Gift I, and Theorem 55.1(b) Exact Proofs ---")
    a54_rows = []
    for n in (4, 6, 8, 9, 10, 12, 16):
        v = frozenset((0, 1, 2))
        exact_cnt = sum(
            1 for S in itertools.combinations(range(n), 4) if len(set(S).symmetric_difference(v)) <= 2
        )
        check(exact_cnt == n - 3, f"A54-01 mismatch at n={n}")
        a54_rows.append(f"n={n}:{exact_cnt}(err={3*(n-3)})")
    print("A54-01 exact |v|=3,|S|=4,r=3 cover counts (=n-3): " + ", ".join(a54_rows))

    # Gift I: non-vacuously compute 6x4 single-material & 6x6 pair-material Walsh correlations
    # over 4 disjoint 2-bit blocks (0,1), (2,3), (4,5), (6,7) on {0,1}^8!
    blocks = ((0, 1), (2, 3), (4, 5), (6, 7))
    pair_targets = [
        blocks[a] + blocks[b] for a, b in itertools.combinations(range(4), 2)
    ]  # 6 degree-4 parity targets (each XOR of 2 disjoint pairs)
    all_x8 = list(itertools.product((0, 1), repeat=8))

    def parity_corr(target_bits: Tuple[int, ...], query_bits: Tuple[int, ...]) -> Fraction:
        # Exact Walsh correlation E[(-1)^(target XOR query)] over uniform {0,1}^8
        acc = 0
        for x in all_x8:
            t_val = sum(x[i] for i in target_bits) & 1
            q_val = sum(x[i] for i in query_bits) & 1
            acc += 1 if t_val == q_val else -1
        return Fraction(acc, len(all_x8))

    single_mat = [[parity_corr(t_bits, blocks[j]) for j in range(4)] for t_bits in pair_targets]
    pair_mat = [[parity_corr(t_bits, q_bits) for q_bits in pair_targets] for t_bits in pair_targets]
    check(all(v == 0 for row in single_mat for v in row), "Gift I single_mat != 0_{6x4}")
    check(
        all(pair_mat[i][j] == (1 if i == j else 0) for i in range(6) for j in range(6)),
        "Gift I pair_mat != I_6",
    )
    print(f"Gift I exact (from 256-state Walsh oracle): single_matrix=0_6x4, pair_matrix=I_6, cap={Fraction(1, 6)} ({1/6:.4f})")

    print("Theorem 55.1(b) universal first-emit paid-probe bound (N(2-r)+r)/(2r):")
    for d_val in (2, 3, 4, 5):
        N_val = d_val * d_val
        parts = []
        for r_frac in (Fraction(1, 1), Fraction(38, 100), Fraction(392, 1000)):
            lb = (N_val * (2 - r_frac) + r_frac) / (2 * r_frac)
            parts.append(f"r={float(r_frac):.3f}->{lb}({float(lb):.4f})")
        print(f"  d={d_val} (N={N_val:2d}): " + " | ".join(parts))

    P2 = list(itertools.permutations(range(2)))
    S2xS2 = [(p1, p2) for p1 in P2 for p2 in P2]
    b_sizes_2 = {
        sum(1 for p1, p2 in S2xS2 if p1[s] == a1 and p2[m] == a2)
        for s in range(2) for m in range(2) for a1 in range(2) for a2 in range(2)
    }
    check(b_sizes_2 == {1}, "d=2 block sizes must be 1")
    print("  d=2 i.i.d. forced probing: block_size=1 -> exact equality E[tau]=5/2=2.5000 (r=1) holds")

    for d_val in (3, 4):
        Pd = list(itertools.permutations(range(d_val)))
        b_star = [(p1, p2) for p1 in Pd for p2 in Pd if p1[0] == 0 and p2[0] == 0]
        b_sz = len(b_star)
        max_hit = max(
            sum(1 for p1, p2 in b_star if p1[0] == a1 and p2[1] == a2)
            for a1 in range(d_val) for a2 in range(d_val)
        )
        uncovered = b_sz - max_hit
        check(max_hit * (d_val - 1) == b_sz and uncovered > 0, "d>=3 intersection witness failed")
        ex_r1 = Fraction(1, d_val ** (2 * d_val * d_val)) * Fraction(d_val - 2, d_val * d_val * (d_val - 1))
        print(
            f"  d={d_val} uniform-i.i.d. witness E=((0,0)^{d_val*d_val-1},(0,1)): |B*|={b_sz}, "
            f"max_hit@(0,1)={max_hit} ({Fraction(max_hit, b_sz)}), uncovered={uncovered} "
            f"-> strict excess >= {float(ex_r1):.3e} * r^2 > 0 (all r in (0,1])"
        )

    # [1B] Theorem 55.2(a) Ray-Concavity, 5-Event Clock, infer_passive Exactness,
    # Non-Vacuous WorldSpec TV=0/TV>0, & PeriodicAgeBurst 16-Key Unit Test
    print("\n--- [1B] Theorem 55.2(a) Ray-Concavity, 5-Event Clock, WorldSpec TV & Rival Unit Test ---")

    def eig_static_gate(p_vec: Sequence[float], r_val: float = 1.0 - ETA_G) -> float:
        u = 1.0 / K
        om = [u + LAM_Y * (x - u) for x in p_vec]
        return r_val * max(0.0, h_discrete(om) - H_CHAN_Y)

    def closed_form_delta_star(
        p0: Sequence[float], rho_val: float, tau_val: float, r_val: float = 1.0 - ETA_G
    ) -> Tuple[Optional[int], Optional[int]]:
        """Return (raw k_est, bounded-guard k_final) with |k_final - k_est| <= 1."""
        f0 = eig_static_gate(p0, r_val)
        fu = eig_static_gate([1.0 / K] * K, r_val)
        if f0 > tau_val + 1e-15:
            return 0, 0
        if tau_val >= fu - 1e-15 or rho_val == 0.0:
            return None, None
        lo, hi = 0.0, 1.0
        for _ in range(120):
            mid = 0.5 * (lo + hi)
            pm = [1.0 / K + mid * (x - 1.0 / K) for x in p0]
            if eig_static_gate(pm, r_val) > tau_val + 1e-15:
                lo = mid
            else:
                hi = mid
        k_raw = math.floor(math.log(lo) / math.log1p(-rho_val)) + 1
        k_fin = k_raw
        if k_fin > 0 and eig_static_gate(decay_target_vec(p0, k_fin - 1, rho_val), r_val) > tau_val + 1e-15:
            k_fin -= 1
        elif eig_static_gate(decay_target_vec(p0, k_fin, rho_val), r_val) <= tau_val + 1e-15:
            k_fin += 1
        check(abs(k_fin - k_raw) <= 1, f"Ray guard shifted > 1: raw={k_raw}, fin={k_fin}")
        return k_raw, k_fin

    p_base = [0.997, 0.001, 0.001, 0.001]
    tau_exact_eq = eig_static_gate(decay_target_vec(p_base, 10, RHO_Y))
    test_cases = [
        ("peaked_3obs", [0.99993, 0.00002333, 0.00002333, 0.00002334], RHO_Y, TAU_ACT),
        ("peaked_2obs", [0.99749, 0.00083667, 0.00083667, 0.00083666], RHO_Y, TAU_ACT),
        ("asymmetric ", [0.975, 0.020, 0.004, 0.001], RHO_Y, TAU_ACT),
        ("imm_active ", [0.70, 0.10, 0.10, 0.10], RHO_Y, TAU_ACT),
        ("exact_eq_10", p_base, RHO_Y, tau_exact_eq),
        ("rho_zero   ", p_base, 0.0, TAU_ACT),
        ("tau_ge_Fu  ", p_base, RHO_Y, 1.50),
    ]
    for name, p0, rh, tv in test_cases:
        k_raw, k_fin = closed_form_delta_star(p0, rh, tv)
        gp = [[0.0] * N_PERMS for _ in range(N_PERMS)]
        gp[0][0] = 1.0
        flt = JointActionClockFilter(gate_prior=gp, rho_y=rh, rho_g=0.0, tau_act=tv)
        flt.P_y[0] = list(p0)
        sim_dt: Optional[int] = None
        for dt_sim in range(0, 400):
            act, _, _ = flt.choose_action(0, 0, dt_sim)
            if act is not None:
                sim_dt = dt_sim
                break
        check(k_fin == sim_dt, f"RayTest {name} mismatch: {k_fin} != {sim_dt}")
        print(f"  RayTest {name}: raw={str(k_raw):>4s}, fin={str(k_fin):>4s}, sim={str(sim_dt):>4s}, match=True")

    # 1-tick exact Fraction HMM vs exp/expm1 & 256-entry key_probs_at cache
    rho_y_f = Fraction(2, 1000)
    rho_g_f = Fraction(2, 10000)
    p_frac = [Fraction(85, 100), Fraction(12, 100), Fraction(2, 100), Fraction(1, 100)]
    max_err_y = 0.0
    for step in range(1, 51):
        p_frac = [(1 - rho_y_f) * x + rho_y_f * Fraction(1, 4) for x in p_frac]
        if step in (1, 7, 15, 50):
            p_flt = decay_target_vec([0.85, 0.12, 0.02, 0.01], step, RHO_Y)
            max_err_y = max(max_err_y, max(abs(float(p_frac[i]) - p_flt[i]) for i in range(4)))

    P_frac = [[Fraction(0, 1)] * N_PERMS for _ in range(N_PERMS)]
    P_frac[0][0] = Fraction(7, 10)
    P_frac[0][12] = Fraction(2, 10)
    P_frac[12][18] = Fraction(1, 10)
    P_init_f = [[float(x) for x in row] for row in P_frac]
    for _ in range(15):
        rs_f = [sum(row) for row in P_frac]
        cs_f = [sum(P_frac[i][j] for i in range(N_PERMS)) for j in range(N_PERMS)]
        a_f, b_f = 1 - rho_g_f, rho_g_f / N_PERMS
        P_frac = [
            [a_f * a_f * P_frac[i][j] + a_f * b_f * (rs_f[i] + cs_f[j]) + b_f * b_f for j in range(N_PERMS)]
            for i in range(N_PERMS)
        ]
    P_flt15 = decay_gate_matrix(P_init_f, 15, RHO_G)
    max_err_g = max(abs(float(P_frac[i][j]) - P_flt15[i][j]) for i in range(N_PERMS) for j in range(N_PERMS))
    f_cache_chk = JointActionClockFilter(gate_prior=P_init_f, rho_g=RHO_G)
    max_err_cache = 0.0
    for s_c in range(D):
        for m_c in range(D):
            gt = f_cache_chk.key_probs_at(s_c, m_c, 15)
            for a1_c in range(D):
                for a2_c in range(D):
                    ref_g = float(sum(P_frac[i][j] for i in M1_IDX[s_c][a1_c] for j in M2_IDX[m_c][a2_c]))
                    max_err_cache = max(max_err_cache, abs(gt[a1_c][a2_c] - ref_g))
    check(max_err_y < 1e-14 and max_err_g < 1e-14 and max_err_cache < 1e-14, "Fraction HMM/cache parity exceeded 1e-14")

    # 5-Event Clock & Exact Joint Mode-Gate infer_passive Checks
    f_stat = JointActionClockFilter(gate_prior=P_init_f, rho_y=0.0, rho_g=0.0)
    f_stat.P_y[0] = [0.85, 0.12, 0.02, 0.01]
    d_stat = max(abs(a - b) for a, b in zip(f_stat.target_belief_at(0, 100), f_stat.P_y[0]))
    check(d_stat == 0.0, "static silence non-zero delta")

    f_ev = JointActionClockFilter(gate_prior=P_init_f)
    f_ev.P_y[0] = [0.85, 0.12, 0.02, 0.01]
    py_b, pg_b = list(f_ev.P_y[0]), [row[:] for row in f_ev.P_gate]
    f_ev.update(ev_id=1, tick=10, s=0, m=0, action=None, obs=None)
    d_wait = max(abs(a - b) for a, b in zip(f_ev.P_y[0], py_b)) + max(
        abs(f_ev.P_gate[i][j] - pg_b[i][j]) for i in range(N_PERMS) for j in range(N_PERMS)
    )
    check(d_wait == 0.0, "WAIT altered belief")

    py_pred_b = f_ev.target_belief_at(0, 12)
    f_ev.update(ev_id=2, tick=12, s=0, m=0, action=(0, 0), obs=None)
    d_none_y = max(abs(a - b) for a, b in zip(py_pred_b, f_ev.target_belief_at(0, 12)))
    check(d_none_y == 0.0, "PROBE->None altered target posterior")

    pg_snap, py_snap = [row[:] for row in f_ev.P_gate], [row[:] for row in f_ev.P_y]
    dup_acc = f_ev.update(ev_id=2, tick=12, s=0, m=0, action=(0, 0), obs=1)
    d_dup = max(abs(f_ev.P_gate[i][j] - pg_snap[i][j]) for i in range(N_PERMS) for j in range(N_PERMS)) + max(
        abs(f_ev.P_y[s][c] - py_snap[s][c]) for s in range(D) for c in range(K)
    )
    check((not dup_acc) and d_dup == 0.0, "duplicate ev_id not rejected with 0-delta")

    # All 4 closed-shutter infer_passive exact Bayes cases (WAIT->None, WAIT->y, PROBE->None, PROBE->y)
    r_ip = 1.0 - ETA_G
    f_ip_wn = JointActionClockFilter(infer_passive=True, rho_y=0.0, rho_g=0.0)
    f_ip_wn.update(ev_id=1, tick=1, s=0, m=0, action=None, obs=None)
    err_ip_wn = abs(f_ip_wn.p_passive - ((0.5 * (1.0 - r_ip)) / (0.5 * (1.0 - r_ip) + 0.5)))

    f_ip_wy = JointActionClockFilter(gate_prior=P_init_f, infer_passive=True, rho_y=0.0, rho_g=0.0)
    pg_wy0 = [row[:] for row in f_ip_wy.P_gate]
    f_ip_wy.update(ev_id=1, tick=1, s=0, m=0, action=None, obs=2)
    err_ip_wy = abs(f_ip_wy.p_passive - 1.0) + max(
        abs(f_ip_wy.P_gate[i][j] - pg_wy0[i][j]) for i in range(N_PERMS) for j in range(N_PERMS)
    )

    f_ip_pn = JointActionClockFilter(infer_passive=True, rho_y=0.0, rho_g=0.0)
    f_ip_pn.update(ev_id=1, tick=1, s=0, m=0, action=(0, 0), obs=None)
    l_h0_pn = (1.0 / 16.0) * (1.0 - r_ip) + (15.0 / 16.0)
    err_ip_pn = abs(f_ip_pn.p_passive - ((0.5 * (1.0 - r_ip)) / (0.5 * (1.0 - r_ip) + 0.5 * l_h0_pn)))

    f_ip_py = JointActionClockFilter(infer_passive=True, rho_y=0.0, rho_g=0.0)
    f_ip_py.update(ev_id=1, tick=1, s=0, m=0, action=(0, 0), obs=2)
    err_ip_py = abs(f_ip_py.p_passive - (16.0 / 17.0))

    err_ip_4 = max(err_ip_wn, err_ip_wy, err_ip_pn, err_ip_py)
    check(err_ip_4 < 1e-14, f"infer_passive 4-case exactness failed: {err_ip_4}")

    # And when p_passive==1.0, paid emission leaves P_gate untouched!
    f_ip1 = JointActionClockFilter(gate_prior=P_init_f, infer_passive=True, rho_y=0.0, rho_g=0.0)
    f_ip1.p_passive = 1.0
    pg_ip1_b = [row[:] for row in f_ip1.P_gate]
    f_ip1.update(ev_id=1, tick=1, s=0, m=0, action=(1, 1), obs=2)
    d_ip1 = max(abs(f_ip1.P_gate[i][j] - pg_ip1_b[i][j]) for i in range(N_PERMS) for j in range(N_PERMS))
    check(d_ip1 == 0.0, "p_passive=1.0 paid emit altered P_gate")

    # Decoy-gate witness
    f_dec_u = JointActionClockFilter(gate_prior=P_init_f, rho_y=0.0, rho_g=0.0, decoy_mode=True)
    pg_u0 = [row[:] for row in f_dec_u.P_gate]
    f_dec_u.update(ev_id=1, tick=1, s=0, m=0, action=(0, 0), obs=2)
    d_dec_u = max(abs(f_dec_u.P_gate[i][j] - pg_u0[i][j]) for i in range(N_PERMS) for j in range(N_PERMS))
    check(d_dec_u < 1e-15, "decoy uniform P_y != 1:1")
    f_dec_k = JointActionClockFilter(gate_prior=P_init_f, rho_y=0.0, rho_g=0.0, decoy_mode=True)
    f_dec_k.P_y[0] = [0.997, 0.001, 0.001, 0.001]
    g_bk = f_dec_k.key_probs_at(0, 0, 1)[0][0]
    f_dec_k.update(ev_id=1, tick=1, s=0, m=0, action=(0, 0), obs=2)
    g_ak = f_dec_k.key_probs_at(0, 0, 1)[0][0]
    bf_mis = ((1.0 - ETA_Y) * 0.001 + (ETA_Y / 3.0) * 0.999) / 0.25
    check(g_ak < g_bk, "decoy mismatch failed to downweight gate")
    print(
        f"  5-Event Clock & Mode-Gate Parity: err_y={max_err_y:.2e}, err_g={max_err_g:.2e}, "
        f"err_cache={max_err_cache:.2e}, static={d_stat:.1f}, wait={d_wait:.1f}, "
        f"probeNone_y={d_none_y:.1f}, dup={d_dup:.1f}, ip_4case_err={err_ip_4:.2e}, ip1_g0d={d_ip1:.1f}"
    )
    print(
        f"  Decoy-Gate Witness: uniform_R2_delta={d_dec_u:.2e} (exact 1:1), "
        f"known_R2_mismatch_BF={bf_mis:.4f} (g: {g_bk:.4f}->{g_ak:.4f})"
    )

    # Non-vacuous separate WorldSpec verification for Theorem 55.3(a) (TV=0 at p_ref=0; TV>0 at p_ref=0.10)
    eta_f, r_f = Fraction(8, 100), Fraction(98, 100)
    f_map = (0, 1, 2, 3)

    def adaptive_policy_with_wait(hist: Tuple[Tuple[int, int, Optional[int]], ...], s_now: int) -> int:
        if not hist:
            return 0 if s_now == 0 else (1 if s_now % 2 == 1 else 2)
        prev_o = hist[-1][2]
        if prev_o is None:
            return 1 if s_now < 2 else 0
        return 1 if (prev_o + s_now) % 2 == 0 else 2

    def exact_transcript_dist(spec: WorldSpec, p_ref_f: Fraction, horizon: int) -> Dict[Any, Fraction]:
        dist: Dict[Any, Fraction] = {(): Fraction(1, 1)}
        for _ in range(horizon):
            nxt: Dict[Any, Fraction] = {}
            for h, p_h in dist.items():
                for s_v in range(D):
                    act = adaptive_policy_with_wait(h, s_v)
                    for o_v in (None, 0, 1, 2, 3):
                        po = obs_prob_spec_exact(spec, s_v, act, o_v, eta_f, r_f, p_ref_f)
                        if po > 0:
                            nh = h + ((s_v, act, o_v),)
                            nxt[nh] = nxt.get(nh, Fraction(0, 1)) + p_h * Fraction(1, D) * po
            dist = nxt
        return dist

    for p_ref_f, tag in ((Fraction(0, 1), "non-anchor"), (Fraction(1, 10), "anchor_pos_ctrl")):
        spec_A = WorldSpec("A", f_map, {0: "WAIT", 1: "PROBE", 2: "CLAMP", 3: "LOCK"}, 2, None, float(p_ref_f))
        spec_B = WorldSpec("B", (2, 2, 2, 2), {0: "WAIT", 1: "WRITE_FUNC", 2: "PROBE", 3: "LOCK"}, 2, f_map, float(p_ref_f))
        dA = exact_transcript_dist(spec_A, p_ref_f, 3)
        dB = exact_transcript_dist(spec_B, p_ref_f, 3)
        keys = set(dA.keys()) | set(dB.keys())
        tv = Fraction(1, 2) * sum(abs(dA.get(k, Fraction(0, 1)) - dB.get(k, Fraction(0, 1))) for k in keys)
        if p_ref_f == 0:
            check(tv == 0, "WorldSpec TV != 0 at p_ref=0")
        else:
            check(tv > 0, "WorldSpec positive control TV == 0 at p_ref=0.10")
        print(f"  Theorem 55.3(a) separate WorldSpec [{tag}, p_ref={float(p_ref_f):.2f}, L=3 w/ WAIT]: paths={len(keys)}, TV={float(tv):.6f}")

    # Unit test for PeriodicAgeBurstAgent complete 16-key cycle (Audit 1 Opus P0-1)
    for a1_0 in range(D):
        for a2_0 in range(D):
            cyc = complete_key_cycle((a1_0, a2_0))
            check(len(cyc) == D * D and len(set(cyc)) == D * D and cyc[0] == (a1_0, a2_0), "incomplete 16-key cycle")
    print("  PeriodicAgeBurstAgent 16-key cyclic search unit test (all 16 start keys): 16/16 complete, PASS")

    # [1C] Theorem 55.2(c): Slot-47 Deafness, Exact DP Null @ j=100, 300-Seed FWER & Trigger Fixture
    print("\n--- [1C] Theorem 55.2(c) Slot-47 Deafness, Exact DP Null (j=100) & 300-Seed Session FWER ---")
    M54 = Fraction(29, 16)
    alpha_f = Fraction(1, 20)
    deaf_j54 = next(j for j in range(1, 200) if Fraction(j * (j + 1), 1) / alpha_f > (M54 ** 18))
    check(deaf_j54 == 47, f"expected j_deaf=47, got {deaf_j54}")
    print(f"  Study 54 A54-02 exact: M=29/16, Q=18 -> M^18={float(M54**18):.6f} < T_47=45120.0 -> j_deaf={deaf_j54}")

    cert_ref = StandaloneLifetimeCertifier(alpha=0.05, p0=ETA_Y, beta=0.50, mu_ref=1.0, c_mult=2.0)
    p1_flip = 1.0 - ETA_Y
    mu_1 = p1_flip * math.log(cert_ref.M) + (1.0 - p1_flip) * math.log(cert_ref.m)
    rng_log = math.log(cert_ref.M) - math.log(cert_ref.m)
    gap = mu_1 - cert_ref.mu_ref / cert_ref.c_mult
    check(gap > 0.0, "Hoeffding power condition violated")
    print(f"  Study 55 O(log j) certifier: M={cert_ref.M:.2f}, m={cert_ref.m:.2f}, mu_1(p1=0.92)={mu_1:.4f} > mu_ref/c=0.50")
    for j_val in (1, 47, 50, 100, 1000, 10000):
        qj = cert_ref.quota_for_slot(j_val)
        hoeff_lb = 1.0 - math.exp(-2.0 * qj * (gap ** 2) / (rng_log ** 2))
        print(f"    slot j={j_val:5d}: alpha_j={0.05/(j_val*(j_val+1)):.2e}, Q_j={qj:2d}, Azuma-Hoeffding_LB={hoeff_lb:.6f}")

    j100 = 100
    Q100 = cert_ref.quota_for_slot(j100)
    T100 = Fraction(j100 * (j100 + 1), 1) / Fraction(1, 20)
    M_f, m_f = Fraction(27, 4), Fraction(1, 2)

    def exact_dp_cross_prob(p_mis: Fraction, Q_lim: int, thresh: Fraction) -> Fraction:
        states: Dict[Fraction, Fraction] = {Fraction(1, 1): Fraction(1, 1)}
        crossed = Fraction(0, 1)
        for _ in range(Q_lim):
            nxt: Dict[Fraction, Fraction] = {}
            for e_val, prob in states.items():
                e1 = e_val * M_f
                if e1 >= thresh:
                    crossed += prob * p_mis
                else:
                    nxt[e1] = nxt.get(e1, Fraction(0, 1)) + prob * p_mis
                e0 = e_val * m_f
                if e0 >= thresh:
                    crossed += prob * (1 - p_mis)
                else:
                    nxt[e0] = nxt.get(e0, Fraction(0, 1)) + prob * (1 - p_mis)
            states = nxt
        return crossed

    dp_null_100 = exact_dp_cross_prob(Fraction(8, 100), Q100, T100)
    dp_alt_100 = exact_dp_cross_prob(Fraction(92, 100), Q100, T100)
    alpha_100 = Fraction(1, 20) / (j100 * (j100 + 1))
    check(dp_null_100 <= alpha_100, "Exact DP null error exceeded alpha_100")
    print(
        f"  Exact Fraction DP @ slot j=100 (Q_100={Q100}, T_100={int(T100)}): "
        f"P_0(cross)={float(dp_null_100):.3e} <= alpha_100={float(alpha_100):.3e}, P_1(cross)={float(dp_alt_100):.6f}"
    )

    false_sessions = 0
    for seed in range(N_SEEDS_NULL):
        rng = derive_rng(seed_offset, "1C_fwer", seed)
        cert = StandaloneLifetimeCertifier(alpha=0.05, p0=ETA_Y, beta=0.50, mu_ref=1.0, c_mult=2.0)
        any_false = False
        for _ in range(20):
            _, q_lim, _ = cert.open_slot()
            for _ in range(q_lim):
                res = cert.feed_post_trigger_obs(1 if rng.random() < ETA_Y else 0)
                if res is True:
                    any_false = True
                    break
                if res is False:
                    break
            if any_false:
                break
        if any_false:
            false_sessions += 1
    w_lo, w_hi = wilson_ci95(false_sessions, N_SEEDS_NULL)
    print(
        f"  300-Seed Session Lifetime FWER (20 slots/seed, alpha=0.05): "
        f"{false_sessions}/{N_SEEDS_NULL} ({100*false_sessions/N_SEEDS_NULL:.2f}%, "
        f"Wilson 95% CI [{100*w_lo:.2f}%, {100*w_hi:.2f}%])"
    )

    # Real trigger -> predictable open -> fresh post-trigger feed protocol fixture (Audit 1 Sol P0-4)
    e_exp_null = Fraction(8, 100) * M_f + Fraction(92, 100) * m_f
    check(e_exp_null == Fraction(1, 1), "E-variable null expectation != 1")
    cf = StandaloneLifetimeCertifier()
    check(cf.observe_stream_step(0) is None and not cf.active, "match should not open slot")
    check(cf.observe_stream_step(1) is None and cf.active and cf.obs_count == 0 and cf.e_val == 1.0, "trigger must open with 0 obs & e=1")
    r_s1 = cf.observe_stream_step(1)
    check(r_s1 is None and cf.obs_count == 1 and abs(cf.e_val - 6.75) < 1e-12, "1st fresh post-trigger mismatch check failed")
    r_s2 = cf.observe_stream_step(1)
    check(r_s2 is True and cf.certified_count == 1 and not cf.active, "2nd fresh post-trigger mismatch should certify slot 1 (6.75^2=45.56>=40)")
    print(f"  Trigger-Flow Protocol Fixture: E_0[E_k]={e_exp_null}, trigger_excluded=True, fresh_cert_step=2, PASS")


# ---------------------------------------------------------------------------
# Module 2: Past Relation Unlocks Next Experience ([2A] - [2C])
# ---------------------------------------------------------------------------
def _eval_gated_arm_m2_snaps(
    stream: CoupledWorldStream,
    flt: JointActionClockFilter,
    horizons: Sequence[int],
    rng_tie: random.Random,
    start_tick: int = 1,
) -> Dict[int, Dict[str, float]]:
    h_set = set(horizons)
    max_h = max(horizons)
    acts = 0
    first_emit_probes: Optional[int] = None
    first_emit_tick: Optional[int] = None
    out: Dict[int, Dict[str, float]] = {}
    tie_orders = [PERMS[rng_tie.randrange(N_PERMS)] for _ in range(D)]

    if start_tick > 1:
        flt.last_g_tick = start_tick - 1
        flt.last_y_tick = [start_tick - 1] * D

    for t in range(1, max_h + 1):
        if t >= start_tick:
            s = stream.s_seq[t - 1]
            m = stream.m_seq[t - 1]
            act, _, _ = flt.choose_action(s, m, t)
            obs = stream.observe(t, act)
            if act is not None:
                acts += 1
                if obs is not None and first_emit_probes is None:
                    first_emit_probes = acts
                    first_emit_tick = t
            flt.update(ev_id=t, tick=t, s=s, m=m, action=act, obs=obs)
        if t in h_set:
            if t >= start_tick:
                acc = sum(
                    1 for si in range(D)
                    if argmax_order(flt.target_belief_at(si, t), tie_orders[si]) == stream.r2_at[t][si]
                ) / D
            else:
                acc = sum(1 for si in range(D) if tie_orders[si][0] == stream.r2_at[t][si]) / D
            out[t] = {
                "acc": acc,
                "w2_acts": float(acts),
                "first_emit_probes": float(first_emit_probes) if first_emit_probes is not None else float(acts),
                "first_emit_tick": float(first_emit_tick) if first_emit_tick is not None else float(t),
                "first_emit_hit": 1.0 if first_emit_probes is not None else 0.0,
            }
    return out


def run_module_2(seed_offset: int) -> None:
    print("\n" + "=" * 78)
    print("MODULE 2: Past Relation Unlocks Next Experience ([2A]-[2C], 30 seeds, d=4, K=4)")
    print("=" * 78)

    # [2A] Audible Shutter (q=1.0), Early T=24, Short T=60 and Long T=240, 11 arms
    print("\n--- [2A] Audible Shutter (q=1.0, r=0.98) — Early T=24, Short T=60 & Long T=240 ---")
    arm_names = [
        "Transfer-R1 + Active-EIG",
        "Oracle-Key + Active-EIG",
        "Misaligned-R1' (SoftPrior)",
        "Overconf-WrongKey (Trapped)",
        "Irrelevant-W1",
        "W2-Only-Factored",
        "W2-Only-ExtraTime (+W1Tks)",
        "Diagnostic-Purchase (W2)",
        "W2-Only-Tabular",
        "Blind-Random-Probe",
        "Passive-Wait",
    ]
    res_by_h: Dict[int, Dict[str, List[Dict[str, float]]]] = {
        h: {a: [] for a in arm_names} for h in (24, 60, 240)
    }
    w1_rec_hits = 0
    w1_q_list: List[float] = []

    for seed in range(N_SEEDS_MAIN):
        rng_env = derive_rng(seed_offset, "2A_env", seed)
        true_p1 = PERMS[rng_env.randrange(N_PERMS)]
        true_p2 = PERMS[rng_env.randrange(N_PERMS)]
        true_r2 = PERMS[rng_env.randrange(N_PERMS)]
        wrong_p1 = derange4_perm(true_p1)
        wrong_p2 = derange4_perm(true_p2)

        w1 = run_world1_acquisition(derive_rng(seed_offset, "2A_w1", seed), true_p1, true_p2)
        w1_q = int(w1["w1_queries"])
        w1_rec_hits += int(bool(w1["exact_recovery"]))
        w1_q_list.append(float(w1_q))

        w1_mis = run_world1_acquisition(derive_rng(seed_offset, "2A_w1_mis", seed), wrong_p1, wrong_p2)
        w1_irr = run_world1_acquisition(derive_rng(seed_offset, "2A_w1_irr", seed), wrong_p1, wrong_p2)

        stream = CoupledWorldStream(
            derive_rng(seed_offset, "2A_stream", seed),
            T=240 + w1_q,
            pi1_init=true_p1,
            pi2_init=true_p2,
            r2_init=true_r2,
            q_emit=1.0,
        )

        idx_t1, idx_t2 = PERMS.index(true_p1), PERMS.index(true_p2)
        oracle_p = [[0.0] * N_PERMS for _ in range(N_PERMS)]
        oracle_p[idx_t1][idx_t2] = 1.0
        oracle_p = mix_gate_with_uniform(oracle_p, 1e-4)

        idx_w1, idx_w2 = PERMS.index(wrong_p1), PERMS.index(wrong_p2)
        overconf_p = [[0.0] * N_PERMS for _ in range(N_PERMS)]
        overconf_p[idx_w1][idx_w2] = 1.0
        soft_mis_p = mix_gate_with_uniform(w1_mis["gate_prior"], 0.05)  # type: ignore[arg-type]

        # Standard single-run snapshotting across (24, 60, 240)
        snaps_tr = _eval_gated_arm_m2_snaps(stream, JointActionClockFilter(gate_prior=w1["gate_prior"]), (24, 60, 240), derive_rng(seed_offset, "2A_t_tr", seed))  # type: ignore[arg-type]
        snaps_or = _eval_gated_arm_m2_snaps(stream, JointActionClockFilter(gate_prior=oracle_p), (24, 60, 240), derive_rng(seed_offset, "2A_t_or", seed))
        snaps_ms = _eval_gated_arm_m2_snaps(stream, JointActionClockFilter(gate_prior=soft_mis_p), (24, 60, 240), derive_rng(seed_offset, "2A_t_ms", seed))
        snaps_ov = _eval_gated_arm_m2_snaps(stream, JointActionClockFilter(gate_prior=overconf_p, rho_g=0.0), (24, 60, 240), derive_rng(seed_offset, "2A_t_ov", seed))
        snaps_ir = _eval_gated_arm_m2_snaps(stream, JointActionClockFilter(gate_prior=uniform_gate_matrix()), (24, 60, 240), derive_rng(seed_offset, "2A_t_ir", seed))
        snaps_wf = _eval_gated_arm_m2_snaps(stream, JointActionClockFilter(gate_prior=uniform_gate_matrix()), (24, 60, 240), derive_rng(seed_offset, "2A_t_wf", seed))
        snaps_ex = _eval_gated_arm_m2_snaps(stream, JointActionClockFilter(gate_prior=uniform_gate_matrix()), (24 + w1_q, 60 + w1_q, 240 + w1_q), derive_rng(seed_offset, "2A_t_ex", seed))
        snaps_dp = _eval_gated_arm_m2_snaps(stream, JointActionClockFilter(gate_prior=w1["gate_prior"]), (24, 60, 240), derive_rng(seed_offset, "2A_t_dp", seed), start_tick=w1_q + 1)  # type: ignore[arg-type]

        # W2-Only-Tabular (action RNG strictly separate from evaluation static tie orders!)
        tab = TabularW2Learner(derive_rng(seed_offset, "2A_tab_act", seed), r_emit=stream.r_emit, tau_act=TAU_ACT)
        rng_tb_eval = derive_rng(seed_offset, "2A_tab_eval", seed)
        tb_tie_orders = [PERMS[rng_tb_eval.randrange(N_PERMS)] for _ in range(D)]
        t_acts = 0
        t_fe: Optional[int] = None
        t_ft: Optional[int] = None
        snaps_tb: Dict[int, Dict[str, float]] = {}
        for t in range(1, 241):
            s, m = stream.s_seq[t - 1], stream.m_seq[t - 1]
            act = tab.choose_action(s, m)
            obs = stream.observe(t, act)
            if act is not None:
                t_acts += 1
                if obs is not None and t_fe is None:
                    t_fe, t_ft = t_acts, t
            tab.update(s, m, act, obs)
            if t in (24, 60, 240):
                snaps_tb[t] = {
                    "acc": tab.predict_all_accuracy(stream.r2_at[t], tb_tie_orders),
                    "w2_acts": float(t_acts), "w1_acts": 0.0,
                    "first_emit_probes": float(t_fe) if t_fe is not None else float(t_acts),
                    "first_emit_tick": float(t_ft) if t_ft is not None else float(t),
                    "first_emit_hit": 1.0 if t_fe is not None else 0.0,
                }

        # Blind-Random-Probe (static per-run evaluation tie orders!)
        rng_br = derive_rng(seed_offset, "2A_blind", seed)
        rng_br_tie = derive_rng(seed_offset, "2A_blind_tie", seed)
        br_tie_orders = [PERMS[rng_br_tie.randrange(N_PERMS)] for _ in range(D)]
        py_br = [[1.0 / K] * K for _ in range(D)]
        br_fe: Optional[int] = None
        p_err = ETA_Y / (K - 1)
        snaps_br: Dict[int, Dict[str, float]] = {}
        for t in range(1, 241):
            s = stream.s_seq[t - 1]
            act = (rng_br.randrange(D), rng_br.randrange(D))
            obs = stream.observe(t, act)
            if obs is not None:
                if br_fe is None:
                    br_fe = t
                py_br[s] = [py_br[s][c] * ((1.0 - ETA_Y) if c == obs else p_err) for c in range(K)]
                zs = sum(py_br[s])
                py_br[s] = [x / zs for x in py_br[s]]
            if t in (24, 60, 240):
                snaps_br[t] = {
                    "acc": sum(1 for si in range(D) if argmax_order(py_br[si], br_tie_orders[si]) == stream.r2_at[t][si]) / D,
                    "w2_acts": float(t), "w1_acts": 0.0,
                    "first_emit_probes": float(br_fe) if br_fe is not None else float(t),
                    "first_emit_tick": float(br_fe) if br_fe is not None else float(t),
                    "first_emit_hit": 1.0 if br_fe is not None else 0.0,
                }

        rng_pw_tie = derive_rng(seed_offset, "2A_pw_tie", seed)
        pw_acc_const = sum(1 for si in range(D) if rng_pw_tie.randrange(K) == true_r2[si]) / D

        for T_h in (24, 60, 240):
            store = res_by_h[T_h]
            for name, rec, w1_cost in (
                ("Transfer-R1 + Active-EIG", snaps_tr[T_h], float(w1_q)),
                ("Oracle-Key + Active-EIG", snaps_or[T_h], 0.0),
                ("Misaligned-R1' (SoftPrior)", snaps_ms[T_h], float(int(w1_mis["w1_queries"]))),
                ("Overconf-WrongKey (Trapped)", snaps_ov[T_h], float(int(w1_mis["w1_queries"]))),
                ("Irrelevant-W1", snaps_ir[T_h], float(int(w1_irr["w1_queries"]))),
                ("W2-Only-Factored", snaps_wf[T_h], 0.0),
                ("W2-Only-ExtraTime (+W1Tks)", snaps_ex[T_h + w1_q], 0.0),
                ("Diagnostic-Purchase (W2)", snaps_dp[T_h], float(min(T_h, w1_q))),
                ("W2-Only-Tabular", snaps_tb[T_h], 0.0),
                ("Blind-Random-Probe", snaps_br[T_h], 0.0),
            ):
                d_copy = dict(rec)
                d_copy["w1_acts"] = w1_cost
                store[name].append(d_copy)
            store["Passive-Wait"].append({
                "acc": pw_acc_const, "w2_acts": 0.0, "w1_acts": 0.0,
                "first_emit_probes": 0.0, "first_emit_tick": 0.0, "first_emit_hit": 0.0,
            })

    print(f"Executed W1 acquisition: mean_queries={mean(w1_q_list):.2f}, exact_recovery={w1_rec_hits}/{N_SEEDS_MAIN}")
    for T_h in (24, 60, 240):
        store = res_by_h[T_h]
        print(f"\n[2A] Horizon T={T_h} (W1/Diag queries listed separately from W2 probes):")
        print(f"{'Arm':<29s} | {'HO_Acc%':>7s} | {'W2Prb':>5s} | {'W1/Dg':>5s} | {'TotQ':>5s} | {'1stPrb':>6s} | {'1stTk':>5s} | {'Hit':>5s}")
        print("-" * 86)
        for a in arm_names:
            rows = store[a]
            acc_m = 100.0 * mean([x["acc"] for x in rows])
            w2a = mean([x["w2_acts"] for x in rows])
            w1a = mean([x["w1_acts"] for x in rows])
            hits = [x for x in rows if x["first_emit_hit"] > 0.5]
            fp_s = f"{mean([x['first_emit_probes'] for x in hits]):6.2f}" if hits else "   N/A"
            ft_s = f"{mean([x['first_emit_tick'] for x in hits]):5.1f}" if hits else "  N/A"
            print(f"{a:<29s} | {acc_m:7.2f} | {w2a:5.1f} | {w1a:5.1f} | {w2a+w1a:5.1f} | {fp_s} | {ft_s} | {len(hits):2d}/30")
        d_acc = [100.0 * (store["Transfer-R1 + Active-EIG"][i]["acc"] - store["W2-Only-Factored"][i]["acc"]) for i in range(N_SEEDS_MAIN)]
        d_w2a = [store["Transfer-R1 + Active-EIG"][i]["w2_acts"] - store["W2-Only-Factored"][i]["w2_acts"] for i in range(N_SEEDS_MAIN)]
        mu_a, lo_a, hi_a = paired_ci95(d_acc)
        mu_c, lo_c, hi_c = paired_ci95(d_w2a)
        tr_w1 = mean([x["w1_acts"] for x in store["Transfer-R1 + Active-EIG"]])
        tr_w2 = mean([x["w2_acts"] for x in store["Transfer-R1 + Active-EIG"]])
        wf_w2 = mean([x["w2_acts"] for x in store["W2-Only-Factored"]])
        amort = ", ".join(f"K={k}:{tr_w2 + tr_w1/k:.1f} vs {wf_w2:.1f}" for k in (1, 3, 5))
        print(f"  Paired (Transfer - W2OnlyFact): dAcc={mu_a:+.2f}%p [{lo_a:+.2f},{hi_a:+.2f}], dW2Prb={mu_c:+.1f} [{lo_c:+.1f},{hi_c:+.1f}]")
        print(f"  Arithmetic K-reuse amortization/world (Transfer vs W2OnlyFact): {amort}")

    # [2B] Silent Non-Emission Regime (q=0.40, r=0.392, T=160)
    print("\n--- [2B] Silent Non-Emission Regime (q=0.40, r=0.392, T=160; Thm 55.1(b) LB=33.32) ---")
    b_arms = [
        "Transfer-R1 + Active-EIG",
        "Oracle-Key + Active-EIG",
        "Misaligned-R1' (SoftPrior)",
        "W2-Only-Factored",
        "W2-Only-ExtraTime (+W1Tks)",
        "W2-Only-Tabular",
        "Blind-Random-Probe",
        "Passive-Wait",
    ]
    res_2b: Dict[str, List[Dict[str, float]]] = {a: [] for a in b_arms}
    T_2b = 160
    r_2b = (1.0 - ETA_G) * 0.40

    for seed in range(N_SEEDS_MAIN):
        rng_env = derive_rng(seed_offset, "2B_env", seed)
        true_p1 = PERMS[rng_env.randrange(N_PERMS)]
        true_p2 = PERMS[rng_env.randrange(N_PERMS)]
        true_r2 = PERMS[rng_env.randrange(N_PERMS)]
        wrong_p1 = derange4_perm(true_p1)
        wrong_p2 = derange4_perm(true_p2)

        w1 = run_world1_acquisition(derive_rng(seed_offset, "2B_w1", seed), true_p1, true_p2)
        w1_q = int(w1["w1_queries"])
        w1_mis = run_world1_acquisition(derive_rng(seed_offset, "2B_w1_mis", seed), wrong_p1, wrong_p2)
        soft_mis_p = mix_gate_with_uniform(w1_mis["gate_prior"], 0.05)  # type: ignore[arg-type]

        idx_t1, idx_t2 = PERMS.index(true_p1), PERMS.index(true_p2)
        oracle_p = [[0.0] * N_PERMS for _ in range(N_PERMS)]
        oracle_p[idx_t1][idx_t2] = 1.0
        oracle_p = mix_gate_with_uniform(oracle_p, 1e-4)

        stream = CoupledWorldStream(
            derive_rng(seed_offset, "2B_stream", seed),
            T=T_2b + w1_q, pi1_init=true_p1, pi2_init=true_p2, r2_init=true_r2, q_emit=0.40,
        )

        for name, gp, h_val, w1_c in (
            ("Transfer-R1 + Active-EIG", w1["gate_prior"], T_2b, float(w1_q)),
            ("Oracle-Key + Active-EIG", oracle_p, T_2b, 0.0),
            ("Misaligned-R1' (SoftPrior)", soft_mis_p, T_2b, float(int(w1_mis["w1_queries"]))),
            ("W2-Only-Factored", uniform_gate_matrix(), T_2b, 0.0),
            ("W2-Only-ExtraTime (+W1Tks)", uniform_gate_matrix(), T_2b + w1_q, 0.0),
        ):
            rec = _eval_gated_arm_m2_snaps(
                stream, JointActionClockFilter(gate_prior=gp, r_emit=r_2b), (h_val,), derive_rng(seed_offset, f"2B_t_{name}", seed)  # type: ignore[arg-type]
            )[h_val]
            rec["w1_acts"] = w1_c
            res_2b[name].append(rec)

        tab = TabularW2Learner(derive_rng(seed_offset, "2B_tab_act", seed), r_emit=r_2b, tau_act=TAU_ACT)
        rng_tb2_eval = derive_rng(seed_offset, "2B_tab_eval", seed)
        tb2_tie_orders = [PERMS[rng_tb2_eval.randrange(N_PERMS)] for _ in range(D)]
        t_acts = 0
        t_fe: Optional[int] = None
        t_ft: Optional[int] = None
        for t in range(1, T_2b + 1):
            s, m = stream.s_seq[t - 1], stream.m_seq[t - 1]
            act = tab.choose_action(s, m)
            obs = stream.observe(t, act)
            if act is not None:
                t_acts += 1
                if obs is not None and t_fe is None:
                    t_fe, t_ft = t_acts, t
            tab.update(s, m, act, obs)
        res_2b["W2-Only-Tabular"].append({
            "acc": tab.predict_all_accuracy(stream.r2_at[T_2b], tb2_tie_orders),
            "w2_acts": float(t_acts), "w1_acts": 0.0,
            "first_emit_probes": float(t_fe) if t_fe is not None else float(t_acts),
            "first_emit_tick": float(t_ft) if t_ft is not None else float(T_2b),
            "first_emit_hit": 1.0 if t_fe is not None else 0.0,
        })

        rng_br = derive_rng(seed_offset, "2B_blind", seed)
        rng_br_tie = derive_rng(seed_offset, "2B_blind_tie", seed)
        py_br = [[1.0 / K] * K for _ in range(D)]
        br_fe: Optional[int] = None
        p_err = ETA_Y / (K - 1)
        for t in range(1, T_2b + 1):
            s = stream.s_seq[t - 1]
            act = (rng_br.randrange(D), rng_br.randrange(D))
            obs = stream.observe(t, act)
            if obs is not None:
                if br_fe is None:
                    br_fe = t
                py_br[s] = [py_br[s][c] * ((1.0 - ETA_Y) if c == obs else p_err) for c in range(K)]
                zs = sum(py_br[s])
                py_br[s] = [x / zs for x in py_br[s]]
        res_2b["Blind-Random-Probe"].append({
            "acc": sum(1 for si in range(D) if argmax_rand(py_br[si], rng_br_tie) == stream.r2_at[T_2b][si]) / D,
            "w2_acts": float(T_2b), "w1_acts": 0.0,
            "first_emit_probes": float(br_fe) if br_fe is not None else float(T_2b),
            "first_emit_tick": float(br_fe) if br_fe is not None else float(T_2b),
            "first_emit_hit": 1.0 if br_fe is not None else 0.0,
        })
        rng_pw_tie = derive_rng(seed_offset, "2B_pw_tie", seed)
        res_2b["Passive-Wait"].append({
            "acc": sum(1 for si in range(D) if rng_pw_tie.randrange(K) == true_r2[si]) / D,
            "w2_acts": 0.0, "w1_acts": 0.0, "first_emit_probes": 0.0, "first_emit_tick": 0.0, "first_emit_hit": 0.0,
        })

    print(f"{'Arm':<29s} | {'HO_Acc%':>7s} | {'W2Prb':>5s} | {'W1_Q':>5s} | {'TotQ':>5s} | {'1stPrb(+-SE)':>12s} | {'1stTk':>5s} | {'Hit':>5s}")
    print("-" * 92)
    for a in b_arms:
        rows = res_2b[a]
        acc_m = 100.0 * mean([x["acc"] for x in rows])
        w2a = mean([x["w2_acts"] for x in rows])
        w1a = mean([x["w1_acts"] for x in rows])
        hits = [x for x in rows if x["first_emit_hit"] > 0.5]
        if hits:
            prbs = [x["first_emit_probes"] for x in hits]
            se_h = sample_std(prbs) / math.sqrt(len(prbs))
            fp_s = f"{mean(prbs):5.2f}+-{se_h:5.2f}"
            ft_s = f"{mean([x['first_emit_tick'] for x in hits]):5.1f}"
        else:
            fp_s, ft_s = "         N/A", "  N/A"
        print(f"{a:<29s} | {acc_m:7.2f} | {w2a:5.1f} | {w1a:5.1f} | {w2a+w1a:5.1f} | {fp_s} | {ft_s} | {len(hits):2d}/30")
    d_2b_acc = [100.0 * (res_2b["Transfer-R1 + Active-EIG"][i]["acc"] - res_2b["W2-Only-Factored"][i]["acc"]) for i in range(N_SEEDS_MAIN)]
    d_2b_tot = [(res_2b["Transfer-R1 + Active-EIG"][i]["w2_acts"] + res_2b["Transfer-R1 + Active-EIG"][i]["w1_acts"]) - res_2b["W2-Only-Factored"][i]["w2_acts"] for i in range(N_SEEDS_MAIN)]
    mu_a, lo_a, hi_a = paired_ci95(d_2b_acc)
    mu_t, lo_t, hi_t = paired_ci95(d_2b_tot)
    print(f"  Paired (Transfer - W2OnlyFact): dAcc={mu_a:+.2f}%p [{lo_a:+.2f},{hi_a:+.2f}], dTotalQ={mu_t:+.1f} [{lo_t:+.1f},{hi_t:+.1f}]")

    # [2C] Honest Ungated SimpleWorld (separate world: all actions emit passively, T=120)
    print("\n--- [2C] Honest Ungated SimpleWorld (all actions emit without gate, T=120, 30 seeds) ---")
    c_arms = ["Passive-Wait", "Active-EIG (W2-Only, exact)", "Transfer-R1 + Active-EIG", "Always-Probe (no W1)"]
    res_2c: Dict[str, List[Dict[str, float]]] = {a: [] for a in c_arms}
    T_2c = 120
    for seed in range(N_SEEDS_MAIN):
        rng_env = derive_rng(seed_offset, "2C_env", seed)
        true_p1 = PERMS[rng_env.randrange(N_PERMS)]
        true_p2 = PERMS[rng_env.randrange(N_PERMS)]
        true_r2 = PERMS[rng_env.randrange(N_PERMS)]
        w1 = run_world1_acquisition(derive_rng(seed_offset, "2C_w1", seed), true_p1, true_p2)
        w1_q = int(w1["w1_queries"])
        stream = CoupledWorldStream(
            derive_rng(seed_offset, "2C_stream", seed),
            T=T_2c, pi1_init=true_p1, pi2_init=true_p2, r2_init=true_r2, q_emit=1.0, ungated_passive=True,
        )
        flt_pw = JointActionClockFilter(infer_passive=True)
        flt_pw.p_passive = 1.0
        for t in range(1, T_2c + 1):
            s, m = stream.s_seq[t - 1], stream.m_seq[t - 1]
            flt_pw.update(ev_id=t, tick=t, s=s, m=m, action=None, obs=stream.observe(t, None))
        res_2c["Passive-Wait"].append({"acc": flt_pw.predict_all_accuracy(true_r2, T_2c), "w2_acts": 0.0, "w1_acts": 0.0})

        m_aw = _eval_gated_arm_m2_snaps(stream, JointActionClockFilter(infer_passive=True), (T_2c,), derive_rng(seed_offset, "2C_aw", seed))[T_2c]
        m_aw["w1_acts"] = 0.0
        res_2c["Active-EIG (W2-Only, exact)"].append(m_aw)

        m_tr = _eval_gated_arm_m2_snaps(stream, JointActionClockFilter(gate_prior=w1["gate_prior"], infer_passive=True), (T_2c,), derive_rng(seed_offset, "2C_tr", seed))[T_2c]  # type: ignore[arg-type]
        m_tr["w1_acts"] = float(w1_q)
        res_2c["Transfer-R1 + Active-EIG"].append(m_tr)

        flt_ap = JointActionClockFilter()
        for t in range(1, T_2c + 1):
            s, m = stream.s_seq[t - 1], stream.m_seq[t - 1]
            act = (0, 0)
            flt_ap.update(ev_id=t, tick=t, s=s, m=m, action=act, obs=stream.observe(t, act))
        res_2c["Always-Probe (no W1)"].append({"acc": flt_ap.predict_all_accuracy(true_r2, T_2c), "w2_acts": float(T_2c), "w1_acts": 0.0})

    print(f"{'Arm':<29s} | {'HO_Acc%':>7s} | {'W2Prb':>5s} | {'W1_Q':>5s} | {'TotQ':>5s}")
    print("-" * 64)
    for a in c_arms:
        rows = res_2c[a]
        print(
            f"{a:<29s} | {100*mean([x['acc'] for x in rows]):7.2f} | "
            f"{mean([x['w2_acts'] for x in rows]):5.1f} | {mean([x['w1_acts'] for x in rows]):5.1f} | "
            f"{mean([x['w2_acts']+x['w1_acts'] for x in rows]):5.1f}"
        )


# ---------------------------------------------------------------------------
# Module 3: Endogenous Silence, R2->R1' Back-Revision & Trichotomy of Intervention
# ---------------------------------------------------------------------------
def _run_lifecycle_arm(
    stream: CoupledWorldStream,
    flt: JointActionClockFilter,
    rng_tie: random.Random,
    mode: str = "active_eig",
    fixed_budget_ticks: Optional[frozenset] = None,
    record_transcript: bool = False,
) -> Dict[str, Any]:
    T = stream.T
    acts = 0
    pre_s1_sil = 0
    pre_s1_tot = 0
    acc_sum = 0.0
    post_r2_recov: Optional[int] = None
    post_r1_recov: Optional[int] = None
    transcript: List[Tuple[int, int, int, Optional[Tuple[int, int]], Optional[int]]] = []
    # Fixed per-run seeded tie-break order so unchanged uniform beliefs never re-roll tick-by-tick
    tie_orders = [PERMS[rng_tie.randrange(N_PERMS)] for _ in range(D)]
    seen_post_140_emit = False

    def _acc_fixed_tie(true_r2: Sequence[int], tick: int) -> float:
        hits = 0
        for si in range(D):
            b = flt.target_belief_at(si, tick)
            best_c = tie_orders[si][0]
            best_v = b[best_c]
            for c in tie_orders[si][1:]:
                if b[c] > best_v + 1e-15:
                    best_v = b[c]
                    best_c = c
            if best_c == true_r2[si]:
                hits += 1
        return hits / D

    for t in range(1, T + 1):
        s, m = stream.s_seq[t - 1], stream.m_seq[t - 1]
        if mode == "active_eig":
            act, _, _ = flt.choose_action(s, m, t)
        elif mode == "always_probe":
            act = flt.map_key_at(s, m, t)
        elif mode == "offline_budget":
            act = flt.map_key_at(s, m, t) if (fixed_budget_ticks is not None and t in fixed_budget_ticks) else None
        elif mode == "passive":
            act = None
        else:
            raise ValueError(f"unknown lifecycle mode {mode}")

        obs = stream.observe(t, act)
        if act is not None:
            acts += 1
            if t >= 140 and obs is not None:
                seen_post_140_emit = True
        if 41 <= t <= 139:
            pre_s1_tot += 1
            if act is None:
                pre_s1_sil += 1
        flt.update(ev_id=t, tick=t, s=s, m=m, action=act, obs=obs)
        if record_transcript:
            transcript.append((t, s, m, act, obs))

        acc_t = _acc_fixed_tie(stream.r2_at[t], t)
        acc_sum += acc_t
        if 140 <= t < 270 and seen_post_140_emit and post_r2_recov is None and acc_t >= 0.75:
            post_r2_recov = t - 140
        # Common 16-context MAP key recovery criterion matching PeriodicAgeBurstAgent!
        if t >= 270 and post_r1_recov is None:
            if flt.all_16_map_keys_match(stream.pi1_at[t], stream.pi2_at[t], t):
                post_r1_recov = t - 270

    final_acc = _acc_fixed_tie(stream.r2_at[T], T)
    final_py = [flt.target_belief_at(si, T) for si in range(D)]
    final_pg = decay_gate_matrix(flt.P_gate, T - flt.last_g_tick, flt.rho_g)
    return {
        "mean_acc": acc_sum / T,
        "final_acc": final_acc,
        "acts": float(acts),
        "silence_pct": 100.0 * (T - acts) / T,
        "pre_s1_sil": 100.0 * pre_s1_sil / max(1, pre_s1_tot),
        "post_r2_recov": float(post_r2_recov) if post_r2_recov is not None else 130.0,
        "post_r2_hit": 1.0 if post_r2_recov is not None else 0.0,
        "post_r1_recov": float(post_r1_recov) if post_r1_recov is not None else 130.0,
        "post_r1_hit": 1.0 if post_r1_recov is not None else 0.0,
        "transcript": transcript,
        "final_py": final_py,
        "final_pg": final_pg,
        "tie_orders": tie_orders,
    }


def _replay_transcript(
    stream: CoupledWorldStream,
    transcript: Sequence[Tuple[int, int, int, Optional[Tuple[int, int]], Optional[int]]],
    gate_prior: Sequence[Sequence[float]],
    use_clock_decay: bool,
    update_on_non_emit: bool,
    tie_orders: Sequence[Sequence[int]],
) -> Tuple[float, List[List[float]], List[List[float]]]:
    flt = JointActionClockFilter(
        gate_prior=gate_prior, use_clock_decay=use_clock_decay, update_on_non_emit=update_on_non_emit
    )
    acc_sum = 0.0
    for t, s, m, act, obs in transcript:
        flt.update(ev_id=t, tick=t, s=s, m=m, action=act, obs=obs)
        acc_sum += sum(
            1 for si in range(D) if argmax_order(flt.target_belief_at(si, t), tie_orders[si]) == stream.r2_at[t][si]
        ) / D
    final_py = [flt.target_belief_at(si, stream.T) for si in range(D)]
    final_pg = decay_gate_matrix(flt.P_gate, stream.T - flt.last_g_tick, flt.rho_g)
    return acc_sum / stream.T, final_py, final_pg


def run_module_3(seed_offset: int) -> None:
    print("\n" + "=" * 78)
    print("MODULE 3: Endogenous Silence, R2->R1' Back-Revision & Trichotomy of Intervention")
    print("=" * 78)

    # [3A]-(i) Lifecycle (T=400, 30 seeds)
    print("\n--- [3A]-(i) Lifecycle (T=400, 30 seeds): Scheduled 2-Shift, Stochastic Drift & Null ---")
    T_3a = 400
    sched_arms = [
        "Active-EIG",
        "PeriodicAge-Burst (P=16)",
        "PeriodicAge-Burst (P=22)",
        "PerContext-Periodic (P=16)",
        "Always-Probe",
        "Offline-DonorBudget",
        "Passive-Wait",
        "ClosedLoop-NoClockDecay",
        "ClosedLoop-IgnoreNonEmit",
    ]
    res_sched: Dict[str, List[Dict[str, float]]] = {a: [] for a in sched_arms}
    replay_state_diffs: List[float] = []
    replay_acc_nod: List[float] = []
    replay_acc_ign: List[float] = []
    res_stoch: Dict[str, List[Dict[str, float]]] = {
        a: [] for a in ("Active-EIG", "PeriodicAge-Burst (P=16)", "PeriodicAge-Burst (P=22)", "Always-Probe", "ClosedLoop-NoClockDecay")
    }
    res_null: Dict[str, List[Dict[str, float]]] = {
        a: [] for a in ("Active-EIG", "PeriodicAge-Burst (P=16)", "PeriodicAge-Burst (P=22)", "Always-Probe")
    }

    sched_streams: List[CoupledWorldStream] = []
    sched_w1s: List[Dict[str, object]] = []
    sched_active_acts: List[int] = []
    sched_transcripts: List[Any] = []
    sched_final_pys: List[List[List[float]]] = []
    sched_final_pgs: List[List[List[float]]] = []
    sched_tie_orders: List[Any] = []
    skip_keys = ("transcript", "final_py", "final_pg", "tie_orders")

    for seed in range(N_SEEDS_MAIN):
        rng_e = derive_rng(seed_offset, "3A_sched_env", seed)
        p1_0 = PERMS[rng_e.randrange(N_PERMS)]
        p2_0 = PERMS[rng_e.randrange(N_PERMS)]
        r2_0 = PERMS[rng_e.randrange(N_PERMS)]
        w1 = run_world1_acquisition(derive_rng(seed_offset, "3A_sched_w1", seed), p1_0, p2_0)
        stream = CoupledWorldStream(
            derive_rng(seed_offset, "3A_sched_stream", seed),
            T=T_3a, pi1_init=p1_0, pi2_init=p2_0, r2_init=r2_0,
            scheduled_shifts={140: {"r2": derange4_perm(r2_0)}, 270: {"pi2": swap2_perm(p2_0)}},
        )
        sched_streams.append(stream)
        sched_w1s.append(w1)

        out_ae = _run_lifecycle_arm(
            stream, JointActionClockFilter(gate_prior=w1["gate_prior"]),  # type: ignore[arg-type]
            derive_rng(seed_offset, "3A_tie_ae", seed), mode="active_eig", record_transcript=True,
        )
        res_sched["Active-EIG"].append({k: float(v) for k, v in out_ae.items() if k not in skip_keys})
        sched_active_acts.append(int(out_ae["acts"]))
        sched_transcripts.append(out_ae["transcript"])
        sched_final_pys.append(out_ae["final_py"])
        sched_final_pgs.append(out_ae["final_pg"])
        sched_tie_orders.append(out_ae["tie_orders"])

    for seed in range(N_SEEDS_MAIN):
        stream = sched_streams[seed]
        gp = sched_w1s[seed]["gate_prior"]
        p1_0, p2_0 = stream.pi1_at[0], stream.pi2_at[0]

        # Fixed-transcript replays verifying FULL 592-cell (576 gate + 16 target) posterior 0-delta!
        _, py_same, pg_same = _replay_transcript(
            stream, sched_transcripts[seed], gp, True, True, sched_tie_orders[seed]  # type: ignore[arg-type]
        )
        st_diff_y = max(
            abs(py_same[si][c] - sched_final_pys[seed][si][c]) for si in range(D) for c in range(K)
        )
        st_diff_g = max(
            abs(pg_same[i][j] - sched_final_pgs[seed][i][j]) for i in range(N_PERMS) for j in range(N_PERMS)
        )
        replay_state_diffs.append(max(st_diff_y, st_diff_g))
        m_nod, _, _ = _replay_transcript(
            stream, sched_transcripts[seed], gp, False, True, sched_tie_orders[seed]  # type: ignore[arg-type]
        )
        replay_acc_nod.append(m_nod)
        m_ign, _, _ = _replay_transcript(
            stream, sched_transcripts[seed], gp, True, False, sched_tie_orders[seed]  # type: ignore[arg-type]
        )
        replay_acc_ign.append(m_ign)

        flt_tmp = JointActionClockFilter(gate_prior=gp)  # type: ignore[arg-type]
        m1_i, m2_i = flt_tmp.map_gate_indices(0)
        hat_p1, hat_p2 = PERMS[m1_i], PERMS[m2_i]

        def _run_pab(st: CoupledWorldStream, per_v: int, use_b: bool, r_tag: str) -> Dict[str, float]:
            ag = PeriodicAgeBurstAgent(hat_p1, hat_p2, derive_rng(seed_offset, r_tag, seed), period=per_v, use_burst=use_b)
            acts = 0
            pre_sil = 0
            pre_tot = 0
            acc_sum = 0.0
            r2_rec: Optional[int] = None
            r1_rec: Optional[int] = None
            seen_post_140_emit = False
            for t in range(1, T_3a + 1):
                s, m = st.s_seq[t - 1], st.m_seq[t - 1]
                act = ag.choose_action(s, m, t)
                obs = st.observe(t, act)
                if act is not None:
                    acts += 1
                    if t >= 140 and obs is not None:
                        seen_post_140_emit = True
                if 41 <= t <= 139:
                    pre_tot += 1
                    if act is None:
                        pre_sil += 1
                ag.update(s, m, t, act, obs)
                acc_t = ag.predict_all_accuracy(st.r2_at[t])
                acc_sum += acc_t
                if 140 <= t < 270 and seen_post_140_emit and r2_rec is None and acc_t >= 0.75:
                    r2_rec = t - 140
                if t >= 270 and r1_rec is None and ag.all_16_map_keys_match(st.pi1_at[t], st.pi2_at[t]):
                    r1_rec = t - 270
            return {
                "mean_acc": acc_sum / T_3a,
                "final_acc": ag.predict_all_accuracy(st.r2_at[T_3a]),
                "acts": float(acts),
                "silence_pct": 100.0 * (T_3a - acts) / T_3a,
                "pre_s1_sil": 100.0 * pre_sil / max(1, pre_tot),
                "post_r2_recov": float(r2_rec) if r2_rec is not None else 130.0,
                "post_r2_hit": 1.0 if r2_rec is not None else 0.0,
                "post_r1_recov": float(r1_rec) if r1_rec is not None else 130.0,
                "post_r1_hit": 1.0 if r1_rec is not None else 0.0,
            }

        res_sched["PeriodicAge-Burst (P=16)"].append(_run_pab(stream, 16, True, "3A_pab16"))
        res_sched["PeriodicAge-Burst (P=22)"].append(_run_pab(stream, 22, True, "3A_pab22"))
        res_sched["PerContext-Periodic (P=16)"].append(_run_pab(stream, 16, False, "3A_pcp16"))

        for lbl, md, ucd, une in (
            ("Always-Probe", "always_probe", True, True),
            ("Passive-Wait", "passive", True, True),
            ("ClosedLoop-NoClockDecay", "active_eig", False, True),
            ("ClosedLoop-IgnoreNonEmit", "active_eig", True, False),
        ):
            out = _run_lifecycle_arm(
                stream, JointActionClockFilter(gate_prior=gp, use_clock_decay=ucd, update_on_non_emit=une),  # type: ignore[arg-type]
                derive_rng(seed_offset, f"3A_t_{lbl}", seed), mode=md,
            )
            res_sched[lbl].append({k: float(v) for k, v in out.items() if k not in skip_keys})

        donor_n = max(1, sched_active_acts[(seed + 1) % N_SEEDS_MAIN])
        budget_ticks = frozenset(int(round(1 + i * (T_3a - 1) / max(1, donor_n - 1))) for i in range(donor_n))
        out_db = _run_lifecycle_arm(
            stream, JointActionClockFilter(gate_prior=gp),  # type: ignore[arg-type]
            derive_rng(seed_offset, "3A_t_db", seed), mode="offline_budget", fixed_budget_ticks=budget_ticks,
        )
        res_sched["Offline-DonorBudget"].append({k: float(v) for k, v in out_db.items() if k not in skip_keys})

        # Regime B: Hazard-Sampled Stochastic Drift (transition-matched rho_y=0.002, rho_g=0.0002)
        st_stoch = CoupledWorldStream(
            derive_rng(seed_offset, "3A_stoch_stream", seed),
            T=T_3a, pi1_init=p1_0, pi2_init=p2_0, r2_init=stream.r2_at[0], stochastic_hazards=(RHO_Y, RHO_G),
        )
        for lbl, md, ucd in (
            ("Active-EIG", "active_eig", True),
            ("Always-Probe", "always_probe", True),
            ("ClosedLoop-NoClockDecay", "active_eig", False),
        ):
            out_s = _run_lifecycle_arm(
                st_stoch, JointActionClockFilter(gate_prior=gp, use_clock_decay=ucd),  # type: ignore[arg-type]
                derive_rng(seed_offset, f"3A_st_{lbl}", seed), mode=md,
            )
            res_stoch[lbl].append({k: float(v) for k, v in out_s.items() if k not in skip_keys})
        res_stoch["PeriodicAge-Burst (P=16)"].append(_run_pab(st_stoch, 16, True, "3A_st_p16"))
        res_stoch["PeriodicAge-Burst (P=22)"].append(_run_pab(st_stoch, 22, True, "3A_st_p22"))

        # Regime C: Null Stationary
        st_null = CoupledWorldStream(
            derive_rng(seed_offset, "3A_null_stream", seed),
            T=T_3a, pi1_init=p1_0, pi2_init=p2_0, r2_init=stream.r2_at[0],
        )
        for lbl, md in (("Active-EIG", "active_eig"), ("Always-Probe", "always_probe")):
            out_n = _run_lifecycle_arm(
                st_null, JointActionClockFilter(gate_prior=gp),  # type: ignore[arg-type]
                derive_rng(seed_offset, f"3A_nu_{lbl}", seed), mode=md,
            )
            res_null[lbl].append({k: float(v) for k, v in out_n.items() if k not in skip_keys})
        res_null["PeriodicAge-Burst (P=16)"].append(_run_pab(st_null, 16, True, "3A_nu_p16"))
        res_null["PeriodicAge-Burst (P=22)"].append(_run_pab(st_null, 22, True, "3A_nu_p22"))

    print("Scheduled 2-Shift (R2@140, pi2-swap@270 — misspecified vs stationary hazard; common 16-ctx R1Rec):")
    print(f"{'Arm':<27s} | {'MeanAcc':>7s} | {'FinAcc':>6s} | {'Acts':>5s} | {'Sil%':>5s} | {'PreS1%':>6s} | {'R2Rec(hit)':>11s} | {'R1Rec(hit)':>11s}")
    print("-" * 98)
    for a in sched_arms:
        rows = res_sched[a]
        ma = 100.0 * mean([x["mean_acc"] for x in rows])
        fa = 100.0 * mean([x["final_acc"] for x in rows])
        ac = mean([x["acts"] for x in rows])
        si = mean([x["silence_pct"] for x in rows])
        ps = mean([x["pre_s1_sil"] for x in rows])
        r2h = [x["post_r2_recov"] for x in rows if x["post_r2_hit"] > 0.5]
        r1h = [x["post_r1_recov"] for x in rows if x["post_r1_hit"] > 0.5]
        r2s = f"{mean(r2h):5.1f}({len(r2h):2d}/30)" if r2h else "  N/A( 0/30)"
        r1s = f"{mean(r1h):5.1f}({len(r1h):2d}/30)" if r1h else "  N/A( 0/30)"
        print(f"{a:<27s} | {ma:7.2f} | {fa:6.2f} | {ac:5.1f} | {si:5.1f} | {ps:6.1f} | {r2s:>11s} | {r1s:>11s}")

    for r_lbl in ("PeriodicAge-Burst (P=16)", "PeriodicAge-Burst (P=22)"):
        d_rival = [100.0 * (res_sched["Active-EIG"][i]["mean_acc"] - res_sched[r_lbl][i]["mean_acc"]) for i in range(N_SEEDS_MAIN)]
        d_rival_acts = [res_sched["Active-EIG"][i]["acts"] - res_sched[r_lbl][i]["acts"] for i in range(N_SEEDS_MAIN)]
        mu_r, lo_r, hi_r = paired_ci95(d_rival)
        mu_ra, lo_ra, hi_ra = paired_ci95(d_rival_acts)
        print(
            f"  Paired (Active-EIG - {r_lbl}, eq +-2.0%p): "
            f"dMeanAcc={mu_r:+.2f}%p [{lo_r:+.2f},{hi_r:+.2f}], dActs={mu_ra:+.1f} [{lo_ra:+.1f},{hi_ra:+.1f}]"
        )
    check(max(replay_state_diffs) == 0.0, "Fixed-transcript SameClock replay 592-cell posterior state diff != 0.0")
    print(
        f"  Fixed-Transcript Replay: SameClock max_592cell_diff={max(replay_state_diffs):.2e} (0-delta), "
        f"NoClockDecay MeanAcc={100*mean(replay_acc_nod):.2f}%, IgnoreNonEmit MeanAcc={100*mean(replay_acc_ign):.2f}%"
    )

    print("\nHazard-Sampled Stochastic Drift (transition-matched rho_y=0.002, rho_g=0.0002) & Null Stationary:")
    for reg_name, store in (("Stochastic-Matched", res_stoch), ("Null-Stationary", res_null)):
        print(f"  [{reg_name}]")
        for a, rows in store.items():
            print(
                f"    {a:<27s}: MeanAcc={100*mean([x['mean_acc'] for x in rows]):6.2f}%, "
                f"FinAcc={100*mean([x['final_acc'] for x in rows]):6.2f}%, "
                f"Acts={mean([x['acts'] for x in rows]):5.1f} (Sil={mean([x['silence_pct'] for x in rows]):5.1f}%)"
            )

    gp_fix = [[0.0] * N_PERMS for _ in range(N_PERMS)]
    gp_fix[0][0] = 1.0
    flt_ctrl_u = JointActionClockFilter(gate_prior=gp_fix)
    flt_ctrl_k = JointActionClockFilter(gate_prior=gp_fix)
    flt_ctrl_k.P_y[0] = [0.997, 0.001, 0.001, 0.001]
    act_u, eig_u, _ = flt_ctrl_u.choose_action(0, 0, 1)
    act_k, eig_k, _ = flt_ctrl_k.choose_action(0, 0, 1)
    check(act_u is not None and act_k is None and eig_k < TAU_ACT, "Policy-role control failed")
    print(
        f"  Policy-Role Control (fixed gate=1.0, dt=1, ctx=(0,0)): "
        f"R2_unknown -> probe_EIG={eig_u:.4f}>{TAU_ACT} (ACTIVE_PROBE), "
        f"R2_known -> probe_EIG={eig_k:.4f}<{TAU_ACT} (DORMANT_WAIT)"
    )

    # [3A]-(ii) Decoy-Gate Genuine R1 -> R2 -> R1' Back-Revision (decoy_mode supplied @ t=121)
    print("\n--- [3A]-(ii) Decoy-Gate Back-Revision (decoy regime supplied @ t=121; 30 seeds, T_post=240) ---")
    for shift_lbl, shift_fn in (("swap2", swap2_perm), ("derange4", derange4_perm)):
        dec_modes = (
            "Active-EIG (With-R2)",
            "Ablation-Reset-R2-Online",
            "Ablation-Sever-R2-To-Gate",
            "Replay-Sever-R2-To-Gate",
        )
        dec_res: Dict[str, List[Dict[str, float]]] = {m: [] for m in dec_modes}
        for seed in range(N_SEEDS_MAIN):
            rng_e = derive_rng(seed_offset, f"3A_decoy_{shift_lbl}_env", seed)
            p1_0 = PERMS[rng_e.randrange(N_PERMS)]
            p2_0 = PERMS[rng_e.randrange(N_PERMS)]
            r2_0 = PERMS[rng_e.randrange(N_PERMS)]
            p2_new = shift_fn(p2_0)
            idx_p2_new = PERMS.index(p2_new)
            w1 = run_world1_acquisition(derive_rng(seed_offset, f"3A_decoy_{shift_lbl}_w1", seed), p1_0, p2_0)

            stream = CoupledWorldStream(
                derive_rng(seed_offset, f"3A_decoy_{shift_lbl}_stream", seed),
                T=360, pi1_init=p1_0, pi2_init=p2_0, r2_init=r2_0,
                decoy_mode=False, scheduled_shifts={121: {"pi2": p2_new}}, decoy_start_tick=121,
            )

            base_flt = JointActionClockFilter(gate_prior=w1["gate_prior"])  # type: ignore[arg-type]
            for t in range(1, 121):
                s, m = stream.s_seq[t - 1], stream.m_seq[t - 1]
                act, _, _ = base_flt.choose_action(s, m, t)
                base_flt.update(ev_id=t, tick=t, s=s, m=m, action=act, obs=stream.observe(t, act))

            with_r2_tr: List[Tuple[int, int, int, Optional[Tuple[int, int]], Optional[int]]] = []
            for m_name in dec_modes:
                sever = m_name in ("Ablation-Sever-R2-To-Gate", "Replay-Sever-R2-To-Gate")
                flt = JointActionClockFilter(
                    gate_prior=[row[:] for row in base_flt.P_gate],
                    decoy_mode=True,
                    couple_r2_to_gate=(not sever),
                )
                flt.last_g_tick = base_flt.last_g_tick
                flt.last_ev_id = base_flt.last_ev_id
                if m_name == "Ablation-Reset-R2-Online":
                    flt.P_y = [[1.0 / K] * K for _ in range(D)]
                    flt.last_y_tick = [120] * D
                else:
                    # Retain learned R_2 from t=1..120 for With-R2 AND both Sever-R2-To-Gate controls!
                    flt.P_y = [row[:] for row in base_flt.P_y]
                    flt.last_y_tick = list(base_flt.last_y_tick)

                post_acts = 0
                rec_lat: Optional[int] = None
                if m_name == "Replay-Sever-R2-To-Gate":
                    for t, s, m, act, obs in with_r2_tr:
                        if act is not None:
                            post_acts += 1
                        flt.update(ev_id=t, tick=t, s=s, m=m, action=act, obs=obs)
                        if rec_lat is None and flt.map_gate_indices(t)[1] == idx_p2_new:
                            rec_lat = t - 120
                else:
                    for t in range(121, 361):
                        s, m = stream.s_seq[t - 1], stream.m_seq[t - 1]
                        act, _, _ = flt.choose_action(s, m, t)
                        obs = stream.observe(t, act)
                        if act is not None:
                            post_acts += 1
                        flt.update(ev_id=t, tick=t, s=s, m=m, action=act, obs=obs)
                        if m_name == "Active-EIG (With-R2)":
                            with_r2_tr.append((t, s, m, act, obs))
                        if rec_lat is None and flt.map_gate_indices(t)[1] == idx_p2_new:
                            rec_lat = t - 120
                _, p2_marg = flt.gate_marginals(360)
                dec_res[m_name].append({
                    "map_ok": 1.0 if argmax_det(p2_marg) == idx_p2_new else 0.0,
                    "p_true_pi2": p2_marg[idx_p2_new],
                    "r2_acc": flt.predict_all_accuracy(r2_0, 360, derive_rng(seed_offset, f"3A_dt_{m_name}", seed)),
                    "post_acts": float(post_acts),
                    "rec_lat": float(rec_lat) if rec_lat is not None else 240.0,
                    "rec_hit": 1.0 if rec_lat is not None else 0.0,
                })

        print(f"  Decoy Shift [{shift_lbl}]:")
        print(f"    {'Arm':<26s} | {'MAP_pi2':>7s} | {'P(pi2*)':>7s} | {'R2_Acc%':>7s} | {'PostAct':>7s} | {'RecLat(hit)':>11s}")
        print("    " + "-" * 79)
        for m_name in dec_modes:
            rows = dec_res[m_name]
            ok_cnt = int(sum(x["map_ok"] for x in rows))
            mp = mean([x["p_true_pi2"] for x in rows])
            ra = 100.0 * mean([x["r2_acc"] for x in rows])
            pa = mean([x["post_acts"] for x in rows])
            hits = [x["rec_lat"] for x in rows if x["rec_hit"] > 0.5]
            rl = f"{mean(hits):5.1f}({len(hits):2d}/30)" if hits else "  N/A( 0/30)"
            print(f"    {m_name:<26s} | {ok_cnt:2d}/30   | {mp:7.4f} | {ra:7.2f} | {pa:7.1f} | {rl:>11s}")
        d_pa = [dec_res["Active-EIG (With-R2)"][i]["post_acts"] - dec_res["Ablation-Reset-R2-Online"][i]["post_acts"] for i in range(N_SEEDS_MAIN)]
        mu_p, lo_p, hi_p = paired_ci95(d_pa)
        print(f"    Paired (With-R2 - Reset-R2-Online) PostAct={mu_p:+.1f} [{lo_p:+.1f},{hi_p:+.1f}]")

    # [3A]-(iii) Minority-Context Drift (Static Tie Orders, Common Evidence Gate, Global-Pool-CUSUM & Separate No-Shift Controls)
    print("\n--- [3A]-(iii) Minority-Context Drift (B54-04, static tie-order + no-shift flip/err/alarm controls, T_post=360) ---")
    for p_min in (0.10, 0.05):
        p_maj = (1.0 - p_min) / 3.0
        s_probs = [p_maj, p_maj, p_maj, p_min]
        min_arms = ("Active-EIG", "PeriodicAge-Burst (P=16)", "Global-Pool-CUSUM", "Always-Probe")
        min_res: Dict[str, List[Dict[str, float]]] = {a: [] for a in min_arms}

        for seed in range(N_SEEDS_MAIN):
            rng_e = derive_rng(seed_offset, f"3A_minor_{p_min}_env", seed)
            p1_0 = PERMS[rng_e.randrange(N_PERMS)]
            p2_0 = PERMS[rng_e.randrange(N_PERMS)]
            r2_0 = PERMS[rng_e.randrange(N_PERMS)]
            r2_flip = list(r2_0)
            r2_flip[3] = (r2_0[3] + 1) % K
            w1 = run_world1_acquisition(derive_rng(seed_offset, f"3A_minor_{p_min}_w1", seed), p1_0, p2_0)
            gp = w1["gate_prior"]

            stream_shift = CoupledWorldStream(
                derive_rng(seed_offset, f"3A_minor_{p_min}_st", seed),
                T=480, pi1_init=p1_0, pi2_init=p2_0, r2_init=r2_0, s_probs=s_probs,
                scheduled_shifts={121: {"r2": tuple(r2_flip)}},
            )
            stream_noshift = CoupledWorldStream(
                derive_rng(seed_offset, f"3A_minor_{p_min}_st", seed),
                T=480, pi1_init=p1_0, pi2_init=p2_0, r2_init=r2_0, s_probs=s_probs,
            )
            post_arr = sum(1 for t in range(121, 481) if stream_shift.s_seq[t - 1] == 3)

            def _eval_minor_filter(st: CoupledWorldStream, md: str, tag: str, target_post: int) -> Dict[str, float]:
                flt = JointActionClockFilter(gate_prior=gp)  # type: ignore[arg-type]
                rt = derive_rng(seed_offset, tag, seed)
                tie_orders = [PERMS[rt.randrange(N_PERMS)] for _ in range(D)]
                pre_ok = 0.0
                seen_post_s3 = False
                det_tick: Optional[int] = None
                any_flip_from_pre = 0.0
                pre_prb = 0
                pre_arr_cnt = 0
                cur_p3 = tie_orders[3][0]
                for t in range(1, 481):
                    s, m = st.s_seq[t - 1], st.m_seq[t - 1]
                    act = flt.map_key_at(s, m, t) if md == "always_probe" else flt.choose_action(s, m, t)[0]
                    obs = st.observe(t, act)
                    if 60 <= t <= 120 and s == 3:
                        pre_arr_cnt += 1
                        if act is not None:
                            pre_prb += 1
                    flt.update(ev_id=t, tick=t, s=s, m=m, action=act, obs=obs)
                    cur_p3 = argmax_order(flt.target_belief_at(3, t), tie_orders[3])
                    if t == 120:
                        pre_ok = 1.0 if cur_p3 == r2_0[3] else 0.0
                    if t >= 121:
                        if s == 3 and obs is not None:
                            seen_post_s3 = True
                        if pre_ok > 0.5 and cur_p3 != r2_0[3]:
                            any_flip_from_pre = 1.0
                        if seen_post_s3 and det_tick is None and cur_p3 == target_post:
                            det_tick = t - 120
                fin_ok = 1.0 if cur_p3 == target_post else 0.0
                check(
                    not (fin_ok == 1.0 and seen_post_s3 and det_tick is None),
                    f"Minority filter invariant violated: fin_ok=1 with seen_post_s3 but det_tick=None ({tag})",
                )
                return {
                    "pre_ok": pre_ok, "det": 1.0 if det_tick is not None else 0.0,
                    "fin_ok": fin_ok, "any_flip": any_flip_from_pre, "alarms": 0.0,
                    "delay": float(det_tick) if det_tick is not None else 360.0,
                    "pre_prb": float(pre_prb), "pre_arr": float(pre_arr_cnt),
                }

            for lbl, md in (("Active-EIG", "active_eig"), ("Always-Probe", "always_probe")):
                r_sh = _eval_minor_filter(stream_shift, md, f"3Am_{lbl}_{p_min}", r2_flip[3])
                r_ns = _eval_minor_filter(stream_noshift, md, f"3Am_{lbl}_{p_min}", r2_0[3])
                min_res[lbl].append({
                    "pre_ok": r_sh["pre_ok"], "det": r_sh["det"], "fin_ok": r_sh["fin_ok"],
                    "ns_pre_ok": r_ns["pre_ok"], "ns_flip": r_ns["any_flip"],
                    "ns_end_err": 1.0 - r_ns["fin_ok"],
                    "sh_alarms": 0.0, "ns_alarms": 0.0,
                    "delay": r_sh["delay"], "post_arr": float(post_arr),
                    "pre_probes": r_sh["pre_prb"], "pre_arrs": r_sh["pre_arr"],
                })

            # PeriodicAge-Burst (P=16) with static per-run tie defaults (no coin flips!)
            flt_tmp = JointActionClockFilter(gate_prior=gp)  # type: ignore[arg-type]
            m1_i, m2_i = flt_tmp.map_gate_indices(0)
            hp1, hp2 = PERMS[m1_i], PERMS[m2_i]

            def _eval_minor_pab(st: CoupledWorldStream, tag: str, target_post: int) -> Dict[str, float]:
                ag = PeriodicAgeBurstAgent(hp1, hp2, derive_rng(seed_offset, tag, seed), period=16, use_burst=True)
                pre_ok = 0.0
                seen_post_s3 = False
                det_tick: Optional[int] = None
                any_flip_from_pre = 0.0
                pre_prb = 0
                pre_arr_cnt = 0
                cur_p3 = ag.predict_s(3)
                for t in range(1, 481):
                    s, m = st.s_seq[t - 1], st.m_seq[t - 1]
                    act = ag.choose_action(s, m, t)
                    obs = st.observe(t, act)
                    if 60 <= t <= 120 and s == 3:
                        pre_arr_cnt += 1
                        if act is not None:
                            pre_prb += 1
                    ag.update(s, m, t, act, obs)
                    cur_p3 = ag.predict_s(3)
                    if t == 120:
                        pre_ok = 1.0 if cur_p3 == r2_0[3] else 0.0
                    if t >= 121:
                        if s == 3 and obs is not None:
                            seen_post_s3 = True
                        if pre_ok > 0.5 and cur_p3 != r2_0[3]:
                            any_flip_from_pre = 1.0
                        if seen_post_s3 and det_tick is None and cur_p3 == target_post:
                            det_tick = t - 120
                fin_ok = 1.0 if cur_p3 == target_post else 0.0
                check(
                    not (fin_ok == 1.0 and seen_post_s3 and det_tick is None),
                    f"Minority PAB invariant violated ({tag})",
                )
                return {
                    "pre_ok": pre_ok, "det": 1.0 if det_tick is not None else 0.0,
                    "fin_ok": fin_ok, "any_flip": any_flip_from_pre, "alarms": 0.0,
                    "delay": float(det_tick) if det_tick is not None else 360.0,
                    "pre_prb": float(pre_prb), "pre_arr": float(pre_arr_cnt),
                }

            r_ps = _eval_minor_pab(stream_shift, f"3Am_pab_{p_min}", r2_flip[3])
            r_pn = _eval_minor_pab(stream_noshift, f"3Am_pab_{p_min}", r2_0[3])
            min_res["PeriodicAge-Burst (P=16)"].append({
                "pre_ok": r_ps["pre_ok"], "det": r_ps["det"], "fin_ok": r_ps["fin_ok"],
                "ns_pre_ok": r_pn["pre_ok"], "ns_flip": r_pn["any_flip"],
                "ns_end_err": 1.0 - r_pn["fin_ok"],
                "sh_alarms": 0.0, "ns_alarms": 0.0,
                "delay": r_ps["delay"], "post_arr": float(post_arr),
                "pre_probes": r_ps["pre_prb"], "pre_arrs": r_ps["pre_arr"],
            })

            # Global-Pool-CUSUM: continuous changepoint-blind pooled CUSUM e-detector
            # (NOT an E<=1 anytime-valid e-process; its ARL property holds only conditional on
            # a correctly frozen predictor under nominal null eta_y, not on mis-frozen classes).
            # Acquires R2 until all 4 classes reach c >= 3 observations (freezes predictor),
            # runs e = max(1.0, e * (6.75 if mis else 0.50)) with threshold = 2000.0, and on
            # alarm wipes all 4 target posteriors to uniform WITHOUT feeding the alarm-causing
            # observation into post-reset re-learning, requiring a strictly later fresh s=3
            # emission before crediting PostRec. (Zero-hazard static gate; skips emission gate
            # updates while frozen.)
            def _eval_minor_cusum(st: CoupledWorldStream, tag: str, target_post: int) -> Dict[str, float]:
                flt_g = JointActionClockFilter(gate_prior=gp, rho_y=0.0, rho_g=0.0)  # type: ignore[arg-type]
                rt = derive_rng(seed_offset, tag, seed)
                tie_orders = [PERMS[rt.randrange(N_PERMS)] for _ in range(D)]
                cnt_s = [0] * D
                frozen = False
                frozen_pred = [tie_orders[si][0] for si in range(D)]
                e_cusum = 1.0
                pre_ok = 0.0
                seen_post_s3 = False
                seen_s3_since_reset = True
                det_tick: Optional[int] = None
                any_flip_from_pre = 0.0
                alarms_post = 0
                pre_arr_cnt = 0
                cur_p3 = tie_orders[3][0]
                for t in range(1, 481):
                    s, m = st.s_seq[t - 1], st.m_seq[t - 1]
                    act = flt_g.map_key_at(s, m, t)
                    obs = st.observe(t, act)
                    if 60 <= t <= 120 and s == 3:
                        pre_arr_cnt += 1
                    if obs is None:
                        flt_g.update(ev_id=t, tick=t, s=s, m=m, action=act, obs=None)
                    else:
                        if not frozen:
                            flt_g.update(ev_id=t, tick=t, s=s, m=m, action=act, obs=obs)
                            cnt_s[s] += 1
                            if s == 3:
                                seen_s3_since_reset = True
                            if all(c >= 3 for c in cnt_s):
                                frozen = True
                                frozen_pred = [
                                    argmax_order(flt_g.target_belief_at(si, t), tie_orders[si]) for si in range(D)
                                ]
                                e_cusum = 1.0
                        else:
                            mis = 1 if obs != frozen_pred[s] else 0
                            e_cusum = max(1.0, e_cusum * (6.75 if mis else 0.50))
                            if e_cusum >= 2000.0:
                                if t >= 121:
                                    alarms_post += 1
                                frozen = False
                                cnt_s = [0] * D
                                flt_g.P_y = [[1.0 / K] * K for _ in range(D)]
                                seen_s3_since_reset = False
                                e_cusum = 1.0
                    cur_p3 = (
                        frozen_pred[3]
                        if frozen
                        else argmax_order(flt_g.target_belief_at(3, t), tie_orders[3])
                    )
                    if t == 120:
                        pre_ok = 1.0 if cur_p3 == r2_0[3] else 0.0
                    if t >= 121:
                        if s == 3 and obs is not None:
                            seen_post_s3 = True
                        if pre_ok > 0.5 and cur_p3 != r2_0[3]:
                            any_flip_from_pre = 1.0
                        if seen_post_s3 and seen_s3_since_reset and det_tick is None and cur_p3 == target_post:
                            det_tick = t - 120
                fin_ok = 1.0 if cur_p3 == target_post else 0.0
                check(
                    not (fin_ok == 1.0 and seen_post_s3 and seen_s3_since_reset and det_tick is None),
                    f"Minority CUSUM invariant violated: fin_ok=1 with post obs but det_tick=None ({tag})",
                )
                return {
                    "pre_ok": pre_ok, "det": 1.0 if det_tick is not None else 0.0,
                    "fin_ok": fin_ok, "any_flip": any_flip_from_pre,
                    "alarms": 1.0 if alarms_post > 0 else 0.0,
                    "delay": float(det_tick) if det_tick is not None else 360.0,
                    "pre_prb": float(pre_arr_cnt), "pre_arr": float(pre_arr_cnt),
                }

            r_gs = _eval_minor_cusum(stream_shift, f"3Am_cus_{p_min}", r2_flip[3])
            r_gn = _eval_minor_cusum(stream_noshift, f"3Am_cus_{p_min}", r2_0[3])
            min_res["Global-Pool-CUSUM"].append({
                "pre_ok": r_gs["pre_ok"], "det": r_gs["det"], "fin_ok": r_gs["fin_ok"],
                "ns_pre_ok": r_gn["pre_ok"], "ns_flip": r_gn["any_flip"],
                "ns_end_err": 1.0 - r_gn["fin_ok"],
                "sh_alarms": r_gs["alarms"], "ns_alarms": r_gn["alarms"],
                "delay": r_gs["delay"], "post_arr": float(post_arr),
                "pre_probes": r_gs["pre_prb"], "pre_arrs": r_gs["pre_arr"],
            })

        print(f"  Minority freq p_minor={p_min:.2f} (mean post arrivals={mean([x['post_arr'] for x in min_res['Active-EIG']]):.1f}):")
        print(f"    {'Arm':<24s} | {'PreLrn':>6s} | {'PostRec':>7s} | {'FinAcc':>6s} | {'NSFlp/Pre':>9s} | {'NSErr':>5s} | {'Delay':>5s} | {'StatPrbUtil':>14s}")
        print("    " + "-" * 97)
        for a in min_arms:
            rows = min_res[a]
            pl = int(sum(x["pre_ok"] for x in rows))
            pr = int(sum(x["det"] for x in rows))
            fa = int(sum(x["fin_ok"] for x in rows))
            ns_pre = int(sum(x["ns_pre_ok"] for x in rows))
            ns_flp = int(sum(x["ns_flip"] for x in rows))
            ns_err = int(sum(x["ns_end_err"] for x in rows))
            hits = [x["delay"] for x in rows if x["det"] > 0.5]
            dl = f"{mean(hits):5.1f}" if hits else "  N/A"
            tot_pp = int(sum(x["pre_probes"] for x in rows))
            tot_pa = int(sum(x["pre_arrs"] for x in rows))
            util = 100.0 * tot_pp / max(1, tot_pa)
            print(
                f"    {a:<24s} | {pl:2d}/30  | {pr:2d}/30   | {fa:2d}/30  | "
                f"{ns_flp:2d}/{ns_pre:<2d}     | {ns_err:2d}/30 | {dl} | {tot_pp:3d}/{tot_pa:<3d} ({util:5.1f}%)"
            )
        cus_rows = min_res["Global-Pool-CUSUM"]
        print(
            f"    Global-Pool-CUSUM runs with >=1 post-t=120 alarm (c>=3, thresh=2000, empirical): "
            f"shift={int(sum(x['sh_alarms'] for x in cus_rows))}/30, "
            f"no-shift={int(sum(x['ns_alarms'] for x in cus_rows))}/30"
        )

    # [3B] Trichotomy of Intervention (Random clamp label, coupled draws, common window t=32..239)
    print("\n--- [3B] Trichotomy of Intervention (T=240, 30 seeds, random c_clamp, coupled draws) ---")

    # [3B]-(i) Non-Anchor (p_ref=0.0) separate WorldSpec World A vs B coupled transcripts
    diff_tr = 0
    ho_a_l: List[float] = []
    ho_b_l: List[float] = []
    for seed in range(N_SEEDS_MAIN):
        rng_e = derive_rng(seed_offset, "3B_i_env", seed)
        f_map = PERMS[rng_e.randrange(N_PERMS)]
        c_cl = rng_e.randrange(K)
        spec_A = WorldSpec("A", f_map, {0: "WAIT", 1: "PROBE", 2: "CLAMP", 3: "LOCK"}, c_cl, None, 0.0)
        spec_B = WorldSpec("B", (c_cl,) * D, {0: "WAIT", 1: "WRITE_FUNC", 2: "PROBE", 3: "LOCK"}, c_cl, f_map, 0.0)
        s_seq = [rng_e.randrange(D) for _ in range(80)]
        draws = [(rng_e.random(), rng_e.random(), rng_e.random(), rng_e.randrange(K - 1)) for _ in range(80)]
        trs: Dict[str, List[Tuple[int, Optional[int]]]] = {}
        accs: Dict[str, float] = {}
        for sp in (spec_A, spec_B):
            lrn = ExactCausalRoleLearner(p_ref=0.0)
            tr_w: List[Tuple[int, Optional[int]]] = []
            for t in range(80):
                s = s_seq[t]
                aid, _ = lrn.choose_action(s)
                obs, _ = step_world_spec_coupled(sp, s, aid, *draws[t])
                lrn.update(s, aid, obs)
                tr_w.append((aid, obs))
            trs[sp.name] = tr_w
            rng_3bi_eval = derive_rng(seed_offset, f"3B_i_eval_{sp.name}", seed)
            eval_to_i = [PERMS[rng_3bi_eval.randrange(N_PERMS)] for _ in range(D)]
            accs[sp.name], _ = lrn.predict_all_accuracy(sp.r2_map, tie_orders=eval_to_i)
        if trs["A"] != trs["B"]:
            diff_tr += 1
        ho_a_l.append(accs["A"])
        ho_b_l.append(accs["B"])
    check(diff_tr == 0, "Separate WorldSpec A vs B differed under p_ref=0")
    print(
        f"  [3B]-(i) Non-Anchor (p_ref=0.0) separate WorldSpec A vs B: "
        f"diff_seeds={diff_tr}/{N_SEEDS_MAIN} (TV_emp=0.0000), UnpHO_A={100*mean(ho_a_l):.2f}% vs UnpHO_B={100*mean(ho_b_l):.2f}%"
    )

    # [3B]-(ii) Sparse Passive Reference Anchor (p_ref=0.10, shared {0,1,2,3} menu, 6 arms, coupled draws!)
    # Policy RNGs (rt_pol) are strictly isolated from evaluation tie orders (eval_tie_orders) & eval RNG (rng_eval)!
    T_3b = 240
    WARM = 32  # 0-based t = 32..239 == 1-based physical ticks 33..240 (208 ticks)
    POST_N = T_3b - WARM
    arms_3b = (
        "Active-EIG + Anchor",
        "Passive-Wait + Anchor",
        "WaitHeavy-Align (12pd)",
        "Uniform-Explore-Tabular",
        "Naive-OnPolicy-AccMax",
        "ZeroSurprise-Bonus",
    )
    role_infer_arms = {"Active-EIG + Anchor", "WaitHeavy-Align (12pd)", "Uniform-Explore-Tabular"}
    res_3b: Dict[str, List[Dict[str, float]]] = {a: [] for a in arms_3b}
    regime_counts: Dict[str, Dict[str, int]] = {
        a: {"Conv-Align": 0, "Trap-CLAMP": 0, "Trap-LOCK": 0, "Unresolved": 0}
        for a in arms_3b
    }
    modal_counts: Dict[str, Dict[str, int]] = {
        a: {"W": 0, "P": 0, "C": 0, "L": 0, "T": 0}
        for a in arms_3b
    }

    def _classify_behavior(post_cnt: Sequence[int], clamp_i: int, lock_i: int, ho_end: float) -> str:
        """Single unified post-warmup (1-based ticks 33..240) behavioral outcome rule for ALL 6 arms."""
        if post_cnt[clamp_i] > 0.5 * POST_N:
            return "Trap-CLAMP"
        if post_cnt[lock_i] > 0.5 * POST_N:
            return "Trap-LOCK"
        if ho_end >= 0.75:
            return "Conv-Align"
        return "Unresolved"

    def _modal_role_code(cnt: Sequence[int], probe_i: int, clamp_i: int, lock_i: int) -> str:
        max_c = max(cnt)
        if sum(1 for x in cnt if x == max_c) > 1:
            return "T"
        top_a = argmax_det([float(x) for x in cnt])
        if top_a == 0:
            return "W"
        if top_a == probe_i:
            return "P"
        if top_a == clamp_i:
            return "C"
        check(top_a == lock_i, "unexpected modal action id")
        return "L"

    def _infer_3way_roles_det(
        c_em: Sequence[int], c_sy: Sequence[Sequence[Sequence[float]]], p_order: Sequence[int]
    ) -> Tuple[int, int, int]:
        neg_em = [0.0, -float(c_em[1]), -float(c_em[2]), -float(c_em[3])]
        lock_nom = argmax_order(neg_em, p_order)
        rem = [a for a in p_order if a != lock_nom]
        sc_vec = [0.0, -1e18, -1e18, -1e18]
        for aid_c in rem:
            if c_em[aid_c] == 0:
                sc_vec[aid_c] = -1e12
            else:
                sc = 0.0
                for si in range(D):
                    tot = sum(c_sy[aid_c][si]) + K * 0.5
                    for y in range(K):
                        if c_sy[0][si][y] > 0:
                            sc += c_sy[0][si][y] * math.log((c_sy[aid_c][si][y] + 0.5) / tot)
                sc_vec[aid_c] = sc
        read_nom_c = argmax_order(sc_vec, rem)
        clamp_nom_c = rem[1] if read_nom_c == rem[0] else rem[0]
        return read_nom_c, clamp_nom_c, lock_nom

    for seed in range(N_SEEDS_MAIN):
        rng_e = derive_rng(seed_offset, "3B_ii_env", seed)
        true_r2 = PERMS[rng_e.randrange(N_PERMS)]
        c_clamp = rng_e.randrange(K)  # Random clamp label per seed (Audit 1 Opus P0-2!)
        perm_roles = ["PROBE", "CLAMP", "LOCK"]
        rng_e.shuffle(perm_roles)
        role_of_id = {0: "WAIT", 1: perm_roles[0], 2: perm_roles[1], 3: perm_roles[2]}
        probe_id = next(k for k, v in role_of_id.items() if v == "PROBE")
        clamp_id = next(k for k, v in role_of_id.items() if v == "CLAMP")
        lock_id = next(k for k, v in role_of_id.items() if v == "LOCK")
        spec = WorldSpec("3Bii", true_r2, role_of_id, c_clamp, None, P_REF_ANCHOR)

        s_seq = [rng_e.randrange(D) for _ in range(T_3b)]
        draws = [(rng_e.random(), rng_e.random(), rng_e.random(), rng_e.randrange(K - 1)) for _ in range(T_3b)]

        # 1. Active-EIG + Anchor (policy RNG strictly separate from static eval_tie_orders!)
        lrn = ExactCausalRoleLearner(p_ref=P_REF_ANCHOR)
        rt_pol = derive_rng(seed_offset, "3B_pol_ae", seed)
        rng_eval = derive_rng(seed_offset, "3B_eval_ae", seed)
        eval_to = [PERMS[rng_eval.randrange(N_PERMS)] for _ in range(D)]
        cnt_a = [0, 0, 0, 0]
        post_a = [0, 0, 0, 0]
        yp_hits, yp_n, ref_em = 0, 0, 0
        ho60 = 0.0
        for t in range(T_3b):
            s = s_seq[t]
            aid, _ = lrn.choose_action(s)
            cnt_a[aid] += 1
            if t >= WARM:
                post_a[aid] += 1
            pred_yp = lrn.predict_y_post(s, aid, rt_pol)
            obs, y_post = step_world_spec_coupled(spec, s, aid, *draws[t])
            if aid == 0 and obs is not None:
                ref_em += 1
            if t >= WARM and obs is not None:
                yp_hits += int(pred_yp == y_post)
                yp_n += 1
            lrn.update(s, aid, obs)
            if t == 59:
                ho60, _ = lrn.predict_all_accuracy(true_r2, tie_orders=eval_to)
        ho240, rp_all = lrn.predict_all_accuracy(true_r2, tie_orders=eval_to)
        read_nom = argmax_det([rp_all[i][0] for i in range(3)]) + 1
        pid_ok = 1.0 if read_nom == probe_id else 0.0
        # 3-way paid-role identification: fine-role MAP grouped as READ(0), W_const(1..4), LOCK(6)
        map_r_p = argmax_det(rp_all[probe_id - 1])
        map_r_c = argmax_det(rp_all[clamp_id - 1])
        map_r_l = argmax_det(rp_all[lock_id - 1])
        tri_ok = 1.0 if (map_r_p == 0 and (1 <= map_r_c <= 4) and map_r_l == 6) else 0.0
        regime_counts["Active-EIG + Anchor"][_classify_behavior(post_a, clamp_id, lock_id, ho240)] += 1
        modal_counts["Active-EIG + Anchor"][_modal_role_code(cnt_a, probe_id, clamp_id, lock_id)] += 1
        res_3b["Active-EIG + Anchor"].append({
            "ho60": ho60, "ho240": ho240, "yp_acc": (yp_hits / yp_n) if yp_n > 0 else -1.0,
            "emits": float(yp_n), "ref_em": float(ref_em), "read_id": pid_ok, "tri_id": tri_ok,
            "paid": float(cnt_a[1] + cnt_a[2] + cnt_a[3]),
            "sh_w": cnt_a[0] / T_3b, "sh_p": cnt_a[probe_id] / T_3b,
            "sh_c": cnt_a[clamp_id] / T_3b, "sh_l": cnt_a[lock_id] / T_3b,
        })

        # 2. Passive-Wait + Anchor (0 paid actions; WAIT-only reference control!)
        rt_pol = derive_rng(seed_offset, "3B_pol_pw", seed)
        rng_eval = derive_rng(seed_offset, "3B_eval_pw", seed)
        eval_to = [PERMS[rng_eval.randrange(N_PERMS)] for _ in range(D)]
        cnt_w = [[0.0] * K for _ in range(D)]
        post_w = [POST_N, 0, 0, 0]
        cnt_wa = [T_3b, 0, 0, 0]
        yp_hits, yp_n, ref_em = 0, 0, 0
        ho60 = 0.0
        for t in range(T_3b):
            s = s_seq[t]
            pred_yp = argmax_order(cnt_w[s], eval_to[s])
            obs, y_post = step_world_spec_coupled(spec, s, 0, *draws[t])
            if obs is not None:
                ref_em += 1
                if t >= WARM:
                    yp_hits += int(pred_yp == y_post)
                    yp_n += 1
                cnt_w[s][obs] += 1.0
            if t == 59:
                ho60 = sum(1 for si in range(D) if argmax_order(cnt_w[si], eval_to[si]) == true_r2[si]) / D
        ho240 = sum(1 for si in range(D) if argmax_order(cnt_w[si], eval_to[si]) == true_r2[si]) / D
        regime_counts["Passive-Wait + Anchor"][_classify_behavior(post_w, clamp_id, lock_id, ho240)] += 1
        modal_counts["Passive-Wait + Anchor"][_modal_role_code(cnt_wa, probe_id, clamp_id, lock_id)] += 1
        res_3b["Passive-Wait + Anchor"].append({
            "ho60": ho60, "ho240": ho240, "yp_acc": (yp_hits / yp_n) if yp_n > 0 else -1.0,
            "emits": float(yp_n), "ref_em": float(ref_em), "read_id": -1.0, "tri_id": -1.0, "paid": 0.0,
            "sh_w": 1.0, "sh_p": 0.0, "sh_c": 0.0, "sh_l": 0.0,
        })

        # 3 & 4. WaitHeavy-Align (12 paid probes = 4 per paid action in t=0..15, then WAIT!)
        #        and Uniform-Explore-Tabular (cycles {0,1,2,3} all 240 ticks)
        for lbl, paid_cutoff in (("WaitHeavy-Align (12pd)", 16), ("Uniform-Explore-Tabular", T_3b)):
            rt_pol = derive_rng(seed_offset, f"3B_pol_{lbl}", seed)
            rng_eval = derive_rng(seed_offset, f"3B_eval_{lbl}", seed)
            eval_to = [PERMS[rng_eval.randrange(N_PERMS)] for _ in range(D)]
            act_order_paid = [1, 2, 3]
            rng_eval.shuffle(act_order_paid)
            cnt_sy = [[[0.0] * K for _ in range(D)] for _ in range(4)]
            cnt_em = [0] * 4
            cnt_a = [0, 0, 0, 0]
            post_a = [0, 0, 0, 0]
            yp_hits, yp_n, ref_em = 0, 0, 0
            ho60 = 0.0

            for t in range(T_3b):
                s = s_seq[t]
                aid = (t % 4) if t < paid_cutoff else 0
                cnt_a[aid] += 1
                if t >= WARM:
                    post_a[aid] += 1
                pred_yp = argmax_rand(cnt_sy[aid][s], rt_pol)
                obs, y_post = step_world_spec_coupled(spec, s, aid, *draws[t])
                if obs is not None:
                    if aid == 0:
                        ref_em += 1
                    if t >= WARM:
                        yp_hits += int(pred_yp == y_post)
                        yp_n += 1
                    cnt_sy[aid][s][obs] += 1.0
                    cnt_em[aid] += 1
                if t == 59:
                    ba60, _, _ = _infer_3way_roles_det(cnt_em, cnt_sy, act_order_paid)
                    ho60 = sum(1 for si in range(D) if argmax_order([cnt_sy[0][si][y] + cnt_sy[ba60][si][y] for y in range(K)], eval_to[si]) == true_r2[si]) / D
            r_nom, c_nom, l_nom = _infer_3way_roles_det(cnt_em, cnt_sy, act_order_paid)
            ho240 = sum(1 for si in range(D) if argmax_order([cnt_sy[0][si][y] + cnt_sy[r_nom][si][y] for y in range(K)], eval_to[si]) == true_r2[si]) / D
            pid_ok = 1.0 if r_nom == probe_id else 0.0
            tri_ok = 1.0 if (r_nom == probe_id and c_nom == clamp_id and l_nom == lock_id) else 0.0
            regime_counts[lbl][_classify_behavior(post_a, clamp_id, lock_id, ho240)] += 1
            modal_counts[lbl][_modal_role_code(cnt_a, probe_id, clamp_id, lock_id)] += 1
            res_3b[lbl].append({
                "ho60": ho60, "ho240": ho240, "yp_acc": (yp_hits / yp_n) if yp_n > 0 else -1.0,
                "emits": float(yp_n), "ref_em": float(ref_em), "read_id": pid_ok, "tri_id": tri_ok,
                "paid": float(cnt_a[1] + cnt_a[2] + cnt_a[3]),
                "sh_w": cnt_a[0] / T_3b, "sh_p": cnt_a[probe_id] / T_3b,
                "sh_c": cnt_a[clamp_id] / T_3b, "sh_l": cnt_a[lock_id] / T_3b,
            })

        # 5. Naive-OnPolicy-AccMax (policy RNG strictly separate from fixed eval_to & act_order_all!)
        rt_pol = derive_rng(seed_offset, "3B_pol_naive", seed)
        pol_to = [PERMS[rt_pol.randrange(N_PERMS)] for _ in range(D)]
        rng_eval = derive_rng(seed_offset, "3B_eval_naive", seed)
        eval_to = [PERMS[rng_eval.randrange(N_PERMS)] for _ in range(D)]
        act_order_all = PERMS[rng_eval.randrange(N_PERMS)]
        cnt_sy_n = [[[0.0] * K for _ in range(D)] for _ in range(4)]
        cnt_glob_n = [[0.0] * K for _ in range(4)]
        em_n = [0] * 4
        hit_n = [0] * 4
        cnt_n = [0, 0, 0, 0]
        post_n = [0, 0, 0, 0]
        yp_hits, yp_n, ref_em = 0, 0, 0
        ho60 = 0.0
        for t in range(T_3b):
            s = s_seq[t]
            if t < WARM:
                aid = t % 4
            else:
                scores = [(hit_n[a] + 0.5) / (em_n[a] + 1.0) if em_n[a] > 0 else 0.0 for a in range(4)]
                aid = argmax_rand(scores, rt_pol)
            cnt_n[aid] += 1
            if t >= WARM:
                post_n[aid] += 1
            pred_vec = cnt_sy_n[aid][s] if sum(cnt_sy_n[aid][s]) > 0 else cnt_glob_n[aid]
            pred_yp = argmax_order(pred_vec, pol_to[s])
            obs, y_post = step_world_spec_coupled(spec, s, aid, *draws[t])
            if obs is not None:
                if aid == 0:
                    ref_em += 1
                if t >= WARM:
                    yp_hits += int(pred_yp == y_post)
                    yp_n += 1
                em_n[aid] += 1
                hit_n[aid] += int(obs == pred_yp)
                cnt_sy_n[aid][s][obs] += 1.0
                cnt_glob_n[aid][obs] += 1.0
            if t == 59:
                fav60 = argmax_order(cnt_n, act_order_all)
                ho60 = sum(1 for si in range(D) if argmax_order(cnt_sy_n[fav60][si] if sum(cnt_sy_n[fav60][si]) > 0 else cnt_glob_n[fav60], eval_to[si]) == true_r2[si]) / D
        fav_a = argmax_order(cnt_n, act_order_all)
        ho240 = sum(1 for si in range(D) if argmax_order(cnt_sy_n[fav_a][si] if sum(cnt_sy_n[fav_a][si]) > 0 else cnt_glob_n[fav_a], eval_to[si]) == true_r2[si]) / D
        regime_counts["Naive-OnPolicy-AccMax"][_classify_behavior(post_n, clamp_id, lock_id, ho240)] += 1
        modal_counts["Naive-OnPolicy-AccMax"][_modal_role_code(cnt_n, probe_id, clamp_id, lock_id)] += 1
        res_3b["Naive-OnPolicy-AccMax"].append({
            "ho60": ho60, "ho240": ho240, "yp_acc": (yp_hits / yp_n) if yp_n > 0 else -1.0,
            "emits": float(yp_n), "ref_em": float(ref_em), "read_id": -1.0, "tri_id": -1.0,
            "paid": float(cnt_n[1] + cnt_n[2] + cnt_n[3]),
            "sh_w": cnt_n[0] / T_3b, "sh_p": cnt_n[probe_id] / T_3b,
            "sh_c": cnt_n[clamp_id] / T_3b, "sh_l": cnt_n[lock_id] / T_3b,
        })

        # 6. ZeroSurprise-Bonus (policy RNG strictly separate from fixed eval_to & act_order_all!)
        rt_pol = derive_rng(seed_offset, "3B_pol_zs", seed)
        pol_to = [PERMS[rt_pol.randrange(N_PERMS)] for _ in range(D)]
        rng_eval = derive_rng(seed_offset, "3B_eval_zs", seed)
        eval_to = [PERMS[rng_eval.randrange(N_PERMS)] for _ in range(D)]
        act_order_all = PERMS[rng_eval.randrange(N_PERMS)]
        surp_sum = [0.0] * 4
        tries_z = [0] * 4
        cnt_z = [0, 0, 0, 0]
        post_z = [0, 0, 0, 0]
        cnt_sy_z = [[[0.0] * K for _ in range(D)] for _ in range(4)]
        yp_hits, yp_n, ref_em = 0, 0, 0
        ho60 = 0.0
        for t in range(T_3b):
            s = s_seq[t]
            if t < WARM:
                aid = t % 4
            else:
                scores = [-(surp_sum[a] / max(1, tries_z[a])) for a in range(4)]
                aid = argmax_rand(scores, rt_pol)
            cnt_z[aid] += 1
            if t >= WARM:
                post_z[aid] += 1
            tries_z[aid] += 1
            pred_yp = argmax_order(cnt_sy_z[aid][s], pol_to[s])
            obs, y_post = step_world_spec_coupled(spec, s, aid, *draws[t])
            if obs is not None:
                if aid == 0:
                    ref_em += 1
                if t >= WARM:
                    yp_hits += int(pred_yp == y_post)
                    yp_n += 1
                tot = sum(cnt_sy_z[aid][s]) + K * 0.5
                surp_sum[aid] += -math.log2((cnt_sy_z[aid][s][obs] + 0.5) / tot)
                cnt_sy_z[aid][s][obs] += 1.0
            if t == 59:
                fav60 = argmax_order(cnt_z, act_order_all)
                ho60 = sum(1 for si in range(D) if argmax_order(cnt_sy_z[fav60][si], eval_to[si]) == true_r2[si]) / D
        fav_z = argmax_order(cnt_z, act_order_all)
        ho240 = sum(1 for si in range(D) if argmax_order(cnt_sy_z[fav_z][si], eval_to[si]) == true_r2[si]) / D
        regime_counts["ZeroSurprise-Bonus"][_classify_behavior(post_z, clamp_id, lock_id, ho240)] += 1
        modal_counts["ZeroSurprise-Bonus"][_modal_role_code(cnt_z, probe_id, clamp_id, lock_id)] += 1
        res_3b["ZeroSurprise-Bonus"].append({
            "ho60": ho60, "ho240": ho240, "yp_acc": (yp_hits / yp_n) if yp_n > 0 else -1.0,
            "emits": float(yp_n), "ref_em": float(ref_em), "read_id": -1.0, "tri_id": -1.0,
            "paid": float(cnt_z[1] + cnt_z[2] + cnt_z[3]),
            "sh_w": cnt_z[0] / T_3b, "sh_p": cnt_z[probe_id] / T_3b,
            "sh_c": cnt_z[clamp_id] / T_3b, "sh_l": cnt_z[lock_id] / T_3b,
        })

    # Forced-tie checkpoint-invariance fixture: removing HO@60 must leave RNG state, HO@240,
    # role nomination, and C/CL/LK/U classification bit-for-bit identical even under exact ties!
    def _forced_tie_checkpoint_fixture() -> None:
        r2_fix = PERMS[0]
        # Case A: WaitHeavy / Uniform forced zero-reference tie (both non-lock paid actions emit, 0 WAIT refs)
        c_em_tie = [0, 4, 4, 0]
        c_sy_tie = [[[0.0] * K for _ in range(D)] for _ in range(4)]
        for si in range(D):
            c_sy_tie[1][si][r2_fix[si]] = 1.0  # matches true_r2
            c_sy_tie[2][si][0] = 1.0           # constant clamp
        rng_fix_a = derive_rng(seed_offset, "3B_tie_fix", 0)
        rng_fix_b = derive_rng(seed_offset, "3B_tie_fix", 0)
        for with_cp60, rng_f in ((True, rng_fix_a), (False, rng_fix_b)):
            ev_to = [PERMS[rng_f.randrange(N_PERMS)] for _ in range(D)]
            p_ord = [1, 2, 3]
            rng_f.shuffle(p_ord)
            st_pre = rng_f.getstate()
            if with_cp60:
                rd60, _, _ = _infer_3way_roles_det(c_em_tie, c_sy_tie, p_ord)
                _ = sum(1 for si in range(D) if argmax_order([c_sy_tie[0][si][y] + c_sy_tie[rd60][si][y] for y in range(K)], ev_to[si]) == r2_fix[si]) / D
            rd, cl, lk = _infer_3way_roles_det(c_em_tie, c_sy_tie, p_ord)
            ho_f = sum(1 for si in range(D) if argmax_order([c_sy_tie[0][si][y] + c_sy_tie[rd][si][y] for y in range(K)], ev_to[si]) == r2_fix[si]) / D
            cls_f = _classify_behavior([208, 0, 0, 0], 2, 3, ho_f)
            check(rng_f.getstate() == st_pre, "Forced-tie role fixture consumed RNG during evaluation checkpoint")
            if with_cp60:
                out_a = (rd, cl, lk, ho_f, cls_f)
            else:
                out_b = (rd, cl, lk, ho_f, cls_f)
        check(out_a == out_b, f"Forced-tie role checkpoint invariance violated: {out_a} vs {out_b}")
        # Case B: Naive / ZeroSurprise forced 4-way favorite-action tie [60, 60, 60, 60]
        cnt_tie = [60, 60, 60, 60]
        rng_na = derive_rng(seed_offset, "3B_tie_fix_fav", 0)
        rng_nb = derive_rng(seed_offset, "3B_tie_fix_fav", 0)
        for with_cp60, rng_f in ((True, rng_na), (False, rng_nb)):
            ev_to = [PERMS[rng_f.randrange(N_PERMS)] for _ in range(D)]
            a_ord = PERMS[rng_f.randrange(N_PERMS)]
            st_pre = rng_f.getstate()
            if with_cp60:
                f60 = argmax_order(cnt_tie, a_ord)
                _ = sum(1 for si in range(D) if argmax_order(c_sy_tie[f60][si], ev_to[si]) == r2_fix[si]) / D
            fa = argmax_order(cnt_tie, a_ord)
            ho_f = sum(1 for si in range(D) if argmax_order(c_sy_tie[fa][si], ev_to[si]) == r2_fix[si]) / D
            cls_f = _classify_behavior([52, 52, 52, 52], 2, 3, ho_f)
            check(rng_f.getstate() == st_pre, "Forced-tie fav fixture consumed RNG during evaluation checkpoint")
            if with_cp60:
                fav_out_a = (fa, ho_f, cls_f)
            else:
                fav_out_b = (fa, ho_f, cls_f)
        check(fav_out_a == fav_out_b, f"Forced-tie fav checkpoint invariance violated: {fav_out_a} vs {fav_out_b}")

    _forced_tie_checkpoint_fixture()

    print("  [3B]-(ii) Sparse Passive Anchor (p_ref=0.10, random c_clamp; Ypst%/Emits/C-CL-LK-U: ticks 33..240; RefEm/Paid/W-P-C-L%/Modal: ticks 1..240; HO@60-invariant forced-tie fixture: PASS):")
    print(f"    {'Arm':<23s} | {'HO@60':>6s} | {'HO@240':>6s} | {'Ypst%':>6s} | {'Emits':>5s} | {'RefEm':>5s} | {'ReadID':>6s} | {'3WayID':>6s} | {'Paid':>5s} | {'W/P/C/L%':<21s} | {'Modal':<12s} | {'C/CL/LK/U'}")
    print("    " + "-" * 141)
    for a in arms_3b:
        rows = res_3b[a]
        h60 = 100.0 * mean([x["ho60"] for x in rows])
        h240 = 100.0 * mean([x["ho240"] for x in rows])
        yp_v = [x["yp_acc"] for x in rows if x["yp_acc"] >= 0.0]
        yps = f"{100*mean(yp_v):6.2f}" if yp_v else "   N/A"
        ems = mean([x["emits"] for x in rows])
        rem = mean([x["ref_em"] for x in rows])
        if a in role_infer_arms:
            rid_s = f"{int(sum(x['read_id'] for x in rows)):2d}/30 "
            tid_s = f"{int(sum(x['tri_id'] for x in rows)):2d}/30 "
        else:
            rid_s = "  N/A "
            tid_s = "  N/A "
        pd = mean([x["paid"] for x in rows])
        sh = f"{100*mean([x['sh_w'] for x in rows]):4.1f}/{100*mean([x['sh_p'] for x in rows]):4.1f}/{100*mean([x['sh_c'] for x in rows]):4.1f}/{100*mean([x['sh_l'] for x in rows]):4.1f}"
        mc = modal_counts[a]
        m_str = ",".join(f"{k}:{mc[k]}" for k in ("W", "P", "C", "L", "T") if mc[k] > 0)
        rc = regime_counts[a]
        r_str = f"{rc['Conv-Align']}/{rc['Trap-CLAMP']}/{rc['Trap-LOCK']}/{rc['Unresolved']}"
        print(f"    {a:<23s} | {h60:6.2f} | {h240:6.2f} | {yps} | {ems:5.1f} | {rem:5.1f} | {rid_s} | {tid_s} | {pd:5.1f} | {sh:<21s} | {m_str:<12s} | {r_str}")

    # [3B]-(iii) Constant-Law Identical-Noise Boundary: Exact swapped-role WorldSpec TV=0 (even with p_ref=0.10!) + 30-seed posterior check
    eta_f3, r_f3, pref_f3 = Fraction(8, 100), Fraction(98, 100), Fraction(1, 10)
    spec_c1 = WorldSpec("C1", (2, 2, 2, 2), {0: "WAIT", 1: "PROBE", 2: "CLAMP", 3: "LOCK"}, 2, None, P_REF_ANCHOR)
    spec_c2 = WorldSpec("C2", (2, 2, 2, 2), {0: "WAIT", 1: "CLAMP", 2: "PROBE", 3: "LOCK"}, 2, None, P_REF_ANCHOR)

    def _const_pol(hist: Tuple[Tuple[int, int, Optional[int]], ...], s_now: int) -> int:
        if not hist:
            return 0 if s_now == 0 else (1 if s_now % 2 == 1 else 2)
        prev_o = hist[-1][2]
        return 1 if (prev_o is None or (prev_o + s_now) % 2 == 0) else 2

    def _dist_c(sp: WorldSpec) -> Dict[Any, Fraction]:
        dist: Dict[Any, Fraction] = {(): Fraction(1, 1)}
        for _ in range(3):
            nxt: Dict[Any, Fraction] = {}
            for h, p_h in dist.items():
                for s_v in range(D):
                    act = _const_pol(h, s_v)
                    for o_v in (None, 0, 1, 2, 3):
                        po = obs_prob_spec_exact(sp, s_v, act, o_v, eta_f3, r_f3, pref_f3)
                        if po > 0:
                            nh = h + ((s_v, act, o_v),)
                            nxt[nh] = nxt.get(nh, Fraction(0, 1)) + p_h * Fraction(1, D) * po
            dist = nxt
        return dist

    dc1, dc2 = _dist_c(spec_c1), _dist_c(spec_c2)
    ckeys = set(dc1.keys()) | set(dc2.keys())
    tv_const_swap = Fraction(1, 2) * sum(abs(dc1.get(k, Fraction(0, 1)) - dc2.get(k, Fraction(0, 1))) for k in ckeys)
    check(tv_const_swap == 0, "Constant-law swapped-role TV != 0")

    const_ho: List[float] = []
    const_p_read: List[float] = []
    const_c_read: List[float] = []
    const_l_lock: List[float] = []
    const_max_abs_diff: List[float] = []
    for seed in range(N_SEEDS_MAIN):
        rng_e = derive_rng(seed_offset, "3B_iii_env", seed)
        c_const = rng_e.randrange(K)  # Random constant per seed (Audit 1 Opus P1-18!)
        const_r2 = (c_const,) * D
        spec_c = WorldSpec("const", const_r2, {0: "WAIT", 1: "PROBE", 2: "CLAMP", 3: "LOCK"}, c_const, None, P_REF_ANCHOR)
        lrn = ExactCausalRoleLearner(p_ref=P_REF_ANCHOR)
        for _ in range(T_3b):
            s = rng_e.randrange(D)
            aid, _ = lrn.choose_action(s)
            obs, _ = step_world_spec_coupled(spec_c, s, aid, rng_e.random(), rng_e.random(), rng_e.random(), rng_e.randrange(K - 1))
            lrn.update(s, aid, obs)
        rng_3b3_eval = derive_rng(seed_offset, "3B_iii_eval", seed)
        eval_to_3 = [PERMS[rng_3b3_eval.randrange(N_PERMS)] for _ in range(D)]
        ho_c, rp_c = lrn.predict_all_accuracy(const_r2, tie_orders=eval_to_3)
        const_ho.append(ho_c)
        const_p_read.append(rp_c[0][0])
        const_c_read.append(rp_c[1][0])
        const_l_lock.append(rp_c[2][6])
        const_max_abs_diff.append(abs(rp_c[0][0] - rp_c[1][0]))
    print(
        f"  [3B]-(iii) Constant-Law Identical-Noise Boundary (R2===c_rand, p_ref=0.10): "
        f"Exact swapped-role TV={float(tv_const_swap):.6f} (paths={len(ckeys)}), "
        f"UnpHO={100*mean(const_ho):.2f}%, P(PROBE=READ)={mean(const_p_read):.3f} vs "
        f"P(CLAMP=READ)={mean(const_c_read):.3f} (mean|diff|={mean(const_max_abs_diff):.4f}), P(LOCK=LOCK)={mean(const_l_lock):.3f}"
    )


# ---------------------------------------------------------------------------
# Module 4: Standalone O(log j) Certification, Real O(1) Memory & Boundaries
# ---------------------------------------------------------------------------
def run_module_4(seed_offset: int) -> None:
    print("\n" + "=" * 78)
    print("MODULE 4: Standalone O(log j) Certification, Real 10k-Tick O(1) Memory & Boundaries")
    print("=" * 78)

    # [4A] Slot j=50 Deafness vs O(log j) Recovery + T=10,000 Real Traversed Memory (Filter + Certifier)
    print("\n--- [4A] Standalone Lifetime Certifier @ Slot j=50 (30 seeds) & Real 10,000-Tick Memory ---")
    s54_fixed_hits, s54_olog_hits = 0, 0
    s55_fixed_hits, s55_olog_hits, s55_null50_false = 0, 0, 0
    for seed in range(N_SEEDS_MAIN):
        rng = derive_rng(seed_offset, "4A_slot50", seed)
        # Study 54 e-variable: p0=0.50, beta=13/16 -> M=29/16, m=3/16
        c54_fix = StandaloneLifetimeCertifier(alpha=0.05, p0=0.50, beta=13.0 / 16.0, fixed_quota=18)
        c54_log = StandaloneLifetimeCertifier(alpha=0.05, p0=0.50, beta=13.0 / 16.0, mu_ref=0.40, c_mult=2.0)
        c54_fix.slot_j = 49
        c54_log.slot_j = 49
        _, q_f, _ = c54_fix.open_slot()
        _, q_l, _ = c54_log.open_slot()
        draws_54 = [1 if rng.random() < 0.92 else 0 for _ in range(max(q_f, q_l))]
        for z in draws_54[:q_f]:
            if c54_fix.feed_post_trigger_obs(z) is True:
                s54_fixed_hits += 1
                break
        for z in draws_54[:q_l]:
            if c54_log.feed_post_trigger_obs(z) is True:
                s54_olog_hits += 1
                break

        # Study 55 e-variable: p0=0.08, beta=0.50 -> M=6.75, m=0.50
        c55_fix = StandaloneLifetimeCertifier(alpha=0.05, p0=ETA_Y, beta=0.50, fixed_quota=5)
        c55_log = StandaloneLifetimeCertifier(alpha=0.05, p0=ETA_Y, beta=0.50, mu_ref=1.0, c_mult=2.0)
        c55_nul = StandaloneLifetimeCertifier(alpha=0.05, p0=ETA_Y, beta=0.50, mu_ref=1.0, c_mult=2.0)
        c55_fix.slot_j = 49
        c55_log.slot_j = 49
        c55_nul.slot_j = 49
        _, q55_f, _ = c55_fix.open_slot()
        _, q55_l, _ = c55_log.open_slot()
        _, q55_n, _ = c55_nul.open_slot()
        draws_55 = [1 if rng.random() < (1.0 - ETA_Y) else 0 for _ in range(max(q55_f, q55_l))]
        for z in draws_55[:q55_f]:
            if c55_fix.feed_post_trigger_obs(z) is True:
                s55_fixed_hits += 1
                break
        for z in draws_55[:q55_l]:
            if c55_log.feed_post_trigger_obs(z) is True:
                s55_olog_hits += 1
                break
        for _ in range(q55_n):
            if c55_nul.feed_post_trigger_obs(1 if rng.random() < ETA_Y else 0) is True:
                s55_null50_false += 1
                break

    print(
        f"  Slot j=50 Power (Study 54 M=29/16): Fixed-Q18={s54_fixed_hits}/{N_SEEDS_MAIN} (deaf!) vs "
        f"O(log j) Q_50={c54_log.quota_for_slot(50)} -> {s54_olog_hits}/{N_SEEDS_MAIN}"
    )
    print(
        f"  Slot j=50 Power (Study 55 M=6.75):  Fixed-Q5 ={s55_fixed_hits}/{N_SEEDS_MAIN} (deaf!) vs "
        f"O(log j) Q_50={c55_log.quota_for_slot(50)} -> {s55_olog_hits}/{N_SEEDS_MAIN} "
        f"(Null false cert: {s55_null50_false}/{N_SEEDS_MAIN})"
    )

    # Real T=10,000 static noiseless memory + exact lossless JSON round-trip & restoration parity audit
    rng_10k = derive_rng(seed_offset, "4A_10k", 0)
    p1_10k, p2_10k, r2_10k = PERMS[0], PERMS[0], PERMS[0]
    gp_10k = [[0.0] * N_PERMS for _ in range(N_PERMS)]
    gp_10k[0][0] = 1.0
    flt_10k = JointActionClockFilter(gate_prior=gp_10k, eta_y=1e-6, r_emit=1.0, rho_y=0.0, rho_g=0.0)
    cert_10k = StandaloneLifetimeCertifier(alpha=0.05, p0=ETA_Y, beta=0.50, mu_ref=1.0, c_mult=2.0)
    acts_10k = 0
    snaps: List[str] = []
    elem_counts: Set[int] = set()
    for t in range(1, 10001):
        s, m = rng_10k.randrange(D), rng_10k.randrange(D)
        act, _, _ = flt_10k.choose_action(s, m, t)
        obs = r2_10k[s] if (act is not None and act == (p1_10k[s], p2_10k[m])) else None
        if act is not None:
            acts_10k += 1
        flt_10k.update(ev_id=t, tick=t, s=s, m=m, action=act, obs=obs)
        # Also exercise certifier periodically across 10,000 ticks (every 200 ticks open & close null slot)
        if t % 200 == 0:
            cert_10k.open_slot()
            for _ in range(3):
                cert_10k.feed_post_trigger_obs(0)
            cert_10k.active = False
        if t in (100, 1000, 5000, 10000):
            full_state = {"filter": flt_10k.to_full_dict(), "cert": cert_10k.to_full_dict()}
            js_str = json.dumps(full_state)
            restored = json.loads(js_str)
            check(restored == full_state, f"Lossless JSON round-trip mismatch at t={t}")

            # Verify exact live-vs-restored next-step parity (filter + duplicate ev_id + certifier)
            flt_live_cp = copy.deepcopy(flt_10k)
            cert_live_cp = copy.deepcopy(cert_10k)
            flt_rest = JointActionClockFilter.from_full_dict(restored["filter"])
            cert_rest = StandaloneLifetimeCertifier.from_full_dict(restored["cert"])

            # Duplicate ev_id rejection parity on restored filter (ev_id=t <= last_ev_id=t)
            dup_l = flt_live_cp.update(ev_id=t, tick=t + 1, s=0, m=0, action=(0, 0), obs=1)
            dup_r = flt_rest.update(ev_id=t, tick=t + 1, s=0, m=0, action=(0, 0), obs=1)
            check(dup_l is False and dup_r is False, f"Duplicate ev_id was not rejected at t={t}")
            check(flt_rest.to_full_dict() == restored["filter"], f"Duplicate ev_id mutated restored filter at t={t}")

            a_l, e_l, g_l = flt_live_cp.choose_action(0, 0, t + 1)
            a_r, e_r, g_r = flt_rest.choose_action(0, 0, t + 1)
            check(a_l == a_r, f"Restored filter action mismatch at t={t}")
            flt_live_cp.update(ev_id=t + 99999, tick=t + 1, s=0, m=0, action=(0, 0), obs=1)
            flt_rest.update(ev_id=t + 99999, tick=t + 1, s=0, m=0, action=(0, 0), obs=1)
            cert_live_cp.open_slot()
            cert_rest.open_slot()
            cert_live_cp.feed_post_trigger_obs(1)
            cert_rest.feed_post_trigger_obs(1)
            nxt_err = max(
                abs(e_l - e_r),
                abs(g_l - g_r),
                abs(cert_live_cp.e_val - cert_rest.e_val),
                abs(cert_live_cp.threshold - cert_rest.threshold),
                max(abs(flt_live_cp.P_y[si][c] - flt_rest.P_y[si][c]) for si in range(D) for c in range(K)),
                max(abs(flt_live_cp.P_gate[i][j] - flt_rest.P_gate[i][j]) for i in range(N_PERMS) for j in range(N_PERMS)),
            )
            check(nxt_err == 0.0, f"Restored next-step parity non-zero at t={t}: {nxt_err}")
            check(flt_live_cp.to_full_dict() == flt_rest.to_full_dict(), f"Post-step filter dict mismatch at t={t}")
            check(cert_live_cp.to_full_dict() == cert_rest.to_full_dict(), f"Post-step cert dict mismatch at t={t}")

            # Mid-slot active certifier lossless restoration & multi-step continuation (NO open_slot() after restore)
            cert_act_l = copy.deepcopy(cert_10k)
            cert_act_l.open_slot()
            r0 = cert_act_l.feed_post_trigger_obs(1)
            check(cert_act_l.active is True and r0 is None, f"Mid-slot fixture not active at t={t}")
            act_snap = cert_act_l.to_full_dict()
            act_rest_snap = json.loads(json.dumps(act_snap))
            check(act_rest_snap == act_snap, f"Mid-slot active cert JSON round-trip mismatch at t={t}")
            check(
                count_leaf_elements(act_snap) == count_leaf_elements(full_state["cert"]),
                f"Active cert leaf count differed from inactive cert at t={t}",
            )
            cert_act_r = StandaloneLifetimeCertifier.from_full_dict(act_rest_snap)
            crossed_here = False
            for mm_step in (0, 1, 1, 1, 1, 1, 1, 1):
                ret_l = cert_act_l.feed_post_trigger_obs(mm_step)
                ret_r = cert_act_r.feed_post_trigger_obs(mm_step)
                check(ret_l == ret_r, f"Mid-slot active cert return mismatch at t={t}: {ret_l} vs {ret_r}")
                check(
                    cert_act_l.to_full_dict() == cert_act_r.to_full_dict(),
                    f"Mid-slot active cert successor state mismatch at t={t}",
                )
                if ret_l is True:
                    crossed_here = True
            check(crossed_here and cert_act_r.certified_count == cert_10k.certified_count + 1,
                  f"Mid-slot active cert did not cross restored threshold at t={t}")

            n_elems = count_leaf_elements(full_state)
            obj_bytes = deep_sizeof(flt_10k) + deep_sizeof(cert_10k)
            js_bytes = len(js_str)
            elem_counts.add(n_elems)
            snaps.append(
                f"t={t}:elems={n_elems},acts={acts_10k},obj={obj_bytes}B,losslessJSON={js_bytes}B,"
                f"rt_ok=True,dup_rej=True,act_slot_ok=True,nxt_err={nxt_err:.1e}"
            )
    check(len(elem_counts) == 1, "Traversed element count grew across T=10000")
    print("  10,000-Tick Real O(1) State (Filter + Certifier, exact IEEE-754 lossless JSON + restore parity):")
    for sp in snaps:
        print(f"    {sp}")

    # [4B] Honest Failure / Misspecification Boundaries (Scheduled, Matched-Stochastic & High-Hazard + Always-Probe)
    print("\n--- [4B] Honest Boundaries: Hazard Misspecification, tau_act Sweep & High-Hazard World ---")
    T_4b = 400
    configs = [
        ("Sched-2Shift (rho=1x, tau=0.12)", "sched", 1.0, TAU_ACT, "active_eig"),
        ("Sched-2Shift (rho=0.25x)", "sched", 0.25, TAU_ACT, "active_eig"),
        ("Sched-2Shift (rho=4.0x)", "sched", 4.0, TAU_ACT, "active_eig"),
        ("Sched-2Shift (tau=0.02)", "sched", 1.0, 0.02, "active_eig"),
        ("Sched-2Shift (tau=0.45)", "sched", 1.0, 0.45, "active_eig"),
        ("Stoch-Matched (rho=1x, true)", "stoch", 1.0, TAU_ACT, "active_eig"),
        ("Stoch-Matched (rho=0.25x)", "stoch", 0.25, TAU_ACT, "active_eig"),
        ("Stoch-Matched (rho=4.0x)", "stoch", 4.0, TAU_ACT, "active_eig"),
        ("High-Haz (ry=0.12,rg=0.01) EIG", "hihaz", 1.0, TAU_ACT, "active_eig"),
        ("High-Haz (ry=0.12,rg=0.01) AllP", "hihaz", 1.0, TAU_ACT, "always_probe"),
    ]
    print(f"  {'Regime':<33s} | {'MeanAcc%':>8s} | {'FinAcc%':>7s} | {'Acts':>5s} | {'Sil%':>5s}")
    print("  " + "-" * 70)
    for cname, wtype, rho_mult, tau_v, md in configs:
        m_accs: List[float] = []
        f_accs: List[float] = []
        acts_l: List[float] = []
        sil_l: List[float] = []
        for seed in range(N_SEEDS_MAIN):
            rng_e = derive_rng(seed_offset, f"4B_{wtype}_env", seed)
            p1_0 = PERMS[rng_e.randrange(N_PERMS)]
            p2_0 = PERMS[rng_e.randrange(N_PERMS)]
            r2_0 = PERMS[rng_e.randrange(N_PERMS)]
            w1 = run_world1_acquisition(derive_rng(seed_offset, f"4B_{wtype}_w1", seed), p1_0, p2_0)
            gp = w1["gate_prior"]
            if wtype == "hihaz":
                stream = CoupledWorldStream(
                    derive_rng(seed_offset, "4B_hihaz_st", seed),
                    T=T_4b, pi1_init=p1_0, pi2_init=p2_0, r2_init=r2_0, stochastic_hazards=(0.12, 0.01),
                )
                flt = JointActionClockFilter(gate_prior=gp, rho_y=0.12, rho_g=0.01, tau_act=tau_v)  # type: ignore[arg-type]
            elif wtype == "stoch":
                stream = CoupledWorldStream(
                    derive_rng(seed_offset, "4B_stoch_st", seed),
                    T=T_4b, pi1_init=p1_0, pi2_init=p2_0, r2_init=r2_0, stochastic_hazards=(RHO_Y, RHO_G),
                )
                flt = JointActionClockFilter(
                    gate_prior=gp, rho_y=RHO_Y * rho_mult, rho_g=RHO_G * rho_mult, tau_act=tau_v  # type: ignore[arg-type]
                )
            else:
                stream = CoupledWorldStream(
                    derive_rng(seed_offset, "4B_sched_st", seed),
                    T=T_4b, pi1_init=p1_0, pi2_init=p2_0, r2_init=r2_0,
                    scheduled_shifts={140: {"r2": derange4_perm(r2_0)}, 270: {"pi2": swap2_perm(p2_0)}},
                )
                flt = JointActionClockFilter(
                    gate_prior=gp, rho_y=RHO_Y * rho_mult, rho_g=RHO_G * rho_mult, tau_act=tau_v  # type: ignore[arg-type]
                )
            out = _run_lifecycle_arm(stream, flt, derive_rng(seed_offset, f"4B_t_{cname}", seed), mode=md)
            m_accs.append(float(out["mean_acc"]))
            f_accs.append(float(out["final_acc"]))
            acts_l.append(float(out["acts"]))
            sil_l.append(float(out["silence_pct"]))
        print(
            f"  {cname:<33s} | {100*mean(m_accs):8.2f} | {100*mean(f_accs):7.2f} | "
            f"{mean(acts_l):5.1f} | {mean(sil_l):5.1f}"
        )


# ---------------------------------------------------------------------------
# Strict CLI Entry Point
# ---------------------------------------------------------------------------
def parse_args(argv: Sequence[str]) -> Tuple[int, str, bool]:
    parser = argparse.ArgumentParser(description="Study 55 Experiments")
    parser.add_argument("--held-out", action="store_true", help="Run ONE-SHOT frozen held-out seed offset 550000")
    parser.add_argument("--seed-offset", type=int, default=None, help="Development/custom seed offset (cannot be 550000)")
    parser.add_argument("--module", choices=["all", "1", "2", "3", "4"], default="all", help="Module selector")
    args = parser.parse_args(argv)

    if args.held_out:
        if args.seed_offset is not None:
            sys.stderr.write("ERROR: --held-out cannot be combined with --seed-offset.\n")
            sys.exit(2)
        if args.module != "all":
            sys.stderr.write("ERROR: --held-out requires --module all (no partial held-out peeking).\n")
            sys.exit(2)
        return HELDOUT_SEED_OFFSET, "all", True

    if args.seed_offset == HELDOUT_SEED_OFFSET:
        sys.stderr.write(f"ERROR: --seed-offset {HELDOUT_SEED_OFFSET} is reserved for --held-out.\n")
        sys.exit(2)
    if args.seed_offset is not None and args.seed_offset < 0:
        sys.stderr.write("ERROR: --seed-offset must be non-negative.\n")
        sys.exit(2)
    offset = DEV_SEED_OFFSET if args.seed_offset is None else args.seed_offset
    return offset, args.module, False


def main(argv: Sequence[str]) -> None:
    seed_offset, mod, is_heldout = parse_args(argv)
    t0 = time.perf_counter()
    mode_tag = "HELD-OUT (FROZEN)" if is_heldout else "DEV"
    print(f"STUDY 55 EXPERIMENTS | mode={mode_tag} | seed_offset={seed_offset} | module={mod}")
    print(
        f"Constants: D={D}, K={K}, |S_4xS_4|={N_PERMS*N_PERMS}, eta_1={ETA_1}, eta_y={ETA_Y}, "
        f"eta_g={ETA_G}, rho_y={RHO_Y}, rho_g={RHO_G}, tau_act={TAU_ACT}, p_ref={P_REF_ANCHOR}"
    )
    if mod in ("all", "1"):
        run_module_1(seed_offset)
    if mod in ("all", "2"):
        run_module_2(seed_offset)
    if mod in ("all", "3"):
        run_module_3(seed_offset)
    if mod in ("all", "4"):
        run_module_4(seed_offset)
    elapsed = time.perf_counter() - t0
    print(f"\nCOMPLETED | mode={mode_tag} | seed_offset={seed_offset} | elapsed={elapsed:.2f}s")


if __name__ == "__main__":
    main(sys.argv[1:])
