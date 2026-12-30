#!/usr/bin/env python3
"""
Study 54: Learning Inference Materials — Small-World Principle Probe
("무엇이 다음 추론의 재료가 되는가")

Pure Python 3.12 stdlib implementation with zero third-party dependencies and
zero `assert` statements (explicit RuntimeError/ValueError guards throughout).

Design mode:
  Explicitly scoped Small-World Principle Probe (standalone clean codebase,
  not a patched extension of Study 53's 7,122-line monolith). Omitted Study 53
  mainline mechanisms (context_w isolation, DynamicBeliefTrack continuous-tick
  HMM decay, split-read fusion DAG, 58 regression contracts) are disclosed
  explicitly in 00_initial_thoughts.md and 01_report.md.

Core architecture:
  1. Strict 3-object separation (all three live in code):
       - ParityFunction (immutable content-addressed bitmask function phi(X))
       - PredictiveClaim (phi -> side-target Z, real W1 & live Z transcripts)
       - MaterialUtility (generative unlock record G_R(e) & lifecycle state)
  2. Strict separation between:
       - Stationary inner measurement G_R(e): constant inner level alpha_in=0.01,
         constant per-episode budget (N_d=26, N_c=60), reset inner state,
         deduplicated canonical bitmask signed-parity search with uniform random
         tie-breaking. (Explicitly NOT lifetime-FWER controlled.)
       - Monotone outer lifetime alpha-ledger: alpha_j = alpha_total / (j*(j+1)),
         spent ONLY on outer meta-claims (fair-coin E_diff material contrast,
         two directional contextual contrast router gates, fresh post-trigger
         E_fail retraction).
  3. Three-axis memory accounting + full cumulative cost accounting:
       PM (PersistMem), PW / PW_full (PeakWorkMem), DW (DeployWidth), TotalQ,
       TestCand/ep, TotalCand. Supplied dictionaries are labeled explicitly.
  4. Evaluator-side complete recursive JSON state-serialization + cache-isolation
     audit in [1C] and [4A] (zero evaluator truth passed into observer API).

CLI discipline:
  - Default DEV mode: --seed-offset 0 (or omitted)
  - Frozen ONE-SHOT held-out mode: --held-out (uses offset 540000, requires --module all)
  - Passing `--seed-offset 540000` without `--held-out`, passing BOTH
    `--held-out` and `--seed-offset`, or passing `--held-out` with a partial
    `--module`, exits immediately with code 2.
"""

from __future__ import annotations

import argparse
import dataclasses
from dataclasses import dataclass
from fractions import Fraction
import hashlib
import itertools
import json
import math
import os
import random
import sys
import time
from typing import Any, Callable, Dict, Iterable, List, Optional, Sequence, Tuple

# =============================================================================
# GLOBAL PREREGISTERED CONSTANTS
# =============================================================================

HELD_OUT_OFFSET = 540000

# Stationary inner measurement G_R(e) constants (NOT lifetime-FWER controlled)
INNER_ALPHA = 0.01
INNER_LAM = 0.60
DEFAULT_ND = 26
DEFAULT_NC = 60
DEFAULT_ETA = 0.10

# Monotone outer lifetime alpha-ledger constants
OUTER_ALPHA_TOTAL = 0.05
OUTER_DIFF_LAM = 0.85
OUTER_FAIL_P_OK = 0.65
OUTER_FAIL_LAM = 1.25  # 1 - 1.25*(0.35) = 0.5625 > 0; 1 + 1.25*(0.65) = 1.8125

N_SEEDS_MAIN = 30
N_SEEDS_NULL = 300
N_SEEDS_E2E_NULL = 100


# =============================================================================
# UTILITY: DETERMINISTIC SEEDING, STATS, PROVENANCE
# =============================================================================

def derive_rng(seed_offset: int, tag: str, index: int) -> random.Random:
    """Create an independent deterministic RNG for (seed_offset, tag, index)."""
    raw = f"holonomy-study54:{seed_offset}:{tag}:{index}".encode("utf-8")
    digest = hashlib.sha256(raw).digest()
    return random.Random(int.from_bytes(digest[:8], "big"))


def self_sha256() -> str:
    """Compute SHA-256 of this script file."""
    path = os.path.abspath(__file__)
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            chunk = f.read(65536)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


def wilson_ci(k: int, n: int, z: float = 1.959963984540054) -> Tuple[float, float]:
    """Two-sided 95% Wilson score interval for binomial proportion k/n."""
    if n <= 0:
        raise ValueError(f"wilson_ci requires n > 0, got {n}")
    if k < 0 or k > n:
        raise ValueError(f"wilson_ci requires 0 <= k <= n, got k={k}, n={n}")
    p = k / n
    z2 = z * z
    denom = 1.0 + z2 / n
    center = (p + z2 / (2.0 * n)) / denom
    half = (z * math.sqrt((p * (1.0 - p) + z2 / (4.0 * n)) / n)) / denom
    return (max(0.0, center - half), min(1.0, center + half))


def mean_std_ci(vals: Sequence[float]) -> Tuple[float, float, float]:
    """Return (mean, sample_std, normal_95_halfwidth) over seed-level replicates."""
    n = len(vals)
    if n == 0:
        raise ValueError("mean_std_ci requires non-empty sequence")
    mu = sum(vals) / n
    if n == 1:
        return (mu, 0.0, 0.0)
    var = sum((x - mu) ** 2 for x in vals) / (n - 1)
    sd = math.sqrt(var)
    half = 1.959963984540054 * sd / math.sqrt(n)
    return (mu, sd, half)


def paired_diff_summary(a_vals: Sequence[float], b_vals: Sequence[float]) -> Tuple[float, float, float]:
    """Paired seed-level difference (A - B): mean, lo95, hi95."""
    if len(a_vals) != len(b_vals) or len(a_vals) == 0:
        raise ValueError("paired_diff_summary requires equal non-empty lengths")
    diffs = [a - b for a, b in zip(a_vals, b_vals)]
    mu, _, half = mean_std_ci(diffs)
    return (mu, mu - half, mu + half)


def mask_from_vars(indices: Iterable[int]) -> int:
    m = 0
    for idx in indices:
        if idx < 0:
            raise ValueError(f"Negative variable index: {idx}")
        m |= (1 << idx)
    return m


def vars_from_mask(mask: int) -> Tuple[int, ...]:
    out: List[int] = []
    idx = 0
    m = mask
    while m:
        if m & 1:
            out.append(idx)
        m >>= 1
        idx += 1
    return tuple(out)


# =============================================================================
# THREE-OBJECT SEPARATION: Function, PredictiveClaim, MaterialUtility
# =============================================================================

@dataclass(frozen=True)
class ParityFunction:
    """Immutable content-addressed parity function phi(X) = XOR_{i in mask} X_i.

    Parent semantics are cryptographically frozen by value via mask + n_dim.
    """
    mask: int
    n_dim: int
    arity: int
    fn_id: str
    version_hash: str

    @staticmethod
    def create(mask: int, n_dim: int) -> "ParityFunction":
        if mask <= 0 or mask >= (1 << n_dim):
            raise ValueError(f"Invalid parity mask {mask} for n_dim={n_dim}")
        arity = mask.bit_count()
        fn_id = f"P{mask:04x}"
        vh = hashlib.sha256(f"parity:{n_dim}:{mask}".encode("utf-8")).hexdigest()[:16]
        return ParityFunction(mask=mask, n_dim=n_dim, arity=arity, fn_id=fn_id, version_hash=vh)


@dataclass
class PredictiveClaim:
    """Separate claim object linking a ParityFunction to a side-target Z."""
    fn: ParityFunction
    target_name: str
    target_idx: int = 0
    polarity: int = 0
    status: str = "CANDIDATE"  # CANDIDATE, CERTIFIED, FAILED_OBSERVED, RETRACTED
    w1_hits: int = 0
    w1_n: int = 0
    w1_recency: int = 0
    w1_freq: int = 0
    live_hits: int = 0
    live_n: int = 0

    @property
    def w1_acc(self) -> float:
        return self.w1_hits / self.w1_n if self.w1_n > 0 else 0.0

    @property
    def live_acc(self) -> float:
        return self.live_hits / self.live_n if self.live_n > 0 else self.w1_acc


@dataclass
class MaterialUtility:
    """Separate generative utility record tracking G_R(e) outcomes."""
    fn: ParityFunction
    unlock_trials: int = 0
    unlock_successes: int = 0
    origin: str = "w1_acquired"
    status: str = "ACTIVE"

    def record(self, unlocked: bool) -> None:
        self.unlock_trials += 1
        if unlocked:
            self.unlock_successes += 1

    @property
    def unlock_rate(self) -> float:
        return self.unlock_successes / self.unlock_trials if self.unlock_trials > 0 else 0.0


# =============================================================================
# STATISTICAL CORE: E-PROCESSES & MONOTONE OUTER LIFETIME ALPHA LEDGER
# =============================================================================

@dataclass
class LedgerSlot:
    slot_index: int
    label: str
    alpha_j: float
    crossed: bool = False


class OuterAlphaLedger:
    """Monotone lifetime alpha-spending ledger: alpha_j = alpha_total / [j*(j+1)].

    Sum_{j>=1} 1/[j*(j+1)] = 1, guaranteeing single-realization non-branching
    family-wise error <= alpha_total over all registered outer meta-claims.
    NEVER used for inner per-episode measurements G_R(e).
    """

    def __init__(self, alpha_total: float = OUTER_ALPHA_TOTAL) -> None:
        if not (0.0 < alpha_total < 1.0):
            raise ValueError(f"alpha_total must be in (0, 1), got {alpha_total}")
        self.alpha_total = alpha_total
        self.j = 0
        self.slots: List[LedgerSlot] = []

    def allocate(self, label: str) -> LedgerSlot:
        self.j += 1
        alpha_j = self.alpha_total / (self.j * (self.j + 1))
        slot = LedgerSlot(slot_index=self.j, label=label, alpha_j=alpha_j, crossed=False)
        self.slots.append(slot)
        return slot

    def mark_crossed(self, slot: LedgerSlot) -> None:
        slot.crossed = True


class BinaryClasswiseEProcess:
    """Classwise predictive e-process E_min = min(E^{(0)}, E^{(1)}).

    Union null: there exists a fixed class b* in {0, 1} such that
      P(y_hat_t = b* | y_t = b*, F_{t-1}) <= 1/2.
    Crossing 1/alpha by E_min implies crossing by E^{(b*)}, so
    P(exists t: E_min_t >= 1/alpha) <= alpha by Ville's inequality.
    """

    def __init__(self, lam: float = INNER_LAM) -> None:
        if not (0.0 < lam < 1.0):
            raise ValueError(f"lam must be in (0, 1), got {lam}")
        self.lam = lam
        self.log_e0 = 0.0
        self.log_e1 = 0.0
        self.n0 = 0
        self.n1 = 0
        self._log_win = math.log(1.0 + lam)
        self._log_loss = math.log(1.0 - lam)

    def update(self, y_true: int, y_pred: int) -> float:
        delta = self._log_win if (y_true == y_pred) else self._log_loss
        if y_true == 0:
            self.log_e0 += delta
            self.n0 += 1
        else:
            self.log_e1 += delta
            self.n1 += 1
        return self.log_e_min

    def update_bit_batch(self, y_bits: int, pred_bits: int, n_samples: int) -> float:
        all_mask = (1 << n_samples) - 1
        y1 = y_bits & all_mask
        y0 = (~y1) & all_mask
        agree = (~(y_bits ^ pred_bits)) & all_mask
        w1 = (y1 & agree).bit_count()
        n1 = y1.bit_count()
        w0 = (y0 & agree).bit_count()
        n0 = n_samples - n1
        self.n0 += n0
        self.n1 += n1
        self.log_e0 += w0 * self._log_win + (n0 - w0) * self._log_loss
        self.log_e1 += w1 * self._log_win + (n1 - w1) * self._log_loss
        return self.log_e_min

    @property
    def log_e_min(self) -> float:
        return self.log_e0 if self.log_e0 < self.log_e1 else self.log_e1

    def crossed(self, alpha: float) -> bool:
        return self.log_e_min >= -math.log(alpha)


class PairedDiffEProcess:
    """One-sided paired difference e-process E_diff for D_k = G_A - G_B in {-1,0,+1}.

    Under null E[D_k | F_{k-1}] <= 0 (with fair-coin within-pair order
    randomization and no interference), M_k = 1 + lam * D_k > 0 has
    E[M_k | F_{k-1}] <= 1.
    """

    def __init__(self, lam: float = OUTER_DIFF_LAM) -> None:
        if not (0.0 < lam < 1.0):
            raise ValueError(f"lam must be in (0, 1), got {lam}")
        self.lam = lam
        self.log_e = 0.0
        self.n_pairs = 0

    def update(self, d_k: int) -> float:
        if d_k not in (-1, 0, 1):
            raise ValueError(f"Paired diff must be in {{-1, 0, 1}}, got {d_k}")
        self.n_pairs += 1
        if d_k != 0:
            self.log_e += math.log(1.0 + self.lam * d_k)
        return self.log_e

    def crossed(self, alpha: float) -> bool:
        return self.log_e >= -math.log(alpha)


class OneSidedBinaryEProcess:
    """One-sided Bernoulli e-process for upper ('above') or lower ('below') null."""

    def __init__(self, p0: float, lam: float, direction: str) -> None:
        if not (0.0 < p0 < 1.0):
            raise ValueError(f"p0 must be in (0,1), got {p0}")
        if direction == "above":
            if not (0.0 < lam < 1.0 / p0):
                raise ValueError(f"Invalid lam={lam} for above p0={p0}")
            self._log_1 = math.log(1.0 + lam * (1.0 - p0))
            self._log_0 = math.log(1.0 - lam * p0)
        elif direction == "below":
            if not (0.0 < lam < 1.0 / (1.0 - p0)):
                raise ValueError(f"Invalid lam={lam} for below p0={p0}")
            self._log_1 = math.log(1.0 - lam * (1.0 - p0))
            self._log_0 = math.log(1.0 + lam * p0)
        else:
            raise ValueError(f"Unknown direction: {direction}")
        self.p0 = p0
        self.lam = lam
        self.direction = direction
        self.log_e = 0.0
        self.n = 0

    def update(self, g_val: int) -> float:
        if g_val not in (0, 1):
            raise ValueError(f"g_val must be 0 or 1, got {g_val}")
        self.n += 1
        self.log_e += self._log_1 if g_val == 1 else self._log_0
        return self.log_e

    def crossed(self, alpha: float) -> bool:
        return self.log_e >= -math.log(alpha)


# =============================================================================
# ULTRA-FAST BIT-PARALLEL PARITY WORLD & STATIONARY INNER ENGINE G_R(e)
# =============================================================================

@dataclass(frozen=True)
class EpisodeTask:
    """Single episode parity law Y = (XOR_{i in target_mask} X_i) ^ polarity ^ noise(eta)."""
    n_dim: int
    target_mask: int
    polarity: int = 0
    eta: float = DEFAULT_ETA
    context: int = 0


@dataclass(frozen=True)
class SampleBatch:
    """Bit-packed batch of N samples over F_2^n (supports N <= 64, n <= 16)."""
    n_dim: int
    n_samples: int
    col_bits: Tuple[int, ...]
    y_bits: int
    t0: Tuple[int, ...]
    t1: Tuple[int, ...]
    t2: Tuple[int, ...]
    t3: Tuple[int, ...]


def _build_nibble_table(cols: Sequence[int]) -> Tuple[int, ...]:
    tbl = [0] * 16
    k = len(cols)
    for nib in range(1, 16):
        acc = 0
        for b in range(k):
            if (nib >> b) & 1:
                acc ^= cols[b]
        tbl[nib] = acc
    return tuple(tbl)


def draw_parity_batch(task: EpisodeTask, n_samples: int, rng: random.Random) -> SampleBatch:
    """Sample n_samples i.i.d. uniform X in F_2^n and noisy parity label Y."""
    if task.n_dim > 16 or n_samples <= 0:
        raise ValueError(f"Unsupported n_dim={task.n_dim} or n_samples={n_samples}")
    col_bits = [rng.getrandbits(n_samples) for _ in range(task.n_dim)]
    y_clean = 0
    m = task.target_mask
    idx = 0
    while m:
        if m & 1:
            y_clean ^= col_bits[idx]
        m >>= 1
        idx += 1
    if task.polarity:
        y_clean ^= (1 << n_samples) - 1
    noise_bits = 0
    eta = task.eta
    if eta > 0.0:
        for s in range(n_samples):
            if rng.random() < eta:
                noise_bits |= (1 << s)
    y_bits = y_clean ^ noise_bits
    padded = col_bits + [0] * (16 - task.n_dim)
    return SampleBatch(
        n_dim=task.n_dim,
        n_samples=n_samples,
        col_bits=tuple(col_bits),
        y_bits=y_bits,
        t0=_build_nibble_table(padded[0:4]),
        t1=_build_nibble_table(padded[4:8]),
        t2=_build_nibble_table(padded[8:12]),
        t3=_build_nibble_table(padded[12:16]),
    )


def eval_mask_on_batch(mask: int, batch: SampleBatch) -> int:
    return (
        batch.t0[mask & 15]
        ^ batch.t1[(mask >> 4) & 15]
        ^ batch.t2[(mask >> 8) & 15]
        ^ batch.t3[(mask >> 12) & 15]
    )


# Candidate memoization cache (used ONLY when use_cache=True; strictly bypassed in [4A] learned USE mode!)
_CAND_CACHE: Dict[Tuple[int, int, Tuple[int, ...]], Tuple[Tuple[int, ...], frozenset]] = {}


def _compute_dedup_candidates(
    n_dim: int,
    arity_r: int,
    mat_masks: Tuple[int, ...],
) -> Tuple[Tuple[int, ...], frozenset]:
    seen: set[int] = set()
    for kx in range(1, min(arity_r, n_dim) + 1):
        for comb in itertools.combinations(range(n_dim), kx):
            m = 0
            for v in comb:
                m |= (1 << v)
            seen.add(m)
    max_km = min(arity_r, len(mat_masks))
    for km in range(1, max_km + 1):
        for mcomb in itertools.combinations(mat_masks, km):
            base = 0
            for pm in mcomb:
                base ^= pm
            max_kx = min(arity_r - km, n_dim)
            if base != 0:
                seen.add(base)
            for kx in range(1, max_kx + 1):
                for xcomb in itertools.combinations(range(n_dim), kx):
                    m = base
                    for v in xcomb:
                        m ^= (1 << v)
                    if m != 0:
                        seen.add(m)
    ordered = tuple(sorted(seen))
    return (ordered, frozenset(ordered))


def get_dedup_candidates(
    n_dim: int,
    arity_r: int,
    materials: Sequence[ParityFunction],
    use_cache: bool = True,
) -> Tuple[Tuple[int, ...], frozenset]:
    """Return deduplicated nonzero bitmasks reachable by one parity gate of arity <= r."""
    mat_masks = tuple(sorted({m.mask for m in materials}))
    if not use_cache:
        return _compute_dedup_candidates(n_dim, arity_r, mat_masks)
    key = (n_dim, arity_r, mat_masks)
    cached = _CAND_CACHE.get(key)
    if cached is not None:
        return cached
    res = _compute_dedup_candidates(n_dim, arity_r, mat_masks)
    _CAND_CACHE[key] = res
    return res


def clear_material_cache() -> None:
    """Clear all material-keyed entries (keeping raw-only empty-material keys)."""
    to_del = [k for k in _CAND_CACHE if len(k[2]) > 0]
    for k in to_del:
        del _CAND_CACHE[k]


@dataclass(frozen=True)
class ObservableOutcome:
    """Strictly truth-free outcome returned to an observer (ZERO ground-truth fields)."""
    certified: bool        # Observable G_R(e) in {0, 1}
    proposed_mask: int
    proposed_pol: int
    queries_used: int
    cand_evals: int


@dataclass(frozen=True)
class InnerOutcome:
    """Evaluator-side outcome of one stationary inner measurement G_R(e)."""
    certified: bool        # Observable G_R(e) in {0, 1}
    true_certified: bool   # Evaluator-only: certified AND exact target law
    struct_expr: bool      # Evaluator-only: target_mask in deduplicated candidate set
    prop_hit: bool         # Evaluator-only: top proposal == (target_mask, polarity)
    proposed_mask: int
    proposed_pol: int
    queries_used: int
    cand_evals: int


def _search_on_batches_core(
    n_dim: int,
    arity_r: int,
    materials: Sequence[ParityFunction],
    disc_batch: SampleBatch,
    cert_batch: SampleBatch,
    obs_rng: random.Random,
    alpha_in: float = INNER_ALPHA,
    lam_in: float = INNER_LAM,
    charge_queries: bool = True,
    use_cache: bool = True,
) -> Tuple[ObservableOutcome, frozenset[int]]:
    """Core stationary inner search G_R(e) taking ZERO ground-truth inputs."""
    cands, cands_set = get_dedup_candidates(n_dim, arity_r, materials, use_cache=use_cache)

    nd = disc_batch.n_samples
    y_d = disc_batch.y_bits
    t0, t1, t2, t3 = disc_batch.t0, disc_batch.t1, disc_batch.t2, disc_batch.t3

    best_score = -1
    best_ties: List[Tuple[int, int]] = []
    for mask in cands:
        pred = t0[mask & 15] ^ t1[(mask >> 4) & 15] ^ t2[(mask >> 8) & 15] ^ t3[(mask >> 12) & 15]
        diff_c = (pred ^ y_d).bit_count()
        hits = nd - diff_c
        if hits > diff_c:
            sc = hits
            pol = 0
        elif diff_c > hits:
            sc = diff_c
            pol = 1
        else:
            sc = hits
            pol = -1
        if sc > best_score:
            best_score = sc
            best_ties = [(mask, pol)]
        elif sc == best_score:
            best_ties.append((mask, pol))

    chosen_mask, chosen_pol = obs_rng.choice(best_ties)
    if chosen_pol == -1:
        chosen_pol = 0 if obs_rng.random() < 0.5 else 1

    pred_c = eval_mask_on_batch(chosen_mask, cert_batch)
    if chosen_pol == 1:
        pred_c ^= (1 << cert_batch.n_samples) - 1
    eproc = BinaryClasswiseEProcess(lam=lam_in)
    eproc.update_bit_batch(cert_batch.y_bits, pred_c, cert_batch.n_samples)
    certified = eproc.crossed(alpha_in)

    q_used = (disc_batch.n_samples + cert_batch.n_samples) if charge_queries else 0
    return (
        ObservableOutcome(
            certified=certified,
            proposed_mask=chosen_mask,
            proposed_pol=chosen_pol,
            queries_used=q_used,
            cand_evals=len(cands),
        ),
        cands_set,
    )


def run_observable_search_on_batches(
    n_dim: int,
    arity_r: int,
    materials: Sequence[ParityFunction],
    disc_batch: SampleBatch,
    cert_batch: SampleBatch,
    obs_rng: random.Random,
    alpha_in: float = INNER_ALPHA,
    lam_in: float = INNER_LAM,
    charge_queries: bool = True,
    use_cache: bool = True,
) -> ObservableOutcome:
    """Truth-free observer measurement G_R(e): accepts ZERO ground-truth task fields."""
    obs_out, _ = _search_on_batches_core(
        n_dim=n_dim,
        arity_r=arity_r,
        materials=materials,
        disc_batch=disc_batch,
        cert_batch=cert_batch,
        obs_rng=obs_rng,
        alpha_in=alpha_in,
        lam_in=lam_in,
        charge_queries=charge_queries,
        use_cache=use_cache,
    )
    return obs_out


def eval_observable_episode(
    n_dim: int,
    arity_r: int,
    materials: Sequence[ParityFunction],
    sample_fn: Callable[[int], SampleBatch],
    obs_rng: random.Random,
    n_d: int = DEFAULT_ND,
    n_c: int = DEFAULT_NC,
    alpha_in: float = INNER_ALPHA,
    use_cache: bool = True,
) -> ObservableOutcome:
    """Truth-free observer episode evaluation via opaque batch sampler closure."""
    disc = sample_fn(n_d)
    cert = sample_fn(n_c)
    return run_observable_search_on_batches(
        n_dim=n_dim,
        arity_r=arity_r,
        materials=materials,
        disc_batch=disc,
        cert_batch=cert,
        obs_rng=obs_rng,
        alpha_in=alpha_in,
        use_cache=use_cache,
    )


def run_inner_search_on_batches(
    task: EpisodeTask,
    arity_r: int,
    materials: Sequence[ParityFunction],
    disc_batch: SampleBatch,
    cert_batch: SampleBatch,
    obs_rng: random.Random,
    alpha_in: float = INNER_ALPHA,
    lam_in: float = INNER_LAM,
    charge_queries: bool = True,
    use_cache: bool = True,
) -> InnerOutcome:
    """Evaluator-wrapped stationary inner measurement G_R(e) on pre-drawn batches."""
    obs_out, cands_set = _search_on_batches_core(
        n_dim=task.n_dim,
        arity_r=arity_r,
        materials=materials,
        disc_batch=disc_batch,
        cert_batch=cert_batch,
        obs_rng=obs_rng,
        alpha_in=alpha_in,
        lam_in=lam_in,
        charge_queries=charge_queries,
        use_cache=use_cache,
    )
    struct_expr = (task.target_mask in cands_set)
    prop_hit = (obs_out.proposed_mask == task.target_mask and obs_out.proposed_pol == task.polarity)
    true_certified = obs_out.certified and prop_hit
    return InnerOutcome(
        certified=obs_out.certified,
        true_certified=true_certified,
        struct_expr=struct_expr,
        prop_hit=prop_hit,
        proposed_mask=obs_out.proposed_mask,
        proposed_pol=obs_out.proposed_pol,
        queries_used=obs_out.queries_used,
        cand_evals=obs_out.cand_evals,
    )


def eval_inner_episode(
    task: EpisodeTask,
    arity_r: int,
    materials: Sequence[ParityFunction],
    world_rng: random.Random,
    obs_rng: random.Random,
    n_d: int = DEFAULT_ND,
    n_c: int = DEFAULT_NC,
    alpha_in: float = INNER_ALPHA,
    use_cache: bool = True,
) -> InnerOutcome:
    """Draw fresh (N_d, N_c) batches from task and run evaluator-wrapped G_R(e)."""
    disc = draw_parity_batch(task, n_d, world_rng)
    cert = draw_parity_batch(task, n_c, world_rng)
    return run_inner_search_on_batches(
        task=task,
        arity_r=arity_r,
        materials=materials,
        disc_batch=disc,
        cert_batch=cert,
        obs_rng=obs_rng,
        alpha_in=alpha_in,
        use_cache=use_cache,
    )


# =============================================================================
# EXECUTED WORLD 1 ACQUISITION (REAL SAMPLES, DISCOVERY & CERTIFICATION)
# =============================================================================

@dataclass
class W1AcquisitionResult:
    claims: List[PredictiveClaim]
    utilities: List[MaterialUtility]
    total_q: int               # Observer-visible queries (discovery + cert + 1 accepted cal batch/fn)
    sim_cond_discarded_q: int  # Simulator-side discarded conditioning draws (excluded from observer TotalQ)
    total_cand: int
    exact_recovered: int
    acq_failed: int
    attempts_used: int
    cond_draws_total: int
    cond_exact_matched: int
    cond_cap_missed: int


def acquire_w1_pair_pool(
    n_dim: int,
    true_pair_masks: Sequence[int],
    world_rng: random.Random,
    obs_rng: random.Random,
    exact_match_hits: Optional[int] = None,
    transcript_n: int = 40,
    max_attempts_per_z: int = 5,
    max_cond_draws_per_z: int = 2000,
) -> W1AcquisitionResult:
    """Execute genuine World 1 acquisition of pair functions on side-targets Z_0..Z_{L-1}.

    Frozen failure & conditioning rules:
      1. For each side-target Z_i (truth = XOR of true_pair_masks[i] with eta=0.10),
         run raw arity<=2 discovery (N_d=26) + fresh certification (N_c=60) via
         eval_inner_episode (up to max_attempts_per_z=5 attempts), charging EVERY
         actual query and candidate evaluation to total_q / total_cand.
      2. Frozen failure rule: if all max_attempts_per_z attempts fail to certify,
         increment acq_failed and DO NOT insert any uncertified proposal into the
         usable pool (claims/utilities contain ONLY genuinely certified functions).
      3. For each certified function, draw a real transcript_n-sample calibration
         batch from Z_i. When exact_match_hits is specified ([2A] EqualPast boundary
         control), the simulator draws up to max_cond_draws_per_z batches until
         observing exact_match_hits agreements; ONLY the 1 accepted calibration batch
         (transcript_n queries) is charged to observer-visible total_q, while all
         discarded conditioning draws are accounted separately in
         sim_cond_discarded_q. Frozen cap-miss rule: if exact_match_hits is not
         observed within max_cond_draws_per_z draws, increment cond_cap_missed,
         count all draws in sim_cond_discarded_q, and EXCLUDE the claim under the
         reduced-pool rule so non-exact histories never enter [2A].
    """
    claims: List[PredictiveClaim] = []
    utilities: List[MaterialUtility] = []
    total_q = 0
    sim_cond_discarded_q = 0
    total_cand = 0
    exact_rec = 0
    acq_failed = 0
    attempts_used = 0
    cond_draws_total = 0
    cond_exact_matched = 0
    cond_cap_missed = 0

    for idx, true_mask in enumerate(true_pair_masks):
        task_z = EpisodeTask(n_dim=n_dim, target_mask=true_mask, polarity=0, eta=DEFAULT_ETA)
        acquired_fn: Optional[ParityFunction] = None
        acquired_pol = 0
        for _ in range(max_attempts_per_z):
            attempts_used += 1
            out = eval_inner_episode(task_z, 2, [], world_rng, obs_rng, n_d=DEFAULT_ND, n_c=DEFAULT_NC)
            total_q += out.queries_used
            total_cand += out.cand_evals
            if out.certified:
                acquired_fn = ParityFunction.create(out.proposed_mask, n_dim)
                acquired_pol = out.proposed_pol
                if out.proposed_mask == true_mask and out.proposed_pol == 0:
                    exact_rec += 1
                break
        if acquired_fn is None:
            # Frozen failure rule: NEVER admit an uncertified proposal into the usable pool
            acq_failed += 1
            continue

        # Draw real W1 calibration transcript batch (optionally conditioned for [2A] EqualPast control)
        hits = 0
        if exact_match_hits is not None:
            draws_this_z = 0
            matched = False
            h_obs = 0
            for _ in range(max_cond_draws_per_z):
                draws_this_z += 1
                cond_draws_total += 1
                cal_batch = draw_parity_batch(task_z, transcript_n, world_rng)
                pred_b = eval_mask_on_batch(acquired_fn.mask, cal_batch)
                if acquired_pol == 1:
                    pred_b ^= (1 << transcript_n) - 1
                h_obs = transcript_n - (pred_b ^ cal_batch.y_bits).bit_count()
                if h_obs == exact_match_hits:
                    matched = True
                    break
            if matched:
                cond_exact_matched += 1
                hits = h_obs
                total_q += transcript_n
                sim_cond_discarded_q += (draws_this_z - 1) * transcript_n
            else:
                # Frozen cap-miss rule: exclude non-matching history under the reduced-pool rule
                cond_cap_missed += 1
                sim_cond_discarded_q += draws_this_z * transcript_n
                continue
        else:
            cal_batch = draw_parity_batch(task_z, transcript_n, world_rng)
            pred_b = eval_mask_on_batch(acquired_fn.mask, cal_batch)
            if acquired_pol == 1:
                pred_b ^= (1 << transcript_n) - 1
            hits = transcript_n - (pred_b ^ cal_batch.y_bits).bit_count()
            total_q += transcript_n
            cond_draws_total += 1
            cond_exact_matched += 1

        claims.append(
            PredictiveClaim(
                fn=acquired_fn,
                target_name=f"Z_{idx}",
                target_idx=idx,
                polarity=acquired_pol,
                status="CERTIFIED",
                w1_hits=hits,
                w1_n=transcript_n,
                w1_recency=transcript_n,
                w1_freq=transcript_n,
            )
        )
        utilities.append(MaterialUtility(fn=acquired_fn, origin="w1_acquired"))

    return W1AcquisitionResult(
        claims=claims,
        utilities=utilities,
        total_q=total_q,
        sim_cond_discarded_q=sim_cond_discarded_q,
        total_cand=total_cand,
        exact_recovered=exact_rec,
        acq_failed=acq_failed,
        attempts_used=attempts_used,
        cond_draws_total=cond_draws_total,
        cond_exact_matched=cond_exact_matched,
        cond_cap_missed=cond_cap_missed,
    )


# =============================================================================
# FULL RECURSIVE OBJECT SERIALIZATION & EVALUATOR-SIDE TRUE FORGETTING AUDIT
# =============================================================================

# Scalar counter/hyperparameter field names that hold non-mask metadata integers/floats.
# Scope caveat: this exemption list covers named counters/hyperparameters of this observer;
# the audit verifies absence of the tested encodings of forbidden masks, not universal encoding invariance.
_NON_MASK_SCALAR_KEYS = frozenset({
    "n_dim",
    "forget_events",
    "pre_drift_forgets",
    "ledger_j",
    "j",
    "slot_index",
    "consec_fails",
    "peak_work_mem",
    "steps",
    "n",
    "n0",
    "n1",
    "n_pairs",
    "arity",
    "alpha_total",
    "alpha_j",
    "p0",
    "lam",
    "log_e",
    "log_e0",
    "log_e1",
    "_log_1",
    "_log_0",
    "_log_win",
    "_log_loss",
    "unlock_trials",
    "unlock_successes",
})


def serialize_full_object(obj: Any) -> Any:
    """Automatically and recursively serialize an entire Python object graph.

    Inspects EVERY attribute of `obj.__dict__` FIRST (including non-slots dataclasses
    and any dynamically attached attributes) before falling back to dataclass fields
    for slots-only dataclasses. Raises TypeError on unsupported types.
    """
    if obj is None or isinstance(obj, (bool, int, float, str)):
        return obj
    if isinstance(obj, (list, tuple)):
        return [serialize_full_object(x) for x in obj]
    if isinstance(obj, (set, frozenset)):
        return [serialize_full_object(x) for x in sorted(obj, key=repr)]
    if isinstance(obj, dict):
        return {str(k): serialize_full_object(v) for k, v in obj.items()}
    if hasattr(obj, "__dict__"):
        return {k: serialize_full_object(v) for k, v in vars(obj).items()}
    if dataclasses.is_dataclass(obj) and not isinstance(obj, type):
        return {f.name: serialize_full_object(getattr(obj, f.name)) for f in dataclasses.fields(obj)}
    raise TypeError(f"Unsupported type for full state serialization: {type(obj).__name__}")


def audit_true_forgetting_state(
    state_obj: Any,
    forbidden_masks: Sequence[int],
    check_cand_cache: bool = True,
) -> Tuple[bool, str]:
    """Evaluator-side True Forgetting audit over complete serialized observer state + cache.

    Checks:
      1. Automatic full-object JSON serialization succeeds (inspecting full `__dict__`
         even for dataclasses with dynamically attached attributes).
      2. No hex fn_id (`Pxxxx`) for any forbidden mask appears anywhere in JSON text.
      3. No dict key anywhere equals str(m), hex(m), or fn_id for any forbidden mask m.
      4. No integer value in ANY field (except named metadata counters in
         _NON_MASK_SCALAR_KEYS) matches any forbidden mask.
      5. No non-empty `dig_supports`, `pair_counts`, or non-null `retained` survives.
      6. If `check_cand_cache=True`, inspects BOTH keys and exact cached values of
         `_CAND_CACHE`: rejects any material-keyed cache entry (key leak, value leak,
         or residual material entry) and verifies raw-keyed entries match the exact
         canonical `(tuple, frozenset)` generated independently of `_CAND_CACHE`
         (catching same-size replacements as well as appended masks).
    """
    try:
        serialized = serialize_full_object(state_obj)
        state_json = json.dumps(serialized, sort_keys=True)
    except (TypeError, ValueError) as exc:
        return (False, f"serialization_error:{exc}")

    forbidden_set = set(forbidden_masks)
    forbidden_key_strs = set()
    for fm in forbidden_masks:
        fn_id = f"P{fm:04x}"
        if fn_id in state_json:
            return (False, f"fn_id_leaked:{fn_id}")
        forbidden_key_strs.add(str(fm))
        forbidden_key_strs.add(fn_id)
        forbidden_key_strs.add(hex(fm))

    def _walk(node: Any, path: str, parent_key: str) -> Optional[str]:
        if isinstance(node, dict):
            for k, v in node.items():
                if k in forbidden_key_strs:
                    return f"dict_key_leaked:{path}.{k}"
                if k in ("dig_supports", "pair_counts") and v:
                    return f"stale_buffer_nonempty:{path}.{k}"
                if k == "retained" and v is not None:
                    return f"retained_nonnull:{path}.{k}"
                err = _walk(v, f"{path}.{k}", k)
                if err is not None:
                    return err
        elif isinstance(node, list):
            for i, item in enumerate(node):
                err = _walk(item, f"{path}[{i}]", parent_key)
                if err is not None:
                    return err
        elif isinstance(node, int) and not isinstance(node, bool):
            if parent_key not in _NON_MASK_SCALAR_KEYS and node in forbidden_set:
                return f"int_mask_leaked:{path}={node}"
        elif isinstance(node, str):
            if node in forbidden_key_strs and parent_key not in ("label", "variant", "mode"):
                return f"str_mask_leaked:{path}={node}"
        return None

    err = _walk(serialized, "root", "root")
    if err is not None:
        return (False, err)

    if check_cand_cache:
        for (c_ndim, c_r, mat_masks), (cand_tuple, cand_set) in _CAND_CACHE.items():
            if mat_masks:
                for mm in mat_masks:
                    if mm in forbidden_set:
                        return (False, f"cand_cache_key_leaked:{mm}")
                for fm in forbidden_set:
                    if fm in cand_set or fm in cand_tuple:
                        return (False, f"cand_cache_val_leaked:{fm}")
                return (False, f"cand_cache_material_entry:{mat_masks}")
            else:
                canon_tuple, canon_set = _compute_dedup_candidates(c_ndim, c_r, ())
                if cand_tuple != canon_tuple or cand_set != canon_set:
                    return (False, f"cand_cache_raw_tampered:{c_ndim},{c_r}")

    return (True, "CLEAN")


# =============================================================================
# DETERMINISTIC TURAN / PAIR-GRAPH HELPERS
# =============================================================================

def build_turan_pairs(n_dim: int, s_order: int = 4) -> List[Tuple[int, int]]:
    k_parts = s_order - 1
    q, rem = divmod(n_dim, k_parts)
    pairs: List[Tuple[int, int]] = []
    start = 0
    for part in range(k_parts):
        sz = q + (1 if part < rem else 0)
        verts = list(range(start, start + sz))
        for a, b in itertools.combinations(verts, 2):
            pairs.append((a, b))
        start += sz
    return pairs


def build_cycle_pairs(n_dim: int) -> List[Tuple[int, int]]:
    return [(i, (i + 1) % n_dim) for i in range(n_dim)]


def build_cycle_complement_pairs(n_dim: int) -> List[Tuple[int, int]]:
    cyc = {(min(i, (i + 1) % n_dim), max(i, (i + 1) % n_dim)) for i in range(n_dim)}
    return [p for p in itertools.combinations(range(n_dim), 2) if p not in cyc]


# =============================================================================
# MODULE 1: EXACT COMBINATORICS, EXACT FRACTION LAWS & 300-SEED NULL AUDITS
# =============================================================================

def run_module_1(seed_offset: int) -> None:
    print("=" * 80)
    print("MODULE 1: EXACT THEOREMS (54.1-54.3), FRACTION LAWS & 300-SEED NULL AUDITS")
    print("=" * 80)

    # --- [1A] Theorem 54.1(a)-(b) ---
    print("\n--- [1A] Theorem 54.1(a)-(b): Pair-Parity Turan, Arbitrary-Weight n=9 Phase Transition & 2-Matching ---")
    print("1) Complement-Turan universal pair cover m_min^(1)(n, 4) (within pair-parity dictionaries):")
    for n in (6, 8, 9, 10, 12, 16):
        q, r0 = divmod(n, 3)
        formula = r0 * math.comb(q + 1, 2) + (3 - r0) * math.comb(q, 2)
        turan_edges = build_turan_pairs(n, 4)
        if len(turan_edges) != formula:
            raise RuntimeError(f"Turan size mismatch for n={n}")
        edge_masks = [(1 << a) | (1 << b) for a, b in turan_edges]
        total_4 = math.comb(n, 4)
        uncovered = 0
        for s_comb in itertools.combinations(range(n), 4):
            sm = mask_from_vars(s_comb)
            if not any((em & sm) == em for em in edge_masks):
                uncovered += 1
        if uncovered != 0:
            raise RuntimeError(f"Turan failed to cover all 4-sets at n={n}")
        opt_note = ""
        if n == 6:
            all_e = [(1 << a) | (1 << b) for a, b in itertools.combinations(range(6), 2)]
            all_s = [mask_from_vars(c) for c in itertools.combinations(range(6), 4)]
            for sub in itertools.combinations(all_e, formula - 1):
                if all(any((em & sm) == em for em in sub) for sm in all_s):
                    raise RuntimeError("Found smaller cover than Turan at n=6")
            opt_note = " (exhaustively verified exact min)"
        elif n == 8:
            opt_note = " (matches Hallway verify_pair_cover.py exact min=7)"
        print(f"  n={n:2d}: m_min^(1)={formula:2d}, covered={total_4 - uncovered}/{total_4} (100.0%){opt_note}")

    print("\n2) Multi-Pair Lemma exhaustive verification (n=6, s=4, r=3, j=1..3):")
    s0 = mask_from_vars((0, 1, 2, 3))
    avoiding_pairs = [
        (1 << a) | (1 << b)
        for a, b in itertools.combinations(range(6), 2)
        if (((1 << a) | (1 << b)) & s0).bit_count() <= 1
    ]
    violations = 0
    checked_mp = 0
    for j in (1, 2, 3):
        for pcomb in itertools.combinations(avoiding_pairs, j):
            t_xor = 0
            for pm in pcomb:
                t_xor ^= pm
            checked_mp += 1
            if j + (s0 ^ t_xor).bit_count() <= 3:
                violations += 1
    if violations != 0:
        raise RuntimeError(f"Multi-pair lemma violated {violations} times")
    print(f"  avoiding_pairs={len(avoiding_pairs)}, subsets_checked={checked_mp}, violations={violations} (EXACT)")

    print("\n3) Arbitrary-weight single parity coverage (K=1, s=4, r=3) — exact n=9 weight phase transition:")
    for n in (6, 8, 9, 10, 12, 16):
        tot = math.comb(n, 4)
        cov_by_w: Dict[int, int] = {}
        for w in range(1, n + 1):
            c = 0
            for k in range(0, min(4, w) + 1):
                if 4 + w - 2 * k <= 2 and n - w >= 4 - k:
                    c += math.comb(w, k) * math.comb(n - w, 4 - k)
            cov_by_w[w] = c
        best_c = max(cov_by_w.values())
        best_ws = [w for w, c in cov_by_w.items() if c == best_c]
        w2, w4, w6 = cov_by_w[2], cov_by_w[4], cov_by_w.get(6, 0)
        if w2 - w4 != (n - 4) * (n - 9) // 2:
            raise RuntimeError(f"Phase transition identity mismatch at n={n}")
        print(
            f"  n={n:2d}: w=2:{w2:3d}/{tot:<4d} ({w2/tot*100:5.2f}%) | "
            f"w=4:{w4:3d}/{tot:<4d} | w=6:{w6:2d}/{tot:<4d} | "
            f"opt_weight={best_ws} ({best_c}/{tot}={best_c/tot*100:5.2f}%)"
        )

    print("\n4) Theorem 54.1(b) Exact 2-Matching Universal Cover (r=2 triangle horizon, s=4, pair-parity class):")
    for n in (4, 5, 6, 8, 12):
        formula = n * (n - 3) // 2
        cover = build_cycle_complement_pairs(n)
        if len(cover) != formula:
            raise RuntimeError(f"2-matching size mismatch at n={n}")
        cover_set = set(cover)
        tot4 = math.comb(n, 4)
        uncov = 0
        for a, b, c, d in itertools.combinations(range(n), 4):
            m1 = ((a, b) in cover_set and (c, d) in cover_set)
            m2 = ((a, c) in cover_set and (b, d) in cover_set)
            m3 = ((a, d) in cover_set and (b, c) in cover_set)
            if not (m1 or m2 or m3):
                uncov += 1
        if uncov != 0:
            raise RuntimeError(f"Cycle complement failed 2-matching at n={n}")
        exh_note = ""
        if n in (4, 5, 6):
            all_edges = list(itertools.combinations(range(n), 2))
            for comp_edges in itertools.combinations(all_edges, n + 1):
                deg = [0] * n
                adj = [0] * n
                star = False
                for u, v in comp_edges:
                    deg[u] += 1
                    deg[v] += 1
                    if deg[u] >= 3 or deg[v] >= 3:
                        star = True
                        break
                    adj[u] |= (1 << v)
                    adj[v] |= (1 << u)
                if star:
                    continue
                if not any((adj[u] & adj[v]) != 0 for u, v in comp_edges):
                    raise RuntimeError(f"Found smaller 2-matching cover at n={n}")
            exh_note = " (exhaustively verified exact min)"
        print(
            f"  n={n:2d}: m_min^(2)={formula:2d}, covered={tot4-uncov}/{tot4} (100.0%){exh_note} | "
            f"K=2 pairs: 1/{tot4}, caveat 1 weight-3 parity: {n-3}/{tot4}"
        )

    # --- [1B] Exact Fraction Laws: Boundaries I-III, Theorem 54.2(b), Theorem 54.3(c) ---
    print("\n--- [1B] Exact Fraction Laws: Theorem 54.1(c) Boundaries I-III, Theorem 54.2(b), Theorem 54.3(c) ---")
    print("1) Boundary I (n=16, s=4, L=4 disjoint pairs, K=1): designated motif retention vs incidental filler cover:")
    b1_motif = Fraction(1, 4)
    b1_incid = Fraction(1, math.comb(14, 2))
    b1_struct = b1_motif + (1 - b1_motif) * b1_incid
    print(
        f"  Designated-motif retention <= K/L = {b1_motif} ({float(b1_motif)*100:.2f}%) | "
        f"Incidental wrong-pair filler hit = {b1_incid} ({float(b1_incid)*100:.2f}%) | "
        f"Total structural cover = {b1_struct} ({float(b1_struct)*100:.2f}%)"
    )

    print("2) Boundary II prior-average fixed K=1 pair rate 12/[n(n-1)] vs identified recurring U (structural=1):")
    for n in (8, 12, 16):
        f_rate = Fraction(12, n * (n - 1))
        print(f"  n={n:2d}: Fixed-K1={f_rate} ({float(f_rate)*100:5.2f}%) vs Identified-U=1 (ratio {float(1/f_rate):.2f}x)")

    print("3) Boundary III non-revisiting greedy lock-in witness (p1=1/2, p2=1/4, p3=9/10; lock on ep1 win):")
    p1_b, p3_b, q_lock = Fraction(1, 2), Fraction(9, 10), Fraction(1, 2)
    regret_slope = q_lock * (p3_b - p1_b)
    print(f"  Locked-branch transcript TV=0 | q_lock={q_lock} | Expected linear regret slope = {regret_slope}*T ({float(regret_slope):.2f}*T)")

    print("\n4) Theorem 54.2(b) Exact Two-Sided Signed-Parity Independent-Distractor Proposal Confusion (eta=1/10):")
    for nd in (18, DEFAULT_ND):
        p = Fraction(9, 10)
        q = Fraction(1, 10)
        half = Fraction(1, 2)
        pt: Dict[int, Fraction] = {}
        pn: Dict[int, Fraction] = {}
        for s in range(nd + 1):
            t = max(s, nd - s)
            c = math.comb(nd, s)
            pt[t] = pt.get(t, Fraction(0)) + c * (p ** s) * (q ** (nd - s))
            pn[t] = pn.get(t, Fraction(0)) + c * (half ** nd)
        tvals = sorted(pn.keys())
        cdf_le: Dict[int, Fraction] = {}
        cdf_lt: Dict[int, Fraction] = {}
        acc = Fraction(0)
        for t in tvals:
            cdf_lt[t] = acc
            acc += pn[t]
            cdf_le[t] = acc
        print(f"  N_d={nd} (m = |C|-1 independent null competitors):")
        for label, m in (
            ("K=1 exact-w4 (m=90)", 90),
            ("K=1 full-r3 (m=786)", 786),
            ("M=4 disj (m=1129)", 1129),
            ("Raw-r4 (m=2515)", 2515),
            ("M=16 C_16 (m=3263)", 3263),
            ("M=35 Turan (m=7834)", 7834),
        ):
            strict = Fraction(1) - sum(pt[t] * (cdf_le[t] ** m) for t in tvals)
            tie_or = Fraction(1) - sum(pt[t] * (cdf_lt[t] ** m) for t in tvals)
            print(f"    {label:20s}: P(max>true)={float(strict):.4f}, P(max>=true)={float(tie_or):.4f}")

    print("\n5) Theorem 54.3(c) Study 53 Errata Lemmas (A1, B1, A2 fair-coin exact cancellation):")
    m_ary, eta_f = 2, Fraction(3, 4)
    unsigned_tv = Fraction(1) - Fraction(m_ary) * eta_f / (m_ary - 1)
    signed_tv = abs(unsigned_tv)
    delta_w = Fraction(1, 48)
    print(f"  A1 (M=2, eta=3/4): raw_row_factor={unsigned_tv}, |raw|={signed_tv}, delta=1/48 => TV={signed_tv*delta_w} (unsigned={unsigned_tv*delta_w})")
    max_err_by_delta = []
    for d_val in (0.2, 0.5, 1.0):
        bound = math.tanh(d_val / 2.0)
        worst_emp = abs((1.0 / (1.0 + math.exp(-d_val))) - (1.0 / (1.0 + math.exp(d_val))))
        if abs(worst_emp - bound) > 1e-12:
            raise RuntimeError(f"B1 bound mismatch at delta={d_val}")
        max_err_by_delta.append(f"d={d_val}: max_err={worst_emp:.6f}==tanh(d/2)")
    print("  B1 (|log r_y|<=delta => |delta_log_odds|<=2*delta):", " | ".join(max_err_by_delta))
    p1, p2 = Fraction(17, 20), Fraction(1, 4)
    fair_exp = Fraction(1, 2) * (p1 - p2) + Fraction(1, 2) * (p2 - p1)
    if fair_exp != 0:
        raise RuntimeError("Fair-coin cancellation failed")
    print(f"  A2 fair-coin cancellation (p1={p1}, p2={p2}): fixed_bias={p1-p2}, fair_coin_E[D]={fair_exp} (EXACT)")

    # --- [1C] 300-Seed Synthetic E-Process Unit Audits + 9-Case Forgetting Audit & Edge Fixtures ---
    print(f"\n--- [1C] {N_SEEDS_NULL}-Seed Synthetic E-Process Gate Unit Audits (alpha={OUTER_ALPHA_TOTAL}) & 9-Case Forgetting Audit ---")
    fp_fixed_drift = 0
    fp_fair_drift = 0
    fp_fair_stat = 0
    fp_efail_bnd = 0
    for s in range(N_SEEDS_NULL):
        rng_d = derive_rng(seed_offset, "1c_drift_null", s)
        ledger_fix = OuterAlphaLedger(OUTER_ALPHA_TOTAL)
        slot_fix_pos = ledger_fix.allocate("fixed_A_gt_B")
        slot_fix_neg = ledger_fix.allocate("fixed_B_gt_A")
        e_fix_pos = PairedDiffEProcess(OUTER_DIFF_LAM)
        e_fix_neg = PairedDiffEProcess(OUTER_DIFF_LAM)

        ledger_fair = OuterAlphaLedger(OUTER_ALPHA_TOTAL)
        slot_fair_pos = ledger_fair.allocate("fair_A_gt_B")
        slot_fair_neg = ledger_fair.allocate("fair_B_gt_A")
        e_fair_pos = PairedDiffEProcess(OUTER_DIFF_LAM)
        e_fair_neg = PairedDiffEProcess(OUTER_DIFF_LAM)

        fix_crossed = False
        fair_crossed = False
        for k in range(20):
            p_pos0 = 0.85 - 0.01 * k
            p_pos1 = 0.25 + 0.005 * k
            g_pos0 = 1 if rng_d.random() < p_pos0 else 0
            g_pos1 = 1 if rng_d.random() < p_pos1 else 0
            d_fix = g_pos0 - g_pos1
            e_fix_pos.update(d_fix)
            e_fix_neg.update(-d_fix)
            if e_fix_pos.crossed(slot_fix_pos.alpha_j) or e_fix_neg.crossed(slot_fix_neg.alpha_j):
                fix_crossed = True
            d_fair = (g_pos0 - g_pos1) if (rng_d.random() < 0.5) else (g_pos1 - g_pos0)
            e_fair_pos.update(d_fair)
            e_fair_neg.update(-d_fair)
            if e_fair_pos.crossed(slot_fair_pos.alpha_j) or e_fair_neg.crossed(slot_fair_neg.alpha_j):
                fair_crossed = True
        if fix_crossed:
            fp_fixed_drift += 1
        if fair_crossed:
            fp_fair_drift += 1

        rng_s = derive_rng(seed_offset, "1c_stat_null", s)
        ledger_st = OuterAlphaLedger(OUTER_ALPHA_TOTAL)
        sl_p = ledger_st.allocate("stat_pos")
        sl_n = ledger_st.allocate("stat_neg")
        ep_p = PairedDiffEProcess(OUTER_DIFF_LAM)
        ep_n = PairedDiffEProcess(OUTER_DIFF_LAM)
        st_crossed = False
        for _ in range(40):
            d = (1 if rng_s.random() < 0.5 else 0) - (1 if rng_s.random() < 0.5 else 0)
            ep_p.update(d)
            ep_n.update(-d)
            if ep_p.crossed(sl_p.alpha_j) or ep_n.crossed(sl_n.alpha_j):
                st_crossed = True
        if st_crossed:
            fp_fair_stat += 1

        rng_ef = derive_rng(seed_offset, "1c_efail_bnd", s)
        led_ef = OuterAlphaLedger(OUTER_ALPHA_TOTAL)
        cf = 0
        act_ef: Optional[Tuple[LedgerSlot, OneSidedBinaryEProcess, int]] = None
        ef_crossed = False
        for ep_idx in range(120):
            g_val = 1 if rng_ef.random() < OUTER_FAIL_P_OK else 0
            if act_ef is not None:
                sl, ep_f, st_c = act_ef
                ep_f.update(g_val)
                st_c += 1
                if ep_f.crossed(sl.alpha_j):
                    ef_crossed = True
                    break
                if st_c >= 18 or ep_f.log_e < -1.5:
                    act_ef = None
                    cf = 0
                else:
                    act_ef = (sl, ep_f, st_c)
            else:
                if g_val == 0:
                    cf += 1
                    if cf >= 3:
                        sl = led_ef.allocate(f"ef_{ep_idx}")
                        act_ef = (sl, OneSidedBinaryEProcess(OUTER_FAIL_P_OK, OUTER_FAIL_LAM, "below"), 0)
                        cf = 0
                else:
                    cf = 0
        if ef_crossed:
            fp_efail_bnd += 1

    for name, fp in (
        ("Fixed-Order v0->v1 under drift (A2 neg-ctrl)", fp_fixed_drift),
        ("Fair-Coin E_diff under drift (unit null)    ", fp_fair_drift),
        ("Fair-Coin E_diff stationary equal-arm (unit)", fp_fair_stat),
        ("Trigger+Fresh E_fail boundary p=0.65 (unit) ", fp_efail_bnd),
    ):
        lo, hi = wilson_ci(fp, N_SEEDS_NULL)
        print(f"  {name}: FP={fp:3d}/{N_SEEDS_NULL} ({fp/N_SEEDS_NULL*100:5.2f}%)  95% Wilson=[{lo*100:4.2f}%, {hi*100:5.2f}%]")

    # 9-Case Evaluator-Side True-Forgetting JSON + Cache Audit Unit Tests (with exact reason-prefix checks)
    u_old = (1 << 2) | (1 << 7)    # 132
    u_new = (1 << 10) | (1 << 14)  # 17408
    u_wrong = (1 << 1) | (1 << 5)  # 34 (incorrect learned mask retired by observer)
    clear_material_cache()
    ok1, m1 = audit_true_forgetting_state({"mode": "DIG", "retained": None, "dig_supports": [], "pair_counts": {}}, [u_old, u_new])
    ok2, m2 = audit_true_forgetting_state({"mode": "DIG", "retained": None, "hidden_archive": [u_old]}, [u_old, u_new])
    ok3, m3 = audit_true_forgetting_state({"mode": "DIG", "retained": None, "memo": [u_old]}, [u_old, u_new])
    ok4, m4 = audit_true_forgetting_state({"mode": "DIG", "retained": None, "notes": {str(u_old): 1}}, [u_old, u_new])
    # Negative test 5: cache key residue
    _CAND_CACHE[(16, 3, (u_old,))] = ((u_old,), frozenset({u_old}))
    ok5, m5 = audit_true_forgetting_state({"mode": "DIG", "retained": None, "dig_supports": [], "pair_counts": {}}, [u_old, u_new])
    clear_material_cache()
    # Negative test 6: cache value-only residue under unrelated material key
    _CAND_CACHE[(16, 3, (9999,))] = ((u_old,), frozenset({u_old}))
    ok6, m6 = audit_true_forgetting_state({"mode": "DIG", "retained": None, "dig_supports": [], "pair_counts": {}}, [u_old, u_new])
    clear_material_cache()
    # Negative test 7: same-size replacement inside a raw-keyed cache entry (exact canonical content check!)
    canon_t, _ = _compute_dedup_candidates(16, 3, ())
    tampered_w4 = (1 << 0) | (1 << 1) | (1 << 2) | (1 << 3)
    tampered_t = canon_t[:-1] + (tampered_w4,)
    _CAND_CACHE[(16, 3, ())] = (tampered_t, frozenset(tampered_t))
    ok7, m7 = audit_true_forgetting_state({"mode": "DIG", "retained": None, "dig_supports": [], "pair_counts": {}}, [u_old, u_new])
    _CAND_CACHE.pop((16, 3, ()), None)
    # Negative test 8: dynamic attribute attached onto a dataclass instance
    slot_dyn = LedgerSlot(slot_index=1, label="efail_0", alpha_j=0.025, crossed=True)
    setattr(slot_dyn, "sneaky_mask", u_old)
    ok8, m8 = audit_true_forgetting_state({"mode": "DIG", "retained": None, "slots": [slot_dyn]}, [u_old, u_new])
    # Negative test 9: incorrect learned mask retired and archived (caught via actual retired-mask tracking)
    ok9, m9 = audit_true_forgetting_state({"mode": "DIG", "retained": None, "hidden_archive": [u_wrong]}, [u_old, u_new, u_wrong])
    if not (
        ok1 and m1 == "CLEAN"
        and (not ok2 and m2.startswith("int_mask_leaked:"))
        and (not ok3 and m3.startswith("int_mask_leaked:"))
        and (not ok4 and m4.startswith("dict_key_leaked:"))
        and (not ok5 and m5.startswith("cand_cache_key_leaked:"))
        and (not ok6 and m6.startswith("cand_cache_val_leaked:"))
        and (not ok7 and m7.startswith("cand_cache_raw_tampered:"))
        and (not ok8 and m8.startswith("int_mask_leaked:"))
        and (not ok9 and m9.startswith("int_mask_leaked:"))
    ):
        raise RuntimeError(
            f"Forgetting audit unit test failed: "
            f"{(ok1,m1),(ok2,m2),(ok3,m3),(ok4,m4),(ok5,m5),(ok6,m6),(ok7,m7),(ok8,m8),(ok9,m9)}"
        )
    print(
        f"  9-Case Forgetting Audit Unit Test: Clean={ok1}({m1}) | Archive={ok2}({m2}) | "
        f"ArbitraryField={ok3}({m3}) | DictKey={ok4}({m4}) | CacheKey={ok5}({m5}) | "
        f"CacheVal={ok6}({m6}) | RawCacheSameSizeSwap={ok7}({m7}) | "
        f"DataclassDynAttr={ok8}({m8}) | WrongRetired={ok9}({m9})"
    )

    # Forced Protocol Edge-Case Fixtures (strictly deterministic fixed-seed unit tests,
    # independent of production seed_offset so --held-out never risks stochastic fixture aborts!)
    cap_res = acquire_w1_pair_pool(
        16, [(1 << 0) | (1 << 1)],
        derive_rng(0, "1c_edge_cap_w", 0),
        derive_rng(0, "1c_edge_cap_o", 0),
        exact_match_hits=0,
        transcript_n=40,
        max_attempts_per_z=5,
        max_cond_draws_per_z=1,
    )
    if cap_res.cond_cap_missed != 1 or len(cap_res.claims) != 0 or cap_res.sim_cond_discarded_q != 40:
        raise RuntimeError(f"Forced W1 cap-miss exclusion fixture failed: {cap_res}")

    edge_lib = [ParityFunction.create((1 << 0) | (1 << 1), 16), ParityFunction.create((1 << 2) | (1 << 3), 16)]
    edge_scr = [
        EpisodeTask(16, (1 << 0) | (1 << 1) | (1 << 4) | (1 << 5), 0, 0.0, context=0),
        EpisodeTask(16, (1 << 2) | (1 << 3) | (1 << 6) | (1 << 7), 0, 0.0, context=1),
    ]
    edge_crt = [
        EpisodeTask(16, (1 << 0) | (1 << 1) | (1 << 8) | (1 << 9), 0, 0.0, context=0),
        EpisodeTask(16, (1 << 2) | (1 << 3) | (1 << 10) | (1 << 11), 0, 0.0, context=1),
        EpisodeTask(16, (1 << 0) | (1 << 1) | (1 << 12) | (1 << 13), 0, 0.0, context=0),
    ]
    edge_fit = _fit_and_certify_router(
        edge_lib, edge_scr, edge_crt, 3,
        derive_rng(0, "1c_edge_rt_w", 0),
        derive_rng(0, "1c_edge_rt_o", 0),
        OuterAlphaLedger(OUTER_ALPHA_TOTAL),
    )
    if (
        edge_fit.cert_eps_advanced != 3
        or edge_fit.cert_eps_evaluated != 3
        or edge_fit.trailing_drained != 1
        or [r[0] for r in edge_fit.propensity_log] != [0, 1, 2]
    ):
        raise RuntimeError(f"Forced odd-length router drainage fixture failed: {edge_fit}")

    # Direct [2B] colliding-mask + wrong-mask common-population ObsFailed_Cat fixture
    u_cat_mask = (1 << 0) | (1 << 1)
    u_other_mask = (1 << 4) | (1 << 5)
    c_intact_col = PredictiveClaim(
        fn=ParityFunction.create(u_cat_mask, 16), target_name="Z2", target_idx=2, polarity=0, status="CERTIFIED"
    )
    c_fail_col = PredictiveClaim(
        fn=ParityFunction.create(u_cat_mask, 16), target_name="Z0", target_idx=0, polarity=0, status="FAILED_OBSERVED"
    )
    c_wrong_fail = PredictiveClaim(
        fn=ParityFunction.create(u_other_mask, 16), target_name="Z1", target_idx=1, polarity=0, status="FAILED_OBSERVED"
    )
    col_claims = [c_intact_col, c_fail_col, c_wrong_fail]
    failed_set = {0, 1}
    r_ic, o_ic, q_ic = _score_2b_role_and_obs_failed(col_claims, failed_set, u_cat_mask, c_intact_col)
    r_fc, o_fc, q_fc = _score_2b_role_and_obs_failed(col_claims, failed_set, u_cat_mask, c_fail_col)
    r_wf, o_wf, q_wf = _score_2b_role_and_obs_failed(col_claims, failed_set, u_cat_mask, c_wrong_fail)
    r_no, o_no, q_no = _score_2b_role_and_obs_failed([c_wrong_fail], failed_set, u_cat_mask, c_wrong_fail)
    if (
        (r_ic, o_ic, q_ic) != ("Intact_Cat", True, False)
        or (r_fc, o_fc, q_fc) != ("Failed_Cat", True, True)
        or (r_wf, o_wf, q_wf) != ("Failed_NonCat", True, False)
        or (r_no, o_no, q_no) != ("Failed_NonCat", False, False)
    ):
        raise RuntimeError(
            f"Forced [2B] collision scoring fixture failed: "
            f"{(r_ic, o_ic, q_ic)}, {(r_fc, o_fc, q_fc)}, {(r_wf, o_wf, q_wf)}, {(r_no, o_no, q_no)}"
        )

    # Direct [3A]-(iii) short-runway terminal retraction fallback fixture (real production loop!)
    u_a, u_b = edge_lib[0], edge_lib[1]
    fb_stream = [
        (1, EpisodeTask(16, u_b.mask | (1 << 4) | (1 << 5), 0, 0.0, context=i % 2))
        for i in range(19)
    ]
    fb_lc = _run_two_shift_lifecycle_seed(
        lib16=edge_lib,
        stream=fb_stream,
        init_rt_pair=(u_a, u_a),
        init_uncond_fn=u_b,
        init_q=0,
        r1_start=0,
        r2_start=19,
        tail_win=9,
        arity_r=3,
        wrng=derive_rng(0, "1c_edge_fb_w", 0),
        orng=derive_rng(0, "1c_edge_fb_o", 0),
        ledger=OuterAlphaLedger(OUTER_ALPHA_TOTAL),
    )
    if (
        fb_lc.term_fallback_cnt != 1
        or fb_lc.final_rt_pair is not None
        or fb_lc.eps_deployed != 19
        or fb_lc.eps_refit != 0
        or fb_lc.deployed_positions != list(range(19))
        or len(fb_lc.fallback_positions) == 0
        or fb_lc.fallback_positions != list(range(19 - len(fb_lc.fallback_positions), 19))
        or fb_lc.r1_tail_ok != len(fb_lc.fallback_positions)
        or fb_lc.total_q != 19 * (DEFAULT_ND + DEFAULT_NC)
    ):
        raise RuntimeError(f"Forced short-runway terminal fallback fixture failed: {fb_lc}")

    clear_material_cache()
    print(
        f"  Forced Protocol Edge Fixtures (Fixed-Seed Unit Tests): "
        f"W1CapMissExcluded=(missed={cap_res.cond_cap_missed}, admitted={len(cap_res.claims)}, sim_disc_q={cap_res.sim_cond_discarded_q}) | "
        f"OddRouterDrain=(adv={edge_fit.cert_eps_advanced}, eval={edge_fit.cert_eps_evaluated}, drained={edge_fit.trailing_drained}, pos={[r[0] for r in edge_fit.propensity_log]}) | "
        f"2BCollisionScore=OK(4/4) | "
        f"ShortRunwayFallback=(cnt={fb_lc.term_fallback_cnt}, dep={fb_lc.eps_deployed}/19, fb_eps={len(fb_lc.fallback_positions)}, fb_ok={fb_lc.r1_tail_ok}, q={fb_lc.total_q})"
    )


# =============================================================================
# MODULE 2: EXECUTED W1 ACQUISITION, EQUAL-PAST SELECTION, 2x2 & UNIFORM-FUTURE
# =============================================================================

@dataclass
class ArmMetrics:
    name: str
    persist_mem: int
    peak_work_mem: int
    deploy_width: int
    motif_ret: List[float]
    struct_expr: List[float]
    prop_hit: List[float]
    cert_rate: List[float]
    true_cert: List[float]
    total_q: List[float]
    test_cand_per_ep: List[float]
    total_cand: List[float]
    sel_cert: List[float]


def _new_arm_metrics(name: str, pm: int, pw: int, dw: int) -> ArmMetrics:
    return ArmMetrics(name, pm, pw, dw, [], [], [], [], [], [], [], [], [])


def _print_arm_table(title: str, arms: Sequence[ArmMetrics], show_motif_ret: bool = False) -> None:
    print(f"\n{title}")
    if show_motif_ret:
        hdr = (
            f"  {'Arm':28s} | {'PM':>2s} {'PW':>2s} {'DW':>2s} | {'MotRet%':>7s} "
            f"{'Struct%':>7s} {'Prop%':>6s} {'G_R%':>6s} {'True%':>6s} | "
            f"{'TotalQ':>7s} {'TestC/e':>7s} {'TotCand':>8s} | {'SelCert':>7s}"
        )
    else:
        hdr = (
            f"  {'Arm':28s} | {'PM':>2s} {'PW':>2s} {'DW':>2s} | "
            f"{'Struct%':>7s} {'Prop%':>6s} {'G_R%':>6s} {'True%':>6s} | "
            f"{'TotalQ':>7s} {'TestC/e':>7s} {'TotCand':>8s} | {'SelCert':>7s}"
        )
    print(hdr)
    print("  " + "-" * (len(hdr) - 2))
    for a in arms:
        mr = (sum(a.motif_ret) / len(a.motif_ret) * 100.0) if a.motif_ret else 0.0
        se = sum(a.struct_expr) / len(a.struct_expr) * 100.0
        ph = sum(a.prop_hit) / len(a.prop_hit) * 100.0
        gr = sum(a.cert_rate) / len(a.cert_rate) * 100.0
        tc = sum(a.true_cert) / len(a.true_cert) * 100.0
        tq = sum(a.total_q) / len(a.total_q)
        tce = sum(a.test_cand_per_ep) / len(a.test_cand_per_ep)
        totc = sum(a.total_cand) / len(a.total_cand)
        sc = sum(a.sel_cert) / len(a.sel_cert) * 100.0
        if show_motif_ret:
            print(
                f"  {a.name:28s} | {a.persist_mem:2d} {a.peak_work_mem:2d} {a.deploy_width:2d} | {mr:6.2f}% "
                f"{se:6.2f}% {ph:5.2f}% {gr:5.2f}% {tc:5.2f}% | "
                f"{tq:7.1f} {tce:7.1f} {totc/1000.0:7.1f}k | {sc:6.1f}%"
            )
        else:
            print(
                f"  {a.name:28s} | {a.persist_mem:2d} {a.peak_work_mem:2d} {a.deploy_width:2d} | "
                f"{se:6.2f}% {ph:5.2f}% {gr:5.2f}% {tc:5.2f}% | "
                f"{tq:7.1f} {tce:7.1f} {totc/1000.0:7.1f}k | {sc:6.1f}%"
            )


def _sample_recurring_task(n_dim: int, motif_mask: int, rng: random.Random) -> EpisodeTask:
    motif_vars = set(vars_from_mask(motif_mask))
    rem = [v for v in range(n_dim) if v not in motif_vars]
    a, b = rng.sample(rem, 2)
    target = motif_mask | (1 << a) | (1 << b)
    pol = 0 if rng.random() < 0.5 else 1
    return EpisodeTask(n_dim=n_dim, target_mask=target, polarity=pol, eta=DEFAULT_ETA)


def _sample_uniform_s4_task(n_dim: int, rng: random.Random) -> EpisodeTask:
    vs = rng.sample(range(n_dim), 4)
    pol = 0 if rng.random() < 0.5 else 1
    return EpisodeTask(n_dim=n_dim, target_mask=mask_from_vars(vs), polarity=pol, eta=DEFAULT_ETA)


def _run_screen_then_ediff_selection(
    utilities: Sequence[MaterialUtility],
    prob_tasks: Sequence[EpisodeTask],
    arity_r: int,
    world_rng: random.Random,
    obs_rng: random.Random,
    ledger: OuterAlphaLedger,
    max_prob_eps: int = 40,
) -> Tuple[Optional[MaterialUtility], bool, int, int]:
    """Select K=1 material via 2-stage Screening (2 eps/arm) + Fresh Fair-Coin Paired E_diff."""
    n_arms = len(utilities)
    if n_arms == 0:
        return (None, False, 0, 0)
    if n_arms == 1:
        return (utilities[0], False, 0, 0)
    idx = 0
    total_q = 0
    total_cand = 0

    order = list(range(n_arms))
    obs_rng.shuffle(order)
    scr_wins = [0] * n_arms
    for _ in range(2):
        for arm_i in order:
            if idx >= min(max_prob_eps, len(prob_tasks)):
                break
            out = eval_inner_episode(prob_tasks[idx], arity_r, [utilities[arm_i].fn], world_rng, obs_rng)
            idx += 1
            total_q += out.queries_used
            total_cand += out.cand_evals
            utilities[arm_i].record(out.certified)
            if out.certified:
                scr_wins[arm_i] += 1

    ranked = list(range(n_arms))
    obs_rng.shuffle(ranked)
    ranked.sort(key=lambda i: scr_wins[i], reverse=True)
    ua, ub = utilities[ranked[0]], utilities[ranked[1]]

    sl_a = ledger.allocate("final_A_gt_B")
    sl_b = ledger.allocate("final_B_gt_A")
    ep_a = PairedDiffEProcess(OUTER_DIFF_LAM)
    ep_b = PairedDiffEProcess(OUTER_DIFF_LAM)
    wins_a = 0
    wins_b = 0
    max_pairs = min((max_prob_eps - idx) // 2, (len(prob_tasks) - idx) // 2)
    for _ in range(max_pairs):
        t0, t1 = prob_tasks[idx], prob_tasks[idx + 1]
        idx += 2
        if obs_rng.random() < 0.5:
            out_a = eval_inner_episode(t0, arity_r, [ua.fn], world_rng, obs_rng)
            out_b = eval_inner_episode(t1, arity_r, [ub.fn], world_rng, obs_rng)
        else:
            out_b = eval_inner_episode(t0, arity_r, [ub.fn], world_rng, obs_rng)
            out_a = eval_inner_episode(t1, arity_r, [ua.fn], world_rng, obs_rng)
        total_q += out_a.queries_used + out_b.queries_used
        total_cand += out_a.cand_evals + out_b.cand_evals
        ua.record(out_a.certified)
        ub.record(out_b.certified)
        ga = 1 if out_a.certified else 0
        gb = 1 if out_b.certified else 0
        wins_a += ga
        wins_b += gb
        d = ga - gb
        ep_a.update(d)
        ep_b.update(-d)
        if ep_a.crossed(sl_a.alpha_j):
            ledger.mark_crossed(sl_a)
            return (ua, True, total_q, total_cand)
        if ep_b.crossed(sl_b.alpha_j):
            ledger.mark_crossed(sl_b)
            return (ub, True, total_q, total_cand)

    if wins_a > wins_b:
        return (ua, False, total_q, total_cand)
    if wins_b > wins_a:
        return (ub, False, total_q, total_cand)
    return (ua if obs_rng.random() < 0.5 else ub, False, total_q, total_cand)


def _evaluate_arm_on_test(
    metrics: ArmMetrics,
    test_tasks: Sequence[EpisodeTask],
    arity_r: int,
    materials: Sequence[ParityFunction],
    world_rng: random.Random,
    obs_rng: random.Random,
    pre_q: int,
    pre_cand: int,
    sel_cert: bool,
    designated_motif_mask: Optional[int] = None,
) -> None:
    se_c = ph_c = gr_c = tc_c = c_test = 0
    q_sum = pre_q
    for task in test_tasks:
        out = eval_inner_episode(task, arity_r, materials, world_rng, obs_rng)
        se_c += 1 if out.struct_expr else 0
        ph_c += 1 if out.prop_hit else 0
        gr_c += 1 if out.certified else 0
        tc_c += 1 if out.true_certified else 0
        q_sum += out.queries_used
        c_test += out.cand_evals
    n_t = len(test_tasks)
    if designated_motif_mask is not None:
        retained = any(m.mask == designated_motif_mask for m in materials)
        metrics.motif_ret.append(1.0 if retained else 0.0)
    else:
        metrics.motif_ret.append(0.0)
    metrics.struct_expr.append(se_c / n_t)
    metrics.prop_hit.append(ph_c / n_t)
    metrics.cert_rate.append(gr_c / n_t)
    metrics.true_cert.append(tc_c / n_t)
    metrics.total_q.append(float(q_sum))
    metrics.test_cand_per_ep.append(c_test / n_t)
    metrics.total_cand.append(float(pre_cand + c_test))
    metrics.sel_cert.append(1.0 if sel_cert else 0.0)


def _run_ucb_probation(
    pool_fns: Sequence[ParityFunction],
    prob_tasks: Sequence[EpisodeTask],
    arity_r: int,
    n_eps: int,
    w1_q: int,
    wrng: random.Random,
    orng: random.Random,
) -> Tuple[Optional[ParityFunction], int, int]:
    if not pool_fns:
        return (None, w1_q, 0)
    if len(pool_fns) == 1:
        return (pool_fns[0], w1_q, 0)
    u_trials = [0] * len(pool_fns)
    u_wins = [0] * len(pool_fns)
    u_q = w1_q
    u_cand = 0
    for ep_i in range(n_eps):
        if ep_i < len(pool_fns):
            arm_i = ep_i
        else:
            best_ucb = -1.0
            cands_i: List[int] = []
            for i in range(len(pool_fns)):
                val = (u_wins[i] / u_trials[i]) + math.sqrt(2.0 * math.log(ep_i + 1) / u_trials[i])
                if val > best_ucb + 1e-12:
                    best_ucb = val
                    cands_i = [i]
                elif abs(val - best_ucb) <= 1e-12:
                    cands_i.append(i)
            arm_i = orng.choice(cands_i)
        out = eval_inner_episode(prob_tasks[ep_i], arity_r, [pool_fns[arm_i]], wrng, orng)
        u_trials[arm_i] += 1
        if out.certified:
            u_wins[arm_i] += 1
        u_q += out.queries_used
        u_cand += out.cand_evals
    best_rate = max(u_wins[i] / u_trials[i] for i in range(len(pool_fns)))
    pick_u = pool_fns[orng.choice([i for i in range(len(pool_fns)) if abs(u_wins[i] / u_trials[i] - best_rate) <= 1e-12])]
    return (pick_u, u_q, u_cand)


def _is_qualifying_obs_failed_catalyst(
    cl: PredictiveClaim,
    failed_idx: Iterable[int],
    u_star_mask: int,
) -> bool:
    """Single common predicate for an observably-failed catalyst claim across both cells."""
    return (
        cl.target_idx in failed_idx
        and cl.fn.mask == u_star_mask
        and cl.status == "FAILED_OBSERVED"
    )


def _score_2b_role_and_obs_failed(
    claims: Sequence[PredictiveClaim],
    failed_idx: set[int],
    u_star_mask: int,
    chosen_cl: Optional[PredictiveClaim],
) -> Tuple[Optional[str], bool, bool]:
    """Score one [2B] trial with a single common-population ObsFailed_Cat estimand.

    Returns (role_label, has_qualifying_opportunity, selected_qualifying_claim):
      - `has_qualifying_opportunity` is True iff at least one claim in `claims`
        satisfies `_is_qualifying_obs_failed_catalyst`.
      - `selected_qualifying_claim` is True iff `chosen_cl` is an element of `claims`
        (by object identity) satisfying the EXACT same predicate.
    Hence `selected_qualifying_claim => has_qualifying_opportunity` holds identically
    even under arbitrary mask collisions or wrong-mask certifications.
    """
    qualifying = [c for c in claims if _is_qualifying_obs_failed_catalyst(c, failed_idx, u_star_mask)]
    has_opp = len(qualifying) > 0
    if chosen_cl is None:
        return (None, has_opp, False)
    is_failed_target = (chosen_cl.target_idx in failed_idx)
    is_cat_motif = (chosen_cl.fn.mask == u_star_mask)
    if is_failed_target and is_cat_motif:
        role = "Failed_Cat"
    elif is_failed_target and not is_cat_motif:
        role = "Failed_NonCat"
    elif not is_failed_target and is_cat_motif:
        role = "Intact_Cat"
    else:
        role = "Intact_NonCat"
    sel_qual = any(c is chosen_cl for c in qualifying)
    return (role, has_opp, sel_qual)


def run_module_2(seed_offset: int) -> None:
    print("\n" + "=" * 80)
    print(f"MODULE 2: EXECUTED W1 ACQUISITION, EQUAL-PAST SELECTION, 2x2 & UNIFORM-FUTURE (n=16, s=4, r=3, {N_SEEDS_MAIN} seeds)")
    print("=" * 80)

    n_dim = 16
    arity_r = 3
    n_prob_cap = 40
    n_prob_ucb = 24
    n_test = 40
    turan35 = [ParityFunction.create((1 << a) | (1 << b), n_dim) for a, b in build_turan_pairs(n_dim, 4)]
    fixed_k1_fn = turan35[0]

    # --- [2A] EqualPast-Recurring (Executed W1 Acquisition + Conditioned Exact-Match Transcript) ---
    arm_names_2a = [
        ("Raw-r3 (K=0)", 0, 0, 0),
        ("Raw-r4 (Deep, K=0)", 0, 0, 0),
        ("Fixed-Turan-K1", 1, 1, 1),
        ("Fixed-Turan-Full35", 35, 35, 35),
        ("Random-From-L (K=1)", 1, 4, 1),
        ("AccRecency-Evict (K=1)", 1, 4, 1),
        ("Hoard-All (M=4)", 4, 4, 4),
        ("Hoard-But-Mask (M=4,D=1)", 4, 4, 1),
        ("Replay-Paired (K=1)", 1, 4, 1),
        ("UCB-Unlock (K=1)", 1, 4, 1),
        ("GenSupport-Contrast (K=1)", 1, 4, 1),
    ]
    arms_2a: Dict[str, ArmMetrics] = {nm: _new_arm_metrics(nm, pm, pw, dw) for nm, pm, pw, dw in arm_names_2a}
    w1_rec_2a = 0
    w1_fail_2a = 0
    w1_att_2a = 0
    w1_cond_draws_2a = 0
    w1_cond_matched_2a = 0
    w1_cond_missed_2a = 0
    w1_obs_q_2a = 0
    w1_sim_disc_q_2a = 0

    for s in range(N_SEEDS_MAIN):
        trng = derive_rng(seed_offset, "2a_tasks", s)
        perm = list(range(n_dim))
        trng.shuffle(perm)
        true_pair_masks = [(1 << perm[2 * i]) | (1 << perm[2 * i + 1]) for i in range(4)]
        trng.shuffle(true_pair_masks)

        # Actually execute W1 acquisition & certification on Z_0..Z_3 (conditioned on 36/40 equal-past transcript)
        w1_res = acquire_w1_pair_pool(
            n_dim,
            true_pair_masks,
            derive_rng(seed_offset, "2a_w1_w", s),
            derive_rng(seed_offset, "2a_w1_o", s),
            exact_match_hits=36,
            transcript_n=40,
        )
        w1_rec_2a += w1_res.exact_recovered
        w1_fail_2a += w1_res.acq_failed
        w1_att_2a += w1_res.attempts_used
        w1_cond_draws_2a += w1_res.cond_draws_total
        w1_cond_matched_2a += w1_res.cond_exact_matched
        w1_cond_missed_2a += w1_res.cond_cap_missed
        w1_obs_q_2a += w1_res.total_q
        w1_sim_disc_q_2a += w1_res.sim_cond_discarded_q
        claims = w1_res.claims
        pool_fns = [c.fn for c in claims]
        w1_q = w1_res.total_q
        w1_cand = w1_res.total_cand

        u_star_mask = trng.choice(true_pair_masks)
        prob_tasks = [_sample_recurring_task(n_dim, u_star_mask, trng) for _ in range(n_prob_cap)]
        test_tasks = [_sample_recurring_task(n_dim, u_star_mask, trng) for _ in range(n_test)]

        _evaluate_arm_on_test(
            arms_2a["Raw-r3 (K=0)"], test_tasks, 3, [],
            derive_rng(seed_offset, "2a_w_raw3", s), derive_rng(seed_offset, "2a_o_raw3", s),
            pre_q=0, pre_cand=0, sel_cert=False, designated_motif_mask=u_star_mask,
        )
        _evaluate_arm_on_test(
            arms_2a["Raw-r4 (Deep, K=0)"], test_tasks, 4, [],
            derive_rng(seed_offset, "2a_w_raw4", s), derive_rng(seed_offset, "2a_o_raw4", s),
            pre_q=0, pre_cand=0, sel_cert=False, designated_motif_mask=u_star_mask,
        )
        _evaluate_arm_on_test(
            arms_2a["Fixed-Turan-K1"], test_tasks, 3, [fixed_k1_fn],
            derive_rng(seed_offset, "2a_w_fk1", s), derive_rng(seed_offset, "2a_o_fk1", s),
            pre_q=0, pre_cand=0, sel_cert=False, designated_motif_mask=u_star_mask,
        )
        _evaluate_arm_on_test(
            arms_2a["Fixed-Turan-Full35"], test_tasks, 3, turan35,
            derive_rng(seed_offset, "2a_w_f35", s), derive_rng(seed_offset, "2a_o_f35", s),
            pre_q=0, pre_cand=0, sel_cert=False, designated_motif_mask=u_star_mask,
        )
        orng_r = derive_rng(seed_offset, "2a_o_randl", s)
        mats_r = [orng_r.choice(pool_fns)] if pool_fns else []
        _evaluate_arm_on_test(
            arms_2a["Random-From-L (K=1)"], test_tasks, 3, mats_r,
            derive_rng(seed_offset, "2a_w_randl", s), orng_r,
            pre_q=w1_q, pre_cand=w1_cand, sel_cert=False, designated_motif_mask=u_star_mask,
        )
        orng_ar = derive_rng(seed_offset, "2a_o_accrec", s)
        if claims:
            best_key = max((c.w1_acc, c.w1_recency, c.w1_freq) for c in claims)
            tied_ar = [c.fn for c in claims if (c.w1_acc, c.w1_recency, c.w1_freq) == best_key]
            mats_ar = [orng_ar.choice(tied_ar)]
        else:
            mats_ar = []
        _evaluate_arm_on_test(
            arms_2a["AccRecency-Evict (K=1)"], test_tasks, 3, mats_ar,
            derive_rng(seed_offset, "2a_w_accrec", s), orng_ar,
            pre_q=w1_q, pre_cand=w1_cand, sel_cert=False, designated_motif_mask=u_star_mask,
        )
        _evaluate_arm_on_test(
            arms_2a["Hoard-All (M=4)"], test_tasks, 3, pool_fns,
            derive_rng(seed_offset, "2a_w_hoard", s), derive_rng(seed_offset, "2a_o_hoard", s),
            pre_q=w1_q, pre_cand=w1_cand, sel_cert=False, designated_motif_mask=u_star_mask,
        )
        wrng_rp = derive_rng(seed_offset, "2a_w_replay", s)
        orng_rp = derive_rng(seed_offset, "2a_o_replay", s)
        rp_wins = [0] * len(pool_fns)
        rp_q = w1_q
        rp_cand = w1_cand
        if pool_fns:
            for ep_i in range(8):
                disc = draw_parity_batch(prob_tasks[ep_i], DEFAULT_ND, wrng_rp)
                cert = draw_parity_batch(prob_tasks[ep_i], DEFAULT_NC, wrng_rp)
                rp_q += DEFAULT_ND + DEFAULT_NC
                for m_i, fn in enumerate(pool_fns):
                    out = run_inner_search_on_batches(
                        prob_tasks[ep_i], arity_r, [fn], disc, cert, orng_rp, charge_queries=False
                    )
                    rp_cand += out.cand_evals
                    if out.certified:
                        rp_wins[m_i] += 1
            max_rw = max(rp_wins)
            mats_rp = [pool_fns[orng_rp.choice([i for i, w in enumerate(rp_wins) if w == max_rw])]]
        else:
            mats_rp = []
        _evaluate_arm_on_test(
            arms_2a["Replay-Paired (K=1)"], test_tasks, 3, mats_rp,
            wrng_rp, orng_rp, pre_q=rp_q, pre_cand=rp_cand, sel_cert=False, designated_motif_mask=u_star_mask,
        )
        wrng_u = derive_rng(seed_offset, "2a_w_ucb", s)
        orng_u = derive_rng(seed_offset, "2a_o_ucb", s)
        pick_u, u_q, u_cand = _run_ucb_probation(pool_fns, prob_tasks, arity_r, n_prob_ucb, w1_q, wrng_u, orng_u)
        _evaluate_arm_on_test(
            arms_2a["UCB-Unlock (K=1)"], test_tasks, 3, [pick_u] if pick_u is not None else [],
            wrng_u, orng_u, pre_q=u_q, pre_cand=w1_cand + u_cand, sel_cert=False, designated_motif_mask=u_star_mask,
        )
        wrng_g = derive_rng(seed_offset, "2a_w_gen", s)
        orng_g = derive_rng(seed_offset, "2a_o_gen", s)
        ledger_g = OuterAlphaLedger(OUTER_ALPHA_TOTAL)
        utils_g = [MaterialUtility(fn=fn, origin="w1_acquired") for fn in pool_fns]
        win_ug, cert_g, g_prob_q, g_prob_cand = _run_screen_then_ediff_selection(
            utils_g, prob_tasks, arity_r, wrng_g, orng_g, ledger_g, max_prob_eps=n_prob_cap
        )
        _evaluate_arm_on_test(
            arms_2a["GenSupport-Contrast (K=1)"], test_tasks, 3, [win_ug.fn] if win_ug is not None else [],
            wrng_g, orng_g, pre_q=w1_q + g_prob_q, pre_cand=w1_cand + g_prob_cand, sel_cert=cert_g,
            designated_motif_mask=u_star_mask,
        )
        wrng_hm = derive_rng(seed_offset, "2a_w_hbm", s)
        orng_hm = derive_rng(seed_offset, "2a_o_hbm", s)
        ledger_hm = OuterAlphaLedger(OUTER_ALPHA_TOTAL)
        utils_hm = [MaterialUtility(fn=fn, origin="w1_acquired") for fn in pool_fns]
        win_uhm, cert_hm, hm_prob_q, hm_prob_cand = _run_screen_then_ediff_selection(
            utils_hm, prob_tasks, arity_r, wrng_hm, orng_hm, ledger_hm, max_prob_eps=n_prob_cap
        )
        _evaluate_arm_on_test(
            arms_2a["Hoard-But-Mask (M=4,D=1)"], test_tasks, 3, [win_uhm.fn] if win_uhm is not None else [],
            wrng_hm, orng_hm, pre_q=w1_q + hm_prob_q, pre_cand=w1_cand + hm_prob_cand, sel_cert=cert_hm,
            designated_motif_mask=u_star_mask,
        )

    tot_w1_fns = 4 * N_SEEDS_MAIN
    cert_w1_fns = tot_w1_fns - w1_fail_2a
    print(
        f"\n  [2A] Executed W1 Acquisition Provenance: certified={cert_w1_fns}/{tot_w1_fns} "
        f"(acq_failed={w1_fail_2a}), exact_recovered={w1_rec_2a}/{tot_w1_fns} "
        f"({w1_rec_2a/tot_w1_fns*100:.2f}%), attempts={w1_att_2a}/{tot_w1_fns}"
    )
    print(
        f"       Exact-36/40 Conditioning: matched={w1_cond_matched_2a}/{cert_w1_fns} "
        f"(cap_missed={w1_cond_missed_2a}), yield={w1_cond_matched_2a}/{w1_cond_draws_2a} "
        f"({w1_cond_matched_2a/max(1,w1_cond_draws_2a)*100:.2f}%)"
    )
    print(
        f"       W1 Query Ledger: observer_visible_W1_Q/seed={w1_obs_q_2a/N_SEEDS_MAIN:.1f} (charged in TotalQ) | "
        f"simulator_discarded_cond_Q/seed={w1_sim_disc_q_2a/N_SEEDS_MAIN:.1f} "
        f"(total={w1_sim_disc_q_2a}, excluded from observer TotalQ by equal-past conditioning)"
    )
    _print_arm_table(
        "[2A] EqualPast-Recurring (Executed W1 pool L=4 -> K=1, 40 unseen test eps):",
        [arms_2a[nm] for nm, _, _, _ in arm_names_2a],
        show_motif_ret=True,
    )
    d_gen_ar = paired_diff_summary(arms_2a["GenSupport-Contrast (K=1)"].true_cert, arms_2a["AccRecency-Evict (K=1)"].true_cert)
    d_gen_raw4 = paired_diff_summary(arms_2a["GenSupport-Contrast (K=1)"].true_cert, arms_2a["Raw-r4 (Deep, K=0)"].true_cert)
    d_gen_hoard = paired_diff_summary(arms_2a["GenSupport-Contrast (K=1)"].true_cert, arms_2a["Hoard-All (M=4)"].true_cert)
    print(f"  Paired Seed Diffs (TrueCert%): GenSupport - AccRecency = {d_gen_ar[0]*100:+.2f}% [{d_gen_ar[1]*100:+.2f}%, {d_gen_ar[2]*100:+.2f}%]")
    print(f"                                 GenSupport - Raw-r4     = {d_gen_raw4[0]*100:+.2f}% [{d_gen_raw4[1]*100:+.2f}%, {d_gen_raw4[2]*100:+.2f}%]")
    print(f"                                 GenSupport - Hoard-All  = {d_gen_hoard[0]*100:+.2f}% [{d_gen_hoard[1]*100:+.2f}%, {d_gen_hoard[2]*100:+.2f}%]")

    # --- [2B] Failed-Claim, Useful-Function (Executed W1 + Real Live Z Sampling + 4-Role & Observed-Status Breakdown) ---
    print("\n--- [2B] Failed-Claim, Useful-Function (Executed W1 + Real Live Z Audit, 2x2 Factorial) ---")
    cells = ("Cell1_FailedClaim_Catalyst", "Cell2_IntactClaim_Catalyst")
    b_arm_names = ("Keep-Highest-Acc (K=1)", "Keep-Lowest-Acc (K=1)", "Random-From-L (K=1)", "GenSupport-Contrast (K=1)")
    b_res: Dict[str, Dict[str, ArmMetrics]] = {
        c: {nm: _new_arm_metrics(nm, 1, 4, 1) for nm in b_arm_names} for c in cells
    }
    # 4 simulator-role retention counts across Cell1 + Cell2 (60 seed-cell instances total per arm)
    role_counts: Dict[str, Dict[str, int]] = {
        nm: {"Failed_Cat": 0, "Failed_NonCat": 0, "Intact_Cat": 0, "Intact_NonCat": 0, "ObsFailed_Cat": 0}
        for nm in b_arm_names
    }
    obs_fail_tp = 0
    obs_fail_fp = 0
    tested_failed_claims = 0
    tested_intact_claims = 0
    obs_failed_cat_opps = 0
    w1_rec_2b = 0
    w1_fail_2b = 0

    for s in range(N_SEEDS_MAIN):
        trng = derive_rng(seed_offset, "2b_setup", s)
        perm = list(range(n_dim))
        trng.shuffle(perm)
        true_pair_masks = [(1 << perm[2 * i]) | (1 << perm[2 * i + 1]) for i in range(4)]
        trng.shuffle(true_pair_masks)

        # Executed W1 acquisition (unconditioned; certified-only admission)
        w1_res = acquire_w1_pair_pool(
            n_dim,
            true_pair_masks,
            derive_rng(seed_offset, "2b_w1_w", s),
            derive_rng(seed_offset, "2b_w1_o", s),
            exact_match_hits=None,
            transcript_n=40,
        )
        w1_rec_2b += w1_res.exact_recovered
        w1_fail_2b += w1_res.acq_failed
        claims_2b = w1_res.claims
        w1_q = w1_res.total_q
        w1_cand = w1_res.total_cand

        # Hidden simulator drift: 2 of 4 side-targets Z_i switch to pure noise (eta=0.50)
        failed_idx = set(trng.sample(range(4), 2))
        intact_idx = [i for i in range(4) if i not in failed_idx]
        failed_list = sorted(failed_idx)

        # Real live Z-claim audit on 40-sample F_2^16 batches + observable E_fail detection (no simulator leak!)
        z_rng = derive_rng(seed_offset, "2b_z_live", s)
        z_audit_q = 0
        for cl in claims_2b:
            ti = cl.target_idx
            live_eta = 0.50 if ti in failed_idx else DEFAULT_ETA
            z_task = EpisodeTask(n_dim=n_dim, target_mask=true_pair_masks[ti], polarity=0, eta=live_eta)
            z_batch = draw_parity_batch(z_task, 40, z_rng)
            z_audit_q += 40
            pred_b = eval_mask_on_batch(cl.fn.mask, z_batch)
            if cl.polarity == 1:
                pred_b ^= (1 << 40) - 1
            agree_bits = (~(pred_b ^ z_batch.y_bits)) & ((1 << 40) - 1)
            cl.live_hits = agree_bits.bit_count()
            cl.live_n = 40
            # Observable E_fail check on live Z claim (null: accuracy >= 0.75, lam=1.60, alpha=0.01)
            ep_z = OneSidedBinaryEProcess(p0=0.75, lam=1.60, direction="below")
            failed_obs = False
            for bit_i in range(40):
                ep_z.update((agree_bits >> bit_i) & 1)
                if ep_z.crossed(0.01):
                    failed_obs = True
                    break
            # Preserve existing certification status: failure to reject NEVER certifies an uncertified claim
            if failed_obs and cl.status == "CERTIFIED":
                cl.status = "FAILED_OBSERVED"
            if ti in failed_idx:
                tested_failed_claims += 1
                if failed_obs:
                    obs_fail_tp += 1
            else:
                tested_intact_claims += 1
                if failed_obs:
                    obs_fail_fp += 1

        for cell_name, cat_candidates in (
            ("Cell1_FailedClaim_Catalyst", failed_list),
            ("Cell2_IntactClaim_Catalyst", intact_idx),
        ):
            crng = derive_rng(seed_offset, f"2b_{cell_name}", s)
            cat_idx = crng.choice(cat_candidates)
            u_star_mask = true_pair_masks[cat_idx]
            # Single common-population denominator across ALL 60 seed-cell trials
            if any(_is_qualifying_obs_failed_catalyst(c, failed_idx, u_star_mask) for c in claims_2b):
                obs_failed_cat_opps += 1
            prob_tasks = [_sample_recurring_task(n_dim, u_star_mask, crng) for _ in range(n_prob_cap)]
            test_tasks = [_sample_recurring_task(n_dim, u_star_mask, crng) for _ in range(n_test)]

            def _record_role(arm_nm: str, chosen_cl: Optional[PredictiveClaim]) -> None:
                role, _, sel_qual = _score_2b_role_and_obs_failed(claims_2b, failed_idx, u_star_mask, chosen_cl)
                if role is not None:
                    role_counts[arm_nm][role] += 1
                if sel_qual:
                    role_counts[arm_nm]["ObsFailed_Cat"] += 1

            o_hi = derive_rng(seed_offset, f"2b_{cell_name}_ohi", s)
            if claims_2b:
                max_acc = max(c.live_acc for c in claims_2b)
                pick_hi_cl: Optional[PredictiveClaim] = o_hi.choice(
                    [c for c in claims_2b if abs(c.live_acc - max_acc) <= 1e-12]
                )
            else:
                pick_hi_cl = None
            _record_role("Keep-Highest-Acc (K=1)", pick_hi_cl)
            _evaluate_arm_on_test(
                b_res[cell_name]["Keep-Highest-Acc (K=1)"], test_tasks, arity_r,
                [pick_hi_cl.fn] if pick_hi_cl is not None else [],
                derive_rng(seed_offset, f"2b_{cell_name}_whi", s), o_hi,
                pre_q=w1_q + z_audit_q, pre_cand=w1_cand, sel_cert=False, designated_motif_mask=u_star_mask,
            )

            o_lo = derive_rng(seed_offset, f"2b_{cell_name}_olo", s)
            if claims_2b:
                min_acc = min(c.live_acc for c in claims_2b)
                pick_lo_cl: Optional[PredictiveClaim] = o_lo.choice(
                    [c for c in claims_2b if abs(c.live_acc - min_acc) <= 1e-12]
                )
            else:
                pick_lo_cl = None
            _record_role("Keep-Lowest-Acc (K=1)", pick_lo_cl)
            _evaluate_arm_on_test(
                b_res[cell_name]["Keep-Lowest-Acc (K=1)"], test_tasks, arity_r,
                [pick_lo_cl.fn] if pick_lo_cl is not None else [],
                derive_rng(seed_offset, f"2b_{cell_name}_wlo", s), o_lo,
                pre_q=w1_q + z_audit_q, pre_cand=w1_cand, sel_cert=False, designated_motif_mask=u_star_mask,
            )

            o_rn = derive_rng(seed_offset, f"2b_{cell_name}_orn", s)
            pick_rn_cl: Optional[PredictiveClaim] = o_rn.choice(claims_2b) if claims_2b else None
            _record_role("Random-From-L (K=1)", pick_rn_cl)
            _evaluate_arm_on_test(
                b_res[cell_name]["Random-From-L (K=1)"], test_tasks, arity_r,
                [pick_rn_cl.fn] if pick_rn_cl is not None else [],
                derive_rng(seed_offset, f"2b_{cell_name}_wrn", s), o_rn,
                pre_q=w1_q, pre_cand=w1_cand, sel_cert=False, designated_motif_mask=u_star_mask,
            )

            w_gn = derive_rng(seed_offset, f"2b_{cell_name}_wgn", s)
            o_gn = derive_rng(seed_offset, f"2b_{cell_name}_ogn", s)
            led_gn = OuterAlphaLedger(OUTER_ALPHA_TOTAL)
            utils_gn = [MaterialUtility(fn=cl.fn, origin="w1_acquired") for cl in claims_2b]
            win_gn, cert_gn, pq_gn, pc_gn = _run_screen_then_ediff_selection(
                utils_gn, prob_tasks, arity_r, w_gn, o_gn, led_gn, max_prob_eps=n_prob_cap
            )
            win_cl: Optional[PredictiveClaim] = (
                next((claims_2b[k] for k, u in enumerate(utils_gn) if u is win_gn), None)
                if win_gn is not None
                else None
            )
            _record_role("GenSupport-Contrast (K=1)", win_cl)
            _evaluate_arm_on_test(
                b_res[cell_name]["GenSupport-Contrast (K=1)"], test_tasks, arity_r,
                [win_cl.fn] if win_cl is not None else [],
                w_gn, o_gn, pre_q=w1_q + pq_gn, pre_cand=w1_cand + pc_gn, sel_cert=cert_gn,
                designated_motif_mask=u_star_mask,
            )

    print(
        f"  [2B] W1 Exact Recovered={w1_rec_2b}/{4*N_SEEDS_MAIN} (acq_failed={w1_fail_2b}) | "
        f"Observable Z-Claim E_fail: TrueFailDet={obs_fail_tp}/{tested_failed_claims} (intended={2*N_SEEDS_MAIN}), "
        f"IntactFalseDet={obs_fail_fp}/{tested_intact_claims} (intended={2*N_SEEDS_MAIN}) | "
        f"Qualifying ObsFailed-Catalyst Trials={obs_failed_cat_opps}/{2*N_SEEDS_MAIN}"
    )
    for cell_name in cells:
        _print_arm_table(f"[2B] {cell_name}:", [b_res[cell_name][nm] for nm in b_arm_names], show_motif_ret=True)
    print("  [2B] 2x2 Combined Mean TrueCert%, Preserved-Claim Side-Target x Designated-Motif Roles (60 trials) & ObsFailed Catalysts:")
    for nm in b_arm_names:
        c1 = sum(b_res[cells[0]][nm].true_cert) / N_SEEDS_MAIN * 100.0
        c2 = sum(b_res[cells[1]][nm].true_cert) / N_SEEDS_MAIN * 100.0
        rc = role_counts[nm]
        if rc["ObsFailed_Cat"] > obs_failed_cat_opps:
            raise RuntimeError(f"[2B] ObsFailed_Cat numerator {rc['ObsFailed_Cat']} > denom {obs_failed_cat_opps}")
        obs_den_str = f"{rc['ObsFailed_Cat']:2d}/{obs_failed_cat_opps}" if obs_failed_cat_opps > 0 else "n/a"
        print(
            f"    {nm:28s}: Cell1={c1:5.2f}%, Cell2={c2:5.2f}%, Comb={(c1+c2)/2:5.2f}% | "
            f"Roles(FC={rc['Failed_Cat']:2d}, FNC={rc['Failed_NonCat']:2d}, IC={rc['Intact_Cat']:2d}, INC={rc['Intact_NonCat']:2d}) | "
            f"ObsFailed_Cat={obs_den_str}"
        )

    # --- [2C] Uniform-Future Control (Executed W1 Acquisition) ---
    arm_names_2c = [
        ("Raw-r4 (Deep, K=0)", 0, 0, 0),
        ("Fixed-Turan-K1", 1, 1, 1),
        ("Hoard-All (M=4)", 4, 4, 4),
        ("UCB-Unlock (K=1)", 1, 4, 1),
        ("GenSupport-Contrast (K=1)", 1, 4, 1),
    ]
    arms_2c: Dict[str, ArmMetrics] = {nm: _new_arm_metrics(nm, pm, pw, dw) for nm, pm, pw, dw in arm_names_2c}
    w1_rec_2c = 0
    w1_fail_2c = 0
    for s in range(N_SEEDS_MAIN):
        trng = derive_rng(seed_offset, "2c_unif", s)
        perm = list(range(n_dim))
        trng.shuffle(perm)
        true_pair_masks = [(1 << perm[2 * i]) | (1 << perm[2 * i + 1]) for i in range(4)]
        w1_res = acquire_w1_pair_pool(
            n_dim, true_pair_masks,
            derive_rng(seed_offset, "2c_w1_w", s), derive_rng(seed_offset, "2c_w1_o", s),
            exact_match_hits=None, transcript_n=40,
        )
        w1_rec_2c += w1_res.exact_recovered
        w1_fail_2c += w1_res.acq_failed
        pool_fns = [c.fn for c in w1_res.claims]
        w1_q, w1_cand = w1_res.total_q, w1_res.total_cand
        prob_tasks = [_sample_uniform_s4_task(n_dim, trng) for _ in range(n_prob_cap)]
        test_tasks = [_sample_uniform_s4_task(n_dim, trng) for _ in range(n_test)]

        _evaluate_arm_on_test(
            arms_2c["Raw-r4 (Deep, K=0)"], test_tasks, 4, [],
            derive_rng(seed_offset, "2c_w_r4", s), derive_rng(seed_offset, "2c_o_r4", s),
            pre_q=0, pre_cand=0, sel_cert=False,
        )
        _evaluate_arm_on_test(
            arms_2c["Fixed-Turan-K1"], test_tasks, 3, [fixed_k1_fn],
            derive_rng(seed_offset, "2c_w_fk", s), derive_rng(seed_offset, "2c_o_fk", s),
            pre_q=0, pre_cand=0, sel_cert=False,
        )
        _evaluate_arm_on_test(
            arms_2c["Hoard-All (M=4)"], test_tasks, 3, pool_fns,
            derive_rng(seed_offset, "2c_w_hd", s), derive_rng(seed_offset, "2c_o_hd", s),
            pre_q=w1_q, pre_cand=w1_cand, sel_cert=False,
        )
        wu = derive_rng(seed_offset, "2c_w_ucb", s)
        ou = derive_rng(seed_offset, "2c_o_ucb", s)
        pu, uq, uc = _run_ucb_probation(pool_fns, prob_tasks, arity_r, n_prob_ucb, w1_q, wu, ou)
        _evaluate_arm_on_test(
            arms_2c["UCB-Unlock (K=1)"], test_tasks, 3, [pu] if pu is not None else [],
            wu, ou, pre_q=uq, pre_cand=w1_cand + uc, sel_cert=False,
        )
        wg = derive_rng(seed_offset, "2c_w_gen", s)
        og = derive_rng(seed_offset, "2c_o_gen", s)
        led = OuterAlphaLedger(OUTER_ALPHA_TOTAL)
        utils_2c = [MaterialUtility(fn=fn, origin="w1_acquired") for fn in pool_fns]
        win_g, cert_g, pq, pc = _run_screen_then_ediff_selection(
            utils_2c, prob_tasks, arity_r, wg, og, led, max_prob_eps=n_prob_cap
        )
        _evaluate_arm_on_test(
            arms_2c["GenSupport-Contrast (K=1)"], test_tasks, 3, [win_g.fn] if win_g is not None else [],
            wg, og, pre_q=w1_q + pq, pre_cand=w1_cand + pc, sel_cert=cert_g,
        )

    print(f"\n  [2C] W1 Exact Recovered={w1_rec_2c}/{4*N_SEEDS_MAIN} (acq_failed={w1_fail_2c})")
    _print_arm_table(
        "[2C] Uniform-Future Control (Executed W1; theoretical K=1 structural ceiling = 5.00%):",
        [arms_2c[nm] for nm, _, _, _ in arm_names_2c],
    )


# =============================================================================
# MODULE 3: CONTEXTUAL ROUTING (M=16 -> K=1) & TWO-MATERIAL RECOMBINATION
# =============================================================================

@dataclass
class RouterFitResult:
    router_pair: Optional[Tuple[ParityFunction, ParityFunction]]
    uncond_fn: ParityFunction
    certified: bool
    total_q: int
    total_cand: int
    cert_eps_advanced: int
    cert_eps_evaluated: int
    trailing_drained: int
    coin_first_a0: int
    randomized_pairs: int
    # Chronological episode-position audit log: (ep_pos, ctx, assigned_fn_id, propensity, g_val)
    propensity_log: List[Tuple[int, int, str, float, int]]


def _fit_and_certify_router(
    lib16: Sequence[ParityFunction],
    screen_tasks: Sequence[EpisodeTask],
    cert_tasks: Sequence[EpisodeTask],
    arity_r: int,
    world_rng: random.Random,
    obs_rng: random.Random,
    ledger: OuterAlphaLedger,
    n_d: int = DEFAULT_ND,
    n_c: int = DEFAULT_NC,
) -> RouterFitResult:
    """Two-stage contextual router fit & two-contrast relative certification.

    Stage 1 (Screening, charged): Replay all M=16 materials on screen_tasks to
      select candidate a0 for C=0, candidate a1 for C=1, and best unconditional arm.
    Stage 2 (Fresh Balanced Randomized Relative-Contrast Certification, propensity=0.5):
      Spends 2 OuterAlphaLedger slots on directional relative contrasts:
        (i)  E_diff(C=0): a0 > a1 on fresh randomized C=0 pairs
        (ii) E_diff(C=1): a1 > a0 on fresh randomized C=1 pairs
      Logs every realized assignment in exact episode-position order (ep_pos, ctx,
      assigned_fn_id, propensity, g_val). Any unmatched trailing buffered episode
      when Stage 2 stops is explicitly evaluated, charged, and logged so
      cert_eps_advanced == cert_eps_evaluated == len(propensity_log) ALWAYS holds.
      Applies a conservative empirical floor (unlock >= 0.50 in each context, NOT
      a level-controlled absolute claim).
    """
    total_q = 0
    total_cand = 0
    wins_c0 = [0] * len(lib16)
    wins_c1 = [0] * len(lib16)

    for task in screen_tasks:
        disc = draw_parity_batch(task, n_d, world_rng)
        cert = draw_parity_batch(task, n_c, world_rng)
        total_q += n_d + n_c
        for idx, fn in enumerate(lib16):
            out = run_inner_search_on_batches(task, arity_r, [fn], disc, cert, obs_rng, charge_queries=False)
            total_cand += out.cand_evals
            if out.certified:
                if task.context == 0:
                    wins_c0[idx] += 1
                else:
                    wins_c1[idx] += 1

    max0 = max(wins_c0)
    a0_idx = obs_rng.choice([i for i, w in enumerate(wins_c0) if w == max0])
    max1 = max(wins_c1)
    a1_idx = obs_rng.choice([i for i, w in enumerate(wins_c1) if w == max1])
    wins_all = [wins_c0[i] + wins_c1[i] for i in range(len(lib16))]
    max_all = max(wins_all)
    uncond_fn = lib16[obs_rng.choice([i for i, w in enumerate(wins_all) if w == max_all])]

    a0 = lib16[a0_idx]
    a1 = lib16[a1_idx]
    if a0.mask == a1.mask:
        return RouterFitResult(None, uncond_fn, False, total_q, total_cand, 0, 0, 0, 0, 0, [])

    sl_diff_c0 = ledger.allocate("router_diff_C0_a0_gt_a1")
    sl_diff_c1 = ledger.allocate("router_diff_C1_a1_gt_a0")
    ep_diff_c0 = PairedDiffEProcess(OUTER_DIFF_LAM)
    ep_diff_c1 = PairedDiffEProcess(OUTER_DIFF_LAM)

    c_d0 = False
    c_d1 = False
    w_a0_c0 = n_c0 = w_a1_c1 = n_c1 = 0
    buf_c0: List[Tuple[int, EpisodeTask]] = []
    buf_c1: List[Tuple[int, EpisodeTask]] = []
    cert_eps_advanced = 0
    cert_eps_evaluated = 0
    trailing_drained = 0
    coin_first_a0 = 0
    randomized_pairs = 0
    prop_log: List[Tuple[int, int, str, float, int]] = []

    for ep_pos, task in enumerate(cert_tasks):
        cert_eps_advanced += 1
        if task.context == 0:
            if c_d0:
                o_dep = eval_inner_episode(task, arity_r, [a0], world_rng, obs_rng, n_d=n_d, n_c=n_c)
                total_q += o_dep.queries_used
                total_cand += o_dep.cand_evals
                cert_eps_evaluated += 1
                prop_log.append((ep_pos, 0, a0.fn_id, 1.0, 1 if o_dep.certified else 0))
            else:
                buf_c0.append((ep_pos, task))
                if len(buf_c0) == 2:
                    (pos_first, t_first), (pos_second, t_second) = buf_c0[0], buf_c0[1]
                    buf_c0.clear()
                    randomized_pairs += 1
                    if obs_rng.random() < 0.5:
                        coin_first_a0 += 1
                        o0 = eval_inner_episode(t_first, arity_r, [a0], world_rng, obs_rng, n_d=n_d, n_c=n_c)
                        o1 = eval_inner_episode(t_second, arity_r, [a1], world_rng, obs_rng, n_d=n_d, n_c=n_c)
                        g0 = 1 if o0.certified else 0
                        g1 = 1 if o1.certified else 0
                        prop_log.append((pos_first, 0, a0.fn_id, 0.5, g0))
                        prop_log.append((pos_second, 0, a1.fn_id, 0.5, g1))
                    else:
                        o1 = eval_inner_episode(t_first, arity_r, [a1], world_rng, obs_rng, n_d=n_d, n_c=n_c)
                        o0 = eval_inner_episode(t_second, arity_r, [a0], world_rng, obs_rng, n_d=n_d, n_c=n_c)
                        g0 = 1 if o0.certified else 0
                        g1 = 1 if o1.certified else 0
                        prop_log.append((pos_first, 0, a1.fn_id, 0.5, g1))
                        prop_log.append((pos_second, 0, a0.fn_id, 0.5, g0))
                    total_q += o0.queries_used + o1.queries_used
                    total_cand += o0.cand_evals + o1.cand_evals
                    cert_eps_evaluated += 2
                    w_a0_c0 += g0
                    n_c0 += 1
                    ep_diff_c0.update(g0 - g1)
                    if ep_diff_c0.crossed(sl_diff_c0.alpha_j):
                        c_d0 = True
                        ledger.mark_crossed(sl_diff_c0)
        else:
            if c_d1:
                o_dep = eval_inner_episode(task, arity_r, [a1], world_rng, obs_rng, n_d=n_d, n_c=n_c)
                total_q += o_dep.queries_used
                total_cand += o_dep.cand_evals
                cert_eps_evaluated += 1
                prop_log.append((ep_pos, 1, a1.fn_id, 1.0, 1 if o_dep.certified else 0))
            else:
                buf_c1.append((ep_pos, task))
                if len(buf_c1) == 2:
                    (pos_first, t_first), (pos_second, t_second) = buf_c1[0], buf_c1[1]
                    buf_c1.clear()
                    randomized_pairs += 1
                    if obs_rng.random() < 0.5:
                        coin_first_a0 += 1
                        o0 = eval_inner_episode(t_first, arity_r, [a0], world_rng, obs_rng, n_d=n_d, n_c=n_c)
                        o1 = eval_inner_episode(t_second, arity_r, [a1], world_rng, obs_rng, n_d=n_d, n_c=n_c)
                        g0 = 1 if o0.certified else 0
                        g1 = 1 if o1.certified else 0
                        prop_log.append((pos_first, 1, a0.fn_id, 0.5, g0))
                        prop_log.append((pos_second, 1, a1.fn_id, 0.5, g1))
                    else:
                        o1 = eval_inner_episode(t_first, arity_r, [a1], world_rng, obs_rng, n_d=n_d, n_c=n_c)
                        o0 = eval_inner_episode(t_second, arity_r, [a0], world_rng, obs_rng, n_d=n_d, n_c=n_c)
                        g0 = 1 if o0.certified else 0
                        g1 = 1 if o1.certified else 0
                        prop_log.append((pos_first, 1, a1.fn_id, 0.5, g1))
                        prop_log.append((pos_second, 1, a0.fn_id, 0.5, g0))
                    total_q += o0.queries_used + o1.queries_used
                    total_cand += o0.cand_evals + o1.cand_evals
                    cert_eps_evaluated += 2
                    w_a1_c1 += g1
                    n_c1 += 1
                    ep_diff_c1.update(g1 - g0)
                    if ep_diff_c1.crossed(sl_diff_c1.alpha_j):
                        c_d1 = True
                        ledger.mark_crossed(sl_diff_c1)
        if c_d0 and c_d1:
            break

    # Explicitly evaluate, charge, and log any trailing unmatched buffered episode
    for ctx_rem, buf_rem, cert_flag, ctx_fn in (
        (0, buf_c0, c_d0, a0),
        (1, buf_c1, c_d1, a1),
    ):
        for pos_rem, t_rem in buf_rem:
            dep_fn = ctx_fn if cert_flag else uncond_fn
            o_rem = eval_inner_episode(t_rem, arity_r, [dep_fn], world_rng, obs_rng, n_d=n_d, n_c=n_c)
            total_q += o_rem.queries_used
            total_cand += o_rem.cand_evals
            cert_eps_evaluated += 1
            trailing_drained += 1
            prop_log.append((pos_rem, ctx_rem, dep_fn.fn_id, 1.0, 1 if o_rem.certified else 0))
        buf_rem.clear()

    prop_log.sort(key=lambda row: row[0])
    if (
        cert_eps_advanced != cert_eps_evaluated
        or len(prop_log) != cert_eps_advanced
        or [row[0] for row in prop_log] != list(range(cert_eps_advanced))
    ):
        raise RuntimeError(
            f"Router episode/propensity accounting mismatch: adv={cert_eps_advanced}, "
            f"eval={cert_eps_evaluated}, log={len(prop_log)}"
        )

    floor_ok = (n_c0 > 0 and (w_a0_c0 / n_c0) >= 0.50) and (n_c1 > 0 and (w_a1_c1 / n_c1) >= 0.50)
    router_certified = (c_d0 and c_d1 and floor_ok)
    return RouterFitResult(
        router_pair=(a0, a1) if router_certified else None,
        uncond_fn=uncond_fn,
        certified=router_certified,
        total_q=total_q,
        total_cand=total_cand,
        cert_eps_advanced=cert_eps_advanced,
        cert_eps_evaluated=cert_eps_evaluated,
        trailing_drained=trailing_drained,
        coin_first_a0=coin_first_a0,
        randomized_pairs=randomized_pairs,
        propensity_log=prop_log,
    )


def _sample_context_task(n_dim: int, u0: ParityFunction, u1: ParityFunction, ctx: int, rng: random.Random) -> EpisodeTask:
    motif = u0 if ctx == 0 else u1
    base = _sample_recurring_task(n_dim, motif.mask, rng)
    return EpisodeTask(n_dim=base.n_dim, target_mask=base.target_mask, polarity=base.polarity, eta=base.eta, context=ctx)


@dataclass
class TwoShiftLifecycleOutcome:
    det_r1: bool
    c1_closed: bool
    det_r2_after_c1: bool
    c2_recert: bool
    r0_ok: int
    r1_tail_ok: int
    r1_tail_dep_n: int
    r2_tail_ok: int
    r2_tail_dep_n: int
    total_q: int
    eps_deployed: int
    eps_refit: int
    term_fallback_cnt: int
    life_drained_tot: int
    final_rt_pair: Optional[Tuple[ParityFunction, ParityFunction]]
    deployed_positions: List[int]
    fallback_positions: List[int]


def _run_two_shift_lifecycle_seed(
    lib16: Sequence[ParityFunction],
    stream: Sequence[Tuple[int, EpisodeTask]],
    init_rt_pair: Optional[Tuple[ParityFunction, ParityFunction]],
    init_uncond_fn: ParityFunction,
    init_q: int,
    r1_start: int,
    r2_start: int,
    tail_win: int,
    arity_r: int,
    wrng: random.Random,
    orng: random.Random,
    ledger: OuterAlphaLedger,
) -> TwoShiftLifecycleOutcome:
    """Execute the [3A]-(iii) monitoring/retraction/refit/terminal-fallback loop."""
    rt_pair = init_rt_pair
    uncond_fn = init_uncond_fn
    tot_q = init_q
    policy_version = 0
    c1_closed = False
    active_c1_cert_ver: Optional[int] = None
    det_r1 = False
    det_r2_after_c1 = False
    c2_recert = False
    terminal_fallback_active = False
    consec_fails = 0
    # active_efail = (slot, eproc, steps, trial_started_at_idx, monitored_policy_version)
    active_efail: Optional[Tuple[LedgerSlot, OneSidedBinaryEProcess, int, int, int]] = None
    r0_ok = 0
    r1_tail_ok = r1_tail_dep_n = 0
    r2_tail_ok = r2_tail_dep_n = 0
    eps_deployed = 0
    eps_refit = 0
    term_fallback_cnt = 0
    life_drained_tot = 0
    deployed_positions: List[int] = []
    fallback_positions: List[int] = []

    idx = 0
    while idx < len(stream):
        reg, task = stream[idx]
        active_fn = rt_pair[task.context] if rt_pair is not None else uncond_fn
        out = eval_inner_episode(task, arity_r, [active_fn], wrng, orng)
        tot_q += out.queries_used
        eps_deployed += 1
        deployed_positions.append(idx)
        if terminal_fallback_active:
            fallback_positions.append(idx)
        g = 1 if out.certified else 0

        if reg == 0:
            r0_ok += 1 if out.true_certified else 0
        elif reg == 1 and idx >= r2_start - tail_win:
            r1_tail_dep_n += 1
            r1_tail_ok += 1 if out.true_certified else 0
        elif reg == 2 and idx >= len(stream) - tail_win:
            r2_tail_dep_n += 1
            r2_tail_ok += 1 if out.true_certified else 0

        retract = False
        retract_started_at = -1
        retract_monitored_ver = -1
        if not terminal_fallback_active:
            if active_efail is not None:
                sl, ep_f, steps, started_at, mon_ver = active_efail
                ep_f.update(g)
                steps += 1
                if ep_f.crossed(sl.alpha_j):
                    ledger.mark_crossed(sl)
                    retract = True
                    retract_started_at = started_at
                    retract_monitored_ver = mon_ver
                    active_efail = None
                    consec_fails = 0
                elif steps >= 18 or ep_f.log_e < -1.5:
                    active_efail = None
                    consec_fails = 0
                else:
                    active_efail = (sl, ep_f, steps, started_at, mon_ver)
            else:
                if g == 0:
                    consec_fails += 1
                    if consec_fails >= 3:
                        sl = ledger.allocate(f"router_efail_v{policy_version}_t{idx}")
                        active_efail = (
                            sl,
                            OneSidedBinaryEProcess(OUTER_FAIL_P_OK, OUTER_FAIL_LAM, "below"),
                            0,
                            idx,
                            policy_version,
                        )
                        consec_fails = 0
                else:
                    consec_fails = 0

        idx += 1
        if retract:
            if reg == 1 and retract_started_at >= r1_start and not det_r1:
                det_r1 = True
            elif (
                reg == 2
                and c1_closed
                and active_c1_cert_ver is not None
                and retract_started_at >= r2_start
                and retract_monitored_ver == active_c1_cert_ver
                and not det_r2_after_c1
            ):
                det_r2_after_c1 = True

            scr_end = min(len(stream), idx + 12)
            crt_max = min(len(stream), scr_end + 84)
            scr_items = stream[idx:scr_end]
            crt_items = stream[scr_end:crt_max]
            scr_slice = [t for _, t in scr_items]
            crt_slice = [t for _, t in crt_items]
            if len(scr_slice) >= 4 and len(crt_slice) >= 8:
                fit_new = _fit_and_certify_router(lib16, scr_slice, crt_slice, arity_r, wrng, orng, ledger)
                rt_pair, uncond_fn = fit_new.router_pair, fit_new.uncond_fn
                tot_q += fit_new.total_q
                eps_refit += len(scr_slice) + fit_new.cert_eps_evaluated
                life_drained_tot += fit_new.trailing_drained
                policy_version += 1
                # Require strictly pure same-regime evidence for regime-specific closure
                used_regs = {r for r, _ in scr_items} | {r for r, _ in crt_items[:fit_new.cert_eps_advanced]}
                if det_r1 and fit_new.certified and used_regs == {1}:
                    c1_closed = True
                    active_c1_cert_ver = policy_version
                else:
                    active_c1_cert_ver = None
                    if det_r2_after_c1 and fit_new.certified and used_regs == {2}:
                        c2_recert = True
                idx = scr_end + fit_new.cert_eps_advanced
            else:
                # Insufficient runway for full refit: retract router to uncond_fn fallback and
                # evaluate/charge EVERY remaining episode explicitly (ZERO uncharged skips!)
                rt_pair = None
                active_c1_cert_ver = None
                policy_version += 1
                terminal_fallback_active = True
                term_fallback_cnt += 1

    if eps_deployed + eps_refit != len(stream):
        raise RuntimeError(
            f"[3A]-(iii) episode conservation failed: "
            f"deployed={eps_deployed}, refit={eps_refit}, stream={len(stream)}"
        )

    return TwoShiftLifecycleOutcome(
        det_r1=det_r1,
        c1_closed=c1_closed,
        det_r2_after_c1=det_r2_after_c1,
        c2_recert=c2_recert,
        r0_ok=r0_ok,
        r1_tail_ok=r1_tail_ok,
        r1_tail_dep_n=r1_tail_dep_n,
        r2_tail_ok=r2_tail_ok,
        r2_tail_dep_n=r2_tail_dep_n,
        total_q=tot_q,
        eps_deployed=eps_deployed,
        eps_refit=eps_refit,
        term_fallback_cnt=term_fallback_cnt,
        life_drained_tot=life_drained_tot,
        final_rt_pair=rt_pair,
        deployed_positions=deployed_positions,
        fallback_positions=fallback_positions,
    )


def run_module_3(seed_offset: int) -> None:
    print("\n" + "=" * 80)
    print(f"MODULE 3: CONTEXTUAL ROUTING (M=16 -> K=1) & TWO-MATERIAL RECOMBINATION ({N_SEEDS_MAIN} seeds)")
    print("=" * 80)

    # --- [3A] Contextual Material Routing (M=16 supplied uncharged C_16 library, Active K=1) ---
    n_dim = 16
    arity_r = 3
    lib16 = [ParityFunction.create((1 << a) | (1 << b), n_dim) for a, b in build_cycle_pairs(n_dim)]
    matched_u16_label = f"Use-All-16 (Matched Nd={DEFAULT_ND})"

    arm_specs_3a = [
        ("Random-From-M16 (D=1)", 16, 16, 1),
        ("Unconditional-K1 (M=16)", 16, 16, 1),
        ("Use-All-16 (Tight Nd=18)", 16, 16, 16),
        (matched_u16_label, 16, 16, 16),
        ("Raw-r4 (Deep, K=0)", 0, 0, 0),
        ("MetaRel-Router (M=16+R,D=1)", 17, 17, 1),
    ]
    arms_3a: Dict[str, ArmMetrics] = {nm: _new_arm_metrics(nm, pm, pw, dw) for nm, pm, pw, dw in arm_specs_3a}
    prop_adv_tot = 0
    prop_eval_tot = 0
    prop_log_tot = 0
    prop_p05_tot = 0
    prop_drained_tot = 0
    prop_first_a0_tot = 0
    prop_pairs_tot = 0

    for s in range(N_SEEDS_MAIN):
        trng = derive_rng(seed_offset, "3a_tasks", s)
        u0, u1 = trng.sample(lib16, 2)
        screen_tasks = [_sample_context_task(n_dim, u0, u1, i % 2, trng) for i in range(12)]
        cert_tasks = [_sample_context_task(n_dim, u0, u1, i % 2, trng) for i in range(80)]
        test_tasks = [_sample_context_task(n_dim, u0, u1, i % 2, trng) for i in range(40)]

        wr_rt = derive_rng(seed_offset, "3a_w_rt", s)
        or_rt = derive_rng(seed_offset, "3a_o_rt", s)
        led_rt = OuterAlphaLedger(OUTER_ALPHA_TOTAL)
        fit_res = _fit_and_certify_router(lib16, screen_tasks, cert_tasks, arity_r, wr_rt, or_rt, led_rt)
        prop_adv_tot += fit_res.cert_eps_advanced
        prop_eval_tot += fit_res.cert_eps_evaluated
        prop_log_tot += len(fit_res.propensity_log)
        prop_p05_tot += sum(1 for row in fit_res.propensity_log if abs(row[3] - 0.5) < 1e-9)
        prop_drained_tot += fit_res.trailing_drained
        prop_first_a0_tot += fit_res.coin_first_a0
        prop_pairs_tot += fit_res.randomized_pairs

        se_c = ph_c = gr_c = tc_c = c_t = 0
        q_t = fit_res.total_q
        for task in test_tasks:
            active_fn = fit_res.router_pair[task.context] if fit_res.router_pair is not None else fit_res.uncond_fn
            out = eval_inner_episode(task, arity_r, [active_fn], wr_rt, or_rt)
            se_c += 1 if out.struct_expr else 0
            ph_c += 1 if out.prop_hit else 0
            gr_c += 1 if out.certified else 0
            tc_c += 1 if out.true_certified else 0
            q_t += out.queries_used
            c_t += out.cand_evals
        m_rt = arms_3a["MetaRel-Router (M=16+R,D=1)"]
        m_rt.motif_ret.append(1.0 if fit_res.certified else 0.0)
        m_rt.struct_expr.append(se_c / 40.0)
        m_rt.prop_hit.append(ph_c / 40.0)
        m_rt.cert_rate.append(gr_c / 40.0)
        m_rt.true_cert.append(tc_c / 40.0)
        m_rt.total_q.append(float(q_t))
        m_rt.test_cand_per_ep.append(c_t / 40.0)
        m_rt.total_cand.append(float(fit_res.total_cand + c_t))
        m_rt.sel_cert.append(1.0 if fit_res.certified else 0.0)

        screen_q_only = 12 * (DEFAULT_ND + DEFAULT_NC)
        screen_cand_only = 12 * 16 * 787
        _evaluate_arm_on_test(
            arms_3a["Unconditional-K1 (M=16)"], test_tasks, arity_r, [fit_res.uncond_fn],
            derive_rng(seed_offset, "3a_w_unc", s), derive_rng(seed_offset, "3a_o_unc", s),
            pre_q=screen_q_only, pre_cand=screen_cand_only, sel_cert=False,
        )
        or_rm = derive_rng(seed_offset, "3a_o_rm", s)
        _evaluate_arm_on_test(
            arms_3a["Random-From-M16 (D=1)"], test_tasks, arity_r, [or_rm.choice(lib16)],
            derive_rng(seed_offset, "3a_w_rm", s), or_rm, pre_q=0, pre_cand=0, sel_cert=False,
        )
        wr_u18 = derive_rng(seed_offset, "3a_w_u18", s)
        or_u18 = derive_rng(seed_offset, "3a_o_u18", s)
        se_c = ph_c = gr_c = tc_c = q_s = c_s = 0
        for task in test_tasks:
            out = eval_inner_episode(task, arity_r, lib16, wr_u18, or_u18, n_d=18, n_c=DEFAULT_NC)
            se_c += 1 if out.struct_expr else 0
            ph_c += 1 if out.prop_hit else 0
            gr_c += 1 if out.certified else 0
            tc_c += 1 if out.true_certified else 0
            q_s += out.queries_used
            c_s += out.cand_evals
        mu18 = arms_3a["Use-All-16 (Tight Nd=18)"]
        mu18.motif_ret.append(0.0)
        mu18.struct_expr.append(se_c / 40.0)
        mu18.prop_hit.append(ph_c / 40.0)
        mu18.cert_rate.append(gr_c / 40.0)
        mu18.true_cert.append(tc_c / 40.0)
        mu18.total_q.append(float(q_s))
        mu18.test_cand_per_ep.append(c_s / 40.0)
        mu18.total_cand.append(float(c_s))
        mu18.sel_cert.append(0.0)
        _evaluate_arm_on_test(
            arms_3a[matched_u16_label], test_tasks, arity_r, lib16,
            derive_rng(seed_offset, "3a_w_u24", s), derive_rng(seed_offset, "3a_o_u24", s),
            pre_q=0, pre_cand=0, sel_cert=False,
        )
        _evaluate_arm_on_test(
            arms_3a["Raw-r4 (Deep, K=0)"], test_tasks, 4, [],
            derive_rng(seed_offset, "3a_w_r4", s), derive_rng(seed_offset, "3a_o_r4", s),
            pre_q=0, pre_cand=0, sel_cert=False,
        )

    _print_arm_table(
        "[3A]-(i) Contextual Material Routing (M=16 C_16 library supplied, uncharged; 2-contrast relative router):",
        [arms_3a[nm] for nm, _, _, _ in arm_specs_3a],
    )
    print(
        f"  Stage2 Propensity Audit: eps_advanced={prop_adv_tot}, eps_evaluated={prop_eval_tot}, "
        f"logged={prop_log_tot} (trailing_drained={prop_drained_tot}) | "
        f"p0.5_eps={prop_p05_tot}, coin_first_arm_a0={prop_first_a0_tot}/{prop_pairs_tot} "
        f"({prop_first_a0_tot/max(1,prop_pairs_tot)*100:.2f}%)"
    )
    d_rt_unc = paired_diff_summary(arms_3a["MetaRel-Router (M=16+R,D=1)"].true_cert, arms_3a["Unconditional-K1 (M=16)"].true_cert)
    d_rt_u26 = paired_diff_summary(arms_3a["MetaRel-Router (M=16+R,D=1)"].true_cert, arms_3a[matched_u16_label].true_cert)
    d_rt_u18 = paired_diff_summary(arms_3a["MetaRel-Router (M=16+R,D=1)"].true_cert, arms_3a["Use-All-16 (Tight Nd=18)"].true_cert)
    print(f"  Paired Seed Diffs (TrueCert%): Router - Uncond-K1       = {d_rt_unc[0]*100:+.2f}% [{d_rt_unc[1]*100:+.2f}%, {d_rt_unc[2]*100:+.2f}%]")
    print(f"                                 Router - Use-All-16({DEFAULT_ND})  = {d_rt_u26[0]*100:+.2f}% [{d_rt_u26[1]*100:+.2f}%, {d_rt_u26[2]*100:+.2f}%]")
    print(f"                                 Router - Use-All-16(18)  = {d_rt_u18[0]*100:+.2f}% [{d_rt_u18[1]*100:+.2f}%, {d_rt_u18[2]*100:+.2f}%]")

    # --- [3A]-(ii) TWO Null-Context Audits: (a) 300-Seed Gate Unit Test + (b) 100-Seed End-to-End Router Audit ---
    null_unit_any = 0
    null_unit_both = 0
    for s in range(N_SEEDS_NULL):
        rng_n = derive_rng(seed_offset, "3a_null_unit", s)
        led_n = OuterAlphaLedger(OUTER_ALPHA_TOTAL)
        sl_d0 = led_n.allocate("null_diff_c0")
        sl_d1 = led_n.allocate("null_diff_c1")
        ep_d0 = PairedDiffEProcess(OUTER_DIFF_LAM)
        ep_d1 = PairedDiffEProcess(OUTER_DIFF_LAM)
        c0_x = c1_x = False
        # Exact match to Stage 2 max 20 pairs/ctx (80 cert eps / 2 contexts / 2 eps per pair)
        for _ in range(20):
            ep_d0.update((1 if rng_n.random() < 0.50 else 0) - (1 if rng_n.random() < 0.50 else 0))
            if ep_d0.crossed(sl_d0.alpha_j):
                c0_x = True
            ep_d1.update((1 if rng_n.random() < 0.50 else 0) - (1 if rng_n.random() < 0.50 else 0))
            if ep_d1.crossed(sl_d1.alpha_j):
                c1_x = True
        if c0_x or c1_x:
            null_unit_any += 1
        if c0_x and c1_x:
            null_unit_both += 1
    lo_ua, hi_ua = wilson_ci(null_unit_any, N_SEEDS_NULL)
    lo_ub, hi_ub = wilson_ci(null_unit_both, N_SEEDS_NULL)
    print(
        f"\n  [3A]-(ii-a) {N_SEEDS_NULL}-Seed E_diff Gate Unit Test (max 20 pairs/ctx): "
        f"AnySlot={null_unit_any}/{N_SEEDS_NULL} ({null_unit_any/N_SEEDS_NULL*100:.2f}%, [{lo_ua*100:.2f}%, {hi_ua*100:.2f}%]) | "
        f"BothSlots={null_unit_both}/{N_SEEDS_NULL} ({null_unit_both/N_SEEDS_NULL*100:.2f}%, [{lo_ub*100:.2f}%, {hi_ub*100:.2f}%])"
    )

    # Real End-to-End Null-Context Audit through _fit_and_certify_router (C independent of 50/50 motif mixture!)
    e2e_any_slot = 0
    e2e_false_router = 0
    e2e_distinct_proposals = 0
    for s in range(N_SEEDS_E2E_NULL):
        trng = derive_rng(seed_offset, "3a_e2e_null_t", s)
        wrng = derive_rng(seed_offset, "3a_e2e_null_w", s)
        orng = derive_rng(seed_offset, "3a_e2e_null_o", s)
        u0, u1 = trng.sample(lib16, 2)
        # Null world: context C alternates 0,1 independently of motif (50/50 random u0 or u1!)
        scr_n = [
            EpisodeTask(n_dim, _sample_recurring_task(n_dim, trng.choice((u0, u1)).mask, trng).target_mask,
                        trng.randint(0, 1), DEFAULT_ETA, context=i % 2)
            for i in range(12)
        ]
        crt_n = [
            EpisodeTask(n_dim, _sample_recurring_task(n_dim, trng.choice((u0, u1)).mask, trng).target_mask,
                        trng.randint(0, 1), DEFAULT_ETA, context=i % 2)
            for i in range(80)
        ]
        led_e = OuterAlphaLedger(OUTER_ALPHA_TOTAL)
        res_e = _fit_and_certify_router(lib16, scr_n, crt_n, arity_r, wrng, orng, led_e)
        if led_e.j > 0:
            e2e_distinct_proposals += 1
        if any(sl.crossed for sl in led_e.slots):
            e2e_any_slot += 1
        if res_e.certified:
            e2e_false_router += 1
    lo_ea, hi_ea = wilson_ci(e2e_any_slot, N_SEEDS_E2E_NULL)
    lo_ef, hi_ef = wilson_ci(e2e_false_router, N_SEEDS_E2E_NULL)
    print(
        f"  [3A]-(ii-b) {N_SEEDS_E2E_NULL}-Seed END-TO-END Null-Context Router Audit (full _fit_and_certify_router): "
        f"DistinctProps={e2e_distinct_proposals}/{N_SEEDS_E2E_NULL} | "
        f"AnySlot={e2e_any_slot}/{N_SEEDS_E2E_NULL} ({e2e_any_slot/N_SEEDS_E2E_NULL*100:.2f}%, [{lo_ea*100:.2f}%, {hi_ea*100:.2f}%]) | "
        f"FalseRouter={e2e_false_router}/{N_SEEDS_E2E_NULL} ({e2e_false_router/N_SEEDS_E2E_NULL*100:.2f}%, [{lo_ef*100:.2f}%, {hi_ef*100:.2f}%])"
    )

    # --- [3A]-(iii) Consecutive Two-Shift Context Drift with Same-Regime Closure & Policy-Version Binding ---
    print(f"\n  [3A]-(iii) Consecutive Two-Shift Context Drift (C0 -> C1 flip -> C2 new motifs, {N_SEEDS_MAIN} seeds):")
    r0_cert_cnt = 0
    s1_det_cnt = 0
    c1_closed_cnt = 0
    s2_det_after_c1_cnt = 0
    c2_recert_cnt = 0
    r0_acc_list: List[float] = []
    r1_cov_list: List[float] = []
    r2_cov_list: List[float] = []
    r1_solve_all_list: List[float] = []
    r2_solve_all_list: List[float] = []
    r1_dep_acc_list: List[float] = []
    r2_dep_acc_list: List[float] = []
    s2_total_q: List[float] = []
    term_fallback_cnt = 0
    life_drained_tot = 0

    r0_len = 30
    r1_len = 115
    r2_len = 125
    tail_win = 25
    r1_start = r0_len
    r2_start = r0_len + r1_len

    for s in range(N_SEEDS_MAIN):
        trng = derive_rng(seed_offset, "3a_2shift_tasks", s)
        wrng = derive_rng(seed_offset, "3a_2shift_w", s)
        orng = derive_rng(seed_offset, "3a_2shift_o", s)
        u0, u1, u2, u3 = trng.sample(lib16, 4)
        ledger = OuterAlphaLedger(OUTER_ALPHA_TOTAL)

        scr0 = [_sample_context_task(n_dim, u0, u1, i % 2, trng) for i in range(12)]
        crt0 = [_sample_context_task(n_dim, u0, u1, i % 2, trng) for i in range(80)]
        fit0 = _fit_and_certify_router(lib16, scr0, crt0, arity_r, wrng, orng, ledger)
        rt_pair, uncond_fn, tot_q = fit0.router_pair, fit0.uncond_fn, fit0.total_q
        life_drained_tot += fit0.trailing_drained
        if fit0.certified:
            r0_cert_cnt += 1

        stream: List[Tuple[int, EpisodeTask]] = []
        for i in range(r0_len):
            stream.append((0, _sample_context_task(n_dim, u0, u1, i % 2, trng)))
        for i in range(r1_len):
            stream.append((1, _sample_context_task(n_dim, u1, u0, i % 2, trng)))
        for i in range(r2_len):
            stream.append((2, _sample_context_task(n_dim, u2, u3, i % 2, trng)))

        lc = _run_two_shift_lifecycle_seed(
            lib16=lib16,
            stream=stream,
            init_rt_pair=rt_pair,
            init_uncond_fn=uncond_fn,
            init_q=tot_q,
            r1_start=r1_start,
            r2_start=r2_start,
            tail_win=tail_win,
            arity_r=arity_r,
            wrng=wrng,
            orng=orng,
            ledger=ledger,
        )
        term_fallback_cnt += lc.term_fallback_cnt
        life_drained_tot += lc.life_drained_tot
        if lc.det_r1:
            s1_det_cnt += 1
        if lc.c1_closed:
            c1_closed_cnt += 1
        if lc.det_r2_after_c1:
            s2_det_after_c1_cnt += 1
        if lc.c2_recert:
            c2_recert_cnt += 1
        r0_acc_list.append(lc.r0_ok / r0_len)
        r1_cov_list.append(lc.r1_tail_dep_n / tail_win)
        r2_cov_list.append(lc.r2_tail_dep_n / tail_win)
        r1_solve_all_list.append(lc.r1_tail_ok / tail_win)
        r2_solve_all_list.append(lc.r2_tail_ok / tail_win)
        if lc.r1_tail_dep_n > 0:
            r1_dep_acc_list.append(lc.r1_tail_ok / lc.r1_tail_dep_n)
        if lc.r2_tail_dep_n > 0:
            r2_dep_acc_list.append(lc.r2_tail_ok / lc.r2_tail_dep_n)
        s2_total_q.append(float(lc.total_q))

    c1_cond_str = f"{s2_det_after_c1_cnt}/{c1_closed_cnt} of C1_Closed" if c1_closed_cnt > 0 else "n/a (0 C1_Closed)"
    r1_dep_str = f"{sum(r1_dep_acc_list)/len(r1_dep_acc_list)*100:5.2f}%" if r1_dep_acc_list else "  n/a "
    r2_dep_str = f"{sum(r2_dep_acc_list)/len(r2_dep_acc_list)*100:5.2f}%" if r2_dep_acc_list else "  n/a "
    print(
        f"    R0 Cert={r0_cert_cnt}/{N_SEEDS_MAIN} (Acc={sum(r0_acc_list)/len(r0_acc_list)*100:5.2f}%) | "
        f"Shift1(flip): Det={s1_det_cnt}/{N_SEEDS_MAIN}, C1_PureClosed={c1_closed_cnt}/{N_SEEDS_MAIN}, "
        f"TailCov={sum(r1_cov_list)/len(r1_cov_list)*100:5.2f}%, "
        f"TailSolveAll={sum(r1_solve_all_list)/len(r1_solve_all_list)*100:5.2f}%, "
        f"TailDepAcc={r1_dep_str} (n={len(r1_dep_acc_list)})"
    )
    print(
        f"    Shift2(new, bound to active C1 cert): DetAfterC1={s2_det_after_c1_cnt}/{N_SEEDS_MAIN} "
        f"({c1_cond_str}), C2_PureRecert={c2_recert_cnt}/{N_SEEDS_MAIN}, "
        f"TailCov={sum(r2_cov_list)/len(r2_cov_list)*100:5.2f}%, "
        f"TailSolveAll={sum(r2_solve_all_list)/len(r2_solve_all_list)*100:5.2f}%, "
        f"TailDepAcc={r2_dep_str} (n={len(r2_dep_acc_list)}) | "
        f"MeanTotalQ={sum(s2_total_q)/len(s2_total_q):.1f}, TermFallback={term_fallback_cnt}, LifeDrained={life_drained_tot}, EpCons=OK"
    )

    # Real Paired Two-World Excluded-Alternative Simulation (directly witnessing Theorem 54.3(b) TV=0)
    transcript_diffs = 0
    excl_det_same = 0
    excl_det_impr = 0
    alt_pre_solve = alt_post_solve = 0
    for s in range(N_SEEDS_MAIN):
        trng = derive_rng(seed_offset, "3a_excl_pair_t", s)
        u_dep, u_alt = trng.sample(lib16, 2)
        # World A (W_same): deployed arm uses u_dep (matches C=0); unprobed alt arm u_alt stays mismatched
        # World B (W_improved): deployed arm uses u_dep (identical stream!); unprobed alt u_alt becomes active on hidden alt-channel at ep>=30
        tasks_dep = [_sample_recurring_task(n_dim, u_dep.mask, trng) for _ in range(60)]
        tasks_alt_same = [_sample_recurring_task(n_dim, u_dep.mask, trng) for _ in range(60)]
        tasks_alt_impr = [
            _sample_recurring_task(n_dim, u_dep.mask if t < 30 else u_alt.mask, trng) for t in range(60)
        ]
        # Run identical on-policy observer on coupled deployed streams of W_same and W_improved
        hist_same: List[int] = []
        hist_impr: List[int] = []
        for world_id, alt_tasks in (("same", tasks_alt_same), ("impr", tasks_alt_impr)):
            wr = derive_rng(seed_offset, "3a_excl_dep_w", s)  # coupled deployed stream
            orr = derive_rng(seed_offset, "3a_excl_dep_o", s)
            led = OuterAlphaLedger(OUTER_ALPHA_TOTAL)
            cf = 0
            ef: Optional[Tuple[LedgerSlot, OneSidedBinaryEProcess, int]] = None
            trig = False
            hist: List[int] = []
            for t in range(60):
                out_dep = eval_inner_episode(tasks_dep[t], arity_r, [u_dep], wr, orr)
                g_d = 1 if out_dep.certified else 0
                hist.append(g_d)
                if ef is not None:
                    sl, ep_f, st = ef
                    ep_f.update(g_d)
                    st += 1
                    if ep_f.crossed(sl.alpha_j):
                        trig = True
                    elif st >= 18 or ep_f.log_e < -1.5:
                        ef = None
                        cf = 0
                    else:
                        ef = (sl, ep_f, st)
                else:
                    if g_d == 0:
                        cf += 1
                        if cf >= 3:
                            ef = (led.allocate(f"ex_{t}"), OneSidedBinaryEProcess(OUTER_FAIL_P_OK, OUTER_FAIL_LAM, "below"), 0)
                            cf = 0
                    else:
                        cf = 0
            if world_id == "same":
                hist_same = hist
                if trig:
                    excl_det_same += 1
            else:
                hist_impr = hist
                if trig:
                    excl_det_impr += 1
                # Evaluator-only check confirming the unprobed alternative actually jumped in W_improved
                wa = derive_rng(seed_offset, "3a_excl_alt_w", s)
                oa = derive_rng(seed_offset, "3a_excl_alt_o", s)
                for t in range(60):
                    oa_out = eval_inner_episode(alt_tasks[t], arity_r, [u_alt], wa, oa)
                    if oa_out.true_certified:
                        if t < 30:
                            alt_pre_solve += 1
                        else:
                            alt_post_solve += 1
        if hist_same != hist_impr:
            transcript_diffs += 1
    print(
        f"    Paired Excluded-Alternative Simulation (W_same vs W_improved): "
        f"EvalHiddenAlt={alt_pre_solve/(30*N_SEEDS_MAIN)*100:.2f}%->{alt_post_solve/(30*N_SEEDS_MAIN)*100:.2f}% | "
        f"OnPolicyTranscriptDiffs={transcript_diffs}/{N_SEEDS_MAIN} (coupled TV=0 illustration) | "
        f"Det(W_same)={excl_det_same}/{N_SEEDS_MAIN}, Det(W_impr)={excl_det_impr}/{N_SEEDS_MAIN}"
    )

    # --- [3B] Two-Material Synergy (Executed W1) & Supplied-Dictionary Algebraic Recombination Probe ---
    print(f"\n--- [3B] Two-Material Synergy & Supplied-Dictionary Algebraic Recombination (n=12, s=5, r=3, {N_SEEDS_MAIN} seeds) ---")
    n12 = 12
    r3 = 3

    def _sample_s5_meeting(m1: int, m2: int, free_vs: Sequence[int], rng: random.Random) -> EpisodeTask:
        v = rng.choice(free_vs)
        pol = 0 if rng.random() < 0.5 else 1
        return EpisodeTask(n_dim=n12, target_mask=(m1 ^ m2) | (1 << v), polarity=pol, eta=DEFAULT_ETA)

    specs_3bi = [
        ("Raw-r3 (K=0)", 0, 0, 0),
        ("Oracle-SinglePair {U1} (K=1)", 1, 1, 1),
        ("Fixed-BestGenParity-K1(w3)", 1, 1, 1),
        ("Cached-4Parity {U1^U2}(K=1)", 1, 4, 1),
        ("Pair-Synergy {U1,U2} (K=2)", 2, 4, 2),
        ("Raw-r5 (Deep, K=0)", 0, 0, 0),
    ]
    arms_3bi: Dict[str, ArmMetrics] = {nm: _new_arm_metrics(nm, pm, pw, dw) for nm, pm, pw, dw in specs_3bi}
    fixed_w3 = ParityFunction.create((1 << 0) | (1 << 1) | (1 << 2), n12)

    # Matched supplied-dictionary probe: ALL targets have exact matched Cached, Modular, and Raw-r5 rows!
    recomb_specs = [
        ("Path2 Cached {AB,BC}->A^C", 2, 2, 2),
        ("Path2 Modular {A,B,C}->A^C", 3, 3, 3),
        ("Path2 Raw-r5 (Deep)->A^C", 0, 0, 0),
        ("Path3 Cached {AB,BC,CD}->AD", 3, 3, 3),
        ("Path3 Modular {A,B,C,D}->AD", 4, 4, 4),
        ("Path3 Raw-r5 (Deep)->AD", 0, 0, 0),
        ("Disj  Cached {A^B,C^D}->A^C", 2, 2, 2),
        ("Disj  Modular {A,B,C,D}->AC", 4, 4, 4),
        ("Disj  Raw-r5 (Deep)->A^C", 0, 0, 0),
    ]
    arms_recomb: Dict[str, ArmMetrics] = {nm: _new_arm_metrics(nm, pm, pw, dw) for nm, pm, pw, dw in recomb_specs}
    w1_rec_3b = 0
    w1_fail_3b = 0

    for s in range(N_SEEDS_MAIN):
        trng = derive_rng(seed_offset, "3b_tasks", s)
        perm = list(range(n12))
        trng.shuffle(perm)
        mA = (1 << perm[0]) | (1 << perm[1])
        mB = (1 << perm[2]) | (1 << perm[3])
        mC = (1 << perm[4]) | (1 << perm[5])
        mD = (1 << perm[6]) | (1 << perm[7])
        free_vs = perm[8:12]
        true_pool_masks = [mA, mB, mC, mD]
        trng.shuffle(true_pool_masks)

        # Executed W1 acquisition for [3B]-(i) (charged to Pair-Synergy & Cached-4Parity)
        w1_3b = acquire_w1_pair_pool(
            n12, true_pool_masks,
            derive_rng(seed_offset, "3b_w1_w", s), derive_rng(seed_offset, "3b_w1_o", s),
            exact_match_hits=None, transcript_n=40,
        )
        w1_rec_3b += w1_3b.exact_recovered
        w1_fail_3b += w1_3b.acq_failed
        pool4 = [c.fn for c in w1_3b.claims]
        u1_m, u2_m = trng.sample(true_pool_masks, 2)
        oracle_u1 = ParityFunction.create(u1_m, n12)

        prob_3bi = [_sample_s5_meeting(u1_m, u2_m, free_vs, trng) for _ in range(18)]
        test_3bi = [_sample_s5_meeting(u1_m, u2_m, free_vs, trng) for _ in range(30)]

        w_ps = derive_rng(seed_offset, "3b_w_ps", s)
        o_ps = derive_rng(seed_offset, "3b_o_ps", s)
        pair_combos = list(itertools.combinations(pool4, 2))
        ps_q = w1_3b.total_q
        ps_cand = w1_3b.total_cand
        if pair_combos:
            ps_wins = [0] * len(pair_combos)
            for p_i, (m_a, m_b) in enumerate(pair_combos):
                for rep in range(3):
                    ep_idx = 3 * p_i + rep
                    if ep_idx >= len(prob_3bi):
                        break
                    out = eval_inner_episode(prob_3bi[ep_idx], r3, [m_a, m_b], w_ps, o_ps)
                    ps_q += out.queries_used
                    ps_cand += out.cand_evals
                    if out.certified:
                        ps_wins[p_i] += 1
            max_pw = max(ps_wins)
            best_pair = pair_combos[o_ps.choice([i for i, w in enumerate(ps_wins) if w == max_pw])]
            ps_mats = list(best_pair)
            xor_mask = best_pair[0].mask ^ best_pair[1].mask
            cached_mats = [ParityFunction.create(xor_mask, n12)] if xor_mask != 0 else [best_pair[0]]
        else:
            ps_mats = list(pool4)
            cached_mats = list(pool4[:1])

        _evaluate_arm_on_test(
            arms_3bi["Pair-Synergy {U1,U2} (K=2)"], test_3bi, r3, ps_mats,
            w_ps, o_ps, pre_q=ps_q, pre_cand=ps_cand, sel_cert=False,
        )
        _evaluate_arm_on_test(
            arms_3bi["Cached-4Parity {U1^U2}(K=1)"], test_3bi, r3, cached_mats,
            derive_rng(seed_offset, "3b_w_c4", s), derive_rng(seed_offset, "3b_o_c4", s),
            pre_q=ps_q, pre_cand=ps_cand, sel_cert=False,
        )
        _evaluate_arm_on_test(
            arms_3bi["Raw-r3 (K=0)"], test_3bi, r3, [],
            derive_rng(seed_offset, "3b_w_r3", s), derive_rng(seed_offset, "3b_o_r3", s), 0, 0, False,
        )
        _evaluate_arm_on_test(
            arms_3bi["Oracle-SinglePair {U1} (K=1)"], test_3bi, r3, [oracle_u1],
            derive_rng(seed_offset, "3b_w_sp", s), derive_rng(seed_offset, "3b_o_sp", s), 0, 0, False,
        )
        _evaluate_arm_on_test(
            arms_3bi["Fixed-BestGenParity-K1(w3)"], test_3bi, r3, [fixed_w3],
            derive_rng(seed_offset, "3b_w_fg", s), derive_rng(seed_offset, "3b_o_fg", s), 0, 0, False,
        )
        _evaluate_arm_on_test(
            arms_3bi["Raw-r5 (Deep, K=0)"], test_3bi, 5, [],
            derive_rng(seed_offset, "3b_w_r5", s), derive_rng(seed_offset, "3b_o_r5", s), 0, 0, False,
        )

        # (ii)-(iii) Supplied-Dictionary Algebraic Expressibility & Finite-Budget Recombination Probe
        fA = ParityFunction.create(mA, n12)
        fB = ParityFunction.create(mB, n12)
        fC = ParityFunction.create(mC, n12)
        fD = ParityFunction.create(mD, n12)
        cAB = ParityFunction.create(mA ^ mB, n12)
        cBC = ParityFunction.create(mB ^ mC, n12)
        cCD = ParityFunction.create(mC ^ mD, n12)
        test_AC = [_sample_s5_meeting(mA, mC, free_vs, trng) for _ in range(30)]
        test_AD = [_sample_s5_meeting(mA, mD, free_vs, trng) for _ in range(30)]

        # Matched Path-2 (target A^C)
        _evaluate_arm_on_test(arms_recomb["Path2 Cached {AB,BC}->A^C"], test_AC, r3, [cAB, cBC], derive_rng(seed_offset, "3b_w_p2c", s), derive_rng(seed_offset, "3b_o_p2c", s), 0, 0, False)
        _evaluate_arm_on_test(arms_recomb["Path2 Modular {A,B,C}->A^C"], test_AC, r3, [fA, fB, fC], derive_rng(seed_offset, "3b_w_p2m", s), derive_rng(seed_offset, "3b_o_p2m", s), 0, 0, False)
        _evaluate_arm_on_test(arms_recomb["Path2 Raw-r5 (Deep)->A^C"], test_AC, 5, [], derive_rng(seed_offset, "3b_w_p2r", s), derive_rng(seed_offset, "3b_o_p2r", s), 0, 0, False)
        # Matched Path-3 (target A^D)
        _evaluate_arm_on_test(arms_recomb["Path3 Cached {AB,BC,CD}->AD"], test_AD, r3, [cAB, cBC, cCD], derive_rng(seed_offset, "3b_w_p3c", s), derive_rng(seed_offset, "3b_o_p3c", s), 0, 0, False)
        _evaluate_arm_on_test(arms_recomb["Path3 Modular {A,B,C,D}->AD"], test_AD, r3, [fA, fB, fC, fD], derive_rng(seed_offset, "3b_w_p3m", s), derive_rng(seed_offset, "3b_o_p3m", s), 0, 0, False)
        _evaluate_arm_on_test(arms_recomb["Path3 Raw-r5 (Deep)->AD"], test_AD, 5, [], derive_rng(seed_offset, "3b_w_p3r", s), derive_rng(seed_offset, "3b_o_p3r", s), 0, 0, False)
        # Matched Disjoint (target A^C)
        _evaluate_arm_on_test(arms_recomb["Disj  Cached {A^B,C^D}->A^C"], test_AC, r3, [cAB, cCD], derive_rng(seed_offset, "3b_w_dc", s), derive_rng(seed_offset, "3b_o_dc", s), 0, 0, False)
        _evaluate_arm_on_test(arms_recomb["Disj  Modular {A,B,C,D}->AC"], test_AC, r3, [fA, fB, fC, fD], derive_rng(seed_offset, "3b_w_dm", s), derive_rng(seed_offset, "3b_o_dm", s), 0, 0, False)
        _evaluate_arm_on_test(arms_recomb["Disj  Raw-r5 (Deep)->A^C"], test_AC, 5, [], derive_rng(seed_offset, "3b_w_dr", s), derive_rng(seed_offset, "3b_o_dr", s), 0, 0, False)

    print(
        f"  [3B]-(i) Executed W1 Acquisition: exact_recovered={w1_rec_3b}/{4*N_SEEDS_MAIN} "
        f"(acq_failed={w1_fail_3b}, charged to Pair-Synergy & Cached-4Parity)"
    )
    _print_arm_table(
        "[3B]-(i) Fixed Pair-Meeting + Varying 5th Variable (Executed W1 + 18-ep Joint Probation):",
        [arms_3bi[nm] for nm, _, _, _ in specs_3bi],
    )
    _print_arm_table(
        "[3B]-(ii) Supplied-Dictionary Algebraic Recombination Probe (Phase 1 not run; acquisition excluded; matched targets):",
        [arms_recomb[nm] for nm, _, _, _ in recomb_specs],
    )


# =============================================================================
# MODULE 4: MOTIF-BLIND DIG-NOTICE-KEEP-USE-FORGET-REDIG, CAPACITY SWEEP & SIMPLEWORLD
# =============================================================================

class DigNoticeObserver:
    """Motif-blind lifecycle observer with strictly truth-free step(sample_fn, obs_rng) API.

    Receives ONLY an opaque batch sampler `sample_fn(n_samples) -> SampleBatch` and
    its own RNG, returning ONLY `(ObservableOutcome, did_forget)` — ZERO EpisodeTask,
    ZERO target_mask, ZERO polarity, ZERO eta, and ZERO true_certified ever cross the
    observer boundary. Uses use_cache=False for learned material search so module-global
    _CAND_CACHE never stores any learned motif mask. All True Forgetting audits are
    executed externally by the evaluator over complete recursive `__dict__` JSON + cache.
    """

    def __init__(self, n_dim: int, variant: str) -> None:
        if variant not in ("true_forget", "pair_count", "frozen", "archive_negctrl"):
            raise ValueError(f"Unknown variant: {variant}")
        self.n_dim = n_dim
        self.variant = variant
        self.mode = "DIG"
        self.retained: Optional[ParityFunction] = None
        self.retained_utility: Optional[MaterialUtility] = None
        self.dig_supports: List[int] = []
        self.pair_counts: Dict[int, int] = {}
        self.consec_fails = 0
        self.ledger = OuterAlphaLedger(OUTER_ALPHA_TOTAL)
        self.active_efail: Optional[Tuple[LedgerSlot, OneSidedBinaryEProcess, int]] = None
        self.hidden_archive: List[int] = []  # populated ONLY by 'archive_negctrl'
        self.forget_events = 0
        self.peak_work_mem = 0

    def _current_working_items(self) -> int:
        """Tracked logical working-state item count (dig_supports + pair_counts + retained + active_efail + archive)."""
        return (
            len(self.dig_supports)
            + len(self.pair_counts)
            + (1 if self.retained is not None else 0)
            + (1 if self.active_efail is not None else 0)
            + len(self.hidden_archive)
        )

    def _try_promote_from_dig(self) -> None:
        if len(self.dig_supports) < 2 or not self.pair_counts:
            return
        max_c = max(self.pair_counts.values())
        if max_c < 2:
            return
        leaders = [pm for pm, c in self.pair_counts.items() if c == max_c]
        if len(leaders) == 1:
            fn = ParityFunction.create(leaders[0], self.n_dim)
            self.retained = fn
            self.retained_utility = MaterialUtility(fn=fn, origin="dig_notice")
            self.dig_supports.clear()
            self.pair_counts.clear()
            self.mode = "USE"
            self.consec_fails = 0
            self.active_efail = None

    def _forget(self) -> None:
        if self.variant == "archive_negctrl" and self.retained is not None:
            if self.retained.mask not in self.hidden_archive:
                self.hidden_archive.append(self.retained.mask)
        self.retained = None
        self.retained_utility = None
        self.dig_supports.clear()
        self.pair_counts.clear()
        self.consec_fails = 0
        self.active_efail = None
        self.mode = "DIG"
        self.forget_events += 1

    def step(
        self,
        sample_fn: Callable[[int], SampleBatch],
        obs_rng: random.Random,
    ) -> Tuple[ObservableOutcome, bool]:
        """Run one episode via opaque batch sampler; returns (ObservableOutcome, did_forget)."""
        did_forget = False
        if self.mode == "DIG":
            out = eval_observable_episode(self.n_dim, 4, [], sample_fn, obs_rng, use_cache=True)
            if out.certified and out.proposed_mask.bit_count() == 4:
                self.dig_supports.append(out.proposed_mask)
                vs = vars_from_mask(out.proposed_mask)
                for a, b in itertools.combinations(vs, 2):
                    pm = (1 << a) | (1 << b)
                    self.pair_counts[pm] = self.pair_counts.get(pm, 0) + 1
                self.peak_work_mem = max(self.peak_work_mem, self._current_working_items())
                self._try_promote_from_dig()
            self.peak_work_mem = max(self.peak_work_mem, self._current_working_items())
            return (out, False)

        if self.retained is None or self.retained_utility is None:
            raise RuntimeError("USE mode entered with retained=None")
        # Strictly bypass _CAND_CACHE for learned materials!
        out = eval_observable_episode(self.n_dim, 3, [self.retained], sample_fn, obs_rng, use_cache=False)
        g = 1 if out.certified else 0
        self.retained_utility.record(out.certified)

        if self.variant == "frozen":
            self.peak_work_mem = max(self.peak_work_mem, self._current_working_items())
            return (out, False)

        if self.variant == "pair_count":
            if g == 0:
                self.consec_fails += 1
                if self.consec_fails >= 5:
                    self._forget()
                    did_forget = True
            else:
                self.consec_fails = 0
            self.peak_work_mem = max(self.peak_work_mem, self._current_working_items())
            return (out, did_forget)

        if self.active_efail is not None:
            sl, ep_f, steps = self.active_efail
            ep_f.update(g)
            steps += 1
            if ep_f.crossed(sl.alpha_j):
                self.ledger.mark_crossed(sl)
                self._forget()
                did_forget = True
            elif steps >= 18 or ep_f.log_e < -1.5:
                self.active_efail = None
                self.consec_fails = 0
            else:
                self.active_efail = (sl, ep_f, steps)
        else:
            if g == 0:
                self.consec_fails += 1
                if self.consec_fails >= 3:
                    sl = self.ledger.allocate(f"efail_{self.forget_events}")
                    self.active_efail = (sl, OneSidedBinaryEProcess(OUTER_FAIL_P_OK, OUTER_FAIL_LAM, "below"), 0)
                    self.consec_fails = 0
            else:
                self.consec_fails = 0
        self.peak_work_mem = max(self.peak_work_mem, self._current_working_items())
        return (out, did_forget)


def run_module_4(seed_offset: int) -> None:
    print("\n" + "=" * 80)
    print(f"MODULE 4: MOTIF-BLIND TRUE FORGETTING LIFECYCLE, CAPACITY SWEEP & SIMPLEWORLD ({N_SEEDS_MAIN} seeds)")
    print("=" * 80)

    n_dim = 16
    n_eps = 120
    drift_at = 60

    # Clear all material-keyed cache entries before [4A] so cache-isolation audit is strict!
    clear_material_cache()

    print(f"\n--- [4A] Motif-Blind Lifecycle (n=16, s=4, ZERO supplied pool, ZERO teacher channel, {n_eps} eps, drift@{drift_at}) ---")
    variants = [
        ("Raw-r4 (Deep-Always)", "raw4", 0, 0),
        ("Frozen-Retention", "frozen", 1, 1),
        ("PairCount-DigNotice (OpusP2)", "pair_count", 1, 1),
        ("TrueForget-DigNotice (S54)", "true_forget", 1, 1),
        ("Archive-Leak (AuditNegCtrl)", "archive_negctrl", 2, 1),
    ]

    for regime in ("Drift (U1 -> U2 @ ep60)", "Null-Stationary (U1 fixed)"):
        is_drift = regime.startswith("Drift")
        print(f"\n  Regime: {regime}")
        hdr = (
            f"    {'Method':28s} | {'PM':>2s} {'PWf':>4s} {'DW':>2s} | "
            f"{'PreAcc%':>7s} {'PostAcc%':>8s} {'TailAcc%':>8s} | "
            f"{'PreFP':>5s} {'Det/FP':>6s} {'Delay':>5s} {'PF->U2':>6s} | {'JSON':>5s} | "
            f"{'TotCand':>8s} {'vsR4':>5s} {'dSolv120':>8s} {'PostBE':>7s}"
        )
        print(hdr)
        print("    " + "-" * (len(hdr) - 4))

        # Store per-seed cumulative Raw-r4 solve trajectories for exact measured break-even computation
        raw4_cum_solves: List[List[int]] = []
        raw4_mean_cand = 0.0

        for label, var_key, pm_val, dw_val in variants:
            pre_accs: List[float] = []
            post_accs: List[float] = []
            tail_accs: List[float] = []
            pws: List[float] = []
            pre_fp_seeds = 0
            det_count = 0
            delays: List[float] = []
            post_forget_u2 = 0
            json_pass = 0
            json_chk = 0
            tot_cs: List[float] = []
            d_solves_120: List[float] = []
            post_be_eps: List[int] = []

            for s in range(N_SEEDS_MAIN):
                trng = derive_rng(seed_offset, f"4a_tasks_{is_drift}", s)
                perm = list(range(n_dim))
                trng.shuffle(perm)
                u1_mask = (1 << perm[0]) | (1 << perm[1])
                u2_mask = (1 << perm[2]) | (1 << perm[3])
                tasks = [
                    _sample_recurring_task(n_dim, u1_mask if (not is_drift or t < drift_at) else u2_mask, trng)
                    for t in range(n_eps)
                ]
                wrng = derive_rng(seed_offset, f"4a_w_{is_drift}_{var_key}", s)
                orng = derive_rng(seed_offset, f"4a_o_{is_drift}_{var_key}", s)

                cum_s: List[int] = []
                running_ok = 0
                pre_ok = post_ok = tail_ok = 0
                c_sum = 0

                if var_key == "raw4":
                    for t, task in enumerate(tasks):
                        out = eval_inner_episode(task, 4, [], wrng, orng, use_cache=True)
                        c_sum += out.cand_evals
                        if out.true_certified:
                            running_ok += 1
                            if t < drift_at:
                                pre_ok += 1
                            else:
                                post_ok += 1
                                if t >= 85:
                                    tail_ok += 1
                        cum_s.append(running_ok)
                    raw4_cum_solves.append(cum_s)
                    pre_accs.append(pre_ok / drift_at)
                    post_accs.append(post_ok / (n_eps - drift_at))
                    tail_accs.append(tail_ok / (n_eps - 85))
                    pws.append(0.0)
                    tot_cs.append(float(c_sum))
                    d_solves_120.append(0.0)
                    continue

                obs = DigNoticeObserver(n_dim, var_key)
                had_pre_forget = False
                first_post_forget: Optional[int] = None
                retired_masks_seen: set[int] = set()
                for t, task in enumerate(tasks):
                    prev_retained_mask = obs.retained.mask if obs.retained is not None else None

                    def _sample_batch(n_s: int, _task: EpisodeTask = task, _wr: random.Random = wrng) -> SampleBatch:
                        return draw_parity_batch(_task, n_s, _wr)

                    obs_out, did_forget = obs.step(_sample_batch, orng)
                    c_sum += obs_out.cand_evals
                    is_true_cert = (
                        obs_out.certified
                        and obs_out.proposed_mask == task.target_mask
                        and obs_out.proposed_pol == task.polarity
                    )
                    if did_forget:
                        if prev_retained_mask is not None:
                            retired_masks_seen.add(prev_retained_mask)
                        # Evaluator-side full-object JSON + cache audit against U1, U2, AND all actual retired masks!
                        json_chk += 1
                        forbidden_masks = sorted({u1_mask, u2_mask} | retired_masks_seen)
                        ok_j, _ = audit_true_forgetting_state(obs, forbidden_masks, check_cand_cache=True)
                        if ok_j:
                            json_pass += 1
                        if is_drift:
                            if t < drift_at:
                                had_pre_forget = True
                            elif first_post_forget is None:
                                first_post_forget = t - drift_at
                    if is_true_cert:
                        running_ok += 1
                        if t < drift_at:
                            pre_ok += 1
                        else:
                            post_ok += 1
                            if t >= 85:
                                tail_ok += 1
                    cum_s.append(running_ok)

                pre_accs.append(pre_ok / drift_at)
                post_accs.append(post_ok / (n_eps - drift_at))
                tail_accs.append(tail_ok / (n_eps - 85))
                pws.append(float(obs.peak_work_mem))
                tot_cs.append(float(c_sum))

                # Exact measured cumulative solves vs Raw-r4 on same seed
                r4_s = raw4_cum_solves[s]
                d_solves_120.append(float(cum_s[-1] - r4_s[-1]))
                # Measured post-shift catch-up: first ep in [drift+10, 120) where post-shift cum solves >= Raw-r4 (not necessarily sustained)
                if is_drift:
                    base_self = cum_s[drift_at - 1]
                    base_r4 = r4_s[drift_at - 1]
                    for t in range(drift_at + 10, n_eps):
                        if (cum_s[t] - base_self) >= (r4_s[t] - base_r4):
                            post_be_eps.append(t - drift_at)
                            break
                    if had_pre_forget:
                        pre_fp_seeds += 1
                    if first_post_forget is not None:
                        det_count += 1
                        delays.append(float(first_post_forget))
                        if obs.retained is not None and obs.retained.mask == u2_mask:
                            post_forget_u2 += 1
                else:
                    if obs.forget_events > 0:
                        det_count += 1

            mean_c = sum(tot_cs) / len(tot_cs)
            if var_key == "raw4":
                raw4_mean_cand = mean_c
            ratio_str = f"{mean_c / raw4_mean_cand:4.2f}x" if raw4_mean_cand > 0 else "  -  "
            del_str = f"{sum(delays)/len(delays):5.1f}" if delays else "  -  "
            pfu2_str = f"{post_forget_u2:2d}/{N_SEEDS_MAIN}" if is_drift else "  n/a "
            prefp_str = f"{pre_fp_seeds:2d}/{N_SEEDS_MAIN}" if is_drift else " n/a "
            json_str = f"{json_pass}/{json_chk}" if json_chk > 0 else " n/a "
            mean_ds = sum(d_solves_120) / len(d_solves_120)
            be_str = f"{len(post_be_eps):2d}/{N_SEEDS_MAIN}" if (is_drift and var_key != "raw4") else "  n/a  "
            print(
                f"    {label:28s} | {pm_val:2d} {sum(pws)/len(pws):4.1f} {dw_val:2d} | "
                f"{sum(pre_accs)/len(pre_accs)*100:6.2f}% {sum(post_accs)/len(post_accs)*100:7.2f}% "
                f"{sum(tail_accs)/len(tail_accs)*100:7.2f}% | {prefp_str:>5s} {det_count:2d}/{N_SEEDS_MAIN:<3d} "
                f"{del_str:>5s} {pfu2_str:>6s} | {json_str:>5s} | {mean_c/1000.0:7.1f}k {ratio_str:>5s} "
                f"{mean_ds:+7.2f} {be_str:>7s}"
            )
        print(
            f"    (All methods pay identical {n_eps*(DEFAULT_ND+DEFAULT_NC)} queries over {n_eps} eps; "
            f"PWf = tracked logical working items [dig+pairs+ret+efail+arch, excl. utility/ledger]; "
            f"TotCand = candidate scoring ops; dSolv120 = mean total true solves minus Raw-r4; "
            f"PostBE = first post-shift tie/lead vs Raw-r4 at ep in [drift+10,120], not necessarily sustained.)"
        )

    # --- [4B]-(i) Motif-Blind Fixed Turan Prefix Capacity x Discovery Budget Sweep ---
    print(f"\n--- [4B]-(i) Motif-Blind Fixed Turan Prefix Capacity x Discovery Budget Sweep (n=16, s=4, r=3, {N_SEEDS_MAIN} seeds) ---")
    turan35_fns = [ParityFunction.create((1 << a) | (1 << b), n_dim) for a, b in build_turan_pairs(n_dim, 4)]
    m_sizes = (0, 1, 2, 4, 8, 16, 24, 35)

    for nd_val in (18, DEFAULT_ND):
        q_tot_ep = 30 * (nd_val + DEFAULT_NC)
        print(f"\n  Discovery Budget N_d = {nd_val} (N_c = {DEFAULT_NC}, 30 unseen eps/seed, TotalQ={q_tot_ep} for all rows; fixed/supplied dictionaries uncharged):")
        hdr = (
            f"    {'Dictionary':25s} | {'PM':>2s} {'DW':>2s} {'Cands/e':>7s} | "
            f"{'P(U in L)':>9s} {'Struct%':>7s} {'P(TC|SE)':>8s} {'P(TC|UinL)':>13s} {'P(TC|Uout)':>13s} | {'TrueCert%':>9s}"
        )
        print(hdr)
        print("    " + "-" * (len(hdr) - 4))
        for m_sz in m_sizes:
            lib_m = turan35_fns[:m_sz]
            lib_masks = {f.mask for f in lib_m}
            u_in_seeds = u_out_seeds = 0
            se_tot = tc_tot = n_tot = 0
            tc_in = n_in = tc_out = n_out = 0
            cands_e = len(get_dedup_candidates(n_dim, 3, lib_m)[0])
            for s in range(N_SEEDS_MAIN):
                trng = derive_rng(seed_offset, f"4b_sweep_{nd_val}", s)
                a, b = trng.sample(range(n_dim), 2)
                u_mask = (1 << a) | (1 << b)
                is_in = (u_mask in lib_masks)
                if is_in:
                    u_in_seeds += 1
                else:
                    u_out_seeds += 1
                tasks = [_sample_recurring_task(n_dim, u_mask, trng) for _ in range(30)]
                wrng = derive_rng(seed_offset, f"4b_w_{nd_val}_{m_sz}", s)
                orng = derive_rng(seed_offset, f"4b_o_{nd_val}_{m_sz}", s)
                for task in tasks:
                    out = eval_inner_episode(task, 3, lib_m, wrng, orng, n_d=nd_val, n_c=DEFAULT_NC)
                    n_tot += 1
                    if out.struct_expr:
                        se_tot += 1
                    if out.true_certified:
                        tc_tot += 1
                    if is_in:
                        n_in += 1
                        if out.true_certified:
                            tc_in += 1
                    else:
                        n_out += 1
                        if out.true_certified:
                            tc_out += 1
            cond_se = f"{tc_tot/se_tot*100:6.2f}%" if se_tot > 0 else "   n/a "
            cond_in = f"{tc_in/n_in*100:5.2f}% (n={u_in_seeds:2d})" if u_in_seeds > 0 else "     n/a     "
            cond_out = f"{tc_out/n_out*100:5.2f}% (n={u_out_seeds:2d})" if u_out_seeds > 0 else "     n/a     "
            print(
                f"    {f'Fixed-Turan M={m_sz:2d}':25s} | {m_sz:2d} {m_sz:2d} {cands_e:7d} | "
                f"{u_in_seeds/N_SEEDS_MAIN*100:8.2f}% {se_tot/n_tot*100:6.2f}% {cond_se:>8s} "
                f"{cond_in:>13s} {cond_out:>13s} | {tc_tot/n_tot*100:8.2f}%"
            )
        # Reference rows: Raw-r4 (Deep) and Oracle-K1 (U* supplied, acquisition excluded!)
        for ref_label, ref_r, ref_oracle, pm_r, dw_r in (
            ("Raw-r4 (Deep, M=0)", 4, False, 0, 0),
            ("Oracle-K1 (U* supplied)", 3, True, 1, 1),
        ):
            se_tot = tc_tot = n_tot = 0
            cands_e = 0
            for s in range(N_SEEDS_MAIN):
                trng = derive_rng(seed_offset, f"4b_sweep_{nd_val}", s)
                a, b = trng.sample(range(n_dim), 2)
                u_mask = (1 << a) | (1 << b)
                mats = [ParityFunction.create(u_mask, n_dim)] if ref_oracle else []
                tasks = [_sample_recurring_task(n_dim, u_mask, trng) for _ in range(30)]
                wrng = derive_rng(seed_offset, f"4b_w_{nd_val}_{ref_label}", s)
                orng = derive_rng(seed_offset, f"4b_o_{nd_val}_{ref_label}", s)
                for task in tasks:
                    out = eval_inner_episode(task, ref_r, mats, wrng, orng, n_d=nd_val, n_c=DEFAULT_NC)
                    cands_e = out.cand_evals
                    n_tot += 1
                    if out.struct_expr:
                        se_tot += 1
                    if out.true_certified:
                        tc_tot += 1
            cond_se = f"{tc_tot/se_tot*100:6.2f}%" if se_tot > 0 else "   n/a "
            pin_str = "100.00%" if ref_oracle else "   n/a "
            cin_str = f"{tc_tot/n_tot*100:5.2f}% (n=30)" if ref_oracle else "     n/a     "
            print(
                f"    {ref_label:25s} | {pm_r:2d} {dw_r:2d} {cands_e:7d} | "
                f"{pin_str:>9s} {se_tot/n_tot*100:6.2f}% {cond_se:>8s} "
                f"{cin_str:>13s} {'     n/a     ':>13s} | {tc_tot/n_tot*100:8.2f}%"
            )

    # --- [4B]-(ii) SimpleWorld (s=2 <= r=3) ---
    print(f"\n--- [4B]-(ii) SimpleWorld Control (n=16, s=2 <= r=3, 30 eps/seed, {N_SEEDS_MAIN} seeds) ---")
    c16_fns = [ParityFunction.create((1 << a) | (1 << b), n_dim) for a, b in build_cycle_pairs(n_dim)]
    disj4_fns = [ParityFunction.create((1 << (2 * i)) | (1 << (2 * i + 1)), n_dim) for i in range(4)]
    sw_arms = [
        ("Raw-r3 (K=0, minimal)", 0, 0, 0, 3, []),
        ("Carry-K1 (1 material)", 1, 1, 1, 3, [c16_fns[0]]),
        ("Carry-M4 (4 materials)", 4, 4, 4, 3, disj4_fns),
        ("Carry-M16 (16 materials)", 16, 16, 16, 3, c16_fns),
        ("Raw-r4 (Deep, K=0)", 0, 0, 0, 4, []),
    ]
    sw_metrics = {nm: _new_arm_metrics(nm, pm, pw, dw) for nm, pm, pw, dw, _, _ in sw_arms}
    for s in range(N_SEEDS_MAIN):
        trng = derive_rng(seed_offset, "4b_simpleworld", s)
        sw_tasks = [
            EpisodeTask(n_dim=n_dim, target_mask=mask_from_vars(trng.sample(range(n_dim), 2)),
                        polarity=trng.randint(0, 1), eta=DEFAULT_ETA)
            for _ in range(30)
        ]
        for nm, _, _, _, ar, mats in sw_arms:
            _evaluate_arm_on_test(
                sw_metrics[nm], sw_tasks, ar, mats,
                derive_rng(seed_offset, f"4b_sw_w_{nm}", s),
                derive_rng(seed_offset, f"4b_sw_o_{nm}", s),
                pre_q=0, pre_cand=0, sel_cert=False,
            )
    _print_arm_table("[4B]-(ii) SimpleWorld (s=2 <= r=3; supplied materials, uncharged monitoring):", [sw_metrics[nm] for nm, _, _, _, _, _ in sw_arms])


# =============================================================================
# MAIN ENTRYPOINT & STRICT CLI RESERVATION GUARDS
# =============================================================================

def parse_cli(argv: Sequence[str]) -> Tuple[int, str, str]:
    parser = argparse.ArgumentParser(description="Study 54: Learning Inference Materials (Small-World Probe)")
    parser.add_argument("--seed-offset", type=int, default=None, help="DEV seed offset (540000 forbidden without --held-out)")
    parser.add_argument("--held-out", action="store_true", help="Run ONE-SHOT frozen held-out seed offset 540000 (requires --module all)")
    parser.add_argument("--module", choices=("all", "1", "2", "3", "4"), default="all", help="Module selector (default: all)")
    args = parser.parse_args(argv)

    if args.held_out and args.seed_offset is not None:
        sys.stderr.write("ERROR: --held-out cannot be combined with --seed-offset.\n")
        sys.exit(2)
    if args.held_out and args.module != "all":
        sys.stderr.write("ERROR: --held-out requires --module all (partial held-out runs forbidden).\n")
        sys.exit(2)
    if (not args.held_out) and args.seed_offset == HELD_OUT_OFFSET:
        sys.stderr.write(
            f"ERROR: --seed-offset {HELD_OUT_OFFSET} is reserved for --held-out ONE-SHOT execution.\n"
        )
        sys.exit(2)

    if args.held_out:
        return (HELD_OUT_OFFSET, "HELD-OUT", args.module)
    offset = 0 if args.seed_offset is None else args.seed_offset
    return (offset, "DEV", args.module)


def main(argv: Optional[Sequence[str]] = None) -> int:
    t_start = time.perf_counter()
    offset, mode, mod = parse_cli(sys.argv[1:] if argv is None else argv)

    print("STUDY 54: LEARNING INFERENCE MATERIALS (SMALL-WORLD PRINCIPLE PROBE)")
    print(f"Python: {sys.version.split()[0]} | Mode: {mode} | SeedOffset: {offset} | Module: {mod}")
    print(f"Script SHA-256: {self_sha256()}")
    print(
        f"Preregistered Constants: inner_alpha={INNER_ALPHA}, inner_lam={INNER_LAM}, "
        f"N_d={DEFAULT_ND}, N_c={DEFAULT_NC}, eta={DEFAULT_ETA} | "
        f"outer_alpha={OUTER_ALPHA_TOTAL}, diff_lam={OUTER_DIFF_LAM}, "
        f"fail_p_ok={OUTER_FAIL_P_OK}, fail_lam={OUTER_FAIL_LAM} | "
        f"seeds_main={N_SEEDS_MAIN}, seeds_null={N_SEEDS_NULL}, seeds_e2e_null={N_SEEDS_E2E_NULL}"
    )

    if mod in ("all", "1"):
        run_module_1(offset)
    if mod in ("all", "2"):
        run_module_2(offset)
    if mod in ("all", "3"):
        run_module_3(offset)
    if mod in ("all", "4"):
        run_module_4(offset)

    elapsed = time.perf_counter() - t_start
    print("\n" + "=" * 80)
    print(f"STUDY 54 COMPLETE | Mode={mode} | SeedOffset={offset} | Elapsed={elapsed:.2f}s")
    print("=" * 80)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
