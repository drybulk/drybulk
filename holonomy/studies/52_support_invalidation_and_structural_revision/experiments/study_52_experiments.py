#!/usr/bin/env python3
"""
Study 52: When Relations Question Their Own Support — Bidirectional Support
Invalidation, Structural Reverse Revision, and a Pruned Unified Relational Observer.

Pure Python 3.12 standard library only (zero external dependencies).
Strict DEV (default offset=0) vs one-shot frozen HELD-OUT (--held-out -> offset=520000).
"""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict, deque
import copy
from fractions import Fraction as F
import hashlib
import itertools
import math
import random
import sys
import time
from typing import Any, Callable, Dict, List, Optional, Sequence, Set, Tuple

HELD_OUT_OFFSET = 520000

# Declared prior grids (UNIFORM across all production modules; true world noise/drift are OFF-GRID!)
ETA_GRID: Tuple[float, ...] = (0.01, 0.04, 0.11, 0.22, 0.35)
DRIFT_GRID: Tuple[float, ...] = (0.0, 0.006, 0.03)
BET_LAMBDAS: Tuple[float, ...] = (0.35, 0.55, 0.75, 0.90)
DEFAULT_P_REENTER: float = 0.005


# =============================================================================
# 0. DETERMINISTIC SEEDING, NUMERICS & REPORTING UTILITIES
# =============================================================================

def make_seed(seed_offset: int, *tags: Any) -> int:
    key = "|".join([str(seed_offset)] + [str(t) for t in tags]).encode("utf-8")
    return int.from_bytes(hashlib.sha256(key).digest()[:8], "big")


def logsumexp(vals: Sequence[float]) -> float:
    m = max(vals)
    if m == -math.inf:
        return -math.inf
    return m + math.log(math.fsum(sorted(math.exp(v - m) for v in vals)))


def logsumexp2(a: float, b: float) -> float:
    if a == -math.inf:
        return b
    if b == -math.inf:
        return a
    if a < b:
        a, b = b, a
    return a + math.log1p(math.exp(b - a))


def _mat_mul(A: List[List[float]], B: List[List[float]]) -> List[List[float]]:
    n = len(A)
    return [[math.fsum(A[i][k] * B[k][j] for k in range(n)) for j in range(n)] for i in range(n)]


def _mat_pow(M: List[List[float]], p: int) -> List[List[float]]:
    n = len(M)
    R = [[1.0 if i == j else 0.0 for j in range(n)] for i in range(n)]
    B = [list(r) for r in M]
    while p > 0:
        if p & 1:
            R = _mat_mul(R, B)
        B = _mat_mul(B, B)
        p >>= 1
    return R


def wilson_ci(k: int, n: int, z: float = 1.959963984540054) -> Tuple[float, float]:
    if n <= 0:
        return (0.0, 1.0)
    p = k / n
    z2 = z * z
    denom = 1.0 + z2 / n
    center = (p + z2 / (2.0 * n)) / denom
    half = (z / denom) * math.sqrt((p * (1.0 - p) + z2 / (4.0 * n)) / n)
    return (max(0.0, center - half), min(1.0, center + half))


def fmt_rate(k: int, n: int) -> str:
    lo, hi = wilson_ci(k, n)
    return f"{k:3d}/{n:<3d} ({100.0 * k / max(1, n):5.1f}% [{100.0 * lo:5.1f}%, {100.0 * hi:5.1f}%])"


def mean_se(xs: Sequence[float]) -> Tuple[float, float]:
    n = len(xs)
    if n == 0:
        return (0.0, 0.0)
    mu = math.fsum(xs) / n
    if n == 1:
        return (mu, 0.0)
    return (mu, math.sqrt(math.fsum((x - mu) ** 2 for x in xs) / (n * (n - 1))))


def paired_diff_se(xs: Sequence[float], ys: Sequence[float]) -> Tuple[float, float]:
    assert len(xs) == len(ys)
    return mean_se([x - y for x, y in zip(xs, ys)])


def depolarize_sample(rng: random.Random, truth: int, M: int, eta: float) -> int:
    if eta <= 0.0 or rng.random() >= eta:
        return truth
    r = rng.randrange(M - 1)
    return r if r < truth else r + 1


def argmax_equivariant(
    scores: Sequence[float],
    rng_tie: Optional[random.Random] = None,
    tol: float = 1e-12,
) -> Optional[int]:
    if not scores:
        return None
    mx = max(scores)
    best = [i for i, v in enumerate(scores) if mx - v <= tol]
    if len(best) == 1:
        return best[0]
    return rng_tie.choice(best) if rng_tie is not None else None


def paired_sign_evalue(signs: Sequence[int], lambdas: Sequence[float] = BET_LAMBDAS) -> float:
    tot = 0.0
    for lam in lambdas:
        prod = 1.0
        for s in signs:
            if s > 0:
                prod *= 1.0 + lam
            elif s < 0:
                prod *= 1.0 - lam
        tot += prod
    return tot / len(lambdas)


def approx_memory_bytes(obj: Any, _seen: Optional[Set[int]] = None) -> int:
    if _seen is None:
        _seen = set()
    oid = id(obj)
    if oid in _seen:
        return 0
    _seen.add(oid)
    sz = sys.getsizeof(obj)
    if isinstance(obj, dict):
        for k, v in obj.items():
            sz += approx_memory_bytes(k, _seen) + approx_memory_bytes(v, _seen)
    elif isinstance(obj, (list, tuple, set, frozenset)):
        for x in obj:
            sz += approx_memory_bytes(x, _seen)
    elif hasattr(obj, "__dict__"):
        sz += approx_memory_bytes(obj.__dict__, _seen)
    return sz


def _make_injective_lifts(rng: random.Random, K: int, M: int, W: int) -> List[List[int]]:
    assert K <= M
    lifts = []
    for _ in range(W):
        perm = list(range(M))
        rng.shuffle(perm)
        lifts.append(perm[:K])
    return lifts


# =============================================================================
# 1. PRUNED UNIFIED CORE: BeliefTrack & RelationalSupportGraph
# =============================================================================

class BeliefTrack:
    """
    Single log-space exact joint (mode, label) HMM filter over DRIFT_GRID x ETA_GRID
    used uniformly for BOTH base and target relations:
      - Exact O(log dt) Chapman-Kolmogorov joint transition via matrix powers (T(dt), A(dt)),
        used IDENTICALLY in both `posterior()` (forecast) and `observe()` (filtering).
      - Rejects backwards physical time; enforces per-(unit,ctx) monotonic high-water event IDs.
      - Explicitly guards stationary likelihood API (`unit_ll_stat`, `net_diff_stat`, etc.)
        against histories where timed mode-switching (`p_reenter > 0` and `dt > 0`) occurred.
    """

    def __init__(
        self,
        n_units: int,
        n_contexts: int,
        K: int,
        eta_grid: Tuple[float, ...] = ETA_GRID,
        drift_grid: Tuple[float, ...] = DRIFT_GRID,
        p_reenter: float = DEFAULT_P_REENTER,
    ) -> None:
        self.n_units, self.n_contexts, self.K = n_units, n_contexts, K
        self.drift_grid, self.p_reenter = drift_grid, p_reenter
        self.grid = [(eps, eta) for eps in drift_grid for eta in eta_grid if eta < (K - 1) / K]
        self.G = len(self.grid)
        self.stat_idx = [g for g, (eps, _) in enumerate(self.grid) if eps == 0.0]
        self._lhit = [math.log(1.0 - eta) for (_, eta) in self.grid]
        self._lmiss = [math.log(eta / (K - 1)) for (_, eta) in self.grid]
        self._lam = [self._lhit[g] - self._lmiss[g] for g in range(self.G)]
        self._rho = [max(0.0, 1.0 - K * eps / (K - 1)) for (eps, _) in self.grid]
        self._lunif = -math.log(K)
        self._lprior = -math.log(self.G)

        # Group grid indices by eta; precompute 1-tick exact joint matrices (T1, A1) per group
        by_eta: Dict[float, List[int]] = defaultdict(list)
        for g, (_, eta) in enumerate(self.grid):
            by_eta[eta].append(g)
        self._eta_groups: List[Tuple[int, ...]] = [tuple(gl) for gl in by_eta.values()]
        D = len(drift_grid)
        if D > 1 and p_reenter > 0.0:
            self._T1 = [[(1.0 - p_reenter) if i == j else p_reenter / (D - 1) for j in range(D)] for i in range(D)]
        else:
            self._T1 = [[1.0 if i == j else 0.0 for j in range(D)] for i in range(D)]
        dr_rhos = [max(0.0, 1.0 - K * eps / (K - 1)) for eps in drift_grid]
        self._A1 = [[self._T1[i][j] * dr_rhos[j] for j in range(D)] for i in range(D)]
        self._tcache: Dict[int, Tuple[List[List[float]], List[List[float]]]] = {}

        init_b = [self._lunif] * K
        self.log_b = [[[list(init_b) for _ in range(self.G)] for _ in range(n_contexts)] for _ in range(n_units)]
        self.log_ev = [[[0.0] * self.G for _ in range(n_contexts)] for _ in range(n_units)]
        self.last_t = [[0] * n_contexts for _ in range(n_units)]
        self.has_obs = [[False] * n_contexts for _ in range(n_units)]
        self.n_obs = [[0] * n_contexts for _ in range(n_units)]
        self.last_eid: List[List[Optional[int]]] = [[None] * n_contexts for _ in range(n_units)]
        self.stat_contaminated = [[False] * n_contexts for _ in range(n_units)]
        self._mcache: List[List[Optional[Tuple[int, Optional[int]]]]] = [[None] * n_contexts for _ in range(n_units)]

    def _get_TA(self, dt: int) -> Tuple[List[List[float]], List[List[float]]]:
        res = self._tcache.get(dt)
        if res is None:
            res = (_mat_pow(self._T1, dt), _mat_pow(self._A1, dt))
            self._tcache[dt] = res
        return res

    def _advance(self, ev_u: List[float], b_u: List[List[float]], dt: int) -> Tuple[List[float], List[List[float]]]:
        """Exact joint (mode, label) dt-step log-space propagation (identical for forecast & observe)."""
        if dt <= 0:
            return (ev_u, b_u)
        Tdt, Adt = self._get_TA(dt)
        K, lunif = self.K, self._lunif
        nev = list(ev_u)
        nb = [list(v) for v in b_u]
        for gl in self._eta_groups:
            D = len(gl)
            for j in range(D):
                gd = gl[j]
                lw_z: List[float] = []
                for z in range(K):
                    terms = []
                    for i in range(D):
                        gs = gl[i]
                        aij = Adt[i][j]
                        rij = Tdt[i][j] - aij
                        if aij > 0.0:
                            terms.append(math.log(aij) + ev_u[gs] + b_u[gs][z])
                        if rij > 1e-16:
                            terms.append(math.log(rij) + lunif + ev_u[gs])
                    lw_z.append(logsumexp(terms) if terms else -math.inf)
                ne = logsumexp(lw_z)
                nev[gd] = ne
                nb[gd] = [lv - ne for lv in lw_z] if ne > -math.inf else [lunif] * K
        return (nev, nb)

    def observe(self, unit: int, ctx: int, val: int, phys_t: int, event_id: Optional[int] = None) -> bool:
        if event_id is not None:
            le = self.last_eid[unit][ctx]
            if le is not None and event_id <= le:
                return False
        if self.has_obs[unit][ctx] and phys_t < self.last_t[unit][ctx]:
            raise ValueError(f"Physical time moved backwards ({phys_t} < {self.last_t[unit][ctx]})")
        if event_id is not None:
            self.last_eid[unit][ctx] = event_id

        dt = (phys_t - self.last_t[unit][ctx]) if self.has_obs[unit][ctx] else 0
        if dt > 0 and self.p_reenter > 0.0 and len(self.drift_grid) > 1:
            self.stat_contaminated[unit][ctx] = True
        ev_p, b_p = self._advance(self.log_ev[unit][ctx], self.log_b[unit][ctx], dt)

        for g in range(self.G):
            lh, lm = self._lhit[g], self._lmiss[g]
            bp = b_p[g]
            un = [bp[v] + (lh if v == val else lm) for v in range(self.K)]
            lp = logsumexp(un)
            self.log_ev[unit][ctx][g] = ev_p[g] + lp
            self.log_b[unit][ctx][g] = [uv - lp for uv in un]

        self.last_t[unit][ctx] = phys_t
        self.has_obs[unit][ctx] = True
        self.n_obs[unit][ctx] += 1
        self._mcache[unit][ctx] = None
        return True

    def posterior(self, unit: int, ctx: int, phys_t: int) -> List[float]:
        if not self.has_obs[unit][ctx]:
            return [1.0 / self.K] * self.K
        if phys_t < self.last_t[unit][ctx]:
            raise ValueError(f"Forecast time moved backwards ({phys_t} < {self.last_t[unit][ctx]})")
        dt = phys_t - self.last_t[unit][ctx]
        ev_p, b_p = self._advance(self.log_ev[unit][ctx], self.log_b[unit][ctx], dt)
        lws = [self._lprior + ev_p[g] for g in range(self.G)]
        zw = logsumexp(lws)
        out = [math.exp(logsumexp([(lws[g] - zw) + b_p[g][v] for g in range(self.G)])) for v in range(self.K)]
        s = math.fsum(sorted(out))
        return [x / s for x in out] if s > 0.0 else [1.0 / self.K] * self.K

    def map_value(self, unit: int, ctx: int, phys_t: int, rng_tie: Optional[random.Random] = None) -> Optional[int]:
        if not self.has_obs[unit][ctx]:
            return None
        if rng_tie is None:
            mc = self._mcache[unit][ctx]
            if mc is not None and mc[0] == phys_t:
                return mc[1]
            mv = argmax_equivariant(self.posterior(unit, ctx, phys_t), None, tol=1e-11)
            self._mcache[unit][ctx] = (phys_t, mv)
            return mv
        return argmax_equivariant(self.posterior(unit, ctx, phys_t), rng_tie, tol=1e-11)

    def _require_stationary(self, unit: int, ctx: int) -> None:
        if self.stat_contaminated[unit][ctx]:
            raise ValueError("Stationary likelihood API called on a timed mode-switched history")

    def unit_ll_stat(self, unit: int, ctx: int, g_stat: int, z: int) -> float:
        if not self.has_obs[unit][ctx]:
            return 0.0
        self._require_stationary(unit, ctx)
        return self.log_ev[unit][ctx][g_stat] + self.log_b[unit][ctx][g_stat][z] - self._lunif

    def net_diff_stat(self, unit: int, ctx: int, z1: int, z0: int) -> float:
        if not self.has_obs[unit][ctx] or z1 == z0:
            return 0.0
        self._require_stationary(unit, ctx)
        g0 = self.stat_idx[0]
        return (self.log_b[unit][ctx][g0][z1] - self.log_b[unit][ctx][g0][z0]) / self._lam[g0]

    def pooled_ll_stat(self, blocks_units: Sequence[Sequence[int]], dropped_obs: int = 0) -> float:
        log_wg, log_drop = -math.log(len(self.stat_idx)), dropped_obs * self._lunif
        g_terms = []
        for g in self.stat_idx:
            tot = log_wg + log_drop
            for w in range(self.n_contexts):
                for bu in blocks_units:
                    obs_u = [u for u in bu if self.has_obs[u][w]]
                    if obs_u:
                        tot += logsumexp([self._lunif + math.fsum(self.unit_ll_stat(u, w, g, z) for u in obs_u) for z in range(self.K)])
            g_terms.append(tot)
        return logsumexp(g_terms)

    def pooled_post_stat(self, block_units: Sequence[int], ctx: int) -> Optional[List[float]]:
        obs_u = [u for u in block_units if self.has_obs[u][ctx]]
        if not obs_u:
            return None
        log_wg = -math.log(len(self.stat_idx))
        un = [
            logsumexp([log_wg + self._lunif + math.fsum(self.unit_ll_stat(u, ctx, g, z) for u in obs_u) for g in self.stat_idx])
            for z in range(self.K)
        ]
        zz = logsumexp(un)
        out = [math.exp(v - zz) for v in un]
        s = math.fsum(sorted(out))
        return [x / s for x in out] if s > 0.0 else [1.0 / self.K] * self.K

    def fixed_pred_ll_stat(self, unit_pred_pairs: Sequence[Tuple[int, int]], ctx: int) -> float:
        if not unit_pred_pairs:
            return 0.0
        log_wg = -math.log(len(self.stat_idx))
        return logsumexp([log_wg + math.fsum(self.unit_ll_stat(u, ctx, g, z) for u, z in unit_pred_pairs) for g in self.stat_idx])

    def clone(self) -> "BeliefTrack":
        c = BeliefTrack.__new__(BeliefTrack)
        c.__dict__.update(self.__dict__)
        c._tcache = dict(self._tcache)
        c.log_b = [[[list(v) for v in gw] for gw in u] for u in self.log_b]
        c.log_ev = [[list(gw) for gw in u] for u in self.log_ev]
        c.last_t = [list(u) for u in self.last_t]
        c.has_obs = [list(u) for u in self.has_obs]
        c.n_obs = [list(u) for u in self.n_obs]
        c.last_eid = [list(u) for u in self.last_eid]
        c.stat_contaminated = [list(u) for u in self.stat_contaminated]
        c._mcache = [list(u) for u in self._mcache]
        return c


class RelationalSupportGraph:
    """
    Pruned unified relational observer:
      - Single uniform log-space BeliefTrack per relation node (base & target).
      - Fixed-label O(c*W) cell-assignment generator (after O(|D|*W*K) disc-only aggregation)
        with pooled mixture reranking and data-independent log(2^{c-1}-1) complexity penalty.
      - Acyclic DAG edges enforced at install time; cause-tracked topological support invalidation;
        scope-matched multi-transition revalidation with strictly loss-only topological reconciliation.
      - Hardened certification: within-pair randomized query order, unconditional freshness
        against both `revealed` and `has_obs`, ValueError on overlapping blocks.
    """

    def __init__(
        self,
        n_units: int,
        alpha_lifetime: float = 0.05,
        spending: str = "polynomial",
        eta_grid: Tuple[float, ...] = ETA_GRID,
        drift_grid: Tuple[float, ...] = DRIFT_GRID,
        p_reenter: float = DEFAULT_P_REENTER,
        horizon_K: int = 100,
    ) -> None:
        self.n_units, self.alpha_lifetime, self.spending, self.horizon_K = n_units, alpha_lifetime, spending, horizon_K
        self.eta_grid, self.drift_grid, self.p_reenter = eta_grid, drift_grid, p_reenter
        self.phys_clock = self.proposal_count = self.next_rel_id = self.next_edge_id = 0
        self.relations: Dict[int, BeliefTrack] = {}
        self.revealed: Dict[int, Set[int]] = {}
        self.edges: Dict[int, Dict[str, Any]] = {}

    def register_relation(self, K: int, n_contexts: int = 1) -> int:
        rid = self.next_rel_id
        self.next_rel_id += 1
        self.relations[rid] = BeliefTrack(self.n_units, n_contexts, K, self.eta_grid, self.drift_grid, self.p_reenter)
        self.revealed[rid] = set()
        return rid

    def advance_clock(self, dt: int) -> None:
        if dt < 0:
            raise ValueError("dt must be non-negative")
        self.phys_clock += dt

    def observe(self, rid: int, unit: int, val: int, ctx: int = 0, event_id: Optional[int] = None, record_revealed: bool = True) -> bool:
        ok = self.relations[rid].observe(unit, ctx, val, self.phys_clock, event_id=event_id)
        if ok and record_revealed:
            self.revealed[rid].add(unit)
        return ok

    def direct_map(self, rid: int, unit: int, ctx: int = 0, rng_tie: Optional[random.Random] = None) -> Optional[int]:
        return self.relations[rid].map_value(unit, ctx, self.phys_clock, rng_tie=rng_tie)

    def direct_posterior(self, rid: int, unit: int, ctx: int = 0) -> List[float]:
        return self.relations[rid].posterior(unit, ctx, self.phys_clock)

    def _ancestors(self, rid: int) -> Set[int]:
        anc: Set[int] = set()
        stack = [rid]
        while stack:
            cur = stack.pop()
            for e in self.edges.values():
                if e["child_rid"] == cur and e["status"] != "RETRACTED":
                    for p in e["parent_rids"]:
                        if p not in anc:
                            anc.add(p)
                            stack.append(p)
        return anc

    def _topological_order(self) -> List[int]:
        """Deterministic topological order of all relation nodes over non-retracted edges."""
        indeg: Dict[int, int] = {r: 0 for r in self.relations}
        adj: Dict[int, Set[int]] = {r: set() for r in self.relations}
        for e in self.edges.values():
            if e["status"] != "RETRACTED":
                c = e["child_rid"]
                for p in e["parent_rids"]:
                    if c not in adj[p]:
                        adj[p].add(c)
                        indeg[c] += 1
        q = deque(sorted(r for r, d in indeg.items() if d == 0))
        order: List[int] = []
        while q:
            u = q.popleft()
            order.append(u)
            for v in sorted(adj[u]):
                indeg[v] -= 1
                if indeg[v] == 0:
                    q.append(v)
        return order

    def eval_rule_bit(self, rule: Dict[str, Any], unit: int, allow_derived: bool = True) -> Optional[int]:
        vals = []
        for pid in rule["parent_rids"]:
            v = self.effective_value(pid, unit, 0, allow_derived=allow_derived)
            if v is None:
                fb = rule.get("fallback_rule")
                return self.eval_rule_bit(fb, unit, allow_derived=allow_derived) if fb is not None else None
            vals.append(v)
        res = rule["cell_to_bit"].get(tuple(vals), None)
        if res is None and "fallback_rule" in rule:
            return self.eval_rule_bit(rule["fallback_rule"], unit, allow_derived=allow_derived)
        return res

    def effective_value(self, rid: int, unit: int, ctx: int = 0, allow_derived: bool = True, rng_tie: Optional[random.Random] = None) -> Optional[int]:
        dv = self.direct_map(rid, unit, ctx, rng_tie=rng_tie)
        if dv is not None or not allow_derived:
            return dv
        preds: Set[int] = set()
        for e in self.edges.values():
            if e["child_rid"] == rid and e["status"] == "ACTIVE":
                bit = self.eval_rule_bit(e["rule"], unit, allow_derived=True)
                if bit is not None and e["preds"][ctx][bit] >= 0:
                    preds.add(e["preds"][ctx][bit])
        return next(iter(preds)) if len(preds) == 1 else None

    def edge_pred_tuple(self, edge: Dict[str, Any], unit: int) -> Tuple[Optional[int], ...]:
        W = self.relations[edge["child_rid"]].n_contexts
        bit = self.eval_rule_bit(edge["rule"], unit, allow_derived=True)
        if bit is None:
            return tuple(None for _ in range(W))
        return tuple((edge["preds"][w][bit] if edge["preds"][w][bit] >= 0 else None) for w in range(W))

    def compute_support_delta(self, eid: int, domain_units: Sequence[int]) -> Dict[str, Any]:
        """Unit-level summary delta (precedence flip > loss > gain) plus exact per-context counts."""
        edge = self.edges[eid]
        snap = edge["snapshot_preds"]
        d_flip, d_lost, d_new = [], [], []
        ctx_flips = ctx_losses = ctx_gains = 0
        for u in domain_units:
            op, np = snap.get(u), self.edge_pred_tuple(edge, u)
            if op == np:
                continue
            had_k = op is not None and any(v is not None for v in op)
            has_k = any(v is not None for v in np)
            if op is not None:
                for ov, nv in zip(op, np):
                    if ov is not None and nv is not None and ov != nv: ctx_flips += 1
                    elif ov is not None and nv is None: ctx_losses += 1
                    elif ov is None and nv is not None: ctx_gains += 1
            else:
                ctx_gains += sum(1 for nv in np if nv is not None)
            if had_k and not has_k:
                d_lost.append(u)
            elif (not had_k) and has_k:
                d_new.append(u)
            elif had_k and has_k:
                if any(ov is not None and nv is not None and ov != nv for ov, nv in zip(op, np)):
                    d_flip.append(u)
                elif any(ov is not None and nv is None for ov, nv in zip(op, np)):
                    d_lost.append(u)
                else:
                    d_new.append(u)
        return {"delta_flip": d_flip, "delta_lost": d_lost, "delta_new": d_new, "ctx_flips": ctx_flips, "ctx_losses": ctx_losses, "ctx_gains": ctx_gains}

    def propagate_premise_update(
        self,
        changed_rids: Any,
        domain_units: Sequence[int],
        skip_eids: Optional[Set[int]] = None,
    ) -> List[Tuple[int, Dict[str, Any]]]:
        """
        True topological-order DAG support invalidation (order-independent across edge IDs!).
        Tracks exact triggering parent RIDs in `suspect_causes` (including additional changed
        co-parents arriving on an already-SUSPECT edge) and per-(u, w) `tolerated_losses` on
        reinstated edges so subsequent premise reads that restore certified snapshot values keep
        the edge ACTIVE (while still propagating `changed` to catch downstream gains), whereas
        any flip, uncertified gain, or new loss flags the edge SUSPECT.
        `skip_eids` rechecks edges just reinstated/cleared by reconciliation against settled
        upstream statuses (flagging on flips, gains, or suspect parents) and propagates `changed`.
        """
        changed: Set[int] = {changed_rids} if isinstance(changed_rids, int) else set(changed_rids)
        skip = skip_eids or set()
        dom_set = set(domain_units)
        flagged: List[Tuple[int, Dict[str, Any]]] = []
        for rid in self._topological_order():
            in_live = [eid for eid in sorted(self.edges) if self.edges[eid]["child_rid"] == rid and self.edges[eid]["status"] != "RETRACTED"]
            if not in_live:
                continue
            to_flag = []
            for eid in in_live:
                e = self.edges[eid]
                hit_p = {p for p in e["parent_rids"] if p in changed}
                if eid in skip:
                    susp_p = {
                        p for p in e["parent_rids"]
                        if any(ue["status"] == "SUSPECT" and ue["child_rid"] == p for ue in self.edges.values())
                    }
                    if e["status"] == "ACTIVE":
                        delta = self.compute_support_delta(eid, domain_units)
                        if delta["ctx_flips"] > 0 or delta["ctx_gains"] > 0 or susp_p:
                            to_flag.append((eid, delta, susp_p or hit_p or set(e["parent_rids"])))
                    elif e["status"] == "SUSPECT":
                        e["suspect_causes"].update(susp_p)
                    changed.add(rid)
                    continue
                if not hit_p:
                    continue
                if e["status"] == "ACTIVE":
                    delta = self.compute_support_delta(eid, domain_units)
                    snap_e = e["snapshot_preds"]
                    cur_losses = {
                        (u, w)
                        for u in domain_units
                        if (op := snap_e.get(u)) is not None
                        for w, (ov, nv) in enumerate(zip(op, self.edge_pred_tuple(e, u)))
                        if ov is not None and nv is None
                    }
                    new_losses = cur_losses - e["tolerated_losses"]
                    restored = {(u, w) for (u, w) in e["tolerated_losses"] if u in dom_set and (u, w) not in cur_losses}
                    if delta["ctx_flips"] > 0 or delta["ctx_gains"] > 0 or new_losses:
                        to_flag.append((eid, delta, hit_p))
                    elif restored:
                        e["tolerated_losses"].difference_update(restored)
                        changed.add(rid)
                elif e["status"] == "SUSPECT":
                    e["suspect_causes"].update(hit_p)
                    changed.add(rid)
            for eid, delta, hit_p in to_flag:
                self.edges[eid]["status"] = "SUSPECT"
                self.edges[eid]["last_delta"] = delta
                self.edges[eid]["suspect_causes"].update(hit_p)
                self.edges[eid]["tolerated_losses"].clear()
                flagged.append((eid, delta))
                changed.add(rid)
        return flagged

    def _reconcile_descendants_after_retraction(
        self,
        retracted_edge: Dict[str, Any],
        probed_flip: Sequence[int],
        w_sel: int,
        snapshot_domain: Sequence[int],
    ) -> Set[int]:
        """
        Strictly loss-only, cause-tracked topological multi-hop descendant reconciliation after
        retracting an edge into `parent_rid` (run AFTER Pass 1 propagation settles probe reads):
          1. Requires `parent_rid` to have no other SUSPECT incoming edge AND its fresh `probed_flip`
             reads (undiluted by controls) to favor `retracted_edge`'s pre-shift snapshot over uniform.
          2. Before reactivating ANY descendant edge `e` in topological order, checks `e`'s live
             support against its own snapshot over `snapshot_domain`: ONLY reinstates `e` if BOTH
             per-context flips (`ctx_flips`) AND per-context gains (`ctx_gains`) are strictly 0
             (recording exact tolerated `(u, w)` losses in `e["tolerated_losses"]`).
          3. Returns the set of edge IDs validly reinstated or cleared of `resolved` causes so the
             conditional Pass 2 `propagate_premise_update(..., skip_eids=reconciled_eids)` rechecks
             them against settled upstream flags and checks all downstream branches.
        """
        parent_rid = retracted_edge["child_rid"]
        if any(ue["status"] == "SUSPECT" and ue["child_rid"] == parent_rid for ue in self.edges.values()):
            return set()
        track = self.relations[parent_rid]
        snap = retracted_edge["snapshot_preds"]
        old_flip_pairs = [(u, snap[u][w_sel]) for u in probed_flip if u in snap and snap[u][w_sel] is not None]
        if not old_flip_pairs or track.fixed_pred_ll_stat(old_flip_pairs, w_sel) <= len(old_flip_pairs) * track._lunif:
            return set()

        resolved: Set[int] = {parent_rid}
        reconciled_eids: Set[int] = set()
        for rid in self._topological_order():
            reinst_any = False
            for eid in sorted(self.edges):
                e = self.edges[eid]
                if e["child_rid"] != rid or e["status"] != "SUSPECT":
                    continue
                if e["suspect_causes"] & resolved:
                    delta_now = self.compute_support_delta(eid, snapshot_domain)
                    if delta_now["ctx_flips"] > 0 or delta_now["ctx_gains"] > 0 or delta_now["delta_flip"] or delta_now["delta_new"]:
                        # Live flip OR newly gained uncertified prediction -> retain SUSPECT!
                        e["last_delta"] = delta_now
                        continue
                    rem_causes = e["suspect_causes"] - resolved
                    reconciled_eids.add(eid)
                    if not rem_causes and not any(
                        ue["status"] == "SUSPECT" and ue["child_rid"] in e["parent_rids"] for ue in self.edges.values()
                    ):
                        e["suspect_causes"].clear()
                        e["status"] = "ACTIVE"
                        snap_e = e["snapshot_preds"]
                        e["tolerated_losses"] = {
                            (u, w)
                            for u in snapshot_domain
                            if (op := snap_e.get(u)) is not None
                            for w, (ov, nv) in enumerate(zip(op, self.edge_pred_tuple(e, u)))
                            if ov is not None and nv is None
                        }
                        reinst_any = True
                    else:
                        e["suspect_causes"] = rem_causes
            if reinst_any and not any(ue["status"] == "SUSPECT" and ue["child_rid"] == rid for ue in self.edges.values()):
                resolved.add(rid)
        return reconciled_eids

    def _threshold_for_slot(self, j: int) -> float:
        if self.spending == "polynomial":
            return (j * (j + 1)) / self.alpha_lifetime
        if self.spending == "geometric":
            return (3 ** j) / (2.0 * self.alpha_lifetime)
        if self.spending == "horizon":
            return (self.horizon_K / self.alpha_lifetime) if j <= self.horizon_K else math.inf
        raise ValueError(f"Unknown spending schedule: {self.spending}")

    def discover_edge(
        self,
        child_rid: int,
        candidate_parents: Sequence[int],
        eligible_units: Sequence[int],
        disc_units: Set[int],
        max_arity: int = 2,
        rng_tie: Optional[random.Random] = None,
        allow_derived_parents: bool = True,
    ) -> Tuple[Optional[Dict[str, Any]], int]:
        """Fixed-label O(c*W) cell-assignment generator (after O(|D|*W*K) disc-only aggregation) with pooled reranking."""
        track = self.relations[child_rid]
        W, K_c = track.n_contexts, track.K
        elig_set = set(eligible_units)
        disc_in = disc_units & elig_set
        legal = sorted(r for r in candidate_parents if r != child_rid and child_rid not in self._ancestors(r))
        templates = [c for a in range(1, min(max_arity, len(legal)) + 1) for c in itertools.combinations(legal, a)]
        if not templates or not disc_in:
            return (None, 0)

        for u in disc_in:
            for w in range(W):
                if track.has_obs[u][w]:
                    track._require_stationary(u, w)
        g0_stat, lam0 = track.stat_idx[0], track._lam[track.stat_idx[0]]

        log_nt = math.log(len(templates))
        tot_obs = sum(track.n_obs[u][w] for u in disc_in for w in range(W))
        ll_unsplit = max(track.pooled_ll_stat([list(disc_in)], 0), tot_obs * track._lunif)

        per_w_pairs: List[List[Tuple[int, int]]] = []
        for w in range(W):
            syms: Set[int] = set()
            for u in disc_in:
                if track.has_obs[u][w]:
                    post = track.posterior(u, w, self.phys_clock)
                    mx = max(post)
                    syms.update(z for z, pv in enumerate(post) if mx - pv <= 1e-11)
            ss = sorted(syms)
            per_w_pairs.append([(-1, -1)] if not ss else [(a, b) for a in ss for b in ss])
        labelings, seen_lab = [], set()
        for tup in itertools.product(*per_w_pairs):
            if any(a >= 0 and b >= 0 and a != b for a, b in tup):
                canon = min(tup, tuple((b, a) for a, b in tup))
                if canon not in seen_lab:
                    seen_lab.add(canon)
                    labelings.append(canon)

        eff_cache = {r: {u: self.effective_value(r, u, 0, allow_derived=allow_derived_parents) for u in elig_set} for r in legal}
        cands: List[Dict[str, Any]] = []
        n_eval = 0
        for combo in templates:
            cells: Dict[Tuple[int, ...], List[int]] = defaultdict(list)
            for u in elig_set:
                vals = tuple(eff_cache[r][u] for r in combo)
                if all(v is not None for v in vals):
                    cells[vals].append(u)
            if len(cells) < 2:
                continue
            # Strictly O(|D|) discovery-cell indexing & O(|D|*W*K) stationary score preaggregation!
            cell_disc: Dict[Tuple[int, ...], List[int]] = defaultdict(list)
            for u in disc_in:
                vals = tuple(eff_cache[r][u] for r in combo)
                if all(v is not None for v in vals):
                    cell_disc[vals].append(u)
            cell_stat = {
                cell: [
                    [
                        math.fsum(track.log_b[u][w][g0_stat][z] for u in du_list if track.has_obs[u][w]) / lam0
                        for z in range(K_c)
                    ]
                    for w in range(W)
                ]
                for cell, du_list in cell_disc.items()
            }
            log_mult = math.log((1 << (len(cells) - 1)) - 1)
            seen_parts: Set[frozenset[frozenset[Tuple[int, ...]]]] = set()
            for lab in labelings:
                g0_c, g1_c = [], []
                for cell, c_st in cell_stat.items():
                    dc = math.fsum(
                        c_st[w][z1] - c_st[w][z0]
                        for w, (z0, z1) in enumerate(lab) if z0 >= 0 and z1 >= 0 and z0 != z1
                    )
                    if dc > 1e-9:
                        g1_c.append(cell)
                    elif dc < -1e-9:
                        g0_c.append(cell)
                if not g0_c or not g1_c:
                    continue
                g0, g1 = g0_c, g1_c
                pkey = frozenset((frozenset(g0), frozenset(g1)))
                if pkey in seen_parts:
                    continue
                seen_parts.add(pkey)

                b0_d = [u for c in g0 for u in cell_disc[c]]
                b1_d = [u for c in g1 for u in cell_disc[c]]
                if not b0_d or not b1_d:
                    continue
                b0 = [u for c in g0 for u in cells[c]]
                b1 = [u for c in g1 for u in cells[c]]
                mapped_obs = sum(track.n_obs[u][w] for u in (b0_d + b1_d) for w in range(W))
                n_eval += 1
                ll_sp = track.pooled_ll_stat([b0_d, b1_d], dropped_obs=tot_obs - mapped_obs)
                preds = []
                for w in range(W):
                    p0, p1 = track.pooled_post_stat(b0_d, w), track.pooled_post_stat(b1_d, w)
                    y0 = argmax_equivariant(p0, None, 1e-11) if p0 is not None else None
                    y1 = argmax_equivariant(p1, None, 1e-11) if p1 is not None else None
                    preds.append((y0 if y0 is not None else -1, y1 if y1 is not None else -1))
                if not any(y0 >= 0 and y1 >= 0 and y0 != y1 for y0, y1 in preds):
                    continue
                cands.append({
                    "score": round((ll_sp - ll_unsplit) - log_nt - log_mult, 10),
                    "bal": min(len(b0), len(b1)),
                    "arity": len(combo),
                    "template_key": combo,
                    "child_rid": child_rid,
                    "b0": frozenset(b0),
                    "b1": frozenset(b1),
                    "preds": preds,
                    "rule": {"parent_rids": combo, "cell_to_bit": {**{c: 0 for c in g0}, **{c: 1 for c in g1}}},
                })
        if not cands:
            return (None, n_eval)
        best = max((c["score"], -c["arity"], c["bal"]) for c in cands)
        if best[0] <= 0.0:
            return (None, n_eval)
        tied = sorted([c for c in cands if (c["score"], -c["arity"], c["bal"]) == best], key=lambda c: c["template_key"])
        tied = [c for c in tied if c["template_key"] == tied[0]["template_key"]]
        if len({frozenset((c["b0"], c["b1"])) for c in tied}) == 1:
            return (tied[0], n_eval)
        return (rng_tie.choice(tied), n_eval) if rng_tie is not None else (None, n_eval)

    def certify_edge(
        self,
        proposal: Dict[str, Any],
        eligible_units: Sequence[int],
        query_child_fn: Callable[[int, int], int],
        rng_cert: random.Random,
        max_pairs: int = 18,
        ctxs_per_pair: int = 1,
        randomize_order: bool = True,
        unit_priority: Optional[Dict[int, float]] = None,
        coin_seq: Optional[Sequence[int]] = None,
    ) -> Dict[str, Any]:
        if ctxs_per_pair <= 0:
            raise ValueError("ctxs_per_pair must be positive")
        b0_set, b1_set = proposal["b0"], proposal["b1"]
        if not b0_set.isdisjoint(b1_set):
            raise ValueError("Proposal blocks b0 and b1 must be disjoint")
        child_rid = proposal["child_rid"]
        self.proposal_count += 1
        j = self.proposal_count
        thr = self._threshold_for_slot(j)
        preds = proposal["preds"]
        c_ctxs = [w for w, (y0, y1) in enumerate(preds) if y0 >= 0 and y1 >= 0 and y0 != y1]
        if not c_ctxs or thr == math.inf:
            return {"certified": False, "e_val": 1.0, "threshold": thr, "j_slot": j, "n_pairs": 0, "queries_used": 0, "pair_records": []}

        # Unconditional freshness: exclude BOTH self.revealed AND any unit with prior direct obs!
        tr = self.relations[child_rid]
        rev = self.revealed[child_rid] | {u for u in range(self.n_units) if any(tr.has_obs[u])}
        pool = [u for u in dict.fromkeys(eligible_units) if u not in rev]
        u0_list = [u for u in pool if u in b0_set]
        u1_list = [u for u in pool if u in b1_set]
        if unit_priority is not None:
            u0_list.sort(key=lambda u: unit_priority[u])
            u1_list.sort(key=lambda u: unit_priority[u])
        else:
            rng_cert.shuffle(u0_list)
            rng_cert.shuffle(u1_list)

        k_ctx = min(ctxs_per_pair, len(c_ctxs))  # Never reread same context within one pair
        signs, pair_recs, queries, cert = [], [], 0, False
        for t in range(min(len(u0_list), len(u1_list), max_pairs)):
            q0, q1 = u0_list[t], u1_list[t]
            ctxs = [c_ctxs[(t * k_ctx + r) % len(c_ctxs)] for r in range(k_ctx)]
            coin = (int(coin_seq[t]) if (coin_seq is not None and t < len(coin_seq)) else rng_cert.randrange(2)) if randomize_order else 0
            sc = 0
            for w in ctxs:
                y0, y1 = preds[w]
                if coin == 0:
                    z0, z1 = query_child_fn(q0, w), query_child_fn(q1, w)
                else:
                    z1, z0 = query_child_fn(q1, w), query_child_fn(q0, w)
                self.observe(child_rid, q0, z0, ctx=w, record_revealed=True)
                self.observe(child_rid, q1, z1, ctx=w, record_revealed=True)
                queries += 2
                sc += (int(z0 == y0) + int(z1 == y1)) - (int(z0 == y1) + int(z1 == y0))
            sgn = 1 if sc > 0 else (-1 if sc < 0 else 0)
            signs.append(sgn)
            pair_recs.append((q0, q1, coin, sgn))
            if paired_sign_evalue(signs) >= thr:
                cert = True
                break
        return {
            "certified": cert, "e_val": paired_sign_evalue(signs), "threshold": thr,
            "j_slot": j, "n_pairs": len(signs), "queries_used": queries, "pair_records": pair_recs,
        }

    def install_edge(self, proposal: Dict[str, Any], cert_res: Dict[str, Any], snapshot_domain: Sequence[int]) -> int:
        if not cert_res["certified"]:
            raise ValueError("Cannot install an uncertified edge")
        child_rid = proposal["child_rid"]
        ps_all: List[int] = list(proposal["rule"]["parent_rids"])
        fb_r = proposal["rule"].get("fallback_rule")
        while fb_r is not None:
            for p in fb_r["parent_rids"]:
                if p not in ps_all:
                    ps_all.append(p)
            fb_r = fb_r.get("fallback_rule")
        parent_rids = tuple(ps_all)
        # Enforce strict DAG acyclicity at installation time!
        if any(p == child_rid or child_rid in self._ancestors(p) for p in parent_rids):
            raise ValueError(f"Installing edge {parent_rids} -> {child_rid} would create a cycle")
        eid = self.next_edge_id
        self.next_edge_id += 1
        edge: Dict[str, Any] = {
            "eid": eid, "parent_rids": parent_rids, "child_rid": child_rid,
            "rule": copy.deepcopy(proposal["rule"]), "preds": copy.deepcopy(proposal["preds"]),
            "status": "ACTIVE", "version": 1, "cert_slot": cert_res["j_slot"],
            "snapshot_preds": {}, "last_delta": None, "suspect_causes": set(),
            "tolerated_losses": set(),
        }
        edge["snapshot_preds"] = {u: self.edge_pred_tuple(edge, u) for u in snapshot_domain}
        self.edges[eid] = edge
        return eid

    def revalidate_edge(
        self,
        eid: int,
        probe_pool: Sequence[int],
        snapshot_domain: Sequence[int],
        query_child_fn: Callable[[int, int], int],
        rng_val: random.Random,
        max_pairs: int = 18,
    ) -> Dict[str, Any]:
        """
        Scope-matched, matched-control revalidation funded by new alpha slots:
          - Refuses full reaffirmation (`RETRACTED_UNVERIFIED_GAIN`) if `snapshot_domain` has any
            per-context coverage gain (`None -> known`, `ctx_gains > 0`), which matched flip controls
            cannot certify.
          - Collects ALL distinct `(w, old_y, new_y)` flip transitions present across `snapshot_domain`
            and refuses reaffirmation unless EVERY transition passes `certify_edge` and `flip_ok`.
          - On `RETRACTED_FAILED_CERT`, ALWAYS runs Pass 1 `propagate_premise_update` first to settle
            probe-induced sibling invalidations, then on single-transition failures attempts strictly
            loss-only topological reconciliation over `snapshot_domain`, and if any edges were
            reconciled runs Pass 2 `propagate_premise_update(..., skip_eids=reconciled_eids)`.
        """
        edge = self.edges[eid]
        child_rid = edge["child_rid"]
        track = self.relations[child_rid]
        snap, W = edge["snapshot_preds"], track.n_contexts
        rev0 = self.revealed[child_rid] | {u for u in range(self.n_units) if any(track.has_obs[u])}

        delta_pre = self.compute_support_delta(eid, snapshot_domain)
        if delta_pre["ctx_gains"] > 0:
            edge["status"] = "RETRACTED"
            edge["suspect_causes"].clear()
            edge["tolerated_losses"].clear()
            self.propagate_premise_update(child_rid, snapshot_domain)
            return {"outcome": "RETRACTED_UNVERIFIED_GAIN", "queries_used": 0, "certified": False, "j_slot": None}

        req_transitions: Set[Tuple[int, int, int]] = set()
        for u in snapshot_domain:
            op, np = snap.get(u), self.edge_pred_tuple(edge, u)
            if op is None:
                continue
            for w in range(W):
                ov = op[w] if w < len(op) else None
                nv = np[w] if w < len(np) else None
                if ov is not None and nv is not None and ov != nv:
                    req_transitions.add((w, ov, nv))

        if not req_transitions:
            edge["status"] = "RETRACTED"
            edge["suspect_causes"].clear()
            edge["tolerated_losses"].clear()
            self.propagate_premise_update(child_rid, snapshot_domain)
            return {"outcome": "RETRACTED_NO_PAIRS", "queries_used": 0, "certified": False, "j_slot": None}

        # Pre-check that every required transition has at least 1 fresh matched (flip, ctrl) pair in probe_pool
        tr_list = sorted(req_transitions)
        specs: List[Tuple[int, int, int, List[int], List[int]]] = []
        for w, ov, nv in tr_list:
            fus, cus = [], []
            for u in probe_pool:
                if u in rev0:
                    continue
                op, np = snap.get(u), self.edge_pred_tuple(edge, u)
                ouv = op[w] if (op is not None and w < len(op)) else None
                nuv = np[w] if w < len(np) else None
                if ouv is None or nuv is None:
                    continue
                if ouv == ov and nuv == nv:
                    fus.append(u)
                elif ouv == ov and nuv == ov:
                    cus.append(u)
            if not fus or not cus:
                edge["status"] = "RETRACTED"
                edge["suspect_causes"].clear()
                edge["tolerated_losses"].clear()
                self.propagate_premise_update(child_rid, snapshot_domain)
                return {"outcome": "RETRACTED_NO_PAIRS", "queries_used": 0, "certified": False, "j_slot": None}
            specs.append((w, ov, nv, fus, cus))

        total_q = 0
        last_slot: Optional[int] = None
        all_ok = True
        probed_by_w: Dict[int, List[int]] = defaultdict(list)
        last_flip: List[int] = []
        last_w = specs[0][0]
        for w_sel, old_y, new_y, fus, cus in specs:
            preds_chk = [(-1, -1)] * W
            preds_chk[w_sel] = (old_y, new_y)
            cres = self.certify_edge(
                {"child_rid": child_rid, "b0": frozenset(cus), "b1": frozenset(fus), "preds": preds_chk, "rule": edge["rule"]},
                list(set(cus) | set(fus)), query_child_fn, rng_val, max_pairs=max_pairs, randomize_order=True,
            )
            total_q += cres["queries_used"]
            last_slot = cres["j_slot"]
            probed_flip = [q1 for (_, q1, _, _) in cres["pair_records"]]
            probed_all = [u for (q0, q1, _, _) in cres["pair_records"] for u in (q0, q1)]
            probed_by_w[w_sel].extend(probed_all)
            last_flip, last_w = probed_flip, w_sel
            ll_flip_new = track.fixed_pred_ll_stat([(u, new_y) for u in probed_flip], w_sel)
            flip_ok = len(probed_flip) > 0 and ll_flip_new > len(probed_flip) * track._lunif
            if not (cres["certified"] and flip_ok):
                all_ok = False
                break

        if all_ok:
            edge["status"] = "ACTIVE"
            edge["suspect_causes"].clear()
            edge["tolerated_losses"].clear()
            edge["version"] += 1
            edge["cert_slot"] = last_slot
            edge["snapshot_preds"] = {u: self.edge_pred_tuple(edge, u) for u in snapshot_domain}
            for reid, rival in self.edges.items():
                if reid != eid and rival["child_rid"] == child_rid and rival["status"] == "ACTIVE":
                    contradicted = False
                    for w_chk, p_us in probed_by_w.items():
                        dis_pairs = [
                            (u, self.edge_pred_tuple(rival, u)[w_chk])
                            for u in p_us
                            if self.edge_pred_tuple(rival, u)[w_chk] is not None
                            and self.edge_pred_tuple(rival, u)[w_chk] != self.edge_pred_tuple(edge, u)[w_chk]
                        ]
                        if dis_pairs and track.fixed_pred_ll_stat(dis_pairs, w_chk) < len(dis_pairs) * track._lunif:
                            contradicted = True
                            break
                    if contradicted:
                        rival["status"] = "RETRACTED"
                        rival["suspect_causes"].clear()
                        rival["tolerated_losses"].clear()
            self.propagate_premise_update(child_rid, snapshot_domain)
            return {"outcome": "REAFFIRMED", "queries_used": total_q, "certified": True, "j_slot": last_slot}

        edge["status"] = "RETRACTED"
        edge["suspect_causes"].clear()
        edge["tolerated_losses"].clear()
        self.propagate_premise_update(child_rid, snapshot_domain)
        reconciled_eids: Set[int] = (
            self._reconcile_descendants_after_retraction(edge, last_flip, last_w, snapshot_domain)
            if len(specs) == 1
            else set()
        )
        if reconciled_eids:
            touched_rids = {child_rid} | {self.edges[reid]["child_rid"] for reid in reconciled_eids}
            self.propagate_premise_update(touched_rids, snapshot_domain, skip_eids=reconciled_eids)
        return {"outcome": "RETRACTED_FAILED_CERT", "queries_used": total_q, "certified": False, "j_slot": last_slot}

    def clone(self) -> "RelationalSupportGraph":
        c = RelationalSupportGraph.__new__(RelationalSupportGraph)
        c.__dict__.update(self.__dict__)
        c.relations = {rid: tr.clone() for rid, tr in self.relations.items()}
        c.revealed = {rid: set(s) for rid, s in self.revealed.items()}
        c.edges = {
            eid: {
                **e, "rule": copy.deepcopy(e["rule"]), "preds": [tuple(p) for p in e["preds"]],
                "snapshot_preds": dict(e["snapshot_preds"]), "last_delta": copy.deepcopy(e["last_delta"]),
                "suspect_causes": set(e["suspect_causes"]),
                "tolerated_losses": set(e["tolerated_losses"]),
            }
            for eid, e in self.edges.items()
        }
        return c

    def memory_bytes(self) -> int:
        return approx_memory_bytes(self.relations) + approx_memory_bytes(self.revealed) + approx_memory_bytes(self.edges)


# =============================================================================
# 2. MODULE 1: EXACT FRACTION & COMBINATORIAL FINITE FIXTURES (THEOREMS 52.1-52.3)
# =============================================================================

def _exact_channel_prob(z: int, y: int, M: int, eta: F) -> F:
    return (1 - eta) if z == y else eta / (M - 1)


def run_module_1() -> None:
    print("=" * 78)
    print("MODULE 1: EXACT FRACTION & COMBINATORIAL FINITE FIXTURES (THEOREMS 52.1-52.3)")
    print("=" * 78)

    # [1A] Theorem 52.1 — Upward Co-Move vs Decouple Impossibility & Global-Shift Confound
    print("\n[1A] Theorem 52.1 — Bidirectional Support Duality, Global-Shift Confound & Matched Control")
    w_comove = ((0, 1, 1), (0, 1, 1))
    w_decouple = ((0, 1, 1), (0, 0, 1))
    w_global = ((0, 1, 1), (1, 1, 1))
    assert w_comove[0] == w_decouple[0] == w_global[0]
    tvs_1a = []
    for eta in (F(0), F(1, 10), F(1, 2)):
        tv2 = sum(abs(_exact_channel_prob(z, 1, 2, eta) - _exact_channel_prob(z, 0, 2, eta)) for z in range(2)) / 2
        tv4 = sum(abs(_exact_channel_prob(z, 1, 4, eta) - _exact_channel_prob(z, 0, 4, eta)) for z in range(4)) / 2
        assert tv2 == 1 - 2 * eta and tv4 == 1 - F(4, 3) * eta
        tvs_1a.append(f"eta={eta}: M=2 TV={tv2} / M=4 TV={tv4}")
    print("  1A-1 Upward mirror (premise-only TV=0, forced-decision worst err>=1/2): " + " | ".join(tvs_1a))

    for eta in (F(0), F(1, 10)):
        tv_in = sum(abs(_exact_channel_prob(z, w_comove[1][1], 2, eta) - _exact_channel_prob(z, w_global[1][1], 2, eta)) for z in range(2)) / 2
        tv_pair = sum(
            abs(
                _exact_channel_prob(za, w_comove[1][0], 2, eta) * _exact_channel_prob(zb, w_comove[1][1], 2, eta)
                - _exact_channel_prob(za, w_global[1][0], 2, eta) * _exact_channel_prob(zb, w_global[1][1], 2, eta)
            )
            for za in range(2) for zb in range(2)
        ) / 2
        assert tv_in == 0 and tv_pair == 1 - 2 * eta
    print("  1A-2 Global-shift confound (W_comove vs W_global): Delta-only TV=0 | paired (Delta,ctrl) TV=1-2*eta (eta=1/10 -> 4/5)")

    # [1B] Theorem 52.2 — Union-Bound Ceiling, Temporal Randomization & Heterogeneous Noise
    print("\n[1B] Theorem 52.2 — Lifetime Spending Ceiling, Temporal Randomization & Heterogeneous Noise")
    alpha_f = F(1, 20)
    lams_f = tuple(F(str(x)) for x in BET_LAMBDAS)

    def emax_f(m: int) -> F:
        return sum((1 + l) ** m for l in lams_f) / len(lams_f)

    em18 = emax_f(18)
    n_univ = int(alpha_f * em18)
    n_geom = max(j for j in range(1, 200) if F(3 ** j, 2) / alpha_f <= em18)
    n_poly = max(j for j in range(1, 200) if F(j * (j + 1)) / alpha_f <= em18)
    assert (n_geom, n_poly, n_univ) == (7, 39, 1633)
    min_p_geom = [next(m for m in range(1, 50) if emax_f(m) >= F(3 ** j, 2) / alpha_f) for j in range(1, 11)]
    min_p_poly = [next(m for m in range(1, 50) if emax_f(m) >= F(j * (j + 1)) / alpha_f) for j in range(1, 11)]
    print(f"  1B-1 Union-bound ceiling (m=18, E_max={float(em18):.3f}, alpha=0.05): Geom={n_geom} | Poly={n_poly} | UnivUB={n_univ}")
    print(f"       Min all-positive pairs j=1..10: Geom={min_p_geom} | Poly={min_p_poly}")

    p_pos_rand, p_pos_carry = F(1, 2), F(1)
    e_shared_coin_2bets = F(1, 2) * (2 * 2) + F(1, 2) * (0 * 0)
    e_single_pair_bet = F(1, 2) * 2 + F(1, 2) * 0
    assert e_shared_coin_2bets == 2 and e_single_pair_bet == 1
    print(f"  1B-2 Temporal order: Periodic+RandCoin P(+|!=0)={p_pos_rand} | CarryoverCE P(+|!=0)={p_pos_carry} | SharedCoin2Bets E={e_shared_coin_2bets} vs 1Bet E={e_single_pair_bet}")

    eta_b = F(2, 5)
    for k_reads, exp_tv in [(1, F(0)), (2, F(12, 25)), (3, F(18, 25))]:
        tv_k = sum(
            abs(
                (eta_b ** sum(seq)) * ((1 - eta_b) ** (k_reads - sum(seq)))
                - ((1 - eta_b) if sum(seq) == 0 else (eta_b if sum(seq) == k_reads else F(0)))
            )
            for seq in itertools.product((0, 1), repeat=k_reads)
        ) / 2
        assert tv_k == exp_tv == 1 - (1 - eta_b) ** k_reads - eta_b ** k_reads
    fp_het_cert = sum(F(math.comb(18, k)) * eta_b ** k * (1 - eta_b) ** (18 - k) for k in range(7, 19))
    fp_het_gated = fp_het_cert * eta_b
    assert fp_het_gated == F(4773888699392, 19073486328125)
    print(f"  1B-3 Heterogeneous noise (W0 vs W1 on B, TV=1-(1-e)^k-e^k): k=1 TV=0 (certFP={float(fp_het_cert):.6f}, gatedFP={float(fp_het_gated):.6f}) | k=2 TV=12/25 | k=3 TV=18/25")

    # [1C] Theorem 52.3 — Shared-Noise TV Dichotomy, Fixed-Null Equality & W>=2 Discovery
    print("\n[1C] Theorem 52.3 — Shared-Noise TV Dichotomy, Fixed-Null Equality & W>=2 Discovery")
    mu = (F(0), F(1, 4))

    def law_1c(h: int, d1: Tuple[int, ...], d2: Tuple[int, ...], prior: Dict[int, Dict[Tuple[int, ...], F]]) -> F:
        return sum(
            sum(w * math.prod(_exact_channel_prob(z, x, 2, e) for z, x in zip(d1, old)) for old, w in prior[h].items())
            * math.prod(_exact_channel_prob(z, 0, 2, e) for z in d2)
            for e in mu
        ) / len(mu)

    def tv_1c(prior: Dict[int, Dict[Tuple[int, ...], F]], n1: int, n2: int) -> F:
        return sum(
            abs(law_1c(0, d1, d2, prior) - law_1c(1, d1, d2, prior))
            for d1 in itertools.product((0, 1), repeat=n1)
            for d2 in itertools.product((0, 1), repeat=n2)
        ) / 2

    for n1 in (1, 2, 3):
        for o0, o1 in itertools.product(itertools.product((0, 1), repeat=n1), repeat=2):
            assert tv_1c({0: {o0: F(1)}, 1: {o1: F(1)}}, n1, 0) == tv_1c({0: {o0: F(1)}, 1: {o1: F(1)}}, n1, 2)
    pr_nuis = {0: {(0, 0): F(1, 8), (1, 1): F(7, 8)}, 1: {(0, 1): F(1)}}
    tv_n0, tv_n1, tv_n2 = tv_1c(pr_nuis, 2, 0), tv_1c(pr_nuis, 2, 1), tv_1c(pr_nuis, 2, 2)
    assert (tv_n0, tv_n1, tv_n2) == (F(11, 16), F(89, 128), F(359, 512))
    pr_ha = {0: {(0, 0): F(1, 12), (1, 1): F(11, 12)}, 1: {(0, 1): F(1)}}
    assert (tv_1c(pr_ha, 2, 0), tv_1c(pr_ha, 2, 1)) == (F(11, 16), F(67, 96))

    mu_flip = (F(1, 10), F(9, 10))
    def tv_flip(n2: int) -> F:
        return sum(
            abs(
                sum(_exact_channel_prob(d1, 0, 2, e) * math.prod(_exact_channel_prob(z, 0, 2, e) for z in d2) for e in mu_flip)
                - sum(_exact_channel_prob(d1, 1, 2, e) * math.prod(_exact_channel_prob(z, 0, 2, e) for z in d2) for e in mu_flip)
            ) / 2
            for d1 in (0, 1) for d2 in itertools.product((0, 1), repeat=n2)
        ) / 2
    assert tv_flip(0) == 0 and tv_flip(1) == F(16, 25)
    assert [sum(sum(_exact_channel_prob(z, h, 2, e) for h in range(2)) / 2 for e in mu) / 2 for z in range(2)] == [F(1, 2), F(1, 2)]
    print("  1C-1 Deterministic informative TV rigidity (n=1..3): exact | Flip-crossing (0.1/0.9): TV 0 -> 16/25")
    print(f"  1C-2 Latent-mixture TV escape: nuisance51 {tv_n0}->{tv_n1}->{tv_n2} | audit-IV 11/16->67/96 | Fixed-Null n=1 E[log BF]=0")

    g_w2 = RelationalSupportGraph(20)
    rp, rc = g_w2.register_relation(2, 1), g_w2.register_relation(2, 2)
    for u in range(20):
        c_val = 0 if u < 10 else 1
        g_w2.observe(rp, u, c_val, ctx=0)
        g_w2.observe(rc, u, (1 if (u % 10) < 9 else 0) if c_val == 0 else (1 if (u % 10) < 1 else 0), ctx=0)
        g_w2.observe(rc, u, (1 if (u % 10) < 1 else 0) if c_val == 0 else (1 if (u % 10) < 9 else 0), ctx=1)
    prop_w2, _ = g_w2.discover_edge(rc, [rp], list(range(20)), set(range(20)), max_arity=1)
    assert prop_w2 is not None and prop_w2["preds"] in ([(0, 1), (1, 0)], [(1, 0), (0, 1)])

    g_w2b = RelationalSupportGraph(60)
    rp_b, rc_b = g_w2b.register_relation(6, 1), g_w2b.register_relation(2, 2)
    for ci, (k0, k1) in enumerate([(9, 9), (1, 1), (4, 10), (10, 4), (6, 0), (0, 6)]):
        for j in range(10):
            u = ci * 10 + j
            g_w2b.observe(rp_b, u, ci, ctx=0)
            g_w2b.observe(rc_b, u, 1 if j < k0 else 0, ctx=0)
            g_w2b.observe(rc_b, u, 1 if j < k1 else 0, ctx=1)
    prop_w2b, _ = g_w2b.discover_edge(rc_b, [rp_b], list(range(60)), set(range(60)), max_arity=1)
    assert prop_w2b is not None
    c2b = prop_w2b["rule"]["cell_to_bit"]
    assert frozenset((frozenset(c for c, b in c2b.items() if b == 0), frozenset(c for c, b in c2b.items() if b == 1))) == frozenset((frozenset({(0,), (2,), (3,)}), frozenset({(1,), (4,), (5,)})))
    print("  1C-3 W=2 discovery: pooled-cancellation (0.9,0.1)/(0.1,0.9) & coord-sort-miss fixture BOTH solved exact by fixed-label generator!")

    # [1D] BeliefTrack Exact Joint-State Oracle, Guards, & DAG Topological Invariants
    print("\n[1D] BeliefTrack Exact Joint-State Oracle, Stationary Guards & DAG Topological Invariants")
    s51_etas = (0.02, 0.06, 0.14, 0.25, 0.38)
    bt_eq = BeliefTrack(1, 1, 2, eta_grid=s51_etas, drift_grid=(0.0,), p_reenter=0.0)
    for _ in range(255): bt_eq.observe(0, 0, 0, phys_t=0)
    for _ in range(265): bt_eq.observe(0, 0, 1, phys_t=0)
    p_eq = bt_eq.posterior(0, 0, phys_t=0)
    l0 = logsumexp([255 * math.log(1 - e) + 265 * math.log(e) for e in s51_etas])
    l1 = logsumexp([265 * math.log(1 - e) + 255 * math.log(e) for e in s51_etas])
    assert abs(p_eq[0] - math.exp(l0 - logsumexp2(l0, l1))) < 1e-12

    # Brute-force 1-tick joint (mode, label) oracle on irregular gaps t=0 (val=0), t=3 (val=1), forecast t=10!
    D_or, K_or, p_or = len(DRIFT_GRID), 3, 0.005
    bt_or = BeliefTrack(1, 1, K_or, eta_grid=ETA_GRID, drift_grid=DRIFT_GRID, p_reenter=p_or)
    bt_or.observe(0, 0, 0, phys_t=0)
    bt_or.observe(0, 0, 1, phys_t=3)
    p_bt_10 = bt_or.posterior(0, 0, phys_t=10)
    # Brute-force 1-tick DP over (eta, mode, label)
    T1_or = [[(1.0 - p_or) if i == j else p_or / (D_or - 1) for j in range(D_or)] for i in range(D_or)]
    rhos_or = [1.0 - K_or * eps / (K_or - 1) for eps in DRIFT_GRID]
    bf_post = [0.0] * K_or
    for eta in ETA_GRID:
        # Start at t=0 uniform over (mode, label), observe val=0
        w_st = [[(1.0 / (len(ETA_GRID) * D_or * K_or)) * ((1.0 - eta) if z == 0 else eta / (K_or - 1)) for z in range(K_or)] for _ in range(D_or)]
        for tick in range(1, 11):
            tmp = [[sum(T1_or[i][j] * w_st[i][z] for i in range(D_or)) for z in range(K_or)] for j in range(D_or)]
            w_st = [[rhos_or[j] * tmp[j][z] + (1.0 - rhos_or[j]) / K_or * sum(tmp[j]) for z in range(K_or)] for j in range(D_or)]
            if tick == 3:
                w_st = [[w_st[j][z] * ((1.0 - eta) if z == 1 else eta / (K_or - 1)) for z in range(K_or)] for j in range(D_or)]
        for j in range(D_or):
            for z in range(K_or):
                bf_post[z] += w_st[j][z]
    s_bf = sum(bf_post)
    bf_post = [x / s_bf for x in bf_post]
    oracle_err = max(abs(a - b) for a, b in zip(p_bt_10, bf_post))
    assert oracle_err < 1e-13
    # Verify stationary guard raises ValueError after timed switching (dt > 0) AND backwards time rejected!
    guard_ok = back_ok = False
    try:
        bt_or.unit_ll_stat(0, 0, bt_or.stat_idx[0], 0)
    except ValueError:
        guard_ok = True
    try:
        bt_or.observe(0, 0, 0, phys_t=2)
    except ValueError:
        back_ok = True
    assert guard_ok and back_ok

    bt_uf = BeliefTrack(1, 1, 2)
    for _ in range(2000): bt_uf.observe(0, 0, 0, phys_t=0)
    assert all(math.isfinite(v) for g in range(bt_uf.G) for v in bt_uf.log_b[0][0][g]) and bt_uf.map_value(0, 0, 0) == 0

    bt_pool = BeliefTrack(10, 1, 4)
    cnt_ex = [0, 0, 0, 0]
    for u, z in [(0, 0), (0, 0), (1, 0), (2, 1), (3, 0), (4, 2)]:
        bt_pool.observe(u, 0, z, phys_t=0)
        cnt_ex[z] += 1
    ll_bt = bt_pool.pooled_ll_stat([list(range(10))], dropped_obs=0)
    ll_cnt = logsumexp([-math.log(len(ETA_GRID)) + logsumexp([-math.log(4) + cnt_ex[z] * math.log(1 - e) + (sum(cnt_ex) - cnt_ex[z]) * math.log(e / 3) for z in range(4)]) for e in ETA_GRID])
    assert abs(ll_bt - ll_cnt) < 1e-12

    bt_rep = BeliefTrack(1, 1, 2)
    assert bt_rep.observe(0, 0, 0, phys_t=5, event_id=10)
    snap_r = (copy.deepcopy(bt_rep.log_b), copy.deepcopy(bt_rep.log_ev), bt_rep.n_obs[0][0])
    # Duplicate/older event_id MUST return False with 0-delta even if phys_t is older than last_t!
    assert not bt_rep.observe(0, 0, 1, phys_t=5, event_id=10) and not bt_rep.observe(0, 0, 1, phys_t=0, event_id=5)
    assert (bt_rep.log_b, bt_rep.log_ev, bt_rep.n_obs[0][0]) == snap_r
    assert bt_rep.observe(0, 0, 0, phys_t=5, event_id=None) and bt_rep.n_obs[0][0] == 2
    print(f"  1D-1 255v265 P(0)={p_eq[0]:.8f} | Joint-HMM oracle (t=0,3->10) err={oracle_err:.2e} | StatGuard=OK | BackTimeGuard=OK | 2000-read=OK | Replay=0-delta")

    # [1D-2] Deterministic DAG cycle rejection, diamond order-independence, Depth-4 reconciliation & Co-Parent blocking
    def build_diamond(reverse_install: bool) -> Tuple[List[int], Dict[int, str]]:
        g = RelationalSupportGraph(4)
        ra, rb, rc, rd = [g.register_relation(2, 1) for _ in range(4)]
        for u in range(4):
            g.observe(ra, u, u % 2)
        p_ab = {"child_rid": rb, "preds": [(0, 1)], "rule": {"parent_rids": (ra,), "cell_to_bit": {(0,): 0, (1,): 1}}}
        p_ac = {"child_rid": rc, "preds": [(0, 1)], "rule": {"parent_rids": (ra,), "cell_to_bit": {(0,): 0, (1,): 1}}}
        p_bd = {"child_rid": rd, "preds": [(0, 1)], "rule": {"parent_rids": (rb, rc), "cell_to_bit": {(0, 0): 0, (1, 1): 1}}}
        cert_ok = {"certified": True, "j_slot": 1}
        if reverse_install:
            e_bd = g.install_edge(p_bd, cert_ok, [0, 1, 2, 3])
            e_ac = g.install_edge(p_ac, cert_ok, [0, 1, 2, 3])
            e_ab = g.install_edge(p_ab, cert_ok, [0, 1, 2, 3])
            g.edges[e_bd]["snapshot_preds"] = {u: g.edge_pred_tuple(g.edges[e_bd], u) for u in range(4)}
        else:
            e_ab = g.install_edge(p_ab, cert_ok, [0, 1, 2, 3])
            e_ac = g.install_edge(p_ac, cert_ok, [0, 1, 2, 3])
            e_bd = g.install_edge(p_bd, cert_ok, [0, 1, 2, 3])
        cyc_rej = False
        try:
            g.install_edge({"child_rid": ra, "preds": [(0, 1)], "rule": {"parent_rids": (rd,), "cell_to_bit": {(0,): 0, (1,): 1}}}, cert_ok, [0, 1, 2, 3])
        except ValueError:
            cyc_rej = True
        assert cyc_rej
        g.advance_clock(60)
        for _ in range(4):
            g.observe(ra, 0, 1)
        fl = g.propagate_premise_update(ra, [0, 1, 2, 3])
        return ([g.edges[eid]["child_rid"] for eid, _ in fl], {g.edges[eid]["child_rid"]: g.edges[eid]["status"] for eid in g.edges})

    ch_fwd, st_fwd = build_diamond(False)
    ch_rev, st_rev = build_diamond(True)
    assert sorted(ch_fwd) == sorted(ch_rev) == [1, 2, 3] and st_fwd == st_rev == {1: "SUSPECT", 2: "SUSPECT", 3: "SUSPECT"}

    # Depth-4 chain A -> M -> Y -> Z: retracting A->M when M stays intact MUST reinstate BOTH M->Y and Y->Z!
    g4 = RelationalSupportGraph(40)
    rA, rM, rY, rZ = [g4.register_relation(2, 1) for _ in range(4)]
    for u in range(40):
        g4.observe(rA, u, 0 if u < 30 else 1, record_revealed=False)
    c_ok = {"certified": True, "j_slot": 1}
    eAM = g4.install_edge({"child_rid": rM, "preds": [(0, 1)], "rule": {"parent_rids": (rA,), "cell_to_bit": {(0,): 0, (1,): 1}}}, c_ok, list(range(40)))
    eMY = g4.install_edge({"child_rid": rY, "preds": [(0, 1)], "rule": {"parent_rids": (rM,), "cell_to_bit": {(0,): 0, (1,): 1}}}, c_ok, list(range(40)))
    eYZ = g4.install_edge({"child_rid": rZ, "preds": [(0, 1)], "rule": {"parent_rids": (rY,), "cell_to_bit": {(0,): 0, (1,): 1}}}, c_ok, list(range(40)))
    g4.advance_clock(60)
    for u in range(15):
        for _ in range(4): g4.observe(rA, u, 1, record_revealed=False)
    fl4 = g4.propagate_premise_update(rA, list(range(40)))
    assert {eid for eid, _ in fl4} == {eAM, eMY, eYZ}
    res_am = g4.revalidate_edge(eAM, list(range(30)), list(range(40)), lambda u, w: 0, random.Random(0), max_pairs=12)
    assert res_am["outcome"] == "RETRACTED_FAILED_CERT"
    assert g4.edges[eAM]["status"] == "RETRACTED" and g4.edges[eMY]["status"] == "ACTIVE" and g4.edges[eYZ]["status"] == "ACTIVE"

    # Co-parent blocking: A->M and independent P2 feed (M, P2)->Y; BOTH A and P2 shift, M stays intact -> (M, P2)->Y MUST stay SUSPECT!
    gcp = RelationalSupportGraph(40)
    rA2, rM2, rP2, rY2 = [gcp.register_relation(2, 1) for _ in range(4)]
    for u in range(40):
        gcp.observe(rA2, u, 0 if u < 30 else 1, record_revealed=False)
        gcp.observe(rP2, u, u % 2, record_revealed=False)
    eAM2 = gcp.install_edge({"child_rid": rM2, "preds": [(0, 1)], "rule": {"parent_rids": (rA2,), "cell_to_bit": {(0,): 0, (1,): 1}}}, c_ok, list(range(40)))
    eMPY = gcp.install_edge({"child_rid": rY2, "preds": [(0, 1)], "rule": {"parent_rids": (rM2, rP2), "cell_to_bit": {(0, 0): 0, (0, 1): 1, (1, 0): 1, (1, 1): 0}}}, c_ok, list(range(40)))
    gcp.advance_clock(60)
    for u in range(15):
        for _ in range(4):
            gcp.observe(rA2, u, 1, record_revealed=False)
            gcp.observe(rP2, u, 1 - (u % 2), record_revealed=False)
    gcp.propagate_premise_update({rA2, rP2}, list(range(40)))
    assert gcp.edges[eMPY]["suspect_causes"] == {rM2, rP2}
    res_am2 = gcp.revalidate_edge(eAM2, list(range(30)), list(range(40)), lambda u, w: 0, random.Random(0), max_pairs=12)
    assert res_am2["outcome"] == "RETRACTED_FAILED_CERT"
    assert gcp.edges[eMPY]["status"] == "SUSPECT" and rP2 in gcp.edges[eMPY]["suspect_causes"]

    # Sol Round-3 regression #1 (OneDiscordantRead): in A->M->Y->Z, u==0 flips M(0)=1 while 29/30 stay 0 -> MUST NOT reinstate M->Y or Y->Z!
    g4d = RelationalSupportGraph(40)
    rAd, rMd, rYd, rZd = [g4d.register_relation(2, 1) for _ in range(4)]
    for u in range(40):
        g4d.observe(rAd, u, 0 if u < 30 else 1, record_revealed=False)
    eAMd = g4d.install_edge({"child_rid": rMd, "preds": [(0, 1)], "rule": {"parent_rids": (rAd,), "cell_to_bit": {(0,): 0, (1,): 1}}}, c_ok, list(range(40)))
    eMYd = g4d.install_edge({"child_rid": rYd, "preds": [(0, 1)], "rule": {"parent_rids": (rMd,), "cell_to_bit": {(0,): 0, (1,): 1}}}, c_ok, list(range(40)))
    eYZd = g4d.install_edge({"child_rid": rZd, "preds": [(0, 1)], "rule": {"parent_rids": (rYd,), "cell_to_bit": {(0,): 0, (1,): 1}}}, c_ok, list(range(40)))
    g4d.advance_clock(60)
    for u in range(15):
        for _ in range(4): g4d.observe(rAd, u, 1, record_revealed=False)
    g4d.propagate_premise_update(rAd, list(range(40)))
    res_amd = g4d.revalidate_edge(eAMd, list(range(30)), list(range(40)), lambda u, w: 1 if u == 0 else 0, random.Random(0), max_pairs=15)
    assert res_amd["outcome"] == "RETRACTED_FAILED_CERT"
    assert g4d.edges[eMYd]["status"] == "SUSPECT" and g4d.edges[eYZd]["status"] == "SUSPECT"
    assert 0 in g4d.compute_support_delta(eMYd, list(range(40)))["delta_flip"]

    # Sol Round-4 regression #1 (GainBlock): extra unit u=40 has no initial A (snapshot None), then direct M(40)=1 -> M->Y gains prediction -> MUST NOT reinstate M->Y or Y->Z!
    g4g = RelationalSupportGraph(41)
    rAg, rMg, rYg, rZg = [g4g.register_relation(2, 1) for _ in range(4)]
    for u in range(40):
        g4g.observe(rAg, u, 0 if u < 30 else 1, record_revealed=False)
    eAMg = g4g.install_edge({"child_rid": rMg, "preds": [(0, 1)], "rule": {"parent_rids": (rAg,), "cell_to_bit": {(0,): 0, (1,): 1}}}, c_ok, list(range(41)))
    eMYg = g4g.install_edge({"child_rid": rYg, "preds": [(0, 1)], "rule": {"parent_rids": (rMg,), "cell_to_bit": {(0,): 0, (1,): 1}}}, c_ok, list(range(41)))
    eYZg = g4g.install_edge({"child_rid": rZg, "preds": [(0, 1)], "rule": {"parent_rids": (rYg,), "cell_to_bit": {(0,): 0, (1,): 1}}}, c_ok, list(range(41)))
    assert g4g.edges[eMYg]["snapshot_preds"][40] == (None,)
    g4g.advance_clock(60)
    for u in range(15):
        for _ in range(4): g4g.observe(rAg, u, 1, record_revealed=False)
    g4g.observe(rMg, 40, 1, record_revealed=False)  # Uncertified new coverage on u=40!
    g4g.propagate_premise_update(rAg, list(range(41)))
    res_amg = g4g.revalidate_edge(eAMg, list(range(30)), list(range(41)), lambda u, w: 0, random.Random(0), max_pairs=12)
    assert res_amg["outcome"] == "RETRACTED_FAILED_CERT"
    assert g4g.edges[eMYg]["status"] == "SUSPECT" and g4g.edges[eYZg]["status"] == "SUSPECT"
    assert g4g.compute_support_delta(eMYg, list(range(41)))["ctx_gains"] == 1

    # Sol Round-3 regression #2 (MixedTransRevalBlock): edge flips BOTH 0->1 (true!) and 1->0 (false!) -> revalidate_edge MUST NOT reaffirm!
    gmx = RelationalSupportGraph(64)
    rAmx, rYmx = gmx.register_relation(2, 1), gmx.register_relation(2, 1)
    for u in range(64):
        gmx.observe(rAmx, u, 0 if u < 32 else 1, record_revealed=False)
    eAYmx = gmx.install_edge({"child_rid": rYmx, "preds": [(0, 1)], "rule": {"parent_rids": (rAmx,), "cell_to_bit": {(0,): 0, (1,): 1}}}, c_ok, list(range(64)))
    gmx.advance_clock(60)
    # Units 0..15 flip 0->1; units 32..47 flip 1->0
    for u in range(16):
        for _ in range(4): gmx.observe(rAmx, u, 1, record_revealed=False)
    for u in range(32, 48):
        for _ in range(4): gmx.observe(rAmx, u, 0, record_revealed=False)
    gmx.propagate_premise_update(rAmx, list(range(64)))
    # World co-moves ONLY on 0->1 (units 0..15 become 1), NOT on 1->0 (units 32..47 stay 1!)
    res_mx = gmx.revalidate_edge(eAYmx, list(range(64)), list(range(64)), lambda u, w: 0 if (16 <= u < 32) else 1, random.Random(0), max_pairs=16)
    assert res_mx["outcome"] == "RETRACTED_FAILED_CERT" and gmx.edges[eAYmx]["status"] == "RETRACTED"

    # Sol Round-5 regression #1 (RevalGainBlock): 20 flips (0->1) + 20 controls (0->0) + u=40 initially None -> 1 (truth 0) -> MUST NOT reaffirm!
    grg = RelationalSupportGraph(41)
    rArg, rYrg = grg.register_relation(2, 1), grg.register_relation(2, 1)
    for u in range(40):
        grg.observe(rArg, u, 0, record_revealed=False)
    eAYrg = grg.install_edge({"child_rid": rYrg, "preds": [(0, 1)], "rule": {"parent_rids": (rArg,), "cell_to_bit": {(0,): 0, (1,): 1}}}, c_ok, list(range(41)))
    assert grg.edges[eAYrg]["snapshot_preds"][40] == (None,)
    grg.advance_clock(60)
    for u in list(range(20)) + [40]:
        for _ in range(4): grg.observe(rArg, u, 1, record_revealed=False)
    grg.propagate_premise_update(rArg, list(range(41)))
    res_rg = grg.revalidate_edge(eAYrg, list(range(40)), list(range(41)), lambda u, w: 1 if u < 20 else 0, random.Random(0), max_pairs=18)
    assert res_rg["outcome"] == "RETRACTED_UNVERIFIED_GAIN" and not res_rg["certified"] and res_rg["queries_used"] == 0
    assert grg.edges[eAYrg]["status"] == "RETRACTED" and grg.effective_value(rYrg, 40) is None

    # Sol Round-5 regression #2 (BranchSplit): A->M with M->Y (maps 0) and M->Z (maps 1); discordant M(0)=1 during failed reval MUST reinstate M->Y AND flag M->Z SUSPECT!
    gbr = RelationalSupportGraph(40)
    rAb, rMb, rYb, rZb = [gbr.register_relation(2, 1) for _ in range(4)]
    for u in range(40):
        gbr.observe(rAb, u, 0, record_revealed=False)
    eAMb = gbr.install_edge({"child_rid": rMb, "preds": [(0, 1)], "rule": {"parent_rids": (rAb,), "cell_to_bit": {(0,): 0, (1,): 1}}}, c_ok, list(range(40)))
    eMYb = gbr.install_edge({"child_rid": rYb, "preds": [(0, 1)], "rule": {"parent_rids": (rMb,), "cell_to_bit": {(0,): 0}}}, c_ok, list(range(40)))
    eMZb = gbr.install_edge({"child_rid": rZb, "preds": [(0, 1)], "rule": {"parent_rids": (rMb,), "cell_to_bit": {(1,): 1}}}, c_ok, list(range(40)))
    gbr.advance_clock(60)
    for u in range(20):
        for _ in range(4): gbr.observe(rAb, u, 1, record_revealed=False)
    gbr.propagate_premise_update(rAb, list(range(40)))
    assert gbr.edges[eAMb]["status"] == "SUSPECT" and gbr.edges[eMYb]["status"] == "SUSPECT" and gbr.edges[eMZb]["status"] == "ACTIVE"
    res_br = gbr.revalidate_edge(eAMb, list(range(40)), list(range(40)), lambda u, w: 1 if u == 0 else 0, random.Random(0), max_pairs=20)
    assert res_br["outcome"] == "RETRACTED_FAILED_CERT" and gbr.relations[rMb].has_obs[0][0]
    assert gbr.edges[eAMb]["status"] == "RETRACTED" and gbr.edges[eMYb]["status"] == "ACTIVE"
    assert gbr.edges[eMZb]["status"] == "SUSPECT" and rMb in gbr.edges[eMZb]["suspect_causes"] and gbr.effective_value(rZb, 0) is None

    # Sol & Opus Round-6 regression (Reconverge): A->M, P->Q, M->Q (maps 1), (M,Q)->Y (XOR); discordant M(0)=1 MUST flag M->Q AND leave (M,Q)->Y SUSPECT (never emit Y(0)=1)!
    gsk = RelationalSupportGraph(40)
    rA_s, rM_s, rP_s, rQ_s, rY_s = [gsk.register_relation(2, 1) for _ in range(5)]
    for u in range(40):
        gsk.observe(rA_s, u, 0, record_revealed=False)
        gsk.observe(rP_s, u, 0, record_revealed=False)
    eAM_s = gsk.install_edge({"child_rid": rM_s, "preds": [(0, 1)], "rule": {"parent_rids": (rA_s,), "cell_to_bit": {(0,): 0, (1,): 1}}}, c_ok, list(range(40)))
    ePQ_s = gsk.install_edge({"child_rid": rQ_s, "preds": [(0, 1)], "rule": {"parent_rids": (rP_s,), "cell_to_bit": {(0,): 0, (1,): 1}}}, c_ok, list(range(40)))
    eMQ_s = gsk.install_edge({"child_rid": rQ_s, "preds": [(0, 1)], "rule": {"parent_rids": (rM_s,), "cell_to_bit": {(1,): 1}}}, c_ok, list(range(40)))
    eMQY_s = gsk.install_edge({"child_rid": rY_s, "preds": [(0, 1)], "rule": {"parent_rids": (rM_s, rQ_s), "cell_to_bit": {(0, 0): 0, (0, 1): 1, (1, 0): 1, (1, 1): 0}}}, c_ok, list(range(40)))
    gsk.advance_clock(60)
    for u in range(20):
        for _ in range(4): gsk.observe(rA_s, u, 1, record_revealed=False)
    gsk.propagate_premise_update(rA_s, list(range(40)))
    assert gsk.edges[eMQ_s]["status"] == "ACTIVE" and gsk.edges[eMQY_s]["status"] == "SUSPECT"
    res_sk = gsk.revalidate_edge(eAM_s, list(range(40)), list(range(40)), lambda u, w: 1 if u == 0 else 0, random.Random(0), max_pairs=20)
    assert res_sk["outcome"] == "RETRACTED_FAILED_CERT" and gsk.relations[rM_s].has_obs[0][0]
    assert gsk.edges[eMQ_s]["status"] == "SUSPECT" and gsk.edges[eMQY_s]["status"] == "SUSPECT"
    assert rQ_s in gsk.edges[eMQY_s]["suspect_causes"] and gsk.effective_value(rY_s, 0) is None

    # Post-suspension active child gain regression (ReinstChildGain): Y->Z installed while M->Y is SUSPECT (snapshot None); reinstating M->Y MUST flag Y->Z SUSPECT!
    grc = RelationalSupportGraph(40)
    rA_c, rM_c, rY_c, rZ_c = [grc.register_relation(2, 1) for _ in range(4)]
    for u in range(40):
        grc.observe(rA_c, u, 0, record_revealed=False)
    eAM_c = grc.install_edge({"child_rid": rM_c, "preds": [(0, 1)], "rule": {"parent_rids": (rA_c,), "cell_to_bit": {(0,): 0, (1,): 1}}}, c_ok, list(range(40)))
    eMY_c = grc.install_edge({"child_rid": rY_c, "preds": [(0, 1)], "rule": {"parent_rids": (rM_c,), "cell_to_bit": {(0,): 0}}}, c_ok, list(range(40)))
    grc.advance_clock(60)
    for u in range(20):
        for _ in range(4): grc.observe(rA_c, u, 1, record_revealed=False)
    grc.propagate_premise_update(rA_c, list(range(40)))
    eYZ_c = grc.install_edge({"child_rid": rZ_c, "preds": [(0, 1)], "rule": {"parent_rids": (rY_c,), "cell_to_bit": {(0,): 0}}}, c_ok, list(range(40)))
    assert grc.edges[eYZ_c]["snapshot_preds"][0] == (None,)
    res_rc = grc.revalidate_edge(eAM_c, list(range(40)), list(range(40)), lambda u, w: 0, random.Random(0), max_pairs=20)
    assert res_rc["outcome"] == "RETRACTED_FAILED_CERT" and grc.edges[eMY_c]["status"] == "ACTIVE"
    assert grc.edges[eYZ_c]["status"] == "SUSPECT" and grc.effective_value(rZ_c, 0) is None

    # Sol Round-7 regression (AssistFlip): after g4 reinstatement, matching M(38)=1 restores Y(38)=Z(38)=1 cleanly,
    # whereas discordant M(39)=0 (1->0 flip vs snapshot (1,)) MUST flag M->Y and Y->Z SUSPECT on propagate_premise_update!
    assert g4.edges[eMY]["snapshot_preds"][38] == (1,) and g4.edges[eMY]["snapshot_preds"][39] == (1,)
    assert g4.effective_value(rY, 38) is None and g4.effective_value(rY, 39) is None
    g4.observe(rM, 38, 1, record_revealed=False)
    g4.propagate_premise_update(rM, list(range(40)))
    assert g4.edges[eMY]["status"] == "ACTIVE" and g4.edges[eYZ]["status"] == "ACTIVE"
    assert g4.effective_value(rY, 38) == 1 and g4.effective_value(rZ, 38) == 1
    g4.observe(rM, 39, 0, record_revealed=False)
    g4.propagate_premise_update(rM, list(range(40)))
    assert g4.edges[eMY]["status"] == "SUSPECT" and g4.edges[eYZ]["status"] == "SUSPECT"
    assert g4.effective_value(rY, 39) is None and g4.effective_value(rZ, 39) is None

    # Opus Round-7 P1-1 regression (SnapRestoreGain): Y->Z installed while M->Y has tolerated losses (snapshot None on u=38);
    # direct M(38)=1 restores M->Y exactly to snapshot -> MUST propagate to Y and flag Y->Z SUSPECT for its coverage gain!
    gsr = RelationalSupportGraph(40)
    rA_r, rM_r, rY_r, rZ_r = [gsr.register_relation(2, 1) for _ in range(4)]
    for u in range(40):
        gsr.observe(rA_r, u, 0 if u < 30 else 1, record_revealed=False)
    eAM_r = gsr.install_edge({"child_rid": rM_r, "preds": [(0, 1)], "rule": {"parent_rids": (rA_r,), "cell_to_bit": {(0,): 0, (1,): 1}}}, c_ok, list(range(40)))
    eMY_r = gsr.install_edge({"child_rid": rY_r, "preds": [(0, 1)], "rule": {"parent_rids": (rM_r,), "cell_to_bit": {(0,): 0, (1,): 1}}}, c_ok, list(range(40)))
    gsr.advance_clock(60)
    for u in range(15):
        for _ in range(4): gsr.observe(rA_r, u, 1, record_revealed=False)
    gsr.propagate_premise_update(rA_r, list(range(40)))
    res_sr = gsr.revalidate_edge(eAM_r, list(range(30)), list(range(40)), lambda u, w: 0, random.Random(0), max_pairs=12)
    assert res_sr["outcome"] == "RETRACTED_FAILED_CERT" and gsr.edges[eMY_r]["status"] == "ACTIVE" and (38, 0) in gsr.edges[eMY_r]["tolerated_losses"]
    eYZ_r = gsr.install_edge({"child_rid": rZ_r, "preds": [(0, 1)], "rule": {"parent_rids": (rY_r,), "cell_to_bit": {(0,): 0, (1,): 1}}}, c_ok, list(range(40)))
    assert gsr.edges[eYZ_r]["snapshot_preds"][38] == (None,)
    gsr.observe(rM_r, 38, 1, record_revealed=False)
    gsr.propagate_premise_update(rM_r, list(range(40)))
    assert gsr.edges[eMY_r]["status"] == "ACTIVE" and gsr.edges[eYZ_r]["status"] == "SUSPECT" and gsr.effective_value(rZ_r, 38) is None

    # Simultaneous multi-context flip + loss check
    g_mc = RelationalSupportGraph(2)
    rp_m, rc_m = g_mc.register_relation(2, 1), g_mc.register_relation(2, 2)
    g_mc.observe(rp_m, 0, 0); g_mc.observe(rp_m, 1, 1)
    em = g_mc.install_edge({"child_rid": rc_m, "preds": [(0, 1), (0, -1)], "rule": {"parent_rids": (rp_m,), "cell_to_bit": {(0,): 0, (1,): 1}}}, {"certified": True, "j_slot": 1}, [0, 1])
    g_mc.advance_clock(60)
    for _ in range(4): g_mc.observe(rp_m, 0, 1)
    dm = g_mc.compute_support_delta(em, [0, 1])
    assert dm["delta_flip"] == [0] and dm["ctx_flips"] == 1 and dm["ctx_losses"] == 1
    print("  1D-2 DAG invariants: CycleReject=OK | Diamond(fwd==rev)=OK | Depth4=OK | CoParent=OK | OneDisc=OK | GainBlock=OK | MixedReval=OK | RevalGainBlock=OK | BranchSplit=OK | Reconverge=OK | ReinstChildGain=OK | AssistFlip=OK | SnapRestoreGain=OK | MultiCtx=OK")


# =============================================================================
# 3. MODULE 2: DOWNWARD REVISION -> UPWARD SUPPORT INVALIDATION & RE-INQUIRY
# =============================================================================

def run_module_2(seed_offset: int) -> None:
    print("\n" + "=" * 78)
    print("MODULE 2: DOWNWARD REVISION -> UPWARD SUPPORT INVALIDATION & MATCHED-CONTROL RE-INQUIRY")
    print("=" * 78)

    n_seeds = 30
    eta1, eta2 = 0.09, 0.05  # Strictly off-grid!
    regimes = [
        "2A_Decouple_NoBackup",
        "2A_Decouple_WithBackup",
        "2B_CoMove_WithBackup",
        "2C_GlobalShift_Confound",
        "2D_PartialCoMove_50pct",
        "2E_SilentTargetDrift_Ctrl",
        "2F_ShiftLockedOnly_NoPrb",
    ]
    # Include BOTH RandChildProbe (20-read BF screen) AND RandChild-MatchedRule (same max 36-read cert+screen rule, random untargeted pairs!)
    pols_2 = ["BlindTrust-S51", "BlindRetract", "StaleSnapshot", "RandChildProbe", "RandChild-MatchRule", "SupportGraph-Matched"]

    print(f"\n[2A-2F] 7-Regime Support-Shift Attribution (30 seeds, N=162 [locked HO=24], off-grid eta1={eta1}, eta2={eta2})")
    print(f"  {'Regime':<25} | {'Policy':<20} | {'HO_Acc(SE)':>12} | {'Cov':>5} | {'ShiftHO':>7} | {'ReAff':>5} | {'Retr':>5} | {'BakAct':>6} | {'PostQ':>5}")

    saved_prem_2a: Dict[int, Tuple[Any, ...]] = {}
    prem_match_ok = 0

    for reg in regimes:
        stats: Dict[str, Dict[str, List[float]]] = {p: defaultdict(list) for p in pols_2}
        for s in range(n_seeds):
            rng_w = random.Random(make_seed(seed_offset, "M2_world_coupled", s))
            perm = list(range(162))
            rng_w.shuffle(perm)
            init_disc = perm[:16]
            init_cert1 = perm[16:48]
            init_certb = perm[48:84]
            probe_flip = perm[84:102]    # 18 units: old=0 -> new=1 (except 2E/2F)
            probe_ctrl0 = perm[102:120]  # 18 units: old=0 -> new=0
            probe_ctrl1 = perm[120:138]  # 18 units: old=1 -> new=1 (balanced mixed-class probe pool!)
            ho_flip = perm[138:150]
            ho_ctrl0 = perm[150:156]
            ho_ctrl1 = perm[156:162]
            ho_all = ho_flip + ho_ctrl0 + ho_ctrl1
            probe_all = probe_flip + probe_ctrl0 + probe_ctrl1
            active_all = init_disc + init_cert1 + init_certb + probe_all

            r1_old = [0] * 162
            for u in init_disc[8:] + init_cert1[16:] + init_certb[18:] + probe_ctrl1 + ho_ctrl1:
                r1_old[u] = 1
            r_bak_true = list(r1_old)

            r1_new = list(r1_old)
            if reg == "2F_ShiftLockedOnly_NoPrb":
                for u in ho_flip: r1_new[u] = 1
            elif reg != "2E_SilentTargetDrift_Ctrl":
                for u in probe_flip + ho_flip: r1_new[u] = 1

            r2_old = list(r1_old)
            if reg in ("2A_Decouple_NoBackup", "2A_Decouple_WithBackup", "2F_ShiftLockedOnly_NoPrb"):
                r2_new = list(r2_old)
            elif reg == "2B_CoMove_WithBackup":
                r2_new = list(r1_new)
            elif reg == "2C_GlobalShift_Confound":
                r2_new = [1] * 162
            elif reg == "2D_PartialCoMove_50pct":
                r2_new = list(r2_old)
                for u in probe_flip[:9] + ho_flip[:6]: r2_new[u] = 1
            else:
                r2_new = [1 - v for v in r2_old]

            has_backup = reg in ("2A_Decouple_WithBackup", "2B_CoMove_WithBackup")

            rng_init = random.Random(make_seed(seed_offset, "M2_init_coupled", s))
            init_r1_draws = {u: [depolarize_sample(rng_init, r1_old[u], 2, eta1) for _ in range(3)] for u in range(162)}
            init_rb_draws = {u: [depolarize_sample(rng_init, r_bak_true[u], 2, eta1) for _ in range(3)] for u in range(162)}
            init_r2_disc = {u: depolarize_sample(rng_init, r2_old[u], 2, eta2) for u in init_disc}

            rng_sh = random.Random(make_seed(seed_offset, "M2_shift_coupled", s))
            shift_targets = ho_flip if reg == "2F_ShiftLockedOnly_NoPrb" else ([] if reg == "2E_SilentTargetDrift_Ctrl" else (probe_flip + ho_flip))
            post_r1_draws = {u: [depolarize_sample(rng_sh, r1_new[u], 2, eta1) for _ in range(4)] for u in shift_targets}

            if reg == "2A_Decouple_WithBackup":
                saved_prem_2a[s] = (r1_old, r1_new, init_r1_draws, init_rb_draws, init_r2_disc, post_r1_draws)
            elif reg == "2B_CoMove_WithBackup":
                assert saved_prem_2a[s] == (r1_old, r1_new, init_r1_draws, init_rb_draws, init_r2_disc, post_r1_draws)
                prem_match_ok += 1

            base_obs = RelationalSupportGraph(162, alpha_lifetime=0.05, spending="polynomial")
            r1_id, rb_id, r2_id = base_obs.register_relation(2, 1), base_obs.register_relation(2, 1), base_obs.register_relation(2, 1)
            for u in range(162):
                for v in init_r1_draws[u]: base_obs.observe(r1_id, u, v, ctx=0)
                if has_backup:
                    for v in init_rb_draws[u]: base_obs.observe(rb_id, u, v, ctx=0)
            for u, z in init_r2_disc.items(): base_obs.observe(r2_id, u, z, ctx=0)

            rng_c0 = random.Random(make_seed(seed_offset, "M2_cert0", s))
            prop1, _ = base_obs.discover_edge(r2_id, [r1_id], init_disc + init_cert1, set(init_disc), max_arity=1, rng_tie=rng_c0)
            e1_id: Optional[int] = None
            if prop1 is not None:
                c1 = base_obs.certify_edge(prop1, init_disc + init_cert1, lambda u, w: depolarize_sample(rng_c0, r2_old[u], 2, eta2), rng_c0, max_pairs=16)
                if c1["certified"]:
                    e1_id = base_obs.install_edge(prop1, c1, list(range(162)))

            eb_id: Optional[int] = None
            if has_backup:
                prop_b, _ = base_obs.discover_edge(r2_id, [rb_id], init_disc + init_certb, set(init_disc), max_arity=1, rng_tie=rng_c0)
                if prop_b is not None:
                    cb = base_obs.certify_edge(prop_b, init_disc + init_certb, lambda u, w: depolarize_sample(rng_c0, r2_old[u], 2, eta2), rng_c0, max_pairs=18)
                    if cb["certified"]:
                        eb_id = base_obs.install_edge(prop_b, cb, list(range(162)))

            base_obs.advance_clock(60)
            for u, vs in post_r1_draws.items():
                for v in vs: base_obs.observe(r1_id, u, v, ctx=0)

            maj_c = Counter(init_r2_disc.values())
            mx_m = max(maj_c.values())
            maj_set = [z for z, c in maj_c.items() if c == mx_m]

            for pol in pols_2:
                obs = base_obs.clone()
                rng_p = random.Random(make_seed(seed_offset, "M2_pol", reg, s, pol))
                post_q = reaff = retr = 0

                def q_r2_post(u: int, w: int) -> int:
                    return depolarize_sample(rng_p, r2_new[u], 2, eta2)

                if e1_id is not None:
                    if pol == "BlindTrust-S51":
                        pass
                    elif pol == "BlindRetract":
                        if post_r1_draws:
                            for e in obs.edges.values():
                                if e["child_rid"] == r2_id: e["status"] = "RETRACTED"
                            retr = 1
                    elif pol == "StaleSnapshot":
                        pass
                    elif pol == "RandChildProbe":
                        flagged = obs.propagate_premise_update(r1_id, active_all + ho_all)
                        if flagged:
                            pool_r = [u for u in probe_all if u not in obs.revealed[r2_id]]
                            rng_p.shuffle(pool_r)
                            probed_r = pool_r[:20]
                            for u in probed_r:
                                obs.observe(r2_id, u, q_r2_post(u, 0), ctx=0); post_q += 1
                            pairs_l1 = [(u, obs.edge_pred_tuple(obs.edges[e1_id], u)[0]) for u in probed_r if obs.edge_pred_tuple(obs.edges[e1_id], u)[0] is not None]
                            if pairs_l1 and obs.relations[r2_id].fixed_pred_ll_stat(pairs_l1, 0) > len(pairs_l1) * obs.relations[r2_id]._lunif:
                                obs.edges[e1_id]["status"] = "ACTIVE"; reaff = 1
                                if eb_id is not None:
                                    dis_b = [(u, obs.edge_pred_tuple(obs.edges[eb_id], u)[0]) for u in probed_r if obs.edge_pred_tuple(obs.edges[eb_id], u)[0] != obs.edge_pred_tuple(obs.edges[e1_id], u)[0]]
                                    if dis_b and obs.relations[r2_id].fixed_pred_ll_stat(dis_b, 0) < len(dis_b) * obs.relations[r2_id]._lunif:
                                        obs.edges[eb_id]["status"] = "RETRACTED"
                            else:
                                obs.edges[e1_id]["status"] = "RETRACTED"; retr = 1
                    elif pol == "RandChild-MatchRule":
                        flagged = obs.propagate_premise_update(r1_id, active_all + ho_all)
                        if flagged:
                            pool_r = [u for u in probe_all if u not in obs.revealed[r2_id]]
                            b0_r = [u for u in pool_r if obs.edge_pred_tuple(obs.edges[e1_id], u)[0] == 0]
                            b1_r = [u for u in pool_r if obs.edge_pred_tuple(obs.edges[e1_id], u)[0] == 1]
                            if b0_r and b1_r:
                                prop_rm = {"child_rid": r2_id, "b0": frozenset(b0_r), "b1": frozenset(b1_r), "preds": [(0, 1)], "rule": obs.edges[e1_id]["rule"]}
                                cr_m = obs.certify_edge(prop_rm, list(set(b0_r) | set(b1_r)), q_r2_post, rng_p, max_pairs=18, randomize_order=True)
                                post_q = cr_m["queries_used"]
                                p_b1 = [q1 for (_, q1, _, _) in cr_m["pair_records"]]
                                p_all = [u for (q0, q1, _, _) in cr_m["pair_records"] for u in (q0, q1)]
                                ok_b1 = len(p_b1) > 0 and obs.relations[r2_id].fixed_pred_ll_stat([(u, 1) for u in p_b1], 0) > len(p_b1) * obs.relations[r2_id]._lunif
                                if cr_m["certified"] and ok_b1:
                                    obs.edges[e1_id]["status"] = "ACTIVE"; reaff = 1
                                    if eb_id is not None:
                                        dis_b = [(u, obs.edge_pred_tuple(obs.edges[eb_id], u)[0]) for u in p_all if obs.edge_pred_tuple(obs.edges[eb_id], u)[0] != obs.edge_pred_tuple(obs.edges[e1_id], u)[0]]
                                        if dis_b and obs.relations[r2_id].fixed_pred_ll_stat(dis_b, 0) < len(dis_b) * obs.relations[r2_id]._lunif:
                                            obs.edges[eb_id]["status"] = "RETRACTED"
                                else:
                                    obs.edges[e1_id]["status"] = "RETRACTED"; retr = 1
                            else:
                                obs.edges[e1_id]["status"] = "RETRACTED"; retr = 1
                    else:  # SupportGraph-Matched
                        flagged = obs.propagate_premise_update(r1_id, active_all + ho_all)
                        if flagged:
                            res_v = obs.revalidate_edge(e1_id, probe_all, list(range(162)), q_r2_post, rng_p, max_pairs=18)
                            post_q = res_v["queries_used"]
                            reaff = int(res_v["outcome"] == "REAFFIRMED")
                            retr = int(res_v["outcome"].startswith("RETRACTED"))

                def eval_units(ulist: Sequence[int]) -> Tuple[float, float]:
                    acc_s, cov_s = 0.0, 0
                    for u in ulist:
                        if e1_id is not None and pol == "StaleSnapshot":
                            pv = obs.edges[e1_id]["snapshot_preds"][u][0]
                        elif e1_id is not None and pol == "BlindTrust-S51":
                            pv = obs.edge_pred_tuple(obs.edges[e1_id], u)[0]
                        else:
                            pv = obs.effective_value(r2_id, u, 0, allow_derived=True)
                        if pv is not None:
                            cov_s += 1; acc_s += 1.0 if pv == r2_new[u] else 0.0
                        else:
                            acc_s += (1.0 / len(maj_set)) if r2_new[u] in maj_set else 0.0
                    return (acc_s / len(ulist), cov_s / len(ulist))

                ho_acc, ho_cov = eval_units(ho_all)
                sh_acc, _ = eval_units(ho_flip)
                bak_act = 1.0 if (eb_id is not None and obs.edges[eb_id]["status"] == "ACTIVE") else 0.0
                for k_m, val_m in [("ho_acc", ho_acc), ("ho_cov", ho_cov), ("sh_acc", sh_acc), ("reaff", float(reaff)), ("retr", float(retr)), ("bak_act", bak_act), ("post_q", float(post_q))]:
                    stats[pol][k_m].append(val_m)

        for pol in pols_2:
            m = stats[pol]
            ha, hse = mean_se(m["ho_acc"])
            print(
                f"  {reg:<25} | {pol:<20} | {100*ha:5.1f}±{100*hse:4.1f}% | {100*mean_se(m['ho_cov'])[0]:4.0f}% | "
                f"{100*mean_se(m['sh_acc'])[0]:6.1f}% | {int(sum(m['reaff'])):2d}/30 | {int(sum(m['retr'])):2d}/30 | {int(sum(m['bak_act'])):2d}/30 | {mean_se(m['post_q'])[0]:5.1f}"
            )
    assert prem_match_ok == n_seeds
    print(f"  Coupled premise-stream bit-for-bit identity (2A_WithBackup == 2B_WithBackup): {prem_match_ok}/{n_seeds} PASS")

    # [2G] Irrelevant / Fiber-Preserving Unit Check & Graph-Native 3-Node Cascade (Ra -> Rm -> Ry)
    print("\n[2G] Irrelevant/Fiber-Preserving Unit Check & Graph-Native 3-Node Cascade (Ra -> Rm -> Ry, 30 seeds)")
    obs_irr = RelationalSupportGraph(48, spending="polynomial")
    r_p, r_ir, r_y = obs_irr.register_relation(4, 1), obs_irr.register_relation(2, 1), obs_irr.register_relation(2, 1)
    for u in range(48):
        obs_irr.observe(r_p, u, 0 if u < 24 else 2); obs_irr.observe(r_ir, u, u % 2)
    for u in (0, 1, 2, 3, 24, 25, 26, 27): obs_irr.observe(r_y, u, 0 if u < 24 else 1)
    p_fib = {"child_rid": r_y, "b0": frozenset(range(24)), "b1": frozenset(range(24, 48)), "preds": [(0, 1)], "rule": {"parent_rids": (r_p,), "cell_to_bit": {(0,): 0, (1,): 0, (2,): 1, (3,): 1}}}
    cf = obs_irr.certify_edge(p_fib, list(range(48)), lambda u, w: 0 if u < 24 else 1, random.Random(1), max_pairs=12)
    assert cf["certified"]
    ef_id = obs_irr.install_edge(p_fib, cf, list(range(48)))
    obs_irr.advance_clock(60)
    for u in range(48):
        for _ in range(4): obs_irr.observe(r_ir, u, 1 - (u % 2))
    assert obs_irr.propagate_premise_update(r_ir, list(range(48))) == [] and obs_irr.edges[ef_id]["status"] == "ACTIVE"
    for u in range(24):
        for _ in range(4): obs_irr.observe(r_p, u, 1)
    assert obs_irr.propagate_premise_update(r_p, list(range(48))) == [] and obs_irr.edges[ef_id]["status"] == "ACTIVE"

    casc_stats: Dict[str, Dict[str, List[float]]] = {
        "A1_CleanRm": defaultdict(list),
        "A2_NoisyRm": defaultdict(list),
        "B_CoMove": defaultdict(list),
    }
    casc_ok = both_flag = 0
    for s in range(n_seeds):
        for case_k, eta_rm_probe, is_comove in [
            ("A1_CleanRm", 0.0, False),
            ("A2_NoisyRm", eta2, False),
            ("B_CoMove", eta2, True),
        ]:
            rng_c = random.Random(make_seed(seed_offset, "M2_casc_v8", case_k, s))
            obs = RelationalSupportGraph(124, spending="polynomial")
            ra, rm, ry = obs.register_relation(2, 1), obs.register_relation(2, 1), obs.register_relation(2, 1)
            perm = list(range(124)); rng_c.shuffle(perm)
            disc_u, cert_u = perm[:16], perm[16:52]
            p_flip, p_ctrl, ho_u = perm[52:72], perm[72:92], perm[92:116]
            ra_old = [1 if u in (disc_u[8:] + cert_u[18:] + ho_u[18:]) else 0 for u in range(124)]
            ra_new = list(ra_old)
            for u in p_flip + ho_u[:12]: ra_new[u] = 1
            rm_new = list(ra_new) if is_comove else list(ra_old)
            ry_new = list(rm_new)

            for u in range(124):
                for _ in range(3): obs.observe(ra, u, depolarize_sample(rng_c, ra_old[u], 2, eta1))
            for u in disc_u:
                obs.observe(rm, u, depolarize_sample(rng_c, ra_old[u], 2, eta2))
                obs.observe(ry, u, depolarize_sample(rng_c, ra_old[u], 2, eta2))
            p_am, _ = obs.discover_edge(rm, [ra], disc_u + cert_u, set(disc_u), max_arity=1, rng_tie=rng_c)
            if p_am is None: continue
            c_am = obs.certify_edge(p_am, disc_u + cert_u, lambda u, w: depolarize_sample(rng_c, ra_old[u], 2, eta2), rng_c, max_pairs=18)
            if not c_am["certified"]: continue
            e_am = obs.install_edge(p_am, c_am, list(range(124)))
            p_my, _ = obs.discover_edge(ry, [rm], disc_u + cert_u, set(disc_u), max_arity=1, rng_tie=rng_c)
            if p_my is None: continue
            c_my = obs.certify_edge(p_my, disc_u + cert_u, lambda u, w: depolarize_sample(rng_c, ra_old[u], 2, eta2), rng_c, max_pairs=18)
            if not c_my["certified"]: continue
            e_my = obs.install_edge(p_my, c_my, list(range(124)))
            casc_ok += 1

            obs.advance_clock(60)
            for u in p_flip + ho_u[:12]:
                for _ in range(4): obs.observe(ra, u, depolarize_sample(rng_c, ra_new[u], 2, eta1))
            flagged_ids = [eid for eid, _ in obs.propagate_premise_update(ra, list(range(124)))]
            if e_am in flagged_ids and e_my in flagged_ids:
                both_flag += 1

            obs.revalidate_edge(e_am, p_flip + p_ctrl, list(range(124)), lambda u, w: depolarize_sample(rng_c, rm_new[u], 2, eta_rm_probe), rng_c, max_pairs=18)
            reinst_now = obs.edges[e_my]["status"] == "ACTIVE"
            ry_q, my_reaff = 0, False
            if obs.edges[e_my]["status"] == "SUSPECT":
                res_my = obs.revalidate_edge(e_my, p_flip + p_ctrl, list(range(124)), lambda u, w: depolarize_sample(rng_c, ry_new[u], 2, eta2), rng_c, max_pairs=18)
                ry_q = res_my["queries_used"]
                my_reaff = res_my["outcome"] == "REAFFIRMED"
            cs = casc_stats[case_k]
            cs["ry_q"].append(float(ry_q))
            if is_comove:
                cs["reaff"].append(float(my_reaff))
                cs["ho"].append(sum((0.5 if obs.effective_value(ry, u, 0) is None else float(obs.effective_value(ry, u, 0) == ry_new[u])) for u in ho_u) / len(ho_u))
            else:
                cs["reinst"].append(float(reinst_now))
                cs["pre_cov"].append(sum(1 for u in ho_u if obs.effective_value(ry, u, 0) is not None) / len(ho_u))
                cs["pre_ho"].append(sum((0.5 if obs.effective_value(ry, u, 0) is None else float(obs.effective_value(ry, u, 0) == ry_new[u])) for u in ho_u) / len(ho_u))
                for u in ho_u:
                    for _ in range(3): obs.observe(rm, u, depolarize_sample(rng_c, rm_new[u], 2, eta1), record_revealed=False)
                obs.propagate_premise_update(rm, list(range(124)))
                cs["post_surv"].append(float(obs.edges[e_my]["status"] == "ACTIVE"))
                cs["ho"].append(sum((0.5 if obs.effective_value(ry, u, 0) is None else float(obs.effective_value(ry, u, 0) == ry_new[u])) for u in ho_u) / len(ho_u))

    print("  Unit checks: Unrelated R_irr shift -> 0 flagged (0 q) | Fiber-preserving shift (0->1 in {0,1}) -> 0 flagged (0 q)")
    print(f"  3-Node Cascade (Ra->Rm->Ry, init={casc_ok}/90, both_flagged={both_flag}/{casc_ok}):")
    for label_a, ck in [("Case A1 (Rm intact, clean Rm @0.00)", "A1_CleanRm"), ("Case A2 (Rm intact, noisy 1q @0.05)", "A2_NoisyRm")]:
        cs = casc_stats[ck]
        print(f"    {label_a}: Reinst={int(sum(cs['reinst'])):2d}/{len(cs['reinst'])} | Ry_PostQ={mean_se(cs['ry_q'])[0]:4.1f} | PreRm(0q)_Cov={100*mean_se(cs['pre_cov'])[0]:4.1f}% Acc={100*mean_se(cs['pre_ho'])[0]:5.1f}% | PremiseAssist(+72q@0.09,post-prop): Surv={int(sum(cs['post_surv'])):2d}/{len(cs['post_surv'])} HO={100*mean_se(cs['ho'])[0]:5.1f}%")
    cb = casc_stats["B_CoMove"]
    print(f"    Case B  (Rm&Ry co-mv, noisy @0.05) : ReAff ={int(sum(cb['reaff'])):2d}/{len(cb['reaff'])} | Ry_PostQ={mean_se(cb['ry_q'])[0]:4.1f} | Ry_HO={100*mean_se(cb['ho'])[0]:5.1f}%")


# =============================================================================
# 4. MODULE 3: STRUCTURAL REVERSE REVISION (NO raux!) & BEYOND 8-CELL DISCOVERY
# =============================================================================

def _run_3_unit_equivariance(seed_offset: int) -> None:
    rng = random.Random(make_seed(seed_offset, "M3_unit_equiv"))
    obs_n = RelationalSupportGraph(12)
    rp, rc = obs_n.register_relation(2, 1), obs_n.register_relation(2, 1)
    for u in range(10): obs_n.observe(rp, u, u % 2)
    assert obs_n.direct_map(rp, 10) is None and obs_n.eval_rule_bit({"parent_rids": (rp,), "cell_to_bit": {(0,): 0, (1,): 1}}, 10) is None

    n_u = 72
    pairs = [(a, b) for a in range(3) for b in range(3) for _ in range(8)]
    r2_tab = [1 if a == b else 0 for a, b in pairs]
    disc_o = [c * 8 + j for c in range(9) for j in range(3)]
    prio_o = {u: rng.random() for u in range(n_u)}
    coins_o = [rng.randrange(2) for _ in range(18)]

    obs_o = RelationalSupportGraph(n_u)
    ra_o, rb_o, ry_o = obs_o.register_relation(3, 1), obs_o.register_relation(3, 1), obs_o.register_relation(4, 1)
    for u, (a, b) in enumerate(pairs):
        obs_o.observe(ra_o, u, a); obs_o.observe(rb_o, u, b)
    for u in disc_o: obs_o.observe(ry_o, u, r2_tab[u])
    prop_o, ne_o = obs_o.discover_edge(ry_o, [ra_o, rb_o], list(range(n_u)), set(disc_o), max_arity=2)
    assert prop_o is not None and prop_o["template_key"] == (ra_o, rb_o)
    cres_o = obs_o.certify_edge(prop_o, list(range(n_u)), lambda u, w: r2_tab[u], random.Random(0), max_pairs=15, unit_priority=prio_o, coin_seq=coins_o)
    assert cres_o["certified"]
    eid_o = obs_o.install_edge(prop_o, cres_o, list(range(n_u)))

    n_rel = 8
    for _ in range(n_rel):
        u_perm = list(range(n_u)); rng.shuffle(u_perm)
        u_inv = [0] * n_u
        for uo, un in enumerate(u_perm): u_inv[un] = uo
        tau_a, tau_b, sig_y = [0, 1, 2], [0, 1, 2], [0, 1, 2, 3]
        rng.shuffle(tau_a); rng.shuffle(tau_b); rng.shuffle(sig_y)
        prio_p = {u_perm[u]: prio_o[u] for u in range(n_u)}

        obs_p = RelationalSupportGraph(n_u)
        ra_p, rb_p, ry_p = obs_p.register_relation(3, 1), obs_p.register_relation(3, 1), obs_p.register_relation(4, 1)
        for uo, (a, b) in enumerate(pairs):
            obs_p.observe(ra_p, u_perm[uo], tau_a[a]); obs_p.observe(rb_p, u_perm[uo], tau_b[b])
        disc_p = [u_perm[u] for u in disc_o]
        for uo in disc_o: obs_p.observe(ry_p, u_perm[uo], sig_y[r2_tab[uo]])
        prop_p, ne_p = obs_p.discover_edge(ry_p, [ra_p, rb_p], list(range(n_u)), set(disc_p), max_arity=2)
        assert prop_p is not None and ne_p == ne_o and prop_p["score"] == prop_o["score"]
        assert frozenset((frozenset(u_perm[u] for u in prop_o["b0"]), frozenset(u_perm[u] for u in prop_o["b1"]))) == frozenset((prop_p["b0"], prop_p["b1"]))
        flipped = frozenset(u_perm[u] for u in prop_o["b0"]) == prop_p["b1"]
        cres_p = obs_p.certify_edge(prop_p, list(range(n_u)), lambda un, w: sig_y[r2_tab[u_inv[un]]], random.Random(0), max_pairs=15, unit_priority=prio_p, coin_seq=[1 - c if flipped else c for c in coins_o])
        assert cres_p["certified"] == cres_o["certified"] and cres_p["n_pairs"] == cres_o["n_pairs"] and abs(cres_p["e_val"] - cres_o["e_val"]) < 1e-12
        eid_p = obs_p.install_edge(prop_p, cres_p, list(range(n_u)))
        for uo in range(n_u):
            assert sig_y[obs_o.edge_pred_tuple(obs_o.edges[eid_o], uo)[0]] == obs_p.edge_pred_tuple(obs_p.edges[eid_p], u_perm[uo])[0]

    obs_aut = RelationalSupportGraph(16)
    ra_a, ry_a = obs_aut.register_relation(3, 1), obs_aut.register_relation(2, 1)
    for u in range(16): obs_aut.observe(ra_a, u, 0 if u < 6 else (1 if u < 12 else 2))
    for u in range(4): obs_aut.observe(ry_a, u, 0)
    for u in range(6, 10): obs_aut.observe(ry_a, u, 1)
    for u in (12, 13): obs_aut.observe(ry_a, u, 0)
    for u in (14, 15): obs_aut.observe(ry_a, u, 1)
    p_aut, _ = obs_aut.discover_edge(ry_a, [ra_a], list(range(16)), {0, 1, 2, 3, 6, 7, 8, 9, 12, 13, 14, 15}, max_arity=1)
    assert p_aut is not None and (2,) not in p_aut["rule"]["cell_to_bit"]
    print(f"[3-Unit] Coupled (S_N x S_K x S_M) equivariance ({n_rel} relabelings on 9-cell 3x3), None-prop & d_c=0 abstain: PASS (0-delta, ne={ne_o})")


def _propose_and_certify_revision_fair(
    obs: RelationalSupportGraph,
    e1_init: int,
    init_p1: Dict[str, Any],
    ra_id: int,
    rb_id: int,
    r1_id: int,
    act_u: Sequence[int],
    disc_set: Set[int],
    r1_true: Sequence[int],
    eta1: float,
    rem_pairs: int,
    rng_p: random.Random,
    n_u: int,
) -> Tuple[bool, int]:
    """
    Shared fair revision proposal + fresh disagreement-contrast certification used IDENTICALLY
    by SourceOnly-Uniform, SourceOnly-XStrat, AND StructRev-CollProp:
      - Generates candidates from global (Ra, Rb) discovery and block-conditioned Rb refinements,
        then RESCORES every candidate on the EXACT SAME FULL `disc_set` against the EXACT SAME
        global null baseline `ll_unsplit_all` (with explicit family + partition-class penalties!).
      - Certifies the largest fresh (old->new) disagreement transition against matched same-old controls.
    """
    old_e = obs.edges[e1_init]
    old_part = frozenset((init_p1["b0"] & set(act_u), init_p1["b1"] & set(act_u)))
    track = obs.relations[r1_id]
    tot_obs = sum(track.n_obs[u][0] for u in disc_set)
    if tot_obs == 0 or rem_pairs <= 0:
        return (False, 0)
    ll_unsplit_all = max(track.pooled_ll_stat([list(disc_set)], 0), tot_obs * track._lunif)
    log_fam = math.log(3.0)

    def common_score(prop: Dict[str, Any], log_class_pen: float) -> Optional[float]:
        b0_d = [u for u in disc_set if u in prop["b0"]]
        b1_d = [u for u in disc_set if u in prop["b1"]]
        if not b0_d or not b1_d:
            return None
        mapped = sum(track.n_obs[u][0] for u in (b0_d + b1_d))
        ll_sp = track.pooled_ll_stat([b0_d, b1_d], dropped_obs=tot_obs - mapped)
        sc = (ll_sp - ll_unsplit_all) - log_fam - log_class_pen
        return sc if sc > 0.0 else None

    prop_cands: List[Tuple[float, Dict[str, Any]]] = []
    p_glob, _ = obs.discover_edge(r1_id, [ra_id, rb_id], act_u, disc_set, max_arity=2, rng_tie=rng_p)
    if p_glob is not None and frozenset((p_glob["b0"] & set(act_u), p_glob["b1"] & set(act_u))) != old_part:
        n_c_g = max(2, len(p_glob["rule"]["cell_to_bit"]))
        sc_g = common_score(p_glob, math.log(3.0) + math.log((1 << (n_c_g - 1)) - 1))
        if sc_g is not None:
            prop_cands.append((sc_g, p_glob))

    for blk_bit in (0, 1):
        blk_u = [u for u in act_u if obs.edge_pred_tuple(old_e, u)[0] == blk_bit]
        blk_disc = disc_set & set(blk_u)
        if len(blk_disc) < 2:
            continue
        p_ref, _ = obs.discover_edge(r1_id, [rb_id], blk_u, blk_disc, max_arity=1, rng_tie=rng_p)
        if p_ref is not None:
            # Lift block refinement into full (Ra, Rb) -> bit using old_e's explicit symbol mapping
            c2b: Dict[Tuple[int, int], int] = {}
            for a_val, old_b in init_p1["rule"]["cell_to_bit"].items():
                old_sym = old_e["preds"][0][old_b]
                for b_val in range(obs.relations[rb_id].K):
                    if old_sym == blk_bit:
                        sb = p_ref["rule"]["cell_to_bit"].get((b_val,))
                        if sb is not None and p_ref["preds"][0][sb] >= 0:
                            c2b[(a_val[0], b_val)] = p_ref["preds"][0][sb]
                    else:
                        c2b[(a_val[0], b_val)] = old_sym
            b0_l = frozenset(u for u in act_u if c2b.get((obs.direct_map(ra_id, u), obs.direct_map(rb_id, u))) == 0)
            b1_l = frozenset(u for u in act_u if c2b.get((obs.direct_map(ra_id, u), obs.direct_map(rb_id, u))) == 1)
            if b0_l and b1_l and frozenset((b0_l, b1_l)) != old_part:
                lifted = {"child_rid": r1_id, "b0": b0_l, "b1": b1_l, "preds": [(0, 1)], "rule": {"parent_rids": (ra_id, rb_id), "cell_to_bit": c2b}}
                sc_r = common_score(lifted, math.log((1 << (obs.relations[rb_id].K - 1)) - 1))
                if sc_r is not None:
                    prop_cands.append((sc_r, lifted))

    if not prop_cands:
        return (False, 0)
    prop_cands.sort(key=lambda x: x[0], reverse=True)
    prop_new = prop_cands[0][1]
    return _certify_and_activate_scoped_revision(
        obs, e1_init, init_p1, prop_new, ra_id, rb_id, r1_id, act_u,
        lambda u, w: depolarize_sample(rng_p, r1_true[u], 2, eta1),
        rem_pairs, rng_p, n_u,
    )


def _certify_and_activate_scoped_revision(
    obs: RelationalSupportGraph,
    e1_init: int,
    init_p1: Dict[str, Any],
    prop_new: Dict[str, Any],
    ra_id: int,
    rb_id: int,
    r1_id: int,
    act_u: Sequence[int],
    query_r1_fn: Callable[[int, int], int],
    rem_pairs: int,
    rng_p: random.Random,
    n_u: int,
) -> Tuple[bool, int]:
    """
    Scope-matched multi-transition certification & activation:
      - Certifies EACH proposed `(ov -> nv)` transition separately on fresh matched controls
        (consuming its own polynomial alpha slot and requiring both `certified` and `flip_ok`).
      - Activates ONLY the transitions that actually certified; any uncertified or failed
        transition retains `old_e`'s original prediction!
    """
    old_e = obs.edges[e1_init]
    track = obs.relations[r1_id]
    new_edge_tmp = {"child_rid": r1_id, "rule": prop_new["rule"], "preds": prop_new["preds"]}

    rev0 = obs.revealed[r1_id] | {u for u in range(obs.n_units) if any(track.has_obs[u])}
    by_tr: Dict[Tuple[int, int], List[int]] = defaultdict(list)
    by_ct: Dict[int, List[int]] = defaultdict(list)
    for u in act_u:
        if u in rev0:
            continue
        ov, nv = obs.edge_pred_tuple(old_e, u)[0], obs.edge_pred_tuple(new_edge_tmp, u)[0]
        if ov is None or nv is None:
            continue
        if ov != nv:
            by_tr[(ov, nv)].append(u)
        else:
            by_ct[ov].append(u)
    if not by_tr:
        return (False, 0)

    # Order transitions deterministically by largest available matched pair count, then (ov, nv)
    ordered_tr = sorted(
        by_tr.items(),
        key=lambda kv: (-min(len(kv[1]), len(by_ct.get(kv[0][0], []))), kv[0]),
    )

    certified_tr: Set[Tuple[int, int]] = set()
    total_q, rem_left = 0, rem_pairs
    last_cert: Optional[Dict[str, Any]] = None
    for (ov, nv), dus_all in ordered_tr:
        if rem_left <= 0:
            break
        rev_now = obs.revealed[r1_id] | {u for u in range(obs.n_units) if any(track.has_obs[u])}
        dus = [u for u in dus_all if u not in rev_now]
        cus = [u for u in by_ct.get(ov, []) if u not in rev_now]
        if not dus or not cus:
            continue
        prop_rev = {"child_rid": r1_id, "b0": frozenset(cus), "b1": frozenset(dus), "preds": [(ov, nv)], "rule": prop_new["rule"]}
        cc = obs.certify_edge(prop_rev, list(set(cus) | set(dus)), query_r1_fn, rng_p, max_pairs=min(18, rem_left))
        total_q += cc["queries_used"]
        rem_left -= cc["n_pairs"]
        p_flip = [q1 for (_, q1, _, _) in cc["pair_records"]]
        flip_ok = len(p_flip) > 0 and track.fixed_pred_ll_stat([(u, nv) for u in p_flip], 0) > len(p_flip) * track._lunif
        if cc["certified"] and flip_ok:
            certified_tr.add((ov, nv))
            last_cert = cc

    if not certified_tr or last_cert is None:
        return (False, total_q)

    # Build scope-matched rule over (ra_id, rb_id): ONLY certified transitions change from old_e!
    new_prids = prop_new["rule"]["parent_rids"]
    new_c2b = prop_new["rule"]["cell_to_bit"]
    scoped_c2b: Dict[Tuple[int, int], int] = {}
    for a_val in range(obs.relations[ra_id].K):
        ob = init_p1["rule"]["cell_to_bit"].get((a_val,))
        old_sym = old_e["preds"][0][ob] if (ob is not None and old_e["preds"][0][ob] >= 0) else None
        for b_val in range(obs.relations[rb_id].K):
            if old_sym is None:
                continue
            key_map = {ra_id: a_val, rb_id: b_val}
            nkey = tuple(key_map[pid] for pid in new_prids)
            nb = new_c2b.get(nkey)
            new_sym = prop_new["preds"][0][nb] if (nb is not None and prop_new["preds"][0][nb] >= 0) else None
            if new_sym is not None and (old_sym, new_sym) in certified_tr:
                scoped_c2b[(a_val, b_val)] = new_sym
            else:
                scoped_c2b[(a_val, b_val)] = old_sym

    fb_c2b = {
        k: old_e["preds"][0][b]
        for k, b in init_p1["rule"]["cell_to_bit"].items()
        if old_e["preds"][0][b] >= 0
    }
    scoped_rule: Dict[str, Any] = {
        "parent_rids": (ra_id, rb_id),
        "cell_to_bit": scoped_c2b,
        "fallback_rule": {"parent_rids": init_p1["rule"]["parent_rids"], "cell_to_bit": fb_c2b},
    }
    b0_s = frozenset(u for u in range(n_u) if obs.eval_rule_bit(scoped_rule, u) == 0)
    b1_s = frozenset(u for u in range(n_u) if obs.eval_rule_bit(scoped_rule, u) == 1)
    scoped_prop = {"child_rid": r1_id, "b0": b0_s, "b1": b1_s, "preds": [(0, 1)], "rule": scoped_rule}
    obs.edges[e1_init]["status"] = "RETRACTED"
    obs.install_edge(scoped_prop, last_cert, list(range(n_u)))
    return (True, total_q)


def _run_3_unit_mixed_transition() -> None:
    """Sol Round-3/4 regressions: (1) 0->1 true activates & 1->0 false stays blocked; (2) tied Rb preserves old Ra prediction!"""
    n_u = 181  # u=0..179 known (a,b); u=180 fresh unit with Ra=2, tied ternary Rb (0,1,2 -> None), no direct R1!
    ab = [(a, b) for a in range(3) for b in range(3) for _ in range(20)]
    r1_world = [1 if (a == 2 or (a == 0 and b == 2)) else 0 for a, b in ab] + [1]
    obs = RelationalSupportGraph(n_u, alpha_lifetime=0.05, spending="polynomial")
    ra, rb, r1 = obs.register_relation(3, 1), obs.register_relation(3, 1), obs.register_relation(2, 1)
    for u, (a, b) in enumerate(ab):
        obs.observe(ra, u, a, record_revealed=False)
        obs.observe(rb, u, b, record_revealed=False)
    # Unit 180: known Ra=2, tied ternary Rb (one read of each symbol 0, 1, 2 -> direct_map is None!), no R1 obs!
    obs.observe(ra, 180, 2, record_revealed=False)
    for sym in (0, 1, 2):
        obs.observe(rb, 180, sym, record_revealed=False)
    assert obs.direct_map(ra, 180) == 2 and obs.direct_map(rb, 180) is None
    obs.proposal_count = 1
    init_p1 = {
        "child_rid": r1,
        "b0": frozenset(u for u, (a, _) in enumerate(ab) if a in (0, 1)),
        "b1": frozenset([u for u, (a, _) in enumerate(ab) if a == 2] + [180]),
        "preds": [(0, 1)],
        "rule": {"parent_rids": (ra,), "cell_to_bit": {(0,): 0, (1,): 0, (2,): 1}},
    }
    e1 = obs.install_edge(init_p1, {"certified": True, "j_slot": 1}, list(range(n_u)))
    assert obs.effective_value(r1, 180) == 1
    bad_c2b = {(a, b): (0 if (a == 2 and b == 2) else (1 if (a == 2 or (a == 0 and b == 2)) else 0)) for a in range(3) for b in range(3)}
    prop_mix = {"child_rid": r1, "b0": frozenset(), "b1": frozenset(), "preds": [(0, 1)], "rule": {"parent_rids": (ra, rb), "cell_to_bit": bad_c2b}}
    ok, _ = _certify_and_activate_scoped_revision(
        obs, e1, init_p1, prop_mix, ra, rb, r1, list(range(180)),
        lambda u, w: r1_world[u], 30, random.Random(0), n_u,
    )
    assert ok
    act_edges = [e for e in obs.edges.values() if e["status"] == "ACTIVE" and e["child_rid"] == r1]
    assert len(act_edges) == 1
    c2b_inst = act_edges[0]["rule"]["cell_to_bit"]
    assert c2b_inst[(0, 2)] == 1 and c2b_inst[(2, 2)] == 1  # 0->1 activated, uncertified 1->0 blocked!
    assert obs.effective_value(r1, 180) == 1  # Fresh unit with Ra=2 & tied Rb preserves old prediction 1 via fallback!
    print("[3-Unit-Scope] Mixed-transition partial rev (0->1 ok, 1->0 blocked) & tied-Rb fallback preservation: PASS")


def run_module_3(seed_offset: int) -> None:
    print("\n" + "=" * 78)
    print("MODULE 3: STRUCTURAL REVERSE REVISION (NO raux!) & BEYOND 8-CELL DISCOVERY")
    print("=" * 78)
    _run_3_unit_equivariance(seed_offset)
    _run_3_unit_mixed_transition()

    # [3A] Structural Reverse Revision of Pre-Installed Rule L1(Ra,Rb) -> R1 -> R2 (NO raux!)
    print("\n[3A] Structural Reverse Revision of Pre-Installed Precursor Rule L1 (NO raux, 30 seeds, off-grid eta1=0.09, eta2=0.05)")
    n_seeds_3a, eta1, eta2 = 30, 0.09, 0.05
    pols_3a = ["NoRevision", "UnitOnlyRev-S51", "SourceOnly-Uniform", "SourceOnly-XStrat", "StructRev-CollProp"]
    regimes_3a = [
        ("SparseExc_PassiveR2", "sparse_1of9", "passive_r2", 50),
        ("DenseExc_EqualTotal", "dense_3of9", "equal_total", 72),
        ("Idiosyncratic_NonX",  "idiosync",   "passive_r2", 50),
    ]

    for reg_name, exc_type, cost_mode, b_budget in regimes_3a:
        st3a: Dict[str, Dict[str, List[float]]] = {p: defaultdict(list) for p in pols_3a}
        n_eff_3a = 0
        for s in range(n_seeds_3a):
            rng_w = random.Random(make_seed(seed_offset, "3A_world", reg_name, s))
            n_u = 234
            ab = [(a, b) for a in range(3) for b in range(3) for _ in range(26)]
            rng_w.shuffle(ab)
            by_cell: Dict[Tuple[int, int], List[int]] = defaultdict(list)
            for u, pair in enumerate(ab): by_cell[pair].append(u)
            ho_u, act_u = [], []
            for pair in sorted(by_cell):
                us = by_cell[pair]; rng_w.shuffle(us)
                ho_u.extend(us[:4]); act_u.extend(us[4:])
            rng_w.shuffle(ho_u); rng_w.shuffle(act_u)

            r1_init_rule = [1 if a == 2 else 0 for a, b in ab]
            if exc_type == "sparse_1of9":
                r1_true = [0 if (a == 2 and b == 2) else (1 if a == 2 else 0) for a, b in ab]
            elif exc_type == "dense_3of9":
                r1_true = [int(a == 2) ^ int(b == 2) for a, b in ab]
            else:
                r1_true = list(r1_init_rule)
                fl = list(range(n_u)); rng_w.shuffle(fl)
                for u in fl[:26]: r1_true[u] = 1 - r1_true[u]

            lifts = _make_injective_lifts(rng_w, 2, 4, 1)
            r2_true = [lifts[0][r1_true[u]] for u in range(n_u)]
            rng_feat = random.Random(make_seed(seed_offset, "3A_feat", reg_name, s))
            ra_draws = [[depolarize_sample(rng_feat, ab[u][0], 3, eta1) for _ in range(3)] for u in range(n_u)]
            rb_draws = [[depolarize_sample(rng_feat, ab[u][1], 3, eta1) for _ in range(3)] for u in range(n_u)]
            rng_pass = random.Random(make_seed(seed_offset, "3A_pass_r2", reg_name, s))
            pass_r2 = {u: depolarize_sample(rng_pass, r2_true[u], 4, eta2) for u in act_u}

            base_obs3 = RelationalSupportGraph(n_u, alpha_lifetime=0.05, spending="polynomial")
            ra_id, rb_id = base_obs3.register_relation(3, 1), base_obs3.register_relation(3, 1)
            r1_id, r2_id = base_obs3.register_relation(2, 1), base_obs3.register_relation(4, 1)
            for u in range(n_u):
                for v in ra_draws[u]: base_obs3.observe(ra_id, u, v, record_revealed=False)
                for v in rb_draws[u]: base_obs3.observe(rb_id, u, v, record_revealed=False)
            base_obs3.proposal_count = 1
            init_p1 = {
                "child_rid": r1_id,
                "b0": frozenset(u for u in range(n_u) if base_obs3.direct_map(ra_id, u) in (0, 1)),
                "b1": frozenset(u for u in range(n_u) if base_obs3.direct_map(ra_id, u) == 2),
                "preds": [(0, 1)],
                "rule": {"parent_rids": (ra_id,), "cell_to_bit": {(0,): 0, (1,): 0, (2,): 1}},
            }
            e1_init = base_obs3.install_edge(init_p1, {"certified": True, "j_slot": 1}, list(range(n_u)))
            anc0 = [u for u in act_u if base_obs3.effective_value(r1_id, u) == 0][:9]
            anc1 = [u for u in act_u if base_obs3.effective_value(r1_id, u) == 1][:9]
            if not anc0 or not anc1:
                continue
            n_eff_3a += 1
            anc_set = set(anc0) | set(anc1)
            non_anc_act = [u for u in act_u if u not in anc_set]
            for u in anc0 + anc1: base_obs3.observe(r2_id, u, pass_r2[u], ctx=0)
            l2_map = {
                0: Counter(pass_r2[u] for u in anc0).most_common(1)[0][0],
                1: Counter(pass_r2[u] for u in anc1).most_common(1)[0][0],
            }

            for pol in pols_3a:
                rng_p = random.Random(make_seed(seed_offset, "3A_pol", reg_name, s, pol))
                obs = base_obs3.clone()
                q_r1 = q_r2_extra = rule_rev_ok = 0
                unit_overrides: Dict[int, int] = {}

                if pol == "NoRevision":
                    pass
                elif pol == "UnitOnlyRev-S51":
                    if cost_mode == "passive_r2":
                        r2_seen, q_r2_extra = act_u, 0
                    else:
                        extra_r2 = non_anc_act[: b_budget // 2]
                        r2_seen, q_r2_extra = anc0 + anc1 + extra_r2, len(extra_r2)
                    r1_cap = b_budget - q_r2_extra
                    coll = [u for u in r2_seen if obs.effective_value(r1_id, u) is not None and pass_r2[u] != l2_map[obs.effective_value(r1_id, u)]]
                    rng_p.shuffle(coll)
                    for u in coll[:r1_cap]:
                        unit_overrides[u] = depolarize_sample(rng_p, r1_true[u], 2, eta1); q_r1 += 1
                elif pol in ("SourceOnly-Uniform", "SourceOnly-XStrat"):
                    pool_act = list(act_u); rng_p.shuffle(pool_act)
                    n_disc_s = 18 if cost_mode == "passive_r2" else 36
                    if pol == "SourceOnly-Uniform":
                        disc_s = pool_act[:n_disc_s]
                    else:
                        by_x: Dict[Tuple[int, int], List[int]] = defaultdict(list)
                        for u in pool_act:
                            ka, kb = obs.direct_map(ra_id, u), obs.direct_map(rb_id, u)
                            if ka is not None and kb is not None: by_x[(ka, kb)].append(u)
                        xkeys = list(by_x); rng_p.shuffle(xkeys)
                        disc_s, ptr = [], 0
                        while len(disc_s) < n_disc_s and any(by_x.values()):
                            kx = xkeys[ptr % len(xkeys)]
                            if by_x[kx]: disc_s.append(by_x[kx].pop())
                            ptr += 1
                    for u in disc_s:
                        obs.observe(r1_id, u, depolarize_sample(rng_p, r1_true[u], 2, eta1)); q_r1 += 1
                    ok_rev, q_c = _propose_and_certify_revision_fair(obs, e1_init, init_p1, ra_id, rb_id, r1_id, act_u, set(disc_s), r1_true, eta1, (b_budget - q_r1) // 2, rng_p, n_u)
                    q_r1 += q_c; rule_rev_ok = int(ok_rev)
                else:
                    if cost_mode == "passive_r2":
                        r2_seen, q_r2_extra = act_u, 0
                    else:
                        extra_r2 = non_anc_act[: b_budget // 2]
                        r2_seen, q_r2_extra = anc0 + anc1 + extra_r2, len(extra_r2)
                    src_bud = b_budget - q_r2_extra
                    cell_coll, cell_tot = Counter(), Counter()
                    by_x: Dict[Tuple[int, int], List[int]] = defaultdict(list)
                    for u in act_u:
                        ka, kb = obs.direct_map(ra_id, u), obs.direct_map(rb_id, u)
                        if ka is not None and kb is not None: by_x[(ka, kb)].append(u)
                    for u in r2_seen:
                        ka, kb, p1_u = obs.direct_map(ra_id, u), obs.direct_map(rb_id, u), obs.effective_value(r1_id, u)
                        if ka is not None and kb is not None and p1_u is not None:
                            cell_tot[(ka, kb)] += 1
                            if pass_r2[u] != l2_map[p1_u]: cell_coll[(ka, kb)] += 1
                    ranked = sorted(by_x, key=lambda k: (-(cell_coll[k] / max(1, cell_tot[k])), rng_p.random()))
                    n_disc_c = 18 if cost_mode == "passive_r2" else 14
                    hot_cells = [k for k in ranked if cell_tot[k] >= 2 and (cell_coll[k] / cell_tot[k]) >= 0.35]
                    disc_c: List[int] = []
                    for v_list in by_x.values(): rng_p.shuffle(v_list)
                    if hot_cells:
                        hot_blks = {init_p1["rule"]["cell_to_bit"].get((k[0],)) for k in hot_cells}
                        ctrl_cells = [k for k in ranked if k not in hot_cells and init_p1["rule"]["cell_to_bit"].get((k[0],)) in hot_blks]
                        n_hot = min(6 * len(hot_cells), n_disc_c // 2) if ctrl_cells else n_disc_c
                        ptr_h = 0
                        while len(disc_c) < n_hot and any(by_x[k] for k in hot_cells):
                            k = hot_cells[ptr_h % len(hot_cells)]
                            if by_x[k]: disc_c.append(by_x[k].pop())
                            ptr_h += 1
                        ptr_c = 0
                        while len(disc_c) < n_disc_c and ctrl_cells and any(by_x[k] for k in ctrl_cells):
                            k = ctrl_cells[ptr_c % len(ctrl_cells)]
                            if by_x[k]: disc_c.append(by_x[k].pop())
                            ptr_c += 1
                    else:
                        ptr_x = 0
                        while len(disc_c) < n_disc_c and any(by_x.values()):
                            k = ranked[ptr_x % len(ranked)]
                            if by_x[k]: disc_c.append(by_x[k].pop())
                            ptr_x += 1
                    for u in disc_c:
                        obs.observe(r1_id, u, depolarize_sample(rng_p, r1_true[u], 2, eta1)); q_r1 += 1
                    ok_rev, q_c = _propose_and_certify_revision_fair(obs, e1_init, init_p1, ra_id, rb_id, r1_id, act_u, set(disc_c), r1_true, eta1, (src_bud - q_r1) // 2, rng_p, n_u)
                    q_r1 += q_c; rule_rev_ok = int(ok_rev)

                r1_ho, r2_ho = 0.0, 0.0
                for u in ho_u:
                    p1_u = unit_overrides.get(u, obs.effective_value(r1_id, u, 0))
                    if p1_u is None:
                        r1_ho += 0.5; r2_ho += 0.25
                    else:
                        r1_ho += float(p1_u == r1_true[u])
                        r2_ho += float(l2_map[p1_u] == r2_true[u])
                st3a[pol]["r1_ho"].append(r1_ho / len(ho_u))
                st3a[pol]["r2_ho"].append(r2_ho / len(ho_u))
                st3a[pol]["rev"].append(float(rule_rev_ok))
                st3a[pol]["q_r1"].append(float(q_r1))
                st3a[pol]["q_tot"].append(float(q_r1 + q_r2_extra))

        print(f"  Regime {reg_name} (cost={cost_mode}, budget={b_budget}, shared_anc=18, n={n_eff_3a}):")
        for pol in pols_3a:
            m = st3a[pol]
            r1m, r1s = mean_se(m["r1_ho"]); r2m, r2s = mean_se(m["r2_ho"])
            print(f"    {pol:<20}: RuleRev={int(sum(m['rev'])):2d}/{n_eff_3a} | R1_HO={100*r1m:5.1f}±{100*r1s:4.1f}% | R2_HO={100*r2m:5.1f}±{100*r2s:4.1f}% | Q(R1/Tot)={mean_se(m['q_r1'])[0]:4.1f}/{mean_se(m['q_tot'])[0]:4.1f}")
        d_u, se_u = paired_diff_se(st3a["StructRev-CollProp"]["r2_ho"], st3a["UnitOnlyRev-S51"]["r2_ho"])
        d_x, se_x = paired_diff_se(st3a["StructRev-CollProp"]["r2_ho"], st3a["SourceOnly-XStrat"]["r2_ho"])
        print(f"    Paired R2_HO diffs (seed SE): StructRev - UnitOnly = {100*d_u:+.2f}±{100*se_u:.2f}%p | StructRev - SourceXStrat = {100*d_x:+.2f}±{100*se_x:.2f}%p")

    # [3B/3C] Unified Blame Attribution: Upstream Preservation (3B) vs Real Source-Vanished Abstention (3C)
    print("\n[3B/3C] Unified Blame Attribution: H_new_rift (3B) vs Source-Vanished Oracle=None (3C) (30 seeds each)")
    for sub in ("3B_H_new_RiftOnRc", "3C_H_vanished_NoSource"):
        false_up = src_abstain = r2_cert = n_eff_3bc = 0
        ho_r1_l, ho_r2_l = [], []
        for s in range(n_seeds_3a):
            rng_w = random.Random(make_seed(seed_offset, "3BC", sub, s))
            n_u = 128
            triples = [(a, b, c) for a in (0, 1) for b in (0, 1) for c in (0, 1) for _ in range(16)]
            rng_w.shuffle(triples)
            by_o: Dict[Tuple[int, int, int], List[int]] = defaultdict(list)
            for u, t3 in enumerate(triples): by_o[t3].append(u)
            ho_u, act_u = [], []
            for t3 in sorted(by_o):
                us = by_o[t3]; rng_w.shuffle(us)
                ho_u.extend(us[:4]); act_u.extend(us[4:])
            rng_w.shuffle(ho_u); rng_w.shuffle(act_u)

            r1_true = [a for a, b, c in triples]
            lifts = _make_injective_lifts(rng_w, 3, 4, 1)
            r2_true = [lifts[0][0] if a == 0 else (lifts[0][1] if c == 0 else lifts[0][2]) for a, b, c in triples]

            obs = RelationalSupportGraph(n_u, alpha_lifetime=0.05, spending="polynomial")
            ra_id, rb_id, rc_id = obs.register_relation(2, 1), obs.register_relation(2, 1), obs.register_relation(2, 1)
            r1_id, r2_id = obs.register_relation(2, 1), obs.register_relation(4, 1)
            for u, (a, b, c) in enumerate(triples):
                for _ in range(3):
                    obs.observe(ra_id, u, depolarize_sample(rng_w, a, 2, eta1), record_revealed=False)
                    obs.observe(rb_id, u, depolarize_sample(rng_w, b, 2, eta1), record_revealed=False)
                    obs.observe(rc_id, u, depolarize_sample(rng_w, c, 2, eta1), record_revealed=False)
            obs.proposal_count = 1
            p1_init = {"child_rid": r1_id, "b0": frozenset(u for u in range(n_u) if obs.direct_map(ra_id, u) == 0), "b1": frozenset(u for u in range(n_u) if obs.direct_map(ra_id, u) == 1), "preds": [(0, 1)], "rule": {"parent_rids": (ra_id,), "cell_to_bit": {(0,): 0, (1,): 1}}}
            e1_id = obs.install_edge(p1_init, {"certified": True, "j_slot": 1}, list(range(n_u)))

            c1_act = [u for u in act_u if obs.effective_value(r1_id, u) == 1]
            c0_act = [u for u in act_u if obs.effective_value(r1_id, u) == 0]
            if len(c1_act) < 16 or not c0_act:
                continue
            n_eff_3bc += 1
            disc_c1 = c1_act[:16]
            for u in disc_c1 + c0_act[:6]: obs.observe(r2_id, u, depolarize_sample(rng_w, r2_true[u], 4, eta2))

            prop_r2, _ = obs.discover_edge(r2_id, [rb_id, rc_id], c1_act, set(disc_c1), max_arity=1, rng_tie=rng_w)
            query_r1_fn: Callable[[int], Optional[int]] = (
                (lambda u: depolarize_sample(rng_w, r1_true[u], 2, eta1))
                if sub == "3B_H_new_RiftOnRc"
                else (lambda u: None)
            )
            if prop_r2 is not None:
                b0_chk = sorted(prop_r2["b0"] & set(c1_act))[:12]
                b1_chk = sorted(prop_r2["b1"] & set(c1_act))[:12]
                queried_any = False
                for side_us in (b0_chk, b1_chk):
                    got_u = []
                    for u in side_us:
                        v1 = query_r1_fn(u)
                        if v1 is not None:
                            obs.observe(r1_id, u, v1); got_u.append(u); queried_any = True
                    if got_u:
                        pairs_e1 = [(u, obs.edge_pred_tuple(obs.edges[e1_id], u)[0]) for u in got_u if obs.edge_pred_tuple(obs.edges[e1_id], u)[0] is not None]
                        if pairs_e1 and obs.relations[r1_id].fixed_pred_ll_stat(pairs_e1, 0) < len(pairs_e1) * obs.relations[r1_id]._lunif:
                            obs.edges[e1_id]["status"] = "RETRACTED"
                if not queried_any:
                    src_abstain += 1
                elif obs.edges[e1_id]["status"] == "RETRACTED":
                    false_up += 1

            e2_id = None
            if prop_r2 is not None:
                c_r2 = obs.certify_edge(prop_r2, c1_act, lambda u, w: depolarize_sample(rng_w, r2_true[u], 4, eta2), rng_w, max_pairs=16)
                if c_r2["certified"]:
                    e2_id = obs.install_edge(prop_r2, c_r2, list(range(n_u)))
                    r2_cert += 1

            c0_vals = [obs.direct_map(r2_id, u) for u in c0_act[:6] if obs.direct_map(r2_id, u) is not None]
            c0_pred = Counter(c0_vals).most_common(1)[0][0] if c0_vals else None
            # Strict certification-domain guard: apply e2_id ONLY when effective R1 == 1 (never on R1 is None!)
            r1_sc, r2_sc = 0.0, 0.0
            for u in ho_u:
                r1_v = obs.effective_value(r1_id, u)
                r1_sc += 0.5 if r1_v is None else float(r1_v == r1_true[u])
                if r1_v == 0:
                    p2 = c0_pred
                elif r1_v == 1:
                    p2 = obs.edge_pred_tuple(obs.edges[e2_id], u)[0] if e2_id is not None else None
                else:
                    p2 = None
                r2_sc += 0.25 if p2 is None else float(p2 == r2_true[u])
            ho_r1_l.append(r1_sc / len(ho_u))
            ho_r2_l.append(r2_sc / len(ho_u))
        print(f"  {sub:<24}: SourceAbstain={src_abstain:2d}/{n_eff_3bc} | FalseUpstreamRewrite={false_up:2d}/{n_eff_3bc} | R2_SplitCert={r2_cert:2d}/{n_eff_3bc} | HO_R1={100*mean_se(ho_r1_l)[0]:5.1f}% | HO_R2={100*mean_se(ho_r2_l)[0]:5.1f}%")

    # [3D] Beyond 8-Cell Cliff (3x3=9 cells & 4x4=16 cells Equality) + Coupled SimpleWorld Control
    print("\n[3D] Beyond 8-Cell Cliff (Fixed-Label O(c*W) Cell-Assign + Pooled Rerank) & Coupled SimpleWorld Control (30 seeds)")
    for name_eq, K_val, n_per_cell, disc_per_cell, eta_eq in [
        ("3x3_Eq_9cells_Clean",  3, 12, 3, 0.0),
        ("3x3_Eq_9cells_Noisy",  3, 12, 3, 0.05),
        ("4x4_Eq_16cells_Clean", 4, 10, 3, 0.0),
        ("4x4_Eq_16cells_Noisy", 4, 10, 3, 0.05),
    ]:
        certs_eq, ho_eq, cands_eq = 0, [], []
        for s in range(30):
            rng_e = random.Random(make_seed(seed_offset, "3D_eq", name_eq, s))
            n_u = (K_val * K_val) * n_per_cell
            pairs_e = [(a, b) for a in range(K_val) for b in range(K_val) for _ in range(n_per_cell)]
            rng_e.shuffle(pairs_e)
            by_p: Dict[Tuple[int, int], List[int]] = defaultdict(list)
            for u, p in enumerate(pairs_e): by_p[p].append(u)
            disc_e, cert_e, ho_e = [], [], []
            for p in sorted(by_p):
                us = by_p[p]; rng_e.shuffle(us)
                disc_e.extend(us[:disc_per_cell]); ho_e.extend(us[disc_per_cell : disc_per_cell + 2]); cert_e.extend(us[disc_per_cell + 2 :])
            lifts = _make_injective_lifts(rng_e, 2, 4, 1)
            r2_e = [lifts[0][1 if a == b else 0] for a, b in pairs_e]

            obs = RelationalSupportGraph(n_u, alpha_lifetime=0.05, spending="polynomial")
            ra, rb, ry = obs.register_relation(K_val, 1), obs.register_relation(K_val, 1), obs.register_relation(4, 1)
            for u, (a, b) in enumerate(pairs_e):
                obs.observe(ra, u, a, record_revealed=False); obs.observe(rb, u, b, record_revealed=False)
            for u in disc_e: obs.observe(ry, u, depolarize_sample(rng_e, r2_e[u], 4, eta_eq))
            prop, n_ev = obs.discover_edge(ry, [ra, rb], disc_e + cert_e, set(disc_e), max_arity=2, rng_tie=rng_e)
            cands_eq.append(float(n_ev))
            maj_z = Counter(obs.direct_map(ry, u) for u in disc_e).most_common(1)[0][0]
            if prop is not None:
                cr = obs.certify_edge(prop, disc_e + cert_e, lambda u, w: depolarize_sample(rng_e, r2_e[u], 4, eta_eq), rng_e, max_pairs=16)
                if cr["certified"]:
                    certs_eq += 1
                    eid = obs.install_edge(prop, cr, list(range(n_u)))
                    ho_eq.append(sum(1 for u in ho_e if obs.edge_pred_tuple(obs.edges[eid], u)[0] == r2_e[u]) / len(ho_e))
                    continue
            ho_eq.append(sum(1 for u in ho_e if maj_z == r2_e[u]) / len(ho_e))
        hm, hs = mean_se(ho_eq)
        print(f"  {name_eq:<22}: Cert={certs_eq:2d}/30 | HO_FallMaj={100*hm:5.1f}±{100*hs:4.1f}% | AvgCandsEval={mean_se(cands_eq)[0]:4.1f} (vs 2^(c-1)-1={(1<<(K_val*K_val-1))-1})")

    # Coupled noise draws between Direct-RawLookup and SupportGraph on SimpleWorld!
    raw_a, lq_a, raw_m, lq_m = [], [], [], []
    for s in range(30):
        rng_s = random.Random(make_seed(seed_offset, "3D_simple", s))
        r1_t = [rng_s.randrange(3) for _ in range(12)]
        r2_t = [[rng_s.randrange(4) for _ in range(2)] for _ in range(12)]
        r2_stream = [(step % 12, (step // 12) % 2, depolarize_sample(rng_s, r2_t[step % 12][(step // 12) % 2], 4, 0.02)) for step in range(48)]
        raw_tab = [[[0] * 4 for _ in range(2)] for _ in range(12)]
        for u, w, z in r2_stream: raw_tab[u][w][z] += 1
        raw_a.append(sum((1.0 / len([z for z, v in enumerate(raw_tab[u][w]) if v == max(raw_tab[u][w])])) if r2_t[u][w] in [z for z, v in enumerate(raw_tab[u][w]) if v == max(raw_tab[u][w])] else 0.0 for u in range(12) for w in range(2)) / 24.0)
        raw_m.append(float(approx_memory_bytes(raw_tab)))

        obs_s = RelationalSupportGraph(12)
        r1s, r2s = obs_s.register_relation(3, 1), obs_s.register_relation(4, 2)
        for u in range(12):
            for _ in range(2): obs_s.observe(r1s, u, depolarize_sample(rng_s, r1_t[u], 3, 0.12))
        for u, w, z in r2_stream: obs_s.observe(r2s, u, z, ctx=w)
        # Expected tie score identical to Direct-RawLookup!
        lq_acc = 0.0
        for u in range(12):
            for w in range(2):
                post = obs_s.direct_posterior(r2s, u, w)
                mx = max(post)
                best_z = [z for z, pv in enumerate(post) if mx - pv <= 1e-11]
                lq_acc += (1.0 / len(best_z)) if r2_t[u][w] in best_z else 0.0
        lq_a.append(lq_acc / 24.0)
        lq_m.append(float(obs_s.memory_bytes()))
    print(f"  SimpleWorld (R2 indep R1, coupled noise): Direct-RawLookup Acc={100*mean_se(raw_a)[0]:5.1f}%, Q=48, ObjMem={mean_se(raw_m)[0]:.0f} B | SupportGraph Acc={100*mean_se(lq_a)[0]:5.1f}%, Q=72, ObjMem={mean_se(lq_m)[0]:.0f} B")


# =============================================================================
# 5. MODULE 4: CLOSED-LOOP INQUIRY, SINGLE-TRACK CLOCK & LIFETIME BOUNDARIES
# =============================================================================

def run_module_4(seed_offset: int) -> None:
    print("\n" + "=" * 78)
    print("MODULE 4: CLOSED-LOOP INQUIRY, SINGLE-TRACK BELIEF CLOCK & LIFETIME BOUNDARIES")
    print("=" * 78)

    M, n_4a = 4, 40
    # Full 2x2 factorial {NoPrior, Prior} x {Uncapped, HardCap} + Rand/Pure/Bal
    pols_4a = ["ObsB-Rand", "ObsA-PureCross", "ObsA-Balanced", "ObsB-CellConfirm", "ObsA-PriorCellConf", "ObsB-CapCell", "ObsA-PriorCapCell"]
    pols_4a2 = pols_4a + ["ObsA-PriorCapCell(S2)"]

    def build_4a_world(rng_w: random.Random, world_type: str, n_u: int = 80) -> Tuple[Any, ...]:
        ab = [(a, b) for a in (0, 1) for b in (0, 1) for _ in range(n_u // 4)]
        rng_w.shuffle(ab)
        by_ab: Dict[Tuple[int, int], List[int]] = defaultdict(list)
        for u, pair in enumerate(ab): by_ab[pair].append(u)
        ho_u, act_u = [], []
        for pair in sorted(by_ab):
            us = by_ab[pair]; rng_w.shuffle(us)
            ho_u.extend(us[:4]); act_u.extend(us[4:])
        r_and = {u for u, (a, b) in enumerate(ab) if a == 1 and b == 1}
        r_disj = {u for u, (a, b) in enumerate(ab) if a == 0 and b == 1}
        clean_act = [u for u in act_u if u not in r_and and u not in r_disj]
        rng_w.shuffle(clean_act)
        rift_set = r_and if world_type == "AlignedRareRift" else (r_disj if world_type == "DisjointBlockRareRift" else set())
        lifts = _make_injective_lifts(rng_w, 2, M, 1)
        return (ab, act_u, ho_u, clean_act[:4], r_and, [lifts[0][1] if u in rift_set else lifts[0][0] for u in range(n_u)])

    def compute_shared_base_pred(obs_ref: RelationalSupportGraph, r3_id: int, prefix_u: Sequence[int], rng_tie: random.Random) -> int:
        agg = [sum(obs_ref.direct_posterior(r3_id, u, 0)[z] for u in prefix_u) for z in range(M)]
        bp = argmax_equivariant(agg, rng_tie)
        assert bp is not None
        return bp

    def run_closed_loop_inquiry(
        obs: RelationalSupportGraph, ra_id: int, rb_id: int, r3_id: int,
        prior_eid: Optional[int], pol: str, act_u: Sequence[int], base_pred: int,
        r3_true: Sequence[int], B_inq: int, rng_p: random.Random,
    ) -> Tuple[bool, List[int]]:
        pol_core = pol.replace("(S2)", "")
        unq = [u for u in act_u if u not in obs.revealed[r3_id]]
        if prior_eid is not None:
            e_p = obs.edges[prior_eid]
            ub0 = [u for u in unq if obs.eval_rule_bit(e_p["rule"], u) == 0]
            ub1 = [u for u in unq if obs.eval_rule_bit(e_p["rule"], u) == 1]
            u_min, u_maj = (ub1, ub0) if len(ub1) <= len(ub0) else (ub0, ub1)
        else:
            u_min, u_maj = list(unq), list(unq)
        p_all, p_min, p_maj = list(unq), list(u_min), list(u_maj)
        rng_p.shuffle(p_all); rng_p.shuffle(p_min); rng_p.shuffle(p_maj)

        cells: Dict[Tuple[int, int], List[int]] = defaultdict(list)
        for u in unq:
            ka, kb = obs.direct_map(ra_id, u), obs.direct_map(rb_id, u)
            if ka is not None and kb is not None: cells[(ka, kb)].append(u)
        ckeys = list(cells); rng_p.shuffle(ckeys)
        for v in cells.values(): rng_p.shuffle(v)
        if pol_core in ("ObsA-PriorCellConf", "ObsA-PriorCapCell") and prior_eid is not None:
            ms = set(u_min)
            ckeys.sort(key=lambda k: (-sum(u in ms for u in cells[k]) / len(cells[k]), rng_p.random()))
        c_idx, curr_c, im, iM = 0, ckeys[0], 0, 0
        diss: Counter = Counter()
        cell_diss_sym: Dict[Tuple[int, int], Counter] = defaultdict(Counter)
        capped_cells: Set[Tuple[int, int]] = set()
        alarmed, queried = False, []

        for step in range(1, B_inq + 1):
            if pol_core == "ObsB-Rand": u = p_all[step - 1]
            elif pol_core == "ObsA-PureCross": u = p_min[im % len(p_min)]; im += 1
            elif pol_core == "ObsA-Balanced":
                if step % 2 == 1: u = p_min[im % len(p_min)]; im += 1
                else: u = p_maj[iM % len(p_maj)]; iM += 1
            else:
                if pol_core in ("ObsB-CapCell", "ObsA-PriorCapCell"):
                    # Strict literal hard cap: NEVER revisit a capped cell; stop if no uncapped cells remain!
                    if curr_c in capped_cells or not cells[curr_c]:
                        found_c = None
                        for _ in range(len(ckeys)):
                            c_idx = (c_idx + 1) % len(ckeys)
                            if cells[ckeys[c_idx]] and ckeys[c_idx] not in capped_cells:
                                found_c = ckeys[c_idx]; break
                        if found_c is None:
                            break
                        curr_c = found_c
                elif not cells[curr_c]:
                    found_c = None
                    for _ in range(len(ckeys)):
                        c_idx = (c_idx + 1) % len(ckeys)
                        if cells[ckeys[c_idx]]:
                            found_c = ckeys[c_idx]; break
                    if found_c is None:
                        break
                    curr_c = found_c
                u = cells[curr_c].pop()
            z = depolarize_sample(rng_p, r3_true[u], M, 0.02)
            obs.observe(r3_id, u, z, ctx=0, record_revealed=True)
            queried.append(u)
            if z != base_pred:
                diss[z] += 1
                cell_diss_sym[curr_c][z] += 1
                if diss[z] >= 2: alarmed = True
                if pol_core in ("ObsB-CapCell", "ObsA-PriorCapCell") and cell_diss_sym[curr_c][z] >= 2:
                    capped_cells.add(curr_c)
            rotate_cell = False
            if pol_core in ("ObsB-CellConfirm", "ObsA-PriorCellConf"):
                rotate_cell = (z == base_pred or not cells[curr_c])
            elif pol_core in ("ObsB-CapCell", "ObsA-PriorCapCell"):
                rotate_cell = (z == base_pred or curr_c in capped_cells or not cells[curr_c])
            if rotate_cell:
                is_cap = pol_core in ("ObsB-CapCell", "ObsA-PriorCapCell")
                for _ in range(len(ckeys)):
                    c_idx = (c_idx + 1) % len(ckeys)
                    cand_c = ckeys[c_idx]
                    if cells[cand_c] and ((not is_cap) or (cand_c not in capped_cells)):
                        curr_c = cand_c; break
        return (alarmed, queried)

    print("\n[4A-1] Short-Budget Closed-Loop Inquiry Alarm Rates (B=4,6,10; proposal/alarm ONLY, 40 seeds; 2x2 Prior x Cap)")
    w2_prom_4a = tot_4a = 0
    for wtype in ("AlignedRareRift", "DisjointBlockRareRift", "NullNoRift_Control"):
        print(f"  World: {wtype}")
        for B_inq in (4, 6, 10):
            al = Counter()
            for s in range(n_4a):
                rng_w = random.Random(make_seed(seed_offset, "4A1_w", wtype, B_inq, s))
                ab, act_u, ho_u, prefix_u, r_and, r3_true = build_4a_world(rng_w, wtype)
                obs_b0 = RelationalSupportGraph(80)
                ra, rb, rw2, r3 = obs_b0.register_relation(2, 1), obs_b0.register_relation(2, 1), obs_b0.register_relation(4, 1), obs_b0.register_relation(4, 1)
                for u, (a, b) in enumerate(ab):
                    obs_b0.observe(ra, u, a, record_revealed=False); obs_b0.observe(rb, u, b, record_revealed=False)
                obs_a0 = obs_b0.clone()
                rng_w2 = random.Random(make_seed(seed_offset, "4A1_w2", wtype, B_inq, s))
                l_w2 = _make_injective_lifts(rng_w2, 2, M, 1)
                y_w2 = [l_w2[0][1] if u in r_and else l_w2[0][0] for u in range(80)]
                by_c: Dict[Tuple[int, int], List[int]] = defaultdict(list)
                for u in act_u: by_c[ab[u]].append(u)
                disc_w2 = [u for us in by_c.values() for u in us[:3]]
                for u in disc_w2: obs_a0.observe(rw2, u, y_w2[u])
                p_w2, _ = obs_a0.discover_edge(rw2, [ra, rb], act_u, set(disc_w2), max_arity=2, rng_tie=rng_w2)
                prior_eid = None
                if p_w2 is not None:
                    c_w2 = obs_a0.certify_edge(p_w2, act_u, lambda u, w: y_w2[u], rng_w2, max_pairs=12)
                    if c_w2["certified"]:
                        prior_eid = obs_a0.install_edge(p_w2, c_w2, list(range(80)))
                        w2_prom_4a += 1
                tot_4a += 1
                for u in prefix_u:
                    z = depolarize_sample(rng_w, r3_true[u], M, 0.02)
                    obs_a0.observe(r3, u, z, record_revealed=True); obs_b0.observe(r3, u, z, record_revealed=True)
                base_pred_shared = compute_shared_base_pred(obs_b0, r3, prefix_u, rng_w)
                for pol in pols_4a:
                    obs_run = (obs_a0 if pol.startswith("ObsA") else obs_b0).clone()
                    hit, _ = run_closed_loop_inquiry(obs_run, ra, rb, r3, prior_eid if pol.startswith("ObsA") else None, pol, act_u, base_pred_shared, r3_true, B_inq, random.Random(make_seed(seed_offset, "4A1_p", wtype, B_inq, s, pol)))
                    al[pol] += int(hit)
            print(f"    B={B_inq:2d} | B-Rand={al['ObsB-Rand']:2d}/40 | A-Pure={al['ObsA-PureCross']:2d}/40 | A-Bal={al['ObsA-Balanced']:2d}/40 | B-Cell={al['ObsB-CellConfirm']:2d}/40 | A-Cell={al['ObsA-PriorCellConf']:2d}/40 | B-Cap={al['ObsB-CapCell']:2d}/40 | A-Cap={al['ObsA-PriorCapCell']:2d}/40")
    print(f"  ObsA real W2 AND learned & certified: {w2_prom_4a}/{tot_4a}")

    print("\n[4A-2] Full Closed-Loop Inquiry -> Discovery -> Fresh Cert -> Locked HO (B_disc=12 + cert<=14p, 30 seeds, shared base_pred; S1=matched A1=40 vs S2=shared-lifetime A2=120)")
    for wtype in ("AlignedRareRift", "DisjointBlockRareRift", "NullNoRift_Control"):
        st4a2: Dict[str, Dict[str, List[float]]] = {p: defaultdict(list) for p in pols_4a2}
        for s in range(30):
            rng_w = random.Random(make_seed(seed_offset, "4A2_w", wtype, s))
            ab, act_u, ho_u, prefix_u, r_and, r3_true = build_4a_world(rng_w, wtype, n_u=80)
            obs_b0 = RelationalSupportGraph(80)
            ra, rb, rw2, r3 = obs_b0.register_relation(2, 1), obs_b0.register_relation(2, 1), obs_b0.register_relation(4, 1), obs_b0.register_relation(4, 1)
            for u, (a, b) in enumerate(ab):
                obs_b0.observe(ra, u, a, record_revealed=False); obs_b0.observe(rb, u, b, record_revealed=False)
            obs_a0_s2 = obs_b0.clone()
            rng_w2 = random.Random(make_seed(seed_offset, "4A2_w2", wtype, s))
            l_w2 = _make_injective_lifts(rng_w2, 2, M, 1)
            y_w2 = [l_w2[0][1] if u in r_and else l_w2[0][0] for u in range(80)]
            by_c: Dict[Tuple[int, int], List[int]] = defaultdict(list)
            for u in act_u: by_c[ab[u]].append(u)
            disc_w2 = [u for us in by_c.values() for u in us[:3]]
            for u in disc_w2: obs_a0_s2.observe(rw2, u, y_w2[u])
            p_w2, _ = obs_a0_s2.discover_edge(rw2, [ra, rb], act_u, set(disc_w2), max_arity=2, rng_tie=rng_w2)
            prior_eid = None
            if p_w2 is not None:
                c_w2 = obs_a0_s2.certify_edge(p_w2, act_u, lambda u, w: y_w2[u], rng_w2, max_pairs=12)
                if c_w2["certified"]:
                    prior_eid = obs_a0_s2.install_edge(p_w2, c_w2, list(range(80)))
            for u in prefix_u:
                z = depolarize_sample(rng_w, r3_true[u], M, 0.02)
                obs_a0_s2.observe(r3, u, z, record_revealed=True); obs_b0.observe(r3, u, z, record_revealed=True)
            base_pred_shared = compute_shared_base_pred(obs_b0, r3, prefix_u, rng_w)
            # Isolated W3-slot-1 copy carrying ONLY the certified W2 rule (matched A1=40 across 2x2 factorial!)
            obs_a0_s1 = obs_a0_s2.clone()
            obs_a0_s1.proposal_count = 0

            for pol in pols_4a2:
                if pol.endswith("(S2)"):
                    obs_run = obs_a0_s2.clone()
                    use_prior = prior_eid
                elif pol.startswith("ObsA"):
                    obs_run = obs_a0_s1.clone()
                    use_prior = prior_eid
                else:
                    obs_run = obs_b0.clone()
                    use_prior = None
                rng_p = random.Random(make_seed(seed_offset, "4A2_p", wtype, s, pol.replace("(S2)", "")))
                _, q_list = run_closed_loop_inquiry(obs_run, ra, rb, r3, use_prior, pol, act_u, base_pred_shared, r3_true, 12, rng_p)
                disc_set = set(prefix_u) | set(q_list)
                prop3, _ = obs_run.discover_edge(r3, [ra, rb], act_u, disc_set, max_arity=2, rng_tie=rng_p)
                prop_ok = prop3 is not None
                cert_ok, e3_id, fresh_min = False, None, 0.0
                if prop3 is not None:
                    rev_now = obs_run.revealed[r3]
                    fresh_min = float(min(len([u for u in act_u if u not in rev_now and u in prop3["b0"]]), len([u for u in act_u if u not in rev_now and u in prop3["b1"]])))
                    cr3 = obs_run.certify_edge(prop3, act_u, lambda u, w: depolarize_sample(rng_p, r3_true[u], M, 0.02), rng_p, max_pairs=14)
                    if cr3["certified"]:
                        cert_ok, e3_id = True, obs_run.install_edge(prop3, cr3, list(range(80)))
                st4a2[pol]["prop"].append(float(prop_ok))
                st4a2[pol]["cert"].append(float(cert_ok))
                st4a2[pol]["fmin"].append(fresh_min)
                st4a2[pol]["ho"].append(sum(1.0 if ((obs_run.edge_pred_tuple(obs_run.edges[e3_id], u)[0] if e3_id is not None else base_pred_shared) == r3_true[u]) else 0.0 for u in ho_u) / len(ho_u))
        print(f"  World: {wtype}")
        for pol in pols_4a2:
            hm, hs = mean_se(st4a2[pol]["ho"])
            sl_tag = "S2:A=120" if pol.endswith("(S2)") else "S1:A=40 "
            print(f"    {pol:<22} [{sl_tag}]: Prop={int(sum(st4a2[pol]['prop'])):2d}/30 | Cert={int(sum(st4a2[pol]['cert'])):2d}/30 | AvgFreshPairs={mean_se(st4a2[pol]['fmin'])[0]:4.1f} | Locked_HO={100*hm:5.1f}±{100*hs:4.1f}%")

    # [4B-1] Unified Single-Track Clock: Exact Joint-HMM Prefix-Length Recovery Lag
    print("\n[4B-1] Unified Single-Track BeliefTrack (Exact Joint HMM): Prefix-Length Recovery Lag (T_stat=4..10000)")
    for mode_sw, p_re in [("Static-Grid(p_sw=0.0)", 0.0), ("Markov-ReEntry(p_sw=0.005)", 0.005)]:
        lags = []
        for T_stat in (4, 255, 1000, 5000, 10000):
            obs_c = RelationalSupportGraph(1, p_reenter=p_re)
            rt = obs_c.register_relation(2, 1)
            for _ in range(T_stat):
                obs_c.advance_clock(1); obs_c.observe(rt, 0, 0)
            flips = None
            for k in range(1, 200):
                obs_c.advance_clock(1); obs_c.observe(rt, 0, 1)
                if obs_c.direct_map(rt, 0) == 1:
                    flips = k; break
            lags.append(f"T={T_stat}:{flips}obs")
        obs_st = RelationalSupportGraph(1, p_reenter=p_re)
        rs = obs_st.register_relation(2, 1)
        for t in range(260):
            obs_st.advance_clock(1); obs_st.observe(rs, 0, 1 if (t % 20 == 19) else 0)
        print(f"  {mode_sw:<27}: Recovery lag -> {' | '.join(lags)} | Stationary(260,5%err) P(0)={obs_st.direct_posterior(rs, 0)[0]:.4f}")

    # [4B-2] Spending Reachability, 500-Seed Slot-1 Null Check, Temporal Order & Shared-Rule Heterogeneous Noise
    print("\n[4B-2] Lifetime Spending Reachability (m=18), 500-Seed Slot-1 Null Check, Temporal & Heterogeneous Boundaries")
    reach = {}
    for sp in ("geometric", "polynomial"):
        obs_sp = RelationalSupportGraph(36, alpha_lifetime=0.05, spending=sp)
        ry = obs_sp.register_relation(2, 1)
        prop_sp = {"child_rid": ry, "b0": frozenset(range(18)), "b1": frozenset(range(18, 36)), "preds": [(0, 1)], "rule": {}}
        n_ok = 0
        for j in range(1, 45):
            # Fresh independent noiseless epoch to verify deterministic threshold arithmetic
            obs_sp.revealed[ry] = set()
            obs_sp.relations[ry] = BeliefTrack(36, 1, 2, obs_sp.eta_grid, obs_sp.drift_grid, obs_sp.p_reenter)
            if obs_sp.certify_edge(prop_sp, list(range(36)), lambda u, w: int(u >= 18), random.Random(j), max_pairs=18)["certified"]:
                n_ok = j
            else:
                break
        reach[sp] = n_ok
    assert reach["geometric"] == 7 and reach["polynomial"] == 39
    print(f"  Threshold reachability check (m=18, independent epochs): Geometric={reach['geometric']} (dies@8) | Polynomial={reach['polynomial']} (dies@40)")

    n_fwer = 500
    for null_name, n_ones in [("Unstruct_50_50", 32), ("Unstruct_75_25", 16)]:
        fp_cnt = p1_cnt = 0
        for s in range(n_fwer):
            rng_f = random.Random(make_seed(seed_offset, "4B2_fwer", null_name, s))
            y_n = [1] * n_ones + [0] * (64 - n_ones); rng_f.shuffle(y_n)
            lifts = _make_injective_lifts(rng_f, 2, 4, 1)
            r2_n = [lifts[0][y_n[u]] for u in range(64)]
            triples = [(a, b, c) for a in (0, 1) for b in (0, 1) for c in (0, 1) for _ in range(8)]
            rng_f.shuffle(triples)
            obs = RelationalSupportGraph(64, alpha_lifetime=0.05, spending="polynomial")
            ra, rb, rc, ry = obs.register_relation(2, 1), obs.register_relation(2, 1), obs.register_relation(2, 1), obs.register_relation(4, 1)
            for u, (a, b, c) in enumerate(triples):
                obs.observe(ra, u, a, record_revealed=False); obs.observe(rb, u, b, record_revealed=False); obs.observe(rc, u, c, record_revealed=False)
            disc_f = list(range(12))
            for u in disc_f: obs.observe(ry, u, depolarize_sample(rng_f, r2_n[u], 4, 0.05))
            p1, _ = obs.discover_edge(ry, [ra, rb, rc], list(range(64)), set(disc_f), max_arity=2, rng_tie=rng_f)
            if p1 is not None:
                p1_cnt += 1
                if obs.certify_edge(p1, list(range(64)), lambda u, w: depolarize_sample(rng_f, r2_n[u], 4, 0.05), rng_f, max_pairs=16)["certified"]:
                    fp_cnt += 1
        print(f"  500-Seed Slot-1 Null {null_name:<15} (Poly A1=40, lvl=0.025): FP = {fmt_rate(fp_cnt, n_fwer)} | FP|P1 = {fp_cnt}/{p1_cnt}")

    fp_per_unrand = fp_per_rand = fp_carry_rand = 0
    for s in range(60):
        rng_t = random.Random(make_seed(seed_offset, "4B2_temp", s))
        for mode_t in ("per_unrand", "per_rand", "carry_rand"):
            obs = RelationalSupportGraph(40, alpha_lifetime=0.05, spending="polynomial")
            ry = obs.register_relation(2, 1)
            prop = {"child_rid": ry, "b0": frozenset(range(20)), "b1": frozenset(range(20, 40)), "preds": [(0, 1)], "rule": {}}
            tick, first_q = [0], [None]
            def q_temp(u: int, w: int) -> int:
                t_now = tick[0]; tick[0] += 1
                if mode_t == "carry_rand":
                    if t_now % 2 == 0:
                        first_q[0] = u; return 0
                    return 1 if first_q[0] < 20 else 0
                return t_now % 2
            cert_t = obs.certify_edge(prop, list(range(40)), q_temp, rng_t, max_pairs=18, randomize_order=(mode_t != "per_unrand"))["certified"]
            if mode_t == "per_unrand": fp_per_unrand += int(cert_t)
            elif mode_t == "per_rand": fp_per_rand += int(cert_t)
            else: fp_carry_rand += int(cert_t)
    print(f"  Temporal Y(t)=t mod 2 (60 seeds): Unrandomized={fp_per_unrand}/60 | RandomizedOrder={fp_per_rand}/60 | CarryoverCE(Rand)={fp_carry_rand}/60")

    # Shared k=5 repeat-read classifier (n_discordant_units >= 3 -> noisy channel, else fixed-latent) across ALL 3 worlds!
    fp_het_k1 = cls_w0_noisy = cls_w1_clean_lat = cls_w1_low_lat = 0
    for s in range(60):
        rng_h = random.Random(make_seed(seed_offset, "4B2_het", s))
        # k=1 single-read ungated cert on W0 (exact theoretical FP = 0.625723!)
        obs_h = RelationalSupportGraph(36, alpha_lifetime=0.05, spending="polynomial")
        ry_h = obs_h.register_relation(2, 1)
        prop_h = {"child_rid": ry_h, "b0": frozenset(range(18)), "b1": frozenset(range(18, 36)), "preds": [(0, 1)], "rule": {}}
        fp_het_k1 += int(obs_h.certify_edge(prop_h, list(range(36)), lambda u, w: 0 if u < 18 else depolarize_sample(rng_h, 0, 2, 0.4), rng_h, max_pairs=18)["certified"])

        def run_k5_classifier(p_lat1: float, eta_ch: float) -> bool:
            """Draw 12 fixed latent bits ~ Bern(p_lat1), take 5 channel reads each; return True iff >=3 units discord."""
            disc_u = 0
            for _ in range(12):
                y_u = 1 if rng_h.random() < p_lat1 else 0
                reads = [depolarize_sample(rng_h, y_u, 2, eta_ch) for _ in range(5)]
                if len(set(reads)) > 1:
                    disc_u += 1
            return disc_u >= 3

        cls_w0_noisy += int(run_k5_classifier(0.0, 0.40))          # W0: Y==0, eta_B=0.40 -> should classify NOISY (True)
        cls_w1_clean_lat += int(not run_k5_classifier(0.40, 0.0))  # W1_clean: Y~Bern(0.4), eta=0.0 -> identity LATENT (False)
        cls_w1_low_lat += int(not run_k5_classifier(0.40, 0.02))   # W1_lownoise: Y~Bern(0.4), eta=0.02 -> non-tautological!
    print(f"  Heterogeneous noise (60 seeds): k=1 W0-FP={fp_het_k1}/60 (exact=0.6257) | shared k=5 classifier: W0->Noisy={cls_w0_noisy}/60, W1(eta=0)->Latent={cls_w1_clean_lat}/60, W1(eta=0.02)->Latent={cls_w1_low_lat}/60")

    # [4B-3] Autonomous Drift Detection (Law1->Law2 + Stationary Control) & Deterministic Exhaustion Check
    print("\n[4B-3] Autonomous Drift Detection (NO external epoch signal, 30 seeds each; true n=30 unconditional + conditional HO)")
    for scenario in ("Switch_Law1_to_Law2", "Null_Stationary_Law1"):
        init_ok = det_c = cert_l2 = 0
        ho_cond, ho_uncond = [], []
        for s in range(30):
            rng_d = random.Random(make_seed(seed_offset, "4B3_auto", scenario, s))
            n_u = 128
            ab = [(a, b) for a in (0, 1) for b in (0, 1) for _ in range(32)]
            rng_d.shuffle(ab)
            by_ab: Dict[Tuple[int, int], List[int]] = defaultdict(list)
            for u, p in enumerate(ab): by_ab[p].append(u)
            mon_u, ho_u, pool_u = [], [], []
            for p in sorted(by_ab):
                us = by_ab[p]; rng_d.shuffle(us)
                mon_u.extend(us[:4]); ho_u.extend(us[4:8]); pool_u.extend(us[8:])
            rng_d.shuffle(pool_u)
            y_law1 = [a for a, b in ab]
            y_law2 = [a ^ b for a, b in ab] if scenario == "Switch_Law1_to_Law2" else list(y_law1)

            obs = RelationalSupportGraph(n_u, alpha_lifetime=0.05, spending="polynomial")
            ra, rb, ry = obs.register_relation(2, 1), obs.register_relation(2, 1), obs.register_relation(2, 1)
            for u, (a, b) in enumerate(ab):
                obs.observe(ra, u, a, record_revealed=False); obs.observe(rb, u, b, record_revealed=False)
            disc1 = pool_u[:16]
            for u in disc1: obs.observe(ry, u, depolarize_sample(rng_d, y_law1[u], 2, 0.05))
            p1, _ = obs.discover_edge(ry, [ra, rb], pool_u[:44], set(disc1), max_arity=2, rng_tie=rng_d)
            e_active = None
            if p1 is not None:
                c1 = obs.certify_edge(p1, pool_u[:44], lambda u, w: depolarize_sample(rng_d, y_law1[u], 2, 0.05), rng_d, max_pairs=14)
                if c1["certified"]:
                    init_ok += 1
                    e1 = obs.install_edge(p1, c1, list(range(n_u)))
                    for t in range(20):
                        obs.advance_clock(1)
                        um = mon_u[t % len(mon_u)]
                        obs.observe(ry, um, depolarize_sample(rng_d, y_law1[um], 2, 0.05))

                    drift_det = False
                    for t in range(64):
                        obs.advance_clock(1)
                        um = mon_u[t % len(mon_u)]
                        obs.observe(ry, um, depolarize_sample(rng_d, y_law2[um], 2, 0.05))
                        n_flip_mon = sum(
                            1 for u in mon_u
                            if obs.relations[ry].has_obs[u][0]
                            and obs.edge_pred_tuple(obs.edges[e1], u)[0] is not None
                            and obs.direct_posterior(ry, u, 0)[obs.edge_pred_tuple(obs.edges[e1], u)[0]] < 0.25
                        )
                        if n_flip_mon >= 5:
                            drift_det = True
                            break
                    e_active = e1
                    if drift_det:
                        det_c += 1
                        obs.edges[e1]["status"] = "RETRACTED"
                        e_active = None
                        fresh_pool = [u for u in pool_u if u not in obs.revealed[ry]]
                        disc2 = fresh_pool[:16]
                        for u in disc2: obs.observe(ry, u, depolarize_sample(rng_d, y_law2[u], 2, 0.05))
                        p2, _ = obs.discover_edge(ry, [ra, rb], fresh_pool, set(disc2), max_arity=2, rng_tie=rng_d)
                        if p2 is not None:
                            c2 = obs.certify_edge(p2, fresh_pool, lambda u, w: depolarize_sample(rng_d, y_law2[u], 2, 0.05), rng_d, max_pairs=18)
                            assert c2["j_slot"] == 2
                            if c2["certified"]:
                                cert_l2 += 1
                                e_active = obs.install_edge(p2, c2, list(range(n_u)))
                                ho_cond.append(sum(1 for u in ho_u if obs.edge_pred_tuple(obs.edges[e_active], u)[0] == y_law2[u]) / len(ho_u))
            acc_u = sum((1.0 if obs.edge_pred_tuple(obs.edges[e_active], u)[0] == y_law2[u] else 0.0) if e_active is not None else 0.5 for u in ho_u) / len(ho_u)
            ho_uncond.append(acc_u)
        assert len(ho_uncond) == 30
        hc_str = f"{100*mean_se(ho_cond)[0]:5.1f}% (n={len(ho_cond)})" if ho_cond else "  n/a"
        print(f"  {scenario:<22}: Init={init_ok:2d}/30 | DriftDet={det_c:2d}/{init_ok} | Slot2Cert={cert_l2:2d}/{init_ok} | Uncond_HO(n=30)={100*mean_se(ho_uncond)[0]:5.1f}% | Cond_HO={hc_str}")

    # Explicit deterministic exhausted-pool certification rejection check (separate from live drift count)
    obs_ex = RelationalSupportGraph(16)
    ry_ex = obs_ex.register_relation(2, 1)
    for u in range(16): obs_ex.observe(ry_ex, u, u % 2, record_revealed=False)  # Tests has_obs guard even when record_revealed=False!
    c_ex = obs_ex.certify_edge({"child_rid": ry_ex, "b0": frozenset(range(8)), "b1": frozenset(range(8, 16)), "preds": [(0, 1)], "rule": {}}, list(range(16)), lambda u, w: 0, random.Random(0), max_pairs=8)
    assert not c_ex["certified"] and c_ex["n_pairs"] == 0 and c_ex["queries_used"] == 0
    print("  Deterministic exhausted-pool rejection (including record_revealed=False has_obs guard): PASS (0 pairs, UNCERTIFIED)")


def main() -> None:
    parser = argparse.ArgumentParser(description="Study 52 Experiments")
    parser.add_argument("--seed-offset", type=int, default=None, help="Seed offset (0=DEV; 520000 reserved for --held-out)")
    parser.add_argument("--held-out", action="store_true", help=f"Invoke one-shot frozen HELD-OUT ({HELD_OUT_OFFSET})")
    args = parser.parse_args()
    if args.held_out:
        if args.seed_offset is not None and args.seed_offset != HELD_OUT_OFFSET:
            parser.error(f"Cannot combine --held-out with conflicting --seed-offset {args.seed_offset}.")
        seed_offset = HELD_OUT_OFFSET
    else:
        if args.seed_offset == HELD_OUT_OFFSET:
            parser.error(f"Offset {HELD_OUT_OFFSET} is reserved for one-shot held-out runs; pass --held-out explicitly.")
        seed_offset = 0 if args.seed_offset is None else args.seed_offset
    mode = "HELD-OUT" if seed_offset == HELD_OUT_OFFSET else ("DEV" if seed_offset == 0 else "CUSTOM")

    t0 = time.perf_counter()
    print(f"Study 52 Experiments — mode={mode}, seed_offset={seed_offset}, Python {sys.version.split()[0]}")
    run_module_1()
    run_module_2(seed_offset)
    run_module_3(seed_offset)
    run_module_4(seed_offset)
    elapsed = time.perf_counter() - t0
    print("\n" + "=" * 78)
    print(f"Study 52 COMPLETE in {elapsed:.2f}s (seed_offset={seed_offset}, mode={mode})")
    print("=" * 78)


if __name__ == "__main__":
    main()
