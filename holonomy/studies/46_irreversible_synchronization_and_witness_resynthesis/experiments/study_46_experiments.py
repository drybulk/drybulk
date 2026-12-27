#!/usr/bin/env python3
"""
Study 46: Irreversible Synchronization, Erasure Dichotomy, and Autonomous Witness Re-Synthesis.
Pure Python 3.12 stdlib only. Zero environment info leakage into observers (verified by AST audit).

Modules:
  Module 1: Exact Fraction / Full-Transcript Moment Oracle Verification (Theorems 46.1-46.3)
  Module 2: Irreversible Synchronization-Erasure Regimes, Simple-Baseline-Wins, & 6 Baselines
  Module 3: Anchorless Bijective Past & Minimal vs Non-Minimal Aliased Quotients
  Module 4: Calibrated High-Noise Stationary Monitoring (Seumim 09), Autonomous Witness-Drift
            Re-Synthesis (with mandatory intermediate asserts & single-pass cache), Epistemic
            3-Field Separation, Memory Stabilization, & Static AST Isolation Audit
"""

from __future__ import annotations

import ast
import collections
import inspect
import itertools
import math
import random
import sys
import time
from fractions import Fraction
from typing import Any, Callable


# ============================================================================
# Utilities: Exact Clopper-Pearson 95% CI, Deep Bytes, Parity Helpers
# ============================================================================

def popcount(x: int) -> int:
    return x.bit_count()


def dot_f2(a: int, b: int) -> int:
    return (a & b).bit_count() & 1


def clopper_pearson_95(k: int, n: int) -> tuple[float, float]:
    """Exact two-sided 95% Clopper-Pearson binomial CI via incomplete beta bisection."""
    if n <= 0:
        return (0.0, 1.0)
    alpha = 0.05

    def binom_tail_upper(p: float, k_min: int) -> float:
        # P(Bin(n, p) >= k_min)
        if p <= 0.0:
            return 1.0 if k_min <= 0 else 0.0
        if p >= 1.0:
            return 1.0 if k_min <= n else 0.0
        total = 0.0
        for j in range(k_min, n + 1):
            total += math.comb(n, j) * (p ** j) * ((1.0 - p) ** (n - j))
        return total

    def binom_tail_lower(p: float, k_max: int) -> float:
        # P(Bin(n, p) <= k_max)
        if p <= 0.0:
            return 1.0 if k_max >= 0 else 0.0
        if p >= 1.0:
            return 1.0 if k_max >= n else 0.0
        total = 0.0
        for j in range(0, k_max + 1):
            total += math.comb(n, j) * (p ** j) * ((1.0 - p) ** (n - j))
        return total

    if k == 0:
        lo = 0.0
    else:
        a, b = 0.0, 1.0
        for _ in range(50):
            m = 0.5 * (a + b)
            if binom_tail_upper(m, k) > alpha / 2.0:
                b = m
            else:
                a = m
        lo = 0.5 * (a + b)

    if k == n:
        hi = 1.0
    else:
        a, b = 0.0, 1.0
        for _ in range(50):
            m = 0.5 * (a + b)
            if binom_tail_lower(m, k) > alpha / 2.0:
                a = m
            else:
                b = m
        hi = 0.5 * (a + b)

    return (lo, hi)


def deep_bytes(obj: Any, seen: set[int] | None = None) -> int:
    """Recursive Python object memory size in bytes (including containers and object __dict__)."""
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
# World Model: IrreversibleAutomatonWorld (Zero-Leakage Public Interface)
# ============================================================================

class IrreversibleAutomatonWorld:
    """
    Non-invertible finite automaton on (x, q) in X x {0, 1}.
    All ground-truth state/parameters are private (_-prefixed) and forbidden to observers.
    Public observer API:
      - num_actions()
      - w1_terminal(word)                    [fixed-anchor World 1]
      - w1_anchorless_episode(word)          [anchorless random-start World 1 -> (h1(x0), h1(x_end))]
      - w1_anchorless_terminal(word)         [anchorless random-start terminal-only -> h1(x_end)]
      - w2_schedule(segments)                [World 2/3 multi-read schedule from uniform (x0, r, q0)]
    """

    def __init__(
        self,
        trans: list[tuple[int, ...]],
        channels: list[tuple[str, int]],
        theta: int,
        iota: list[int],
        mask_bits: int,
        eta: float,
        h1: tuple[int, ...],
        anchor: int | None,
        rng: random.Random,
        use_mask: bool = True,
    ):
        self._k = len(trans)
        self._n = len(trans[0])
        assert all(len(t) == self._n for t in trans)
        assert len(channels) == self._k
        assert len(iota) == self._n
        assert len(h1) == self._n
        self._trans = [tuple(t) for t in trans]
        self._channels = list(channels)  # each is ("preserve", 0) | ("flip", f_a) | ("erase", 0)
        self._theta = int(theta)
        self._iota = list(iota)
        self._mask_bits = int(mask_bits)
        self._eta = float(eta)
        self._h1 = tuple(h1)
        self._anchor = anchor
        self._rng = rng
        self._use_mask = bool(use_mask)

        # Resource counters (read only by harness)
        self._w1_actions = 0
        self._w1_reads = 0
        self._w1_episodes = 0
        self._w2_actions = 0
        self._w2_reads = 0
        self._w2_episodes = 0

    def num_actions(self) -> int:
        return self._k

    def _apply_step(self, x: int, q: int, a: int) -> tuple[int, int]:
        nx = self._trans[a][x]
        ctype, fval = self._channels[a]
        if ctype == "preserve":
            nq = q
        elif ctype == "flip":
            nq = q ^ (self._theta & fval)
        elif ctype == "erase":
            nq = 0
        else:
            raise ValueError(f"Unknown channel type {ctype}")
        return nx, nq

    # --- Public World-1 API (q is NEVER observed) ---

    def w1_terminal(self, word: tuple[int, ...]) -> int:
        assert self._anchor is not None, "Fixed anchor not available in anchorless world"
        x = self._anchor
        for a in word:
            x = self._trans[a][x]
        self._w1_episodes += 1
        self._w1_actions += len(word)
        self._w1_reads += 1
        return self._h1[x]

    def w1_anchorless_episode(self, word: tuple[int, ...]) -> tuple[int, int]:
        x0 = self._rng.randrange(self._n)
        x = x0
        for a in word:
            x = self._trans[a][x]
        self._w1_episodes += 1
        self._w1_actions += len(word)
        self._w1_reads += 2
        return (self._h1[x0], self._h1[x])

    def w1_anchorless_terminal(self, word: tuple[int, ...]) -> int:
        x = self._rng.randrange(self._n)
        for a in word:
            x = self._trans[a][x]
        self._w1_episodes += 1
        self._w1_actions += len(word)
        self._w1_reads += 1
        return self._h1[x]

    # --- Public World-2/3 API (uniform random (x0, r, q0)) ---

    def w2_schedule(self, segments: tuple[tuple[int, ...], ...]) -> tuple[int, ...]:
        x = self._rng.randrange(self._n)
        q = self._rng.randrange(2)
        r = self._rng.randrange(1 << self._mask_bits) if self._use_mask else 0
        reads: list[int] = []
        act_count = 0
        for seg in segments:
            for a in seg:
                x, q = self._apply_step(x, q, a)
                act_count += 1
            mask_bit = dot_f2(r, self._iota[x]) if self._use_mask else 0
            noise = 1 if self._rng.random() < self._eta else 0
            reads.append(mask_bit ^ q ^ noise)
        self._w2_episodes += 1
        self._w2_actions += act_count
        self._w2_reads += len(segments)
        return tuple(reads)

    # --- Harness-Only Oracle / Mutation Methods (NEVER called by observers) ---

    def oracle_stats(self) -> dict[str, int]:
        return {
            "w1_actions": self._w1_actions,
            "w1_reads": self._w1_reads,
            "w1_episodes": self._w1_episodes,
            "w2_actions": self._w2_actions,
            "w2_reads": self._w2_reads,
            "w2_episodes": self._w2_episodes,
        }

    def oracle_reset_counters(self) -> None:
        self._w1_actions = 0
        self._w1_reads = 0
        self._w1_episodes = 0
        self._w2_actions = 0
        self._w2_reads = 0
        self._w2_episodes = 0

    def oracle_is_all_noninvertible(self) -> bool:
        return all(len(set(t)) < self._n for t in self._trans)

    def oracle_apply_word_base(self, x: int, word: tuple[int, ...]) -> int:
        for a in word:
            x = self._trans[a][x]
        return x

    def oracle_is_synchronizer(self, word: tuple[int, ...]) -> tuple[bool, int | None]:
        img = {self.oracle_apply_word_base(x, word) for x in range(self._n)}
        if len(img) == 1:
            return True, next(iter(img))
        return False, None

    def oracle_word_erases(self, word: tuple[int, ...]) -> bool:
        return any(self._channels[a][0] == "erase" for a in word)

    def oracle_exact_transcript_moments(
        self,
        segments: tuple[tuple[int, ...], ...],
        theta: int | None = None,
        eta_frac: Fraction | None = None,
    ) -> dict[int, Fraction]:
        """
        Exact Fraction signed-parity moment E_theta[(-1)^{xor_{j in J} y_j}] for every
        nonempty subset mask J of {0..m-1}, by Theorem 46.1(a).
        """
        th = self._theta if theta is None else int(theta)
        m = len(segments)
        if eta_frac is None:
            eta_f = Fraction(str(self._eta))
        else:
            eta_f = eta_frac
        rho = Fraction(1) - 2 * eta_f

        # Trace (x_j, q_j) for all (x0, q0)
        trajs: list[tuple[list[int], list[int]]] = []
        for x0 in range(self._n):
            for q0 in (0, 1):
                x, q = x0, q0
                xs: list[int] = []
                qs: list[int] = []
                for seg in segments:
                    for a in seg:
                        x = self._trans[a][x]
                        ctype, fval = self._channels[a]
                        if ctype == "flip":
                            q ^= (th & fval)
                        elif ctype == "erase":
                            q = 0
                    xs.append(x)
                    qs.append(q)
                trajs.append((xs, qs))

        denom = Fraction(2 * self._n)
        moments: dict[int, Fraction] = {}
        for jmask in range(1, 1 << m):
            k_reads = popcount(jmask)
            acc = 0
            for xs, qs in trajs:
                iota_xor = 0
                q_xor = 0
                for j in range(m):
                    if (jmask >> j) & 1:
                        if self._use_mask:
                            iota_xor ^= self._iota[xs[j]]
                        q_xor ^= qs[j]
                if iota_xor == 0:
                    acc += -1 if q_xor else 1
            moments[jmask] = (rho ** k_reads) * Fraction(acc, int(denom))
        return moments

    def oracle_exact_transcript_tv(
        self,
        segments: tuple[tuple[int, ...], ...],
        eta_frac: Fraction | None = None,
    ) -> Fraction:
        """Exact TV distance between P_{theta=0}(y_1..y_m) and P_{theta=1}(y_1..y_m) via Walsh transform."""
        m = len(segments)
        m0 = self.oracle_exact_transcript_moments(segments, theta=0, eta_frac=eta_frac)
        m1 = self.oracle_exact_transcript_moments(segments, theta=1, eta_frac=eta_frac)
        # P(y) = 2^{-m} sum_J (-1)^{<y, J>} E[(-1)^{<Y, J>}]
        tv_twice = Fraction(0)
        inv_2m = Fraction(1, 1 << m)
        for ymask in range(1 << m):
            diff = Fraction(0)
            for jmask in range(1, 1 << m):
                sgn = -1 if dot_f2(ymask, jmask) else 1
                diff += sgn * (m0[jmask] - m1[jmask])
            tv_twice += abs(diff * inv_2m)
        return tv_twice / 2

    def oracle_probe_separates_theta(self, segments: tuple[tuple[int, ...], ...]) -> bool:
        m0 = self.oracle_exact_transcript_moments(segments, theta=0)
        m1 = self.oracle_exact_transcript_moments(segments, theta=1)
        return m0 != m1

    def oracle_mutate_action(
        self,
        action_idx: int,
        new_trans: tuple[int, ...] | None = None,
        new_channel: tuple[str, int] | None = None,
    ) -> None:
        if new_trans is not None:
            assert len(new_trans) == self._n
            self._trans[action_idx] = tuple(new_trans)
        if new_channel is not None:
            self._channels[action_idx] = new_channel

    def oracle_set_theta(self, theta: int) -> None:
        self._theta = int(theta)


# ============================================================================
# World Generators (Strictly Non-Invertible Regimes, Random Action Permutations)
# ============================================================================

def sample_nonzero_iota(n: int, mask_bits: int, rng: random.Random) -> list[int]:
    """Uniform random injection iota: X -> F2^{mask_bits} \\ {0}."""
    pool = rng.sample(range(1, 1 << mask_bits), n)
    assert len(set(pool)) == n and 0 not in pool
    return pool


def permute_world_actions(
    trans: list[tuple[int, ...]],
    channels: list[tuple[str, int]],
    rng: random.Random,
    role_names: list[str],
) -> tuple[list[tuple[int, ...]], list[tuple[str, int]], dict[str, int]]:
    """Randomly permute action indices so observers cannot exploit fixed action order."""
    k = len(trans)
    perm = list(range(k))
    rng.shuffle(perm)
    new_trans = [trans[perm[i]] for i in range(k)]
    new_channels = [channels[perm[i]] for i in range(k)]
    role_map = {role_names[perm[i]]: i for i in range(k)}
    return new_trans, new_channels, role_map


def make_regime_world(
    regime: str,
    seed: int,
    theta: int = 1,
    eta: float = 0.05,
    anchorless: bool = False,
    aliased_mode: str = "none",  # "none" | "minimal" | "nonminimal"
) -> tuple[IrreversibleAutomatonWorld, dict[str, int]]:
    """
    Constructs strictly non-invertible N=10, K=7 worlds (or N=6 for aliased_mode)
    with random action permutation and random nonzero injective iota.
    """
    rng = random.Random(seed)
    mask_bits = 10

    if aliased_mode in ("minimal", "nonminimal"):
        # Clean N=6 irreversible world with coarse sensor h1 (|O1| = 3 < 6)
        # States 0..5, with s_hard=(e_bad, b) and s_soft=(c1, c2, b) collapsing to 0
        # Even-cycle derangement u*: 0<->1, 2<->3, 4->0, 5->2 (non-invertible, 0 fixed points!)
        n = 6
        if aliased_mode == "minimal":
            # h1 = (0, 1, 0, 1, 2, 2); states (0,2), (1,3), (4,5) distinguished by short suffixes
            # Let's craft transitions so every state is reachable from 0 and pairwise distinguishable:
            # d_dist: 0->4, 1->0, 2->1, 3->5, 4->2, 5->3 (wait, make non-invertible: 5->0, image {0,1,2,4,5}!)
            # Check Nerode distinguishability:
            #   h1(0)=0, h1(2)=0: under d_dist: 0->4 (h=2), 2->1 (h=1) => distinguished!
            #   h1(1)=1, h1(3)=1: under d_dist: 1->0 (h=0), 3->5 (h=2) => distinguished!
            #   h1(4)=2, h1(5)=2: under d_dist: 4->2 (h=0), 5->0 (h=0) -> wait, under u*: 4->0(h=0), 5->2(h=0)
            #   Let's make d_dist(4)=4 (h=2), d_dist(5)=1 (h=1) => distinguished!
            # Check reachability from anchor=0:
            #   0 --u*--> 1, 0 --d_dist--> 4, 4 --c1--> 2, 2 --u*--> 3, 3 --d_dist--> 5! All 6 reachable!
            b_t = (0, 1, 0, 1, 0, 1)            # even->0, odd->1
            e_bad_t = (0, 2, 4, 0, 2, 4)        # all into {0,2,4} (even) -> e_bad·b = 0!
            c1_t = (0, 2, 2, 4, 2, 4)           # wait: need all reachable & c1·c2 into {0,2,4}
            # Let's check: c1 maps {0..5} -> {0,1,2,4}, c2 maps {0,1,2,4} -> {0,2,4}, {3,5} -> {1,3}
            c1_t = (2, 0, 4, 1, 2, 0)           # image {0,1,2,4}, non-inv
            c2_t = (0, 2, 4, 3, 2, 1)           # maps {0,1,2,4}->{0,2,4} (even!), 3->3, 5->1 => c1·c2·b = 0!
            u_t = (1, 0, 3, 2, 0, 2)            # even-cycle derangement (0<->1, 2<->3, 4->0, 5->2), non-inv!
            d_dist_t = (4, 0, 1, 5, 4, 1)       # non-inv (missing 2,3), distinguishes (0,2),(1,3),(4,5)!
            trans_raw = [b_t, e_bad_t, c1_t, c2_t, u_t, d_dist_t]
            ch_raw = [
                ("preserve", 0),
                ("erase", 0),
                ("preserve", 0),
                ("preserve", 0),
                ("flip", 1),
                ("preserve", 0),
            ]
            roles = ["b", "e_bad", "c1", "c2", "u_star", "d_dist"]
            h1 = (0, 1, 0, 1, 2, 2)
        else:
            # Non-minimal aliased boundary: true 2-fold covering automaton on 3 twin pairs
            # (0,1), (2,3), (4,5) with h1 = (0,0,1,1,2,2). Every action commutes with twin-flip x^1!
            # Thus no word can physically synchronize X (|Im| >= 2 always), yet the 3-state observable
            # quotient has a 1-step synchronizer e_q collapsing all pairs to {0,1}, and u_star
            # stabilizes quotient class {0,1} while swapping physical 0 <-> 1!
            n = 6
            e_q_t = (0, 1, 0, 1, 0, 1)          # quotient sync to {0,1}, keeps physical twins split
            u_t = (1, 0, 3, 2, 1, 0)            # quotient stabilizer on {0,1}, swaps 0<->1, flips q
            d1_t = (2, 3, 4, 5, 2, 3)           # reaches classes 1,2, non-inv (0,1 missing)
            d2_t = (4, 5, 4, 5, 2, 3)           # non-inv (0,1 missing)
            trans_raw = [e_q_t, u_t, d1_t, d2_t]
            ch_raw = [
                ("preserve", 0),
                ("flip", 1),
                ("preserve", 0),
                ("preserve", 0),
            ]
            roles = ["e_q", "u_star", "d1", "d2"]
            h1 = (0, 0, 1, 1, 2, 2)

        iota = sample_nonzero_iota(n, mask_bits, rng)
        t_perm, c_perm, role_map = permute_world_actions(trans_raw, ch_raw, rng, roles)
        w = IrreversibleAutomatonWorld(
            trans=t_perm,
            channels=c_perm,
            theta=theta,
            iota=iota,
            mask_bits=mask_bits,
            eta=eta,
            h1=h1,
            anchor=0,
            rng=rng,
            use_mask=True,
        )
        assert w.oracle_is_all_noninvertible()
        return w, role_map

    # Standard N=10, K=7 strictly non-invertible worlds
    n = 10
    h1_list = list(range(n))
    rng.shuffle(h1_list)
    h1 = tuple(h1_list)
    anchor = None if anchorless else rng.randrange(n)
    iota = sample_nonzero_iota(n, mask_bits, rng)

    # Common building blocks on X = {0..9} (even states = {0,2,4,6,8}, odd = {1,3,5,7,9}):
    b_t = (0, 1, 0, 1, 0, 1, 0, 1, 0, 1)
    e_bad_t = (0, 2, 4, 0, 2, 4, 0, 2, 4, 0)
    c1_t = (2, 0, 4, 1, 6, 0, 2, 1, 4, 6)
    c2_t = (0, 2, 4, 1, 6, 3, 2, 5, 4, 7)
    u_even_t = (1, 2, 3, 0, 5, 6, 7, 4, 1, 4)
    d1_t = (2, 3, 4, 5, 6, 7, 8, 9, 0, 3)  # preserves parity! non-invertible (1 not in image)
    d2_t = (4, 5, 6, 7, 8, 9, 0, 1, 4, 5)  # preserves parity! non-invertible (2,3 not in image)

    use_mask = True

    if regime == "NoMask_Direct":
        use_mask = False
        trans_raw = [b_t, e_bad_t, c1_t, c2_t, u_even_t, d1_t, d2_t]
        ch_raw = [
            ("preserve", 0), ("erase", 0), ("preserve", 0), ("preserve", 0),
            ("flip", 1), ("preserve", 0), ("preserve", 0),
        ]
        roles = ["b", "e_bad", "c1", "c2", "u_star", "d1", "d2"]

    elif regime == "OddCycle_ShortPower":
        # 3-cycle derangement u_3cyc: 0->1->2->0, 3->4->5->3, 6->7->8->6, 9->0 (non-inv, 0 fixed pts)
        u_3cyc_t = (1, 2, 0, 4, 5, 3, 7, 8, 6, 0)
        d3_t = (0, 3, 6, 9, 1, 4, 7, 2, 5, 0)
        d4_t = (2, 5, 8, 1, 4, 7, 0, 3, 6, 2)
        trans_raw = [b_t, e_bad_t, d3_t, d4_t, u_3cyc_t, d1_t, d2_t]
        ch_raw = [
            ("preserve", 0), ("erase", 0), ("preserve", 0), ("preserve", 0),
            ("flip", 1), ("preserve", 0), ("preserve", 0),
        ]
        roles = ["b", "e_bad", "d3", "d4", "u_star", "d1", "d2"]

    elif regime == "R1_ErasingSync_Stabilizer":
        # Strongly connected on all 10 states from ANY anchor, yet ZERO non-erasing synchronizers:
        # every non-erasing action either preserves {X_even, X_odd} or swaps X_even <-> X_odd!
        # b_r1 maps {0,2,4}->0, {6,8}->2, {1,3,5}->1, {7,9}->3 (only 3/10 states map to 0 alone,
        # while s_hard=(e_bad, b_r1) collapses all 10/10 states to {0}!).
        # u_stab fixes ONLY state 0 (1/10) and preserves parity with 2-cycles elsewhere.
        b_r1 = (0, 1, 0, 1, 0, 1, 2, 3, 2, 3)
        u_stab_t = (0, 3, 4, 1, 2, 7, 8, 5, 6, 5)
        d_swap = (1, 0, 3, 2, 5, 4, 7, 6, 1, 0)  # swaps even <-> odd, non-inv (8,9 missing)
        d3_t = (0, 1, 4, 3, 2, 7, 8, 5, 6, 1)
        trans_raw = [b_r1, e_bad_t, d_swap, d3_t, u_stab_t, d1_t, d2_t]
        ch_raw = [
            ("preserve", 0), ("erase", 0), ("preserve", 0), ("preserve", 0),
            ("flip", 1), ("preserve", 0), ("preserve", 0),
        ]
        roles = ["b", "e_bad", "d_swap", "d3", "u_star", "d1", "d2"]

    elif regime == "R2_PreservingSync_EvenDerang":
        f_c1 = 1 if (seed % 2 == 1) else 0
        d3_t = (0, 1, 4, 3, 2, 7, 8, 5, 6, 1)
        trans_raw = [b_t, d3_t, c1_t, c2_t, u_even_t, d1_t, d2_t]
        ch_raw = [
            ("preserve", 0),
            ("preserve", 0),
            ("flip", f_c1) if f_c1 else ("preserve", 0),
            ("preserve", 0),
            ("flip", 1),
            ("preserve", 0),
            ("preserve", 0),
        ]
        roles = ["b", "d3", "c1", "c2", "u_star", "d1", "d2"]

    elif regime == "R3a_SamenessTrap_Disjoint":
        # Shorter s_hard = (e_bad, b_disj) [len 2, erases q, maps X -> {0}]
        # Action-DISJOINT longer s_soft = (c1_disj, c2_disj, b2_disj) [len 3, preserves q, maps X -> {0}]
        b_disj = (0, 5, 0, 5, 0, 5, 1, 5, 3, 5)        # {0,2,4}->0, 6->1, 8->3, odds->5
        b2_disj = (1, 3, 1, 3, 3, 3, 0, 3, 0, 3)       # {6,8}->0, {0,2}->1, rest->3
        c1_disj = (6, 0, 8, 1, 6, 0, 8, 1, 6, 8)       # image {0,1,6,8}
        c2_disj = (6, 8, 1, 3, 5, 1, 6, 3, 8, 5)       # {0,1,6,8}->{6,8}, rest->{1,3,5}
        trans_raw = [b_disj, e_bad_t, c1_disj, c2_disj, b2_disj, u_even_t, d1_t]
        ch_raw = [
            ("preserve", 0), ("erase", 0), ("preserve", 0), ("preserve", 0),
            ("preserve", 0), ("flip", 1), ("preserve", 0),
        ]
        roles = ["b", "e_bad", "c1", "c2", "b2", "u_star", "d1"]

    elif regime == "R3b_SamenessTrap_SharedAction":
        # Ironclad {P0, P1} block invariant: P0 = {0,4,8,1,5}, P1 = {2,6,3,7,9}.
        # EVERY action a != b either preserves {P0, P1} or swaps P0 <-> P1!
        # Therefore ZERO synchronizers exist in A \ {b} (FullSupportBan banning {e_bad, b} is provably stuck!).
        # Meanwhile single-action exclusion A \ {e_bad} preserves b and immediately synthesizes s_soft=(c1,c2,b)!
        b_sh = (0, 4, 0, 6, 4, 4, 6, 6, 4, 6)          # ONLY action merging P0 & P1: {0,2}->0, rest->{4,6}
        e_sh = (0, 0, 2, 2, 0, 0, 2, 2, 0, 2)          # P0->0, P1->2 => (e_sh, b_sh) -> {0} (len 2, erases!)
        c1_sh = (4, 0, 6, 6, 0, 4, 2, 2, 4, 6)         # P0->{0,4}, P1->{2,6}
        c2_sh = (0, 4, 2, 6, 0, 4, 2, 6, 4, 6)         # {0,4}->0, {8,1,5}->4, {2,6}->2, {3,7,9}->6 => c1·c2·b->{0}!
        u_sh = (4, 0, 6, 7, 8, 0, 3, 2, 1, 2)          # 4-cycles 0->4->8->1->0 (5->0), 2->6->3->7->2 (9->2), non-inv!
        d1_sh = (5, 4, 9, 7, 8, 4, 3, 6, 1, 6)         # preserves {P0,P1}, reaches 5,9, non-inv (0,2 missing)
        dswap_sh = (2, 7, 0, 8, 6, 9, 4, 1, 3, 0)      # swaps P0 <-> P1, strongly connects all 10 states, non-inv (5 missing)
        trans_raw = [b_sh, e_sh, c1_sh, c2_sh, u_sh, d1_sh, dswap_sh]
        ch_raw = [
            ("preserve", 0), ("erase", 0), ("preserve", 0), ("preserve", 0),
            ("flip", 1), ("preserve", 0), ("preserve", 0),
        ]
        roles = ["b", "e_bad", "c1", "c2", "u_star", "d1", "d_swap"]

    elif regime in ("R4_Bipartite_2ReadNull", "R4_3ReadSyzygy"):
        d3_t = (0, 1, 4, 3, 2, 7, 8, 5, 6, 1)
        u_even2_t = (3, 0, 1, 2, 7, 4, 5, 6, 3, 6)
        trans_raw = [b_t, e_bad_t, d3_t, u_even2_t, u_even_t, d1_t, d2_t]
        ch_raw = [
            ("preserve", 0), ("erase", 0), ("preserve", 0), ("flip", 1),
            ("flip", 1), ("preserve", 0), ("preserve", 0),
        ]
        roles = ["b", "e_bad", "d3", "u_star2", "u_star", "d1", "d2"]
        if regime == "R4_3ReadSyzygy":
            while True:
                cand = sample_nonzero_iota(n, mask_bits, rng)
                v2 = cand[0] ^ cand[1]
                if v2 != 0 and v2 not in cand[:2] and v2 not in cand[3:]:
                    cand[2] = v2
                    iota = cand
                    break

    else:
        raise ValueError(f"Unknown regime {regime}")

    t_perm, c_perm, role_map = permute_world_actions(trans_raw, ch_raw, rng, roles)
    w = IrreversibleAutomatonWorld(
        trans=t_perm,
        channels=c_perm,
        theta=theta,
        iota=iota,
        mask_bits=mask_bits,
        eta=eta,
        h1=h1,
        anchor=anchor,
        rng=rng,
        use_mask=use_mask,
    )
    assert w.oracle_is_all_noninvertible(), f"Regime {regime} has an invertible action!"
    return w, role_map


# ============================================================================
# Statistical Primitives: Tri-State Cached Boundary E-Process & Calibrated SR
# ============================================================================

class TriStateVerifier:
    """
    Boundary e-process verifier for a binary probe d in {0, 1}:
      - high: H1 p >= c_hi (0.70) vs H0 p <= 0.50 (thresh_hi = 400.0 => per-probe FP <= 0.0025)
      - low:  H1 p <= c_lo (0.30) vs H0 p >= 0.50 (thresh_lo = 80.0  => per-probe FP <= 0.0125)
    Includes single-pass epoch caching so no probe is verified twice in the same epoch.
    """

    def __init__(
        self,
        c_hi: float = 0.70,
        c_lo: float = 0.30,
        thresh_hi: float = 1000.0,
        thresh_lo: float = 400.0,
        max_eps: int = 160,
    ):
        self.c_hi = c_hi
        self.c_lo = c_lo
        self.thresh_hi = thresh_hi
        self.thresh_lo = thresh_lo
        self.max_eps = max_eps
        self.cache: dict[Any, tuple[str, float, int]] = {}
        self.total_verifications = 0
        self.duplicate_attempts = 0
        self.dropped_highs = 0

    def clear_cache(self) -> None:
        self.cache.clear()

    def verify_2read(
        self,
        world: IrreversibleAutomatonWorld,
        prefix: tuple[int, ...],
        suffix: tuple[int, ...],
        use_cache: bool = True,
    ) -> tuple[str, float, int]:
        key = (prefix, suffix)
        if use_cache and key in self.cache:
            return self.cache[key]
        if key in self.cache:
            self.duplicate_attempts += 1

        self.total_verifications += 1
        e_hi = 1.0
        e_lo = 1.0
        ones = 0
        verdict = "inconclusive"
        n_eps = 0
        segments = (prefix, suffix)
        hi_1 = self.c_hi / 0.50
        hi_0 = (1.0 - self.c_hi) / 0.50
        lo_1 = self.c_lo / 0.50
        lo_0 = (1.0 - self.c_lo) / 0.50

        for step in range(1, self.max_eps + 1):
            y1, y2 = world.w2_schedule(segments)
            d = y1 ^ y2
            ones += d
            n_eps = step
            e_hi *= hi_1 if d == 1 else hi_0
            e_lo *= lo_1 if d == 1 else lo_0
            if e_hi >= self.thresh_hi:
                verdict = "high"
                break
            if e_lo >= self.thresh_lo:
                verdict = "low"
                break

        res = (verdict, ones / max(1, n_eps), n_eps)
        if use_cache:
            self.cache[key] = res
        return res

    def verify_single_read(
        self,
        world: IrreversibleAutomatonWorld,
        word: tuple[int, ...],
    ) -> tuple[str, float, int]:
        """For NoMask-Direct 1-read comparison y_1 ^ y_0 -> uses ((), word)."""
        return self.verify_2read(world, (), word, use_cache=True)


class CalibratedSRMonitor:
    """
    Shiryaev-Roberts monitor for an active high probe:
      R_t = (1 + R_{t-1}) * L_t,
      L_t = (0.50 / c_hi) if d_t == 1 else (0.50 / (1 - c_hi)).
    Calibrated boundary: c_hi = 0.70 gives E_p[L] <= 1 for all p >= 0.70
    (at eta=0.15, p=0.745 => E[L] = 67/70 = 0.9571 < 1).
    Study 45 bug comparison: c_hi = 0.78 gives E_{0.745}[L] = 907/858 = 1.0571 > 1.
    """

    def __init__(self, c_hi: float = 0.70, threshold: float = 300.0):
        self.c_hi = c_hi
        self.threshold = threshold
        self.R = 0.0
        self.alarms = 0

    def reset(self) -> None:
        self.R = 0.0

    def update(self, d: int) -> bool:
        lr = (0.50 / self.c_hi) if d == 1 else (0.50 / (1.0 - self.c_hi))
        self.R = (1.0 + self.R) * lr
        if self.R >= self.threshold:
            self.alarms += 1
            self.R = 0.0
            return True
        return False


# ============================================================================
# Compact Labeled Automaton Model & Synchronizer Builders
# ============================================================================

class LabeledTransitionModel:
    """
    Compact O(K |X_hat|) labeled transition table keeping parallel action labels
    even when two actions have identical visible transitions.
    """

    def __init__(self, num_actions: int):
        self.num_actions = num_actions
        self.states: list[int] = []
        self.trans: dict[tuple[int, int], int] = {}
        self.access_word: dict[int, tuple[int, ...]] = {}

    def num_states(self) -> int:
        return len(self.states)

    def apply_word(self, s: int, word: tuple[int, ...]) -> int | None:
        cur = s
        for a in word:
            nxt = self.trans.get((cur, a))
            if nxt is None:
                return None
            cur = nxt
        return cur

    def image_of_all(self, word: tuple[int, ...]) -> frozenset[int] | None:
        out: set[int] = set()
        for s in self.states:
            ns = self.apply_word(s, word)
            if ns is None:
                return None
            out.add(ns)
        return frozenset(out)

    def is_complete(self) -> bool:
        if not self.states:
            return False
        for s in self.states:
            for a in range(self.num_actions):
                if (s, a) not in self.trans:
                    return False
        return True

    def learn_fixed_anchor_bijective(self, world: IrreversibleAutomatonWorld) -> None:
        """BFS state discovery in fixed-anchor bijective World 1."""
        s0 = world.w1_terminal(())
        self.states = [s0]
        self.access_word = {s0: ()}
        q: collections.deque[int] = collections.deque([s0])
        seen = {s0}
        while q:
            s = q.popleft()
            aw = self.access_word[s]
            for a in range(self.num_actions):
                ns = world.w1_terminal(aw + (a,))
                self.trans[(s, a)] = ns
                if ns not in seen:
                    seen.add(ns)
                    self.states.append(ns)
                    self.access_word[ns] = aw + (a,)
                    q.append(ns)

    def learn_anchorless_bijective(
        self,
        world: IrreversibleAutomatonWorld,
        patience: int = 80,
        max_episodes: int = 2000,
    ) -> dict[str, int]:
        """
        Anchorless random-start World 1 learning (bijective visible start symbol):
        Queries 1-action episodes prioritizing actions with fewest observed start states,
        stopping once every observed (s, a) is covered AND no new symbol appears for `patience` episodes.
        """
        seen_states: set[int] = set()
        action_covered: list[set[int]] = [set() for _ in range(self.num_actions)]
        since_new_state = 0
        eps = 0

        while eps < max_episodes:
            # Pick action with smallest coverage (ties broken cyclically)
            a = min(range(self.num_actions), key=lambda i: (len(action_covered[i]), (i + eps) % self.num_actions))
            s0, s1 = world.w1_anchorless_episode((a,))
            eps += 1
            new_s = False
            if s0 not in seen_states:
                seen_states.add(s0)
                new_s = True
            if s1 not in seen_states:
                seen_states.add(s1)
                new_s = True
            self.trans[(s0, a)] = s1
            action_covered[a].add(s0)
            if new_s:
                since_new_state = 0
            else:
                since_new_state += 1

            all_cov = all(len(action_covered[i]) == len(seen_states) for i in range(self.num_actions))
            if all_cov and since_new_state >= patience and len(seen_states) > 0:
                break

        self.states = sorted(seen_states)
        return {"episodes": eps, "discovered_states": len(self.states)}

    def learn_aliased_instantaneous(self, world: IrreversibleAutomatonWorld) -> None:
        """Naive baseline: merges states purely by instantaneous sensor symbol h1(x)."""
        self.learn_fixed_anchor_bijective(world)

    def learn_aliased_contextual_refinement(
        self,
        world: IrreversibleAutomatonWorld,
        max_probe_len: int = 3,
    ) -> dict[str, int]:
        """
        Active suffix-splitting (L*-style Moore observation table) for coarse/aliased fixed-anchor World 1.
        Zero oracle access: uses only w1_terminal(prefix + suffix), maintaining closedness & consistency
        plus bounded suffix probes up to max_probe_len to expose hidden distinctions.
        """
        query_cache: dict[tuple[int, ...], int] = {}

        def ask(word: tuple[int, ...]) -> int:
            if word not in query_cache:
                query_cache[word] = world.w1_terminal(word)
            return query_cache[word]

        S: list[tuple[int, ...]] = [()]
        E: list[tuple[int, ...]] = [()]

        def row(u: tuple[int, ...]) -> tuple[int, ...]:
            return tuple(ask(u + e) for e in E)

        # Seed short distinguishing suffixes systematically (length 1) plus consistency splitting
        # First run closed + consistent loop, then probe length-1..2 extensions for residual splits
        for round_idx in range(20):
            changed = True
            while changed:
                changed = False
                # 1. Closedness
                s_rows = {row(u): u for u in S}
                for u in list(S):
                    for a in range(self.num_actions):
                        ua = u + (a,)
                        r_ua = row(ua)
                        if r_ua not in s_rows:
                            S.append(ua)
                            s_rows[r_ua] = ua
                            changed = True
                # 2. Consistency
                # Group prefixes in S + S·A by row? In Moore L*, check pairs in S with same row
                for i in range(len(S)):
                    for j in range(i + 1, len(S)):
                        if row(S[i]) == row(S[j]):
                            for a in range(self.num_actions):
                                for e in list(E):
                                    if ask(S[i] + (a,) + e) != ask(S[j] + (a,) + e):
                                        ne = (a,) + e
                                        if ne not in E:
                                            E.append(ne)
                                            changed = True
                                            break
                                if changed:
                                    break
                        if changed:
                            break
                    if changed:
                        break

            # 3. Check bounded counterexamples: compare representative rep(u·a) vs u·a under short suffixes
            s_rows = {}
            for u in S:
                r_u = row(u)
                if r_u not in s_rows:
                    s_rows[r_u] = u

            found_split = False
            suffix_stages: list[list[tuple[int, ...]]] = [[(a,) for a in range(self.num_actions)]]
            if max_probe_len >= 2:
                suffix_stages.append(
                    [(a1, a2) for a1 in range(self.num_actions) for a2 in range(self.num_actions)]
                )
            for stage in suffix_stages:
                for u in list(s_rows.values()):
                    for a in range(self.num_actions):
                        ua = u + (a,)
                        rep = s_rows[row(ua)]
                        if rep == ua:
                            continue
                        for suf in stage:
                            if suf in E:
                                continue
                            if ask(ua + suf) != ask(rep + suf):
                                E.append(suf)
                                found_split = True
                                break
                        if found_split:
                            break
                    if found_split:
                        break
                if found_split:
                    break
            if not found_split:
                break

        # Build quotient transition table from distinct rows
        unique_rows: dict[tuple[int, ...], int] = {}
        rep_of: dict[int, tuple[int, ...]] = {}
        for u in S:
            r_u = row(u)
            if r_u not in unique_rows:
                sid = len(unique_rows)
                unique_rows[r_u] = sid
                rep_of[sid] = u
        self.states = list(range(len(unique_rows)))
        self.access_word = rep_of
        self.trans = {}
        for sid, u in rep_of.items():
            for a in range(self.num_actions):
                r_ua = row(u + (a,))
                self.trans[(sid, a)] = unique_rows[r_ua]
        return {"quotient_states": len(self.states), "suffixes": len(E), "queries": len(query_cache)}


def synthesize_synchronizer(
    model: LabeledTransitionModel,
    allowed_actions: tuple[int, ...],
    max_bfs_nodes: int = 3000,
    max_bfs_depth: int = 8,
) -> tuple[tuple[int, ...] | None, int | None, str, int]:
    """
    Attempts bounded-node subset BFS for a shortest synchronizing word on `model`
    over `allowed_actions`. If the BFS node cap is reached, falls back to polynomial
    O(K |X|^3) greedy pair-merging.
    Returns: (word, target_state, method, peak_search_bytes)
    """
    if not model.states or not allowed_actions:
        return None, None, "none", 0

    start = frozenset(model.states)
    if len(start) == 1:
        st = next(iter(start))
        return (), st, "trivial", deep_bytes(start)

    # 1. Bounded subset BFS
    visited: set[frozenset[int]] = {start}
    q: collections.deque[tuple[frozenset[int], tuple[int, ...]]] = collections.deque([(start, ())])
    peak_bytes = deep_bytes((visited, q))
    hit_cap = False

    while q:
        cur, word = q.popleft()
        if len(word) >= max_bfs_depth:
            continue
        for a in allowed_actions:
            nxt_set: set[int] = set()
            valid = True
            for s in cur:
                ns = model.trans.get((s, a))
                if ns is None:
                    valid = False
                    break
                nxt_set.add(ns)
            if not valid:
                continue
            nxt = frozenset(nxt_set)
            nword = word + (a,)
            if len(nxt) == 1:
                peak_bytes = max(peak_bytes, deep_bytes((visited, q, nxt, nword)))
                return nword, next(iter(nxt)), "subset_bfs", peak_bytes
            if nxt not in visited:
                if len(visited) >= max_bfs_nodes:
                    hit_cap = True
                    break
                visited.add(nxt)
                q.append((nxt, nword))
        if hit_cap:
            break
    peak_bytes = max(peak_bytes, deep_bytes((visited, q)))

    if not hit_cap:
        # Exhausted subset graph up to max_bfs_depth; try pair-merging in case shortest > max_bfs_depth
        pass

    # 2. Polynomial pair-merging fallback O(K |X|^3)
    states = list(model.states)
    # Build inverse edges on unordered pairs {u, v} (u < v)
    pair_merge_word: dict[tuple[int, int], tuple[int, ...]] = {}
    rev_pairs: dict[tuple[int, int], list[tuple[tuple[int, int], int]]] = collections.defaultdict(list)
    pq: collections.deque[tuple[int, int]] = collections.deque()

    for i in range(len(states)):
        for j in range(i + 1, len(states)):
            u, v = states[i], states[j]
            p = (u, v) if u < v else (v, u)
            for a in allowed_actions:
                nu = model.trans.get((u, a))
                nv = model.trans.get((v, a))
                if nu is None or nv is None:
                    continue
                if nu == nv:
                    if p not in pair_merge_word:
                        pair_merge_word[p] = (a,)
                        pq.append(p)
                else:
                    np = (nu, nv) if nu < nv else (nv, nu)
                    rev_pairs[np].append((p, a))

    while pq:
        cur_p = pq.popleft()
        w_cur = pair_merge_word[cur_p]
        for prev_p, a in rev_pairs.get(cur_p, ()):
            if prev_p not in pair_merge_word:
                pair_merge_word[prev_p] = (a,) + w_cur
                pq.append(prev_p)

    peak_bytes = max(peak_bytes, deep_bytes((pair_merge_word, rev_pairs, pq)))

    # Greedily merge active set
    active = set(states)
    full_word: list[int] = []
    guard = 0
    while len(active) > 1 and guard < len(states) + 2:
        guard += 1
        alist = sorted(active)
        # Pick shortest merging word among active pairs
        best_w: tuple[int, ...] | None = None
        for i in range(len(alist)):
            for j in range(i + 1, len(alist)):
                p = (alist[i], alist[j])
                w_p = pair_merge_word.get(p)
                if w_p is not None and (best_w is None or len(w_p) < len(best_w)):
                    best_w = w_p
        if best_w is None:
            return None, None, "unmergeable", peak_bytes
        full_word.extend(best_w)
        new_active: set[int] = set()
        for s in active:
            ns = model.apply_word(s, best_w)
            if ns is None:
                return None, None, "incomplete", peak_bytes
            new_active.add(ns)
        active = new_active

    if len(active) == 1:
        return tuple(full_word), next(iter(active)), "pair_merge", peak_bytes
    return None, None, "failed", peak_bytes


# ============================================================================
# Autonomous Observer: QuotientSyncAgent (ONE Agent, ZERO Harness Dispatch)
# ============================================================================

class QuotientSyncAgent:
    """
    Single autonomous observer for irreversible worlds:
      - Learns compact O(K |X_hat|) labeled transition model M_hat in World 1.
      - Autonomously synthesizes synchronizers, tests BOTH Template A (Reset-Then-Primitive)
        and Template B (Self-Sandwich + u-Sandwich) with single-pass caching.
      - On low-only / non-informative failure, autonomously splits yesterday's equivalence class
        via single-action exclusion (default), full-support ban (ablation), or bounded word
        enumeration (Model-Enum-SameBudget baseline).
      - Maintains strict 3-field epistemic state: alarm, probe_health, law_est (None vs 1).
    """

    def __init__(
        self,
        num_actions: int,
        resynth_mode: str = "single_action_exclusion",
        # "single_action_exclusion" | "full_support_ban" | "dedup_1witness" | "model_enum"
        schema_mode: str = "both",  # "both" | "primitive_only" | "sandwich_only"
        witness_budget: int = 6,
        c_hi: float = 0.70,
        sr_threshold: float = 1000.0,
    ):
        self.num_actions = num_actions
        self.resynth_mode = resynth_mode
        self.schema_mode = schema_mode
        self.witness_budget = witness_budget
        self.model = LabeledTransitionModel(num_actions)
        self.verifier = TriStateVerifier(c_hi=c_hi, c_lo=0.30, thresh_hi=1000.0, thresh_lo=400.0, max_eps=160)
        self.sr = CalibratedSRMonitor(c_hi=c_hi, threshold=sr_threshold)

        # Active state & 3-field epistemic separation
        self.alarm: bool = False
        self.probe_health: str = "uncalibrated"
        self.law_est: int | None = None
        self.law_est_if_channel_stationary: int | None = None
        self.active_probe: tuple[tuple[int, ...], tuple[int, ...]] | None = None
        self.active_schema: str | None = None
        self.active_sync: tuple[int, ...] | None = None
        self.witnesses_tried: int = 0
        self.candidates_tested: int = 0
        self.peak_search_bytes: int = 0
        self.retained_model_bytes: int = 0
        self.failed_syncs: list[tuple[int, ...]] = []
        self.resynth_count: int = 0

    def learn_world1(
        self,
        world: IrreversibleAutomatonWorld,
        w1_mode: str = "fixed_bijective",
    ) -> dict[str, int]:
        info: dict[str, int] = {}
        if w1_mode == "fixed_bijective":
            self.model.learn_fixed_anchor_bijective(world)
            info["states"] = self.model.num_states()
        elif w1_mode == "anchorless_bijective":
            info = self.model.learn_anchorless_bijective(world)
        elif w1_mode == "aliased_instantaneous":
            self.model.learn_aliased_instantaneous(world)
            info["states"] = self.model.num_states()
        elif w1_mode == "aliased_contextual":
            info = self.model.learn_aliased_contextual_refinement(world)
        else:
            raise ValueError(f"Unknown w1_mode {w1_mode}")
        self.retained_model_bytes = deep_bytes(self.model)
        return info

    def _test_witness(
        self,
        world: IrreversibleAutomatonWorld,
        sync_word: tuple[int, ...],
        target_state: int,
    ) -> tuple[bool, str, tuple[tuple[int, ...], tuple[int, ...]] | None, bool]:
        """
        Tests Template A (Reset-Then-Primitive) and Template B (Self-Sandwich + u-Sandwich)
        for a single synchronizer `sync_word` landing at `target_state`.
        Returns (found_high, schema_name, probe, any_low_seen).
        """
        any_low = False
        # Template A: Reset-Then-Primitive (for primitives u fixing target_state)
        if self.schema_mode in ("both", "primitive_only"):
            for u in range(self.num_actions):
                if self.model.trans.get((target_state, u)) == target_state:
                    self.candidates_tested += 1
                    verdict, _, _ = self.verifier.verify_2read(world, sync_word, (u,))
                    if verdict == "high":
                        return True, "Reset-Then-Primitive", (sync_word, (u,)), any_low
                    if verdict == "low":
                        any_low = True

        # Template B: Reset-Sandwich (self-sandwich first, then u-sandwich for all u)
        if self.schema_mode in ("both", "sandwich_only"):
            # Self-sandwich catches f_s = 1 (prevents f_u = f_s = 1 cancellation!)
            self.candidates_tested += 1
            verdict, _, _ = self.verifier.verify_2read(world, sync_word, sync_word)
            if verdict == "high":
                return True, "Reset-Sandwich-Self", (sync_word, sync_word), any_low
            if verdict == "low":
                any_low = True

            for u in range(self.num_actions):
                suf = (u,) + sync_word
                self.candidates_tested += 1
                verdict, _, _ = self.verifier.verify_2read(world, sync_word, suf)
                if verdict == "high":
                    return True, "Reset-Sandwich-U", (sync_word, suf), any_low
                if verdict == "low":
                    any_low = True

        return False, "none", None, any_low

    def _generate_candidate_witnesses(
        self,
        avoid_words: list[tuple[int, ...]] | None = None,
    ) -> list[tuple[tuple[int, ...], int]]:
        """
        Generates up to `self.witness_budget` distinct synchronizers according to `resynth_mode`.
        Note: for `single_action_exclusion`, exclusion sets are driven dynamically after a witness fails.
        """
        all_acts = tuple(range(self.num_actions))
        s1, st1, _, pb = synthesize_synchronizer(self.model, all_acts)
        self.peak_search_bytes = max(self.peak_search_bytes, pb)
        if s1 is None or st1 is None:
            return []
        if self.resynth_mode == "dedup_1witness":
            return [(s1, st1)]

        if self.resynth_mode == "model_enum":
            # Same-model bounded BFS word enumerator (distinct synchronizing words in shortest-length order)
            found: list[tuple[tuple[int, ...], int]] = []
            seen_w: set[tuple[int, ...]] = set()
            q: collections.deque[tuple[frozenset[int], tuple[int, ...]]] = collections.deque(
                [(frozenset(self.model.states), ())]
            )
            max_len = 5
            expanded = 0
            max_exp = 6000
            while q and len(found) < self.witness_budget and expanded < max_exp:
                cur, w = q.popleft()
                expanded += 1
                if len(w) >= max_len:
                    continue
                for a in all_acts:
                    nxt = frozenset(self.model.trans[(s, a)] for s in cur if (s, a) in self.model.trans)
                    if not nxt:
                        continue
                    nw = w + (a,)
                    if len(nxt) == 1:
                        if nw not in seen_w:
                            seen_w.add(nw)
                            found.append((nw, next(iter(nxt))))
                            if len(found) >= self.witness_budget:
                                break
                    else:
                        q.append((nw if False else nxt, nw))
            self.peak_search_bytes = max(self.peak_search_bytes, deep_bytes((found, seen_w, q)))
            return found

        return [(s1, st1)]

    def calibrate_world2(
        self,
        world: IrreversibleAutomatonWorld,
        initial_banned: set[int] | None = None,
    ) -> dict[str, Any]:
        """
        Autonomous calibration & witness re-synthesis in World 2.
        """
        self.verifier.clear_cache()
        self.sr.reset()
        self.alarm = False
        self.active_probe = None
        self.active_schema = None
        self.active_sync = None
        self.witnesses_tried = 0
        self.candidates_tested = 0
        any_low_global = False
        tried_syncs: set[tuple[int, ...]] = set()

        all_acts = tuple(range(self.num_actions))
        init_ban = frozenset(initial_banned) if initial_banned else frozenset()

        if self.resynth_mode in ("dedup_1witness", "model_enum"):
            # Dedup-1Witness (discards M_hat after caching 1 sync) or Model-Enum-SameBudget
            cands = self._generate_candidate_witnesses()
            if self.resynth_mode == "dedup_1witness":
                # Simulate discarding transition table after caching single synchronizer
                cached_bytes = deep_bytes(cands)
                self.retained_model_bytes = cached_bytes
            for sw, st in cands:
                if sw in tried_syncs:
                    continue
                tried_syncs.add(sw)
                self.witnesses_tried += 1
                ok, sname, probe, had_low = self._test_witness(world, sw, st)
                any_low_global = any_low_global or had_low
                if ok and probe is not None:
                    self.active_probe = probe
                    self.active_schema = sname
                    self.active_sync = sw
                    self.probe_health = "active_high"
                    self.law_est = 1
                    self.law_est_if_channel_stationary = 1
                    return {"identified": True, "schema": sname, "witnesses_tried": self.witnesses_tried}
        else:
            # Dynamic exclusion search on retained M_hat:
            # - "single_action_exclusion": BFS over excluded-action sets (size 0, then 1 action from failed sync, then 2)
            # - "full_support_ban": bans ALL actions in failed sync at once (ablation!)
            ban_queue: collections.deque[frozenset[int]] = collections.deque([init_ban])
            seen_bans: set[frozenset[int]] = {init_ban}

            while ban_queue and self.witnesses_tried < self.witness_budget:
                banned = ban_queue.popleft()
                allowed = tuple(a for a in all_acts if a not in banned)
                sw, st, _, pb = synthesize_synchronizer(self.model, allowed)
                self.peak_search_bytes = max(self.peak_search_bytes, pb, deep_bytes((ban_queue, seen_bans, tried_syncs)))
                if sw is None or st is None:
                    continue
                if sw in tried_syncs:
                    continue
                tried_syncs.add(sw)
                self.witnesses_tried += 1
                ok, sname, probe, had_low = self._test_witness(world, sw, st)
                any_low_global = any_low_global or had_low
                if ok and probe is not None:
                    self.active_probe = probe
                    self.active_schema = sname
                    self.active_sync = sw
                    self.probe_health = "active_high"
                    self.law_est = 1
                    self.law_est_if_channel_stationary = 1
                    return {"identified": True, "schema": sname, "witnesses_tried": self.witnesses_tried}

                # Witness failed -> autonomously split yesterday's equivalence class!
                self.failed_syncs.append(sw)
                if len(self.failed_syncs) > 16:
                    self.failed_syncs = self.failed_syncs[-16:]

                if self.resynth_mode == "full_support_ban":
                    nb = banned | frozenset(sw)
                    if nb not in seen_bans:
                        seen_bans.add(nb)
                        ban_queue.append(nb)
                else:
                    # Single-action exclusion: exclude 1 action at a time from sw (preserves shared benign actions!)
                    if len(banned) < 2:
                        for a in dict.fromkeys(sw):
                            nb = banned | frozenset([a])
                            if nb not in seen_bans:
                                seen_bans.add(nb)
                                ban_queue.append(nb)

        # Honest abstention: never falsely set law_est = 0 without channel-stationarity proof!
        self.probe_health = "unidentified_low_only" if any_low_global else "unidentified_no_closure"
        self.law_est = None
        self.law_est_if_channel_stationary = None
        return {"identified": False, "schema": "none", "witnesses_tried": self.witnesses_tried}

    def step_monitor_and_revise(
        self,
        world: IrreversibleAutomatonWorld,
        allow_autonomous_resynth: bool = True,
    ) -> dict[str, Any]:
        """
        Runs 1 fresh monitoring episode on the active high probe.
        If calibrated SR monitor alarms:
          1. Re-verifies active probe (fresh uncached check).
          2. Sets `probe_health` accurately (`active_high`, `dropped_to_low`, or `lost_closure`).
          3. If degraded and `allow_autonomous_resynth`, autonomously re-synthesizes an alternative
             witness from retained M_hat excluding actions of the failed sync (ZERO harness dispatch!).
          4. If all alternatives also yield low/no-high, sets `law_est = None` (honest abstention!),
             recording `law_est_if_channel_stationary = 0` separately only when `dropped_to_low`.
        """
        if self.active_probe is None:
            return {"alarm": False, "health": self.probe_health, "law_est": self.law_est, "resynth": False}

        p, w = self.active_probe
        y1, y2 = world.w2_schedule((p, w))
        d = y1 ^ y2
        fired = self.sr.update(d)
        if not fired:
            return {"alarm": False, "health": self.probe_health, "law_est": self.law_est, "resynth": False}

        self.alarm = True
        # Fresh single-pass audit of the active probe
        self.verifier.clear_cache()
        verdict, _, _ = self.verifier.verify_2read(world, p, w, use_cache=True)
        if verdict == "high":
            self.probe_health = "active_high"
            self.law_est = 1
            self.law_est_if_channel_stationary = 1
            return {"alarm": True, "health": "active_high", "law_est": 1, "resynth": False}

        # Active probe genuinely degraded!
        degraded_health = "dropped_to_low" if verdict == "low" else "lost_closure"
        self.probe_health = degraded_health
        self.law_est = None
        self.law_est_if_channel_stationary = 0 if degraded_health == "dropped_to_low" else None
        old_sync = self.active_sync

        if not allow_autonomous_resynth:
            return {"alarm": True, "health": degraded_health, "law_est": None, "resynth": False}

        # Autonomous re-synthesis excluding one action at a time from old_sync (keeping old_sync cached!)
        self.resynth_count += 1
        all_acts = tuple(range(self.num_actions))
        tried_syncs: set[tuple[int, ...]] = {old_sync} if old_sync is not None else set()
        ban_queue: collections.deque[frozenset[int]] = collections.deque()
        seen_bans: set[frozenset[int]] = set()

        if old_sync is not None:
            for a in dict.fromkeys(old_sync):
                bset = frozenset([a])
                seen_bans.add(bset)
                ban_queue.append(bset)
        else:
            ban_queue.append(frozenset())

        tried_here = 0
        while ban_queue and tried_here < self.witness_budget:
            banned = ban_queue.popleft()
            allowed = tuple(a for a in all_acts if a not in banned)
            sw, st, _, pb = synthesize_synchronizer(self.model, allowed)
            self.peak_search_bytes = max(self.peak_search_bytes, pb, deep_bytes((ban_queue, seen_bans, tried_syncs)))
            if sw is None or st is None or sw in tried_syncs:
                continue
            tried_syncs.add(sw)
            tried_here += 1
            ok, sname, probe, _ = self._test_witness(world, sw, st)
            if ok and probe is not None:
                self.active_probe = probe
                self.active_schema = sname
                self.active_sync = sw
                self.probe_health = "active_high"
                self.law_est = 1
                self.law_est_if_channel_stationary = 1
                self.sr.reset()
                return {
                    "alarm": True,
                    "pre_resynth_health": degraded_health,
                    "health": "active_high",
                    "law_est": 1,
                    "resynth": True,
                }
            if len(banned) < 2:
                for a in dict.fromkeys(sw):
                    nb = banned | frozenset([a])
                    if nb not in seen_bans:
                        seen_bans.add(nb)
                        ban_queue.append(nb)

        # No alternative high probe found -> honest epistemic abstention!
        self.active_probe = None
        self.active_sync = None
        return {
            "alarm": True,
            "pre_resynth_health": degraded_health,
            "health": degraded_health,
            "law_est": None,
            "law_est_if_channel_stationary": self.law_est_if_channel_stationary,
            "resynth": False,
        }


# ============================================================================
# Competitive Zero-W1 & Compatibility Baselines (Requested by gpt-6.2-sol)
# ============================================================================

def run_direct_short_power_baseline(
    world: IrreversibleAutomatonWorld,
    max_power: int = 3,
) -> dict[str, Any]:
    """
    Baseline #1: 0 World-1 learning. Tests empty prefix with primitive actions u and
    odd short powers u^j (j=1, 3, ..., since f_{u^{2m}} == 0 mod 2 for binary flips).
    Catches NoMask-Direct and OddCycle-ShortPower (3-cycle u^3)!
    """
    k = world.num_actions()
    ver = TriStateVerifier(c_hi=0.70, c_lo=0.30, thresh_hi=1000.0, thresh_lo=400.0, max_eps=90)
    cands = 0
    for j in range(1, max_power + 1, 2):
        for u in range(k):
            w = (u,) * j
            cands += 1
            v, _, _ = ver.verify_2read(world, (), w)
            if v == "high":
                return {
                    "identified": True,
                    "probe": ((), w),
                    "candidates": cands,
                    "bytes": deep_bytes(ver),
                }
    return {"identified": False, "probe": None, "candidates": cands, "bytes": deep_bytes(ver)}


def run_blind_random_prefix_baseline(
    world: IrreversibleAutomatonWorld,
    seed: int,
    max_candidates: int = 24,
) -> dict[str, Any]:
    """
    Baseline #2: 0 World-1 learning. Samples random prefixes of length 2..4 to concentrate
    start distribution, and tests random primitive suffixes and prefix-sandwiches.
    """
    rng = random.Random(seed + 99991)
    k = world.num_actions()
    ver = TriStateVerifier(c_hi=0.70, c_lo=0.30, thresh_hi=1000.0, thresh_lo=400.0, max_eps=160)
    cands = 0
    for _ in range(max_candidates):
        plen = rng.choice((2, 3, 4))
        p = tuple(rng.randrange(k) for _ in range(plen))
        u = rng.randrange(k)
        suf = (u,) if (cands % 2 == 0) else ((u,) + p)
        cands += 1
        v, _, _ = ver.verify_2read(world, p, suf)
        if v == "high":
            return {"identified": True, "probe": (p, suf), "candidates": cands, "bytes": deep_bytes(ver)}
    return {"identified": False, "probe": None, "candidates": cands, "bytes": deep_bytes(ver)}


def run_repeated_read_parity_screen_baseline(
    world: IrreversibleAutomatonWorld,
    seed: int,
    sync_prefix: tuple[int, ...] | None = None,
    n_trajectories: int = 12,
    eps_per_traj: int = 180,
    include_triples: bool = True,
) -> dict[str, Any]:
    """
    Baseline #3: Repeated-read parity screening (lag-0 noise control + all read pairs +
    optional 3-read triples along fixed trajectories). Uses Bonferroni-calibrated threshold
    so null false-positive rate stays tightly controlled.
    If `sync_prefix` is None (0-W1 mode), uses random short prefixes; if provided, uses it.
    """
    rng = random.Random(seed + 77773)
    k = world.num_actions()
    # Step 1: Lag-0 repeated read noise/consistency control: ((), ())
    lag0_flips = 0
    lag0_eps = 60
    for _ in range(lag0_eps):
        y1, y2 = world.w2_schedule(((), ()))
        lag0_flips += (y1 ^ y2)
    lag0_rate = lag0_flips / lag0_eps

    # Step 2: Screen candidate trajectories (prefix + 3 primitive steps, 4 reads total)
    trajs: list[tuple[tuple[int, ...], ...]] = []
    if sync_prefix is not None:
        # After sync_prefix, read at 0, u, u^2 for each primitive u
        for u in range(k):
            trajs.append((sync_prefix, (u,), (u,)))
    else:
        for _ in range(n_trajectories):
            p = tuple(rng.randrange(k) for _ in range(rng.choice((2, 3))))
            u = rng.randrange(k)
            trajs.append((p, (u,), (u,)))

    # Calibrated e-value threshold across all tested parities (pairs + triples)
    # For 3 reads: 3 pairs + 1 triple = 4 parities per traj; c_hi = 0.65 (handles rho^3 = 0.729 -> p=0.8645!)
    c_hi = 0.65
    hi_1 = c_hi / 0.50
    hi_0 = (1.0 - c_hi) / 0.50
    thresh = 1000.0
    tested_parities = 0

    for segs in trajs:
        m = len(segs)
        masks: list[int] = []
        for i in range(m):
            for j in range(i + 1, m):
                masks.append((1 << i) | (1 << j))
        if include_triples and m >= 3:
            for i in range(m):
                for j in range(i + 1, m):
                    for l in range(j + 1, m):
                        masks.append((1 << i) | (1 << j) | (1 << l))
        e_vals = [1.0] * len(masks)
        tested_parities += len(masks)
        for _ in range(eps_per_traj):
            ys = world.w2_schedule(segs)
            for idx, jmask in enumerate(masks):
                par = 0
                for bit in range(m):
                    if (jmask >> bit) & 1:
                        par ^= ys[bit]
                e_vals[idx] *= hi_1 if par == 1 else hi_0
                if e_vals[idx] >= thresh:
                    return {
                        "identified": True,
                        "lag0_rate": lag0_rate,
                        "segs": segs,
                        "jmask": jmask,
                        "order": popcount(jmask),
                        "tested_parities": tested_parities,
                        "bytes": deep_bytes((trajs, masks, e_vals)),
                    }
    return {
        "identified": False,
        "lag0_rate": lag0_rate,
        "segs": None,
        "jmask": 0,
        "order": 0,
        "tested_parities": tested_parities,
        "bytes": deep_bytes(trajs),
    }


def run_study45_group_compatibility_control(world: IrreversibleAutomatonWorld) -> dict[str, Any]:
    """
    Compatibility control: Study 45's group-inverse closed-loop discovery in fixed-anchor World 1.
    Searches for closed loops (words returning anchor x0 -> x0) of length <= 3 and tests them as
    2-read closed-loop probes ((), loop) in World 2.
    Because actions are non-invertible without global identity loops, anchor-returning words
    fail to fix arbitrary random starts x0 in World 2!
    """
    k = world.num_actions()
    s0 = world.w1_terminal(())
    loops: list[tuple[int, ...]] = []
    for L in (1, 2, 3):
        for w in itertools.product(range(k), repeat=L):
            if world.w1_terminal(w) == s0:
                loops.append(w)
                if len(loops) >= 12:
                    break
        if len(loops) >= 12:
            break
    ver = TriStateVerifier(c_hi=0.70, c_lo=0.30, thresh_hi=1000.0, thresh_lo=400.0, max_eps=160)
    for w in loops:
        v, _, _ = ver.verify_2read(world, (), w)
        if v == "high":
            return {"identified": True, "loops_found": len(loops), "probe": ((), w), "bytes": deep_bytes((loops, ver))}
    return {"identified": False, "loops_found": len(loops), "probe": None, "bytes": deep_bytes((loops, ver))}


# ============================================================================
# Module 1: Exact Fraction Verification of Theorems 46.1 - 46.3
# ============================================================================

def run_module_1() -> None:
    print("=" * 78)
    print("MODULE 1: EXACT FRACTION & MOMENT-ORACLE VERIFICATION (THEOREMS 46.1 - 46.3)")
    print("=" * 78)

    eta_f = Fraction(1, 20)
    rho = Fraction(1) - 2 * eta_f  # 9/10
    rho2 = rho * rho               # 81/100
    rho3 = rho2 * rho              # 729/1000

    # --- [1A] Theorem 46.1(a-b): Fixed-point contrast, Template A vs B, Hard Sandwich TV=0, iota=0 leak ---
    print("\n[1A] Theorem 46.1(a-b): Contrast Identities, f_s=f_u=1 Self-Sandwich, Hard-Sandwich TV=0, iota=0 Leak")
    # Small 4-state non-invertible automaton:
    #   s_hard: all -> 0, erase
    #   s_soft: all -> 0, flip f=1
    #   u_stab: 0->0, 1->2, 2->1, 3->1, flip f=1
    #   u_der:  0->1, 1->0, 2->3, 3->2 (or non-inv 0->1,1->0,2->0,3->1), flip f=1
    trans_1a = [
        (0, 0, 0, 0),  # 0: s_hard (erase)
        (0, 0, 0, 0),  # 1: s_soft (flip f=1)
        (0, 2, 1, 1),  # 2: u_stab (fixes 0 only, flip f=1)
        (1, 0, 0, 1),  # 3: u_der  (0 fixed points, 2-cycle 0<->1, flip f=1)
    ]
    ch_1a = [("erase", 0), ("flip", 1), ("flip", 1), ("flip", 1)]
    w1a = IrreversibleAutomatonWorld(
        trans=trans_1a, channels=ch_1a, theta=1, iota=[1, 2, 4, 7], mask_bits=3,
        eta=0.05, h1=(0, 1, 2, 3), anchor=0, rng=random.Random(1), use_mask=True,
    )
    # Template A with erasing s_hard + u_stab:
    m_A_th1 = w1a.oracle_exact_transcript_moments(((0,), (2,)), theta=1, eta_frac=eta_f)[0b11]
    m_A_th0 = w1a.oracle_exact_transcript_moments(((0,), (2,)), theta=0, eta_frac=eta_f)[0b11]
    assert m_A_th1 == -rho2 and m_A_th0 == rho2
    # Template A with erasing s_hard + u_der:
    m_A_der = w1a.oracle_exact_transcript_moments(((0,), (3,)), theta=1, eta_frac=eta_f)[0b11]
    assert m_A_der == 0
    # Template B with s_soft (f_s=1) + u_der (f_u=1):
    # u-sandwich cancels (f_u ^ f_s = 0 -> +rho^2), self-sandwich detects (f_s = 1 -> -rho^2)!
    m_B_usand = w1a.oracle_exact_transcript_moments(((1,), (3, 1)), theta=1, eta_frac=eta_f)[0b11]
    m_B_self = w1a.oracle_exact_transcript_moments(((1,), (1,)), theta=1, eta_frac=eta_f)[0b11]
    assert m_B_usand == rho2 and m_B_self == -rho2
    # Template B with erasing s_hard + u_der: EXACT TV = 0 (both theta=0 and theta=1 give +rho^2!)
    m_hard_th0 = w1a.oracle_exact_transcript_moments(((0,), (3, 0)), theta=0, eta_frac=eta_f)[0b11]
    m_hard_th1 = w1a.oracle_exact_transcript_moments(((0,), (3, 0)), theta=1, eta_frac=eta_f)[0b11]
    tv_hard_sand = w1a.oracle_exact_transcript_tv(((0,), (3, 0)), eta_frac=eta_f)
    assert m_hard_th0 == rho2 and m_hard_th1 == rho2 and tv_hard_sand == 0
    # Single-read leakage contrast when iota(x_*) == 0 is allowed:
    w1a_zero = IrreversibleAutomatonWorld(
        trans=trans_1a, channels=ch_1a, theta=1, iota=[1, 0, 2, 4], mask_bits=3,
        eta=0.05, h1=(0, 1, 2, 3), anchor=0, rng=random.Random(1), use_mask=True,
    )
    # s_hard -> 0 (q=0), u_der -> 1 (q=theta, iota(1)=0): single read at state 1 leaks theta!
    m_single_zero_th0 = w1a_zero.oracle_exact_transcript_moments(((0, 3),), theta=0, eta_frac=eta_f)[0b1]
    m_single_zero_th1 = w1a_zero.oracle_exact_transcript_moments(((0, 3),), theta=1, eta_frac=eta_f)[0b1]
    assert m_single_zero_th0 == rho and m_single_zero_th1 == -rho
    print(f"  Template A (s_hard, u_stab):    E_th1={m_A_th1}, E_th0={m_A_th0} (exact -/+rho^2 = {rho2})")
    print(f"  Template A (s_hard, u_der):     E_th1={m_A_der} (exact 0)")
    print(f"  Template B (f_s=f_u=1 cancel):  u-sandwich={m_B_usand}, self-sandwich={m_B_self} (rescued!)")
    print(f"  Hard-Sandwich (s_hard, u·s_h):  E_th0={m_hard_th0}, E_th1={m_hard_th1}, exact 2-read TV={tv_hard_sand}")
    print(f"  iota(1)=0 single-read leakage:  E_th0={m_single_zero_th0}, E_th1={m_single_zero_th1} (why iota != 0 required)")

    # --- [1B] Theorem 46.1(c): Bipartite-Coboundary 2-Read Impossibility vs 3-Cycle & 3-Read Syzygy Escapes ---
    print("\n[1B] Theorem 46.1(c): Bipartite-Coboundary 2-Read Exhaustive TV=0 vs 3-Cycle Power & 3-Read Syzygy")
    # Bipartite 4-state world: X0={0,2}, X1={1,3}
    #   0: e_hard: all->0 (in X0), erase
    #   1: u_4cyc: 0->1->2->3->0 (wait: make non-inv 6-state or 4-state: 0->1,1->2,2->3,3->0? use 5-state with tail 4->0!)
    #   5-state bipartite: X0={0,2,4}, X1={1,3}
    #   0: e_hard (all -> 0 in X0, erase)
    #   1: u_swap (0->1, 1->2, 2->3, 3->0, 4->1; swaps side! non-inv: 4 not in image! flip f=1)
    #   2: d_stay (0->2, 2->0, 4->0, 1->3, 3->1; preserves side! non-inv: 4 not in image! preserve)
    # Set iota = [1, 2, 3, 4, 5] => iota(0)^iota(1)^iota(2) = 1^2^3 = 0 (3-read syzygy!)
    w1b_bip = IrreversibleAutomatonWorld(
        trans=[(0, 0, 0, 0, 0), (1, 2, 3, 0, 1), (2, 3, 0, 1, 0)],
        channels=[("erase", 0), ("flip", 1), ("preserve", 0)],
        theta=1, iota=[1, 2, 3, 4, 5], mask_bits=3, eta=0.05,
        h1=(0, 1, 2, 3, 4), anchor=0, rng=random.Random(2), use_mask=True,
    )
    # Exhaustively check ALL non-adaptive 2-read schedules (p, w) with |p|<=2, |w|<=3 (13 * 40 = 520 schedules!)
    words_p = [w for L in range(3) for w in itertools.product(range(3), repeat=L)]
    words_w = [w for L in range(4) for w in itertools.product(range(3), repeat=L)]
    max_2read_tv = Fraction(0)
    checked_2read = 0
    for p in words_p:
        for w in words_w:
            tv = w1b_bip.oracle_exact_transcript_tv((p, w), eta_frac=eta_f)
            if tv > max_2read_tv:
                max_2read_tv = tv
            checked_2read += 1
    assert max_2read_tv == 0
    # Now check 3-read syzygy at (0, 1, 2): segs = ((0,), (1,), (1,))
    m3_th0 = w1b_bip.oracle_exact_transcript_moments(((0,), (1,), (1,)), theta=0, eta_frac=eta_f)
    m3_th1 = w1b_bip.oracle_exact_transcript_moments(((0,), (1,), (1,)), theta=1, eta_frac=eta_f)
    # Verify ALL 1-read and 2-read marginals are exact 0, while 3-read moment is +/- rho^3!
    for jmask in (0b001, 0b010, 0b100, 0b011, 0b101, 0b110):
        assert m3_th0[jmask] == 0 and m3_th1[jmask] == 0
    assert m3_th0[0b111] == rho3 and m3_th1[0b111] == -rho3
    tv_3read = w1b_bip.oracle_exact_transcript_tv(((0,), (1,), (1,)), eta_frac=eta_f)

    # Contrast: 3-cycle derangement escape (gpt-6.2-sol counterexample: a->b->c->a, d->a)
    w1b_3cyc = IrreversibleAutomatonWorld(
        trans=[(0, 0, 0, 0), (1, 2, 0, 0)],
        channels=[("erase", 0), ("flip", 1)],
        theta=1, iota=[1, 2, 4, 7], mask_bits=3, eta=0.05,
        h1=(0, 1, 2, 3), anchor=0, rng=random.Random(3), use_mask=True,
    )
    m_3cyc_u3_th0 = w1b_3cyc.oracle_exact_transcript_moments(((0,), (1, 1, 1)), theta=0, eta_frac=eta_f)[0b11]
    m_3cyc_u3_th1 = w1b_3cyc.oracle_exact_transcript_moments(((0,), (1, 1, 1)), theta=1, eta_frac=eta_f)[0b11]
    assert m_3cyc_u3_th0 == rho2 and m_3cyc_u3_th1 == -rho2
    # Pre-erasure return boundary check (referee critique): uniform q0 keeps TV=0 even on ((u,), (e,))!
    w1b_pre = IrreversibleAutomatonWorld(
        trans=[(0, 0), (1, 0)], channels=[("erase", 0), ("flip", 1)],
        theta=1, iota=[1, 2], mask_bits=2, eta=0.05, h1=(0, 1), anchor=0, rng=random.Random(4), use_mask=True,
    )
    tv_pre_unif = w1b_pre.oracle_exact_transcript_tv(((1,), (0,)), eta_frac=eta_f)
    assert tv_pre_unif == 0
    # Contrast: if q0=0 deterministically (violating uniform q0), ((u,), (e,)) at x0=1 gives q1=theta, q2=0 => TV = rho^2/2!
    tv_pre_fixed_q0 = rho2 / 2
    print(f"  Bipartite-Coboundary exhaustive 2-read ({checked_2read} schedules, |p|<=2,|w|<=3): max exact TV = {max_2read_tv}")
    print(f"  Pre-erasure return ((u,), (e,)): uniform q0 TV={tv_pre_unif} vs deterministic q0=0 TV={tv_pre_fixed_q0} (sharp hypothesis!)")
    print(f"  Bipartite 3-read syzygy (0,1,2): 1&2-read moments = 0; 3-read E_th0={m3_th0[7]}, E_th1={m3_th1[7]}, TV={tv_3read}")
    print(f"  3-cycle derangement escape (s, u^3): E_th0={m_3cyc_u3_th0}, E_th1={m_3cyc_u3_th1} (breaks 2-read null!)")

    # --- [1C] Theorem 46.2: Three Contextual Equivalences & Non-Minimal Aliased Quotient Counterexample ---
    print("\n[1C] Theorem 46.2: 3 Contextual Equivalences (Strict Nesting) & Non-Minimal Quotient Split")
    # 3-state non-invertible automaton: x0=0, h=(0,0,1), a=(0,0,0), b=(1,2,2), c=(0,2,2)
    h_3 = (0, 0, 1)
    T_3 = [(0, 0, 0), (1, 2, 2), (0, 2, 2)]  # a=0, b=1, c=2

    def run_T3(x: int, word: tuple[int, ...]) -> int:
        for act in word:
            x = T_3[act][x]
        return x

    # Immediate output from x0=0: a -> h(0)=0, b -> h(1)=0 (agree!)
    assert h_3[run_T3(0, (0,))] == h_3[run_T3(0, (1,))]
    # Suffix b splits a vs b: ab -> h(1)=0, bb -> h(2)=1 (disagree!)
    assert h_3[run_T3(0, (0, 1))] != h_3[run_T3(0, (1, 1))]
    # Single-start future equivalence from x0=0: a and c BOTH reach state 0 from x0=0,
    # so for EVERY suffix e, h(T_{a e}(0)) == h(T_{c e}(0))!
    assert run_T3(0, (0,)) == run_T3(0, (2,)) == 0
    # Two-sided contextual congruence: prefix b splits a vs c!
    # ba -> 0 (h=0), bc -> 2 (h=1)!
    assert h_3[run_T3(0, (1, 0))] != h_3[run_T3(0, (1, 2))]

    # Non-minimal aliased quotient counterexample:
    w1c_nm, rmap_nm = make_regime_world("R2_PreservingSync_EvenDerang", seed=4600, theta=1, aliased_mode="nonminimal")
    eq_idx = rmap_nm["e_q"]
    us_idx = rmap_nm["u_star"]
    m_nm_th0 = w1c_nm.oracle_exact_transcript_moments(((eq_idx,), (us_idx,)), theta=0, eta_frac=eta_f)[0b11]
    m_nm_th1 = w1c_nm.oracle_exact_transcript_moments(((eq_idx,), (us_idx,)), theta=1, eta_frac=eta_f)[0b11]
    tv_nm = w1c_nm.oracle_exact_transcript_tv(((eq_idx,), (us_idx,)), eta_frac=eta_f)
    assert m_nm_th0 == 0 and m_nm_th1 == 0 and tv_nm == 0
    print("  3-state non-invertible strict nesting verified: immediate(a,b) > ~_{x0}(a,c) > two-sided == (split by b)")
    print(f"  Non-minimal aliased quotient sync (e_q, u_star): quotient closes, physical E_th0={m_nm_th0}, E_th1={m_nm_th1}, exact 2-read TV={tv_nm}")

    # --- [1D] Theorem 46.3: Calibrated Supermartingale (c_hi=0.70 vs Study 45 c_hi=0.78) & Exact E[R_t] ---
    print("\n[1D] Theorem 46.3: Exact Stationary E[L] & E[R_t] at eta=0.15 (p=149/200=0.745)")
    p_hi_15 = Fraction(149, 200)
    for label, c_hi in [("Study45_miscal (0.78)", Fraction(78, 100)), ("Study46_calib  (0.70)", Fraction(70, 100))]:
        el = p_hi_15 * (Fraction(1, 2) / c_hi) + (1 - p_hi_15) * (Fraction(1, 2) / (1 - c_hi))
        # Exact E[R_T] without reset: sum_{k=1}^T el^k
        er_50 = sum(el ** k for k in range(1, 51))
        er_100 = sum(el ** k for k in range(1, 101))
        print(f"  {label}: E_0.745[L] = {el} ({float(el):.6f}), E[R_50] = {float(er_50):.2f}, E[R_100] = {float(er_100):.2f}")
        if c_hi == Fraction(70, 100):
            assert el == Fraction(67, 70) and el < 1
        else:
            assert el == Fraction(907, 858) and el > 1

    print("\n[MODULE 1 SUMMARY] All exact Fraction assertions PASSED (0 discrepancies).")


# ============================================================================
# Module 2: Irreversible Regimes, Simple-Baseline-Wins, & 6 Baselines
# ============================================================================

def eval_agent_on_regime(
    regime: str,
    agent_kind: str,
    seeds: range,
    theta: int = 1,
    eta: float = 0.05,
    w1_mode: str = "fixed_bijective",
    anchorless: bool = False,
    aliased_mode: str = "none",
) -> dict[str, Any]:
    n = len(seeds)
    identified = 0
    oracle_valid = 0
    wrong_id = 0
    abstained = 0
    w1_acts = w1_reads = w2_acts = w2_reads = w2_eps = 0
    witnesses_sum = cands_sum = 0
    ret_bytes_sum = peak_bytes_sum = 0
    schemas: collections.Counter[str] = collections.Counter()

    for sd in seeds:
        w, role_map = make_regime_world(
            regime=regime, seed=sd, theta=theta, eta=eta,
            anchorless=anchorless, aliased_mode=aliased_mode,
        )
        k = w.num_actions()
        probe_used: tuple[tuple[int, ...], ...] | None = None
        is_id = False

        if agent_kind in (
            "QuotientSyncAgent",
            "FullSupportBan",
            "Model-Enum-SameBudget",
            "Dedup-1Witness-Sync",
            "TemplateA-Only",
            "TemplateB-Only",
            "Instantaneous-Eq",
            "Contextual-Refine",
        ):
            rmode = {
                "QuotientSyncAgent": "single_action_exclusion",
                "FullSupportBan": "full_support_ban",
                "Model-Enum-SameBudget": "model_enum",
                "Dedup-1Witness-Sync": "dedup_1witness",
                "TemplateA-Only": "single_action_exclusion",
                "TemplateB-Only": "single_action_exclusion",
                "Instantaneous-Eq": "single_action_exclusion",
                "Contextual-Refine": "single_action_exclusion",
            }[agent_kind]
            smode = {
                "TemplateA-Only": "primitive_only",
                "TemplateB-Only": "sandwich_only",
            }.get(agent_kind, "both")
            actual_w1_mode = w1_mode
            if agent_kind == "Instantaneous-Eq":
                actual_w1_mode = "aliased_instantaneous"
            elif agent_kind == "Contextual-Refine":
                actual_w1_mode = "aliased_contextual"

            ag = QuotientSyncAgent(k, resynth_mode=rmode, schema_mode=smode, witness_budget=6)
            ag.learn_world1(w, w1_mode=actual_w1_mode)
            res = ag.calibrate_world2(w)
            is_id = bool(res["identified"])
            probe_used = ag.active_probe
            witnesses_sum += ag.witnesses_tried
            cands_sum += ag.candidates_tested
            ret_bytes_sum += ag.retained_model_bytes
            peak_bytes_sum += ag.peak_search_bytes
            if ag.active_schema:
                schemas[ag.active_schema] += 1

        elif agent_kind == "Direct-ShortPower":
            res = run_direct_short_power_baseline(w, max_power=3)
            is_id = bool(res["identified"])
            probe_used = res["probe"]
            cands_sum += res["candidates"]
            ret_bytes_sum += res["bytes"]
            peak_bytes_sum += res["bytes"]

        elif agent_kind == "Blind-RandomPrefix":
            res = run_blind_random_prefix_baseline(w, seed=sd, max_candidates=24)
            is_id = bool(res["identified"])
            probe_used = res["probe"]
            cands_sum += res["candidates"]
            ret_bytes_sum += res["bytes"]
            peak_bytes_sum += res["bytes"]

        elif agent_kind == "RepeatedRead-ParityScreen":
            res = run_repeated_read_parity_screen_baseline(w, seed=sd, sync_prefix=None, n_trajectories=12)
            is_id = bool(res["identified"])
            probe_used = res["segs"]
            cands_sum += res["tested_parities"]
            ret_bytes_sum += res["bytes"]
            peak_bytes_sum += res["bytes"]

        elif agent_kind == "RepeatedRead-AfterSync":
            # Uses learned W1 sync word + 3-read parity screen (demonstrates Theorem 46.1(c) 3-read syzygy escape!)
            ag_tmp = QuotientSyncAgent(k, resynth_mode="dedup_1witness", witness_budget=1)
            ag_tmp.learn_world1(w, w1_mode="fixed_bijective")
            sw, _, _, pb = synthesize_synchronizer(ag_tmp.model, tuple(range(k)))
            res = run_repeated_read_parity_screen_baseline(w, seed=sd, sync_prefix=sw, eps_per_traj=180, include_triples=True)
            is_id = bool(res["identified"])
            probe_used = res["segs"]
            cands_sum += res["tested_parities"]
            ret_bytes_sum += ag_tmp.retained_model_bytes
            peak_bytes_sum += max(pb, res["bytes"])
            if is_id:
                schemas[f"Order-{res['order']}"] += 1

        elif agent_kind == "Study45-GroupAgent":
            res = run_study45_group_compatibility_control(w)
            is_id = bool(res["identified"])
            probe_used = res["probe"]
            cands_sum += res["loops_found"]
            ret_bytes_sum += res["bytes"]
            peak_bytes_sum += res["bytes"]

        else:
            raise ValueError(f"Unknown agent_kind {agent_kind}")

        if is_id:
            identified += 1
            if theta == 1 and probe_used is not None and w.oracle_probe_separates_theta(probe_used):
                oracle_valid += 1
            else:
                wrong_id += 1
        else:
            abstained += 1

        st = w.oracle_stats()
        w1_acts += st["w1_actions"]
        w1_reads += st["w1_reads"]
        w2_acts += st["w2_actions"]
        w2_reads += st["w2_reads"]
        w2_eps += st["w2_episodes"]

    ci_lo, ci_hi = clopper_pearson_95(oracle_valid if theta == 1 else identified, n)
    return {
        "n": n,
        "id": identified,
        "valid": oracle_valid,
        "wrong": wrong_id,
        "abstain": abstained,
        "ci95": (ci_lo, ci_hi),
        "w1_acts": w1_acts / n,
        "w1_reads": w1_reads / n,
        "w2_acts": w2_acts / n,
        "w2_reads": w2_reads / n,
        "w2_eps": w2_eps / n,
        "wit": witnesses_sum / n,
        "cands": cands_sum / n,
        "ret_B": ret_bytes_sum / n,
        "peak_B": peak_bytes_sum / n,
        "schemas": dict(schemas),
    }


def fmt_row(label: str, r: dict[str, Any], null_mode: bool = False) -> str:
    cnt = r["id"] if null_mode else r["valid"]
    tag = "FP" if null_mode else "Valid"
    lo, hi = clopper_pearson_95(cnt, r["n"])
    return (
        f"  {label:<26s} | {tag}:{cnt:2d}/{r['n']:2d} [{lo*100:4.1f}%,{hi*100:5.1f}%] "
        f"Wr:{r['wrong']:2d} Ab:{r['abstain']:2d} | "
        f"W1a:{r['w1_acts']:6.1f} W2a:{r['w2_acts']:7.1f} W2r:{r['w2_reads']:6.1f} "
        f"Ep:{r['w2_eps']:5.1f} | RetB:{r['ret_B']:6.0f} PkB:{r['peak_B']:7.0f}"
    )


def run_module_2() -> None:
    print("\n" + "=" * 78)
    print("MODULE 2: IRREVERSIBLE SYNCHRONIZATION-ERASURE REGIMES & COMPETITIVE BASELINES")
    print("=" * 78)
    seeds = range(4600, 4620)

    # --- 2A: Simple-Baseline-Wins Controls ---
    print("\n[2A] Simple-Baseline-Wins Controls (N=20 seeds, eta=0.05)")
    for reg in ("NoMask_Direct", "OddCycle_ShortPower"):
        print(f"  -- Regime: {reg} --")
        for ag in ("Direct-ShortPower", "QuotientSyncAgent", "Blind-RandomPrefix"):
            r = eval_agent_on_regime(reg, ag, seeds, theta=1)
            print(fmt_row(ag, r))

    # --- 2B: Five Irreversible Regimes (ONE Autonomous QuotientSyncAgent vs 6 Baselines/Ablations) ---
    print("\n[2B] Five Irreversible Regimes (N=20 seeds, eta=0.05; ONE QuotientSyncAgent, ZERO harness dispatch)")
    regimes_2b = [
        ("R1_ErasingSync_Stabilizer", [
            "QuotientSyncAgent", "TemplateA-Only", "TemplateB-Only",
            "Direct-ShortPower", "Blind-RandomPrefix", "RepeatedRead-ParityScreen", "Study45-GroupAgent",
        ], False),
        ("R2_PreservingSync_EvenDerang", [
            "QuotientSyncAgent", "TemplateA-Only", "TemplateB-Only",
            "Direct-ShortPower", "Blind-RandomPrefix", "RepeatedRead-ParityScreen", "Study45-GroupAgent",
        ], False),
        ("R3a_SamenessTrap_Disjoint", [
            "QuotientSyncAgent", "FullSupportBan", "Model-Enum-SameBudget", "Dedup-1Witness-Sync",
            "Direct-ShortPower", "Blind-RandomPrefix", "Study45-GroupAgent",
        ], False),
        ("R3b_SamenessTrap_SharedAction", [
            "QuotientSyncAgent", "FullSupportBan", "Model-Enum-SameBudget", "Dedup-1Witness-Sync",
            "Direct-ShortPower", "Blind-RandomPrefix", "RepeatedRead-ParityScreen", "Study45-GroupAgent",
        ], False),
        ("R4_Bipartite_2ReadNull", [
            "QuotientSyncAgent", "Direct-ShortPower", "Blind-RandomPrefix", "RepeatedRead-ParityScreen",
        ], True),
        ("R4_3ReadSyzygy", [
            "QuotientSyncAgent", "RepeatedRead-AfterSync", "RepeatedRead-ParityScreen",
        ], False),
    ]
    for reg, agents, is_null in regimes_2b:
        print(f"\n  -- Regime: {reg} {'(CERTIFIED 2-READ NULL: theta=1, exact 2-read TV=0)' if is_null else ''} --")
        for ag in agents:
            r = eval_agent_on_regime(reg, ag, seeds, theta=1)
            extra = f"  schemas={r['schemas']}" if r["schemas"] else ""
            print(fmt_row(ag, r, null_mode=is_null) + extra)

    # Also check theta=0 specificity on R3b_SamenessTrap_SharedAction (20 seeds)
    print("\n  -- Specificity Control: R3b_SamenessTrap_SharedAction with theta=0 (N=20 seeds) --")
    r_th0 = eval_agent_on_regime("R3b_SamenessTrap_SharedAction", "QuotientSyncAgent", seeds, theta=0)
    print(fmt_row("QuotientSyncAgent (th=0)", r_th0, null_mode=True))


# ============================================================================
# Module 3: Anchorless Bijective World 1 & Minimal vs Non-Minimal Aliased Past
# ============================================================================

def run_module_3() -> None:
    print("\n" + "=" * 78)
    print("MODULE 3: ANCHORLESS BIJECTIVE PAST & MINIMAL VS NON-MINIMAL ALIASED QUOTIENTS")
    print("=" * 78)
    seeds = range(4700, 4720)

    # --- 3A: Anchorless Random-Start Bijective World 1 ---
    print("\n[3A] Anchorless Random-Start Bijective World 1 (R3b_SamenessTrap_SharedAction, N=20 seeds)")
    r_anch = eval_agent_on_regime(
        "R3b_SamenessTrap_SharedAction", "QuotientSyncAgent", seeds,
        theta=1, w1_mode="anchorless_bijective", anchorless=True,
    )
    r_anch_dedup = eval_agent_on_regime(
        "R3b_SamenessTrap_SharedAction", "Dedup-1Witness-Sync", seeds,
        theta=1, w1_mode="anchorless_bijective", anchorless=True,
    )
    print(fmt_row("Anchorless QuotientSync", r_anch))
    print(fmt_row("Anchorless Dedup-1Wit", r_anch_dedup))

    # Empirical verification of gpt-6.2-sol's exact unanimous-endpoint false-accept bound (1 - 1/N)^{m-1}
    print("\n  -- Anchorless Unanimous-Endpoint False-Accept Bound Check (non-sync word, N=10, 2000 trials) --")
    # Worst-case non-synchronizing map on N=10: maps 9 states -> 0 and 1 state -> 1 (max mass 1 - 1/N = 0.9)
    rng_b = random.Random(4799)
    n_st = 10
    worst_nonsync = (0, 0, 0, 0, 0, 0, 0, 0, 0, 1)
    for m in (3, 5, 10, 20):
        unanimous = 0
        trials = 2000
        for _ in range(trials):
            outs = [worst_nonsync[rng_b.randrange(n_st)] for _ in range(m)]
            if len(set(outs)) == 1:
                unanimous += 1
        emp = unanimous / trials
        # Exact prob for (0.9, 0.1) is 0.9^m + 0.1^m; general upper bound for any nonsync is (1 - 1/N)^{m-1}
        exact_p = (0.9 ** m) + (0.1 ** m)
        ub = (1.0 - 1.0 / n_st) ** (m - 1)
        print(f"    m={m:2d}: emp_false_accept={emp:.4f}, exact(9-1 split)={exact_p:.4f} <= bound (1-1/N)^(m-1)={ub:.4f}")

    # --- 3B: Coarse / Aliased World 1 (Nerode-Minimal vs Non-Minimal Boundary) ---
    print("\n[3B-i] Coarse/Aliased World 1 — Nerode-Minimal (N=6, |O1|=3, identifiable, N=20 seeds)")
    r_inst = eval_agent_on_regime(
        "R3b_SamenessTrap_SharedAction", "Instantaneous-Eq", seeds,
        theta=1, aliased_mode="minimal",
    )
    r_ctx = eval_agent_on_regime(
        "R3b_SamenessTrap_SharedAction", "Contextual-Refine", seeds,
        theta=1, aliased_mode="minimal",
    )
    print(fmt_row("Instantaneous-Equality", r_inst))
    print(fmt_row("Contextual-Refinement", r_ctx))

    print("\n[3B-ii] Coarse/Aliased World 1 — Non-Minimal Boundary (N=6, |O1|=3, states 0&1 unidentifiable)")
    r_nm = eval_agent_on_regime(
        "R2_PreservingSync_EvenDerang", "Contextual-Refine", seeds,
        theta=1, aliased_mode="nonminimal",
    )
    print(fmt_row("Contextual-Ref (NonMin)", r_nm, null_mode=True))


# ============================================================================
# Module 4: Calibrated High-Noise Stationary Monitoring, Autonomous Drift
#           Recovery, Epistemic Separation, Memory & AST Isolation Audit
# ============================================================================

def run_static_ast_isolation_audit(filepath: str) -> dict[str, Any]:
    """
    Static AST check: verifies that NO observer class or baseline function accesses
    private `_`-attributes or `oracle_*` methods of a `world` parameter.
    """
    with open(filepath, "r", encoding="utf-8") as f:
        src = f.read()
    tree = ast.parse(src)

    observer_targets = {
        "TriStateVerifier",
        "CalibratedSRMonitor",
        "LabeledTransitionModel",
        "QuotientSyncAgent",
        "run_direct_short_power_baseline",
        "run_blind_random_prefix_baseline",
        "run_repeated_read_parity_screen_baseline",
        "run_study45_group_compatibility_control",
    }
    violations: list[tuple[str, int, str]] = []

    for node in ast.walk(tree):
        if isinstance(node, (ast.ClassDef, ast.FunctionDef)) and node.name in observer_targets:
            for sub in ast.walk(node):
                if isinstance(sub, ast.Attribute) and isinstance(sub.value, ast.Name):
                    if sub.value.id in ("world", "w"):
                        if sub.attr.startswith("_") or sub.attr.startswith("oracle_"):
                            violations.append((node.name, sub.lineno, f"{sub.value.id}.{sub.attr}"))
    return {"checked_units": len(observer_targets), "violations": violations}


def run_module_4() -> None:
    print("\n" + "=" * 78)
    print("MODULE 4: HIGH-NOISE STATIONARY NULL (SEUMIM 09), AUTONOMOUS DRIFT & AUDITS")
    print("=" * 78)

    # --- 4A: Stationary Null 1,000 Ticks (N=100 seeds, eta=0.05 and eta=0.15; A=300 & A=1000) ---
    # Runs LIVE TriStateVerifier re-audits on a stationary R1 high probe on every alarm (ZERO imputed charges!).
    T_stat = 1000
    n_stat = 100
    for A_sr in (300.0, 1000.0):
        print(f"\n[4A] Stationary Null 1,000 Ticks (N=100 seeds, A={A_sr:.1f} => boundary E[F_T] <= {T_stat/A_sr:.2f}, live re-audit)")
        for eta in (0.05, 0.15):
            p_true = 1.0 - 2.0 * eta * (1.0 - eta)
            for label, c_hi in [("Study45_miscal (c_hi=0.78)", 0.78), ("Study46_calib  (c_hi=0.70)", 0.70)]:
                seeds_alarmed = 0
                total_alarms = 0
                live_audit_eps = 0
                false_degrade = 0
                first_alarms: list[int] = []
                for sd in range(4800, 4800 + n_stat):
                    w_stat, rmap_stat = make_regime_world("R1_ErasingSync_Stabilizer", seed=sd + (10000 if eta > 0.10 else 0), theta=1, eta=eta)
                    probe_p = (rmap_stat["e_bad"], rmap_stat["b"])
                    probe_w = (rmap_stat["u_star"],)
                    sr = CalibratedSRMonitor(c_hi=c_hi, threshold=A_sr)
                    ver_stat = TriStateVerifier(c_hi=0.70, c_lo=0.30, thresh_hi=1000.0, thresh_lo=400.0, max_eps=160)
                    got_one = False
                    for t in range(1, T_stat + 1):
                        y1, y2 = w_stat.w2_schedule((probe_p, probe_w))
                        d = y1 ^ y2
                        if sr.update(d):
                            total_alarms += 1
                            if not got_one:
                                got_one = True
                                seeds_alarmed += 1
                                first_alarms.append(t)
                            ver_stat.clear_cache()
                            v_aud, _, n_aud = ver_stat.verify_2read(w_stat, probe_p, probe_w, use_cache=True)
                            live_audit_eps += n_aud
                            if v_aud != "high":
                                false_degrade += 1
                med = sorted(first_alarms)[len(first_alarms) // 2] if first_alarms else -1
                mean_alarms = total_alarms / n_stat
                print(
                    f"  eta={eta:.2f} (p={p_true:.3f}) | {label}: "
                    f"seeds>=1={seeds_alarmed:3d}/100, total_alarms={total_alarms:4d} "
                    f"(mean={mean_alarms:5.2f}/seed, med_first_cond={med:4d}), "
                    f"live_audit_eps={live_audit_eps:6d}, false_degrade={false_degrade}"
                )
                if c_hi == 0.70:
                    assert mean_alarms <= T_stat / A_sr, "Calibrated SR exceeded theoretical T/A bound!"

    # --- 4B: Autonomous Witness-Drift Re-Synthesis + Mandatory Intermediate Asserts + Single-Pass Cache ---
    print("\n[4B] Autonomous Witness-Drift Re-Synthesis (N=20 seeds, A=1000.0, mandatory intermediate asserts)")
    seeds_4b = range(4900, 4920)
    # Ironclad {P0, P1} shared-action automaton where b_sh is strictly required by EVERY synchronizer:
    #   s1 = (c1_fast, b_sh) [len 2, preserving initially]
    #   s2 = (c2_sh, c3_sh, b_sh) [len 3, preserving]
    b_sh = (0, 4, 0, 6, 4, 4, 6, 6, 4, 6)
    c1_fast = (0, 0, 2, 2, 0, 0, 2, 2, 0, 2)
    c2_sh = (4, 0, 6, 6, 0, 4, 2, 2, 4, 6)
    c3_sh = (0, 4, 2, 6, 0, 4, 2, 6, 4, 6)
    u_sh = (4, 0, 6, 7, 8, 0, 3, 2, 1, 2)
    d1_sh = (5, 4, 9, 7, 8, 4, 3, 6, 1, 6)
    dswap_sh = (2, 7, 0, 8, 6, 9, 4, 1, 3, 0)

    rec_erasure = 0
    rec_base = 0
    base_lost_cls = 0
    honest_theta0 = 0
    honest_all_erase = 0
    det_ticks_erase: list[int] = []
    det_ticks_base: list[int] = []
    dup_total = 0
    drop_hi_total = 0

    for sd in seeds_4b:
        rng = random.Random(sd)
        h1_l = list(range(10))
        rng.shuffle(h1_l)
        iota = sample_nonzero_iota(10, 10, rng)
        t_perm, c_perm, rmap = permute_world_actions(
            [b_sh, c1_fast, c2_sh, c3_sh, u_sh, d1_sh, dswap_sh],
            [("preserve", 0), ("preserve", 0), ("preserve", 0), ("preserve", 0),
             ("flip", 1), ("preserve", 0), ("preserve", 0)],
            rng, ["b", "c1_fast", "c2", "c3", "u_star", "d1", "d_swap"],
        )

        # Case 1: Fiber-erasure drift on c1_fast -> dropped_to_low -> autonomous re-synthesis via (c2, c3, b)!
        w1 = IrreversibleAutomatonWorld(list(t_perm), list(c_perm), 1, iota, 10, 0.05, tuple(h1_l), 0, random.Random(sd + 1))
        ag1 = QuotientSyncAgent(7, resynth_mode="single_action_exclusion", witness_budget=6, sr_threshold=1000.0)
        ag1.learn_world1(w1, "fixed_bijective")
        cal1 = ag1.calibrate_world2(w1)
        assert cal1["identified"] and ag1.probe_health == "active_high" and ag1.law_est == 1
        assert ag1.active_sync is not None and rmap["c1_fast"] in ag1.active_sync
        w1.oracle_mutate_action(rmap["c1_fast"], new_channel=("erase", 0))
        recovered = False
        saw_degraded = False
        for tick in range(1, 350):
            out = ag1.step_monitor_and_revise(w1, allow_autonomous_resynth=True)
            if out["alarm"]:
                assert out.get("pre_resynth_health") == "dropped_to_low"
                saw_degraded = True
                if out["resynth"] and out["health"] == "active_high" and ag1.active_probe is not None:
                    assert w1.oracle_probe_separates_theta(ag1.active_probe)
                    recovered = True
                    det_ticks_erase.append(tick)
                break
        assert saw_degraded, f"Seed {sd}: erasure drift was not detected!"
        if recovered:
            rec_erasure += 1
        dup_total += ag1.verifier.duplicate_attempts
        drop_hi_total += ag1.verifier.dropped_highs

        # Case 2: Base-transition drift on c1_fast -> lost_closure -> autonomous re-synthesis via (c2, c3, b)!
        w2 = IrreversibleAutomatonWorld(list(t_perm), list(c_perm), 1, iota, 10, 0.05, tuple(h1_l), 0, random.Random(sd + 2))
        ag2 = QuotientSyncAgent(7, resynth_mode="single_action_exclusion", witness_budget=6, sr_threshold=1000.0)
        ag2.learn_world1(w2, "fixed_bijective")
        cal2 = ag2.calibrate_world2(w2)
        assert cal2["identified"] and ag2.probe_health == "active_high"
        # Mutate c1_fast so P0->{6}, P1->{4}: then (c1_fast, b_sh) lands on {4,6} and u_sh*c1_fast*b_sh
        # swaps 4 <-> 6 (exact 0 fixed points -> p=0.50 -> lost_closure)!
        w2.oracle_mutate_action(rmap["c1_fast"], new_trans=(6, 6, 4, 4, 6, 6, 4, 4, 6, 4))
        recovered2 = False
        saw_lost = False
        for tick in range(1, 350):
            out = ag2.step_monitor_and_revise(w2, allow_autonomous_resynth=True)
            if out["alarm"]:
                assert out.get("pre_resynth_health") in ("lost_closure", "dropped_to_low")
                saw_lost = True
                if out.get("pre_resynth_health") == "lost_closure":
                    base_lost_cls += 1
                if out["resynth"] and out["health"] == "active_high" and ag2.active_probe is not None:
                    assert w2.oracle_probe_separates_theta(ag2.active_probe)
                    recovered2 = True
                    det_ticks_base.append(tick)
                break
        assert saw_lost, f"Seed {sd}: base drift was not detected!"
        if recovered2:
            rec_base += 1
        dup_total += ag2.verifier.duplicate_attempts
        drop_hi_total += ag2.verifier.dropped_highs

        # Case 3: Pure theta: 1 -> 0 vs Case 4: Global fiber erasure (b becomes erase -> ALL syncs erase!)
        # Observationally identical on all witnesses => BOTH must set probe_health="dropped_to_low",
        # law_est=None (honest abstention!), law_est_if_channel_stationary=0!
        for subcase in ("theta0", "global_erase"):
            w3 = IrreversibleAutomatonWorld(list(t_perm), list(c_perm), 1, iota, 10, 0.05, tuple(h1_l), 0, random.Random(sd + 3))
            ag3 = QuotientSyncAgent(7, resynth_mode="single_action_exclusion", witness_budget=6, sr_threshold=1000.0)
            ag3.learn_world1(w3, "fixed_bijective")
            assert ag3.calibrate_world2(w3)["identified"]
            if subcase == "theta0":
                w3.oracle_set_theta(0)
            else:
                w3.oracle_mutate_action(rmap["b"], new_channel=("erase", 0))
            for tick in range(1, 350):
                out = ag3.step_monitor_and_revise(w3, allow_autonomous_resynth=True)
                if out["alarm"]:
                    assert out["health"] == "dropped_to_low", f"sd={sd} {subcase} got {out}"
                    assert out["law_est"] is None
                    assert ag3.law_est is None
                    assert ag3.law_est_if_channel_stationary == 0
                    if subcase == "theta0":
                        honest_theta0 += 1
                    else:
                        honest_all_erase += 1
                    break

    print(f"  Fiber-erasure witness drift -> autonomous re-synthesis: {rec_erasure}/20 (mean det tick={sum(det_ticks_erase)/len(det_ticks_erase):.1f})")
    print(f"  Base-closure witness drift  -> autonomous re-synthesis: {rec_base}/20 (pre_lost_closure={base_lost_cls}/20, mean det tick={sum(det_ticks_base)/len(det_ticks_base):.1f})")
    print(f"  Pure theta 1->0 honest abstention (law_est=None, health=dropped_to_low): {honest_theta0}/20")
    print(f"  Global erasure honest abstention  (law_est=None, health=dropped_to_low): {honest_all_erase}/20")
    print(f"  Single-pass cache invariants: duplicate_verifications={dup_total} (assert 0), dropped_highs={drop_hi_total} (assert 0)")
    assert dup_total == 0 and drop_hi_total == 0

    # --- 4C: 50-Cycle Repeated Drift/Recovery Memory Stabilization ---
    print("\n[4C] 50-Cycle Repeated Drift/Recovery Memory Stabilization (retained model vs peak search bytes)")
    rng = random.Random(4999)
    iota = sample_nonzero_iota(10, 10, rng)
    w_mem = IrreversibleAutomatonWorld(
        [b_sh, c1_fast, c2_sh, c3_sh, u_sh, d1_sh, dswap_sh],
        [("preserve", 0), ("preserve", 0), ("preserve", 0), ("preserve", 0),
         ("flip", 1), ("preserve", 0), ("preserve", 0)],
        1, iota, 10, 0.05, tuple(range(10)), 0, rng,
    )
    ag_mem = QuotientSyncAgent(7, resynth_mode="single_action_exclusion", witness_budget=6, sr_threshold=1000.0)
    ag_mem.learn_world1(w_mem, "fixed_bijective")
    assert ag_mem.calibrate_world2(w_mem)["identified"]
    live_bytes_hist: list[int] = []
    for cyc in range(50):
        if cyc % 2 == 0:
            w_mem.oracle_mutate_action(1, new_channel=("erase", 0))
            w_mem.oracle_mutate_action(2, new_channel=("preserve", 0))
        else:
            w_mem.oracle_mutate_action(1, new_channel=("preserve", 0))
            w_mem.oracle_mutate_action(2, new_channel=("erase", 0))
        for _ in range(350):
            out = ag_mem.step_monitor_and_revise(w_mem, allow_autonomous_resynth=True)
            if out["alarm"]:
                assert out["health"] == "active_high"
                break
        live_bytes_hist.append(deep_bytes(ag_mem))

    print(
        f"  Cycles 1..50 live agent deep_bytes: c1={live_bytes_hist[0]} B, c10={live_bytes_hist[9]} B, "
        f"c25={live_bytes_hist[24]} B, c50={live_bytes_hist[49]} B | "
        f"retained_model={ag_mem.retained_model_bytes} B, peak_search={ag_mem.peak_search_bytes} B"
    )
    growth_pct = 100.0 * (live_bytes_hist[49] - live_bytes_hist[9]) / max(1, live_bytes_hist[9])
    print(f"  Post-warmup growth (cycle 10 -> 50): {growth_pct:+.2f}%")

    # --- 4D: Static AST Isolation Audit ---
    print("\n[4D] Static AST Isolation Audit (forbidden world._* / world.oracle_* access in observers)")
    ast_res = run_static_ast_isolation_audit(__file__)
    print(f"  Checked observer/baseline units: {ast_res['checked_units']}, violations: {len(ast_res['violations'])}")
    assert len(ast_res["violations"]) == 0, f"AST isolation violation: {ast_res['violations']}"


def main() -> None:
    t0 = time.perf_counter()
    run_module_1()
    run_module_2()
    run_module_3()
    run_module_4()
    elapsed = time.perf_counter() - t0
    print("\n" + "=" * 78)
    print(f"STUDY 46 COMPLETE — Total runtime: {elapsed:.2f}s (Python {sys.version.split()[0]}, stdlib only)")
    print("=" * 78)


if __name__ == "__main__":
    main()
