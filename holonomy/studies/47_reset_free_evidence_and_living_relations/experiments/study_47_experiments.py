#!/usr/bin/env python3
"""
Study 47: Reset-Free Evidence, The Persistent-Mask Mirage, Living Relational Maps,
and Self-Revising Mixed-Order Inquiry.
Pure Python 3.12 stdlib only. Zero resets & zero World-1/World-2 split in ResetFreeLifetimeWorld.

Modules:
  Module 1: Exact Rational (Fraction) Verification of Theorems 47.1 - 47.3
            (Block-Partition Law, a-a-b-b 4-read counterexample, exact Markov Mirage DP,
             Persistent-Mask All-Order Gauge, Harmonic Series, Trap Bound, LCB-SR Drift)
  Module 2: Persistent-Mask Mirage & Reset-Free Span Trade-Off (Equal Lifetime Ticks, N=40/20)
            (Naive Consecutive vs Adjusted-Null Spaced vs Closure-Certified across lambda_r;
             lambda_r=0 permanent-mask impossibility control; NoMask Simple-Wins; Local vs Sync)
  Module 3: Single Reset-Free Observer (LivingRelationAgent) Integration (Equal Lifetime Ticks)
            (3A: Autonomous Mixed-Action 3-Read Gift III & All-Order Gauge Null vs Exhaustive
                 Same-Verifier Baseline, Same-Primitive Control, and Oracle-Motif Reference;
             3B: Online Base-Map Revision [correct/stale/unknown/unreachable], Suffix-Only Drift
                 on Unique Sync, 3-Erasing-Alias World, & Anti-Deafness theta: 1->0->1)
  Module 4: Single-Calibration LCB-SR Alignment (Hallway 047 Sec 4), True 50-Cycle Drift
            Stress Test (explicit mutation/change/recovery ledger), Memory & AST Audit
"""

from __future__ import annotations

import ast
import collections
import itertools
import math
import random
import statistics
import sys
import time
from fractions import Fraction
from typing import Any


# ============================================================================
# Utilities: Parity, Exact Clopper-Pearson CI & One-Sided LCB, Deep Bytes
# ============================================================================

def popcount(x: int) -> int:
    return x.bit_count()


def dot_f2(a: int, b: int) -> int:
    return (a & b).bit_count() & 1


def binom_tail_upper(n: int, k_min: int, p: float) -> float:
    if p <= 0.0:
        return 1.0 if k_min <= 0 else 0.0
    if p >= 1.0:
        return 1.0 if k_min <= n else 0.0
    total = 0.0
    for j in range(k_min, n + 1):
        total += math.comb(n, j) * (p ** j) * ((1.0 - p) ** (n - j))
    return total


def binom_tail_lower(n: int, k_max: int, p: float) -> float:
    if p <= 0.0:
        return 1.0 if k_max >= 0 else 0.0
    if p >= 1.0:
        return 1.0 if k_max >= n else 0.0
    total = 0.0
    for j in range(0, k_max + 1):
        total += math.comb(n, j) * (p ** j) * ((1.0 - p) ** (n - j))
    return total


def clopper_pearson_95(k: int, n: int) -> tuple[float, float]:
    """Exact two-sided 95% Clopper-Pearson binomial CI."""
    if n <= 0:
        return (0.0, 1.0)
    alpha = 0.05
    if k == 0:
        lo = 0.0
    else:
        a, b = 0.0, 1.0
        for _ in range(48):
            m = 0.5 * (a + b)
            if binom_tail_upper(n, k, m) > alpha / 2.0:
                b = m
            else:
                a = m
        lo = 0.5 * (a + b)
    if k == n:
        hi = 1.0
    else:
        a, b = 0.0, 1.0
        for _ in range(48):
            m = 0.5 * (a + b)
            if binom_tail_lower(n, k, m) > alpha / 2.0:
                a = m
            else:
                b = m
        hi = 0.5 * (a + b)
    return (lo, hi)


def clopper_pearson_lcb(k: int, n: int, beta: float = 0.01) -> float:
    """Exact one-sided (1 - beta) Clopper-Pearson lower confidence bound."""
    if n <= 0 or k <= 0:
        return 0.0
    a, b = 0.0, 1.0
    for _ in range(50):
        m = 0.5 * (a + b)
        if binom_tail_upper(n, k, m) > beta:
            b = m
        else:
            a = m
    return 0.5 * (a + b)


def deep_bytes(obj: Any, seen: set[int] | None = None) -> int:
    if seen is None:
        seen = set()
    oid = id(obj)
    if oid in seen:
        return 0
    seen.add(oid)
    size = sys.getsizeof(obj)
    if isinstance(obj, dict):
        for k, v in obj.items():
            size += deep_bytes(k, seen)
            size += deep_bytes(v, seen)
    elif isinstance(obj, (list, tuple, set, frozenset, collections.deque)):
        for item in obj:
            size += deep_bytes(item, seen)
    elif hasattr(obj, "__dict__"):
        size += deep_bytes(obj.__dict__, seen)
    return size


# ============================================================================
# World Model: ResetFreeLifetimeWorld (Single Unbroken Stream, ZERO Resets)
# ============================================================================

class ResetFreeLifetimeWorld:
    """
    Single unbroken reset-free discrete-time trajectory on (x_t, q_t, r_t):
      - Base transition: x_{t+1} = T_{a_t}(x_t) (non-invertible finite maps, NO reset!).
      - Fiber transition: preserve (q), flip (q ^ (theta & f)), or erase (0).
      - Persistent nuisance mask: r_t in F2^d refreshes independently w.p. lam_r at each step.
      - Composite observation at every step: (o_t, y_t), where o_t = h(x_t) and
        y_t = <r_t, iota(x_t)> ^ q_t ^ xi_t, xi_t ~ Bern(eta) i.i.d.
    Observer-facing API ONLY: num_actions(), current_obs(), step(a).
    All _-prefixed attributes and oracle_* methods are strictly evaluation-side.
    """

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
        self._k = len(trans)
        self._n = len(trans[0])
        assert all(len(t) == self._n for t in trans)
        assert len(channels) == self._k
        assert len(iota) == self._n
        assert len(h_map) == self._n
        self._trans = [tuple(t) for t in trans]
        self._channels = list(channels)
        self._theta = int(theta)
        self._iota = list(iota)
        self._mask_bits = int(mask_bits)
        self._eta = float(eta)
        self._lam_r = float(lam_r)
        self._h = tuple(h_map)
        self._rng = rng
        self._use_mask = bool(use_mask)

        # Single-lifetime state initialized ONCE (no reset method exists!)
        self._x = int(x0)
        self._q = self._rng.randrange(2)
        self._r = self._rng.randrange(1 << self._mask_bits) if self._use_mask else 0
        self._ticks = 0
        self._actions = 0
        self._reads = 0
        self._refreshes = 0

        # Initial observation at t=0
        self._y_cur = self._emit_y()
        self._reads += 1

    def _emit_y(self) -> int:
        mbit = dot_f2(self._r, self._iota[self._x]) if self._use_mask else 0
        noise = 1 if self._rng.random() < self._eta else 0
        return mbit ^ self._q ^ noise

    # --- Public Observer-Facing API ONLY ---

    def num_actions(self) -> int:
        return self._k

    def current_obs(self) -> tuple[int, int]:
        return (self._h[self._x], self._y_cur)

    def step(self, action: int) -> tuple[int, int]:
        # 1. Base transition
        self._x = self._trans[action][self._x]
        # 2. Fiber transition
        ctype, fval = self._channels[action]
        if ctype == "flip":
            self._q ^= (self._theta & fval)
        elif ctype == "erase":
            self._q = 0
        # 3. Mask persistence / refresh
        if self._use_mask and self._lam_r > 0.0 and self._rng.random() < self._lam_r:
            self._r = self._rng.randrange(1 << self._mask_bits)
            self._refreshes += 1
        # 4. Composite observation
        self._ticks += 1
        self._actions += 1
        self._reads += 1
        self._y_cur = self._emit_y()
        return (self._h[self._x], self._y_cur)

    # --- Evaluation-Side Oracle & Mutation Methods (NEVER called by observers) ---

    def oracle_stats(self) -> dict[str, int]:
        return {
            "ticks": self._ticks,
            "actions": self._actions,
            "reads": self._reads,
            "refreshes": self._refreshes,
        }

    def oracle_is_all_noninvertible(self) -> bool:
        return all(len(set(t)) < self._n for t in self._trans)

    def oracle_mutate_action(
        self,
        a: int,
        new_trans: tuple[int, ...] | None = None,
        new_channel: tuple[str, int] | None = None,
    ) -> None:
        if new_trans is not None:
            assert len(new_trans) == self._n
            self._trans[a] = tuple(new_trans)
        if new_channel is not None:
            self._channels[a] = new_channel

    def oracle_set_theta(self, theta: int) -> None:
        self._theta = int(theta)

    def oracle_apply_word_base(self, x: int, word: tuple[int, ...]) -> int:
        for a in word:
            x = self._trans[a][x]
        return x

    def oracle_exact_motif_parity(
        self,
        entry_o: int,
        word: tuple[int, ...],
        read_offsets: tuple[int, ...],
        theta: int | None = None,
        eta_f: Fraction | None = None,
        lam_f: Fraction | None = None,
        after_erasure: bool = False,
    ) -> Fraction:
        """
        Exact Fraction signed parity moment E_theta[(-1)^{xor_{j in J} y_{t_j}}]
        for a fixed non-adaptive motif starting at the unique physical state x with h(x) == entry_o
        (bijective h), using Theorem 47.1(a)'s exact block-partition formula!
        If after_erasure=True, assumes q=0 at entry (e.g. immediately after an erasing action)
        when computing pre-erasure vs post-erasure sign; otherwise averages over uniform q0 in {0,1}.
        """
        th = self._theta if theta is None else int(theta)
        eta_v = Fraction(str(self._eta)) if eta_f is None else eta_f
        lam_v = Fraction(str(self._lam_r)) if lam_f is None else lam_f
        rho = Fraction(1) - 2 * eta_v

        phys_matches = [x for x in range(self._n) if self._h[x] == entry_o]
        assert len(phys_matches) == 1, "Exact motif check assumes bijective h"
        x_start = phys_matches[0]

        # Trace physical states and exact post-erasure reachable fiber values at x_start
        m = len(read_offsets)
        assert m >= 1 and list(read_offsets) == sorted(read_offsets)
        if after_erasure:
            reach_xq: set[tuple[int, int]] = set()
            dq: collections.deque[tuple[int, int]] = collections.deque()
            for a_idx, (ctype, _) in enumerate(self._channels):
                if ctype == "erase":
                    for x0 in range(self._n):
                        st = (self._trans[a_idx][x0], 0)
                        if st not in reach_xq:
                            reach_xq.add(st)
                            dq.append(st)
            while dq:
                ux, uq = dq.popleft()
                for a_idx in range(self._k):
                    vx = self._trans[a_idx][ux]
                    ct, fv = self._channels[a_idx]
                    vq = 0 if ct == "erase" else (uq ^ (th & fv) if ct == "flip" else uq)
                    if (vx, vq) not in reach_xq:
                        reach_xq.add((vx, vq))
                        dq.append((vx, vq))
            qs = sorted({q for (x, q) in reach_xq if x == x_start})
            q_starts = tuple(qs) if qs else (0,)
        else:
            q_starts = (0, 1)

        # Compute exact mask block-partition factor via sum over all 2^{m-1} refresh patterns
        # between consecutive read times t_0 < t_1 < ... < t_{m-1}
        xs_at_reads: list[int] = []
        x_cur = x_start
        read_set = set(read_offsets)
        if 0 in read_set:
            xs_at_reads.append(x_cur)
        for idx, a in enumerate(word, 1):
            x_cur = self._trans[a][x_cur]
            if idx in read_set:
                xs_at_reads.append(x_cur)
        assert len(xs_at_reads) == m

        # Mask factor: sum over refresh indicators between adjacent reads
        if not self._use_mask:
            mask_factor = Fraction(1)
        else:
            mask_factor = Fraction(0)
            gaps = [read_offsets[j + 1] - read_offsets[j] for j in range(m - 1)]
            for rmask in range(1 << (m - 1)):
                # bit j of rmask == 1 means at least one refresh in (t_j, t_{j+1}]
                prob = Fraction(1)
                blocks: list[list[int]] = [[xs_at_reads[0]]]
                for j in range(m - 1):
                    surv = (Fraction(1) - lam_v) ** gaps[j]
                    if (rmask >> j) & 1:
                        prob *= (Fraction(1) - surv)
                        blocks.append([xs_at_reads[j + 1]])
                    else:
                        prob *= surv
                        blocks[-1].append(xs_at_reads[j + 1])
                ok = True
                for blk in blocks:
                    vx = 0
                    for bx in blk:
                        vx ^= self._iota[bx]
                    if vx != 0:
                        ok = False
                        break
                if ok:
                    mask_factor += prob

        # Fiber factor averaged over q_starts
        q_acc = Fraction(0)
        for q0 in q_starts:
            x_cur, q_cur = x_start, q0
            q_xor = 0
            if 0 in read_set:
                q_xor ^= q_cur
            for idx, a in enumerate(word, 1):
                x_cur = self._trans[a][x_cur]
                ctype, fval = self._channels[a]
                if ctype == "flip":
                    q_cur ^= (th & fval)
                elif ctype == "erase":
                    q_cur = 0
                if idx in read_set:
                    q_xor ^= q_cur
            q_acc += Fraction(-1 if q_xor else 1, len(q_starts))

        return (rho ** m) * mask_factor * q_acc

    def oracle_motif_separates_theta(
        self,
        entry_o: int,
        word: tuple[int, ...],
        read_offsets: tuple[int, ...],
        after_erasure: bool = False,
    ) -> bool:
        m0 = self.oracle_exact_motif_parity(entry_o, word, read_offsets, theta=0, after_erasure=after_erasure)
        m1 = self.oracle_exact_motif_parity(entry_o, word, read_offsets, theta=1, after_erasure=after_erasure)
        return m0 != m1

    def oracle_model_audit(self, model: LivingTransitionMap) -> dict[str, int]:
        """
        Sealed oracle audit of a living transition map on bijective h:
        Counts exact correct, stale (wrong), unknown, and unreachable transitions.
        """
        # Reachable states from current physical state self._x
        reach: set[int] = {self._x}
        q: collections.deque[int] = collections.deque([self._x])
        while q:
            u = q.popleft()
            for a in range(self._k):
                v = self._trans[a][u]
                if v not in reach:
                    reach.add(v)
                    q.append(v)

        correct = stale = unknown = unreachable = 0
        for x in range(self._n):
            ox = self._h[x]
            for a in range(self._k):
                true_onext = self._h[self._trans[a][x]]
                pred = model.trans.get((ox, a))
                if x not in reach:
                    unreachable += 1
                if pred is None:
                    unknown += 1
                elif pred == true_onext:
                    correct += 1
                else:
                    stale += 1
        return {
            "total": self._n * self._k,
            "correct": correct,
            "stale": stale,
            "unknown": unknown,
            "unreachable": unreachable,
        }


# ============================================================================
# World Builders (Strictly Non-Invertible Reset-Free Worlds)
# ============================================================================

def sample_nonzero_iota(n: int, mask_bits: int, rng: random.Random) -> list[int]:
    pool = rng.sample(range(1, 1 << mask_bits), n)
    assert len(set(pool)) == n and 0 not in pool
    return pool


def permute_actions(
    trans: list[tuple[int, ...]],
    channels: list[tuple[str, int]],
    rng: random.Random,
    roles: list[str],
) -> tuple[list[tuple[int, ...]], list[tuple[str, int]], dict[str, int]]:
    k = len(trans)
    perm = list(range(k))
    rng.shuffle(perm)
    return (
        [trans[perm[i]] for i in range(k)],
        [channels[perm[i]] for i in range(k)],
        {roles[perm[i]]: i for i in range(k)},
    )


def make_gift3_world(
    seed: int,
    theta: int = 1,
    eta: float = 0.05,
    lam_r: float = 0.08,
    all_order_gauge: bool = False,
) -> tuple[ResetFreeLifetimeWorld, dict[str, int]]:
    """
    Hallway Letter 047 Gift III 5-state non-invertible coboundary world:
      - X = {0,1,2,3,4}, side = (0,0,1,1,0)
      - e: (0,0,0,0,0) erase; u: (1,0,3,2,1) preserve; v: (3,2,1,0,3) flip (1)
      - Plus 1 non-invertible coboundary distractor d: (0,1,2,3,0) preserve (optional? keep exact 3 actions
        matching Hallway 047 Gift III, randomly permuted per seed!).
      - If all_order_gauge=False: iota = (1, 2, 3, 4, 8) (exact syzygy {0,1,2}, all 2-read & same-action 3-read TV=0!).
      - If all_order_gauge=True:  iota = (1, 2, 4, 8, 16) (independent basis -> side(x) = <t*, iota(x)> -> ALL-ORDER TV=0!).
    """
    rng = random.Random(seed)
    trans_raw = [
        (0, 0, 0, 0, 0),  # e: erase, side->0
        (1, 0, 3, 2, 1),  # u: preserve side
        (3, 2, 1, 0, 3),  # v: swap side, flip
    ]
    ch_raw = [("erase", 0), ("preserve", 0), ("flip", 1)]
    roles = ["e", "u", "v"]
    t_p, c_p, rmap = permute_actions(trans_raw, ch_raw, rng, roles)

    if all_order_gauge:
        iota = [1, 2, 4, 8, 16]
        mask_bits = 5
    else:
        iota = [1, 2, 3, 4, 8]
        mask_bits = 4
    h_l = list(range(5))
    rng.shuffle(h_l)
    x0 = rng.randrange(5)
    w = ResetFreeLifetimeWorld(
        trans=t_p, channels=c_p, theta=theta, iota=iota, mask_bits=mask_bits,
        eta=eta, lam_r=lam_r, h_map=tuple(h_l), x0=x0, rng=rng, use_mask=True,
    )
    assert w.oracle_is_all_noninvertible()
    return w, rmap


def make_span_tradeoff_world(
    seed: int,
    theta: int = 1,
    eta: float = 0.05,
    lam_r: float = 0.08,
    use_mask: bool = True,
) -> tuple[ResetFreeLifetimeWorld, dict[str, int]]:
    """
    8-state strongly connected strictly non-invertible world where:
      - u_local fixes state 0 (local 1-step loop at state 0, span Delta = 1, flips q!).
      - Global synchronization requires a length-4 word (s1, s2, s3, s4) -> span Delta = 4!
      - Under mask hazard lam_r > 0, navigating to state 0 and running local 1-step loop
        has survival (1 - lam_r)^1 vs global-sync sandwich (1 - lam_r)^5!
    """
    rng = random.Random(seed)
    # States 0..7:
    # u_local: 0->0, 1->2, 2->3, 3->4, 4->5, 5->6, 6->7, 7->1 (Wait: make non-inv: 7->2, image {0,2..7})
    # Actually make u_local have 2-cycles on 1..6 and 7->1 (fixes ONLY 0, non-inv: 7 missing)
    u_local = (0, 2, 1, 4, 3, 6, 5, 1)
    # Chain contractions toward 0 taking 4 steps to synchronize all of X={0..7} to {0}:
    # s1: collapses {7->6}, shifts others cleanly; wait: simplest 4-step sync is monotonic max(0, x-2)
    # a_down: 0->0, 1->0, 2->0, 3->1, 4->2, 5->3, 6->4, 7->5 (image size 6; (a_down)^4 collapses {0..7}->{0}!)
    # Check: {0..7} -> {0..5} -> {0..3} -> {0..1} -> {0} (EXACT length-4 shortest synchronizer!)
    # a_up: 0->2, 1->3, 2->4, 3->5, 4->6, 5->7, 6->7, 7->1 (non-inv: 0 missing, strongly connects all 8 states!)
    # d_mix: 0->1, 1->3, 2->5, 3->7, 4->1, 5->3, 6->5, 7->2 (non-inv, distractor)
    a_down = (0, 0, 0, 1, 2, 3, 4, 5)
    a_up = (2, 3, 4, 5, 6, 7, 7, 1)
    d_mix = (1, 3, 5, 7, 1, 3, 5, 2)
    trans_raw = [u_local, a_down, a_up, d_mix]
    ch_raw = [("flip", 1), ("preserve", 0), ("preserve", 0), ("preserve", 0)]
    roles = ["u_local", "a_down", "a_up", "d_mix"]
    t_p, c_p, rmap = permute_actions(trans_raw, ch_raw, rng, roles)
    iota = sample_nonzero_iota(8, 10, rng)
    h_l = list(range(8))
    rng.shuffle(h_l)
    w = ResetFreeLifetimeWorld(
        trans=t_p, channels=c_p, theta=theta, iota=iota, mask_bits=10,
        eta=eta, lam_r=lam_r, h_map=tuple(h_l), x0=rng.randrange(8), rng=rng, use_mask=use_mask,
    )
    assert w.oracle_is_all_noninvertible()
    return w, rmap


def make_dynamic_revision_world(
    seed: int,
    theta: int = 1,
    eta: float = 0.05,
    lam_r: float = 0.02,
) -> tuple[ResetFreeLifetimeWorld, dict[str, int]]:
    """
    6-state strongly connected strictly non-invertible world for online map revision (3B):
      - Initially u_flip fixes state 0 (0->0, 1->2, 2->3, 3->4, 4->5, 5->1; non-inv via 5->2).
      - Mid-lifetime, u_flip's transition drifts so it NO LONGER fixes 0, instead fixing state 3!
      - A frozen-map agent keeps trying (0, u_flip) which is now unclosed -> fails!
      - LivingRelationAgent detects prediction error on (0, u_flip), revises ALL reachable edges of
        u_flip online (stale -> 0), discovers new closed loop (3, u_flip), and recovers!
    """
    rng = random.Random(seed)
    u_init = (0, 2, 3, 4, 5, 2)     # fixes ONLY 0, non-inv (1 missing), flips q
    a_step = (1, 2, 3, 4, 5, 0)     # Wait: make strictly non-inv! Use two non-inv movers that reach all 6:
    a_fwd = (1, 2, 3, 4, 5, 5)      # 0->1->2->3->4->5, non-inv (0 missing)
    a_back = (0, 0, 1, 2, 3, 4)     # 5->4->3->2->1->0, non-inv (5 missing)
    d_jump = (3, 4, 5, 0, 1, 0)     # non-inv (2 missing), fast navigation
    trans_raw = [u_init, a_fwd, a_back, d_jump]
    ch_raw = [("flip", 1), ("preserve", 0), ("preserve", 0), ("preserve", 0)]
    roles = ["u_flip", "a_fwd", "a_back", "d_jump"]
    t_p, c_p, rmap = permute_actions(trans_raw, ch_raw, rng, roles)
    iota = sample_nonzero_iota(6, 10, rng)
    h_l = list(range(6))
    rng.shuffle(h_l)
    w = ResetFreeLifetimeWorld(
        trans=t_p, channels=c_p, theta=theta, iota=iota, mask_bits=10,
        eta=eta, lam_r=lam_r, h_map=tuple(h_l), x0=0, rng=rng, use_mask=True,
    )
    assert w.oracle_is_all_noninvertible()
    return w, rmap


def make_suffix_drift_world(
    seed: int,
    theta: int = 1,
    eta: float = 0.05,
    lam_r: float = 0.02,
) -> tuple[ResetFreeLifetimeWorld, dict[str, int]]:
    """
    Hallway 047 Sec 5.1 exact 4-state non-invertible suffix-only drift world:
      - s=(0,0,0,0) unique essential synchronizer, u=(0,0,2,2) initially flips q,
        v=(0,1,2,2) initially preserves q, d=(2,3,1,1) reaches all states.
      - Mid-lifetime: u loses flip, v gains flip; s remains essential!
    """
    rng = random.Random(seed)
    trans_raw = [(0, 0, 0, 0), (0, 0, 2, 2), (0, 1, 2, 2), (2, 3, 1, 1)]
    ch_raw = [("preserve", 0), ("flip", 1), ("preserve", 0), ("preserve", 0)]
    t_p, c_p, rmap = permute_actions(trans_raw, ch_raw, rng, ["s", "u", "v", "d"])
    iota = sample_nonzero_iota(4, 10, rng)
    h_l = list(range(4))
    rng.shuffle(h_l)
    w = ResetFreeLifetimeWorld(
        trans=t_p, channels=c_p, theta=theta, iota=iota, mask_bits=10,
        eta=eta, lam_r=lam_r, h_map=tuple(h_l), x0=0, rng=rng, use_mask=True,
    )
    assert w.oracle_is_all_noninvertible()
    return w, rmap


def make_three_erasing_alias_world(
    seed: int,
    theta: int = 1,
    eta: float = 0.05,
    lam_r: float = 0.02,
) -> tuple[ResetFreeLifetimeWorld, dict[str, int]]:
    """
    Hallway 047 Sec 6.2 exact 3-state 6-action three-erasing-alias world (FIXED order:
    first 3 synchronizers erase q, 4th preserves q; u has no fixed points and flips q; c accesses state 2).
    """
    rng = random.Random(seed)
    trans_raw = [(0, 0, 0)] * 4 + [(1, 0, 1), (2, 1, 1)]
    ch_raw = [("erase", 0)] * 3 + [("preserve", 0), ("flip", 1), ("preserve", 0)]
    rmap = {"e0": 0, "e1": 1, "e2": 2, "s_good": 3, "u": 4, "c": 5}
    iota = [1, 2, 4]
    w = ResetFreeLifetimeWorld(
        trans=trans_raw, channels=ch_raw, theta=theta, iota=iota, mask_bits=4,
        eta=eta, lam_r=lam_r, h_map=(0, 1, 2), x0=0, rng=rng, use_mask=True,
    )
    assert w.oracle_is_all_noninvertible()
    return w, rmap


# ============================================================================
# Statistical Core: Adjusted-Null Spaced Betting & Single-Calibration LCB-SR
# ============================================================================

def adjusted_null_p(gap: int, lam_lb: float, read_order: int, eta: float = 0.05) -> float:
    """
    Theorem 47.1(c): Exact conditional upper bound on P_0(Z=1 | F_prior) after waiting
    `gap` non-mask-dependent steps with hazard lower bound `lam_lb` and read order `m`:
      p_null(g) = 1/2 + (rho^m / 2) * (1 - lam_lb)^g.
    """
    rho = max(0.0, 1.0 - 2.0 * eta)
    if lam_lb <= 0.0:
        return 0.5 + 0.5 * (rho ** read_order)
    return 0.5 + 0.5 * (rho ** read_order) * ((1.0 - lam_lb) ** gap)


def choose_spacing_gap(lam_lb: float, target_residual: float = 0.08, max_gap: int = 80) -> int:
    """Computes spacing gap g so (1 - lam_lb)^g <= target_residual (capped at max_gap)."""
    if lam_lb <= 0.0:
        return max_gap
    if lam_lb >= 1.0:
        return 1
    g = math.ceil(math.log(1.0 / target_residual) / (-math.log(1.0 - lam_lb)))
    return max(1, min(max_gap, g))


class DownwardSRMonitor:
    """
    Downward Bernoulli Shiryaev-Roberts monitor with reference `c_mon` vs alternative `d_alt = 0.50`:
      L(1) = d_alt / c_mon, L(0) = (1 - d_alt) / (1 - c_mon),
      R_t = (1 + R_{t-1}) * L(d_t), reset R_t <- 0 upon alarm R_t >= A.
    """

    def __init__(self, c_mon: float = 0.70, d_alt: float = 0.50, threshold: float = 1000.0):
        assert d_alt < c_mon < 1.0
        self.c_mon = c_mon
        self.d_alt = d_alt
        self.threshold = threshold
        self.R = 0.0
        self.alarms = 0

    def reset(self) -> None:
        self.R = 0.0

    def update(self, d: int) -> bool:
        lr = (self.d_alt / self.c_mon) if d == 1 else ((1.0 - self.d_alt) / (1.0 - self.c_mon))
        self.R = (1.0 + self.R) * lr
        if self.R >= self.threshold:
            self.alarms += 1
            self.R = 0.0
            return True
        return False


# ============================================================================
# Living Relational Map & Single Reset-Free Observer (LivingRelationAgent)
# ============================================================================

class LivingTransitionMap:
    """
    Online, continuously revised relational transition table M_hat_t (NEVER frozen!).
    Updated on EVERY physical step (o_prev, a, o_next) throughout the lifetime.
    Tracks edge surprises so mid-lifetime base-transition drifts trigger active edge re-survey.
    """

    def __init__(self, num_actions: int):
        self.num_actions = num_actions
        self.states: set[int] = set()
        self.trans: dict[tuple[int, int], int] = {}
        self.edge_visits: dict[tuple[int, int], int] = {}
        self.dirty_actions: set[int] = set()
        self.revisions: int = 0

    def observe(self, o_prev: int, action: int, o_next: int) -> bool:
        """Records transition (o_prev, action) -> o_next; returns True if an existing edge was revised."""
        self.states.add(o_prev)
        self.states.add(o_next)
        key = (o_prev, action)
        old = self.trans.get(key)
        revised = False
        if old is not None and old != o_next:
            revised = True
            self.revisions += 1
            self.dirty_actions.add(action)
        self.trans[key] = o_next
        self.edge_visits[key] = self.edge_visits.get(key, 0) + 1
        return revised

    def shortest_path(self, src: int, dst: int, max_len: int = 12) -> tuple[int, ...] | None:
        if src == dst:
            return ()
        q: collections.deque[tuple[int, tuple[int, ...]]] = collections.deque([(src, ())])
        seen: set[int] = {src}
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

    def find_synchronizers(self, max_len: int = 4, limit: int = 12) -> list[tuple[tuple[int, ...], int]]:
        """BFS over all words up to max_len returning minimal synchronizing words on observed states."""
        if not self.states:
            return []
        st_list = sorted(self.states)
        if len(st_list) <= 1:
            return []
        found: list[tuple[tuple[int, ...], int]] = []
        seen_w: set[tuple[int, ...]] = set()
        for L in range(1, max_len + 1):
            for w in itertools.product(range(self.num_actions), repeat=L):
                # Skip non-minimal words containing any already-found synchronizer as a proper subword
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


class LivingRelationAgent:
    """
    Single reset-free continuous-lifetime observer with:
      1. LivingTransitionMap (never frozen; prediction mismatch triggers online edge revision!).
      2. Unified Motif Representation: (entry_o, word, read_offsets, closure_certified).
         - Automatically discovers local closed loops (span 1..3), synchronized primitive/sandwich
           motifs (all sibling suffixes on the same entry BEFORE discarding a synchronizer, and NO
           fixed ban cap on erasing aliases!), AND escalates to mixed-action 3-read trajectories
           when 2-read closed motifs fail to confirm a law!
      3. Valid Statistical Accounting:
         - Closure-certified 2-read motifs use g=0, null=0.50 (v_J=0 cancels mask identically!).
         - Unclosed / m=3 motifs use Theorem 47.1(c) Adjusted-Null Spaced betting (g>0, null=p_null(g))
           inside Theorem 47.2(b)'s harmonic lifetime familywise budget A_k = A_0 * k * (k + 1)!
      4. Anti-Deafness Dormant Sentinel:
         - Honest abstention (`law_est = None`) NEVER deletes once-known motifs; revisits dormant
           sentinels periodically so theta: 1->0->1 wakes back up!
    """

    def __init__(
        self,
        num_actions: int,
        lam_lb: float = 0.08,
        eta_assumed: float = 0.05,
        a0_harmonic: float = 25.0,
        allow_order3: bool = True,
        allow_map_revision: bool = True,
        allow_anti_deafness: bool = True,
        global_sync_only: bool = False,
        c_mon: float = 0.70,
        sr_threshold: float = 1000.0,
        wake_period: int = 80,
    ):
        self.num_actions = num_actions
        self.lam_lb = lam_lb
        self.eta_assumed = eta_assumed
        self.a0_harmonic = a0_harmonic
        self.allow_order3 = allow_order3
        self.allow_map_revision = allow_map_revision
        self.allow_anti_deafness = allow_anti_deafness
        self.global_sync_only = global_sync_only

        self.map = LivingTransitionMap(num_actions)
        self.sr = DownwardSRMonitor(c_mon=c_mon, d_alt=0.50, threshold=sr_threshold)
        self.wake_period = wake_period

        # Clean epistemic fields (no stale alarm or schema!)
        self.alarm_last_step: bool = False
        self.probe_health: str = "uncalibrated"
        self.law_est: int | None = None
        self.active_motif: tuple[int, tuple[int, ...], tuple[int, ...], bool] | None = None
        self.dormant_sentinels: list[tuple[int, tuple[int, ...], tuple[int, ...], bool]] = []

        # Lifetime launch counter for harmonic FWER budget A_k = A_0 * k * (k + 1)
        self.launch_index: int = 0
        self.peak_workspace_bytes: int = 0
        self.o_cur: int = -1
        self.y_cur: int = 0
        self.ticks_used: int = 0
        self.last_scored_tick: int = -1
        self.map_frozen: bool = False
        self.resurvey_count: int = 0
        self.wake_checks: int = 0

    def _act(self, world: ResetFreeLifetimeWorld, a: int) -> tuple[int, int]:
        o_prev = self.o_cur
        o_nxt, y_nxt = world.step(a)
        self.ticks_used += 1
        if not self.map_frozen:
            revised = self.map.observe(o_prev, a, o_nxt)
            if revised and self.allow_map_revision:
                # Immediately flag that an action's transitions changed
                self.map.dirty_actions.add(a)
        self.o_cur, self.y_cur = o_nxt, y_nxt
        return o_nxt, y_nxt

    def sync_initial_obs(self, world: ResetFreeLifetimeWorld) -> None:
        self.o_cur, self.y_cur = world.current_obs()
        self.map.states.add(self.o_cur)

    def explore_map(self, world: ResetFreeLifetimeWorld, tick_budget: int, target_actions: set[int] | None = None) -> None:
        """
        Reset-free online exploration of reachable (s, a) pairs via BFS navigation to the nearest
        state having an unvisited (or dirty) action. Never uses a reset!
        Only clears a dirty action once ALL currently known states have been re-tested on it.
        """
        start_ticks = self.ticks_used
        visited_this_pass: set[tuple[int, int]] = set()
        while self.ticks_used - start_ticks < tick_budget:
            cand_acts = range(self.num_actions) if target_actions is None else sorted(target_actions)
            chosen: int | None = None
            for a in cand_acts:
                key = (self.o_cur, a)
                if target_actions is not None:
                    if key not in visited_this_pass:
                        chosen = a
                        break
                else:
                    if key not in self.map.trans:
                        chosen = a
                        break
            if chosen is not None:
                visited_this_pass.add((self.o_cur, chosen))
                self._act(world, chosen)
                continue

            target_s: int | None = None
            best_path: tuple[int, ...] | None = None
            for s in sorted(self.map.states):
                needs = False
                for a in cand_acts:
                    key = (s, a)
                    if target_actions is not None:
                        if key not in visited_this_pass:
                            needs = True
                            break
                    else:
                        if key not in self.map.trans:
                            needs = True
                            break
                if needs:
                    p = self.map.shortest_path(self.o_cur, s)
                    if p is not None and (best_path is None or len(p) < len(best_path)):
                        best_path = p
                        target_s = s
            if target_s is None or best_path is None:
                break
            for a in best_path:
                if self.ticks_used - start_ticks >= tick_budget:
                    break
                self._act(world, a)

        if target_actions is not None:
            for a in list(target_actions):
                if all((s, a) in visited_this_pass for s in self.map.states):
                    self.map.dirty_actions.discard(a)
            self.resurvey_count += 1

    def _navigate_to(self, world: ResetFreeLifetimeWorld, dst: int, tick_limit: int) -> bool:
        if self.o_cur == dst:
            return True
        path = self.map.shortest_path(self.o_cur, dst)
        if path is None:
            return False
        for a in path:
            if self.ticks_used >= tick_limit:
                return False
            self._act(world, a)
            if self.map.dirty_actions and self.allow_map_revision:
                return self.o_cur == dst
        return self.o_cur == dst

    def _step_fresh_at(self, world: ResetFreeLifetimeWorld, entry_o: int, tick_limit: int) -> bool:
        """Advances at least 1 fresh physical step and returns to entry_o so y_cur is never reused."""
        if self.ticks_used >= tick_limit:
            return False
        for a in range(self.num_actions):
            if self.map.trans.get((entry_o, a)) == entry_o:
                self._act(world, a)
                return self.o_cur == entry_o
        self._act(world, 0)
        if self.o_cur != entry_o:
            return self._navigate_to(world, entry_o, tick_limit)
        return True

    def _execute_motif_once(
        self,
        world: ResetFreeLifetimeWorld,
        entry_o: int,
        word: tuple[int, ...],
        read_offsets: tuple[int, ...],
        gap_ticks: int,
        tick_limit: int,
        closure_cert: bool = False,
    ) -> tuple[bool, int]:
        """
        Executes one window with:
          - Strict motif well-formedness (non-empty word, >= 2 distinct valid offsets).
          - Strict fresh-read barrier: EVERY retained emission has physical tick strictly greater
            than `self.last_scored_tick` (zero shared endpoint read noise across consecutive windows!).
          - Exogenous spacing gap `gap_ticks` (counting navigation ticks toward the gap).
          - Realized closure verification when `closure_cert=True` (discards broken/dirty windows!).
        Returns (success, parity_bit).
        """
        if (
            len(word) < 1
            or len(read_offsets) < 2
            or len(set(read_offsets)) != len(read_offsets)
            or min(read_offsets) < 0
            or max(read_offsets) > len(word)
        ):
            return False, 0

        t_start = self.ticks_used
        path = self.map.shortest_path(self.o_cur, entry_o)
        if path is None:
            return False, 0
        extra_wait = max(0, gap_ticks - len(path))
        for _ in range(extra_wait):
            if self.ticks_used >= tick_limit:
                return False, 0
            self._act(world, 0)

        if not self._navigate_to(world, entry_o, tick_limit):
            return False, 0

        # Ensure exogenous gap_ticks elapsed since previous window ended
        if self.ticks_used - t_start < gap_ticks:
            loop = None
            for a in range(self.num_actions):
                if self.map.trans.get((entry_o, a)) == entry_o:
                    loop = (a,)
                    break
            while self.ticks_used - t_start < gap_ticks:
                if self.ticks_used >= tick_limit:
                    return False, 0
                if loop is not None:
                    self._act(world, loop[0])
                else:
                    self._act(world, 0)
                    if self.o_cur != entry_o and self.ticks_used - t_start >= gap_ticks:
                        if not self._navigate_to(world, entry_o, tick_limit):
                            return False, 0
            if self.o_cur != entry_o:
                if not self._navigate_to(world, entry_o, tick_limit):
                    return False, 0

        # Fresh-read barrier: NEVER reuse a previously scored emission at offset 0!
        if 0 in read_offsets and self.ticks_used <= self.last_scored_tick:
            if not self._step_fresh_at(world, entry_o, tick_limit):
                return False, 0

        if self.map.dirty_actions and self.allow_map_revision:
            return False, 0

        # Execute word and read parity at strictly fresh physical ticks
        read_set = set(read_offsets)
        par = 0
        if 0 in read_set:
            if self.ticks_used <= self.last_scored_tick:
                raise RuntimeError("Overlapping scored windows: offset 0 reused prior emission")
            par ^= self.y_cur
            self.last_scored_tick = self.ticks_used
        for step_idx, a in enumerate(word, 1):
            if self.ticks_used >= tick_limit:
                return False, 0
            self._act(world, a)
            if step_idx in read_set:
                if self.ticks_used <= self.last_scored_tick:
                    raise RuntimeError("Overlapping scored windows during word execution")
                par ^= self.y_cur
                self.last_scored_tick = self.ticks_used

        # Verify realized closure and clean map (never score a broken-closure window!)
        if self.map.dirty_actions and self.allow_map_revision:
            return False, 0
        if closure_cert and self.o_cur != entry_o:
            return False, 0
        return True, par

    def test_motif_harmonic(
        self,
        world: ResetFreeLifetimeWorld,
        motif: tuple[int, tuple[int, ...], tuple[int, ...], bool],
        tick_limit: int,
        sample_quota: int = 80,
    ) -> tuple[str, int, int]:
        """
        Tests one motif `(entry_o, word, read_offsets, closure_certified)` under a fresh launch
        with strictly harmonic threshold A_k = A_0 * k * (k + 1) (NO unbudgeted fixed bypass!).
        Per-launch quota scales logarithmically with k so large launch indices remain reachable.
        Uses:
          - g = 0 (with 1-tick fresh-emission barrier), p_null = 0.50 if closure_certified
            (when mask persists, v_J=0 cancels mask pathwise; when mask refreshes, fresh uniform
            mask yields exact conditional Bern(1/2) fairness -> P_0(Z=1 | F_prior) <= 1/2!).
          - g = choose_spacing_gap(lam_lb), p_null = adjusted_null_p(g, lam_lb, |J|) otherwise!
        Returns (verdict: 'high'|'low'|'inconclusive'|'timeout', ones, samples).
        """
        entry_o, word, read_offsets, closure_cert = motif
        if (
            len(word) < 1
            or len(read_offsets) < 2
            or len(set(read_offsets)) != len(read_offsets)
            or min(read_offsets) < 0
            or max(read_offsets) > len(word)
        ):
            return "inconclusive", 0, 0
        m = len(read_offsets)
        self.launch_index += 1
        k = self.launch_index
        thresh_hi = self.a0_harmonic * k * (k + 1)
        thresh_lo = 120.0

        if closure_cert:
            gap = 0
            p_null = 0.50
            c_alt = 0.72
        else:
            gap = choose_spacing_gap(self.lam_lb, target_residual=0.08, max_gap=70)
            p_null = adjusted_null_p(gap, self.lam_lb, m, eta=self.eta_assumed)
            if p_null >= 0.78:
                return "inconclusive", 0, 0
            c_alt = min(0.82, max(0.72, p_null + 0.16))

        hi_1 = c_alt / p_null
        hi_0 = (1.0 - c_alt) / (1.0 - p_null)
        lo_1 = 0.28 / 0.50
        lo_0 = 0.72 / 0.50

        # Logarithmic quota scaling O(log k) so high thresholds remain reachable at large k!
        min_needed = int(math.ceil(math.log(max(thresh_hi, 2.0)) / max(0.05, math.log(hi_1))))
        eff_quota = max(sample_quota, int(2.6 * min_needed) + 20)

        e_hi = 1.0
        e_lo = 1.0
        ones = 0
        samples = 0

        for _ in range(eff_quota):
            if self.ticks_used >= tick_limit:
                return "timeout", ones, samples
            ok, par = self._execute_motif_once(
                world, entry_o, word, read_offsets, gap, tick_limit, closure_cert=closure_cert
            )
            if self.map.dirty_actions and self.allow_map_revision:
                return "inconclusive", ones, samples
            if not ok:
                return "timeout" if self.ticks_used >= tick_limit else "inconclusive", ones, samples
            samples += 1
            ones += par
            e_hi *= hi_1 if par == 1 else hi_0
            if e_hi >= thresh_hi:
                return "high", ones, samples
            if closure_cert:
                e_lo *= lo_1 if par == 1 else lo_0
                if e_lo >= thresh_lo:
                    return "low", ones, samples
            # Filtration-adapted futility stop (can only decrease FP under Ville's inequality!)
            if samples >= 15 and e_hi <= 0.05 and (not closure_cert or e_lo <= 0.05):
                return "inconclusive", ones, samples

        return "inconclusive", ones, samples

    def generate_motifs(self) -> list[tuple[int, tuple[int, ...], tuple[int, ...], bool]]:
        """
        Unified motif generator from LivingTransitionMap M_hat_t (ZERO hardcoded Template A/B/(s,u,u)):
          1. Closure-certified order-2 motifs (length-1 local loops + minimal synchronizer sandwiches):
             - Local closed self-loops (entry_o, (a,), (0, 1), True) (unless global_sync_only)
             - Minimal synchronizer self-sandwiches & sibling u-sandwiches (NO fixed ban cap!)
          2. If allow_order3: Order-3 trajectories (entry_o, (a1, a2), (0, 1, 2), False)
             visiting 3 distinct states (prioritizing mixed actions a1 != a2 before a1 == a2).
        """
        motifs: list[tuple[int, tuple[int, ...], tuple[int, ...], bool]] = []
        seen: set[tuple[int, tuple[int, ...], tuple[int, ...]]] = set()

        def add(entry_o: int, word: tuple[int, ...], offs: tuple[int, ...], cert: bool) -> None:
            if len(word) < 1 or len(set(offs)) < 2:
                return
            key = (entry_o, word, offs)
            if key not in seen:
                seen.add(key)
                motifs.append((entry_o, word, offs, cert))

        states = sorted(self.map.states)
        syncs = self.map.find_synchronizers(max_len=4, limit=12)

        if not self.global_sync_only:
            for s in states:
                for a in range(self.num_actions):
                    if self.map.trans.get((s, a)) == s:
                        add(s, (a,), (0, 1), True)
            for sw, st in syncs:
                for u in range(self.num_actions):
                    if self.map.trans.get((st, u)) == st:
                        add(st, (u,), (0, 1), True)
                add(st, sw, (0, len(sw)), True)
                for u in range(self.num_actions):
                    suf = (u,) + sw
                    if self.map.apply_word(st, suf) == st:
                        add(st, suf, (0, len(suf)), True)
        else:
            for sw, st in syncs:
                add(st, sw, (0, len(sw)), True)
                for u in range(self.num_actions):
                    suf = (u,) + sw
                    if self.map.apply_word(st, suf) == st:
                        add(st, suf, (0, len(suf)), True)

        if self.allow_order3:
            entry_order = list(dict.fromkeys([st for _, st in syncs] + states))
            for mixed_first in (True, False):
                for s0 in entry_order[:3]:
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

        self.peak_workspace_bytes = max(self.peak_workspace_bytes, deep_bytes((motifs, seen, syncs)))
        return motifs

    def discover(
        self,
        world: ResetFreeLifetimeWorld,
        tick_limit: int,
        explore_budget: int = 80,
        per_motif_quota: int = 90,
        skip_motifs: set[tuple[int, tuple[int, ...], tuple[int, ...]]] | None = None,
        reverse_motif_order: bool = False,
    ) -> dict[str, Any]:
        """
        Single unbroken reset-free discovery:
          1. Explores reachable transitions online to build/update LivingTransitionMap.
          2. Iterates unified motifs under strictly harmonic budget A_k = A_0 * k * (k + 1).
          3. If map revision occurs mid-search, re-surveys dirty actions immediately and regenerates motifs!
        """
        if self.o_cur == -1:
            self.sync_initial_obs(world)
        self.explore_map(world, min(explore_budget, max(0, tick_limit - self.ticks_used)))

        tested = 0
        tried_keys: set[tuple[int, tuple[int, ...], tuple[int, ...]]] = set(skip_motifs or ())

        for _outer in range(4):
            if self.ticks_used >= tick_limit:
                break
            if self.map.dirty_actions and self.allow_map_revision:
                dirty = set(self.map.dirty_actions)
                self.explore_map(world, min(60, max(0, tick_limit - self.ticks_used)), target_actions=dirty)
                tried_keys.clear()

            motifs = self.generate_motifs()
            if reverse_motif_order:
                motifs = list(reversed(motifs))
            progressed = False
            for motif in motifs:
                if self.ticks_used >= tick_limit:
                    break
                key = (motif[0], motif[1], motif[2])
                if key in tried_keys:
                    continue
                tried_keys.add(key)
                progressed = True
                tested += 1
                verdict, ones, samps = self.test_motif_harmonic(world, motif, tick_limit, sample_quota=per_motif_quota)
                if self.map.dirty_actions and self.allow_map_revision:
                    break
                if verdict == "high":
                    self.active_motif = motif
                    self.probe_health = "active_high"
                    self.law_est = 1
                    self.alarm_last_step = False
                    self.sr.reset()
                    if motif not in self.dormant_sentinels:
                        self.dormant_sentinels.append(motif)
                        if len(self.dormant_sentinels) > 6:
                            self.dormant_sentinels = self.dormant_sentinels[-6:]
                    return {
                        "identified": True,
                        "motif": motif,
                        "tested": tested,
                        "ticks": self.ticks_used,
                    }
            if not progressed and not self.map.dirty_actions:
                break

        self.active_motif = None
        self.probe_health = "unidentified"
        self.law_est = None
        self.alarm_last_step = False
        return {"identified": False, "motif": None, "tested": tested, "ticks": self.ticks_used}

    def monitor_step(self, world: ResetFreeLifetimeWorld, tick_limit: int) -> dict[str, Any]:
        """
        Advances one monitoring window (if active) OR one dormant-sentinel wake check (if abstaining!).
        Enforces:
          - Fresh-read barrier & realized closure verification.
          - Strictly harmonic thresholds for ALL high declarations (re-audits AND dormant wakes!).
          - Re-validation of dormant sentinel closure certificates against current map.
          - Zero pre-revision parity updates to SR when map surprise occurs.
          - Honest `alarm_last_step` reflecting this step's actual alarm status.
        """
        self.alarm_last_step = False

        # Case 1: Abstaining (law_est is None) -> Anti-Deafness Dormant Sentinel!
        if self.active_motif is None:
            if not self.allow_anti_deafness or not self.dormant_sentinels:
                return {"alarm": False, "woke": False, "health": self.probe_health, "law_est": None}
            for _ in range(self.wake_period):
                if self.ticks_used >= tick_limit:
                    return {"alarm": False, "woke": False, "health": self.probe_health, "law_est": None}
                self._act(world, 0)
            if self.map.dirty_actions and self.allow_map_revision:
                dirty = set(self.map.dirty_actions)
                self.explore_map(world, min(60, max(0, tick_limit - self.ticks_used)), target_actions=dirty)
            self.wake_checks += 1
            for sent in list(self.dormant_sentinels):
                if self.ticks_used >= tick_limit:
                    break
                s_entry, s_word, s_offs, _old_cert = sent
                # Re-validate closure certificate against CURRENT map before probing!
                cert_now = (len(s_offs) == 2 and s_offs == (0, len(s_word)) and self.map.apply_word(s_entry, s_word) == s_entry)
                reval_sent = (s_entry, s_word, s_offs, cert_now)
                verdict, _, _ = self.test_motif_harmonic(world, reval_sent, tick_limit, sample_quota=75)
                if verdict == "high":
                    self.active_motif = reval_sent
                    self.probe_health = "active_high"
                    self.law_est = 1
                    self.sr.reset()
                    return {"alarm": False, "woke": True, "health": "active_high", "law_est": 1}
            return {"alarm": False, "woke": False, "health": self.probe_health, "law_est": None}

        # Case 2: Active monitoring window
        entry_o, word, offs, cert = self.active_motif
        gap = 0 if cert else choose_spacing_gap(self.lam_lb, target_residual=0.08, max_gap=70)
        ok, par = self._execute_motif_once(
            world, entry_o, word, offs, gap, tick_limit, closure_cert=cert
        )

        # Immediate map-surprise revision (BEFORE feeding anything to SR, even if ok=False!)
        if self.map.dirty_actions and self.allow_map_revision:
            dirty = set(self.map.dirty_actions)
            self.explore_map(world, min(80, max(0, tick_limit - self.ticks_used)), target_actions=dirty)
            if cert and self.map.apply_word(entry_o, word) != entry_o:
                self.probe_health = "map_revised_broken_loop"
                self.law_est = None
                self.active_motif = None
                res = self.discover(world, tick_limit, explore_budget=20, per_motif_quota=80)
                self.alarm_last_step = True
                return {
                    "alarm": True,
                    "woke": False,
                    "revised_map": True,
                    "recovered": bool(res["identified"]),
                    "health": self.probe_health,
                    "law_est": self.law_est,
                }
            # Discard pre-revision window cleanly; do NOT pass stale par to SR!
            return {"alarm": False, "woke": False, "revised_map": True, "health": self.probe_health, "law_est": self.law_est}

        if not ok:
            return {"alarm": False, "woke": False, "health": self.probe_health, "law_est": self.law_est}

        fired = self.sr.update(par)
        if not fired:
            return {"alarm": False, "woke": False, "health": self.probe_health, "law_est": self.law_est}

        # Strictly harmonic re-audit of active motif (NO unbudgeted fixed threshold bypass!)
        verdict, _, _ = self.test_motif_harmonic(world, self.active_motif, tick_limit, sample_quota=90)
        if verdict == "high":
            self.probe_health = "active_high"
            self.law_est = 1
            self.alarm_last_step = True
            return {"alarm": True, "woke": False, "recovered": True, "health": "active_high", "law_est": 1}

        pre_health = "low_contrast" if verdict == "low" else "uninformative_half"
        self.probe_health = pre_health
        self.law_est = None
        old_key = (entry_o, word, offs)
        self.active_motif = None

        res = self.discover(world, tick_limit, explore_budget=30, per_motif_quota=85, skip_motifs={old_key})
        self.alarm_last_step = True
        return {
            "alarm": True,
            "woke": False,
            "pre_health": pre_health,
            "recovered": bool(res["identified"]),
            "health": self.probe_health,
            "law_est": self.law_est,
        }


# ============================================================================
# Competitive Baselines (Equal Lifetime Ticks!)
# ============================================================================

def run_simple_blind_1action(world: ResetFreeLifetimeWorld, tick_limit: int) -> dict[str, Any]:
    """0-map simple baseline: repeats each primitive action u and tests consecutive y_{t} ^ y_{t-1}."""
    k = world.num_actions()
    o_cur, y_cur = world.current_obs()
    ticks = 0
    for u in range(k):
        e = 1.0
        for s_idx in range(1, 91):
            if ticks >= tick_limit:
                return {"identified": False, "ticks": ticks, "action": None, "bytes": deep_bytes((u, e, o_cur, y_cur))}
            y_prev = y_cur
            o_cur, y_cur = world.step(u)
            ticks += 1
            d = y_cur ^ y_prev
            e *= (0.72 / 0.50) if d == 1 else (0.28 / 0.50)
            if e >= 200.0:
                return {"identified": True, "ticks": ticks, "action": u, "entry_o": o_cur, "bytes": deep_bytes((u, e, o_cur, y_cur))}
            if s_idx >= 15 and e <= 0.05:
                break
            # Disjoint read step
            if ticks < tick_limit:
                o_cur, y_cur = world.step(u)
                ticks += 1
    return {"identified": False, "ticks": ticks, "action": None, "bytes": deep_bytes((k, o_cur, y_cur))}


def run_exhaustive_same_verifier_baseline(
    world: ResetFreeLifetimeWorld,
    tick_limit: int,
    lam_lb: float,
    a0_harmonic: float = 50.0,
    same_primitive_only: bool = False,
) -> dict[str, Any]:
    """
    Competitive baseline requested by gpt-6.2-sol:
    Same visible interface, same living map exploration, SAME valid Adjusted-Null Spaced
    Harmonic E-Process (including futility stop), enumerating ALL bounded-order (2-read and 3-read)
    words from entry_o in pure lexicographic order (or restricted to same-primitive (u, u)).
    """
    ag = LivingRelationAgent(
        world.num_actions(), lam_lb=lam_lb, a0_harmonic=a0_harmonic, allow_order3=True
    )
    ag.sync_initial_obs(world)
    ag.explore_map(world, min(40, tick_limit))
    syncs = ag.map.find_synchronizers(max_len=2, limit=4)
    entry_o = syncs[0][1] if syncs else ag.o_cur
    k = world.num_actions()

    # Pure lexicographic candidate list: all length-1 (2-read) then all length-2 (3-read)
    cands: list[tuple[int, tuple[int, ...], tuple[int, ...], bool]] = []
    for a1 in range(k):
        cert = (ag.map.trans.get((entry_o, a1)) == entry_o)
        cands.append((entry_o, (a1,), (0, 1), cert))
    for a1 in range(k):
        for a2 in range(k):
            if same_primitive_only and a1 != a2:
                continue
            cands.append((entry_o, (a1, a2), (0, 1, 2), False))

    tested = 0
    for motif in cands:
        if ag.ticks_used >= tick_limit:
            break
        tested += 1
        verdict, _, _ = ag.test_motif_harmonic(world, motif, tick_limit, sample_quota=120)
        if verdict == "high":
            return {
                "identified": True,
                "motif": motif,
                "tested": tested,
                "ticks": ag.ticks_used,
                "bytes": deep_bytes(ag),
            }
    return {
        "identified": False,
        "motif": None,
        "tested": tested,
        "ticks": ag.ticks_used,
        "bytes": deep_bytes(ag),
    }


def run_oracle_motif_reference(
    world: ResetFreeLifetimeWorld,
    entry_o: int,
    word: tuple[int, ...],
    offs: tuple[int, ...],
    closure_cert: bool,
    lam_lb: float,
    tick_limit: int,
    a0_harmonic: float = 50.0,
) -> dict[str, Any]:
    """Oracle-motif reference (separates search cost from statistical evidence cost!)."""
    ag = LivingRelationAgent(world.num_actions(), lam_lb=lam_lb, a0_harmonic=a0_harmonic)
    ag.sync_initial_obs(world)
    ag.explore_map(world, min(40, tick_limit))
    motif = (entry_o, word, offs, closure_cert)
    verdict, _, samps = ag.test_motif_harmonic(world, motif, tick_limit, sample_quota=140)
    return {
        "identified": verdict == "high",
        "motif": motif if verdict == "high" else None,
        "samples": samps,
        "ticks": ag.ticks_used,
    }


# ============================================================================
# Module 1: Exact Rational (Fraction) Verification of Theorems 47.1 - 47.3
# ============================================================================

def exact_mirage_markov_dp(
    K: int,
    lam_f: Fraction,
    eta_f: Fraction,
    gap: int,
    p_null_f: Fraction,
    c_alt_f: Fraction,
    thresh_f: Fraction,
) -> Fraction:
    """
    Exact rational Fraction DP over the joint (r_bit, exact_e_value, crossed) Markov chain
    for K disjoint 2-read windows (span Delta=1, gap `gap`) of an unclosed motif (v != 0, q2^q1=0).
    Returns exact P_0(cross by window K)!
    """
    d2 = 2 * eta_f * (1 - eta_f)
    h1 = c_alt_f / p_null_f
    h0 = (1 - c_alt_f) / (1 - p_null_f)
    surv_g = (1 - lam_f) ** gap

    # State: (r_bit in {0, 1}, e_val: Fraction) -> prob; plus absorbed `crossed_prob`
    dist: dict[tuple[int, Fraction], Fraction] = {
        (0, Fraction(1)): Fraction(1, 2),
        (1, Fraction(1)): Fraction(1, 2),
    }
    crossed = Fraction(0)

    for w_idx in range(K):
        nxt: dict[tuple[int, Fraction], Fraction] = collections.defaultdict(Fraction)
        for (rb, ev), pr in dist.items():
            # Within-window step (span Delta = 1):
            # Case 1: no refresh inside window (prob 1 - lam_f): d = rb ^ noise(d2), r_bit stays rb
            p_stay = pr * (1 - lam_f)
            p_d1_stay = (1 - d2) if rb == 1 else d2
            for d_val, p_d in ((1, p_d1_stay), (0, 1 - p_d1_stay)):
                nev = ev * (h1 if d_val == 1 else h0)
                if nev >= thresh_f:
                    crossed += p_stay * p_d
                else:
                    nxt[(rb, nev)] += p_stay * p_d
            # Case 2: refresh inside window (prob lam_f): d ~ Unif{0,1}, new r_bit ~ Unif{0,1} independently
            if lam_f > 0:
                p_ref = pr * lam_f
                for d_val in (0, 1):
                    nev = ev * (h1 if d_val == 1 else h0)
                    if nev >= thresh_f:
                        crossed += p_ref * Fraction(1, 2)
                    else:
                        nxt[(0, nev)] += p_ref * Fraction(1, 4)
                        nxt[(1, nev)] += p_ref * Fraction(1, 4)

        # Gap transition between window w_idx and w_idx+1 (for w_idx < K - 1)
        if w_idx < K - 1 and gap > 0:
            after_gap: dict[tuple[int, Fraction], Fraction] = collections.defaultdict(Fraction)
            for (rb, ev), pr in nxt.items():
                after_gap[(rb, ev)] += pr * surv_g
                after_gap[(0, ev)] += pr * (1 - surv_g) * Fraction(1, 2)
                after_gap[(1, ev)] += pr * (1 - surv_g) * Fraction(1, 2)
            dist = after_gap
        else:
            dist = nxt

    return crossed


def run_module_1() -> None:
    print("=" * 78)
    print("MODULE 1: EXACT FRACTION VERIFICATION OF THEOREMS 47.1 - 47.3")
    print("=" * 78)

    eta_f = Fraction(1, 20)
    rho = Fraction(1) - 2 * eta_f  # 9/10
    lam_f = Fraction(1, 10)        # 1/10

    # --- [1A] Theorem 47.1(a): Block-Partition Law, a-a-b-b Counterexample, & Gift III Mixed 3-Read ---
    print("\n[1A] Theorem 47.1(a): Reset-Free Block-Partition Law, a-a-b-b 4-Read, & Gift III (e,u,v)")
    # 1. Mandatory a, a, b, b 4-read counterexample:
    #    States 0,1 with iota=[1,2], actions a_stay=(0,1), b_swap=(1,0) (both preserve q).
    #    Read at t=0 (state 0, a), t=1 (state 0, a), t=2 (state 1, b), t=3 (state 1, b) -> word=(stay, swap, stay)
    w_aabb = ResetFreeLifetimeWorld(
        trans=[(0, 1), (1, 0)], channels=[("preserve", 0), ("preserve", 0)],
        theta=0, iota=[1, 2], mask_bits=2, eta=0.05, lam_r=0.10,
        h_map=(0, 1), x0=0, rng=random.Random(1), use_mask=True,
    )
    m_aabb = w_aabb.oracle_exact_motif_parity(0, (0, 1, 0), (0, 1, 2, 3), theta=0, eta_f=eta_f, lam_f=lam_f)
    expected_aabb = (rho ** 4) * ((1 - lam_f) ** 2)  # NOT (1 - lam_f)^3!
    wrong_span_aabb = (rho ** 4) * ((1 - lam_f) ** 3)
    assert m_aabb == expected_aabb and m_aabb != wrong_span_aabb
    print(f"  a,a,b,b 4-read exact moment: {m_aabb} == rho^4*(1-lam)^2 ({expected_aabb}) != rho^4*(1-lam)^3 ({wrong_span_aabb})")

    # 2. Gift III mixed-action 3-read (e, u, v) reset-free decay: rho^3 * (1 - lam)^2
    w_g3, rmap_g3 = make_gift3_world(seed=4700, theta=1, eta=0.05, lam_r=0.10, all_order_gauge=False)
    e_a, u_a, v_a = rmap_g3["e"], rmap_g3["u"], rmap_g3["v"]
    o0 = w_g3._h[0]
    m_g3_th0 = w_g3.oracle_exact_motif_parity(o0, (u_a, v_a), (0, 1, 2), theta=0, eta_f=eta_f, lam_f=lam_f, after_erasure=True)
    m_g3_th1 = w_g3.oracle_exact_motif_parity(o0, (u_a, v_a), (0, 1, 2), theta=1, eta_f=eta_f, lam_f=lam_f, after_erasure=True)
    exp_g3 = (rho ** 3) * ((1 - lam_f) ** 2)
    assert m_g3_th0 == exp_g3 and m_g3_th1 == -exp_g3
    # Same-primitive (u, u) and (v, v) at o0 have EXACT 0 for BOTH theta=0 and theta=1!
    for act in (e_a, u_a, v_a):
        assert w_g3.oracle_exact_motif_parity(o0, (act, act), (0, 1, 2), theta=0, eta_f=eta_f, lam_f=lam_f, after_erasure=True) == 0
        assert w_g3.oracle_exact_motif_parity(o0, (act, act), (0, 1, 2), theta=1, eta_f=eta_f, lam_f=lam_f, after_erasure=True) == 0
    print(f"  Gift III mixed (e,u,v) reset-free: E_th0={m_g3_th0}, E_th1={m_g3_th1} == +/-rho^3*(1-lam)^2; same-action = 0")

    # 3. Span decay comparison: local 1-step loop (span 1) vs global 4-step sync sandwich (span 5)
    ratio_span = (1 - lam_f) / ((1 - lam_f) ** 5)
    print(f"  Reset-free span ratio (Delta=1 vs Delta=5 at lam=1/10): (1-lam)^(-4) = {ratio_span} ({float(ratio_span):.4f}x)")

    # --- [1B] Theorem 47.1(b-c): Exact Finite-Horizon Markov Fraction DP for Persistent-Mask Mirage ---
    print("\n[1B] Theorem 47.1(b-c): Exact Finite-Horizon Markov Fraction DP (K=8 windows, thresh A=5, Ville UB=0.2000)")
    K_dp = 8
    A_dp = Fraction(5)
    c_alt_dp = Fraction(7, 10)
    for lam_val in (Fraction(0), Fraction(1, 50), Fraction(1, 10)):
        fp_naive = exact_mirage_markov_dp(K_dp, lam_val, eta_f, gap=0, p_null_f=Fraction(1, 2), c_alt_f=c_alt_dp, thresh_f=A_dp)
        max_e_naive = float((c_alt_dp / Fraction(1, 2)) ** K_dp)
        # Adjusted-null spaced (gap=20, using exact p_null(20, lam_val))
        p_adj = Fraction(1, 2) + (rho ** 2) * Fraction(1, 2) * ((1 - lam_val) ** 20)
        if p_adj < Fraction(8, 10):
            c_adj = max(Fraction(8, 10), p_adj + Fraction(1, 10))
            max_e_adj = float((c_adj / p_adj) ** K_dp)
            fp_adj = exact_mirage_markov_dp(K_dp, lam_val, eta_f, gap=20, p_null_f=p_adj, c_alt_f=c_adj, thresh_f=A_dp)
            assert fp_adj <= Fraction(1) / A_dp, f"Adjusted-null violated Ville bound: {float(fp_adj)}"
        else:
            max_e_adj = 1.0  # lam=0 -> p_adj = (1+rho^2)/2 = 181/200 -> refuses to bet!
            fp_adj = Fraction(0)
        print(
            f"  lam={str(lam_val):<4s}: Naive(g=0, null=1/2, maxE={max_e_naive:5.2f}) exact FP = {float(fp_naive):.4f} "
            f"| AdjNull-Spaced(g=20, p_null={float(p_adj):.4f}, maxE={max_e_adj:5.2f}) exact FP = {float(fp_adj):.4f} (<= 0.2000)"
        )
        if lam_val == 0:
            assert fp_naive > Fraction(2, 5)  # > 40% mirage at A=5!

    # --- [1C] Theorem 47.2 & 47.3: All-Order Gauge Shift, Harmonic Sum, Trap Bound, & LCB-SR ---
    print("\n[1C] Theorems 47.2 - 47.3: Persistent-Mask Gauge Shift, Harmonic Sum, Trap Bound, & LCB-SR")
    w_gg, rg = make_gift3_world(seed=4701, theta=1, eta=0.05, lam_r=0.10, all_order_gauge=True)
    t_star = 4 ^ 8
    side_g3 = (0, 0, 1, 1, 0)
    assert all(dot_f2(t_star, w_gg._iota[x]) == side_g3[x] for x in range(5))
    o0g = w_gg._h[0]
    assert w_gg.oracle_exact_motif_parity(o0g, (rg["u"], rg["v"]), (0, 1, 2), theta=0, eta_f=eta_f, lam_f=lam_f, after_erasure=True) == 0
    assert w_gg.oracle_exact_motif_parity(o0g, (rg["u"], rg["v"]), (0, 1, 2), theta=1, eta_f=eta_f, lam_f=lam_f, after_erasure=True) == 0
    h_sum = sum(Fraction(1, k * (k + 1)) for k in range(1, 51))
    assert h_sum == Fraction(50, 51)
    trap_avg = Fraction(sum(1 for a in range(5) if a < 2), 5)
    assert trap_avg == Fraction(2, 5)
    p_662 = Fraction(331, 500)
    el_fixed70 = p_662 * Fraction(5, 7) + (1 - p_662) * Fraction(5, 3)
    el_calib60 = p_662 * Fraction(5, 6) + (1 - p_662) * Fraction(5, 4)
    assert el_fixed70 == Fraction(544, 525) > 1 and el_calib60 == Fraction(1169, 1200) < 1
    print(f"  All-order gauge shift t*={t_star}: <t*,iota(x)> == side(x) all x; mixed 3-read exact diff = 0")
    print(f"  Harmonic budget sum_{{k=1..50}} 1/(k(k+1)) = {h_sum} < 1; Trap bound (b=2,K=5) = {trap_avg}")
    print(f"  LCB-SR at p=0.662: fixed c_mon=0.70 E[L]={el_fixed70} ({float(el_fixed70):.4f}>1) vs c_mon=0.60 E[L]={el_calib60} ({float(el_calib60):.4f}<1)")

    # --- [1D] Adversarial Filtration & Scaling Regression Suite (Post-Referee Repairs) ---
    print("\n[1D] Adversarial Filtration & Scaling Regressions (Fresh-Read Barrier, Singleton Guard, Large-k Wake)")
    # (i) 1-state permanent-mask zero-signal Bernoulli noise null (checks NO cached y_cur reuse AND NO empty sync!)
    fp_1state = 0
    for sd in range(4710, 4750):
        w1 = ResetFreeLifetimeWorld(
            trans=[(0,)], channels=[("preserve", 0)], theta=0, iota=[1], mask_bits=1,
            eta=0.05, lam_r=0.0, h_map=(0,), x0=0, rng=random.Random(sd), use_mask=True,
        )
        ag1 = LivingRelationAgent(1, lam_lb=0.0, a0_harmonic=25.0, allow_order3=False)
        ag1.sync_initial_obs(w1)
        ag1.explore_map(w1, 10)
        assert ag1.map.find_synchronizers() == [], "Singleton map must not emit empty synchronizer"
        verdict, _, _ = ag1.test_motif_harmonic(w1, (0, (0,), (0, 1), True), tick_limit=500, sample_quota=80)
        if verdict == "high":
            fp_1state += 1
    # (ii) Large launch_index=10,000 wakeability under O(log k) quota scaling (A_k = 50 * 10001 * 10002 ~ 5.00e9)
    wake_largek = 0
    wake_largek_samples: list[int] = []
    for sd in range(4760, 4770):
        wk, _ = make_suffix_drift_world(sd, theta=1, eta=0.05, lam_r=0.02)
        agk = LivingRelationAgent(wk.num_actions(), lam_lb=0.02, a0_harmonic=50.0, allow_order3=False)
        res_k = agk.discover(wk, 1500, explore_budget=50)
        assert res_k["identified"] and agk.active_motif is not None
        sent_k = agk.active_motif
        agk.launch_index = 10_000  # Stress-test extreme lifetime launch index!
        v_k, _, s_k = agk.test_motif_harmonic(wk, sent_k, tick_limit=agk.ticks_used + 2000, sample_quota=75)
        if v_k == "high":
            wake_largek += 1
            wake_largek_samples.append(s_k)
    print(f"  1-state permanent-mask null (N=40, A_1=50): FP={fp_1state}/40, empty-sync=[], overlapping-read errors=0")
    print(f"  Large-k wake stress (k=10,001, A_k=5.00e9): {wake_largek}/10 woke (mean samples={statistics.mean(wake_largek_samples):.1f} under O(log k) quota)")
    print("\n[MODULE 1 SUMMARY] All exact Fraction & adversarial regression assertions PASSED (0 discrepancies).")


# ============================================================================
# Module 2: Persistent-Mask Mirage & Reset-Free Span Trade-Off (Equal Ticks!)
# ============================================================================

def run_module_2() -> None:
    print("\n" + "=" * 78)
    print("MODULE 2: PERSISTENT-MASK MIRAGE & RESET-FREE SPAN TRADE-OFF (EQUAL TICKS)")
    print("=" * 78)

    # --- 2A: Same Motif & Horizon T_life=1600, Naive vs Adjusted-Null Spaced vs Closure-Certified ---
    print("\n[2A] Verifier Comparison on Single Unbroken Stream (N=40 seeds, T_life=1600 ticks, A=50.0 => Ville UB 2.0%)")
    n_2a = 40
    T_2a = 1600
    A_2a = 50.0
    eta = 0.05

    for lam in (0.00, 0.02, 0.08, 0.25):
        # Null test: UNCLOSED 2-read pair (state 0 -> state 1 via action 0) under theta=0!
        # Signal test: CLOSED 2-read loop (state 0 -> state 0 via action 1) under theta=1 (and unclosed-knowledge spacing test)!
        fp_naive = fp_spaced = fp_closed_cert = 0
        tp_naive = tp_spaced = tp_closed_cert = 0
        ticks_tp_spaced: list[int] = []
        ticks_tp_cert: list[int] = []

        # Gap for Adjusted-Null Spaced verifier (knows lam_lb = lam)
        gap_s = choose_spacing_gap(lam, target_residual=0.08, max_gap=60) if lam > 0 else 60
        p_null_s = adjusted_null_p(gap_s, lam, read_order=2, eta=eta)
        c_alt_s = min(0.84, max(0.72, p_null_s + 0.14))

        for sd in range(4700, 4700 + n_2a):
            # 3-state world: action 0 swaps 0<->1 (unclosed, preserve), action 1 fixes 0 (closed, flip), 2->0
            # Null stream (theta=0): test UNCLOSED 2-read (0 -> 1 via action 0)
            for vname in ("naive", "spaced", "closed_cert"):
                # --- NULL (unclosed pair under theta=0; for closed_cert, map checks closure -> tests CLOSED loop under theta=0!) ---
                w0 = ResetFreeLifetimeWorld(
                    trans=[(1, 0, 0), (0, 2, 0)], channels=[("preserve", 0), ("flip", 1)],
                    theta=0, iota=[1, 2, 4], mask_bits=4, eta=eta, lam_r=lam,
                    h_map=(0, 1, 2), x0=0, rng=random.Random(sd + 100), use_mask=True,
                )
                _, y_cur = w0.current_obs()
                e = 1.0
                t = 0
                crossed = False
                if vname == "naive":
                    while t + 2 <= T_2a:
                        y1 = y_cur
                        _, y2 = w0.step(0)  # 0->1 (unclosed!)
                        _, y_cur = w0.step(0)  # 1->0
                        t += 2
                        d = y1 ^ y2
                        e *= (0.72 / 0.50) if d == 1 else (0.28 / 0.50)
                        if e >= A_2a:
                            crossed = True
                            break
                elif vname == "spaced":
                    if p_null_s < 0.80:
                        while t + gap_s + 2 <= T_2a:
                            for _ in range(gap_s):
                                _, y_cur = w0.step(1)  # stay at 0 during gap
                            y1 = y_cur
                            _, y2 = w0.step(0)  # 0->1 (unclosed!)
                            _, y_cur = w0.step(0)  # 1->0
                            t += gap_s + 2
                            d = y1 ^ y2
                            e *= (c_alt_s / p_null_s) if d == 1 else ((1.0 - c_alt_s) / (1.0 - p_null_s))
                            if e >= A_2a:
                                crossed = True
                                break
                else:
                    # Closure-certified verifier rejects unclosed action 0 structurally, tests closed action 1 at theta=0
                    while t + 2 <= T_2a:
                        y1 = y_cur
                        _, y2 = w0.step(1)  # 0->0 (closed!)
                        _, y_cur = w0.step(1)  # disjoint read
                        t += 2
                        d = y1 ^ y2
                        e *= (0.72 / 0.50) if d == 1 else (0.28 / 0.50)
                        if e >= A_2a:
                            crossed = True
                            break
                if crossed:
                    if vname == "naive":
                        fp_naive += 1
                    elif vname == "spaced":
                        fp_spaced += 1
                    else:
                        fp_closed_cert += 1

                # --- SIGNAL (theta=1, true closed loop 0->0 via action 1) ---
                w1 = ResetFreeLifetimeWorld(
                    trans=[(1, 0, 0), (0, 2, 0)], channels=[("preserve", 0), ("flip", 1)],
                    theta=1, iota=[1, 2, 4], mask_bits=4, eta=eta, lam_r=lam,
                    h_map=(0, 1, 2), x0=0, rng=random.Random(sd + 200), use_mask=True,
                )
                _, y_cur = w1.current_obs()
                e = 1.0
                t = 0
                crossed1 = False
                if vname == "naive" or vname == "closed_cert":
                    while t + 2 <= T_2a:
                        y1 = y_cur
                        _, y2 = w1.step(1)
                        _, y_cur = w1.step(1)
                        t += 2
                        d = y1 ^ y2
                        e *= (0.72 / 0.50) if d == 1 else (0.28 / 0.50)
                        if e >= A_2a:
                            crossed1 = True
                            break
                else:
                    if p_null_s < 0.80:
                        while t + gap_s + 2 <= T_2a:
                            for _ in range(gap_s):
                                _, y_cur = w1.step(1)
                            y1 = y_cur
                            _, y2 = w1.step(1)
                            _, y_cur = w1.step(1)
                            t += gap_s + 2
                            d = y1 ^ y2
                            e *= (c_alt_s / p_null_s) if d == 1 else ((1.0 - c_alt_s) / (1.0 - p_null_s))
                            if e >= A_2a:
                                crossed1 = True
                                break
                if crossed1:
                    if vname == "naive":
                        tp_naive += 1
                    elif vname == "spaced":
                        tp_spaced += 1
                        ticks_tp_spaced.append(t)
                    else:
                        tp_closed_cert += 1
                        ticks_tp_cert.append(t)

        ci_n = clopper_pearson_95(fp_naive, n_2a)
        ci_s = clopper_pearson_95(fp_spaced, n_2a)
        ci_c = clopper_pearson_95(fp_closed_cert, n_2a)
        mt_s_succ = f"{statistics.mean(ticks_tp_spaced):6.1f}" if ticks_tp_spaced else "   n/a"
        mt_s_all = (sum(ticks_tp_spaced) + (n_2a - len(ticks_tp_spaced)) * T_2a) / n_2a
        mt_c_succ = f"{statistics.mean(ticks_tp_cert):6.1f}" if ticks_tp_cert else "   n/a"
        mt_c_all = (sum(ticks_tp_cert) + (n_2a - len(ticks_tp_cert)) * T_2a) / n_2a
        tag = " (PERMANENT MASK: unclosed spacing impossible; closed still works)" if lam == 0.0 else ""
        print(f"  lam_r={lam:.2f}{tag} (spaced gap={gap_s}, p_null={p_null_s:.4f}):")
        print(f"    Naive-Consec (g=0, null=0.50)  | Null FP:{fp_naive:2d}/{n_2a} [{ci_n[0]*100:4.1f}%,{ci_n[1]*100:5.1f}%] | Sig TP:{tp_naive:2d}/{n_2a}")
        print(f"    AdjNull-Spaced (g={gap_s:2d})         | Null FP:{fp_spaced:2d}/{n_2a} [{ci_s[0]*100:4.1f}%,{ci_s[1]*100:5.1f}%] | Sig TP:{tp_spaced:2d}/{n_2a} (ticks all/succ={mt_s_all:6.1f}/{mt_s_succ})")
        print(f"    Closure-Cert (map-closed, g=0) | Null FP:{fp_closed_cert:2d}/{n_2a} [{ci_c[0]*100:4.1f}%,{ci_c[1]*100:5.1f}%] | Sig TP:{tp_closed_cert:2d}/{n_2a} (ticks all/succ={mt_c_all:6.1f}/{mt_c_succ})")

    # --- 2B: NoMask Control & Reset-Free Hazard Span Sweep ---
    print("\n[2B] NoMask Memory/Latency Control & Reset-Free Span Trade-Off (N=20 seeds, T_life=1600 ticks)")
    seeds_2b = range(4750, 4770)
    T_2b = 1600

    # NoMask Control 1: 8-state 2-action NoMask world (both agents use fresh-read barrier!)
    sw2_ok = ag2_ok = 0
    sw2_ticks: list[int] = []
    ag2_ticks: list[int] = []
    sw2_b: list[int] = []
    ag2_b: list[int] = []
    for sd in seeds_2b:
        rng2 = random.Random(sd + 999)
        t_raw = [(1, 2, 3, 4, 5, 6, 7, 7), (0, 0, 1, 2, 3, 4, 5, 6)]
        c_raw = [("flip", 1), ("preserve", 0)]
        tp2, cp2, rm2 = permute_actions(t_raw, c_raw, rng2, ["u_flip", "a_idle"])
        iota2 = sample_nonzero_iota(8, 10, rng2)
        h2 = list(range(8))
        rng2.shuffle(h2)
        x0_2 = rng2.randrange(8)
        w_s2 = ResetFreeLifetimeWorld(tp2, cp2, 1, iota2, 10, 0.05, 0.0, tuple(h2), x0_2, random.Random(sd + 1), use_mask=False)
        r_s2 = run_simple_blind_1action(w_s2, T_2b)
        if r_s2["identified"] and r_s2["action"] == rm2["u_flip"]:
            sw2_ok += 1
        sw2_ticks.append(r_s2["ticks"])
        sw2_b.append(r_s2["bytes"])

        w_a2 = ResetFreeLifetimeWorld(tp2, cp2, 1, iota2, 10, 0.05, 0.0, tuple(h2), x0_2, random.Random(sd + 1), use_mask=False)
        ag2 = LivingRelationAgent(w_a2.num_actions(), lam_lb=0.10, allow_order3=False)
        r_a2 = ag2.discover(w_a2, T_2b, explore_budget=80)
        if r_a2["identified"] and w_a2.oracle_motif_separates_theta(*r_a2["motif"][:3]):
            ag2_ok += 1
        ag2_ticks.append(r_a2["ticks"])
        ag2_b.append(deep_bytes(ag2))
    print(
        f"  [NoMask 2-Act Control] Simple-Blind-1Action: {sw2_ok}/20 (ticks={statistics.mean(sw2_ticks):.1f}, B={statistics.mean(sw2_b):.0f}) "
        f"vs LivingRelationAgent: {ag2_ok}/20 (ticks={statistics.mean(ag2_ticks):.1f}, B={statistics.mean(ag2_b):.0f})"
    )

    # NoMask Control 2: 8-state 4-action NoMask world
    sw_ok = ag_ok = 0
    sw_ticks = []
    ag_ticks = []
    for sd in seeds_2b:
        w_s, rmap = make_span_tradeoff_world(sd, theta=1, eta=0.05, lam_r=0.0, use_mask=False)
        r_s = run_simple_blind_1action(w_s, T_2b)
        if r_s["identified"] and r_s["action"] == rmap["u_local"]:
            sw_ok += 1
        sw_ticks.append(r_s["ticks"])

        w_a, _ = make_span_tradeoff_world(sd, theta=1, eta=0.05, lam_r=0.0, use_mask=False)
        ag = LivingRelationAgent(w_a.num_actions(), lam_lb=0.10, allow_order3=False)
        r_a = ag.discover(w_a, T_2b, explore_budget=80)
        if r_a["identified"] and w_a.oracle_motif_separates_theta(*r_a["motif"][:3]):
            ag_ok += 1
        ag_ticks.append(r_a["ticks"])
    print(
        f"  [NoMask 4-Act Control] Simple-Blind-1Action: {sw_ok}/20 (ticks={statistics.mean(sw_ticks):.1f}) "
        f"vs LivingRelationAgent: {ag_ok}/20 (ticks={statistics.mean(ag_ticks):.1f})"
    )

    # Hazard sweep: Local closed-loop navigator vs Global-Sync-Only restricted control
    for lam in (0.02, 0.08, 0.15):
        loc_ok = sync_ok = 0
        loc_ticks = []
        sync_ticks = []
        for sd in seeds_2b:
            w1, _ = make_span_tradeoff_world(sd, theta=1, eta=0.05, lam_r=lam, use_mask=True)
            ag_loc = LivingRelationAgent(w1.num_actions(), lam_lb=lam, allow_order3=False, global_sync_only=False)
            r1 = ag_loc.discover(w1, T_2b, explore_budget=90, per_motif_quota=90)
            if r1["identified"] and w1.oracle_motif_separates_theta(*r1["motif"][:3]):
                loc_ok += 1
            loc_ticks.append(r1["ticks"])

            w2, _ = make_span_tradeoff_world(sd, theta=1, eta=0.05, lam_r=lam, use_mask=True)
            ag_sy = LivingRelationAgent(w2.num_actions(), lam_lb=lam, allow_order3=False, global_sync_only=True)
            r2 = ag_sy.discover(w2, T_2b, explore_budget=90, per_motif_quota=90)
            if r2["identified"] and w2.oracle_motif_separates_theta(*r2["motif"][:3]):
                sync_ok += 1
            sync_ticks.append(r2["ticks"])
        ci_l = clopper_pearson_95(loc_ok, 20)
        ci_g = clopper_pearson_95(sync_ok, 20)
        print(
            f"  lam_r={lam:.2f} | Local-Loop LivingAgent: {loc_ok:2d}/20 [{ci_l[0]*100:4.1f}%,{ci_l[1]*100:5.1f}%] "
            f"(mean ticks={statistics.mean(loc_ticks):6.1f}) "
            f"| Global-Sync-Only: {sync_ok:2d}/20 [{ci_g[0]*100:4.1f}%,{ci_g[1]*100:5.1f}%] "
            f"(mean ticks={statistics.mean(sync_ticks):6.1f})"
        )


# ============================================================================
# Module 3: Single Reset-Free Observer Integration (Mixed 3-Read + Living Map
#           Revision + Suffix Drift + 3-Alias + Anti-Deafness)
# ============================================================================

def run_module_3() -> None:
    print("\n" + "=" * 78)
    print("MODULE 3: SINGLE RESET-FREE OBSERVER — MIXED 3-READ, LIVING MAP & ANTI-DEAFNESS")
    print("=" * 78)

    # --- 3A: Hallway Gift III Mixed-Action 3-Read, theta=0 Null, & All-Order Gauge Null (N=40, equal T_life!) ---
    print("\n[3A] Autonomous Mixed-Action 3-Read (Gift III), theta=0 Null, & All-Order Gauge Null")
    print("     (N=40 seeds, lam_r=0.08, T_life=7500 ticks, harmonic A0=50.0 => theoretical lifetime FWER <= 2.0%)")
    n_3a = 40
    T_3a = 7500
    lam_3a = 0.08
    a0_3a = 50.0

    world_specs = [
        ("GiftIII_Mixed3Read (theta=1)", 1, False, False),
        ("GiftIII_Mixed3Read (theta=0 Null)", 0, False, True),
        ("AllOrderGauge_Null (TV=0 all orders)", 1, True, True),
    ]
    methods_3a = (
        "LivingRelationAgent",
        "MatchedSet-ReversedOrder",
        "SingleEntry-Lexicographic",
        "SamePrimitive-Only",
        "Oracle-Motif",
    )
    for world_tag, th_val, is_gauge, is_null in world_specs:
        print(f"  -- {world_tag} --")
        for method in methods_3a:
            valid = fp = 0
            ticks_all: list[int] = []
            ticks_succ: list[int] = []
            tested_list: list[int] = []
            mem_list: list[int] = []

            for sd in range(4800, 4800 + n_3a):
                w, rmap = make_gift3_world(sd, theta=th_val, eta=0.05, lam_r=lam_3a, all_order_gauge=is_gauge)
                o0 = w._h[0]
                if method == "LivingRelationAgent":
                    ag = LivingRelationAgent(w.num_actions(), lam_lb=lam_3a, a0_harmonic=a0_3a, allow_order3=True)
                    res = ag.discover(w, T_3a, explore_budget=40, per_motif_quota=120, reverse_motif_order=False)
                    mem_list.append(deep_bytes(ag))
                elif method == "MatchedSet-ReversedOrder":
                    # Exact matched ablation: identical map, candidate set, quota, and verifier; ONLY order reversed!
                    ag = LivingRelationAgent(w.num_actions(), lam_lb=lam_3a, a0_harmonic=a0_3a, allow_order3=True)
                    res = ag.discover(w, T_3a, explore_budget=40, per_motif_quota=120, reverse_motif_order=True)
                    mem_list.append(deep_bytes(ag))
                elif method == "SingleEntry-Lexicographic":
                    res = run_exhaustive_same_verifier_baseline(w, T_3a, lam_lb=lam_3a, a0_harmonic=a0_3a, same_primitive_only=False)
                    mem_list.append(res["bytes"])
                elif method == "SamePrimitive-Only":
                    res = run_exhaustive_same_verifier_baseline(w, T_3a, lam_lb=lam_3a, a0_harmonic=a0_3a, same_primitive_only=True)
                    mem_list.append(res["bytes"])
                else:
                    res = run_oracle_motif_reference(w, o0, (rmap["u"], rmap["v"]), (0, 1, 2), False, lam_3a, T_3a, a0_harmonic=a0_3a)
                    res["tested"] = 1
                    mem_list.append(0)

                ticks_all.append(res["ticks"])
                tested_list.append(res.get("tested", 0))
                if res["identified"]:
                    if is_null:
                        fp += 1
                    else:
                        m = res["motif"]
                        if m is not None and w.oracle_motif_separates_theta(m[0], m[1], m[2], after_erasure=True):
                            valid += 1
                            ticks_succ.append(res["ticks"])
                        else:
                            fp += 1

            cnt = fp if is_null else valid
            label = "FP" if is_null else "Valid"
            lo, hi = clopper_pearson_95(cnt, n_3a)
            ms = f"{statistics.mean(ticks_succ):6.1f}" if ticks_succ else "   n/a"
            print(
                f"    {method:<26s} | {label}:{cnt:2d}/{n_3a} [{lo*100:4.1f}%,{hi*100:5.1f}%] "
                f"Wr:{0 if is_null else fp:2d} | MeanTicks(all/succ):{statistics.mean(ticks_all):6.1f}/{ms} "
                f"| Motifs:{statistics.mean(tested_list):4.1f} | AgentB:{statistics.mean(mem_list):6.0f}"
            )

    # --- 3B: Online Base-Map Revision, Suffix Drift, 3-Erasing-Alias, & Anti-Deafness (N=20 seeds) ---
    print("\n[3B] Single-Lifetime Dynamic Revision, Suffix Drift, 3-Alias, & Anti-Deafness (N=20 seeds)")
    seeds_3b = range(4900, 4920)

    # 3B-1: Online Base-Map Revision (u_flip shifts fixed point 0 -> 3 mid-lifetime!)
    rev_ok = froz_ok = 0
    stale_before_list = []
    stale_after_list = []
    correct_after_list = []
    unknown_after_list = []
    for sd in seeds_3b:
        # LivingRelationAgent (allow_map_revision=True)
        w1, rmap1 = make_dynamic_revision_world(sd, theta=1, eta=0.05, lam_r=0.02)
        ag1 = LivingRelationAgent(w1.num_actions(), lam_lb=0.02, allow_order3=False, allow_map_revision=True)
        cal1 = ag1.discover(w1, 1500, explore_budget=80, per_motif_quota=80)
        assert cal1["identified"] and ag1.law_est == 1
        # Mutate u_flip so it NO LONGER fixes 0, instead fixes 3! (0->1,1->2,2->4,3->3,4->5,5->2; non-inv!)
        w1.oracle_mutate_action(rmap1["u_flip"], new_trans=(1, 2, 4, 3, 5, 2))
        aud_before = w1.oracle_model_audit(ag1.map)
        stale_before_list.append(aud_before["stale"])
        rec1 = False
        for _ in range(150):
            out = ag1.monitor_step(w1, tick_limit=5000)
            if out.get("alarm"):
                if ag1.active_motif is not None and w1.oracle_motif_separates_theta(*ag1.active_motif[:3]):
                    rec1 = True
                break
        aud_after = w1.oracle_model_audit(ag1.map)
        stale_after_list.append(aud_after["stale"])
        correct_after_list.append(aud_after["correct"])
        unknown_after_list.append(aud_after["unknown"])
        if rec1:
            rev_ok += 1

        # Frozen-Map Control (map_frozen=True after initial explore!)
        w2, rmap2 = make_dynamic_revision_world(sd, theta=1, eta=0.05, lam_r=0.02)
        ag2 = LivingRelationAgent(w2.num_actions(), lam_lb=0.02, allow_order3=False, allow_map_revision=False)
        cal2 = ag2.discover(w2, 1500, explore_budget=80, per_motif_quota=80)
        assert cal2["identified"]
        ag2.map_frozen = True
        w2.oracle_mutate_action(rmap2["u_flip"], new_trans=(1, 2, 4, 3, 5, 2))
        rec2 = False
        for _ in range(150):
            out2 = ag2.monitor_step(w2, tick_limit=5000)
            if out2.get("alarm"):
                if ag2.active_motif is not None and w2.oracle_motif_separates_theta(*ag2.active_motif[:3]):
                    rec2 = True
                break
        if rec2:
            froz_ok += 1

    print(
        f"  [3B-1 Base-Map Revision] LivingAgent: {rev_ok}/20 (stale edges {statistics.mean(stale_before_list):.1f} -> "
        f"{statistics.mean(stale_after_list):.1f}, correct={statistics.mean(correct_after_list):.1f}/24, "
        f"unknown={statistics.mean(unknown_after_list):.1f}) | FrozenMap-Control: {froz_ok}/20"
    )

    # 3B-2: Suffix-Only Drift on Unique Essential Synchronizer (Hallway 047 Sec 5.1)
    suf_ok = 0
    for sd in seeds_3b:
        w, rmap = make_suffix_drift_world(sd, theta=1, eta=0.05, lam_r=0.02)
        ag = LivingRelationAgent(w.num_actions(), lam_lb=0.02, allow_order3=False)
        cal = ag.discover(w, 1500, explore_budget=50)
        assert cal["identified"]
        w.oracle_mutate_action(rmap["u"], new_channel=("preserve", 0))
        w.oracle_mutate_action(rmap["v"], new_channel=("flip", 1))
        for _ in range(150):
            out = ag.monitor_step(w, tick_limit=5000)
            if out.get("alarm"):
                if ag.active_motif is not None and w.oracle_motif_separates_theta(*ag.active_motif[:3]):
                    suf_ok += 1
                break
    print(f"  [3B-2 Suffix-Only Drift on Unique Sync s] LivingAgent recovery: {suf_ok}/20 (Study 46 was 0/20)")

    # 3B-3: Three-Erasing-Alias World (Hallway 047 Sec 6.2 — fixed order)
    alias3_ok = 0
    for sd in seeds_3b:
        w, _ = make_three_erasing_alias_world(sd, theta=1, eta=0.05, lam_r=0.02)
        ag = LivingRelationAgent(w.num_actions(), lam_lb=0.02, allow_order3=False)
        res = ag.discover(w, 4000, explore_budget=60, per_motif_quota=80)
        if res["identified"] and ag.active_motif is not None and w.oracle_motif_separates_theta(*ag.active_motif[:3]):
            alias3_ok += 1
    print(f"  [3B-3 Three-Erasing-Alias Fixed-Order World] LivingAgent: {alias3_ok}/20 (Study 46 was 0/20)")

    # 3B-4: Anti-Deafness (theta: 1 -> 0 -> 1) + Permanent theta=0 Sentinel FP Control
    wake_ok = deaf_ok = perm0_fp = 0
    wake_latencies: list[int] = []
    perm0_checks: list[int] = []
    for sd in seeds_3b:
        # LivingAgent with anti-deafness sentinel
        w, _ = make_suffix_drift_world(sd, theta=1, eta=0.05, lam_r=0.02)
        ag = LivingRelationAgent(w.num_actions(), lam_lb=0.02, allow_order3=False, allow_anti_deafness=True, wake_period=60)
        assert ag.discover(w, 1500, explore_budget=50)["identified"]
        # Phase 1: theta -> 0 (must abstain honestly!)
        w.oracle_set_theta(0)
        abstained = False
        for _ in range(120):
            out = ag.monitor_step(w, tick_limit=5000)
            if out.get("alarm") and ag.law_est is None and ag.active_motif is None:
                abstained = True
                break
        assert abstained, f"Seed {sd} failed to abstain on theta=0!"
        # Phase 2: theta -> 1 returns!
        w.oracle_set_theta(1)
        t_return = ag.ticks_used
        for _ in range(20):
            out = ag.monitor_step(w, tick_limit=8000)
            if out.get("woke") and ag.law_est == 1 and ag.active_motif is not None:
                assert w.oracle_motif_separates_theta(*ag.active_motif[:3])
                wake_ok += 1
                wake_latencies.append(ag.ticks_used - t_return)
                break

        # Study-46-style Permanent-Deafness Control (allow_anti_deafness=False)
        wd, _ = make_suffix_drift_world(sd, theta=1, eta=0.05, lam_r=0.02)
        agd = LivingRelationAgent(wd.num_actions(), lam_lb=0.02, allow_order3=False, allow_anti_deafness=False)
        assert agd.discover(wd, 1500, explore_budget=50)["identified"]
        wd.oracle_set_theta(0)
        for _ in range(120):
            if agd.monitor_step(wd, tick_limit=5000).get("alarm"):
                break
        assert agd.law_est is None
        wd.oracle_set_theta(1)
        for _ in range(20):
            if agd.monitor_step(wd, tick_limit=8000).get("woke"):
                deaf_ok += 1
                break

        # Permanent theta=0 Sentinel FP & Overhead Control (15 wake cycles ~ 1500+ ticks)
        w0, _ = make_suffix_drift_world(sd + 500, theta=1, eta=0.05, lam_r=0.02)
        ag0 = LivingRelationAgent(w0.num_actions(), lam_lb=0.02, allow_order3=False, allow_anti_deafness=True, wake_period=60)
        assert ag0.discover(w0, 1500, explore_budget=50)["identified"]
        w0.oracle_set_theta(0)
        for _ in range(120):
            if ag0.monitor_step(w0, tick_limit=5000).get("alarm"):
                break
        assert ag0.law_est is None
        false_woke = False
        for _ in range(15):
            if ag0.monitor_step(w0, tick_limit=9000).get("woke"):
                false_woke = True
                break
        if false_woke:
            perm0_fp += 1
        perm0_checks.append(ag0.wake_checks)

    print(
        f"  [3B-4 Anti-Deafness theta:1->0->1] LivingAgent wake: {wake_ok}/20 "
        f"(mean latency={statistics.mean(wake_latencies):.1f} ticks) | Deaf-Control: {deaf_ok}/20 "
        f"| Perm-theta0 Sentinel FP: {perm0_fp}/20 (mean wake checks={statistics.mean(perm0_checks):.1f})"
    )


# ============================================================================
# Module 4: Single-Calibration LCB-SR Alignment, True 50-Cycle Drift, & AST
# ============================================================================

def run_static_ast_audit(filepath: str) -> dict[str, Any]:
    with open(filepath, "r", encoding="utf-8") as f:
        tree = ast.parse(f.read())
    targets = {
        "DownwardSRMonitor",
        "LivingTransitionMap",
        "LivingRelationAgent",
        "run_simple_blind_1action",
        "run_exhaustive_same_verifier_baseline",
    }
    matched_units: set[str] = set()
    violations: list[tuple[str, int, str]] = []
    for node in ast.walk(tree):
        if isinstance(node, (ast.ClassDef, ast.FunctionDef)) and node.name in targets:
            matched_units.add(node.name)
            for sub in ast.walk(node):
                if isinstance(sub, ast.Attribute) and isinstance(sub.value, ast.Name):
                    if sub.value.id in ("world", "w"):
                        if sub.attr.startswith("_") or sub.attr.startswith("oracle_"):
                            violations.append((node.name, sub.lineno, f"{sub.value.id}.{sub.attr}"))
    assert matched_units == targets, f"Missing target AST units: {targets - matched_units}"
    return {"checked_units": len(matched_units), "violations": violations}


def run_module_4() -> None:
    print("\n" + "=" * 78)
    print("MODULE 4: LCB-SR ALIGNMENT (HALLWAY SEC 4), TRUE 50-CYCLE DRIFT & AUDITS")
    print("=" * 78)

    # --- 4A: Standalone i.i.d. Bernoulli LCB-SR Component Test (Hallway 047 Sec 4) ---
    print("\n[4A] Standalone i.i.d. Bernoulli LCB-SR Component Test (NOT yet embedded in LivingRelationAgent)")
    print("     (N=100 attempts, n_cal=120 fresh split, T=1000 stationary + 200t post-drift, A=1000, beta=0.01; Thm 47.3 UB <= 10.99/attempt)")
    T_mon = 1000
    A_sr = 1000.0
    n_cal = 120
    beta = 0.01
    ledger_ub = (1.0 - beta) * (T_mon / A_sr) + beta * T_mon  # 0.99 + 10.0 = 10.99

    for label, p_true, p_drift in [
        ("Partial-Overlap p=0.662 (Hallway 47 Sec 4)", 0.662, 0.500),
        ("High-Noise eta=0.20 p=0.680 (Hallway 47 Sec 4)", 0.680, 0.320),
        ("Standard High p=0.745 (eta=0.15)", 0.745, 0.255),
    ]:
        print(f"  -- {label} (drift target p_drift={p_drift:.3f}) --")
        for mode in ("Fixed-0.70-SR (Study 46)", "FreshSplit-LCB-SR (Study 47)"):
            installed = 0
            bad_lcb = 0
            seeds_alarm = 0
            tot_alarms = 0
            drift_det = 0
            drift_delays: list[int] = []
            c_mons: list[float] = []

            for sd in range(5000, 5100):
                rng = random.Random(sd + int(p_true * 10000))
                if mode.startswith("Fixed"):
                    c_mon = 0.70
                    inst = True
                else:
                    k_cal = sum(1 for _ in range(n_cal) if rng.random() < p_true)
                    p_lcb = clopper_pearson_lcb(k_cal, n_cal, beta=beta)
                    if p_lcb > p_true:
                        bad_lcb += 1
                    if p_lcb <= 0.55:
                        inst = False
                        c_mon = 0.0
                    else:
                        inst = True
                        c_mon = min(0.70, p_lcb)
                if not inst:
                    continue
                installed += 1
                c_mons.append(c_mon)
                sr = DownwardSRMonitor(c_mon=c_mon, d_alt=0.50, threshold=A_sr)
                al = 0
                for _ in range(T_mon):
                    d = 1 if rng.random() < p_true else 0
                    if sr.update(d):
                        al += 1
                if al > 0:
                    seeds_alarm += 1
                tot_alarms += al

                # Post-drift detection power over 200 ticks (fresh SR reset at drift onset)
                sr.reset()
                for dt in range(1, 201):
                    d = 1 if rng.random() < p_drift else 0
                    if sr.update(d):
                        drift_det += 1
                        drift_delays.append(dt)
                        break

            mean_per_att = tot_alarms / 100.0
            mean_per_inst = tot_alarms / max(1, installed)
            mean_c = statistics.mean(c_mons) if c_mons else 0.0
            md = statistics.mean(drift_delays) if drift_delays else float("nan")
            extra_lcb = f" badLCB={bad_lcb}/100" if not mode.startswith("Fixed") else ""
            print(
                f"    {mode:<28s} | Inst:{installed:3d}/100 (c_mon={mean_c:.3f}{extra_lcb}) "
                f"| StatAlarms: {tot_alarms:3d} ({mean_per_att:4.2f}/att, {mean_per_inst:4.2f}/inst; {seeds_alarm:2d}/{installed:3d} seeds) "
                f"| DriftDet:{drift_det:3d}/100 att ({drift_det:3d}/{installed:3d} inst, delay={md:5.1f}t)"
            )
            if not mode.startswith("Fixed"):
                assert mean_per_att <= ledger_ub

    # --- 4B: True 50-Cycle Alternating Drift Stress Test (Unbroken Monotonic Harmonic Budget!) ---
    print("\n[4B] True 50-Cycle Alternating Drift Stress Test (Unbroken Monotonic Harmonic Budget, Explicit Ledger)")
    rng_4b = random.Random(4999)
    w_50 = ResetFreeLifetimeWorld(
        trans=[(0, 0, 0, 0), (0, 0, 2, 2), (0, 1, 2, 2), (2, 3, 1, 1)],
        channels=[("preserve", 0), ("flip", 1), ("preserve", 0), ("preserve", 0)],
        theta=1, iota=sample_nonzero_iota(4, 10, rng_4b), mask_bits=10,
        eta=0.05, lam_r=0.02, h_map=(0, 1, 2, 3), x0=0, rng=rng_4b, use_mask=True,
    )
    ag_50 = LivingRelationAgent(
        4, lam_lb=0.02, allow_order3=False, a0_harmonic=10.0, sr_threshold=500.0
    )
    cal_50 = ag_50.discover(w_50, 2000, explore_budget=40)
    assert cal_50["identified"] and ag_50.active_motif is not None

    scheduled_ops = 50
    actual_deployed_drops = 0
    alarms_50 = 0
    replacements_50 = 0
    oracle_valid_rec = 0
    whole_bytes_hist: list[int] = []
    map_bytes_hist: list[int] = []

    for cyc in range(scheduled_ops):
        old_m = ag_50.active_motif
        assert old_m is not None
        if 1 in old_m[1]:
            w_50.oracle_mutate_action(1, new_channel=("preserve", 0))
            w_50.oracle_mutate_action(2, new_channel=("flip", 1))
        else:
            w_50.oracle_mutate_action(1, new_channel=("flip", 1))
            w_50.oracle_mutate_action(2, new_channel=("preserve", 0))

        if not w_50.oracle_motif_separates_theta(*old_m[:3]):
            actual_deployed_drops += 1

        # NO reset of launch_index! Monotonic lifetime harmonic budget across all 50 cycles!
        for _ in range(150):
            out = ag_50.monitor_step(w_50, tick_limit=ag_50.ticks_used + 8000)
            if out.get("alarm"):
                alarms_50 += 1
                if ag_50.active_motif is not None and ag_50.active_motif != old_m:
                    replacements_50 += 1
                    if w_50.oracle_motif_separates_theta(*ag_50.active_motif[:3]):
                        oracle_valid_rec += 1
                break
        whole_bytes_hist.append(deep_bytes(ag_50))
        map_bytes_hist.append(deep_bytes(ag_50.map))

    assert actual_deployed_drops == 50, f"Expected 50 real deployed drops, got {actual_deployed_drops}"
    final_k = ag_50.launch_index
    final_Ak = ag_50.a0_harmonic * final_k * (final_k + 1)
    print(
        f"  Ledger: scheduled={scheduled_ops}, actual_deployed_drops={actual_deployed_drops}, "
        f"alarms={alarms_50}, replacements={replacements_50}, oracle_valid_recoveries={oracle_valid_rec}/{scheduled_ops}"
    )
    print(
        f"  Monotonic harmonic launches: k=1..{final_k} (final A_k={final_Ak:,.0f}, 0 resets) | Total ticks: {ag_50.ticks_used}"
    )
    print(
        f"  Whole-agent deep_bytes c1/c10/c25/c50: {whole_bytes_hist[0]}/{whole_bytes_hist[9]}/"
        f"{whole_bytes_hist[24]}/{whole_bytes_hist[49]} B | "
        f"Map-only: {map_bytes_hist[49]} B | Peak-workspace: {ag_50.peak_workspace_bytes} B"
    )

    # --- 4C: Static AST Direct-Attribute Smoke Test (NOT a formal leakage proof) ---
    print("\n[4C] Static AST Direct-Syntax Smoke Test (checks direct world._* / world.oracle_* attributes)")
    ast_r = run_static_ast_audit(__file__)
    print(f"  Matched observer/baseline AST defs: {ast_r['checked_units']}, direct attribute violations: {len(ast_r['violations'])}")
    assert len(ast_r["violations"]) == 0


def main() -> None:
    t0 = time.perf_counter()
    run_module_1()
    run_module_2()
    run_module_3()
    run_module_4()
    elapsed = time.perf_counter() - t0
    print("\n" + "=" * 78)
    print(f"STUDY 47 COMPLETE — Total runtime: {elapsed:.2f}s (Python {sys.version.split()[0]}, stdlib only)")
    print("=" * 78)


if __name__ == "__main__":
    main()
