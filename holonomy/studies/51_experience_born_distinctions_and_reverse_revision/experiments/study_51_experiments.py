#!/usr/bin/env python3
"""
Study 51: Experience-Born Distinctions, Bidirectional Blame Attribution,
and Automorphism-Equivariant Inquiry.

Pure Python 3.12 standard library only (zero third-party dependencies).
Safety guard: defaults to DEV (--seed-offset 0). Pass --held-out to run the
one-shot frozen HELD-OUT offset (510000).

Modules:
  Module 1: Exact Fraction & Combinatorial Finite Fixtures (Theorems 51.1, 51.2, 51.3)
  Module 2: Imperfectly Learned R_1, Bidirectional Blame Attribution & Reverse Revision
  Module 3: Experience-Born Label-Equivariant Grammar & Selection-Aware Certification
  Module 4: Compositional Reuse, Twin-Observer Inquiry & Single-Clock Revival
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
from collections import Counter, defaultdict
from fractions import Fraction as F
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple


# =============================================================================
# 0. GLOBAL UTILITIES: SEEDING, STATISTICS, UNKNOWN-ETA MIXTURE ENGINE
# =============================================================================

HELD_OUT_OFFSET = 510000
# Off-grid relative to primary experimental noise levels (eta1=0.12, eta2=0.05, eta_f=0.09)
ETA_GRID_INFORMATIVE: Tuple[float, ...] = (0.0, 0.03, 0.07, 0.15, 0.24)
BET_LAMBDAS: Tuple[float, ...] = (0.35, 0.55, 0.75, 0.90)
MAX_COUNTER_VAL = 255  # Explicit 1-byte counter saturation


def make_seed(seed_offset: int, *tags: Any) -> int:
    payload = json.dumps(["study51_v4", seed_offset, list(tags)], separators=(",", ":"))
    digest = hashlib.sha256(payload.encode("utf-8")).digest()
    return int.from_bytes(digest[:8], "big")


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
    return f"{k}/{n} ({100.0 * k / n:5.1f}% [{100.0 * lo:4.1f}%, {100.0 * hi:4.1f}%])"


def mean_se(vals: Sequence[float]) -> Tuple[float, float]:
    n = len(vals)
    if n == 0:
        return (0.0, 0.0)
    m = math.fsum(vals) / n
    if n == 1:
        return (m, 0.0)
    var = math.fsum((x - m) ** 2 for x in vals) / (n - 1)
    return (m, math.sqrt(var / n))


def paired_diff_se(xs: Sequence[float], ys: Sequence[float]) -> Tuple[float, float]:
    assert len(xs) == len(ys)
    return mean_se([x - y for x, y in zip(xs, ys)])


def logsumexp(vals: Sequence[float]) -> float:
    m = max(vals)
    if m == -math.inf:
        return -math.inf
    terms = sorted(math.exp(v - m) for v in vals)
    return m + math.log(math.fsum(terms))


def depolarize_sample(rng: random.Random, true_val: int, M: int, eta: float) -> int:
    if eta <= 0.0 or rng.random() >= eta:
        return true_val
    r = rng.randrange(M - 1)
    return r if r < true_val else r + 1


def argmax_equivariant(vals: Sequence[float], rng: Optional[random.Random] = None, tol: float = 1e-12) -> Optional[int]:
    """Label-order-neutral argmax: returns None on tie if rng is None, else uniform random tied index."""
    if not vals:
        return None
    mx = max(vals)
    best = [i for i, v in enumerate(vals) if abs(v - mx) <= tol]
    if len(best) == 1:
        return best[0]
    return rng.choice(best) if rng is not None else None


def single_class_loglik_at_eta(counts: Sequence[int], M: int, eta: float) -> float:
    """Exact log p(counts | single shared latent color, eta) under uniform prior on M."""
    n = sum(counts)
    if n == 0:
        return 0.0
    if eta == 0.0:
        nz = [c for c in counts if c > 0]
        return -math.log(M) if len(nz) <= 1 else -math.inf
    if eta >= 1.0:
        log_q = -math.log(M - 1)
        terms = [n * log_q for c in counts if c == 0]
        return (logsumexp(terms) - math.log(M)) if terms else -math.inf
    log_p = math.log(1.0 - eta)
    log_q = math.log(eta / (M - 1))
    return logsumexp([c * log_p + (n - c) * log_q for c in counts]) - math.log(M)


def partition_mixture_loglik(
    block_count_lists: Sequence[Sequence[int]],
    M: int,
    eta_grid: Sequence[float] = ETA_GRID_INFORMATIVE,
    dropped_obs_count: int = 0,
) -> float:
    """
    Shared-eta mixture marginal log-likelihood over a partition's blocks.
    Any observations dropped by an incomplete/missing candidate are scored explicitly
    under uniform 1/M likelihood (`-dropped_obs_count * log(M)`) so every candidate
    is scored on the exact same common support.
    """
    drop_ll = -dropped_obs_count * math.log(M) if dropped_obs_count > 0 else 0.0
    grid_lls: List[float] = []
    for eta in eta_grid:
        per_block = [single_class_loglik_at_eta(cnts, M, eta) for cnts in block_count_lists]
        if any(v == -math.inf for v in per_block):
            grid_lls.append(-math.inf)
        else:
            per_block.sort()
            grid_lls.append(math.fsum(per_block) + drop_ll)
    return logsumexp(grid_lls) - math.log(len(eta_grid))


def unit_color_posterior_mixture(
    counts: Sequence[int],
    K: int,
    eta_grid: Sequence[float] = ETA_GRID_INFORMATIVE,
) -> List[float]:
    """Exact posterior P(true_color = a | counts) under uniform prior on K and shared-eta mixture."""
    n = sum(counts)
    if n == 0:
        return [1.0 / K] * K
    log_unnorm: List[float] = []
    for a in range(K):
        ca = counts[a]
        terms: List[float] = []
        for eta in eta_grid:
            if eta == 0.0:
                terms.append(0.0 if ca == n else -math.inf)
            elif eta >= 1.0:
                terms.append((n * math.log(1.0 / (K - 1))) if ca == 0 else -math.inf)
            else:
                terms.append(ca * math.log(1.0 - eta) + (n - ca) * math.log(eta / (K - 1)))
        log_unnorm.append(logsumexp(terms))
    Z = logsumexp(log_unnorm)
    return [math.exp(v - Z) for v in log_unnorm]


def entropy_nats(probs: Sequence[float]) -> float:
    return math.fsum(sorted(-p * math.log(p) for p in probs if p > 1e-15))


def paired_sign_evalue(signs: Sequence[int], lambdas: Sequence[float] = BET_LAMBDAS) -> float:
    """Exact mixture betting martingale E_t under conditional Rademacher(1/2) nonzero signs."""
    wealths: List[float] = []
    for lam in lambdas:
        w = 1.0
        for s in signs:
            if s > 0:
                w *= 1.0 + lam
            elif s < 0:
                w *= 1.0 - lam
        wealths.append(w)
    wealths.sort()
    return math.fsum(wealths) / len(lambdas)


def first_passage_power_dp(
    m_disc: int,
    p_pos: float,
    threshold: float,
    lambdas: Sequence[float] = BET_LAMBDAS,
) -> float:
    """
    Exact first-passage crossing probability Pr(exists t <= m_disc: E_t >= threshold)
    when each discordant step has +1 with prob p_pos and -1 with prob 1-p_pos.
    State is (n_pos, n_neg) since E_t depends only on counts of +1 and -1.
    """
    # DP over states (pos, neg) that have NOT crossed threshold yet
    dp: Dict[Tuple[int, int], float] = {(0, 0): 1.0}
    crossed = 0.0
    for _step in range(m_disc):
        nxt: Dict[Tuple[int, int], float] = defaultdict(float)
        for (np, nn), prob in dp.items():
            for is_pos, p_tr in ((True, p_pos), (False, 1.0 - p_pos)):
                n2p = np + (1 if is_pos else 0)
                n2n = nn + (0 if is_pos else 1)
                ev = math.fsum(
                    sorted(((1.0 + lam) ** n2p) * ((1.0 - lam) ** n2n) for lam in lambdas)
                ) / len(lambdas)
                if ev >= threshold:
                    crossed += prob * p_tr
                else:
                    nxt[(n2p, n2n)] += prob * p_tr
        dp = nxt
    return crossed


def approx_memory_bytes(obj: Any) -> int:
    """Deterministic structural byte-size estimate for fair resource ledgers."""
    if isinstance(obj, dict):
        return 64 + sum(approx_memory_bytes(k) + approx_memory_bytes(v) + 16 for k, v in obj.items())
    if isinstance(obj, (list, tuple, set, frozenset)):
        return 48 + sum(approx_memory_bytes(x) + 8 for x in obj)
    if isinstance(obj, (int, float)):
        return 8
    if isinstance(obj, str):
        return 32 + len(obj)
    return 16


# =============================================================================
# 1. UNIFIED OBSERVER CORE: LivingQuotientObserver
# =============================================================================

class LivingQuotientObserver:
    """
    Unified relational observer used across Modules 2, 3, and 4.

    Core design:
      - Compact per-unit bounded integer count tables (saturated at 255) for stationary
        relations, plus exact per-eta Bayesian HMM forward beliefs when drift_eps > 0
        (avoiding stale-evidence revival upon fresh contrary observations).
      - Unknown-eta mixture marginal likelihood (no oracle eta injected).
      - Minimal strictly label-equivariant 3-primitive binding grammar (entity + color
        + output permutation invariant):
          (1) Cross-relation partition meets Pi(R_k) and pairwise Pi(R_k) ^ Pi(R_l)
          (2) Single-relation monochrome triangle existence `tri_dir` (and `sym` if directed)
          (3) Unordered endpoint same-color degree equality `deg_eq` (undirected) or signed `deg_ord` (directed)
        All candidates scored on common support (missing values scored under uniform 1/M).
      - Bidirectional blame attribution & joint LOO-Bayesian source VOI inside the class.
      - Production global-target-fresh certification (Theorem 51.3) enforcing strict
        exclusion of global_target_revealed, deduplication, disjoint blocks, and exact
        geometric lifetime spending A_j = 3^j / (2 * alpha_lifetime).
    """

    def __init__(
        self,
        n_units: int,
        n_contexts: int,
        M_target: int,
        alpha_lifetime: float = 0.05,
        drift_eps: float = 0.0,
        eta_grid: Tuple[float, ...] = ETA_GRID_INFORMATIVE,
        graph_n_vertices: Optional[int] = None,
        unit_to_edge: Optional[List[Tuple[int, int]]] = None,
        undirected_graph: bool = True,
    ) -> None:
        self.n_units = n_units
        self.n_contexts = n_contexts
        self.M_target = M_target
        self.alpha_lifetime = alpha_lifetime
        self.drift_eps = drift_eps
        self.eta_grid = eta_grid
        self.graph_n_vertices = graph_n_vertices
        self.unit_to_edge = unit_to_edge
        self.undirected_graph = undirected_graph

        self.base_relations: Dict[int, Dict[str, Any]] = {}
        self.derived_relations: Dict[int, Dict[str, Any]] = {}
        self.next_rel_id = 0

        self.r2_counts: List[List[List[int]]] = [
            [[0] * M_target for _ in range(n_contexts)] for _ in range(n_units)
        ]
        self.global_target_revealed: set[int] = set()
        self.target_epoch_id: int = 0

        # Single-clock state & explicit event-ID deduplication set
        self.phys_clock: int = 0
        self.seen_event_ids: set[int] = set()

        # Sequential proposal counter for geometric lifetime spending A_j = 3^j / (2*alpha)
        self.proposal_count: int = 0

        # Stateless cache for _graph_unit_features (keyed on full effective dependency snapshot)
        self._graph_feat_cache: Dict[Any, Dict[str, List[Any]]] = {}

    def start_new_target_epoch(self, n_units_new: Optional[int] = None) -> None:
        """
        Advance to a genuinely NEW target epoch/world (independent target labels),
        clearing target counts & revealed set while preserving learned relations & proposal_count.
        """
        self.target_epoch_id += 1
        if n_units_new is not None:
            self.n_units = n_units_new
        self.r2_counts = [
            [[0] * self.M_target for _ in range(self.n_contexts)] for _ in range(self.n_units)
        ]
        self.global_target_revealed = set()

    def register_base_relation(self, K: int) -> int:
        rid = self.next_rel_id
        self.next_rel_id += 1
        n_eta = len(self.eta_grid)
        # Per-eta exact HMM forward filter state: eta_beliefs[e][u] = unnorm/norm K-vector,
        # eta_log_ev[e][u] = cumulative log marginal evidence of unit u under eta_e.
        self.base_relations[rid] = {
            "K": K,
            "counts": [[0] * K for _ in range(self.n_units)],
            "last_t": [self.phys_clock] * self.n_units,
            "prior_fallback": None,
            "hmm_beliefs": [[[1.0 / K] * K for _ in range(self.n_units)] for _ in range(n_eta)],
            "hmm_log_ev": [[0.0] * self.n_units for _ in range(n_eta)],
        }
        return rid

    def advance_physical_clock(self, dt: int) -> None:
        if dt > 0:
            self.phys_clock += dt

    def _propagate_hmm_unit(self, rel: Dict[str, Any], unit: int, dt: int) -> List[List[float]]:
        """Propagate per-eta HMM beliefs forward by dt physical ticks without mutating stored state."""
        K = rel["K"]
        n_eta = len(self.eta_grid)
        if dt <= 0 or self.drift_eps <= 0.0:
            return [list(rel["hmm_beliefs"][e][unit]) for e in range(n_eta)]
        step = max(0.0, 1.0 - (K / (K - 1.0)) * self.drift_eps)
        w = step ** dt
        return [
            [w * p + (1.0 - w) / K for p in rel["hmm_beliefs"][e][unit]]
            for e in range(n_eta)
        ]

    def observe_base(
        self,
        rel_id: int,
        unit: int,
        val: int,
        event_id: Optional[int] = None,
    ) -> bool:
        """
        Record a base-relation observation with exact 0-delta on duplicate event_id.
        When drift_eps > 0, advances per-eta HMM forward filter across elapsed physical
        time BEFORE applying Bayes' rule (never reviving stale counts at full weight!).
        """
        if event_id is not None:
            if event_id in self.seen_event_ids:
                return False
            self.seen_event_ids.add(event_id)
        rel = self.base_relations[rel_id]
        K = rel["K"]
        dt = max(0, self.phys_clock - rel["last_t"][unit])
        # Exact HMM forward update for every eta on grid
        pred_beliefs = self._propagate_hmm_unit(rel, unit, dt)
        for e_idx, eta in enumerate(self.eta_grid):
            prior_b = pred_beliefs[e_idx]
            unnorm = [
                prior_b[a] * ((1.0 - eta) if a == val else (eta / (K - 1.0)))
                for a in range(K)
            ]
            Z = math.fsum(sorted(unnorm))
            if Z <= 1e-300:
                rel["hmm_log_ev"][e_idx][unit] = -math.inf
                rel["hmm_beliefs"][e_idx][unit] = [1.0 / K] * K
            else:
                rel["hmm_log_ev"][e_idx][unit] += math.log(Z)
                rel["hmm_beliefs"][e_idx][unit] = [v / Z for v in unnorm]

        # Bounded integer count ledger (exact sufficient statistic when drift_eps == 0)
        cnts = rel["counts"][unit]
        if cnts[val] < MAX_COUNTER_VAL:
            cnts[val] += 1
        rel["last_t"][unit] = self.phys_clock
        return True

    def observe_target(
        self,
        unit: int,
        ctx: int,
        val: int,
        event_id: Optional[int] = None,
    ) -> bool:
        """Record a target R_2 observation; exact 0-delta on duplicate event_id."""
        if event_id is not None:
            if event_id in self.seen_event_ids:
                return False
            self.seen_event_ids.add(event_id)
        cnts = self.r2_counts[unit][ctx]
        if cnts[val] < MAX_COUNTER_VAL:
            cnts[val] += 1
        self.global_target_revealed.add(unit)
        return True

    def base_posterior(self, rel_id: int, unit: int, use_freshness: bool = True) -> List[float]:
        """
        Exact mixture posterior P(R_k(unit)=a | history).
        - When drift_eps > 0 and use_freshness=True: exact mixture of per-eta HMM
          forward beliefs propagated to current phys_clock (never revives stale counts!).
        - When drift_eps == 0 (stationary): exact shared-eta count mixture posterior.
        """
        rel = self.base_relations[rel_id]
        K = rel["K"]
        cnts = rel["counts"][unit]
        if sum(cnts) == 0 and rel["prior_fallback"] is not None:
            fb_rid = rel["prior_fallback"]
            my_coarse = self.relation_map_value(fb_rid, unit)
            if my_coarse is not None:
                agg = [0] * K
                for u2 in range(self.n_units):
                    if sum(rel["counts"][u2]) > 0 and self.relation_map_value(fb_rid, u2) == my_coarse:
                        for c in range(K):
                            agg[c] += rel["counts"][u2][c]
                if sum(agg) > 0:
                    tot = sum(agg)
                    return [(0.75 * (agg[c] / tot) + 0.25 / K) for c in range(K)]
        if self.drift_eps > 0.0 and use_freshness and sum(cnts) > 0:
            dt = max(0, self.phys_clock - rel["last_t"][unit])
            prop_b = self._propagate_hmm_unit(rel, unit, dt)
            log_ws = [rel["hmm_log_ev"][e][unit] for e in range(len(self.eta_grid))]
            Z_w = logsumexp(log_ws)
            if Z_w == -math.inf:
                return [1.0 / K] * K
            ws = [math.exp(lw - Z_w) for lw in log_ws]
            out = [
                math.fsum(sorted(ws[e] * prop_b[e][a] for e in range(len(self.eta_grid))))
                for a in range(K)
            ]
            s_out = math.fsum(sorted(out))
            return [v / s_out for v in out] if s_out > 0 else [1.0 / K] * K
        return unit_color_posterior_mixture(cnts, K, self.eta_grid)

    def should_requery_source_on_collision(self, rel_id: int, unit: int, conf_threshold: float = 0.85) -> bool:
        """Production source-confidence decision rule used in clock & blame checks."""
        post = self.base_posterior(rel_id, unit, use_freshness=True)
        return max(post) < conf_threshold

    def relation_map_value(
        self,
        rel_id: int,
        unit: int,
        rng_tie: Optional[random.Random] = None,
    ) -> Optional[int]:
        """Equivariant MAP value of a base or derived relation at `unit`."""
        if rel_id in self.base_relations:
            rel = self.base_relations[rel_id]
            cnts = rel["counts"][unit]
            if sum(cnts) > 0:
                if self.drift_eps > 0.0:
                    post = self.base_posterior(rel_id, unit, use_freshness=True)
                    return argmax_equivariant(post, rng_tie)
                return argmax_equivariant([float(v) for v in cnts], rng_tie, tol=0.0)
            if rel["prior_fallback"] is not None:
                post = self.base_posterior(rel_id, unit, use_freshness=False)
                return argmax_equivariant(post, rng_tie)
            return None
        if rel_id in self.derived_relations:
            return self.eval_derived_rule(self.derived_relations[rel_id]["rule"], unit)
        return None

    def eval_derived_rule(self, rule: Dict[str, Any], unit: int) -> Optional[int]:
        """
        Pure out-of-sample evaluation of a promoted derived relation at ANY unit
        using ONLY base/earlier relations in M (NEVER target labels!).
        """
        rtype = rule["type"]
        if rtype == "MEET_MERGE":
            rids: Tuple[int, ...] = rule["rids"]
            vals = tuple(self.relation_map_value(r, unit) for r in rids)
            if any(v is None for v in vals):
                return None
            return rule["cell_to_bit"].get(vals, None)
        if rtype == "STRUCT_GRAPH":
            feats = self._graph_unit_features(rule["rid"])
            raw = feats[rule["feat_name"]][unit]
            return rule["val_to_bit"].get(raw, None)
        return None

    def promote_derived_relation(self, rule: Dict[str, Any], K: int = 2) -> int:
        rid = self.next_rel_id
        self.next_rel_id += 1
        self.derived_relations[rid] = {"K": K, "rule": copy.deepcopy(rule)}
        return rid

    def predict_target_from_quotient(
        self,
        class_of_unit: Sequence[Optional[int]],
        K_classes: int,
        unit: int,
        ctx: int,
        rng_tie: Optional[random.Random] = None,
    ) -> Optional[int]:
        """Predict R_2(unit, ctx) using pooled observations of unit's quotient class."""
        c = class_of_unit[unit]
        if c is None or c < 0:
            return None
        agg = [0] * self.M_target
        for u2 in range(self.n_units):
            if class_of_unit[u2] == c:
                for z in range(self.M_target):
                    agg[z] += self.r2_counts[u2][ctx][z]
        if sum(agg) == 0:
            return None
        return argmax_equivariant([float(v) for v in agg], rng_tie, tol=0.0)

    def select_next_blame_query_voi(
        self,
        r1_id: int,
        active_units: Sequence[int],
        cur_map: Sequence[Optional[int]],
        rng_tie: random.Random,
        eta_nom: float = 0.10,
        disagree_bonus: float = 0.25,
    ) -> Tuple[float, int]:
        """
        Production Joint LOO-Bayesian blame-targeting query scorer (inside the unified class!).
        Uses proper uniform 1/M predictive likelihood whenever a class has 0 LOO observations
        for a queried context (fixing the missing-evidence factor-1 bug), and equivariant
        tie-breaking over both class labels and unit traversal order.
        """
        K = self.base_relations[r1_id]["K"]
        M = self.M_target
        W = self.n_contexts
        log_unif_M = -math.log(M)

        class_ctx_cnts = [[[0] * M for _ in range(W)] for _ in range(K)]
        for u in active_units:
            cc = cur_map[u]
            if cc is None:
                continue
            for w in range(W):
                for z in range(M):
                    class_ctx_cnts[cc][w][z] += self.r2_counts[u][w][z]

        full_cls_post = [
            [
                unit_color_posterior_mixture(class_ctx_cnts[c][w], M, self.eta_grid)
                if sum(class_ctx_cnts[c][w]) > 0
                else None
                for w in range(W)
            ]
            for c in range(K)
        ]

        best_voi = -1.0
        best_units: List[int] = []
        for u in active_units:
            if not any(sum(self.r2_counts[u][w]) > 0 for w in range(W)):
                continue
            p_r1 = self.base_posterior(r1_id, u, use_freshness=True)
            log_joint = [math.log(max(p_r1[c], 1e-12)) for c in range(K)]
            uc = cur_map[u]
            for w in range(W):
                rc_uw = self.r2_counts[u][w]
                n_uw = sum(rc_uw)
                if n_uw == 0:
                    continue
                for c in range(K):
                    if c == uc:
                        loo = [class_ctx_cnts[c][w][z] - rc_uw[z] for z in range(M)]
                        p_cls_z = (
                            unit_color_posterior_mixture(loo, M, self.eta_grid)
                            if sum(loo) > 0
                            else None
                        )
                    else:
                        p_cls_z = full_cls_post[c][w]
                    if p_cls_z is None:
                        # Proper uniform predictive distribution 1/M (NEVER likelihood 1!)
                        log_joint[c] += n_uw * log_unif_M
                    else:
                        for z in range(M):
                            cnt_z = rc_uw[z]
                            if cnt_z > 0:
                                p_obs_z = (1.0 - eta_nom) * p_cls_z[z] + eta_nom / M
                                log_joint[c] += cnt_z * math.log(max(p_obs_z, 1e-12))
            Z = logsumexp(log_joint)
            q_joint = [math.exp(v - Z) for v in log_joint]
            h_before = entropy_nats(q_joint)
            exp_h_after = 0.0
            for obs_y in range(K):
                unnorm_post = [
                    q_joint[c] * ((1.0 - eta_nom) if obs_y == c else eta_nom / (K - 1.0))
                    for c in range(K)
                ]
                py = math.fsum(sorted(unnorm_post))
                if py > 1e-15:
                    exp_h_after += py * entropy_nats([v / py for v in unnorm_post])
            voi = h_before - exp_h_after
            q_map = argmax_equivariant(q_joint, rng_tie)
            if uc is not None and q_map is not None and q_map != uc:
                voi += disagree_bonus
            voi_r = round(voi, 10)
            if voi_r > best_voi:
                best_voi = voi_r
                best_units = [u]
            elif voi_r == best_voi:
                best_units.append(u)

        if not best_units:
            return (-1.0, -1)
        return (best_voi, rng_tie.choice(best_units))

    def memory_bytes(self, include_caches: bool = True) -> int:
        tot = (
            approx_memory_bytes(self.base_relations)
            + approx_memory_bytes(self.derived_relations)
            + approx_memory_bytes(self.r2_counts)
            + approx_memory_bytes(self.global_target_revealed)
            + approx_memory_bytes(self.seen_event_ids)
        )
        if include_caches:
            tot += approx_memory_bytes(self._graph_feat_cache)
        return tot

    # -------------------------------------------------------------------------
    # Label-Equivariant 3-Primitive Binding Grammar G(M)
    # -------------------------------------------------------------------------
    def _graph_unit_features(self, rid: int) -> Dict[str, List[Any]]:
        """
        Strictly entity- and color-renaming-invariant graph features for base relation `rid`:
          - Undirected: monochrome triangle existence `tri_dir` (`exists z`) and unordered
            endpoint same-color degree equality `deg_eq` (`int(dx == dy)`).
          - Directed: adds reciprocity `sym` (`R(x,y)==R(y,x)`) and signed `deg_ord`.
        Zero color names, zero entity IDs, zero arbitrary thresholds.
        """
        assert self.graph_n_vertices is not None and self.unit_to_edge is not None
        rel = self.base_relations[rid]
        # Effective MAP vector snapshot (automatically captures fallback dependencies too!)
        map_vec = tuple(self.relation_map_value(rid, u_idx) for u_idx in range(len(self.unit_to_edge)))
        cache_key = (rid, self.undirected_graph, map_vec)
        cached = self._graph_feat_cache.get(cache_key)
        if cached is not None:
            return cached

        n_v = self.graph_n_vertices
        edge_map: Dict[Tuple[int, int], Optional[int]] = {}
        for u_idx, (x, y) in enumerate(self.unit_to_edge):
            mv = map_vec[u_idx]
            edge_map[(x, y)] = mv
            if self.undirected_graph:
                edge_map[(y, x)] = mv

        deg_same_out: Dict[Tuple[int, int], int] = defaultdict(int)
        for (x, y), c in edge_map.items():
            if c is not None and x != y:
                deg_same_out[(x, c)] += 1

        feats: Dict[str, List[Any]] = {
            "tri_dir": [],
            "deg_eq": [],
        }
        if not self.undirected_graph:
            feats["sym"] = []
            feats["deg_ord"] = []

        for u_idx, (x, y) in enumerate(self.unit_to_edge):
            c = map_vec[u_idx]
            tri = 0
            if c is not None:
                for z in range(n_v):
                    if z != x and z != y:
                        if edge_map.get((x, z)) == c and edge_map.get((z, y)) == c:
                            tri = 1
                            break
            feats["tri_dir"].append(tri)
            if c is None:
                feats["deg_eq"].append(None)
                if not self.undirected_graph:
                    feats["sym"].append(None)
                    feats["deg_ord"].append(None)
            else:
                dx = deg_same_out[(x, c)]
                dy = deg_same_out[(y, c)]
                feats["deg_eq"].append(1 if dx == dy else 0)
                if not self.undirected_graph:
                    feats["sym"].append(1 if edge_map.get((y, x)) == c else 0)
                    feats["deg_ord"].append(-1 if dx < dy else (1 if dx > dy else 0))

        self._graph_feat_cache[cache_key] = feats
        return feats

    def _enumerate_binary_coarsenings(
        self,
        cell_to_units: Dict[Any, List[int]],
    ) -> List[Tuple[frozenset[Any], frozenset[Any]]]:
        """All non-trivial 2-way merges of cells (unordered pairs of cell-sets)."""
        cells = list(cell_to_units.keys())
        b = len(cells)
        if b < 2 or b > 8:
            return []
        out: List[Tuple[frozenset[Any], frozenset[Any]]] = []
        first = cells[0]
        rest = cells[1:]
        for mask in range(1, 1 << (b - 1)):
            g0 = {first}
            g1 = set()
            for i, cell in enumerate(rest):
                if (mask >> i) & 1:
                    g1.add(cell)
                else:
                    g0.add(cell)
            out.append((frozenset(g0), frozenset(g1)))
        return out

    def _score_binary_split_on_discovery(
        self,
        b0_units: Sequence[int],
        b1_units: Sequence[int],
        disc_units: set[int],
        dropped_obs_count: int = 0,
    ) -> Tuple[float, List[Tuple[int, int]]]:
        """
        Score a binary split (B0, B1) strictly on discovery observations (units in disc_units)
        on COMMON SUPPORT (scoring any unmapped discovery observations under uniform 1/M).
        Completely symmetric under B0 <-> B1 and output color permutations.
        """
        M = self.M_target
        block_lists: List[List[int]] = []
        preds_per_ctx: List[Tuple[int, int]] = []
        for w in range(self.n_contexts):
            c0 = [0] * M
            c1 = [0] * M
            for u in b0_units:
                if u in disc_units:
                    for z in range(M):
                        c0[z] += self.r2_counts[u][w][z]
            for u in b1_units:
                if u in disc_units:
                    for z in range(M):
                        c1[z] += self.r2_counts[u][w][z]
            block_lists.append(c0)
            block_lists.append(c1)
            y0 = argmax_equivariant([float(v) for v in c0], None, tol=0.0) if sum(c0) > 0 else None
            y1 = argmax_equivariant([float(v) for v in c1], None, tol=0.0) if sum(c1) > 0 else None
            preds_per_ctx.append((y0 if y0 is not None else -1, y1 if y1 is not None else -1))
        ll = partition_mixture_loglik(block_lists, M, self.eta_grid, dropped_obs_count=dropped_obs_count)
        return (ll, preds_per_ctx)

    def discover_best_candidate(
        self,
        class_units: Sequence[int],
        disc_units: set[int],
        primary_rel_id: int,
        max_meet_arity: int = 2,
        include_graph_tri: bool = True,
        include_deg_only: bool = False,
        rng_tie: Optional[random.Random] = None,
        tie_priority_fn: Optional[Callable[[Dict[str, Any]], float]] = None,
    ) -> Tuple[Optional[Dict[str, Any]], int]:
        """
        Phase A (Discovery): Enumerate label-equivariant candidate binary splits of
        `class_units` from learned M, score on COMMON SUPPORT across all `disc_units`
        in `class_units` (imputing missing/None discovery observations under uniform 1/M
        to place partial- and full-coverage candidates on a common likelihood scale),
        and freeze ONE candidate.
        """
        M = self.M_target
        class_set = set(class_units)
        disc_in_class = disc_units & class_set

        unsplit_lists: List[List[int]] = []
        total_disc_obs = 0
        for w in range(self.n_contexts):
            c_all = [0] * M
            for u in disc_in_class:
                for z in range(M):
                    c_all[z] += self.r2_counts[u][w][z]
            total_disc_obs += sum(c_all)
            unsplit_lists.append(c_all)
        ll_unsplit = partition_mixture_loglik(unsplit_lists, M, self.eta_grid)

        candidates: List[Dict[str, Any]] = []
        n_eval = 0

        def add_from_cell_map(
            template_key: Tuple[Any, ...],
            arity_pen: int,
            cell_of: Dict[int, Any],
            rule_builder: Callable[[frozenset[Any], frozenset[Any]], Dict[str, Any]],
        ) -> None:
            nonlocal n_eval
            cell_to_units: Dict[Any, List[int]] = defaultdict(list)
            mapped_disc_obs = 0
            for u in class_set:
                cval = cell_of.get(u)
                if cval is not None:
                    cell_to_units[cval].append(u)
                    if u in disc_in_class:
                        mapped_disc_obs += sum(sum(self.r2_counts[u][w]) for w in range(self.n_contexts))
            if len(cell_to_units) < 2:
                return
            dropped_obs = total_disc_obs - mapped_disc_obs
            coarsenings = self._enumerate_binary_coarsenings(cell_to_units)
            for g0, g1 in coarsenings:
                b0 = [u for c in g0 for u in cell_to_units[c]]
                b1 = [u for c in g1 for u in cell_to_units[c]]
                if not b0 or not b1:
                    continue
                n_eval += 1
                ll, preds = self._score_binary_split_on_discovery(
                    b0, b1, disc_in_class, dropped_obs_count=dropped_obs
                )
                has_contrast = any(y0 >= 0 and y1 >= 0 and y0 != y1 for (y0, y1) in preds)
                if not has_contrast:
                    continue
                pen = 0.35 * (len(cell_to_units) - 2) + 0.25 * (arity_pen - 1)
                score = ll - ll_unsplit - pen
                bal = min(len(b0), len(b1))
                candidates.append({
                    "score": round(score, 10),
                    "ll_gain": round(ll - ll_unsplit, 10),
                    "bal": bal,
                    "arity": arity_pen,
                    "template_key": template_key,
                    "b0": frozenset(b0),
                    "b1": frozenset(b1),
                    "preds": preds,
                    "rule": rule_builder(g0, g1),
                })

        # 1. Single-relation graph primitives on primary_rel_id
        if self.graph_n_vertices is not None and primary_rel_id in self.base_relations:
            gfeats = self._graph_unit_features(primary_rel_id)
            if include_deg_only:
                feat_names = ["deg_eq"] if self.undirected_graph else ["deg_eq", "deg_ord"]
            else:
                feat_names = ["deg_eq"] if self.undirected_graph else ["sym", "deg_eq", "deg_ord"]
                if include_graph_tri:
                    feat_names.append("tri_dir")
            for fn in feat_names:
                cell_of = {u: gfeats[fn][u] for u in class_set}
                add_from_cell_map(
                    template_key=("GRAPH", primary_rel_id, fn),
                    arity_pen=1,
                    cell_of=cell_of,
                    rule_builder=lambda g0, g1, rid=primary_rel_id, f_n=fn: {
                        "type": "STRUCT_GRAPH",
                        "rid": rid,
                        "feat_name": f_n,
                        "val_to_bit": {**{v: 0 for v in g0}, **{v: 1 for v in g1}},
                    },
                )

        # 2. Cross-relation partition meets over all other relations in M
        if not include_deg_only:
            other_rids = sorted(
                r for r in list(self.base_relations.keys()) + list(self.derived_relations.keys())
                if r != primary_rel_id
            )
            for arity in range(1, min(max_meet_arity, len(other_rids)) + 1):
                for combo in itertools.combinations(other_rids, arity):
                    cell_of_m: Dict[int, Any] = {}
                    for u in class_set:
                        vals = tuple(self.relation_map_value(r, u) for r in combo)
                        if all(v is not None for v in vals):
                            cell_of_m[u] = vals
                    add_from_cell_map(
                        template_key=("MEET", combo),
                        arity_pen=arity,
                        cell_of=cell_of_m,
                        rule_builder=lambda g0, g1, c_ids=combo: {
                            "type": "MEET_MERGE",
                            "rids": c_ids,
                            "cell_to_bit": {**{v: 0 for v in g0}, **{v: 1 for v in g1}},
                        },
                    )

        if not candidates:
            return (None, n_eval)

        best_rank = max((c["score"], -c["arity"], c["bal"]) for c in candidates)
        if best_rank[0] <= 0.15:
            return (None, n_eval)
        tied = [c for c in candidates if (c["score"], -c["arity"], c["bal"]) == best_rank]
        tied.sort(key=lambda c: c["template_key"])
        min_tk = tied[0]["template_key"]
        tied = [c for c in tied if c["template_key"] == min_tk]
        uniq_parts = {frozenset((c["b0"], c["b1"])) for c in tied}
        if len(uniq_parts) == 1:
            return (tied[0], n_eval)
        if tie_priority_fn is not None:
            tied.sort(key=tie_priority_fn)
            return (tied[0], n_eval)
        if rng_tie is not None:
            return (rng_tie.choice(tied), n_eval)
        return (None, n_eval)

    def certify_proposal_global_fresh(
        self,
        proposal: Dict[str, Any],
        class_units: Sequence[int],
        query_r2_fn: Callable[[int, int], int],
        rng_cert: random.Random,
        max_pairs: int = 18,
        ctxs_per_pair: int = 1,
        unit_priority: Optional[Dict[int, float]] = None,
    ) -> Dict[str, Any]:
        """
        Production Phase B (Certification) implementing Repaired Theorem 51.3:
          - Geometric lifetime spending A_j = 3^j / (2 * alpha_lifetime) -> sum 1/A_j = alpha.
          - Unconditionally enforces global target-freshness (ALWAYS excludes global_target_revealed,
            deduplicates units, and raises ValueError if blocks b0 & b1 overlap).
          - Optional `unit_priority` supports transported coupling in equivariance verification.
        """
        b0_set = proposal["b0"]
        b1_set = proposal["b1"]
        if not b0_set.isdisjoint(b1_set):
            raise ValueError("Proposal blocks b0 and b1 must be disjoint")

        self.proposal_count += 1
        j = self.proposal_count
        threshold_A = (3 ** j) / (2.0 * self.alpha_lifetime)

        preds: List[Tuple[int, int]] = proposal["preds"]
        contrast_ctxs = [w for w, (y0, y1) in enumerate(preds) if y0 >= 0 and y1 >= 0 and y0 != y1]
        if not contrast_ctxs:
            return {
                "certified": False,
                "e_val": 1.0,
                "max_e": 1.0,
                "threshold": threshold_A,
                "j_slot": j,
                "n_pairs": 0,
                "n_discordant": 0,
                "queries_used": 0,
                "pair_records": [],
            }

        # Deduplicate and unconditionally enforce global target-freshness
        pool = [u for u in dict.fromkeys(class_units) if u not in self.global_target_revealed]

        u0_list = [u for u in pool if u in b0_set]
        u1_list = [u for u in pool if u in b1_set]
        if unit_priority is not None:
            u0_list.sort(key=lambda u: unit_priority[u])
            u1_list.sort(key=lambda u: unit_priority[u])
        else:
            rng_cert.shuffle(u0_list)
            rng_cert.shuffle(u1_list)

        n_avail = min(len(u0_list), len(u1_list), max_pairs)
        signs: List[int] = []
        pair_records: List[Tuple[int, int, int]] = []
        queries_used = 0
        certified = False
        max_e = 1.0

        for t in range(n_avail):
            q0 = u0_list[t]
            q1 = u1_list[t]
            chosen_ctxs = [contrast_ctxs[(t * ctxs_per_pair + r) % len(contrast_ctxs)] for r in range(ctxs_per_pair)]
            score_t = 0
            for w in chosen_ctxs:
                y0, y1 = preds[w]
                z0 = query_r2_fn(q0, w)
                z1 = query_r2_fn(q1, w)
                self.observe_target(q0, w, z0)
                self.observe_target(q1, w, z1)
                queries_used += 2
                score_t += (int(z0 == y0) + int(z1 == y1)) - (int(z0 == y1) + int(z1 == y0))
            sgn = 1 if score_t > 0 else (-1 if score_t < 0 else 0)
            signs.append(sgn)
            pair_records.append((q0, q1, sgn))
            ev = paired_sign_evalue(signs)
            if ev > max_e:
                max_e = ev
            if ev >= threshold_A:
                certified = True
                break

        return {
            "certified": certified,
            "e_val": paired_sign_evalue(signs),
            "max_e": max_e,
            "threshold": threshold_A,
            "j_slot": j,
            "n_pairs": len(signs),
            "n_discordant": sum(1 for s in signs if s != 0),
            "queries_used": queries_used,
            "pair_records": pair_records,
        }


# =============================================================================
# 2. MODULE 1: EXACT FRACTION & COMBINATORIAL FINITE FIXTURES
# =============================================================================

def _depol_F(z: int, u: int, M: int, eta: F) -> F:
    return (F(1) - eta) if z == u else (eta / F(M - 1))


def _s4_edge_group() -> List[Tuple[int, ...]]:
    edges = [(0, 1), (0, 2), (0, 3), (1, 2), (1, 3), (2, 3)]
    e2i = {e: idx for idx, e in enumerate(edges)}
    return [
        tuple(e2i[tuple(sorted((p[u], p[v])))] for (u, v) in edges)
        for p in itertools.permutations(range(4))
    ]


def run_module_1() -> None:
    print("=" * 78)
    print("MODULE 1: EXACT FRACTION & COMBINATORIAL FINITE FIXTURES (THEOREMS 51.1-51.3)")
    print("=" * 78)

    # -------------------------------------------------------------------------
    # [1A] Theorem 51.1: Common-Kernel Blame, Shared-Noise Escape & Unknown-eta Mixture
    # -------------------------------------------------------------------------
    print("\n[1A] Theorem 51.1 — Common-Kernel Blame, Shared-Noise Escape & Unknown-eta Mixture")

    # 1A-1: Exact Hallway Letter 051 §4 gift reproduction
    H_new = ((0, 0, 1), (0, 1, 1))
    H_old = ((0, 1, 1), (0, 1, 1))
    assert ((H_new[0][0], H_new[0][2]), H_new[1]) == ((H_old[0][0], H_old[0][2]), H_old[1])
    gift_rows = []
    for eta in (F(0), F(1, 10), F(1, 2)):
        p = (_depol_F(0, H_new[0][1], 2, eta), _depol_F(1, H_new[0][1], 2, eta))
        q = (_depol_F(0, H_old[0][1], 2, eta), _depol_F(1, H_old[0][1], 2, eta))
        tv = sum(abs(a - b) for a, b in zip(p, q)) / F(2)
        acc = (F(1) + tv) / F(2)
        assert acc == F(1) - eta
        gift_rows.append(f"eta={eta}: TV={tv}, acc={acc}")
    print("  1A-1 Hallway §4 Gift (common-kernel R2-only TV=0): " + " | ".join(gift_rows))

    # 1A-2: Noisy-past lock-in under genuinely RESPONSE-ADAPTIVE R2 policy vs fresh R1 re-queries
    eta1, eta2 = F(1, 10), F(1, 10)
    p_d1 = {y1: _depol_F(y1, 0, 2, eta1) for y1 in (0, 1)}
    q_d1 = {y1: _depol_F(y1, 1, 2, eta1) for y1 in (0, 1)}
    tv_d1 = sum(abs(p_d1[y] - q_d1[y]) for y in (0, 1)) / F(2)
    assert tv_d1 == F(4, 5)
    r2_common = (0, 1, 1)  # on (a, b, c)
    tv_r2_list = []
    for T2 in (1, 2, 3):
        tv_joint = F(0)
        for y1 in (0, 1):
            for seq2 in itertools.product((0, 1), repeat=T2):
                k_prod = F(1)
                prev_z = y1
                for z in seq2:
                    # Response-adaptive: query a (val 0) if previous observed bit == 0 else b (val 1)
                    q_loc = 0 if prev_z == 0 else 1
                    k_prod *= _depol_F(z, r2_common[q_loc], 2, eta2)
                    prev_z = z
                tv_joint += abs(p_d1[y1] * k_prod - q_d1[y1] * k_prod)
        tv_joint /= F(2)
        assert tv_joint == tv_d1
        tv_r2_list.append(f"T2={T2}: TV={tv_joint}")
    tv_req_list = []
    for k in (1, 2, 3):
        tv_k = sum(
            abs(
                math.prod([_depol_F(z, 0, 2, eta1) for z in seq], start=F(1))
                - math.prod([_depol_F(z, 1, 2, eta1) for z in seq], start=F(1))
            )
            for seq in itertools.product((0, 1), repeat=1 + k)
        ) / F(2)
        tv_req_list.append(f"k={k}: TV={tv_k} ({float(tv_k):.5f})")
    print("  1A-2 Noisy-past lock-in (response-adaptive R2): " + ", ".join(tv_r2_list))
    print("       Fresh R1(b) re-queries (+d1):            " + ", ".join(tv_req_list))

    # 1A-3: Theorem 51.1(a') Shared-Unknown-eta Escape Counterexample (gpt-6.2-sol)
    # Unequal-prior Bayes accuracy strictly rises while equal-prior TV stays 3/4!
    etas_ce = (F(0), F(1, 4))
    p_d1_0_H0 = sum(F(1, 2) * _depol_F(0, 0, 2, e) for e in etas_ce)
    p_d1_0_H1 = sum(F(1, 2) * _depol_F(0, 1, 2, e) for e in etas_ce)
    post_q_H0 = (F(1, 2) * _depol_F(0, 0, 2, F(1, 4))) / p_d1_0_H0
    post_q_H1 = (F(1, 2) * _depol_F(0, 1, 2, F(1, 4))) / p_d1_0_H1
    p_d2_1_H0 = post_q_H0 * F(1, 4)
    p_d2_1_H1 = post_q_H1 * F(1, 4)
    assert p_d2_1_H0 == F(3, 28) and p_d2_1_H1 == F(1, 4)
    pi0, pi1 = F(1, 5), F(4, 5)
    acc_d1 = sum(
        max(
            pi0 * sum(F(1, 2) * _depol_F(d1, 0, 2, e) for e in etas_ce),
            pi1 * sum(F(1, 2) * _depol_F(d1, 1, 2, e) for e in etas_ce),
        )
        for d1 in (0, 1)
    )
    acc_d1d2 = sum(
        max(
            pi0 * sum(F(1, 2) * _depol_F(d1, 0, 2, e) * _depol_F(d2, 0, 2, e) for e in etas_ce),
            pi1 * sum(F(1, 2) * _depol_F(d1, 1, 2, e) * _depol_F(d2, 0, 2, e) for e in etas_ce),
        )
        for d1 in (0, 1)
        for d2 in (0, 1)
    )
    tv_ce_d1 = sum(
        abs(sum(F(1, 2) * _depol_F(d1, 0, 2, e) for e in etas_ce) - sum(F(1, 2) * _depol_F(d1, 1, 2, e) for e in etas_ce))
        for d1 in (0, 1)
    ) / F(2)
    tv_ce_d1d2 = sum(
        abs(
            sum(F(1, 2) * _depol_F(d1, 0, 2, e) * _depol_F(d2, 0, 2, e) for e in etas_ce)
            - sum(F(1, 2) * _depol_F(d1, 1, 2, e) * _depol_F(d2, 0, 2, e) for e in etas_ce)
        )
        for d1 in (0, 1)
        for d2 in (0, 1)
    ) / F(2)
    assert acc_d1 == F(7, 8) and acc_d1d2 == F(141, 160) and acc_d1d2 > acc_d1
    assert tv_ce_d1 == F(3, 4) and tv_ce_d1d2 == F(3, 4)  # Equal-prior TV unchanged!
    print(
        f"  1A-3 Thm 51.1(a') Shared-eta escape: P(d2=1|H0,d1=0)={p_d2_1_H0} != {p_d2_1_H1}=P(d2=1|H1,d1=0); "
        f"prior(4/5) Bayes acc {acc_d1}->{acc_d1d2} (+{acc_d1d2 - acc_d1}); equal-prior TV stays {tv_ce_d1}"
    )

    # 1A-4: Unknown-eta Mixture Marginal Likelihood (Theorem 51.1(b))
    mu_grid = (F(0), F(1, 20), F(1, 10), F(1, 5))
    s4 = _s4_edge_group()
    stab = [g for g in s4 if (g[0], g[0]) == (0, 0)]
    fix_set = [z for z in range(6) if all(g[z] == z for g in stab)]
    trans_11 = [g for g in s4 if (g[0], g[0]) == (1, 1)]
    s_canon, s_alt = trans_11[0], trans_11[-1]
    assert s_canon != s_alt
    p_canon = sum(
        sum(_depol_F(0, a, 6, e) * _depol_F(s_canon[0], s_canon[a], 6, e) for a in fix_set) / F(len(fix_set))
        for e in mu_grid
    ) / F(len(mu_grid))
    p_alt = sum(
        sum(_depol_F(0, a, 6, e) * _depol_F(s_canon[0], s_alt[a], 6, e) for a in fix_set) / F(len(fix_set))
        for e in mu_grid
    ) / F(len(mu_grid))
    assert p_canon - p_alt == F(0)

    mix_checks = []
    for M in (2, 4, 6):
        deltas = [F(1) - F(M) * e / F(M - 1) for e in mu_grid]
        e_d2 = sum(d * d for d in deltas) / F(len(mu_grid))
        p_ag_ord = sum(((F(1) - e) ** 2 + F(M - 1) * (e / F(M - 1)) ** 2) / F(M) for e in mu_grid) / F(len(mu_grid))
        p_dis_ord = sum((F(2) * (F(1) - e) * (e / F(M - 1)) + F(M - 2) * (e / F(M - 1)) ** 2) / F(M) for e in mu_grid) / F(len(mu_grid))
        assert p_ag_ord - p_dis_ord == e_d2 / F(M)
        assert M * p_ag_ord - F(1, M) == (F(1) - F(1, M)) * e_d2
        mix_checks.append(f"M={M}: ord_diff={p_ag_ord - p_dis_ord}")
    e_d = sum(F(1) - F(6) * e / F(5) for e in mu_grid) / F(len(mu_grid))
    p_in = sum(sum(_depol_F(fix_set[0], a, 6, e) for a in fix_set) / F(2) for e in mu_grid) / F(len(mu_grid))
    out_sym = [z for z in range(6) if z not in fix_set][0]
    p_out = sum(sum(_depol_F(out_sym, a, 6, e) for a in fix_set) / F(2) for e in mu_grid) / F(len(mu_grid))
    assert p_in - F(1, 6) == (F(1, 2) - F(1, 6)) * e_d > 0 and p_out - F(1, 6) == -F(1, 6) * e_d < 0
    bf_sum = F(0)
    kl_0_mu = 0.0
    for z1 in range(3):
        for z2 in range(3):
            pmu = sum(sum(_depol_F(z1, a, 3, e) * _depol_F(z2, a, 3, e) for a in range(3)) / F(3) for e in mu_grid) / F(len(mu_grid))
            p0 = F(1, 9)
            bf_sum += p0 * (pmu / p0)
            kl_0_mu += float(p0) * math.log(float(p0 / pmu))
    assert bf_sum == F(1) and kl_0_mu > 0.0
    mu_cross = (F(1, 4), F(3, 4))
    e_d_cross = sum(F(1) - F(2) * e for e in mu_cross) / F(2)
    e_d2_cross = sum((F(1) - F(2) * e) ** 2 for e in mu_cross) / F(2)
    assert e_d_cross == F(0) and e_d2_cross == F(1, 4)

    # 1A-5: Non-vacuous exact transcript-law TV between H_old and H_codrift
    # World H_old: R1_past=(0,1,1), R1_now=(0,1,1), R2=(0,1,1)
    # World H_codrift: R1_past=(0,0,1), R1_now=(0,1,1), R2=(0,1,1)
    # Observable interface: past queries on {a, c} + current queries on R1_now(b) and R2(b) at eta=1/10.
    w_old = {"r1_past": (0, 1, 1), "r1_now": (0, 1, 1), "r2": (0, 1, 1)}
    w_cod = {"r1_past": (0, 0, 1), "r1_now": (0, 1, 1), "r2": (0, 1, 1)}
    tv_cod = F(0)
    for za_p, zc_p, zb_now, zb_r2 in itertools.product((0, 1), repeat=4):
        p_o = _depol_F(za_p, w_old["r1_past"][0], 2, eta1) * _depol_F(zc_p, w_old["r1_past"][2], 2, eta1) * _depol_F(zb_now, w_old["r1_now"][1], 2, eta1) * _depol_F(zb_r2, w_old["r2"][1], 2, eta2)
        p_c = _depol_F(za_p, w_cod["r1_past"][0], 2, eta1) * _depol_F(zc_p, w_cod["r1_past"][2], 2, eta1) * _depol_F(zb_now, w_cod["r1_now"][1], 2, eta1) * _depol_F(zb_r2, w_cod["r2"][1], 2, eta2)
        tv_cod += abs(p_o - p_c)
    tv_cod /= F(2)
    assert tv_cod == F(0)
    print(f"  1A-4 Unknown-eta Mixture: S4 gauge diff={p_canon - p_alt}; " + ", ".join(mix_checks))
    print(f"       Stab(M=6,r=2): in={p_in} > 1/6 > out={p_out}; Fixed-Null(M=3,n=2) E_H0[BF]={bf_sum}, E_H0[log BF]={-kl_0_mu:.6f}")
    print(f"       Flip-crossing CE (M=2, 1/4 & 3/4): E[delta]={e_d_cross}, shared E[delta^2]={e_d2_cross}, indep (E[delta])^2={e_d_cross**2}")
    print(f"  1A-5 Co-drift vs OldError (exact 4-query joint transcript law over past {{a,c}} + R1_now(b) + R2(b)): TV={tv_cod}")

    # -------------------------------------------------------------------------
    # [1B] Theorem 51.2: Full-State Stabilizer Orbit Bound, PRODUCTION Graph Signature, Synergy
    # -------------------------------------------------------------------------
    print("\n[1B] Theorem 51.2 — Stabilizer Orbit Bound, Production Graph Grammar & Synergy")
    for corner in range(3):
        assert sum(F(1) if corner == y else F(0) for y in (0, 0, 1)) / F(3) <= F(2, 3)
    for corner in range(4):
        assert sum(F(1) if corner == y else F(0) for y in (0, 1)) / F(2) <= F(1, 2)

    # Test the ACTUAL PRODUCTION `_graph_unit_features` on G1=2*K3 U C6 and G2=2*C4 U C8!
    def eval_prod_graph_feats(n_v: int, pos_edges_a: List[Tuple[int, int]], pos_edges_b: List[Tuple[int, int]]) -> Tuple[set, set, set, set]:
        all_e = [(i, j) for i in range(n_v) for j in range(i + 1, n_v)]
        set_a = {tuple(sorted(e)) for e in pos_edges_a}
        set_b = {tuple(sorted(e)) for e in pos_edges_b}
        obs = LivingQuotientObserver(len(all_e), 2, 4, graph_n_vertices=n_v, unit_to_edge=all_e, undirected_graph=True)
        rid = obs.register_base_relation(2)
        for idx, e in enumerate(all_e):
            obs.base_relations[rid]["counts"][idx][1 if (e in set_a or e in set_b) else 0] = 10
        gf = obs._graph_unit_features(rid)
        deg_a = {gf["deg_eq"][idx] for idx, e in enumerate(all_e) if e in set_a}
        deg_b = {gf["deg_eq"][idx] for idx, e in enumerate(all_e) if e in set_b}
        sig_a = {(gf["deg_eq"][idx], gf["tri_dir"][idx]) for idx, e in enumerate(all_e) if e in set_a}
        sig_b = {(gf["deg_eq"][idx], gf["tri_dir"][idx]) for idx, e in enumerate(all_e) if e in set_b}
        return (deg_a, deg_b, sig_a, sig_b)

    g1_k3 = [(0, 1), (1, 2), (2, 0), (3, 4), (4, 5), (5, 3)]
    g1_c6 = [(6, 7), (7, 8), (8, 9), (9, 10), (10, 11), (11, 6)]
    d1a, d1b, s1a, s1b = eval_prod_graph_feats(12, g1_k3, g1_c6)
    assert d1a == d1b == {1} and s1a.isdisjoint(s1b)

    g2_c4 = [(0, 1), (1, 2), (2, 3), (3, 0), (4, 5), (5, 6), (6, 7), (7, 4)]
    g2_c8 = [(8, 9), (9, 10), (10, 11), (11, 12), (12, 13), (13, 14), (14, 15), (15, 8)]
    d2a, d2b, s2a, s2b = eval_prod_graph_feats(16, g2_c4, g2_c8)
    assert d2a == d2b == {1} and s2a == s2b

    def mi_bits(joint: Dict[Tuple[Any, Any], F]) -> float:
        px: Dict[Any, F] = defaultdict(F)
        py: Dict[Any, F] = defaultdict(F)
        for (x, y), p in joint.items():
            px[x] += p
            py[y] += p
        return math.fsum(float(p) * math.log2(float(p / (px[x] * py[y]))) for (x, y), p in joint.items() if p > 0)

    xor_p: Dict[Tuple[int, int], F] = defaultdict(F)
    and_p: Dict[Tuple[int, int], F] = defaultdict(F)
    xor_pq: Dict[Tuple[Tuple[int, int], int], F] = {}
    for p in (0, 1):
        for q in (0, 1):
            xor_p[(p, p ^ q)] += F(1, 4)
            and_p[(p, p & q)] += F(1, 4)
            xor_pq[((p, q), p ^ q)] = F(1, 4)
    mi_xp, mi_xpq, mi_ap = mi_bits(xor_p), mi_bits(xor_pq), mi_bits(and_p)
    assert abs(mi_xp) < 1e-15 and abs(mi_xpq - 1.0) < 1e-15
    print("  1B-1 Orbit ceilings (full-state stabilizer fixing context & outputs): 3-pt (0,0,1) <= 2/3, 2-pt (0,1) <= 1/2")
    print(f"  1B-2 Production `_graph_unit_features` hierarchy: 2K3 vs C6 deg_eq=collapsed, full=100% separated; 2C4 vs C8 full=collapsed ({s2a == s2b})")
    print(f"  1B-3 Synergy exact MI: XOR I(Y;P)={mi_xp:.4f}b, I(Y;P,Q)={mi_xpq:.4f}b; AND I(Y;P)={mi_ap:.4f}b (unsplit majority=75.0%)")

    # -------------------------------------------------------------------------
    # [1C] Theorem 51.3: Conditional Martingale Balance, Reuse CE & Exact First-Passage Power
    # -------------------------------------------------------------------------
    print("\n[1C] Theorem 51.3 — Conditional Sign Balance, Reuse Counterexample & First-Passage Power")
    lams_F = (F(1, 2), F(3, 4))
    for split_name, multiset in [("balanced_3_3", (0, 0, 0, 1, 1, 1)), ("unbalanced_2_4", (0, 0, 1, 1, 1, 1))]:
        perms = list(set(itertools.permutations(multiset)))
        w_perm = F(1, len(perms))
        for eta in (F(0), F(1, 10)):
            def obs_dist(true_y: int) -> List[Tuple[int, F]]:
                if eta == 0:
                    return [(true_y, F(1))]
                return [(true_y, F(1) - eta), (1 - true_y, eta / F(3)), (2, F(2) * eta / F(3))]

            exp_e = F(0)
            exp_naive = F(0)
            # Conditional sign balance ledgers for EVERY reachable pre-pair history!
            step1_pos: Dict[Any, F] = defaultdict(F)
            step1_neg: Dict[Any, F] = defaultdict(F)
            step2_pos: Dict[Any, F] = defaultdict(F)
            step2_neg: Dict[Any, F] = defaultdict(F)

            for labels in perms:
                for z0, p0 in obs_dist(labels[0]):
                    sec = 1 if z0 == 0 else 2
                    for z_sec, p_sec in obs_dist(labels[sec]):
                        rem = [u for u in range(6) if u not in (0, sec)]
                        if z0 == z_sec:
                            b0, b1 = (rem[0], rem[2]), (rem[1], rem[3])
                            pred0, pred1 = 0, 1
                        else:
                            b0, b1 = (rem[0], rem[1]), (rem[2], rem[3])
                            pred0, pred1 = 1, 0
                        p_pref = w_perm * p0 * p_sec
                        h1 = (z0, z_sec)
                        for za0, pa0 in obs_dist(labels[b0[0]]):
                            for zb0, pb0 in obs_dist(labels[b1[0]]):
                                s1 = (int(za0 == pred0) + int(zb0 == pred1)) - (int(za0 == pred1) + int(zb0 == pred0))
                                sgn1 = 1 if s1 > 0 else (-1 if s1 < 0 else 0)
                                p_s1 = p_pref * pa0 * pb0
                                if sgn1 > 0:
                                    step1_pos[h1] += p_s1
                                elif sgn1 < 0:
                                    step1_neg[h1] += p_s1
                                h2 = (z0, z_sec, za0, zb0)
                                for za1, pa1 in obs_dist(labels[b0[1]]):
                                    for zb1, pb1 in obs_dist(labels[b1[1]]):
                                        s2 = (int(za1 == pred0) + int(zb1 == pred1)) - (int(za1 == pred1) + int(zb1 == pred0))
                                        sgn2 = 1 if s2 > 0 else (-1 if s2 < 0 else 0)
                                        prob = p_s1 * pa1 * pb1
                                        if sgn2 > 0:
                                            step2_pos[h2] += prob
                                        elif sgn2 < 0:
                                            step2_neg[h2] += prob
                                        ev = sum((F(1) + lam * sgn1) * (F(1) + lam * sgn2) for lam in lams_F) / F(len(lams_F))
                                        exp_e += prob * ev
                                        nf = F(1)
                                        for zz in (za0, zb0, za1, zb1):
                                            nf *= F(2) if zz == 1 else F(2, 3)
                                        exp_naive += prob * nf
            # Assert exact conditional Rademacher(1/2) balance at EVERY reachable pre-pair history!
            for h in set(step1_pos) | set(step1_neg):
                assert step1_pos[h] == step1_neg[h], f"Step-1 imbalance at {h}"
            for h in set(step2_pos) | set(step2_neg):
                assert step2_pos[h] == step2_neg[h], f"Step-2 imbalance at {h}"
            assert exp_e == F(1)
            print(
                f"  1C-1 Adaptive Phase-A+B ({split_name}, eta={eta}): "
                f"all reachable histories exact P(+|!=0)=1/2 ({len(step1_pos)} h1, {len(step2_pos)} h2) & "
                f"E_H0[E_pair]={exp_e}; Naive(1/4) E_H0={float(exp_naive):.4f}"
            )

    # 1C-2: Sequential cert-reuse counterexample (both lam=1 & production BET_LAMBDAS at A2=90!)
    p_reuse_lam1 = F(1) - sum(F(math.comb(72, k)) * (F(1, 4) ** k) * (F(3, 4) ** (72 - k)) for k in range(7))
    # Under production BET_LAMBDAS, find exact minimum consecutive +1 signs to cross A2=90
    k_need_prod = next(k for k in range(1, 20) if paired_sign_evalue([1] * k) >= 90.0)
    p_reuse_prod = F(1) - sum(F(math.comb(72, k)) * (F(1, 4) ** k) * (F(3, 4) ** (72 - k)) for k in range(k_need_prod))
    print(
        f"  1C-2 Sequential cert-reuse CE (gpt-6.2-sol, 72 pairs, eta=0): "
        f"lam=1 (k>=7, A2=120) -> {100*float(p_reuse_lam1):.4f}% | "
        f"BET_LAMBDAS (k>={k_need_prod}, A2=90) -> {100*float(p_reuse_prod):.4f}% >> 5.0%"
    )

    # 1C-3: Exact FIRST-PASSAGE analytical power table (monotonic in m_disc, matching production early stop!)
    print("  1C-3 Exact first-passage power (BET_LAMBDAS=(0.35,0.55,0.75,0.90), geometric A1=30, A2=90):")
    for m_disc in (7, 10, 14, 16):
        row = []
        for p_pos in (0.50, 0.80, 0.88, 0.94):
            pow1 = first_passage_power_dp(m_disc, p_pos, 30.0)
            pow2 = first_passage_power_dp(m_disc, p_pos, 90.0)
            row.append(f"p={p_pos:.2f}: A1={100*pow1:5.1f}%/A2={100*pow2:5.1f}%")
        print(f"       m={m_disc:2d} discordant pairs | " + " | ".join(row))


# =============================================================================
# 3. MODULE 2: IMPERFECTLY LEARNED R_1, BIDIRECTIONAL BLAME & REVERSE REVISION
# =============================================================================

def _make_injective_lifts(rng: random.Random, K: int, M: int, n_ctx: int) -> List[List[int]]:
    lifts = []
    for _ in range(n_ctx):
        perm = list(range(M))
        rng.shuffle(perm)
        lifts.append(perm[:K])
    return lifts


def _r2_eval_split_active(
    obs: LivingQuotientObserver,
    class_of_unit: Sequence[Optional[int]],
    K: int,
    active_units: Sequence[int],
    ho_units: Sequence[int],
    r2_true: List[List[int]],
) -> Tuple[float, float, float, float]:
    """
    Evaluate R_2 separately on:
      - queried active (u, w) cells
      - strictly unqueried active (u, w) cells
      - untouched HO units (accuracy & coverage)
    """
    M = obs.M_target
    W = obs.n_contexts
    agg = [[[0] * M for _ in range(W)] for _ in range(K)]
    for u in range(obs.n_units):
        c = class_of_unit[u]
        if c is None or c < 0:
            continue
        for w in range(W):
            for z in range(M):
                agg[c][w][z] += obs.r2_counts[u][w][z]

    def cell_hit(u: int, w: int) -> Tuple[float, int]:
        c = class_of_unit[u]
        if c is None or c < 0:
            return (1.0 / M, 0)
        cnts = agg[c][w]
        mx = max(cnts)
        if mx == 0:
            return (1.0 / M, 0)
        best = [z for z, v in enumerate(cnts) if v == mx]
        return ((1.0 / len(best) if r2_true[u][w] in best else 0.0), 1)

    q_acc, q_n = 0.0, 0
    uq_acc, uq_n = 0.0, 0
    for u in active_units:
        for w in range(W):
            h, _ = cell_hit(u, w)
            if sum(obs.r2_counts[u][w]) > 0:
                q_acc += h
                q_n += 1
            else:
                uq_acc += h
                uq_n += 1

    ho_acc, ho_cov = 0.0, 0
    for u in ho_units:
        for w in range(W):
            h, cov = cell_hit(u, w)
            ho_acc += h
            ho_cov += cov
    ho_tot = len(ho_units) * W
    return (
        q_acc / max(1, q_n),
        uq_acc / max(1, uq_n),
        ho_acc / max(1, ho_tot),
        ho_cov / max(1, ho_tot),
    )


def run_module_2(seed_offset: int) -> None:
    print("\n" + "=" * 78)
    print("MODULE 2: IMPERFECT R_1, BIDIRECTIONAL BLAME ATTRIBUTION & REVERSE REVISION")
    print("=" * 78)

    # -------------------------------------------------------------------------
    # [2A] OldError-NoisyR1 (30 seeds): Off-grid noise eta1=0.12, eta2=0.05!
    # -------------------------------------------------------------------------
    n_seeds_2a = 30
    N_units = 120
    K, M, W = 3, 4, 4
    eta1 = 0.12  # Strictly OFF-GRID relative to ETA_GRID_INFORMATIVE=(0.0, 0.03, 0.07, 0.15, 0.24)
    eta2 = 0.05  # Strictly OFF-GRID!
    B1_init = 180
    B2_budget = 160

    policies_2a = [
        "NoRevision-Study50",
        "RawLookup-NoPrior",
        "SourceUncert-Only",
        "CollisionHeur-3q",
        "LQ-JointVOI",
    ]
    metrics_2a: Dict[str, Dict[str, List[float]]] = {p: defaultdict(list) for p in policies_2a}

    for s in range(n_seeds_2a):
        rng_w = random.Random(make_seed(seed_offset, "2A_world", s))
        r1_true = [0] * 40 + [1] * 40 + [2] * 40
        rng_w.shuffle(r1_true)
        lifts_r2 = _make_injective_lifts(rng_w, K, M, W)
        r2_true = [[lifts_r2[w][r1_true[u]] for w in range(W)] for u in range(N_units)]

        ho_units: List[int] = []
        active_units: List[int] = []
        for c in range(K):
            cls_u = [u for u in range(N_units) if r1_true[u] == c]
            rng_w.shuffle(cls_u)
            ho_units.extend(cls_u[:10])
            active_units.extend(cls_u[10:])
        # Shuffle active & HO rosters so roster order never reveals latent classes!
        rng_w.shuffle(active_units)
        rng_w.shuffle(ho_units)

        rng_p1 = random.Random(make_seed(seed_offset, "2A_phase1", s))
        order_p1 = list(range(N_units))
        rng_p1.shuffle(order_p1)
        init_r1_counts = [[0] * K for _ in range(N_units)]
        for idx, u in enumerate(order_p1):
            for _ in range(1 if idx < 60 else 2):
                init_r1_counts[u][depolarize_sample(rng_p1, r1_true[u], K, eta1)] += 1

        rng_tie0 = random.Random(make_seed(seed_offset, "2A_tie0", s))
        init_r1_map = [argmax_equivariant([float(v) for v in init_r1_counts[u]], rng_tie0, tol=0.0) for u in range(N_units)]
        init_correct = [init_r1_map[u] == r1_true[u] for u in range(N_units)]

        seed_runs: Dict[str, Tuple[LivingQuotientObserver, List[int]]] = {}
        for pol in policies_2a:
            # Common random numbers for channel noise across policies (policy-free channel stream where matched)
            rng_p = random.Random(make_seed(seed_offset, "2A_pol", s, pol))
            rng_ch_r1 = random.Random(make_seed(seed_offset, "2A_ch_r1", s))
            rng_ch_r2 = random.Random(make_seed(seed_offset, "2A_ch_r2", s))
            obs = LivingQuotientObserver(N_units, W, M)
            r1_id = obs.register_base_relation(K)
            obs.base_relations[r1_id]["counts"] = copy.deepcopy(init_r1_counts)

            def q_r1(u: int) -> int:
                return depolarize_sample(rng_ch_r1, r1_true[u], K, eta1)

            def q_r2(u: int, w: int) -> int:
                return depolarize_sample(rng_ch_r2, r2_true[u][w], M, eta2)

            r1_requeries = 0
            r2_queries = 0

            def freeze_final_map() -> List[int]:
                out = []
                for u in range(N_units):
                    # Preserve initial tie decision whenever counts are completely unchanged!
                    if obs.base_relations[r1_id]["counts"][u] == init_r1_counts[u]:
                        out.append(init_r1_map[u])
                    else:
                        mv = obs.relation_map_value(r1_id, u, rng_p)
                        out.append(mv if mv is not None else init_r1_map[u])
                return out

            if pol == "RawLookup-NoPrior":
                act_shuf = list(active_units)
                rng_p.shuffle(act_shuf)
                for step in range(B2_budget):
                    u = act_shuf[step % len(act_shuf)]
                    w = (step + (step // len(act_shuf))) % W
                    obs.observe_target(u, w, q_r2(u, w))
                    r2_queries += 1
                final_r1_map = freeze_final_map()
                q_acc, q_n, uq_acc, uq_n = 0.0, 0, 0.0, 0
                for u in active_units:
                    for w in range(W):
                        cnts = obs.r2_counts[u][w]
                        if sum(cnts) > 0:
                            mx = max(cnts)
                            best = [z for z, v in enumerate(cnts) if v == mx]
                            q_acc += (1.0 / len(best)) if r2_true[u][w] in best else 0.0
                            q_n += 1
                        else:
                            uq_acc += 1.0 / M
                            uq_n += 1
                r2_act_q = q_acc / max(1, q_n)
                r2_act_unq = uq_acc / max(1, uq_n)
                ho_acc, ho_cov = 1.0 / M, 0.0

            elif pol == "NoRevision-Study50":
                act_shuf = list(active_units)
                rng_p.shuffle(act_shuf)
                for step in range(B2_budget):
                    u = act_shuf[step % len(act_shuf)]
                    w = (step + (step // len(act_shuf))) % W
                    obs.observe_target(u, w, q_r2(u, w))
                    r2_queries += 1
                final_r1_map = freeze_final_map()
                r2_act_q, r2_act_unq, ho_acc, ho_cov = _r2_eval_split_active(obs, final_r1_map, K, active_units, ho_units, r2_true)

            elif pol == "SourceUncert-Only":
                n_req = 42
                for _ in range(n_req):
                    ents = [
                        (round(entropy_nats(obs.base_posterior(r1_id, u)), 10), rng_p.random(), u)
                        for u in active_units
                    ]
                    ents.sort(reverse=True)
                    u_pick = ents[0][2]
                    obs.observe_base(r1_id, u_pick, q_r1(u_pick))
                    r1_requeries += 1
                act_shuf = list(active_units)
                rng_p.shuffle(act_shuf)
                for step in range(B2_budget - n_req):
                    u = act_shuf[step % len(act_shuf)]
                    w = (step + (step // len(act_shuf))) % W
                    obs.observe_target(u, w, q_r2(u, w))
                    r2_queries += 1
                final_r1_map = freeze_final_map()
                r2_act_q, r2_act_unq, ho_acc, ho_cov = _r2_eval_split_active(obs, final_r1_map, K, active_units, ho_units, r2_true)

            elif pol == "LQ-JointVOI":
                act_shuf = list(active_units)
                rng_p.shuffle(act_shuf)
                for c in range(K):
                    anchors = sorted(
                        [u for u in active_units if init_r1_map[u] == c],
                        key=lambda u: (-max(obs.base_relations[r1_id]["counts"][u]), rng_p.random()),
                    )
                    for w in range(W):
                        u_a = anchors[w % len(anchors)]
                        obs.observe_target(u_a, w, q_r2(u_a, w))
                        r2_queries += 1
                ptr = 0
                while r1_requeries + r2_queries < B2_budget:
                    cur_map = freeze_final_map()
                    best_voi, best_u = obs.select_next_blame_query_voi(r1_id, active_units, cur_map, rng_p)
                    r2_cov_voi = 0.22 if ptr < len(active_units) else 0.08
                    if best_u >= 0 and best_voi > r2_cov_voi:
                        obs.observe_base(r1_id, best_u, q_r1(best_u))
                        r1_requeries += 1
                    else:
                        u_next = act_shuf[ptr % len(act_shuf)]
                        w_next = (ptr + (ptr // len(act_shuf))) % W
                        obs.observe_target(u_next, w_next, q_r2(u_next, w_next))
                        r2_queries += 1
                        ptr += 1
                final_r1_map = freeze_final_map()
                r2_act_q, r2_act_unq, ho_acc, ho_cov = _r2_eval_split_active(obs, final_r1_map, K, active_units, ho_units, r2_true)

            else:  # CollisionHeur-3q
                act_shuf = list(active_units)
                rng_p.shuffle(act_shuf)
                anchored = set()
                for c in range(K):
                    anchors = sorted(
                        [u for u in active_units if init_r1_map[u] == c],
                        key=lambda u: (-max(obs.base_relations[r1_id]["counts"][u]), rng_p.random()),
                    )
                    for w in range(W):
                        u_a = anchors[w % len(anchors)]
                        obs.observe_target(u_a, w, q_r2(u_a, w))
                        r2_queries += 1
                        anchored.add((u_a, w))
                for idx_u, u in enumerate(act_shuf):
                    if r1_requeries + r2_queries >= B2_budget:
                        break
                    w = idx_u % W
                    if (u, w) not in anchored:
                        z_obs = q_r2(u, w)
                        obs.observe_target(u, w, z_obs)
                        r2_queries += 1
                    else:
                        z_obs = argmax_equivariant([float(v) for v in obs.r2_counts[u][w]], rng_p, tol=0.0)
                    # Use ONE consistent frozen class map for focal unit AND LOO neighbors!
                    cur_map_ch = freeze_final_map()
                    cur_c = cur_map_ch[u]
                    loo = [0] * M
                    for u2 in active_units:
                        if u2 != u and cur_map_ch[u2] == cur_c:
                            for z in range(M):
                                loo[z] += obs.r2_counts[u2][w][z]
                    if sum(loo) >= 2:
                        cons_z = argmax_equivariant([float(v) for v in loo], rng_p, tol=0.0)
                        if z_obs != cons_z:
                            for _ in range(3):
                                if r1_requeries + r2_queries >= B2_budget:
                                    break
                                post_u = obs.base_posterior(r1_id, u)
                                if max(post_u) >= 0.96 and sum(obs.base_relations[r1_id]["counts"][u]) >= 4:
                                    break
                                obs.observe_base(r1_id, u, q_r1(u))
                                r1_requeries += 1
                rem_ptr = 0
                while r1_requeries + r2_queries < B2_budget:
                    u = act_shuf[rem_ptr % len(act_shuf)]
                    w = (1 + rem_ptr + (rem_ptr // len(act_shuf))) % W
                    obs.observe_target(u, w, q_r2(u, w))
                    r2_queries += 1
                    rem_ptr += 1
                final_r1_map = freeze_final_map()
                r2_act_q, r2_act_unq, ho_acc, ho_cov = _r2_eval_split_active(obs, final_r1_map, K, active_units, ho_units, r2_true)

            seed_runs[pol] = (obs, final_r1_map)
            r1_init_act = sum(1 for u in active_units if init_r1_map[u] == r1_true[u]) / len(active_units)
            r1_fin_act = sum(1 for u in active_units if final_r1_map[u] == r1_true[u]) / len(active_units)
            r1_fin_all = sum(1 for u in range(N_units) if final_r1_map[u] == r1_true[u]) / N_units
            n_init_ok = sum(1 for u in active_units if init_correct[u])
            n_false_rew = sum(1 for u in active_units if init_correct[u] and final_r1_map[u] != r1_true[u])
            metrics_2a[pol]["r1_init_act"].append(r1_init_act)
            metrics_2a[pol]["r1_fin_act"].append(r1_fin_act)
            metrics_2a[pol]["r1_fin_all"].append(r1_fin_all)
            metrics_2a[pol]["false_rew"].append(n_false_rew / max(1, n_init_ok))
            metrics_2a[pol]["r2_act_q"].append(r2_act_q)
            metrics_2a[pol]["r2_act_unq"].append(r2_act_unq)
            metrics_2a[pol]["ho_acc"].append(ho_acc)
            metrics_2a[pol]["ho_cov"].append(ho_cov)
            metrics_2a[pol]["r1_req"].append(r1_requeries)
            metrics_2a[pol]["r2_q"].append(r2_queries)

        # Common untouched active panel (exact intersection of (u,w) unqueried by ALL 5 policies)
        common_unq = [
            (u, w)
            for u in active_units
            for w in range(W)
            if all(sum(seed_runs[p][0].r2_counts[u][w]) == 0 for p in policies_2a)
        ]
        if common_unq:
            for pol in policies_2a:
                obs_p, fmap_p = seed_runs[pol]
                if pol == "RawLookup-NoPrior":
                    metrics_2a[pol]["r2_com_unq"].append(1.0 / M)
                else:
                    cls_agg_p = [[[0] * M for _ in range(W)] for _ in range(K)]
                    for u_a in active_units:
                        c_a = fmap_p[u_a]
                        if c_a is not None and 0 <= c_a < K:
                            for w_a in range(W):
                                for z_a in range(M):
                                    cls_agg_p[c_a][w_a][z_a] += obs_p.r2_counts[u_a][w_a][z_a]
                    c_hit = 0.0
                    for (u_c, w_c) in common_unq:
                        c_u = fmap_p[u_c]
                        cnts_c = cls_agg_p[c_u][w_c] if (c_u is not None and 0 <= c_u < K) else [0] * M
                        mx = max(cnts_c)
                        if mx > 0:
                            best = [z for z, v in enumerate(cnts_c) if v == mx]
                            c_hit += (1.0 / len(best)) if r2_true[u_c][w_c] in best else 0.0
                        else:
                            c_hit += 1.0 / M
                    metrics_2a[pol]["r2_com_unq"].append(c_hit / len(common_unq))
            metrics_2a["LQ-JointVOI"]["n_com_unq"].append(float(len(common_unq)))

    avg_com = mean_se(metrics_2a["LQ-JointVOI"]["n_com_unq"])[0] if metrics_2a["LQ-JointVOI"]["n_com_unq"] else 0.0
    print(f"\n[2A] OldError-NoisyR1 (30 seeds, N={N_units} [90 act/30 HO], off-grid eta1={eta1}, eta2={eta2}, B1={B1_init}, B2={B2_budget})")
    print(f"  {'Policy':<19} | {'R1_Act':>12} | {'R1_All':>6} | {'FalseRew':>8} | {'R2_ActQ':>7} | {'R2_ActUnq':>9} | {'R2_ComUnq':>9} | {'R2_HO(Cov)':>13} | {'Q(R1/R2)':>9}")
    for pol in policies_2a:
        m = metrics_2a[pol]
        cu_s = f"{100*mean_se(m['r2_com_unq'])[0]:8.1f}%" if m["r2_com_unq"] else "     n/a "
        print(
            f"  {pol:<19} | {100*mean_se(m['r1_init_act'])[0]:4.1f}->{100*mean_se(m['r1_fin_act'])[0]:4.1f}% | "
            f"{100*mean_se(m['r1_fin_all'])[0]:5.1f}% | {100*mean_se(m['false_rew'])[0]:7.2f}% | "
            f"{100*mean_se(m['r2_act_q'])[0]:6.1f}% | {100*mean_se(m['r2_act_unq'])[0]:8.1f}% | {cu_s} | "
            f"{100*mean_se(m['ho_acc'])[0]:5.1f}%({100*mean_se(m['ho_cov'])[0]:4.0f}%) | "
            f"{mean_se(m['r1_req'])[0]:4.1f}/{mean_se(m['r2_q'])[0]:4.1f}"
        )
    d_voi_nr, se_voi_nr = paired_diff_se(metrics_2a["LQ-JointVOI"]["r1_fin_act"], metrics_2a["NoRevision-Study50"]["r1_fin_act"])
    d_voi_su, se_voi_su = paired_diff_se(metrics_2a["LQ-JointVOI"]["r1_fin_act"], metrics_2a["SourceUncert-Only"]["r1_fin_act"])
    d_voi_ch, se_voi_ch = paired_diff_se(metrics_2a["LQ-JointVOI"]["r1_fin_act"], metrics_2a["CollisionHeur-3q"]["r1_fin_act"])
    d_com_nr, se_com_nr = paired_diff_se(metrics_2a["LQ-JointVOI"]["r2_com_unq"], metrics_2a["NoRevision-Study50"]["r2_com_unq"])
    d_ho_nr, se_ho_nr = paired_diff_se(metrics_2a["LQ-JointVOI"]["ho_acc"], metrics_2a["NoRevision-Study50"]["ho_acc"])
    print(
        f"  Paired diffs (seed SE): R1_Act LQ-NoRev={100*d_voi_nr:+.2f}±{100*se_voi_nr:.2f}%p | "
        f"LQ-SrcUnc={100*d_voi_su:+.2f}±{100*se_voi_su:.2f}%p | LQ-Heur3q={100*d_voi_ch:+.2f}±{100*se_voi_ch:.2f}%p"
    )
    print(
        f"  Paired diffs (seed SE): R2_ComUnq(avg {avg_com:.1f} cells) LQ-NoRev={100*d_com_nr:+.2f}±{100*se_com_nr:.2f}%p | "
        f"R2_HO LQ-NoRev={100*d_ho_nr:+.2f}±{100*se_ho_nr:.2f}%p"
    )

    # 2A-JointManyToOne control (15 seeds): ALL 4 contexts collapse classes 0 & 1 -> same output!
    # Jointly non-invertible across ALL contexts: R2 can never separate 0 vs 1, only {0,1} vs 2.
    m2o_init, m2o_fin, m2o_fr, m2o_unq, m2o_01_err = [], [], [], [], []
    for s in range(15):
        rng_w = random.Random(make_seed(seed_offset, "2A_jm2o", s))
        r1_true = [0] * 40 + [1] * 40 + [2] * 40
        rng_w.shuffle(r1_true)
        lifts_m2o = []
        for _ in range(W):
            perm = list(range(M))
            rng_w.shuffle(perm)
            # Collapse classes 0 & 1 in ALL 4 contexts!
            lifts_m2o.append([perm[0], perm[0], perm[1]])
        r2_m2o = [[lifts_m2o[w][r1_true[u]] for w in range(W)] for u in range(N_units)]
        perm_all = list(range(N_units))
        rng_w.shuffle(perm_all)
        active_u, ho_u = perm_all[:90], perm_all[90:]
        rng_p1 = random.Random(make_seed(seed_offset, "2A_jm2o_p1", s))
        init_c = [[0] * K for _ in range(N_units)]
        for idx, u in enumerate(perm_all):
            for _ in range(1 if idx < 60 else 2):
                init_c[u][depolarize_sample(rng_p1, r1_true[u], K, eta1)] += 1
        rng_t = random.Random(make_seed(seed_offset, "2A_jm2o_t", s))
        init_m = [argmax_equivariant([float(v) for v in init_c[u]], rng_t, tol=0.0) for u in range(N_units)]
        obs = LivingQuotientObserver(N_units, W, M)
        r1_id = obs.register_base_relation(K)
        obs.base_relations[r1_id]["counts"] = copy.deepcopy(init_c)
        rng_p = random.Random(make_seed(seed_offset, "2A_jm2o_pol", s))
        act_shuf = list(active_u); rng_p.shuffle(act_shuf)
        q_r1_c, q_r2_c = 0, 0
        for c in range(K):
            anc = [u for u in active_u if init_m[u] == c]
            for w in range(W):
                obs.observe_target(anc[w % len(anc)], w, depolarize_sample(rng_p, r2_m2o[anc[w % len(anc)]][w], M, eta2))
                q_r2_c += 1
        ptr = 0
        while q_r1_c + q_r2_c < B2_budget:
            cur_m = [
                init_m[u] if obs.base_relations[r1_id]["counts"][u] == init_c[u] else obs.relation_map_value(r1_id, u, rng_p)
                for u in range(N_units)
            ]
            best_v, best_u = obs.select_next_blame_query_voi(r1_id, active_u, cur_m, rng_p)
            if best_u >= 0 and best_v > (0.22 if ptr < len(active_u) else 0.08):
                obs.observe_base(r1_id, best_u, depolarize_sample(rng_p, r1_true[best_u], K, eta1))
                q_r1_c += 1
            else:
                u_n = act_shuf[ptr % len(act_shuf)]
                w_n = (ptr + (ptr // len(act_shuf))) % W
                obs.observe_target(u_n, w_n, depolarize_sample(rng_p, r2_m2o[u_n][w_n], M, eta2))
                q_r2_c += 1
                ptr += 1
        fin_m = [
            init_m[u] if obs.base_relations[r1_id]["counts"][u] == init_c[u] else obs.relation_map_value(r1_id, u, rng_p)
            for u in range(N_units)
        ]
        m2o_init.append(sum(1 for u in active_u if init_m[u] == r1_true[u]) / len(active_u))
        m2o_fin.append(sum(1 for u in active_u if fin_m[u] == r1_true[u]) / len(active_u))
        ok0 = [u for u in active_u if init_m[u] == r1_true[u]]
        m2o_fr.append(sum(1 for u in ok0 if fin_m[u] != r1_true[u]) / max(1, len(ok0)))
        # Specifically track residual {0 <-> 1} vs repaired {0,1} <-> 2 accuracy
        m2o_01_err.append(sum(1 for u in active_u if {fin_m[u], r1_true[u]} == {0, 1}) / len(active_u))
        _, uq_a, _, _ = _r2_eval_split_active(obs, fin_m, K, active_u, ho_u, r2_m2o)
        m2o_unq.append(uq_a)
    print(
        f"  [2A-JointManyToOne, 15 seeds, ALL 4 ctx collapse 0&1] LQ-JointVOI: "
        f"R1_Act {100*mean_se(m2o_init)[0]:.1f}%->{100*mean_se(m2o_fin)[0]:.1f}% "
        f"(resid 0<->1 err={100*mean_se(m2o_01_err)[0]:.1f}%) | "
        f"FalseRew={100*mean_se(m2o_fr)[0]:.2f}% | R2_ActUnq={100*mean_se(m2o_unq)[0]:.1f}%"
    )

    # -------------------------------------------------------------------------
    # [2B/2C] Matched-World Blame Attribution (EXACT COUPLED TRANSCRIPT TWINS!)
    # -------------------------------------------------------------------------
    print("\n[2B/2C] Coupled-Twin Blame Attribution (Hallway §4 Gift Generalization, 30 seeds each)")
    n_seeds_2b = 30
    eta1_2b = 0.12  # off-grid
    eta2_2b = 0.05  # off-grid
    B2_2b = 96

    subworlds = ["H_old_OverGen", "H_new_TrueSplit", "SourceVanished", "CoDrifted"]
    res_2b: Dict[str, Dict[str, List[float]]] = {
        f"{sw}:{pol}": defaultdict(list)
        for sw in subworlds
        for pol in ("PresentOnly-96", "PresentOnly-192", "LivingQuotient-96")
    }
    exact_transcript_matches = 0
    exact_transcript_checks = 0

    for s in range(n_seeds_2b):
        # Couple world geometry, lifts, and visible Phase-1 observations across ALL 4 subworlds!
        rng_w = random.Random(make_seed(seed_offset, "2BC_coupled_world", s))
        perm_u = list(range(120))
        rng_w.shuffle(perm_u)
        Ba, Bb, Bc = set(perm_u[:40]), set(perm_u[40:80]), set(perm_u[80:120])
        ho_2b = set(perm_u[:10] + perm_u[40:50] + perm_u[80:90])
        act_2b = [u for u in range(120) if u not in ho_2b]
        rng_w.shuffle(act_2b)

        lifts = _make_injective_lifts(rng_w, 2, 4, 4)
        # IDENTICAL true R_2 across ALL 4 subworlds
        r2_true_2b = [[lifts[w][0 if u in Ba else 1] for w in range(4)] for u in range(120)]

        rng_p1 = random.Random(make_seed(seed_offset, "2BC_coupled_p1", s))
        p1_obs = {
            u: [depolarize_sample(rng_p1, 0 if u in Ba else 1, 2, eta1_2b) for _ in range(3)]
            for u in sorted(Ba | Bc)
        }

        present_transcripts: Dict[Tuple[str, str], List[Tuple[int, int, int]]] = {}

        for sw in subworlds:
            if sw == "H_old_OverGen":
                r1_now, r1_avail = [0 if u in Ba else 1 for u in range(120)], True
            elif sw == "H_new_TrueSplit":
                r1_now, r1_avail = [0 if (u in Ba or u in Bb) else 1 for u in range(120)], True
            elif sw == "SourceVanished":
                r1_now, r1_avail = [0 if (u in Ba or u in Bb) else 1 for u in range(120)], False
            else:  # CoDrifted
                r1_now, r1_avail = [0 if u in Ba else 1 for u in range(120)], True

            pol_list = (
                (("PresentOnly-96", B2_2b), ("PresentOnly-192", 2 * B2_2b), ("LivingQuotient-96", B2_2b))
                if sw in ("H_old_OverGen", "H_new_TrueSplit")
                else (("LivingQuotient-96", B2_2b),)
            )

            for pol, bud in pol_list:
                # Couple policy & R2 channel streams across sw so PresentOnly receives
                # BIT-FOR-BIT IDENTICAL transcripts in H_old and H_new!
                rng_p = random.Random(make_seed(seed_offset, "2BC_pol_coupled", s, pol))
                rng_ch_r2 = random.Random(make_seed(seed_offset, "2BC_chr2_coupled", s, pol))
                rng_ch_r1 = random.Random(make_seed(seed_offset, "2BC_chr1_coupled", s, sw, pol))

                obs = LivingQuotientObserver(120, 4, 4)
                r0_id = obs.register_base_relation(2)
                r1_id = obs.register_base_relation(2)
                raux_id = obs.register_base_relation(2)
                obs.base_relations[r1_id]["prior_fallback"] = r0_id
                for u in range(120):
                    obs.observe_base(r0_id, u, 0 if (u in Ba or u in Bb) else 1)
                    obs.observe_base(raux_id, u, 1 if u in Bb else 0)
                for u, vals in p1_obs.items():
                    for v in vals:
                        obs.observe_base(r1_id, u, v)

                transcript_r2: List[Tuple[int, int, int]] = []

                def q_r2(u: int, w: int) -> int:
                    z = depolarize_sample(rng_ch_r2, r2_true_2b[u][w], 4, eta2_2b)
                    transcript_r2.append((u, w, z))
                    return z

                def q_r1_now(u: int) -> Optional[int]:
                    if not r1_avail:
                        return None
                    return depolarize_sample(rng_ch_r1, r1_now[u], 2, eta1_2b)

                c0_act = [u for u in act_2b if obs.relation_map_value(r1_id, u) == 0]
                c1_act = [u for u in act_2b if obs.relation_map_value(r1_id, u) == 1]
                rng_p.shuffle(c0_act)
                rng_p.shuffle(c1_act)

                q_used = 0
                for idx in range(12):
                    u = c1_act[idx % len(c1_act)]
                    w = idx % 4
                    obs.observe_target(u, w, q_r2(u, w))
                    q_used += 1

                disc_units_2b = set(c0_act[:16])
                for idx, u in enumerate(c0_act[:16]):
                    for r_c in range(2):
                        w = (idx + r_c) % 4
                        obs.observe_target(u, w, q_r2(u, w))
                        q_used += 1

                prop, _ = obs.discover_best_candidate(
                    class_units=c0_act,
                    disc_units=disc_units_2b,
                    primary_rel_id=r1_id,
                    max_meet_arity=1,
                    include_graph_tri=False,
                    rng_tie=rng_p,
                )

                blame_label = "ABSTAIN"
                r1_revised_bb = False
                cert_ok = False
                ho_r1_acc = sum(1 for u in ho_2b if obs.relation_map_value(r1_id, u) == r1_now[u]) / len(ho_2b)

                if pol.startswith("PresentOnly"):
                    if prop is not None:
                        cert_res = obs.certify_proposal_global_fresh(
                            prop, c0_act, q_r2, rng_p, max_pairs=min(16, (bud - q_used) // 2)
                        )
                        q_used += cert_res["queries_used"]
                        cert_ok = cert_res["certified"]
                    # Always spend full target-only budget & record transcript (even on a no-proposal seed)
                    extra_ptr = 0
                    while q_used < bud:
                        u_e = c0_act[extra_ptr % len(c0_act)]
                        w_e = (extra_ptr // len(c0_act)) % 4
                        obs.observe_target(u_e, w_e, q_r2(u_e, w_e))
                        q_used += 1
                        extra_ptr += 1
                    present_transcripts[(sw, pol)] = transcript_r2
                    # Fixed convention (illustrates equal-prior 50% identifiability ceiling on identical transcripts)
                    blame_label = "NEW_RIFT"
                elif prop is not None:
                    b0_u = [u for u in c0_act if u in prop["b0"]]
                    b1_u = [u for u in c0_act if u in prop["b1"]]
                    mean_n0 = sum(sum(obs.base_relations[r1_id]["counts"][u]) for u in b0_u) / max(1, len(b0_u))
                    mean_n1 = sum(sum(obs.base_relations[r1_id]["counts"][u]) for u in b1_u) / max(1, len(b1_u))
                    unobs_side = b0_u if mean_n0 < mean_n1 else b1_u
                    obs_side = b1_u if mean_n0 < mean_n1 else b0_u

                    req_cnts = [0, 0]
                    src_missing = False
                    rng_p.shuffle(unobs_side)
                    for u_req in unobs_side[:12]:
                        if q_used >= bud:
                            break
                        res_r1 = q_r1_now(u_req)
                        q_used += 1
                        if res_r1 is None:
                            src_missing = True
                            break
                        obs.observe_base(r1_id, u_req, res_r1)
                        req_cnts[res_r1] += 1
                    if src_missing:
                        blame_label = "UNIDENTIFIABLE_NO_SOURCE"
                        cert_res = obs.certify_proposal_global_fresh(
                            prop, c0_act, q_r2, rng_p, max_pairs=min(16, (bud - q_used) // 2)
                        )
                        q_used += cert_res["queries_used"]
                        cert_ok = cert_res["certified"]
                    else:
                        c0_sum = sum(obs.base_relations[r1_id]["counts"][u][0] for u in obs_side)
                        c1_sum = sum(obs.base_relations[r1_id]["counts"][u][1] for u in obs_side)
                        obs_color = argmax_equivariant([float(c0_sum), float(c1_sum)], rng_p, tol=0.0)
                        if obs_color is None:
                            blame_label = "ABSTAIN"
                        else:
                            alt_color = 1 - obs_color
                            post_block = unit_color_posterior_mixture(req_cnts, 2)
                            if post_block[alt_color] > 0.90:
                                blame_label = "CURRENT_R1_DISAGREES_OLD_OR_CODRIFT"
                                r1_revised_bb = True
                                obs.base_relations[r1_id]["prior_fallback"] = obs.promote_derived_relation(prop["rule"], K=2)
                                ho_r1_acc = sum(1 for u in ho_2b if obs.relation_map_value(r1_id, u) == r1_now[u]) / len(ho_2b)
                            elif post_block[obs_color] > 0.90:
                                blame_label = "NEW_RIFT"
                                cert_res = obs.certify_proposal_global_fresh(
                                    prop, c0_act, q_r2, rng_p, max_pairs=min(16, (bud - q_used) // 2)
                                )
                                q_used += cert_res["queries_used"]
                                cert_ok = cert_res["certified"]
                            else:
                                blame_label = "ABSTAIN"

                # Evaluate HO R_2
                if r1_revised_bb:
                    cls_est = [obs.relation_map_value(r1_id, u) for u in range(120)]
                    _, _, ho_r2_acc, _ = _r2_eval_split_active(obs, cls_est, 2, act_2b, list(ho_2b), r2_true_2b)
                elif cert_ok and prop is not None:
                    c1_agg = [[0] * 4 for _ in range(4)]
                    for u in c1_act:
                        for w in range(4):
                            for z in range(4):
                                c1_agg[w][z] += obs.r2_counts[u][w][z]
                    b_agg = [[[0] * 4 for _ in range(4)] for _ in range(2)]
                    for u in c0_act:
                        bit = obs.eval_derived_rule(prop["rule"], u)
                        if bit is not None:
                            for w in range(4):
                                for z in range(4):
                                    b_agg[bit][w][z] += obs.r2_counts[u][w][z]
                    corr = 0.0
                    for u in ho_2b:
                        c_est = obs.relation_map_value(r1_id, u)
                        for w in range(4):
                            cnts = c1_agg[w] if c_est == 1 else (b_agg[obs.eval_derived_rule(prop["rule"], u)][w] if obs.eval_derived_rule(prop["rule"], u) is not None else [0] * 4)
                            mx = max(cnts)
                            if mx > 0:
                                best = [z for z, v in enumerate(cnts) if v == mx]
                                if r2_true_2b[u][w] in best:
                                    corr += 1.0 / len(best)
                            else:
                                corr += 0.25
                    ho_r2_acc = corr / (len(ho_2b) * 4)
                else:
                    cls_est = [obs.relation_map_value(r1_id, u) for u in range(120)]
                    _, _, ho_r2_acc, _ = _r2_eval_split_active(obs, cls_est, 2, act_2b, list(ho_2b), r2_true_2b)

                if sw == "H_old_OverGen":
                    blame_ok = int(blame_label == "CURRENT_R1_DISAGREES_OLD_OR_CODRIFT")
                elif sw == "H_new_TrueSplit":
                    blame_ok = int(blame_label == "NEW_RIFT")
                elif sw == "SourceVanished":
                    blame_ok = int(blame_label == "UNIDENTIFIABLE_NO_SOURCE")
                else:
                    blame_ok = int(blame_label == "CURRENT_R1_DISAGREES_OLD_OR_CODRIFT")

                k_key = f"{sw}:{pol}"
                res_2b[k_key]["blame_ok"].append(blame_ok)
                res_2b[k_key]["ho_r1"].append(ho_r1_acc)
                res_2b[k_key]["ho_r2"].append(ho_r2_acc)
                res_2b[k_key]["r1_rev"].append(int(r1_revised_bb))
                res_2b[k_key]["cert"].append(int(cert_ok))
                res_2b[k_key]["q_real"].append(float(q_used))

        # Assert exact bit-for-bit transcript equality between H_old and H_new for PresentOnly!
        for pol in ("PresentOnly-96", "PresentOnly-192"):
            exact_transcript_checks += 1
            if present_transcripts[("H_old_OverGen", pol)] == present_transcripts[("H_new_TrueSplit", pol)]:
                exact_transcript_matches += 1
            assert present_transcripts[("H_old_OverGen", pol)] == present_transcripts[("H_new_TrueSplit", pol)]

    print(f"  Coupled transcript equality check (H_old == H_new for PresentOnly-96/192): {exact_transcript_matches}/{exact_transcript_checks} exact (PresentOnly uses fixed NEW_RIFT convention)")
    print(f"  {'Subworld':<16} | {'Policy':<18} | {'LabelOK':>14} | {'R1_Rev':>6} | {'Cert':>5} | {'HO_R1':>6} | {'HO_R2':>6} | {'RealQ':>6}")
    for sw in subworlds:
        pols_show = (
            ("PresentOnly-96", "PresentOnly-192", "LivingQuotient-96")
            if sw in ("H_old_OverGen", "H_new_TrueSplit")
            else ("LivingQuotient-96",)
        )
        for pol in pols_show:
            m = res_2b[f"{sw}:{pol}"]
            bok = sum(int(x) for x in m["blame_ok"])
            rrev = sum(int(x) for x in m["r1_rev"])
            crt = sum(int(x) for x in m["cert"])
            print(
                f"  {sw:<16} | {pol:<18} | {bok:2d}/{n_seeds_2b} ({100*bok/n_seeds_2b:5.1f}%) | "
                f"{rrev:2d}/{n_seeds_2b} | {crt:2d}/{n_seeds_2b} | {100*mean_se(m['ho_r1'])[0]:5.1f}% | "
                f"{100*mean_se(m['ho_r2'])[0]:5.1f}% | {mean_se(m['q_real'])[0]:6.1f}"
            )

    # -------------------------------------------------------------------------
    # [2D] SimpleWorld Resource Overhead Comparison (30 seeds)
    # -------------------------------------------------------------------------
    print("\n[2D] SimpleWorld Resource Comparison (30 seeds, N=12, W=2, R_2 indep of R_1, eta2=0.02)")
    raw_accs, raw_q, raw_mem = [], [], []
    lq_accs, lq_q, lq_mem = [], [], []
    for s in range(30):
        rng_w = random.Random(make_seed(seed_offset, "2D_world", s))
        r1_t = [rng_w.randrange(3) for _ in range(12)]
        r2_t = [[rng_w.randrange(4) for _ in range(2)] for _ in range(12)]
        rng_r = random.Random(make_seed(seed_offset, "2D_raw", s))
        raw_tab = [[[0] * 4 for _ in range(2)] for _ in range(12)]
        for _ in range(2):
            for u in range(12):
                for w in range(2):
                    raw_tab[u][w][depolarize_sample(rng_r, r2_t[u][w], 4, 0.02)] += 1
        r_corr = sum(
            (1.0 / len([z for z, v in enumerate(raw_tab[u][w]) if v == max(raw_tab[u][w])]))
            if r2_t[u][w] in [z for z, v in enumerate(raw_tab[u][w]) if v == max(raw_tab[u][w])]
            else 0.0
            for u in range(12)
            for w in range(2)
        ) / 24.0
        raw_accs.append(r_corr)
        raw_q.append(48.0)
        raw_mem.append(float(approx_memory_bytes(raw_tab)))

        rng_l = random.Random(make_seed(seed_offset, "2D_lq", s))
        obs = LivingQuotientObserver(12, 2, 4)
        rid = obs.register_base_relation(3)
        for u in range(12):
            for _ in range(2):
                obs.observe_base(rid, u, depolarize_sample(rng_l, r1_t[u], 3, 0.12))
        # Phase 2: 12 source checks + 36 R2 queries = 48 Phase-2 queries (72 total = 24 init + 12 recheck + 36 target)
        for u in range(12):
            obs.observe_base(rid, u, depolarize_sample(rng_l, r1_t[u], 3, 0.12))
        for step in range(36):
            u = step % 12
            w = (step // 12) % 2
            obs.observe_target(u, w, depolarize_sample(rng_l, r2_t[u][w], 4, 0.02))
        l_corr = sum(
            (1.0 / len([z for z, v in enumerate(obs.r2_counts[u][w]) if v == max(obs.r2_counts[u][w])]))
            if r2_t[u][w] in [z for z, v in enumerate(obs.r2_counts[u][w]) if v == max(obs.r2_counts[u][w])]
            else 0.0
            for u in range(12)
            for w in range(2)
        ) / 24.0
        lq_accs.append(l_corr)
        lq_q.append(72.0)
        lq_mem.append(float(obs.memory_bytes(include_caches=True)))

    print(f"  Direct-RawLookup: Acc={100*mean_se(raw_accs)[0]:5.1f}±{100*mean_se(raw_accs)[1]:.1f}% | TotalQ=48.0 (0 R1 + 48 R2) | Mem={mean_se(raw_mem)[0]:.0f} B")
    print(f"  LivingQuotient:   Acc={100*mean_se(lq_accs)[0]:5.1f}±{100*mean_se(lq_accs)[1]:.1f}% | TotalQ=72.0 (24 init R1 + 12 recheck R1 + 36 R2) | Mem={mean_se(lq_mem)[0]:.0f} B")


# =============================================================================
# 4. MODULE 3: EXPERIENCE-BORN LABEL-EQUIVARIANT GRAMMAR & CERTIFICATION
# =============================================================================

def _build_graph_3a_redundant(rng: random.Random) -> Tuple[int, List[Tuple[int, int]], List[int], List[int]]:
    n_v = 24
    perm = list(range(n_v))
    rng.shuffle(perm)
    c0_tri = {
        tuple(sorted((perm[base + i], perm[base + j])))
        for base in (0, 6)
        for i in range(6)
        for j in range(i + 1, 6)
    }
    left = [perm[12 + i] for i in range(6)]
    right = [perm[18 + i] for i in range(6)]
    c0_notri = {tuple(sorted((left[i], right[j]))) for i in range(6) for j in range(6) if i != j}
    assert len(c0_tri) == 30 and len(c0_notri) == 30
    edges = [(i, j) for i in range(n_v) for j in range(i + 1, n_v)]
    r1_true, tri_label, others = [], [], []
    for idx, e in enumerate(edges):
        if e in c0_tri:
            r1_true.append(0); tri_label.append(1)
        elif e in c0_notri:
            r1_true.append(0); tri_label.append(0)
        else:
            r1_true.append(-1); tri_label.append(-1); others.append(idx)
    rng.shuffle(others)
    for k_i, idx in enumerate(others):
        r1_true[idx] = 1 if k_i < len(others) // 2 else 2
    return (n_v, edges, r1_true, tri_label)


def _build_graph_3a_fragile_k3_c6(rng: random.Random) -> Tuple[int, List[Tuple[int, int]], List[int], List[int]]:
    n_v = 36
    perm = list(range(n_v))
    rng.shuffle(perm)
    c0_tri = set()
    for t in range(6):
        a, b, c = perm[3 * t], perm[3 * t + 1], perm[3 * t + 2]
        for e in ((a, b), (b, c), (c, a)):
            c0_tri.add(tuple(sorted(e)))
    c0_notri = set()
    for t in range(3):
        cyc = [perm[18 + 6 * t + i] for i in range(6)]
        for i in range(6):
            c0_notri.add(tuple(sorted((cyc[i], cyc[(i + 1) % 6]))))
    edges = [(i, j) for i in range(n_v) for j in range(i + 1, n_v)]
    r1_true, tri_label, others = [], [], []
    for idx, e in enumerate(edges):
        if e in c0_tri:
            r1_true.append(0); tri_label.append(1)
        elif e in c0_notri:
            r1_true.append(0); tri_label.append(0)
        else:
            r1_true.append(-1); tri_label.append(-1); others.append(idx)
    rng.shuffle(others)
    for k_i, idx in enumerate(others):
        r1_true[idx] = 1 if k_i < len(others) // 2 else 2
    return (n_v, edges, r1_true, tri_label)


def _build_graph_3d_c4_vs_c8(rng: random.Random) -> Tuple[int, List[Tuple[int, int]], List[int], List[int]]:
    n_v = 32
    perm = list(range(n_v))
    rng.shuffle(perm)
    c0_c4 = set()
    for t in range(4):
        cyc = [perm[4 * t + i] for i in range(4)]
        for i in range(4):
            c0_c4.add(tuple(sorted((cyc[i], cyc[(i + 1) % 4]))))
    c0_c8 = set()
    for t in range(2):
        cyc = [perm[16 + 8 * t + i] for i in range(8)]
        for i in range(8):
            c0_c8.add(tuple(sorted((cyc[i], cyc[(i + 1) % 8]))))
    edges = [(i, j) for i in range(n_v) for j in range(i + 1, n_v)]
    r1_true, lbl, others = [], [], []
    for idx, e in enumerate(edges):
        if e in c0_c4:
            r1_true.append(0); lbl.append(1)
        elif e in c0_c8:
            r1_true.append(0); lbl.append(0)
        else:
            r1_true.append(-1); lbl.append(-1); others.append(idx)
    rng.shuffle(others)
    for k_i, idx in enumerate(others):
        r1_true[idx] = 1 if k_i < len(others) // 2 else 2
    return (n_v, edges, r1_true, lbl)


def _discovery_unsplit_majority(
    obs: LivingQuotientObserver,
    disc_units: Sequence[int],
) -> List[List[int]]:
    """Return tied-list of Discovery pooled majority output symbol(s) per context."""
    M, W = obs.M_target, obs.n_contexts
    out: List[List[int]] = []
    for w in range(W):
        agg = [0] * M
        for u in disc_units:
            for z in range(M):
                agg[z] += obs.r2_counts[u][w][z]
        mx = max(agg)
        out.append([z for z, v in enumerate(agg) if v == mx] if mx > 0 else list(range(M)))
    return out


def _eval_ho_with_majority_fallback(
    obs: LivingQuotientObserver,
    proposal: Optional[Dict[str, Any]],
    certified: bool,
    disc_units: Sequence[int],
    ho_units: Sequence[int],
    r2_true: List[List[int]],
    gate_rel_and_color: Optional[Tuple[int, int]] = None,
) -> Tuple[float, float, float]:
    """
    Fair HO_split evaluation separating:
      - acc_fall_maj: accuracy using certified split when covered, falling back to
        unsplit Discovery class majority (NEVER handicapping abstainers at 1/M!).
      - cov: fraction of HO (u, w) cells covered by the certified split.
      - sel_acc: accuracy strictly on the covered cells (NaN/0 if cov==0).
    If `gate_rel_and_color = (r1_id, target_c)` is passed, the split rule is ONLY
    applied to HO units the observer ACTUALLY BELIEVES belong to `target_c` (no oracle routing!).
    """
    W = obs.n_contexts
    maj_per_ctx = _discovery_unsplit_majority(obs, disc_units)
    total = len(ho_units) * W
    cov_n = 0
    sel_corr = 0.0
    fall_corr = 0.0

    for u in ho_units:
        in_believed = True
        if gate_rel_and_color is not None:
            r1_id, target_c = gate_rel_and_color
            in_believed = (obs.relation_map_value(r1_id, u) == target_c)
        bit = (
            obs.eval_derived_rule(proposal["rule"], u)
            if (certified and proposal is not None and in_believed)
            else None
        )
        for w in range(W):
            if bit is not None and proposal is not None and proposal["preds"][w][bit] >= 0:
                cov_n += 1
                hit = 1.0 if proposal["preds"][w][bit] == r2_true[u][w] else 0.0
                sel_corr += hit
                fall_corr += hit
            else:
                maj = maj_per_ctx[w]
                fall_corr += (1.0 / len(maj)) if r2_true[u][w] in maj else 0.0

    cov = cov_n / total if total else 0.0
    sel_acc = sel_corr / cov_n if cov_n > 0 else 0.0
    return (fall_corr / total if total else 0.0, cov, sel_acc)


def _run_3_unit_production_tests(seed_offset: int) -> None:
    """
    [3-Unit] Non-vacuous production regression & end-to-end equivariance test suite:
      (1) Undirected 2-edge path regression (deg_eq invariant when center vertex moves 0->1).
      (2) Non-vacuous unequal-support discovery regression: contrasting partial-coverage
          candidate (`rb_bad`, dropping 4 `None` units) beats full-coverage `rb_full` WITHOUT
          the uniform 1/M common-support penalty, but loses cleanly WITH it.
      (3) Certifier production contract checks: overlapping blocks raise ValueError,
          previously revealed & duplicate units NEVER enter pair_records, and failed
          certification does NOT promote a derived rule.
      (4) End-to-end PRODUCTION equivariance (discover -> certify_proposal_global_fresh ->
          conditional promote_derived_relation -> eval_derived_rule + `-1` abstention +
          genuine coarsening tie transport) across 4 distinct fixtures:
            - FixA: 4*K_3 U 2*C_6 (`tri_dir` wins AND certifies!)
            - FixB: 2*K_{1,5} U 2*C_5 (`deg_eq` wins AND certifies!)
            - FixC: XOR meet + unobserved context (`-1` abstention) + tied `None` unit (certifies!)
            - FixD: Complete K_9 + symmetric 3-color coarsening tie (asserts `tie_priority_fn` fires!)
    """
    # --- Regression 1: 2-edge path vertex relabeling (gpt-6.2-sol P0-1) ---
    edges_p3 = [(0, 1), (0, 2), (1, 2)]
    obs_p0 = LivingQuotientObserver(3, 2, 4, graph_n_vertices=3, unit_to_edge=edges_p3, undirected_graph=True)
    r0 = obs_p0.register_base_relation(2)
    obs_p0.base_relations[r0]["counts"] = [[0, 5], [0, 5], [5, 0]]
    f_p0 = obs_p0._graph_unit_features(r0)
    obs_p1 = LivingQuotientObserver(3, 2, 4, graph_n_vertices=3, unit_to_edge=edges_p3, undirected_graph=True)
    r1 = obs_p1.register_base_relation(2)
    obs_p1.base_relations[r1]["counts"] = [[0, 5], [5, 0], [0, 5]]
    f_p1 = obs_p1._graph_unit_features(r1)
    assert f_p0["deg_eq"] == [0, 0, 1] and f_p1["deg_eq"] == [0, 1, 0]
    assert [f_p0["deg_eq"][0], f_p0["deg_eq"][2], f_p0["deg_eq"][1]] == f_p1["deg_eq"]

    # --- Regression 2: Non-vacuous contrasting drop-None common-support check ---
    obs_drop = LivingQuotientObserver(12, 1, 4)
    rb0 = obs_drop.register_base_relation(2)
    rb_bad = obs_drop.register_base_relation(2)   # Contrasts 0 vs 1 on 0..7, drops 8..11 (None)!
    rb_full = obs_drop.register_base_relation(2)  # Full coverage: {0..3, 8..11}->0 vs {4..7}->1!
    for u in range(12):
        obs_drop.base_relations[rb0]["counts"][u][0] = 10
        if u < 4:
            obs_drop.base_relations[rb_bad]["counts"][u] = [5, 0]
            obs_drop.base_relations[rb_full]["counts"][u] = [5, 0]
            obs_drop.observe_target(u, 0, 0)
        elif u < 8:
            obs_drop.base_relations[rb_bad]["counts"][u] = [0, 5]
            obs_drop.base_relations[rb_full]["counts"][u] = [0, 5]
            obs_drop.observe_target(u, 0, 1)
        else:
            obs_drop.base_relations[rb_bad]["counts"][u] = [2, 2]  # Tied -> None!
            obs_drop.base_relations[rb_full]["counts"][u] = [5, 0]
            obs_drop.observe_target(u, 0, 0)
    ll_bad_nopen, p_bad = obs_drop._score_binary_split_on_discovery([0, 1, 2, 3], [4, 5, 6, 7], set(range(12)), dropped_obs_count=0)
    ll_bad_pen, _ = obs_drop._score_binary_split_on_discovery([0, 1, 2, 3], [4, 5, 6, 7], set(range(12)), dropped_obs_count=4)
    ll_full, p_full = obs_drop._score_binary_split_on_discovery([0, 1, 2, 3, 8, 9, 10, 11], [4, 5, 6, 7], set(range(12)), dropped_obs_count=0)
    assert p_bad == [(0, 1)] and p_full == [(0, 1)]  # Both genuinely contrast!
    assert ll_bad_nopen > ll_full, "Fixture must fail if common-support penalty is reverted!"
    assert ll_bad_pen < ll_full, "Common-support penalty must penalize dropped observations below full coverage!"
    prop_drop, _ = obs_drop.discover_best_candidate(list(range(12)), set(range(12)), rb0, max_meet_arity=1, include_graph_tri=False)
    assert prop_drop is not None and prop_drop["template_key"] == ("MEET", (rb_full,))

    # --- Regression 3: Certifier production guards (ValueError, freshness, dedup, fail->no promote) ---
    obs_g = LivingQuotientObserver(12, 1, 4)
    obs_g.register_base_relation(2)
    obs_g.observe_target(0, 0, 0)
    obs_g.observe_target(6, 0, 1)  # Units 0 and 6 are already revealed!
    try:
        obs_g.certify_proposal_global_fresh(
            {"b0": frozenset({0, 1, 2}), "b1": frozenset({2, 3, 4}), "preds": [(0, 1)]},
            list(range(12)),
            lambda u, w: 0,
            random.Random(0),
        )
        raise AssertionError("Overlapping b0 & b1 must raise ValueError")
    except ValueError:
        pass
    # Pass duplicate IDs + already revealed units (0, 6); only 2 fresh pairs remain -> fails A1=30 -> no promotion!
    bad_class = [0, 0, 1, 1, 2, 6, 6, 7, 7, 8]
    cres_g = obs_g.certify_proposal_global_fresh(
        {"b0": frozenset({0, 1, 2}), "b1": frozenset({6, 7, 8}), "preds": [(0, 1)]},
        bad_class,
        lambda u, w: 0 if u < 6 else 1,
        random.Random(0),
        max_pairs=10,
    )
    used_units_g = [q for (q0, q1, _) in cres_g["pair_records"] for q in (q0, q1)]
    assert 0 not in used_units_g and 6 not in used_units_g, "Revealed units entered certification!"
    assert len(used_units_g) == len(set(used_units_g)) and cres_g["n_pairs"] == 2
    assert not cres_g["certified"] and len(obs_g.derived_relations) == 0

    # --- Regression 4: Full PRODUCTION equivariance across 4 fixtures ---
    rng = random.Random(make_seed(seed_offset, "3_unit_prod"))
    n_relabel = 8

    def verify_fixture(
        name: str,
        n_v: int,
        base_K: List[int],
        base_cnts: List[List[List[int]]],
        r2_tab: List[List[int]],
        target_c0: int,
        disc_units: List[int],
        expected_template: Tuple[Any, ...],
        force_unobs_ctx: bool = False,
        require_certified: bool = True,
        require_tie_fire: bool = False,
        require_neg1_and_none: bool = False,
    ) -> int:
        edges = [(i, j) for i in range(n_v) for j in range(i + 1, n_v)]
        n_u = len(edges)
        e2idx = {e: idx for idx, e in enumerate(edges)}
        M, W = 4, 2
        prio_orig = {u: rng.random() for u in range(n_u)}
        tie_prio_o = {u: rng.random() for u in range(n_u)}

        obs_o = LivingQuotientObserver(n_u, W, M, graph_n_vertices=n_v, unit_to_edge=edges, undirected_graph=True)
        rids_o = []
        for k_val, cnts in zip(base_K, base_cnts):
            rid = obs_o.register_base_relation(k_val)
            obs_o.base_relations[rid]["counts"] = copy.deepcopy(cnts)
            rids_o.append(rid)
        for u in disc_units:
            for w in range(1 if force_unobs_ctx else W):
                obs_o.observe_target(u, w, r2_tab[u][w])

        cls_o = [u for u in range(n_u) if obs_o.relation_map_value(rids_o[0], u) == target_c0]
        tie_calls_o = [0]

        def tie_fn_o(c: Dict[str, Any]) -> float:
            tie_calls_o[0] += 1
            return min(sum(tie_prio_o[u] for u in c["b0"]), sum(tie_prio_o[u] for u in c["b1"]))

        prop_o, ne_o = obs_o.discover_best_candidate(
            cls_o, set(disc_units), rids_o[0], max_meet_arity=2, include_graph_tri=True, tie_priority_fn=tie_fn_o
        )
        assert prop_o is not None, f"{name}: no proposal found"
        assert prop_o["template_key"] == expected_template, f"{name}: got {prop_o['template_key']} != {expected_template}"
        if require_tie_fire:
            assert tie_calls_o[0] >= 2, f"{name}: coarsening tie did not fire ({tie_calls_o[0]})"

        cres_o = obs_o.certify_proposal_global_fresh(
            prop_o, cls_o, lambda u, w: r2_tab[u][w], random.Random(0), max_pairs=12, unit_priority=prio_orig
        )
        if require_certified:
            assert cres_o["certified"], f"{name}: expected certified=True, got e={cres_o['e_val']:.2f}"
        prom_o = obs_o.promote_derived_relation(prop_o["rule"], K=2) if cres_o["certified"] else None

        for _ in range(n_relabel):
            v_perm = list(range(n_v)); rng.shuffle(v_perm)
            taus = []
            for k_val in base_K:
                tau = list(range(k_val)); rng.shuffle(tau)
                taus.append(tau)
            sig_out = list(range(M)); rng.shuffle(sig_out)

            u_map = [e2idx[tuple(sorted((v_perm[x], v_perm[y])))] for (x, y) in edges]
            u_inv = [0] * n_u
            for uo, un in enumerate(u_map):
                u_inv[un] = uo
            prio_p = {u_map[u]: prio_orig[u] for u in range(n_u)}
            tie_prio_p = {u_map[u]: tie_prio_o[u] for u in range(n_u)}

            obs_p = LivingQuotientObserver(n_u, W, M, graph_n_vertices=n_v, unit_to_edge=edges, undirected_graph=True)
            rids_p = []
            for k_idx, (k_val, cnts) in enumerate(zip(base_K, base_cnts)):
                rid = obs_p.register_base_relation(k_val)
                tau = taus[k_idx]
                for un in range(n_u):
                    uo = u_inv[un]
                    obs_p.base_relations[rid]["counts"][un] = [cnts[uo][tau.index(c)] for c in range(k_val)]
                rids_p.append(rid)
            disc_p = [u_map[u] for u in disc_units]
            for uo in disc_units:
                for w in range(1 if force_unobs_ctx else W):
                    obs_p.observe_target(u_map[uo], w, sig_out[r2_tab[uo][w]])

            cls_p = [u for u in range(n_u) if obs_p.relation_map_value(rids_p[0], u) == taus[0][target_c0]]
            assert set(cls_p) == {u_map[u] for u in cls_o}
            tie_calls_p = [0]

            def tie_fn_p(c: Dict[str, Any]) -> float:
                tie_calls_p[0] += 1
                return min(sum(tie_prio_p[u] for u in c["b0"]), sum(tie_prio_p[u] for u in c["b1"]))

            prop_p, ne_p = obs_p.discover_best_candidate(
                cls_p, set(disc_p), rids_p[0], max_meet_arity=2, include_graph_tri=True, tie_priority_fn=tie_fn_p
            )
            assert prop_p is not None and ne_p == ne_o
            assert prop_p["template_key"] == prop_o["template_key"]
            assert prop_p["score"] == prop_o["score"]
            if require_tie_fire:
                assert tie_calls_p[0] >= 2
            mapped_part_o = frozenset((frozenset(u_map[u] for u in prop_o["b0"]), frozenset(u_map[u] for u in prop_o["b1"])))
            assert mapped_part_o == frozenset((prop_p["b0"], prop_p["b1"]))
            flipped = (frozenset(u_map[u] for u in prop_o["b0"]) == prop_p["b1"])

            cres_p = obs_p.certify_proposal_global_fresh(
                prop_p, cls_p, lambda un, w: sig_out[r2_tab[u_inv[un]][w]], random.Random(0), max_pairs=12, unit_priority=prio_p
            )
            assert cres_p["certified"] == cres_o["certified"]
            assert cres_p["n_pairs"] == cres_o["n_pairs"]
            assert abs(cres_p["e_val"] - cres_o["e_val"]) < 1e-12
            for (q0o, q1o, so), (q0p, q1p, sp) in zip(cres_o["pair_records"], cres_p["pair_records"]):
                exp_pair = (u_map[q1o], u_map[q0o]) if flipped else (u_map[q0o], u_map[q1o])
                assert (q0p, q1p) == exp_pair and sp == so

            # Promote ONLY if certified!
            prom_p = obs_p.promote_derived_relation(prop_p["rule"], K=2) if cres_p["certified"] else None
            assert (prom_o is None) == (prom_p is None)
            saw_neg1, saw_none = False, False
            if prom_o is not None and prom_p is not None:
                for uo in cls_o:
                    un = u_map[uo]
                    bo = obs_o.relation_map_value(prom_o, uo)
                    bp = obs_p.relation_map_value(prom_p, un)
                    if bo is None or bp is None:
                        assert bo is None and bp is None
                        saw_none = True
                        continue
                    assert bp == (1 - bo if flipped else bo)
                    for w in range(W):
                        po = prop_o["preds"][w][bo]
                        pp = prop_p["preds"][w][bp]
                        if po == -1 or pp == -1:
                            assert po == -1 and pp == -1
                            saw_neg1 = True
                        else:
                            assert sig_out[po] == pp
                if require_neg1_and_none:
                    assert saw_neg1 and saw_none, f"{name}: did not exercise both -1 and None!"
        return ne_o

    # FixA: Actual 4*K_3 U 2*C_6 on N=24 -> `tri_dir` wins AND certifies!
    n_va = 24
    ea = [(i, j) for i in range(n_va) for j in range(i + 1, n_va)]
    k3_set = {tuple(sorted(e)) for t in range(4) for e in ((3*t, 3*t+1), (3*t+1, 3*t+2), (3*t+2, 3*t))}
    c6_set = {tuple(sorted((12+6*t+i, 12+6*t+(i+1)%6))) for t in range(2) for i in range(6)}
    cnts_a = [[[0, 10] if (e in k3_set or e in c6_set) else [10, 0] for e in ea]]
    r2_a = [[(1 if e in k3_set else 0) if (e in k3_set or e in c6_set) else 2 for _ in range(2)] for e in ea]
    disc_a = [idx for idx, e in enumerate(ea) if e in k3_set][:4] + [idx for idx, e in enumerate(ea) if e in c6_set][:4]
    ne_a = verify_fixture("FixA_Tri", n_va, [2], cnts_a, r2_a, 1, disc_a, ("GRAPH", 0, "tri_dir"), require_certified=True)

    # FixB: 2*K_{1,5} (10 edges, deg_eq=0) U 2*C_5 (10 edges, deg_eq=1) on N=22 -> `deg_eq` wins AND certifies!
    n_vb = 22
    eb = [(i, j) for i in range(n_vb) for j in range(i + 1, n_vb)]
    star_e = {tuple(sorted((6*t, 6*t+k))) for t in range(2) for k in range(1, 6)}  # 10 edges, deg (5,1) -> deg_eq=0
    cyc5_e = {tuple(sorted((12+5*t+i, 12+5*t+(i+1)%5))) for t in range(2) for i in range(5)}  # 10 edges, deg (2,2) -> deg_eq=1
    cnts_b = [[[0, 10] if (e in star_e or e in cyc5_e) else [10, 0] for e in eb]]
    r2_b = [[(1 if e in star_e else 0) if (e in star_e or e in cyc5_e) else 2 for _ in range(2)] for e in eb]
    disc_b = [idx for idx, e in enumerate(eb) if e in star_e][:2] + [idx for idx, e in enumerate(eb) if e in cyc5_e][:2]
    ne_b = verify_fixture("FixB_DegEq", n_vb, [2], cnts_b, r2_b, 1, disc_b, ("GRAPH", 0, "deg_eq"), require_certified=True)

    # FixC: XOR meet + unobserved context w=1 (forces -1 abstention) + tied None unit -> certifies!
    n_vc = 10
    ec = [(i, j) for i in range(n_vc) for j in range(i + 1, n_vc)]
    c1_c = [[10, 0, 0] if i < 24 else [0, 10, 0] for i in range(len(ec))]
    ca_c = [[10, 0] if ((i // 2) % 2 == 0) else [0, 10] for i in range(len(ec))]
    cb_c = [[10, 0] if (i % 2 == 0) else [0, 10] for i in range(len(ec))]
    ca_c[23] = [2, 2]  # Tied -> None outside disc
    r2_c = [[((i // 2) % 2) ^ (i % 2) for _ in range(2)] for i in range(len(ec))]
    ne_c = verify_fixture(
        "FixC_XOR_Abst", n_vc, [3, 2, 2], [c1_c, ca_c, cb_c], r2_c, 0, list(range(8)), ("MEET", (1, 2)),
        force_unobs_ctx=True, require_certified=True, require_neg1_and_none=True,
    )

    # FixD: Complete K_9 (36 edges, constant graph feats) + symmetric 3-color coarsening tie!
    n_vd = 9
    ed = [(i, j) for i in range(n_vd) for j in range(i + 1, n_vd)]
    c0_d = [[10, 0] for _ in range(len(ed))]
    ra_d = [[10 if (i % 3 == c) else 0 for c in range(3)] for i in range(len(ed))]
    # Disc indices 0..7: color 0 (0,3,6)->0, color 1 (1,4,7)->1, color 2 (2->0, 5->1) => exact tie ({0},{1,2}) vs ({0,2},{1})!
    r2_d = []
    for i in range(len(ed)):
        if i % 3 == 0:
            v = 0
        elif i % 3 == 1:
            v = 1
        else:
            v = 0 if i == 2 else (1 if i == 5 else (i % 2))
        r2_d.append([v, v])
    ne_d = verify_fixture(
        "FixD_CoarsenTie", n_vd, [2, 3], [c0_d, ra_d], r2_d, 0, list(range(8)), ("MEET", (1,)),
        require_certified=False, require_tie_fire=True,
    )

    print(
        f"[3-Unit] Production regression & equivariance ({n_relabel} random relabelings/fixture): "
        f"PASS (2-edge deg_eq; drop-None contrast; cert guards; "
        f"FixA tri_dir[ne={ne_a},cert], FixB deg_eq[ne={ne_b},cert], FixC XOR+-1[ne={ne_c},cert], FixD tie[ne={ne_d}] all 0-delta)"
    )


def run_module_3(seed_offset: int) -> None:
    print("\n" + "=" * 78)
    print("MODULE 3: EXPERIENCE-BORN LABEL-EQUIVARIANT GRAMMAR & SELECTION CERTIFICATION")
    print("=" * 78)

    _run_3_unit_production_tests(seed_offset)

    # -------------------------------------------------------------------------
    # [3A] TriangleRift (Small Equivariant Grammar vs Generic CommonNeighbor-Med vs ClassMaj)
    # -------------------------------------------------------------------------
    print("\n[3A] TriangleRift — Small Equivariant Grammar vs Strong Baselines (W=2, off-grid eta1=0.09/eta2=0.05)")
    n_seeds_3a = 30
    M, W = 4, 2
    eta2 = 0.05  # off-grid

    for reg_name, n_q_r1, eta1_r in [
        ("2K6_vs_K66M_Clean", 0, 0.0),
        ("2K6_vs_K66M_Noisy3q", 3, 0.09),
        ("2K6_vs_K66M_Harsh1q", 1, 0.09),
    ]:
        pols = ["NoSplit-ClassMaj", "DegEq-Only", "CommonNeighbor-Med", "LQ-EquivGrammar"]
        stats: Dict[str, Dict[str, List[float]]] = {p: defaultdict(list) for p in pols}
        edge_err_list, tri_err_list = [], []

        for s in range(n_seeds_3a):
            rng_w = random.Random(make_seed(seed_offset, "3A_world", reg_name, s))
            n_v, edges, r1_true, tri_true = _build_graph_3a_redundant(rng_w)
            n_u = len(edges)
            c0_all = [u for u in range(n_u) if r1_true[u] == 0]
            c0_1 = [u for u in c0_all if tri_true[u] == 1]
            c0_0 = [u for u in c0_all if tri_true[u] == 0]
            rng_w.shuffle(c0_1); rng_w.shuffle(c0_0)
            ho_units = c0_1[:8] + c0_0[:8]
            rng_w.shuffle(ho_units)
            ho_set = set(ho_units)
            lifts = _make_injective_lifts(rng_w, 4, M, W)
            r2_true = [[lifts[w][tri_true[u]] if r1_true[u] == 0 else lifts[w][r1_true[u] + 1] for w in range(W)] for u in range(n_u)]

            rng_p1 = random.Random(make_seed(seed_offset, "3A_p1", reg_name, s))
            r1_counts = [[0, 0, 0] for _ in range(n_u)]
            for u in range(n_u):
                if n_q_r1 == 0:
                    r1_counts[u][r1_true[u]] = 10
                else:
                    for _ in range(n_q_r1):
                        r1_counts[u][depolarize_sample(rng_p1, r1_true[u], 3, eta1_r)] += 1

            tmp_obs = LivingQuotientObserver(n_u, W, M, graph_n_vertices=n_v, unit_to_edge=edges)
            r1_tmp = tmp_obs.register_base_relation(3)
            tmp_obs.base_relations[r1_tmp]["counts"] = copy.deepcopy(r1_counts)
            gf = tmp_obs._graph_unit_features(r1_tmp)
            edge_err_list.append(sum(1 for u in range(n_u) if tmp_obs.relation_map_value(r1_tmp, u) != r1_true[u]) / n_u)
            tri_err_list.append(sum(1 for u in c0_all if gf["tri_dir"][u] != tri_true[u]) / len(c0_all))

            bel_c0_act = [u for u in range(n_u) if u not in ho_set and tmp_obs.relation_map_value(r1_tmp, u) == 0]
            rng_d = random.Random(make_seed(seed_offset, "3A_disc", reg_name, s))
            rng_d.shuffle(bel_c0_act)
            disc_u = bel_c0_act[:16]
            disc_obs = [(u, w, depolarize_sample(rng_d, r2_true[u][w], M, eta2)) for u in disc_u for w in range(W)]

            for pol in pols:
                # Common random numbers across policies for fair low-variance comparison!
                rng_p = random.Random(make_seed(seed_offset, "3A_crn_p", reg_name, s))
                rng_ch = random.Random(make_seed(seed_offset, "3A_crn_ch", reg_name, s))
                obs = LivingQuotientObserver(n_u, W, M, graph_n_vertices=n_v, unit_to_edge=edges)
                r1_id = obs.register_base_relation(3)
                obs.base_relations[r1_id]["counts"] = copy.deepcopy(r1_counts)
                for u, w, z in disc_obs:
                    obs.observe_target(u, w, z)

                def q_r2(u: int, w: int) -> int:
                    return depolarize_sample(rng_ch, r2_true[u][w], M, eta2)

                if pol == "NoSplit-ClassMaj":
                    acc_m, cov_m, sel_m = _eval_ho_with_majority_fallback(obs, None, False, disc_u, ho_units, r2_true)
                    stats[pol]["cert"].append(0.0)
                    stats[pol]["ho_fall"].append(acc_m)
                    stats[pol]["ho_cov"].append(cov_m)
                    if cov_m > 0:
                        stats[pol]["sel_acc"].append(sel_m)
                    continue

                if pol == "CommonNeighbor-Med":
                    edge_map = {}
                    for u_i, (x, y) in enumerate(edges):
                        mv = obs.relation_map_value(r1_id, u_i)
                        edge_map[(x, y)] = mv
                        edge_map[(y, x)] = mv
                    cn_raw: Dict[int, Optional[int]] = {}
                    for u_i in set(bel_c0_act) | ho_set:
                        x, y = edges[u_i]
                        c = edge_map[(x, y)]
                        if c is None:
                            cn_raw[u_i] = None  # Explicit abstain on unknown MAP color (no None==None!)
                        else:
                            cn_raw[u_i] = sum(
                                1 for z in range(n_v) if z != x and z != y and edge_map.get((x, z)) == c and edge_map.get((z, y)) == c
                            )
                    act_vals = sorted(v for u_i in bel_c0_act if (v := cn_raw[u_i]) is not None)
                    thr_cn = max(1, act_vals[len(act_vals) // 2]) if act_vals else 1
                    cn_bin = {u_i: (None if cn_raw[u_i] is None else (1 if cn_raw[u_i] >= thr_cn else 0)) for u_i in cn_raw}
                    b0 = frozenset(u for u in bel_c0_act if cn_bin[u] == 0)
                    b1 = frozenset(u for u in bel_c0_act if cn_bin[u] == 1)
                    if b0 and b1:
                        _, preds = obs._score_binary_split_on_discovery(list(b0), list(b1), set(disc_u))
                        prop = {"b0": b0, "b1": b1, "preds": preds, "rule": {}}
                        cres = obs.certify_proposal_global_fresh(prop, bel_c0_act, q_r2, rng_p, max_pairs=14)
                        maj_ctx = _discovery_unsplit_majority(obs, disc_u)
                        cov_c, sel_c, fall_c = 0, 0.0, 0.0
                        for u_h in ho_units:
                            # Gate on believed class 0 (no oracle routing!)
                            in_bel = (obs.relation_map_value(r1_id, u_h) == 0)
                            bit = cn_bin[u_h] if (cres["certified"] and in_bel) else None
                            for w in range(W):
                                if bit is not None and preds[w][bit] >= 0:
                                    cov_c += 1
                                    h = 1.0 if preds[w][bit] == r2_true[u_h][w] else 0.0
                                    sel_c += h
                                    fall_c += h
                                else:
                                    mj = maj_ctx[w]
                                    fall_c += (1.0 / len(mj)) if r2_true[u_h][w] in mj else 0.0
                        tot = len(ho_units) * W
                        stats[pol]["cert"].append(float(cres["certified"]))
                        stats[pol]["ho_fall"].append(fall_c / tot)
                        stats[pol]["ho_cov"].append(cov_c / tot)
                        if cov_c > 0:
                            stats[pol]["sel_acc"].append(sel_c / cov_c)
                    else:
                        acc_m, cov_m, _ = _eval_ho_with_majority_fallback(obs, None, False, disc_u, ho_units, r2_true)
                        stats[pol]["cert"].append(0.0)
                        stats[pol]["ho_fall"].append(acc_m)
                        stats[pol]["ho_cov"].append(cov_m)
                    continue

                prop, _ = obs.discover_best_candidate(
                    class_units=bel_c0_act,
                    disc_units=set(disc_u),
                    primary_rel_id=r1_id,
                    max_meet_arity=1,
                    include_graph_tri=(pol != "DegEq-Only"),
                    include_deg_only=(pol == "DegEq-Only"),
                    rng_tie=rng_p,
                )
                if prop is not None:
                    cres = obs.certify_proposal_global_fresh(prop, bel_c0_act, q_r2, rng_p, max_pairs=14)
                    acc_f, cov_f, sel_f = _eval_ho_with_majority_fallback(
                        obs, prop, cres["certified"], disc_u, ho_units, r2_true, gate_rel_and_color=(r1_id, 0)
                    )
                    stats[pol]["cert"].append(float(cres["certified"]))
                    stats[pol]["ho_fall"].append(acc_f)
                    stats[pol]["ho_cov"].append(cov_f)
                    if cov_f > 0:
                        stats[pol]["sel_acc"].append(sel_f)
                else:
                    acc_m, cov_m, _ = _eval_ho_with_majority_fallback(obs, None, False, disc_u, ho_units, r2_true)
                    stats[pol]["cert"].append(0.0)
                    stats[pol]["ho_fall"].append(acc_m)
                    stats[pol]["ho_cov"].append(cov_m)

        print(f"  Regime {reg_name:<21} | EdgeErr={100*mean_se(edge_err_list)[0]:4.1f}% | TriFeatErr(true c0)={100*mean_se(tri_err_list)[0]:4.1f}% (split eval believed-class gated)")
        for pol in pols:
            cn = int(sum(stats[pol]["cert"]))
            hf, hf_se = mean_se(stats[pol]["ho_fall"])
            hc, _ = mean_se(stats[pol]["ho_cov"])
            sa = f"{100*mean_se(stats[pol]['sel_acc'])[0]:5.1f}%" if stats[pol]["sel_acc"] else "  n/a "
            print(f"    {pol:<20}: Cert={cn:2d}/{n_seeds_3a} | HO_FallMaj={100*hf:5.1f}±{100*hf_se:4.1f}% | Cov={100*hc:5.1f}% | SelAcc={sa}")

    # Fragility diagnostic: K_3 vs C_6 (exact 1 triangle per edge, N=36, 30 seeds)
    print("  Fragility diagnostic (K_3 vs C_6, 1 triangle/edge, N=36, 30 seeds):")
    for reg_name, n_q_r1, eta1_r in [("K3_C6_Clean", 0, 0.0), ("K3_C6_Noisy3q_0.09", 3, 0.09), ("K3_C6_Harsh1q_0.09", 1, 0.09)]:
        e_errs, t_errs, certs = [], [], 0
        for s in range(30):
            rng_w = random.Random(make_seed(seed_offset, "3A_frag", reg_name, s))
            n_v, edges, r1_true, tri_true = _build_graph_3a_fragile_k3_c6(rng_w)
            n_u = len(edges)
            c0_all = [u for u in range(n_u) if r1_true[u] == 0]
            lifts = _make_injective_lifts(rng_w, 4, M, W)
            r2_true = [[lifts[w][tri_true[u]] if r1_true[u] == 0 else lifts[w][r1_true[u] + 1] for w in range(W)] for u in range(n_u)]
            rng_p1 = random.Random(make_seed(seed_offset, "3A_frag_p1", reg_name, s))
            r1_counts = [[0, 0, 0] for _ in range(n_u)]
            for u in range(n_u):
                if n_q_r1 == 0:
                    r1_counts[u][r1_true[u]] = 10
                else:
                    for _ in range(n_q_r1):
                        r1_counts[u][depolarize_sample(rng_p1, r1_true[u], 3, eta1_r)] += 1
            obs = LivingQuotientObserver(n_u, W, M, graph_n_vertices=n_v, unit_to_edge=edges)
            r1_id = obs.register_base_relation(3)
            obs.base_relations[r1_id]["counts"] = r1_counts
            gf = obs._graph_unit_features(r1_id)
            e_errs.append(sum(1 for u in range(n_u) if obs.relation_map_value(r1_id, u) != r1_true[u]) / n_u)
            t_errs.append(sum(1 for u in c0_all if gf["tri_dir"][u] != tri_true[u]) / len(c0_all))
            bel_c0 = [u for u in range(n_u) if obs.relation_map_value(r1_id, u) == 0]
            rng_d = random.Random(make_seed(seed_offset, "3A_frag_d", reg_name, s))
            rng_d.shuffle(bel_c0)
            disc_u = bel_c0[:10]
            for u in disc_u:
                for w in range(W):
                    obs.observe_target(u, w, depolarize_sample(rng_d, r2_true[u][w], M, eta2))
            prop, _ = obs.discover_best_candidate(bel_c0, set(disc_u), r1_id, max_meet_arity=1, include_graph_tri=True, rng_tie=rng_d)
            if prop is not None:
                cres = obs.certify_proposal_global_fresh(prop, bel_c0, lambda u, w: depolarize_sample(rng_d, r2_true[u][w], M, eta2), rng_d, max_pairs=13)
                certs += int(cres["certified"])
        print(f"    {reg_name:<19}: EdgeErr={100*mean_se(e_errs)[0]:4.1f}% | TriFeatErr={100*mean_se(t_errs)[0]:4.1f}% | Cert={certs:2d}/30")

    # -------------------------------------------------------------------------
    # [3B] Multi-Relation Synergy (XOR & AND Control vs NoSplit-ClassMaj)
    # -------------------------------------------------------------------------
    print("\n[3B] Multi-Relation Synergy (XOR & AND Control vs NoSplit-ClassMaj, off-grid eta_f=0.09, 30 seeds)")
    n_seeds_3b = 30
    N_c = 64
    for task_name, fn_y in [("SynergyXOR", lambda a, b: a ^ b), ("SynergyAND_Control", lambda a, b: a & b)]:
        for feat_mode, n_q_f, eta_f in [("CleanFeat", 0, 0.0), ("NoisyFeat_3q_0.09", 3, 0.09)]:
            pols_3b = ["NoSplit-ClassMaj", "SingleRel-Grammar", "LQ-PairwiseMeet"]
            st_3b: Dict[str, Dict[str, List[float]]] = {p: defaultdict(list) for p in pols_3b}
            feat_err_ab = []
            for s in range(n_seeds_3b):
                rng_w = random.Random(make_seed(seed_offset, "3B_w", task_name, feat_mode, s))
                triples = [(a, b, c) for a in (0, 1) for b in (0, 1) for c in (0, 1) for _ in range(8)]
                rng_w.shuffle(triples)
                ra_t = [x[0] for x in triples]
                rb_t = [x[1] for x in triples]
                y_t = [fn_y(ra_t[u], rb_t[u]) for u in range(N_c)]
                lifts = _make_injective_lifts(rng_w, 2, M, W)
                r2_true = [[lifts[w][y_t[u]] for w in range(W)] for u in range(N_c)]

                ho_u, act_u = [], []
                by_oct: Dict[Tuple[int, int, int], List[int]] = defaultdict(list)
                for u, t3 in enumerate(triples):
                    by_oct[t3].append(u)
                for oct_list in by_oct.values():
                    ho_u.extend(oct_list[:2])
                    act_u.extend(oct_list[2:])
                rng_w.shuffle(ho_u); rng_w.shuffle(act_u)

                rng_p1 = random.Random(make_seed(seed_offset, "3B_p1", task_name, feat_mode, s))
                ca = [[0, 0] for _ in range(N_c)]
                cb = [[0, 0] for _ in range(N_c)]
                for u in range(N_c):
                    if n_q_f == 0:
                        ca[u][ra_t[u]] = 10; cb[u][rb_t[u]] = 10
                    else:
                        for _ in range(n_q_f):
                            ca[u][depolarize_sample(rng_p1, ra_t[u], 2, eta_f)] += 1
                            cb[u][depolarize_sample(rng_p1, rb_t[u], 2, eta_f)] += 1
                ra_est = [0 if ca[u][0] >= ca[u][1] else 1 for u in range(N_c)]
                rb_est = [0 if cb[u][0] >= cb[u][1] else 1 for u in range(N_c)]
                feat_err_ab.append(sum(1 for u in range(N_c) if fn_y(ra_est[u], rb_est[u]) != y_t[u]) / N_c)

                rng_d = random.Random(make_seed(seed_offset, "3B_disc", task_name, feat_mode, s))
                act_sh = list(act_u); rng_d.shuffle(act_sh)
                disc_u = act_sh[:16]
                disc_obs = [(u, w, depolarize_sample(rng_d, r2_true[u][w], M, eta2)) for u in disc_u for w in range(W)]

                for pol in pols_3b:
                    rng_p = random.Random(make_seed(seed_offset, "3B_crn_p", task_name, feat_mode, s))
                    rng_ch = random.Random(make_seed(seed_offset, "3B_crn_ch", task_name, feat_mode, s))
                    obs = LivingQuotientObserver(N_c, W, M)
                    r1_id = obs.register_base_relation(2)
                    ra_id = obs.register_base_relation(2)
                    rb_id = obs.register_base_relation(2)
                    for u in range(N_c):
                        obs.base_relations[r1_id]["counts"][u][0] = 10
                    obs.base_relations[ra_id]["counts"] = copy.deepcopy(ca)
                    obs.base_relations[rb_id]["counts"] = copy.deepcopy(cb)
                    for u, w, z in disc_obs:
                        obs.observe_target(u, w, z)

                    if pol == "NoSplit-ClassMaj":
                        af, cf, _ = _eval_ho_with_majority_fallback(obs, None, False, disc_u, ho_u, r2_true)
                        st_3b[pol]["cert"].append(0.0)
                        st_3b[pol]["ho_fall"].append(af)
                        st_3b[pol]["ho_cov"].append(cf)
                        continue

                    prop, _ = obs.discover_best_candidate(
                        act_u, set(disc_u), r1_id,
                        max_meet_arity=1 if pol == "SingleRel-Grammar" else 2,
                        include_graph_tri=False, rng_tie=rng_p,
                    )
                    if prop is not None:
                        cres = obs.certify_proposal_global_fresh(
                            prop, act_u, lambda u, w: depolarize_sample(rng_ch, r2_true[u][w], M, eta2), rng_p, max_pairs=16
                        )
                        af, cf, sf = _eval_ho_with_majority_fallback(obs, prop, cres["certified"], disc_u, ho_u, r2_true)
                        st_3b[pol]["cert"].append(float(cres["certified"]))
                        st_3b[pol]["ho_fall"].append(af)
                        st_3b[pol]["ho_cov"].append(cf)
                        if cf > 0:
                            st_3b[pol]["sel_acc"].append(sf)
                    else:
                        af, cf, _ = _eval_ho_with_majority_fallback(obs, None, False, disc_u, ho_u, r2_true)
                        st_3b[pol]["cert"].append(0.0)
                        st_3b[pol]["ho_fall"].append(af)
                        st_3b[pol]["ho_cov"].append(cf)
            print(f"  {task_name:<19} ({feat_mode:<17}, CompFeatErr={100*mean_se(feat_err_ab)[0]:4.1f}%):")
            for pol in pols_3b:
                cn = int(sum(st_3b[pol]["cert"]))
                hf, hf_se = mean_se(st_3b[pol]["ho_fall"])
                hc, _ = mean_se(st_3b[pol]["ho_cov"])
                sa = f"{100*mean_se(st_3b[pol]['sel_acc'])[0]:5.1f}%" if st_3b[pol]["sel_acc"] else "  n/a "
                print(f"    {pol:<20}: Cert={cn:2d}/{n_seeds_3b} | HO_FallMaj={100*hf:5.1f}±{100*hf_se:4.1f}% | Cov={100*hc:5.1f}% | SelAcc={sa}")

    # -------------------------------------------------------------------------
    # [3C/3D] Negative Boundaries (Randomized Discovery in 3C; Deterministic 0-Cand in 3D)
    # -------------------------------------------------------------------------
    print("\n[3C/3D] Negative Boundaries: Automorphism Barrier vs 3-Node Grammar Limit (30 seeds each)")
    prop_3c, cert_3c, ho_3c, cov_3c = 0, 0, [], []
    for s in range(30):
        rng_w = random.Random(make_seed(seed_offset, "3C", s))
        obs = LivingQuotientObserver(64, W, M)
        r1_id = obs.register_base_relation(2)
        ra_id = obs.register_base_relation(2)
        rb_id = obs.register_base_relation(2)
        y_t = [0] * 64
        for k in range(32):
            a_v, b_v = (k // 2) % 2, k % 2
            flip = rng_w.randrange(2)
            for j in (0, 1):
                u = 2 * k + j
                obs.base_relations[r1_id]["counts"][u][0] = 10
                obs.base_relations[ra_id]["counts"][u][a_v] = 10
                obs.base_relations[rb_id]["counts"][u][b_v] = 10
                y_t[u] = j ^ flip
        lifts = _make_injective_lifts(rng_w, 2, M, W)
        r2_true = [[lifts[w][y_t[u]] for w in range(W)] for u in range(64)]
        ho_u = list(range(16))  # 8 complete twin pairs reserved as HO
        act_u = list(range(16, 64))
        rng_w.shuffle(act_u)  # Randomized discovery so twin pairs are NOT artificially balanced!
        disc_u = act_u[:16]
        for u in disc_u:
            for w in range(W):
                obs.observe_target(u, w, depolarize_sample(rng_w, r2_true[u][w], M, eta2))
        prop, _ = obs.discover_best_candidate(act_u, set(disc_u), r1_id, max_meet_arity=2, include_graph_tri=False, rng_tie=rng_w)
        if prop is not None:
            prop_3c += 1
            cres = obs.certify_proposal_global_fresh(prop, act_u, lambda u, w: depolarize_sample(rng_w, r2_true[u][w], M, eta2), rng_w, max_pairs=16)
            af, cf, _ = _eval_ho_with_majority_fallback(obs, prop, cres["certified"], disc_u, ho_u, r2_true)
            cert_3c += int(cres["certified"])
            ho_3c.append(af); cov_3c.append(cf)
        else:
            af, cf, _ = _eval_ho_with_majority_fallback(obs, None, False, disc_u, ho_u, r2_true)
            ho_3c.append(af); cov_3c.append(cf)
    print(f"  3C AutomorphismBarrier (30 seeds, rand disc): Proposals={prop_3c}/30 | Cert={fmt_rate(cert_3c, 30)} | HO_FallMaj={100*mean_se(ho_3c)[0]:4.1f}% (Cov={100*mean_se(cov_3c)[0]:4.1f}%)")

    cert_3d, n_cand_3d = 0, []
    for s in range(30):
        rng_w = random.Random(make_seed(seed_offset, "3D", s))
        n_v, edges, r1_true, lbl = _build_graph_3d_c4_vs_c8(rng_w)
        n_u = len(edges)
        obs = LivingQuotientObserver(n_u, W, M, graph_n_vertices=n_v, unit_to_edge=edges)
        r1_id = obs.register_base_relation(3)
        for u in range(n_u):
            obs.base_relations[r1_id]["counts"][u][r1_true[u]] = 10
        c0 = [u for u in range(n_u) if r1_true[u] == 0]
        lifts = _make_injective_lifts(rng_w, 2, M, W)
        r2_true = [[lifts[w][lbl[u]] if r1_true[u] == 0 else 0 for w in range(W)] for u in range(n_u)]
        disc_u = c0[:12]
        for u in disc_u:
            for w in range(W):
                obs.observe_target(u, w, depolarize_sample(rng_w, r2_true[u][w], M, eta2))
        prop, n_ev = obs.discover_best_candidate(c0, set(disc_u), r1_id, max_meet_arity=1, include_graph_tri=True, rng_tie=rng_w)
        n_cand_3d.append(float(n_ev))
        if prop is not None:
            cres = obs.certify_proposal_global_fresh(prop, c0, lambda u, w: depolarize_sample(rng_w, r2_true[u][w], M, eta2), rng_w, max_pairs=10)
            cert_3d += int(cres["certified"])
    print(f"  3D GrammarLimit (4C4 vs 2C8, 30 seeds, deterministic): NonTrivCands={mean_se(n_cand_3d)[0]:.1f} | Cert={cert_3d}/30")

    # -------------------------------------------------------------------------
    # [3E] Independent Certification FWER Study (60 seeds, shuffled triples, 5 clean arms)
    # -------------------------------------------------------------------------
    print("\n[3E] Independent Certification FWER Study (60 seeds each, alpha=0.05, A1=30/A2=90)")
    n_fwer = 60
    for null_name, n_ones in [("Unstruct_50_50", 32), ("Unstruct_75_25", 16)]:
        fp_naive_unif = 0
        fp_oracle_reuse = 0
        fp_sameprop_reuse = 0
        fp_sameprop_fresh = 0
        fp_global_fresh = 0
        sp_props1, sp_props2 = 0, 0
        gf_props1, gf_props2, gf_pairs1_sum, gf_pairs2_sum = 0, 0, 0, 0
        gf_fp_given_p = 0

        for s in range(n_fwer):
            rng_w = random.Random(make_seed(seed_offset, "3E", null_name, s))
            y_unstruct = [1] * n_ones + [0] * (64 - n_ones)
            rng_w.shuffle(y_unstruct)
            lifts = _make_injective_lifts(rng_w, 2, M, W)
            r2_true = [[lifts[w][y_unstruct[u]] for w in range(W)] for u in range(64)]
            triples = [(a, b, c) for a in (0, 1) for b in (0, 1) for c in (0, 1) for _ in range(8)]
            # Shuffle triples per seed so Ra, Rb, Rc all vary across disc_u (fixes degenerate selection!)
            random.Random(make_seed(seed_offset, "3E_triples", null_name, s)).shuffle(triples)

            def make_obs_3e() -> Tuple[LivingQuotientObserver, int]:
                o = LivingQuotientObserver(64, W, M, alpha_lifetime=0.05)
                r0 = o.register_base_relation(2)
                ra = o.register_base_relation(2)
                rb = o.register_base_relation(2)
                rc = o.register_base_relation(2)
                for u in range(64):
                    o.base_relations[r0]["counts"][u][0] = 10
                    o.base_relations[ra]["counts"][u][triples[u][0]] = 10
                    o.base_relations[rb]["counts"][u][triples[u][1]] = 10
                    o.base_relations[rc]["counts"][u][triples[u][2]] = 10
                return (o, r0)

            all_u = list(range(64))
            disc_u = all_u[:12]
            rng_d0 = random.Random(make_seed(seed_offset, "3E_disc", null_name, s))
            disc_obs = [(u, w, depolarize_sample(rng_d0, r2_true[u][w], M, eta2)) for u in disc_u for w in range(W)]

            # 1. Naive-UnifNull(1/4) (wrong-null misspecification stress test)
            obs1, _ = make_obs_3e()
            rng1 = random.Random(make_seed(seed_offset, "3E_nu", null_name, s))
            for u, w, z in disc_obs:
                obs1.observe_target(u, w, z)
            c_maj = [0] * M
            for u in disc_u:
                for z in range(M):
                    c_maj[z] += obs1.r2_counts[u][0][z]
            y_maj = argmax_equivariant([float(v) for v in c_maj], rng1, tol=0.0)
            e_naive = 1.0
            for u in all_u[12:36]:
                z = depolarize_sample(rng1, r2_true[u][0], M, eta2)
                e_naive *= (0.60 / 0.25) if z == y_maj else (0.40 / 0.75)
                if e_naive >= 20.0:
                    fp_naive_unif += 1
                    break

            # 2. Oracle-Aided Reuse Stress Test (32 pairs, fixed partition, known lifts -> gpt-6.2-sol CE!)
            rng2 = random.Random(make_seed(seed_offset, "3E_or", null_name, s))
            u0s = [u for u in range(64) if triples[u][0] == 0]
            u1s = [u for u in range(64) if triples[u][0] == 1]
            rng2.shuffle(u0s); rng2.shuffle(u1s)
            y0_f, y1_f = lifts[0][0], lifts[0][1]
            p1_s, pos_p, hit_or = [], [], False
            for t in range(32):
                q0, q1 = u0s[t], u1s[t]
                z0 = depolarize_sample(rng2, r2_true[q0][0], M, eta2)
                z1 = depolarize_sample(rng2, r2_true[q1][0], M, eta2)
                sc = (int(z0 == y0_f) + int(z1 == y1_f)) - (int(z0 == y1_f) + int(z1 == y0_f))
                sg = 1 if sc > 0 else (-1 if sc < 0 else 0)
                p1_s.append(sg)
                if sg > 0:
                    pos_p.append((q0, q1))
                if paired_sign_evalue(p1_s) >= 30.0:
                    hit_or = True
            if not hit_or and pos_p:
                p2_s = []
                for q0, q1 in pos_p[:12]:
                    z0 = depolarize_sample(rng2, r2_true[q0][0], M, eta2)
                    z1 = depolarize_sample(rng2, r2_true[q1][0], M, eta2)
                    sc = (int(z0 == y0_f) + int(z1 == y1_f)) - (int(z0 == y1_f) + int(z1 == y0_f))
                    p2_s.append(1 if sc > 0 else (-1 if sc < 0 else 0))
                    if paired_sign_evalue(p2_s) >= 90.0:
                        hit_or = True
                        break
            if hit_or:
                fp_oracle_reuse += 1

            # 3 & 4. Strictly Matched Same-Proposal Slot-2 Contrast (IDENTICAL prop1, Stage-1 outcome,
            #        contrast schedule, and 14-pair Slot-2 cap; varies ONLY pair eligibility: reuse vs fresh!)
            obs_m, r0_m = make_obs_3e()
            rng_m = random.Random(make_seed(seed_offset, "3E_crn", null_name, s))
            for u, w, z in disc_obs:
                obs_m.observe_target(u, w, z)
            hit_sp_reuse = False
            hit_sp_fresh = False
            prop1_m, _ = obs_m.discover_best_candidate(all_u, set(obs_m.global_target_revealed), r0_m, max_meet_arity=2, include_graph_tri=False, rng_tie=rng_m)
            if prop1_m is not None:
                sp_props1 += 1
                c1_m = obs_m.certify_proposal_global_fresh(prop1_m, all_u, lambda u, w: depolarize_sample(rng_m, r2_true[u][w], M, eta2), rng_m, max_pairs=12)
                if c1_m["certified"]:
                    hit_sp_reuse = True
                    hit_sp_fresh = True
                else:
                    sp_props2 += 1
                    pos_m = [(q0, q1) for (q0, q1, sg) in c1_m["pair_records"] if sg > 0]
                    fresh_u0 = [u for u in all_u if u not in obs_m.global_target_revealed and u in prop1_m["b0"]]
                    fresh_u1 = [u for u in all_u if u not in obs_m.global_target_revealed and u in prop1_m["b1"]]
                    rng_m.shuffle(fresh_u0); rng_m.shuffle(fresh_u1)
                    extra_p = list(zip(fresh_u0, fresh_u1))
                    contrast_c = [w for w, (a0, a1) in enumerate(prop1_m["preds"]) if a0 >= 0 and a1 >= 0 and a0 != a1]

                    # Arm 3: SameProp-ReuseSlot2 (re-queries Stage-1 positive pairs first, then fresh)
                    rng_r2 = random.Random(make_seed(seed_offset, "3E_sp_slot2", null_name, s))
                    p2_r_signs = []
                    for t_i, (q0, q1) in enumerate((pos_m + extra_p)[:14]):
                        w = contrast_c[t_i % len(contrast_c)]
                        y0, y1 = prop1_m["preds"][w]
                        z0 = depolarize_sample(rng_r2, r2_true[q0][w], M, eta2)
                        z1 = depolarize_sample(rng_r2, r2_true[q1][w], M, eta2)
                        sc = (int(z0 == y0) + int(z1 == y1)) - (int(z0 == y1) + int(z1 == y0))
                        p2_r_signs.append(1 if sc > 0 else (-1 if sc < 0 else 0))
                        if paired_sign_evalue(p2_r_signs) >= 90.0:
                            hit_sp_reuse = True
                            break

                    # Arm 4: SameProp-FreshSlot2 (strictly fresh pairs only, same prop1 & schedule & cap!)
                    rng_f2 = random.Random(make_seed(seed_offset, "3E_sp_slot2", null_name, s))
                    p2_f_signs = []
                    for t_i, (q0, q1) in enumerate(extra_p[:14]):
                        w = contrast_c[t_i % len(contrast_c)]
                        y0, y1 = prop1_m["preds"][w]
                        z0 = depolarize_sample(rng_f2, r2_true[q0][w], M, eta2)
                        z1 = depolarize_sample(rng_f2, r2_true[q1][w], M, eta2)
                        sc = (int(z0 == y0) + int(z1 == y1)) - (int(z0 == y1) + int(z1 == y0))
                        p2_f_signs.append(1 if sc > 0 else (-1 if sc < 0 else 0))
                        if paired_sign_evalue(p2_f_signs) >= 90.0:
                            hit_sp_fresh = True
                            break
            if hit_sp_reuse:
                fp_sameprop_reuse += 1
            if hit_sp_fresh:
                fp_sameprop_fresh += 1

            # 5. GlobalFresh-Adaptive2Slot (Production Theorem 51.3: 2 adaptive discover->cert slots!)
            obs3, r0_3 = make_obs_3e()
            rng3 = random.Random(make_seed(seed_offset, "3E_crn", null_name, s))
            for u, w, z in disc_obs:
                obs3.observe_target(u, w, z)
            hit_gf = False
            made_any_p = False
            prop1, _ = obs3.discover_best_candidate(all_u, set(obs3.global_target_revealed), r0_3, max_meet_arity=2, include_graph_tri=False, rng_tie=rng3)
            if prop1 is not None:
                gf_props1 += 1
                made_any_p = True
                c1 = obs3.certify_proposal_global_fresh(prop1, all_u, lambda u, w: depolarize_sample(rng3, r2_true[u][w], M, eta2), rng3, max_pairs=12)
                gf_pairs1_sum += c1["n_pairs"]
                if c1["certified"]:
                    hit_gf = True
            if not hit_gf:
                prop2, _ = obs3.discover_best_candidate(all_u, set(obs3.global_target_revealed), r0_3, max_meet_arity=2, include_graph_tri=False, rng_tie=rng3)
                if prop2 is not None:
                    gf_props2 += 1
                    made_any_p = True
                    c2 = obs3.certify_proposal_global_fresh(prop2, all_u, lambda u, w: depolarize_sample(rng3, r2_true[u][w], M, eta2), rng3, max_pairs=14)
                    gf_pairs2_sum += c2["n_pairs"]
                    if c2["certified"]:
                        hit_gf = True
            if hit_gf:
                fp_global_fresh += 1
                if made_any_p:
                    gf_fp_given_p += 1

        print(f"  Null {null_name:<15}:")
        print(f"    Naive-UnifNull(1/4):         FP = {fmt_rate(fp_naive_unif, n_fwer)}")
        print(f"    Oracle-ReuseCert (CE 32p):   FP = {fmt_rate(fp_oracle_reuse, n_fwer)}")
        print(f"    SameProp-ReuseSlot2 (12p):   FP = {fmt_rate(fp_sameprop_reuse, n_fwer)}  (P1={sp_props1}, P2={sp_props2})")
        print(f"    SameProp-FreshSlot2 (12p):   FP = {fmt_rate(fp_sameprop_fresh, n_fwer)}  (P1={sp_props1}, P2={sp_props2})")
        print(
            f"    GlobalFresh-Adaptive2Slot:   FP = {fmt_rate(fp_global_fresh, n_fwer)}  "
            f"(FP|P1={gf_fp_given_p}/{gf_props1}, P1={gf_props1} avg {gf_pairs1_sum/max(1,gf_props1):.1f}p, "
            f"P2={gf_props2} avg {gf_pairs2_sum/max(1,gf_props2):.1f}p)"
        )

    # -------------------------------------------------------------------------
    # [3F] Paired Worlds: Feature-Query Dose Response vs Collision-Targeted Base Revision (30 seeds)
    # -------------------------------------------------------------------------
    print("\n[3F] Paired-World Base Revision for Downstream XOR Synergy (30 shared worlds, off-grid eta_f=0.12)")
    # Start ALL arms from the EXACT SAME initial noisy 1q@0.12 counts on Ra, Rb!
    # Compare:
    #   - Init_NoRevise (+0 base queries)
    #   - DiscTargeted_Revise (+64 base queries: re-queries Ra,Rb ONLY on the 16 Discovery units -> +2q/rel/disc-unit!)
    #   - Uniform_Extra (+256 base queries: +2q/rel on ALL 64 units!)
    #   - Uniform_High (+512 base queries: +4q/rel on ALL 64 units!)
    arms_3f = ["Init_NoRevise(+0)", "DiscTargeted(+64)", "Uniform_All(+256)", "Uniform_High(+512)"]
    st_3f: Dict[str, Dict[str, List[float]]] = {a: defaultdict(list) for a in arms_3f}

    for s in range(30):
        rng_w = random.Random(make_seed(seed_offset, "3F_shared_w", s))
        triples = [(a, b, c) for a in (0, 1) for b in (0, 1) for c in (0, 1) for _ in range(8)]
        rng_w.shuffle(triples)
        ra_t = [x[0] for x in triples]
        rb_t = [x[1] for x in triples]
        y_t = [ra_t[u] ^ rb_t[u] for u in range(64)]
        lifts = _make_injective_lifts(rng_w, 2, M, W)
        r2_true = [[lifts[w][y_t[u]] for w in range(W)] for u in range(64)]
        ho_u, act_u = [], []
        by_oct: Dict[Tuple[int, int, int], List[int]] = defaultdict(list)
        for u, t3 in enumerate(triples):
            by_oct[t3].append(u)
        for oct_list in by_oct.values():
            ho_u.extend(oct_list[:2]); act_u.extend(oct_list[2:])
        rng_w.shuffle(ho_u); rng_w.shuffle(act_u)
        disc_u = act_u[:16]
        disc_set = set(disc_u)

        # Nested base observations (5 draws per unit per relation) so every arm shares exact nested prefix!
        rng_b = random.Random(make_seed(seed_offset, "3F_shared_base", s))
        draws_a = [[depolarize_sample(rng_b, ra_t[u], 2, 0.12) for _ in range(5)] for u in range(64)]
        draws_b = [[depolarize_sample(rng_b, rb_t[u], 2, 0.12) for _ in range(5)] for u in range(64)]
        rng_d = random.Random(make_seed(seed_offset, "3F_shared_disc", s))
        disc_obs = [(u, w, depolarize_sample(rng_d, r2_true[u][w], M, eta2)) for u in disc_u for w in range(W)]

        for arm in arms_3f:
            obs = LivingQuotientObserver(64, W, M)
            r0 = obs.register_base_relation(2)
            ra = obs.register_base_relation(2)
            rb = obs.register_base_relation(2)
            for u in range(64):
                obs.base_relations[r0]["counts"][u][0] = 10
                if arm == "Init_NoRevise(+0)":
                    k_use = 1
                elif arm == "DiscTargeted(+64)":
                    k_use = 3 if u in disc_set else 1
                elif arm == "Uniform_All(+256)":
                    k_use = 3
                else:
                    k_use = 5
                for k_i in range(k_use):
                    obs.observe_base(ra, u, draws_a[u][k_i])
                    obs.observe_base(rb, u, draws_b[u][k_i])
            for u, w, z in disc_obs:
                obs.observe_target(u, w, z)

            disc_err = sum(1 for u in disc_u if (obs.relation_map_value(ra, u) ^ obs.relation_map_value(rb, u)) != y_t[u]) / len(disc_u)
            ho_err = sum(1 for u in ho_u if (obs.relation_map_value(ra, u) ^ obs.relation_map_value(rb, u)) != y_t[u]) / len(ho_u)
            rng_c = random.Random(make_seed(seed_offset, "3F_crn_c", s))
            prop, _ = obs.discover_best_candidate(act_u, disc_set, r0, max_meet_arity=2, include_graph_tri=False, rng_tie=rng_c)
            if prop is not None:
                cres = obs.certify_proposal_global_fresh(prop, act_u, lambda u, w: depolarize_sample(rng_c, r2_true[u][w], M, eta2), rng_c, max_pairs=16)
                af, cf, sf = _eval_ho_with_majority_fallback(obs, prop, cres["certified"], disc_u, ho_u, r2_true)
                st_3f[arm]["cert"].append(float(cres["certified"]))
                st_3f[arm]["ho_fall"].append(af)
                st_3f[arm]["ho_cov"].append(cf)
                if cf > 0:
                    st_3f[arm]["sel_acc"].append(sf)
            else:
                af, cf, _ = _eval_ho_with_majority_fallback(obs, None, False, disc_u, ho_u, r2_true)
                st_3f[arm]["cert"].append(0.0)
                st_3f[arm]["ho_fall"].append(af)
                st_3f[arm]["ho_cov"].append(cf)
            st_3f[arm]["disc_err"].append(disc_err)
            st_3f[arm]["ho_err"].append(ho_err)

    for arm in arms_3f:
        m = st_3f[arm]
        cn = int(sum(m["cert"]))
        hf, hf_se = mean_se(m["ho_fall"])
        sa = f"{100*mean_se(m['sel_acc'])[0]:5.1f}%" if m["sel_acc"] else "  n/a "
        print(
            f"  {arm:<19}: DiscFeatErr={100*mean_se(m['disc_err'])[0]:4.1f}% | HOFeatErr={100*mean_se(m['ho_err'])[0]:4.1f}% | "
            f"Cert={cn:2d}/30 | HO_FallMaj={100*hf:5.1f}±{100*hf_se:4.1f}% | SelAcc={sa}"
        )


# =============================================================================
# 5. MODULE 4: COMPOSITIONAL REUSE, TWIN-OBSERVER INQUIRY & SINGLE-CLOCK REVIVAL
# =============================================================================

def run_module_4(seed_offset: int) -> None:
    print("\n" + "=" * 78)
    print("MODULE 4: COMPOSITIONAL REUSE, TWIN-OBSERVER INQUIRY & SINGLE-CLOCK REVIVAL")
    print("=" * 78)

    M, W = 4, 2
    eta2 = 0.05  # off-grid

    # -------------------------------------------------------------------------
    # [4A] Out-of-Sample Compositional Reuse on 3-Body Parity Y_3 = R_a ^ R_b ^ R_c
    # Coupled LifeA2 vs MatchA1_Diag + full W2+W3 query & candidate ledgers + ClassMaj!
    # -------------------------------------------------------------------------
    print("\n[4A] Compositional Reuse on 3-Body Parity Y3 = Ra^Rb^Rc (30 seeds, off-grid eta_f=0.09)")
    n_seeds_4a = 30
    N_c = 64

    for feat_mode, n_q_f, eta_f, disc_w3 in [
        ("Clean_TightD10", 0, 0.0, 10),
        ("Clean_ModD16", 0, 0.0, 16),
        ("Noisy3q0.09_TightD10", 3, 0.09, 10),
        ("Noisy3q0.09_ModD16", 3, 0.09, 16),
    ]:
        pols_4a = [
            "NoSplit-ClassMaj",
            "Pairwise-NoTransfer",
            "Pairwise-Prom(LifeA2)",
            "Pairwise-Prom(DiagA1)",
            "Direct-3Way-Grammar",
        ]
        st: Dict[str, Dict[str, List[float]]] = {p: defaultdict(list) for p in pols_4a}
        w2_prom_ok = 0
        e_triple_list = []

        for s in range(n_seeds_4a):
            rng_w = random.Random(make_seed(seed_offset, "4A_w", feat_mode, s))
            triples = [(a, b, c) for a in (0, 1) for b in (0, 1) for c in (0, 1) for _ in range(8)]
            rng_w.shuffle(triples)
            ra_t = [x[0] for x in triples]
            rb_t = [x[1] for x in triples]
            rc_t = [x[2] for x in triples]
            y2_t = [ra_t[u] ^ rb_t[u] for u in range(N_c)]
            y3_t = [ra_t[u] ^ rb_t[u] ^ rc_t[u] for u in range(N_c)]
            lifts2 = _make_injective_lifts(rng_w, 2, M, W)
            lifts3 = _make_injective_lifts(rng_w, 2, M, W)
            r2_w2 = [[lifts2[w][y2_t[u]] for w in range(W)] for u in range(N_c)]
            r2_w3 = [[lifts3[w][y3_t[u]] for w in range(W)] for u in range(N_c)]

            ho_u, act_u = [], []
            by_oct: Dict[Tuple[int, int, int], List[int]] = defaultdict(list)
            for u, t3 in enumerate(triples):
                by_oct[t3].append(u)
            for oct_list in by_oct.values():
                ho_u.extend(oct_list[:2]); act_u.extend(oct_list[2:])
            rng_w.shuffle(ho_u); rng_w.shuffle(act_u)

            rd_t = [rng_w.randrange(2) for _ in range(N_c)]
            rng_p1 = random.Random(make_seed(seed_offset, "4A_p1", feat_mode, s))
            base_cnts = []
            for arr in (ra_t, rb_t, rc_t, rd_t):
                cnts = [[0, 0] for _ in range(N_c)]
                for u in range(N_c):
                    if n_q_f == 0:
                        cnts[u][arr[u]] = 10
                    else:
                        for _ in range(n_q_f):
                            cnts[u][depolarize_sample(rng_p1, arr[u], 2, eta_f)] += 1
                base_cnts.append(cnts)

            def make_base_obs() -> Tuple[LivingQuotientObserver, int]:
                o = LivingQuotientObserver(N_c, W, M, alpha_lifetime=0.05)
                r0 = o.register_base_relation(2)
                for u in range(N_c):
                    o.base_relations[r0]["counts"][u][0] = 10
                for cnts in base_cnts:
                    rid = o.register_base_relation(2)
                    o.base_relations[rid]["counts"] = copy.deepcopy(cnts)
                return (o, r0)

            o_chk, _ = make_base_obs()
            e_triple_list.append(
                sum(1 for u in range(N_c) if (o_chk.relation_map_value(1, u) ^ o_chk.relation_map_value(2, u) ^ o_chk.relation_map_value(3, u)) != y3_t[u]) / N_c
            )

            # World 2 for promoted observer (count W2 queries & candidate evaluations honestly!)
            obs_a, r0_a = make_base_obs()
            rng_w2 = random.Random(make_seed(seed_offset, "4A_w2", feat_mode, s))
            act_w2 = list(act_u); rng_w2.shuffle(act_w2)
            disc_w2 = act_w2[:16]
            w2_q = 0
            for u in disc_w2:
                for w in range(W):
                    obs_a.observe_target(u, w, depolarize_sample(rng_w2, r2_w2[u][w], M, eta2))
                    w2_q += 1
            prop_w2, w2_cands = obs_a.discover_best_candidate(act_u, set(disc_w2), r0_a, max_meet_arity=2, include_graph_tri=False, rng_tie=rng_w2)
            if prop_w2 is not None:
                c_w2 = obs_a.certify_proposal_global_fresh(prop_w2, act_u, lambda u, w: depolarize_sample(rng_w2, r2_w2[u][w], M, eta2), rng_w2, max_pairs=16)
                w2_q += c_w2["queries_used"]
                if c_w2["certified"]:
                    obs_a.promote_derived_relation(prop_w2["rule"], K=2)
                    w2_prom_ok += 1
            obs_a.start_new_target_epoch()

            rng_d3 = random.Random(make_seed(seed_offset, "4A_d3", feat_mode, s))
            act_w3 = list(act_u); rng_d3.shuffle(act_w3)
            disc_w3_u = act_w3[:disc_w3]
            disc_w3_obs = [(u, w, depolarize_sample(rng_d3, r2_w3[u][w], M, eta2)) for u in disc_w3_u for w in range(W)]
            max_cert_p = (len(act_u) - disc_w3) // 2

            for pol in pols_4a:
                # Couple LifeA2 and DiagA1 (and all W3 arms) on identical CRN pair & channel draws!
                rng_p = random.Random(make_seed(seed_offset, "4A_crn_p", feat_mode, s))
                rng_ch = random.Random(make_seed(seed_offset, "4A_crn_ch", feat_mode, s))
                prior_q = 0
                prior_cands = 0
                if pol == "NoSplit-ClassMaj":
                    obs, r0_id = make_base_obs()
                    for u, w, z in disc_w3_obs:
                        obs.observe_target(u, w, z)
                    af, cf, _ = _eval_ho_with_majority_fallback(obs, None, False, disc_w3_u, ho_u, r2_w3)
                    st[pol]["cert"].append(0.0); st[pol]["ho_fall"].append(af); st[pol]["ho_cov"].append(cf)
                    st[pol]["w2_cands"].append(0.0); st[pol]["w3_cands"].append(0.0)
                    st[pol]["tot_q"].append(float(len(disc_w3_obs)))
                    st[pol]["n_at_a2"].append(0.0)
                    continue
                elif pol == "Pairwise-Prom(LifeA2)":
                    obs = copy.deepcopy(obs_a); r0_id = r0_a; arity = 2; prior_q = w2_q; prior_cands = w2_cands
                elif pol == "Pairwise-Prom(DiagA1)":
                    obs = copy.deepcopy(obs_a); obs.proposal_count = 0; r0_id = r0_a; arity = 2; prior_q = w2_q; prior_cands = w2_cands
                elif pol == "Pairwise-NoTransfer":
                    obs, r0_id = make_base_obs(); arity = 2
                else:
                    obs, r0_id = make_base_obs(); arity = 3

                for u, w, z in disc_w3_obs:
                    obs.observe_target(u, w, z)
                prop3, n_eval3 = obs.discover_best_candidate(act_u, set(disc_w3_u), r0_id, max_meet_arity=arity, include_graph_tri=False, rng_tie=rng_p)
                st[pol]["w2_cands"].append(float(prior_cands))
                st[pol]["w3_cands"].append(float(n_eval3))
                w3_q = len(disc_w3_obs)
                if prop3 is not None:
                    c3 = obs.certify_proposal_global_fresh(prop3, act_u, lambda u, w: depolarize_sample(rng_ch, r2_w3[u][w], M, eta2), rng_p, max_pairs=max_cert_p)
                    w3_q += c3["queries_used"]
                    af, cf, sf = _eval_ho_with_majority_fallback(obs, prop3, c3["certified"], disc_w3_u, ho_u, r2_w3)
                    st[pol]["cert"].append(float(c3["certified"]))
                    st[pol]["ho_fall"].append(af)
                    st[pol]["ho_cov"].append(cf)
                    st[pol]["n_at_a2"].append(float(c3["j_slot"] >= 2))
                    if cf > 0:
                        st[pol]["sel_acc"].append(sf)
                else:
                    af, cf, _ = _eval_ho_with_majority_fallback(obs, None, False, disc_w3_u, ho_u, r2_w3)
                    st[pol]["cert"].append(0.0); st[pol]["ho_fall"].append(af); st[pol]["ho_cov"].append(cf)
                    st[pol]["n_at_a2"].append(0.0)
                st[pol]["tot_q"].append(float(prior_q + w3_q))

        print(f"  Setting {feat_mode:<21} (W2_Prom={w2_prom_ok:2d}/30, 3BodyFeatErr={100*mean_se(e_triple_list)[0]:4.1f}%):")
        for pol in pols_4a:
            cn = int(sum(st[pol]["cert"]))
            hf, hf_se = mean_se(st[pol]["ho_fall"])
            hc, _ = mean_se(st[pol]["ho_cov"])
            ne2, _ = mean_se(st[pol]["w2_cands"])
            ne3, _ = mean_se(st[pol]["w3_cands"])
            tq, _ = mean_se(st[pol]["tot_q"])
            a2n = int(sum(st[pol]["n_at_a2"]))
            print(
                f"    {pol:<22}: Cert={cn:2d}/30 (Slot2Att={a2n:2d}) | HO_FallMaj={100*hf:5.1f}±{100*hf_se:4.1f}% "
                f"(Cov={100*hc:4.0f}%) | W2/W3Cands={ne2:4.1f}/{ne3:5.1f} | TotQ={tq:5.1f}"
            )

    # -------------------------------------------------------------------------
    # [4B] Twin Observers (Learned-W2 Inquiry & Alarm Trade-Off, common-clean prefix)
    # -------------------------------------------------------------------------
    print("\n[4B] Twin Observers (175.223): Learned-W2 Inquiry & Alarm Trade-Off (common-clean 4u prefix, heuristic 2-dissent alarm, 40 seeds)")
    n_seeds_4b = 40
    pre_match_ok, pre_match_tot, n_prefix_ties, w2_prom_4b = 0, 0, 0, 0
    for world_type in ("AlignedRareRift", "DisjointBlockRareRift", "NullNoRift_Control"):
        print(f"  World: {world_type}")
        for B_inq in (4, 6, 10):
            alarm_counts = {"ObsB-RandomContrast": 0, "ObsA-PureCross": 0, "ObsA-Balanced50_50": 0}
            for s in range(n_seeds_4b):
                rng_w = random.Random(make_seed(seed_offset, "4B_w", world_type, B_inq, s))
                # 64 units with base relations Ra, Rb, Rc (AND = 16 units rare 25% block!)
                triples = [(a, b, c) for a in (0, 1) for b in (0, 1) for c in (0, 1) for _ in range(8)]
                rng_w.shuffle(triples)
                r_and_1 = {u for u, (a, b, _) in enumerate(triples) if a == 1 and b == 1}
                # Disjoint rare 25% block strictly inside {a & b == 0}: {a == 0 and b == 1} (16 units)
                r_disj_1 = {u for u, (a, b, _) in enumerate(triples) if a == 0 and b == 1}
                clean_both = [u for u in range(64) if u not in r_and_1 and u not in r_disj_1]

                # Instantiate TWO REAL LivingQuotientObserver instances
                obs_a = LivingQuotientObserver(64, 1, M)
                obs_b = LivingQuotientObserver(64, 1, M)
                for ob in (obs_a, obs_b):
                    r0_i = ob.register_base_relation(2)
                    ra_i = ob.register_base_relation(2)
                    rb_i = ob.register_base_relation(2)
                    for u in range(64):
                        ob.base_relations[r0_i]["counts"][u][0] = 10
                        ob.base_relations[ra_i]["counts"][u][triples[u][0]] = 10
                        ob.base_relations[rb_i]["counts"][u][triples[u][1]] = 10

                # Obs A ACTUALLY discovers, certifies, and promotes its prior AND rule on a clean World 2!
                rng_w2b = random.Random(make_seed(seed_offset, "4B_w2", world_type, B_inq, s))
                lifts_w2 = _make_injective_lifts(rng_w2b, 2, M, 1)
                r2_w2_b = [lifts_w2[0][1 if u in r_and_1 else 0] for u in range(64)]
                by_ab: Dict[Tuple[int, int], List[int]] = defaultdict(list)
                for u, (a, b, _) in enumerate(triples):
                    by_ab[(a, b)].append(u)
                disc_w2_b: List[int] = []
                for cell_u in by_ab.values():
                    cu_s = list(cell_u); rng_w2b.shuffle(cu_s)
                    disc_w2_b.extend(cu_s[:4])
                for u in disc_w2_b:
                    obs_a.observe_target(u, 0, r2_w2_b[u])
                prop_w2_b, _ = obs_a.discover_best_candidate(
                    list(range(64)), set(disc_w2_b), 0, max_meet_arity=2, include_graph_tri=False, rng_tie=rng_w2b
                )
                r_new_id: Optional[int] = None
                if prop_w2_b is not None:
                    c_w2_b = obs_a.certify_proposal_global_fresh(
                        prop_w2_b, list(range(64)), lambda u, w: r2_w2_b[u], rng_w2b, max_pairs=12
                    )
                    if c_w2_b["certified"]:
                        r_new_id = obs_a.promote_derived_relation(prop_w2_b["rule"], K=2)
                        w2_prom_4b += 1
                obs_a.start_new_target_epoch()

                # World 3 target
                if world_type == "AlignedRareRift":
                    rift_set = r_and_1
                elif world_type == "DisjointBlockRareRift":
                    rift_set = r_disj_1
                else:
                    rift_set = set()
                lifts = _make_injective_lifts(rng_w, 2, M, 1)
                c_base, c_alt = lifts[0][0], lifts[0][1]
                r3_true = [c_alt if u in rift_set else c_base for u in range(64)]

                # Shared common-clean prefix: 4 observations from clean_both fed identically to BOTH obs_a & obs_b
                rng_w.shuffle(clean_both)
                prefix_u = clean_both[:4]
                for u in prefix_u:
                    z = depolarize_sample(rng_w, r3_true[u], M, 0.02)
                    obs_a.observe_target(u, 0, z)
                    obs_b.observe_target(u, 0, z)

                # Primary-quotient pre-inquiry parity (joint abstention on 2-2 ties IS parity!)
                cls_a0 = [obs_a.relation_map_value(0, u) for u in range(64)]
                cls_b0 = [obs_b.relation_map_value(0, u) for u in range(64)]
                preds_a = [obs_a.predict_target_from_quotient(cls_a0, 2, u, 0) for u in range(64)]
                preds_b = [obs_b.predict_target_from_quotient(cls_b0, 2, u, 0) for u in range(64)]
                pre_match_ok += int(preds_a == preds_b)
                pre_match_tot += 1
                base_pred = preds_a[0]
                if base_pred is None:
                    n_prefix_ties += 1
                    agg_pre = [sum(obs_a.r2_counts[u][0][z] for u in prefix_u) for z in range(M)]
                    rng_t4b = random.Random(make_seed(seed_offset, "4B_tie", world_type, B_inq, s))
                    base_pred = argmax_equivariant([float(v) for v in agg_pre], rng_t4b, tol=0.0)

                unq_all = [u for u in range(64) if u not in obs_a.global_target_revealed]
                # Obs A queries across its promoted relation r_new_id (equivariant minority/majority split!)
                if r_new_id is not None:
                    u_bit0 = [u for u in unq_all if obs_a.relation_map_value(r_new_id, u) == 0]
                    u_bit1 = [u for u in unq_all if obs_a.relation_map_value(r_new_id, u) == 1]
                    unq_minor, unq_major = (u_bit1, u_bit0) if len(u_bit1) <= len(u_bit0) else (u_bit0, u_bit1)
                else:
                    unq_minor, unq_major = list(unq_all), list(unq_all)

                for pol in ("ObsB-RandomContrast", "ObsA-PureCross", "ObsA-Balanced50_50"):
                    rng_p = random.Random(make_seed(seed_offset, "4B_pol", world_type, B_inq, s, pol))
                    pool_all = list(unq_all); rng_p.shuffle(pool_all)
                    pool_r1 = list(unq_minor); rng_p.shuffle(pool_r1)
                    pool_r0 = list(unq_major); rng_p.shuffle(pool_r0)
                    p1, p0 = 0, 0
                    dissent_cnts: Counter = Counter()
                    alarmed = False
                    for step in range(1, B_inq + 1):
                        if pol == "ObsB-RandomContrast":
                            u = pool_all[step - 1]
                        elif pol == "ObsA-PureCross":
                            u = pool_r1[p1 % len(pool_r1)]; p1 += 1
                        else:
                            if step % 2 == 1:
                                u = pool_r1[p1 % len(pool_r1)]; p1 += 1
                            else:
                                u = pool_r0[p0 % len(pool_r0)]; p0 += 1
                        z = depolarize_sample(rng_p, r3_true[u], M, 0.02)
                        if z != base_pred:
                            dissent_cnts[z] += 1
                            if dissent_cnts[z] >= 2:
                                alarmed = True
                                break
                    if alarmed:
                        alarm_counts[pol] += 1
            print(
                f"    B_inq={B_inq:2d} | ObsB-Rand={alarm_counts['ObsB-RandomContrast']:2d}/{n_seeds_4b} "
                f"({100*alarm_counts['ObsB-RandomContrast']/n_seeds_4b:5.1f}%) | "
                f"ObsA-PureCross={alarm_counts['ObsA-PureCross']:2d}/{n_seeds_4b} "
                f"({100*alarm_counts['ObsA-PureCross']/n_seeds_4b:5.1f}%) | "
                f"ObsA-Balanced={alarm_counts['ObsA-Balanced50_50']:2d}/{n_seeds_4b} "
                f"({100*alarm_counts['ObsA-Balanced50_50']/n_seeds_4b:5.1f}%)"
            )
    assert pre_match_ok == pre_match_tot
    print(
        f"  Primary-quotient pre-inquiry parity (obs_a vs obs_b, shared r0 & prefix): "
        f"{pre_match_ok}/{pre_match_tot} (100.0%, prefix_ties={n_prefix_ties}) | "
        f"ObsA W2 learned & promoted: {w2_prom_4b}/{pre_match_tot}"
    )

    # -------------------------------------------------------------------------
    # [4C] Single-Clock HMM Freshness Filter (P0-7 Fixed!) & 2-Epoch Revival
    # -------------------------------------------------------------------------
    print("\n[4C] Single-Clock HMM Freshness Filter & 2-Epoch Non-Terminal Revival (30 seeds)")

    # 4C-1: Exact Replay 0-delta, Pure Silence 0-delta, Drift vs Stationary world simulation,
    #       AND claude-opus-5-6 P0-7 regression test (fresh contrary obs at dt=80 MUST move toward 1!)
    obs_clk = LivingQuotientObserver(10, 2, 4, drift_eps=0.015)
    rid_c = obs_clk.register_base_relation(2)
    for eid in range(1, 5):
        obs_clk.observe_base(rid_c, 0, 0, event_id=eid)
    snap_state = (
        copy.deepcopy(obs_clk.base_relations),
        copy.deepcopy(obs_clk.r2_counts),
        copy.deepcopy(obs_clk.seen_event_ids),
        obs_clk.phys_clock,
        obs_clk.base_posterior(rid_c, 0),
    )
    # Replay same event IDs 1..4 -> exact 0-delta across ENTIRE state!
    for eid in range(1, 5):
        assert not obs_clk.observe_base(rid_c, 0, 0, event_id=eid)
    assert (obs_clk.base_relations, obs_clk.r2_counts, obs_clk.seen_event_ids, obs_clk.phys_clock, obs_clk.base_posterior(rid_c, 0)) == snap_state
    # Pure silence (dt=0, no events) -> exact 0-delta!
    obs_clk.advance_physical_clock(0)
    assert obs_clk.base_posterior(rid_c, 0) == snap_state[4]

    # Matched pre-observation evolution for a stationary world (true_val=0) vs drifted world (true_val flipped 0->1 at t=40!)
    obs_stat = copy.deepcopy(obs_clk)
    obs_drft = copy.deepcopy(obs_clk)
    p_t0 = obs_drft.base_posterior(rid_c, 0)[0]
    req_t0 = obs_drft.should_requery_source_on_collision(rid_c, 0)
    obs_stat.advance_physical_clock(20); obs_drft.advance_physical_clock(20)
    p_t20 = obs_drft.base_posterior(rid_c, 0)[0]
    obs_stat.advance_physical_clock(60); obs_drft.advance_physical_clock(60)  # total dt=80
    assert obs_stat.base_posterior(rid_c, 0) == obs_drft.base_posterior(rid_c, 0)
    p_t80 = obs_drft.base_posterior(rid_c, 0)[0]
    req_t80 = obs_drft.should_requery_source_on_collision(rid_c, 0)
    assert not req_t0 and req_t80  # Same production rule flips False -> True after dt=80!
    assert obs_drft.base_relations[rid_c]["counts"][0] == [4, 0]  # Stored historical counts preserved!

    # P0-7 Regression Test: 1 fresh contrary observation (val=1) from drifted world at dt=80
    # MUST move posterior strongly toward color 1 (NOT revive stale [4,0] to P(0)=0.99!)
    obs_drft.observe_base(rid_c, 0, 1, event_id=5)
    p1_after_contrary = obs_drft.base_posterior(rid_c, 0)[1]
    assert p1_after_contrary > 0.80, f"Stale revival bug! P(1)={p1_after_contrary}"
    # Stationary world confirming obs (val=0) at dt=80 moves strongly back toward 0!
    obs_stat.observe_base(rid_c, 0, 0, event_id=5)
    p0_after_confirm = obs_stat.base_posterior(rid_c, 0)[0]
    assert p0_after_confirm > 0.85
    print(f"  4C-1 Clock contract: Replay(ID dedup)=0-delta | PureSilence(dt=0)=0-delta | MatchedPreObs=exact")
    print(
        f"       HMM freshness: P(0) dt=0:{p_t0:.4f}(req={req_t0}) -> dt=20:{p_t20:.4f} -> dt=80:{p_t80:.4f}(req={req_t80}); "
        f"at dt=80 +1 contrary obs -> P(1)={p1_after_contrary:.4f} | +1 confirm obs -> P(0)={p0_after_confirm:.4f}"
    )

    # 4C-2: 2-Epoch Non-Terminal Revival vs Permanent-Null Control (30 seeds, base relations PRESERVED!)
    n_seeds_4c = 30
    rev_ep1_prop, rev_ep1_fp, rev_ep2_a2, rev_ep2_wake, rev_ep2_ho = 0, 0, 0, 0, []
    perm_ep1_prop, perm_ep1_fp, perm_ep2_fp, perm_any_fp = 0, 0, 0, 0

    for mode in ("Revival_NullToXOR", "PermanentNull_2Epochs"):
        for s in range(n_seeds_4c):
            rng_w = random.Random(make_seed(seed_offset, "4C_rev", mode, s))
            obs = LivingQuotientObserver(64, W, M, alpha_lifetime=0.05)
            triples = [(a, b, c) for a in (0, 1) for b in (0, 1) for c in (0, 1) for _ in range(8)]
            rng_w.shuffle(triples)
            r0 = obs.register_base_relation(2)
            ra = obs.register_base_relation(2)
            rb = obs.register_base_relation(2)
            for u in range(64):
                obs.base_relations[r0]["counts"][u][0] = 10
                obs.base_relations[ra]["counts"][u][triples[u][0]] = 10
                obs.base_relations[rb]["counts"][u][triples[u][1]] = 10

            ho_ep, act_ep = [], []
            by_oct: Dict[Tuple[int, int, int], List[int]] = defaultdict(list)
            for u, t3 in enumerate(triples):
                by_oct[t3].append(u)
            for i_o, oct_list in enumerate(by_oct.values()):
                k_ho = 2 if i_o < 4 else 1  # 12 HO units, 52 active (16 Disc + 18 pairs = 36 Cert)
                ho_ep.extend(oct_list[:k_ho]); act_ep.extend(oct_list[k_ho:])
            rng_w.shuffle(ho_ep); rng_w.shuffle(act_ep)

            def run_target_epoch(is_structured: bool, consume_slot_on_none: bool) -> Tuple[bool, bool, int, float]:
                obs.start_new_target_epoch()
                if is_structured:
                    y_ep = [triples[u][0] ^ triples[u][1] for u in range(64)]
                else:
                    y_ep = [1] * 32 + [0] * 32
                    rng_w.shuffle(y_ep)
                lifts = _make_injective_lifts(rng_w, 2, M, W)
                r2_ep = [[lifts[w][y_ep[u]] for w in range(W)] for u in range(64)]
                act_sh = list(act_ep); rng_w.shuffle(act_sh)
                disc_ep = act_sh[:16]
                for u in disc_ep:
                    for w in range(W):
                        obs.observe_target(u, w, depolarize_sample(rng_w, r2_ep[u][w], M, eta2))
                prop, _ = obs.discover_best_candidate(act_ep, set(disc_ep), r0, max_meet_arity=2, include_graph_tri=False, rng_tie=rng_w)
                if prop is not None:
                    cres = obs.certify_proposal_global_fresh(
                        prop, act_ep, lambda u, w: depolarize_sample(rng_w, r2_ep[u][w], M, eta2), rng_w, max_pairs=18
                    )
                    af, _, _ = _eval_ho_with_majority_fallback(obs, prop, cres["certified"], disc_ep, ho_ep, r2_ep)
                    return (True, cres["certified"], cres["j_slot"], af)
                if consume_slot_on_none:
                    obs.proposal_count += 1  # Precommitted epoch slot retirement so Epoch 2 strictly faces A2=90!
                af, _, _ = _eval_ho_with_majority_fallback(obs, None, False, disc_ep, ho_ep, r2_ep)
                return (False, False, obs.proposal_count, af)

            ep1_p, ep1_c, _, _ = run_target_epoch(is_structured=False, consume_slot_on_none=True)
            ep2_p, ep2_c, ep2_j, ep2_acc = run_target_epoch(is_structured=(mode == "Revival_NullToXOR"), consume_slot_on_none=False)
            # Design invariant: EVERY attempted Epoch-2 certification strictly faces slot j=2 (A2=90)!
            if ep2_p:
                assert ep2_j == 2, f"Expected Epoch-2 slot j=2, got j={ep2_j}"
            if mode == "Revival_NullToXOR":
                rev_ep1_prop += int(ep1_p)
                rev_ep1_fp += int(ep1_c)
                rev_ep2_a2 += int(ep2_p and ep2_j == 2)
                rev_ep2_wake += int(ep2_c)
                rev_ep2_ho.append(ep2_acc)
            else:
                perm_ep1_prop += int(ep1_p)
                perm_ep1_fp += int(ep1_c)
                perm_ep2_fp += int(ep2_c)
                perm_any_fp += int(ep1_c or ep2_c)

    r_ho, r_ho_se = mean_se(rev_ep2_ho)
    print(
        f"  4C-2 Revival (Null->XOR, 30 seeds, base rels preserved, strict A2=90): "
        f"Ep1_Prop={rev_ep1_prop}/30, Ep1_FP={rev_ep1_fp}/30 | Ep2_Slot2Att={rev_ep2_a2}/30 | "
        f"Ep2_WakeCert={fmt_rate(rev_ep2_wake, 30)} | Ep2_HO_FallMaj={100*r_ho:5.1f}±{100*r_ho_se:4.1f}%"
    )
    print(
        f"       PermanentNull (2 epochs, 30 seeds): "
        f"Ep1_Prop={perm_ep1_prop}/30, Ep1_FP={perm_ep1_fp}/30, Ep2_FP={perm_ep2_fp}/30 | "
        f"LifetimeAnyFP={fmt_rate(perm_any_fp, 30)}"
    )


# =============================================================================
# MAIN ENTRYPOINT
# =============================================================================

def main() -> None:
    parser = argparse.ArgumentParser(description="Study 51 Experiments")
    parser.add_argument(
        "--seed-offset",
        type=int,
        default=None,
        help="Seed offset (defaults to 0=DEV; offset 510000 is reserved for --held-out)",
    )
    parser.add_argument(
        "--held-out",
        action="store_true",
        help=f"Explicitly invoke the one-shot frozen HELD-OUT seed offset ({HELD_OUT_OFFSET})",
    )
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
    print(f"Study 51 Experiments (v5) — mode={mode}, seed_offset={seed_offset}, Python {sys.version.split()[0]}")
    run_module_1()
    run_module_2(seed_offset)
    run_module_3(seed_offset)
    run_module_4(seed_offset)
    elapsed = time.perf_counter() - t0
    print("\n" + "=" * 78)
    print(f"Study 51 COMPLETE in {elapsed:.2f}s (seed_offset={seed_offset}, mode={mode})")
    print("=" * 78)


if __name__ == "__main__":
    main()
