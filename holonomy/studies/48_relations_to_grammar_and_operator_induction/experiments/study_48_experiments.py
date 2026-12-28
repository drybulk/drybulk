#!/usr/bin/env python3
"""
Study 48: From Relations to Grammar — Experience-Induced Operator Algebras,
Constrained Relation Synthesis in a Disclosed Displacement Language, and Unified
Macro-Step Frontier Inquiry.

Pure Python 3.12 standard library only. Public interface hygiene via PublicWorldView
(in-process closure wrapper; NOT OS-process capability sandboxing).
"""
from __future__ import annotations

import collections
import itertools
import math
import random
import statistics
import sys
import time
from fractions import Fraction
from typing import Any, Callable


# ============================================================================
# Utilities: Deep Memory Accounting & Exact Clopper-Pearson 95% CI
# ============================================================================

def deep_bytes(obj: Any, seen: set[int] | None = None) -> int:
    if seen is None:
        seen = set()
    oid = id(obj)
    if oid in seen:
        return 0
    seen.add(oid)
    total = sys.getsizeof(obj)
    if isinstance(obj, dict):
        for k, v in obj.items():
            total += deep_bytes(k, seen) + deep_bytes(v, seen)
    elif isinstance(obj, (list, tuple, set, frozenset, collections.deque)):
        for item in obj:
            total += deep_bytes(item, seen)
    elif hasattr(obj, "__dict__"):
        total += deep_bytes(obj.__dict__, seen)
    return total


def _binom_cdf_upper(k: int, n: int, p: float) -> float:
    """P(Bin(n, p) >= k)."""
    if k <= 0:
        return 1.0
    if k > n:
        return 0.0
    if p <= 0.0:
        return 0.0
    if p >= 1.0:
        return 1.0
    lp, lq = math.log(p), math.log(1.0 - p)
    lg_n1 = math.lgamma(n + 1)
    s = 0.0
    for i in range(k, n + 1):
        s += math.exp(lg_n1 - math.lgamma(i + 1) - math.lgamma(n - i + 1) + i * lp + (n - i) * lq)
    return min(1.0, max(0.0, s))


def _binom_cdf_lower(k: int, n: int, p: float) -> float:
    """P(Bin(n, p) <= k)."""
    if k < 0:
        return 0.0
    if k >= n:
        return 1.0
    if p <= 0.0:
        return 1.0
    if p >= 1.0:
        return 0.0
    lp, lq = math.log(p), math.log(1.0 - p)
    lg_n1 = math.lgamma(n + 1)
    s = 0.0
    for i in range(0, k + 1):
        s += math.exp(lg_n1 - math.lgamma(i + 1) - math.lgamma(n - i + 1) + i * lp + (n - i) * lq)
    return min(1.0, max(0.0, s))


def clopper_pearson_95(k: int, n: int) -> tuple[float, float]:
    if n <= 0:
        return 0.0, 1.0
    lo_p = 0.0
    if k > 0:
        a, b = 0.0, 1.0
        for _ in range(52):
            m = 0.5 * (a + b)
            if _binom_cdf_upper(k, n, m) > 0.025:
                b = m
            else:
                a = m
        lo_p = a
    hi_p = 1.0
    if k < n:
        a, b = 0.0, 1.0
        for _ in range(52):
            m = 0.5 * (a + b)
            if _binom_cdf_lower(k, n, m) > 0.025:
                a = m
            else:
                b = m
        hi_p = b
    return lo_p, hi_p


# ============================================================================
# Public Interface Hygiene Wrapper (Zero Bound-Method __self__ Exposure)
# ============================================================================

class PublicWorldView:
    """
    Interface-hygiene wrapper exposing ONLY the 4 public observer callables:
      - num_actions() -> int
      - alphabet_size() -> int
      - current_obs() -> tuple[int, int]
      - step(a: int) -> tuple[int, int]
    Wraps calls in plain closures (no bound-method `__self__` attribute and no `__dict__`).
    HONEST SCOPE NOTE: Within a single CPython process, closures remain introspectable via
    `__closure__`; this wrapper enforces API hygiene (verified alongside source inspection),
    NOT OS-process adversarial capability sandboxing.
    """
    __slots__ = ("num_actions", "alphabet_size", "current_obs", "step")

    def __init__(self, world: Any):
        def _num_actions() -> int:
            return world.num_actions()

        def _alphabet_size() -> int:
            return world.alphabet_size()

        def _current_obs() -> tuple[int, int]:
            return world.current_obs()

        def _step(a: int) -> tuple[int, int]:
            return world.step(a)

        self.num_actions = _num_actions
        self.alphabet_size = _alphabet_size
        self.current_obs = _current_obs
        self.step = _step


# ============================================================================
# Finite Abelian Group Primitives: Z_9 vs Z_3^2 (M=9) and F_2 (M=2)
# ============================================================================

class FiniteAbelianGroup:
    """Exact finite abelian group over elements {0, ..., M-1} with identity 0."""

    def __init__(self, name: str):
        self.name = name
        if name == "Z9":
            self.order = 9
            self.exponent = 9
            self._add = tuple(tuple((a + b) % 9 for b in range(9)) for a in range(9))
        elif name == "Z3xZ3":
            self.order = 9
            self.exponent = 3
            add_tbl = []
            for a in range(9):
                a1, a2 = divmod(a, 3)
                row = []
                for b in range(9):
                    b1, b2 = divmod(b, 3)
                    row.append(((a1 + b1) % 3) * 3 + ((a2 + b2) % 3))
                add_tbl.append(tuple(row))
            self._add = tuple(add_tbl)
        elif name == "F2":
            self.order = 2
            self.exponent = 2
            self._add = ((0, 1), (1, 0))
        else:
            raise ValueError(f"Unsupported group: {name}")

        self._neg = tuple(next(b for b in range(self.order) if self._add[a][b] == 0) for a in range(self.order))

    def add(self, a: int, b: int) -> int:
        return self._add[a][b]

    def neg(self, a: int) -> int:
        return self._neg[a]

    def sub(self, a: int, b: int) -> int:
        return self._add[a][self._neg[b]]

    def smul(self, k: int, a: int) -> int:
        """Integer scalar multiplication k * a in G."""
        k_mod = k % self.exponent
        acc = 0
        for _ in range(k_mod):
            acc = self._add[acc][a]
        return acc

    def elem_order(self, a: int) -> int:
        cur = 0
        for k in range(1, self.order + 1):
            cur = self._add[cur][a]
            if cur == 0:
                return k
        return self.order

    def lin_comb(self, weights: tuple[int, ...], elems: tuple[int, ...]) -> int:
        acc = 0
        for w, g in zip(weights, elems):
            acc = self._add[acc][self.smul(w, g)]
        return acc


GROUPS = {
    "Z9": FiniteAbelianGroup("Z9"),
    "Z3xZ3": FiniteAbelianGroup("Z3xZ3"),
    "F2": FiniteAbelianGroup("F2"),
}


# ============================================================================
# Single Reset-Free Order-9 (and F_2) Lifetime World
# ============================================================================

class Order9LifetimeWorld:
    """
    Single unbroken reset-free world over unlabeled M-symbol alphabet Sigma={0..M-1}:
      - Latent abelian group G in {Z9, Z3xZ3} (M=9) or F2 (M=2), hidden behind
        an unknown uniformly random bijection pi: G -> Sigma.
      - Strictly non-invertible base automaton x_{t+1} = T_{a_t}(x_t), bijective o_t = h(x_t).
      - Persistent d_r-coord mask r_t in G^{d_r} (d_r = 3 for Order-9 worlds) refreshing i.i.d.
        uniformly with probability lam_r per physical tick (when use_mask=True).
      - Fiber q_t in G initialized uniformly (q_0 ~ Unif(G)); action a updates:
            q_{t+1} = q_t +_G delta_a +_G theta * (phi(x_{t+1}) -_G phi(x_t)),
        where delta_a is theta-INVARIANT (reveals algebra G, ZERO information on theta!),
        and phi: X -> G is a theta-controlled coboundary potential!
      - Emission:
            y_t = pi(q_t +_G sum_{d=1}^{d_r} iota_d(x_t)*r_{t,d} +_G eps_t),
        where eps_t is independent M-ary symmetric noise (clean w.p. 1-eta, each other
        symbol w.p. eta/(M-1), so rho_sym = 1 - M/(M-1)*eta).
    """

    def __init__(
        self,
        group_name: str,
        trans: list[tuple[int, ...]],
        deltas: list[int],
        phi: tuple[int, ...],
        incidences: list[tuple[int, ...]],
        theta: int,
        eta: float,
        lam_r: float,
        h_map: tuple[int, ...],
        pi_map: tuple[int, ...],
        x0: int,
        rng: random.Random,
        use_mask: bool = True,
    ):
        self._group = GROUPS[group_name]
        self._m = self._group.order
        self._n = len(trans[0])
        self._k = len(trans)
        self._trans = [tuple(t) for t in trans]
        self._deltas = list(deltas)
        self._phi = tuple(phi)
        self._inc = [tuple(iv) for iv in incidences]
        self._dim_r = len(self._inc[0])
        self._theta = int(theta)
        self._eta = float(eta)
        self._lam_r = float(lam_r)
        self._h = tuple(h_map)
        self._pi = tuple(pi_map)
        self._pi_inv = tuple(pi_map.index(s) for s in range(self._m))
        self._use_mask = bool(use_mask)
        self._rng = rng

        self._x = int(x0)
        # Uniform initial fiber q_0 ~ Unif(G) + initial coboundary offset
        q_init = self._rng.randrange(self._m)
        self._q = self._group.add(q_init, self._phi[self._x] if self._theta else 0)
        self._r = tuple(self._rng.randrange(self._m) for _ in range(self._dim_r))
        self._ticks = 0
        self._cur_y = self._emit()

    def _emit(self) -> int:
        G = self._group
        val = self._q
        if self._use_mask:
            for cj, rj in zip(self._inc[self._x], self._r):
                if cj:
                    val = G.add(val, G.smul(cj, rj))
        if self._eta > 0.0 and self._rng.random() < self._eta:
            # Uniform other element in G (M-ary symmetric noise!)
            off = 1 + self._rng.randrange(self._m - 1)
            val = G.add(val, off)
        return self._pi[val]

    # --- Public Interface ONLY ---
    def num_actions(self) -> int:
        return self._k

    def alphabet_size(self) -> int:
        return self._m

    def current_obs(self) -> tuple[int, int]:
        return self._h[self._x], self._cur_y

    def step(self, a: int) -> tuple[int, int]:
        G = self._group
        x_prev = self._x
        x_next = self._trans[a][x_prev]
        # Coboundary potential update + theta-invariant shift delta_a
        q_next = G.add(self._q, self._deltas[a])
        if self._theta:
            q_next = G.add(q_next, G.sub(self._phi[x_next], self._phi[x_prev]))
        self._x = x_next
        self._q = q_next
        if self._use_mask and self._lam_r > 0.0 and self._rng.random() < self._lam_r:
            self._r = tuple(self._rng.randrange(self._m) for _ in range(self._dim_r))
        self._ticks += 1
        self._cur_y = self._emit()
        return self._h[self._x], self._cur_y

    # --- Sealed Oracle / Evaluation-Only Methods (Never Exposed via PublicWorldView) ---
    def oracle_is_all_noninvertible(self) -> bool:
        return all(len(set(t)) < self._n for t in self._trans)

    def oracle_set_theta(self, new_theta: int) -> None:
        G = self._group
        new_th = int(new_theta)
        if new_th != self._theta:
            if new_th == 1:
                self._q = G.add(self._q, self._phi[self._x])
            else:
                self._q = G.sub(self._q, self._phi[self._x])
            self._theta = new_th

    def oracle_shift_algebra(
        self,
        new_group_name: str,
        new_deltas: list[int],
        new_phi: tuple[int, ...],
        new_pi: tuple[int, ...],
    ) -> None:
        """Mid-lifetime algebra drift (zero reset of physical state x_t or tick clock!)."""
        self._group = GROUPS[new_group_name]
        assert self._group.order == self._m
        self._deltas = list(new_deltas)
        self._phi = tuple(new_phi)
        self._pi = tuple(new_pi)
        self._pi_inv = tuple(new_pi.index(s) for s in range(self._m))
        q_base = self._rng.randrange(self._m)
        self._q = self._group.add(q_base, self._phi[self._x] if self._theta else 0)
        self._r = tuple(self._rng.randrange(self._m) for _ in range(self._dim_r))
        self._cur_y = self._emit()

    def oracle_shift_potential_only(
        self,
        new_phi: tuple[int, ...],
        new_inc: list[tuple[int, ...]],
    ) -> None:
        """
        Mid-lifetime same-algebra law shift: keeps group G, generator deltas, symbol bijection pi,
        physical state x_t, mask r_t, and tick clock 100% UNCHANGED; shifts ONLY the 3-read syzygy
        midpoint incidence and coboundary potential phi!
        """
        G = self._group
        if self._theta:
            q_base = G.sub(self._q, self._phi[self._x])
            self._q = G.add(q_base, new_phi[self._x])
        self._phi = tuple(new_phi)
        self._inc = [tuple(v) for v in new_inc]
        self._cur_y = self._emit()

    def oracle_true_group_name(self) -> str:
        return self._group.name

    def oracle_sample_clean_syzygy_triple(self, rng_eval: random.Random) -> tuple[int, int, int]:
        """
        Draws a fresh noiseless, no-refresh 3-read tuple (y_0, y_1, y_2) along states (0, 1, 2)
        for exact held-out zero-shot completion evaluation!
        """
        return self.oracle_sample_clean_triple_on_latent_states((0, 1, 2), rng_eval)

    def oracle_sample_clean_triple_on_latent_states(
        self,
        states: tuple[int, int, int],
        rng_eval: random.Random,
    ) -> tuple[int, int, int]:
        """Draws a fresh noiseless, no-refresh 3-read tuple along the given latent states (x0, x1, x2)."""
        G = self._group
        q0 = rng_eval.randrange(self._m)
        rs = tuple(rng_eval.randrange(self._m) for _ in range(self._dim_r))
        ys = []
        for x in states:
            val = G.add(q0, self._phi[x] if self._theta else 0)
            for cj, rj in zip(self._inc[x], rs):
                if cj:
                    val = G.add(val, G.smul(cj, rj))
            ys.append(self._pi[val])
        return ys[0], ys[1], ys[2]

    def oracle_obs_triple_to_latent(self, obs_triple: tuple[int, int, int]) -> tuple[int, int, int]:
        h_inv = {o: x for x, o in enumerate(self._h)}
        return (h_inv[obs_triple[0]], h_inv[obs_triple[1]], h_inv[obs_triple[2]])

    def oracle_exact_weighted_dist(
        self,
        states: tuple[int, ...],
        weights: tuple[int, ...],
        theta: int | None = None,
        eta_f: Fraction | None = None,
        lam_f: Fraction | None = None,
        deltas_between: tuple[int, ...] | None = None,
    ) -> dict[int, Fraction]:
        """
        Exact Fraction distribution of Z = sum_j w_j * pi^{-1}(y_{t_j}) in G using
        Theorem 48.1(a) (exact enumeration over refresh block partitions and uniform masks
        in G^{d_r}, assuming consecutive 1-tick reads along `states` and uniform q_0 in G).
        """
        G = self._group
        M = self._m
        th = self._theta if theta is None else int(theta)
        eta_v = Fraction(str(self._eta)) if eta_f is None else eta_f
        lam_v = Fraction(str(self._lam_r)) if lam_f is None else lam_f
        m = len(states)
        assert len(weights) == m
        if deltas_between is None:
            deltas_between = (0,) * (m - 1)

        clean_dist: dict[int, Fraction] = {g: Fraction(0) for g in range(M)}

        # Compute clean q contribution averaged over q_0 in G
        q_shifts = [0]
        acc_d = 0
        for j in range(1, m):
            acc_d = G.add(acc_d, deltas_between[j - 1])
            q_shifts.append(acc_d)
        q_fixed = 0
        for j in range(m):
            q_part = G.add(q_shifts[j], self._phi[states[j]] if th else 0)
            q_fixed = G.add(q_fixed, G.smul(weights[j], q_part))

        sum_w = sum(weights) % G.exponent
        q0_vals: dict[int, Fraction] = collections.defaultdict(Fraction)
        for q0 in range(M):
            q0_vals[G.add(q_fixed, G.smul(sum_w, q0))] += Fraction(1, M)

        # Sum over all 2^{m-1} refresh patterns between consecutive reads
        for rmask in range(1 << (m - 1)):
            prob = Fraction(1)
            blocks: list[list[int]] = [[0]]
            for j in range(m - 1):
                if (rmask >> j) & 1:
                    prob *= lam_v
                    blocks.append([j + 1])
                else:
                    prob *= (Fraction(1) - lam_v)
                    blocks[-1].append(j + 1)
            if prob == 0:
                continue

            # Exact distribution of sum_{B} a_B . r_B over independent uniform r_B in G^{d_r}
            mask_dist: dict[int, Fraction] = {0: Fraction(1)}
            if self._use_mask:
                for blk in blocks:
                    for d_idx in range(self._dim_r):
                        a_d = sum(weights[j] * self._inc[states[j]][d_idx] for j in blk) % G.exponent
                        if a_d == 0:
                            continue
                        coord_dist: dict[int, Fraction] = collections.defaultdict(Fraction)
                        for r_val in range(M):
                            coord_dist[G.smul(a_d, r_val)] += Fraction(1, M)
                        nxt: dict[int, Fraction] = collections.defaultdict(Fraction)
                        for g1, p1 in mask_dist.items():
                            for g2, p2 in coord_dist.items():
                                nxt[G.add(g1, g2)] += p1 * p2
                        mask_dist = nxt

            for qv, pq in q0_vals.items():
                for mv, pm in mask_dist.items():
                    clean_dist[G.add(qv, mv)] += prob * pq * pm

        # Convolve with M-ary symmetric noise for each coordinate w_j * eps_j
        dist = clean_dist
        for j in range(m):
            w_j = weights[j]
            noise_j: dict[int, Fraction] = collections.defaultdict(Fraction)
            noise_j[0] += Fraction(1) - eta_v
            for e in range(1, M):
                noise_j[G.smul(w_j, e)] += eta_v / Fraction(M - 1)
            nxt2: dict[int, Fraction] = {g: Fraction(0) for g in range(M)}
            for g1, p1 in dist.items():
                if p1 == 0:
                    continue
                for g2, p2 in noise_j.items():
                    nxt2[G.add(g1, g2)] += p1 * p2
            dist = nxt2
        return dist

    def oracle_exact_2read_joint_tv(
        self,
        x1: int,
        x2: int,
        delta_between: int,
        eta_f: Fraction,
        lam_f: Fraction,
    ) -> Fraction:
        """
        Computes the EXACT total variation distance between theta=0 and theta=1 over the FULL
        M x M joint emission law (y1, y2) in G^2 for exogenous consecutive reads at (x1, x2)
        with intervening generator shift `delta_between`, uniform q_0, and persistent mask r_t in G^{d_r}!
        """
        G = self._group
        M = self._m
        # Exact clean joint law on G^2 for a given theta
        def clean_joint(th: int) -> dict[tuple[int, int], Fraction]:
            joint: dict[tuple[int, int], Fraction] = collections.defaultdict(Fraction)
            # Survival branch (1 - lam_f): common r in G^{d_r}; Fresh branch (lam_f): independent r, r'
            # For fixed q_0 in G, clean y1 = q_0 + th*phi(x1) + inc[x1].r,
            # clean y2 = q_0 + delta_between + th*phi(x2) + inc[x2].r_next.
            # Compute mask-pair law for survival vs refresh via exact coordinate convolution!
            def mask_pair_dist(same_mask: bool) -> dict[tuple[int, int], Fraction]:
                d: dict[tuple[int, int], Fraction] = {(0, 0): Fraction(1)}
                if not self._use_mask:
                    return d
                for c_idx in range(self._dim_r):
                    a1 = self._inc[x1][c_idx]
                    a2 = self._inc[x2][c_idx]
                    if a1 == 0 and a2 == 0:
                        continue
                    step_d: dict[tuple[int, int], Fraction] = collections.defaultdict(Fraction)
                    if same_mask:
                        for rv in range(M):
                            step_d[(G.smul(a1, rv), G.smul(a2, rv))] += Fraction(1, M)
                    else:
                        for r1 in range(M):
                            v1 = G.smul(a1, r1)
                            for r2 in range(M):
                                step_d[(v1, G.smul(a2, r2))] += Fraction(1, M * M)
                    nxt: dict[tuple[int, int], Fraction] = collections.defaultdict(Fraction)
                    for (u1, u2), p1 in d.items():
                        for (w1, w2), p2 in step_d.items():
                            nxt[(G.add(u1, w1), G.add(u2, w2))] += p1 * p2
                    d = nxt
                return d

            mp_surv = mask_pair_dist(True)
            mp_fresh = mask_pair_dist(False)
            mp_mix: dict[tuple[int, int], Fraction] = collections.defaultdict(Fraction)
            for k, v in mp_surv.items():
                mp_mix[k] += (Fraction(1) - lam_f) * v
            for k, v in mp_fresh.items():
                mp_mix[k] += lam_f * v

            off1 = self._phi[x1] if th else 0
            off2 = G.add(delta_between, self._phi[x2] if th else 0)
            for q0 in range(M):
                b1 = G.add(q0, off1)
                b2 = G.add(q0, off2)
                for (m1, m2), pm in mp_mix.items():
                    joint[(G.add(b1, m1), G.add(b2, m2))] += Fraction(1, M) * pm
            return joint

        def add_sym_noise(jdist: dict[tuple[int, int], Fraction]) -> dict[tuple[int, int], Fraction]:
            p_same = Fraction(1) - eta_f
            p_diff = eta_f / Fraction(M - 1)
            # Convolve coord 0 then coord 1
            mid: dict[tuple[int, int], Fraction] = collections.defaultdict(Fraction)
            for (z1, z2), p in jdist.items():
                for y1 in range(M):
                    mid[(y1, z2)] += p * (p_same if y1 == z1 else p_diff)
            out: dict[tuple[int, int], Fraction] = collections.defaultdict(Fraction)
            for (y1, z2), p in mid.items():
                for y2 in range(M):
                    out[(y1, y2)] += p * (p_same if y2 == z2 else p_diff)
            return out

        j0 = add_sym_noise(clean_joint(0))
        j1 = add_sym_noise(clean_joint(1))
        return sum(abs(j0[(a, b)] - j1[(a, b)]) for a in range(M) for b in range(M)) / 2

    def oracle_exact_2read_tv_zero_check(
        self,
        eta_f: Fraction,
        lam_f: Fraction,
        deltas_to_check: tuple[int, ...] = (0, 1),
    ) -> bool:
        """
        Verifies exact FULL 81-cell joint 2-read TV = 0 between theta=0 and theta=1
        across ALL n*n ordered state pairs (x1, x2) and intervening shifts in `deltas_to_check`!
        (Passes for 4-state Borromean world; FALSE for 5-state zero-divisor world due to (C, 4)!)
        """
        for x1 in range(self._n):
            for x2 in range(self._n):
                for db in deltas_to_check:
                    if self.oracle_exact_2read_joint_tv(x1, x2, db, eta_f, lam_f) != 0:
                        return False
        return True

    def oracle_exact_clean_completion_table(
        self,
        entry_o: int,
        word_act: tuple[int, int],
    ) -> tuple[bool, dict[tuple[int, int], int]]:
        """
        Exhaustively evaluates the clean, no-refresh deterministic map (y0, y1) -> y2 across ALL
        M^2 = 81 ordered input pairs along the ACTUAL declared trajectory (entry_o, (a1, a2)),
        INCLUDING actual action generator shifts delta_{a1}, delta_{a2}!
        Returns (is_deterministic_bijective_syzygy, table_of_81_pairs).
        If the trajectory is NOT a 3-distinct-state syzygy (e.g. contains state 3 or repeats a state),
        returns (False, {}).
        """
        G = self._group
        M = self._m
        h_inv = {o: x for x, o in enumerate(self._h)}
        if entry_o not in h_inv:
            return False, {}
        x0 = h_inv[entry_o]
        a1, a2 = word_act
        x1 = self._trans[a1][x0]
        x2 = self._trans[a2][x1]
        if len({x0, x1, x2}) != 3:
            return False, {}
        # Must lie in the 2D syzygy subspace {0, 1, 2} (otherwise coord 3 makes y2 independent uniform!)
        if {x0, x1, x2} != {0, 1, 2}:
            return False, {}
        d1 = self._deltas[a1]
        d2 = self._deltas[a2]
        table: dict[tuple[int, int], int] = {}
        # Enumerate all (r1, r2) in G^2 at q0=0, r3=0: hits all 81 ordered pairs (y0, y1) bijectively!
        for r1 in range(M):
            for r2 in range(M):
                rs = (r1, r2) + (0,) * (self._dim_r - 2)
                q0 = self._phi[x0] if self._theta else 0
                q1 = G.add(G.add(q0, d1), G.sub(self._phi[x1], self._phi[x0]) if self._theta else 0)
                q2 = G.add(G.add(q1, d2), G.sub(self._phi[x2], self._phi[x1]) if self._theta else 0)
                ys = []
                for x, qv in ((x0, q0), (x1, q1), (x2, q2)):
                    val = qv
                    for cj, rj in zip(self._inc[x], rs):
                        if cj:
                            val = G.add(val, G.smul(cj, rj))
                    ys.append(self._pi[val])
                pair = (ys[0], ys[1])
                if pair in table and table[pair] != ys[2]:
                    return False, {}
                table[pair] = ys[2]
        return (len(table) == M * M), table


def make_order9_world(
    group_name: str,
    seed: int,
    theta: int = 1,
    eta: float = 0.05,
    lam_r: float = 0.04,
    mid_slot: int | None = None,
    insufficient_coverage: bool = False,
    include_zero_divisor_state: bool = False,
) -> tuple[Order9LifetimeWorld, dict[str, Any]]:
    """
    Constructs a strictly non-invertible, strongly connected Order-9 world (M=9)
    with random symbol bijection pi ~ Unif(S_9), random action permutation, random obs bijection h,
    and (unless specified) random midpoint slot in {0, 1, 2}.

    Actions (5 actions on 4 states, or 6 actions on 5 states with zero-divisor state 4):
      - g1: fixes state 0, strictly non-invertible; theta-invariant generator shift delta_1
      - g2: fixes state 0, strictly non-invertible; theta-invariant generator shift delta_2
            (if insufficient_coverage=True in Z3xZ3, delta_2 = delta_1 so |<T>| = 3 < 9!)
      - m_01: moves 0->1 (0->1, 1->2, 2->0, 3->1), delta=0 (Wait: strictly non-inv!)
      - m_to2: 0->2, 1->2, 2->3, 3->0 (strictly non-inv!)
      - m_to0: 0->3, 1->0, 2->0, 3->0 (strictly non-inv!)
    Wait: check every action is strictly non-invertible AND 0->1->2 is reachable via 1-step movers!
    """
    rng = random.Random(seed)
    G = GROUPS[group_name]
    if mid_slot is None:
        mid_slot = rng.randrange(3)

    # Assign incidences in G^3 to states (0, 1, 2) according to mid_slot:
    # mid_slot gets (5, 5, 0); the other two get (1, 0, 0) and (0, 1, 0).
    # State 3 gets (0, 0, 1), linearly independent of {0, 1, 2} over BOTH Z_9 and Z_3^2!
    # Thus ALL 6 pairs have full rank 2 (exact 2-read TV = 0) AND ALL 3 non-syzygy triples
    # containing state 3 are exact Unif(Sigma^3) even for fixed q (zero spurious syzygies!).
    other = [i for i in (0, 1, 2) if i != mid_slot]
    inc: list[tuple[int, int, int]] = [(0, 0, 0)] * (5 if include_zero_divisor_state else 4)
    inc[other[0]] = (1, 0, 0)
    inc[other[1]] = (0, 1, 0)
    inc[mid_slot] = (5, 5, 0)
    inc[3] = (0, 0, 1)
    if include_zero_divisor_state:
        # State 4: for mid_slot=2, inc[0]+inc[1]-2*inc[4] = (1,0,0)+(0,1,0)-2*(2,5,0) = (-3, 0, 0) in 3*Z_9^3!
        inc[4] = (2, 5, 0)

    # Coboundary potential phi: phi[mid_slot] = Delta (order 9 in Z9; order 3 in Z3xZ3)
    delta_law = 1 if group_name == "Z9" else 4  # in Z3xZ3: 4 = (1, 1), order 3!
    phi = [0] * len(inc)
    phi[mid_slot] = delta_law

    # Generator shifts on g1, g2 (theta-INVARIANT!)
    if group_name == "Z9":
        d1, d2 = 1, (3 if insufficient_coverage else 2)
        if insufficient_coverage:
            d1 = 3  # Only subgroup {0, 3, 6} of order 3!
    else:
        # Z3xZ3: (1,0)=3 and (0,1)=1
        d1 = 3
        d2 = 3 if insufficient_coverage else 1

    if not include_zero_divisor_state:
        # 4 states {0,1,2,3}, 5 strictly non-invertible actions:
        # g1, g2: fix 0 (calibration hub), map {1,2,3}->3 (surjective distractor; never leak delta onto {0,1,2}!)
        # a_01: 0->1, 1->1, 2->0, 3->1 (image {0, 1})
        # a_12: 0->2, 1->2, 2->3, 3->2 (image {2, 3})
        # a_back: 0->3, 1->0, 2->0, 3->0 (image {0, 3})
        trans_raw = [
            (0, 3, 3, 3),  # g1: fixes 0, image {0, 3}
            (0, 3, 3, 3),  # g2: fixes 0, image {0, 3}
            (1, 1, 0, 1),  # a_01: 0->1
            (2, 2, 3, 2),  # a_12: 1->2, 2->3
            (3, 0, 0, 0),  # a_back: 1,2,3 -> 0
        ]
        deltas_raw = [d1, d2, 0, 0, 0]
        roles = ["g1", "g2", "a_01", "a_12", "a_back"]
    else:
        trans_raw = [
            (0, 3, 3, 3, 3),  # g1
            (0, 3, 3, 3, 3),  # g2
            (1, 1, 0, 1, 1),  # a_01
            (2, 2, 3, 2, 2),  # a_12
            (3, 0, 0, 0, 0),  # a_back
            (4, 4, 4, 4, 0),  # a_to4 (reaches zero-divisor state 4!)
        ]
        deltas_raw = [d1, d2, 0, 0, 0, 0]
        roles = ["g1", "g2", "a_01", "a_12", "a_back", "a_to4"]

    # Permute action labels randomly
    k = len(trans_raw)
    aperm = list(range(k))
    rng.shuffle(aperm)
    t_p = [trans_raw[aperm[i]] for i in range(k)]
    d_p = [deltas_raw[aperm[i]] for i in range(k)]
    rmap = {roles[aperm[i]]: i for i in range(k)}

    # Random observation state bijection h and random symbol bijection pi ~ Unif(S_9)!
    h_l = list(range(len(inc)))
    rng.shuffle(h_l)
    pi_l = list(range(9))
    rng.shuffle(pi_l)

    w = Order9LifetimeWorld(
        group_name=group_name,
        trans=t_p,
        deltas=d_p,
        phi=tuple(phi),
        incidences=inc,
        theta=theta,
        eta=eta,
        lam_r=lam_r,
        h_map=tuple(h_l),
        pi_map=tuple(pi_l),
        x0=rng.randrange(len(inc)),
        rng=rng,
        use_mask=True,
    )
    assert w.oracle_is_all_noninvertible()
    meta = {
        "rmap": rmap,
        "mid_slot": mid_slot,
        "group_name": group_name,
        "o_seq": (h_l[0], h_l[1], h_l[2]),
        "word_012": (rmap["a_01"], rmap["a_12"]),
        "pi": tuple(pi_l),
    }
    return w, meta


# ============================================================================
# Statistical Core: Universal M-ary Mixture Adjusted-Null E-Process
# ============================================================================

def m_ary_rho_sym(m_alpha: int, eta: float) -> float:
    return max(0.0, 1.0 - (m_alpha / (m_alpha - 1.0)) * eta)


def m_ary_adjusted_null_p(
    gap: int,
    lam_lb: float,
    read_order: int,
    m_alpha: int,
    eta_assumed: float,
    base_null: float | None = None,
) -> float:
    """
    Theorem 48.1(c): Exact conditional upper bound on P_0(Z_k = s | F_{k-1}) for a
    coordinatewise-bijective word under exogenous waiting `gap`, uniform hazard lower bound
    `lam_lb <= lam_r`, and symmetric M-ary noise `0 <= eta_assumed <= eta_true <= (M-1)/M`:
      p_null^{(M)}(g) = base_null + (1 - base_null) * rho_sym^m * (1 - lam_lb)^g
    Wait: for exact fresh-branch base_null = 1/M and no-refresh atom bound (1 + (M-1)*rho^m)/M:
      (1 - surv)*(1/M) + surv*(1 + (M-1)*rho^m)/M = 1/M + ((M-1)/M)*rho^m*surv!
    For subgroup-smear exclusion base_null = 1/3 (in Z_9):
      (1 - surv)*(1/3) + surv*(1 + 8*rho^m)/9  (upper bounded cleanly by base_null + (1 - base_null)*rho^m*surv!).
    """
    rho = m_ary_rho_sym(m_alpha, eta_assumed)
    b0 = (1.0 / m_alpha) if base_null is None else base_null
    surv = 1.0 if lam_lb <= 0.0 else ((1.0 - lam_lb) ** gap)
    atom_hi = (1.0 + (m_alpha - 1.0) * (rho ** read_order)) / m_alpha
    if atom_hi <= b0:
        return b0
    return (1.0 - surv) * b0 + surv * atom_hi


def choose_m_ary_gap(lam_lb: float, target_surv: float = 0.06, max_gap: int = 80) -> int:
    if lam_lb <= 0.0:
        return max_gap
    if lam_lb >= 1.0:
        return 1
    return min(max_gap, max(1, int(math.ceil(math.log(target_surv) / math.log(1.0 - lam_lb)))))


class DyadicMixtureEProcess:
    """
    Exact anytime-valid one-sided dyadic mixture e-process for Bernoulli indicators B_k in {0, 1}
    under composite conditional null P_0(B_k = 1 | F_{k-1}) <= p0:
      E_n = sum_{j=1}^J w_j * prod_{k=1}^n L_{c_j}(B_k),
    with normalized weights w_j proportional to 1/(j(j+1)) and grid c_j = p0 + (1 - p0) * 2^{-j}
    (spanning both strong signals near 1 and weak signals like p = p0 + 0.01!).
    Tracks log-wealth per component for numerical stability!
    """

    def __init__(self, p0: float, n_grid: int = 8):
        self.p0 = float(p0)
        self.n_grid = n_grid
        raw_w = [1.0 / (j * (j + 1)) for j in range(1, n_grid + 1)]
        sw = sum(raw_w)
        self.log_w = [math.log(w / sw) for w in raw_w]
        self.cs = [self.p0 + (1.0 - self.p0) * (0.5 ** j) for j in range(1, n_grid + 1)]
        self.log_h1 = [math.log(c / self.p0) for c in self.cs]
        self.log_h0 = [math.log((1.0 - c) / (1.0 - self.p0)) for c in self.cs]
        self.log_e = [0.0] * n_grid
        self.n = 0
        self.ones = 0

    def update(self, b: int) -> float:
        self.n += 1
        self.ones += b
        inc = self.log_h1 if b == 1 else self.log_h0
        for j in range(self.n_grid):
            self.log_e[j] += inc[j]
        return self.value()

    def value(self) -> float:
        m = max(self.log_w[j] + self.log_e[j] for j in range(self.n_grid))
        if m > 600.0:
            return math.exp(600.0)
        return math.exp(m) * sum(math.exp(self.log_w[j] + self.log_e[j] - m) for j in range(self.n_grid))

    def log_value(self) -> float:
        m = max(self.log_w[j] + self.log_e[j] for j in range(self.n_grid))
        return m + math.log(sum(math.exp(self.log_w[j] + self.log_e[j] - m) for j in range(self.n_grid)))


class MultiSymbolMixtureEProcess:
    """
    Exact anytime-valid multi-symbol adjusted-null mixture e-process over a pre-specified
    subset of candidate target values `targets` (e.g., all primitive-order non-identity
    displacements in T!). Averages DyadicMixtureEProcess(p0) uniformly over `targets`.
    """

    def __init__(self, targets: list[Any], p0: float, n_grid: int = 7):
        self.targets = list(targets)
        self.p0 = float(p0)
        self.procs = {t: DyadicMixtureEProcess(p0, n_grid=n_grid) for t in self.targets}
        self.n = 0

    def update(self, val: Any) -> float:
        self.n += 1
        for t, pr in self.procs.items():
            pr.update(1 if val == t else 0)
        return self.value()

    def value(self) -> float:
        if not self.targets:
            return 1.0
        log_vals = [pr.log_value() for pr in self.procs.values()]
        m = max(log_vals)
        if m > 600.0:
            return math.exp(600.0)
        return (math.exp(m) * sum(math.exp(lv - m) for lv in log_vals)) / len(self.targets)

    def best_target(self) -> tuple[Any, float]:
        best_t = max(self.targets, key=lambda t: self.procs[t].log_value())
        return best_t, self.procs[best_t].value()


class DirichletUniformityEProcess:
    """
    Exact anytime-valid Dirichlet-Multinomial mixture e-process on N = M^3 bins against a
    FULL-FILTRATION conservative persistent-mask adjusted uniform null:
      Under mask survival s <= surv_lb (even at n=1, across arbitrary shifts d_a, arbitrary
      within-window refreshes, and full observation history F_{n-1}) and symmetric noise
      0 <= eta_assumed <= eta_true <= (M-1)/M:
        - Fresh branch (prob >= 1 - surv_lb) on a distractor triple: exact 1 / N.
        - Survival branch (prob <= surv_lb): every single tuple atom has conditional probability
          at most (1 - eta_true)^3 <= (1 - eta_assumed)^3.
      Therefore, for EVERY y in Sigma^3 and EVERY past F_{n-1}:
        P_0(Y_n = y | F_{n-1}) <= p_bar_safe = (1 - surv_lb)/N + surv_lb * (1 - eta_assumed)^3,
      and hence E_0[P_hat_{n-1}(Y_n) / p_bar_safe | F_{n-1}] <= sum_y P_hat_{n-1}(y) = 1!
    """

    def __init__(
        self,
        num_bins: int,
        alpha0: float = 0.5,
        surv_lb: float = 0.0,
        m_alpha: int = 9,
        eta_assumed: float = 0.05,
    ):
        self.N = num_bins
        self.a0 = alpha0
        self.surv_lb = float(surv_lb)
        self.m_alpha = int(m_alpha)
        self.p_bar_safe = (1.0 - self.surv_lb) / self.N + self.surv_lb * ((1.0 - float(eta_assumed)) ** 3)
        self.log_p_bar_safe = math.log(self.p_bar_safe)
        self.counts: dict[Any, int] = collections.defaultdict(int)
        self.n = 0
        self.log_e = 0.0

    def update(self, key: tuple[int, ...]) -> float:
        c = self.counts[key]
        p_hat = (c + self.a0) / (self.n + self.N * self.a0)
        self.log_e += math.log(p_hat) - self.log_p_bar_safe
        self.counts[key] = c + 1
        self.n += 1
        return math.exp(min(600.0, self.log_e))


# ============================================================================
# Endogenous Operator Algebra Induction (NO Group Table, NO Named Menu!)
# ============================================================================

def compose_perm(p_outer: tuple[int, ...], p_inner: tuple[int, ...]) -> tuple[int, ...]:
    """Function composition (p_outer o p_inner)(x) = p_outer[p_inner[x]]."""
    return tuple(p_outer[p_inner[x]] for x in range(len(p_inner)))


def invert_perm(p: tuple[int, ...]) -> tuple[int, ...]:
    inv = [0] * len(p)
    for x, y in enumerate(p):
        inv[y] = x
    return tuple(inv)


def perm_power(p: tuple[int, ...], k: int) -> tuple[int, ...]:
    m = len(p)
    if k == 0:
        return tuple(range(m))
    if k < 0:
        return perm_power(invert_perm(p), -k)
    res = tuple(range(m))
    base = p
    e = k
    while e > 0:
        if e & 1:
            res = compose_perm(base, res)
        base = compose_perm(base, base)
        e >>= 1
    return res


def perm_order(p: tuple[int, ...]) -> int:
    """Exact permutation order via cycle-decomposition LCM (valid for all p in S_M)."""
    m = len(p)
    visited = [False] * m
    order = 1
    for i in range(m):
        if visited[i]:
            continue
        cur = i
        cyc = 0
        while not visited[cur]:
            visited[cur] = True
            cur = p[cur]
            cyc += 1
        order = math.lcm(order, cyc)
    return order


class InducedOperatorAlgebra:
    """
    Executable, relabeling-equivariant translation algebra induced PURELY from
    empirical 2-read transition matrices M_a[y1][y2] on unlabeled alphabet Sigma={0..M-1}!
    Zero hardcoded group table, zero selection from named groups!
    Checks BOTH |T| == M AND sharp transitivity (regularity: unique sigma_{u->v} for all u, v)!
    """

    def __init__(self, m_alpha: int):
        self.M = m_alpha
        self.ident = tuple(range(m_alpha))
        self._reset_derived()

    def _reset_derived(self) -> None:
        self.generators: list[tuple[int, ...]] = []
        self.elements: list[tuple[int, ...]] = []
        self.elem_set: set[tuple[int, ...]] = set()
        self.is_regular: bool = False
        self.is_abelian: bool = False
        self.exponent: int = 1
        self.max_elem_order: int = 1
        self.disp: dict[tuple[int, int], tuple[int, ...]] = {}
        self.primitive_elems: list[tuple[int, ...]] = []
        self.non_id_elems: list[tuple[int, ...]] = []

    def induce_from_permutations(self, perms: list[tuple[int, ...]]) -> bool:
        """
        Generates exact closure T = <perms> <= S_M by BFS (capped at M+1 so non-regular groups
        abort cleanly in O(|perms| * M^2) time without blowing up S_M!).
        Validates every generator is an exact bijection on range(M), clears all derived fields
        on failure, and returns True iff T is a regular (sharply transitive, |T| == M) group on Sigma.
        """
        self._reset_derived()
        target_set = set(range(self.M))
        if not perms or not all(len(p) == self.M and set(p) == target_set for p in perms):
            return False
        self.generators = list(perms)
        seen: set[tuple[int, ...]] = {self.ident}
        q: collections.deque[tuple[int, ...]] = collections.deque([self.ident])

        while q:
            cur = q.popleft()
            for g in perms:
                nxt = compose_perm(g, cur)
                if nxt not in seen:
                    seen.add(nxt)
                    if len(seen) > self.M:
                        self._reset_derived()
                        return False
                    q.append(nxt)

        # Verify sharp transitivity (regularity): for every (u, v), unique sigma in T with sigma[u] == v!
        if len(seen) != self.M:
            self._reset_derived()
            self.elements = sorted(seen)
            self.elem_set = seen
            return False

        disp: dict[tuple[int, int], tuple[int, ...]] = {}
        for sig in seen:
            for u in range(self.M):
                pair = (u, sig[u])
                if pair in disp:
                    self._reset_derived()
                    return False
                disp[pair] = sig
        if len(disp) != self.M * self.M:
            self._reset_derived()
            return False

        self.elements = sorted(seen)
        self.elem_set = seen
        self.disp = disp
        self.is_regular = True
        self.is_abelian = all(
            compose_perm(g1, g2) == compose_perm(g2, g1)
            for g1 in perms
            for g2 in perms
        )
        orders = [perm_order(s) for s in self.elements]
        self.max_elem_order = max(orders)
        exp = 1
        for o in orders:
            exp = math.lcm(exp, o)
        self.exponent = exp
        self.non_id_elems = [s for s in self.elements if s != self.ident]
        self.primitive_elems = [s for s in self.elements if perm_order(s) == self.max_elem_order]
        return True

    def displacement(self, u: int, v: int) -> tuple[int, ...]:
        """Origin-free unique learned translation sigma_{u->v} in T mapping u to v."""
        return self.disp[(u, v)]

    def eval_3read_word(self, y0: int, y1: int, y2: int, word_ab: tuple[int, int]) -> tuple[int, ...]:
        """
        Evaluates origin-free displacement power word delta_1^a o delta_2^b in T,
        where delta_1 = sigma_{y0->y1}, delta_2 = sigma_{y1->y2}!
        - (1, 0): y1 - y0
        - (0, 1): y2 - y1
        - (1, 1): y2 - y0
        - (1, 2): (y1 - y0) + 2(y2 - y1) = 2*y2 - y0 - y1  (midpoint at y2!)
        - (1, -1): (y1 - y0) - (y2 - y1) = 2*y1 - y0 - y2  (midpoint at y1!)
        - (2, 1): 2(y1 - y0) + (y2 - y1) = y1 + y2 - 2*y0  (midpoint at y0!)
        """
        a, b = word_ab
        d1 = self.disp[(y0, y1)]
        d2 = self.disp[(y1, y2)]
        return compose_perm(perm_power(d1, a), perm_power(d2, b))

    def complete_third(self, y0: int, y1: int, word_ab: tuple[int, int], target_disp: tuple[int, ...]) -> int | None:
        """
        Zero-shot completion of unseen pair (y0, y1) -> y2 given synthesized displacement word
        and certified target displacement `target_disp` in T!
        """
        matches = [y2 for y2 in range(self.M) if self.eval_3read_word(y0, y1, y2, word_ab) == target_disp]
        return matches[0] if len(matches) == 1 else None

    def disclosed_displacement_language(self) -> list[tuple[int, int]]:
        """
        Disclosed finite 6-word origin-free displacement language L_disp (deduplicated modulo
        equivalence in the induced algebra T itself! Notice: in Z3xZ3, (1,2), (1,-1), (2,1)
        all evaluate to equivalent symmetric words, whereas in Z9 they are 3 distinct words!).
        """
        raw_words = [(1, 0), (0, 1), (1, 1), (1, 2), (1, -1), (2, 1)]
        # Deduplicate words that yield identical maps up to inversion on T!
        if self.exponent == 3:
            # In exponent 3, (1,-1) = (1,2) and (2,1) = -(1,2), so only 1 distinct 3-read word!
            return [(1, 0), (0, 1), (1, 1), (1, 2)]
        return raw_words


def extract_permutation_from_counts(
    counts: list[list[int]],
    min_row_samples: int = 3,
    min_peak_frac: float = 0.42,
) -> tuple[bool, tuple[int, ...], float]:
    """
    Extracts a deterministic bijection T_a: Sigma -> Sigma from empirical 2-read transition
    counts M_a[y1][y2], requiring sufficient row support, high peak concentration, AND bijectivity!
    """
    M = len(counts)
    perm = []
    peaks = []
    for y1 in range(M):
        row = counts[y1]
        tot = sum(row)
        if tot < min_row_samples:
            return False, (), 0.0
        best_y2 = max(range(M), key=lambda j: row[j])
        frac = row[best_y2] / tot
        if frac < min_peak_frac:
            return False, (), frac
        perm.append(best_y2)
        peaks.append(frac)
    if len(set(perm)) != M:
        return False, (), min(peaks)
    return True, tuple(perm), statistics.mean(peaks)


# ============================================================================
# Living Transition Map (Reachability-Aware & Safe-Waiting Enabled)
# ============================================================================

class LivingMap:
    """Online transition map with reachability queries & map-guided safe waiting."""

    def __init__(self, num_actions: int):
        self.num_actions = num_actions
        self.states: set[int] = set()
        self.trans: dict[tuple[int, int], int] = {}
        self.dirty_actions: set[int] = set()
        self.revision_count: int = 0

    def observe(self, o_prev: int, a: int, o_nxt: int) -> bool:
        self.states.add(o_prev)
        self.states.add(o_nxt)
        key = (o_prev, a)
        old = self.trans.get(key)
        self.trans[key] = o_nxt
        if old is not None and old != o_nxt:
            self.dirty_actions.add(a)
            self.revision_count += 1
            return True
        return False

    def shortest_path(self, src: int, dst: int, max_len: int = 12) -> tuple[int, ...] | None:
        if src == dst:
            return ()
        q: collections.deque[tuple[int, tuple[int, ...]]] = collections.deque([(src, ())])
        seen = {src}
        while q:
            u, p = q.popleft()
            if len(p) >= max_len:
                continue
            for a in range(self.num_actions):
                v = self.trans.get((u, a))
                if v is None:
                    continue
                if v == dst:
                    return p + (a,)
                if v not in seen:
                    seen.add(v)
                    q.append((v, p + (a,)))
        return None

    def apply_word(self, s: int, word: tuple[int, ...]) -> int | None:
        cur = s
        for a in word:
            nxt = self.trans.get((cur, a))
            if nxt is None:
                return None
            cur = nxt
        return cur

    def safe_wait_action(self, cur_o: int) -> int | None:
        """
        Map-guided safe wait: prefers a known self-loop at cur_o, else any known action
        whose destination can return to cur_o in the current map (avoids known absorbing sinks!).
        Returns None if cur_o has no known returning action yet.
        """
        for a in range(self.num_actions):
            if self.trans.get((cur_o, a)) == cur_o:
                return a
        for a in range(self.num_actions):
            nxt = self.trans.get((cur_o, a))
            if nxt is not None and self.shortest_path(nxt, cur_o) is not None:
                return a
        return None

    def find_synchronizers(self, max_len: int = 3, limit: int = 32) -> list[tuple[tuple[int, ...], int]]:
        st_list = sorted(self.states)
        if len(st_list) <= 1:
            return []
        found: list[tuple[tuple[int, ...], int]] = []
        seen_w: set[tuple[int, ...]] = set()
        for L in range(1, max_len + 1):
            for w in itertools.product(range(self.num_actions), repeat=L):
                if any(
                    w[i:j] in seen_w
                    for i in range(L)
                    for j in range(i + 1, L + 1)
                    if (i != 0 or j != L)
                ):
                    continue
                img: set[int] = set()
                ok = True
                for s in st_list:
                    ns = self.apply_word(s, w)
                    if ns is None:
                        ok = False
                        break
                    img.add(ns)
                if ok and len(img) == 1 and w not in seen_w:
                    seen_w.add(w)
                    found.append((w, next(iter(img))))
                    if len(found) >= limit:
                        return found
        return found


# ============================================================================
# L3 Observer: Operator-Inducing & Displacement-Synthesizing Agent
# ============================================================================

class AlgebraicInquiryAgent:
    """
    Single reset-free observer operating STRICTLY through PublicWorldView:
      1. Builds LivingMap online (zero resets!).
      2. Discovers non-identity 2-read closed-loop operators M_a[y1][y2] at the calibration
         hub (by interleaving known self-loops with strict 1-tick fresh-read barrier so all
         M symbols are visited uniformly even at low lam_r!).
      3. Induces executable regular translation group T = <T_a> <= S_M (NO group table,
         NO named-group menu!). Honestly abstains if |T| < M or non-transitive!
      4. Searches the disclosed 6-word origin-free displacement language L_disp on a
         pre-committed discovery split (or fixed template (1,2) when fixed_mid3_only=True).
      5. Freezes the synthesized (path, word_ab) and certifies it on STRICTLY FRESH spaced
         windows using Theorem 48.1(c)'s M-ary Mixture Adjusted-Null E-Process (with both
         primitive-order null 1/9 AND subgroup-smear exclusion > 1/3!).
      6. Monitors operator consistency & held-out displacement accuracy to detect mid-lifetime
         algebra drift (e.g. Z9 -> Z3xZ3), re-induce T_new, and recover!
    """

    def __init__(
        self,
        num_actions: int,
        m_alpha: int,
        lam_lb: float = 0.04,
        eta_assumed: float = 0.05,
        a0_harmonic: float = 50.0,
        fixed_mid3_only: bool = False,
        freeze_algebra: bool = False,
    ):
        self.num_actions = num_actions
        self.M = m_alpha
        self.lam_lb = lam_lb
        self.eta_assumed = eta_assumed
        self.a0_harmonic = a0_harmonic
        self.fixed_mid3_only = fixed_mid3_only
        self.freeze_algebra = freeze_algebra

        self.map = LivingMap(num_actions)
        self.algebra = InducedOperatorAlgebra(m_alpha)
        self.o_cur: int = -1
        self.y_cur: int = 0
        self.ticks_used: int = 0
        self.last_scored_tick: int = -1
        self.launch_index: int = 0

        # Active synthesized relation & diagnostics
        self.status: str = "uncalibrated"
        self.cal_hub: int | None = None
        self.cal_loops: list[int] = []
        self.active_path: tuple[int, tuple[int, int]] | None = None  # (entry_o, (a1, a2))
        self.active_word: tuple[int, int] | None = None
        self.active_target: tuple[int, ...] | None = None
        self.calibration_ticks: int = 0
        self.peak_workspace_bytes: int = 0
        self.seen_pairs_by_path: dict[tuple[int, tuple[int, int]], set[tuple[int, int]]] = collections.defaultdict(set)
        self.drift_sr_stat: float = 0.0
        self.last_diagnosis: str = "none"

    def sync_obs(self, world: PublicWorldView) -> None:
        self.o_cur, self.y_cur = world.current_obs()
        self.map.states.add(self.o_cur)

    def _act(self, world: PublicWorldView, a: int) -> tuple[int, int]:
        o_prev = self.o_cur
        o_nxt, y_nxt = world.step(a)
        self.ticks_used += 1
        self.map.observe(o_prev, a, o_nxt)
        self.o_cur, self.y_cur = o_nxt, y_nxt
        return o_nxt, y_nxt

    def explore_map(self, world: PublicWorldView, tick_budget: int) -> None:
        start = self.ticks_used
        while self.ticks_used - start < tick_budget:
            chosen = None
            for a in range(self.num_actions):
                if (self.o_cur, a) not in self.map.trans:
                    chosen = a
                    break
            if chosen is not None:
                self._act(world, chosen)
                continue
            best_path = None
            for s in sorted(self.map.states):
                if any((s, a) not in self.map.trans for a in range(self.num_actions)):
                    p = self.map.shortest_path(self.o_cur, s)
                    if p is not None and (best_path is None or len(p) < len(best_path)):
                        best_path = p
            if best_path is None:
                break
            for a in best_path:
                if self.ticks_used - start >= tick_budget:
                    break
                self._act(world, a)

    def _navigate_to(self, world: PublicWorldView, dst: int, tick_limit: int) -> bool:
        if self.o_cur == dst:
            return True
        path = self.map.shortest_path(self.o_cur, dst)
        if path is None:
            return False
        for a in path:
            if self.ticks_used >= tick_limit:
                return False
            self._act(world, a)
        return self.o_cur == dst

    def _wait_safe_ticks(self, world: PublicWorldView, n_ticks: int, tick_limit: int) -> bool:
        for _ in range(n_ticks):
            if self.ticks_used >= tick_limit:
                return False
            a = self.map.safe_wait_action(self.o_cur)
            if a is None:
                a = 0
            self._act(world, a)
        return True

    def induce_algebra_online(
        self,
        world: PublicWorldView,
        tick_limit: int,
        pairs_per_loop: int = 110,
        seed: int = 0,
    ) -> bool:
        """
        Induces the regular translation group T <= S_M from self-loop 2-read interventions
        on the living map, interleaving all discovered self-loops at the richest hub so the
        random walk on q mixes cleanly across all M symbols even at low lam_r!
        """
        t0 = self.ticks_used
        # Find hub state with the most distinct self-loops
        best_hub = None
        best_loops: list[int] = []
        for s in sorted(self.map.states):
            loops = [a for a in range(self.num_actions) if self.map.trans.get((s, a)) == s]
            if len(loops) > len(best_loops):
                best_hub = s
                best_loops = loops
        if best_hub is None or not best_loops:
            self.status = "no_calibration_loops"
            return False

        self.cal_hub = best_hub
        self.cal_loops = best_loops
        if not self._navigate_to(world, best_hub, tick_limit):
            return False

        counts = {a: [[0] * self.M for _ in range(self.M)] for a in best_loops}
        rng_cal = random.Random(seed + 1337 + self.ticks_used)
        total_pairs = pairs_per_loop * len(best_loops)

        for step_i in range(total_pairs):
            if self.ticks_used + 2 >= tick_limit:
                break
            if self.o_cur != best_hub:
                if not self._navigate_to(world, best_hub, tick_limit):
                    break
            # Fresh-read barrier: advance 1 or 2 random loop steps so y_cur is strictly fresh & mixes even involutions!
            for _ in range(1 + rng_cal.randrange(2)):
                if self.ticks_used + 2 >= tick_limit:
                    break
                a_mix = best_loops[rng_cal.randrange(len(best_loops))]
                self._act(world, a_mix)
            if self.o_cur != best_hub:
                continue
            y1 = self.y_cur
            t1 = self.ticks_used
            if t1 <= self.last_scored_tick:
                raise RuntimeError("Overlapping calibration emission")
            self.last_scored_tick = t1

            a_test = best_loops[step_i % len(best_loops)]
            self._act(world, a_test)
            if self.o_cur != best_hub:
                continue
            y2 = self.y_cur
            t2 = self.ticks_used
            if t2 <= self.last_scored_tick:
                raise RuntimeError("Overlapping calibration emission")
            self.last_scored_tick = t2
            counts[a_test][y1][y2] += 1

        self.calibration_ticks += self.ticks_used - t0
        self.peak_workspace_bytes = max(self.peak_workspace_bytes, deep_bytes(counts))

        recovered_perms: list[tuple[int, ...]] = []
        for a in best_loops:
            ok, perm, _ = extract_permutation_from_counts(counts[a], min_row_samples=3, min_peak_frac=0.40)
            if ok and perm != self.algebra.ident:
                recovered_perms.append(perm)

        alg = InducedOperatorAlgebra(self.M)
        if not recovered_perms or not alg.induce_from_permutations(recovered_perms):
            self.algebra = alg
            self.status = "insufficient_algebra_coverage"
            return False

        self.algebra = alg
        self.status = "algebra_induced"
        return True

    def _sample_3read_once(
        self,
        world: PublicWorldView,
        entry_o: int,
        word_act: tuple[int, int],
        gap_ticks: int,
        tick_limit: int,
    ) -> tuple[bool, tuple[int, int, int]]:
        """
        Executes one spaced, strictly fresh 3-read tuple (y0, y1, y2) starting at `entry_o`
        and executing `word_act = (a1, a2)`. Enforces fresh-read barrier via RuntimeError!
        """
        t_start = self.ticks_used
        path = self.map.shortest_path(self.o_cur, entry_o)
        if path is None:
            return False, (0, 0, 0)
        extra = max(0, gap_ticks - len(path))
        if not self._wait_safe_ticks(world, extra, tick_limit):
            return False, (0, 0, 0)
        if not self._navigate_to(world, entry_o, tick_limit):
            return False, (0, 0, 0)
        rem = gap_ticks - (self.ticks_used - t_start)
        if rem > 0:
            if not self._wait_safe_ticks(world, rem, tick_limit):
                return False, (0, 0, 0)
            if not self._navigate_to(world, entry_o, tick_limit):
                return False, (0, 0, 0)

        # Fresh-read barrier for offset 0!
        if self.ticks_used <= self.last_scored_tick:
            a_safe = self.map.safe_wait_action(entry_o)
            if a_safe is None or self.ticks_used >= tick_limit:
                return False, (0, 0, 0)
            self._act(world, a_safe)
            if self.o_cur != entry_o and not self._navigate_to(world, entry_o, tick_limit):
                return False, (0, 0, 0)
        if self.ticks_used <= self.last_scored_tick:
            raise RuntimeError("Overlapping 3-read emission at offset 0")
        y0 = self.y_cur
        self.last_scored_tick = self.ticks_used

        if self.ticks_used + 2 > tick_limit:
            return False, (0, 0, 0)
        self._act(world, word_act[0])
        if self.ticks_used <= self.last_scored_tick:
            raise RuntimeError("Overlapping 3-read emission at offset 1")
        y1 = self.y_cur
        self.last_scored_tick = self.ticks_used

        self._act(world, word_act[1])
        if self.ticks_used <= self.last_scored_tick:
            raise RuntimeError("Overlapping 3-read emission at offset 2")
        y2 = self.y_cur
        self.last_scored_tick = self.ticks_used
        return True, (y0, y1, y2)

    def _enumerate_3state_paths(self) -> list[tuple[int, tuple[int, int]]]:
        """Enumerates distinct unordered 3-state sets reachable via 2-step trajectories on LivingMap."""
        paths: list[tuple[int, tuple[int, int]]] = []
        seen_sets: set[frozenset[int]] = set()
        # Start from hub with self-loops first if present, then all other observed states
        hub = self.cal_hub
        if hub is None:
            best_h, best_c = None, 0
            for s in sorted(self.map.states):
                c = sum(1 for a in range(self.num_actions) if self.map.trans.get((s, a)) == s)
                if c > best_c:
                    best_h, best_c = s, c
            hub = best_h
        entries = ([hub] if hub is not None else []) + [
            s for s in sorted(self.map.states) if s != hub
        ]
        for o0 in entries:
            for a1 in range(self.num_actions):
                o1 = self.map.trans.get((o0, a1))
                if o1 is None or o1 == o0:
                    continue
                for a2 in range(self.num_actions):
                    o2 = self.map.trans.get((o1, a2))
                    if o2 is None or o2 == o0 or o2 == o1:
                        continue
                    sset = frozenset((o0, o1, o2))
                    if sset not in seen_sets:
                        seen_sets.add(sset)
                        paths.append((o0, (a1, a2)))
        return paths

    def discover_and_certify(
        self,
        world: PublicWorldView,
        tick_limit: int,
        seed: int = 0,
        skip_induction: bool = False,
        explore_budget: int = 60,
        cal_pairs_per_loop: int = 110,
        screen_samples: int = 12,
        cert_quota: int = 35,
    ) -> dict[str, Any]:
        """
        Single-lifetime reset-free pipeline (through PublicWorldView):
          1. Online map exploration + 2-read operator induction -> T <= S_M.
          2. For each distinct unordered 3-state trajectory on the map:
             - Collect up to `screen_samples` spaced fresh tuples ONLY to rank candidate midpoint
               words in L_disp (pre-committed discovery split — ZERO reuse in certification!).
             - Freeze top candidate word (or fixed (1,2) when fixed_mid3_only=True) and run
               STRICTLY FRESH spaced certification under FULL harmonic threshold A_k = A_0*k*(k+1)
               on BOTH primitive-order null p_0(1/9) AND subgroup-smear exclusion p_sub(1/3),
               requiring BOTH mixtures to exceed A_k AND agree on the EXACT SAME target displacement!
        """
        if self.o_cur == -1:
            self.sync_obs(world)
        self.explore_map(world, min(explore_budget, max(0, tick_limit - self.ticks_used)))

        if not skip_induction:
            if not self.induce_algebra_online(world, tick_limit, pairs_per_loop=cal_pairs_per_loop, seed=seed):
                return {
                    "identified": False,
                    "status": self.status,
                    "ticks": self.ticks_used,
                    "cal_ticks": self.calibration_ticks,
                }

        if not self.algebra.is_regular:
            return {
                "identified": False,
                "status": self.status,
                "ticks": self.ticks_used,
                "cal_ticks": self.calibration_ticks,
            }

        words_lang = [(1, 2)] if self.fixed_mid3_only else [
            w for w in self.algebra.disclosed_displacement_language() if w not in ((1, 0), (0, 1), (1, 1))
        ]
        gap = choose_m_ary_gap(self.lam_lb, target_surv=0.12, max_gap=75)
        p0_prim = m_ary_adjusted_null_p(gap, self.lam_lb, 3, self.M, self.eta_assumed, base_null=1.0 / self.M)
        p0_sub = (
            m_ary_adjusted_null_p(gap, self.lam_lb, 3, self.M, self.eta_assumed, base_null=1.0 / 3.0)
            if self.algebra.exponent == 9
            else p0_prim
        )

        paths = self._enumerate_3state_paths()
        for entry_o, word_act in paths:
            if self.ticks_used >= tick_limit:
                break
            pkey = (entry_o, word_act)
            # Phase A: Pre-committed discovery split (ONLY to select midpoint word in L_disp!)
            if len(words_lang) == 1:
                chosen_word = words_lang[0]
            else:
                scr_tuples: list[tuple[int, int, int]] = []
                for _ in range(screen_samples):
                    ok, tup = self._sample_3read_once(world, entry_o, word_act, gap, tick_limit)
                    if not ok:
                        break
                    self.seen_pairs_by_path[pkey].add((tup[0], tup[1]))
                    scr_tuples.append(tup)
                if len(scr_tuples) < 4:
                    continue
                best_w = words_lang[0]
                best_cnt = -1
                prim_set = set(self.algebra.primitive_elems)
                for w_ab in words_lang:
                    cnts = collections.Counter(self.algebra.eval_3read_word(*t, w_ab) for t in scr_tuples)
                    top_prim = max((c for d, c in cnts.items() if d in prim_set), default=0)
                    if top_prim > best_cnt:
                        best_cnt = top_prim
                        best_w = w_ab
                if best_cnt < 3:
                    continue
                chosen_word = best_w

            # Phase B: Strictly FRESH certification under FULL harmonic A_k = A_0 * k * (k + 1)
            # on BOTH primary (1/9) and subgroup-smear exclusion (1/3) with EXACT same-target match!
            self.launch_index += 1
            k = self.launch_index
            thresh = self.a0_harmonic * k * (k + 1)
            e_prim = MultiSymbolMixtureEProcess(self.algebra.primitive_elems, p0=p0_prim, n_grid=7)
            e_sub = MultiSymbolMixtureEProcess(self.algebra.primitive_elems, p0=p0_sub, n_grid=6)
            eff_quota = max(90, cert_quota, int(6.5 * math.log(max(thresh, 10.0))) + 45)
            self.peak_workspace_bytes = max(self.peak_workspace_bytes, deep_bytes((e_prim, e_sub)))

            for s_idx in range(1, eff_quota + 1):
                if self.ticks_used >= tick_limit:
                    break
                ok, tup = self._sample_3read_once(world, entry_o, word_act, gap, tick_limit)
                if not ok:
                    break
                self.seen_pairs_by_path[pkey].add((tup[0], tup[1]))
                disp = self.algebra.eval_3read_word(*tup, chosen_word)
                v_prim = e_prim.update(disp)
                v_sub = e_sub.update(disp)
                if v_prim >= thresh and v_sub >= thresh:
                    best_t_prim, _ = e_prim.best_target()
                    best_t_sub, _ = e_sub.best_target()
                    if best_t_prim == best_t_sub:
                        self.active_path = pkey
                        self.active_word = chosen_word
                        self.active_target = best_t_prim
                        self.drift_sr_stat = 0.0
                        self.status = "certified_high"
                        return {
                            "identified": True,
                            "status": self.status,
                            "path": self.active_path,
                            "word": chosen_word,
                            "target": best_t_prim,
                            "ticks": self.ticks_used,
                            "cal_ticks": self.calibration_ticks,
                        }
                if s_idx >= 12 and v_prim <= 0.50:
                    break

        self.active_path = None
        self.active_word = None
        self.active_target = None
        self.status = "unidentified"
        return {
            "identified": False,
            "status": self.status,
            "ticks": self.ticks_used,
            "cal_ticks": self.calibration_ticks,
        }

    def audit_operators_against_current_algebra(
        self,
        world: PublicWorldView,
        tick_limit: int,
        pairs_per_loop: int = 55,
        seed: int = 0,
    ) -> tuple[str, list[tuple[int, ...]]]:
        """
        Explicit 2-read self-loop operator-consistency audit:
        Samples fresh self-loop transitions at `self.cal_hub` and checks whether ALL recovered
        non-identity permutations still belong to `self.algebra.elem_set`!
        Returns one of:
          - ("insufficient_data", [])  : tick budget exhausted before recovering any operator
          - ("in_old_algebra", perms)  : all recovered operators still lie inside T_old!
          - ("outside_old_algebra", perms): at least one recovered operator left T_old!
        """
        if self.cal_hub is None or not self.cal_loops:
            return "insufficient_data", []
        rng_a = random.Random(seed + 55113)
        counts = {a: [[0] * self.M for _ in range(self.M)] for a in self.cal_loops}
        total_pairs = pairs_per_loop * len(self.cal_loops)
        got_pairs = 0
        for step_i in range(total_pairs):
            if self.ticks_used + 2 >= tick_limit:
                break
            if self.o_cur != self.cal_hub:
                if not self._navigate_to(world, self.cal_hub, tick_limit):
                    break
            for _ in range(1 + rng_a.randrange(2)):
                if self.ticks_used + 2 >= tick_limit:
                    break
                a_mix = self.cal_loops[rng_a.randrange(len(self.cal_loops))]
                self._act(world, a_mix)
            if self.o_cur != self.cal_hub:
                continue
            y1 = self.y_cur
            t1 = self.ticks_used
            if t1 <= self.last_scored_tick:
                raise RuntimeError("Overlapping audit emission")
            self.last_scored_tick = t1
            a_test = self.cal_loops[step_i % len(self.cal_loops)]
            self._act(world, a_test)
            if self.o_cur != self.cal_hub:
                continue
            y2 = self.y_cur
            t2 = self.ticks_used
            if t2 <= self.last_scored_tick:
                raise RuntimeError("Overlapping audit emission")
            self.last_scored_tick = t2
            counts[a_test][y1][y2] += 1
            got_pairs += 1

        if got_pairs < 15 * len(self.cal_loops):
            return "insufficient_data", []

        recovered: list[tuple[int, ...]] = []
        for a in self.cal_loops:
            ok, perm, _ = extract_permutation_from_counts(counts[a], min_row_samples=2, min_peak_frac=0.40)
            if ok and perm != self.algebra.ident:
                recovered.append(perm)
        if not recovered:
            return "outside_old_algebra", []
        if all(p in self.algebra.elem_set for p in recovered):
            return "in_old_algebra", recovered
        return "outside_old_algebra", recovered

    def monitor_step(
        self,
        world: PublicWorldView,
        tick_limit: int,
        seed: int = 0,
        sr_c_mon: float = 0.48,
        sr_c_drop: float = 0.22,
        sr_thresh: float = 80.0,
    ) -> dict[str, Any]:
        """
        Continuous autonomous monitoring macro-step (NO external drift timestamp!):
          1. Collects ONE spaced 3-read window on the active relation and updates the
             downward Shiryaev-Roberts statistic against match-rate collapse.
          2. If SR stays below `sr_thresh`: returns `monitored_ok` (zero false alarm).
          3. If SR alarms: runs `audit_operators_against_current_algebra` to distinguish:
               - `insufficient_data`: budget exhausted (never misclassified as drift!)
               - `same_algebra_law_change`: operators STILL in T_old -> re-synthesizes word
                 inside T_old WITHOUT algebra re-induction!
               - `algebra_changed`: operators LEFT T_old -> re-induces T_new (unless frozen)
                 and re-synthesizes the 3-read law!
        """
        if self.active_path is None or self.active_word is None or self.active_target is None:
            return {"event": "no_active_law", "alarm": False, "recovered": False, "ticks": self.ticks_used}

        gap = choose_m_ary_gap(self.lam_lb, target_surv=0.12, max_gap=75)
        entry_o, word_act = self.active_path
        ok, tup = self._sample_3read_once(world, entry_o, word_act, gap, tick_limit)
        if not ok:
            return {"event": "insufficient_data", "alarm": False, "recovered": False, "ticks": self.ticks_used}

        hit = 1 if self.algebra.eval_3read_word(*tup, self.active_word) == self.active_target else 0
        lr = (sr_c_drop / sr_c_mon) if hit == 1 else ((1.0 - sr_c_drop) / (1.0 - sr_c_mon))
        self.drift_sr_stat = (1.0 + self.drift_sr_stat) * lr
        if self.drift_sr_stat < sr_thresh:
            return {"event": "monitored_ok", "alarm": False, "recovered": True, "ticks": self.ticks_used}

        # Continuous SR alarm fired -> diagnose operators against T_old!
        alarm_tick = self.ticks_used
        self.drift_sr_stat = 0.0
        old_exp = self.algebra.exponent
        op_verdict, _ = self.audit_operators_against_current_algebra(
            world, tick_limit, pairs_per_loop=90, seed=seed + self.ticks_used
        )
        if op_verdict == "insufficient_data":
            self.last_diagnosis = "insufficient_data"
            return {
                "event": "insufficient_data",
                "alarm": True,
                "alarm_tick": alarm_tick,
                "diagnosis": "insufficient_data",
                "recovered": False,
                "ticks": self.ticks_used,
            }

        self.seen_pairs_by_path.clear()
        if op_verdict == "in_old_algebra":
            self.last_diagnosis = "same_algebra_law_change"
            res = self.discover_and_certify(
                world, tick_limit, seed=seed + 7777, skip_induction=True,
                explore_budget=0, screen_samples=12, cert_quota=35,
            )
            return {
                "event": "drift_alarm",
                "alarm": True,
                "alarm_tick": alarm_tick,
                "diagnosis": "same_algebra_law_change",
                "old_exponent": old_exp,
                "new_exponent": self.algebra.exponent,
                "recovered": bool(res["identified"]),
                "ticks": self.ticks_used,
            }

        self.last_diagnosis = "algebra_changed"
        res = self.discover_and_certify(
            world, tick_limit, seed=seed + 9999, skip_induction=self.freeze_algebra,
            explore_budget=10, cal_pairs_per_loop=110, screen_samples=12, cert_quota=35,
        )
        return {
            "event": "drift_alarm",
            "alarm": True,
            "alarm_tick": alarm_tick,
            "diagnosis": "algebra_changed",
            "old_exponent": old_exp,
            "new_exponent": self.algebra.exponent,
            "recovered": bool(res["identified"]),
            "ticks": self.ticks_used,
        }

    def declared_obs_triple(self) -> tuple[int, int, int] | None:
        if self.active_path is None:
            return None
        e0, (a1, a2) = self.active_path
        o1 = self.map.trans.get((e0, a1))
        if o1 is None:
            return None
        o2 = self.map.trans.get((o1, a2))
        if o2 is None:
            return None
        return (e0, o1, o2)

    def predict_heldout_third(self, y0: int, y1: int) -> int | None:
        if self.active_word is None or self.active_target is None or not self.algebra.is_regular:
            return None
        return self.algebra.complete_third(y0, y1, self.active_word, self.active_target)


# ============================================================================
# Competitive Baselines on Order-9 (All via PublicWorldView, Valid Full-Filtration Nulls!)
# ============================================================================

def _exact_unconditional_diag_null_p0(gap: int, lam_r: float, eta: float, m_alpha: int = 9) -> float:
    """
    Exact full-filtration unconditional upper bound for B_k = 1{any two equal, NOT all 3 equal}
    on the theta=0 midpoint syzygy:
      - Fresh branch (prob >= 1 - surv_lb): exact P_0(B_k = 1 | fresh) = (3*(M-1)/M^2) * (1 - alpha),
        where alpha = rho_sym^3 * (1 - lam_r)^2 (for M=9, lam_r=0.08, eta=0.05: 0.08549).
      - Survival branch (prob <= surv_lb): bounded trivially by 1.0!
      ZERO event-triggered conditioning — valid unconditional Bernoulli supermartingale!
    """
    rho = m_ary_rho_sym(m_alpha, eta)
    alpha = (rho ** 3) * ((1.0 - lam_r) ** 2)
    p_fresh = (3.0 * (m_alpha - 1.0) / (m_alpha * m_alpha)) * (1.0 - alpha)
    surv_lb = 1.0 if lam_r <= 0.0 else ((1.0 - lam_r) ** gap)
    return (1.0 - surv_lb) * p_fresh + surv_lb * 1.0


def run_l1_fixed_algebra_baseline(
    world: PublicWorldView,
    fixed_group_name: str,
    tick_limit: int,
    lam_lb: float,
    eta_assumed: float = 0.05,
    a0_harmonic: float = 50.0,
) -> dict[str, Any]:
    """
    L1 Fixed-Coordinate baseline: hardcodes standard symbol arithmetic on raw IDs {0..8}
    for `fixed_group_name` (either Z9 or Z3xZ3), NO operator induction!
    """
    ag = AlgebraicInquiryAgent(
        world.num_actions(), world.alphabet_size(), lam_lb=lam_lb, eta_assumed=eta_assumed,
        a0_harmonic=a0_harmonic, fixed_mid3_only=False,
    )
    G = GROUPS[fixed_group_name]
    gens = [tuple(G.add(y, 1) for y in range(9))] if fixed_group_name == "Z9" else [
        tuple(G.add(y, 3) for y in range(9)),
        tuple(G.add(y, 1) for y in range(9)),
    ]
    ag.algebra.induce_from_permutations(gens)
    res = ag.discover_and_certify(world, tick_limit, skip_induction=True, explore_budget=60, screen_samples=12, cert_quota=35)
    res["agent"] = ag
    res["bytes"] = deep_bytes(ag)
    res["seen_pairs"] = ag.seen_pairs_by_path.get(ag.active_path, set()) if ag.active_path else set()
    return res


def run_l2_fullhist_baseline(
    world: PublicWorldView,
    tick_limit: int,
    lam_lb: float,
    eta_assumed: float = 0.05,
    a0_harmonic: float = 50.0,
) -> dict[str, Any]:
    """
    L2 Algebra-Blind Full-Histogram baseline (valid full-filtration Intersection-Union Test!):
    Allocates spaced samples ROUND-ROBIN across all candidate 3-state paths (avoiding path starvation!).
    On each path k, maintains TWO valid full-filtration supermartingales with FULL harmonic threshold A_k:
      1. DirichletUniformityEProcess(729) with conservative full-filtration survival envelope p_bar_safe
         (gap_hist chosen so surv_lb <= 0.001 -> valid supermartingale on ALL distractor paths!).
      2. Unconditional diagonal-mismatch DyadicMixtureEProcess on B_k = 1{any two eq, not all 3 eq}
         against p0_diag (valid supermartingale on the theta=0 syzygy!).
    By the Intersection-Union Test principle, min(E_dirichlet, E_diag) >= A_k has exact FWER <= 1/A_0
    over the ENTIRE composite theta=0 null (both distractors AND theta=0 syzygy)!
    """
    ag = AlgebraicInquiryAgent(world.num_actions(), world.alphabet_size(), lam_lb=lam_lb, eta_assumed=eta_assumed)
    ag.sync_obs(world)
    ag.explore_map(world, min(60, tick_limit))
    gap = choose_m_ary_gap(lam_lb, target_surv=0.001, max_gap=95)
    surv_lb = 1.0 if lam_lb <= 0.0 else ((1.0 - lam_lb) ** gap)
    p0_diag = _exact_unconditional_diag_null_p0(gap, lam_lb, eta_assumed, world.alphabet_size())
    M = world.alphabet_size()
    paths = ag._enumerate_3state_paths()

    # Pre-allocate harmonic budgets & per-path states for round-robin allocation
    states = []
    for idx, (entry_o, word_act) in enumerate(paths, 1):
        thresh = a0_harmonic * idx * (idx + 1)
        states.append({
            "path": (entry_o, word_act),
            "thresh": thresh,
            "dm": DirichletUniformityEProcess(M ** 3, alpha0=0.5, surv_lb=surv_lb, m_alpha=M, eta_assumed=eta_assumed),
            "ep_diag": DyadicMixtureEProcess(p0=p0_diag, n_grid=7),
            "lookup": collections.defaultdict(collections.Counter),
            "seen": set(),
            "ev": 1.0,
            "diag_e": 1.0,
        })

    identified = False
    chosen_state = None
    while ag.ticks_used < tick_limit and states and not identified:
        progressed = False
        for st in states:
            if ag.ticks_used >= tick_limit:
                break
            entry_o, word_act = st["path"]
            ok, tup = ag._sample_3read_once(world, entry_o, word_act, gap, tick_limit)
            if not ok:
                continue
            progressed = True
            st["lookup"][(tup[0], tup[1])][tup[2]] += 1
            st["seen"].add((tup[0], tup[1]))
            st["ev"] = st["dm"].update(tup)
            any_eq = (tup[0] == tup[1] or tup[1] == tup[2] or tup[0] == tup[2])
            all_eq = (tup[0] == tup[1] == tup[2])
            st["diag_e"] = st["ep_diag"].update(1 if (any_eq and not all_eq) else 0)
            if st["ev"] >= st["thresh"] and st["diag_e"] >= st["thresh"]:
                identified = True
                chosen_state = st
                break
        if not progressed:
            break

    lookup = chosen_state["lookup"] if chosen_state is not None else collections.defaultdict(collections.Counter)
    seen_pairs = chosen_state["seen"] if chosen_state is not None else set()
    decl_path = chosen_state["path"] if chosen_state is not None else None
    return {
        "identified": identified,
        "ticks": ag.ticks_used,
        "lookup": lookup,
        "path": decl_path,
        "seen_pairs": seen_pairs,
        "bytes": deep_bytes((ag, states)),
    }


def run_l2_allequal_baseline(
    world: PublicWorldView,
    oracle_syzygy_path: tuple[int, tuple[int, int]],
    tick_limit: int,
    lam_lb: float,
    eta_assumed: float = 0.05,
    a0_harmonic: float = 50.0,
    continue_full_budget: bool = False,
) -> dict[str, Any]:
    """
    gpt-6.2-sol's sharp O(M) algebra-blind detection reference (explicitly given the syzygy path!)
    using an EXACT FULL-FILTRATION UNCONDITIONAL Bernoulli supermartingale on
      B_k = 1{any two reads equal and NOT all three equal}
    against p0_diag (zero event-triggered conditioning!).
    When `continue_full_budget=True`, after detection the baseline keeps collecting spaced tuples
    for the ENTIRE remaining lifetime tick budget so lookup completion is compared at EQUAL TICKS!
    """
    ag = AlgebraicInquiryAgent(world.num_actions(), world.alphabet_size(), lam_lb=lam_lb, eta_assumed=eta_assumed)
    ag.sync_obs(world)
    ag.explore_map(world, min(60, tick_limit))
    gap = choose_m_ary_gap(lam_lb, target_surv=0.05, max_gap=75)
    p0_diag = _exact_unconditional_diag_null_p0(gap, lam_lb, eta_assumed, world.alphabet_size())
    entry_o, word_act = oracle_syzygy_path
    ep_diag = DyadicMixtureEProcess(p0=p0_diag, n_grid=7)
    thresh = a0_harmonic * 2.0
    identified = False
    det_ticks = tick_limit
    lookup: dict[tuple[int, int], collections.Counter] = collections.defaultdict(collections.Counter)
    seen_pairs: set[tuple[int, int]] = set()
    while ag.ticks_used < tick_limit:
        ok, tup = ag._sample_3read_once(world, entry_o, word_act, gap, tick_limit)
        if not ok:
            break
        lookup[(tup[0], tup[1])][tup[2]] += 1
        seen_pairs.add((tup[0], tup[1]))
        if not identified:
            any_eq = (tup[0] == tup[1] or tup[1] == tup[2] or tup[0] == tup[2])
            all_eq = (tup[0] == tup[1] == tup[2])
            if ep_diag.update(1 if (any_eq and not all_eq) else 0) >= thresh:
                identified = True
                det_ticks = ag.ticks_used
                if not continue_full_budget:
                    break
    return {
        "identified": identified,
        "ticks": ag.ticks_used,
        "det_ticks": det_ticks,
        "lookup": lookup,
        "path": oracle_syzygy_path if identified else None,
        "seen_pairs": seen_pairs,
        "bytes": deep_bytes((ag, lookup, ep_diag)),
    }


def run_oracle_algebra_reference(
    world: PublicWorldView,
    true_group_name: str,
    true_pi: tuple[int, ...],
    tick_limit: int,
    lam_lb: float,
    eta_assumed: float = 0.05,
    a0_harmonic: float = 50.0,
) -> dict[str, Any]:
    """Oracle-Algebra reference: handed exact (G, pi) translations directly (0 induction cost!)."""
    ag = AlgebraicInquiryAgent(
        world.num_actions(), world.alphabet_size(), lam_lb=lam_lb, eta_assumed=eta_assumed,
        a0_harmonic=a0_harmonic, fixed_mid3_only=False,
    )
    G = GROUPS[true_group_name]
    pi_inv = tuple(true_pi.index(s) for s in range(9))
    deltas = [1] if true_group_name == "Z9" else [3, 1]
    gens = [tuple(true_pi[G.add(pi_inv[y], d)] for y in range(9)) for d in deltas]
    ag.algebra.induce_from_permutations(gens)
    res = ag.discover_and_certify(world, tick_limit, skip_induction=True, explore_budget=60, screen_samples=12, cert_quota=35)
    res["agent"] = ag
    res["bytes"] = deep_bytes(ag)
    res["seen_pairs"] = ag.seen_pairs_by_path.get(ag.active_path, set()) if ag.active_path else set()
    return res


# ============================================================================
# Module 4: Unified Tick-Loop Frontier Agent (Solves Hallway 048 B, C, D, F & Add 008!)
# ============================================================================

class BinaryResetFreeWorld:
    """Clean binary reset-free world matching Hallway 048 & Addendum 008 test scenarios."""

    def __init__(
        self,
        trans: list[tuple[int, ...]],
        channels: list[tuple[str, int]],
        theta: int,
        iota: list[int],
        mask_bits: int,
        eta: float,
        lam_r: float,
        h_map: tuple[int, ...],
        x0: int,
        rng: random.Random,
        use_mask: bool = True,
    ):
        self._n = len(trans[0])
        self._k = len(trans)
        self._trans = [tuple(t) for t in trans]
        self._channels = list(channels)
        self._theta = int(theta)
        self._iota = list(iota)
        self._mask_bits = mask_bits
        self._eta = float(eta)
        self._lam_r = float(lam_r)
        self._h = tuple(h_map)
        self._x = int(x0)
        self._rng = rng
        self._use_mask = bool(use_mask)
        self._q = self._rng.randrange(2)
        self._r = self._rng.randrange(1 << mask_bits) if mask_bits > 0 else 0
        self._ticks = 0
        self._cur_y = self._emit()

    def _emit(self) -> int:
        m_bit = ((self._r & self._iota[self._x]).bit_count() & 1) if self._use_mask else 0
        noise = 1 if (self._eta > 0.0 and self._rng.random() < self._eta) else 0
        return self._q ^ m_bit ^ noise

    def num_actions(self) -> int:
        return self._k

    def alphabet_size(self) -> int:
        return 2

    def current_obs(self) -> tuple[int, int]:
        return self._h[self._x], self._cur_y

    def step(self, a: int) -> tuple[int, int]:
        self._x = self._trans[a][self._x]
        ct, fv = self._channels[a]
        if ct == "flip":
            self._q ^= (self._theta & fv)
        elif ct == "erase":
            self._q = 0
        if self._use_mask and self._lam_r > 0.0 and self._rng.random() < self._lam_r:
            self._r = self._rng.randrange(1 << self._mask_bits)
        self._ticks += 1
        self._cur_y = self._emit()
        return self._h[self._x], self._cur_y

    def oracle_set_theta(self, th: int) -> None:
        self._theta = int(th)

    def oracle_mutate_action(
        self, a: int, new_trans: tuple[int, ...] | None = None, new_channel: tuple[str, int] | None = None
    ) -> None:
        if new_trans is not None:
            self._trans[a] = tuple(new_trans)
        if new_channel is not None:
            self._channels[a] = new_channel

    def oracle_motif_separates_theta(
        self, entry_o: int, word: tuple[int, ...], offs: tuple[int, ...]
    ) -> bool:
        """Exact binary check whether motif separates theta=0 from theta=1 after erasure reachability."""
        x0 = self._h.index(entry_o)
        def exact_moment(th: int) -> Fraction:
            # Post-erasure reachable q_starts at x0
            reach: set[tuple[int, int]] = set()
            dq: collections.deque[tuple[int, int]] = collections.deque()
            has_erase = False
            for ai, (ct, _) in enumerate(self._channels):
                if ct == "erase":
                    has_erase = True
                    for xs in range(self._n):
                        st = (self._trans[ai][xs], 0)
                        if st not in reach:
                            reach.add(st)
                            dq.append(st)
            if has_erase:
                while dq:
                    ux, uq = dq.popleft()
                    for ai in range(self._k):
                        vx = self._trans[ai][ux]
                        ct, fv = self._channels[ai]
                        vq = 0 if ct == "erase" else (uq ^ (th & fv) if ct == "flip" else uq)
                        if (vx, vq) not in reach:
                            reach.add((vx, vq))
                            dq.append((vx, vq))
                qs = sorted({q for (x, q) in reach if x == x0})
                q_starts = tuple(qs) if qs else (0, 1)
            else:
                q_starts = (0, 1)

            # Trace states
            xs_r = []
            xc = x0
            oset = set(offs)
            if 0 in oset:
                xs_r.append(xc)
            for idx, a in enumerate(word, 1):
                xc = self._trans[a][xc]
                if idx in oset:
                    xs_r.append(xc)
            m = len(xs_r)
            lam_f = Fraction(str(self._lam_r))
            rho = Fraction(1) - 2 * Fraction(str(self._eta))
            if not self._use_mask:
                mfac = Fraction(1)
            else:
                mfac = Fraction(0)
                gaps = [offs[j + 1] - offs[j] for j in range(m - 1)]
                for rm in range(1 << (m - 1)):
                    pr = Fraction(1)
                    blks: list[list[int]] = [[xs_r[0]]]
                    for j in range(m - 1):
                        sv = (Fraction(1) - lam_f) ** gaps[j]
                        if (rm >> j) & 1:
                            pr *= (Fraction(1) - sv)
                            blks.append([xs_r[j + 1]])
                        else:
                            pr *= sv
                            blks[-1].append(xs_r[j + 1])
                    if all(
                        (0 if not blk else self._xor_iota(blk)) == 0
                        for blk in blks
                    ):
                        mfac += pr
            q_acc = Fraction(0)
            for q_init in q_starts:
                xc, qc = x0, q_init
                qx = qc if 0 in oset else 0
                for idx, a in enumerate(word, 1):
                    xc = self._trans[a][xc]
                    ct, fv = self._channels[a]
                    if ct == "flip":
                        qc ^= (th & fv)
                    elif ct == "erase":
                        qc = 0
                    if idx in oset:
                        qx ^= qc
                q_acc += Fraction(-1 if qx else 1, len(q_starts))
            return (rho ** m) * mfac * q_acc

        return exact_moment(0) != exact_moment(1)

    def _xor_iota(self, blk: list[int]) -> int:
        v = 0
        for x in blk:
            v ^= self._iota[x]
        return v


class UnifiedFrontierAgent:
    """
    Unified macro-step decision loop for binary reset-free worlds (replaces separate
    discover() vs monitor_step() harness calls; operates strictly through PublicWorldView).
    Addresses the five Hallway 048 / Addendum 008 failure modes on the disclosed fixtures:
      1. Cold-start theta=0->1 & dormant novel-action u->v: abstaining branch always advances
         physical time and interleaves dormant sentinels with fresh frontier motifs.
      2. Full trajectory & reachability invalidation (Hallway 048 D): stores `active_traj`
         fingerprint and immediately invalidates `active_high` whenever entry becomes unreachable
         OR any intermediate transition along the declared trajectory changes (closed OR open!).
      3. Map-guided safe waiting (`review008.py` action-0 sink trap): given a known self-loop
         or returning action, avoids known sinks rather than blindly executing action 0.
      4. Removal of `entry_order[:3]` truncation (Hallway 048 C 8-state recurrent fixture).
      5. Dyadic-mixture e-process (Hallway 048 F; isolated IID weak-signal power improvement).
    SCOPE NOTE: Closed-path null p0=0.50 assumes erasure-free closed loops (or post-erasure
    calibrated fixtures); see Section 2 & Section 6 of the report for exact scope boundaries.
    """

    def __init__(
        self,
        num_actions: int,
        lam_lb: float = 0.02,
        eta_assumed: float = 0.05,
        a0_harmonic: float = 50.0,
        allow_order3: bool = True,
        sr_c_mon: float = 0.65,
        sr_threshold: float = 600.0,
        wake_wait: int = 30,
        init_explore_budget: int = 60,
    ):
        self.num_actions = num_actions
        self.lam_lb = lam_lb
        self.eta_assumed = eta_assumed
        self.a0_harmonic = a0_harmonic
        self.allow_order3 = allow_order3
        self.wake_wait = wake_wait
        self.init_explore_budget = init_explore_budget

        self.map = LivingMap(num_actions)
        self.sr_c_mon = sr_c_mon
        self.sr_thresh = sr_threshold
        self.sr_stat = 0.0

        self.o_cur: int = -1
        self.y_cur: int = 0
        self.ticks_used: int = 0
        self.last_scored_tick: int = -1
        self.launch_index: int = 0

        self.active_motif: tuple[int, tuple[int, ...], tuple[int, ...], bool] | None = None
        self.active_traj: tuple[int, ...] | None = None
        self.probe_health: str = "uncalibrated"
        self.law_est: int | None = None
        self.dormant_sentinels: list[tuple[int, tuple[int, ...], tuple[int, ...], bool]] = []
        self.frontier_cursor: int = 0
        self.explored_init: bool = False

    def _realized_traj(self, entry_o: int, word: tuple[int, ...]) -> tuple[int, ...] | None:
        """Traces full state sequence (entry_o, s_1, ..., s_L) in LivingMap; None if any edge unknown."""
        seq = [entry_o]
        cur = entry_o
        for a in word:
            nxt = self.map.trans.get((cur, a))
            if nxt is None:
                return None
            seq.append(nxt)
            cur = nxt
        return tuple(seq)

    def _act(self, world: PublicWorldView, a: int) -> tuple[int, int]:
        o_prev = self.o_cur
        o_nxt, y_nxt = world.step(a)
        self.ticks_used += 1
        self.map.observe(o_prev, a, o_nxt)
        self.o_cur, self.y_cur = o_nxt, y_nxt
        return o_nxt, y_nxt

    def _explore_step(self, world: PublicWorldView, tick_budget: int, target_actions: set[int] | None = None) -> None:
        start = self.ticks_used
        visited: set[tuple[int, int]] = set()
        while self.ticks_used - start < tick_budget:
            cands = range(self.num_actions) if target_actions is None else sorted(target_actions)
            chosen = None
            for a in cands:
                key = (self.o_cur, a)
                if (target_actions is not None and key not in visited) or (
                    target_actions is None and key not in self.map.trans
                ):
                    chosen = a
                    break
            if chosen is not None:
                visited.add((self.o_cur, chosen))
                self._act(world, chosen)
                continue
            best_p = None
            for s in sorted(self.map.states):
                needs = any(
                    ((s, a) not in visited) if target_actions is not None else ((s, a) not in self.map.trans)
                    for a in cands
                )
                if needs:
                    p = self.map.shortest_path(self.o_cur, s)
                    if p is not None and (best_p is None or len(p) < len(best_p)):
                        best_p = p
            if best_p is None:
                break
            for a in best_p:
                if self.ticks_used - start >= tick_budget:
                    break
                self._act(world, a)
        if target_actions is not None:
            for a in list(target_actions):
                # Only clear if every state REACHABLE from o_cur has been re-tested on a!
                reach_s = [s for s in self.map.states if self.map.shortest_path(self.o_cur, s) is not None]
                if reach_s and all((s, a) in visited for s in reach_s):
                    self.map.dirty_actions.discard(a)

    def _navigate(self, world: PublicWorldView, dst: int, tick_limit: int) -> bool:
        if self.o_cur == dst:
            return True
        p = self.map.shortest_path(self.o_cur, dst)
        if p is None:
            return False
        for a in p:
            if self.ticks_used >= tick_limit:
                return False
            self._act(world, a)
            if self.map.dirty_actions:
                return self.o_cur == dst
        return self.o_cur == dst

    def _safe_step(self, world: PublicWorldView, tick_limit: int) -> bool:
        """Map-guided safe single step: prefers verified self-loop/recurrent action over blind action 0!"""
        if self.ticks_used >= tick_limit:
            return False
        a = self.map.safe_wait_action(self.o_cur)
        if a is None:
            a = 0
        self._act(world, a)
        return True

    def _execute_window(
        self,
        world: PublicWorldView,
        motif: tuple[int, tuple[int, ...], tuple[int, ...], bool],
        gap: int,
        tick_limit: int,
    ) -> tuple[str, int]:
        """Returns ('ok'|'unreachable'|'dirty'|'timeout', parity_bit)."""
        entry_o, word, offs, cert = motif
        if self.map.shortest_path(self.o_cur, entry_o) is None:
            return "unreachable", 0
        t0 = self.ticks_used
        path = self.map.shortest_path(self.o_cur, entry_o)
        assert path is not None
        extra = max(0, gap - len(path))
        for _ in range(extra):
            if not self._safe_step(world, tick_limit):
                return "timeout", 0
            if self.map.dirty_actions:
                return "dirty", 0
        if not self._navigate(world, entry_o, tick_limit):
            if self.map.dirty_actions:
                return "dirty", 0
            return ("timeout" if self.ticks_used >= tick_limit else "unreachable"), 0
        while self.ticks_used - t0 < gap:
            if not self._safe_step(world, tick_limit):
                return "timeout", 0
            if self.map.dirty_actions:
                return "dirty", 0
        if self.o_cur != entry_o:
            if not self._navigate(world, entry_o, tick_limit):
                return ("dirty" if self.map.dirty_actions else "unreachable"), 0
        # Fresh-read barrier
        if 0 in offs and self.ticks_used <= self.last_scored_tick:
            if not self._safe_step(world, tick_limit):
                return "timeout", 0
            if self.map.dirty_actions:
                return "dirty", 0
            if self.o_cur != entry_o and not self._navigate(world, entry_o, tick_limit):
                return ("dirty" if self.map.dirty_actions else "unreachable"), 0

        oset = set(offs)
        par = 0
        if 0 in oset:
            if self.ticks_used <= self.last_scored_tick:
                raise RuntimeError("Overlapping window emission at offset 0")
            par ^= self.y_cur
            self.last_scored_tick = self.ticks_used
        for idx, a in enumerate(word, 1):
            if self.ticks_used >= tick_limit:
                return "timeout", 0
            self._act(world, a)
            if self.map.dirty_actions:
                return "dirty", 0
            if idx in oset:
                if self.ticks_used <= self.last_scored_tick:
                    raise RuntimeError("Overlapping window emission during word")
                par ^= self.y_cur
                self.last_scored_tick = self.ticks_used
        if cert and self.o_cur != entry_o:
            return "dirty", 0
        return "ok", par

    def _generate_reachable_motifs(self) -> list[tuple[int, tuple[int, ...], tuple[int, ...], bool]]:
        """
        Generates ALL reachable closed 2-read motifs and (if allow_order3) ALL reachable
        3-read distinct-state trajectories — NO `entry_order[:3]` cap!
        """
        motifs: list[tuple[int, tuple[int, ...], tuple[int, ...], bool]] = []
        seen: set[tuple[int, tuple[int, ...], tuple[int, ...]]] = set()

        def add(e: int, w: tuple[int, ...], o: tuple[int, ...], c: bool) -> None:
            k = (e, w, o)
            if k not in seen and len(w) >= 1 and len(set(o)) >= 2:
                seen.add(k)
                motifs.append((e, w, o, c))

        reach = [s for s in sorted(self.map.states) if self.map.shortest_path(self.o_cur, s) is not None]
        syncs = self.map.find_synchronizers(max_len=3, limit=24)

        for s in reach:
            for a in range(self.num_actions):
                if self.map.trans.get((s, a)) == s:
                    add(s, (a,), (0, 1), True)
        for sw, st in syncs:
            if st not in reach:
                continue
            add(st, sw, (0, len(sw)), True)
            for u in range(self.num_actions):
                suf = (u,) + sw
                if self.map.apply_word(st, suf) == st:
                    add(st, suf, (0, len(suf)), True)

        if self.allow_order3:
            # UNBOUNDED over ALL reachable entry states (NO entry_order[:3] cap!)
            entry_order = list(dict.fromkeys([st for _, st in syncs if st in reach] + reach))
            for mixed_first in (True, False):
                for s0 in entry_order:
                    for a1 in range(self.num_actions):
                        s1 = self.map.trans.get((s0, a1))
                        if s1 is None or s1 == s0:
                            continue
                        for a2 in range(self.num_actions):
                            if mixed_first and a1 == a2:
                                continue
                            if (not mixed_first) and a1 != a2:
                                continue
                            s2 = self.map.trans.get((s1, a2))
                            if s2 is None or s2 == s0 or s2 == s1:
                                continue
                            add(s0, (a1, a2), (0, 1, 2), False)
        return motifs

    def _test_motif_mixture(
        self,
        world: PublicWorldView,
        motif: tuple[int, tuple[int, ...], tuple[int, ...], bool],
        tick_limit: int,
        base_quota: int = 80,
    ) -> str:
        """Strictly harmonic dyadic-mixture e-process test (handles both strong & weak signals!)."""
        entry_o, word, offs, cert = motif
        self.launch_index += 1
        k = self.launch_index
        thresh = self.a0_harmonic * k * (k + 1)
        gap = 0 if cert else choose_m_ary_gap(self.lam_lb, target_surv=0.12, max_gap=70)
        p0 = 0.50 if cert else m_ary_adjusted_null_p(gap, self.lam_lb, len(offs), 2, self.eta_assumed)
        if p0 >= 0.78:
            return "inconclusive"
        ep = DyadicMixtureEProcess(p0=p0, n_grid=7)
        eff_q = max(base_quota, int(6.0 * math.log(max(thresh, 10.0))) + 35)

        for s_idx in range(1, eff_q + 1):
            if self.ticks_used >= tick_limit:
                return "timeout"
            st, par = self._execute_window(world, motif, gap, tick_limit)
            if st != "ok":
                return st
            val = ep.update(par)
            if val >= thresh:
                return "high"
            if s_idx >= 20 and val <= 0.35:
                return "inconclusive"
        return "inconclusive"

    def step_life(self, world: PublicWorldView, tick_limit: int) -> dict[str, Any]:
        """
        Unified macro-step decision loop (replaces separate discover() vs monitor_step()):
          - First call explores initial map.
          - If dirty map detected: re-surveys dirty actions immediately.
          - If active_motif is set: verifies BOTH entry reachability AND full realized trajectory
            fingerprint `active_traj` (closed AND open motifs!), immediately invalidating to
            `unreachable_relation` or `trajectory_changed` on breakage.
          - If active_motif is None (cold start OR dormant): performs map-guided safe waiting
            (advancing at least 1 tick if frontier empty and budget remains), then probes dormant
            sentinels AND 1 novel frontier motif in round-robin, returning `wake_source`.
        """
        if self.o_cur == -1:
            self.o_cur, self.y_cur = world.current_obs()
            self.map.states.add(self.o_cur)
        if not self.explored_init:
            self._explore_step(world, min(self.init_explore_budget, max(0, tick_limit - self.ticks_used)))
            self.explored_init = True

        if self.map.dirty_actions:
            dirty = set(self.map.dirty_actions)
            self._explore_step(world, min(60, max(0, tick_limit - self.ticks_used)), target_actions=dirty)

        # Active monitoring branch
        if self.active_motif is not None:
            entry_o, word, offs, cert = self.active_motif
            traj_now = self._realized_traj(entry_o, word)
            # Immediate reachability & FULL trajectory fingerprint validation (closed AND open!)
            if self.map.shortest_path(self.o_cur, entry_o) is None:
                self.active_motif = None
                self.active_traj = None
                self.law_est = None
                self.probe_health = "unreachable_relation"
                self.sr_stat = 0.0
                return {"event": "invalidated_unreachable", "alarm": True, "law_est": None}
            if (self.active_traj is not None and traj_now != self.active_traj) or (
                cert and self.map.apply_word(entry_o, word) != entry_o
            ):
                self.active_motif = None
                self.active_traj = None
                self.law_est = None
                self.probe_health = "trajectory_changed"
                self.sr_stat = 0.0
                return {"event": "invalidated_traj_changed", "alarm": True, "law_est": None}

            gap = 0 if cert else choose_m_ary_gap(self.lam_lb, target_surv=0.12, max_gap=70)
            st, par = self._execute_window(world, self.active_motif, gap, tick_limit)
            if st in ("unreachable", "dirty"):
                if self.map.dirty_actions:
                    dirty = set(self.map.dirty_actions)
                    self._explore_step(world, min(60, max(0, tick_limit - self.ticks_used)), target_actions=dirty)
                traj_after = self._realized_traj(entry_o, word)
                if self.map.shortest_path(self.o_cur, entry_o) is None or st == "unreachable":
                    self.active_motif = None
                    self.active_traj = None
                    self.law_est = None
                    self.probe_health = "unreachable_relation"
                    self.sr_stat = 0.0
                    return {"event": "invalidated_unreachable", "alarm": True, "law_est": None}
                if (self.active_traj is not None and traj_after != self.active_traj) or (
                    cert and self.map.apply_word(entry_o, word) != entry_o
                ):
                    self.active_motif = None
                    self.active_traj = None
                    self.law_est = None
                    self.probe_health = "trajectory_changed"
                    self.sr_stat = 0.0
                    return {"event": "invalidated_traj_changed", "alarm": True, "law_est": None}
                return {"event": "map_revised", "alarm": False, "law_est": self.law_est}
            if st == "timeout":
                return {"event": "timeout", "alarm": False, "law_est": self.law_est}

            # Downward SR update
            lr = (0.50 / self.sr_c_mon) if par == 1 else (0.50 / (1.0 - self.sr_c_mon))
            self.sr_stat = (1.0 + self.sr_stat) * lr
            if self.sr_stat < self.sr_thresh:
                return {"event": "monitored_ok", "alarm": False, "law_est": self.law_est}

            # Alarm fired -> fresh harmonic re-audit!
            self.sr_stat = 0.0
            verdict = self._test_motif_mixture(world, self.active_motif, tick_limit, base_quota=85)
            if verdict == "high":
                self.probe_health = "active_high"
                return {"event": "reaudit_kept", "alarm": True, "law_est": 1}
            self.active_motif = None
            self.active_traj = None
            self.law_est = None
            self.probe_health = "abstained_after_alarm"
            return {"event": "abstained", "alarm": True, "law_est": None}

        # Abstaining / Frontier Inquiry branch (covers cold-start theta=0->1 AND novel-action wake!)
        motifs = self._generate_reachable_motifs()
        candidates_this_step: list[tuple[tuple[int, tuple[int, ...], tuple[int, ...], bool], str]] = []
        seen_c: set[tuple[int, tuple[int, ...], tuple[int, ...], bool]] = set()
        for sent in list(self.dormant_sentinels):
            se, sw, so, _ = sent
            if self.map.shortest_path(self.o_cur, se) is not None:
                c_now = len(so) == 2 and so == (0, len(sw)) and self.map.apply_word(se, sw) == se
                cm = (se, sw, so, c_now)
                if cm not in seen_c:
                    seen_c.add(cm)
                    candidates_this_step.append((cm, "dormant_sentinel"))
        if motifs:
            m_front = motifs[self.frontier_cursor % len(motifs)]
            self.frontier_cursor += 1
            if m_front not in seen_c:
                seen_c.add(m_front)
                candidates_this_step.append((m_front, "novel_frontier"))

        # Advance physical time safely (and guarantee >=1 tick if frontier empty & budget remains)
        wait_n = self.wake_wait if (self.wake_wait > 0 or candidates_this_step) else 1
        if wait_n > 0:
            for _ in range(min(wait_n, max(0, tick_limit - self.ticks_used))):
                if not self._safe_step(world, tick_limit):
                    break
                if self.map.dirty_actions:
                    dirty = set(self.map.dirty_actions)
                    self._explore_step(world, min(40, max(0, tick_limit - self.ticks_used)), target_actions=dirty)
                    break

        for cand, src in candidates_this_step:
            if self.ticks_used >= tick_limit:
                break
            verdict = self._test_motif_mixture(world, cand, tick_limit, base_quota=75)
            if verdict == "high":
                self.active_motif = cand
                self.active_traj = self._realized_traj(cand[0], cand[1])
                self.law_est = 1
                self.probe_health = "active_high"
                self.sr_stat = 0.0
                if cand not in self.dormant_sentinels:
                    self.dormant_sentinels.append(cand)
                    if len(self.dormant_sentinels) > 6:
                        self.dormant_sentinels = self.dormant_sentinels[-6:]
                return {
                    "event": "certified_high",
                    "alarm": False,
                    "woke": True,
                    "wake_source": src,
                    "motif": cand,
                    "law_est": 1,
                }

        return {"event": "frontier_probed", "alarm": False, "woke": False, "law_est": None}


# ============================================================================
# Module 1: Exact Fraction Verification of Theorems 48.1 - 48.3
# ============================================================================

def run_module_1() -> None:
    print("=" * 78)
    print("MODULE 1: EXACT FRACTION & ALGEBRAIC VERIFICATION OF THEOREMS 48.1 - 48.3")
    print("=" * 78)

    eta_f = Fraction(1, 20)     # 0.05
    lam_f = Fraction(1, 25)     # 0.04
    rho9 = Fraction(1) - Fraction(9, 8) * eta_f  # 1 - 9/160 = 151/160

    # --- [1A] Exact Character-Partition Law, 4-State Full 81-Cell 2-Read TV=0, & 5-State Zero-Divisor Counterexample ---
    print("\n[1A] Theorem 48.1(a): 4-State Order-9 Character-Partition Law, Full 81-Cell 2-Read TV=0, & State-4 Counterexample")
    for gname in ("Z9", "Z3xZ3"):
        # Verify ALL 3 midpoint placements on the 4-state Borromean world!
        for ms in (0, 1, 2):
            w4, _ = make_order9_world(gname, seed=4801 + ms, theta=1, eta=0.05, lam_r=0.04, mid_slot=ms, include_zero_divisor_state=False)
            assert w4.oracle_exact_2read_tv_zero_check(eta_f, lam_f, deltas_to_check=(0, 1)), f"2-read leak in 4-state {gname} ms={ms}!"
        w4, _ = make_order9_world(gname, seed=4801, theta=1, eta=0.05, lam_r=0.04, mid_slot=2, include_zero_divisor_state=False)
        d0 = w4.oracle_exact_weighted_dist((0, 1, 2), (1, 1, -2), theta=0, eta_f=eta_f, lam_f=lam_f)
        d1 = w4.oracle_exact_weighted_dist((0, 1, 2), (1, 1, -2), theta=1, eta_f=eta_f, lam_f=lam_f)
        expected_peak = (Fraction(1) + 8 * (rho9 ** 3) * ((1 - lam_f) ** 2)) / 9
        expected_off = (Fraction(1) - (rho9 ** 3) * ((1 - lam_f) ** 2)) / 9
        assert d0[0] == expected_peak and all(d0[g] == expected_off for g in range(1, 9))
        target_g = GROUPS[gname].smul(-2, w4._phi[2])
        assert target_g != 0 and d1[target_g] == expected_peak
        for ns_trip in ((0, 1, 3), (0, 2, 3), (1, 2, 3)):
            for ns_w in ((1, 1, -2), (1, 2, -1), (1, 1, 1)):
                d_ns = w4.oracle_exact_weighted_dist(ns_trip, ns_w, theta=0, eta_f=eta_f, lam_f=lam_f)
                assert all(d_ns[g] == Fraction(1, 9) for g in range(9))
        print(
            f"  4-state {gname:<5s}: FULL 81-cell 2-read TV=0 (all 16 pairs x 3 mid_slots x delta in {{0,1}}); "
            f"syzygy peak={float(expected_peak):.6f} (target={target_g}, off={float(expected_off):.6f}); 3 distractors=1/9 exact"
        )

    # 5-state zero-divisor counterexample: explicitly NON-Borromean (state 4 breaks 2-read TV=0 with state 2!)
    w_zd, _ = make_order9_world("Z9", seed=4801, theta=0, eta=0.05, lam_r=0.04, mid_slot=2, include_zero_divisor_state=True)
    tv_24_z9 = w_zd.oracle_exact_2read_joint_tv(2, 4, 0, eta_f, lam_f)
    assert tv_24_z9 == (Fraction(1) - lam_f) * (rho9 ** 2) and tv_24_z9 > 0
    assert not w_zd.oracle_exact_2read_tv_zero_check(eta_f, lam_f, deltas_to_check=(0,))
    w_zd32, _ = make_order9_world("Z3xZ3", seed=4801, theta=0, eta=0.05, lam_r=0.04, mid_slot=2, include_zero_divisor_state=True)
    tv_24_z32 = w_zd32.oracle_exact_2read_joint_tv(2, 4, 0, eta_f, lam_f)
    assert tv_24_z32 == (Fraction(1) - lam_f) * (rho9 ** 2) and tv_24_z32 > 0
    d_zd = w_zd.oracle_exact_weighted_dist((0, 1, 4), (1, 1, -2), theta=0, eta_f=eta_f, lam_f=lam_f)
    exp_zd_sub = (Fraction(1) + 2 * (rho9 ** 3) * ((1 - lam_f) ** 2)) / 9
    exp_zd_prim = (Fraction(1) - (rho9 ** 3) * ((1 - lam_f) ** 2)) / 9
    assert all(d_zd[g] == exp_zd_sub for g in (0, 3, 6))
    assert all(d_zd[g] == exp_zd_prim for g in (1, 2, 4, 5, 7, 8))
    print(
        f"  5-state zero-divisor fixture (NON-Borromean counterexample): 2-read TV(2,4) = {float(tv_24_z9):.6f} "
        f"[exact (1-lam)*rho^2] in Z9 & Z3xZ3"
    )
    print(
        f"  Z9 zero-divisor (0,1,4), net (-3,0,0) in 3*Z9^3: per-atom mass in {{0,3,6}} = {float(exp_zd_sub):.6f} "
        f"(total subgroup mass = {float(3*exp_zd_sub):.6f}), per-atom primitive order-9 = {float(exp_zd_prim):.6f}"
    )

    # --- [1B] Origin-Free Displacement Equivariance, Affine Group Fractions, & Illustrative Grammar Residual ---
    print("\n[1B] Theorems 48.1(b), 48.2, 48.3: Equivariance (5 relabelings x 3 words), Affine Fractions, & Grammar Residual")
    rng_1b = random.Random(4802)
    word_weights = {
        (1, 2): (-1, -1, 2),
        (1, -1): (-1, 2, -1),
        (2, 1): (-2, 1, 1),
    }
    for gname in ("Z9", "Z3xZ3"):
        G = GROUPS[gname]
        for _ in range(5):
            pi = list(range(9))
            rng_1b.shuffle(pi)
            pi_inv = [pi.index(s) for s in range(9)]
            gens = [tuple(pi[G.add(pi_inv[y], d)] for y in range(9)) for d in ([1] if gname == "Z9" else [3, 1])]
            alg = InducedOperatorAlgebra(9)
            assert alg.induce_from_permutations(gens) and alg.is_regular and alg.is_abelian
            assert alg.exponent == G.exponent
            for wab, wts in word_weights.items():
                for y0 in range(9):
                    for y1 in range(9):
                        for y2 in range(9):
                            disp = alg.eval_3read_word(y0, y1, y2, wab)
                            lat = G.lin_comb(wts, (pi_inv[y0], pi_inv[y1], pi_inv[y2]))
                            expected_perm = tuple(pi[G.add(pi_inv[u], lat)] for u in range(9))
                            assert disp == expected_perm

    aff_z9 = Fraction(9 * 6, math.factorial(9))
    aff_z32 = Fraction(9 * 48, math.factorial(9))
    assert aff_z9 == Fraction(1, 6720) and aff_z32 == Fraction(1, 840)

    # Illustrative Grammar Residual Chain Rule R_gram(P | Phi) = D_KL(P || U_729) - D_KL(Phi_# P || U_9)
    # on a synthetic noisy Z_9 midpoint fiber (concentration factor c = 0.75)
    G9, G32 = GROUPS["Z9"], GROUPS["Z3xZ3"]
    P_full = {}
    for a, b, c in itertools.product(range(9), repeat=3):
        hit = (G9.lin_comb((1, 1, -2), (a, b, c)) == 2)
        P_full[(a, b, c)] = (1.0 + 8.0 * 0.75) / 729.0 if hit else (1.0 - 0.75) / 729.0
    kl_full = sum(p * math.log(p * 729.0) for p in P_full.values())

    def quotient_kl(grp: FiniteAbelianGroup) -> float:
        qdist = [0.0] * 9
        for (a, b, c), p in P_full.items():
            qdist[grp.lin_comb((1, 1, -2), (a, b, c))] += p
        return sum(q * math.log(q * 9.0) for q in qdist if q > 0.0)

    r_matched = kl_full - quotient_kl(G9)
    r_mismatched_id = kl_full - quotient_kl(G32)
    pi_r = list(range(9))
    random.Random(4803).shuffle(pi_r)
    qdist_r = [0.0] * 9
    for (a, b, c), p in P_full.items():
        qdist_r[G32.lin_comb((1, 1, -2), (pi_r[a], pi_r[b], pi_r[c]))] += p
    r_mismatched_pi = kl_full - sum(q * math.log(q * 9.0) for q in qdist_r if q > 0.0)
    assert abs(r_matched) < 1e-12 and r_mismatched_id > 0.50 and r_mismatched_pi > 1.0
    print(f"  Verified 5 random relabelings x 3 midpoint words x 729 triples exact equivariance for Z9 & Z3xZ3!")
    print(f"  Exact affine preservation fractions: |Aff(Z9)|/9! = {aff_z9}, |Aff(Z3xZ3)|/9! = {aff_z32}")
    print(
        f"  Illustrative Grammar Residual R_gram(P_Z9,c=0.75 | Phi): matched Z9 = {r_matched:.2e} | "
        f"mismatched Z3xZ3 (id) = {r_mismatched_id:.6f} nats | (relabeled) = {r_mismatched_pi:.6f} nats"
    )

    # --- [1C] Exact Supermartingale Property & Isolated IID Weak-Signal Power Improvement (Hallway 048 F) ---
    print("\n[1C] Theorem 48.1(c): Exact Mixture Supermartingale & Isolated IID Weak-Signal Power (Hallway 048 F)")
    p0_f = Fraction(1, 7)
    for j in range(1, 8):
        cj = p0_f + (1 - p0_f) * Fraction(1, 1 << j)
        for q_true in (Fraction(0), Fraction(1, 18), Fraction(1, 9), p0_f):
            e_inc = q_true * (cj / p0_f) + (1 - q_true) * ((1 - cj) / (1 - p0_f))
            assert e_inc <= 1
    print(f"  Exact Fraction check at 4 boundary/interior q values (analytic linearity => all q <= p0, j=1..7): PASSED")

    for p_sig, T_sig in [(0.51, 45000), (0.53, 8000)]:
        fixed_det = mix_det = mix_null_fp = 0
        for sd in range(4810, 4910):
            rng_w = random.Random(sd)
            e_fix = 1.0
            got_f = False
            for _ in range(T_sig):
                b = 1 if rng_w.random() < p_sig else 0
                e_fix *= (0.72 / 0.50) if b else (0.28 / 0.50)
                if e_fix >= 100.0:
                    got_f = True
                    break
            fixed_det += got_f

            rng_m = random.Random(sd)
            ep = DyadicMixtureEProcess(p0=0.50, n_grid=8)
            got_m = False
            for _ in range(T_sig):
                b = 1 if rng_m.random() < p_sig else 0
                if ep.update(b) >= 100.0:
                    got_m = True
                    break
            mix_det += got_m

            rng_0 = random.Random(sd + 9999 + T_sig)
            ep0 = DyadicMixtureEProcess(p0=0.50, n_grid=8)
            for _ in range(T_sig):
                b = 1 if rng_0.random() < 0.50 else 0
                if ep0.update(b) >= 100.0:
                    mix_null_fp += 1
                    break
        lo0, hi0 = clopper_pearson_95(mix_null_fp, 100)
        print(
            f"  Isolated IID p={p_sig:.2f} vs p0=0.50 (A=100, N=100, T={T_sig:5d}): "
            f"Fixed-0.72 = {fixed_det:3d}/100 | DyadicMixture = {mix_det:3d}/100 | Null FP = {mix_null_fp}/100 [{lo0*100:.1f}%,{hi0*100:.1f}%]"
        )
    print("\n[MODULE 1 SUMMARY] All exact Fraction & algebraic assertions PASSED (0 discrepancies).")


# ============================================================================
# Module 2: Order-9 Operator Induction, Exhaustive 81-Pair & Unseen-Pair Eval
# ============================================================================

def eval_exhaustive_81(
    world: Order9LifetimeWorld,
    predictor: Callable[[int, int], int | None],
    decl_path: tuple[int, tuple[int, int]] | None,
    seen_pairs: set[tuple[int, int]],
) -> tuple[bool, bool, float, float, int]:
    """
    EXHAUSTIVE clean-completion evaluator over ALL 81 ordered input pairs (y0, y1) in Sigma^2
    along the method's ACTUAL declared action trajectory `decl_path = (entry_o, (a1, a2))`,
    INCLUDING actual action shifts delta_{a1}, delta_{a2} (NEVER falls back to oracle path!).
    Returns (is_syzygy_path, exact_81_of_81, all81_acc, unseen_only_acc, n_unseen_pairs).
    """
    if decl_path is None:
        return False, False, 0.0, 0.0, 81
    is_syz, table = world.oracle_exact_clean_completion_table(decl_path[0], decl_path[1])
    if not is_syz:
        # On a non-syzygy distractor path, y2 is independent Unif(9): each non-None prediction has exact prob 1/9!
        answered = sum(1 for y0 in range(9) for y1 in range(9) if predictor(y0, y1) is not None)
        unseen_keys = [(y0, y1) for y0 in range(9) for y1 in range(9) if (y0, y1) not in seen_pairs]
        ans_unseen = sum(1 for y0, y1 in unseen_keys if predictor(y0, y1) is not None)
        all_acc = (answered / 9.0) / 81.0
        unseen_acc = ((ans_unseen / 9.0) / len(unseen_keys)) if unseen_keys else 0.0
        return False, False, all_acc, unseen_acc, len(unseen_keys)

    hits_all = 0
    unseen_hits = 0
    unseen_tot = 0
    for pair, y2_true in table.items():
        pred = predictor(pair[0], pair[1])
        ok = (pred == y2_true)
        if ok:
            hits_all += 1
        if pair not in seen_pairs:
            unseen_tot += 1
            if ok:
                unseen_hits += 1
    all_acc = hits_all / 81.0
    unseen_acc = (unseen_hits / unseen_tot) if unseen_tot > 0 else all_acc
    return True, (hits_all == 81), all_acc, unseen_acc, unseen_tot


def _oracle_true_group_perm_set(group_name: str, pi: tuple[int, ...]) -> set[tuple[int, ...]]:
    G = GROUPS[group_name]
    pi_inv = tuple(pi.index(s) for s in range(9))
    return {tuple(pi[G.add(pi_inv[y], d)] for y in range(9)) for d in range(9)}


def run_module_2() -> None:
    print("\n" + "=" * 78)
    print("MODULE 2: ORDER-9 OPERATOR INDUCTION, EXHAUSTIVE 81-PAIR EVAL, & CONTROLS")
    print("=" * 78)

    n_seeds = 30
    T_life = 6500
    lam_r = 0.08
    eta = 0.05
    a0 = 50.0
    print(
        f"\n[2A] Order-9 Unknown-Relabeling Borromean 3-Read Suite (N={n_seeds}, M=9, lam_r={lam_r}, "
        f"eta={eta}, T_life={T_life}, A0={a0}; independent world/agent seeds, random pi in S_9 & random mid_slot)"
    )

    methods = (
        "L1-FixedMod9",
        "L1-FixedZ3xZ3",
        "L2-FullHist729",
        "L2-Diag(OraclePath)",
        "L2-Diag(Oracle,Full)",
        "L2.5-OpPlusFixedMid3",
        "L3-OperatorDispAgent",
        "Oracle-Algebra",
    )

    # Track empirical algebra recovery breakdown for L3 across all 120 runs (2 groups x 2 theta x 30 seeds)
    alg_stats = {"correct_reg": 0, "wrong_reg": 0, "non_reg": 0}
    # Track midpoint-slot stratification on Z9 theta=1 for L2.5 vs L3
    z9_strat: dict[str, dict[str, list[int]]] = {
        "L2.5-OpPlusFixedMid3": {"matched_3rd": [0, 0], "other_slot": [0, 0]},
        "L3-OperatorDispAgent": {"matched_3rd": [0, 0], "other_slot": [0, 0]},
    }

    for tag, gname, th_val in [
        ("Z9 (theta=1, random pi & mid_slot)", "Z9", 1),
        ("Z3xZ3 (theta=1, random pi & mid_slot)", "Z3xZ3", 1),
        ("Z9 (theta=0 Null, FWER check)", "Z9", 0),
        ("Z3xZ3 (theta=0 Null, FWER check)", "Z3xZ3", 0),
    ]:
        print(f"  -- {tag} --")
        for mname in methods:
            det_cnt = 0
            exact81_cnt = 0
            all81_util_l: list[float] = []
            unseen_cond_l: list[float] = []
            cal_ticks_l: list[int] = []
            tot_ticks_l: list[int] = []
            mem_l: list[int] = []

            for sd in range(4800, 4800 + n_seeds):
                sd_agent = sd + 100000  # Independent agent RNG stream!
                w, meta = make_order9_world(gname, sd, theta=th_val, eta=eta, lam_r=lam_r, mid_slot=None)
                pub = PublicWorldView(w)
                cal_t = 0
                pred_fn: Callable[[int, int], int | None] = lambda a, b: None
                decl_path: tuple[int, tuple[int, int]] | None = None
                seen_p: set[tuple[int, int]] = set()

                if mname == "L1-FixedMod9":
                    res = run_l1_fixed_algebra_baseline(pub, "Z9", T_life, lam_r, eta, a0)
                    ag = res["agent"]
                    pred_fn = ag.predict_heldout_third
                    decl_path = ag.active_path
                    seen_p = res["seen_pairs"]
                    mem_l.append(res["bytes"])
                elif mname == "L1-FixedZ3xZ3":
                    res = run_l1_fixed_algebra_baseline(pub, "Z3xZ3", T_life, lam_r, eta, a0)
                    ag = res["agent"]
                    pred_fn = ag.predict_heldout_third
                    decl_path = ag.active_path
                    seen_p = res["seen_pairs"]
                    mem_l.append(res["bytes"])
                elif mname == "L2-FullHist729":
                    res = run_l2_fullhist_baseline(pub, T_life, lam_r, eta, a0)
                    lkp = res["lookup"]
                    pred_fn = lambda a, b, lk=lkp: (lk[(a, b)].most_common(1)[0][0] if lk[(a, b)] else None)
                    decl_path = res.get("path")
                    seen_p = res["seen_pairs"]
                    mem_l.append(res["bytes"])
                elif mname == "L2-Diag(OraclePath)":
                    res = run_l2_allequal_baseline(pub, (meta["o_seq"][0], meta["word_012"]), T_life, lam_r, eta, a0, continue_full_budget=False)
                    lkp = res["lookup"]
                    pred_fn = lambda a, b, lk=lkp: (lk[(a, b)].most_common(1)[0][0] if lk[(a, b)] else None)
                    decl_path = res.get("path")
                    seen_p = res["seen_pairs"]
                    mem_l.append(res["bytes"])
                elif mname == "L2-Diag(Oracle,Full)":
                    res = run_l2_allequal_baseline(pub, (meta["o_seq"][0], meta["word_012"]), T_life, lam_r, eta, a0, continue_full_budget=True)
                    lkp = res["lookup"]
                    pred_fn = lambda a, b, lk=lkp: (lk[(a, b)].most_common(1)[0][0] if lk[(a, b)] else None)
                    decl_path = res.get("path")
                    seen_p = res["seen_pairs"]
                    mem_l.append(res["bytes"])
                elif mname == "L2.5-OpPlusFixedMid3":
                    ag = AlgebraicInquiryAgent(pub.num_actions(), 9, lam_r, eta, a0, fixed_mid3_only=True)
                    res = ag.discover_and_certify(pub, T_life, seed=sd_agent)
                    cal_t = res.get("cal_ticks", 0)
                    pred_fn = ag.predict_heldout_third
                    decl_path = ag.active_path
                    seen_p = ag.seen_pairs_by_path.get(decl_path, set()) if decl_path else set()
                    mem_l.append(deep_bytes(ag))
                elif mname == "L3-OperatorDispAgent":
                    ag = AlgebraicInquiryAgent(pub.num_actions(), 9, lam_r, eta, a0, fixed_mid3_only=False)
                    res = ag.discover_and_certify(pub, T_life, seed=sd_agent)
                    cal_t = res.get("cal_ticks", 0)
                    pred_fn = ag.predict_heldout_third
                    decl_path = ag.active_path
                    seen_p = ag.seen_pairs_by_path.get(decl_path, set()) if decl_path else set()
                    mem_l.append(deep_bytes(ag))
                    # Record empirical algebra recovery accuracy
                    true_set = _oracle_true_group_perm_set(gname, meta["pi"])
                    if not ag.algebra.is_regular:
                        alg_stats["non_reg"] += 1
                    elif ag.algebra.elem_set == true_set:
                        alg_stats["correct_reg"] += 1
                    else:
                        alg_stats["wrong_reg"] += 1
                else:
                    res = run_oracle_algebra_reference(pub, gname, meta["pi"], T_life, lam_r, eta, a0)
                    ag = res["agent"]
                    pred_fn = ag.predict_heldout_third
                    decl_path = ag.active_path
                    seen_p = res["seen_pairs"]
                    mem_l.append(res["bytes"])

                det = bool(res["identified"])
                det_cnt += det
                cal_ticks_l.append(cal_t)
                tot_ticks_l.append(res["ticks"])
                if th_val == 1:
                    if det:
                        _, is_ex81, all81_a, unseen_a, _ = eval_exhaustive_81(w, pred_fn, decl_path, seen_p)
                        all81_util_l.append(all81_a)
                        unseen_cond_l.append(unseen_a)
                        if is_ex81:
                            exact81_cnt += 1
                    else:
                        is_ex81 = False
                        all81_util_l.append(0.0)
                    # Record Z9 midpoint-slot stratification for L2.5 vs L3
                    if gname == "Z9" and mname in z9_strat:
                        # Check whether the syzygy path enumerated by this agent puts mid_slot at index 2!
                        ag_ref = ag
                        h_inv = {o: x for x, o in enumerate(w._h)}
                        syz_3rd = False
                        for pe, pwa in ag_ref._enumerate_3state_paths():
                            p1 = ag_ref.map.trans[(pe, pwa[0])]
                            p2 = ag_ref.map.trans[(p1, pwa[1])]
                            lat_t = (h_inv[pe], h_inv[p1], h_inv[p2])
                            if set(lat_t) == {0, 1, 2}:
                                syz_3rd = (lat_t[2] == meta["mid_slot"])
                                break
                        bucket = "matched_3rd" if syz_3rd else "other_slot"
                        z9_strat[mname][bucket][1] += 1
                        if det and is_ex81:
                            z9_strat[mname][bucket][0] += 1

            lo, hi = clopper_pearson_95(det_cnt, n_seeds)
            lbl = "FP" if th_val == 0 else "Det"
            if th_val == 1:
                unseen_str = f"{statistics.mean(unseen_cond_l)*100:5.1f}%" if unseen_cond_l else "  N/A "
                print(
                    f"    {mname:<22s} | {lbl}:{det_cnt:2d}/{n_seeds} [{lo*100:4.1f}%,{hi*100:5.1f}%] "
                    f"| Exact81:{exact81_cnt:2d}/{n_seeds} | UnseenAcc:{unseen_str} | All81Util:{statistics.mean(all81_util_l)*100:5.1f}% "
                    f"| Ticks(cal/tot):{statistics.mean(cal_ticks_l):4.0f}/{statistics.mean(tot_ticks_l):6.1f} | RetObjB:{statistics.mean(mem_l):6.0f}"
                )
            else:
                print(
                    f"    {mname:<22s} | {lbl}:{det_cnt:2d}/{n_seeds} [{lo*100:4.1f}%,{hi*100:5.1f}%] "
                    f"| Ticks(cal/tot):{statistics.mean(cal_ticks_l):4.0f}/{statistics.mean(tot_ticks_l):6.1f} | RetObjB:{statistics.mean(mem_l):6.0f}"
                )

    print(
        f"  [2A-Diag1 L3 Algebra Recovery across 120 runs] "
        f"CorrectRegular: {alg_stats['correct_reg']}/120 | WrongRegular: {alg_stats['wrong_reg']}/120 | NonRegular/Abstain: {alg_stats['non_reg']}/120"
    )
    print(
        f"  [2A-Diag2 Z9 Midpoint-Slot Stratification (Exact81)] "
        f"L2.5 Matched3rd={z9_strat['L2.5-OpPlusFixedMid3']['matched_3rd'][0]}/{z9_strat['L2.5-OpPlusFixedMid3']['matched_3rd'][1]}, "
        f"OtherSlot={z9_strat['L2.5-OpPlusFixedMid3']['other_slot'][0]}/{z9_strat['L2.5-OpPlusFixedMid3']['other_slot'][1]} | "
        f"L3 Matched3rd={z9_strat['L3-OperatorDispAgent']['matched_3rd'][0]}/{z9_strat['L3-OperatorDispAgent']['matched_3rd'][1]}, "
        f"OtherSlot={z9_strat['L3-OperatorDispAgent']['other_slot'][0]}/{z9_strat['L3-OperatorDispAgent']['other_slot'][1]}"
    )

    # --- 2B: Falsifiability Controls, Shifted-Coset Subgroup Control, & M=2 Overhead Illustration ---
    print("\n[2B] Falsifiability Controls (Insufficient Coverage, Unshifted & Shifted Cosets, & M=2 Overhead)")
    for gname in ("Z9", "Z3xZ3"):
        abstained = hallucinated = 0
        for sd in range(4850, 4870):
            w, _ = make_order9_world(gname, sd, theta=1, eta=0.05, lam_r=0.08, insufficient_coverage=True)
            pub = PublicWorldView(w)
            ag = AlgebraicInquiryAgent(pub.num_actions(), 9, lam_lb=0.08, eta_assumed=0.05)
            res = ag.discover_and_certify(pub, 4000, seed=sd + 100000)
            if res["status"] == "insufficient_algebra_coverage" and not res["identified"]:
                abstained += 1
            if res["identified"] or ag.algebra.is_regular:
                hallucinated += 1
        print(f"  [Insufficient Coverage {gname:<5s}] Honest abstention: {abstained}/20 | Hallucinated regular group/law: {hallucinated}/20")

    # (2a) Unshifted zero-divisor subgroup 3*Z_9 on (0,1,4), theta=0 (oracle algebra component test)
    zd_naive_fp = zd_prim_fp = 0
    for sd in range(4870, 4900):
        w, meta = make_order9_world("Z9", sd, theta=0, eta=0.05, lam_r=0.08, mid_slot=2, include_zero_divisor_state=True)
        pub = PublicWorldView(w)
        ag = AlgebraicInquiryAgent(pub.num_actions(), 9, lam_lb=0.08, eta_assumed=0.05)
        ag.sync_obs(pub)
        ag.explore_map(pub, 80)
        G = GROUPS["Z9"]
        pi = meta["pi"]
        pi_inv = tuple(pi.index(s) for s in range(9))
        ag.algebra.induce_from_permutations([tuple(pi[G.add(pi_inv[y], 1)] for y in range(9))])
        rm = meta["rmap"]
        p0_9 = m_ary_adjusted_null_p(40, 0.08, 3, 9, 0.05, base_null=1.0 / 9.0)
        e_all_nonid = MultiSymbolMixtureEProcess(ag.algebra.non_id_elems, p0=p0_9, n_grid=6)
        e_prim_only = MultiSymbolMixtureEProcess(ag.algebra.primitive_elems, p0=p0_9, n_grid=6)
        fp_all = fp_prim = False
        for _ in range(45):
            ok, tup = ag._sample_3read_once(pub, meta["o_seq"][0], (rm["a_01"], rm["a_to4"]), 40, 6000)
            if not ok:
                break
            d = ag.algebra.eval_3read_word(*tup, (1, 2))
            if e_all_nonid.update(d) >= 50.0:
                fp_all = True
            if e_prim_only.update(d) >= 50.0:
                fp_prim = True
        zd_naive_fp += fp_all
        zd_prim_fp += fp_prim
    print(
        f"  [Unshifted 3*Z9 Zero-Divisor (0,1,4), theta=0, g=40, A=50] "
        f"All-NonId FP: {zd_naive_fp}/30 vs Primitive-Only FP: {zd_prim_fp}/30"
    )

    # (2b) Shifted coset smear (1 + 3*Z_9, ALL 3 atoms have primitive order 9!): wrong word (1,2) on Z9 mid_slot=0, theta=1!
    sh_prim_fp = sh_dual_fp = 0
    for sd in range(4870, 4900):
        w, meta = make_order9_world("Z9", sd, theta=1, eta=0.05, lam_r=0.08, mid_slot=0, include_zero_divisor_state=False)
        pub = PublicWorldView(w)
        ag = AlgebraicInquiryAgent(pub.num_actions(), 9, lam_lb=0.08, eta_assumed=0.05)
        ag.sync_obs(pub)
        ag.explore_map(pub, 80)
        G = GROUPS["Z9"]
        pi = meta["pi"]
        pi_inv = tuple(pi.index(s) for s in range(9))
        ag.algebra.induce_from_permutations([tuple(pi[G.add(pi_inv[y], 1)] for y in range(9))])
        gap_s = choose_m_ary_gap(0.08, target_surv=0.12, max_gap=75)
        p0_9 = m_ary_adjusted_null_p(gap_s, 0.08, 3, 9, 0.05, base_null=1.0 / 9.0)
        p0_3 = m_ary_adjusted_null_p(gap_s, 0.08, 3, 9, 0.05, base_null=1.0 / 3.0)
        e_prim = MultiSymbolMixtureEProcess(ag.algebra.primitive_elems, p0=p0_9, n_grid=7)
        e_sub = MultiSymbolMixtureEProcess(ag.algebra.primitive_elems, p0=p0_3, n_grid=6)
        fp_p = fp_d = False
        for _ in range(90):
            ok, tup = ag._sample_3read_once(pub, meta["o_seq"][0], meta["word_012"], gap_s, 6500)
            if not ok:
                break
            d = ag.algebra.eval_3read_word(*tup, (1, 2))  # Wrong midpoint word -> shifted coset {2,5,8} (all order 9!)
            vp = e_prim.update(d)
            vs = e_sub.update(d)
            if vp >= 100.0:
                fp_p = True
            if vp >= 100.0 and vs >= 100.0 and e_prim.best_target()[0] == e_sub.best_target()[0]:
                fp_d = True
        sh_prim_fp += fp_p
        sh_dual_fp += fp_d
    print(
        f"  [Shifted Coset Smear {{2,5,8}} (wrong word, all order 9!), A=100] "
        f"Primitive-Only FP: {sh_prim_fp}/30 vs Primitive+HarmonicSubgroup FP: {sh_dual_fp}/30"
    )

    # (3) M=2 Binary Overhead Illustration (fixed action 0 vs explore+induce; consistent memory & theta=0 check!)
    sw_ok = op_ok = sw_fp0 = op_fp0 = 0
    sw_ticks: list[int] = []
    op_ticks: list[int] = []
    sw_b: list[int] = []
    op_b: list[int] = []
    for sd in range(4900, 4920):
        for th_b in (1, 0):
            w_b1 = BinaryResetFreeWorld(
                trans=[(0, 0), (1, 0)], channels=[("flip", 1), ("preserve", 0)],
                theta=th_b, iota=[1, 2], mask_bits=2, eta=0.05, lam_r=0.04, h_map=(0, 1), x0=0, rng=random.Random(sd + th_b * 700), use_mask=False
            )
            pub1 = PublicWorldView(w_b1)
            t_s = 0
            _, yc = pub1.current_obs()
            ep_s = DyadicMixtureEProcess(p0=0.50, n_grid=6)
            got_s = False
            for _ in range(80):
                _, y1 = pub1.step(0)
                _, y2 = pub1.step(0)
                t_s += 2
                if ep_s.update(y1 ^ y2) >= 100.0:
                    got_s = True
                    break
            if th_b == 1:
                sw_ok += got_s
                sw_ticks.append(t_s)
                sw_b.append(deep_bytes((ep_s, t_s, yc)))
            else:
                sw_fp0 += got_s

            w_b2 = BinaryResetFreeWorld(
                trans=[(0, 0), (1, 0)], channels=[("flip", 1), ("preserve", 0)],
                theta=th_b, iota=[1, 2], mask_bits=2, eta=0.05, lam_r=0.04, h_map=(0, 1), x0=0, rng=random.Random(sd + th_b * 700), use_mask=False
            )
            pub2 = PublicWorldView(w_b2)
            ag2 = AlgebraicInquiryAgent(2, 2, lam_lb=0.04, eta_assumed=0.05)
            ag2.sync_obs(pub2)
            ag2.explore_map(pub2, 20)
            ok_ind = ag2.induce_algebra_online(pub2, 2000, pairs_per_loop=30, seed=sd + 100000)
            got_o = False
            ep_o = DyadicMixtureEProcess(p0=0.50, n_grid=6)
            if ok_ind:
                for _ in range(80):
                    _, y1 = ag2._act(pub2, 0)
                    _, y2 = ag2._act(pub2, 0)
                    if ep_o.update(1 if ag2.algebra.displacement(y1, y2) != ag2.algebra.ident else 0) >= 100.0:
                        got_o = True
                        break
            if th_b == 1:
                op_ok += got_o
                op_ticks.append(ag2.ticks_used)
                op_b.append(deep_bytes((ag2, ep_o)))  # Consistent accounting: includes ep_o on both sides!
            else:
                op_fp0 += got_o
    print(
        f"  [M=2 Binary Overhead Illustration (known act 0 vs induce)] "
        f"DirectParity: {sw_ok}/20 (FP0={sw_fp0}/20, ticks={statistics.mean(sw_ticks):.1f}, RetObjB={statistics.mean(sw_b):.0f}) "
        f"vs OperatorInduce: {op_ok}/20 (FP0={op_fp0}/20, ticks={statistics.mean(op_ticks):.1f}, RetObjB={statistics.mean(op_b):.0f})"
    )


# ============================================================================
# Module 3: Continuous Mid-Lifetime Drift Monitoring (Concealed Drift Time!)
# ============================================================================

def run_module_3() -> None:
    print("\n" + "=" * 78)
    print("MODULE 3: CONTINUOUS CONCEALED-TIME DRIFT MONITORING (4 CONDITIONS, NO EXTERNAL TIMESTAMP)")
    print("=" * 78)

    n_seeds = 20
    # Conditions:
    #   1. Compound drift Z_9 -> Z_3^2 + new pi_new (latent q,r resampled; x_t, clock, agent memory unbroken)
    #   2. Same-algebra law shift within Z_9 (same G, deltas, pi, x_t, r; shifts mid_slot & phi -> ZERO re-induction!)
    #   3. Frozen-algebra control on Compound drift Z_9 -> Z_3^2 (freeze_algebra=True -> fails recovery)
    #   4. Static Z_9 continuous monitoring control (35 consecutive monitor_step windows -> specificity / FA check)

    for cond_name, cond_kind, freeze_alg in [
        ("1. CompoundDrift Z9->Z3xZ3 (Self-Rev)", "compound", False),
        ("2. SameAlgLawShift Z9->Z9 (No Re-Ind)", "same_alg", False),
        ("3. Frozen-Alg-Control on Z9->Z3xZ3", "compound", True),
    ]:
        pre81 = pre_fa = cont_det = diag_ok = no_reind = post81 = exp_ok = 0
        unseen_l: list[float] = []
        det_delay_l: list[int] = []
        rec_ticks_l: list[int] = []

        for sd in range(4950, 4950 + n_seeds):
            sd_agent = sd + 100000
            rng_d = random.Random(sd + 300000)
            w, meta = make_order9_world("Z9", sd, theta=1, eta=0.05, lam_r=0.08, mid_slot=None)
            pub = PublicWorldView(w)
            ag = AlgebraicInquiryAgent(
                pub.num_actions(), 9, lam_lb=0.08, eta_assumed=0.05, a0_harmonic=50.0, freeze_algebra=freeze_alg
            )
            r1 = ag.discover_and_certify(pub, 6500, seed=sd_agent)
            if not r1["identified"]:
                continue
            seen_pre = ag.seen_pairs_by_path.get(ag.active_path, set()) if ag.active_path else set()
            _, ex_pre, _, _, _ = eval_exhaustive_81(w, ag.predict_heldout_third, ag.active_path, seen_pre)
            if ex_pre:
                pre81 += 1

            # Concealed pre-drift continuous monitoring (random 8..20 windows; agent NEVER told drift time!)
            n_pre_wins = rng_d.randint(8, 20)
            t_lim_life = ag.ticks_used + 12000
            had_pre_fa = False
            for _ in range(n_pre_wins):
                rm_pre = ag.monitor_step(pub, tick_limit=t_lim_life, seed=sd_agent)
                if rm_pre.get("alarm"):
                    had_pre_fa = True
            if had_pre_fa:
                pre_fa += 1
            if ag.active_path is None:
                continue

            t_drift = ag.ticks_used
            cal_before = ag.calibration_ticks
            rm = meta["rmap"]
            if cond_kind == "compound":
                # Mid-lifetime algebra shift Z_9 -> Z_3^2 with brand-new random bijection pi_new
                # (latent q, r resampled under new group; base state x_t, tick clock, and agent memory continue!)
                pi_new = list(range(9))
                rng_d.shuffle(pi_new)
                new_deltas = [0] * w.num_actions()
                new_deltas[rm["g1"]] = 3  # (1, 0) in Z3xZ3
                new_deltas[rm["g2"]] = 1  # (0, 1) in Z3xZ3
                new_phi = [0] * 4
                new_phi[meta["mid_slot"]] = 4  # (1, 1) in Z3xZ3
                w.oracle_shift_algebra("Z3xZ3", new_deltas, tuple(new_phi), tuple(pi_new))
            else:
                # Same-algebra law shift within Z_9: keeps G, deltas, pi, x_t, r IDENTICAL;
                # shifts midpoint slot cyclically and sets phi[new_mid] = 2 (disjoint mod-3 coset from old target!).
                new_mid = (meta["mid_slot"] + 1) % 3
                other_new = [i for i in (0, 1, 2) if i != new_mid]
                new_inc = [(0, 0, 0)] * 4
                new_inc[other_new[0]] = (1, 0, 0)
                new_inc[other_new[1]] = (0, 1, 0)
                new_inc[new_mid] = (5, 5, 0)
                new_inc[3] = (0, 0, 1)
                new_phi = [0] * 4
                new_phi[new_mid] = 2
                w.oracle_shift_potential_only(tuple(new_phi), new_inc)

            # Continuous autonomous monitoring after concealed drift until SR fires & finishes diagnosis/recovery
            alarm_res: dict[str, Any] | None = None
            for _ in range(60):
                rm_post = ag.monitor_step(pub, tick_limit=t_drift + 9500, seed=sd_agent)
                if rm_post.get("alarm"):
                    alarm_res = rm_post
                    break
                if rm_post.get("event") in ("no_active_law", "insufficient_data"):
                    break

            if alarm_res is not None and alarm_res.get("event") == "drift_alarm":
                cont_det += 1
                det_delay_l.append(alarm_res["alarm_tick"] - t_drift)
                rec_ticks_l.append(ag.ticks_used - t_drift)
                expected_diag = "algebra_changed" if cond_kind == "compound" else "same_algebra_law_change"
                if alarm_res.get("diagnosis") == expected_diag:
                    diag_ok += 1
                if ag.calibration_ticks == cal_before:
                    no_reind += 1
                if alarm_res.get("recovered"):
                    seen_post = ag.seen_pairs_by_path.get(ag.active_path, set()) if ag.active_path else set()
                    _, ex_post, _, uns_post, _ = eval_exhaustive_81(w, ag.predict_heldout_third, ag.active_path, seen_post)
                    if ex_post:
                        post81 += 1
                    unseen_l.append(uns_post)
                    want_exp = 3 if cond_kind == "compound" else 9
                    if ag.algebra.exponent == want_exp:
                        exp_ok += 1
                else:
                    unseen_l.append(0.0)
            else:
                unseen_l.append(0.0)

        lo, hi = clopper_pearson_95(post81, n_seeds)
        uns_s = f"{statistics.mean(unseen_l)*100:5.1f}%" if unseen_l else "  n/a"
        det_s = f"{statistics.mean(det_delay_l):5.1f}" if det_delay_l else "  n/a"
        rec_s = f"{statistics.mean(rec_ticks_l):6.1f}" if rec_ticks_l else "   n/a"
        extra = f"NoReInd:{no_reind:2d}/20" if cond_kind == "same_alg" else f"Exp->3:{exp_ok:2d}/20 "
        diag_lbl = "DiagSame" if cond_kind == "same_alg" else "DiagAlg "
        print(
            f"  {cond_name:<38s} | Pre81:{pre81:2d}/20 PreFA:{pre_fa:2d} | ContDet:{cont_det:2d}/20 "
            f"{diag_lbl}:{diag_ok:2d}/20 | Post81:{post81:2d}/20 [{lo*100:4.1f}%,{hi*100:5.1f}%] "
            f"| {extra} | Unseen:{uns_s} | Det:{det_s}t Rec:{rec_s}t"
        )

    # Condition 4: Static Z_9 Continuous Monitoring Control (35 consecutive monitor_step windows, ZERO drift!)
    st_pre81 = st_fa = st_retained81 = 0
    for sd in range(4950, 4950 + n_seeds):
        sd_agent = sd + 100000
        w, _ = make_order9_world("Z9", sd, theta=1, eta=0.05, lam_r=0.08, mid_slot=None)
        pub = PublicWorldView(w)
        ag = AlgebraicInquiryAgent(pub.num_actions(), 9, lam_lb=0.08, eta_assumed=0.05, a0_harmonic=50.0, freeze_algebra=False)
        r1 = ag.discover_and_certify(pub, 6500, seed=sd_agent)
        if not r1["identified"]:
            continue
        seen_pre = ag.seen_pairs_by_path.get(ag.active_path, set()) if ag.active_path else set()
        _, ex_pre, _, _, _ = eval_exhaustive_81(w, ag.predict_heldout_third, ag.active_path, seen_pre)
        if ex_pre:
            st_pre81 += 1
        t_lim_st = ag.ticks_used + 6500
        fired = False
        for _ in range(35):
            rm_st = ag.monitor_step(pub, tick_limit=t_lim_st, seed=sd_agent)
            if rm_st.get("alarm"):
                fired = True
                break
        if fired:
            st_fa += 1
        else:
            _, ex_end, _, _, _ = eval_exhaustive_81(w, ag.predict_heldout_third, ag.active_path, seen_pre)
            if ex_end and ag.algebra.exponent == 9:
                st_retained81 += 1
    lo_fa, hi_fa = clopper_pearson_95(st_fa, n_seeds)
    print(
        f"  {'4. Static-Z9-Continuous-Control (35w)':<38s} | Pre81:{st_pre81:2d}/20 "
        f"| FalseAlarms:{st_fa:2d}/20 [{lo_fa*100:4.1f}%,{hi_fa*100:5.1f}%] "
        f"| UninterruptedRetained81:{st_retained81:2d}/20 (exp==9 asserted)"
    )


# ============================================================================
# Module 4: Unified Frontier Macro-Step Loop (Hallway 048 B, C, D & Add 008)
# ============================================================================

def run_module_4() -> None:
    print("\n" + "=" * 78)
    print("MODULE 4: UNIFIED FRONTIER MACRO-STEP LOOP (HALLWAY 048 B, C, D & ADDENDUM 008)")
    print("=" * 78)

    # --- 4A: Cold-start theta=0->1 & Dormant Novel-Action u->v (Hallway 048 B) ---
    cold_ok = cold_novel_src = novel_ok = novel_src_ok = novel_uses_v = 0
    cold_ticks: list[int] = []
    novel_ticks: list[int] = []
    for sd in range(4900, 4920):
        rng1 = random.Random(sd)
        trans = [(0, 0, 0, 0), (0, 0, 2, 2), (0, 1, 2, 2), (2, 3, 1, 1)]
        ch = [("preserve", 0), ("flip", 1), ("preserve", 0), ("preserve", 0)]
        w1 = BinaryResetFreeWorld(trans, ch, theta=0, iota=[1, 2, 4, 8], mask_bits=4, eta=0.05, lam_r=0.02, h_map=(0, 1, 2, 3), x0=0, rng=rng1)
        pub1 = PublicWorldView(w1)
        ag1 = UnifiedFrontierAgent(4, lam_lb=0.02, allow_order3=False, wake_wait=20)
        for _ in range(15):
            ag1.step_life(pub1, tick_limit=3000)
        assert ag1.active_motif is None and not ag1.dormant_sentinels
        w1.oracle_set_theta(1)
        t_on = ag1.ticks_used
        for _ in range(25):
            out1 = ag1.step_life(pub1, tick_limit=t_on + 5000)
            if ag1.active_motif is not None and w1.oracle_motif_separates_theta(*ag1.active_motif[:3]):
                cold_ok += 1
                if out1.get("wake_source") == "novel_frontier":
                    cold_novel_src += 1
                cold_ticks.append(ag1.ticks_used - t_on)
                break

        rng2 = random.Random(sd + 100)
        w2 = BinaryResetFreeWorld(trans, list(ch), theta=1, iota=[1, 2, 4, 8], mask_bits=4, eta=0.05, lam_r=0.02, h_map=(0, 1, 2, 3), x0=0, rng=rng2)
        pub2 = PublicWorldView(w2)
        ag2 = UnifiedFrontierAgent(4, lam_lb=0.02, allow_order3=False, wake_wait=20)
        for _ in range(20):
            ag2.step_life(pub2, tick_limit=3000)
            if ag2.active_motif is not None:
                break
        assert ag2.active_motif is not None
        w2.oracle_set_theta(0)
        for _ in range(120):
            ag2.step_life(pub2, tick_limit=8000)
            if ag2.active_motif is None:
                break
        assert ag2.active_motif is None
        w2.oracle_mutate_action(1, new_channel=("preserve", 0))
        w2.oracle_mutate_action(2, new_channel=("flip", 1))
        w2.oracle_set_theta(1)
        t_on2 = ag2.ticks_used
        for _ in range(30):
            out2 = ag2.step_life(pub2, tick_limit=t_on2 + 6000)
            if ag2.active_motif is not None and w2.oracle_motif_separates_theta(*ag2.active_motif[:3]):
                novel_ok += 1
                if out2.get("wake_source") == "novel_frontier":
                    novel_src_ok += 1
                if 2 in ag2.active_motif[1]:
                    novel_uses_v += 1
                novel_ticks.append(ag2.ticks_used - t_on2)
                break

    print(
        f"  [4A-1 Cold-Start theta=0->1 (0 sentinels)] UnifiedFrontier: {cold_ok}/20 "
        f"(novel_src={cold_novel_src}/20, mean wake={statistics.mean(cold_ticks):.1f}t) [Study 47: 0/20, 0 ticks]"
    )
    print(
        f"  [4A-2 Dormant Novel-Action u->v]           UnifiedFrontier: {novel_ok}/20 "
        f"(novel_src={novel_src_ok}/20, uses_v={novel_uses_v}/20, mean wake={statistics.mean(novel_ticks):.1f}t) [Study 47: 0/20]"
    )

    # --- 4B-1a: Reachability Collapse Invalidation (Hallway 048 D) ---
    stale_high = invalid_unreach = max_stale_calls_a = 0
    for sd in range(4800, 4820):
        w = BinaryResetFreeWorld(
            trans=[(0, 0, 0, 0, 0), (1, 0, 3, 2, 1), (3, 2, 1, 0, 3)],
            channels=[("erase", 0), ("preserve", 0), ("flip", 1)],
            theta=1, iota=[1, 2, 3, 4, 8], mask_bits=4, eta=0.05, lam_r=0.08,
            h_map=(0, 1, 2, 3, 4), x0=0, rng=random.Random(sd),
        )
        pub = PublicWorldView(w)
        ag = UnifiedFrontierAgent(3, lam_lb=0.08, allow_order3=True, wake_wait=0)
        for _ in range(120):
            ag.step_life(pub, tick_limit=15000)
            if ag.active_motif is not None:
                break
        assert ag.active_motif is not None
        sink = 4 if ag.active_motif[0] != 4 else 3
        for a in range(3):
            w.oracle_mutate_action(a, new_trans=(sink,) * 5, new_channel=("preserve", 0))
        stale_after_obs = 0
        got_unreach = False
        for _ in range(25):
            ev = ag.step_life(pub, tick_limit=22000)
            if ev.get("event") == "invalidated_unreachable":
                got_unreach = True
                break
            if ag.active_motif is not None and ag.o_cur == sink:
                stale_after_obs += 1
        max_stale_calls_a = max(max_stale_calls_a, stale_after_obs)
        if ag.active_motif is not None and ag.probe_health == "active_high":
            stale_high += 1
        if got_unreach and ag.active_motif is None and ag.law_est is None:
            invalid_unreach += 1
    print(
        f"  [4B-1a Reachability Shrink (Hallway 048D)] Stale active_high: {stale_high}/20, "
        f"invalidated_unreachable: {invalid_unreach}/20 (max stale calls after sink: {max_stale_calls_a}) [Study 47: 20/20 stale]"
    )

    # --- 4B-1b: Interior-Edge Mutation with Entry STILL Reachable (Full Trajectory Fingerprint Check!) ---
    inv_traj = entry_still_reach = max_stale_calls_b = 0
    for sd in range(4820, 4840):
        w = BinaryResetFreeWorld(
            trans=[(0, 0, 0, 0, 0), (1, 0, 3, 2, 1), (3, 2, 1, 0, 3)],
            channels=[("erase", 0), ("preserve", 0), ("flip", 1)],
            theta=1, iota=[1, 2, 3, 4, 8], mask_bits=4, eta=0.05, lam_r=0.08,
            h_map=(0, 1, 2, 3, 4), x0=0, rng=random.Random(sd),
        )
        pub = PublicWorldView(w)
        ag = UnifiedFrontierAgent(3, lam_lb=0.08, allow_order3=True, wake_wait=0)
        for _ in range(120):
            ag.step_life(pub, tick_limit=15000)
            if ag.active_motif is not None:
                break
        assert ag.active_motif is not None and ag.active_traj is not None and len(ag.active_traj) == 3
        e0 = ag.active_motif[0]
        a1, a2 = ag.active_motif[1]
        s0, s1, s2 = ag.active_traj
        # Mutate ONLY the interior edge (s1, a2) -> 4 while keeping entry e0 100% reachable!
        old_t = list(w._trans[a2])
        old_t[s1] = 4 if s2 != 4 else 3
        w.oracle_mutate_action(a2, new_trans=tuple(old_t))
        got_traj_inv = False
        stale_b = 0
        for _ in range(10):
            ev = ag.step_life(pub, tick_limit=22000)
            if ev.get("event") == "invalidated_traj_changed":
                got_traj_inv = True
                break
            if ag.active_motif is not None:
                stale_b += 1
        max_stale_calls_b = max(max_stale_calls_b, stale_b)
        if got_traj_inv and ag.active_motif is None and ag.law_est is None:
            inv_traj += 1
            if ag.map.shortest_path(ag.o_cur, e0) is not None:
                entry_still_reach += 1
    print(
        f"  [4B-1b Interior-Edge Mutation (Reachable)] invalidated_traj_changed: {inv_traj}/20, "
        f"entry_still_reachable: {entry_still_reach}/20 (max stale calls: {max_stale_calls_b})"
    )

    # --- 4B-2: Action-0 Sink Trap Component Fixture (Addendum 008 §2.1, known safe self-loop fixture!) ---
    trap_ok = {0: 0, 1: 0}
    for sink_a in (0, 1):
        safe_a = 1 - sink_a
        for sd in range(4900, 4920):
            tr = [None, None]
            ch_t = [None, None]
            tr[sink_a] = (1, 1, 1)
            ch_t[sink_a] = ("erase", 0)
            tr[safe_a] = (0, 1, 1)
            ch_t[safe_a] = ("flip", 1)
            w_t = BinaryResetFreeWorld(tr, ch_t, theta=1, iota=[1, 2, 3], mask_bits=2, eta=0.0, lam_r=0.0, h_map=(0, 1, 2), x0=0, rng=random.Random(sd), use_mask=False)
            pub_t = PublicWorldView(w_t)
            ag_t = UnifiedFrontierAgent(2, lam_lb=0.0, allow_order3=False, wake_wait=40)
            ag_t.o_cur, ag_t.y_cur = pub_t.current_obs()
            ag_t.map.observe(0, safe_a, 0)  # Explicit known safe self-loop component fixture (mirrors review008.py!)
            ag_t.explored_init = True
            sent = (0, (safe_a,), (0, 1), True)
            assert ag_t._test_motif_mixture(pub_t, sent, 400) == "high"
            ag_t.dormant_sentinels = [sent]
            out = ag_t.step_life(pub_t, tick_limit=2000)
            if out.get("woke") and ag_t.o_cur == 0 and ag_t.law_est == 1:
                trap_ok[sink_a] += 1
    print(
        f"  [4B-2 Action-0 Sink Fixture (known loop)]  Safe-Wait wake: sink=0 -> {trap_ok[0]}/20, "
        f"sink=1 -> {trap_ok[1]}/20 [Study 47: 0/20 on sink=0]"
    )

    # --- 4C: Unbounded Entry Coverage on Hallway 048 C Exact 8-State Recurrent World (9 encoded, 8 reachable) ---
    cov_ok = cov_345 = 0
    cov_ticks: list[int] = []
    for sd in range(4800, 4820):
        # Exact Hallway 048 review_observer.py make_coverage_world (9 encoded states, 8 reachable; unique syzygy {3,4,5}!)
        w_c = BinaryResetFreeWorld(
            trans=[(0,) * 9, (1, 0, 3, 2, 5, 4, 7, 6, 0), (7, 2, 1, 4, 3, 6, 5, 0, 2)],
            channels=[("erase", 0), ("preserve", 0), ("flip", 1)],
            theta=1, iota=[1, 2, 4, 8, 16, 24, 32, 64, 128], mask_bits=8,
            eta=0.05, lam_r=0.08, h_map=tuple(range(9)), x0=0, rng=random.Random(sd),
        )
        pub_c = PublicWorldView(w_c)
        ag_c = UnifiedFrontierAgent(
            3, lam_lb=0.08, a0_harmonic=50.0, allow_order3=True, wake_wait=0, init_explore_budget=90
        )
        for _ in range(180):
            if ag_c.ticks_used >= 55000:
                break
            ag_c.step_life(pub_c, tick_limit=55000)
            if ag_c.active_motif is not None and w_c.oracle_motif_separates_theta(*ag_c.active_motif[:3]):
                cov_ok += 1
                if ag_c.active_traj is not None and set(ag_c.active_traj) == {3, 4, 5}:
                    cov_345 += 1
                cov_ticks.append(ag_c.ticks_used)
                break
    print(
        f"  [4C Unbounded Entry (8-st reach, 9 enc)]   UnifiedFrontier: {cov_ok}/20 "
        f"(exact {{3,4,5}} syzygy={cov_345}/20, mean ticks={statistics.mean(cov_ticks):.1f}) [Study 47: 0/20]"
    )

    # --- 4D: PublicWorldView In-Process API-Hygiene Audit (NOT OS-process capability sandboxing!) ---
    w_iso, _ = make_order9_world("Z9", 4800)
    pub_iso = PublicWorldView(w_iso)
    forbidden = [attr for attr in dir(pub_iso) if attr.startswith("oracle_") or attr in ("_trans", "_q", "_r", "_pi", "_iota", "_group")]
    has_dict = hasattr(pub_iso, "__dict__")
    has_self = hasattr(pub_iso.step, "__self__")
    assert len(forbidden) == 0 and (not has_dict) and (not has_self)
    print(
        f"  [4D PublicWorldView API-Hygiene Audit]     Exposed oracle/priv: {len(forbidden)}, "
        f"__dict__={has_dict}, step.__self__={has_self} (in-process hygiene only; NOT OS sandbox)"
    )

    # --- 4E: Static-Null (theta=0) FWER Audit for UnifiedFrontierAgent ---
    fp_4a = 0
    trans_4a = [(0, 0, 0, 0), (0, 0, 2, 2), (0, 1, 2, 2), (2, 3, 1, 1)]
    ch_4a = [("preserve", 0), ("flip", 1), ("preserve", 0), ("preserve", 0)]
    for sd in range(5100, 5140):
        w0 = BinaryResetFreeWorld(trans_4a, ch_4a, theta=0, iota=[1, 2, 4, 8], mask_bits=4, eta=0.05, lam_r=0.02, h_map=(0, 1, 2, 3), x0=0, rng=random.Random(sd))
        pub0 = PublicWorldView(w0)
        ag0 = UnifiedFrontierAgent(4, lam_lb=0.02, allow_order3=False, wake_wait=20)
        fired = False
        for _ in range(30):
            if ag0.ticks_used >= 6000:
                break
            ag0.step_life(pub0, tick_limit=6000)
            if ag0.active_motif is not None:
                fired = True
                break
        fp_4a += fired
    lo_a, hi_a = clopper_pearson_95(fp_4a, 40)

    fp_4c = 0
    for sd in range(5200, 5220):
        w0c = BinaryResetFreeWorld(
            trans=[(0,) * 9, (1, 0, 3, 2, 5, 4, 7, 6, 0), (7, 2, 1, 4, 3, 6, 5, 0, 2)],
            channels=[("erase", 0), ("preserve", 0), ("flip", 1)],
            theta=0, iota=[1, 2, 4, 8, 16, 24, 32, 64, 128], mask_bits=8,
            eta=0.05, lam_r=0.08, h_map=tuple(range(9)), x0=0, rng=random.Random(sd),
        )
        pub0c = PublicWorldView(w0c)
        ag0c = UnifiedFrontierAgent(3, lam_lb=0.08, a0_harmonic=50.0, allow_order3=True, wake_wait=0, init_explore_budget=90)
        fired_c = False
        for _ in range(40):
            if ag0c.ticks_used >= 20000:
                break
            ag0c.step_life(pub0c, tick_limit=20000)
            if ag0c.active_motif is not None:
                fired_c = True
                break
        fp_4c += fired_c
    lo_c, hi_c = clopper_pearson_95(fp_4c, 20)
    print(
        f"  [4E Static-Null (theta=0) FWER Audit]      4A-graph (30 calls): {fp_4a}/40 [{lo_a*100:4.1f}%,{hi_a*100:5.1f}%] | "
        f"4C-8st (40 calls): {fp_4c}/20 [{lo_c*100:4.1f}%,{hi_c*100:5.1f}%]"
    )


def main() -> None:
    t0 = time.perf_counter()
    run_module_1()
    run_module_2()
    run_module_3()
    run_module_4()
    dt = time.perf_counter() - t0
    print("\n" + "=" * 78)
    print(f"STUDY 48 COMPLETE — Total runtime: {dt:.2f}s (Python {sys.version.split()[0]}, stdlib only)")
    print("=" * 78)


if __name__ == "__main__":
    main()
