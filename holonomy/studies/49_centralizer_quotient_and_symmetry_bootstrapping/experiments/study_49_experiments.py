#!/usr/bin/env python3
"""
Study 49: When Relational Symmetries Give Rise to Combination Grammar —
Centralizer-Quotient Grammars, Bi-Directional Relation<->Operator Bootstrapping,
and Three-Clock Unified General-M Lifetime Inquiry.

Pure Python 3.12 standard library only. Public interface hygiene via PublicWorldView
(in-process closure wrapper; NOT OS-process capability sandboxing).
"""
from __future__ import annotations

import collections
import itertools
import math
import pickle
import random
import statistics
import sys
import time
from fractions import Fraction
from typing import Any, Callable


# ============================================================================
# 1. Utilities: Memory Accounting, Exact Clopper-Pearson, PublicWorldView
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


def clopper_pearson_lower(k: int, n: int, beta: float = 0.01) -> float:
    """Exact one-sided (1 - beta) Clopper-Pearson lower confidence bound for Bin(n, p)."""
    if n <= 0 or k <= 0:
        return 0.0
    if k >= n:
        return beta ** (1.0 / n)
    lo, hi = 0.0, 1.0
    for _ in range(52):
        m = 0.5 * (lo + hi)
        if _binom_cdf_upper(k, n, m) > beta:
            hi = m
        else:
            lo = m
    return lo


SILENT_FRAME = ("__SILENT__", -1)


class PublicWorldView:
    """
    In-process API-hygiene wrapper exposing ONLY plain closure callables (no __dict__,
    no bound-method __self__). NOT an OS-process adversarial capability sandbox.
    Optional silent-frame polling supports Clock-A bookkeeping invariance tests.
    """
    __slots__ = ("num_actions", "alphabet_size", "current_obs", "step", "poll_frame")

    def __init__(self, world: Any):
        def _num_actions() -> int:
            return world.num_actions()

        def _alphabet_size() -> int:
            return world.alphabet_size()

        def _current_obs() -> tuple[int, int]:
            return world.current_obs()

        def _step(a: int) -> tuple[int, int]:
            return world.step(a)

        def _poll_frame() -> tuple[str, tuple[int, int] | None]:
            if hasattr(world, "poll_frame"):
                return world.poll_frame()
            return ("ACTIVE", world.current_obs())

        self.num_actions = _num_actions
        self.alphabet_size = _alphabet_size
        self.current_obs = _current_obs
        self.step = _step
        self.poll_frame = _poll_frame


class SilentClockWrapper:
    """
    Clock-A Bookkeeping Invariance wrapper: injects deterministic exogenous silent wall-clock
    frames without stepping the underlying physical world or mutating latent state.
    """

    def __init__(self, base_world: Any, silent_schedule: set[int]):
        self._w = base_world
        self._silent_at = set(silent_schedule)
        self.wall_ticks = 0
        self.silent_frames_emitted = 0

    def num_actions(self) -> int:
        return self._w.num_actions()

    def alphabet_size(self) -> int:
        return self._w.alphabet_size()

    def current_obs(self) -> tuple[int, int]:
        return self._w.current_obs()

    def poll_frame(self) -> tuple[str, tuple[int, int] | None]:
        if self.wall_ticks in self._silent_at:
            self.wall_ticks += 1
            self.silent_frames_emitted += 1
            return ("SILENT", None)
        return ("ACTIVE", self._w.current_obs())

    def step(self, a: int) -> tuple[int, int]:
        self.wall_ticks += 1
        return self._w.step(a)


# ============================================================================
# 2. Finite Group Primitives, Permutations, and Certified Complete Mappings
# ============================================================================

def compose_perm(p: tuple[int, ...], q: tuple[int, ...]) -> tuple[int, ...]:
    """Composition (p o q)(x) = p[q[x]]."""
    return tuple(p[q[i]] for i in range(len(p)))


def invert_perm(p: tuple[int, ...]) -> tuple[int, ...]:
    inv = [0] * len(p)
    for i, v in enumerate(p):
        inv[v] = i
    return tuple(inv)


def perm_order(p: tuple[int, ...]) -> int:
    seen = [False] * len(p)
    ord_v = 1
    for i in range(len(p)):
        if seen[i]:
            continue
        cyc = 0
        cur = i
        while not seen[cur]:
            seen[cur] = True
            cur = p[cur]
            cyc += 1
        ord_v = math.lcm(ord_v, cyc)
    return ord_v


def smallest_prime_divisor(n: int) -> int:
    for d in range(2, n + 1):
        if n % d == 0:
            return d
    return n


class FiniteGroup:
    """General finite group (abelian or non-abelian) on {0, ..., M-1} with identity 0."""

    def __init__(self, name: str, mul_table: list[list[int]]):
        self.name = name
        self.order = len(mul_table)
        self.mul_table = [tuple(row) for row in mul_table]
        self.inv_table = tuple(
            next(b for b in range(self.order) if mul_table[a][b] == 0)
            for a in range(self.order)
        )
        self.is_abelian = all(
            mul_table[a][b] == mul_table[b][a]
            for a in range(self.order)
            for b in range(self.order)
        )
        # Exponent = lcm of element orders
        ex = 1
        for a in range(self.order):
            cur = a
            k = 1
            while cur != 0:
                cur = mul_table[cur][a]
                k += 1
            ex = math.lcm(ex, k)
        self.exponent = ex

    def mul(self, a: int, b: int) -> int:
        return self.mul_table[a][b]

    def inv(self, a: int) -> int:
        return self.inv_table[a]


def _build_groups() -> dict[str, FiniteGroup]:
    # Z2
    z2 = FiniteGroup("Z2", [[a ^ b for b in range(2)] for a in range(2)])
    # Z6
    z6 = FiniteGroup("Z6", [[(a + b) % 6 for b in range(6)] for a in range(6)])
    # S3 (order 6, non-abelian)
    s3_el = list(itertools.permutations(range(3)))
    s3_idx = {e: i for i, e in enumerate(s3_el)}
    s3 = FiniteGroup("S3", [[s3_idx[compose_perm(a, b)] for b in s3_el] for a in s3_el])
    # Z8
    z8 = FiniteGroup("Z8", [[(a + b) % 8 for b in range(8)] for a in range(8)])
    # D4 (order 8, non-abelian): idx = 2*r + s, r in 0..3, s in 0..1
    d4_el = list(itertools.product(range(4), range(2)))
    d4_idx = {e: i for i, e in enumerate(d4_el)}
    d4 = FiniteGroup(
        "D4",
        [
            [d4_idx[((r1 + ((-1) ** s1) * r2) % 4, (s1 + s2) % 2)] for r2, s2 in d4_el]
            for r1, s1 in d4_el
        ],
    )
    # Z9
    z9 = FiniteGroup("Z9", [[(a + b) % 9 for b in range(9)] for a in range(9)])
    # Z3xZ3
    z3x3 = FiniteGroup(
        "Z3xZ3",
        [
            [((a // 3 + b // 3) % 3) * 3 + (a % 3 + b % 3) % 3 for b in range(9)]
            for a in range(9)
        ],
    )
    return {"Z2": z2, "Z6": z6, "S3": s3, "Z8": z8, "D4": d4, "Z9": z9, "Z3xZ3": z3x3}


GROUPS = _build_groups()

# Certified complete mappings f: G -> G (both f(d) and d^-1 * f(d) are bijections!)
Z9_LIN = tuple((5 * d) % 9 for d in range(9))               # (0, 5, 1, 6, 2, 7, 3, 8, 4)
Z9_NONLIN_F1 = (0, 2, 4, 7, 1, 8, 5, 3, 6)                  # Hallway Gift III nonlinear orthomorphism
Z9_NONLIN_F2 = (5, 8, 2, 0, 6, 4, 7, 1, 3)                  # Disjoint (0/81 overlap!), non-affine
Z3X3_LIN = (0, 2, 1, 6, 8, 7, 3, 5, 4)                      # f(d) = -d = 2d in F_3^2
D4_F1 = (0, 2, 3, 6, 7, 1, 4, 5)                            # Hallway Gift II D4 witness
D4_F2 = (1, 3, 5, 7, 4, 6, 0, 2)                            # Disjoint (0/64 overlap!), rigid, non-remapped (max global remap 24/64) D4 witness


def make_equivariant_latin_table(G: FiniteGroup, f: tuple[int, ...]) -> list[list[int]]:
    """F(x, y) = x * f(x^{-1} * y) on G."""
    M = G.order
    return [[G.mul(x, f[G.mul(G.inv(x), y)]) for y in range(M)] for x in range(M)]


def make_symfree_latin9() -> list[list[int]]:
    """Order-9 Latin square obtained by swapping rows 0 & 1 of Z9_NONLIN_F1 (certified |Aut_diag|=1)."""
    tab = make_equivariant_latin_table(GROUPS["Z9"], Z9_NONLIN_F1)
    tab[0], tab[1] = tab[1], tab[0]
    return tab


def exact_diagonal_automorphisms(tab: list[list[int]]) -> set[tuple[int, ...]]:
    """Exact backtracking enumeration of Aut_diag(F) = {g in S_M : F(g(x), g(y)) = g(F(x, y))}."""
    M = len(tab)
    auts: set[tuple[int, ...]] = set()

    def bt(g_map: dict[int, int], used: set[int]) -> None:
        if len(g_map) == M:
            auts.add(tuple(g_map[i] for i in range(M)))
            return
        x = next(i for i in range(M) if i not in g_map)
        for v in range(M):
            if v in used:
                continue
            ng = dict(g_map)
            nu = set(used)
            q = [(x, v)]
            ok = True
            while q and ok:
                a, ga = q.pop()
                if a in ng:
                    if ng[a] != ga:
                        ok = False
                    continue
                if ga in nu:
                    ok = False
                    continue
                ng[a] = ga
                nu.add(ga)
                for b, gb in list(ng.items()):
                    for u1, u2, v1, v2 in ((a, b, ga, gb), (b, a, gb, ga)):
                        z = tab[u1][u2]
                        gz = tab[v1][v2]
                        if z in ng:
                            if ng[z] != gz:
                                ok = False
                                break
                        elif gz in nu:
                            ok = False
                            break
                        else:
                            q.append((z, gz))
                    if not ok:
                        break
            if ok:
                bt(ng, nu)

    bt({}, set())
    return auts


# ============================================================================
# 3. Physical Reset-Free Worlds: GeneralGroupLifetimeWorld & BinaryResetFreeWorld
# ============================================================================

class GeneralGroupLifetimeWorld:
    """
    Single reset-free lifetime world over an arbitrary finite group G (abelian or non-abelian)
    with secret random alphabet relabeling pi ~ Unif(S_M).

    Exact per-tick event ordering (per pre-design audit):
      1. Base transition: x_{t+1} = trans[a][x_t] (all actions strictly non-invertible).
      2. Fiber update:    q_{t+1} = delta_a * q_t (LEFT multiplication, theta-invariant!).
      3. Single whole-vector Bernoulli refresh (prob lam_r): redraws (r1, r2, r3, r3p, r4, r5, u_coset)
         jointly as independent Haar draws on G^6 x H_coset.
      4. Tick counter increments by 1.
      5. Emission channel: given clean z in G, emits pi[z] w.p. 1-eta and each other symbol w.p. eta/(M-1)
         (independent across reads; commutes with every pi in S_M!).

    State clean-emission map (single-path 4-state mode: states 0, 1, 2, 3):
      x=0 -> q * r1
      x=1 -> q * r2
      x=3 -> q * r3 (independent distractor)
      x=2 -> q * r3p (when theta=0: uniform null!)
             q * (r1 * f1[r1^{-1} r2]) * u_coset (when theta=1; or custom non-equivariant table tab1!)

    Optional two-path zero-self-loop mode (6 states 0..5, mask-disjoint paths {0,1,2} & {3,4,5}):
      x=3 -> q * r4,  x=4 -> q * r5,  x=5 -> q * (r4 * f2[r4^{-1} r5]) (when theta=1 else q * r3p).
    """

    def __init__(
        self,
        group_name: str,
        trans: list[tuple[int, ...]],
        deltas: list[int],
        f1: tuple[int, ...] | None,
        theta: int,
        eta: float,
        lam_r: float,
        h_map: tuple[int, ...],
        pi_map: tuple[int, ...],
        x0: int,
        rng: random.Random,
        coset_subgroup: tuple[int, ...] = (0,),
        coset_shift: int = 0,
        f2: tuple[int, ...] | None = None,
        custom_tab1: list[list[int]] | None = None,
        per_read_coset: bool = False,
    ):
        self._group = GROUPS[group_name]
        self._m = self._group.order
        self._n = len(trans[0])
        self._k = len(trans)
        self._trans = [tuple(t) for t in trans]
        self._deltas = list(deltas)
        self._f1 = f1
        self._f2 = f2
        self._custom_tab1 = [list(r) for r in custom_tab1] if custom_tab1 is not None else None
        if self._custom_tab1 is not None and any(d != 0 for d in self._deltas):
            raise ValueError("custom_tab1 requires zero fiber increments (deltas == 0)")
        self._theta = int(theta)
        self._eta = float(eta)
        self._lam_r = float(lam_r)
        self._h = tuple(h_map)
        self._pi = tuple(pi_map)
        self._pi_inv = tuple(pi_map.index(s) for s in range(self._m))
        self._coset_H = tuple(coset_subgroup)
        self._coset_shift = int(coset_shift)
        self._per_read_coset = bool(per_read_coset)
        self._x = int(x0)
        self._rng = rng
        self._q = self._rng.randrange(self._m)
        self._ticks = 0
        self._refresh_epoch()
        self._cur_y = self._emit()

    def _refresh_epoch(self) -> None:
        M = self._m
        self._r1 = self._rng.randrange(M)
        self._r2 = self._rng.randrange(M)
        self._r3 = self._rng.randrange(M)
        self._r3p = self._rng.randrange(M)
        self._r4 = self._rng.randrange(M)
        self._r5 = self._rng.randrange(M)
        self._u_coset = self._coset_H[self._rng.randrange(len(self._coset_H))]

    def _clean_symbol_at(self, x: int) -> int:
        G = self._group
        if self._custom_tab1 is not None and x in (0, 1, 2):
            if x == 0:
                return self._r1
            if x == 1:
                return self._r2
            return self._r3p if not self._theta else self._custom_tab1[self._r1][self._r2]
        if x == 0:
            return G.mul(self._q, self._r1)
        if x == 1:
            return G.mul(self._q, self._r2)
        if x == 2:
            if not self._theta:
                return G.mul(self._q, self._r3p)
            assert self._f1 is not None
            d = G.mul(G.inv(self._r1), self._r2)
            base = G.mul(self._r1, self._f1[d])
            u = self._coset_H[self._rng.randrange(len(self._coset_H))] if self._per_read_coset else self._u_coset
            shifted = G.mul(base, G.mul(self._coset_shift, u))
            return G.mul(self._q, shifted)
        if x == 3:
            return G.mul(self._q, self._r4 if self._f2 is not None else self._r3)
        if x == 4:
            return G.mul(self._q, self._r5)
        if x == 5:
            if not self._theta or self._f2 is None:
                return G.mul(self._q, self._r3p)
            d2 = G.mul(G.inv(self._r4), self._r5)
            return G.mul(self._q, G.mul(self._r4, self._f2[d2]))
        return G.mul(self._q, self._r3)

    def _channel(self, clean_g: int) -> int:
        sym = self._pi[clean_g]
        if self._eta > 0.0 and self._rng.random() < self._eta:
            # Uniform other symbol in Sigma (commutes with EVERY pi in S_M!)
            off = 1 + self._rng.randrange(self._m - 1)
            return (sym + off) % self._m
        return sym

    def _emit(self) -> int:
        return self._channel(self._clean_symbol_at(self._x))

    # --- Public Interface ONLY ---
    def num_actions(self) -> int:
        return self._k

    def alphabet_size(self) -> int:
        return self._m

    def current_obs(self) -> tuple[int, int]:
        return self._h[self._x], self._cur_y

    def step(self, a: int) -> tuple[int, int]:
        self._x = self._trans[a][self._x]
        self._q = self._group.mul(self._deltas[a], self._q)
        if self._lam_r > 0.0 and self._rng.random() < self._lam_r:
            self._refresh_epoch()
        self._ticks += 1
        self._cur_y = self._emit()
        return self._h[self._x], self._cur_y

    # --- Sealed Oracle / Evaluation-Only Methods ---
    def oracle_is_all_noninvertible(self) -> bool:
        return all(len(set(t)) < self._n for t in self._trans)

    def oracle_set_theta(self, new_theta: int) -> None:
        self._theta = int(new_theta)
        self._cur_y = self._emit()

    def oracle_shift_law_same_algebra(self, new_f1: tuple[int, ...], clear_deltas: bool = False) -> None:
        """Changes only f1 (and optionally sets all deltas=0 for generator-loss test); keeps G, pi, x, q, r, ticks!"""
        self._f1 = new_f1
        if clear_deltas:
            self._deltas = [0] * self._k
        self._cur_y = self._emit()

    def oracle_shift_algebra(
        self,
        new_group_name: str,
        new_deltas: list[int],
        new_f1: tuple[int, ...],
        new_pi: tuple[int, ...],
    ) -> None:
        self._group = GROUPS[new_group_name]
        assert self._group.order == self._m
        self._deltas = list(new_deltas)
        self._f1 = new_f1
        self._pi = tuple(new_pi)
        self._pi_inv = tuple(new_pi.index(s) for s in range(self._m))
        self._q = self._rng.randrange(self._m)
        self._refresh_epoch()
        self._cur_y = self._emit()

    def oracle_true_left_group_perms(self) -> set[tuple[int, ...]]:
        G = self._group
        return {
            tuple(self._pi[G.mul(g, self._pi_inv[y])] for y in range(self._m))
            for g in range(self._m)
        }

    def oracle_exact_2read_joint_tv(
        self,
        x1: int,
        x2: int,
        delta_between: int,
        eta_f: Fraction,
        lam_f: Fraction,
    ) -> Fraction:
        """
        Exact Fraction TV distance between theta=0 and theta=1 over ALL M^2 joint pairs (y1, y2)
        for an exogenous consecutive 2-read pair (x1, x2) with intervening left-shift `delta_between`!
        Supports both per-epoch and per-read coset models!
        """
        G = self._group
        M = self._m
        H = self._coset_H
        sh = self._coset_shift
        f1 = self._f1
        assert f1 is not None

        def clean_joint(th: int) -> dict[tuple[int, int], Fraction]:
            joint: dict[tuple[int, int], Fraction] = collections.defaultdict(Fraction)
            # Survival branch (1 - lam_f) vs refresh branch (lam_f):
            # In clean group coordinates, since q0 ~ Unif(G) and q1 = delta_between * q0:
            # First read clean = q0 * m1, second read clean = delta_between * q0 * m2.
            # Notice on refresh branch, m2 is independent uniform on G -> exact Unif(G^2)!
            # On survival branch:
            def clean_m(x: int, r1: int, r2: int, r3: int, r3p: int, u: int) -> int:
                if x == 0:
                    return r1
                if x == 1:
                    return r2
                if x == 3:
                    return r3
                if not th:
                    return r3p
                d = G.mul(G.inv(r1), r2)
                return G.mul(G.mul(r1, f1[d]), G.mul(sh, u))

            # Enumerate exact distribution of (m1, m2) on survival!
            # Only the active masks needed for (x1, x2) vary:
            if x1 == 2 or x2 == 2:
                if not th:
                    # m at state 2 is r3p (independent of r1, r2, r3)
                    if x1 == x2 == 2:
                        surv_pairs = {(v, v): Fraction(1, M) for v in range(M)}
                    else:
                        surv_pairs = {(a, b): Fraction(1, M * M) for a in range(M) for b in range(M)}
                else:
                    surv_pairs = collections.defaultdict(Fraction)
                    if x1 == 2 and x2 == 2:
                        # Repeated state 2!
                        if self._per_read_coset:
                            # Independent u1, u2 in H per read!
                            w_u = Fraction(1, M * len(H) * len(H))
                            for base in range(M):
                                for u1 in H:
                                    for u2 in H:
                                        m1 = G.mul(base, G.mul(sh, u1))
                                        m2 = G.mul(base, G.mul(sh, u2))
                                        surv_pairs[(m1, m2)] += w_u
                        else:
                            # Per-epoch u -> identical m1 == m2 uniform on G!
                            for v in range(M):
                                surv_pairs[(v, v)] = Fraction(1, M)
                    elif {x1, x2} <= {0, 1, 2}:
                        w = Fraction(1, M * M * len(H))
                        for r1 in range(M):
                            for r2 in range(M):
                                for u in H:
                                    m1 = clean_m(x1, r1, r2, 0, 0, u)
                                    m2 = clean_m(x2, r1, r2, 0, 0, u)
                                    surv_pairs[(m1, m2)] += w
                    else:
                        # Involves independent state 3
                        surv_pairs = {(a, b): Fraction(1, M * M) for a in range(M) for b in range(M)}
            else:
                if x1 == x2:
                    surv_pairs = {(v, v): Fraction(1, M) for v in range(M)}
                else:
                    surv_pairs = {(a, b): Fraction(1, M * M) for a in range(M) for b in range(M)}

            # Combine with q0 ~ Unif(G) and delta_between, plus refresh branch (exact Unif(G^2))
            p_surv = Fraction(1) - lam_f
            p_fresh = lam_f
            inv_m = Fraction(1, M)
            for (m1, m2), pm in surv_pairs.items():
                w_q = p_surv * pm * inv_m
                for q0 in range(M):
                    z1 = G.mul(q0, m1)
                    z2 = G.mul(G.mul(delta_between, q0), m2)
                    joint[(z1, z2)] += w_q
            if p_fresh > 0:
                u_f = p_fresh * Fraction(1, M * M)
                for a in range(M):
                    for b in range(M):
                        joint[(a, b)] += u_f
            return joint

        def add_channel(jd: dict[tuple[int, int], Fraction]) -> dict[tuple[int, int], Fraction]:
            if eta_f == 0:
                return jd
            ps = Fraction(1) - eta_f
            pd = eta_f / Fraction(M - 1)
            mid: dict[tuple[int, int], Fraction] = collections.defaultdict(Fraction)
            for (z1, z2), p in jd.items():
                for y1 in range(M):
                    mid[(y1, z2)] += p * (ps if y1 == z1 else pd)
            out: dict[tuple[int, int], Fraction] = collections.defaultdict(Fraction)
            for (y1, z2), p in mid.items():
                for y2 in range(M):
                    out[(y1, y2)] += p * (ps if y2 == z2 else pd)
            return out

        j0 = add_channel(clean_joint(0))
        j1 = add_channel(clean_joint(1))
        return sum(abs(j0[(a, b)] - j1[(a, b)]) for a in range(M) for b in range(M)) / 2

    def oracle_exact_clean_completion_table(
        self,
        entry_o: int,
        word_act: tuple[int, int],
    ) -> tuple[bool, dict[tuple[int, int], int]]:
        """
        Exhaustively evaluates the clean, no-refresh deterministic map (y0, y1) -> y2 across ALL
        M^2 ordered pairs along the ACTUAL declared action trajectory (entry_o, (a1, a2)),
        INCLUDING actual left-shifts delta_{a1}, delta_{a2} (ZERO oracle path fallback!).
        Returns (False, {}) if non-deterministic (distractor, repeated state, or coset |H|>1).
        """
        G = self._group
        M = self._m
        if not self._theta or len(self._coset_H) > 1:
            return False, {}
        h_inv = {o: x for x, o in enumerate(self._h)}
        if entry_o not in h_inv:
            return False, {}
        x0 = h_inv[entry_o]
        a1, a2 = word_act
        x1 = self._trans[a1][x0]
        x2 = self._trans[a2][x1]
        if len({x0, x1, x2}) != 3:
            return False, {}
        sset = {x0, x1, x2}
        if sset == {0, 1, 2}:
            which = 1
        elif sset == {3, 4, 5} and self._f2 is not None:
            which = 2
        else:
            return False, {}

        d1 = self._deltas[a1]
        d2 = self._deltas[a2]
        q0 = 0
        q1 = G.mul(d1, q0)
        q2 = G.mul(d2, q1)

        table: dict[tuple[int, int], int] = {}
        f_use = self._f1 if which == 1 else self._f2
        for u in range(M):
            for v in range(M):
                if which == 1:
                    if self._custom_tab1 is not None:
                        vals = {0: u, 1: v, 2: self._custom_tab1[u][v]}
                        ys = (self._pi[vals[x0]], self._pi[vals[x1]], self._pi[vals[x2]])
                    else:
                        assert f_use is not None
                        w_val = G.mul(u, f_use[G.mul(G.inv(u), v)])
                        w_val = G.mul(w_val, self._coset_shift)
                        m_map = {0: u, 1: v, 2: w_val}
                        ys = (
                            self._pi[G.mul(q0, m_map[x0])],
                            self._pi[G.mul(q1, m_map[x1])],
                            self._pi[G.mul(q2, m_map[x2])],
                        )
                else:
                    assert f_use is not None
                    w_val = G.mul(u, f_use[G.mul(G.inv(u), v)])
                    m_map = {3: u, 4: v, 5: w_val}
                    ys = (
                        self._pi[G.mul(q0, m_map[x0])],
                        self._pi[G.mul(q1, m_map[x1])],
                        self._pi[G.mul(q2, m_map[x2])],
                    )
                pair = (ys[0], ys[1])
                if pair in table and table[pair] != ys[2]:
                    return False, {}
                table[pair] = ys[2]
        if len(table) != M * M:
            return False, {}
        return True, table


def make_group_world(
    group_name: str,
    f1: tuple[int, ...] | None,
    seed: int,
    theta: int = 1,
    eta: float = 0.05,
    lam_r: float = 0.08,
    distributed_hubs: bool = False,
    coset_subgroup: tuple[int, ...] = (0,),
    coset_shift: int = 0,
    two_path_f2: tuple[int, ...] | None = None,
    custom_tab1: list[list[int]] | None = None,
    zero_deltas: bool = False,
    per_read_coset: bool = False,
) -> tuple[GeneralGroupLifetimeWorld, dict[str, Any]]:
    """
    Constructs a strictly non-invertible reset-free world over G with random action permutation,
    random state bijection h, and random symbol bijection pi ~ Unif(S_M).
    """
    rng = random.Random(seed)
    G = GROUPS[group_name]
    M = G.order

    if group_name == "Z9":
        d1, d2 = (0, 0) if zero_deltas else (1, 2)
    elif group_name == "Z3xZ3":
        d1, d2 = (0, 0) if zero_deltas else (3, 1)
    elif group_name == "D4":
        # Generators: r=(1,0)=2 (order 4) and s=(0,1)=1 (order 2)
        d1, d2 = (0, 0) if zero_deltas else (2, 1)
    else:
        d1, d2 = (0, 0) if zero_deltas else (1, 0)

    if two_path_f2 is not None:
        # 6 states: Path 1 = {0,1,2}, Path 2 = {3,4,5}; ZERO self-loop generators (zero_deltas=True)!
        # All 5 actions strictly non-invertible (image size <= 4 < 6)
        trans_raw = [
            (0, 0, 0, 0, 0, 0),  # a_to0: reset to 0 (no delta!)
            (1, 1, 0, 4, 4, 3),  # a_step1: 0->1, 3->4
            (2, 2, 0, 5, 5, 3),  # a_step2: 1->2, 4->5
            (3, 3, 3, 3, 3, 3),  # a_to3: jump to 3 (Path 2 entry!)
        ]
        deltas_raw = [0, 0, 0, 0]
        roles = ["a_to0", "a_step1", "a_step2", "a_to3"]
        n_states = 6
    elif distributed_hubs:
        # Exact analog of Hallway split_calibration.py: g1 is self-loop ONLY at state 0,
        # g2 is self-loop ONLY at state 1; neither has a self-loop at distractor 3!
        trans_raw = [
            (0, 2, 1, 2),  # g1: fixes 0 ONLY (image {0,1,2})
            (2, 1, 0, 2),  # g2: fixes 1 ONLY (image {0,1,2})
            (1, 1, 0, 1),  # a_01: 0->1
            (2, 2, 3, 2),  # a_12: 1->2, 2->3
            (3, 0, 0, 0),  # a_back: 1,2,3->0
        ]
        deltas_raw = [d1, d2, 0, 0, 0]
        roles = ["g1", "g2", "a_01", "a_12", "a_back"]
        n_states = 4
    else:
        trans_raw = [
            (0, 3, 3, 3),  # g1: fixes 0, image {0,3}
            (0, 3, 3, 3),  # g2: fixes 0, image {0,3}
            (1, 1, 0, 1),  # a_01: 0->1
            (2, 2, 3, 2),  # a_12: 1->2, 2->3
            (3, 0, 0, 0),  # a_back: 1,2,3->0
        ]
        deltas_raw = [d1, d2, 0, 0, 0]
        roles = ["g1", "g2", "a_01", "a_12", "a_back"]
        n_states = 4

    k = len(trans_raw)
    aperm = list(range(k))
    rng.shuffle(aperm)
    t_p = [trans_raw[aperm[i]] for i in range(k)]
    d_p = [deltas_raw[aperm[i]] for i in range(k)]
    rmap = {roles[aperm[i]]: i for i in range(k)}

    h_l = list(range(n_states))
    rng.shuffle(h_l)
    pi_l = list(range(M))
    rng.shuffle(pi_l)

    w = GeneralGroupLifetimeWorld(
        group_name=group_name,
        trans=t_p,
        deltas=d_p,
        f1=f1,
        theta=theta,
        eta=eta,
        lam_r=lam_r,
        h_map=tuple(h_l),
        pi_map=tuple(pi_l),
        x0=rng.randrange(n_states),
        rng=rng,
        coset_subgroup=coset_subgroup,
        coset_shift=coset_shift,
        f2=two_path_f2,
        custom_tab1=custom_tab1,
        per_read_coset=per_read_coset,
    )
    assert w.oracle_is_all_noninvertible()
    meta: dict[str, Any] = {
        "rmap": rmap,
        "group_name": group_name,
        "h": tuple(h_l),
        "pi": tuple(pi_l),
    }
    if two_path_f2 is not None:
        meta["path1"] = (h_l[0], (rmap["a_step1"], rmap["a_step2"]))
        meta["path2"] = (h_l[3], (rmap["a_step1"], rmap["a_step2"]))
    else:
        meta["path1"] = (h_l[0], (rmap["a_01"], rmap["a_12"]))
    return w, meta


class BinaryResetFreeWorld:
    """Binary reset-free world matching Hallway 049 frontier_audit.py scenarios."""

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

    def oracle_set_theta(self, new_theta: int) -> None:
        self._theta = int(new_theta)

    def oracle_mutate_action(
        self,
        a: int,
        new_trans: tuple[int, ...] | None = None,
        new_channel: tuple[str, int] | None = None,
    ) -> None:
        if new_trans is not None:
            self._trans[a] = tuple(new_trans)
        if new_channel is not None:
            self._channels[a] = new_channel

    def oracle_motif_separates_theta(
        self,
        entry_o: int,
        word: tuple[int, ...],
        offsets: tuple[int, ...],
    ) -> bool:
        """Checks exact parity moment separation between theta=0 and theta=1 for binary motif."""
        h_inv = {o: x for x, o in enumerate(self._h)}
        if entry_o not in h_inv:
            return False
        x0 = h_inv[entry_o]
        oset = set(offsets)
        # Check mask cancellation along word (no-refresh)
        x = x0
        mx = self._iota[x] if 0 in oset else 0
        for idx, a in enumerate(word, 1):
            x = self._trans[a][x]
            if idx in oset:
                mx ^= self._iota[x]
        if self._use_mask and mx != 0:
            return False
        # Average parity moment over initial q0 in {0,1}
        moms = []
        for th in (0, 1):
            tot = 0
            for q0 in (0, 1):
                q = q0
                par = q if 0 in oset else 0
                for idx, a in enumerate(word, 1):
                    ct, fv = self._channels[a]
                    if ct == "flip":
                        q ^= (th & fv)
                    elif ct == "erase":
                        q = 0
                    if idx in oset:
                        par ^= q
                tot += (-1 if par else 1)
            moms.append(tot)
        return moms[0] != moms[1]


# ============================================================================
# 4. Statistical Core: Pre-Tuple Channel-Adjusted Bounds, E-Processes, FreshSplit-LCB-SR
# ============================================================================

def channel_adjusted_trial_bound(
    gap: int,
    lam_lb: float,
    m_alpha: int,
    eta_assumed: float,
    k_support: int,
) -> float:
    """
    Theorem 49.3(a): Exact pre-tuple conditional upper bound on E[B_k | F_{k-1}] for ANY
    predictable frozen guess Psi_hat and clean-branch max atom <= 1/K:
      a_eta = 1 - eta_assumed
      b_eta = eta_assumed / (M - 1)
      r_eta(K) = b_eta + (a_eta - b_eta) / K
      s_bar = (1 - lam_lb)^gap
      bound = r_eta(K) + s_bar * (a_eta - r_eta(K))
    Nonnegative slope in s_bar and 100% monotone safe for ALL eta_true >= eta_assumed
    (<= (M-1)/M) and ALL lam_true >= lam_lb!
    """
    a_eta = 1.0 - eta_assumed
    b_eta = eta_assumed / (m_alpha - 1.0)
    r_eta = b_eta + (a_eta - b_eta) / float(k_support)
    s_bar = 1.0 if lam_lb <= 0.0 else ((1.0 - lam_lb) ** gap)
    return r_eta + s_bar * max(0.0, a_eta - r_eta)


def repaired_monotone_l2_diag_bound(gap: int, lam_lb: float, m_alpha: int) -> float:
    """
    Repaired monotone upper bound for B_k = 1{|{y0,y1,y2}| == 2} fixing Hallway math_audit.py:
    Because (1 - alpha) increases with true eta and true lam_r, setting alpha=0 gives the true
    monotone fresh-branch upper bound 3*(M-1)/M^2 (valid for ALL eta_true >= 0, lam_true >= lam_lb)!
    """
    s_bar = 1.0 if lam_lb <= 0.0 else ((1.0 - lam_lb) ** gap)
    p_fresh_max = (3.0 * (m_alpha - 1.0)) / float(m_alpha * m_alpha)
    return (1.0 - s_bar) * p_fresh_max + s_bar * 1.0


def choose_spaced_gap(lam_lb: float, target_surv: float = 0.05, max_gap: int = 80) -> int:
    if lam_lb <= 0.0:
        return max_gap
    if lam_lb >= 1.0:
        return 1
    return min(max_gap, max(1, int(math.ceil(math.log(target_surv) / math.log(1.0 - lam_lb)))))


class DyadicMixtureEProcess:
    """Exact anytime-valid one-sided dyadic mixture e-process for B_k in {0,1} under E[B_k|F_{k-1}] <= p0."""

    def __init__(self, p0: float, n_grid: int = 7):
        self.p0 = max(1e-9, float(p0))
        self.n_grid = n_grid
        if self.p0 >= 1.0:
            # Degenerate null bound p0 >= 1: an upward test can NEVER accumulate evidence (> 1)!
            self.p0 = 1.0
            self.degenerate = True
            self.log_w: list[float] = []
            self.cs: list[float] = []
            self.log_h1: list[float] = []
            self.log_h0: list[float] = []
            self.log_e: list[float] = []
        else:
            self.degenerate = False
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
        if self.degenerate:
            return 1.0
        inc = self.log_h1 if b == 1 else self.log_h0
        for j in range(self.n_grid):
            self.log_e[j] += inc[j]
        return self.value()

    def value(self) -> float:
        if self.degenerate:
            return 1.0
        m = max(self.log_w[j] + self.log_e[j] for j in range(self.n_grid))
        if m > 600.0:
            return math.exp(600.0)
        return math.exp(m) * sum(math.exp(self.log_w[j] + self.log_e[j] - m) for j in range(self.n_grid))


class FreshSplitLCBSR:
    """
    Integrated Fresh-Split Clopper-Pearson LCB Shiryaev-Roberts downward monitor.
    - Calibrates c_ref = min(c_cap, ClopperPearsonLower(k, n_cal, beta)) on a STRICTLY FRESH
      calibration split never reused in discovery or monitoring.
    - Refuses installation if the FINAL capped reference c_ref <= p_drop + min_margin.
    - Exact i.i.d.-window single-calibration expected-alarm bound (used rigorously in 4C-4/4C-4b):
        E[F_T] <= (1 - beta)*(T / A_sr) + beta * T.
      For spaced algebraic windows with residual survival s_bar > 0, operates as an empirical
      spaced-window change detector (NOT claiming an i.i.d.-binomial theorem).
    """

    def __init__(
        self,
        p_drop: float,
        a_sr: float = 600.0,
        beta: float = 0.01,
        c_cap: float = 0.75,
        min_margin: float = 0.015,
    ):
        self.p_drop = float(p_drop)
        self.a_sr = float(a_sr)
        self.beta = float(beta)
        self.c_cap = float(c_cap)
        self.min_margin = float(min_margin)
        self.c_mon: float | None = None
        self.stat: float = 0.0
        self.installed: bool = False
        self.cal_k: int = 0
        self.cal_n: int = 0
        self.alarms: int = 0

    def calibrate_from_fresh_outcomes(self, outcomes: list[int]) -> bool:
        self.cal_n = len(outcomes)
        self.cal_k = sum(outcomes)
        lcb = clopper_pearson_lower(self.cal_k, self.cal_n, beta=self.beta)
        c_ref = min(self.c_cap, lcb)
        if c_ref <= self.p_drop + self.min_margin:
            self.installed = False
            self.c_mon = None
            self.stat = 0.0
            return False
        self.c_mon = c_ref
        self.installed = True
        self.stat = 0.0
        return True

    def update(self, b: int) -> bool:
        if not self.installed or self.c_mon is None:
            return False
        lr = (self.p_drop / self.c_mon) if b == 1 else ((1.0 - self.p_drop) / (1.0 - self.c_mon))
        self.stat = (1.0 + self.stat) * lr
        if self.stat >= self.a_sr:
            self.alarms += 1
            self.stat = 0.0
            return True
        return False


# ============================================================================
# 5. Centralizer-Quotient Algebra & Partial-Table Symmetry Extraction
# ============================================================================

class CentralizerOperatorAlgebra:
    """
    Origin-free executable permutation algebra induced from experience (NO group names,
    NO hardcoded linear menus, NO exponent==9 hardcoding!).

    Given generating permutations of a regular left action T_L <= S_M:
      1. Computes BFS closure T_L and verifies strict regularity (|T_L|=M, simply transitive).
      2. Constructs the CANONICAL CENTRALIZER (opposite regular group) T_R = C_{S_M}(T_L)
         via R_v(tau(u0)) = tau(v) (independent of u0!), verifying commutation with T_L.
      3. Provides BOTH:
           - `right_disp(x, y)` in T_R: EXACTLY LEFT-INVARIANT rho_{g(x)->g(y)} = rho_{x->y}
             for ALL g in T_L (abelian AND non-abelian D_4!).
           - `left_disp(x, y)` in T_L: Study 48 ablation (transforms by conjugation in D_4!).
      4. Automatically enumerates ALL complete-mapping automorphisms phi in Aut(T_R)
         (phi(d) != d for all d != id): 3 in Z_9, 27 in Z_3^2, 0 in D_4!
      5. Computes smallest_prime = p_min(M) purely from M (no exponent==9 branching!).
    """

    def __init__(self, m_alpha: int):
        self.M = m_alpha
        self.ident = tuple(range(m_alpha))
        self.smallest_prime = smallest_prime_divisor(m_alpha)
        self._reset()

    def _reset(self) -> None:
        self.is_regular: bool = False
        self.is_abelian: bool = False
        self.exponent: int = 1
        self.left_elems: list[tuple[int, ...]] = []
        self.left_set: set[tuple[int, ...]] = set()
        self.right_elems: list[tuple[int, ...]] = []
        self.right_idx: dict[tuple[int, ...], int] = {}
        self.left_disp_tbl: list[list[int]] = []   # index into left_elems
        self.right_disp_tbl: list[list[int]] = []  # index into right_elems
        self.right_mul: list[list[int]] = []       # compose_perm(R_a, R_b) index
        self.right_inv: list[int] = []
        self.fpf_auts: list[tuple[int, ...]] = []  # complete-mapping automorphisms of (T_R, compose)

    def induce_from_permutations(self, gens: list[tuple[int, ...]]) -> bool:
        self._reset()
        M = self.M
        valid_gens: list[tuple[int, ...]] = []
        for g in gens:
            if len(g) != M or set(g) != set(range(M)):
                return False
            if g != self.ident:
                valid_gens.append(g)
        if not valid_gens:
            return False

        # BFS closure capped at M + 1
        closed: set[tuple[int, ...]] = {self.ident}
        queue = collections.deque([self.ident])
        while queue:
            cur = queue.popleft()
            for g in valid_gens:
                nxt = compose_perm(g, cur)
                if nxt not in closed:
                    closed.add(nxt)
                    if len(closed) > M:
                        return False
                    queue.append(nxt)

        if len(closed) != M:
            return False

        elems = sorted(closed)
        # Ensure identity is at index 0
        elems.remove(self.ident)
        elems = [self.ident] + elems

        # Verify strict sharp transitivity (regularity)
        ldisp = [[-1] * M for _ in range(M)]
        for idx, tau in enumerate(elems):
            for x in range(M):
                y = tau[x]
                if ldisp[x][y] != -1:
                    return False
                ldisp[x][y] = idx
        if any(ldisp[x][y] == -1 for x in range(M) for y in range(M)):
            return False

        # Construct canonical centralizer T_R = C_{S_M}(T_L): R_v(tau(0)) = tau(v)
        r_perms: list[tuple[int, ...]] = []
        for v in range(M):
            perm = [-1] * M
            for tau in elems:
                perm[tau[0]] = tau[v]
            pt = tuple(perm)
            if set(pt) != set(range(M)):
                return False
            r_perms.append(pt)

        # Ensure identity is at index 0 of right_elems
        r_set = set(r_perms)
        if len(r_set) != M or self.ident not in r_set:
            return False
        # Verify commutation with T_L!
        for tau in elems:
            for r in r_perms:
                if compose_perm(tau, r) != compose_perm(r, tau):
                    return False

        r_sorted = sorted(r_set)
        r_sorted.remove(self.ident)
        r_sorted = [self.ident] + r_sorted
        r_idx = {p: i for i, p in enumerate(r_sorted)}

        rdisp = [[-1] * M for _ in range(M)]
        for idx, rho in enumerate(r_sorted):
            for x in range(M):
                y = rho[x]
                if rdisp[x][y] != -1:
                    return False
                rdisp[x][y] = idx

        rmul = [[r_idx[compose_perm(r_sorted[a], r_sorted[b])] for b in range(M)] for a in range(M)]
        rinv = [r_idx[invert_perm(r_sorted[a])] for a in range(M)]

        self.is_regular = True
        self.left_elems = elems
        self.left_set = closed
        self.right_elems = r_sorted
        self.right_idx = r_idx
        self.left_disp_tbl = ldisp
        self.right_disp_tbl = rdisp
        self.right_mul = rmul
        self.right_inv = rinv
        self.is_abelian = all(rmul[a][b] == rmul[b][a] for a in range(M) for b in range(M))
        ex = 1
        for p in elems:
            ex = math.lcm(ex, perm_order(p))
        self.exponent = ex
        self.fpf_auts = self._enumerate_complete_mapping_auts()
        return True

    def _enumerate_complete_mapping_auts(self) -> list[tuple[int, ...]]:
        """
        Automatically enumerates ALL fixed-point-free (complete-mapping) automorphisms of
        (T_R, compose_perm): phi(0)=0, phi(a o b) = phi(a) o phi(b), phi(d) != d for all d != 0.
        """
        M = self.M
        mul = self.right_mul
        # Minimal generating set of T_R
        gens: list[int] = []
        sub = {0}
        for x in range(1, M):
            if x not in sub:
                gens.append(x)
                sub.add(x)
                changed = True
                while changed:
                    changed = False
                    for a in list(sub):
                        for b in list(sub):
                            ab = mul[a][b]
                            if ab not in sub:
                                sub.add(ab)
                                changed = True
        fpf: list[tuple[int, ...]] = []
        seen: set[tuple[int, ...]] = set()
        for imgs in itertools.product(range(1, M), repeat=len(gens)):
            phi: dict[int, int] = {0: 0}
            q = list(zip(gens, imgs))
            ok = True
            while q and ok:
                a, pa = q.pop()
                if a in phi:
                    if phi[a] != pa:
                        ok = False
                    continue
                if a != 0 and pa == a:
                    ok = False
                    break
                phi[a] = pa
                for b, pb in list(phi.items()):
                    for u, v, pu, pv in ((a, b, pa, pb), (b, a, pb, pa)):
                        uv = mul[u][v]
                        puv = mul[pu][pv]
                        if uv in phi:
                            if phi[uv] != puv:
                                ok = False
                                break
                        else:
                            if uv != 0 and puv == uv:
                                ok = False
                                break
                            q.append((uv, puv))
                    if not ok:
                        break
            if ok and len(phi) == M and len(set(phi.values())) == M:
                pt = tuple(phi[i] for i in range(M))
                if pt not in seen:
                    seen.add(pt)
                    fpf.append(pt)
        return fpf

    def right_disp(self, x: int, y: int) -> int:
        return self.right_disp_tbl[x][y]

    def left_disp(self, x: int, y: int) -> int:
        return self.left_disp_tbl[x][y]

    def apply_right(self, rho_idx: int, x: int) -> int:
        return self.right_elems[rho_idx][x]

    def apply_left(self, tau_idx: int, x: int) -> int:
        return self.left_elems[tau_idx][x]

    def tier_a_residual(self, phi: tuple[int, ...], d_in: int, d_out: int) -> int:
        """For Psi(d) = c o phi(d) in (T_R, compose_perm), returns c = d_out o phi(d_in)^{-1}."""
        return self.right_mul[d_out][self.right_inv[phi[d_in]]]

    def tier_a_predict(self, phi: tuple[int, ...], c_idx: int, y0: int, y1: int) -> int:
        d_in = self.right_disp(y0, y1)
        d_out = self.right_mul[c_idx][phi[d_in]]
        return self.apply_right(d_out, y0)

    def tier_b_predict(self, psi_table: dict[int, int], y0: int, y1: int, use_left: bool = False) -> int | None:
        if use_left:
            d_in = self.left_disp(y0, y1)
            if d_in not in psi_table:
                return None
            return self.apply_left(psi_table[d_in], y0)
        d_in = self.right_disp(y0, y1)
        if d_in not in psi_table:
            return None
        return self.apply_right(psi_table[d_in], y0)


def extract_permutation_from_counts(
    mat: list[list[int]],
    min_row_samples: int = 2,
    min_peak_frac: float = 0.42,
) -> tuple[bool, tuple[int, ...], float]:
    M = len(mat)
    perm = [-1] * M
    min_f = 1.0
    for r in range(M):
        tot = sum(mat[r])
        if tot < min_row_samples:
            return False, (), 0.0
        best_c = max(range(M), key=lambda c: mat[r][c])
        frac = mat[r][best_c] / tot
        if frac < min_peak_frac:
            return False, (), 0.0
        perm[r] = best_c
        min_f = min(min_f, frac)
    if len(set(perm)) != M:
        return False, (), 0.0
    return True, tuple(perm), min_f


def extract_symmetry_group_from_counts(
    counts: list[list[collections.Counter]],
    m_alpha: int,
    max_auts: int = 64,
) -> tuple[str, set[tuple[int, ...]], int]:
    """
    Route 2 (Zero-Self-Loop Relation -> Operator Symmetry Extractor):
    Given empirical noisy 3-read counts[x][y][z] from Relation S_1, builds a margin-filtered
    confident partial map and searches for diagonal automorphisms g in S_M preserving S_1
    with verified minimum overlap (>= 2*M) and agreement (>= 0.95).

    Honestly classifies into 4 outcomes:
      - "insufficient_coverage"
      - "unique_regular_symmetry"            (|G_sym| == M, closed & simply transitive!)
      - "ambiguous_multiple_regular_subgroups" (|G_sym| > M, e.g. Z9_lin order-54 Aff(Z9)!)
      - "trivial_or_nonregular"              (e.g. SymFree_Latin9 with |Aut_diag|=1!)
    """
    obs: dict[tuple[int, int], int] = {}
    for x in range(m_alpha):
        for y in range(m_alpha):
            c = counts[x][y]
            if not c:
                continue
            tot = sum(c.values())
            mc = c.most_common(2)
            v1, c1 = mc[0]
            c2 = mc[1][1] if len(mc) > 1 else 0
            if c1 >= 2 and (c1 - c2) >= 2 and (c1 / tot) >= 0.55:
                obs[(x, y)] = v1
    if len(obs) < 3 * m_alpha:
        return "insufficient_coverage", set(), len(obs)

    def search(max_mm: int) -> set[tuple[int, ...]]:
        found: set[tuple[int, ...]] = set()

        def bt(g_map: dict[int, int], used: set[int], mm: int) -> None:
            if len(found) >= max_auts:
                return
            if len(g_map) == m_alpha:
                perm = tuple(g_map[i] for i in range(m_alpha))
                ov = 0
                ag = 0
                for (u, v), w in obs.items():
                    gu, gv = perm[u], perm[v]
                    if (gu, gv) in obs:
                        ov += 1
                        if obs[(gu, gv)] == perm[w]:
                            ag += 1
                if ov >= 2 * m_alpha and (ag / ov) >= 0.95:
                    found.add(perm)
                return
            best_x = max(
                (i for i in range(m_alpha) if i not in g_map),
                key=lambda i: sum(1 for a in g_map if (i, a) in obs or (a, i) in obs),
            )
            for v in range(m_alpha):
                if v in used:
                    continue
                ng = dict(g_map)
                nu = set(used)
                nmm = mm
                q = [(best_x, v)]
                ok = True
                while q and ok:
                    a, ga = q.pop()
                    if a in ng:
                        if ng[a] != ga:
                            ok = False
                        continue
                    if ga in nu:
                        ok = False
                        continue
                    ng[a] = ga
                    nu.add(ga)
                    for b, gb in list(ng.items()):
                        for u1, u2, v1, v2 in ((a, b, ga, gb), (b, a, gb, ga)):
                            if (u1, u2) in obs and (v1, v2) in obs:
                                z, gz = obs[(u1, u2)], obs[(v1, v2)]
                                if z in ng:
                                    if ng[z] != gz:
                                        nmm += 1
                                        if nmm > max_mm:
                                            ok = False
                                            break
                                elif gz in nu:
                                    nmm += 1
                                    if nmm > max_mm:
                                        ok = False
                                        break
                                else:
                                    q.append((z, gz))
                        if not ok:
                            break
                if ok:
                    bt(ng, nu, nmm)

        bt({}, set(), 0)
        return found

    found = search(0)
    if len(found) < m_alpha:
        found2 = search(1)
        if len(found2) > len(found):
            found = found2

    def _gen_closed_in_found(gens: list[tuple[int, ...]]) -> frozenset[tuple[int, ...]] | None:
        ident = tuple(range(m_alpha))
        cur: set[tuple[int, ...]] = {ident}
        q = [ident]
        for g in gens:
            if g not in cur:
                cur.add(g)
                q.append(g)
        while q:
            a = q.pop()
            for g in gens:
                c = compose_perm(a, g)
                if c not in found:
                    return None
                if c not in cur:
                    cur.add(c)
                    if len(cur) > m_alpha:
                        return None
                    q.append(c)
        if len(cur) != m_alpha:
            return None
        if not all(len({p[i] for p in cur}) == m_alpha for i in range(m_alpha)):
            return None
        return frozenset(cur)

    # Explicitly enumerate distinct regular subgroups of order M contained in `found`!
    ident = tuple(range(m_alpha))
    reg_subgroups: set[frozenset[tuple[int, ...]]] = set()
    if len(found) == m_alpha:
        is_closed = all(compose_perm(a, b) in found for a in found for b in found)
        is_trans = all(len({p[i] for p in found}) == m_alpha for i in range(m_alpha))
        if is_closed and is_trans:
            reg_subgroups.add(frozenset(found))
    elif len(found) > m_alpha:
        cand_els = [p for p in sorted(found) if p != ident and (m_alpha % perm_order(p) == 0)]
        # 1-generated regular subgroups (cyclic, e.g., Z9 and the non-translation 9-cycle 4x+1!)
        for g in cand_els:
            if perm_order(g) == m_alpha:
                sub = _gen_closed_in_found([g])
                if sub is not None:
                    reg_subgroups.add(sub)
        # 2-generated regular subgroups (covers D4, Z3xZ3, etc.)
        if len(reg_subgroups) < 2:
            for i in range(len(cand_els)):
                for j in range(i + 1, len(cand_els)):
                    sub = _gen_closed_in_found([cand_els[i], cand_els[j]])
                    if sub is not None:
                        reg_subgroups.add(sub)
                        if len(reg_subgroups) >= 2:
                            break
                if len(reg_subgroups) >= 2:
                    break

    if len(reg_subgroups) == 1:
        return "unique_regular_symmetry", set(next(iter(reg_subgroups))), len(obs)
    if len(reg_subgroups) >= 2:
        return "ambiguous_multiple_regular_subgroups", found, len(obs)
    return "trivial_or_nonregular", found, len(obs)


# ============================================================================
# 6. LivingMap: Unbounded BFS & Length-1/2 Closed Loop Enumeration
# ============================================================================

class LivingMap:
    """Online deterministic transition map with UNBOUNDED BFS and length-1/2 closed-loop finder."""

    def __init__(self, num_actions: int):
        self.num_actions = num_actions
        self.states: set[int] = set()
        self.trans: dict[tuple[int, int], int] = {}
        self.dirty_actions: set[int] = set()

    def observe(self, o_prev: int, a: int, o_next: int) -> bool:
        self.states.add(o_prev)
        self.states.add(o_next)
        old = self.trans.get((o_prev, a))
        changed = (old is not None and old != o_next)
        if changed:
            self.dirty_actions.add(a)
        self.trans[(o_prev, a)] = o_next
        return changed

    def shortest_path(self, src: int, dst: int, max_len: int | None = None) -> tuple[int, ...] | None:
        """Unbounded BFS shortest path by default (fixing Study 48's 12-hop truncation!)."""
        if src == dst:
            return ()
        q = collections.deque([(src, ())])
        seen = {src}
        while q:
            u, p = q.popleft()
            if max_len is not None and len(p) >= max_len:
                continue
            for a in range(self.num_actions):
                v = self.trans.get((u, a))
                if v is None:
                    continue
                np = p + (a,)
                if v == dst:
                    return np
                if v not in seen:
                    seen.add(v)
                    q.append((v, np))
        return None

    def apply_word(self, start: int, word: tuple[int, ...]) -> int | None:
        cur = start
        for a in word:
            nxt = self.trans.get((cur, a))
            if nxt is None:
                return None
            cur = nxt
        return cur

    def safe_wait_action(self, cur: int) -> int | None:
        # Prefer verified self-loop at cur
        for a in range(self.num_actions):
            if self.trans.get((cur, a)) == cur:
                return a
        # Else prefer any action whose destination can return to cur
        for a in range(self.num_actions):
            nxt = self.trans.get((cur, a))
            if nxt is not None and self.shortest_path(nxt, cur) is not None:
                return a
        return None

    def find_closed_loops(self, from_state: int, max_len: int = 2) -> list[tuple[int, tuple[int, ...]]]:
        """
        Finds reachable closed loops (s, word) of length 1..max_len across ALL reachable states!
        Solves BOTH split_calibration.py (distributed multi-hub loops) AND frontier_audit.py (2-cycle)!
        """
        reach = [s for s in sorted(self.states) if self.shortest_path(from_state, s) is not None]
        loops: list[tuple[int, tuple[int, ...]]] = []
        seen: set[tuple[int, tuple[int, ...]]] = set()
        # Length-1 self-loops first across all reachable states
        for s in reach:
            for a in range(self.num_actions):
                if self.trans.get((s, a)) == s:
                    k = (s, (a,))
                    if k not in seen:
                        seen.add(k)
                        loops.append(k)
        # Length-2 closed cycles (s -> s1 -> s with s1 != s)
        if max_len >= 2:
            for s in reach:
                for a1 in range(self.num_actions):
                    s1 = self.trans.get((s, a1))
                    if s1 is None or s1 == s:
                        continue
                    for a2 in range(self.num_actions):
                        s2 = self.trans.get((s1, a2))
                        if s2 == s:
                            k = (s, (a1, a2))
                            if k not in seen:
                                seen.add(k)
                                loops.append(k)
        return loops


# ============================================================================
# 7. Unified General-M Three-Clock Lifetime Observer & Stratified Evaluator
# ============================================================================

def eval_stratified_m2(
    world: GeneralGroupLifetimeWorld,
    predictor: Callable[[int, int], int | None],
    decl_path: tuple[int, tuple[int, int]] | None,
    seen_pairs: set[tuple[int, int]],
    true_left_perms: set[tuple[int, ...]] | None = None,
    chance_fallback: bool = False,
) -> dict[str, Any]:
    """
    EXHAUSTIVE stratified evaluation over ALL M^2 ordered pairs (y0, y1) along the ACTUAL
    declared trajectory `decl_path` (including actual delta shifts, ZERO oracle path fallback!).
    Stratifies accuracy cleanly into:
      - ExactM2: all M^2 pairs predicted cleanly without error
      - AllM2: accuracy over all M^2 pairs
      - SeenPair: accuracy over pairs observed in training
      - UnseenPair_SeenOrbit: TRUE zero-shot accuracy over unseen pairs sharing a T_L-orbit with a seen pair!
      - UnseenOrbit: accuracy over pairs in completely unseen T_L-orbits
    If `chance_fallback=True`, abstained (None) predictions receive exact uniform chance 1/M.
    """
    M = world.alphabet_size()
    if decl_path is None:
        return {
            "is_syz": False,
            "exact": False,
            "all_acc": 0.0,
            "seen_acc": None,
            "unseen_seen_orbit_acc": None,
            "unseen_orbit_acc": None,
            "n_seen": 0,
            "n_unseen_seen_orbit": 0,
            "n_unseen_orbit": M * M,
        }
    is_syz, table = world.oracle_exact_clean_completion_table(decl_path[0], decl_path[1])
    if not is_syz:
        return {
            "is_syz": False,
            "exact": False,
            "all_acc": 0.0,
            "seen_acc": None,
            "unseen_seen_orbit_acc": None,
            "unseen_orbit_acc": None,
            "n_seen": len(seen_pairs),
            "n_unseen_seen_orbit": 0,
            "n_unseen_orbit": M * M - len(seen_pairs),
        }

    # Compute which pairs lie in an orbit of a seen pair under true T_L
    if true_left_perms is None:
        true_left_perms = world.oracle_true_left_group_perms()
    seen_orbit_pairs: set[tuple[int, int]] = set()
    for (sx, sy) in seen_pairs:
        for g in true_left_perms:
            seen_orbit_pairs.add((g[sx], g[sy]))

    hits_all = 0.0
    s_hit = s_tot = 0
    uso_hit = uso_tot = 0
    uo_hit = uo_tot = 0
    exact_cnt = 0

    for pair, y2_true in table.items():
        pred = predictor(pair[0], pair[1])
        if pred is None:
            score = (1.0 / M) if chance_fallback else 0.0
            is_hit = False
        else:
            is_hit = (pred == y2_true)
            score = 1.0 if is_hit else 0.0
        if is_hit:
            exact_cnt += 1
        hits_all += score
        if pair in seen_pairs:
            s_tot += 1
            s_hit += score
        elif pair in seen_orbit_pairs:
            uso_tot += 1
            uso_hit += score
        else:
            uo_tot += 1
            uo_hit += score

    return {
        "is_syz": True,
        "exact": (exact_cnt == M * M),
        "all_acc": hits_all / float(M * M),
        "seen_acc": (s_hit / s_tot) if s_tot > 0 else None,
        "unseen_seen_orbit_acc": (uso_hit / uso_tot) if uso_tot > 0 else None,
        "unseen_orbit_acc": (uo_hit / uo_tot) if uo_tot > 0 else None,
        "n_seen": s_tot,
        "n_unseen_seen_orbit": uso_tot,
        "n_unseen_orbit": uo_tot,
    }


class UnifiedLifetimeObserver:
    """
    Single general-M controller interface unifying THREE auditable clocks:
      1. `world_ticks` (physical executed actions; unaffected by exogenous silent wall-clock frames)
      2. `monitoring_clock` (advances ONLY on active-law monitoring trials)
      3. `inquiry_clock` (advances ONLY on fresh hypothesis launches / frontier probes)

    Honest capability declaration (regime dispatch by alphabet size M):
      - For M == 2 (Binary-Parity Frontier Regime): operates closed length-1/2 loops via
        LivingMap (unbounded BFS), FreshSplitLCBSR, and low-duty background probing on
        preserve/flip channels (note: p0=0.50 assumes balanced parity under theta=0, not arbitrary erase channels).
      - For M >= 3 (Centralizer-Quotient Algebraic Regime): operates demand-driven distributed
        multi-hub & length-2 loop induction -> CentralizerOperatorAlgebra T_R = C_{S_M}(T_L) ->
        Two-Tier Quotient Grammar (Tier A: Aut_fpf(T_R), Tier B: Psi: T_R -> T_R) -> Two-Tier
        Pre-Tuple Channel-Adjusted Certification (Tier 1 K=M, Tier 2 K=p_min(M)) ->
        empirical spaced-window SR monitoring + 3-way operator audit (retaining T_old on generator loss).
    """

    def __init__(
        self,
        num_actions: int,
        m_alpha: int,
        lam_lb: float,
        eta_assumed: float = 0.05,
        a0_harmonic: float = 50.0,
        use_left_disp_ablation: bool = False,
        linear_menu_only: bool = False,
        freeze_algebra: bool = False,
        use_fresh_lcb_sr: bool = True,
        fixed_sr_c_mon: float = 0.65,
        sr_a: float = 600.0,
        sr_beta: float = 0.01,
        sr_cal_n: int = 160,
        bg_probe_every: int = 0,
    ):
        self.num_actions = num_actions
        self.M = m_alpha
        self.lam_lb = float(lam_lb)
        self.eta_assumed = float(eta_assumed)
        self.a0_harmonic = float(a0_harmonic)
        self.use_left_disp_ablation = bool(use_left_disp_ablation)
        self.linear_menu_only = bool(linear_menu_only)
        self.freeze_algebra = bool(freeze_algebra)
        self.use_fresh_lcb_sr = bool(use_fresh_lcb_sr)
        self.fixed_sr_c_mon = float(fixed_sr_c_mon)
        self.sr_a = float(sr_a)
        self.sr_beta = float(sr_beta)
        self.sr_cal_n = int(sr_cal_n)
        self.bg_probe_every = int(bg_probe_every)

        # Three auditable clocks
        self.world_ticks: int = 0
        self.monitoring_clock: int = 0
        self.inquiry_clock: int = 0
        self.bg_probe_ticks: int = 0
        self.calibration_ticks: int = 0
        self.last_scored_tick: int = -1

        # World map & state
        self.map = LivingMap(num_actions)
        self.o_cur: int = -1
        self.y_cur: int = -1
        self.explored_init: bool = False

        # Algebraic regime state (M >= 3)
        self.algebra = CentralizerOperatorAlgebra(m_alpha)
        self.cal_loops: list[tuple[int, tuple[int, ...]]] = []
        self.active_path: tuple[int, tuple[int, int]] | None = None
        self.active_tier: str | None = None  # "TierA" | "TierB"
        self.active_phi: tuple[int, ...] | None = None
        self.active_c: int | None = None
        self.active_psi: dict[int, int] | None = None
        self.tier1_certified: bool = False   # Rejected uniform null (K=M)
        self.tier2_certified: bool = False   # Rejected coset null (K=p_min(M))
        # Fit-seen pairs (Phase A ONLY) tracked separately from total interaction-seen pairs (Phase A+B)!
        self.fit_seen_pairs_by_path: dict[tuple[int, tuple[int, int]], set[tuple[int, int]]] = collections.defaultdict(set)
        self.seen_pairs_by_path: dict[tuple[int, tuple[int, int]], set[tuple[int, int]]] = collections.defaultdict(set)
        self.last_diagnosis: str | None = None
        self.status: str = "uninitialized"

        # Binary frontier regime state (M == 2)
        self.active_motif: tuple[int, tuple[int, ...], tuple[int, ...], bool] | None = None
        self.active_traj: tuple[int, ...] | None = None
        self.known_valid_motifs: list[tuple[int, tuple[int, ...], tuple[int, ...], bool]] = []
        self.frontier_cursor: int = 0
        self.bg_counter: int = 0

        # Monitoring state (integrated FreshSplit-LCB-SR or fixed fallback for ablation)
        self.sr: FreshSplitLCBSR | None = None
        self.sr_installed: bool = False

    def _clear_active_law(self) -> None:
        """Transactionally clears active algebraic law and monitoring state."""
        self.active_path = None
        self.active_tier = None
        self.active_phi = None
        self.active_c = None
        self.active_psi = None
        self.tier1_certified = False
        self.tier2_certified = False
        self.sr = None
        self.sr_installed = False

    def _poll_silent_frames(self, world: PublicWorldView) -> None:
        """Consumes any exogenous silent frames with literally zero internal state mutation."""
        while True:
            tag, obs = world.poll_frame()
            if tag == "SILENT":
                continue
            if self.o_cur == -1 and obs is not None:
                self.o_cur, self.y_cur = obs
                self.map.states.add(self.o_cur)
            break

    def sync_obs(self, world: PublicWorldView) -> None:
        self._poll_silent_frames(world)
        if self.o_cur == -1:
            self.o_cur, self.y_cur = world.current_obs()
            self.map.states.add(self.o_cur)

    def _act(self, world: PublicWorldView, a: int) -> tuple[int, int]:
        self._poll_silent_frames(world)
        o_prev = self.o_cur
        o_next, y_next = world.step(a)
        self.world_ticks += 1
        self.map.observe(o_prev, a, o_next)
        self.o_cur, self.y_cur = o_next, y_next
        return o_next, y_next

    def explore_map(self, world: PublicWorldView, tick_budget: int) -> None:
        if self.o_cur == -1:
            self.sync_obs(world)
        start = self.world_ticks
        while self.world_ticks - start < tick_budget:
            chosen = None
            for a in range(self.num_actions):
                if (self.o_cur, a) not in self.map.trans:
                    chosen = a
                    break
            if chosen is not None:
                self._act(world, chosen)
                continue
            best_p = None
            for s in sorted(self.map.states):
                if any((s, a) not in self.map.trans for a in range(self.num_actions)):
                    p = self.map.shortest_path(self.o_cur, s)
                    if p is not None and (best_p is None or len(p) < len(best_p)):
                        best_p = p
            if best_p is None:
                break
            for a in best_p:
                if self.world_ticks - start >= tick_budget:
                    break
                self._act(world, a)

    def _navigate(self, world: PublicWorldView, dst: int, tick_limit: int) -> bool:
        if self.o_cur == dst:
            return True
        p = self.map.shortest_path(self.o_cur, dst)
        if p is None:
            return False
        for a in p:
            if self.world_ticks >= tick_limit:
                return False
            self._act(world, a)
        return self.o_cur == dst

    def _wait_safe(self, world: PublicWorldView, n_ticks: int, tick_limit: int) -> bool:
        for _ in range(n_ticks):
            if self.world_ticks >= tick_limit:
                return False
            a = self.map.safe_wait_action(self.o_cur)
            if a is None:
                a = 0
            self._act(world, a)
        return True

    # ------------------------------------------------------------------
    # Demand-Driven Distributed Multi-Hub & Length-2 Cycle Operator Induction
    # ------------------------------------------------------------------
    def induce_algebra_distributed(
        self,
        world: PublicWorldView,
        tick_limit: int,
        pairs_per_loop: int = 110,
        seed: int = 0,
        max_loop_len: int = 1,
    ) -> bool:
        """
        Route 1: Demand-driven distributed operator induction across ALL reachable closed loops
        (length 1, and optionally length 2 if length 1 does not yield a regular group!).
        Interleaves sampling across candidate loops round-robin so distributed generators (e.g.
        g1 at state 0, g2 at state 1 in split_calibration.py) mix q_t across all M symbols!
        """
        t0 = self.world_ticks
        rng = random.Random(seed + 7123)
        all_loops = self.map.find_closed_loops(self.o_cur, max_len=max_loop_len)
        if not all_loops:
            self.status = "no_closed_loops"
            self.calibration_ticks += self.world_ticks - t0
            return False

        # Group loops by length: try length-1 loops across ALL reachable states first!
        loops_l1 = [lp for lp in all_loops if len(lp[1]) == 1]
        loops_l2 = [lp for lp in all_loops if len(lp[1]) == 2]
        loop_batches = [loops_l1] + ([loops_l2] if loops_l2 else [])
        accumulated_perms: list[tuple[int, ...]] = []
        used_loops: list[tuple[int, tuple[int, ...]]] = []

        for batch in loop_batches:
            if not batch or self.world_ticks >= tick_limit:
                continue
            counts = {lp: [[0] * self.M for _ in range(self.M)] for lp in batch}
            # Round-robin interleaved sampling across all loops in the batch!
            for rnd in range(pairs_per_loop):
                if self.world_ticks + 4 >= tick_limit:
                    break
                for lp in batch:
                    s_lp, w_lp = lp
                    if self.world_ticks + len(w_lp) + 3 >= tick_limit:
                        break
                    if self.o_cur != s_lp and not self._navigate(world, s_lp, tick_limit):
                        continue
                    # Mix with 0 or 1 extra step of w_lp for uniform row coverage
                    if rng.random() < 0.5:
                        for a in w_lp:
                            if self.world_ticks + len(w_lp) + 1 >= tick_limit:
                                break
                            self._act(world, a)
                    if self.o_cur != s_lp:
                        continue
                    if self.world_ticks <= self.last_scored_tick:
                        # Fresh-read barrier
                        for a in w_lp:
                            if self.world_ticks >= tick_limit:
                                break
                            self._act(world, a)
                        if self.o_cur != s_lp or self.world_ticks <= self.last_scored_tick:
                            continue
                    y1 = self.y_cur
                    self.last_scored_tick = self.world_ticks
                    ok_w = True
                    for a in w_lp:
                        if self.world_ticks >= tick_limit:
                            ok_w = False
                            break
                        self._act(world, a)
                    if not ok_w or self.o_cur != s_lp:
                        continue
                    y2 = self.y_cur
                    self.last_scored_tick = self.world_ticks
                    counts[lp][y1][y2] += 1

            for lp in batch:
                ok_p, perm, _ = extract_permutation_from_counts(counts[lp], min_row_samples=2, min_peak_frac=0.40)
                if ok_p and perm != self.algebra.ident:
                    accumulated_perms.append(perm)
                    used_loops.append(lp)

            if accumulated_perms and self.algebra.induce_from_permutations(accumulated_perms):
                self.cal_loops = used_loops
                self.calibration_ticks += self.world_ticks - t0
                self.status = "algebra_induced"
                return True

        self.calibration_ticks += self.world_ticks - t0
        self.status = "insufficient_algebra_coverage"
        return False

    def audit_operators_3way(
        self,
        world: PublicWorldView,
        tick_limit: int,
        pairs_per_loop: int = 80,
        seed: int = 0,
    ) -> tuple[str, list[tuple[int, ...]]]:
        """
        3-way operator-consistency audit (fixing Study 48's generator_loss_audit & operator_audit bug!):
          - "insufficient_data":      tick budget exhausted before sufficient pairs
          - "no_operators_recovered": sufficient pairs collected, ALL recovered loops are identity/unrecovered
                                      (e.g. generators vanished delta->0! NEVER misclassified as outside_old_algebra!)
          - "in_old_algebra":         >=1 non-identity operator recovered AND all lie in T_old!
          - "outside_old_algebra":    >=1 non-identity operator recovered AND at least one LEFT T_old!
        """
        if not self.cal_loops:
            return "no_operators_recovered", []
        rng = random.Random(seed + 55113)
        counts = {lp: [[0] * self.M for _ in range(self.M)] for lp in self.cal_loops}
        per_loop_got = {lp: 0 for lp in self.cal_loops}
        for rnd in range(pairs_per_loop):
            if self.world_ticks + 4 >= tick_limit:
                break
            for lp in self.cal_loops:
                s_lp, w_lp = lp
                if self.world_ticks + len(w_lp) + 2 >= tick_limit:
                    break
                if self.o_cur != s_lp and not self._navigate(world, s_lp, tick_limit):
                    continue
                if rng.random() < 0.5:
                    for a in w_lp:
                        if self.world_ticks + len(w_lp) + 1 >= tick_limit:
                            break
                        self._act(world, a)
                if self.o_cur != s_lp:
                    continue
                if self.world_ticks <= self.last_scored_tick:
                    for a in w_lp:
                        if self.world_ticks >= tick_limit:
                            break
                        self._act(world, a)
                    if self.o_cur != s_lp or self.world_ticks <= self.last_scored_tick:
                        continue
                y1 = self.y_cur
                self.last_scored_tick = self.world_ticks
                ok_w = True
                for a in w_lp:
                    if self.world_ticks >= tick_limit:
                        ok_w = False
                        break
                    self._act(world, a)
                if not ok_w or self.o_cur != s_lp:
                    continue
                y2 = self.y_cur
                self.last_scored_tick = self.world_ticks
                counts[lp][y1][y2] += 1
                per_loop_got[lp] += 1

        if any(v < 15 for v in per_loop_got.values()):
            return "insufficient_data", []

        non_id: list[tuple[int, ...]] = []
        for lp in self.cal_loops:
            ok_p, perm, _ = extract_permutation_from_counts(counts[lp], min_row_samples=2, min_peak_frac=0.40)
            if ok_p and perm != self.algebra.ident:
                non_id.append(perm)
        if not non_id:
            return "no_operators_recovered", []
        if all(p in self.algebra.left_set for p in non_id):
            return "in_old_algebra", non_id
        return "outside_old_algebra", non_id

    # ------------------------------------------------------------------
    # Spaced 3-Read Sampling & Path Enumeration (M >= 3)
    # ------------------------------------------------------------------
    def _sample_3read_once(
        self,
        world: PublicWorldView,
        entry_o: int,
        word_act: tuple[int, int],
        gap: int,
        tick_limit: int,
    ) -> tuple[bool, tuple[int, int, int]]:
        exp_o1 = self.map.trans.get((entry_o, word_act[0]))
        exp_o2 = self.map.trans.get((exp_o1, word_act[1])) if exp_o1 is not None else None
        t_start = self.world_ticks
        path = self.map.shortest_path(self.o_cur, entry_o)
        if path is None:
            return False, (0, 0, 0)
        extra = max(0, gap - len(path))
        if extra > 0 and not self._wait_safe(world, extra, tick_limit):
            return False, (0, 0, 0)
        if not self._navigate(world, entry_o, tick_limit):
            return False, (0, 0, 0)
        rem = gap - (self.world_ticks - t_start)
        if rem > 0:
            if not self._wait_safe(world, rem, tick_limit):
                return False, (0, 0, 0)
            if not self._navigate(world, entry_o, tick_limit):
                return False, (0, 0, 0)

        # Fresh-read barrier at offset 0
        if self.world_ticks <= self.last_scored_tick:
            a_safe = self.map.safe_wait_action(entry_o)
            if a_safe is None or self.world_ticks >= tick_limit:
                return False, (0, 0, 0)
            self._act(world, a_safe)
            if self.o_cur != entry_o and not self._navigate(world, entry_o, tick_limit):
                return False, (0, 0, 0)
        if self.world_ticks <= self.last_scored_tick:
            raise RuntimeError("Overlapping 3-read emission at offset 0")
        y0 = self.y_cur
        self.last_scored_tick = self.world_ticks

        if self.world_ticks + 2 > tick_limit:
            return False, (0, 0, 0)
        self._act(world, word_act[0])
        o1_real = self.o_cur
        y1 = self.y_cur
        self.last_scored_tick = self.world_ticks

        self._act(world, word_act[1])
        o2_real = self.o_cur
        y2 = self.y_cur
        self.last_scored_tick = self.world_ticks
        if (exp_o1 is not None and o1_real != exp_o1) or (exp_o2 is not None and o2_real != exp_o2):
            return False, (0, 0, 0)
        return True, (y0, y1, y2)

    def _enumerate_3state_paths(self) -> list[tuple[int, tuple[int, int]]]:
        """
        Enumerates distinct reachable 3-state trajectories on LivingMap.
        Zero-oracle non-abelian hygiene: prefers paths avoiding known non-identity
        1-step generator actions from `self.cal_loops`, because traversing a non-central
        generator delta_a not in Z(G) conjugates q_t^{-1} delta_a q_t across reads!
        """
        gen_actions = {w[0] for _s, w in self.cal_loops if len(w) == 1}
        best_by_set: dict[frozenset[int], tuple[int, tuple[int, tuple[int, int]]]] = {}
        for o0 in sorted(self.map.states):
            if self.map.shortest_path(self.o_cur, o0) is None:
                continue
            for a1 in range(self.num_actions):
                o1 = self.map.trans.get((o0, a1))
                if o1 is None or o1 == o0:
                    continue
                for a2 in range(self.num_actions):
                    o2 = self.map.trans.get((o1, a2))
                    if o2 is None or o2 == o0 or o2 == o1:
                        continue
                    sset = frozenset((o0, o1, o2))
                    gen_cost = (1 if a1 in gen_actions else 0) + (1 if a2 in gen_actions else 0)
                    cand = (gen_cost, (o0, (a1, a2)))
                    prev = best_by_set.get(sset)
                    if prev is None or cand[0] < prev[0]:
                        best_by_set[sset] = cand
        return [v[1] for _k, v in sorted(best_by_set.items(), key=lambda kv: sorted(kv[0]))]

    def _fit_tier_a(self, tuples_fit: list[tuple[int, int, int]]) -> tuple[tuple[int, ...] | None, int | None, int]:
        """Fits best complete-mapping automorphism phi in Aut(T_R) + constant c on fit split."""
        if not self.algebra.fpf_auts:
            return None, None, -1
        best_phi = None
        best_c = None
        best_hits = -1
        disp_pairs = [
            (self.algebra.right_disp(y0, y1), self.algebra.right_disp(y0, y2))
            for y0, y1, y2 in tuples_fit
        ]
        for phi in self.algebra.fpf_auts:
            cnts = collections.Counter(self.algebra.tier_a_residual(phi, d1, d2) for d1, d2 in disp_pairs)
            c_top, h_top = cnts.most_common(1)[0]
            if h_top > best_hits:
                best_hits = h_top
                best_phi = phi
                best_c = c_top
        return best_phi, best_c, best_hits

    def _fit_tier_b(self, tuples_fit: list[tuple[int, int, int]], use_left: bool = False) -> dict[int, int]:
        """Fits orbit-quotient map Psi: T_R -> T_R (or T_L -> T_L ablation) by per-orbit mode."""
        by_orbit: dict[int, collections.Counter] = collections.defaultdict(collections.Counter)
        for y0, y1, y2 in tuples_fit:
            if use_left:
                d_in = self.algebra.left_disp(y0, y1)
                d_out = self.algebra.left_disp(y0, y2)
            else:
                d_in = self.algebra.right_disp(y0, y1)
                d_out = self.algebra.right_disp(y0, y2)
            by_orbit[d_in][d_out] += 1
        return {d: c.most_common(1)[0][0] for d, c in by_orbit.items() if c}

    def predict_third(self, y0: int, y1: int) -> int | None:
        if not self.algebra.is_regular or self.active_tier is None:
            return None
        if self.active_tier == "TierA":
            assert self.active_phi is not None and self.active_c is not None
            return self.algebra.tier_a_predict(self.active_phi, self.active_c, y0, y1)
        if self.active_tier == "TierB" and self.active_psi is not None:
            return self.algebra.tier_b_predict(self.active_psi, y0, y1, use_left=self.use_left_disp_ablation)
        return None

    @staticmethod
    def _binom_excess_llr(k: int, n: int, p0: float) -> float:
        """One-sided binomial generalized LLR statistic (Phase-A ranking heuristic ONLY)."""
        if n <= 0 or k <= 0:
            return 0.0
        p_hat = k / n
        if p_hat <= p0:
            return 0.0
        llr = k * math.log(p_hat / p0)
        if k < n:
            llr += (n - k) * math.log((1.0 - p_hat) / (1.0 - p0))
        return llr

    def _orbit_collision_llr(self, tuples_scr: list[tuple[int, int, int]]) -> float:
        """Within-orbit all-pairs collision excess LLR against uniform 1/M (Phase-A ranking ONLY)."""
        orb_cnts: dict[int, collections.Counter] = collections.defaultdict(collections.Counter)
        for y0, y1, y2 in tuples_scr:
            di = self.algebra.left_disp(y0, y1) if self.use_left_disp_ablation else self.algebra.right_disp(y0, y1)
            do = self.algebra.left_disp(y0, y2) if self.use_left_disp_ablation else self.algebra.right_disp(y0, y2)
            orb_cnts[di][do] += 1
        total_pairs = 0
        agree_pairs = 0
        for c in orb_cnts.values():
            n_d = sum(c.values())
            total_pairs += n_d * (n_d - 1) // 2
            for v in c.values():
                agree_pairs += v * (v - 1) // 2
        return self._binom_excess_llr(agree_pairs, total_pairs, 1.0 / self.M)

    def discover_and_certify_algebraic(
        self,
        world: PublicWorldView,
        tick_limit: int,
        seed: int = 0,
        skip_induction: bool = False,
        explore_budget: int = 60,
        cal_pairs_per_loop: int = 110,
        screen_n: int = 16,
        tier_b_max_fit_n: int = 84,
        tier_sel_n: int = 14,
        cert_quota: int = 110,
        require_tier2: bool = True,
        install_sr: bool = False,
        max_loop_len: int = 2,
    ) -> dict[str, Any]:
        """
        Algebraic Centralizer-Quotient pipeline:
          1. Explore map + demand-driven distributed operator induction (unless skip_induction=True).
          2. Phase A1 (Rank-all-paths pre-screen, ZERO reuse in Phase B!):
             Collect `screen_n` spaced tuples on every reachable 3-state path and rank descending
             by complexity-penalized max(adj_LLR_TierA, LLR_OrbitCollision).
          3. Phase A2 (Adaptive orbit-coverage Fit + Strictly Disjoint Held-Out Selection):
             Expand ONLY the highest-ranked promising path(s); stop Tier-B fit early once every
             orbit in T_R has >= 5 observations (capped at `tier_b_max_fit_n`), then select
             Tier A vs Tier B on `tier_sel_n` fresh discovery tuples and freeze `Psi_hat`.
          4. Phase B (Strictly FRESH Certification Split under FULL harmonic A_k = A_0*k*(k+1)):
             Certify BOTH Tier 1 (`p0_T1`, K = M: uniform-null rejection) AND Tier 2
             (`p0_T2`, K = p_min(M): uniform-coset-null rejection).
        """
        if self.o_cur == -1:
            self.sync_obs(world)
        if explore_budget > 0:
            self.explore_map(world, min(explore_budget, max(0, tick_limit - self.world_ticks)))

        if not skip_induction:
            if not self.induce_algebra_distributed(
                world, tick_limit, pairs_per_loop=cal_pairs_per_loop, seed=seed, max_loop_len=max_loop_len
            ):
                self._clear_active_law()
                return {"tier1": False, "tier2": False, "identified": False, "status": self.status, "ticks": self.world_ticks}

        if not self.algebra.is_regular:
            self._clear_active_law()
            return {"tier1": False, "tier2": False, "identified": False, "status": self.status, "ticks": self.world_ticks}

        gap = choose_spaced_gap(self.lam_lb, target_surv=0.05, max_gap=75)
        p0_t1 = channel_adjusted_trial_bound(gap, self.lam_lb, self.M, self.eta_assumed, self.M)
        p0_t2 = channel_adjusted_trial_bound(gap, self.lam_lb, self.M, self.eta_assumed, self.algebra.smallest_prime)

        paths = self._enumerate_3state_paths()
        any_tier1 = False

        # --- Phase A1: Pre-screen ALL candidate paths first (NEVER reused in Phase B!) ---
        screened: list[tuple[float, int, tuple[int, tuple[int, int]], list[tuple[int, int, int]]]] = []
        tier_a_pen = math.log(max(1, len(self.algebra.fpf_auts) * self.M))
        for entry_o, word_act in paths:
            if self.world_ticks >= tick_limit:
                break
            pkey = (entry_o, word_act)
            scr: list[tuple[int, int, int]] = []
            for _ in range(screen_n):
                ok, tup = self._sample_3read_once(world, entry_o, word_act, gap, tick_limit)
                if not ok:
                    break
                self.fit_seen_pairs_by_path[pkey].add((tup[0], tup[1]))
                self.seen_pairs_by_path[pkey].add((tup[0], tup[1]))
                scr.append(tup)
            if len(scr) < 8:
                continue
            phi_s, c_s, hits_a = (None, None, 0) if self.use_left_disp_ablation else self._fit_tier_a(scr)
            llr_a = self._binom_excess_llr(max(0, hits_a), len(scr), 1.0 / self.M) if phi_s is not None else 0.0
            adj_llr_a = max(0.0, llr_a - tier_a_pen)
            if self.linear_menu_only:
                score_p = llr_a
            else:
                llr_orb = self._orbit_collision_llr(scr)
                score_p = max(adj_llr_a, llr_orb)
            screened.append((score_p, max(0, hits_a), pkey, scr))

        screened.sort(key=lambda item: (item[0], item[1]), reverse=True)

        # --- Phase A2 + Phase B: Expand top-ranked promising paths ---
        for rank_idx, (score_p, hits_a0, pkey, scr) in enumerate(screened):
            if self.world_ticks >= tick_limit:
                break
            # Gate out obvious noise (top-1 gets lenient gate 0.8; rank-1 gets 1.2; others >= 2.2)
            min_score = 0.8 if rank_idx == 0 else (1.2 if rank_idx == 1 else 2.2)
            if score_p < min_score:
                continue
            entry_o, word_act = pkey

            if self.linear_menu_only:
                fit_lin = list(scr)
                if hits_a0 < int(0.60 * len(scr)):
                    for _ in range(12):
                        if self.world_ticks >= tick_limit:
                            break
                        ok, tup = self._sample_3read_once(world, entry_o, word_act, gap, tick_limit)
                        if not ok:
                            break
                        self.fit_seen_pairs_by_path[pkey].add((tup[0], tup[1]))
                        self.seen_pairs_by_path[pkey].add((tup[0], tup[1]))
                        fit_lin.append(tup)
                phi_s, c_s, hits_f = self._fit_tier_a(fit_lin)
                if phi_s is None or hits_f < 4:
                    continue
                chosen_tier = "TierA"
                chosen_phi, chosen_c, chosen_psi = phi_s, c_s, None
            else:
                fit_tuples = list(scr)
                if self.algebra.fpf_auts and not self.use_left_disp_ablation and hits_a0 >= int(0.60 * len(scr)):
                    # Strong affine Tier-A candidate -> modest extra fit + held-out selection
                    for _ in range(10):
                        if self.world_ticks >= tick_limit:
                            break
                        ok, tup = self._sample_3read_once(world, entry_o, word_act, gap, tick_limit)
                        if not ok:
                            break
                        self.fit_seen_pairs_by_path[pkey].add((tup[0], tup[1]))
                        self.seen_pairs_by_path[pkey].add((tup[0], tup[1]))
                        fit_tuples.append(tup)
                else:
                    # Adaptive orbit-coverage stopping inside Phase A (ZERO Phase-B overlap!)
                    orb_seen = [0] * self.M
                    for y0, y1, _y2 in fit_tuples:
                        di = self.algebra.left_disp(y0, y1) if self.use_left_disp_ablation else self.algebra.right_disp(y0, y1)
                        orb_seen[di] += 1
                    while len(fit_tuples) < tier_b_max_fit_n and self.world_ticks < tick_limit:
                        if len(fit_tuples) >= 54 and min(orb_seen) >= 5:
                            break
                        ok, tup = self._sample_3read_once(world, entry_o, word_act, gap, tick_limit)
                        if not ok:
                            break
                        self.fit_seen_pairs_by_path[pkey].add((tup[0], tup[1]))
                        self.seen_pairs_by_path[pkey].add((tup[0], tup[1]))
                        fit_tuples.append(tup)
                        di = self.algebra.left_disp(tup[0], tup[1]) if self.use_left_disp_ablation else self.algebra.right_disp(tup[0], tup[1])
                        orb_seen[di] += 1

                # Strictly disjoint held-out model-selection split (Tier A vs Tier B)
                sel_tuples: list[tuple[int, int, int]] = []
                for _ in range(tier_sel_n):
                    if self.world_ticks >= tick_limit:
                        break
                    ok, tup = self._sample_3read_once(world, entry_o, word_act, gap, tick_limit)
                    if not ok:
                        break
                    self.fit_seen_pairs_by_path[pkey].add((tup[0], tup[1]))
                    self.seen_pairs_by_path[pkey].add((tup[0], tup[1]))
                    sel_tuples.append(tup)
                if len(sel_tuples) < 4:
                    continue

                phi_f, c_f, _ = (None, None, -1) if self.use_left_disp_ablation else self._fit_tier_a(fit_tuples)
                psi_f = self._fit_tier_b(fit_tuples, use_left=self.use_left_disp_ablation)

                sel_a = (
                    sum(1 for y0, y1, y2 in sel_tuples if self.algebra.tier_a_predict(phi_f, c_f, y0, y1) == y2)
                    if (phi_f is not None and c_f is not None)
                    else -1
                )
                sel_b = sum(
                    1
                    for y0, y1, y2 in sel_tuples
                    if self.algebra.tier_b_predict(psi_f, y0, y1, use_left=self.use_left_disp_ablation) == y2
                )

                if phi_f is not None and c_f is not None and sel_a >= sel_b - 1 and sel_a >= 3:
                    chosen_tier = "TierA"
                    chosen_phi, chosen_c, chosen_psi = phi_f, c_f, None
                else:
                    chosen_tier = "TierB"
                    # Finalize frozen Tier B map using ALL pre-committed Phase-A data (Fit + Sel, ZERO Phase B!)
                    chosen_phi, chosen_c = None, None
                    chosen_psi = self._fit_tier_b(fit_tuples + sel_tuples, use_left=self.use_left_disp_ablation)

            # --- Phase B: Strictly FRESH Certification Split under FULL Harmonic A_k ---
            self.inquiry_clock += 1
            k = self.inquiry_clock
            thresh = self.a0_harmonic * k * (k + 1)
            e_t1 = DyadicMixtureEProcess(p0=p0_t1, n_grid=7)
            e_t2 = DyadicMixtureEProcess(p0=p0_t2, n_grid=7)
            eff_q = max(cert_quota, int(6.5 * math.log(max(thresh, 10.0))) + 45)

            got_t1 = False
            got_t2 = False
            for s_idx in range(1, eff_q + 1):
                if self.world_ticks >= tick_limit:
                    break
                ok, tup = self._sample_3read_once(world, entry_o, word_act, gap, tick_limit)
                if not ok:
                    break
                self.seen_pairs_by_path[pkey].add((tup[0], tup[1]))
                if chosen_tier == "TierA":
                    pred = self.algebra.tier_a_predict(chosen_phi, chosen_c, tup[0], tup[1])
                else:
                    pred = self.algebra.tier_b_predict(chosen_psi, tup[0], tup[1], use_left=self.use_left_disp_ablation)
                hit = 1 if (pred == tup[2]) else 0
                v1 = e_t1.update(hit)
                v2 = e_t2.update(hit)
                if v1 >= thresh:
                    got_t1 = True
                    any_tier1 = True
                if v2 >= thresh:
                    got_t2 = True
                if got_t1 and (got_t2 or not require_tier2):
                    self.active_path = pkey
                    self.active_tier = chosen_tier
                    self.active_phi = chosen_phi
                    self.active_c = chosen_c
                    self.active_psi = chosen_psi
                    self.tier1_certified = True
                    self.tier2_certified = got_t2
                    self.status = "certified_tier2" if got_t2 else "certified_tier1_only"
                    if install_sr:
                        self._calibrate_algebraic_sr(world, tick_limit, gap, p0_t2)
                    return {
                        "tier1": True,
                        "tier2": got_t2,
                        "identified": True,
                        "tier_used": chosen_tier,
                        "path": pkey,
                        "status": self.status,
                        "ticks": self.world_ticks,
                    }
                if s_idx >= 36 and v1 <= 0.15:
                    break

        self._clear_active_law()
        self.tier1_certified = any_tier1
        self.status = "tier1_coset_only" if any_tier1 else "unidentified"
        return {
            "tier1": any_tier1,
            "tier2": False,
            "identified": False,
            "status": self.status,
            "ticks": self.world_ticks,
        }

    def _calibrate_algebraic_sr(self, world: PublicWorldView, tick_limit: int, gap: int, p_drop: float) -> None:
        """
        Installs empirical spaced-window SR on strictly fresh post-certification windows.
        NOTE: Unlike the i.i.d.-window binary benchmark (4C-4), spaced algebraic trials retain
        residual survival dependence <= s_bar; this monitor is an empirical change detector.
        """
        if not self.use_fresh_lcb_sr:
            self.sr = FreshSplitLCBSR(p_drop=0.22, a_sr=80.0, beta=self.sr_beta, c_cap=0.75)
            self.sr.c_mon = 0.48
            self.sr.installed = True
            self.sr_installed = True
            return
        self.sr = FreshSplitLCBSR(p_drop=max(0.22, p_drop * 0.70), a_sr=120.0, beta=self.sr_beta, c_cap=0.75, min_margin=0.05)
        outcomes: list[int] = []
        assert self.active_path is not None
        e0, w_act = self.active_path
        for _ in range(min(self.sr_cal_n, 30)):
            if self.world_ticks >= tick_limit:
                break
            ok, tup = self._sample_3read_once(world, e0, w_act, gap, tick_limit)
            if not ok:
                break
            outcomes.append(1 if self.predict_third(tup[0], tup[1]) == tup[2] else 0)
        self.sr_installed = self.sr.calibrate_from_fresh_outcomes(outcomes)

    def step_life_algebraic(
        self,
        world: PublicWorldView,
        tick_limit: int,
        seed: int = 0,
    ) -> dict[str, Any]:
        """
        Unified algebraic macro-step (handles BOTH initial-null wake AND continuous SR drift!):
          - First consumes any exogenous silent wall-clock frames (Clock-A invariance).
          - If NO active law (e.g. cold-start theta=0->1): advances physical time & re-probes frontier
            instead of freezing at 0 ticks (fixing operator_audit.py!).
          - If active law exists: collects ONE fresh monitoring trial (advancing `monitoring_clock`),
            updates SR; on alarm runs 3-way operator audit:
              * `insufficient_data`: transactionally clears stale law & abstains safely
              * `in_old_algebra` OR `no_operators_recovered`: RETAINS T_old FIRST and tries
                re-synthesis within T_old (fixing generator_loss_audit.py!)
              * `outside_old_algebra`: re-induces T_new (unless frozen) and re-synthesizes!
        """
        self._poll_silent_frames(world)
        if not self.explored_init:
            self.explore_map(world, min(60, max(0, tick_limit - self.world_ticks)))
            self.explored_init = True

        # Cold-start / Abstaining branch: NEVER freeze at 0 ticks!
        if self.active_path is None:
            if not self._wait_safe(world, 2, tick_limit):
                return {"event": "timeout", "alarm": False, "woke": False, "ticks": self.world_ticks}
            res = self.discover_and_certify_algebraic(
                world,
                tick_limit=min(tick_limit, self.world_ticks + 9500),
                seed=seed + self.inquiry_clock,
                skip_induction=self.algebra.is_regular,
                explore_budget=0,
                install_sr=True,
            )
            return {
                "event": "woke_certified" if res["identified"] else "frontier_probed",
                "alarm": False,
                "woke": bool(res["identified"]),
                "ticks": self.world_ticks,
            }

        gap = choose_spaced_gap(self.lam_lb, target_surv=0.05, max_gap=75)
        e0, w_act = self.active_path
        ok, tup = self._sample_3read_once(world, e0, w_act, gap, tick_limit)
        if not ok:
            return {"event": "insufficient_data", "alarm": False, "recovered": False, "ticks": self.world_ticks}

        self.monitoring_clock += 1
        hit = 1 if self.predict_third(tup[0], tup[1]) == tup[2] else 0
        if self.sr is None or not self.sr.installed:
            return {"event": "monitored_no_sr", "alarm": False, "recovered": True, "ticks": self.world_ticks}

        fired = self.sr.update(hit)
        if not fired:
            return {"event": "monitored_ok", "alarm": False, "recovered": True, "ticks": self.world_ticks}

        alarm_tick = self.world_ticks
        verdict, _ = self.audit_operators_3way(world, tick_limit, pairs_per_loop=75, seed=seed + self.world_ticks)
        if verdict == "insufficient_data":
            self._clear_active_law()
            self.last_diagnosis = "insufficient_data"
            self.status = "abstained_insufficient_audit"
            return {"event": "insufficient_data", "alarm": True, "alarm_tick": alarm_tick, "diagnosis": verdict, "recovered": False, "ticks": self.world_ticks}

        self.fit_seen_pairs_by_path.clear()
        self.seen_pairs_by_path.clear()
        if verdict in ("in_old_algebra", "no_operators_recovered"):
            # Retain established algebra T_old FIRST (never discard T_old just because generators vanished!)
            self.last_diagnosis = "retained_old_algebra_gen_loss" if verdict == "no_operators_recovered" else "same_algebra_law_change"
            res = self.discover_and_certify_algebraic(
                world, tick_limit, seed=seed + 7777, skip_induction=True, explore_budget=0, install_sr=True
            )
            return {
                "event": "drift_alarm",
                "alarm": True,
                "alarm_tick": alarm_tick,
                "diagnosis": self.last_diagnosis,
                "recovered": bool(res["identified"]),
                "ticks": self.world_ticks,
            }

        # Genuine out-of-group operator observed -> clear refuted algebra and re-induce (unless frozen)
        self.last_diagnosis = "algebra_changed"
        if not self.freeze_algebra:
            self.algebra = CentralizerOperatorAlgebra(self.M)
            self.cal_loops = []
        res = self.discover_and_certify_algebraic(
            world, tick_limit, seed=seed + 9999, skip_induction=self.freeze_algebra, explore_budget=10, install_sr=True
        )
        return {
            "event": "drift_alarm",
            "alarm": True,
            "alarm_tick": alarm_tick,
            "diagnosis": "algebra_changed",
            "recovered": bool(res["identified"]),
            "ticks": self.world_ticks,
        }

    # ------------------------------------------------------------------
    # Binary-Parity Frontier Regime (M == 2, sharing same protocol & clocks!)
    # ------------------------------------------------------------------
    def _realized_traj(self, entry_o: int, word: tuple[int, ...]) -> tuple[int, ...] | None:
        cur = entry_o
        tr = [cur]
        for a in word:
            nxt = self.map.trans.get((cur, a))
            if nxt is None:
                return None
            cur = nxt
            tr.append(cur)
        return tuple(tr)

    def _binary_motifs(self) -> list[tuple[int, tuple[int, ...], tuple[int, ...], bool]]:
        """Generates ALL reachable closed loops of length 1 AND 2 (fixing frontier_audit 2-cycle!)."""
        motifs: list[tuple[int, tuple[int, ...], tuple[int, ...], bool]] = []
        seen: set[tuple[int, tuple[int, ...], tuple[int, ...]]] = set()
        for s, w in self.map.find_closed_loops(self.o_cur, max_len=2):
            offs = (0, len(w))
            k = (s, w, offs)
            if k not in seen:
                seen.add(k)
                motifs.append((s, w, offs, True))
        return motifs

    def _exec_binary_window(
        self,
        world: PublicWorldView,
        motif: tuple[int, tuple[int, ...], tuple[int, ...], bool],
        tick_limit: int,
    ) -> tuple[str, int]:
        e0, word, offs, cert = motif
        if self.map.shortest_path(self.o_cur, e0) is None:
            return "unreachable", 0
        if not self._navigate(world, e0, tick_limit):
            return "timeout", 0
        if 0 in offs and self.world_ticks <= self.last_scored_tick:
            a_s = self.map.safe_wait_action(e0)
            if a_s is None or self.world_ticks >= tick_limit:
                return "timeout", 0
            self._act(world, a_s)
            if self.o_cur != e0 and not self._navigate(world, e0, tick_limit):
                return "unreachable", 0
        oset = set(offs)
        par = 0
        if 0 in oset:
            if self.world_ticks <= self.last_scored_tick:
                raise RuntimeError("Overlapping binary read at offset 0")
            par ^= self.y_cur
            self.last_scored_tick = self.world_ticks
        for idx, a in enumerate(word, 1):
            if self.world_ticks >= tick_limit:
                return "timeout", 0
            self._act(world, a)
            if idx in oset:
                par ^= self.y_cur
                self.last_scored_tick = self.world_ticks
        if cert and self.o_cur != e0:
            return "dirty", 0
        return "ok", par

    def _test_binary_motif(
        self,
        world: PublicWorldView,
        motif: tuple[int, tuple[int, ...], tuple[int, ...], bool],
        tick_limit: int,
        base_quota: int = 80,
    ) -> str:
        self.inquiry_clock += 1
        k = self.inquiry_clock
        thresh = self.a0_harmonic * k * (k + 1)
        ep = DyadicMixtureEProcess(p0=0.50, n_grid=7)
        eff_q = max(base_quota, int(6.0 * math.log(max(thresh, 10.0))) + 35)
        for s_idx in range(1, eff_q + 1):
            if self.world_ticks >= tick_limit:
                return "timeout"
            st, par = self._exec_binary_window(world, motif, tick_limit)
            if st != "ok":
                return st
            v = ep.update(par)
            if v >= thresh:
                return "high"
            if s_idx >= 20 and v <= 0.35:
                return "inconclusive"
        return "inconclusive"

    def _calibrate_binary_sr(self, world: PublicWorldView, tick_limit: int) -> None:
        assert self.active_motif is not None
        if not self.use_fresh_lcb_sr:
            self.sr = FreshSplitLCBSR(p_drop=0.50, a_sr=self.sr_a, beta=self.sr_beta, c_cap=0.75)
            self.sr.c_mon = self.fixed_sr_c_mon
            self.sr.installed = True
            self.sr_installed = True
            return
        self.sr = FreshSplitLCBSR(p_drop=0.50, a_sr=self.sr_a, beta=self.sr_beta, c_cap=0.75, min_margin=0.015)
        outcomes: list[int] = []
        for _ in range(self.sr_cal_n):
            if self.world_ticks >= tick_limit:
                break
            st, par = self._exec_binary_window(world, self.active_motif, tick_limit)
            if st != "ok":
                break
            outcomes.append(par)
        self.sr_installed = self.sr.calibrate_from_fresh_outcomes(outcomes)

    def step_life_binary(self, world: PublicWorldView, tick_limit: int) -> dict[str, Any]:
        """Unified binary macro-step with length-2 cycles, FreshSplitLCBSR, and background frontier probing!"""
        self._poll_silent_frames(world)
        if not self.explored_init:
            self.explore_map(world, min(80, max(0, tick_limit - self.world_ticks)))
            self.explored_init = True

        if self.active_motif is not None:
            e0, word, offs, cert = self.active_motif
            traj_now = self._realized_traj(e0, word)
            if self.map.shortest_path(self.o_cur, e0) is None or traj_now != self.active_traj:
                self.active_motif = None
                self.active_traj = None
                self.sr = None
                self.sr_installed = False
                return {"event": "invalidated", "alarm": True}

            # Optional low-duty background frontier probe while active (fixing frontier_audit active blindness!)
            if self.bg_probe_every > 0:
                self.bg_counter += 1
                if self.bg_counter >= self.bg_probe_every:
                    self.bg_counter = 0
                    t_bg0 = self.world_ticks
                    motifs = self._binary_motifs()
                    other = [m for m in motifs if m != self.active_motif and m not in self.known_valid_motifs]
                    if other:
                        cand = other[self.frontier_cursor % len(other)]
                        self.frontier_cursor += 1
                        verd = self._test_binary_motif(world, cand, tick_limit, base_quota=60)
                        if verd == "high" and cand not in self.known_valid_motifs:
                            self.known_valid_motifs.append(cand)
                    self.bg_probe_ticks += self.world_ticks - t_bg0

            st, par = self._exec_binary_window(world, self.active_motif, tick_limit)
            if st != "ok":
                return {"event": st, "alarm": False}
            self.monitoring_clock += 1
            if self.sr is None or not self.sr.installed:
                return {"event": "monitored_uninstalled_sr", "alarm": False}
            if self.sr.update(par):
                # Alarm -> fresh harmonic re-audit
                verd = self._test_binary_motif(world, self.active_motif, tick_limit, base_quota=85)
                if verd == "high":
                    return {"event": "reaudit_kept", "alarm": True}
                self.active_motif = None
                self.active_traj = None
                self.sr = None
                self.sr_installed = False
                return {"event": "abstained", "alarm": True}
            return {"event": "monitored_ok", "alarm": False}

        # Frontier inquiry branch
        motifs = self._binary_motifs()
        if not motifs:
            self._wait_safe(world, 1, tick_limit)
            return {"event": "no_motifs", "alarm": False, "woke": False}
        cand = motifs[self.frontier_cursor % len(motifs)]
        self.frontier_cursor += 1
        verd = self._test_binary_motif(world, cand, tick_limit, base_quota=80)
        if verd == "high":
            self.active_motif = cand
            self.active_traj = self._realized_traj(cand[0], cand[1])
            if cand not in self.known_valid_motifs:
                self.known_valid_motifs.append(cand)
            self._calibrate_binary_sr(world, tick_limit)
            return {"event": "certified_high", "alarm": False, "woke": True, "motif": cand}
        return {"event": "frontier_probed", "alarm": False, "woke": False}

    def step_life(self, world: PublicWorldView, tick_limit: int, seed: int = 0) -> dict[str, Any]:
        """Single unified entry point routing to binary-parity (M==2) or centralizer-quotient (M>=3)."""
        if self.M == 2:
            return self.step_life_binary(world, tick_limit)
        return self.step_life_algebraic(world, tick_limit, seed=seed)


# ============================================================================
# 8. Module 1: Exact Fraction & Algebraic Verification (Theorems 49.1 - 49.3)
# ============================================================================

def _count_complete_mappings(G: FiniteGroup) -> int:
    M = G.order
    cnt = 0
    for f in itertools.permutations(range(M)):
        if len({G.mul(G.inv(d), f[d]) for d in range(M)}) == M:
            cnt += 1
    return cnt


def run_module_1() -> None:
    print("=" * 78)
    print("MODULE 1: EXACT FRACTION & ALGEBRAIC VERIFICATION OF THEOREMS 49.1 - 49.3")
    print("=" * 78)

    # --- 1A: Exact Full M^2-Cell 2-Read TV=0, Per-Epoch vs Per-Read Coset, Converse & Counts ---
    print("\n[1A] Theorem 49.1(a): Full M^2-Cell 2-Read TV=0, Coset Epoch Boundary, Converse & Counts")
    eta_f = Fraction(1, 20)
    lam_f = Fraction(1, 25)
    for label, gname, f_map, H_c, sh_c in [
        ("Z9_lin", "Z9", Z9_LIN, (0,), 0),
        ("Z9_nonlin (Gift III)", "Z9", Z9_NONLIN_F1, (0,), 0),
        ("D4_f1 (Gift II)", "D4", D4_F1, (0,), 0),
        ("Z3xZ3_coset (per-epoch)", "Z3xZ3", Z3X3_LIN, (0, 3, 6), 1),
    ]:
        w, _ = make_group_world(gname, f_map, seed=4901, theta=1, eta=0.05, lam_r=0.04, coset_subgroup=H_c, coset_shift=sh_c)
        max_tv = Fraction(0)
        for x1 in range(4):
            for x2 in range(4):
                for db in (0, 1):
                    tv = w.oracle_exact_2read_joint_tv(x1, x2, db, eta_f, lam_f)
                    if tv > max_tv:
                        max_tv = tv
        assert max_tv == 0, f"Nonzero 2-read TV on {label}: {max_tv}"
        print(f"  {label:<25s}: FULL {w.alphabet_size()**2}-cell 2-read TV = 0 across ALL 16 pairs x delta in {{0,1}}")

    # Counterexample 1: Per-read coset draw breaks repeated-state (2,2) 2-read TV=0! (gpt-6.2-sol Catch #1)
    w_pr, _ = make_group_world("Z3xZ3", Z3X3_LIN, seed=4902, theta=1, eta=0.05, lam_r=0.04, coset_subgroup=(0, 3, 6), coset_shift=1, per_read_coset=True)
    tv_pr_22 = w_pr.oracle_exact_2read_joint_tv(2, 2, 0, Fraction(0), Fraction(0))
    tv_pr_02 = w_pr.oracle_exact_2read_joint_tv(0, 2, 0, Fraction(0), Fraction(0))
    assert tv_pr_22 == Fraction(2, 3) and tv_pr_02 == 0
    print(f"  Per-read coset counterexample (eta=lam=0): TV(0,2)={tv_pr_02}, repeated-state TV(2,2)={tv_pr_22} (> 0!)")

    # Counterexample 2: Converse scope (non-bijective f leaks at non-maximal eta, masked at maximal eta=(M-1)/M!)
    f_bad = (0, 0, 1, 2, 3, 4, 5, 6, 7)  # non-bijective!
    w_bad, _ = make_group_world("Z9", f_bad, seed=4903, theta=1, eta=0.05, lam_r=0.04)
    tv_bad_nonmax = w_bad.oracle_exact_2read_joint_tv(0, 2, 0, eta_f, lam_f)
    tv_bad_max = w_bad.oracle_exact_2read_joint_tv(0, 2, 0, Fraction(8, 9), lam_f)
    assert tv_bad_nonmax > 0 and tv_bad_max == 0
    print(f"  Converse boundary (non-bijective f on Z9): TV(0,2) at eta=1/20 = {float(tv_bad_nonmax):.6f} (>0), at max eta=8/9 = {tv_bad_max}")

    # Exact complete-mapping counts (Gift II) & complete-mapping automorphism counts!
    cm_counts = {name: _count_complete_mappings(GROUPS[name]) for name in ("Z6", "S3", "Z8", "D4", "Z9", "Z3xZ3")}
    assert cm_counts == {"Z6": 0, "S3": 0, "Z8": 0, "D4": 384, "Z9": 2025, "Z3xZ3": 2241}
    print(f"  Exact complete mappings: {cm_counts}")

    aut_counts = {}
    for gname, gens_lat in [("Z9", [1]), ("Z3xZ3", [3, 1]), ("D4", [2, 1])]:
        G = GROUPS[gname]
        alg = CentralizerOperatorAlgebra(G.order)
        perms = [tuple(G.mul(g, x) for x in range(G.order)) for g in gens_lat]
        assert alg.induce_from_permutations(perms)
        aut_counts[gname] = len(alg.fpf_auts)
    assert aut_counts == {"Z9": 3, "Z3xZ3": 27, "D4": 0}
    print(f"  Complete-mapping automorphisms Aut_fpf(T_R): {aut_counts} (D4 provably 0: central involution r^2 fixed!)")

    # --- 1B: Centralizer-Quotient Non-Abelian Separation & Exact Diagonal Rigidity Certificates ---
    print("\n[1B] Theorems 49.1(b) & 49.2: D4 Centralizer Separation, Visit-Order Invariance, & Rigidity")
    G_d4 = GROUPS["D4"]
    left_cond = {d: collections.Counter() for d in range(8)}
    right_cond = {d: collections.Counter() for d in range(8)}
    for x in range(8):
        for y in range(8):
            z = G_d4.mul(x, D4_F1[G_d4.mul(G_d4.inv(x), y)])
            left_cond[G_d4.mul(y, G_d4.inv(x))][G_d4.mul(z, G_d4.inv(x))] += 1
            right_cond[G_d4.mul(G_d4.inv(x), y)][G_d4.mul(G_d4.inv(x), z)] += 1
    l_ceil = sum(c.most_common(1)[0][1] for c in left_cond.values())
    r_ceil = sum(c.most_common(1)[0][1] for c in right_cond.values())
    assert l_ceil == 32 and r_ceil == 64
    print(f"  D4_f1 exact Bayes ceiling: LeftDisp(T_L) = {l_ceil}/64 ({l_ceil/64*100:.1f}%) vs CentralizerDisp(T_R) = {r_ceil}/64 ({r_ceil/64*100:.1f}%)")

    # Verify all 6 visit orders of (0,1,2) preserve left-equivariant complete mapping for Z9_nonlin & D4_f1
    for nm, gn, fm in [("Z9_nonlin", "Z9", Z9_NONLIN_F1), ("D4_f1", "D4", D4_F1)]:
        G = GROUPS[gn]
        M = G.order
        S = [(x, y, G.mul(x, fm[G.mul(G.inv(x), y)])) for x in range(M) for y in range(M)]
        for perm_ord in itertools.permutations((0, 1, 2)):
            gm: dict[int, int] = {}
            for t in S:
                a, b, c = t[perm_ord[0]], t[perm_ord[1]], t[perm_ord[2]]
                di, do = G.mul(G.inv(a), b), G.mul(G.inv(a), c)
                assert di not in gm or gm[di] == do
                gm[di] = do
            assert len(gm) == M and len(set(gm.values())) == M
    print("  Visit-order invariance: ALL 6 orderings of (0,1,2) exact left-equivariant complete mappings (Z9_nonlin & D4_f1)")

    # Exact diagonal automorphism rigidity certificates!
    aut_z9_non = exact_diagonal_automorphisms(make_equivariant_latin_table(GROUPS["Z9"], Z9_NONLIN_F1))
    aut_d4 = exact_diagonal_automorphisms(make_equivariant_latin_table(GROUPS["D4"], D4_F1))
    aut_z9_lin = exact_diagonal_automorphisms(make_equivariant_latin_table(GROUPS["Z9"], Z9_LIN))
    aut_symfree = exact_diagonal_automorphisms(make_symfree_latin9())
    non_trans_9cyc = tuple((4 * x + 1) % 9 for x in range(9))
    assert len(aut_z9_non) == 9 and len(aut_d4) == 8 and len(aut_z9_lin) == 54 and len(aut_symfree) == 1
    assert non_trans_9cyc in aut_z9_lin and perm_order(non_trans_9cyc) == 9
    # Disjointness & non-remappability of transfer pairs (proving S2 is NOT a global output permutation of S1!)
    tab_z9_1 = make_equivariant_latin_table(GROUPS["Z9"], Z9_NONLIN_F1)
    tab_z9_2 = make_equivariant_latin_table(GROUPS["Z9"], Z9_NONLIN_F2)
    tab_d4_1 = make_equivariant_latin_table(GROUPS["D4"], D4_F1)
    tab_d4_2 = make_equivariant_latin_table(GROUPS["D4"], D4_F2)
    ov_z9 = sum(tab_z9_1[x][y] == tab_z9_2[x][y] for x in range(9) for y in range(9))
    ov_d4 = sum(tab_d4_1[x][y] == tab_d4_2[x][y] for x in range(8) for y in range(8))
    max_rm_z9 = sum(max(collections.Counter(tab_z9_2[x][y] for x in range(9) for y in range(9) if tab_z9_1[x][y] == z).values()) for z in range(9))
    max_rm_d4 = sum(max(collections.Counter(tab_d4_2[x][y] for x in range(8) for y in range(8) if tab_d4_1[x][y] == z).values()) for z in range(8))
    assert ov_z9 == 0 and ov_d4 == 0 and max_rm_z9 < 81 and max_rm_d4 == 24
    assert len(exact_diagonal_automorphisms(tab_d4_2)) == 8
    print(f"  Exact |Aut_diag|: Z9_nonlin={len(aut_z9_non)} (rigid!), D4_f1={len(aut_d4)} (rigid!), Z9_lin={len(aut_z9_lin)} (includes non-trans 9-cycle 4x+1!), SymFree_Latin9={len(aut_symfree)}")
    print(f"  Disjoint non-remapped transfer pairs: Z9 overlap={ov_z9}/81 (max global remap {max_rm_z9}/81) | D4 overlap={ov_d4}/64 (max global remap {max_rm_d4}/64)")

    # --- 1C: Channel-Adjusted Pre-Tuple Bound, Adaptive-Selection Counterexample, & Repaired L2-Diag ---
    print("\n[1C] Theorem 49.3: Channel-Adjusted Trial Bound Monotonicity, Post-Input Trap, & Repaired L2-Diag")
    for M, K in [(9, 9), (9, 3), (8, 8), (8, 2)]:
        g = 40
        eta_lo = Fraction(1, 20)
        lam_lo = Fraction(2, 25)
        def exact_bound(eta_v: Fraction, lam_v: Fraction) -> Fraction:
            a = Fraction(1) - eta_v
            b = eta_v / Fraction(M - 1)
            r = b + (a - b) / Fraction(K)
            s = (Fraction(1) - lam_v) ** g
            return r + s * (a - r)
        b_assumed = exact_bound(eta_lo, lam_lo)
        for et in (eta_lo, Fraction(1, 5), Fraction(2, 5), Fraction(M - 1, M)):
            for lt in (lam_lo, Fraction(1, 5), Fraction(1, 2)):
                assert exact_bound(et, lt) <= b_assumed
    # Post-input adaptive selection trap (gpt-6.2-sol §4)
    s_prior = Fraction(1, 20)
    s_post = s_prior / (s_prior + (Fraction(1) - s_prior) / Fraction(81))
    assert s_post == Fraction(81, 100) and s_post > s_prior
    print(f"  Channel-adjusted bound r_eta(K)+s*(a_eta-r_eta(K)) exact monotonicity (M=8,9; K=M,p_min): PASSED")
    print(f"  Invalid post-input selection counterexample: prior s=1/20=0.050 -> post-match s'={s_post}={float(s_post):.4f} (violates bound!)")

    # Repaired monotone L2-Diag bound against Hallway math_audit.py high-noise stress (eta=0.40 & 8/9!)
    fp_rep = {}
    for eta_true in (0.05, 0.40, 8.0 / 9.0):
        fp = 0
        for sd in range(4800, 4820):
            w, meta = make_group_world("Z9", Z9_LIN, seed=sd, theta=0, eta=eta_true, lam_r=0.08)
            pub = PublicWorldView(w)
            ag = UnifiedLifetimeObserver(pub.num_actions(), 9, lam_lb=0.08, eta_assumed=0.05)
            ag.sync_obs(pub)
            ag.explore_map(pub, 60)
            gap = choose_spaced_gap(0.08, target_surv=0.05)
            p0_rep = repaired_monotone_l2_diag_bound(gap, 0.08, 9)
            ep = DyadicMixtureEProcess(p0=p0_rep, n_grid=7)
            e0, wa = meta["path1"]
            while ag.world_ticks < 6500:
                ok, tup = ag._sample_3read_once(pub, e0, wa, gap, 6500)
                if not ok:
                    break
                if ep.update(1 if len(set(tup)) == 2 else 0) >= 100.0:
                    fp += 1
                    break
        fp_rep[round(eta_true, 3)] = fp
    assert all(v == 0 for v in fp_rep.values())
    print(f"  Repaired monotone L2-Diag (alpha=0, assumed_eta=0.05) FP on math_audit stress: {fp_rep} (all 0/20 vs Study 48 11/20 & 20/20!)")

    # --- 1D: Hallway Gift I Contrast (S3 commutator & Z8 non-bijective midpoint vs bijective B_k) ---
    print("\n[1D] Hallway Gift I Contrast: Non-Bijective Operations vs Bijective Target-Hit Indicator B_k")
    G_s3 = GROUPS["S3"]
    comm_cnt = collections.Counter(
        G_s3.mul(G_s3.mul(a, b), G_s3.mul(G_s3.inv(a), G_s3.inv(b)))
        for a in range(6) for b in range(6)
    )
    assert sorted(comm_cnt.values()) == [9, 9, 18]
    M8 = 8
    e8 = Fraction(1, 20)
    pr8 = lambda x: (Fraction(1) - e8 if x == 0 else e8 / Fraction(M8 - 1))
    z8_exact = sum(pr8(x) * pr8(y) * pr8(z) for x, y, z in itertools.product(range(M8), repeat=3) if (2 * y - x - z) % M8 == 0)
    rho8 = Fraction(1) - Fraction(8, 7) * e8
    z8_nom = Fraction(1, 8) + Fraction(7, 8) * (rho8 ** 3)
    assert z8_exact == Fraction(74153, 85750) and z8_nom == Fraction(21031, 24500) and z8_exact > z8_nom
    print(f"  Gift I confirmed: S3 commutator atoms {sorted(comm_cnt.values())}/36 (1/4 > 1/6); Z8 2y-x-z exact {z8_exact} > nominal {z8_nom}")
    print("  Bijective B_k = 1{y2 == Psi(y0,y1)} tests y2 directly (coeff 1) -> zero non-bijective noise inflation!")
    print("\n[MODULE 1 SUMMARY] All exact Fraction & algebraic assertions PASSED (0 discrepancies).")


# ============================================================================
# 9. Module 2: Centralizer-Quotient Grammar Beyond Linear Menus & Multi-Hub
# ============================================================================

def _run_raw_lookup_2tier(
    world: PublicWorldView,
    tick_limit: int,
    lam_lb: float,
    eta_assumed: float,
    a0: float,
    m_alpha: int,
    screen_n: int = 16,
    fit_n: int = 110,
    cert_quota: int = 110,
) -> dict[str, Any]:
    """
    Credible algebra-blind RawLookup-2Tier baseline using the EXACT SAME Phase A1 -> Phase A2 ->
    Phase B frozen-predictor harmonic Tier-2 certification protocol as CentralizerQuotient-2Tier:
      - Phase A1: pre-screens all 3-state paths with `screen_n` tuples using raw (y0,y1)->y2
        pair-collision excess LLR against 1/M (NOT the anti-informative diagonal test!).
      - Phase A2: collects `fit_n` tuples on the top-ranked path(s) to populate raw lookup table
        (y0, y1) -> mode(y2), tracking `fit_seen` strictly inside Phase A.
      - Phase B: freezes the raw lookup table and certifies on strictly fresh tuples under the
        exact same p0_t1, p0_t2 (K=p_min(M)), and harmonic A_k = A_0*k*(k+1) e-process.
    """
    ag = UnifiedLifetimeObserver(world.num_actions(), m_alpha, lam_lb=lam_lb, eta_assumed=eta_assumed, a0_harmonic=a0)
    ag.sync_obs(world)
    ag.explore_map(world, min(60, tick_limit))
    gap = choose_spaced_gap(lam_lb, target_surv=0.05, max_gap=75)
    p0_t1 = channel_adjusted_trial_bound(gap, lam_lb, m_alpha, eta_assumed, m_alpha)
    p0_t2 = channel_adjusted_trial_bound(gap, lam_lb, m_alpha, eta_assumed, smallest_prime_divisor(m_alpha))
    paths = ag._enumerate_3state_paths()

    # Phase A1: pre-screen all candidate paths by raw pair-collision excess LLR
    screened: list[tuple[float, tuple[int, tuple[int, int]], list[tuple[int, int, int]]]] = []
    for pkey in paths:
        if ag.world_ticks >= tick_limit:
            break
        e0, wa = pkey
        scr: list[tuple[int, int, int]] = []
        by_pair: dict[tuple[int, int], collections.Counter] = collections.defaultdict(collections.Counter)
        for _ in range(screen_n):
            ok, tup = ag._sample_3read_once(world, e0, wa, gap, tick_limit)
            if not ok:
                break
            scr.append(tup)
            by_pair[(tup[0], tup[1])][tup[2]] += 1
        if len(scr) < 8:
            continue
        tot_p = sum(sum(c.values()) * (sum(c.values()) - 1) // 2 for c in by_pair.values())
        ag_p = sum(v * (v - 1) // 2 for c in by_pair.values() for v in c.values())
        sc = ag._binom_excess_llr(ag_p, tot_p, 1.0 / m_alpha)
        screened.append((sc, pkey, scr))
    screened.sort(key=lambda item: item[0], reverse=True)

    # Phase A2 + Phase B on top-ranked candidate path(s)
    best_fallback = None
    for rank_idx, (sc, pkey, scr) in enumerate(screened):
        if ag.world_ticks >= tick_limit:
            break
        if rank_idx > 0 and sc < 1.2:
            continue
        e0, wa = pkey
        lk: dict[tuple[int, int], collections.Counter] = collections.defaultdict(collections.Counter)
        fit_seen: set[tuple[int, int]] = set()
        for y0, y1, y2 in scr:
            lk[(y0, y1)][y2] += 1
            fit_seen.add((y0, y1))
        for _ in range(max(0, fit_n - len(scr))):
            if ag.world_ticks >= tick_limit:
                break
            ok, tup = ag._sample_3read_once(world, e0, wa, gap, tick_limit)
            if not ok:
                break
            lk[(tup[0], tup[1])][tup[2]] += 1
            fit_seen.add((tup[0], tup[1]))
        frozen = {k: c.most_common(1)[0][0] for k, c in lk.items()}
        if best_fallback is None:
            best_fallback = (pkey, frozen, set(fit_seen))

        # Phase B: strictly fresh harmonic Tier-1 & Tier-2 certification!
        ag.inquiry_clock += 1
        k = ag.inquiry_clock
        thresh = a0 * k * (k + 1)
        e_t1 = DyadicMixtureEProcess(p0=p0_t1, n_grid=7)
        e_t2 = DyadicMixtureEProcess(p0=p0_t2, n_grid=7)
        eff_q = max(cert_quota, int(6.5 * math.log(max(thresh, 10.0))) + 45)
        got_t1 = got_t2 = False
        for s_idx in range(1, eff_q + 1):
            if ag.world_ticks >= tick_limit:
                break
            ok, tup = ag._sample_3read_once(world, e0, wa, gap, tick_limit)
            if not ok:
                break
            pred = frozen.get((tup[0], tup[1]))
            hit = 1 if (pred == tup[2]) else 0
            v1 = e_t1.update(hit)
            v2 = e_t2.update(hit)
            if v1 >= thresh:
                got_t1 = True
            if v2 >= thresh:
                got_t2 = True
            if got_t1 and got_t2:
                return {
                    "tier1": True,
                    "tier2": True,
                    "path": pkey,
                    "frozen": frozen,
                    "fit_seen": fit_seen,
                    "ticks": ag.world_ticks,
                    "bytes": deep_bytes((ag, frozen)),
                }
            if s_idx >= 36 and v1 <= 0.15:
                break

    if best_fallback is None:
        return {"tier1": False, "tier2": False, "path": None, "frozen": {}, "fit_seen": set(), "ticks": ag.world_ticks, "bytes": deep_bytes(ag)}
    pkey, frozen, fit_seen = best_fallback
    return {
        "tier1": False,
        "tier2": False,
        "path": pkey,
        "frozen": frozen,
        "fit_seen": fit_seen,
        "ticks": ag.world_ticks,
        "bytes": deep_bytes((ag, frozen)),
    }


def run_module_2() -> None:
    print("\n" + "=" * 78)
    print("MODULE 2: CENTRALIZER-QUOTIENT GRAMMAR BEYOND LINEAR MENUS & MULTI-HUB INDUCTION")
    print("=" * 78)

    n_seeds = 30
    T_life = 11500
    lam_r = 0.08
    eta = 0.05
    a0 = 50.0
    print(f"\n[2A] 4-World Suite (N={n_seeds}, lam_r={lam_r}, eta={eta}, T_life={T_life}, A0={a0}; independent agent seeds, Fit-seen stratification)")

    # Worlds 1-3: deterministic complete mappings (Z9_lin, Gift III Z9_nonlin, Gift II non-abelian D4)
    for wlabel, gname, f_map in [
        ("Z9_lin (Affine Midpoint, M=9)", "Z9", Z9_LIN),
        ("Z9_nonlin (Gift III Nonlinear, M=9)", "Z9", Z9_NONLIN_F1),
        ("D4_f1 (Gift II Non-Abelian, M=8)", "D4", D4_F1),
    ]:
        M = GROUPS[gname].order
        print(f"  -- {wlabel} --")
        for mname in ("Study48-LinearMenu(Abl)", "LeftDisp-Quotient(T_L)", "RawLookup-2Tier(Chance)", "CentralizerQuotient-2Tier"):
            det_t2 = exact_cnt = tier_a_cnt = tier_b_cnt = 0
            all_l: list[float] = []
            uso_l: list[float] = []
            ticks_l: list[int] = []
            mem_l: list[int] = []

            for sd in range(4900, 4900 + n_seeds):
                sd_ag = sd + 100000
                w, _ = make_group_world(gname, f_map, seed=sd, theta=1, eta=eta, lam_r=lam_r)
                pub = PublicWorldView(w)
                if mname == "RawLookup-2Tier(Chance)":
                    res = _run_raw_lookup_2tier(pub, T_life, lam_r, eta, a0, M)
                    frz = res["frozen"]
                    pred = lambda y0, y1, _f=frz: _f.get((y0, y1))
                    ev = eval_stratified_m2(w, pred, res["path"], res["fit_seen"], chance_fallback=True)
                    det_t2 += bool(res["tier2"])
                    exact_cnt += bool(ev["exact"])
                    all_l.append(ev["all_acc"])
                    if ev["unseen_seen_orbit_acc"] is not None:
                        uso_l.append(ev["unseen_seen_orbit_acc"])
                    ticks_l.append(res["ticks"])
                    mem_l.append(res["bytes"])
                else:
                    ag = UnifiedLifetimeObserver(
                        pub.num_actions(),
                        M,
                        lam_lb=lam_r,
                        eta_assumed=eta,
                        a0_harmonic=a0,
                        use_left_disp_ablation=(mname == "LeftDisp-Quotient(T_L)"),
                        linear_menu_only=(mname == "Study48-LinearMenu(Abl)"),
                    )
                    res = ag.discover_and_certify_algebraic(pub, T_life, seed=sd_ag, require_tier2=True)
                    det_t2 += bool(res["tier2"])
                    if res["tier2"]:
                        if res.get("tier_used") == "TierA":
                            tier_a_cnt += 1
                        elif res.get("tier_used") == "TierB":
                            tier_b_cnt += 1
                        fit_seen_p = ag.fit_seen_pairs_by_path.get(ag.active_path, set()) if ag.active_path else set()
                        ev = eval_stratified_m2(w, ag.predict_third, ag.active_path, fit_seen_p, chance_fallback=False)
                        exact_cnt += bool(ev["exact"])
                        all_l.append(ev["all_acc"])
                        if ev["unseen_seen_orbit_acc"] is not None:
                            uso_l.append(ev["unseen_seen_orbit_acc"])
                    else:
                        all_l.append(0.0)
                    ticks_l.append(ag.world_ticks)
                    mem_l.append(deep_bytes(ag))

            lo, hi = clopper_pearson_95(exact_cnt, n_seeds)
            uso_s = f"{statistics.mean(uso_l)*100:5.1f}%" if uso_l else "  N/A"
            tb_s = f"A:{tier_a_cnt:2d}/B:{tier_b_cnt:2d}" if mname == "CentralizerQuotient-2Tier" else "  ---  "
            print(
                f"    {mname:<26s} | DetT2:{det_t2:2d}/30 | ExactM2:{exact_cnt:2d}/30 [{lo*100:4.1f}%,{hi*100:5.1f}%] "
                f"| AllM2:{statistics.mean(all_l)*100:5.1f}% | UnseenPair(Fit):{uso_s} | {tb_s} | Ticks:{statistics.mean(ticks_l):6.1f} | RetObjB:{statistics.mean(mem_l):6.0f}"
            )

    # World 4: Hallway §2.2 Z3^2 Shifted Size-3 Stochastic Coset (per-epoch physical world!)
    print("  -- Z3xZ3 Shifted Size-3 Stochastic Coset (Hallway 049 §2.2, per-epoch, M=9) --")
    # Same-stream paired comparison on CentralizerQuotient-2Tier (Tier 1 K=9 vs Tier 2 K=p_min=3 on SAME frozen predictor & Phase-B stream!)
    s48_false_single = 0
    cq_t1 = cq_t2 = 0
    for sd in range(4900, 4900 + n_seeds):
        sd_ag = sd + 100000
        w_c1, _ = make_group_world("Z3xZ3", Z3X3_LIN, seed=sd, theta=1, eta=0.0, lam_r=0.08, coset_subgroup=(0, 3, 6), coset_shift=1)
        pub1 = PublicWorldView(w_c1)
        ag_s48 = UnifiedLifetimeObserver(pub1.num_actions(), 9, lam_lb=0.08, eta_assumed=0.0, a0_harmonic=a0, linear_menu_only=True)
        r_s48 = ag_s48.discover_and_certify_algebraic(pub1, T_life, seed=sd_ag, require_tier2=False)
        s48_false_single += bool(r_s48["tier1"])

        w_c2, _ = make_group_world("Z3xZ3", Z3X3_LIN, seed=sd, theta=1, eta=0.0, lam_r=0.08, coset_subgroup=(0, 3, 6), coset_shift=1)
        pub2 = PublicWorldView(w_c2)
        ag_cq = UnifiedLifetimeObserver(pub2.num_actions(), 9, lam_lb=0.08, eta_assumed=0.0, a0_harmonic=a0)
        r_cq = ag_cq.discover_and_certify_algebraic(pub2, T_life, seed=sd_ag, require_tier2=True)
        cq_t1 += bool(r_cq["tier1"])
        cq_t2 += bool(r_cq["tier2"])
    print(f"    LinearMenu (no exp=3 guard) | Over-certified as single completion (Tier1 only): {s48_false_single:2d}/30")
    print(f"    CentralizerQuotient-2Tier   | Same-stream Tier1 (K=9): {cq_t1:2d}/30 | Tier2 (K=p_min=3): {cq_t2:2d}/30")

    # Static Null FWER check (theta=0) on Z9 and D4!
    print("  -- Static Null Check (theta=0, N=30 each, Z9 & D4; note 0/30 95% upper CI = 11.6%) --")
    for gname, f_map in [("Z9", Z9_NONLIN_F1), ("D4", D4_F1)]:
        M = GROUPS[gname].order
        fp_t1 = fp_t2 = 0
        for sd in range(5100, 5100 + n_seeds):
            w0, _ = make_group_world(gname, f_map, seed=sd, theta=0, eta=eta, lam_r=lam_r)
            pub0 = PublicWorldView(w0)
            ag0 = UnifiedLifetimeObserver(pub0.num_actions(), M, lam_lb=lam_r, eta_assumed=eta, a0_harmonic=a0)
            r0 = ag0.discover_and_certify_algebraic(pub0, T_life, seed=sd + 100000, require_tier2=True)
            fp_t1 += bool(r0["tier1"])
            fp_t2 += bool(r0["tier2"])
        lo1, hi1 = clopper_pearson_95(fp_t1, n_seeds)
        print(f"    {gname:<6s} theta=0 Null        | Tier1 FP:{fp_t1:2d}/30 [{lo1*100:4.1f}%,{hi1*100:5.1f}%] | Tier2 FP:{fp_t2:2d}/30")

    # --- 2B: Distributed Multi-Hub Induction vs SingleState-Len1 (BOTH strictly max_loop_len=1, unconfounded!) ---
    print("\n[2B] Distributed Multi-Hub Induction vs SingleState-Len1 (BOTH max_loop_len=1; g1 at s0, g2 at s1, lam=0.04, T=22000)")
    for gname, f_map in [("Z3xZ3", Z3X3_LIN), ("D4", D4_F1)]:
        M = GROUPS[gname].order
        sh_ind = sh_ex = 0
        dh_ind = dh_t2 = dh_ex = 0
        t_list: list[int] = []
        for sd in range(5200, 5220):
            # SingleState-Len1 (Study 48 single-hub length-1 restriction): restricts loops to initial state & len 1
            w_sh, _ = make_group_world(gname, f_map, seed=sd, theta=1, eta=0.05, lam_r=0.04, distributed_hubs=True)
            pub_sh = PublicWorldView(w_sh)
            ag_sh = UnifiedLifetimeObserver(pub_sh.num_actions(), M, lam_lb=0.04, eta_assumed=0.05, a0_harmonic=a0)
            ag_sh.sync_obs(pub_sh)
            ag_sh.explore_map(pub_sh, 150)
            s_init = ag_sh.o_cur
            orig_find = ag_sh.map.find_closed_loops
            ag_sh.map.find_closed_loops = lambda _start, max_len=1, _s=s_init, _orig=orig_find: [
                lp for lp in _orig(_start, max_len=1) if lp[0] == _s
            ]
            res_sh = ag_sh.discover_and_certify_algebraic(pub_sh, 22000, seed=sd + 100000, explore_budget=0, cal_pairs_per_loop=130, max_loop_len=1)
            if ag_sh.algebra.is_regular and ag_sh.algebra.left_set == w_sh.oracle_true_left_group_perms():
                sh_ind += 1
            if res_sh["tier2"]:
                ev_s = eval_stratified_m2(w_sh, ag_sh.predict_third, ag_sh.active_path, ag_sh.fit_seen_pairs_by_path.get(ag_sh.active_path, set()))
                sh_ex += bool(ev_s["exact"])

            # Distributed-Len1-Only (strictly max_loop_len=1 across all reachable states — de-confounded!)
            w_d, _ = make_group_world(gname, f_map, seed=sd, theta=1, eta=0.05, lam_r=0.04, distributed_hubs=True)
            pub_d = PublicWorldView(w_d)
            ag_d = UnifiedLifetimeObserver(pub_d.num_actions(), M, lam_lb=0.04, eta_assumed=0.05, a0_harmonic=a0)
            res_d = ag_d.discover_and_certify_algebraic(pub_d, 22000, seed=sd + 100000, explore_budget=150, cal_pairs_per_loop=130, max_loop_len=1)
            if ag_d.algebra.is_regular and ag_d.algebra.left_set == w_d.oracle_true_left_group_perms():
                dh_ind += 1
            if res_d["tier2"]:
                dh_t2 += 1
                fit_p = ag_d.fit_seen_pairs_by_path.get(ag_d.active_path, set()) if ag_d.active_path else set()
                ev = eval_stratified_m2(w_d, ag_d.predict_third, ag_d.active_path, fit_p)
                dh_ex += bool(ev["exact"])
            t_list.append(ag_d.world_ticks)
        print(f"    SingleState-Len1   {gname:<6s} | ExactRegularGroup:{sh_ind:2d}/20 | ExactM2:{sh_ex:2d}/20")
        print(f"    Distributed-Len1   {gname:<6s} | ExactRegularGroup:{dh_ind:2d}/20 | DetT2:{dh_t2:2d}/20 | ExactM2:{dh_ex:2d}/20 | MeanTicks:{statistics.mean(t_list):7.1f}")


# ============================================================================
# 10. Module 3: Supplied-Path Relation -> Symmetry Operator -> Disjoint S2 Transfer
# ============================================================================

def run_module_3() -> None:
    print("\n" + "=" * 78)
    print("MODULE 3: SUPPLIED-PATH RELATION -> SYMMETRY OPERATOR -> DISJOINT S2 TRANSFER")
    print("=" * 78)

    # Supplied-path paired transfer benchmark (deltas == 0 everywhere; 0/81 & 0/64 overlap; non-remapped S1/S2!):
    for label, gname, f1, f2, n_s1, n_s2 in [
        ("Z9_nonlin (f1 -> disjoint non-remapped f2, 0/81 overlap, deltas=0)", "Z9", Z9_NONLIN_F1, Z9_NONLIN_F2, 420, 65),
        ("D4 non-abelian (f1 -> disjoint non-remapped f2, 0/64 overlap, deltas=0)", "D4", D4_F1, D4_F2, 440, 68),
    ]:
        G = GROUPS[gname]
        M = G.order
        n_seeds = 20
        gap = choose_spaced_gap(0.08, target_surv=0.05)
        print(f"\n[3A Supplied-Path] {label} (N={n_seeds}, n_S1={n_s1}, n_S2={n_s2} matched tuples!)")

        s1_sym_exact = 0
        s1_raw_unseen_hits = 0
        s1_retro_unseen_hits = 0
        s1_unseen_tot = 0
        s1_unseen_seeds = 0
        cold_fired = 0

        # Collect per-method stats on the EXACT SAME S2 observation stream!
        m_names = (
            "RawLookup(Abstain)",
            "RawLookup(Chance)",
            "ColdStart-SymOnS2",
            "DirectS1-OutputRemap",
            "Transfer-S1-Symmetry",
            "WrongGroup-Control",
            "Oracle-TrueGroup",
        )
        stats: dict[str, dict[str, list[float]]] = {
            m: {"exact": [], "all": [], "seen": [], "uso": [], "uo": []} for m in m_names
        }

        for sd in range(5300, 5300 + n_seeds):
            w, meta = make_group_world(
                gname, f1, seed=sd, theta=1, eta=0.05, lam_r=0.08, two_path_f2=f2, zero_deltas=True
            )
            pub = PublicWorldView(w)
            ag = UnifiedLifetimeObserver(pub.num_actions(), M, lam_lb=0.08, eta_assumed=0.05)
            ag.sync_obs(pub)
            ag.explore_map(pub, 120)
            p1, p2 = meta["path1"], meta["path2"]
            true_L = w.oracle_true_left_group_perms()

            # --- Phase 1: Observe n_s1 spaced tuples on supplied Path 1 (S1, zero fiber increments!) ---
            s1_counts = [[collections.Counter() for _ in range(M)] for _ in range(M)]
            s1_tuples: list[tuple[int, int, int]] = []
            s1_seen: set[tuple[int, int]] = set()
            for _ in range(n_s1):
                ok, tup = ag._sample_3read_once(pub, p1[0], p1[1], gap, ag.world_ticks + 5000)
                assert ok
                s1_counts[tup[0]][tup[1]][tup[2]] += 1
                s1_tuples.append(tup)
                s1_seen.add((tup[0], tup[1]))

            # Extract symmetry group T_L from partial noisy S1 alone!
            verd, grp_s1, _ = extract_symmetry_group_from_counts(s1_counts, M)
            s1_alg = CentralizerOperatorAlgebra(M)
            got_sym = (verd == "unique_regular_symmetry" and s1_alg.induce_from_permutations(list(grp_s1)))
            if got_sym and s1_alg.left_set == true_L:
                s1_sym_exact += 1

            # Evaluate S1 retroactive unseen-pair completion with exact unseen-pair denominators!
            pred_s1_raw = lambda a, b, _c=s1_counts: (_c[a][b].most_common(1)[0][0] if _c[a][b] else None)
            ev_s1_raw = eval_stratified_m2(w, pred_s1_raw, p1, s1_seen, true_L, chance_fallback=False)
            n_u = ev_s1_raw["n_unseen_seen_orbit"]
            if n_u > 0:
                s1_unseen_seeds += 1
                s1_unseen_tot += n_u
                s1_raw_unseen_hits += int(round((ev_s1_raw["unseen_seen_orbit_acc"] or 0.0) * n_u))
            pred_s1_for_remap = pred_s1_raw
            if got_sym:
                psi_s1: dict[int, int] = {}
                by_o = collections.defaultdict(collections.Counter)
                for y0, y1, y2 in s1_tuples:
                    by_o[s1_alg.right_disp(y0, y1)][s1_alg.right_disp(y0, y2)] += 1
                for d, c in by_o.items():
                    psi_s1[d] = c.most_common(1)[0][0]
                pred_s1_ret = lambda a, b, _al=s1_alg, _ps=psi_s1: _al.tier_b_predict(_ps, a, b)
                pred_s1_for_remap = pred_s1_ret
                if n_u > 0:
                    ev_s1_ret = eval_stratified_m2(w, pred_s1_ret, p1, s1_seen, true_L, chance_fallback=False)
                    s1_retro_unseen_hits += int(round((ev_s1_ret["unseen_seen_orbit_acc"] or 0.0) * n_u))

            # --- Phase 2: Collect ONE shared stream of n_s2 spaced tuples on supplied Path 2 (S2!) ---
            s2_counts = [[collections.Counter() for _ in range(M)] for _ in range(M)]
            s2_tuples: list[tuple[int, int, int]] = []
            s2_seen: set[tuple[int, int]] = set()
            for _ in range(n_s2):
                ok, tup = ag._sample_3read_once(pub, p2[0], p2[1], gap, ag.world_ticks + 5000)
                assert ok
                s2_counts[tup[0]][tup[1]][tup[2]] += 1
                s2_tuples.append(tup)
                s2_seen.add((tup[0], tup[1]))

            def fit_quot_pred(alg_use: CentralizerOperatorAlgebra) -> Callable[[int, int], int | None]:
                by_o = collections.defaultdict(collections.Counter)
                for y0, y1, y2 in s2_tuples:
                    by_o[alg_use.right_disp(y0, y1)][alg_use.right_disp(y0, y2)] += 1
                ps = {d: c.most_common(1)[0][0] for d, c in by_o.items() if c}
                return lambda a, b, _al=alg_use, _ps=ps: _al.tier_b_predict(_ps, a, b)

            # 1 & 2: Raw lookup (Abstain vs ChanceFallback)
            pred_raw = lambda a, b, _c=s2_counts: (_c[a][b].most_common(1)[0][0] if _c[a][b] else None)
            # 3: ColdStart-SymOnS2 (attempts symmetry extraction from small S2 alone!)
            v_cold, grp_cold, _ = extract_symmetry_group_from_counts(s2_counts, M)
            alg_cold = CentralizerOperatorAlgebra(M)
            if v_cold == "unique_regular_symmetry" and alg_cold.induce_from_permutations(list(grp_cold)):
                cold_fired += 1
                pred_cold = fit_quot_pred(alg_cold)
            else:
                pred_cold = pred_raw
            # 4: DirectS1-OutputRemap (fits global output permutation sigma: S1_hat(y0,y1) -> mode(y2_S2) on S2 stream!)
            rm_cnts: dict[int, collections.Counter] = collections.defaultdict(collections.Counter)
            for y0, y1, y2 in s2_tuples:
                z1 = pred_s1_for_remap(y0, y1)
                if z1 is not None:
                    rm_cnts[z1][y2] += 1
            rm_map = {z1: c.most_common(1)[0][0] for z1, c in rm_cnts.items() if c}
            pred_remap = lambda a, b, _p1=pred_s1_for_remap, _rm=rm_map: (
                _rm.get(_p1(a, b)) if _p1(a, b) is not None else None
            )
            # 5: Transfer-S1-Symmetry
            pred_tr = fit_quot_pred(s1_alg) if got_sym else pred_raw
            # 6: WrongGroup-Control (oracle-derived scrambled wrong embedding of same group type!)
            rng_w = random.Random(sd + 777777)
            scram = list(range(M))
            while True:
                rng_w.shuffle(scram)
                scram_inv = [scram.index(i) for i in range(M)]
                wrong_perms = [tuple(scram[p[scram_inv[i]]] for i in range(M)) for p in true_L]
                if set(wrong_perms) != true_L:
                    break
            alg_wrong = CentralizerOperatorAlgebra(M)
            assert alg_wrong.induce_from_permutations(wrong_perms)
            pred_wrong = fit_quot_pred(alg_wrong)
            # 7: Oracle-TrueGroup
            alg_or = CentralizerOperatorAlgebra(M)
            assert alg_or.induce_from_permutations(list(true_L))
            pred_or = fit_quot_pred(alg_or)

            for mname, fn, ch_fb in [
                ("RawLookup(Abstain)", pred_raw, False),
                ("RawLookup(Chance)", pred_raw, True),
                ("ColdStart-SymOnS2", pred_cold, True),
                ("DirectS1-OutputRemap", pred_remap, True),
                ("Transfer-S1-Symmetry", pred_tr, True),
                ("WrongGroup-Control", pred_wrong, True),
                ("Oracle-TrueGroup", pred_or, True),
            ]:
                ev = eval_stratified_m2(w, fn, p2, s2_seen, true_L, chance_fallback=ch_fb)
                stats[mname]["exact"].append(1.0 if ev["exact"] else 0.0)
                stats[mname]["all"].append(ev["all_acc"])
                if ev["seen_acc"] is not None:
                    stats[mname]["seen"].append(ev["seen_acc"])
                if ev["unseen_seen_orbit_acc"] is not None:
                    stats[mname]["uso"].append(ev["unseen_seen_orbit_acc"])
                if ev["unseen_orbit_acc"] is not None:
                    stats[mname]["uo"].append(ev["unseen_orbit_acc"])

        s1_raw_pct = (s1_raw_unseen_hits / s1_unseen_tot * 100.0) if s1_unseen_tot > 0 else 0.0
        s1_ret_pct = (s1_retro_unseen_hits / s1_unseen_tot * 100.0) if s1_unseen_tot > 0 else 0.0
        print(
            f"  Phase-1 S1 (deltas=0): ExactTrueGroup={s1_sym_exact:2d}/{n_seeds} | "
            f"S1 UnseenPair Retro: Raw {s1_raw_unseen_hits}/{s1_unseen_tot} ({s1_raw_pct:5.1f}%) -> "
            f"RetroQuot {s1_retro_unseen_hits}/{s1_unseen_tot} ({s1_ret_pct:5.1f}%) [across {s1_unseen_seeds}/{n_seeds} seeds] | ColdStartFired={cold_fired}/{n_seeds}"
        )
        for mname in m_names:
            ex_n = int(sum(stats[mname]["exact"]))
            lo, hi = clopper_pearson_95(ex_n, n_seeds)
            sn_s = f"{statistics.mean(stats[mname]['seen'])*100:5.1f}%" if stats[mname]["seen"] else "  N/A"
            us_s = f"{statistics.mean(stats[mname]['uso'])*100:5.1f}%" if stats[mname]["uso"] else "  N/A"
            uo_s = f"{statistics.mean(stats[mname]['uo'])*100:5.1f}%" if stats[mname]["uo"] else "  ---"
            print(
                f"    S2 {mname:<22s} | ExactM2:{ex_n:2d}/20 [{lo*100:4.1f}%,{hi*100:5.1f}%] "
                f"| AllM2:{statistics.mean(stats[mname]['all'])*100:5.1f}% | Seen:{sn_s} | UnseenPair-SeenOrb:{us_s} | UnseenOrb:{uo_s}"
            )

    # --- 3B: Supplied-Path Falsifiability Controls (SymFree_Latin9 & Z9_lin Ambiguity) ---
    print("\n[3B Supplied-Path] Route-2 Falsifiability Controls (Exact pi-conjugate SymFree_Latin9 & Z9_lin Ambiguity)")
    # 1. SymFree_Latin9 (|Aut_diag|=1 exact pi-conjugate!, N=30)
    sf_tab = make_symfree_latin9()
    sf_halluc = 0
    sf_verdicts = collections.Counter()
    gap = choose_spaced_gap(0.08, target_surv=0.05)
    for sd in range(5400, 5430):
        w_sf, meta_sf = make_group_world("Z9", None, seed=sd, theta=1, eta=0.05, lam_r=0.08, custom_tab1=sf_tab, zero_deltas=True)
        pub_sf = PublicWorldView(w_sf)
        ag_sf = UnifiedLifetimeObserver(pub_sf.num_actions(), 9, lam_lb=0.08, eta_assumed=0.05)
        ag_sf.sync_obs(pub_sf)
        ag_sf.explore_map(pub_sf, 100)
        p1 = meta_sf["path1"]
        cts = [[collections.Counter() for _ in range(9)] for _ in range(9)]
        for _ in range(420):
            ok, tup = ag_sf._sample_3read_once(pub_sf, p1[0], p1[1], gap, ag_sf.world_ticks + 5000)
            assert ok
            cts[tup[0]][tup[1]][tup[2]] += 1
        verd, _, _ = extract_symmetry_group_from_counts(cts, 9)
        sf_verdicts[verd] += 1
        if verd == "unique_regular_symmetry":
            sf_halluc += 1
    lo_sf, hi_sf = clopper_pearson_95(sf_halluc, 30)
    print(f"  SymFree_Latin9 (|Aut_diag|=1 exact, N=30): Hallucinated regular group = {sf_halluc}/30 [{lo_sf*100:4.1f}%,{hi_sf*100:5.1f}%] | verdicts={dict(sf_verdicts)}")

    # 2. Z9_lin Ambiguity Control (|Aut_diag|=54, explicit >=2 regular subgroup check!, N=20)
    lin_verdicts = collections.Counter()
    for sd in range(5450, 5470):
        w_ln, meta_ln = make_group_world("Z9", Z9_LIN, seed=sd, theta=1, eta=0.05, lam_r=0.08, zero_deltas=True)
        pub_ln = PublicWorldView(w_ln)
        ag_ln = UnifiedLifetimeObserver(pub_ln.num_actions(), 9, lam_lb=0.08, eta_assumed=0.05)
        ag_ln.sync_obs(pub_ln)
        ag_ln.explore_map(pub_ln, 100)
        p1 = meta_ln["path1"]
        cts = [[collections.Counter() for _ in range(9)] for _ in range(9)]
        for _ in range(420):
            ok, tup = ag_ln._sample_3read_once(pub_ln, p1[0], p1[1], gap, ag_ln.world_ticks + 5000)
            assert ok
            cts[tup[0]][tup[1]][tup[2]] += 1
        verd, _, _ = extract_symmetry_group_from_counts(cts, 9)
        lin_verdicts[verd] += 1
    print(f"  Z9_lin Ambiguity Control (|Aut_diag|=54, >=2 regular subgroups verified, N=20): verdicts={dict(lin_verdicts)}")


# ============================================================================
# 11. Module 4: Unified Three-Clock Lifetime Observer (Clock-A/B & Hallway 049)
# ============================================================================

def run_module_4() -> None:
    print("\n" + "=" * 78)
    print("MODULE 4: UNIFIED THREE-CLOCK LIFETIME OBSERVER (CLOCK-A/B & HALLWAY 049 §2.3)")
    print("=" * 78)

    # --- 4A-1: Clock-A Bookkeeping Invariance (Exogenous Silent Frames scattered across 3 phases!) ---
    print("\n[4A] World Wall-Clock Silence vs. Learner Clocks (Helmsman Clock Agenda)")
    inv_ok = exact_ok = 0
    for sd in range(5500, 5520):
        raw_blobs: list[bytes] = []
        ex_flags: list[bool] = []
        for W in (0, 500, 5000):
            w, _ = make_group_world("Z9", Z9_NONLIN_F1, seed=sd, theta=1, eta=0.05, lam_r=0.08)
            w1 = W // 3
            w2 = W // 3
            w3 = W - w1 - w2
            # Scatter W silent frames across induction (phys ~10), Phase A (phys ~810), and Phase B/mon (phys ~3310)!
            sched = (
                set(range(10, 10 + w1))
                | set(range(10 + w1 + 800, 10 + w1 + 800 + w2))
                | set(range(10 + w1 + 800 + w2 + 2500, 10 + w1 + 800 + w2 + 2500 + w3))
            )
            sw = SilentClockWrapper(w, sched)
            pub = PublicWorldView(sw)
            ag = UnifiedLifetimeObserver(pub.num_actions(), 9, lam_lb=0.08, eta_assumed=0.05, a0_harmonic=50.0)
            ag.discover_and_certify_algebraic(pub, 12500, seed=sd + 100000, install_sr=True)
            for _ in range(10):
                ag.step_life(pub, tick_limit=ag.world_ticks + 1000, seed=sd + 100000)
            fit_p = ag.fit_seen_pairs_by_path.get(ag.active_path, set()) if ag.active_path else set()
            ev = eval_stratified_m2(w, ag.predict_third, ag.active_path, fit_p)
            assert sw.silent_frames_emitted == W
            # Full unrounded canonical state tuple serialized to exact raw bytes!
            state_blob = (
                ag.world_ticks,
                ag.monitoring_clock,
                ag.inquiry_clock,
                ag.calibration_ticks,
                ag.last_scored_tick,
                ag.o_cur,
                ag.y_cur,
                ag.status,
                ag.last_diagnosis,
                ag.active_path,
                ag.active_tier,
                ag.active_phi,
                ag.active_c,
                tuple(sorted((ag.active_psi or {}).items())),
                ag.sr_installed,
                (ag.sr.stat, ag.sr.c_mon, ag.sr.alarms, ag.sr.cal_k, ag.sr.cal_n) if ag.sr is not None else None,
                tuple(sorted(ag.map.trans.items())),
                tuple(ag.cal_loops),
                tuple(sorted(ag.algebra.left_set)),
                tuple((k, tuple(sorted(v))) for k, v in sorted(ag.fit_seen_pairs_by_path.items())),
                tuple((k, tuple(sorted(v))) for k, v in sorted(ag.seen_pairs_by_path.items())),
                ev["exact"],
            )
            raw_blobs.append(pickle.dumps(state_blob, protocol=5))
            ex_flags.append(bool(ev["exact"]))
        if raw_blobs[0] == raw_blobs[1] == raw_blobs[2]:
            inv_ok += 1
            if ex_flags[0]:
                exact_ok += 1
    print(f"  [4A-1 Clock-A Bookkeeping Invariance (W=0/500/5000 across 3 phases)] Exact 0-delta raw pickle bytes: {inv_ok}/20 (Exact81: {exact_ok}/20)")

    # --- 4A-2: Clock-B Physical Idle Sensitivity + No-Drift Idle Control + Diagnosis Specificity ---
    for W_phys, do_drift in [(0, True), (500, True), (2000, True), (2000, False)]:
        inst_n = alarm_n = rec_t2 = post_ok = 0
        wall_d: list[int] = []
        mon_d: list[int] = []
        diag_cnts: collections.Counter[str] = collections.Counter()
        for sd in range(5520, 5540):
            w, _ = make_group_world("Z9", Z9_NONLIN_F1, seed=sd, theta=1, eta=0.05, lam_r=0.08)
            pub = PublicWorldView(w)
            ag = UnifiedLifetimeObserver(pub.num_actions(), 9, lam_lb=0.08, eta_assumed=0.05, a0_harmonic=50.0, use_fresh_lcb_sr=True)
            r1 = ag.discover_and_certify_algebraic(pub, 12500, seed=sd + 100000, install_sr=True)
            if not r1["identified"] or not ag.sr_installed:
                continue
            inst_n += 1
            t_drift = ag.world_ticks + (W_phys // 2)
            for _ in range(W_phys):
                if do_drift and ag.world_ticks == t_drift:
                    w.oracle_shift_law_same_algebra(Z9_NONLIN_F2, clear_deltas=False)
                ag._wait_safe(pub, 1, ag.world_ticks + 10)
            if do_drift and W_phys == 0:
                t_drift = ag.world_ticks
                w.oracle_shift_law_same_algebra(Z9_NONLIN_F2, clear_deltas=False)
            mon_start = ag.monitoring_clock
            for _ in range(50):
                out = ag.step_life(pub, tick_limit=ag.world_ticks + 12500, seed=sd + 100000)
                if out.get("alarm"):
                    alarm_n += 1
                    diag_cnts[str(out.get("diagnosis"))] += 1
                    wall_d.append(out["alarm_tick"] - t_drift)
                    mon_d.append(ag.monitoring_clock - mon_start)
                    if out.get("recovered"):
                        rec_t2 += 1
                        fit_p = ag.fit_seen_pairs_by_path.get(ag.active_path, set()) if ag.active_path else set()
                        ev = eval_stratified_m2(w, ag.predict_third, ag.active_path, fit_p)
                        post_ok += bool(ev["exact"])
                    break
        wd_s = f"{statistics.mean(wall_d):6.1f}t" if wall_d else "   n/a"
        md_s = f"{statistics.mean(mon_d):4.1f}w" if mon_d else " n/a"
        if do_drift:
            print(
                f"  [4A-2 Clock-B Physical Idle W={W_phys:4d}t (drift)] Inst:{inst_n:2d}/20 | Alarm:{alarm_n:2d}/{inst_n:2d} | RecT2:{rec_t2:2d}/20 | Post81:{post_ok:2d}/20 | WallDelay:{wd_s} | PostIdleMon:{md_s} | Diag:{dict(diag_cnts)}"
            )
        else:
            print(
                f"  [4A-2 Clock-B No-Drift Idle Control W={W_phys:4d}t]  Inst:{inst_n:2d}/20 | FalseAlarms(50w):{alarm_n:2d}/{inst_n:2d}"
            )

    # --- 4B: Generator Loss (generator_loss_audit.py) & Initial-Null Algebraic Wake (operator_audit.py) ---
    print("\n[4B] Algebraic Lifetime Fixes (Hallway 049 generator_loss_audit.py & operator_audit.py)")
    gl_inst = gl_diag = gl_alg_exact = gl_rec_t2 = gl_post81 = 0
    gl_all81: list[float] = []
    for sd in range(5550, 5570):
        w, _ = make_group_world("Z9", Z9_LIN, seed=sd, theta=1, eta=0.05, lam_r=0.08)
        pub = PublicWorldView(w)
        ag = UnifiedLifetimeObserver(pub.num_actions(), 9, lam_lb=0.08, eta_assumed=0.05, a0_harmonic=50.0, use_fresh_lcb_sr=True)
        r1 = ag.discover_and_certify_algebraic(pub, 12500, seed=sd + 100000, install_sr=True)
        if not r1["identified"] or not ag.sr_installed:
            continue
        gl_inst += 1
        # Generators vanish (deltas -> 0) AND law shifts to nonlinear Z9_NONLIN_F1 under SAME algebra!
        w.oracle_shift_law_same_algebra(Z9_NONLIN_F1, clear_deltas=True)
        for _ in range(50):
            out = ag.step_life(pub, tick_limit=ag.world_ticks + 12500, seed=sd + 100000)
            if out.get("alarm"):
                if out.get("diagnosis") == "retained_old_algebra_gen_loss":
                    gl_diag += 1
                if ag.algebra.is_regular and ag.algebra.left_set == w.oracle_true_left_group_perms():
                    gl_alg_exact += 1
                if out.get("recovered"):
                    gl_rec_t2 += 1
                    fit_p = ag.fit_seen_pairs_by_path.get(ag.active_path, set()) if ag.active_path else set()
                    ev = eval_stratified_m2(w, ag.predict_third, ag.active_path, fit_p)
                    gl_post81 += bool(ev["exact"])
                    gl_all81.append(ev["all_acc"])
                else:
                    gl_all81.append(0.0)
                break
    mean_gl = statistics.mean(gl_all81) * 100.0 if gl_all81 else 0.0
    print(
        f"  [4B-1 Generator-Loss Same-Alg Drift (deltas->0)] Inst:{gl_inst:2d}/20 | DiagGenLoss:{gl_diag:2d}/20 | "
        f"ExactTrueAlgRetained:{gl_alg_exact:2d}/20 | RecT2:{gl_rec_t2:2d}/20 | Post81:{gl_post81:2d}/20 (MeanAll81:{mean_gl:5.1f}%)"
    )

    init_t1_fp = init_t2_fp = init_wake = 0
    wake_t: list[int] = []
    for sd in range(5580, 5600):
        w, _ = make_group_world("Z9", Z9_LIN, seed=sd, theta=0, eta=0.05, lam_r=0.08)
        pub = PublicWorldView(w)
        ag = UnifiedLifetimeObserver(pub.num_actions(), 9, lam_lb=0.08, eta_assumed=0.05, a0_harmonic=50.0)
        r0 = ag.discover_and_certify_algebraic(pub, 6500, seed=sd + 100000, install_sr=True)
        init_t1_fp += bool(r0["tier1"])
        init_t2_fp += bool(r0["tier2"])
        assert not r0["identified"]
        w.oracle_set_theta(1)
        t_on = ag.world_ticks
        for _ in range(4):
            out = ag.step_life(pub, tick_limit=t_on + 14000, seed=sd + 100000)
            if out.get("woke"):
                fit_p = ag.fit_seen_pairs_by_path.get(ag.active_path, set()) if ag.active_path else set()
                ev = eval_stratified_m2(w, ag.predict_third, ag.active_path, fit_p)
                if ev["exact"]:
                    init_wake += 1
                    wake_t.append(ag.world_ticks - t_on)
                break
    wt_s = f"{statistics.mean(wake_t):.1f}t" if wake_t else "n/a"
    print(f"  [4B-2 Initial-Null theta=0->1 Algebraic Wake]    InitNullFP(T1/T2):{init_t1_fp}/{init_t2_fp} | AutonomousWake(Exact81):{init_wake:2d}/20 (mean {wt_s})")

    # --- 4C: Binary Frontier Regressions + Integrated FreshSplit-LCB-SR (Hallway frontier_audit.py!) ---
    print("\n[4C] Binary Frontier Protocol Regressions & Integrated FreshSplit-LCB-SR (frontier_audit.py)")
    # 4C-1: 2-state length-2 cycle (no 1-step self-loops!)
    cyc_ok = cyc_fp = 0
    for th in (0, 1):
        for sd in range(8600, 8620):
            w_cy = BinaryResetFreeWorld([(1, 0, 0), (1, 0, 0)], [("flip", 1), ("preserve", 0)], th, [1, 2, 3], 2, 0.0, 0.0, (0, 1, 2), 0, random.Random(sd))
            pub_cy = PublicWorldView(w_cy)
            ag_cy = UnifiedLifetimeObserver(2, 2, lam_lb=0.0, eta_assumed=0.0, use_fresh_lcb_sr=False)
            for _ in range(30):
                ag_cy.step_life(pub_cy, tick_limit=5000)
                if ag_cy.active_motif is not None:
                    break
            if th == 1 and ag_cy.active_motif is not None and w_cy.oracle_motif_separates_theta(*ag_cy.active_motif[:3]):
                cyc_ok += 1
            elif th == 0 and ag_cy.active_motif is not None:
                cyc_fp += 1
    print(f"  [4C-1 Length-2 Closed Cycle (no self-loops)]     UnifiedObserver: theta=1 -> {cyc_ok}/20 | theta=0 FP -> {cyc_fp}/20")

    # 4C-2: 14-state chain unbounded BFS (offline LivingMap unit test)
    g_ch = LivingMap(1)
    for i in range(13):
        g_ch.observe(i, 0, i + 1)
    p_ch = g_ch.shortest_path(0, 13)
    assert p_ch is not None and len(p_ch) == 13
    print(f"  [4C-2 14-State Chain Unbounded BFS (unit test)]  shortest_path(0, 13) len = {len(p_ch)}")

    # 4C-3: Active-while-monitoring background frontier inquiry (rediscovering newly active action 1!)
    bg_found = 0
    bg_ticks_l: list[int] = []
    mon_ticks_l: list[int] = []
    for sd in range(8910, 8930):
        w_bg = BinaryResetFreeWorld([(0, 0), (0, 0)], [("flip", 1), ("preserve", 0)], 1, [1, 2], 2, 0.0, 0.0, (0, 1), 0, random.Random(sd))
        pub_bg = PublicWorldView(w_bg)
        ag_bg = UnifiedLifetimeObserver(2, 2, lam_lb=0.0, eta_assumed=0.0, use_fresh_lcb_sr=False, bg_probe_every=40)
        while ag_bg.world_ticks < 2000 and ag_bg.active_motif is None:
            ag_bg.step_life(pub_bg, tick_limit=2000)
        assert ag_bg.active_motif == (0, (0,), (0, 1), True)
        w_bg.oracle_mutate_action(1, new_channel=("flip", 1))
        t_start = ag_bg.world_ticks
        while ag_bg.world_ticks < t_start + 3000:
            ag_bg.step_life(pub_bg, tick_limit=t_start + 3000)
            if any(m[1] == (1,) for m in ag_bg.known_valid_motifs):
                bg_found += 1
                bg_ticks_l.append(ag_bg.bg_probe_ticks)
                mon_ticks_l.append(ag_bg.world_ticks - t_start)
                break
    print(f"  [4C-3 Active-While-Monitoring Action 1 Flip]     Discovered action 1: {bg_found}/20 (mean bg_ticks={statistics.mean(bg_ticks_l):.1f}t / tot={statistics.mean(mon_ticks_l):.1f}t)")

    # 4C-4: Preloaded-motif SR regression at exact p = 481/800 = 0.60125 (N=40, 12,000t post-cal, matched A_SR=1500!)
    # Includes BOTH misspecified c_mon=0.65 (Study 48) AND valid oracle-below-p c_mon=0.56 AND FreshSplit-LCB-SR!
    for sr_lbl, use_lcb, c_fix in [
        ("Fixed c_mon=0.65 (Misspecified, A=1500)", False, 0.65),
        ("Fixed c_mon=0.56 (Valid Oracle<p, A=1500)", False, 0.56),
        ("FreshSplit-LCB-SR (n=400, A=1500)", True, 0.65),
    ]:
        inst = al_lives = surv = 0
        tot_al = 0
        mon_trials_l: list[int] = []
        for sd in range(8800, 8840):
            w_sr = BinaryResetFreeWorld([(0, 0)], [("flip", 1)], 1, [1, 2], 2, 0.05, 0.75, (0, 1), 0, random.Random(sd))
            pub_sr = PublicWorldView(w_sr)
            ag_sr = UnifiedLifetimeObserver(
                1, 2, lam_lb=0.75, eta_assumed=0.05, use_fresh_lcb_sr=use_lcb,
                fixed_sr_c_mon=c_fix, sr_a=1500.0, sr_beta=0.01, sr_cal_n=400
            )
            ag_sr.sync_obs(pub_sr)
            ag_sr.map.observe(0, 0, 0)
            ag_sr.explored_init = True
            ag_sr.active_motif = (0, (0,), (0, 1), True)
            ag_sr.active_traj = (0, 0)
            ag_sr._calibrate_binary_sr(pub_sr, tick_limit=2000)
            if not ag_sr.sr_installed:
                continue
            inst += 1
            had_al = False
            t_end = ag_sr.world_ticks + 12000
            while ag_sr.world_ticks < t_end and ag_sr.active_motif is not None:
                ev = ag_sr.step_life(pub_sr, tick_limit=t_end)
                if ev.get("alarm"):
                    had_al = True
                    tot_al += 1
                if ev.get("event") == "timeout":
                    break
            al_lives += had_al
            surv += (ag_sr.active_motif is not None)
            mon_trials_l.append(ag_sr.monitoring_clock)
        mt_s = f"{statistics.mean(mon_trials_l):6.1f}w" if mon_trials_l else "  n/a"
        print(
            f"  [4C-4 SR p=481/800 (12k t)] {sr_lbl:<42s} | Inst:{inst:2d}/40 | Alarm:{al_lives:2d}/{inst:2d} (tot={tot_al:2d}) "
            f"| Active12k:{surv:2d}/{inst:2d} (uncond:{surv:2d}/40) | Mon:{mt_s}"
        )

    # Genuine drift sensitivity check for Integrated FreshSplit-LCB-SR (theta: 1 -> 0; separate alarm vs abstention delay!)
    dr_inst = dr_alarm = dr_det = 0
    al_delay: list[int] = []
    ab_delay: list[int] = []
    for sd in range(8850, 8870):
        w_d = BinaryResetFreeWorld([(0, 0)], [("flip", 1)], 1, [1, 2], 2, 0.05, 0.75, (0, 1), 0, random.Random(sd))
        pub_d = PublicWorldView(w_d)
        ag_d = UnifiedLifetimeObserver(1, 2, lam_lb=0.75, eta_assumed=0.05, use_fresh_lcb_sr=True, sr_a=1500.0, sr_beta=0.01, sr_cal_n=400)
        ag_d.sync_obs(pub_d)
        ag_d.map.observe(0, 0, 0)
        ag_d.explored_init = True
        ag_d.active_motif = (0, (0,), (0, 1), True)
        ag_d.active_traj = (0, 0)
        ag_d._calibrate_binary_sr(pub_d, tick_limit=2000)
        if not ag_d.sr_installed:
            continue
        dr_inst += 1
        w_d.oracle_set_theta(0)
        t_dr = ag_d.world_ticks
        first_al: int | None = None
        while ag_d.world_ticks < t_dr + 12000 and ag_d.active_motif is not None:
            t_pre = ag_d.world_ticks
            ev = ag_d.step_life(pub_d, tick_limit=t_dr + 12000)
            if ev.get("alarm") and first_al is None:
                # Alarm fired right after the 1-window SR step (2 ticks after t_pre) before re-audit
                first_al = (t_pre + 2) - t_dr
                dr_alarm += 1
                al_delay.append(first_al)
            if ev.get("event") == "abstained":
                dr_det += 1
                ab_delay.append(ag_d.world_ticks - t_dr)
                break
    fa_s = f"{statistics.mean(al_delay):.1f}t" if al_delay else "n/a"
    ab_s = f"{statistics.mean(ab_delay):.1f}t" if ab_delay else "n/a"
    print(
        f"  [4C-4b FreshSplit-LCB-SR Genuine Drift theta:1->0] Inst:{dr_inst}/20 | Alarm:{dr_alarm}/{dr_inst} "
        f"| Abstained:{dr_det}/{dr_inst} (uncond:{dr_det}/20) | FirstAlarm:{fa_s} | FinalAbstain:{ab_s}"
    )

    # 4C-5: PublicWorldView API-Hygiene Audit
    w_iso, _ = make_group_world("D4", D4_F1, seed=4999)
    pub_iso = PublicWorldView(w_iso)
    forbidden = [a for a in dir(pub_iso) if a.startswith("oracle_") or a in ("_trans", "_q", "_r1", "_pi", "_group")]
    assert len(forbidden) == 0 and (not hasattr(pub_iso, "__dict__")) and (not hasattr(pub_iso.step, "__self__"))
    print(f"  [4C-5 PublicWorldView API-Hygiene Audit]         Exposed oracle/priv: {len(forbidden)}, __dict__=False, step.__self__=False (in-process hygiene only)")


def main() -> None:
    t0 = time.perf_counter()
    run_module_1()
    run_module_2()
    run_module_3()
    run_module_4()
    dt = time.perf_counter() - t0
    print("\n" + "=" * 78)
    print(f"STUDY 49 COMPLETE — Total runtime: {dt:.2f}s (Python {sys.version.split()[0]}, stdlib only)")
    print("=" * 78)


if __name__ == "__main__":
    main()
