#!/usr/bin/env python3
"""
Study 50: Transport Quotients as Experience-Born Question Generators
          — Compression, Epistemic Blindness, and Self-Revision

Pure Python 3.12 standard library only.
Seed protocol (preregistered in 00_initial_thoughts.md):
  - DEV seed bank:      --seed-offset 0        (development & pre-freeze auditing only)
  - HELD-OUT seed bank: --seed-offset 500000   (default; one-shot final frozen evaluation)
All random streams use JSON-typed SHA-256 namespaced seeds.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import pickle
import random
import time
from collections import Counter, defaultdict, deque
from fractions import Fraction
from itertools import combinations, permutations, product
from typing import Any, Callable, Dict, Iterable, List, Optional, Sequence, Set, Tuple


# ==============================================================================
# PART 0: CORE PRIMITIVES — NAMESPACED SEEDS, PERMUTATIONS, VERIFIED GROUPS,
#         TRANSPORT LENS, GAUGE-INVARIANT CHANNEL MARGINAL LIKELIHOOD
# ==============================================================================

def make_seed(seed_offset: int, *tags: Any) -> int:
    """Deterministic 64-bit SHA-256 seed with unambiguous JSON-typed namespace."""
    raw = json.dumps(["study50_v4", int(seed_offset), list(tags)], separators=(",", ":"), ensure_ascii=True)
    return int.from_bytes(hashlib.sha256(raw.encode("utf-8")).digest()[:8], "big")


def wilson_ci(k: int, n: int, z: float = 1.959963984540054) -> Tuple[float, float]:
    if n <= 0:
        return (0.0, 1.0)
    p = k / n
    z2 = z * z
    denom = 1.0 + z2 / n
    center = (p + z2 / (2.0 * n)) / denom
    half = (z / denom) * math.sqrt((p * (1.0 - p) + z2 / (4.0 * n)) / n)
    return (max(0.0, center - half), min(1.0, center + half))


def fmt_ci(k: int, n: int) -> str:
    lo, hi = wilson_ci(k, n)
    return f"[{100.0 * lo:5.1f}%,{100.0 * hi:5.1f}%]"


def logsumexp(xs: Sequence[float]) -> float:
    m = max(xs)
    if m == -math.inf:
        return -math.inf
    return m + math.log(sum(math.exp(x - m) for x in xs))


def compose(p: Tuple[int, ...], q: Tuple[int, ...]) -> Tuple[int, ...]:
    return tuple(p[i] for i in q)


def invert_perm(p: Tuple[int, ...]) -> Tuple[int, ...]:
    inv = [0] * len(p)
    for i, v in enumerate(p):
        inv[v] = i
    return tuple(inv)


def is_exact_group(G: frozenset, M: int) -> bool:
    """Strictly verify G is a finite subgroup of S_M (valid integer permutations, identity, inverses, closure)."""
    if M < 0:
        return False
    ident = tuple(range(M))
    dom = set(ident)
    if ident not in G:
        return False
    for g in G:
        if len(g) != M or not all(isinstance(v, int) and not isinstance(v, bool) for v in g) or set(g) != dom:
            return False
    for g in G:
        if invert_perm(g) not in G:
            return False
    for a in G:
        for b in G:
            if compose(a, b) not in G:
                return False
    return True


def subgroup_closure(gens: Iterable[Tuple[int, ...]], M: int) -> frozenset:
    ident = tuple(range(M))
    seen = {ident}
    q = [ident]
    g_list = list(gens)
    while q:
        p = q.pop()
        for g in g_list:
            r = compose(g, p)
            if r not in seen:
                seen.add(r)
                q.append(r)
    return frozenset(seen)


def enumerate_all_subgroups(G: Iterable[Tuple[int, ...]], M: int) -> List[frozenset]:
    """Exact complete subgroup lattice Sub(G) via iterative generator closure.
    No generator-rank cap (handles rank-3 C2^3 <= AGL(1,8), S4, Z9_lin, etc.)."""
    G_set = frozenset(G)
    assert is_exact_group(G_set, M), "enumerate_all_subgroups requires a verified group"
    ident = tuple(range(M))
    G_sorted = sorted(G_set)
    subs: Set[frozenset] = {frozenset([ident])}
    frontier: List[frozenset] = [frozenset([ident])]
    while frontier:
        H = frontier.pop()
        for g in G_sorted:
            if g in H:
                continue
            H2 = subgroup_closure(list(H) + [g], M)
            if H2 not in subs:
                subs.add(H2)
                frontier.append(H2)
    return sorted(subs, key=lambda s: (len(s), sorted(s)))


def exact_diag_automorphisms(tab: Sequence[Sequence[int]], M: int, cap: Optional[int] = None) -> frozenset:
    """Exact backtracking finder for Aut_diag(tab) = {g in S_M : g(tab[x][y]) = tab[g(x)][g(y)]}."""
    auts: List[Tuple[int, ...]] = []
    used = [False] * M
    g = [-1] * M

    def dfs(pos: int) -> None:
        if cap is not None and len(auts) >= cap:
            return
        if pos == M:
            auts.append(tuple(g))
            return
        for cand in range(M):
            if used[cand]:
                continue
            g[pos] = cand
            used[cand] = True
            ok = True
            for x in range(pos + 1):
                out1 = tab[x][pos]
                t1 = tab[g[x]][cand]
                if out1 <= pos:
                    if g[out1] != t1:
                        ok = False
                        break
                elif used[t1]:
                    ok = False
                    break
                if x < pos:
                    out2 = tab[pos][x]
                    t2 = tab[cand][g[x]]
                    if out2 <= pos:
                        if g[out2] != t2:
                            ok = False
                            break
                    elif used[t2]:
                        ok = False
                        break
            if ok:
                for a in range(pos):
                    for b in range(pos):
                        if tab[a][b] == pos and tab[g[a]][g[b]] != cand:
                            ok = False
                            break
                    if not ok:
                        break
            if ok:
                dfs(pos + 1)
            g[pos] = -1
            used[cand] = False

    dfs(0)
    return frozenset(auts)


def extract_aut_group_from_noisy_counts(
    counts: Sequence[Sequence[Counter]],
    M: int,
    eta: float = 0.05,
    min_post: float = 0.85,
    cap: int = 1024,
) -> Tuple[frozenset, int, str]:
    """Extract a VERIFIED finite subgroup of S_M consistent with statistically certified empirical cells.
    Returns (verified_group, n_certified_cells, status) where status in:
      - 'exact_closed'       : un-truncated compatibility set was already a closed finite group
      - 'repaired_closed'    : un-truncated compatibility set needed deterministic pruning for closure
      - 'insufficient_cells' : fewer than max(M^2//2, 2M) certified cells -> trivial fallback
      - 'truncated_fallback' : DFS hit cap -> trivial fallback
    Guarantees is_exact_group(verified_group, M) == True unconditionally."""
    ident = tuple(range(M))
    triv = frozenset([ident])
    if M <= 1:
        return triv, M * M, "exact_closed"
    log_hit = math.log(max(1e-12, 1.0 - eta))
    log_miss = math.log(max(1e-12, eta / (M - 1)))
    cert: List[List[Optional[int]]] = [[None] * M for _ in range(M)]
    n_cert = 0
    for x in range(M):
        for y in range(M):
            cnt = counts[x][y]
            tot = sum(cnt.values())
            if tot == 0:
                continue
            lps = [cnt[a] * log_hit + (tot - cnt[a]) * log_miss for a in range(M)]
            lse = logsumexp(lps)
            best_a = max(range(M), key=lambda a: (lps[a], -a))
            if math.exp(lps[best_a] - lse) >= min_post:
                cert[x][y] = best_a
                n_cert += 1

    if n_cert < max(M * M // 2, M * 2):
        return triv, n_cert, "insufficient_cells"

    auts: List[Tuple[int, ...]] = []
    truncated = False
    used = [False] * M
    g = [-1] * M

    def dfs(pos: int) -> None:
        nonlocal truncated
        if len(auts) >= cap:
            truncated = True
            return
        if pos == M:
            auts.append(tuple(g))
            return
        for cand in range(M):
            if used[cand]:
                continue
            g[pos] = cand
            used[cand] = True
            ok = True
            for x in range(pos + 1):
                gx = g[x]
                out1 = cert[x][pos]
                t1 = cert[gx][cand]
                if out1 is not None and t1 is not None:
                    if out1 <= pos:
                        if g[out1] != t1:
                            ok = False
                            break
                    elif used[t1]:
                        ok = False
                        break
                if x < pos:
                    out2 = cert[pos][x]
                    t2 = cert[cand][gx]
                    if out2 is not None and t2 is not None:
                        if out2 <= pos:
                            if g[out2] != t2:
                                ok = False
                                break
                        elif used[t2]:
                            ok = False
                            break
            if ok:
                for a in range(pos):
                    ga = g[a]
                    for b in range(pos):
                        if cert[a][b] == pos:
                            t = cert[ga][g[b]]
                            if t is not None and t != cand:
                                ok = False
                                break
                    if not ok:
                        break
            if ok:
                dfs(pos + 1)
            g[pos] = -1
            used[cand] = False

    dfs(0)
    if truncated:
        return triv, n_cert, "truncated_fallback"
    aut_set = frozenset(auts)
    if is_exact_group(aut_set, M):
        return aut_set, n_cert, "exact_closed"
    valid = {p for p in aut_set if subgroup_closure([p], M).issubset(aut_set)}
    while not is_exact_group(frozenset(valid), M):
        bad = [p for p in sorted(valid) if any(compose(p, q) not in valid or compose(q, p) not in valid for q in valid)]
        if not bad:
            break
        worst = max(bad, key=lambda p: (sum((compose(p, q) not in valid) + (compose(q, p) not in valid) for q in valid), p))
        valid.remove(worst)
    out = frozenset(valid | {ident})
    assert is_exact_group(out, M)
    return out, n_cert, "repaired_closed"


class MorphismTransportLens:
    """Universal Orbit-Stabilizer Transport Quotient for ANY verified finite subgroup G <= S_M.
    - No regular-subgroup assumption; no centralizer construction needed.
    - Canonical gauge-invariant channel marginal likelihood over Y_j = Fix(G_{q_j})."""

    def __init__(self, G: Iterable[Tuple[int, ...]], M: int):
        self.M = M
        self.G = frozenset(G)
        assert is_exact_group(self.G, M)
        self.orbits: List[List[Tuple[int, int]]] = []
        self.reps: List[Tuple[int, int]] = []
        self.stabilizers: List[List[Tuple[int, ...]]] = []
        self.admissible: List[Tuple[int, ...]] = []
        self.pair_to_orb: Dict[Tuple[int, int], int] = {}
        self.transporter: Dict[Tuple[int, int], Tuple[int, ...]] = {}

        unseen = set(product(range(M), repeat=2))
        G_sorted = sorted(self.G)
        ident = tuple(range(M))
        while unseen:
            q0 = min(unseen)
            orb_idx = len(self.orbits)
            orb_map: Dict[Tuple[int, int], Tuple[int, ...]] = {}
            stab: List[Tuple[int, ...]] = []
            for g in G_sorted:
                q = (g[q0[0]], g[q0[1]])
                if q == q0:
                    stab.append(g)
                if q not in orb_map:
                    orb_map[q] = g
            orb_map[q0] = ident
            fix = tuple(z for z in range(M) if all(h[z] == z for h in stab))
            pts = sorted(orb_map.keys())
            unseen -= set(pts)
            self.orbits.append(pts)
            self.reps.append(q0)
            self.stabilizers.append(stab)
            self.admissible.append(fix)
            for q in pts:
                self.pair_to_orb[q] = orb_idx
                self.transporter[q] = orb_map[q]

        self.valid_deterministic = all(len(Y) > 0 for Y in self.admissible)

    def channel_marginal_loglik(
        self,
        obs: Sequence[Tuple[int, int, int]],
        eta: float,
    ) -> float:
        """Floating-point gauge-invariant marginal log-likelihood under symmetric channel K_eta."""
        if not self.valid_deterministic:
            return -math.inf
        M = self.M
        if M <= 1:
            return 0.0
        log_hit = math.log(max(1e-15, 1.0 - eta))
        log_miss = math.log(max(1e-15, eta / (M - 1))) if eta > 0 else -1e9
        by_orb: Dict[int, List[Tuple[Tuple[int, int], int]]] = defaultdict(list)
        for x, y, z in obs:
            q = (x, y)
            by_orb[self.pair_to_orb[q]].append((q, z))
        total = 0.0
        for j, items in by_orb.items():
            Y_j = self.admissible[j]
            log_prior = -math.log(len(Y_j))
            lps = []
            for a in Y_j:
                lp = log_prior
                for q, z in items:
                    pred = self.transporter[q][a]
                    lp += log_hit if z == pred else log_miss
                lps.append(lp)
            total += logsumexp(lps)
        return total

    def channel_marginal_fraction(
        self,
        obs: Sequence[Tuple[int, int, int]],
        eta: Fraction,
        custom_transporters: Optional[Dict[Tuple[int, int], Tuple[int, ...]]] = None,
    ) -> Fraction:
        """Exact Fraction gauge-invariant channel marginal likelihood (validates domain & channel)."""
        if not (Fraction(0) <= eta <= Fraction(1)):
            raise ValueError(f"eta out of [0,1]: {eta}")
        if not self.valid_deterministic:
            return Fraction(0)
        M = self.M
        if M < 1:
            raise ValueError(f"M must be >= 1, got {M}")
        for x, y, z in obs:
            if not (0 <= x < M and 0 <= y < M and 0 <= z < M):
                raise ValueError(f"observation {(x, y, z)} out of range 0..{M-1}")
        if M == 1:
            return Fraction(1)
        p_hit = Fraction(1) - eta
        p_miss = eta / Fraction(M - 1)
        trans = self.transporter if custom_transporters is None else custom_transporters
        by_orb: Dict[int, List[Tuple[Tuple[int, int], int]]] = defaultdict(list)
        for x, y, z in obs:
            q = (x, y)
            by_orb[self.pair_to_orb[q]].append((q, z))
        total = Fraction(1)
        for j, items in by_orb.items():
            Y_j = self.admissible[j]
            orb_p = Fraction(0)
            for a in Y_j:
                prod_p = Fraction(1)
                for q, z in items:
                    pred = trans[q][a]
                    prod_p *= p_hit if z == pred else p_miss
                orb_p += prod_p
            total *= orb_p / Fraction(len(Y_j))
        return total

    def fit_posterior_map(
        self,
        obs: Sequence[Tuple[int, int, int]],
        eta: float,
    ) -> Tuple[List[Optional[int]], Set[int]]:
        M = self.M
        log_hit = math.log(max(1e-15, 1.0 - eta))
        log_miss = math.log(max(1e-15, eta / max(1, M - 1))) if eta > 0 else -1e9
        by_orb: Dict[int, List[Tuple[Tuple[int, int], int]]] = defaultdict(list)
        for x, y, z in obs:
            q = (x, y)
            by_orb[self.pair_to_orb[q]].append((q, z))
        rep_map: List[Optional[int]] = [None] * len(self.orbits)
        seen_orbs: Set[int] = set()
        for j, items in by_orb.items():
            seen_orbs.add(j)
            Y_j = self.admissible[j]
            if not Y_j:
                continue
            best_a = max(
                Y_j,
                key=lambda a: (
                    sum(log_hit if z == self.transporter[q][a] else log_miss for q, z in items),
                    -a,
                ),
            )
            rep_map[j] = best_a
        return rep_map, seen_orbs

    def predict(self, q: Tuple[int, int], rep_map: Sequence[Optional[int]]) -> Optional[int]:
        j = self.pair_to_orb[q]
        a = rep_map[j]
        return None if a is None else self.transporter[q][a]


def channel_marginal_loglik_partition(
    obs: Sequence[Tuple[Any, int]],
    class_of: Callable[[Any], Any],
    K: int,
    eta: float,
) -> float:
    """Exact channel marginal log-likelihood for an identity-transport partition lens (uniform prior over K labels)."""
    if K <= 1:
        return 0.0
    log_hit = math.log(max(1e-15, 1.0 - eta))
    log_miss = math.log(max(1e-15, eta / (K - 1))) if eta > 0 else -1e9
    log_prior = -math.log(K)
    counts_by_c: Dict[Any, List[int]] = {}
    for q, z in obs:
        c = class_of(q)
        vec = counts_by_c.get(c)
        if vec is None:
            vec = [0] * K
            counts_by_c[c] = vec
        vec[z] += 1
    total = 0.0
    for vec in counts_by_c.values():
        n = sum(vec)
        lps = [log_prior + vec[a] * log_hit + (n - vec[a]) * log_miss for a in range(K)]
        total += logsumexp(lps)
    return total


def noisy_sample_sym(true_val: int, K: int, eta: float, rng: random.Random) -> int:
    """Explicit symmetric depolarization channel: redraws uniformly from the K-1 wrong symbols w.p. eta."""
    if K <= 1 or eta <= 0.0 or rng.random() >= eta:
        return true_val
    r = rng.randrange(K - 1)
    return r if r < true_val else r + 1


# ==============================================================================
# PART 1: CANONICAL FINITE-GROUP & NON-ALGEBRAIC TABLE CONSTRUCTORS
# ==============================================================================

def build_s4_edge_suite() -> Dict[str, Any]:
    E = tuple(combinations(range(4), 2))
    M = 6
    G_S4 = frozenset(
        tuple(E.index(tuple(sorted((g[x], g[y])))) for x, y in E)
        for g in permutations(range(4))
    )
    comp_idx = [E.index(tuple(sorted({0, 1, 2, 3} - set(e)))) for e in E]

    def op1(x: int, y: int) -> int:
        X, Y = set(E[x]), set(E[y])
        return E.index(tuple(sorted(X ^ Y))) if len(X & Y) == 1 else x

    def op2(x: int, y: int) -> int:
        X, Y = set(E[x]), set(E[y])
        if x == y:
            return comp_idx[x]
        if len(X & Y) == 1:
            return comp_idx[E.index(tuple(sorted(X ^ Y)))]
        return y

    tab1 = [[op1(x, y) for y in range(M)] for x in range(M)]
    tab2 = [[op2(x, y) for y in range(M)] for x in range(M)]
    subs = enumerate_all_subgroups(G_S4, M)
    D4_sub = [H for H in subs if len(H) == 8][0]
    lens_d4 = MorphismTransportLens(D4_sub, M)
    rng = random.Random(42)
    tab_d4 = None
    for _ in range(500):
        cand = [[-1] * M for _ in range(M)]
        for j, q0 in enumerate(lens_d4.reps):
            z0 = rng.choice(lens_d4.admissible[j])
            for g in D4_sub:
                cand[g[q0[0]]][g[q0[1]]] = g[z0]
        if sum(cand[x][y] == tab1[x][y] for x in range(M) for y in range(M)) == 0:
            if exact_diag_automorphisms(cand, M) == D4_sub:
                tab_d4 = cand
                break
    assert tab_d4 is not None
    return {
        "M": M, "edges": E, "G_S4": G_S4, "D4_sub": D4_sub, "subs_S4": subs,
        "tab_s4_1": tab1, "tab_s4_2": tab2, "tab_s4_d4": tab_d4,
    }


def gf8_mul(a: int, b: int) -> int:
    p = 0
    while b:
        if b & 1:
            p ^= a
        b >>= 1
        a <<= 1
        if a & 8:
            a ^= 0b1011
    return p


def build_gf8_suite() -> Dict[str, Any]:
    M = 8
    tab_lin1 = [[x ^ gf8_mul(2, x ^ y) for y in range(M)] for x in range(M)]
    tab_lin2 = [[x ^ gf8_mul(3, x ^ y) for y in range(M)] for x in range(M)]
    G_agl = exact_diag_automorphisms(tab_lin1, M)
    subs_agl = enumerate_all_subgroups(G_agl, M)
    C2_3 = frozenset(tuple(x ^ b for x in range(M)) for b in range(M))
    assert len(G_agl) == 56 and C2_3 in subs_agl

    # Find a non-GF(8)-scalar-affine complete mapping of C2^3 (all 384 are F2-affine; verified in Module 1!)
    # with 0/64 overlap with tab_lin1, exact Aut_diag == C2^3, and 4 distinct XOR differences.
    rng = random.Random(101)
    f_nonscalar = None
    tab_nonscalar = None
    for _ in range(5000):
        f = list(range(M))
        rng.shuffle(f)
        if len({f[d] ^ d for d in range(M)}) != M:
            continue
        if any(f[d] == gf8_mul(2, d) for d in range(M)):
            continue
        if len({f[d] ^ gf8_mul(2, d) for d in range(M)}) < 4:
            continue
        cand = [[x ^ f[x ^ y] for y in range(M)] for x in range(M)]
        if exact_diag_automorphisms(cand, M) == C2_3:
            f_nonscalar = tuple(f)
            tab_nonscalar = cand
            break
    assert f_nonscalar is not None and tab_nonscalar is not None
    return {
        "M": M, "G_agl": G_agl, "C2_3": C2_3, "subs_agl": subs_agl,
        "tab_lin1": tab_lin1, "tab_lin2": tab_lin2,
        "f_nonscalar": f_nonscalar, "tab_nonscalar": tab_nonscalar,
    }


def d4_mul(a: int, b: int) -> int:
    sa, ra = a // 4, a % 4
    sb, rb = b // 4, b % 4
    if sb == 0:
        return 4 * sa + ((ra + rb) % 4)
    return 4 * (sa ^ 1) + ((rb - ra) % 4)


def d4_inv(a: int) -> int:
    return (-a) % 4 if a < 4 else a


def build_d4_suite() -> Dict[str, Any]:
    M = 8
    G_D4 = frozenset(tuple(d4_mul(g, x) for x in range(M)) for g in range(M))
    f1 = (0, 2, 3, 6, 7, 1, 4, 5)
    f2 = (1, 3, 5, 7, 4, 6, 0, 2)
    tab1 = [[d4_mul(x, f1[d4_mul(d4_inv(x), y)]) for y in range(M)] for x in range(M)]
    tab2 = [[d4_mul(x, f2[d4_mul(d4_inv(x), y)]) for y in range(M)] for x in range(M)]
    assert exact_diag_automorphisms(tab1, M) == G_D4
    assert exact_diag_automorphisms(tab2, M) == G_D4
    assert sum(tab1[x][y] == tab2[x][y] for x in range(M) for y in range(M)) == 0
    return {
        "M": M, "G_D4": G_D4, "subs_D4": enumerate_all_subgroups(G_D4, M),
        "f1": f1, "f2": f2, "tab1": tab1, "tab2": tab2,
    }


def build_z9_suite() -> Dict[str, Any]:
    M = 9
    T9 = frozenset(tuple((x + b) % M for x in range(M)) for b in range(M))
    tab_lin = [[(x + 2 * (y - x)) % M for y in range(M)] for x in range(M)]
    f_s1 = (0, 2, 4, 7, 1, 8, 5, 3, 6)
    f_s2 = (5, 8, 2, 0, 6, 4, 7, 1, 3)
    tab_nl1 = [[(x + f_s1[(y - x) % M]) % M for y in range(M)] for x in range(M)]
    tab_nl2 = [[(x + f_s2[(y - x) % M]) % M for y in range(M)] for x in range(M)]
    G_lin = exact_diag_automorphisms(tab_lin, M)
    subs_lin = enumerate_all_subgroups(G_lin, M)
    assert len(G_lin) == 54 and T9 in subs_lin
    assert exact_diag_automorphisms(tab_nl1, M) == T9
    assert exact_diag_automorphisms(tab_nl2, M) == T9

    row_p = [0, 3, 1, 7, 2, 8, 5, 4, 6]
    col_p = [2, 0, 5, 1, 8, 4, 7, 6, 3]
    tab_symfree = [[tab_nl1[row_p[x]][col_p[y]] for y in range(M)] for x in range(M)]
    assert exact_diag_automorphisms(tab_symfree, M) == frozenset([tuple(range(M))])
    for x in range(M):
        assert len(set(tab_symfree[x])) == M and len({tab_symfree[r][x] for r in range(M)}) == M
    return {
        "M": M, "T9": T9, "G_lin": G_lin, "subs_lin": subs_lin,
        "f_s1": f_s1, "f_s2": f_s2, "tab_lin": tab_lin,
        "tab_nl1": tab_nl1, "tab_nl2": tab_nl2, "tab_symfree": tab_symfree,
    }


def permute_table(tab: Sequence[Sequence[int]], pi: Sequence[int]) -> List[List[int]]:
    M = len(tab)
    inv = invert_perm(tuple(pi))
    return [[pi[tab[inv[x]][inv[y]]] for y in range(M)] for x in range(M)]


def build_endogenous_predicates(R_tab: Sequence[Sequence[int]], M: int, K: int) -> List[Tuple[str, List[List[int]]]]:
    """Build 16 purely R-endogenous, entity-relabeling-invariant binary predicates from a K-color table R."""
    two_hop = {}
    for a in range(K):
        for b in range(K):
            two_hop[(a, b)] = [
                [sum(1 for z in range(M) if R_tab[x][z] == a and R_tab[z][y] == b) for y in range(M)]
                for x in range(M)
            ]
    preds: List[Tuple[str, List[List[int]]]] = []
    for name, sset in [("conv_01", {0, 1}), ("conv_02", {0, 2}), ("conv_03", {0, 3})]:
        preds.append((name, [[1 if R_tab[y][x] in sset else 0 for y in range(M)] for x in range(M)]))
    for name, sset in [("diagx_01", {0, 1}), ("diagx_02", {0, 2}), ("diagx_03", {0, 3})]:
        preds.append((name, [[1 if R_tab[x][x] in sset else 0 for y in range(M)] for x in range(M)]))
    for name, sset in [("diagy_01", {0, 1}), ("diagy_02", {0, 2}), ("diagy_03", {0, 3})]:
        preds.append((name, [[1 if R_tab[y][y] in sset else 0 for y in range(M)] for x in range(M)]))
    preds.append(("diag_eq", [[1 if R_tab[x][x] == R_tab[y][y] else 0 for y in range(M)] for x in range(M)]))
    for (a, b) in [(0, 0), (0, 1), (1, 0), (1, 2), (2, 3), (3, 1)]:
        mat = two_hop[(a, b)]
        preds.append((f"hop_{a}{b}_ge1", [[1 if mat[x][y] >= 1 else 0 for y in range(M)] for x in range(M)]))
    assert len(preds) == 16
    return preds


def build_asymmetric_fiber_world() -> Dict[str, Any]:
    """12-entity balanced 4-color asymmetric relation R1 (strict & color-permuting |Aut|=1)
    + orthogonal balanced 4-color R1_orth + endogenous predicate libraries for EACH."""
    M, K = 12, 4

    def gf4_mul(a: int, b: int) -> int:
        return [[0, 0, 0, 0], [0, 1, 2, 3], [0, 2, 3, 1], [0, 3, 1, 2]][a][b]

    R1 = [[((i // 3) ^ gf4_mul(2, j // 3)) for j in range(M)] for i in range(M)]
    rng = random.Random(12345)
    for _ in range(800):
        r1, r2 = rng.sample(range(M), 2)
        c1, c2 = rng.sample(range(M), 2)
        a, b = R1[r1][c1], R1[r1][c2]
        if a != b and R1[r2][c2] == a and R1[r2][c1] == b:
            R1[r1][c1], R1[r1][c2], R1[r2][c1], R1[r2][c2] = b, a, a, b

    R1_orth = [[((i // 3) ^ gf4_mul(3, j // 3)) for j in range(M)] for i in range(M)]
    rng_o = random.Random(54321)
    for _ in range(600):
        r1, r2 = rng_o.sample(range(M), 2)
        c1, c2 = rng_o.sample(range(M), 2)
        a, b = R1_orth[r1][c1], R1_orth[r1][c2]
        if a != b and R1_orth[r2][c2] == a and R1_orth[r2][c1] == b:
            R1_orth[r1][c1], R1_orth[r1][c2], R1_orth[r2][c1], R1_orth[r2][c2] = b, a, a, b

    def cross_loss(T: List[List[int]]) -> int:
        cnt = [[0] * 4 for _ in range(4)]
        for i in range(M):
            for j in range(M):
                cnt[R1[i][j]][T[i][j]] += 1
        return sum((cnt[a][b] - 9) ** 2 for a in range(4) for b in range(4))

    cur_loss = cross_loss(R1_orth)
    for _ in range(6000):
        if cur_loss == 0:
            break
        r1, r2 = rng_o.sample(range(M), 2)
        c1, c2 = rng_o.sample(range(M), 2)
        a, b = R1_orth[r1][c1], R1_orth[r1][c2]
        if a != b and R1_orth[r2][c2] == a and R1_orth[r2][c1] == b:
            R1_orth[r1][c1], R1_orth[r1][c2], R1_orth[r2][c1], R1_orth[r2][c2] = b, a, a, b
            nl = cross_loss(R1_orth)
            if nl <= cur_loss:
                cur_loss = nl
            else:
                R1_orth[r1][c1], R1_orth[r1][c2], R1_orth[r2][c1], R1_orth[r2][c2] = a, b, b, a
    assert cur_loss == 0
    for i in range(M):
        assert sorted(Counter(R1[i]).values()) == [3, 3, 3, 3]
        assert sorted(Counter(R1[r][i] for r in range(M)).values()) == [3, 3, 3, 3]
        assert sorted(Counter(R1_orth[i]).values()) == [3, 3, 3, 3]
        assert sorted(Counter(R1_orth[r][i] for r in range(M)).values()) == [3, 3, 3, 3]

    return {
        "M": M, "K": K, "W": 6,
        "R1": R1, "R1_orth": R1_orth,
        "predicates_R1": build_endogenous_predicates(R1, M, K),
        "predicates_R1_orth": build_endogenous_predicates(R1_orth, M, K),
    }


def count_weak_color_auts(tab: Sequence[Sequence[int]], M: int, K: int = 4) -> Tuple[int, int]:
    strict, weak = 0, 0
    ident_c = tuple(range(K))
    for perm_c in permutations(range(K)):
        used = [False] * M
        g = [-1] * M
        found = 0

        def dfs(pos: int) -> None:
            nonlocal found
            if pos == M:
                found += 1
                return
            for cand in range(M):
                if used[cand] or tab[cand][cand] != perm_c[tab[pos][pos]]:
                    continue
                ok = True
                for x in range(pos):
                    if tab[g[x]][cand] != perm_c[tab[x][pos]] or tab[cand][g[x]] != perm_c[tab[pos][x]]:
                        ok = False
                        break
                if ok:
                    g[pos] = cand
                    used[cand] = True
                    dfs(pos + 1)
                    g[pos] = -1
                    used[cand] = False

        dfs(0)
        weak += found
        if perm_c == ident_c:
            strict = found
    return strict, weak


# ==============================================================================
# MODULE 1: EXACT FRACTION & ALGEBRAIC FIXTURE VERIFICATION (THEOREMS 50.1-50.3)
# ==============================================================================

def run_module_1() -> Dict[str, Any]:
    print("=" * 78)
    print("MODULE 1: EXACT FRACTION & ALGEBRAIC FIXTURE CHECKS OF THEOREMS 50.1 - 50.3")
    print("=" * 78)

    s4 = build_s4_edge_suite()
    gf8 = build_gf8_suite()
    d4 = build_d4_suite()
    z9 = build_z9_suite()
    fib = build_asymmetric_fiber_world()

    # [1A] Theorem 50.1
    print("\n[1A] Theorem 50.1: Universal Orbit-Stabilizer Transport, Gauge Invariance & Channel Sign Law")
    lens_s4 = MorphismTransportLens(s4["G_S4"], 6)
    s4_regs = [H for H in s4["subs_S4"] if len(H) == 6 and len({h[0] for h in H}) == 6]
    assert len(s4_regs) == 0
    s4_orbs_desc = [(len(O), len(H), len(Y)) for O, H, Y in zip(lens_s4.orbits, lens_s4.stabilizers, lens_s4.admissible)]
    assert s4_orbs_desc == [(6, 4, 2), (24, 1, 6), (6, 4, 2)]
    assert math.prod(len(Y) for Y in lens_s4.admissible) == 24
    print(f"  S4 on 6 edges of K4 : |G|=24, regular subgroups=0, |Sub|=30, pair-orbits={s4_orbs_desc}, equivariant maps=24")
    print(f"  S4 -> D4 broken tab : exact |Aut_diag|={len(exact_diag_automorphisms(s4['tab_s4_d4'], 6))}, overlap with op1=0/36")

    lens_gf8 = MorphismTransportLens(gf8["G_agl"], 8)
    gf8_orbs_desc = [(len(O), len(H), len(Y)) for O, H, Y in zip(lens_gf8.orbits, lens_gf8.stabilizers, lens_gf8.admissible)]
    assert gf8_orbs_desc == [(8, 7, 1), (56, 1, 8)]
    gf8_regs = [H for H in gf8["subs_agl"] if len(H) == 8 and len({h[0] for h in H}) == 8]
    assert len(gf8_regs) == 1 and gf8_regs[0] == gf8["C2_3"]
    # Verify algebraic fact: all 384 complete mappings of C2^3 are F2-affine (0 non-F2-affine)!
    cmaps_c23 = [p for p in permutations(range(8)) if len({p[d] ^ d for d in range(8)}) == 8]
    assert len(cmaps_c23) == 384
    n_f2_aff = sum(
        all((p[a ^ b] ^ p[0]) == ((p[a] ^ p[0]) ^ (p[b] ^ p[0])) for a in range(8) for b in range(8))
        for p in cmaps_c23
    )
    assert n_f2_aff == 384
    print(f"  GF(8) AGL(1,8)      : |G|=56, |Sub|={len(gf8['subs_agl'])}, unique regular subgroup=C2^3 (rank 3), pair-orbits={gf8_orbs_desc}")
    print(f"  C2^3 complete maps  : 384/384 F2-affine (0 non-F2-affine); target f={gf8['f_nonscalar']} non-GF(8)-scalar, |Aut_diag|=8 (=C2^3), overlap=0/64")

    z9_regs = [H for H in z9["subs_lin"] if len(H) == 9 and len({h[0] for h in H}) == 9]
    assert len(z9_regs) == 3 and z9["T9"] in z9_regs
    print(f"  Z9_lin affine group : |G|=54, |Sub|={len(z9['subs_lin'])}, regular order-9 subgroups={len(z9_regs)} (T9 in Sub)")

    # Exact correspondence to Study 49 Centralizer Quotient on D4
    lens_d4 = MorphismTransportLens(d4["G_D4"], 8)
    rep_d4, _ = lens_d4.fit_posterior_map([(x, y, d4["tab1"][x][y]) for x in range(8) for y in range(8)], eta=0.05)
    for x in range(8):
        for y in range(8):
            assert lens_d4.predict((x, y), rep_d4) == d4_mul(x, d4["f1"][d4_mul(d4_inv(x), y)]) == d4["tab1"][x][y]
    print("  Regular correspondence: Orbit-Stabilizer transport == Study 49 Centralizer Quotient on 64/64 D4 cells (exact)")

    # Exact Fraction gauge-invariance check on S4 (nontrivial stabilizers)
    rng_g = random.Random(77)
    alt_trans = {}
    for j, q0 in enumerate(lens_s4.reps):
        stab = lens_s4.stabilizers[j]
        for q in lens_s4.orbits[j]:
            h = rng_g.choice(stab)
            alt_trans[q] = compose(lens_s4.transporter[q], h)
            assert (alt_trans[q][q0[0]], alt_trans[q][q0[1]]) == q
    sample_obs_s4 = [(0, 0, 0), (1, 1, 1), (0, 1, 2), (2, 3, 5), (0, 5, 0), (1, 4, 2)]
    p_canon = lens_s4.channel_marginal_fraction(sample_obs_s4, Fraction(1, 20))
    p_alt = lens_s4.channel_marginal_fraction(sample_obs_s4, Fraction(1, 20), custom_transporters=alt_trans)
    assert p_canon == p_alt and p_canon > 0
    print(f"  Gauge invariance (S4 nontrivial stabilizers, Fraction): p_canon - p_alt = {p_canon - p_alt} (EXACT 0!)")

    # 2-sample sign law (informative eta < 1-1/M & uninformative boundary eta = 1-1/M) + stabilizer support + Gibbs check
    for M_val, eta_f in [(6, Fraction(1, 20)), (8, Fraction(1, 20)), (9, Fraction(2, 5))]:
        p_hit = Fraction(1) - eta_f
        p_miss = eta_f / Fraction(M_val - 1)
        assert (p_hit + Fraction(M_val - 1) * p_miss) / Fraction(M_val) == Fraction(1, M_val)
        p_agree = (p_hit ** 2 + Fraction(M_val - 1) * p_miss ** 2) / Fraction(M_val)
        p_dis = (2 * p_hit * p_miss + Fraction(M_val - 2) * p_miss ** 2) / Fraction(M_val)
        assert p_agree > Fraction(1, M_val * M_val) > p_dis
    # Uninformative channel boundary eta = (M-1)/M => p_hit == p_miss == 1/M => strict inequality collapses to equality
    for M_val in (3, 6, 9):
        eta_u = Fraction(M_val - 1, M_val)
        ph_u, pm_u = Fraction(1) - eta_u, eta_u / Fraction(M_val - 1)
        assert (ph_u ** 2 + Fraction(M_val - 1) * pm_u ** 2) / Fraction(M_val) == Fraction(1, M_val * M_val)
        assert (2 * ph_u * pm_u + Fraction(M_val - 2) * pm_u ** 2) / Fraction(M_val) == Fraction(1, M_val * M_val)
    p_in_fix = lens_s4.channel_marginal_fraction([(0, 0, 0)], Fraction(1, 20))
    p_out_fix = lens_s4.channel_marginal_fraction([(0, 0, 1)], Fraction(1, 20))
    assert p_in_fix > Fraction(1, 6) > p_out_fix
    e3 = Fraction(1, 10)
    ph3, pm3 = Fraction(1) - e3, e3 / Fraction(2)
    bf_ag = ((ph3 ** 2 + 2 * pm3 ** 2) / Fraction(3)) * Fraction(9)
    bf_di = ((2 * ph3 * pm3 + pm3 ** 2) / Fraction(3)) * Fraction(9)
    e_bf = Fraction(1, 3) * bf_ag + Fraction(2, 3) * bf_di
    e_log_bf = (1.0 / 3.0) * math.log(float(bf_ag)) + (2.0 / 3.0) * math.log(float(bf_di))
    assert e_bf == Fraction(1) and e_log_bf < 0.0
    print("  2-sample channel sign law (Fraction, Y=Sigma): informative agree > 1/M^2 > disagree; uninformative eta=(M-1)/M exact equality PASSED")
    print(f"  Stabilizer support (S4 diag, |Fix|=2): in-Fix={float(p_in_fix):.4f} > 1/6 > out-Fix={float(p_out_fix):.4f}")
    print(f"  Uniform-null BF (M=3, n=2): exact Fraction E_H0[BF]={e_bf}, float E_H0[log BF]={e_log_bf:.6f} (<0, Gibbs)")

    # [1B] Theorem 50.2 — Explicit Generative Joint-Transcript Enumeration (excluding Module 2's bijective f_w!)
    print("\n[1B] Theorem 50.2: Joint-Prior Epistemic Blindness (TV=0), Klein-4 Counterexample, & Gift II")
    # 2 classes C0={p0,p1}, C1={q0,q1}, K=2 labels; policy samples 1 fixed point per class (p0, q0):
    # Intact prior: independent uniform labels (a0, a1) in {0,1}^2 -> transcript (a0, a1)
    # Split prior:  each class splits into 2 halves with independent uniform labels (a00, a01, a10, a11) in {0,1}^4 -> transcript (a00, a10)
    p_intact_tr: Dict[Tuple[int, int], Fraction] = defaultdict(Fraction)
    for a0, a1 in product((0, 1), repeat=2):
        p_intact_tr[(a0, a1)] += Fraction(1, 4)
    p_split_tr: Dict[Tuple[int, int], Fraction] = defaultdict(Fraction)
    for a00, a01, a10, a11 in product((0, 1), repeat=4):
        p_split_tr[(a00, a10)] += Fraction(1, 16)
    all_keys_tr = set(p_intact_tr.keys()) | set(p_split_tr.keys())
    tv_joint = sum(abs(p_intact_tr[k] - p_split_tr[k]) for k in all_keys_tr) / Fraction(2)
    assert tv_joint == Fraction(0)

    # Randomized 1-query-per-class policy on single class C={0,1} vs FIXED intact (0,0) vs FIXED split (0,1):
    p_rand_intact: Dict[Tuple[int, int], Fraction] = defaultdict(Fraction)
    p_rand_split: Dict[Tuple[int, int], Fraction] = defaultdict(Fraction)
    for q_pt in (0, 1):
        p_rand_intact[(q_pt, 0)] += Fraction(1, 2)
        p_rand_split[(q_pt, q_pt)] += Fraction(1, 2)
    all_keys_r = set(p_rand_intact.keys()) | set(p_rand_split.keys())
    tv_rand_fixed = sum(abs(p_rand_intact[k] - p_rand_split[k]) for k in all_keys_r) / Fraction(2)
    assert tv_rand_fixed == Fraction(1, 2)
    print(f"  Epistemic Blindness (generative Fraction): indep-uniform joint-prior 1/class TV={tv_joint} | rand 1/class vs fixed split TV={tv_rand_fixed}")

    s_aut, w_aut = count_weak_color_auts(fib["R1"], 12, 4)
    assert s_aut == 1 and w_aut == 1
    print(f"  Module 2 fixed 12x12 R1: strict |Aut|={s_aut}, weak color-permuting |Aut|={w_aut} (exact I(Z;X,W)=I(Z;Y,W)=0 on N1)")

    # Klein-4 non-regular 2-missing-orbit counterexample
    G_k4 = [(0, 1, 2, 3), (0, 2, 1, 3)]
    k4_a = [[x ^ y for y in range(4)] for x in range(4)]
    k4_b = [row[:] for row in k4_a]
    for x in (1, 2):
        for y in (1, 2):
            k4_b[x][y] = 3 - k4_b[x][y]
    for tab in (k4_a, k4_b):
        for x in range(4):
            assert len(set(tab[x])) == 4 and len({tab[r][x] for r in range(4)}) == 4
        for g in G_k4:
            for x in range(4):
                for y in range(4):
                    assert g[tab[x][y]] == tab[g[x]][g[y]]
    lens_k4 = MorphismTransportLens(G_k4, 4)
    diff_orbs = {lens_k4.pair_to_orb[(x, y)] for x in range(4) for y in range(4) if k4_a[x][y] != k4_b[x][y]}
    assert len(diff_orbs) == 2
    print(f"  Klein-4 non-regular 2-orbit counterexample: |G|=2, Latin & G-equivariant pair differs on exactly {len(diff_orbs)} orbits")

    # Regular Z9 complete mappings (2025): k<=2 unique; assert witness in fits & exact fit counts!
    cmaps_z9 = [p for p in permutations(range(9)) if len({(p[d] - d) % 9 for d in range(9)}) == 9]
    assert len(cmaps_z9) == 2025
    for omit in combinations(range(9), 2):
        keep = [d for d in range(9) if d not in omit]
        assert len({tuple(p[d] for d in keep) for p in cmaps_z9}) == 2025
    for omit_name, base_f, omit, exp_cnt in [
        ("Study49 S2 (0,3,4)", z9["f_s2"], (0, 3, 4), 2),
        ("Triple (0,3,6)", (0, 5, 1, 6, 2, 7, 3, 8, 4), (0, 3, 6), 3),
    ]:
        keep = [d for d in range(9) if d not in omit]
        fits = [p for p in cmaps_z9 if all(p[d] == base_f[d] for d in keep)]
        assert len(fits) == exp_cnt and base_f in fits
        for q_orb in omit:
            assert len({p[q_orb] for p in fits}) == exp_cnt
        print(f"  Z9 regular Gift II {omit_name}: exact {len(fits)} completions (witness in fits); ANY 1 of {omit} separates all {exp_cnt}")

    # [1C] Theorem 50.3 — Generative Fraction verification (both informative & flipped channel branches!)
    print("\n[1C] Theorem 50.3: Three-Scene Clock Fractions, Generative Conditional Bound, & Correlated Boundary")
    confs = [Fraction(2 ** k, 2 ** k + 1) for k in (1, 2, 3)]
    assert confs == [Fraction(2, 3), Fraction(4, 5), Fraction(8, 9)]
    eps = Fraction(1, 100)
    decays = {W: (Fraction(1) + (Fraction(1) - 2 * eps) ** W) / Fraction(2) for W in (0, 10, 50)}
    print(f"  Three scenes (Fraction): silence/replay=1/2, confirm(1,2,3)={[str(c) for c in confs]}, decay(0,10,50)={[round(float(decays[w]), 4) for w in (0, 10, 50)]}")

    for eta_ck, branch_lbl in [(Fraction(1, 10), "informative"), (Fraction(9, 10), "flipped")]:
        M_ck, lam_f, g_ck = 3, Fraction(1, 5), 5
        p_hit_c = Fraction(1) - eta_ck
        p_miss_c = eta_ck / Fraction(M_ck - 1)
        a_cap = max(p_hit_c, p_miss_c)
        p_no_ref = (Fraction(1) - lam_f) ** g_ck
        target_sym = 0
        # Adversarial maximizing no-refresh clean label: target_sym if p_hit >= p_miss else a wrong label (1)
        adv_clean = target_sym if p_hit_c >= p_miss_c else 1
        gen_hit_prob = Fraction(0)
        for refreshed, br_p in [(True, Fraction(1) - p_no_ref), (False, p_no_ref)]:
            for clean_m2 in range(M_ck):
                p_m2 = Fraction(1, M_ck) if refreshed else (Fraction(1) if clean_m2 == adv_clean else Fraction(0))
                for z_obs in range(M_ck):
                    p_z = p_hit_c if z_obs == clean_m2 else p_miss_c
                    if z_obs == target_sym:
                        gen_hit_prob += br_p * p_m2 * p_z
        formula_bound = Fraction(1, M_ck) + p_no_ref * (a_cap - Fraction(1, M_ck))
        assert gen_hit_prob == formula_bound
        print(f"  Generative conditional bound ({branch_lbl}, M=3,lam=1/5,eta={eta_ck},g=5): exact={gen_hit_prob}={float(gen_hit_prob):.6f} == bound")

    # Generative Fraction verification of Hallway's epoch-shared shift noise scope boundary
    M_sh, K_sh, eta_sh, lr_sh, gap_sh = 9, 3, Fraction(2, 5), Fraction(1, 25), 75
    H_sh = (0, 3, 6)
    p_same_gen = Fraction(0)
    for x, y, h, u in product(range(M_sh), range(M_sh), H_sh, range(M_sh)):
        nu = (Fraction(1) - eta_sh) if u == 0 else eta_sh / Fraction(M_sh - 1)
        mass = nu / Fraction(M_sh * M_sh * K_sh)
        f_xy = (x + 5 * (y - x)) % M_sh
        z = (f_xy + h) % M_sh
        f_shift = ((x + u) + 5 * ((y + u) - (x + u))) % M_sh
        if (z + u) % M_sh == f_shift:
            p_same_gen += mass
    p_life_gen = ((Fraction(1) - lr_sh) ** 2) * p_same_gen + (Fraction(1) - (Fraction(1) - lr_sh) ** 2) / Fraction(M_sh)
    a_c, b_c = Fraction(1) - eta_sh, eta_sh / Fraction(M_sh - 1)
    r_c = b_c + (a_c - b_c) / Fraction(K_sh)
    ub_indep = r_c + ((Fraction(1) - lr_sh) ** gap_sh) * (a_c - r_c)
    assert p_life_gen == Fraction(1777, 5625) and p_life_gen > ub_indep
    print(f"  Generative correlated-channel boundary: shared-shift {p_life_gen}={float(p_life_gen):.6f} > indep bound {float(ub_indep):.6f}")
    print("\n[MODULE 1 SUMMARY] All exact Fraction & algebraic fixture checks PASSED (0 discrepancies).")
    return {"s4": s4, "gf8": gf8, "d4": d4, "z9": z9, "fib": fib, "cmaps_z9": cmaps_z9}


# ==============================================================================
# MODULE 2 (FLAGSHIP): NON-ALGEBRAIC SYMMETRY-FREE FIBER WORLDS (|Aut|=1)
#   — SHARED HELD-OUT ENDPOINT, 2x2 ACTIVE/STRUCT ABLATION, PARTITION RECOVERY
# ==============================================================================

def build_m2_world_table(
    fib: Dict[str, Any],
    regime: str,
    rng: random.Random,
    split_frac: float = 0.5,
) -> Dict[str, Any]:
    M, K, W = fib["M"], fib["K"], fib["W"]
    R1 = fib["R1"]
    R1_orth = fib["R1_orth"]
    preds = fib["predicates_R1"]

    f_w = []
    for _ in range(W):
        perm = list(range(K))
        rng.shuffle(perm)
        f_w.append(perm)

    tab = [[[0] * W for _ in range(M)] for _ in range(M)]
    split_c: Optional[int] = None
    split_pred_idx: Optional[int] = None
    split_mask: Optional[List[List[int]]] = None
    realized_max_ag = float("nan")

    if regime == "N1_intact":
        for x in range(M):
            for y in range(M):
                c = R1[x][y]
                for w in range(W):
                    tab[x][y][w] = f_w[w][c]
    elif regime == "N3_destroy":
        for x in range(M):
            for y in range(M):
                c = R1_orth[x][y]
                for w in range(W):
                    tab[x][y][w] = f_w[w][c]
    elif regime == "N2_structured":
        split_c = rng.randrange(K)
        c_pairs = [(x, y) for x in range(M) for y in range(M) if R1[x][y] == split_c]
        good_preds = [idx for idx, (_, pmat) in enumerate(preds) if 10 <= sum(pmat[x][y] for x, y in c_pairs) <= 26]
        split_pred_idx = rng.choice(good_preds)
        split_mask = preds[split_pred_idx][1]
        deltas = [rng.choice([1, 2, 3]) for _ in range(W)]
        for x in range(M):
            for y in range(M):
                c = R1[x][y]
                for w in range(W):
                    base = f_w[w][c]
                    tab[x][y][w] = (base + deltas[w]) % K if (c == split_c and split_mask[x][y] == 1) else base
    elif regime == "N2_unstruct":
        split_c = rng.randrange(K)
        c_pairs = [(x, y) for x in range(M) for y in range(M) if R1[x][y] == split_c]
        n_alt = max(2, min(len(c_pairs) - 2, int(round(len(c_pairs) * split_frac))))
        best_mask = None
        best_max_corr = 2.0
        for _ in range(40):
            chosen = set(rng.sample(c_pairs, n_alt))
            max_ag = max(
                max(
                    sum((1 if (x, y) in chosen else 0) == pmat[x][y] for x, y in c_pairs) / len(c_pairs),
                    sum((1 if (x, y) in chosen else 0) != pmat[x][y] for x, y in c_pairs) / len(c_pairs),
                )
                for _, pmat in preds
            )
            if max_ag < best_max_corr:
                best_max_corr = max_ag
                best_mask = chosen
            if best_max_corr <= 0.65:
                break
        realized_max_ag = best_max_corr
        split_mask = [[1 if (x, y) in best_mask else 0 for y in range(M)] for x in range(M)]
        deltas = [rng.choice([1, 2, 3]) for _ in range(W)]
        for x in range(M):
            for y in range(M):
                c = R1[x][y]
                for w in range(W):
                    base = f_w[w][c]
                    tab[x][y][w] = (base + deltas[w]) % K if (c == split_c and split_mask[x][y] == 1) else base
    else:
        raise ValueError(regime)

    # Preassign SHARED WITHHELD PAIRS (6 entire (x,y) pairs per R1-fiber = 24 pairs x 6 w = 144 shared held-out cells)
    # NO policy may query any cell in withheld_pairs!
    withheld_pairs: Set[Tuple[int, int]] = set()
    for c in range(K):
        c_ps = [(x, y) for x in range(M) for y in range(M) if R1[x][y] == c]
        withheld_pairs.update(rng.sample(c_ps, 6))

    realized_split_frac = float("nan")
    if split_c is not None and split_mask is not None:
        c_all = [(x, y) for x in range(M) for y in range(M) if R1[x][y] == split_c]
        realized_split_frac = sum(split_mask[x][y] for x, y in c_all) / len(c_all)

    return {
        "tab": tab,
        "split_c": split_c,
        "split_pred_idx": split_pred_idx,
        "split_mask": split_mask,
        "realized_max_ag": realized_max_ag,
        "realized_split_frac": realized_split_frac,
        "withheld_pairs": withheld_pairs,
    }


def compute_exact_pairwise_mi(tab: List[List[List[int]]], M: int, W: int, K: int) -> Tuple[float, float]:
    total = M * M * W
    z_cnt = Counter(tab[x][y][w] for x in range(M) for y in range(M) for w in range(W))
    hz = -sum((v / total) * math.log2(v / total) for v in z_cnt.values() if v > 0)
    hxw = sum(
        -sum((v / M) * math.log2(v / M) for v in Counter(tab[x][y][w] for y in range(M)).values() if v > 0) / (M * W)
        for x in range(M) for w in range(W)
    )
    hyw = sum(
        -sum((v / M) * math.log2(v / M) for v in Counter(tab[x][y][w] for x in range(M)).values() if v > 0) / (M * W)
        for y in range(M) for w in range(W)
    )
    return max(0.0, hz - hxw), max(0.0, hz - hyw)


def canonicalize_fiber_predicates(
    predicates: Sequence[Tuple[str, List[List[int]]]],
    ordered_fiber_pairs: Sequence[Tuple[int, int]],
    M: int,
) -> List[Tuple[Tuple[int, ...], List[List[int]]]]:
    """Canonicalize each binary predicate on a fixed sorted fiber domain by anchoring min(fiber_pairs) -> 0,
    deduplicate queryable-equivalent partitions using a deterministic full-matrix tie-break, and sort canonically.
    Strictly invariant to complementing any subset of predicates AND to library ordering on ALL M^2 cells."""
    anchor_x, anchor_y = ordered_fiber_pairs[0]
    seen: Dict[Tuple[int, ...], Tuple[Tuple[int, ...], List[List[int]]]] = {}
    for _, pmat in predicates:
        flip = (pmat[anchor_x][anchor_y] == 1)
        cmat = [[(1 - pmat[x][y]) if flip else pmat[x][y] for y in range(M)] for x in range(M)]
        key = tuple(cmat[x][y] for x, y in ordered_fiber_pairs)
        fkey = tuple(v for row in cmat for v in row)
        if key not in seen or fkey < seen[key][0]:
            seen[key] = (fkey, cmat)
    return [(k, seen[k][1]) for k in sorted(seen.keys())]


def fmt_paired_diff(xs: Sequence[float], ys: Sequence[float], scale: float = 100.0) -> str:
    n = len(xs)
    diffs = [(x - y) * scale for x, y in zip(xs, ys)]
    mean = sum(diffs) / n
    var = sum((d - mean) ** 2 for d in diffs) / max(1, n - 1)
    se = math.sqrt(var / n)
    return f"{mean:+5.2f}±{se:4.2f}%p"


def run_fiber_agent(
    policy: str,
    world: Dict[str, Any],
    lens_R1: List[List[int]],
    predicates: List[Tuple[str, List[List[int]]]],
    budget: int,
    eta: float,
    rng_policy: random.Random,
    rng_chan: random.Random,
) -> Dict[str, Any]:
    """Run one observer for `budget` active queries strictly OUTSIDE world['withheld_pairs'] (144 shared held-out cells).
    Strict 2x2 Factorial Policies (IDENTICAL first 72 warmup contacts across all 4 factorial arms!):
      - 'RawLookup':                no lens; explores queryable cells uniformly.
      - 'PureExploit-Fiber':        1 fixed representative per (c,w) (zero intra-class contrasts).
      - 'FullReset-OnCollision':    passive contrasts; ANY collision resets ALL 4 fibers to RawLookup.
      - 'PassiveContrast-Local':    matched 72 warmup + uniform passive continuation + local per-fiber reset.
      - 'PassiveContrast-Struct':   matched 72 warmup + uniform passive continuation + canonicalized P(R1) library.
      - 'ActiveContrast-Local':     matched 72 warmup + active focusing (5/6 batch on suspects) + local reset.
      - 'Contrast-LensInquirer':    matched 72 warmup + active focusing (5/6 batch on suspects) + canonicalized P(R1) library.
      - 'Oracle-Split':             upper ceiling knowing the true intact/split partition.
    """
    M, K, W = 12, 4, 6
    tab = world["tab"]
    withheld: Set[Tuple[int, int]] = world["withheld_pairs"]
    # Fixed sorted queryable domain per lens fiber (strictly excluding shared withheld_pairs!)
    fiber_pairs = [
        sorted((x, y) for x in range(M) for y in range(M) if lens_R1[x][y] == c and (x, y) not in withheld)
        for c in range(K)
    ]
    # Strictly complement-invariant and order-invariant predicates per fiber
    canon_preds = [canonicalize_fiber_predicates(predicates, fiber_pairs[c], M) for c in range(K)]
    fixed_reps = [rng_policy.choice(fiber_pairs[c]) for c in range(K)]

    obs_all: List[Tuple[Tuple[int, int, int], int]] = []
    obs_by_fiber: List[List[Tuple[Tuple[int, int, int], int]]] = [[] for _ in range(K)]
    queried_set: Set[Tuple[int, int, int]] = set()

    log_p_intact = 0.0
    log_p_local = -2.2

    def score_fiber_models(c: int, allow_struct: bool = True) -> Tuple[str, Optional[int], float, float, float]:
        f_obs = obs_by_fiber[c]
        if not f_obs:
            return ("intact", None, 0.0, -math.inf, -math.inf)
        ll_intact = round(channel_marginal_loglik_partition(f_obs, lambda q: q[2], K, eta) + log_p_intact, 12)
        ll_local = round(channel_marginal_loglik_partition(f_obs, lambda q: q, K, eta) + log_p_local, 12)
        best_p_idx, best_ll_p = None, -math.inf
        c_preds = canon_preds[c]
        if allow_struct and c_preds:
            log_p_struct_each = -math.log(len(c_preds)) - 1.5
            for idx, (_, cmat) in enumerate(c_preds):
                ll_p = round(channel_marginal_loglik_partition(f_obs, lambda q, pm=cmat: (pm[q[0]][q[1]], q[2]), K, eta) + log_p_struct_each, 12)
                if ll_p > best_ll_p:
                    best_ll_p = ll_p
                    best_p_idx = idx
        best_mode, best_val = "intact", ll_intact
        if allow_struct and best_ll_p > best_val:
            best_mode, best_val = "structured", best_ll_p
        if ll_local > best_val:
            best_mode, best_val = "local", ll_local
        return (best_mode, best_p_idx, ll_intact, best_ll_p, ll_local)

    def record(q: Tuple[int, int, int]) -> int:
        x, y, w = q
        assert (x, y) not in withheld, "Policy attempted to query a shared withheld pair!"
        z = noisy_sample_sym(tab[x][y][w], K, eta, rng_chan)
        obs_all.append((q, z))
        obs_by_fiber[lens_R1[x][y]].append((q, z))
        queried_set.add(q)
        return z

    oracle_class: Optional[Callable[[Tuple[int, int, int]], Any]] = None
    if policy == "Oracle-Split":
        if world["split_c"] is None:
            intact_r1 = all(
                tab[x][y][0] == tab[fiber_pairs[lens_R1[x][y]][0][0]][fiber_pairs[lens_R1[x][y]][0][1]][0]
                for x in range(M) for y in range(M)
            )
            oracle_class = (lambda q: (lens_R1[q[0]][q[1]], q[2])) if intact_r1 else (lambda q: (tab[q[0]][q[1]][0], q[2]))
        else:
            sc, sm = world["split_c"], world["split_mask"]
            oracle_class = lambda q: (lens_R1[q[0]][q[1]], sm[q[0]][q[1]] if lens_R1[q[0]][q[1]] == sc else 0, q[2])

    queryable_all = [(x, y, w) for x in range(M) for y in range(M) if (x, y) not in withheld for w in range(W)]
    shuffled_all = queryable_all[:]
    rng_policy.shuffle(shuffled_all)
    shuffled_fp = [fp[:] for fp in fiber_pairs]
    for fp in shuffled_fp:
        rng_policy.shuffle(fp)
    fp_cursor = [0] * K

    def next_distinct_pair(c: int) -> Tuple[int, int]:
        p = shuffled_fp[c][fp_cursor[c] % len(shuffled_fp[c])]
        fp_cursor[c] += 1
        return p

    full_reset_triggered = False

    if policy == "RawLookup":
        for t in range(budget):
            record(shuffled_all[t % len(shuffled_all)])

    elif policy == "PureExploit-Fiber":
        for t in range(budget):
            c = (t // W) % K
            w = t % W
            rx, ry = fixed_reps[c]
            record((rx, ry, w))

    elif policy == "Oracle-Split":
        assert oracle_class is not None
        by_oc: Dict[Any, List[Tuple[int, int, int]]] = defaultdict(list)
        for q in shuffled_all:
            by_oc[oracle_class(q)].append(q)
        oc_keys = sorted(by_oc.keys())
        for t in range(budget):
            lst = by_oc[oc_keys[t % len(oc_keys)]]
            record(lst[(t // len(oc_keys)) % len(lst)])

    elif policy == "FullReset-OnCollision":
        for t in range(budget):
            if full_reset_triggered:
                record(shuffled_all[t % len(shuffled_all)])
                continue
            c = (t // W) % K
            w = t % W
            x, y = next_distinct_pair(c)
            record((x, y, w))
            if t >= 48 and t % 12 == 11:
                for cc in range(K):
                    if score_fiber_models(cc, allow_struct=False)[0] != "intact":
                        full_reset_triggered = True
                        break

    elif policy in ("PassiveContrast-Local", "PassiveContrast-Struct", "ActiveContrast-Local", "Contrast-LensInquirer"):
        is_active = policy in ("ActiveContrast-Local", "Contrast-LensInquirer")
        allow_struct = policy in ("PassiveContrast-Struct", "Contrast-LensInquirer")
        # IDENTICAL Phase 1 (24 queries) + Phase 2 (48 queries) = 72 matched warmup contacts across all 4 factorial arms!
        for c in range(K):
            rx, ry = next_distinct_pair(c)
            for w in range(W):
                record((rx, ry, w))
        for _ in range(2):
            for c in range(K):
                for w in range(W):
                    x, y = next_distinct_pair(c)
                    record((x, y, w))
        # Phase 3 (remaining 108 queries): ONLY difference between Passive* and Active* is focusing!
        t_cur = len(obs_all)
        if not is_active:
            while t_cur < budget:
                c = (t_cur // W) % K
                w = t_cur % W
                x, y = next_distinct_pair(c)
                record((x, y, w))
                t_cur += 1
        else:
            while t_cur < budget:
                modes = [score_fiber_models(c, allow_struct=allow_struct) for c in range(K)]
                suspects = [c for c in range(K) if modes[c][0] != "intact"]
                if not suspects:
                    suspects = [c for c in range(K) if modes[c][2] - max(modes[c][3], modes[c][4]) < 2.0]
                batch = min(6, budget - t_cur)
                for b_i in range(batch):
                    if suspects and (b_i < 5 or len(suspects) == K):
                        c = suspects[(t_cur + b_i) % len(suspects)]
                        mode_c = modes[c][0]
                        w = (t_cur + b_i) % W
                        c_preds = canon_preds[c]
                        if allow_struct and mode_c == "structured" and len(c_preds) >= 2:
                            f_obs = obs_by_fiber[c]
                            # Canonical deterministic ranking (highest ll, earliest canonical key on tie)
                            scored_p = sorted(
                                [
                                    (
                                        round(channel_marginal_loglik_partition(f_obs, lambda q, pm=cmat: (pm[q[0]][q[1]], q[2]), K, eta), 12),
                                        -idx,
                                        idx,
                                    )
                                    for idx, (_, cmat) in enumerate(c_preds)
                                ],
                                reverse=True,
                            )
                            p1 = c_preds[scored_p[0][2]][1]
                            p2 = c_preds[scored_p[1][2]][1]
                            # Both p1 and p2 are anchored to 0 at fiber_pairs[c][0] and deduplicated -> strictly complement-invariant!
                            dis_pairs = [
                                (x, y) for (x, y) in fiber_pairs[c]
                                if p1[x][y] != p2[x][y] and (x, y, w) not in queried_set
                            ]
                            if dis_pairs:
                                x, y = rng_policy.choice(dis_pairs)
                            else:
                                n0 = sum(1 for (qx, qy, qw), _ in f_obs if qw == w and p1[qx][qy] == 0)
                                n1 = sum(1 for (qx, qy, qw), _ in f_obs if qw == w and p1[qx][qy] == 1)
                                want_b = 0 if n0 <= n1 else 1
                                cand_b = [(x, y) for (x, y) in fiber_pairs[c] if p1[x][y] == want_b and (x, y, w) not in queried_set]
                                if not cand_b:
                                    cand_b = [(x, y) for (x, y) in fiber_pairs[c] if (x, y, w) not in queried_set]
                                x, y = rng_policy.choice(cand_b) if cand_b else next_distinct_pair(c)
                        else:
                            unq = [(x, y) for (x, y) in fiber_pairs[c] if (x, y, w) not in queried_set]
                            x, y = rng_policy.choice(unq) if unq else next_distinct_pair(c)
                        record((x, y, w))
                    else:
                        others = [c for c in range(K) if c not in suspects]
                        c = others[(t_cur + b_i) % len(others)] if others else (t_cur + b_i) % K
                        w = (t_cur + b_i) % W
                        x, y = next_distinct_pair(c)
                        record((x, y, w))
                t_cur += batch

    # Final per-fiber mode selection
    final_fiber_mode: List[str] = ["intact"] * K
    final_fiber_pred: List[Optional[int]] = [None] * K
    if policy == "RawLookup":
        final_fiber_mode = ["local"] * K
    elif policy == "PureExploit-Fiber":
        final_fiber_mode = ["intact"] * K
    elif policy == "FullReset-OnCollision":
        if full_reset_triggered or any(score_fiber_models(c, allow_struct=False)[0] != "intact" for c in range(K)):
            final_fiber_mode = ["local"] * K
    elif policy in ("PassiveContrast-Local", "ActiveContrast-Local"):
        for c in range(K):
            if score_fiber_models(c, allow_struct=False)[0] != "intact":
                final_fiber_mode[c] = "local"
    elif policy in ("PassiveContrast-Struct", "Contrast-LensInquirer"):
        for c in range(K):
            mc, pc, _, _, _ = score_fiber_models(c, allow_struct=True)
            final_fiber_mode[c] = mc
            final_fiber_pred[c] = pc if mc == "structured" else None

    def fit_class_map(obs_sub: List[Tuple[Tuple[int, int, int], int]], cls_fn: Callable[[Tuple[int, int, int]], Any]) -> Dict[Any, int]:
        by_c: Dict[Any, List[int]] = {}
        for q, z in obs_sub:
            cl = cls_fn(q)
            vec = by_c.get(cl)
            if vec is None:
                vec = [0] * K
                by_c[cl] = vec
            vec[z] += 1
        return {cl: max(range(K), key=lambda a: (vec[a], -a)) for cl, vec in by_c.items()}

    if policy == "Oracle-Split":
        assert oracle_class is not None
        cmap_o = fit_class_map(obs_all, oracle_class)
        predict_q = lambda q: cmap_o.get(oracle_class(q), None)
    else:
        fiber_maps = []
        for c in range(K):
            m_c = final_fiber_mode[c]
            if m_c == "intact":
                cf = lambda q: q[2]
            elif m_c == "structured":
                cmat = canon_preds[c][final_fiber_pred[c]][1]
                cf = lambda q, pm=cmat: (pm[q[0]][q[1]], q[2])
            else:
                cf = lambda q: q
            fiber_maps.append((cf, fit_class_map(obs_by_fiber[c], cf)))

        def predict_q(q: Tuple[int, int, int]) -> Optional[int]:
            c = lens_R1[q[0]][q[1]]
            cf, cmap = fiber_maps[c]
            return cmap.get(cf(q), None)

    sc = world["split_c"]
    ho_hit, ho_cov, ho_n = 0.0, 0, 0
    ho_sp_hit, ho_sp_cov, ho_sp_n = 0.0, 0, 0
    rec_hit = 0.0
    pred_all: List[Optional[int]] = []
    for x in range(M):
        for y in range(M):
            c_true = lens_R1[x][y]
            is_ho = (x, y) in withheld
            for w in range(W):
                q = (x, y, w)
                pred = predict_q(q)
                pred_all.append(pred)
                hit = (1.0 if pred == tab[x][y][w] else 0.0) if pred is not None else (1.0 / K)
                rec_hit += hit
                if is_ho:
                    ho_n += 1
                    ho_hit += hit
                    ho_cov += int(pred is not None)
                    if sc is not None and c_true == sc:
                        ho_sp_n += 1
                        ho_sp_hit += hit
                        ho_sp_cov += int(pred is not None)

    part_recovered = False
    if sc is not None and world["split_mask"] is not None and final_fiber_mode[sc] == "structured" and final_fiber_pred[sc] is not None:
        all_c_pairs = [(x, y) for x in range(M) for y in range(M) if lens_R1[x][y] == sc]
        pm_hat = canon_preds[sc][final_fiber_pred[sc]][1]
        pm_true = world["split_mask"]
        same_n = sum(pm_hat[x][y] == pm_true[x][y] for x, y in all_c_pairs)
        part_recovered = (same_n == len(all_c_pairs)) or (same_n == 0)

    mode_switched_sc = (sc is not None) and (final_fiber_mode[sc] != "intact")
    false_switches_intact = sum(1 for c in range(K) if c != sc and final_fiber_mode[c] != "intact")
    exact_localized = (sc is not None) and mode_switched_sc and (false_switches_intact == 0)
    hal_struct_any_unstruct = (
        (sc is not None)
        and (world["split_pred_idx"] is None)
        and any(final_fiber_mode[c] == "structured" for c in range(K))
    )
    all_switched = all(m != "intact" for m in final_fiber_mode)
    final_keys = tuple(
        canon_preds[c][final_fiber_pred[c]][0] if (final_fiber_mode[c] == "structured" and final_fiber_pred[c] is not None) else None
        for c in range(K)
    )

    return {
        "ho144_acc": ho_hit / max(1, ho_n),
        "ho144_cov": ho_cov / max(1, ho_n),
        "ho_sp36_acc": ho_sp_hit / max(1, ho_sp_n) if ho_sp_n > 0 else float("nan"),
        "ho_sp36_cov": ho_sp_cov / max(1, ho_sp_n) if ho_sp_n > 0 else float("nan"),
        "rec864_acc": rec_hit / (M * M * W),
        "mode_switched_sc": mode_switched_sc,
        "exact_localized": exact_localized,
        "part_recovered": part_recovered,
        "false_switches_intact": false_switches_intact,
        "hal_struct_any": hal_struct_any_unstruct,
        "all_switched": all_switched,
        "query_trace": [q for q, _ in obs_all],
        "final_modes": tuple(final_fiber_mode),
        "final_keys": final_keys,
        "pred_all": pred_all,
    }


def run_module_2(fib: Dict[str, Any], seed_offset: int) -> None:
    print("\n" + "=" * 78)
    print("MODULE 2 (FLAGSHIP): NON-ALGEBRAIC SYMMETRY-FREE FIBER WORLDS (|Aut(R1)| = 1)")
    print("=" * 78)

    # Coupled complement + library-order invariance unit test (including synthetic withheld-only colliding pair!)
    w_ci = build_m2_world_table(fib, "N2_structured", random.Random(make_seed(seed_offset, "m2_comp_inv_w")))
    rng_flip = random.Random(make_seed(seed_offset, "m2_comp_inv_flip"))
    base_preds = list(fib["predicates_R1"])
    # Append a synthetic twin of predicate 0 that agrees on ALL queryable pairs and differs ONLY on withheld pairs!
    p0_twin = [row[:] for row in base_preds[0][1]]
    for wx, wy in w_ci["withheld_pairs"]:
        p0_twin[wx][wy] = 1 - p0_twin[wx][wy]
    aug_preds = base_preds + [("synthetic_withheld_twin", p0_twin)]
    comp_preds = [
        (nm, [[1 - row[y] for y in range(12)] for row in pm]) if rng_flip.random() < 0.5 else (nm, pm)
        for nm, pm in reversed(aug_preds)
    ]
    r_orig = run_fiber_agent(
        "Contrast-LensInquirer", w_ci, fib["R1"], aug_preds, 180, 0.05,
        random.Random(make_seed(seed_offset, "m2_ci_p")), random.Random(make_seed(seed_offset, "m2_ci_c")),
    )
    r_comp = run_fiber_agent(
        "Contrast-LensInquirer", w_ci, fib["R1"], comp_preds, 180, 0.05,
        random.Random(make_seed(seed_offset, "m2_ci_p")), random.Random(make_seed(seed_offset, "m2_ci_c")),
    )
    assert r_orig["query_trace"] == r_comp["query_trace"]
    assert r_orig["final_modes"] == r_comp["final_modes"]
    assert r_orig["final_keys"] == r_comp["final_keys"]
    assert r_orig["part_recovered"] == r_comp["part_recovered"]
    assert r_orig["pred_all"] == r_comp["pred_all"]
    print("  [2-Unit] Complement & order invariance (incl. withheld-only twin): EXACT 0-delta (180q + modes + keys + Part + 864/864 preds)")

    N = 30
    budget = 180
    eta = 0.05
    policies = [
        "RawLookup",
        "PureExploit-Fiber",
        "FullReset-OnCollision",
        "PassiveContrast-Local",
        "ActiveContrast-Local",
        "PassiveContrast-Struct",
        "Contrast-LensInquirer",
        "Oracle-Split",
    ]

    print(f"\n[2A] 5 Regimes — Shared Withheld Endpoint (HO144 / HOSplit36) + Matched-Warmup 2x2 Ablation (N={N}, B={budget}, eta={eta})")
    for reg in ("N1_intact", "N2_structured", "N2_unstruct", "N3_destroy"):
        w_s = build_m2_world_table(fib, reg, random.Random(make_seed(seed_offset, "m2_mi_sample", reg)))
        mi_x, mi_y = compute_exact_pairwise_mi(w_s["tab"], 12, 6, 4)
        print(f"  Uniform-query MI sample [{reg:13s}]: I(Z; X,W)={mi_x:.6f}b, I(Z; Y,W)={mi_y:.6f}b")

    regimes = [
        ("N1_intact", fib["R1"], fib["predicates_R1"], "N1: Intact Fiber Lift (R1 -> R2, 864 -> 24 classes)"),
        ("N2_structured", fib["R1"], fib["predicates_R1"], "N2-Structured: 1 Fiber Splits by Hidden P* in P(R1)"),
        ("N2_unstruct", fib["R1"], fib["predicates_R1"], "N2-Unstructured: 1 Fiber Splits by Low-Alignment Random Mask"),
        ("N3_destroy", fib["R1"], fib["predicates_R1"], "N3: Orthogonal 4-Color Within-Class Destruction (All 4 False)"),
        ("N1_intact", fib["R1_orth"], fib["predicates_R1_orth"], "Control N1-IrrelLens: Unrelated Balanced Partition + Own Predicates"),
    ]

    for r_idx, (reg, lens_tab, pred_lib, title) in enumerate(regimes):
        worlds = [build_m2_world_table(fib, reg, random.Random(make_seed(seed_offset, "m2_world", r_idx, s))) for s in range(N)]
        extra = ""
        if reg == "N2_unstruct":
            mean_ag = sum(w["realized_max_ag"] for w in worlds) / N
            mean_sf = sum(w["realized_split_frac"] for w in worlds) / N
            extra = f" [maxAg={mean_ag:.3f}, splitFrac={mean_sf:.3f}]"
        elif reg == "N2_structured":
            mean_sf = sum(w["realized_split_frac"] for w in worlds) / N
            extra = f" [mean splitFrac={mean_sf:.3f}]"
        print(f"\n  -- {title}{extra} --")
        pol_res: Dict[str, List[Dict[str, Any]]] = {}
        for pol in policies:
            if lens_tab is fib["R1_orth"] and pol == "Oracle-Split":
                continue
            stream_key = "factorial" if pol in ("PassiveContrast-Local", "ActiveContrast-Local", "PassiveContrast-Struct", "Contrast-LensInquirer") else pol
            res = [
                run_fiber_agent(
                    pol, worlds[s], lens_tab, pred_lib, budget, eta,
                    random.Random(make_seed(seed_offset, "m2_pol", r_idx, stream_key, s)),
                    random.Random(make_seed(seed_offset, "m2_chan", r_idx, stream_key, s)),
                )
                for s in range(N)
            ]
            pol_res[pol] = res
            ho144 = 100.0 * sum(r["ho144_acc"] for r in res) / N
            cov144 = 100.0 * sum(r["ho144_cov"] for r in res) / N
            rec864 = 100.0 * sum(r["rec864_acc"] for r in res) / N
            no_rev = pol in ("RawLookup", "Oracle-Split")
            if reg in ("N2_structured", "N2_unstruct"):
                hosp = 100.0 * sum(r["ho_sp36_acc"] for r in res) / N
                hosp_c = 100.0 * sum(r["ho_sp36_cov"] for r in res) / N
                sw_s = "  ---" if no_rev else f"{sum(r['mode_switched_sc'] for r in res):2d}/{N}"
                loc_s = "  ---" if no_rev else f"{sum(r['exact_localized'] for r in res):2d}/{N}"
                fp_s = " --" if no_rev else f"{sum(r['false_switches_intact'] for r in res):3d}"
                if reg == "N2_structured":
                    pr_s = "  ---" if no_rev else f"{sum(r['part_recovered'] for r in res):2d}/{N}"
                    print(f"    {pol:23s} | HO144:{ho144:5.1f}% (Cov:{cov144:5.1f}%) | HOSp36:{hosp:5.1f}% (Cov:{hosp_c:5.1f}%) | Rec864:{rec864:5.1f}% | Sw:{sw_s} | Loc:{loc_s} | Part:{pr_s} | IntFP:{fp_s}")
                else:
                    hs_s = "  ---" if no_rev else f"{sum(r['hal_struct_any'] for r in res):2d}/{N}"
                    print(f"    {pol:23s} | HO144:{ho144:5.1f}% (Cov:{cov144:5.1f}%) | HOSp36:{hosp:5.1f}% (Cov:{hosp_c:5.1f}%) | Rec864:{rec864:5.1f}% | Sw:{sw_s} | Loc:{loc_s} | HalS:{hs_s} | IntFP:{fp_s}")
            elif reg == "N3_destroy" or (lens_tab is fib["R1_orth"]):
                af_s = "  ---" if no_rev else f"{sum(r['all_switched'] for r in res):2d}/{N}"
                print(f"    {pol:23s} | HO144:{ho144:5.1f}% (Cov:{cov144:5.1f}%) | Rec864:{rec864:5.1f}% | All4Switched:{af_s}")
            else:
                fp_s = "    ---" if no_rev else f"{sum(r['false_switches_intact'] for r in res):3d}/{N * 4}"
                print(f"    {pol:23s} | HO144:{ho144:5.1f}% (Cov:{cov144:5.1f}%) | Rec864:{rec864:5.1f}% | FalseSwitchFibers:{fp_s}")
        # Explicitly verify IDENTICAL first 72 warmup queries across all 4 factorial arms on every world!
        for s in range(N):
            q72 = pol_res["PassiveContrast-Local"][s]["query_trace"][:72]
            for fac_pol in ("ActiveContrast-Local", "PassiveContrast-Struct", "Contrast-LensInquirer"):
                assert pol_res[fac_pol][s]["query_trace"][:72] == q72
        if reg in ("N2_structured", "N2_unstruct"):
            p_al = pol_res["ActiveContrast-Local"]
            p_pl = pol_res["PassiveContrast-Local"]
            p_as = pol_res["Contrast-LensInquirer"]
            p_ps = pol_res["PassiveContrast-Struct"]
            print(
                f"    Paired world diffs (N={N}, SE):"
                f" Focus(Struct) HOSp36={fmt_paired_diff([r['ho_sp36_acc'] for r in p_as], [r['ho_sp36_acc'] for r in p_ps])},"
                f" Struct(Active) HOSp36={fmt_paired_diff([r['ho_sp36_acc'] for r in p_as], [r['ho_sp36_acc'] for r in p_al])},"
                f" Focus(Local) Rec864={fmt_paired_diff([r['rec864_acc'] for r in p_al], [r['rec864_acc'] for r in p_pl])}"
            )

    # [2B] Paired-World Sensitivity Sweep (paired clean worlds across eta; independent worlds across delta)
    print(f"\n[2B] Sensitivity Sweep (N=20, Budget={budget}; Paired Clean Worlds Across eta, Fresh Worlds Across delta)")
    N_sw = 20
    paired_st_worlds = [build_m2_world_table(fib, "N2_structured", random.Random(make_seed(seed_offset, "m2_sweep_st", s))) for s in range(N_sw)]
    for eta_s in (0.0, 0.05, 0.12):
        res_c = [
            run_fiber_agent(
                "Contrast-LensInquirer", paired_st_worlds[s], fib["R1"], fib["predicates_R1"], budget, eta_s,
                random.Random(make_seed(seed_offset, "m2_sw_p", eta_s, s)),
                random.Random(make_seed(seed_offset, "m2_sw_c", eta_s, s)),
            )
            for s in range(N_sw)
        ]
        res_ps = [
            run_fiber_agent(
                "PassiveContrast-Struct", paired_st_worlds[s], fib["R1"], fib["predicates_R1"], budget, eta_s,
                random.Random(make_seed(seed_offset, "m2_sw_p", eta_s, s)),
                random.Random(make_seed(seed_offset, "m2_sw_c", eta_s, s)),
            )
            for s in range(N_sw)
        ]
        res_pe = [
            run_fiber_agent(
                "PureExploit-Fiber", paired_st_worlds[s], fib["R1"], fib["predicates_R1"], budget, eta_s,
                random.Random(make_seed(seed_offset, "m2_sw_pe_p", eta_s, s)),
                random.Random(make_seed(seed_offset, "m2_sw_pe_c", eta_s, s)),
            )
            for s in range(N_sw)
        ]
        print(
            f"  N2-Struct eta={eta_s:4.2f} | Active+Struct HOSp36:{100*sum(r['ho_sp36_acc'] for r in res_c)/N_sw:5.1f}% Part:{sum(r['part_recovered'] for r in res_c):2d}/{N_sw}"
            f" | Passive+Struct HOSp36:{100*sum(r['ho_sp36_acc'] for r in res_ps)/N_sw:5.1f}% Part:{sum(r['part_recovered'] for r in res_ps):2d}/{N_sw}"
            f" | Diff:{fmt_paired_diff([r['ho_sp36_acc'] for r in res_c], [r['ho_sp36_acc'] for r in res_ps])}"
            f" | PureExploit HOSp36:{100*sum(r['ho_sp36_acc'] for r in res_pe)/N_sw:5.1f}%"
        )
    for delta_s in (0.17, 0.33, 0.50):
        worlds_un = [build_m2_world_table(fib, "N2_unstruct", random.Random(make_seed(seed_offset, "m2_sw_un", delta_s, s)), split_frac=delta_s) for s in range(N_sw)]
        res_c = [
            run_fiber_agent(
                "Contrast-LensInquirer", worlds_un[s], fib["R1"], fib["predicates_R1"], budget, 0.05,
                random.Random(make_seed(seed_offset, "m2_sw_unc_p", delta_s, s)),
                random.Random(make_seed(seed_offset, "m2_sw_unc_c", delta_s, s)),
            )
            for s in range(N_sw)
        ]
        mean_ag = sum(w["realized_max_ag"] for w in worlds_un) / N_sw
        mean_sf = sum(w["realized_split_frac"] for w in worlds_un) / N_sw
        print(
            f"  N2-Unstruct delta={delta_s:4.2f} (real={mean_sf:.2f}, maxAg={mean_ag:.2f}) | Sw:{sum(r['mode_switched_sc'] for r in res_c):2d}/{N_sw} Loc:{sum(r['exact_localized'] for r in res_c):2d}/{N_sw} HalS:{sum(r['hal_struct_any'] for r in res_c):2d}/{N_sw} Rec864:{100*sum(r['rec864_acc'] for r in res_c)/N_sw:5.1f}%"
        )


# ==============================================================================
# MODULE 3: UNIVERSAL MORPHISM QUOTIENT (BEYOND REGULAR GROUPS) &
#           ACTIVE VERSION-SPACE UNSEEN-ORBIT QUESTIONING
# ==============================================================================

def select_subgroup_by_channel_ml(
    obs: Sequence[Tuple[int, int, int]],
    subgroups: Sequence[frozenset],
    lens_cache: Dict[frozenset, MorphismTransportLens],
    eta: float,
) -> Tuple[frozenset, MorphismTransportLens, float]:
    """Deterministic subgroup selector maximizing gauge-invariant channel marginal log-likelihood."""
    # Canonical sort order independent of caller order (by size descending, then lexicographic perms)
    ordered = sorted(subgroups, key=lambda H: (-len(H), sorted(H)))
    best_H = ordered[0]
    best_lens = lens_cache[best_H]
    best_ll = -math.inf
    for H in ordered:
        lens = lens_cache[H]
        ll = lens.channel_marginal_loglik(obs, eta)
        if ll > best_ll + 1e-12:
            best_ll = ll
            best_H = H
            best_lens = lens
    return best_H, best_lens, best_ll


def evaluate_morphism_predictor(
    tab_true: Sequence[Sequence[int]],
    obs: Sequence[Tuple[int, int, int]],
    lens: MorphismTransportLens,
    eta: float,
    disagree_pairs: Optional[Set[Tuple[int, int]]] = None,
) -> Dict[str, Any]:
    M = lens.M
    rep_map, _ = lens.fit_posterior_map(obs, eta)
    seen_pairs = {(x, y) for x, y, _ in obs}
    all_hit, unseen_hit, n_unseen = 0.0, 0.0, 0
    dis_hit, n_dis = 0.0, 0
    exact_all = True
    for x in range(M):
        for y in range(M):
            q = (x, y)
            pred = lens.predict(q, rep_map)
            hit = (1.0 if pred == tab_true[x][y] else 0.0) if pred is not None else (1.0 / M)
            if pred != tab_true[x][y]:
                exact_all = False
            all_hit += hit
            if q not in seen_pairs:
                unseen_hit += hit
                n_unseen += 1
            if disagree_pairs is not None and q in disagree_pairs:
                dis_hit += hit
                n_dis += 1
    return {
        "exact_m2": exact_all,
        "rec_acc": all_hit / (M * M),
        "unseen_acc": (unseen_hit / n_unseen) if n_unseen > 0 else float("nan"),
        "n_unseen": n_unseen,
        "disagree_acc": (dis_hit / n_dis) if n_dis > 0 else float("nan"),
        "n_dis": n_dis,
    }


def sample_noisy_table_obs(
    tab: Sequence[Sequence[int]], M: int, n_obs: int, eta: float, rng: random.Random
) -> List[Tuple[int, int, int]]:
    return [
        (x := rng.randrange(M), y := rng.randrange(M), noisy_sample_sym(tab[x][y], M, eta, rng))
        for _ in range(n_obs)
    ]


def learn_source_group_noisy(
    tab_s1: Sequence[Sequence[int]], M: int, n_s1: int, eta: float, rng: random.Random
) -> Tuple[frozenset, str]:
    counts = [[Counter() for _ in range(M)] for _ in range(M)]
    for x, y, z in sample_noisy_table_obs(tab_s1, M, n_s1, eta, rng):
        counts[x][y][z] += 1
    G_hat, _, status = extract_aut_group_from_noisy_counts(counts, M, eta=eta)
    return G_hat, status


def run_module_3(m1: Dict[str, Any], seed_offset: int) -> None:
    print("\n" + "=" * 78)
    print("MODULE 3: UNIVERSAL MORPHISM QUOTIENT (BEYOND REGULAR GROUPS) & ACTIVE ORBITS")
    print("=" * 78)

    s4, gf8, d4, z9, cmaps_z9 = m1["s4"], m1["gf8"], m1["d4"], m1["z9"], m1["cmaps_z9"]
    eta = 0.05

    def conj_group(G_orig: frozenset, pi: Sequence[int], inv_pi: Tuple[int, ...]) -> frozenset:
        return frozenset(tuple(pi[g[inv_pi[x]]] for x in range(len(pi))) for g in G_orig)

    print(f"\n[3A] Subgroup-Lattice Floating-Point Channel-ML Refinement (eta={eta}; Recon vs UnseenPair; Oracle-G1 vs Learned-G1)")

    cases = [
        ("S4(24) -> S4(24) [0 reg subs]", 6, s4["tab_s4_1"], s4["tab_s4_2"], s4["G_S4"], s4["G_S4"], 220, 24, False),
        ("S4(24) -> D4(8)  [Non-reg break]", 6, s4["tab_s4_1"], s4["tab_s4_d4"], s4["G_S4"], s4["D4_sub"], 220, 42, False),
        ("GF8 AGL(56) -> C2^3(8) [Rk3 F2-aff]", 8, gf8["tab_lin1"], gf8["tab_nonscalar"], gf8["G_agl"], gf8["C2_3"], 420, 64, False),
        ("Z9_lin(54) -> Z9_nonlin(9) [Syn]", 9, z9["tab_lin"], z9["tab_nl2"], z9["G_lin"], z9["T9"], 500, 65, False),
        ("D4(8) -> D4(8) Shared Embedding", 8, d4["tab1"], d4["tab2"], d4["G_D4"], d4["G_D4"], 420, 56, False),
        ("D4(8) -> D4(8) Indep Embedding!", 8, d4["tab1"], d4["tab2"], d4["G_D4"], None, 420, 56, True),
        ("S4(24) -> S4(24) Indep Embed!", 6, s4["tab_s4_1"], s4["tab_s4_2"], s4["G_S4"], None, 220, 36, True),
    ]

    N = 25
    for c_idx, (label, M, tab1, tab2_base, G1_true, H_star_base, n_s1, n_s2, indep_embed) in enumerate(cases):
        triv_lens = MorphismTransportLens(frozenset([tuple(range(M))]), M)
        subs_oracle = enumerate_all_subgroups(G1_true, M)
        stats = {
            name: {"exact": 0, "rec": 0.0, "unseen": [], "dis": [], "hit_hstar": 0}
            for name in ("RawLookup", "BlindFull-G1", "OracleG1-Refine", "LearnedG1-Refine", "IrrelG-Refine")
        }
        learned_g1_exact = 0
        ext_statuses: Counter = Counter()
        inter_sizes, irrel_inter_sizes, n_unseen_list, n_dis_list = [], [], [], []

        for s in range(N):
            rng = random.Random(make_seed(seed_offset, "m3a_case", c_idx, s))
            pi1 = list(range(M))
            rng.shuffle(pi1)
            inv1 = invert_perm(tuple(pi1))
            t1_p = permute_table(tab1, pi1)
            G1_p = conj_group(G1_true, pi1, inv1)
            subs_p = [conj_group(H, pi1, inv1) for H in subs_oracle]
            cache_p = {H: MorphismTransportLens(H, M) for H in subs_p}
            full_p_lens = cache_p[G1_p]

            if indep_embed:
                pi2 = list(range(M))
                rng.shuffle(pi2)
                t2_p = permute_table(tab2_base, pi2)
                G2_p = exact_diag_automorphisms(t2_p, M)
                H_star_p = G1_p & G2_p
            else:
                t2_p = permute_table(tab2_base, pi1)
                G2_p = exact_diag_automorphisms(t2_p, M)
                H_star_p = conj_group(H_star_base, pi1, inv1)
                assert H_star_p == (G1_p & G2_p)
            inter_sizes.append(len(H_star_p))

            obs_s2 = sample_noisy_table_obs(t2_p, M, n_s2, eta, rng)
            dis_pairs: Optional[Set[Tuple[int, int]]] = None
            if G1_p != H_star_p:
                rep_full, _ = full_p_lens.fit_posterior_map([(x, y, t2_p[x][y]) for x in range(M) for y in range(M)], eta=0.05)
                dis_pairs = {(x, y) for x in range(M) for y in range(M) if full_p_lens.predict((x, y), rep_full) != t2_p[x][y]}

            def acc_stats(name: str, ev: Dict[str, Any], H_sel: Optional[frozenset] = None) -> None:
                stats[name]["exact"] += int(ev["exact_m2"])
                stats[name]["rec"] += ev["rec_acc"]
                if not math.isnan(ev["unseen_acc"]):
                    stats[name]["unseen"].append(ev["unseen_acc"])
                if dis_pairs and not math.isnan(ev["disagree_acc"]):
                    stats[name]["dis"].append(ev["disagree_acc"])
                if H_sel is not None:
                    stats[name]["hit_hstar"] += int(H_sel == H_star_p)

            ev_raw = evaluate_morphism_predictor(t2_p, obs_s2, triv_lens, eta, dis_pairs)
            n_unseen_list.append(ev_raw["n_unseen"])
            if dis_pairs is not None:
                n_dis_list.append(ev_raw["n_dis"])
            acc_stats("RawLookup", ev_raw)
            acc_stats("BlindFull-G1", evaluate_morphism_predictor(t2_p, obs_s2, full_p_lens, eta, dis_pairs))

            H_or, lens_or, _ = select_subgroup_by_channel_ml(obs_s2, subs_p, cache_p, eta)
            acc_stats("OracleG1-Refine", evaluate_morphism_predictor(t2_p, obs_s2, lens_or, eta, dis_pairs), H_or)

            G1_hat, ext_st = learn_source_group_noisy(t1_p, M, n_s1, eta, random.Random(make_seed(seed_offset, "m3a_s1", c_idx, s)))
            ext_statuses[ext_st] += 1
            if G1_hat == G1_p:
                learned_g1_exact += 1
            subs_h = enumerate_all_subgroups(G1_hat, M)
            cache_h = {H: MorphismTransportLens(H, M) for H in subs_h}
            H_lr, lens_lr, _ = select_subgroup_by_channel_ml(obs_s2, subs_h, cache_h, eta)
            acc_stats("LearnedG1-Refine", evaluate_morphism_predictor(t2_p, obs_s2, lens_lr, eta, dis_pairs), H_lr)

            rng_ir = random.Random(make_seed(seed_offset, "m3a_irrel", c_idx, s))
            pi_ir = list(range(M))
            rng_ir.shuffle(pi_ir)
            inv_ir = invert_perm(tuple(pi_ir))
            G_ir = conj_group(G1_true, pi_ir, inv_ir)
            irrel_inter_sizes.append(len(G_ir & G2_p))
            subs_ir = [conj_group(H, pi_ir, inv_ir) for H in subs_oracle]
            cache_ir = {H: MorphismTransportLens(H, M) for H in subs_ir}
            _, lens_ir, _ = select_subgroup_by_channel_ml(obs_s2, subs_ir, cache_ir, eta)
            acc_stats("IrrelG-Refine", evaluate_morphism_predictor(t2_p, obs_s2, lens_ir, eta, dis_pairs))

        inter_str = f"|G1∩G2|={dict(sorted(Counter(inter_sizes).items()))}" if indep_embed else f"|H*|={inter_sizes[0]}"
        ir_str = f"Irrel|∩|={dict(sorted(Counter(irrel_inter_sizes).items()))}"
        un_mean = sum(n_unseen_list) / N
        dis_mean_s = f", meanDis={sum(n_dis_list)/len(n_dis_list):.1f}" if n_dis_list else ""
        print(f"\n  -- {label} (n_S1={n_s1}, n_S2={n_s2}, LearnedG1={learned_g1_exact}/{N}, ext={dict(ext_statuses)}, meanUnseen={un_mean:.1f}/{M*M}{dis_mean_s}, {inter_str}, {ir_str}) --")
        for name in ("RawLookup", "BlindFull-G1", "OracleG1-Refine", "LearnedG1-Refine", "IrrelG-Refine"):
            st = stats[name]
            un_s = f"{100.0 * sum(st['unseen']) / len(st['unseen']):5.1f}%" if st["unseen"] else "  N/A "
            dis_s = f"{100.0 * sum(st['dis']) / len(st['dis']):5.1f}%" if st["dis"] else "  --- "
            hs_s = f"{st['hit_hstar']:2d}/{N}" if name in ("OracleG1-Refine", "LearnedG1-Refine") else "  ---"
            print(f"    {name:18s} | ExactM2:{st['exact']:2d}/{N} | Recon:{100.0*st['rec']/N:5.1f}% | Unseen:{un_s} | DiagDis:{dis_s} | ExactH*:{hs_s}")

    # Anti-Hallucination Control: SymFree_Latin9 (|Aut|=1)
    N_sf = 30
    hal_sf = 0
    sf_statuses: Counter = Counter()
    for s in range(N_sf):
        rng = random.Random(make_seed(seed_offset, "m3a_symfree", s))
        pi = list(range(9))
        rng.shuffle(pi)
        t_sf = permute_table(z9["tab_symfree"], pi)
        G_hat, st_sf = learn_source_group_noisy(t_sf, 9, 500, eta, rng)
        sf_statuses[st_sf] += 1
        if len(G_hat) > 1:
            hal_sf += 1
    print(f"\n  -- Anti-Hallucination Control: SymFree_Latin9 (|Aut_diag|=1 exact, N={N_sf}, n=500, eta={eta}, ext={dict(sf_statuses)}) --")
    print(f"    Hallucinated nontrivial symmetry (|G_hat| > 1): {hal_sf}/{N_sf} {fmt_ci(hal_sf, N_sf)}")

    # [3B] Active Version-Space Unseen-Orbit Questioning (Noiseless Z9 with T9 Known)
    print("\n[3B] Active Version-Space Unseen-Orbit Questioning (Noiseless Z9, T9 Known; Initially Ambiguous Subset Isolated)")

    def run_active_vs(
        true_f: Tuple[int, ...],
        initial_seen_orbs: Set[int],
        strategy: str,
        rng: random.Random,
    ) -> Dict[str, Any]:
        seen = set(initial_seen_orbs)
        V = [p for p in cmaps_z9 if all(p[d] == true_f[d] for d in seen)]
        init_ambig = len(V) > 1
        init_empty = len(V) == 0
        latin_active = len(V) > 0
        queries = 0
        acc_after_1 = 0.0
        uniq_after_1 = (latin_active and len(V) == 1)

        def eval_unseen_acc(cur_seen: Set[int], cur_V: List[Tuple[int, ...]], lat_ok: bool) -> float:
            unseen = [d for d in range(9) if d not in cur_seen]
            if not unseen:
                return 1.0
            if not lat_ok or not cur_V:
                return 1.0 / 9.0
            hits = 0.0
            for d in unseen:
                cnt = Counter(p[d] for p in cur_V)
                top = max(cnt.values())
                winners = [v for v, c in cnt.items() if c == top]
                hits += (1.0 / len(winners)) if true_f[d] in winners else 0.0
            return hits / len(unseen)

        if strategy == "Equivariance-Only":
            return {"queries": 9 - len(seen), "acc_passive": 1.0 / 9.0, "acc_1q": 1.0 / 9.0, "uniq_1q": False, "init_ambig": init_ambig, "falsified": False, "init_empty": init_empty}
        acc_pas = eval_unseen_acc(seen, V, latin_active)
        if strategy == "Latin-Passive":
            return {"queries": 0, "acc_passive": acc_pas, "acc_1q": acc_pas, "uniq_1q": uniq_after_1, "init_ambig": init_ambig, "falsified": not latin_active, "init_empty": init_empty}

        while True:
            if latin_active and len(V) == 1:
                if queries == 0:
                    acc_after_1 = 1.0
                    uniq_after_1 = True
                break
            unseen = [d for d in range(9) if d not in seen]
            if not unseen:
                break
            if strategy == "Active-MaxEntropy" and latin_active:
                def orb_entropy(d: int) -> float:
                    cnt = Counter(p[d] for p in V)
                    n = len(V)
                    return -sum((c / n) * math.log2(c / n) for c in cnt.values())
                q_orb = max(unseen, key=lambda d: (orb_entropy(d), -d))
            else:
                q_orb = rng.choice(unseen)
            seen.add(q_orb)
            queries += 1
            if latin_active:
                V = [p for p in V if p[q_orb] == true_f[q_orb]]
                if not V:
                    latin_active = False
            if queries == 1:
                acc_after_1 = eval_unseen_acc(seen, V, latin_active)
                uniq_after_1 = (latin_active and len(V) == 1)
            if not latin_active and len(seen) == 9:
                break
        return {
            "queries": queries, "acc_passive": acc_pas, "acc_1q": acc_after_1, "uniq_1q": uniq_after_1,
            "init_ambig": init_ambig, "falsified": not latin_active, "init_empty": init_empty,
        }

    for w_name, true_f, omit in [
        ("Gift II S2 omit=(0,3,4) [2 fits]", z9["f_s2"], {0, 3, 4}),
        ("Gift II Triple omit=(0,3,6) [3 fits]", (0, 5, 1, 6, 2, 7, 3, 8, 4), {0, 3, 6}),
    ]:
        init_seen = set(range(9)) - omit
        r_eq = run_active_vs(true_f, init_seen, "Equivariance-Only", random.Random(1))
        r_pa = run_active_vs(true_f, init_seen, "Latin-Passive", random.Random(1))
        r_ac = run_active_vs(true_f, init_seen, "Active-MaxEntropy", random.Random(1))
        print(f"  {w_name:38s} | EquivOnly:{100*r_eq['acc_passive']:5.1f}% | LatinPassive:{100*r_pa['acc_passive']:5.1f}% | Active-VS: {r_ac['queries']}q -> UnseenOrb {100*r_ac['acc_1q']:5.1f}% (1q-Uniq:{r_ac['uniq_1q']})")

    N_vs = 30
    for k_miss in (2, 3, 4, 5, 6):
        zero_solved = 0
        amb_qr, amb_qe, amb_r1, amb_e1, amb_ru, amb_eu, amb_pas = [], [], [], [], [], [], []
        for s in range(N_vs):
            rng_w = random.Random(make_seed(seed_offset, "m3b_world", k_miss, s))
            tf = rng_w.choice(cmaps_z9)
            omit = set(rng_w.sample(range(9), k_miss))
            init_seen = set(range(9)) - omit
            rr = run_active_vs(tf, init_seen, "Active-RandomUnseen", random.Random(make_seed(seed_offset, "m3b_rand", k_miss, s)))
            re = run_active_vs(tf, init_seen, "Active-MaxEntropy", random.Random(make_seed(seed_offset, "m3b_ent", k_miss, s)))
            if not rr["init_ambig"]:
                zero_solved += 1
            else:
                amb_pas.append(rr["acc_passive"])
                amb_qr.append(rr["queries"])
                amb_qe.append(re["queries"])
                amb_r1.append(rr["acc_1q"])
                amb_e1.append(re["acc_1q"])
                amb_ru.append(int(rr["uniq_1q"]))
                amb_eu.append(int(re["uniq_1q"]))
        na = len(amb_qr)
        if na == 0:
            print(f"  Random k={k_miss} (N={N_vs}) | ZeroQ-Solved:{zero_solved:2d}/{N_vs} | AmbigSubset(n= 0): all uniquely determined at 0 queries")
        else:
            print(
                f"  Random k={k_miss} (N={N_vs}) | ZeroQ-Solved:{zero_solved:2d}/{N_vs} | AmbigSubset(n={na:2d}): Passive:{100*sum(amb_pas)/na:5.1f}%"
                f" | Rand:{sum(amb_qr)/na:4.2f}q(1qRem:{100*sum(amb_r1)/na:5.1f}%,1qUniq:{sum(amb_ru):2d}/{na})"
                f" | MaxEnt:{sum(amb_qe)/na:4.2f}q(1qRem:{100*sum(amb_e1)/na:5.1f}%,1qUniq:{sum(amb_eu):2d}/{na})"
            )

    # Non-Latin Probing vs Singleton-Stopping Control:
    # Target agrees with a valid complete mapping on ALL initially seen orbits (V_Latin nonempty at init!),
    # and repeats a seen value on every omitted orbit (so ANY 1st omitted query contradicts Latin).
    # Isolates singleton-stopping blindness (k=4) vs probing-triggered falsification (k=6), NOT entropy-specific falsification!
    for k_nl in (4, 6):
        act_fals, init_nonempty_cnt, init_ambig_cnt = 0, 0, 0
        for s in range(20):
            rng_nl = random.Random(make_seed(seed_offset, "m3b_nonlatin", k_nl, s))
            base = list(rng_nl.choice(cmaps_z9))
            omit = set(rng_nl.sample(range(9), k_nl))
            init_seen = set(range(9)) - omit
            seen_vals = [base[d] for d in init_seen]
            for d in omit:
                base[d] = rng_nl.choice(seen_vals)
            r_nl = run_active_vs(tuple(base), init_seen, "Active-MaxEntropy", rng_nl)
            init_nonempty_cnt += int(not r_nl["init_empty"])
            init_ambig_cnt += int(r_nl["init_ambig"])
            if (not r_nl["init_empty"]) and r_nl["falsified"] and r_nl["queries"] == k_nl:
                act_fals += 1
        print(f"  Non-Latin Probing-vs-Stopping Control (k={k_nl}, any 1st omitted query contradicts Latin): InitNonEmpty={init_nonempty_cnt}/20, InitAmbig={init_ambig_cnt}/20, Falsified&Fallback={act_fals}/20")


# ==============================================================================
# MODULE 4: PHYSICAL VALIDATION TIER & DECOUPLED LIFECYCLE / CLOCK FIXTURES
# ==============================================================================

def make_public_view(world: Any, transcript: Optional[List[Tuple[int, int, int]]] = None) -> Any:
    """In-process API-hygiene wrapper (closure only). Optional external TranscriptRecorder for coupled audits."""
    class PublicWorldView:
        __slots__ = ()

        @property
        def n_actions(self) -> int:
            return world.n_actions

        @property
        def n_symbols(self) -> int:
            return world.n_symbols

        def observe(self) -> Tuple[int, int]:
            return world.public_observe()

        def step(self, action: int) -> Tuple[int, int]:
            obs = world.public_step(action)
            if transcript is not None:
                transcript.append((action, obs[0], obs[1]))
            return obs

    return PublicWorldView()


class ResetFreePhysicalWorld:
    def __init__(
        self,
        n_states: int,
        n_actions: int,
        M: int,
        transitions: Dict[Tuple[int, int], int],
        regions: List[Dict[str, Any]],
        lam_r: float,
        eta: float,
        rng: random.Random,
        deltas: Optional[Dict[Tuple[int, int], Tuple[int, ...]]] = None,
        start_state: int = 0,
    ):
        self.n_states = n_states
        self.n_actions = n_actions
        self.n_symbols = M
        self.M = M
        self.transitions = dict(transitions)
        self.regions = [dict(r) for r in regions]
        self.lam_r = lam_r
        self.eta = eta
        self.rng = rng
        self.deltas = dict(deltas) if deltas is not None else {}
        self._state = start_state
        self._ticks = 0
        self._ident = tuple(range(M))
        self._q = self._ident
        self._r_state: List[int] = [0] * n_states
        self._refresh_epoch()
        self._last_obs = self._emit(self._state)

    def _refresh_epoch(self) -> None:
        self._r_state = [self.rng.randrange(self.M) for _ in range(self.n_states)]
        if self.regions and self.regions[0].get("group_G"):
            self._q = self.rng.choice(self.regions[0]["group_G"])
        else:
            self._q = self._ident
        for reg in self.regions:
            if reg["theta"] == 1:
                s0, s1, s2 = reg["states"]
                self._r_state[s2] = reg["tab"][self._r_state[s0]][self._r_state[s1]]

    def _emit(self, st: int) -> Tuple[int, int]:
        clean = self._q[self._r_state[st]]
        return (st, noisy_sample_sym(clean, self.M, self.eta, self.rng))

    def public_observe(self) -> Tuple[int, int]:
        return self._last_obs

    def public_step(self, action: int) -> Tuple[int, int]:
        prev_st = self._state
        nxt_st = self.transitions[(prev_st, action)]
        self._state = nxt_st
        self._ticks += 1
        d_perm = self.deltas.get((prev_st, action))
        if d_perm is not None:
            self._q = compose(d_perm, self._q)
        if self.rng.random() < self.lam_r:
            self._refresh_epoch()
        self._last_obs = self._emit(self._state)
        return self._last_obs

    def apply_sink_drift(self, sink_state: int, affected_states: Iterable[int]) -> None:
        for st in affected_states:
            for a in range(self.n_actions):
                self.transitions[(st, a)] = sink_state


class PhysicalLivingMap:
    def __init__(self, n_actions: int):
        self.n_actions = n_actions
        self.edges: Dict[Tuple[int, int], int] = {}
        self.states: Set[int] = set()

    def record(self, s_from: int, act: int, s_to: int) -> None:
        self.states.add(s_from)
        self.states.add(s_to)
        self.edges[(s_from, act)] = s_to

    def invalidate_from(self, s_from: int, act: int, s_to: int) -> None:
        self.edges[(s_from, act)] = s_to
        self.states.add(s_to)

    def shortest_path(self, src: int, dst: int) -> Optional[List[int]]:
        if src == dst:
            return []
        q = deque([(src, [])])
        vis = {src}
        while q:
            u, path = q.popleft()
            for a in range(self.n_actions):
                v = self.edges.get((u, a))
                if v is not None and v not in vis:
                    np = path + [a]
                    if v == dst:
                        return np
                    vis.add(v)
                    q.append((v, np))
        return None

    def enumerate_ordered_3state_walks(self) -> List[Tuple[int, int, int, int, int]]:
        walks, seen = [], set()
        for s0 in sorted(self.states):
            for a1 in range(self.n_actions):
                s1 = self.edges.get((s0, a1))
                if s1 is None or s1 == s0:
                    continue
                for a2 in range(self.n_actions):
                    s2 = self.edges.get((s1, a2))
                    if s2 is None or s2 == s0 or s2 == s1:
                        continue
                    key = (s0, a1, s1, a2, s2)
                    if key not in seen:
                        seen.add(key)
                        walks.append(key)
        return walks


# Matched stake grid across BOTH e-processes so lens comparisons are never confounded by bet grids!
SHARED_EPROCESS_STAKES = [0.05, 0.15, 0.35, 0.60, 0.85]


class PreTupleTotalPredictorEProcess:
    """Pre-tuple total-predictor coincidence e-process (matched stake grid)."""

    def __init__(self, M: int, lam_lb: float, eta_assumed: float):
        self.M = M
        self.lam_lb = lam_lb
        self.a_cap = max(1.0 - eta_assumed, eta_assumed / max(1, M - 1))
        self.counts = [[Counter() for _ in range(M)] for _ in range(M)]
        self.stakes = list(SHARED_EPROCESS_STAKES)
        self.log_e = [0.0 for _ in self.stakes]

    def update(self, x: int, y: int, z: int, elapsed_gap: Optional[int]) -> float:
        p0 = (1.0 / self.M) if elapsed_gap is None else (
            (1.0 / self.M) + ((1.0 - self.lam_lb) ** elapsed_gap) * (self.a_cap - 1.0 / self.M)
        )
        cnt = self.counts[x][y]
        pred = max(range(self.M), key=lambda a: (cnt[a], -a)) if cnt else 0
        hit = 1.0 if z == pred else 0.0
        for i, w in enumerate(self.stakes):
            self.log_e[i] += math.log(max(1e-15, 1.0 + w * (hit - p0) / p0))
        self.counts[x][y][z] += 1
        return self.e_value()

    def e_value(self) -> float:
        return math.exp(logsumexp(self.log_e) - math.log(len(self.stakes)))


class LensEProcess:
    """Pre-tuple e-process for a TransportLens (identical stake grid to PreTupleTotalPredictorEProcess)."""

    def __init__(self, lens: MorphismTransportLens, lam_lb: float, eta_assumed: float):
        self.lens = lens
        self.M = lens.M
        self.lam_lb = lam_lb
        self.a_cap = max(1.0 - eta_assumed, eta_assumed / max(1, self.M - 1))
        self.orb_counts: List[List[int]] = [[0] * self.M for _ in range(len(lens.orbits))]
        self.stakes = list(SHARED_EPROCESS_STAKES)
        self.log_e = [0.0 for _ in self.stakes]

    def update(self, x: int, y: int, z: int, elapsed_gap: Optional[int]) -> float:
        p0 = (1.0 / self.M) if elapsed_gap is None else (
            (1.0 / self.M) + ((1.0 - self.lam_lb) ** elapsed_gap) * (self.a_cap - 1.0 / self.M)
        )
        q = (x, y)
        j = self.lens.pair_to_orb[q]
        Y_j = self.lens.admissible[j]
        if Y_j:
            best_a = max(Y_j, key=lambda a: (self.orb_counts[j][a], -a))
            pred = self.lens.transporter[q][best_a]
        else:
            pred = 0
        hit = 1.0 if z == pred else 0.0
        for i, w in enumerate(self.stakes):
            self.log_e[i] += math.log(max(1e-15, 1.0 + w * (hit - p0) / p0))
        for a in Y_j:
            if self.lens.transporter[q][a] == z:
                self.orb_counts[j][a] += 1
        return self.e_value()

    def e_value(self) -> float:
        return math.exp(logsumexp(self.log_e) - math.log(len(self.stakes)))


def navigate_and_read_walk(
    view: Any, lmap: PhysicalLivingMap, walk: Tuple[int, int, int, int, int], max_nav_steps: int = 20
) -> Tuple[Optional[Tuple[int, int, int]], int]:
    s0, a1, s1, a2, s2 = walk
    ticks = 0
    st, y = view.observe()
    if st != s0:
        path = lmap.shortest_path(st, s0)
        if path is None:
            return None, ticks
        for act in path[:max_nav_steps]:
            prev = st
            st, y = view.step(act)
            ticks += 1
            if lmap.edges.get((prev, act)) != st:
                lmap.invalidate_from(prev, act, st)
            if st == s0:
                break
        if st != s0:
            return None, ticks
    y0 = y
    st1, y1 = view.step(a1)
    ticks += 1
    if st1 != s1:
        lmap.invalidate_from(s0, a1, st1)
        return None, ticks
    st2, y2 = view.step(a2)
    ticks += 1
    if st2 != s2:
        lmap.invalidate_from(s1, a2, st2)
        return None, ticks
    return (y0, y1, y2), ticks


def wait_gap(view: Any, lmap: PhysicalLivingMap, gap: int, rng: random.Random) -> int:
    ticks = 0
    for _ in range(gap):
        prev, _ = view.observe()
        act = rng.randrange(view.n_actions)
        nxt, _ = view.step(act)
        lmap.record(prev, act, nxt)
        ticks += 1
    return ticks


def orient_3state_observations(
    raw_triples: Sequence[Tuple[int, int, int]],
    walk_states: Tuple[int, int, int],
    M: int,
    eta_eff: float,
    lens: Optional[MorphismTransportLens] = None,
) -> Tuple[Tuple[int, int, int], List[Tuple[int, int, int]]]:
    """Working heuristic cyclic orientation selector on already-collected triples (0 extra ticks)."""
    s0, s1, s2 = walk_states
    rotations = [
        ((s0, s1, s2), [(a, b, c) for (a, b, c) in raw_triples]),
        ((s1, s2, s0), [(b, c, a) for (a, b, c) in raw_triples]),
        ((s2, s0, s1), [(c, a, b) for (a, b, c) in raw_triples]),
    ]
    best_st, best_obs, best_ll = rotations[0][0], rotations[0][1], -math.inf
    scorer = MorphismTransportLens(frozenset([tuple(range(M))]), M) if lens is None else lens
    for st_rot, obs_rot in rotations:
        ll = scorer.channel_marginal_loglik(obs_rot, eta=eta_eff)
        if ll > best_ll:
            best_ll, best_st, best_obs = ll, st_rot, obs_rot
    return best_st, best_obs


def run_module_4(m1: Dict[str, Any], seed_offset: int) -> None:
    print("\n" + "=" * 78)
    print("MODULE 4: PHYSICAL VALIDATION TIER & DECOUPLED LIFECYCLE / CLOCK FIXTURES")
    print("=" * 78)

    s4, d4, z9 = m1["s4"], m1["d4"], m1["z9"]

    # ------------------------------------------------------------------
    # [4A-1] Paired Scripted Regression (s49_path.py): Matched 160-Attempt Budget, Fresh Paired Worlds
    # ------------------------------------------------------------------
    print("\n[4A-1] Paired Scripted Regression (s49_path.py): Matched 160-Attempt Budget, Ordered (0,1,2) Supplied to Both Arms (N=20)")
    N_p = 20
    G_D4_list = sorted(d4["G_D4"])
    lens_d4 = MorphismTransportLens(d4["G_D4"], 8)
    s_refl = tuple(d4_mul(4, x) for x in range(8))
    trans_p = {
        (0, 0): 1, (0, 1): 1, (0, 2): 0,
        (1, 0): 0, (1, 1): 0, (1, 2): 2,
        (2, 0): 0, (2, 1): 0, (2, 2): 2,
    }
    deltas_p = {(0, 0): s_refl}
    eta_eff_d4 = 0.20

    fs_exact, ord_exact = 0, 0
    fs_ok_tot, ord_ok_tot, fs_ticks_tot, ord_ticks_tot = 0, 0, 0, 0
    for s in range(N_p):
        for arm in ("frozenset", "ordered"):
            rng_w = random.Random(make_seed(seed_offset, "m4a1_world", s))
            rng_a = random.Random(make_seed(seed_offset, "m4a1_agent", s))
            w = ResetFreePhysicalWorld(
                n_states=3, n_actions=3, M=8, transitions=trans_p,
                regions=[{"states": (0, 1, 2), "tab": d4["tab1"], "theta": 1, "group_G": G_D4_list}],
                lam_r=0.04, eta=0.05, rng=rng_w, deltas=deltas_p,
            )
            view = make_public_view(w)
            lmap = PhysicalLivingMap(3)
            tk_arm = 0
            for _ in range(60):
                st, _ = view.observe()
                unexp = [a for a in range(3) if (st, a) not in lmap.edges]
                a = rng_a.choice(unexp) if unexp else rng_a.randrange(3)
                nxt, _ = view.step(a)
                lmap.record(st, a, nxt)
                tk_arm += 1
            cand = [wk for wk in lmap.enumerate_ordered_3state_walks() if (wk[0], wk[2], wk[4]) == (0, 1, 2)]
            assert len(cand) == 2, f"Expected exactly 2 ordered walks for (0,1,2), got {len(cand)}"
            if arm == "frozenset":
                obs = []
                for _ in range(160):
                    tk_arm += wait_gap(view, lmap, 15, rng_a)
                    tri, tk = navigate_and_read_walk(view, lmap, cand[0])
                    tk_arm += tk
                    if tri is not None:
                        obs.append(tri)
                fs_ok_tot += len(obs)
                fs_ticks_tot += tk_arm
                fs_exact += int(evaluate_morphism_predictor(d4["tab1"], obs, lens_d4, eta=eta_eff_d4)["exact_m2"])
            else:
                best_wk, best_ll, best_obs = None, -math.inf, []
                ok_cnt = 0
                for wk in cand:
                    obs_wk = []
                    for _ in range(40):
                        tk_arm += wait_gap(view, lmap, 15, rng_a)
                        tri, tk = navigate_and_read_walk(view, lmap, wk)
                        tk_arm += tk
                        if tri is not None:
                            obs_wk.append(tri)
                    ok_cnt += len(obs_wk)
                    ll_wk = lens_d4.channel_marginal_loglik(obs_wk, eta=eta_eff_d4)
                    if ll_wk > best_ll:
                        best_ll, best_wk, best_obs = ll_wk, wk, obs_wk
                for _ in range(80):
                    tk_arm += wait_gap(view, lmap, 15, rng_a)
                    tri, tk = navigate_and_read_walk(view, lmap, best_wk)
                    tk_arm += tk
                    if tri is not None:
                        best_obs.append(tri)
                        ok_cnt += 1
                ord_ok_tot += ok_cnt
                ord_ticks_tot += tk_arm
                ord_exact += int(evaluate_morphism_predictor(d4["tab1"], best_obs, lens_d4, eta=eta_eff_d4)["exact_m2"])
    print(
        f"  Frozenset-Dedup (160 att, mean ok={fs_ok_tot/N_p:.1f}, {fs_ticks_tot/N_p:.0f} ticks) Exact64: {fs_exact}/{N_p} {fmt_ci(fs_exact, N_p)}"
        f" | Ordered-Path-Score (40x2+80=160 att, mean ok={ord_ok_tot/N_p:.1f}, {ord_ticks_tot/N_p:.0f} ticks) Exact64: {ord_exact}/{N_p} {fmt_ci(ord_exact, N_p)}"
    )

    # ------------------------------------------------------------------
    # [4A-2] Unordered Two-Region Physical Bootstrapping (Zero Supplied Path IDs, Length 3, deltas=0)
    # ------------------------------------------------------------------
    print("\n[4A-2] Unordered Two-Region Physical Bootstrapping (Zero Supplied Path IDs, Length 3, deltas=0, Relabeled)")
    base_trans_7 = {
        (0, 0): 1, (1, 0): 2, (2, 0): 0, (3, 0): 4, (4, 0): 5, (5, 0): 3, (6, 0): 0,
        (0, 1): 3, (3, 1): 0, (1, 1): 6, (2, 1): 0, (4, 1): 3, (5, 1): 3, (6, 1): 3,
        (0, 2): 6, (6, 2): 6, (1, 2): 1, (2, 2): 2, (3, 2): 6, (4, 2): 4, (5, 2): 5,
    }
    G_S4_list = sorted(s4["G_S4"])
    M6 = 6

    def table_inv_first_arg(tab: Sequence[Sequence[int]]) -> List[List[int]]:
        M = len(tab)
        out = [[-1] * M for _ in range(M)]
        for x in range(M):
            for y in range(M):
                z = tab[x][y]
                assert out[y][z] == -1
                out[y][z] = x
        return out

    def build_relabeled_7state_world(
        theta1: int, theta2: int, tab2_target: List[List[int]], rng: random.Random
    ) -> Tuple[ResetFreePhysicalWorld, Dict[str, Any]]:
        st_perm = list(range(7))
        rng.shuffle(st_perm)
        act_perm = list(range(3))
        rng.shuffle(act_perm)
        sym_perm = list(range(M6))
        rng.shuffle(sym_perm)
        inv_sym = invert_perm(tuple(sym_perm))
        trans = {(st_perm[u], act_perm[a]): st_perm[v] for (u, a), v in base_trans_7.items()}
        t1_p = permute_table(s4["tab_s4_1"], sym_perm)
        t2_p = permute_table(tab2_target, sym_perm)
        G_p = [tuple(sym_perm[g[inv_sym[x]]] for x in range(M6)) for g in G_S4_list]
        regs = [
            {"states": (st_perm[0], st_perm[1], st_perm[2]), "tab": t1_p, "theta": theta1, "group_G": G_p},
            {"states": (st_perm[3], st_perm[4], st_perm[5]), "tab": t2_p, "theta": theta2, "group_G": G_p},
        ]
        w = ResetFreePhysicalWorld(
            n_states=7, n_actions=3, M=M6, transitions=trans, regions=regs,
            lam_r=0.06, eta=0.04, rng=rng, deltas={}, start_state=st_perm[rng.randrange(7)],
        )
        r1 = (st_perm[0], st_perm[1], st_perm[2])
        r2 = (st_perm[3], st_perm[4], st_perm[5])
        truth = {
            "reg1_states": r1, "reg2_states": r2, "t1": t1_p, "t2": t2_p,
            "reg1_tables": {r1: t1_p, (r1[1], r1[2], r1[0]): table_inv_first_arg(t1_p)},
            "reg2_tables": {r2: t2_p, (r2[1], r2[2], r2[0]): table_inv_first_arg(t2_p)},
            "G_true": frozenset(G_p),
        }
        return w, truth

    def run_autonomous_bootstrap_agent(
        view: Any,
        use_transfer: bool,
        rng_a: random.Random,
        reg2_tuple_budget: int = 24,
    ) -> Dict[str, Any]:
        """Pure PublicWorldView agent — receives ZERO truth/meta arguments.
        Stage 1 (all-null): symbol-independent round-robin + per-walk reduced-filtration Bonferroni union bound (FWER <= 1/40).
        Stage 2: spacing wait + matched-stake threshold-triggered heuristic (NOT a global-filtration FWER proof)."""
        M = view.n_symbols
        lmap = PhysicalLivingMap(view.n_actions)
        tot_ticks = 0
        for _ in range(300):
            st, _ = view.observe()
            unexp = [a for a in range(view.n_actions) if (st, a) not in lmap.edges]
            act = rng_a.choice(unexp) if unexp else rng_a.randrange(view.n_actions)
            nxt, _ = view.step(act)
            lmap.record(st, act, nxt)
            tot_ticks += 1
            if len(lmap.edges) == 21:
                break

        all_walks = lmap.enumerate_ordered_3state_walks()
        L = len(all_walks)
        A_stage1 = float(L) * 40.0
        lam_lb, eta_ass, eta_eff = 0.05, 0.04, 0.22
        min_gap = 42

        # Stage 1: Deterministic symbol-independent round-robin schedule until first threshold crossing
        eprocs = {wk: PreTupleTotalPredictorEProcess(M, lam_lb, eta_ass) for wk in all_walks}
        raw_hist: Dict[Tuple[int, int, int, int, int], List[Tuple[int, int, int]]] = {wk: [] for wk in all_walks}
        last_tick: Dict[Tuple[int, int, int, int, int], Optional[int]] = {wk: None for wk in all_walks}
        s1_walk = None
        for _ in range(55):
            for wk in all_walks:
                lt = last_tick[wk]
                if lt is not None and (tot_ticks - lt) < min_gap:
                    tot_ticks += wait_gap(view, lmap, min_gap - (tot_ticks - lt), rng_a)
                tri, tk = navigate_and_read_walk(view, lmap, wk)
                tot_ticks += tk
                if tri is not None:
                    egap = None if lt is None else (tot_ticks - lt)
                    last_tick[wk] = tot_ticks
                    raw_hist[wk].append(tri)
                    if eprocs[wk].update(*tri, elapsed_gap=egap) >= A_stage1:
                        s1_walk = wk
                        break
            if s1_walk is not None:
                break

        if s1_walk is None:
            return {"s1_walk": None, "s1_st": None, "G_hat": frozenset([tuple(range(M))]), "g_status": "none", "s2_walk": None, "s2_st": None, "s2_pred": None, "ticks": tot_ticks}

        s1_raw = list(raw_hist[s1_walk])
        for _ in range(300):
            tot_ticks += wait_gap(view, lmap, 10, rng_a)
            tri, tk = navigate_and_read_walk(view, lmap, s1_walk)
            tot_ticks += tk
            if tri is not None:
                s1_raw.append(tri)
        s1_st, s1_oriented = orient_3state_observations(s1_raw, (s1_walk[0], s1_walk[2], s1_walk[4]), M, eta_eff=eta_eff)
        s1_counts = [[Counter() for _ in range(M)] for _ in range(M)]
        for x, y, z in s1_oriented:
            s1_counts[x][y][z] += 1
        G_hat, _, g_status = extract_aut_group_from_noisy_counts(s1_counts, M, eta=eta_eff, min_post=0.92)

        # Stage 2: spacing wait (steps still traverse the graph) + matched-stake threshold-triggered heuristic
        s1_states = set(s1_st)
        r2_walks = [wk for wk in all_walks if {wk[0], wk[2], wk[4]}.isdisjoint(s1_states)]
        if not r2_walks:
            return {"s1_walk": s1_walk, "s1_st": s1_st, "G_hat": G_hat, "g_status": g_status, "s2_walk": None, "s2_st": None, "s2_pred": None, "ticks": tot_ticks}

        stage2_entry_tick = tot_ticks
        tot_ticks += wait_gap(view, lmap, min_gap, rng_a)
        A_stage2 = float(len(r2_walks)) * 40.0
        s2_walk = None
        s2_obs_map: Dict[Tuple[int, int, int, int, int], List[Tuple[int, int, int]]] = {wk: [] for wk in r2_walks}
        last_tick_r2: Dict[Tuple[int, int, int, int, int], int] = {wk: stage2_entry_tick for wk in r2_walks}
        if use_transfer and len(G_hat) > 1:
            lens_g = MorphismTransportLens(G_hat, M)
            r2_eprocs = {wk: LensEProcess(lens_g, lam_lb, eta_ass) for wk in r2_walks}
        else:
            r2_eprocs = {wk: PreTupleTotalPredictorEProcess(M, lam_lb, eta_ass) for wk in r2_walks}

        for _ in range(reg2_tuple_budget):
            for wk in r2_walks:
                lt = last_tick_r2[wk]
                if (tot_ticks - lt) < min_gap:
                    tot_ticks += wait_gap(view, lmap, min_gap - (tot_ticks - lt), rng_a)
                tri, tk = navigate_and_read_walk(view, lmap, wk)
                tot_ticks += tk
                if tri is not None:
                    egap = tot_ticks - lt
                    last_tick_r2[wk] = tot_ticks
                    s2_obs_map[wk].append(tri)
                    if r2_eprocs[wk].update(*tri, elapsed_gap=egap) >= A_stage2:
                        s2_walk = wk
                        break
            if s2_walk is not None:
                break

        if s2_walk is None:
            return {"s1_walk": s1_walk, "s1_st": s1_st, "G_hat": G_hat, "g_status": g_status, "s2_walk": None, "s2_st": None, "s2_pred": None, "ticks": tot_ticks}

        s2_raw = list(s2_obs_map[s2_walk])
        fill_att = 0
        while len(s2_raw) < reg2_tuple_budget and fill_att < 80:
            fill_att += 1
            tot_ticks += wait_gap(view, lmap, 14, rng_a)
            tri, tk = navigate_and_read_walk(view, lmap, s2_walk)
            tot_ticks += tk
            if tri is not None:
                s2_raw.append(tri)

        orient_lens = MorphismTransportLens(G_hat, M) if (use_transfer and len(G_hat) > 1) else None
        s2_st, s2_obs = orient_3state_observations(s2_raw, (s2_walk[0], s2_walk[2], s2_walk[4]), M, eta_eff=eta_eff, lens=orient_lens)
        if use_transfer and len(G_hat) > 1:
            subs_h = enumerate_all_subgroups(G_hat, M)
            cache_h = {H: MorphismTransportLens(H, M) for H in subs_h}
            _, best_lens, _ = select_subgroup_by_channel_ml(s2_obs, subs_h, cache_h, eta=eta_eff)
        else:
            best_lens = MorphismTransportLens(frozenset([tuple(range(M))]), M)
        rep_s2, _ = best_lens.fit_posterior_map(s2_obs, eta=eta_eff)
        pred_tab = [[best_lens.predict((x, y), rep_s2) for y in range(M)] for x in range(M)]
        return {
            "s1_walk": s1_walk, "s1_st": s1_st, "G_hat": G_hat, "g_status": g_status,
            "s2_walk": s2_walk, "s2_st": s2_st, "s2_pred": pred_tab, "ticks": tot_ticks,
        }

    N_boot = 20
    # 1. Stage-1 All-Null (same physical dynamics, theta1=theta2=0; reduced-filtration Bonferroni union bound FWER <= 1/40)
    null_fp = 0
    for s in range(N_boot):
        w_n, _ = build_relabeled_7state_world(0, 0, s4["tab_s4_2"], random.Random(make_seed(seed_offset, "m4a2_null_w", s)))
        out_n = run_autonomous_bootstrap_agent(make_public_view(w_n), True, random.Random(make_seed(seed_offset, "m4a2_null_a", s)))
        if out_n["s1_walk"] is not None:
            null_fp += 1
    print(f"  Stage-1 All-Null (same physical dynamics, reduced-filtration Bonferroni A=40*L, N={N_boot}): Crossings = {null_fp}/{N_boot} {fmt_ci(null_fp, N_boot)}")

    # 2. Unordered Two-Region S4 Bootstrapping (both regions active; Stage 2 is a threshold-triggered heuristic)
    for use_tr, tag in [(False, "No-Transfer (ColdStart)"), (True, "With-Transfer (Auto Aut->Sub)")]:
        s1_valid, g_exact, s2_valid, s2_ex, dir_12, dir_21, ex_12, ex_21 = 0, 0, 0, 0, 0, 0, 0, 0
        g_st_cnt: Counter = Counter()
        accs, tks = [], []
        for s in range(N_boot):
            w_b, tr_b = build_relabeled_7state_world(1, 1, s4["tab_s4_2"], random.Random(make_seed(seed_offset, "m4a2_boot_w", s)))
            out = run_autonomous_bootstrap_agent(make_public_view(w_b), use_tr, random.Random(make_seed(seed_offset, "m4a2_boot_a", s)), reg2_tuple_budget=24)
            tks.append(out["ticks"])
            g_st_cnt[out["g_status"]] += 1
            s1_st, s2_st = out["s1_st"], out["s2_st"]
            s1_is_r1 = (s1_st is not None) and (set(s1_st) == set(tr_b["reg1_states"]))
            s1_is_r2 = (s1_st is not None) and (set(s1_st) == set(tr_b["reg2_states"]))
            if s1_is_r1 or s1_is_r2:
                s1_valid += 1
            if out["G_hat"] == tr_b["G_true"]:
                g_exact += 1
            target_tables = tr_b["reg2_tables"] if s1_is_r1 else (tr_b["reg1_tables"] if s1_is_r2 else {})
            if s2_st in target_tables and out["s2_pred"] is not None:
                s2_valid += 1
                if s1_is_r1:
                    dir_12 += 1
                else:
                    dir_21 += 1
                t_tgt = target_tables[s2_st]
                pred_t = out["s2_pred"]
                hit = sum((1.0 if pred_t[x][y] == t_tgt[x][y] else 0.0) if pred_t[x][y] is not None else (1.0 / M6) for x in range(M6) for y in range(M6)) / (M6 * M6)
                exact = all(pred_t[x][y] == t_tgt[x][y] for x in range(M6) for y in range(M6))
                s2_ex += int(exact)
                if exact:
                    if s1_is_r1:
                        ex_12 += 1
                    else:
                        ex_21 += 1
                accs.append(hit)
            else:
                accs.append(1.0 / M6)
        print(
            f"  S4 Two-Region {tag:29s} | S1-Set:{s1_valid:2d}/{N_boot} (ExactG:{g_exact:2d}, ext={dict(g_st_cnt)}) | S2-Other:{s2_valid:2d}/{N_boot} (1->2:{dir_12},2->1:{dir_21}) | S2-Exact36:{s2_ex:2d}/{N_boot} (1->2:{ex_12},2->1:{ex_21}) {fmt_ci(s2_ex, N_boot)} | Recon:{100*sum(accs)/N_boot:5.1f}% | Ticks:{sum(tks)/N_boot:6.1f}t"
        )

    # ------------------------------------------------------------------
    # [4B] Three-Clock Fixtures, Coupled Trace/State Invariance,
    #      Orientation-Safe Sink Lifecycle, & IID Calib/Drift Fixtures
    # ------------------------------------------------------------------
    print("\n[4B] Three-Clock Fixtures, Coupled Null-Intervention Invariance & Orientation-Safe Lifecycle Tests")

    # 4B-1: Three-Scene Clock Fixture
    class ThreeClockBeliefTracker:
        def __init__(self, eps: float = 0.01):
            self.eps = eps
            self.stored_content: Optional[Tuple[int, ...]] = None
            self.confirm_post_h0: float = 0.5
            self.validity_prob: float = 1.0
            self.last_obs_id: int = -1

        def store(self, content: Tuple[int, ...]) -> None:
            self.stored_content = content
            self.validity_prob = 1.0

        def on_silent_frame(self) -> None:
            return

        def on_contact(self, obs_id: int, matches: bool) -> None:
            if obs_id <= self.last_obs_id:
                return
            self.last_obs_id = obs_id
            if matches:
                num = self.confirm_post_h0
                self.confirm_post_h0 = num / (num + (1.0 - num) * 0.5)
                self.validity_prob = 1.0
            else:
                self.confirm_post_h0 = 0.0
                self.validity_prob = 0.0

        def on_unobserved_physical_ticks(self, W_phys: int) -> None:
            self.validity_prob = 0.5 + (self.validity_prob - 0.5) * ((1.0 - 2.0 * self.eps) ** W_phys)

    tr = ThreeClockBeliefTracker(eps=0.01)
    tr.store((0, 2, 4))
    b0 = tr.confirm_post_h0
    for _ in range(500):
        tr.on_silent_frame()
    assert tr.confirm_post_h0 == b0 == 0.5
    tr.on_contact(1, True); b1 = tr.confirm_post_h0
    for _ in range(10):
        tr.on_contact(1, True)
    assert tr.confirm_post_h0 == b1
    tr.on_contact(2, True); b2 = tr.confirm_post_h0
    tr.on_contact(3, True); b3 = tr.confirm_post_h0
    tr.on_unobserved_physical_ticks(50); v50 = tr.validity_prob
    assert tr.stored_content == (0, 2, 4) and abs(b1 - 2/3) < 1e-12 and abs(b2 - 4/5) < 1e-12 and abs(b3 - 8/9) < 1e-12
    print(f"  [4B-1 Three-Scene Fixture] Silent(500): {b0:.4f} | Replay(10x): 0-delta | Fresh(1,2,3): {b1:.4f},{b2:.4f},{b3:.4f} | UnobsPhys(50t): val={v50:.4f}, content intact=True")

    class DecoupledLifecycleController:
        """Orientation-safe lifecycle controller: install -> monitor -> suspend -> heuristic search -> reinstall -> monitor."""
        def __init__(self, M: int, enable_revision_hooks: bool = True):
            self.M = M
            self.enable_revision_hooks = enable_revision_hooks
            self.status: str = "DISCOVERING"
            self.active_walk: Optional[Tuple[int, int, int, int, int]] = None
            self.active_st: Optional[Tuple[int, int, int]] = None
            self.active_rot: int = 0
            self.active_G: Optional[frozenset] = None
            self.active_rep_map: Optional[List[Optional[int]]] = None
            self.suspended_archive: List[Dict[str, Any]] = []
            self.mon_checks: int = 0
            self.mon_hits: int = 0
            self.consec_unreach: int = 0
            self.sr_stat: float = 0.0
            self.sr_installed: bool = False
            self.sr_nominal_p1: float = 0.0

        def install(self, walk, st_orient, G, rep_map, sr_installed: bool = True, sr_nominal_p1: float = 0.70) -> None:
            w_st = (walk[0], walk[2], walk[4])
            if st_orient == w_st:
                rot = 0
            elif st_orient == (w_st[1], w_st[2], w_st[0]):
                rot = 1
            elif st_orient == (w_st[2], w_st[0], w_st[1]):
                rot = 2
            else:
                raise ValueError(f"st_orient {st_orient} is not a cyclic rotation of walk states {w_st}")
            self.active_walk = walk
            self.active_st = st_orient
            self.active_rot = rot
            self.active_G = G
            self.active_rep_map = list(rep_map)
            self.sr_installed = sr_installed
            self.sr_nominal_p1 = sr_nominal_p1
            self.sr_stat = 0.0
            self.consec_unreach = 0
            if sr_installed:
                self.status = "ACTIVE_INSTALLED"
            elif self.enable_revision_hooks:
                self.status = "UNMONITORED_CALIB_FAILED"
            else:
                self.status = "ACTIVE_INSTALLED"

        def _clear_active_fields(self) -> None:
            self.active_walk = None
            self.active_st = None
            self.active_rot = 0
            self.active_G = None
            self.active_rep_map = None
            self.sr_installed = False
            self.sr_nominal_p1 = 0.0
            self.sr_stat = 0.0

        def full_state_without_flag(self) -> Dict[str, Any]:
            d = dict(self.__dict__)
            d.pop("enable_revision_hooks", None)
            return d

        def monitor_step(
            self, view: Any, lmap: PhysicalLivingMap, rng_a: random.Random,
            gap: int = 8, sr_A: float = 100.0, p_null_drift: float = 1.0 / 6.0,
        ) -> Tuple[str, int]:
            if self.status == "UNMONITORED_CALIB_FAILED":
                return "abstained_calib_failed", 0
            if self.status != "ACTIVE_INSTALLED" or self.active_walk is None or self.active_G is None or self.active_rep_map is None:
                return "not_active", 0
            ticks = wait_gap(view, lmap, gap, rng_a)
            tri, tk = navigate_and_read_walk(view, lmap, self.active_walk)
            ticks += tk
            if tri is None:
                self.consec_unreach += 1
                if self.enable_revision_hooks and self.consec_unreach >= 2:
                    self.suspended_archive.append({
                        "walk": self.active_walk, "st": self.active_st, "rot": self.active_rot,
                        "G": self.active_G, "rep_map": list(self.active_rep_map), "reason": "path_unreachable",
                    })
                    self._clear_active_fields()
                    self.status = "SUSPENDED_UNVERIFIED"
                    return "suspended_unreachable", ticks
                return "insufficient_data", ticks
            self.consec_unreach = 0
            self.mon_checks += 1
            # Rotate raw walk triple into active_st orientation BEFORE scoring!
            r = self.active_rot
            tri_o = (tri[r], tri[(r + 1) % 3], tri[(r + 2) % 3])
            lens = MorphismTransportLens(self.active_G, self.M)
            pred = lens.predict((tri_o[0], tri_o[1]), self.active_rep_map)
            hit = 1 if pred == tri_o[2] else 0
            self.mon_hits += hit
            p1 = max(p_null_drift + 0.05, min(0.95, self.sr_nominal_p1))
            lr = (p_null_drift / p1) if hit == 1 else ((1.0 - p_null_drift) / (1.0 - p1))
            self.sr_stat = (1.0 + self.sr_stat) * lr
            if self.enable_revision_hooks and self.sr_stat >= sr_A:
                self._clear_active_fields()
                self.status = "FALSIFIED_REVISED"
                self.sr_stat = 0.0
                return "drift_alarm", ticks
            return "ok", ticks

        def discover_and_install_from_archive(
            self, view: Any, rng_a: random.Random, min_gap: int = 42, eta_eff: float = 0.22
        ) -> Tuple[bool, Optional[PhysicalLivingMap]]:
            """Post-suspension heuristic rediscovery -> orientation -> reinstall using archived G.
            Requires SUSPENDED_UNVERIFIED status; bounds post-crossing fill attempts."""
            if self.status != "SUSPENDED_UNVERIFIED" or not self.suspended_archive:
                return False, None
            G_saved = self.suspended_archive[-1]["G"]
            lmap_new = PhysicalLivingMap(view.n_actions)
            for _ in range(120):
                st, _ = view.observe()
                unexp = [a for a in range(view.n_actions) if (st, a) not in lmap_new.edges]
                a = rng_a.choice(unexp) if unexp else rng_a.randrange(view.n_actions)
                nxt, _ = view.step(a)
                lmap_new.record(st, a, nxt)
            cand_w = lmap_new.enumerate_ordered_3state_walks()
            if not cand_w:
                return False, lmap_new
            lens_saved = MorphismTransportLens(G_saved, self.M)
            A_alt = float(len(cand_w)) * 40.0
            entry_tk = 0
            tk_alt = wait_gap(view, lmap_new, min_gap, rng_a)
            eps_alt = {wk: LensEProcess(lens_saved, 0.05, 0.04) for wk in cand_w}
            lt_alt: Dict[Tuple[int, int, int, int, int], int] = {wk: entry_tk for wk in cand_w}
            obs_alt: Dict[Tuple[int, int, int, int, int], List[Tuple[int, int, int]]] = {wk: [] for wk in cand_w}
            found_wk = None
            for _ in range(28):
                for wk in cand_w:
                    lt = lt_alt[wk]
                    if (tk_alt - lt) < min_gap:
                        tk_alt += wait_gap(view, lmap_new, min_gap - (tk_alt - lt), rng_a)
                    tri, tk = navigate_and_read_walk(view, lmap_new, wk)
                    tk_alt += tk
                    if tri is not None:
                        egap = tk_alt - lt
                        lt_alt[wk] = tk_alt
                        obs_alt[wk].append(tri)
                        if eps_alt[wk].update(*tri, elapsed_gap=egap) >= A_alt:
                            found_wk = wk
                            break
                if found_wk is not None:
                    break
            if found_wk is None:
                return False, lmap_new
            fill_att = 0
            while len(obs_alt[found_wk]) < 24 and fill_att < 60:
                fill_att += 1
                wait_gap(view, lmap_new, 14, rng_a)
                tri, _ = navigate_and_read_walk(view, lmap_new, found_wk)
                if tri is not None:
                    obs_alt[found_wk].append(tri)
            alt_st, alt_obs = orient_3state_observations(obs_alt[found_wk], (found_wk[0], found_wk[2], found_wk[4]), self.M, eta_eff=eta_eff, lens=lens_saved)
            rep_alt, _ = lens_saved.fit_posterior_map(alt_obs, eta=eta_eff)
            # Heuristic install with nominal SR rate parameter 0.72 (NOT a proved conditional LCB)
            self.install(found_wk, alt_st, G_saved, rep_alt, sr_installed=True, sr_nominal_p1=0.72)
            return True, lmap_new

    # 4B-2: Strict Coupled Null-Intervention Invariance + Positive Hook-Firing Control
    N_ni = 20
    ni_exact, ni_alarms, pos_hook_off_alarms, pos_hook_on_alarms = 0, 0, 0, 0
    for s in range(N_ni):
        def run_coupled(hook_on: bool, drift_world: bool = False) -> Tuple[Tuple[int, int], List[Tuple[int, int, int]], List[Tuple[str, int]], bytes]:
            w_c, tr_c = build_relabeled_7state_world(1, 0, s4["tab_s4_2"], random.Random(make_seed(seed_offset, "m4b2_w", int(drift_world), s)))
            full_transcript: List[Tuple[int, int, int]] = []
            view_c = make_public_view(w_c, transcript=full_transcript)
            init_obs = view_c.observe()
            rng_c = random.Random(make_seed(seed_offset, "m4b2_a", int(drift_world), s))
            lmap_c = PhysicalLivingMap(3)
            for _ in range(250):
                st, _ = view_c.observe()
                unexp = [a for a in range(3) if (st, a) not in lmap_c.edges]
                a = rng_c.choice(unexp) if unexp else rng_c.randrange(3)
                nxt, _ = view_c.step(a)
                lmap_c.record(st, a, nxt)
                if len(lmap_c.edges) == 21:
                    break
            reg1 = tr_c["reg1_states"]
            w_cand = [wk for wk in lmap_c.enumerate_ordered_3state_walks() if (wk[0], wk[2], wk[4]) == reg1][0]
            lens_c = MorphismTransportLens(tr_c["G_true"], M6)
            rep_c, _ = lens_c.fit_posterior_map([(x, y, tr_c["t1"][x][y]) for x in range(M6) for y in range(M6)], 0.05)
            ctrl = DecoupledLifecycleController(M6, enable_revision_hooks=hook_on)
            ctrl.install(w_cand, reg1, tr_c["G_true"], rep_c, sr_installed=True, sr_nominal_p1=0.72)
            if drift_world:
                w_c.regions[0]["theta"] = 0  # kill relation so revision hook SHOULD fire!
            ev_tk = []
            for _ in range(15 if not drift_world else 40):
                ev_m, tk_m = ctrl.monitor_step(view_c, lmap_c, rng_c, gap=8, sr_A=500.0)
                ev_tk.append((ev_m, tk_m))
            blob = pickle.dumps(
                (ctrl.full_state_without_flag(), sorted(lmap_c.states), sorted(lmap_c.edges.items()), w_c.rng.getstate(), rng_c.getstate()),
                protocol=5,
            )
            return init_obs, full_transcript, ev_tk, blob

        i0, tr_off, ev_off, bl_off = run_coupled(False, drift_world=False)
        i1, tr_on, ev_on, bl_on = run_coupled(True, drift_world=False)
        if any(e == "drift_alarm" for e, _ in ev_on):
            ni_alarms += 1
        if i0 == i1 and tr_off == tr_on and ev_off == ev_on and bl_off == bl_on:
            ni_exact += 1

        # Positive firing check: same controller under genuine theta=1->0 drift
        _, _, p_off, _ = run_coupled(False, drift_world=True)
        _, _, p_on, _ = run_coupled(True, drift_world=True)
        pos_hook_off_alarms += int(any(e == "drift_alarm" for e, _ in p_off))
        pos_hook_on_alarms += int(any(e == "drift_alarm" for e, _ in p_on))
    print(f"  [4B-2 Coupled Null-Intervention (N={N_ni}, oracle-init)] Exact 0-delta (init+steps+events+ticks+lmap+ctrl+RNG): {ni_exact}/{N_ni} (alarms:{ni_alarms}) | PosDriftFire(off/on): {pos_hook_off_alarms}/{N_ni} vs {pos_hook_on_alarms}/{N_ni}")

    # Dedicated deterministic unit regression: exhaustive noiseless 36-cell rot=1 test + unrotated (rot=0) negative control!
    w_rot, tr_rot = build_relabeled_7state_world(1, 0, s4["tab_s4_2"], random.Random(make_seed(seed_offset, "m4b_rot_w")))
    view_rot = make_public_view(w_rot)
    rng_rot = random.Random(make_seed(seed_offset, "m4b_rot_a"))
    lmap_rot = PhysicalLivingMap(3)
    for _ in range(300):
        st, _ = view_rot.observe()
        unexp = [a for a in range(3) if (st, a) not in lmap_rot.edges]
        a = rng_rot.choice(unexp) if unexp else rng_rot.randrange(3)
        nxt, _ = view_rot.step(a)
        lmap_rot.record(st, a, nxt)
        if len(lmap_rot.edges) == 21:
            break
    reg1_r = tr_rot["reg1_states"]
    wk_r_list = [wk for wk in lmap_rot.enumerate_ordered_3state_walks() if (wk[0], wk[2], wk[4]) == reg1_r]
    assert len(wk_r_list) >= 1, "Failed to map walk for rot=1 unit test"
    wk_r = wk_r_list[0]
    rot1_st = (reg1_r[1], reg1_r[2], reg1_r[0])
    t_rot1 = tr_rot["reg1_tables"][rot1_st]
    lens_rot = MorphismTransportLens(tr_rot["G_true"], M6)
    rep_rot1, _ = lens_rot.fit_posterior_map([(x, y, t_rot1[x][y]) for x in range(M6) for y in range(M6)], 0.05)
    w_rot.lam_r, w_rot.eta = 0.0, 0.0
    w_rot._q = w_rot._ident

    def eval_rot_hits(force_rot: int) -> int:
        c_u = DecoupledLifecycleController(M6, enable_revision_hooks=False)
        c_u.install(wk_r, rot1_st, tr_rot["G_true"], rep_rot1, sr_installed=True, sr_nominal_p1=0.72)
        assert c_u.active_rot == 1
        c_u.active_rot = force_rot
        for x, y in product(range(M6), repeat=2):
            w_rot._r_state[reg1_r[0]] = x
            w_rot._r_state[reg1_r[1]] = y
            w_rot._r_state[reg1_r[2]] = tr_rot["t1"][x][y]
            c_u.monitor_step(view_rot, lmap_rot, rng_rot, gap=8)
        assert c_u.mon_checks == 36
        return c_u.mon_hits

    h_ok, h_bug = eval_rot_hits(1), eval_rot_hits(0)
    assert h_ok == 36 and h_bug == 30
    print(f"  [4B-Unit Forced Non-Identity Orientation (rot=1, exhaustive noiseless)] correct={h_ok}/36, unrotated control={h_bug}/36 (PASSED)")

    # 4B-3a: Orientation-Safe Sink Drift Lifecycle (3 regimes + LIVE post-reinstall monitoring!)
    N_sk = 20
    sk_susp, sk_inst, sk_ex36, sk_post_mon_ok, sk_nonid_rot = 0, 0, 0, 0, 0
    sk_post_hits_tot, sk_post_checks_tot = 0, 0
    rf_susp, rf_false_inst = 0, 0
    de_susp, de_false_inst = 0, 0
    for s in range(N_sk):
        for mode_sk in ("reachable_active", "reachable_relfree", "dead_end"):
            theta2_sk = 1 if mode_sk == "reachable_active" else 0
            w_s, tr_s = build_relabeled_7state_world(1, theta2_sk, s4["tab_s4_2"], random.Random(make_seed(seed_offset, "m4b3a_w", mode_sk, s)))
            view_s = make_public_view(w_s)
            rng_s = random.Random(make_seed(seed_offset, "m4b3a_a", mode_sk, s))
            lmap_s = PhysicalLivingMap(3)
            for _ in range(300):
                st, _ = view_s.observe()
                unexp = [a for a in range(3) if (st, a) not in lmap_s.edges]
                a = rng_s.choice(unexp) if unexp else rng_s.randrange(3)
                nxt, _ = view_s.step(a)
                lmap_s.record(st, a, nxt)
                if len(lmap_s.edges) == 21:
                    break
            reg1, reg2 = tr_s["reg1_states"], tr_s["reg2_states"]
            wk1_list = [wk for wk in lmap_s.enumerate_ordered_3state_walks() if (wk[0], wk[2], wk[4]) == reg1]
            if not wk1_list:
                continue
            wk1 = wk1_list[0]
            lens_s = MorphismTransportLens(tr_s["G_true"], M6)
            rep1, _ = lens_s.fit_posterior_map([(x, y, tr_s["t1"][x][y]) for x in range(M6) for y in range(M6)], 0.05)
            ctrl = DecoupledLifecycleController(M6, enable_revision_hooks=True)
            ctrl.install(wk1, reg1, tr_s["G_true"], rep1, sr_installed=True, sr_nominal_p1=0.72)

            if mode_sk == "dead_end":
                sink_id = (set(range(7)) - set(reg1) - set(reg2)).pop()
                w_s.apply_sink_drift(sink_id, range(7))
            else:
                for st_a in reg1:
                    for a in range(3):
                        w_s.transitions[(st_a, a)] = reg2[0]
                for st_b in reg2:
                    for a in range(3):
                        if w_s.transitions[(st_b, a)] in reg1:
                            w_s.transitions[(st_b, a)] = reg2[0]

            for _ in range(5):
                ctrl.monitor_step(view_s, lmap_s, rng_s, gap=8)
                if ctrl.status == "SUSPENDED_UNVERIFIED":
                    break
            suspended = (ctrl.status == "SUSPENDED_UNVERIFIED")
            reinstalled, lmap_alt = ctrl.discover_and_install_from_archive(view_s, rng_s) if suspended else (False, None)
            if mode_sk == "reachable_active":
                sk_susp += int(suspended)
                sk_inst += int(reinstalled)
                if reinstalled and ctrl.active_st in tr_s["reg2_tables"]:
                    if ctrl.active_rot != 0:
                        sk_nonid_rot += 1
                    t_alt = tr_s["reg2_tables"][ctrl.active_st]
                    l_alt = MorphismTransportLens(ctrl.active_G, M6)
                    ex = all(l_alt.predict((x, y), ctrl.active_rep_map) == t_alt[x][y] for x in range(M6) for y in range(M6))
                    sk_ex36 += int(ex)
                    assert lmap_alt is not None
                    hits_before = ctrl.mon_hits
                    checks_before = ctrl.mon_checks
                    post_evs = [ctrl.monitor_step(view_s, lmap_alt, rng_s, gap=8, sr_A=500.0)[0] for _ in range(10)]
                    sk_post_hits_tot += (ctrl.mon_hits - hits_before)
                    sk_post_checks_tot += (ctrl.mon_checks - checks_before)
                    if all(e == "ok" for e in post_evs) and ctrl.status == "ACTIVE_INSTALLED":
                        sk_post_mon_ok += 1
            elif mode_sk == "reachable_relfree":
                rf_susp += int(suspended)
                rf_false_inst += int(reinstalled)
            else:
                de_susp += int(suspended)
                de_false_inst += int(reinstalled)
    post_hit_pct = 100.0 * sk_post_hits_tot / max(1, sk_post_checks_tot)
    print(f"  [4B-3a Sink Lifecycle (oracle-init, heuristic reinstall, N={N_sk})] Reach-Active: Susp={sk_susp}/{N_sk}, ReInst={sk_inst}/{N_sk}, Exact36={sk_ex36}/{N_sk}, PostMon10OK={sk_post_mon_ok}/{N_sk}(rot!=0:{sk_nonid_rot}, hits={sk_post_hits_tot}/{sk_post_checks_tot}={post_hit_pct:.1f}%) | Reach-RelFree: Susp={rf_susp}/{N_sk}, FalseInst={rf_false_inst}/{N_sk} | Dead-End: Susp={de_susp}/{N_sk}, FalseInst={de_false_inst}/{N_sk}")

    # 4B-3b: IID Bernoulli Low-Signal SR Calib Fixture (separate from physical monitor_step!)
    N_sr = 40
    p_low = 481.0 / 800.0
    sr_inst, sr_calib_fail, sr_false_active, sr_alarm = 0, 0, 0, 0
    for s in range(N_sr):
        rng_sr = random.Random(make_seed(seed_offset, "m4b3b_sr", s))
        hits = sum(1 for _ in range(400) if rng_sr.random() < p_low)
        phat = hits / 400.0
        lcb = phat - 2.326347874 * math.sqrt(max(1e-9, phat * (1.0 - phat) / 400.0))
        installed = lcb > 0.52
        ctrl_sr = DecoupledLifecycleController(2, enable_revision_hooks=True)
        ctrl_sr.install((0, 0, 1, 0, 2), (0, 1, 2), frozenset([tuple(range(2))]), [0], sr_installed=installed, sr_nominal_p1=lcb)
        if installed:
            sr_inst += 1
            stat = 0.0
            for _ in range(2000):
                h = 1 if rng_sr.random() < 0.50 else 0
                stat = (1.0 + stat) * ((0.50 / lcb) if h == 1 else (0.50 / (1.0 - lcb)))
                if stat >= 1500.0:
                    ctrl_sr.status = "FALSIFIED_REVISED"
                    sr_alarm += 1
                    break
            if ctrl_sr.status == "ACTIVE_INSTALLED":
                sr_false_active += 1
        else:
            sr_calib_fail += 1
            assert ctrl_sr.status == "UNMONITORED_CALIB_FAILED"
    print(f"  [4B-3b IID Low-Signal SR Fixture (p=481/800, N={N_sr})] Inst:{sr_inst}/{N_sr}, ExplicitAbstain:{sr_calib_fail}/{N_sr}, Alarm(Inst):{sr_alarm}/{sr_inst}, EndHorizonFalselyActive:{sr_false_active}/{N_sr}")

    # 4B-3c: IID Direct-Table Algebra-Replacement Drift Fixture (matched H=200, exact full Aut_diag graded, fresh fit batch!)
    M9 = 9
    def z3x3_add(a: int, b: int) -> int:
        return ((a // 3 + b // 3) % 3) * 3 + ((a % 3 + b % 3) % 3)
    def z3x3_sub(a: int, b: int) -> int:
        return ((a // 3 - b // 3) % 3) * 3 + ((a % 3 - b % 3) % 3)
    tab_z3x3 = [[z3x3_add(x, z3x3_add(z3x3_sub(y, x), z3x3_sub(y, x))) for y in range(M9)] for x in range(M9)]
    G_z3x3_full = exact_diag_automorphisms(tab_z3x3, M9)
    assert len(G_z3x3_full) == 432

    N_dr = 20
    sr_A_alg = 500.0
    horizon_dr = 200
    T9_lens_st = MorphismTransportLens(z9["T9"], M9)
    rep_old_st, _ = T9_lens_st.fit_posterior_map([(x, y, z9["tab_nl1"][x][y]) for x in range(M9) for y in range(M9)], 0.05)
    static_fa = 0
    for s in range(N_dr):
        rng_st = random.Random(make_seed(seed_offset, "m4b3c_static", s))
        stat = 0.0
        for _ in range(horizon_dr):
            x, y = rng_st.randrange(M9), rng_st.randrange(M9)
            z = noisy_sample_sym(z9["tab_nl1"][x][y], M9, 0.05, rng_st)
            pred = T9_lens_st.predict((x, y), rep_old_st)
            stat = (1.0 + stat) * (((1.0 / 9.0) / 0.80) if z == pred else ((8.0 / 9.0) / 0.20))
            if stat >= sr_A_alg:
                static_fa += 1
                break
    print(f"  [4B-3c IID Static Control (Z9_nonlin, H={horizon_dr}, A=500, N={N_dr})] FalseAlarm:{static_fa}/{N_dr} {fmt_ci(static_fa, N_dr)}")

    for dr_key, dr_name in [("abstract", "IID Abstract Drift: Z9_nonlin -> Z3xZ3(432)"), ("align", "IID Alignment Drift: Z9_nonlin -> Relab Z9(9)")]:
        alarmed_n, old_revoked_n, exact_new_g, rec_exact81, delays, g_orders = 0, 0, 0, 0, [], []
        st_dr: Counter = Counter()
        for s in range(N_dr):
            rng_dr = random.Random(make_seed(seed_offset, "m4b3c_drift", dr_key, s))
            T9_lens = MorphismTransportLens(z9["T9"], M9)
            rep_old, _ = T9_lens.fit_posterior_map([(x, y, z9["tab_nl1"][x][y]) for x in range(M9) for y in range(M9)], 0.05)
            if dr_key == "abstract":
                t_new, G_exact_new = tab_z3x3, G_z3x3_full
            else:
                pi = rng_dr.sample(range(M9), M9)
                while sum(permute_table(z9["tab_nl1"], pi)[x][y] == z9["tab_nl1"][x][y] for x in range(M9) for y in range(M9)) > 40:
                    pi = rng_dr.sample(range(M9), M9)
                inv_pi = invert_perm(tuple(pi))
                t_new = permute_table(z9["tab_nl1"], pi)
                G_exact_new = frozenset(tuple(pi[g[inv_pi[x]]] for x in range(M9)) for g in z9["T9"])
            stat, alarm_t = 0.0, None
            for k in range(1, horizon_dr + 1):
                x, y = rng_dr.randrange(M9), rng_dr.randrange(M9)
                z = noisy_sample_sym(t_new[x][y], M9, 0.05, rng_dr)
                pred = T9_lens.predict((x, y), rep_old)
                stat = (1.0 + stat) * (((1.0 / 9.0) / 0.80) if z == pred else ((8.0 / 9.0) / 0.20))
                if stat >= sr_A_alg:
                    alarm_t = k
                    break
            if alarm_t is not None:
                alarmed_n += 1
                delays.append(alarm_t)
                audit_obs = sample_noisy_table_obs(t_new, M9, 65, 0.05, rng_dr)
                ll_old = T9_lens.channel_marginal_loglik(audit_obs, 0.05)
                ll_triv = MorphismTransportLens(frozenset([tuple(range(M9))]), M9).channel_marginal_loglik(audit_obs, 0.05)
                if ll_triv > ll_old:
                    old_revoked_n += 1
                    G_re, status_re = learn_source_group_noisy(t_new, M9, 550, 0.05, rng_dr)
                    st_dr[status_re] += 1
                    g_orders.append(len(G_re))
                    if G_re == G_exact_new:
                        exact_new_g += 1
                    if len(G_re) > 1:
                        lens_re = MorphismTransportLens(G_re, M9)
                        fresh_fit_obs = sample_noisy_table_obs(t_new, M9, 65, 0.05, rng_dr)
                        rec_exact81 += int(evaluate_morphism_predictor(t_new, fresh_fit_obs, lens_re, 0.05)["exact_m2"])
        mean_d = sum(delays) / max(1, len(delays))
        ord_dist = dict(sorted(Counter(g_orders).items()))
        print(f"  [4B-3c {dr_name:45s}] Alarm:{alarmed_n}/{N_dr} ({mean_d:4.1f}c) | Revoked:{old_revoked_n}/{N_dr} | ExactNewG:{exact_new_g}/{N_dr} (|G|={ord_dist}, ext={dict(st_dr)}) | FreshFitRec81:{rec_exact81}/{N_dr}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Study 50 Experiments")
    parser.add_argument("--seed-offset", type=int, default=500000, help="0 for DEV, 500000 (default) for HELD-OUT")
    args = parser.parse_args()

    t0 = time.perf_counter()
    bank = "HELD-OUT (offset=500000)" if args.seed_offset == 500000 else f"DEV/CUSTOM (offset={args.seed_offset})"
    print(f"STUDY 50 — SEED BANK: {bank}")
    m1 = run_module_1()
    run_module_2(m1["fib"], args.seed_offset)
    run_module_3(m1, args.seed_offset)
    run_module_4(m1, args.seed_offset)
    print("\n" + "=" * 78)
    print(f"STUDY 50 COMPLETE — Total runtime: {time.perf_counter() - t0:.2f}s (Python 3.12 stdlib only, seed_offset={args.seed_offset})")
    print("=" * 78)


if __name__ == "__main__":
    main()
