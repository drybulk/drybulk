#!/usr/bin/env python3
"""
Study 53: Discovering Support Relations — Self-Applicable Support & Scope Discovery,
Time-Consistent Endpoint Dynamic Belief Tracks, and Provenance-Guarded Evidence Fusion.

Pure Python 3.12 standard library only (zero external dependencies).
CLI reserves offset 530000 for --held-out and prints full artifact provenance;
one-shot execution discipline is enforced operationally via external freeze-and-log receipt.
"""
from __future__ import annotations

import argparse
from array import array
from collections import defaultdict
from fractions import Fraction as F
import hashlib
import itertools
import math
import random
import sys
import time
from typing import Any, Callable, Dict, FrozenSet, Iterable, Iterator, List, Optional, Sequence, Set, Tuple

HELD_OUT_OFFSET = 530000

# Declared uniform grids (true world noise/drift are OFF-GRID!)
ETA_GRID: Tuple[float, ...] = (0.01, 0.04, 0.11, 0.22, 0.35)
DRIFT_GRID: Tuple[float, ...] = (0.0, 0.006, 0.03)
RHO_GRID: Tuple[float, ...] = (0.55, 0.70, 0.85, 0.95)
BET_LAMBDAS: Tuple[float, ...] = (0.05, 0.15, 0.30, 0.50, 0.70, 0.85)
DEFAULT_P_REENTER: float = 0.005
MAX_TIME_BITS: int = 31


# =============================================================================
# 0. DETERMINISTIC SEEDING, NUMERICS, EQUIVARIANCE & REPORTING UTILITIES
# =============================================================================

def make_seed(seed_offset: int, *tags: Any) -> int:
    key = "|".join([str(seed_offset)] + [str(t) for t in tags]).encode("utf-8")
    return int.from_bytes(hashlib.sha256(key).digest()[:8], "big")


def logsumexp(vals: Sequence[float]) -> float:
    m = max(vals)
    return -math.inf if m == -math.inf else m + math.log(math.fsum(sorted(math.exp(v - m) for v in vals)))


def _mat_mul(A: List[List[float]], B: List[List[float]]) -> List[List[float]]:
    n = len(A)
    return [[math.fsum(A[i][k] * B[k][j] for k in range(n)) for j in range(n)] for i in range(n)]


def wilson_ci(k: int, n: int, z: float = 1.959963984540054) -> Tuple[float, float]:
    if n <= 0:
        return (0.0, 1.0)
    kf, nf = float(k), float(n)
    p = kf / nf
    z2 = z * z
    denom = 1.0 + z2 / nf
    center = (p + z2 / (2.0 * nf)) / denom
    half = (z / denom) * math.sqrt(max(0.0, (p * (1.0 - p) + z2 / (4.0 * nf)) / nf))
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
    if len(xs) != len(ys):
        raise ValueError(f"paired_diff_se length mismatch: {len(xs)} != {len(ys)}")
    return mean_se([x - y for x, y in zip(xs, ys)])


def depolarize_sample(rng: random.Random, truth: int, M: int, eta: float) -> int:
    if eta <= 0.0 or rng.random() >= eta:
        return truth
    r = rng.randrange(M - 1)
    return r if r < truth else r + 1


def argmax_equivariant(
    scores: Sequence[float], rng_tie: Optional[random.Random] = None, tol: float = 1e-12
) -> Optional[int]:
    """Label-equivariant argmax: returns None on tie if rng_tie is None, else uniform choice."""
    if not scores:
        return None
    mx = max(scores)
    best = [i for i, v in enumerate(scores) if mx - v <= tol]
    if len(best) == 1:
        return best[0]
    return rng_tie.choice(best) if rng_tie is not None else None


def log_beta_binom_marginal(k: int, n: int, a: float = 1.0, b: float = 1.0) -> float:
    return (
        math.lgamma(a + k) + math.lgamma(b + n - k) - math.lgamma(a + b + n)
        - (math.lgamma(a) + math.lgamma(b) - math.lgamma(a + b))
    )


_LOG_N_BET_LAMBDAS: float = math.log(len(BET_LAMBDAS))


def _as_finite_float(val: Any, msg: str) -> float:
    """Validate int/float (excluding bool), catching OverflowError on huge ints and returning a finite float64."""
    if not isinstance(val, (int, float)) or isinstance(val, bool):
        raise ValueError(msg)
    try:
        fv = float(val)
    except OverflowError as exc:
        raise ValueError(msg) from exc
    if not math.isfinite(fv):
        raise ValueError(msg)
    return fv


def _eproc_step_log(log_e_vec: List[float], x: float) -> float:
    """Update log-domain mixture betting e-process vector; valid whenever E[x | F_{t-1}] <= 0 and 1 + lam * x >= 0 for all lam in BET_LAMBDAS."""
    for i, lam in enumerate(BET_LAMBDAS):
        if log_e_vec[i] == -math.inf:
            continue
        fac = 1.0 + lam * x
        if fac <= 0.0:
            log_e_vec[i] = -math.inf
        else:
            log_e_vec[i] += math.log(fac)
    lse = logsumexp(log_e_vec)
    return -math.inf if lse == -math.inf else (lse - _LOG_N_BET_LAMBDAS)


def _safe_exp(log_v: float) -> float:
    """Convert log e-value to float64 display value without OverflowError (intentionally displays math.inf for log_v >= 709.0; log_e_* fields are authoritative and this display cutoff never affects certification decisions)."""
    if log_v == -math.inf:
        return 0.0
    if log_v >= 709.0:
        return math.inf
    return math.exp(log_v)


def _classify_trigger_outcome(adapted_full: bool, adapted_scope_only: bool) -> Optional[str]:
    """Terminal per-trigger outcome precedence: FULL replacement supersedes SCOPE-only when both fire on one trigger."""
    if adapted_full:
        return "FULL"
    if adapted_scope_only:
        return "SCOPE"
    return None


def _route_4b_trigger_outcome(
    st_name: str,
    step: int,
    t_chg1: int,
    t_chg2: int,
    adapted_full: bool,
    adapted_scope_only: bool,
) -> Optional[str]:
    """Route terminal per-trigger outcome by regime FIRST so null recoveries NEVER leak into C2_Full/Sc."""
    trig_out = _classify_trigger_outcome(adapted_full, adapted_scope_only)
    if trig_out is None:
        return None
    if st_name in ("Null_Stationary", "Null_ParentDrift"):
        return "NULL_FULL" if trig_out == "FULL" else "NULL_SCOPE"
    if st_name == "Global_Rebirth_3Stg":
        if t_chg1 <= step < t_chg2:
            return "C2_FULL" if trig_out == "FULL" else "C2_SCOPE"
        if step >= t_chg2:
            return "C3_FULL" if trig_out == "FULL" else "C3_SCOPE"
        return None
    if step >= t_chg1:
        return "C2_FULL" if trig_out == "FULL" else "C2_SCOPE"
    return None


def _reserve_fresh_batch(
    fresh_pool: Sequence[int], pool_ptr: int, n: int, used_fresh_ids: Set[int]
) -> Tuple[List[int], int, bool]:
    """
    Fail-closed fresh-pool reservation with ZERO unit recycling.
    Returns (batch, new_pool_ptr, batch_denied). batch_denied=True means THIS requested batch of size n
    did not fit in the remaining pool; smaller subsequent batches can still succeed without recycling.
    """
    if pool_ptr + n > len(fresh_pool):
        return [], pool_ptr, True
    out = list(fresh_pool[pool_ptr : pool_ptr + n])
    for uid in out:
        if uid in used_fresh_ids:
            raise RuntimeError(f"Fresh unit {uid} recycled!")
        used_fresh_ids.add(uid)
    return out, pool_ptr + n, False


def _classify_4b_trigger(
    st_name: str, step: int, t_chg1: int, t_chg2: int, had_active_edge: bool
) -> str:
    """
    Classify a [4B] controller trigger explicitly by active-edge vs inactive-reacquisition status:
      - Inactive edge -> "INACTIVE_REACQ" (counted in ReacqT, NEVER in S2_ActDet/ActPreT)
      - Active edge in null regime or step < t_chg1 -> "ACTIVE_PRE_OR_NULL" (ActFTrig / ActPreT)
      - Active edge post-change -> "ACTIVE_DET1" or "ACTIVE_DET2" (S2_ActDet / S3_ActDet)
    """
    if not had_active_edge:
        return "INACTIVE_REACQ"
    if st_name in ("Null_Stationary", "Null_ParentDrift") or step < t_chg1:
        return "ACTIVE_PRE_OR_NULL"
    if st_name == "Global_Rebirth_3Stg":
        return "ACTIVE_DET1" if step < t_chg2 else "ACTIVE_DET2"
    return "ACTIVE_DET1"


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


def nll_brier_multiclass(probs: Sequence[float], truth: int) -> Tuple[float, float]:
    p_t = max(1e-15, min(1.0, probs[truth]))
    return -math.log(p_t), math.fsum((p - (1.0 if c == truth else 0.0)) ** 2 for c, p in enumerate(probs))


# =============================================================================
# 1. UNIFIED EVIDENCE CORE (REPLACING STUDY 52 DAG MANAGER): DynamicBeliefTrack & RelationalEvidenceObserver
# =============================================================================

_BINARY_POWER_TABLES: Dict[
    Tuple[int, Tuple[float, ...], float],
    Tuple[List[List[List[float]]], List[List[List[float]]], List[List[List[float]]]],
] = {}


def _mat_add(X: List[List[float]], Y: List[List[float]]) -> List[List[float]]:
    n = len(X)
    return [[X[i][j] + Y[i][j] for j in range(n)] for i in range(n)]


def _get_binary_powers(
    M: int, drift_grid: Tuple[float, ...], p_reenter: float
) -> Tuple[List[List[List[float]]], List[List[List[float]]], List[List[List[float]]]]:
    """Shared O(1) constant table of binary powers {T^{2^k}, A^{2^k}, D_{2^k} = T^{2^k} - A^{2^k}}_{k=0..MAX_TIME_BITS-1}."""
    key = (M, drift_grid, p_reenter)
    if key in _BINARY_POWER_TABLES:
        return _BINARY_POWER_TABLES[key]
    D = len(drift_grid)
    T = [[1.0 if D == 1 else (1.0 - p_reenter if i == j else p_reenter / (D - 1)) for j in range(D)] for i in range(D)]
    A = [[T[i][j] * (1.0 - drift_grid[j] * M / (M - 1)) for j in range(D)] for i in range(D)]
    Diff = [[T[i][j] * (drift_grid[j] * M / (M - 1)) for j in range(D)] for i in range(D)]
    T_pows, A_pows, D_pows = [T], [A], [Diff]
    for _ in range(1, MAX_TIME_BITS):
        Tp, Ap, Dp = T_pows[-1], A_pows[-1], D_pows[-1]
        T_pows.append(_mat_mul(Tp, Tp))
        A_pows.append(_mat_mul(Ap, Ap))
        # Exact subtraction-free identity: T^2 - A^2 = T(T - A) + (T - A)A (strictly nonnegative when A >= 0!)
        D_pows.append(_mat_add(_mat_mul(Tp, Dp), _mat_mul(Dp, Ap)))
    _BINARY_POWER_TABLES[key] = (T_pows, A_pows, D_pows)
    return T_pows, A_pows, D_pows


class DynamicBeliefTrack:
    """
    Compact flat-array('d') log-space integer-tick joint (mode, label) HMM filter over
    DRIFT_GRID x ETA_GRID with lazy per-(unit, ctx) allocation and shared O(1) binary powers.
      - Supported float64 domain: float64-representable int M >= 2, eta in [1e-12, 1 - 1e-12] (with eta/(M-1) >= 1e-15),
        non-oscillatory depolarizing drift g in {0} U [1e-12, (M-1)/M],
        p_reenter in {0, 1} U [1e-12, 1 - 1e-12] (with p_reenter/(D-1) >= 1e-15 when D > 1 and p_reenter > 0),
        and integer physical ticks with 0 <= dt < 2^31.
      - Across the entire supported domain, the binary-power table and (T_dt, A_dt, D_dt = T_dt - A_dt)
        coefficient composition are strictly nonnegative, subtraction-free linear float64 matrix operations,
        while belief-state propagation operates in log space (no 1e-300 floor in dynamic_log_likelihood_at,
        no static underflow, and no linear s/M + d cancellation). Evaluates the exact mathematical forward
        identity (Thm 53.1(a)) in IEEE-754 float64 precision.
    """

    def __init__(
        self,
        M: int,
        eta_grid: Tuple[float, ...] = ETA_GRID,
        drift_grid: Tuple[float, ...] = DRIFT_GRID,
        p_reenter: float = DEFAULT_P_REENTER,
    ) -> None:
        if not isinstance(M, int) or isinstance(M, bool) or M < 2:
            raise ValueError(f"Cardinality M must be an int >= 2, got {M!r}")
        _as_finite_float(M, f"Cardinality M must be float64-representable int >= 2, got {M!r}")
        if not eta_grid or not drift_grid:
            raise ValueError("Require non-empty eta_grid and drift_grid")
        for eta in eta_grid:
            ef = _as_finite_float(eta, f"All eta_grid entries must be finite in [1e-12, 1-1e-12], got {eta!r}")
            if not (1e-12 <= ef <= 1.0 - 1e-12 and (ef / (M - 1)) >= 1e-15):
                raise ValueError(f"All eta_grid entries must lie in supported float64 domain [1e-12, 1-1e-12], got {eta!r}")
        for g in drift_grid:
            gf = _as_finite_float(g, f"All drift_grid entries must be finite in {{0}} U [1e-12, (M-1)/M], got {g!r}")
            if not (gf == 0.0 or (1e-12 <= gf and (1.0 - gf * M / (M - 1)) >= 0.0)):
                raise ValueError(f"All drift_grid entries must be non-oscillatory in {{0}} U [1e-12, (M-1)/M], got {g!r}")
        pf = _as_finite_float(p_reenter, f"p_reenter must be finite in {{0, 1}} U [1e-12, 1-1e-12], got {p_reenter!r}")
        D_len = len(drift_grid)
        if not (pf == 0.0 or pf == 1.0 or (1e-12 <= pf <= 1.0 - 1e-12)):
            raise ValueError(f"p_reenter must lie in supported float64 domain {{0, 1}} U [1e-12, 1-1e-12], got {p_reenter!r}")
        if D_len > 1 and pf > 0.0 and (pf / (D_len - 1)) < 1e-15:
            raise ValueError(f"p_reenter/(D-1) must be >= 1e-15 when D > 1 and p_reenter > 0, got {p_reenter!r}")
        self.M = M
        self.eta_grid = tuple(float(e) for e in eta_grid)
        self.drift_grid = tuple(float(g) for g in drift_grid)
        self.p_reenter = pf
        self.D = D_len
        self.E = len(self.eta_grid)
        self._log_hit = tuple(math.log(1.0 - e) for e in self.eta_grid)
        self._log_miss = tuple(math.log(e / (M - 1)) for e in self.eta_grid)
        _get_binary_powers(M, self.drift_grid, self.p_reenter)
        # Lazy map (u, w) -> [last_t, array('d', log_ev[E]), array('d', log_alpha[E*D*M]), n_obs, last_ev_id (Optional[int])]
        self._tracks: Dict[Tuple[int, int], List[Any]] = {}

    @staticmethod
    def _check_tick(t: int) -> None:
        if not isinstance(t, int) or isinstance(t, bool) or t < 0:
            raise ValueError(f"Physical tick must be non-negative int, got {t!r}")

    @staticmethod
    def _check_context_w(w: Any) -> int:
        if not isinstance(w, int) or isinstance(w, bool):
            raise ValueError(f"Context w must be an int (not bool/float), got {w!r}")
        return w

    @staticmethod
    def _check_label(y: Any, M: int) -> int:
        if not isinstance(y, int) or isinstance(y, bool) or not (0 <= y < M):
            raise ValueError(f"Label y={y!r} must be an int in [0, {M})")
        return y

    @staticmethod
    def _check_ev_id(ev_id: Any) -> Optional[int]:
        if ev_id is None:
            return None
        if not isinstance(ev_id, int) or isinstance(ev_id, bool):
            raise ValueError(f"ev_id must be an int or None (not bool/float), got {ev_id!r}")
        return ev_id

    def clear_context(self, w: int) -> None:
        """Delete tracked observations ONLY for context w without disturbing other contexts."""
        w = self._check_context_w(w)
        for k in [k for k in self._tracks if k[1] == w]:
            del self._tracks[k]

    def _preflight_observe(self, u: int, y: int, t_now: int, w: int = 0, ev_id: Optional[int] = None) -> bool:
        """Validate observe inputs and elapsed dt without mutating state; returns False iff stale ev_id no-op."""
        self._check_tick(t_now)
        w = self._check_context_w(w)
        self._check_label(y, self.M)
        ev_id = self._check_ev_id(ev_id)
        tr = self._tracks.get((u, w))
        if tr is None:
            return True
        if ev_id is not None and tr[4] is not None and ev_id <= tr[4]:
            return False
        dt = t_now - tr[0]
        if dt < 0:
            raise ValueError(f"Backwards physical time: {t_now} < {tr[0]}")
        if dt >= (1 << MAX_TIME_BITS):
            raise ValueError(f"Invalid integer time delta dt={dt!r} (supported: 0 <= dt < 2^{MAX_TIME_BITS})")
        return True

    def _step_log(self, log_flat: array, dt: int) -> array:
        # Note: dt is each track's elapsed gap (t_now - last_obs_t); multiple legal advance_clock steps can exceed 2^MAX_TIME_BITS - 1.
        if not isinstance(dt, int) or isinstance(dt, bool) or dt < 0 or dt >= (1 << MAX_TIME_BITS):
            raise ValueError(f"Invalid integer time delta dt={dt!r} (supported: 0 <= dt < 2^{MAX_TIME_BITS})")
        E, D, M = self.E, self.D, self.M
        DM = D * M
        if dt == 0 or (D == 1 and self.drift_grid[0] == 0.0):
            return array("d", log_flat)
        T_pows, A_pows, D_pows = _get_binary_powers(M, self.drift_grid, self.p_reenter)
        T_dt = [[1.0 if i == j else 0.0 for j in range(D)] for i in range(D)]
        A_dt = [[1.0 if i == j else 0.0 for j in range(D)] for i in range(D)]
        D_dt = [[0.0 for _ in range(D)] for _ in range(D)]
        rem, bit = dt, 0
        while rem > 0:
            if rem & 1:
                Tk, Ak, Dk = T_pows[bit], A_pows[bit], D_pows[bit]
                D_dt = _mat_add(_mat_mul(T_dt, Dk), _mat_mul(D_dt, Ak))
                T_dt = _mat_mul(T_dt, Tk)
                A_dt = _mat_mul(A_dt, Ak)
            rem >>= 1
            bit += 1
        out = array("d", [-math.inf] * (E * DM))
        log_M = math.log(M)
        # Subtraction-free nonnegative log-space step: alpha_new[j,c] = sum_i alpha[i,c]*A_dt[i,j] + sum_i s[i]*(D_dt[i,j]/M)
        log_A = [[math.log(A_dt[i][j]) if A_dt[i][j] > 0.0 else -math.inf for j in range(D)] for i in range(D)]
        log_B = [[(math.log(D_dt[i][j]) - log_M) if D_dt[i][j] > 0.0 else -math.inf for j in range(D)] for i in range(D)]
        for e in range(E):
            base = e * DM
            log_s = [
                logsumexp([log_flat[base + i * M + c] for c in range(M) if log_flat[base + i * M + c] > -math.inf])
                if any(log_flat[base + i * M + c] > -math.inf for c in range(M))
                else -math.inf
                for i in range(D)
            ]
            for j in range(D):
                mix_terms = [log_s[i] + log_B[i][j] for i in range(D) if log_s[i] > -math.inf and log_B[i][j] > -math.inf]
                for c in range(M):
                    terms = list(mix_terms)
                    for i in range(D):
                        lp = log_flat[base + i * M + c]
                        if lp > -math.inf and log_A[i][j] > -math.inf:
                            terms.append(lp + log_A[i][j])
                    out[base + j * M + c] = logsumexp(terms) if terms else -math.inf
            lse = logsumexp(out[base : base + DM])
            if math.isfinite(lse):
                for idx in range(base, base + DM):
                    if out[idx] > -math.inf:
                        out[idx] -= lse
        return out

    def observe(self, u: int, y: int, t_now: int, w: int = 0, ev_id: Optional[int] = None) -> bool:
        if not self._preflight_observe(u, y, t_now, w, ev_id):
            return False
        w = self._check_context_w(w)
        y = self._check_label(y, self.M)
        ev_id = self._check_ev_id(ev_id)
        key = (u, w)
        tr = self._tracks.get(key)
        DM = self.D * self.M
        if tr is None:
            base_log_ev = array("d", [0.0] * self.E)
            stepped = array("d", [-math.log(DM)] * (self.E * DM))
            prev_n, prev_ev = 0, None
        else:
            dt = t_now - tr[0]
            base_log_ev = array("d", tr[1])
            stepped = tr[2] if dt == 0 else self._step_log(tr[2], dt)
            prev_n, prev_ev = tr[3], tr[4]
        M, D = self.M, self.D
        new_log_flat = array("d", [-math.inf] * (self.E * DM))
        for e in range(self.E):
            lh, lm = self._log_hit[e], self._log_miss[e]
            base = e * DM
            block = [-math.inf] * DM
            for m in range(D):
                off = m * M
                for c in range(M):
                    prev_lp = stepped[base + off + c]
                    if prev_lp > -math.inf:
                        block[off + c] = prev_lp + (lh if c == y else lm)
            lse = logsumexp(block)
            if not math.isfinite(lse):
                raise RuntimeError(f"Zero-likelihood observation encountered for eta={self.eta_grid[e]!r}, y={y!r}")
            base_log_ev[e] += lse
            for idx_l, lp in enumerate(block):
                new_log_flat[base + idx_l] = (lp - lse) if lp > -math.inf else -math.inf
        self._tracks[key] = [t_now, base_log_ev, new_log_flat, prev_n + 1, ev_id if ev_id is not None else prev_ev]
        return True

    def has_obs(self, u: int, w: int = 0) -> bool:
        w = self._check_context_w(w)
        return (u, w) in self._tracks

    def n_obs(self, u: int, w: int = 0) -> int:
        w = self._check_context_w(w)
        tr = self._tracks.get((u, w))
        return tr[3] if tr is not None else 0

    def last_obs_time(self, u: int, w: int = 0) -> Optional[int]:
        w = self._check_context_w(w)
        tr = self._tracks.get((u, w))
        return tr[0] if tr is not None else None

    def _flat_at(self, tr: List[Any], t_now: int) -> array:
        self._check_tick(t_now)
        dt = t_now - tr[0]
        if dt < 0:
            raise ValueError(f"Forecast backwards: {t_now} < {tr[0]}")
        return tr[2] if dt == 0 else self._step_log(tr[2], dt)

    def posterior_at(self, u: int, t_now: int, w: int = 0) -> List[float]:
        self._check_tick(t_now)
        w = self._check_context_w(w)
        tr = self._tracks.get((u, w))
        if tr is None:
            return [1.0 / self.M] * self.M
        log_flat = self._flat_at(tr, t_now)
        lse_e = logsumexp(tr[1])
        log_w_eta = [v - lse_e for v in tr[1]]
        DM, M, D = self.D * self.M, self.M, self.D
        log_out = []
        for c in range(M):
            terms = [
                log_w_eta[e] + log_flat[e * DM + m * M + c]
                for e in range(self.E)
                for m in range(D)
                if log_flat[e * DM + m * M + c] > -math.inf
            ]
            log_out.append(logsumexp(terms) if terms else -math.inf)
        lse_c = logsumexp(log_out)
        if not math.isfinite(lse_c):
            return [1.0 / M] * M
        return [math.exp(v - lse_c) if v > -math.inf else 0.0 for v in log_out]

    def predictive_next_obs_at(self, u: int, t_now: int, w: int = 0) -> List[float]:
        self._check_tick(t_now)
        w = self._check_context_w(w)
        tr = self._tracks.get((u, w))
        if tr is None:
            return [1.0 / self.M] * self.M
        log_flat = self._flat_at(tr, t_now)
        lse_e = logsumexp(tr[1])
        w_eta = [math.exp(v - lse_e) for v in tr[1]]
        DM, M, D = self.D * self.M, self.M, self.D
        out = [0.0] * M
        for e, eta in enumerate(self.eta_grid):
            we, base = w_eta[e], e * DM
            p_hit, p_miss = 1.0 - eta, eta / (M - 1)
            pz = []
            for c in range(M):
                terms = [log_flat[base + m * M + c] for m in range(D) if log_flat[base + m * M + c] > -math.inf]
                pz.append(math.exp(logsumexp(terms)) if terms else 0.0)
            for y in range(M):
                out[y] += we * (pz[y] * p_hit + (1.0 - pz[y]) * p_miss)
        s = math.fsum(out)
        return [v / s for v in out] if s > 0.0 else [1.0 / M] * M

    def dynamic_log_likelihood_at(self, u: int, t_now: int, w: int = 0) -> List[List[float]]:
        """Theorem 53.1(a): log P_dyn(D_{u,w} | z_now=c, eta) = log_ev[e] + log(M) + log P_dyn(z_now=c | D, eta) (no 1e-300 floor)."""
        self._check_tick(t_now)
        w = self._check_context_w(w)
        tr = self._tracks.get((u, w))
        if tr is None:
            return [[0.0] * self.M for _ in range(self.E)]
        log_flat = self._flat_at(tr, t_now)
        DM, M, D, log_M = self.D * self.M, self.M, self.D, math.log(self.M)
        res = []
        for e in range(self.E):
            row = []
            for c in range(M):
                terms = [log_flat[e * DM + m * M + c] for m in range(D) if log_flat[e * DM + m * M + c] > -math.inf]
                row.append(tr[1][e] + log_M + logsumexp(terms) if terms else -math.inf)
            res.append(row)
        return res

    def clone(self) -> "DynamicBeliefTrack":
        cp = DynamicBeliefTrack(self.M, self.eta_grid, self.drift_grid, self.p_reenter)
        cp._tracks = {k: [v[0], array("d", v[1]), array("d", v[2]), v[3], v[4]] for k, v in self._tracks.items()}
        return cp


class RelationalEvidenceObserver:
    """
    Self-Applicable Relational Evidence Observer (replaces Study 52's DAG invalidation manager,
    _tcache, stat_contaminated, and direct-first precedence with bound certificate contracts).
    Four contracts strictly separated:
      (1) Proposal heuristic (L1 world / L2 support scope, strictly snapshot-aligned),
      (2) Bound frozen-object anytime certification (E_min, E_diff, E_fail, E_dep/E_eq; alpha_j = alpha/(j(j+1))),
      (3) Monitoring (block_tracks HMM triggers separated from cal_counts via update_calibration/update_monitor),
      (4) Observed-agreement provenance-guarded fusion heuristic (deterministic fail-closed scope & equiv-gated pooling).
    """

    def __init__(
        self,
        n_units: int,
        alpha_lifetime: float = 0.05,
        eta_grid: Tuple[float, ...] = ETA_GRID,
        drift_grid: Tuple[float, ...] = DRIFT_GRID,
        p_reenter: float = DEFAULT_P_REENTER,
    ) -> None:
        af = _as_finite_float(alpha_lifetime, f"alpha_lifetime must be finite in [1e-12, 1), got {alpha_lifetime!r}")
        if not (1e-12 <= af < 1.0):
            raise ValueError(f"alpha_lifetime must be finite in [1e-12, 1), got {alpha_lifetime!r}")
        # Validate binary (M=2) support/monitor track compatibility up front so install_edge/observe cannot fail mid-commit!
        probe_bin = DynamicBeliefTrack(2, eta_grid, drift_grid, p_reenter)
        self.n_units = n_units
        self._alpha_lifetime: float = af
        self.eta_grid = probe_bin.eta_grid
        self.drift_grid = probe_bin.drift_grid
        self.p_reenter = probe_bin.p_reenter
        self.phys_clock: int = 0
        self.relations: Dict[int, DynamicBeliefTrack] = {}
        self.rel_meta: Dict[int, Dict[str, Any]] = {}
        self.edges: Dict[int, Dict[str, Any]] = {}
        self._next_rid: int = 0
        self._next_eid: int = 0
        self._aligned_snaps: Dict[Tuple[int, int, int], Dict[int, List[float]]] = {}
        self.dep_links: Set[FrozenSet[int]] = set()
        self.equiv_checked: Set[FrozenSet[int]] = set()
        self._fusion_rev: Dict[Tuple[int, int], int] = {}
        self._revoked_slots: Set[int] = set()
        self._issued_certs: Dict[int, Dict[str, Any]] = {}
        self._transferred_eids: Set[int] = set()
        self._ledger: List[int] = [id(self), 0]  # [owner_obj_id, monotone_slot_count]
        self._struct_rev: int = 0

    @staticmethod
    def _check_context_w(w: Any) -> int:
        return DynamicBeliefTrack._check_context_w(w)

    @staticmethod
    def merge_selection_footprint(proposal: Dict[str, Any], extra_units: Iterable[int]) -> Dict[str, Any]:
        """Merge outer multi-proposal selection footprint into proposal['discovery_units'] while preserving fit_units."""
        return {
            **proposal,
            "discovery_units": frozenset(proposal.get("discovery_units", ())) | frozenset(extra_units),
        }

    @staticmethod
    def _stage_cert_meta(cert_info: Optional[Dict[str, Any]], label: str = "cert_info") -> Optional[Dict[str, Any]]:
        """Validate and copy certificate metadata BEFORE any state write (rejects non-dicts and non-int j_slot)."""
        if cert_info is None:
            return None
        if not isinstance(cert_info, dict):
            raise ValueError(f"{label} must be a dict or None, got {type(cert_info).__name__}")
        staged = dict(cert_info)
        if "j_slot" in staged and staged["j_slot"] is not None:
            js = staged["j_slot"]
            if not isinstance(js, int) or isinstance(js, bool):
                raise ValueError(f"{label}['j_slot'] must be an int or None, got {js!r}")
        return staged

    def _revoke_owned_slot(self, eid: int, old_slot: Any) -> None:
        """Revoke old_slot ONLY if it is a valid int slot actually consumed by eid (never raises on unhashable keys)."""
        if isinstance(old_slot, int) and not isinstance(old_slot, bool):
            if self._issued_certs.get(old_slot, {}).get("consumed_by_eid") == eid:
                self._revoked_slots.add(old_slot)

    @property
    def alpha_lifetime(self) -> float:
        return self._alpha_lifetime

    @property
    def slot_count(self) -> int:
        return self._ledger[1]

    def _record_issued_cert(self, j_slot: int, rec: Dict[str, Any]) -> None:
        if j_slot in self._issued_certs:
            raise ValueError(f"Duplicate certificate issuance for slot j_slot={j_slot} rejected")
        self._issued_certs[j_slot] = rec

    def _is_raw_world_relation(self, rid: int) -> bool:
        """True iff rid is a genuine raw world relation (never a support relation and has no owning/derived ancestors)."""
        meta = self.rel_meta.get(rid)
        return (
            meta is not None
            and meta["kind"] == "world"
            and meta.get("owner_eid") is None
            and meta["ancestors"] == frozenset({rid})
        )

    def fork_counterfactual(self) -> "RelationalEvidenceObserver":
        """
        Benchmark-only counterfactual fork for arm-wise comparisons.
        Mints a new independent counterfactual ledger state (NOT part of the parent's single realized alpha lineage);
        refuses to fork an observer whose alpha ledger has already been transferred away.
        """
        if self._ledger[0] != id(self):
            raise ValueError("Cannot fork an observer whose alpha ledger ownership was already transferred")
        cp = RelationalEvidenceObserver(self.n_units, self._alpha_lifetime, self.eta_grid, self.drift_grid, self.p_reenter)
        cp.phys_clock = self.phys_clock
        cp._next_rid, cp._next_eid = self._next_rid, self._next_eid
        cp.relations = {k: v.clone() for k, v in self.relations.items()}
        cp.rel_meta = {k: dict(v) for k, v in self.rel_meta.items()}
        cp.edges = {
            k: {
                **v,
                "cell_to_label": dict(v["cell_to_label"]),
                "cal_counts": dict(v["cal_counts"]),
                "block_tracks": {bk: bt.clone() for bk, bt in v["block_tracks"].items()},
                "cert": dict(v["cert"]),
            }
            for k, v in self.edges.items()
        }
        cp._aligned_snaps = {k: {pk: list(pv) for pk, pv in v.items()} for k, v in self._aligned_snaps.items()}
        cp.dep_links = set(self.dep_links)
        cp.equiv_checked = set(self.equiv_checked)
        cp._fusion_rev = dict(self._fusion_rev)
        cp._revoked_slots = set(self._revoked_slots)
        cp._issued_certs = {k: dict(v) for k, v in self._issued_certs.items()}
        cp._transferred_eids = set(self._transferred_eids)
        cp._ledger = [id(cp), self._ledger[1]]
        cp._struct_rev = self._struct_rev
        return cp

    def advance_clock(self, dt: int) -> None:
        if not isinstance(dt, int) or isinstance(dt, bool) or dt < 0 or dt >= (1 << MAX_TIME_BITS):
            raise ValueError(f"Clock increment dt must be int in [0, 2^{MAX_TIME_BITS}), got {dt!r}")
        self.phys_clock += dt

    def spend_slot(self) -> Tuple[int, float]:
        if self._ledger[0] != id(self):
            raise ValueError("Alpha ledger ownership was transferred to another observer; cannot spend further slots")
        next_j = self._ledger[1] + 1
        try:
            denom = float(next_j * (next_j + 1))
            alpha_j = self._alpha_lifetime / denom
        except OverflowError as exc:
            raise ValueError(f"Unrepresentable slot budget at slot {next_j}; ledger not advanced") from exc
        if not (math.isfinite(denom) and alpha_j > 0.0 and math.isfinite(2.0 / alpha_j)):
            raise ValueError(f"Unrepresentable slot budget alpha_j={alpha_j!r} at slot {next_j}; ledger not advanced")
        self._ledger[1] = next_j
        return next_j, alpha_j

    def register_relation(
        self, M: int, kind: str = "world", ancestors: Optional[FrozenSet[int]] = None, owner_eid: Optional[int] = None
    ) -> int:
        if kind != "world" or owner_eid is not None or ancestors is not None:
            raise ValueError(
                "register_relation() registers raw world relations only; owned support relations are created exclusively "
                "by install_edge() and transfer_certified_edge()"
            )
        track = DynamicBeliefTrack(M, self.eta_grid, self.drift_grid, self.p_reenter)
        rid = self._next_rid
        self._next_rid += 1
        self._struct_rev += 1
        self.relations[rid] = track
        self.rel_meta[rid] = {"M": M, "kind": "world", "ancestors": frozenset({rid}), "owner_eid": None}
        return rid

    def direct_posterior(self, rid: int, u: int, w: int = 0) -> List[float]:
        w = self._check_context_w(w)
        if not isinstance(rid, int) or isinstance(rid, bool) or rid not in self.relations:
            raise ValueError(f"Unknown rid={rid!r}")
        return self.relations[rid].posterior_at(u, self.phys_clock, w)

    @staticmethod
    def _scope_fingerprint(
        scope_spec: Optional[Dict[str, Any]],
    ) -> Optional[Tuple[Tuple[int, ...], Tuple[Tuple[Tuple[int, ...], int], ...]]]:
        if scope_spec is None:
            return None
        return (tuple(scope_spec["parent_rids"]), tuple(sorted(scope_spec["cell_to_label"].items())))

    @classmethod
    def _rule_fingerprint(
        cls,
        child_rid: int,
        parent_rids: Tuple[int, ...],
        cell_to_label: Dict[Tuple[int, ...], int],
        scope_spec: Optional[Dict[str, Any]] = None,
        context_w: int = 0,
    ) -> Tuple[Any, ...]:
        ctx_w = cls._check_context_w(context_w)
        return (child_rid, tuple(parent_rids), tuple(sorted(cell_to_label.items())), cls._scope_fingerprint(scope_spec), ctx_w)

    def _relation_ancestors(self, rid: int, context_w: int = 0) -> FrozenSet[int]:
        ctx_w = self._check_context_w(context_w)
        anc: Set[int] = set(self.rel_meta[rid]["ancestors"])
        for e in self.edges.values():
            if e["status"] == "ACTIVE" and e["child_rid"] == rid and e.get("context_w", 0) == ctx_w:
                anc.update(e["ancestors"])
        return frozenset(anc)

    def _edge_raw_ancestors(
        self, parent_rids: Tuple[int, ...], scope_eid: Optional[int] = None, context_w: int = 0
    ) -> FrozenSet[int]:
        ctx_w = self._check_context_w(context_w)
        anc: Set[int] = set()
        for p in parent_rids:
            anc.update(self._relation_ancestors(p, context_w=ctx_w))
        if scope_eid is not None and scope_eid in self.edges and self.edges[scope_eid].get("context_w", 0) == ctx_w:
            anc.update(self.edges[scope_eid]["ancestors"])
        return frozenset(anc)

    def _upstream_versions(
        self, parent_rids: Tuple[int, ...], scope_spec: Optional[Dict[str, Any]] = None, context_w: int = 0
    ) -> Tuple[Tuple[Any, ...], ...]:
        """
        Snapshot transitive active upstream defining-edge versions, support-relation owner edge versions
        (including SHADOW owners whose scoring rule generates support observations), and non-zero fusion-gate
        revisions strictly within context_w.
        """
        ctx_w = self._check_context_w(context_w)
        watched: Set[int] = set(parent_rids)
        if scope_spec is not None:
            watched.update(scope_spec["parent_rids"])
        watched_owners: Set[int] = set()
        for _ in range(len(self.edges) + len(self.rel_meta) + 2):
            added = False
            for r in list(watched):
                oeid = self.rel_meta[r].get("owner_eid")
                if oeid is not None and oeid in self.edges and self.edges[oeid].get("context_w", 0) == ctx_w:
                    if oeid not in watched_owners:
                        watched_owners.add(oeid)
                        added = True
                    oe = self.edges[oeid]
                    if self.rel_meta[oe["child_rid"]]["kind"] == "support" and oe["child_rid"] not in watched:
                        watched.add(oe["child_rid"])
                        added = True
                    for p in oe["parent_rids"]:
                        if p not in watched:
                            watched.add(p)
                            added = True
                    oseid = oe.get("scope_eid")
                    if oseid is not None and oseid in self.edges and self.edges[oseid].get("context_w", 0) == ctx_w:
                        for p in self.edges[oseid]["parent_rids"]:
                            if p not in watched:
                                watched.add(p)
                                added = True
            for e in self.edges.values():
                if e["status"] == "ACTIVE" and e.get("context_w", 0) == ctx_w and e["child_rid"] in watched:
                    for p in e["parent_rids"]:
                        if p not in watched:
                            watched.add(p)
                            added = True
                    seid = e.get("scope_eid")
                    if seid is not None and seid in self.edges and self.edges[seid].get("context_w", 0) == ctx_w:
                        for p in self.edges[seid]["parent_rids"]:
                            if p not in watched:
                                watched.add(p)
                                added = True
            if not added:
                break
        items: List[Tuple[Any, ...]] = [
            ("edge", eid, e["version"])
            for eid, e in self.edges.items()
            if e["status"] == "ACTIVE" and e.get("context_w", 0) == ctx_w and e["child_rid"] in watched
        ]
        for oeid in watched_owners:
            items.append(("owner", oeid, self.edges[oeid]["version"]))
        for r in watched:
            frev = self._fusion_rev.get((r, ctx_w), 0)
            if frev > 0:
                items.append(("fusion", r, frev))
        return tuple(sorted(items))

    def _would_create_cycle(
        self,
        prospective_eid: Optional[int],
        child_rid: int,
        parent_rids: Tuple[int, ...],
        scope_eid: Optional[int],
        context_w: int = 0,
    ) -> bool:
        """Context-isolated transactional cycle check via directed dependency graph + iterative 3-color DFS BEFORE mutation."""
        ctx_w = self._check_context_w(context_w)
        dep_graph: Dict[int, Set[int]] = defaultdict(set)
        eval_edges: Dict[int, Tuple[int, Tuple[int, ...], Optional[int]]] = {}
        for eid, e in self.edges.items():
            if eid == prospective_eid or e.get("context_w", 0) != ctx_w:
                continue
            if e["status"] == "ACTIVE":
                eval_edges[eid] = (e["child_rid"], e["parent_rids"], e.get("scope_eid"))
        peid = -1 if prospective_eid is None else prospective_eid
        eval_edges[peid] = (child_rid, parent_rids, scope_eid)

        def _scope_parents(seid: Optional[int]) -> Tuple[int, ...]:
            if seid is None:
                return ()
            if seid in eval_edges:
                return eval_edges[seid][1]
            if seid in self.edges and self.edges[seid].get("context_w", 0) == ctx_w:
                return self.edges[seid]["parent_rids"]
            return ()

        for _, (cr, prs, seid) in eval_edges.items():
            dep_graph[cr].update(prs)
            dep_graph[cr].update(_scope_parents(seid))

        # Support-relation ownership edges strictly within context_w: EVERY support_rid s_e (active or inactive owner)
        # depends on its owner edge's child, ordinary parents, AND scope parents.
        for r, meta in self.rel_meta.items():
            oeid = meta.get("owner_eid")
            if oeid is None:
                continue
            if oeid in eval_edges:
                ocr, oprs, oseid = eval_edges[oeid]
                dep_graph[r].add(ocr)
                dep_graph[r].update(oprs)
                dep_graph[r].update(_scope_parents(oseid))
            elif oeid in self.edges and self.edges[oeid].get("context_w", 0) == ctx_w:
                oe = self.edges[oeid]
                dep_graph[r].add(oe["child_rid"])
                dep_graph[r].update(oe["parent_rids"])
                dep_graph[r].update(_scope_parents(oe.get("scope_eid")))

        color: Dict[int, int] = {}
        nodes = set(dep_graph.keys()) | {v for vs in dep_graph.values() for v in vs}
        for start in nodes:
            if color.get(start, 0) != 0:
                continue
            stack: List[Tuple[int, Iterator[int]]] = [(start, iter(dep_graph.get(start, ())))]
            color[start] = 1
            while stack:
                u, it = stack[-1]
                try:
                    v = next(it)
                    cv = color.get(v, 0)
                    if cv == 1:
                        return True
                    if cv == 0:
                        color[v] = 1
                        stack.append((v, iter(dep_graph.get(v, ()))))
                except StopIteration:
                    color[u] = 2
                    stack.pop()
        return False

    def _invalidate_downstream_pairs(
        self,
        touched_eids: Set[int],
        touched_child_rids: Set[int],
        invalidate_owner_scopes: bool = True,
        context_w: int = 0,
    ) -> None:
        """
        Context-isolated fail-closed structural invalidation: within context_w, transitively suspend any downstream
        ACTIVE edge whose upstream defining edge, attached scope edge, tested owner base predictor (for support-contrast
        edges), OR consumed support observation stream (transitively across nested support edges) changed; revoke owned
        cert slots, wipe calibration/monitor state, reset stale support tracks & endpoint snapshots for all edges whose
        support recording stream changed, bump versions, refresh ancestry, and drop affected fusion pairs.
        Pass invalidate_owner_scopes=False ONLY when attaching/changing a scope or activating an unchanged base scoring
        rule (preserves direct contrast edges on a world target while still resetting/invalidating downstream support streams).
        """
        ctx_w = self._check_context_w(context_w)
        affected_eids: Set[int] = set(touched_eids)
        affected_rids: Set[int] = set(touched_child_rids)
        owner_changed_eids: Set[int] = set(touched_eids) if invalidate_owner_scopes else set()
        stream_changed_eids: Set[int] = set(touched_eids)
        suspended_any = False
        for _ in range(2 * len(self.edges) + 4):
            chg = False
            for eid, e in self.edges.items():
                if e.get("context_w", 0) != ctx_w:
                    continue
                child_owner = self.rel_meta[e["child_rid"]].get("owner_eid")
                if child_owner is not None and child_owner in stream_changed_eids and eid not in stream_changed_eids:
                    stream_changed_eids.add(eid)
                    chg = True
                if eid in affected_eids:
                    continue
                parent_owners = {self.rel_meta[p].get("owner_eid") for p in e["parent_rids"]}
                child_owner_support_stream = (
                    child_owner is not None
                    and child_owner in stream_changed_eids
                    and child_owner in self.edges
                    and self.rel_meta[self.edges[child_owner]["child_rid"]]["kind"] == "support"
                )
                child_owner_support_target = (
                    child_owner is not None
                    and child_owner in self.edges
                    and self.rel_meta[self.edges[child_owner]["child_rid"]]["kind"] == "support"
                    and self.edges[child_owner]["child_rid"] in affected_rids
                )
                owner_footprint_uncovered = False
                if (
                    child_owner is not None
                    and child_owner in stream_changed_eids
                    and child_owner in self.edges
                    and not e.get("oracle_fixture")
                ):
                    o_slot = e["cert"].get("j_slot") if isinstance(e.get("cert"), dict) else None
                    o_rec = self._issued_certs.get(o_slot) if (isinstance(o_slot, int) and not isinstance(o_slot, bool)) else None
                    if o_rec is not None and o_rec.get("cert_type") == "support_contrast":
                        if not self.edges[child_owner]["discovery_units"].issubset(o_rec.get("discovery_units", frozenset())):
                            owner_footprint_uncovered = True
                if (
                    e.get("scope_eid") in affected_eids
                    or (child_owner is not None and child_owner in owner_changed_eids)
                    or child_owner_support_stream
                    or child_owner_support_target
                    or owner_footprint_uncovered
                    or bool(parent_owners & stream_changed_eids)
                    or (not affected_rids.isdisjoint(e["parent_rids"]))
                    or (not affected_rids.isdisjoint(e["ancestors"]))
                ):
                    affected_eids.add(eid)
                    affected_rids.add(e["child_rid"])
                    owner_changed_eids.add(eid)
                    stream_changed_eids.add(eid)
                    e["version"] += 1
                    if e["status"] == "ACTIVE":
                        self._revoke_owned_slot(eid, e["cert"].get("j_slot"))
                        e["status"] = "SUSPENDED"
                        e["cal_counts"] = {}
                        e["block_tracks"].clear()
                        suspended_any = True
                    chg = True
            if not chg:
                break
        # Reset stale support DynamicBeliefTracks, stream-backed calibration/monitors, AND affected parent snapshots!
        reset_srids: Set[int] = {
            self.edges[seid]["support_rid"]
            for seid in stream_changed_eids
            if seid in self.edges and self.edges[seid].get("context_w", 0) == ctx_w
        }
        for seid in stream_changed_eids - touched_eids:
            if seid in self.edges and self.edges[seid].get("context_w", 0) == ctx_w:
                self.edges[seid]["cal_counts"] = {}
                self.edges[seid]["block_tracks"].clear()
        if reset_srids:
            for sr in reset_srids:
                self.relations[sr].clear_context(ctx_w)
            stale_keys = [k for k in self._aligned_snaps if k[0] in reset_srids and k[2] == ctx_w]
            for k in stale_keys:
                del self._aligned_snaps[k]
        purge_parent_rids = reset_srids | affected_rids
        if purge_parent_rids:
            for k, sd in self._aligned_snaps.items():
                if k[2] == ctx_w:
                    for pr in purge_parent_rids:
                        sd.pop(pr, None)
        if suspended_any:
            self._recompute_ancestry()
        drop_eids = affected_eids | stream_changed_eids
        if drop_eids:
            dropped = {p for p in (self.dep_links | self.equiv_checked) if p & drop_eids}
            if dropped:
                for p in dropped:
                    for peid in p:
                        if peid in self.edges:
                            cr = self.edges[peid]["child_rid"]
                            c_w = self.edges[peid].get("context_w", 0)
                            self._fusion_rev[(cr, c_w)] = self._fusion_rev.get((cr, c_w), 0) + 1
                self.dep_links = {p for p in self.dep_links if p not in dropped}
                self.equiv_checked = {p for p in self.equiv_checked if p not in dropped}

    def _record_fusion_gate_change(self, pair: FrozenSet[int], new_dep: bool, new_eq: bool) -> None:
        """
        Versioned, non-erasing fusion-gate update: dep_links (nonzero dependence) and equiv_checked (|E[d]| < eps_equiv)
        are stored separately because they are NOT mutually exclusive (0 < |E[d]| < eps_equiv). Positive dependence
        ALWAYS vetoes product fusion; a subsequent equivalence pass NEVER erases an existing dep_links finding.
        Bumps _struct_rev on any state change; bumps _fusion_rev and invalidates downstream whenever the effective
        fusion gate (pair in equiv_checked and pair not in dep_links) flips.
        """
        old_state = (pair in self.dep_links, pair in self.equiv_checked)
        old_eff = (pair in self.equiv_checked) and (pair not in self.dep_links)
        if new_dep:
            self.dep_links.add(pair)
        if new_eq:
            self.equiv_checked.add(pair)
        new_state = (pair in self.dep_links, pair in self.equiv_checked)
        new_eff = (pair in self.equiv_checked) and (pair not in self.dep_links)
        if new_state != old_state:
            self._struct_rev += 1
        if new_eff != old_eff:
            gate_ctx: Optional[int] = None
            gate_rids: Set[int] = set()
            for eid in pair:
                if eid in self.edges:
                    gate_rids.add(self.edges[eid]["child_rid"])
                    gate_ctx = self.edges[eid].get("context_w", 0)
            if gate_ctx is not None:
                for r in gate_rids:
                    self._fusion_rev[(r, gate_ctx)] = self._fusion_rev.get((r, gate_ctx), 0) + 1
                self._invalidate_downstream_pairs(set(), gate_rids, context_w=gate_ctx)

    def _recompute_ancestry(self) -> Set[int]:
        """Context-isolated dynamic transitive provenance refresh across active/shadow edges and nested support relations."""
        changed_eids: Set[int] = set()
        active_by_child: Dict[Tuple[int, int], List[Dict[str, Any]]] = defaultdict(list)
        for e in self.edges.values():
            if e["status"] == "ACTIVE":
                active_by_child[(e["child_rid"], e.get("context_w", 0))].append(e)

        def _rel_anc(rid: int, ctx_w: int) -> Set[int]:
            anc = set(self.rel_meta[rid]["ancestors"])
            for ae in active_by_child.get((rid, ctx_w), ()):
                anc.update(ae["ancestors"])
            return anc

        for _ in range(2 * len(self.edges) + 4):
            any_chg = False
            for eid, e in self.edges.items():
                ew = e.get("context_w", 0)
                new_anc_s: Set[int] = set()
                for p in e["parent_rids"]:
                    new_anc_s.update(_rel_anc(p, ew))
                seid = e.get("scope_eid")
                if seid is not None and seid in self.edges and self.edges[seid].get("context_w", 0) == ew:
                    new_anc_s.update(self.edges[seid]["ancestors"])
                new_anc = frozenset(new_anc_s)
                new_s_anc_s = new_anc_s | _rel_anc(e["child_rid"], ew)
                new_s_anc_s.add(e["child_rid"])
                new_s_anc = frozenset(new_s_anc_s)
                if new_anc != e["ancestors"] or new_s_anc != self.rel_meta[e["support_rid"]]["ancestors"]:
                    e["ancestors"] = new_anc
                    self.rel_meta[e["support_rid"]]["ancestors"] = new_s_anc
                    changed_eids.add(eid)
                    any_chg = True
            if not any_chg:
                break
        if changed_eids:
            dropped = {p for p in (self.dep_links | self.equiv_checked) if p & changed_eids}
            if dropped:
                for p in dropped:
                    for peid in p:
                        if peid in self.edges:
                            cr = self.edges[peid]["child_rid"]
                            c_w = self.edges[peid].get("context_w", 0)
                            self._fusion_rev[(cr, c_w)] = self._fusion_rev.get((cr, c_w), 0) + 1
                self.dep_links = {p for p in self.dep_links if p not in dropped}
                self.equiv_checked = {p for p in self.equiv_checked if p not in dropped}
        return changed_eids

    def _validate_activation_cert(
        self,
        child_rid: int,
        parent_rids: Tuple[int, ...],
        cell_to_label: Dict[Tuple[int, ...], int],
        scope_eid: Optional[int],
        cert_info: Optional[Dict[str, Any]],
        context_w: int = 0,
        required_discovery_units: FrozenSet[int] = frozenset(),
    ) -> int:
        """
        Validate a single-use, observer-issued certificate against self._issued_certs.
        Trust model: prevents accidental cross-wiring, caller-altered/replayed dicts, cross-context
        deployment, and uncovered base-rule or scope-selector discovery exclusions by checking canonical
        fields recorded by this observer at certification time; returns j_slot.
        """
        ctx_w = self._check_context_w(context_w)
        if not isinstance(cert_info, dict) or cert_info.get("certified") is not True:
            raise ValueError("ACTIVE edge requires a valid certificate with certified=True or oracle_fixture=True")
        j_slot = cert_info.get("j_slot")
        if not isinstance(j_slot, int) or isinstance(j_slot, bool) or j_slot not in self._issued_certs:
            raise ValueError("Certificate j_slot was not issued by this observer (use transfer_certified_edge for W1->W2)")
        rec = self._issued_certs[j_slot]
        if j_slot in self._revoked_slots:
            raise ValueError(f"Certificate j_slot={j_slot} was revoked by prior retraction, supersession, or scope change")
        if rec.get("consumed") is True:
            raise ValueError(f"Certificate j_slot={j_slot} was already consumed; fresh certification required")
        if cert_info.get("rule_fp") != rec["rule_fp"] or cert_info.get("cert_type") != rec["cert_type"]:
            raise ValueError("Caller certificate does not match observer-issued canonical record")
        if rec.get("context_w", 0) != ctx_w:
            raise ValueError(f"Certificate context_w={rec.get('context_w', 0)} does not match target context_w={ctx_w}")
        rec_disc = rec.get("discovery_units", frozenset())
        if not frozenset(required_discovery_units).issubset(rec_disc):
            raise ValueError("Certificate discovery_units did not cover target rule's declared discovery footprint")
        ctype = rec["cert_type"]
        if ctype not in ("predictive", "support_contrast"):
            raise ValueError(f"Unrecognized certificate type {ctype!r}")
        se = self.edges.get(scope_eid) if scope_eid is not None else None
        if ctype == "support_contrast":
            if scope_eid is not None or self.rel_meta[child_rid]["kind"] != "support":
                raise ValueError("support_contrast certificate can only activate an unscoped support-relation edge")
            owner_eid = self.rel_meta[child_rid].get("owner_eid")
            if owner_eid is None or owner_eid not in self.edges:
                raise ValueError("support_contrast target support relation has no valid owner edge")
            if rec.get("target_edge_id") != owner_eid:
                raise ValueError("support_contrast certificate target_edge_id does not match support relation's owner edge")
            owner_e = self.edges[owner_eid]
            if owner_e.get("context_w", 0) != ctx_w:
                raise ValueError("support_contrast context_w does not match owner edge context_w")
            if rec.get("target_edge_version") != owner_e["version"]:
                raise ValueError("support_contrast certificate is stale: target_edge_version does not match owner edge")
            if not owner_e["discovery_units"].issubset(rec_disc):
                raise ValueError("support_contrast certificate discovery_units did not cover owner edge's discovery footprint")
            owner_se = self.edges.get(owner_e["scope_eid"]) if owner_e.get("scope_eid") is not None else None
            owner_child_up = (
                self._upstream_versions((owner_e["child_rid"],), None, context_w=ctx_w)
                if self.rel_meta[owner_e["child_rid"]]["kind"] == "support"
                else ()
            )
            cur_sc_up = (
                self._upstream_versions(owner_e["parent_rids"], owner_se, context_w=ctx_w),
                self._upstream_versions(parent_rids, None, context_w=ctx_w),
                owner_child_up,
            )
            if rec.get("upstream_versions") != cur_sc_up:
                raise ValueError("support_contrast certificate is stale: upstream defining-edge or fusion-gate version changed since certification")
        else:
            if self.rel_meta[child_rid]["kind"] != "world":
                raise ValueError("predictive certificate can only activate a world predictive edge")
            if scope_eid is not None:
                if se is None or se["status"] != "ACTIVE":
                    raise ValueError(f"Scope edge {scope_eid} must exist and be ACTIVE")
                if se.get("context_w", 0) != ctx_w:
                    raise ValueError("Scope edge context_w does not match predictive edge context_w")
                if not se.get("oracle_fixture"):
                    se_meta = self.rel_meta[se["child_rid"]]
                    se_owner = self.edges.get(se_meta.get("owner_eid")) if se_meta["kind"] == "support" else None
                    if se_owner is None or (
                        se_owner["child_rid"] != child_rid
                        or se_owner["parent_rids"] != parent_rids
                        or se_owner["cell_to_label"] != cell_to_label
                        or se_owner.get("context_w", 0) != ctx_w
                    ):
                        raise ValueError("Scope edge must belong to a support relation for an edge with the same base rule")
                if not se["discovery_units"].issubset(rec_disc):
                    raise ValueError("Predictive certificate discovery_units did not exclude deployed scope edge's canonical footprint")
            if rec.get("upstream_versions") != self._upstream_versions(parent_rids, se, context_w=ctx_w):
                raise ValueError("predictive certificate is stale: upstream defining-edge or fusion-gate version changed since certification")
        exp_fp = self._rule_fingerprint(child_rid, parent_rids, cell_to_label, se, context_w=ctx_w)
        if rec["rule_fp"] != exp_fp:
            raise ValueError("Certificate rule/scope fingerprint does not match target edge")
        return j_slot

    def _check_attached_selector_footprint(self, scope_eid: Optional[int], next_owner_disc: FrozenSet[int]) -> None:
        """Refuse keeping/attaching a non-oracle support_contrast selector whose contrast cert does not cover next_owner_disc."""
        if scope_eid is None or scope_eid not in self.edges:
            return
        se = self.edges[scope_eid]
        if se.get("oracle_fixture"):
            return
        se_slot = se["cert"].get("j_slot") if isinstance(se.get("cert"), dict) else None
        se_rec = self._issued_certs.get(se_slot) if (isinstance(se_slot, int) and not isinstance(se_slot, bool)) else None
        if se_rec is None or se_rec.get("cert_type") != "support_contrast":
            return
        if not next_owner_disc.issubset(se_rec.get("discovery_units", frozenset())):
            raise ValueError(
                f"Cannot keep/attach support_contrast selector {scope_eid} whose certificate does not cover "
                "owner's expanded discovery_units; recertify selector first"
            )

    def set_edge_status(
        self,
        eid: int,
        status: str,
        cert_info: Optional[Dict[str, Any]] = None,
        oracle_fixture: bool = False,
    ) -> None:
        if status not in ("SHADOW", "ACTIVE", "SUSPENDED", "SUPERSEDED", "RETRACTED"):
            raise ValueError(f"Unknown edge status {status!r}")
        if not isinstance(oracle_fixture, bool):
            raise ValueError(f"oracle_fixture must be bool, got {oracle_fixture!r}")
        staged_cert = self._stage_cert_meta(cert_info, "cert_info")
        if not isinstance(eid, int) or isinstance(eid, bool) or eid not in self.edges:
            raise ValueError(f"Unknown eid={eid!r}")
        e = self.edges[eid]
        ew = e.get("context_w", 0)
        prev_status = e["status"]
        used_slot: Optional[int] = None
        if status == "ACTIVE":
            if not oracle_fixture:
                if prev_status in ("RETRACTED", "SUPERSEDED", "SUSPENDED") and staged_cert is None:
                    raise ValueError(f"Cannot reactivate {prev_status} edge {eid} without a fresh certificate")
                ci = staged_cert if staged_cert is not None else e["cert"]
                used_slot = self._validate_activation_cert(
                    e["child_rid"], e["parent_rids"], e["cell_to_label"], e.get("scope_eid"), ci,
                    context_w=ew, required_discovery_units=e["discovery_units"],
                )
                next_disc = e["discovery_units"] | self._issued_certs[used_slot].get("discovery_units", frozenset())
                self._check_attached_selector_footprint(e.get("scope_eid"), next_disc)
            if self._would_create_cycle(eid, e["child_rid"], e["parent_rids"], e.get("scope_eid"), context_w=ew):
                raise ValueError("Cyclic active provenance rejected on activation")
        old_slot = e["cert"].get("j_slot") if isinstance(e.get("cert"), dict) else None
        if status != "ACTIVE" or oracle_fixture:
            self._revoke_owned_slot(eid, old_slot)
        elif used_slot is not None and old_slot != used_slot:
            self._revoke_owned_slot(eid, old_slot)
        if used_slot is not None:
            self._issued_certs[used_slot]["consumed"] = True
            self._issued_certs[used_slot]["consumed_by_eid"] = eid
        e["status"] = status
        # Update oracle_fixture on EVERY ACTIVE activation/refresh AND clear stale cal_counts/block_tracks (prevents retained excluded-unit evidence!).
        if status == "ACTIVE":
            e["oracle_fixture"] = oracle_fixture
            if used_slot is not None:
                e["role"] = "scope_selector" if self._issued_certs[used_slot]["cert_type"] == "support_contrast" else "predictive"
                e["discovery_units"] = e["discovery_units"] | self._issued_certs[used_slot].get("discovery_units", frozenset())
            e["cal_counts"] = {}
            e["block_tracks"].clear()
        if used_slot is not None:
            e["cert"] = dict(self._issued_certs[used_slot])
        elif oracle_fixture and status == "ACTIVE":
            e["cert"] = staged_cert if staged_cert is not None else {}
        elif staged_cert is not None:
            e["cert"] = staged_cert
        e["version"] += 1
        self._struct_rev += 1
        self._recompute_ancestry()
        # Activating or refreshing the same base rule preserves its active attached scope edge (when its contrast cert still covers
        # the owner's footprint); deactivating/retracting/superseding/suspending the owner invalidates owned support-contrast edges.
        self._invalidate_downstream_pairs({eid}, {e["child_rid"]}, invalidate_owner_scopes=(status != "ACTIVE"), context_w=ew)

    @staticmethod
    def _stage_cal_counts(new_cal_counts: Optional[Dict[int, Tuple[int, int]]], M: int) -> Dict[int, Tuple[int, int]]:
        """Validate and stage exact-float64 calibration counts (keys in {0, 1}, ints 0 <= hits <= n <= 10^15) before commit."""
        if new_cal_counts is None:
            return {}
        if not isinstance(new_cal_counts, dict):
            raise ValueError(f"new_cal_counts must be a dict or None, got {type(new_cal_counts).__name__}")
        staged: Dict[int, Tuple[int, int]] = {}
        mf = float(M)
        for k, v in new_cal_counts.items():
            if not isinstance(k, int) or isinstance(k, bool) or k not in (0, 1):
                raise ValueError(f"Calibration partition key must be int in {{0, 1}}, got {k!r}")
            if not isinstance(v, tuple) or len(v) != 2:
                raise ValueError(f"Calibration count entry for key {k} must be a 2-tuple (hits, n), got {v!r}")
            hits, n = v
            if (
                not isinstance(hits, int) or isinstance(hits, bool)
                or not isinstance(n, int) or isinstance(n, bool)
                or not (0 <= hits <= n <= 10**15)
            ):
                raise ValueError(f"Calibration counts (hits, n) must satisfy ints 0 <= hits <= n <= 10^15, got {v!r}")
            if not (math.isfinite(1.0 + float(hits)) and math.isfinite(mf + float(n))):
                raise ValueError(f"Calibration counts (hits, n) overflow float64 calibration arithmetic, got {v!r}")
            staged[k] = (hits, n)
        return staged

    def set_edge_scope(
        self,
        eid: int,
        scope_eid: Optional[int],
        pred_cert: Optional[Dict[str, Any]] = None,
        new_cal_counts: Optional[Dict[int, Tuple[int, int]]] = None,
        oracle_fixture: bool = False,
    ) -> None:
        """Atomically revise an edge's scope, certificate, oracle status, discovery exclusions, calibration counts, and monitoring tracks."""
        if not isinstance(oracle_fixture, bool):
            raise ValueError(f"oracle_fixture must be bool, got {oracle_fixture!r}")
        staged_cert = self._stage_cert_meta(pred_cert, "pred_cert")
        if not isinstance(eid, int) or isinstance(eid, bool) or eid not in self.edges:
            raise ValueError(f"Unknown eid={eid!r}")
        e = self.edges[eid]
        staged_cal = self._stage_cal_counts(new_cal_counts, self.rel_meta[e["child_rid"]]["M"])
        ew = e.get("context_w", 0)
        if scope_eid is not None:
            if not isinstance(scope_eid, int) or isinstance(scope_eid, bool) or scope_eid not in self.edges or scope_eid == eid:
                raise ValueError(f"Invalid scope_eid={scope_eid!r}")
            if self.edges[scope_eid]["status"] != "ACTIVE":
                raise ValueError(f"Scope edge {scope_eid} must be ACTIVE")
            if self.edges[scope_eid].get("context_w", 0) != ew:
                raise ValueError("Scope edge context_w does not match target edge context_w")
        used_slot: Optional[int] = None
        if e["status"] == "ACTIVE" and not oracle_fixture:
            if not staged_cert or staged_cert.get("cert_type") != "predictive":
                raise ValueError("Modifying scope of an ACTIVE edge requires a bound predictive certificate or oracle_fixture=True")
            used_slot = self._validate_activation_cert(
                e["child_rid"], e["parent_rids"], e["cell_to_label"], scope_eid, staged_cert,
                context_w=ew, required_discovery_units=e["discovery_units"],
            )
            next_disc = (
                e["discovery_units"]
                | self._issued_certs[used_slot].get("discovery_units", frozenset())
                | (self.edges[scope_eid]["discovery_units"] if scope_eid is not None else frozenset())
            )
            self._check_attached_selector_footprint(scope_eid, next_disc)
        elif e["status"] != "ACTIVE" and staged_cert is not None and not oracle_fixture:
            raise ValueError("Cannot attach unvalidated pred_cert to an inactive edge via set_edge_scope")
        if self._would_create_cycle(eid, e["child_rid"], e["parent_rids"], scope_eid, context_w=ew):
            raise ValueError("Cyclic scope provenance rejected")
        old_slot = e["cert"].get("j_slot") if isinstance(e.get("cert"), dict) else None
        if old_slot != used_slot:
            self._revoke_owned_slot(eid, old_slot)
        if used_slot is not None:
            self._issued_certs[used_slot]["consumed"] = True
            self._issued_certs[used_slot]["consumed_by_eid"] = eid
            e["role"] = "predictive"
            e["discovery_units"] = e["discovery_units"] | self._issued_certs[used_slot].get("discovery_units", frozenset())
        if scope_eid is not None:
            e["discovery_units"] = e["discovery_units"] | self.edges[scope_eid]["discovery_units"]
        e["scope_eid"] = scope_eid
        if e["status"] == "ACTIVE":
            e["oracle_fixture"] = oracle_fixture
        if used_slot is not None:
            e["cert"] = dict(self._issued_certs[used_slot])
        elif staged_cert is not None:
            e["cert"] = staged_cert
        else:
            e["cert"] = {}
        # Atomic partition-state replacement: NEVER retain old scope's calibration/OOS authorization or monitors!
        e["cal_counts"] = staged_cal
        e["block_tracks"].clear()
        e["version"] += 1
        self._struct_rev += 1
        self._recompute_ancestry()
        # Changing an edge's scope does not alter its base scoring rule, so do NOT invalidate its newly attached scope edge
        # (stream_changed_eids resets stale support tracks, stream-backed cal/monitors, & derived snapshots and suspends
        # downstream support-stream consumers and nested support contrasts).
        self._invalidate_downstream_pairs({eid}, {e["child_rid"]}, invalidate_owner_scopes=False, context_w=ew)

    def set_edge_calibration(
        self,
        eid: int,
        new_cal_counts: Optional[Dict[int, Tuple[int, int]]],
    ) -> None:
        """Atomically update an edge's calibration counts; if ACTIVE predictive, bumps scoring revision and invalidates downstream consumers."""
        if not isinstance(eid, int) or isinstance(eid, bool) or eid not in self.edges:
            raise ValueError(f"Unknown eid={eid!r}")
        e = self.edges[eid]
        staged_cal = self._stage_cal_counts(new_cal_counts, self.rel_meta[e["child_rid"]]["M"])
        e["cal_counts"] = staged_cal
        if e["status"] == "ACTIVE" and e.get("role", "predictive") != "scope_selector":
            ew = e.get("context_w", 0)
            self._fusion_rev[(e["child_rid"], ew)] = self._fusion_rev.get((e["child_rid"], ew), 0) + 1
            self._struct_rev += 1
            self._invalidate_downstream_pairs(set(), {e["child_rid"]}, invalidate_owner_scopes=False, context_w=ew)

    def transfer_alpha_ledger(self, src_obs: "RelationalEvidenceObserver") -> None:
        """
        Exclusive single-continuation handoff of the monotone alpha ledger (without importing an edge, e.g. on W1 failure).
        Moves ownership and monotone spend count atomically from src_obs into a clean destination with exact matching alpha_lifetime.
        """
        if self._ledger[0] != id(self):
            raise ValueError("Destination observer does not own an active alpha ledger")
        if src_obs._ledger[0] != id(src_obs):
            raise ValueError("Source observer alpha ledger was already transferred; exclusive single continuation required")
        if self._ledger is src_obs._ledger:
            raise ValueError("Cannot transfer an alpha ledger onto itself")
        if self._alpha_lifetime != src_obs._alpha_lifetime:
            raise ValueError(
                f"Alpha-ledger transfer requires exact matching alpha_lifetime ({self._alpha_lifetime!r} != {src_obs._alpha_lifetime!r})"
            )
        if self.slot_count != 0 or self._issued_certs or self._revoked_slots:
            raise ValueError("Destination observer already has spent/issued alpha history; single continuation required")
        src_obs._ledger[0] = id(self)
        self._ledger = src_obs._ledger
        src_obs._struct_rev += 1
        self._struct_rev += 1

    def transfer_certified_edge(
        self,
        src_obs: "RelationalEvidenceObserver",
        src_eid: int,
        parent_map: Dict[int, int],
    ) -> Tuple[int, int]:
        """
        Exclusive single-continuation cross-world transfer of an ACTIVE certified raw-world-parent predictive edge
        from src_obs into a clean destination observer with identical alpha_lifetime and explicit semantic parent_map.
        Atomically moves alpha-ledger ownership and monotone spend count from src_obs to self and mints a locally
        canonical certificate record. Note: preserves alpha accounting and rule identity; does NOT certify W2 accuracy.
        """
        if self._ledger[0] != id(self):
            raise ValueError("Destination observer does not own an active alpha ledger")
        if src_obs._ledger[0] != id(src_obs):
            raise ValueError("Source observer alpha ledger was already transferred; exclusive single continuation required")
        if self._ledger is src_obs._ledger:
            raise ValueError("Cannot transfer an edge onto the same alpha ledger")
        if self._alpha_lifetime != src_obs._alpha_lifetime:
            raise ValueError(
                f"Cross-world transfer requires exact matching alpha_lifetime ({self._alpha_lifetime!r} != {src_obs._alpha_lifetime!r})"
            )
        if self.slot_count != 0 or self._issued_certs or self._revoked_slots:
            raise ValueError("Destination observer already has spent/issued alpha history; single continuation required")
        if not isinstance(src_eid, int) or isinstance(src_eid, bool) or src_eid not in src_obs.edges:
            raise ValueError(f"Unknown source edge {src_eid!r}")
        if src_eid in src_obs._transferred_eids:
            raise ValueError(f"Source edge {src_eid} has already been transferred; repeat import rejected")
        se = src_obs.edges[src_eid]
        if se["status"] != "ACTIVE" or se.get("scope_eid") is not None or se.get("oracle_fixture"):
            raise ValueError("Only non-oracle unscoped ACTIVE certified edges can be transferred across worlds")
        if src_obs.rel_meta[se["child_rid"]]["kind"] != "world":
            raise ValueError("Only world predictive edges can be transferred across worlds")
        j_slot = se["cert"].get("j_slot")
        if not isinstance(j_slot, int) or isinstance(j_slot, bool) or j_slot not in src_obs._issued_certs:
            raise ValueError("Source edge lacks an authentic certificate issued by src_obs")
        if j_slot in src_obs._revoked_slots:
            raise ValueError("Source edge certificate slot has been revoked")
        rec = src_obs._issued_certs[j_slot]
        if rec.get("consumed") is not True or rec.get("consumed_by_eid") != src_eid:
            raise ValueError("Canonical source certificate was not consumed by this source edge")
        if rec.get("cert_type") != "predictive" or rec.get("certified") is not True:
            raise ValueError("Source certificate is not a valid predictive certificate")
        src_w = self._check_context_w(se.get("context_w", 0))
        if rec.get("context_w", 0) != src_w:
            raise ValueError("Source certificate context_w does not match source edge context_w")
        exp_src_fp = src_obs._rule_fingerprint(se["child_rid"], se["parent_rids"], se["cell_to_label"], None, context_w=src_w)
        if rec.get("rule_fp") != exp_src_fp:
            raise ValueError("Source edge rule no longer matches its canonical issued certificate fingerprint")
        for p in se["parent_rids"]:
            if not src_obs._is_raw_world_relation(p):
                raise ValueError(f"Source parent {p} is not a raw world relation (support/derived parents cannot be transferred)")
        if rec.get("upstream_versions") != ():
            raise ValueError("Source edge was certified with upstream defining/owner/fusion dependencies; raw-parent transfer rejected")
        if not isinstance(parent_map, dict):
            raise ValueError("Cross-world transfer requires an explicit source->destination parent_map dict")
        dst_parents_list: List[int] = []
        for p in se["parent_rids"]:
            if p not in parent_map:
                raise ValueError(f"Source parent {p} missing from explicit parent_map")
            dp = parent_map[p]
            if not isinstance(dp, int) or isinstance(dp, bool) or (not self._is_raw_world_relation(dp)) or self.rel_meta[dp]["M"] != src_obs.rel_meta[p]["M"]:
                raise ValueError(f"Destination parent {dp!r} is not a matching raw world relation for source parent {p}")
            dst_parents_list.append(dp)
        dst_parents = tuple(dst_parents_list)
        if len(set(dst_parents)) != len(dst_parents):
            raise ValueError("parent_map must map distinct source parents to distinct destination parents")
        if src_obs._upstream_versions(se["parent_rids"], None, context_w=src_w) or self._upstream_versions(dst_parents, None, context_w=src_w):
            raise ValueError("Cross-world transfer supports raw-parent predictors without upstream defining edges only")
        src_M = src_obs.rel_meta[se["child_rid"]]["M"]
        staged_cal = self._stage_cal_counts(se["cal_counts"], src_M)
        world_track = DynamicBeliefTrack(src_M, self.eta_grid, self.drift_grid, self.p_reenter)
        support_track = DynamicBeliefTrack(2, self.eta_grid, self.drift_grid, self.p_reenter)
        new_rid = self._next_rid
        if self._would_create_cycle(None, new_rid, dst_parents, None, context_w=src_w):
            raise ValueError("Transferred edge would create a cycle")
        anc = self._edge_raw_ancestors(dst_parents, scope_eid=None, context_w=src_w)
        eid = self._next_eid
        s_rid = new_rid + 1
        # Atomic commit: relation tracks, IDs, and exclusive alpha ledger handoff (ZERO partial state on failure)!
        self._next_rid += 2
        self._next_eid += 1
        self.relations[new_rid] = world_track
        self.rel_meta[new_rid] = {"M": src_M, "kind": "world", "ancestors": frozenset({new_rid}), "owner_eid": None}
        self.relations[s_rid] = support_track
        self.rel_meta[s_rid] = {"M": 2, "kind": "support", "ancestors": anc | {new_rid}, "owner_eid": eid}
        src_obs._transferred_eids.add(src_eid)
        src_obs._ledger[0] = id(self)
        self._ledger = src_obs._ledger
        src_obs._struct_rev += 1
        self._struct_rev += 1
        local_fp = self._rule_fingerprint(new_rid, dst_parents, se["cell_to_label"], None, context_w=src_w)
        tr_cert = dict(rec)
        tr_cert["source_rule_fp"] = rec["rule_fp"]
        tr_cert["rule_fp"] = local_fp
        tr_cert["context_w"] = src_w
        tr_cert["upstream_versions"] = ()
        tr_cert["consumed"] = True
        tr_cert["consumed_by_eid"] = eid
        tr_cert["transferred_from_slot"] = j_slot
        tr_cert["discovery_units"] = frozenset()  # Source-world entity IDs do not map to destination-world unit namespace
        self._record_issued_cert(j_slot, dict(tr_cert))
        self.edges[eid] = {
            "eid": eid, "child_rid": new_rid, "parent_rids": dst_parents,
            "cell_to_label": dict(se["cell_to_label"]), "discovery_units": frozenset(),
            "status": "ACTIVE", "role": "predictive", "scope_eid": None, "ancestors": anc, "support_rid": s_rid,
            "cal_counts": staged_cal, "block_tracks": {}, "cert": tr_cert,
            "oracle_fixture": False, "version": 1, "context_w": src_w,
        }
        self._recompute_ancestry()
        self._invalidate_downstream_pairs({eid}, {new_rid}, context_w=src_w)
        return new_rid, eid

    def _cell_map_pred(self, spec: Dict[str, Any], u: int, w: int = 0) -> Optional[int]:
        w = self._check_context_w(w)
        if self._check_context_w(spec.get("context_w", 0)) != w:
            return None
        cvals = []
        for r in spec["parent_rids"]:
            m = argmax_equivariant(self.predict_posterior(r, u, w), rng_tie=None)
            if m is None:
                return None
            cvals.append(m)
        return spec["cell_to_label"].get(tuple(cvals))

    def _calibrated_rho(self, edge: Dict[str, Any], scope_bit: int = 1) -> float:
        """Uniform-centered Beta(1, M-1) observed-agreement estimate from cal_counts."""
        M = self.rel_meta[edge["child_rid"]]["M"]
        k, n = edge["cal_counts"].get(scope_bit, (0, 0))
        return (1.0 + k) / (float(M) + n) if n > 0 else 1.0 / M

    def _oos_authorized(self, edge: Dict[str, Any]) -> bool:
        """Heuristic fail-closed OOS gate: authorize sv==0 prediction ONLY if Wilson LCB > 1/M + 0.05 with n0 >= 10."""
        M = self.rel_meta[edge["child_rid"]]["M"]
        k0, n0 = edge["cal_counts"].get(0, (0, 0))
        return n0 >= 10 and wilson_ci(k0, n0)[0] > (1.0 / M + 0.05)

    def _eval_edge_soft_dist(
        self, edge: Dict[str, Any], u: int, w: int = 0, _var_dists: Optional[Dict[int, List[float]]] = None
    ) -> Tuple[List[float], float]:
        """
        Observed-agreement soft propagation over deterministic scope partitions:
          - Bound to edge['context_w']: querying a different context w fails CLOSED to uniform.
          - Enumerates shared relation IDs jointly; distinct input relation IDs assume conditional factorization.
          - Missing/inactive scope_eid fails CLOSED to uniform.
          - Majority joint-eligible-mass abstention rule (distinct from hard-MAP `_cell_map_pred`):
            fails CLOSED to uniform whenever total joint parent probability mass on assignments where BOTH the base
            prediction is defined (`yhat is not None`) AND scope authorizes voting (`sv == 1` or `sv == 0 and oos_ok`)
            is <= 0.5 (or mapped scope mass <= 0.5). Unmapped scope cells (`sv is None`) NEVER inherit OOS authorization.
        """
        w = self._check_context_w(w)
        M = self.rel_meta[edge["child_rid"]]["M"]
        if edge.get("context_w", 0) != w:
            return [1.0 / M] * M, 1.0 / M

        p_rids = edge["parent_rids"]
        se_id = edge.get("scope_eid")
        se = None
        if se_id is not None:
            se = self.edges.get(se_id)
            if se is None or se["status"] != "ACTIVE" or se.get("context_w", 0) != w:
                return [1.0 / M] * M, 1.0 / M
        s_rids = se["parent_rids"] if se is not None else ()
        all_rids = list(dict.fromkeys(p_rids + s_rids))
        if _var_dists is None:
            var_dists = {r: self.predict_posterior(r, u, w) for r in all_rids}
        else:
            var_dists = {
                r: _var_dists[r] if r in _var_dists else [1.0 / self.rel_meta[r]["M"]] * self.rel_meta[r]["M"]
                for r in all_rids
            }
        idx_map = {r: i for i, r in enumerate(all_rids)}

        rho_in = self._calibrated_rho(edge, 1)
        oos_ok = self._oos_authorized(edge)
        rho_out = self._calibrated_rho(edge, 0) if oos_ok else (1.0 / M)
        out = [0.0] * M
        eff_rho = p_mapped_tot = p_eligible_tot = 0.0
        for vals in itertools.product(*(range(self.rel_meta[r]["M"]) for r in all_rids)):
            prob = 1.0
            for i, r in enumerate(all_rids):
                prob *= var_dists[r][vals[i]]
            if prob <= 0.0:
                continue
            yhat = edge["cell_to_label"].get(tuple(vals[idx_map[r]] for r in p_rids))
            if se is None:
                sv: Optional[int] = 1
            else:
                sv = se["cell_to_label"].get(tuple(vals[idx_map[r]] for r in s_rids))
            if sv == 1:
                p_mapped_tot += prob
                rho_eff = rho_in
                scope_permits = True
            elif sv == 0:
                p_mapped_tot += prob
                rho_eff = rho_out
                scope_permits = oos_ok
            else:
                # Unmapped scope cell fails closed to uniform (never inherits OOS sv==0 authorization!)
                rho_eff = 1.0 / M
                scope_permits = False
            if yhat is not None and scope_permits:
                p_eligible_tot += prob
            if yhat is None or rho_eff <= 1.0 / M + 1e-12:
                for c in range(M):
                    out[c] += prob / M
                eff_rho += prob / M
            else:
                pm = (1.0 - rho_eff) / (M - 1)
                for c in range(M):
                    out[c] += prob * (rho_eff if c == yhat else pm)
                eff_rho += prob * rho_eff
        if p_eligible_tot <= 0.5 + 1e-12 or (se is not None and p_mapped_tot <= 0.5 + 1e-12):
            return [1.0 / M] * M, 1.0 / M
        s = math.fsum(out)
        return ([v / s for v in out] if s > 0.0 else [1.0 / M] * M), eff_rho

    def observe(
        self,
        rid: int,
        u: int,
        y: int,
        w: int = 0,
        ev_id: Optional[int] = None,
        record_support: bool = True,
        update_calibration: bool = True,
        update_monitor: bool = True,
        snapshot_parents: Optional[Sequence[int]] = None,
    ) -> bool:
        """
        Two-phase pre-event recursive scoring (context-bound to edge['context_w'] == w):
          Phase 1: Compute ALL reachable support precommits and endpoint parent snapshots strictly from the
                   frozen pre-event state BEFORE mutating any relation (zero same-event sibling target leakage;
                   invariant to edge insertion order for recorded support events; skips role=='scope_selector' edges
                   whose rate-contrast certification does not authorize binary support-bit classification).
          Phase 2: Assimilate the root observation first (aborting with zero writes if ev_id is stale), then
                   commit all precommitted recursive support observations, snapshots, calibration, and monitors.
        """
        w = self._check_context_w(w)
        if not isinstance(rid, int) or isinstance(rid, bool) or rid not in self.relations:
            raise ValueError(f"Unknown rid={rid!r}")
        y = DynamicBeliefTrack._check_label(y, self.rel_meta[rid]["M"])
        ev_id = DynamicBeliefTrack._check_ev_id(ev_id)
        if not (isinstance(record_support, bool) and isinstance(update_calibration, bool) and isinstance(update_monitor, bool)):
            raise ValueError("observe boolean mode flags must be bool")
        own_eid = self.rel_meta[rid].get("owner_eid")
        if own_eid is not None and own_eid in self.edges and self.edges[own_eid].get("context_w", 0) != w:
            raise ValueError("Cannot observe an owned support relation in a context_w different from its owner edge")
        # Preflight root BEFORE forecasting snapshot_parents or traversing support edges so stale ev_id replays
        # return False cleanly (zero writes, no parent-gap exception) and root elapsed-gap overflows fail fast.
        if not self.relations[rid]._preflight_observe(u, y, self.phys_clock, w, ev_id):
            return False
        snap_cache: Dict[int, List[float]] = (
            {p: self.predict_posterior(p, u, w) for p in snapshot_parents}
            if snapshot_parents else {}
        )
        writes: List[Tuple[int, int, Optional[int], Optional[Dict[int, List[float]]]]] = []
        cal_mon_updates: List[Tuple[int, int, int]] = []
        queue: List[Tuple[int, int, Optional[int]]] = [(rid, y, ev_id)]
        visited_rids: Set[int] = set()
        q_idx = 0
        while q_idx < len(queue):
            cur_rid, cur_y, cur_ev = queue[q_idx]
            q_idx += 1
            if cur_rid in visited_rids:
                continue
            visited_rids.add(cur_rid)
            cur_snaps = ({p: list(v) for p, v in snap_cache.items() if p != cur_rid} if snapshot_parents else None)
            writes.append((cur_rid, cur_y, cur_ev, cur_snaps))
            if record_support:
                for eid, edge in self.edges.items():
                    if (
                        edge["status"] not in ("SHADOW", "ACTIVE")
                        or edge.get("role", "predictive") == "scope_selector"
                        or edge["child_rid"] != cur_rid
                        or edge.get("context_w", 0) != w
                    ):
                        continue
                    if u in edge["discovery_units"] or cur_rid in edge["ancestors"]:
                        continue
                    yhat = self._cell_map_pred(edge, u, w)
                    if yhat is None:
                        continue
                    se_id = edge.get("scope_eid")
                    sbit = 1
                    if se_id is not None:
                        se = self.edges.get(se_id)
                        if se is None or se["status"] != "ACTIVE" or se.get("context_w", 0) != w:
                            continue  # Fail closed: inactive/missing/cross-context scope NEVER contaminates calibration/monitoring!
                        sv = self._cell_map_pred(se, u, w)
                        if sv not in (0, 1):
                            continue  # Unmapped/unresolved scope cell skipped consistently with inference!
                        sbit = sv
                    s_val = int(cur_y == yhat)
                    cal_mon_updates.append((eid, sbit, s_val))
                    queue.append((edge["support_rid"], s_val, None))

        # Atomic preflight of recursive support tracks and existing edge monitors BEFORE mutating any state:
        # any elapsed-gap overflow (dt >= 2^MAX_TIME_BITS) raises ValueError with ZERO partial writes.
        root_rid, root_y, root_ev, root_snaps = writes[0]
        for cur_rid, cur_y, cur_ev, _ in writes[1:]:
            self.relations[cur_rid]._preflight_observe(u, cur_y, self.phys_clock, w, cur_ev)
        staged_new_monitors: Dict[Tuple[int, int], DynamicBeliefTrack] = {}
        if update_calibration:
            cal_inc_counts: Dict[Tuple[int, int], int] = defaultdict(int)
            for eid, sbit, _ in cal_mon_updates:
                cal_inc_counts[(eid, sbit)] += 1
            for (eid, sbit), inc in cal_inc_counts.items():
                _, cur_n = self.edges[eid]["cal_counts"].get(sbit, (0, 0))
                if cur_n + inc > 10**15:
                    raise ValueError(f"Calibration count for edge {eid} partition {sbit} would exceed exact float64 bound 10^15")
        if update_monitor:
            for eid, sbit, s_val in cal_mon_updates:
                edge = self.edges[eid]
                if sbit in edge["block_tracks"]:
                    edge["block_tracks"][sbit]._preflight_observe(0, s_val, self.phys_clock, 0, None)
                elif (eid, sbit) not in staged_new_monitors:
                    staged_new_monitors[(eid, sbit)] = DynamicBeliefTrack(2, self.eta_grid, self.drift_grid, self.p_reenter)

        self.relations[root_rid].observe(u, root_y, self.phys_clock, w, root_ev)
        if root_snaps is not None:
            self._aligned_snaps[(root_rid, u, w)] = root_snaps
        else:
            self._aligned_snaps.pop((root_rid, u, w), None)
        for cur_rid, cur_y, cur_ev, cur_snaps in writes[1:]:
            self.relations[cur_rid].observe(u, cur_y, self.phys_clock, w, cur_ev)
            if cur_snaps is not None:
                self._aligned_snaps[(cur_rid, u, w)] = cur_snaps
            else:
                self._aligned_snaps.pop((cur_rid, u, w), None)
        cal_changed_rids: Set[int] = set()
        for eid, sbit, s_val in cal_mon_updates:
            edge = self.edges[eid]
            if update_calibration:
                k, n = edge["cal_counts"].get(sbit, (0, 0))
                edge["cal_counts"][sbit] = (k + s_val, n + 1)
                if edge["status"] == "ACTIVE":
                    cal_changed_rids.add(edge["child_rid"])
            if update_monitor:
                if sbit not in edge["block_tracks"]:
                    edge["block_tracks"][sbit] = staged_new_monitors[(eid, sbit)]
                edge["block_tracks"][sbit].observe(0, s_val, self.phys_clock, 0)
        if cal_changed_rids:
            # Changing an ACTIVE predictive edge's calibration changes its shared scoring policy (predict_posterior)
            # across all units; bump scoring revision and suspend/revoke downstream consumers & pending certs.
            for cr in cal_changed_rids:
                self._fusion_rev[(cr, w)] = self._fusion_rev.get((cr, w), 0) + 1
            self._struct_rev += 1
            self._invalidate_downstream_pairs(set(), cal_changed_rids, invalidate_owner_scopes=False, context_w=w)
        return True

    def predict_posterior(
        self, rid: int, u: int, w: int = 0, fusion_mode: str = "guarded_equiv"
    ) -> List[float]:
        """
        Iterative provenance-guarded observed-agreement fusion heuristic (context-bound; zero Python recursion across
        arbitrary accepted DAG depths; O(V + E) dependency traversal, with additional cost from joint parent-cell
        enumeration and pairwise clustering among edges sharing a child; excludes role=='scope_selector' edges from
        support-bit voting).
        Note: fusion_mode applies at the queried root relation rid; upstream parent relations always use the guarded
        default ('guarded_equiv').
        """
        w = self._check_context_w(w)
        if not isinstance(rid, int) or isinstance(rid, bool) or rid not in self.relations:
            raise ValueError(f"Unknown rid={rid!r}")
        if fusion_mode not in ("guarded_equiv", "naive_product", "conservative_pool", "direct_first"):
            raise ValueError(f"Unknown fusion_mode {fusion_mode!r}")
        if fusion_mode == "direct_first" and self.relations[rid].has_obs(u, w):
            return self.direct_posterior(rid, u, w)
        if not self.edges:
            return self.direct_posterior(rid, u, w)

        edges_by_child: Dict[int, List[Dict[str, Any]]] = defaultdict(list)
        for e in self.edges.values():
            if (
                e["status"] == "ACTIVE"
                and e.get("role", "predictive") != "scope_selector"
                and e.get("context_w", 0) == w
                and e["child_rid"] not in e["ancestors"]
            ):
                edges_by_child[e["child_rid"]].append(e)
        if not edges_by_child.get(rid):
            return self.direct_posterior(rid, u, w)

        stack: List[Tuple[int, bool]] = [(rid, False)]
        visiting: Set[int] = set()
        memo: Dict[int, List[float]] = {}
        while stack:
            cur_r, expanded = stack.pop()
            if cur_r in memo:
                continue
            if not expanded:
                if cur_r in visiting:
                    continue
                visiting.add(cur_r)
                stack.append((cur_r, True))
                for e in edges_by_child.get(cur_r, ()):
                    se_id = e.get("scope_eid")
                    s_rids: Tuple[int, ...] = ()
                    if se_id is not None:
                        se = self.edges.get(se_id)
                        if se is None or se["status"] != "ACTIVE" or se.get("context_w", 0) != w:
                            continue
                        s_rids = se["parent_rids"]
                    for pr in reversed(list(dict.fromkeys(e["parent_rids"] + s_rids))):
                        if pr not in memo and pr not in visiting:
                            stack.append((pr, False))
            else:
                visiting.discard(cur_r)
                fm = fusion_mode if cur_r == rid else "guarded_equiv"
                M_c = self.rel_meta[cur_r]["M"]
                dir_post = self.direct_posterior(cur_r, u, w)
                evals = []
                for e in edges_by_child.get(cur_r, ()):
                    dist, eff_rho = self._eval_edge_soft_dist(e, u, w, _var_dists=memo)
                    # Note: cluster membership filters by eff_rho > 1/M (declared pooling heuristic: an edge with
                    # calibrated eff_rho > 1/M and uniform parent posterior contributes a uniform vote in its cluster).
                    if eff_rho > 1.0 / M_c + 1e-12:
                        evals.append((e["eid"], dist, e["ancestors"]))
                if not evals:
                    memo[cur_r] = dir_post
                    continue

                if fm == "naive_product":
                    clusters = [[ev] for ev in evals]
                elif fm == "conservative_pool":
                    clusters = [evals]
                else:
                    n_ev = len(evals)
                    adj = [set() for _ in range(n_ev)]
                    for i in range(n_ev):
                        for j in range(i + 1, n_ev):
                            pair = frozenset({evals[i][0], evals[j][0]})
                            if (evals[i][2] & evals[j][2]) or (pair in self.dep_links) or (pair not in self.equiv_checked):
                                adj[i].add(j)
                                adj[j].add(i)
                    seen: Set[int] = set()
                    clusters = []
                    for i in range(n_ev):
                        if i not in seen:
                            comp, q = [], [i]
                            seen.add(i)
                            while q:
                                cur = q.pop()
                                comp.append(evals[cur])
                                for nb in adj[cur]:
                                    if nb not in seen:
                                        seen.add(nb)
                                        q.append(nb)
                            clusters.append(comp)

                log_comb = [math.log(max(1e-300, p)) for p in dir_post]
                for comp in clusters:
                    wc = 1.0 / len(comp)
                    for _, dist, _ in comp:
                        for c in range(M_c):
                            log_comb[c] += wc * math.log(max(1e-300, dist[c]))
                lse = logsumexp(log_comb)
                memo[cur_r] = [math.exp(v - lse) for v in log_comb]
        return memo[rid]

    def _aligned_post(self, target_rid: int, p_rid: int, u: int, w: int = 0) -> Optional[List[float]]:
        """Strict endpoint snapshot lookup: returns None (unresolved) if no endpoint snapshot exists."""
        w = self._check_context_w(w)
        snap = self._aligned_snaps.get((target_rid, u, w))
        return snap[p_rid] if (snap is not None and p_rid in snap) else None

    def _pooled_null_score(self, target_rid: int, units: Sequence[int], w: int = 0) -> float:
        w = self._check_context_w(w)
        M, tr, E_len = self.rel_meta[target_rid]["M"], self.relations[target_rid], len(self.eta_grid)
        obs_u = [u for u in units if tr.has_obs(u, w)]
        if not obs_u:
            return 0.0
        unit_logL = {u: tr.dynamic_log_likelihood_at(u, tr.last_obs_time(u, w), w) for u in obs_u}  # type: ignore[arg-type]
        unit_L = {u: [[math.exp(v - max(row)) for v in row] for row in ll] for u, ll in unit_logL.items()}
        pooled_eta = []
        for e in range(E_len):
            q = [1.0 / M] * M
            for _ in range(8):
                nq = [0.0] * M
                for u in obs_u:
                    lu = unit_L[u][e]
                    den = math.fsum(q[c] * lu[c] for c in range(M))
                    if den > 0.0:
                        for c in range(M):
                            nq[c] += q[c] * lu[c] / den
                s = math.fsum(nq)
                q = [v / s for v in nq] if s > 0.0 else [1.0 / M] * M
            tot = math.fsum(
                max(unit_logL[u][e]) + math.log(max(1e-300, math.fsum(q[c] * unit_L[u][e][c] for c in range(M))))
                for u in obs_u
            )
            pooled_eta.append(tot - math.log(E_len))
        return logsumexp(pooled_eta) - 0.5 * (M - 1) * math.log(max(1, len(obs_u)))

    def discover_predictive_relation(
        self,
        target_rid: int,
        candidate_parents: Sequence[int],
        units: Sequence[int],
        max_arity: int = 1,
        w: int = 0,
        rng_tie: Optional[random.Random] = None,
        scope_units: Optional[Set[int]] = None,
    ) -> Optional[Dict[str, Any]]:
        """
        Level-1 Exception-Channel Endpoint Proposal Heuristic (strict snapshot-aligned rows & matched-subset null).
        Records every target-observed row inspected by THIS call in proposal['discovery_units'] (and winning resolved
        rows in proposal['fit_units']). Callers comparing multiple proposals across calls MUST merge the full outer
        inspected target footprint via merge_selection_footprint() or extra_discovery_units.
        """
        w = self._check_context_w(w)
        M = self.rel_meta[target_rid]["M"]
        tr = self.relations[target_rid]
        obs_u = [u for u in dict.fromkeys(units) if tr.has_obs(u, w) and (scope_units is None or u in scope_units)]
        if len(obs_u) < 4:
            return None

        unit_logL = {u: tr.dynamic_log_likelihood_at(u, tr.last_obs_time(u, w), w) for u in obs_u}  # type: ignore[arg-type]
        unit_L = {u: [[math.exp(v - max(row)) for v in row] for row in ll] for u, ll in unit_logL.items()}
        E_len, mid_e = len(self.eta_grid), len(self.eta_grid) // 2
        null_cache: Dict[FrozenSet[int], float] = {}

        valid_cands = []
        for p in candidate_parents:
            if p == target_rid or target_rid in self._relation_ancestors(p, context_w=w):
                continue
            p_own = self.rel_meta[p].get("owner_eid")
            if p_own is not None and p_own in self.edges and self.edges[p_own].get("context_w", 0) != w:
                continue
            valid_cands.append(p)
        best_gain, best_cands = 0.0, []
        log_pr = -math.log(E_len * len(RHO_GRID))
        pm_mid = (1.0 - 0.85) / (M - 1)

        for arity in range(1, min(max_arity, len(valid_cands)) + 1):
            n_comb = math.comb(len(valid_cands), arity)
            for p_tuple in itertools.combinations(valid_cands, arity):
                all_cells = list(itertools.product(*(range(self.rel_meta[p]["M"]) for p in p_tuple)))
                w_ux: Dict[int, Dict[Tuple[int, ...], float]] = {}
                c_mass = {cell: 0.0 for cell in all_cells}
                resolved_u: List[int] = []
                for u in obs_u:
                    pp_opt = [self._aligned_post(target_rid, p, u, w) for p in p_tuple]
                    if any(pv is None for pv in pp_opt):
                        continue
                    resolved_u.append(u)
                    du = {}
                    for cell in all_cells:
                        pr = 1.0
                        for i, cv in enumerate(cell):
                            pr *= pp_opt[i][cv]  # type: ignore[index]
                        if pr > 1e-9:
                            du[cell] = pr
                            c_mass[cell] += pr
                    w_ux[u] = du
                if len(resolved_u) < 4:
                    continue
                occ = [cell for cell, mv in c_mass.items() if mv >= 0.5]
                if len(occ) < 2:
                    continue
                cell_map: Dict[Tuple[int, ...], int] = {}
                for cell in occ:
                    sc = [
                        math.fsum(
                            w_ux[u][cell] * (max(unit_logL[u][mid_e]) + math.log(max(1e-300, math.fsum((0.85 if c == ct else pm_mid) * unit_L[u][mid_e][c] for c in range(M)))))
                            for u in resolved_u if cell in w_ux[u]
                        )
                        for ct in range(M)
                    ]
                    ch = argmax_equivariant(sc, rng_tie=rng_tie)
                    if ch is not None:
                        cell_map[cell] = ch
                if len(set(cell_map.values())) < 2:
                    continue
                res_key = frozenset(resolved_u)
                if res_key not in null_cache:
                    null_cache[res_key] = self._pooled_null_score(target_rid, resolved_u, w)
                null_score = null_cache[res_key]
                g_lls = []
                for e in range(E_len):
                    for rho in RHO_GRID:
                        pm = (1.0 - rho) / (M - 1)
                        tot = log_pr
                        for u in resolved_u:
                            mx = max(unit_logL[u][e])
                            el = unit_L[u][e]
                            um = 0.0
                            for cell, wu in w_ux[u].items():
                                yh = cell_map.get(cell)
                                um += wu * (math.fsum(el) / M if yh is None else math.fsum((rho if c == yh else pm) * el[c] for c in range(M)))
                            tot += mx + math.log(max(1e-300, um))
                        g_lls.append(tot)
                pen = (len(cell_map) - 1) * math.log(M) + math.log(max(1, n_comb))
                model_score = logsumexp(g_lls) - pen
                gain = model_score - null_score
                cand = {
                    "child_rid": target_rid, "parent_rids": p_tuple, "cell_to_label": cell_map,
                    "discovery_units": frozenset(obs_u), "fit_units": frozenset(resolved_u),
                    "context_w": w, "gain": gain, "model_score": model_score, "null_score": null_score,
                }
                if gain > best_gain + 1e-12:
                    best_gain, best_cands = gain, [cand]
                elif gain > 0.0 and abs(gain - best_gain) <= 1e-12:
                    best_cands.append(cand)

        if not best_cands:
            return None
        if len(best_cands) == 1:
            return best_cands[0]
        return rng_tie.choice(best_cands) if rng_tie is not None else None

    def discover_support_scope(
        self,
        edge_id: int,
        candidate_parents: Sequence[int],
        units: Sequence[int],
        max_arity: int = 1,
        w: int = 0,
        rng_tie: Optional[random.Random] = None,
    ) -> Optional[Dict[str, Any]]:
        """
        Level-2 Beta-Bernoulli Rate-Model Proposal on S_R (strict snapshot-aligned rows, context-bound).
        Records every target-observed support row inspected by THIS call in proposal['discovery_units'] (and winning
        resolved rows in proposal['fit_units']). Callers comparing multiple outer proposals MUST merge the full outer
        inspected target footprint via merge_selection_footprint() or extra_discovery_units.
        """
        w = self._check_context_w(w)
        if not isinstance(edge_id, int) or isinstance(edge_id, bool) or edge_id not in self.edges:
            raise ValueError(f"Unknown edge_id={edge_id!r}")
        edge = self.edges[edge_id]
        if edge.get("context_w", 0) != w:
            raise ValueError(f"discover_support_scope context w={w} does not match edge context_w={edge.get('context_w', 0)}")
        if edge.get("role", "predictive") == "scope_selector":
            raise ValueError("discover_support_scope applies to predictive edges only (not role='scope_selector')")
        s_rid, child_rid = edge["support_rid"], edge["child_rid"]
        tr = self.relations[s_rid]
        all_obs_u: List[int] = []
        unit_s = {}
        for u in dict.fromkeys(units):
            if tr.has_obs(u, w):
                all_obs_u.append(u)
                t_end = tr.last_obs_time(u, w)
                p1 = tr.posterior_at(u, t_end, w)[1]  # type: ignore[arg-type]
                if abs(p1 - 0.5) > 1e-12:
                    unit_s[u] = 1 if p1 > 0.5 else 0
        obs_u = list(unit_s.keys())
        if len(obs_u) < 6:
            return None

        valid_cands = []
        for p in candidate_parents:
            if p in (s_rid, child_rid):
                continue
            p_anc = self._relation_ancestors(p, context_w=w)
            if child_rid in p_anc or s_rid in p_anc:
                continue
            p_own = self.rel_meta[p].get("owner_eid")
            if p_own is not None and p_own in self.edges and self.edges[p_own].get("context_w", 0) != w:
                continue
            valid_cands.append(p)
        best_gain, best_cands = 0.0, []
        for arity in range(1, min(max_arity, len(valid_cands)) + 1):
            n_comb = math.comb(len(valid_cands), arity)
            for p_tuple in itertools.combinations(valid_cands, arity):
                cc: Dict[Tuple[int, ...], List[int]] = defaultdict(lambda: [0, 0])
                resolved_u = []
                for u in obs_u:
                    aps = [self._aligned_post(s_rid, p, u, w) for p in p_tuple]
                    if any(ap is None for ap in aps):
                        continue
                    cv = [argmax_equivariant(ap, rng_tie=None) for ap in aps]  # type: ignore[arg-type]
                    if None not in cv:
                        cc[tuple(cv)][0] += unit_s[u]  # type: ignore[index]
                        cc[tuple(cv)][1] += 1  # type: ignore[index]
                        resolved_u.append(u)
                occ = [(cell, kn[0], kn[1]) for cell, kn in cc.items() if kn[1] >= 1]
                if len(occ) < 2 or len(resolved_u) < 6:
                    continue
                tk, tn = sum(x[1] for x in occ), sum(x[2] for x in occ)
                pooled_ll = log_beta_binom_marginal(tk, tn)  # Matched-subset null on the EXACT same resolved rows!
                if rng_tie is not None:
                    rng_tie.shuffle(occ)
                occ.sort(key=lambda x: (1.0 + x[1]) / (2.0 + x[2]))
                k0 = n0 = 0
                best_sll, split_i = -math.inf, -1
                for idx in range(len(occ) - 1):
                    k0 += occ[idx][1]
                    n0 += occ[idx][2]
                    k1, n1 = tk - k0, tn - n0
                    r_cur = (1.0 + occ[idx][1]) / (2.0 + occ[idx][2])
                    r_nxt = (1.0 + occ[idx + 1][1]) / (2.0 + occ[idx + 1][2])
                    # Never split inside a tied-rate group (ensures insertion-order independence even when rng_tie=None!)
                    if r_nxt <= r_cur + 1e-12:
                        continue
                    if n0 > 0 and n1 > 0 and (1.0 + k1) / (2.0 + n1) > (1.0 + k0) / (2.0 + n0) + 1e-12:
                        sll = log_beta_binom_marginal(k0, n0) + log_beta_binom_marginal(k1, n1)
                        if sll > best_sll:
                            best_sll, split_i = sll, idx
                if split_i < 0:
                    continue
                pen = math.log(max(1, n_comb)) + math.log(max(1, len(occ) - 1))
                gain = (best_sll - pen) - pooled_ll
                cmap = {cell: (0 if j <= split_i else 1) for j, (cell, _, _) in enumerate(occ)}
                cand = {
                    "child_rid": s_rid, "target_edge_id": edge_id, "parent_rids": p_tuple,
                    "cell_to_label": cmap, "discovery_units": frozenset(all_obs_u),
                    "fit_units": frozenset(resolved_u), "context_w": w, "gain": gain,
                }
                if gain > best_gain + 1e-12:
                    best_gain, best_cands = gain, [cand]
                elif gain > 0.0 and abs(gain - best_gain) <= 1e-12:
                    best_cands.append(cand)
        if not best_cands:
            return None
        if len(best_cands) == 1:
            return best_cands[0]
        return rng_tie.choice(best_cands) if rng_tie is not None else None

    def _validate_rule_spec(
        self, spec: Dict[str, Any]
    ) -> Tuple[int, Tuple[int, ...], Dict[Tuple[int, ...], int], FrozenSet[int]]:
        """Validate and freeze (child_rid, parent_rids tuple, cell_to_label copy, discovery_units frozenset)."""
        if not isinstance(spec, dict):
            raise ValueError(f"Rule proposal/spec must be a dict, got {type(spec).__name__}")
        child_rid = spec.get("child_rid")
        if not isinstance(child_rid, int) or isinstance(child_rid, bool) or child_rid not in self.rel_meta:
            raise ValueError(f"Unknown or invalid child_rid={child_rid!r}")
        raw_parents = spec.get("parent_rids")
        if not isinstance(raw_parents, (tuple, list)):
            raise ValueError(f"parent_rids must be a tuple or list, got {type(raw_parents).__name__}")
        parent_rids = tuple(raw_parents)
        parent_Ms: List[int] = []
        for p in parent_rids:
            if not isinstance(p, int) or isinstance(p, bool) or p not in self.rel_meta:
                raise ValueError(f"Unknown or invalid parent relation id {p!r}")
            parent_Ms.append(self.rel_meta[p]["M"])
        raw_map = spec.get("cell_to_label")
        if not isinstance(raw_map, dict):
            raise ValueError(f"cell_to_label must be a dict, got {type(raw_map).__name__}")
        child_M = self.rel_meta[child_rid]["M"]
        cell_to_label: Dict[Tuple[int, ...], int] = {}
        for ck, cv in raw_map.items():
            if not isinstance(ck, tuple) or len(ck) != len(parent_Ms):
                raise ValueError(f"Invalid cell_to_label key {ck!r} for parent_rids={parent_rids!r}")
            for kv, pM in zip(ck, parent_Ms):
                DynamicBeliefTrack._check_label(kv, pM)
            cell_to_label[ck] = DynamicBeliefTrack._check_label(cv, child_M)
        try:
            disc = frozenset(spec.get("discovery_units", ()))
        except TypeError as exc:
            raise ValueError(f"discovery_units must be iterable, got {spec.get('discovery_units')!r}") from exc
        return child_rid, parent_rids, cell_to_label, disc

    def install_edge(
        self,
        proposal: Dict[str, Any],
        status: str = "SHADOW",
        scope_eid: Optional[int] = None,
        cert_info: Optional[Dict[str, Any]] = None,
        oracle_fixture: bool = False,
        role: Optional[str] = None,
    ) -> int:
        if status not in ("SHADOW", "ACTIVE", "SUSPENDED", "SUPERSEDED", "RETRACTED"):
            raise ValueError(f"Unknown edge status {status!r}")
        if not isinstance(oracle_fixture, bool):
            raise ValueError(f"oracle_fixture must be bool, got {oracle_fixture!r}")
        if role is not None and role not in ("predictive", "scope_selector"):
            raise ValueError(f"Unknown edge role {role!r}")
        staged_cert = self._stage_cert_meta(cert_info, "cert_info")
        child_rid, parent_rids, cell_to_label, prop_disc = self._validate_rule_spec(proposal)
        ctx_w = self._check_context_w(proposal.get("context_w", 0))
        for chk_rid in (child_rid, *parent_rids):
            own_e = self.rel_meta[chk_rid].get("owner_eid")
            if own_e is not None and own_e in self.edges and self.edges[own_e].get("context_w", 0) != ctx_w:
                raise ValueError("Support relation belongs to an owner edge in a different context_w")
        if scope_eid is not None:
            if not isinstance(scope_eid, int) or isinstance(scope_eid, bool) or scope_eid not in self.edges:
                raise ValueError(f"Unknown scope_eid={scope_eid!r}")
            if self.edges[scope_eid].get("context_w", 0) != ctx_w:
                raise ValueError("Scope edge context_w does not match proposal context_w")
        used_slot: Optional[int] = None
        if status == "ACTIVE" and not oracle_fixture:
            used_slot = self._validate_activation_cert(
                child_rid, parent_rids, cell_to_label, scope_eid, staged_cert,
                context_w=ctx_w, required_discovery_units=prop_disc,
            )
        if used_slot is not None:
            eff_role = "scope_selector" if self._issued_certs[used_slot]["cert_type"] == "support_contrast" else "predictive"
            if role is not None and role != eff_role:
                raise ValueError(f"Explicit role={role!r} contradicts certificate-authorized role={eff_role!r}")
        else:
            eff_role = role if role is not None else "predictive"
        if self._would_create_cycle(self._next_eid, child_rid, parent_rids, scope_eid, context_w=ctx_w):
            raise ValueError("Cyclic edge provenance rejected")
        eff_disc = (
            prop_disc
            | (self._issued_certs[used_slot].get("discovery_units", frozenset()) if used_slot is not None else frozenset())
            | (self.edges[scope_eid]["discovery_units"] if scope_eid is not None else frozenset())
        )
        if status == "ACTIVE" and used_slot is not None:
            self._check_attached_selector_footprint(scope_eid, eff_disc)
        support_track = DynamicBeliefTrack(2, self.eta_grid, self.drift_grid, self.p_reenter)
        anc = self._edge_raw_ancestors(parent_rids, scope_eid=scope_eid, context_w=ctx_w)
        eid = self._next_eid
        s_rid = self._next_rid
        self._next_eid += 1
        self._next_rid += 1
        self.relations[s_rid] = support_track
        self.rel_meta[s_rid] = {
            "M": 2, "kind": "support",
            "ancestors": anc | self._relation_ancestors(child_rid, context_w=ctx_w) | {child_rid},
            "owner_eid": eid,
        }
        if used_slot is not None:
            self._issued_certs[used_slot]["consumed"] = True
            self._issued_certs[used_slot]["consumed_by_eid"] = eid
        stored_cert = dict(self._issued_certs[used_slot]) if used_slot is not None else (staged_cert if staged_cert is not None else {})
        self.edges[eid] = {
            "eid": eid, "child_rid": child_rid, "parent_rids": parent_rids,
            "cell_to_label": cell_to_label, "discovery_units": eff_disc,
            "status": status, "role": eff_role, "scope_eid": scope_eid, "ancestors": anc, "support_rid": s_rid,
            "cal_counts": {}, "block_tracks": {}, "cert": stored_cert,
            "oracle_fixture": oracle_fixture, "version": 1, "context_w": ctx_w,
        }
        self._struct_rev += 1
        self._recompute_ancestry()
        if status == "ACTIVE":
            self._invalidate_downstream_pairs({eid}, {child_rid}, context_w=ctx_w)
        return eid

    def certify_predictive(
        self,
        proposal: Dict[str, Any],
        candidate_units: Sequence[int],
        query_fn: Callable[[int, int], int],
        rng: random.Random,
        max_per_block: int = 24,
        w: int = 0,
        scope_proposal: Optional[Dict[str, Any]] = None,
        wor_finite_N: Optional[Dict[int, int]] = None,
        assimilate: bool = True,
        extra_discovery_units: Optional[Iterable[int]] = None,
        scope_eid: Optional[int] = None,
    ) -> Dict[str, Any]:
        """
        Theorem 53.2(a): Intersection-Union E_min over FROZEN required predicted labels.
        Supported conditional nulls:
          - Superpopulation (wor_finite_N=None): exists b* in required with P(Y_s = b* | F_{s-1}, u_s in B_{b*}) <= 1/2.
          - Finite-block WOR (wor_finite_N supplied for every required predicted label with exact size N_b = |B_b|):
            exists b* in required whose frozen block B_{b*} contains at most N_{b*} // 2 noiseless hits under uniform
            random draw order without replacement (uses predictable upper bound u_s = clip((N_b // 2 - seen_s) / rem, 0, 1)).
        Caller contract: pass `scope_eid` (installed ACTIVE selector) or `scope_proposal` (plus any outer
        `extra_discovery_units`). Validates and freezes proposal, scope, candidate_units, extra_discovery_units,
        and exact wor_finite_N block sizes BEFORE spending an alpha slot or calling query_fn; binds the excluded
        footprint into the canonical issued certificate and validates every returned target label y in [0, M).
        """
        w = self._check_context_w(w)
        if not isinstance(max_per_block, int) or isinstance(max_per_block, bool) or max_per_block < 0:
            raise ValueError(f"max_per_block must be non-negative int, got {max_per_block!r}")
        if not isinstance(assimilate, bool):
            raise ValueError(f"assimilate must be bool, got {assimilate!r}")
        prop_child_rid, prop_parent_rids, prop_cell_map, prop_disc = self._validate_rule_spec(proposal)
        if self._check_context_w(proposal.get("context_w", 0)) != w:
            raise ValueError(f"certify_predictive context w={w} does not match proposal context_w={proposal.get('context_w', 0)}")
        if scope_eid is not None and scope_proposal is not None:
            raise ValueError("Pass either scope_eid or scope_proposal to certify_predictive, not both")
        eff_scope = scope_proposal
        if scope_eid is not None:
            if not isinstance(scope_eid, int) or isinstance(scope_eid, bool) or scope_eid not in self.edges:
                raise ValueError(f"Unknown scope_eid={scope_eid!r}")
            se_edge = self.edges[scope_eid]
            if se_edge["status"] != "ACTIVE":
                raise ValueError(f"Scope edge {scope_eid} must be ACTIVE")
            if se_edge.get("context_w", 0) != w:
                raise ValueError(f"certify_predictive context w={w} does not match scope_eid context_w={se_edge.get('context_w', 0)}")
            eff_scope = se_edge
        prop_snap = {"child_rid": prop_child_rid, "parent_rids": prop_parent_rids, "cell_to_label": prop_cell_map, "context_w": w}
        eff_scope_snap: Optional[Dict[str, Any]] = None
        eff_scope_disc: FrozenSet[int] = frozenset()
        if eff_scope is not None:
            sc_crid, sc_prids, sc_cmap, eff_scope_disc = self._validate_rule_spec(eff_scope)
            if scope_eid is None and self._check_context_w(eff_scope.get("context_w", 0)) != w:
                raise ValueError(f"certify_predictive context w={w} does not match scope_proposal context_w={eff_scope.get('context_w', 0)}")
            eff_scope_snap = {"child_rid": sc_crid, "parent_rids": sc_prids, "cell_to_label": sc_cmap, "context_w": w}
        try:
            cand_list = list(dict.fromkeys(candidate_units))
        except TypeError as exc:
            raise ValueError(f"candidate_units must be iterable, got {type(candidate_units).__name__}") from exc
        try:
            extra_disc = frozenset(extra_discovery_units) if extra_discovery_units is not None else frozenset()
        except TypeError as exc:
            raise ValueError(f"extra_discovery_units must be iterable or None, got {extra_discovery_units!r}") from exc
        child_M = self.rel_meta[prop_child_rid]["M"]
        frozen_wor_N: Optional[Dict[int, int]] = None
        if wor_finite_N is not None:
            if not isinstance(wor_finite_N, dict):
                raise ValueError(f"wor_finite_N must be a dict or None, got {type(wor_finite_N).__name__}")
            frozen_wor_N = {}
            for kb, nv in wor_finite_N.items():
                if not isinstance(kb, int) or isinstance(kb, bool) or not (0 <= kb < child_M):
                    raise ValueError(f"wor_finite_N key must be int label in [0, {child_M}), got {kb!r}")
                if not isinstance(nv, int) or isinstance(nv, bool) or nv < 0:
                    raise ValueError(f"wor_finite_N[{kb}] must be non-negative int, got {nv!r}")
                frozen_wor_N[kb] = nv
        # Build frozen blocks & validate exact wor_finite_N agreement BEFORE spending an alpha slot!
        rule_fp = self._rule_fingerprint(prop_child_rid, prop_parent_rids, prop_cell_map, eff_scope_snap, context_w=w)
        frozen_struct_rev = self._struct_rev
        up_vers = self._upstream_versions(prop_parent_rids, eff_scope_snap, context_w=w)
        disc = prop_disc | eff_scope_disc | extra_disc
        required = sorted(set(prop_cell_map.values()))
        blocks: Dict[int, List[int]] = {b: [] for b in required}
        if len(required) >= 2:
            for u in cand_list:
                if u in disc or (eff_scope_snap is not None and self._cell_map_pred(eff_scope_snap, u, w) != 1):
                    continue
                yh = self._cell_map_pred(prop_snap, u, w)
                if yh in blocks:
                    blocks[yh].append(u)
        if frozen_wor_N is not None:
            if set(frozen_wor_N.keys()) != set(required):
                raise ValueError(f"wor_finite_N keys {sorted(frozen_wor_N)} must match required predicted labels {required}")
            for b in required:
                if frozen_wor_N[b] != len(blocks[b]):
                    raise ValueError(f"wor_finite_N[{b}]={frozen_wor_N[b]} != actual frozen block size {len(blocks[b])}")
        j_slot, alpha_j = self.spend_slot()
        log_thresh = math.log(1.0 / alpha_j)
        if len(required) < 2 or any(not blocks[b] for b in required):
            return {"certified": False, "cert_type": "predictive", "rule_fp": rule_fp, "context_w": w, "upstream_versions": up_vers, "discovery_units": disc, "j_slot": j_slot, "alpha_j": alpha_j, "queries": 0, "e_min": 1.0, "log_e_min": 0.0, "cert_hits": 0, "cert_n": 0}
        for b in required:
            rng.shuffle(blocks[b])

        log_e_vecs = {b: [0.0] * len(BET_LAMBDAS) for b in required}
        log_e_cur = {b: 0.0 for b in required}
        seen_n, seen_s, ptr = {b: 0 for b in required}, {b: 0 for b in required}, {b: 0 for b in required}
        queries = cal_k = cal_n = 0
        for _ in range(max_per_block):
            prog = False
            for b in required:
                if log_e_cur[b] >= log_thresh or ptr[b] >= len(blocks[b]):
                    continue
                u = blocks[b][ptr[b]]
                ptr[b] += 1
                y = DynamicBeliefTrack._check_label(query_fn(u, w), child_M)
                queries += 1
                prog = True
                hit = int(y == b)
                cal_k += hit
                cal_n += 1
                if assimilate:
                    self.observe(prop_child_rid, u, y, w=w, record_support=False)
                if frozen_wor_N is not None:
                    rem = frozen_wor_N[b] - seen_n[b]
                    u_s = 1.0 if rem <= 0 else min(1.0, max(0.0, (frozen_wor_N[b] // 2 - seen_s[b]) / rem))
                    x_step = hit - u_s
                else:
                    x_step = 1.0 if hit else -1.0
                log_e_cur[b] = _eproc_step_log(log_e_vecs[b], x_step)
                seen_n[b] += 1
                seen_s[b] += hit
            if min(log_e_cur.values()) >= log_thresh or not prog:
                break
        if self._struct_rev != frozen_struct_rev or self._upstream_versions(prop_parent_rids, eff_scope_snap, context_w=w) != up_vers:
            raise ValueError("Graph state mutated during certify_predictive; issuance refused")
        log_e_min = min(log_e_cur.values())
        res = {
            "certified": log_e_min >= log_thresh, "cert_type": "predictive", "rule_fp": rule_fp,
            "context_w": w, "upstream_versions": up_vers, "discovery_units": disc,
            "j_slot": j_slot, "alpha_j": alpha_j, "queries": queries,
            "e_min": _safe_exp(log_e_min), "log_e_min": log_e_min,
            "cert_hits": cal_k, "cert_n": cal_n,
        }
        if res["certified"]:
            self._record_issued_cert(j_slot, {**res, "consumed": False, "consumed_by_eid": None})
        return res

    def certify_support_contrast(
        self,
        edge_id: int,
        scope_proposal: Dict[str, Any],
        candidate_units: Sequence[int],
        query_target_fn: Callable[[int, int], int],
        rng: random.Random,
        max_pairs: int = 24,
        w: int = 0,
        assimilate: bool = True,
        extra_discovery_units: Optional[Iterable[int]] = None,
    ) -> Dict[str, Any]:
        """
        Theorem 53.2(b): Anytime Paired Contrast E_diff on frozen precommitted base predictions.
        Conditional null (i.i.d./superpopulation pairs): E[S_{1,k} - S_{0,k} | F_{k-1}] <= 0 at every pair boundary.
        Requires a predictive base edge (rejects role='scope_selector' before alpha spend), authorizes a partition
        selector (`role='scope_selector'`, NOT a binary predictor of S_R), binds the effective discovery footprint
        into the canonical issued certificate, and validates every returned target label y in [0, M).
        """
        w = self._check_context_w(w)
        if not isinstance(max_pairs, int) or isinstance(max_pairs, bool) or max_pairs < 0:
            raise ValueError(f"max_pairs must be non-negative int, got {max_pairs!r}")
        if not isinstance(assimilate, bool):
            raise ValueError(f"assimilate must be bool, got {assimilate!r}")
        if not isinstance(edge_id, int) or isinstance(edge_id, bool) or edge_id not in self.edges:
            raise ValueError(f"Unknown target edge_id={edge_id!r}")
        edge = self.edges[edge_id]
        if edge.get("role", "predictive") == "scope_selector":
            raise ValueError("certify_support_contrast applies to predictive base edges only (not role='scope_selector')")
        sc_child_rid, sc_parent_rids, sc_cell_map, sc_disc = self._validate_rule_spec(scope_proposal)
        if edge.get("context_w", 0) != w or self._check_context_w(scope_proposal.get("context_w", 0)) != w:
            raise ValueError(f"certify_support_contrast context w={w} does not match edge/scope context_w")
        try:
            extra_disc = frozenset(extra_discovery_units) if extra_discovery_units is not None else frozenset()
        except TypeError as exc:
            raise ValueError(f"extra_discovery_units must be iterable or None, got {extra_discovery_units!r}") from exc
        sc_snap = {"child_rid": sc_child_rid, "parent_rids": sc_parent_rids, "cell_to_label": sc_cell_map, "context_w": w}
        if sc_child_rid != edge["support_rid"]:
            raise ValueError(
                f"scope_proposal child_rid={sc_child_rid} does not match edge {edge_id} support_rid={edge['support_rid']}"
            )
        if edge["child_rid"] in sc_parent_rids or edge["support_rid"] in sc_parent_rids:
            raise ValueError("scope_proposal parent_rids cannot include target edge child_rid or support_rid")
        try:
            cand_list = list(dict.fromkeys(candidate_units))
        except TypeError as exc:
            raise ValueError(f"candidate_units must be iterable, got {type(candidate_units).__name__}") from exc
        child_M = self.rel_meta[edge["child_rid"]]["M"]
        j_slot, alpha_j = self.spend_slot()
        log_thresh = math.log(1.0 / alpha_j)
        # Freeze monotone structural revision, target version, AND context-scoped upstream versions!
        frozen_struct_rev = self._struct_rev
        frozen_target_ver = edge["version"]
        owner_se = self.edges.get(edge["scope_eid"]) if edge.get("scope_eid") is not None else None
        owner_child_up = (
            self._upstream_versions((edge["child_rid"],), None, context_w=w)
            if self.rel_meta[edge["child_rid"]]["kind"] == "support"
            else ()
        )
        frozen_up_vers = (
            self._upstream_versions(edge["parent_rids"], owner_se, context_w=w),
            self._upstream_versions(sc_parent_rids, None, context_w=w),
            owner_child_up,
        )
        rule_fp = self._rule_fingerprint(sc_child_rid, sc_parent_rids, sc_cell_map, None, context_w=w)
        disc = frozenset(edge["discovery_units"]) | sc_disc | extra_disc
        v0: List[Tuple[int, int]] = []
        v1: List[Tuple[int, int]] = []
        for u in cand_list:
            if u in disc:
                continue
            sv, yh = self._cell_map_pred(sc_snap, u, w), self._cell_map_pred(edge, u, w)
            if yh is not None and sv in (0, 1):
                (v1 if sv == 1 else v0).append((u, yh))
        rng.shuffle(v0)
        rng.shuffle(v1)
        log_e_vec = [0.0] * len(BET_LAMBDAS)
        log_ev = 0.0
        queries = k0 = n0 = k1 = n1 = 0
        for (u0, yh0), (u1, yh1) in zip(v0[:max_pairs], v1[:max_pairs]):
            y0 = DynamicBeliefTrack._check_label(query_target_fn(u0, w), child_M)
            y1 = DynamicBeliefTrack._check_label(query_target_fn(u1, w), child_M)
            queries += 2
            s0, s1 = int(y0 == yh0), int(y1 == yh1)
            k0 += s0; n0 += 1; k1 += s1; n1 += 1
            if assimilate:
                self.observe(edge["child_rid"], u0, y0, w=w, record_support=False)
                self.observe(edge["child_rid"], u1, y1, w=w, record_support=False)
            log_ev = _eproc_step_log(log_e_vec, float(s1 - s0))
            if log_ev >= log_thresh:
                break
        cur_owner_se = self.edges.get(edge["scope_eid"]) if edge.get("scope_eid") is not None else None
        cur_owner_child_up = (
            self._upstream_versions((edge["child_rid"],), None, context_w=w)
            if self.rel_meta[edge["child_rid"]]["kind"] == "support"
            else ()
        )
        cur_up_vers = (
            self._upstream_versions(edge["parent_rids"], cur_owner_se, context_w=w),
            self._upstream_versions(sc_parent_rids, None, context_w=w),
            cur_owner_child_up,
        )
        if self._struct_rev != frozen_struct_rev or edge["version"] != frozen_target_ver or cur_up_vers != frozen_up_vers:
            raise ValueError("Graph state mutated during certify_support_contrast; issuance refused")
        res = {
            "certified": log_ev >= log_thresh, "cert_type": "support_contrast", "rule_fp": rule_fp,
            "context_w": w, "target_edge_id": edge_id, "target_edge_version": frozen_target_ver,
            "upstream_versions": frozen_up_vers, "discovery_units": disc,
            "j_slot": j_slot, "alpha_j": alpha_j, "queries": queries,
            "e_val": _safe_exp(log_ev), "log_e_val": log_ev, "v0_rate": (k0, n0), "v1_rate": (k1, n1),
        }
        if res["certified"]:
            self._record_issued_cert(j_slot, {**res, "consumed": False, "consumed_by_eid": None})
        return res

    def certify_failure_retraction(
        self,
        edge_id: int,
        candidate_units: Sequence[int],
        query_target_fn: Callable[[int, int], int],
        rng: random.Random,
        max_queries: int = 24,
        w: int = 0,
    ) -> Dict[str, Any]:
        """
        Contract 3: Scope-aware anytime retraction e-process E_fail testing H0: P(S_R=1 | in-scope, F_{s-1}) >= 1/2.
        Excludes both base-edge and active scope-edge discovery_units and validates every returned target label y in [0, M);
        caller must supply fresh target reads satisfying the superpopulation conditional null.
        """
        w = self._check_context_w(w)
        if not isinstance(max_queries, int) or isinstance(max_queries, bool) or max_queries < 0:
            raise ValueError(f"max_queries must be non-negative int, got {max_queries!r}")
        if not isinstance(edge_id, int) or isinstance(edge_id, bool) or edge_id not in self.edges:
            raise ValueError(f"Unknown edge_id={edge_id!r}")
        edge = self.edges[edge_id]
        if edge.get("context_w", 0) != w:
            raise ValueError(f"certify_failure_retraction context w={w} does not match edge context_w={edge.get('context_w', 0)}")
        if edge.get("role", "predictive") == "scope_selector":
            raise ValueError("certify_failure_retraction applies to predictive edges only (not role='scope_selector')")
        try:
            cand_list = list(dict.fromkeys(candidate_units))
        except TypeError as exc:
            raise ValueError(f"candidate_units must be iterable, got {type(candidate_units).__name__}") from exc
        child_M = self.rel_meta[edge["child_rid"]]["M"]
        j_slot, alpha_j = self.spend_slot()
        log_thresh = math.log(1.0 / alpha_j)
        frozen_struct_rev = self._struct_rev
        se_id = edge.get("scope_eid")
        se = self.edges.get(se_id) if se_id is not None else None
        if se_id is not None and (se is None or se["status"] != "ACTIVE"):
            return {"retracted": False, "j_slot": j_slot, "alpha_j": alpha_j, "queries": 0, "e_val": 1.0, "log_e_val": 0.0, "hits": 0, "n": 0}
        disc = edge["discovery_units"] | (se["discovery_units"] if se is not None else frozenset())
        frozen: List[Tuple[int, int]] = []
        for u in cand_list:
            if u in disc:
                continue
            if se is not None and self._cell_map_pred(se, u, w) != 1:
                continue
            yh = self._cell_map_pred(edge, u, w)
            if yh is not None:
                frozen.append((u, yh))
        rng.shuffle(frozen)
        log_e_vec, log_ev, queries, hits = [0.0] * len(BET_LAMBDAS), 0.0, 0, 0
        for u, yh in frozen[:max_queries]:
            y = DynamicBeliefTrack._check_label(query_target_fn(u, w), child_M)
            queries += 1
            hit = int(y == yh)
            hits += hit
            log_ev = _eproc_step_log(log_e_vec, -1.0 if hit else 1.0)
            if log_ev >= log_thresh:
                break
        if self._struct_rev != frozen_struct_rev:
            raise ValueError("Graph state mutated during certify_failure_retraction; retraction refused")
        return {
            "retracted": log_ev >= log_thresh, "j_slot": j_slot, "alpha_j": alpha_j,
            "queries": queries, "e_val": _safe_exp(log_ev), "log_e_val": log_ev, "hits": hits, "n": queries,
        }

    def certify_split_read_dependence(
        self,
        eid1: int,
        eid2: int,
        candidate_units: Sequence[int],
        split_query_fn: Callable[[int, int], Tuple[int, int]],
        rng: random.Random,
        max_pairs: int = 160,
        w: int = 0,
        single_read_confounded: bool = False,
        reveal_parents_fn: Optional[Callable[[int, int], None]] = None,
        eps_equiv: float = 0.14,
        min_equiv_pairs: int = 30,
        require_full_resolution: bool = False,
    ) -> Dict[str, Any]:
        """
        Theorem 53.3(b): Queue-free blinded-pair split-read U-statistic with split-slot alpha_j/2 on two DISTINCT
        ACTIVE UNSCOPED BINARY (`M == 2`, `role == 'predictive'`) edges sharing the same child_rid and context_w:
          - Increment-level supermartingale contracts on accepted resolved-pair increments `d_k = (S_{1a}-S_{1b})(S_{2a}-S_{2b})`:
            (1) Dependence (`E_dep`): tests `H0_dep: E[d_k | F_{k-1}, resolved] = 0` for all `k`.
            (2) Equivalence (`min(E_up, E_lo)`): tests the FIXED-DIRECTION UNION NULL `H0_eq = H0_+ U H0_-`, where
                `H0_+: E[d_k | F_{k-1}, resolved] >= +eps_equiv` for all `k` and `H0_-: E[d_k | F_{k-1}, resolved] <= -eps_equiv`
                for all `k` (constant-mean IID pairs with `|E[d]| >= eps_equiv` are a special case; does NOT cover
                time-varying sign-switching conditional means such as `+1, -1, +1, -1, ...`).
            Unresolved pairs are skipped and counted in `skipped_unresolved_pairs` (or raise ValueError when `require_full_resolution=True`).
          - Latent-error covariance interpretation (`E[d_k] = 2(1-2eta)^2 Cov(A_1, A_2)` on the candidate population)
            additionally requires fresh IID draws, independent fixed symmetric binary read channels, AND resolution
            independent of correctness errors (enforced in `[3B]` via `require_full_resolution=True`).
          - Explicitly NOT a guarantee of conditional independence or exact calibration of deployed soft votes;
            `predict_posterior` uses `equiv_checked` strictly as a heuristic fusion gate!
          - Non-erasing fusion findings (for current edge versions): `dep_links` and `equiv_checked` are stored separately
            and `dep_links` vetoes product fusion. When `single_read_confounded=True`, the second value returned by
            `split_query_fn` is unused (diagnostic-only mode; NEVER mutates `dep_links` or `equiv_checked`).
        """
        w = self._check_context_w(w)
        if not isinstance(max_pairs, int) or isinstance(max_pairs, bool) or max_pairs < 0:
            raise ValueError(f"max_pairs must be non-negative int, got {max_pairs!r}")
        if not (isinstance(single_read_confounded, bool) and isinstance(require_full_resolution, bool)):
            raise ValueError("single_read_confounded and require_full_resolution must be bool")
        eps_f = _as_finite_float(eps_equiv, f"eps_equiv must be finite in (0, 1), got {eps_equiv!r}")
        if not (0.0 < eps_f < 1.0):
            raise ValueError(f"eps_equiv must be finite in (0, 1), got {eps_equiv!r}")
        if not isinstance(min_equiv_pairs, int) or isinstance(min_equiv_pairs, bool) or min_equiv_pairs < 1:
            raise ValueError(f"min_equiv_pairs must be an int >= 1, got {min_equiv_pairs!r}")
        if (
            not isinstance(eid1, int) or isinstance(eid1, bool)
            or not isinstance(eid2, int) or isinstance(eid2, bool)
            or eid1 not in self.edges or eid2 not in self.edges
        ):
            raise ValueError(f"Unknown edge id in ({eid1!r}, {eid2!r})")
        if eid1 == eid2:
            raise ValueError("certify_split_read_dependence requires two distinct edges (eid1 != eid2)")
        e1, e2 = self.edges[eid1], self.edges[eid2]
        if e1["status"] != "ACTIVE" or e2["status"] != "ACTIVE":
            raise ValueError("certify_split_read_dependence requires both edges to be ACTIVE")
        if e1.get("role", "predictive") == "scope_selector" or e2.get("role", "predictive") == "scope_selector":
            raise ValueError("certify_split_read_dependence requires predictive edges (not role='scope_selector')")
        if e1.get("scope_eid") is not None or e2.get("scope_eid") is not None:
            raise ValueError("certify_split_read_dependence supports unscoped edges only")
        if e1["child_rid"] != e2["child_rid"]:
            raise ValueError("certify_split_read_dependence requires both edges to share the same child_rid")
        if self.rel_meta[e1["child_rid"]]["M"] != 2:
            raise ValueError(f"certify_split_read_dependence requires binary child relation M==2, got M={self.rel_meta[e1['child_rid']]['M']}")
        if e1.get("context_w", 0) != w or e2.get("context_w", 0) != w:
            raise ValueError(f"certify_split_read_dependence context w={w} does not match edge context_w")
        try:
            cand_list = list(dict.fromkeys(candidate_units))
        except TypeError as exc:
            raise ValueError(f"candidate_units must be iterable, got {type(candidate_units).__name__}") from exc
        j_slot, alpha_j = self.spend_slot()
        log_thresh = math.log(2.0 / alpha_j)  # Split slot 50/50 between dependence and equivalence tests -> union bound <= alpha_j
        log_two = math.log(2.0)
        frozen_struct_rev = self._struct_rev
        v1_init, v2_init = e1["version"], e2["version"]
        excl = e1["discovery_units"] | e2["discovery_units"]
        pool = [u for u in cand_list if u not in excl]
        rng.shuffle(pool)
        log_e_pos, log_e_neg = [0.0] * len(BET_LAMBDAS), [0.0] * len(BET_LAMBDAS)
        log_e_up, log_e_lo = [0.0] * len(BET_LAMBDAS), [0.0] * len(BET_LAMBDAS)
        log_ev_dep = log_ev_eq = 0.0
        queries = pairs_used = skipped_pairs = 0
        pair = frozenset({eid1, eid2})
        estimand_tag = "single_read_confounded_diagnostic" if single_read_confounded else "resolved_pair_increment_covariance"
        for k in range(min(len(pool) // 2, max_pairs)):
            ua, ub = pool[2 * k], pool[2 * k + 1]
            if reveal_parents_fn is not None:
                reveal_parents_fn(ua, w)
                reveal_parents_fn(ub, w)
            y1a, y2a = self._cell_map_pred(e1, ua, w), self._cell_map_pred(e2, ua, w)
            y1b, y2b = self._cell_map_pred(e1, ub, w), self._cell_map_pred(e2, ub, w)
            if None in (y1a, y2a, y1b, y2b):
                if require_full_resolution:
                    raise ValueError(f"Unresolved pair ({ua}, {ub}) encountered under require_full_resolution=True")
                skipped_pairs += 1
                continue
            raw_a1, raw_a2 = split_query_fn(ua, w)
            raw_b1, raw_b2 = split_query_fn(ub, w)
            ra1 = DynamicBeliefTrack._check_label(raw_a1, 2)
            rb1 = DynamicBeliefTrack._check_label(raw_b1, 2)
            if single_read_confounded:
                ra2, rb2 = ra1, rb1
                queries += 2
            else:
                ra2 = DynamicBeliefTrack._check_label(raw_a2, 2)
                rb2 = DynamicBeliefTrack._check_label(raw_b2, 2)
                queries += 4
            pairs_used += 1
            d = float((int(ra1 == y1a) - int(rb1 == y1b)) * (int(ra2 == y2a) - int(rb2 == y2b)))
            lse_dep = logsumexp([_eproc_step_log(log_e_pos, d), _eproc_step_log(log_e_neg, -d)])
            log_ev_dep = -math.inf if lse_dep == -math.inf else (lse_dep - log_two)
            if not single_read_confounded:
                log_ev_eq = min(_eproc_step_log(log_e_up, eps_f - d), _eproc_step_log(log_e_lo, eps_f + d))
            if log_ev_dep >= log_thresh:
                if self._struct_rev != frozen_struct_rev or e1["version"] != v1_init or e2["version"] != v2_init:
                    raise ValueError("Graph state mutated during certify_split_read_dependence; authorization refused")
                if not single_read_confounded:
                    self._record_fusion_gate_change(pair, new_dep=True, new_eq=False)
                return {
                    "dependent": True, "equiv_certified": False, "estimand": estimand_tag,
                    "equiv_null": "fixed_direction_union", "diagnostic_only": single_read_confounded,
                    "j_slot": j_slot, "alpha_j": alpha_j, "queries": queries, "pairs": pairs_used,
                    "skipped_unresolved_pairs": skipped_pairs,
                    "e_dep": _safe_exp(log_ev_dep), "e_eq": _safe_exp(log_ev_eq),
                    "log_e_dep": log_ev_dep, "log_e_eq": log_ev_eq,
                }
            if (not single_read_confounded) and pairs_used >= min_equiv_pairs and log_ev_eq >= log_thresh:
                if self._struct_rev != frozen_struct_rev or e1["version"] != v1_init or e2["version"] != v2_init:
                    raise ValueError("Graph state mutated during certify_split_read_dependence; authorization refused")
                self._record_fusion_gate_change(pair, new_dep=False, new_eq=True)
                return {
                    "dependent": False, "equiv_certified": True, "estimand": estimand_tag,
                    "equiv_null": "fixed_direction_union", "diagnostic_only": False,
                    "j_slot": j_slot, "alpha_j": alpha_j, "queries": queries, "pairs": pairs_used,
                    "skipped_unresolved_pairs": skipped_pairs,
                    "e_dep": _safe_exp(log_ev_dep), "e_eq": _safe_exp(log_ev_eq),
                    "log_e_dep": log_ev_dep, "log_e_eq": log_ev_eq,
                }
        if self._struct_rev != frozen_struct_rev or e1["version"] != v1_init or e2["version"] != v2_init:
            raise ValueError("Graph state mutated during certify_split_read_dependence; authorization refused")
        return {
            "dependent": False, "equiv_certified": False, "estimand": estimand_tag,
            "equiv_null": "fixed_direction_union", "diagnostic_only": single_read_confounded,
            "j_slot": j_slot, "alpha_j": alpha_j, "queries": queries, "pairs": pairs_used,
            "skipped_unresolved_pairs": skipped_pairs,
            "e_dep": _safe_exp(log_ev_dep), "e_eq": _safe_exp(log_ev_eq),
            "log_e_dep": log_ev_dep, "log_e_eq": log_ev_eq,
        }


# =============================================================================
# 2. MODULE 1: EXACT FOUNDATIONS, HALLWAY GIFTS I-III & A1-A9 REGRESSION AUDIT
# =============================================================================

def run_module_1(seed_offset: int) -> None:
    print("=" * 78)
    print("MODULE 1: EXACT FOUNDATIONS, HALLWAY GIFTS I-III & A1-A9 REGRESSION AUDIT")
    print("=" * 78)

    # [1A] Theorem 53.1(a): Exact uniform-invariant forward likelihood vs brute-force 1-tick HMM
    print("\n[1A] Theorem 53.1(a) Exact Forward Likelihood vs 1-Tick Brute-Force HMM & Time Alignment")
    max_rel_errs = {}
    for M in (2, 3, 4):
        obs_seq = [(0, 0), (0, 1), (7, 1), (45, M - 1), (120, 0)]
        t_eval = 200
        bt = DynamicBeliefTrack(M)
        for t, y in obs_seq:
            bt.observe(0, y, t)
        fast_ll = bt.dynamic_log_likelihood_at(0, t_eval)
        D = len(DRIFT_GRID)
        worst = 0.0
        for e_i, eta in enumerate(ETA_GRID):
            joint = [[1.0 / (D * M) for _ in range(M)] for _ in range(D)]
            t_cur, oi = 0, 0
            while t_cur <= t_eval:
                while oi < len(obs_seq) and obs_seq[oi][0] == t_cur:
                    y = obs_seq[oi][1]
                    for m in range(D):
                        for c in range(M):
                            joint[m][c] *= (1.0 - eta) if c == y else eta / (M - 1)
                    oi += 1
                if t_cur < t_eval:
                    nxt = [[0.0] * M for _ in range(D)]
                    for i in range(D):
                        for j in range(D):
                            pm = (1.0 - DEFAULT_P_REENTER) if i == j else DEFAULT_P_REENTER / (D - 1)
                            g = DRIFT_GRID[j]
                            for co in range(M):
                                for cn in range(M):
                                    nxt[j][cn] += joint[i][co] * pm * ((1.0 - g) if cn == co else g / (M - 1))
                    joint = nxt
                t_cur += 1
            for c in range(M):
                exact = M * math.fsum(joint[m][c] for m in range(D))
                worst = max(worst, abs(exact - math.exp(fast_ll[e_i][c])) / max(1e-300, exact))
        if not (worst < 1e-13):
            raise RuntimeError(f"1-tick HMM mismatch M={M}: {worst}")
        max_rel_errs[M] = worst

    bt_stat = DynamicBeliefTrack(3)
    for y in (0, 0, 2, 0):
        bt_stat.observe(0, y, 0)
    ll0 = bt_stat.dynamic_log_likelihood_at(0, 0)
    stat_err = max(
        abs(ll0[e_i][c] - (sum(y == c for y in (0, 0, 2, 0)) * math.log(1.0 - eta) + sum(y != c for y in (0, 0, 2, 0)) * math.log(eta / 2.0)))
        for e_i, eta in enumerate(ETA_GRID) for c in range(3)
    )
    if not (stat_err < 1e-13):
        raise RuntimeError(f"Static dt=0 mismatch: {stat_err}")
    long_dev = max(abs(p - 1.0 / 3.0) for p in bt_stat.posterior_at(0, 5000))
    if not (long_dev < 1e-6):
        raise RuntimeError(f"Long silence convergence mismatch: {long_dev}")

    # Opus P0-3 + GPT P0-6 parent/target time-alignment checks:
    # (1) With endpoint snapshot: Y read at t=0 before X flips at t=2 -> recovers {(0,): 0, (1,): 1}.
    # (2) Without endpoint snapshot: X shifts after Y -> excluded (returns None, NEVER substitutes present-day X!).
    obs_al = RelationalEvidenceObserver(16)
    rx, ry = obs_al.register_relation(2), obs_al.register_relation(2)
    for u in range(16):
        obs_al.observe(rx, u, u % 2, record_support=False)
        obs_al.observe(ry, u, u % 2, record_support=False, snapshot_parents=[rx])
    obs_al.advance_clock(2)
    for u in range(16):
        for _ in range(4):
            obs_al.observe(rx, u, 1 - (u % 2), record_support=False)
    prop_al = obs_al.discover_predictive_relation(ry, [rx], list(range(16)), rng_tie=random.Random(1))
    if prop_al is None or prop_al["cell_to_label"] != {(0,): 0, (1,): 1}:
        raise RuntimeError("Parent-shift snapshot alignment regression failed")

    obs_nosnap = RelationalEvidenceObserver(16)
    rxn, ryn = obs_nosnap.register_relation(2), obs_nosnap.register_relation(2)
    for u in range(16):
        obs_nosnap.observe(rxn, u, u % 2, record_support=False)
        obs_nosnap.observe(ryn, u, u % 2, record_support=False, snapshot_parents=None)  # Missing snapshot!
    obs_nosnap.advance_clock(2)
    for u in range(16):
        for _ in range(4):
            obs_nosnap.observe(rxn, u, 1 - (u % 2), record_support=False)
    prop_nosnap = obs_nosnap.discover_predictive_relation(ryn, [rxn], list(range(16)), rng_tie=random.Random(1))
    if prop_nosnap is not None:
        raise RuntimeError(f"Missing-snapshot alignment leaked present-day parent: {prop_nosnap}")

    print(f"  1-tick HMM max rel error : M=2:{max_rel_errs[2]:.2e} | M=3:{max_rel_errs[3]:.2e} | M=4:{max_rel_errs[4]:.2e} (PASS)")
    print(f"  Static dt=0 max abs err  : {stat_err:.2e} | Long silence dt=5000 max|P-1/3|={long_dev:.2e} (PASS)")
    print(f"  Endpoint alignment checks: snap={prop_al['cell_to_label']} | missing_snap->None={prop_nosnap is None} (PASS)")

    # [1B] Exact Fraction Proofs: Hallway Gifts I-III, Thm 53.3(a)-(b), & Noiseless Finite-Urn WOR
    print("\n[1B] Exact Fraction Proofs: Hallway Gifts I-III, Thm 53.3(a)-(b), & Noiseless Finite-Urn WOR")
    eta_g1 = F(9, 100)
    q3 = 3 * eta_g1**2 * (1 - eta_g1) + eta_g1**3
    if q3 != F(22842, 1000000):
        raise RuntimeError("Gift I q3 mismatch")
    N_ex, q_ex, eta_ex = 5, 4, F(1, 10)
    def _tp_ex(obs: Tuple[int, ...], exc: int) -> F:
        p = F(1)
        for t, y in enumerate(obs):
            a = 0 if t == 0 else (sum((i + 1) * v for i, v in enumerate(obs[:t])) + t) % N_ex
            p *= (1 - eta_ex) if y == int(a == exc) else eta_ex
        return p
    p0_ex = {x: _tp_ex(x, -1) for x in itertools.product((0, 1), repeat=q_ex)}
    p1_ex = {x: sum(_tp_ex(x, j) for j in range(N_ex)) / N_ex for x in p0_ex}
    tv_ex = sum(abs(p0_ex[x] - p1_ex[x]) for x in p0_ex) / 2
    bnd_ex = min(F(1), F(q_ex) * (1 - 2 * eta_ex) / N_ex)
    if tv_ex != F(1458, 3125) or bnd_ex != F(16, 25):
        raise RuntimeError("Gift I hidden exception TV mismatch")

    A_set = {(0, 0, 0, 0), (0, 1, 1, 1), (1, 0, 1, 1), (1, 1, 0, 1)}
    pr_g2 = {F(1, 10): F(1, 12), F(2, 5): F(11, 12)}
    def _ps(a: bool, h: int, et: F) -> F:
        return sum((et ** sum(y != h for y in x) * (1 - et) ** sum(y == h for y in x) for x in itertools.product((0, 1), repeat=4) if (x in A_set) == a), F(0))
    def _pl(a: bool, h: int, b: Optional[int] = None) -> F:
        return sum(w * _ps(a, h, e) * (F(1) if b is None else (1 - e if b == 0 else e)) for e, w in pr_g2.items())
    diffs_g2 = [_ps(True, 0, e) - _ps(True, 1, e) for e in pr_g2]
    tv_d1 = sum(abs(_pl(a, 0) - _pl(a, 1)) for a in (False, True)) / 2
    tv_d12 = sum(abs(_pl(a, 0, b) - _pl(a, 1, b)) for a, b in itertools.product((False, True), (0, 1))) / 2
    if diffs_g2 != [F(11, 25), -F(1, 25)] or tv_d1 != 0 or tv_d12 != F(11, 500):
        raise RuntimeError("Gift II exact Fraction mismatch")

    p0_g3, p1_g3, al_g3, be_g3 = F(1, 2), F(9, 10), F(1, 20), F(9, 10)
    g3_lbs = {}
    for J in (10, 100, 1000, 10000, 1000000):
        m_lb = 0
        while J * be_g3 * (p0_g3 / p1_g3) ** m_lb > al_g3:
            m_lb += 1
        g3_lbs[J] = m_lb
    if g3_lbs != {10: 9, 100: 13, 1000: 17, 10000: 21, 1000000: 29}:
        raise RuntimeError("Gift III J-interval LB mismatch")
    aj1000 = al_g3 / (1000 * 1001)
    n1000 = math.ceil(8 * math.log(1.0 / float(aj1000)))
    n1000 += int(n1000 % 2 == 0)
    err1000 = sum(F(math.comb(n1000, k)) * F(1, 4) ** k * F(3, 4) ** (n1000 - k) for k in range((n1000 + 1) // 2, n1000 + 1))
    if not (err1000 <= aj1000):
        raise RuntimeError("Gift III j=1000 binomial bound mismatch")

    rho_dc = F(4, 5)
    q_dc = (rho_dc * rho_dc) / (rho_dc * rho_dc + (1 - rho_dc) * (1 - rho_dc))
    brier_ex = (q_dc - rho_dc) ** 2
    if q_dc != F(16, 17) or brier_ex != F(144, 7225):
        raise RuntimeError("Theorem 53.3(a) double-counting mismatch")
    kl_dc = float(rho_dc) * math.log(float(rho_dc / q_dc)) + float(1 - rho_dc) * math.log(float((1 - rho_dc) / (1 - q_dc)))

    a1_f, a2_f, et_f = F(17, 20), F(17, 20), F(1, 10)
    def _exact_read_cov(split: bool) -> F:
        es1 = es2 = es12 = F(0)
        for a1, a2 in itertools.product((0, 1), repeat=2):
            pa = (a1_f if a1 else 1 - a1_f) * (a2_f if a2 else 1 - a2_f)
            if not split:
                for fl in (0, 1):
                    p = pa * (et_f if fl else 1 - et_f)
                    s1, s2 = a1 ^ fl, a2 ^ fl
                    es1 += p * s1; es2 += p * s2; es12 += p * s1 * s2
            else:
                for fl1, fl2 in itertools.product((0, 1), repeat=2):
                    p = pa * (et_f if fl1 else 1 - et_f) * (et_f if fl2 else 1 - et_f)
                    s1, s2 = a1 ^ fl1, a2 ^ fl2
                    es1 += p * s1; es2 += p * s2; es12 += p * s1 * s2
        return es12 - es1 * es2
    cov_single, cov_split = _exact_read_cov(False), _exact_read_cov(True)
    if cov_single != F(441, 10000) or cov_split != F(0):
        raise RuntimeError("Theorem 53.3(b) exact covariance mismatch")

    rng_wor = random.Random(make_seed(seed_offset, "1B_wor"))
    wor_fp = 0
    for _ in range(400):
        obs_w = RelationalEvidenceObserver(40)
        rx, ry = obs_w.register_relation(2), obs_w.register_relation(2)
        for u in range(40):
            obs_w.observe(rx, u, 0 if u < 20 else 1, record_support=False)
        b0_u, b1_u = [0] * 10 + [1] * 10, [0] * 10 + [1] * 10
        rng_wor.shuffle(b0_u); rng_wor.shuffle(b1_u)
        tr_w = b0_u + b1_u
        prop_w = {"child_rid": ry, "parent_rids": (rx,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()}
        wor_fp += int(obs_w.certify_predictive(prop_w, list(range(40)), lambda u, w: tr_w[u], rng_wor, max_per_block=20, wor_finite_N={0: 20, 1: 20}, assimilate=False)["certified"])

    print(f"  Gift I  : q3={float(q3):.6f}, (1-q3)^N: N=24:{(1-float(q3))**24:.4f} N=100:{(1-float(q3))**100:.4f} N=1000:{(1-float(q3))**1000:.2e} | HiddenExc TV={tv_ex}<={bnd_ex} (PASS)")
    print(f"  Gift II : Coarsened diffs={diffs_g2} | TV(D1)={tv_d1} -> TV(D1,D2)={tv_d12} (BayesAcc 50.0%->51.1%, PASS)")
    print(f"  Gift III: J-interval LBs(p1=0.9)={g3_lbs} | N=1(eta=0.25) j=1000 n={n1000} exact_err={float(err1000):.3e}<=alpha_j={float(aj1000):.3e} (PASS)")
    print(f"  Thm 53.3: DoubleCount(rho=4/5): q={q_dc}, ex1CoordBrier={brier_ex} ({float(brier_ex):.6f}), exKL={kl_dc:.6f} nats (PASS)")
    print(f"  Thm 53.3: SingleRead Cov(a=.85,eta=.10)={cov_single} ({float(cov_single):.5f}) vs SplitRead Cov={cov_split} | Noiseless WOR Urn FP={fmt_rate(wor_fp, 400)}")

    # [1C] Hallway 053 Regression Suite (A1-A9), Lifecycle Security & S_2/S_3 Posterior Equivariance
    print("\n[1C] Hallway 053 Regression Audit (A1-A9), Lifecycle Security & S_2/S_3 Posterior Equivariance")
    # A1: K=3 third-label control shift + missing-required-block fail-closed (deterministic fatal + non-fatal 30-seed noisy check)
    obs_a1 = RelationalEvidenceObserver(100)
    ra1, ry1 = obs_a1.register_relation(2), obs_a1.register_relation(3)
    for u in range(100):
        obs_a1.observe(ra1, u, 0 if u < 50 else 1, record_support=False)
    p_a1 = {"child_rid": ry1, "parent_rids": (ra1,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()}
    c_a1_c = obs_a1.fork_counterfactual().certify_predictive(p_a1, list(range(100)), lambda u, w: 2 if u < 50 else 1, random.Random(101), max_per_block=24, assimilate=False)
    obs_a1_m = RelationalEvidenceObserver(100)
    ra1_m3, ry1_m3 = obs_a1_m.register_relation(3), obs_a1_m.register_relation(3)
    for u in range(100):
        obs_a1_m.observe(ra1_m3, u, 0 if u < 50 else 1, record_support=False)
    c_a1_miss = obs_a1_m.certify_predictive({"child_rid": ry1_m3, "parent_rids": (ra1_m3,), "cell_to_label": {(0,): 0, (1,): 1, (2,): 2}, "discovery_units": frozenset()}, list(range(100)), lambda u, w: 0 if u < 50 else 1, random.Random(102), max_per_block=12, assimilate=False)
    if c_a1_c["certified"] or c_a1_miss["certified"]:
        raise RuntimeError("A1 deterministic regression failed")
    a1_noisy_fp = 0
    for s1 in range(30):
        r_a1s = random.Random(make_seed(seed_offset, "1C_a1_noisy", s1))
        c_n = obs_a1.fork_counterfactual().certify_predictive(
            p_a1, list(range(100)),
            lambda u, w: depolarize_sample(r_a1s, 2 if u < 50 else 1, 3, 0.05),
            r_a1s, max_per_block=24, assimilate=False,
        )
        a1_noisy_fp += int(c_n["certified"])

    # A3: Single wrong direct read vs certified relation
    obs_a3 = RelationalEvidenceObserver(60)
    ra3, ry3 = obs_a3.register_relation(2), obs_a3.register_relation(2)
    for u in range(60):
        for _ in range(3):
            obs_a3.observe(ra3, u, u % 2, record_support=False)
    p_a3 = {"child_rid": ry3, "parent_rids": (ra3,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset(range(10))}
    c_a3 = obs_a3.certify_predictive(p_a3, list(range(10, 46)), lambda u, w: u % 2, random.Random(1), max_per_block=18)
    if not c_a3["certified"]:
        raise RuntimeError("A3 setup certification failed")
    obs_a3.install_edge(p_a3, status="ACTIVE", cert_info=c_a3)
    for u in range(46, 58):
        obs_a3.observe(ry3, u, u % 2, record_support=True, update_calibration=True)
    obs_a3.observe(ry3, 58, 1, record_support=False)
    p1_a3 = obs_a3.predict_posterior(ry3, 58)
    obs_a3.observe(ry3, 58, 1, record_support=False)
    p2_a3 = obs_a3.predict_posterior(ry3, 58)
    m1_a3, m2_a3 = argmax_equivariant(p1_a3), argmax_equivariant(p2_a3)
    if m1_a3 != 0 or m2_a3 != 1:
        raise RuntimeError("A3 regression failed")

    # A4: Silent clock advance t=10 -> t=20: smooth soft crossing + stale snapshot invalidation check
    obs_a4 = RelationalEvidenceObserver(40)
    ra4, ry4 = obs_a4.register_relation(2), obs_a4.register_relation(2)
    obs_a4.observe(ra4, 39, 0, record_support=False); obs_a4.observe(ra4, 39, 0, record_support=False)
    obs_a4.observe(ry4, 0, 0, record_support=False, snapshot_parents=[ra4])
    obs_a4.advance_clock(10); obs_a4.observe(ra4, 39, 1, record_support=False)
    obs_a4.observe(ry4, 0, 1, record_support=False)  # must pop stale snapshot for (ry4, 0, 0)!
    stale_left = int((ry4, 0, 0) in obs_a4._aligned_snaps)
    e_a4 = obs_a4.install_edge({"child_rid": ry4, "parent_rids": (ra4,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()}, status="ACTIVE", oracle_fixture=True)
    obs_a4.edges[e_a4]["cal_counts"][1] = (16, 16)
    pt10 = obs_a4.predict_posterior(ry4, 39)[0]
    obs_a4.advance_clock(10)
    pt20 = obs_a4.predict_posterior(ry4, 39)[0]
    if not (pt10 < 0.5 < pt20 and abs(pt20 - pt10) < 0.08 and stale_left == 0):
        raise RuntimeError("A4 regression failed")

    # A5: O(1) interval-table memory across t = 100..5000
    obs_a5 = RelationalEvidenceObserver(1)
    ra5 = obs_a5.register_relation(2)
    obs_a5.observe(ra5, 0, 0, record_support=False)
    mems = []
    for target_t in (100, 500, 1000, 5000):
        while obs_a5.phys_clock < target_t:
            obs_a5.advance_clock(1)
            _ = obs_a5.direct_posterior(ra5, 0)
        mems.append(approx_memory_bytes(obs_a5))
    if len(set(mems)) != 1:
        raise RuntimeError(f"A5 memory grew: {mems}")

    # A6: Timed re-observations (dt=500, p_reenter>0) directly into discover_predictive_relation
    obs_a6 = RelationalEvidenceObserver(24)
    ra6, ry6 = obs_a6.register_relation(2), obs_a6.register_relation(2)
    for u in range(24):
        obs_a6.observe(ra6, u, u % 2, record_support=False)
        obs_a6.observe(ry6, u, 1 - (u % 2), record_support=False, snapshot_parents=[ra6])
    obs_a6.advance_clock(500)
    for u in range(24):
        for _ in range(2):
            obs_a6.observe(ra6, u, u % 2, record_support=False)
            obs_a6.observe(ry6, u, u % 2, record_support=False, snapshot_parents=[ra6])
    a6_errs = 0
    try:
        p_a6 = obs_a6.discover_predictive_relation(ry6, [ra6], list(range(24)), rng_tie=random.Random(2))
    except ValueError:
        a6_errs += 1
        p_a6 = None
    if a6_errs != 0 or p_a6 is None or p_a6["cell_to_label"] != {(0,): 0, (1,): 1}:
        raise RuntimeError(f"A6 timed discovery regression failed (errs={a6_errs})")

    # A7: Independent parent x target S_2xS_2 (4 pairs) & S_3xS_3 (36 pairs) FULL POSTERIOR equivariance + tie->None
    def _post_equiv(K_t: int, p_in: Tuple[int, ...], p_out: Tuple[int, ...]) -> List[List[float]]:
        o = RelationalEvidenceObserver(30)
        rx, ry = o.register_relation(K_t), o.register_relation(K_t)
        for u in range(30):
            xv = u % K_t
            o.observe(rx, u, p_in[xv], record_support=False)
            o.observe(ry, u, p_out[(xv + 1) % K_t], record_support=False, snapshot_parents=[rx])
        p = o.discover_predictive_relation(ry, [rx], list(range(30)), rng_tie=None)
        if p is None:
            raise RuntimeError("A7 discovery returned None")
        e = o.install_edge(p, status="ACTIVE", oracle_fixture=True)
        o.edges[e]["cal_counts"][1] = (15, 15)
        out_p = []
        for u in range(K_t):
            post = o.predict_posterior(ry, u)
            out_p.append([post[p_out[c]] for c in range(K_t)])
        return out_p

    base2 = _post_equiv(2, (0, 1), (0, 1))
    s2_ok, s2_max = 0, 0.0
    for pi in itertools.permutations((0, 1)):
        for po in itertools.permutations((0, 1)):
            cur = _post_equiv(2, pi, po)
            err = max(abs(cur[u][c] - base2[u][c]) for u in range(2) for c in range(2))
            s2_max = max(s2_max, err); s2_ok += int(err < 1e-12)
    base3 = _post_equiv(3, (0, 1, 2), (0, 1, 2))
    s3_ok, s3_max = 0, 0.0
    for pi in itertools.permutations((0, 1, 2)):
        for po in itertools.permutations((0, 1, 2)):
            cur = _post_equiv(3, pi, po)
            err = max(abs(cur[u][c] - base3[u][c]) for u in range(3) for c in range(3))
            s3_max = max(s3_max, err); s3_ok += int(err < 1e-12)
    tie_ok = (argmax_equivariant([0.5, 0.5]) is None and argmax_equivariant([1 / 3, 1 / 3, 1 / 3]) is None)
    if s2_ok != 4 or s3_ok != 36 or not tie_ok:
        raise RuntimeError(f"A7 equivariance failed: s2={s2_ok}/4 s3={s3_ok}/36")

    # A8: Deterministic stratified regression (fixed seed 1337 -> NEVER aborts --held-out!) + inactive/unmapped scope fail-closed
    obs_a8 = RelationalEvidenceObserver(160)
    ra8, rc8, ry8 = obs_a8.register_relation(2), obs_a8.register_relation(2), obs_a8.register_relation(3)
    ac8 = [(a, c) for a in (0, 1) for c in (0, 1) for _ in range(40)]  # 40 per (a,c) cell
    rng_a8_det = random.Random(1337)
    y8 = [rng_a8_det.randrange(3) if a == 0 else (c + 1) for a, c in ac8]
    for u, (a, c) in enumerate(ac8):
        obs_a8.observe(ra8, u, a, record_support=False); obs_a8.observe(rc8, u, c, record_support=False)
    pr2_a8 = {"child_rid": ry8, "parent_rids": (rc8,), "cell_to_label": {(0,): 1, (1,): 2}, "discovery_units": frozenset()}
    sh_a8 = obs_a8.install_edge(pr2_a8, status="SHADOW")
    disc_a8 = [i * 40 + j for i in range(4) for j in range(6)]
    sc_pool_a8 = [i * 40 + j for i in range(4) for j in range(6, 18)]   # Stratified 12/cell = 48 units
    pr_pool_a8 = [i * 40 + j for i in range(4) for j in range(18, 32)]  # Stratified 14/cell = 56 units (>=14 per block!)
    ho_a8 = [i * 40 + j for i in range(4) for j in range(32, 40)]       # Stratified 8/cell = 32 unqueried HO
    for u in disc_a8:
        obs_a8.observe(ry8, u, y8[u], record_support=True, snapshot_parents=[ra8, rc8])
    sc_a8 = obs_a8.discover_support_scope(sh_a8, [ra8, rc8], disc_a8, rng_tie=random.Random(3))
    if sc_a8 is None or sc_a8["parent_rids"] != (ra8,) or sc_a8["cell_to_label"] != {(0,): 0, (1,): 1}:
        raise RuntimeError("A8 deterministic scope discovery failed")
    c_sc = obs_a8.certify_support_contrast(sh_a8, sc_a8, sc_pool_a8, lambda u, w: y8[u], random.Random(4), max_pairs=24, assimilate=False)
    c_pr = obs_a8.certify_predictive(pr2_a8, pr_pool_a8, lambda u, w: y8[u], random.Random(5), max_per_block=14, scope_proposal=sc_a8, assimilate=False)
    if not (c_sc["certified"] and c_pr["certified"]):
        raise RuntimeError("A8 deterministic certification failed")
    sc_eid8 = obs_a8.install_edge(sc_a8, status="ACTIVE", cert_info=c_sc)
    r2_eid8 = obs_a8.install_edge(pr2_a8, status="ACTIVE", scope_eid=sc_eid8, cert_info=c_pr)
    obs_a8.edges[r2_eid8]["cal_counts"][1] = c_sc["v1_rate"]
    obs_a8.edges[r2_eid8]["cal_counts"][0] = c_sc["v0_rate"]
    oos_un = [argmax_equivariant(obs_a8.predict_posterior(ry8, u)) for u in ho_a8 if ac8[u][0] == 0]
    in_un = [argmax_equivariant(obs_a8.predict_posterior(ry8, u)) == y8[u] for u in ho_a8 if ac8[u][0] == 1]
    if not (len(oos_un) == 16 and all(p is None for p in oos_un) and len(in_un) == 16 and all(in_un)):
        raise RuntimeError("A8 deterministic chance-OOS fail-closed check failed")
    # Also verify inactive-scope AND unmapped-scope-cell fail-closed (even if sv==0 OOS were authorized!)
    obs_a8_chk = obs_a8.fork_counterfactual()
    obs_a8_chk.edges[r2_eid8]["cal_counts"][0] = (20, 20)  # Authorized sv==0 OOS
    obs_a8_chk.edges[sc_eid8]["cell_to_label"] = {(1,): 1}  # Remove (0,) -> unmapped cell!
    unmapped_abstain = (argmax_equivariant(obs_a8_chk.predict_posterior(ry8, ho_a8[0])) is None)
    obs_a8_chk.set_edge_status(sc_eid8, "SUSPENDED")
    inactive_abstain = (argmax_equivariant(obs_a8_chk.predict_posterior(ry8, ho_a8[-1])) is None)
    if not (unmapped_abstain and inactive_abstain):
        raise RuntimeError("A8 inactive/unmapped scope fail-closed check failed")
    # Separate seed_offset-dependent stochastic A8 rate (30 seeds; NEVER raises on stochastic variation!)
    a8_st_cert = a8_st_abst = 0
    for s8 in range(30):
        r8s = random.Random(make_seed(seed_offset, "1C_a8_stoch", s8))
        o8s = RelationalEvidenceObserver(160)
        ra_s, rc_s, ry_s = o8s.register_relation(2), o8s.register_relation(2), o8s.register_relation(3)
        ys = [r8s.randrange(3) if a == 0 else (c + 1) for a, c in ac8]
        for u, (a, c) in enumerate(ac8):
            o8s.observe(ra_s, u, a, record_support=False); o8s.observe(rc_s, u, c, record_support=False)
        p_s = {"child_rid": ry_s, "parent_rids": (rc_s,), "cell_to_label": {(0,): 1, (1,): 2}, "discovery_units": frozenset()}
        sh_s = o8s.install_edge(p_s, status="SHADOW")
        for u in disc_a8: o8s.observe(ry_s, u, ys[u], record_support=True, snapshot_parents=[ra_s, rc_s])
        sc_s = o8s.discover_support_scope(sh_s, [ra_s, rc_s], disc_a8, rng_tie=r8s)
        if sc_s is not None:
            cs_s = o8s.certify_support_contrast(sh_s, sc_s, sc_pool_a8, lambda u, w: ys[u], r8s, max_pairs=24, assimilate=False)
            cp_s = o8s.certify_predictive(p_s, pr_pool_a8, lambda u, w: ys[u], r8s, max_per_block=14, scope_proposal=sc_s, assimilate=False) if cs_s["certified"] else {"certified": False}
            if cs_s["certified"] and cp_s["certified"]:
                a8_st_cert += 1
                se_s = o8s.install_edge(sc_s, status="ACTIVE", cert_info=cs_s)
                re_s = o8s.install_edge(p_s, status="ACTIVE", scope_eid=se_s, cert_info=cp_s)
                o8s.edges[re_s]["cal_counts"][1] = cs_s["v1_rate"]; o8s.edges[re_s]["cal_counts"][0] = cs_s["v0_rate"]
                if all(argmax_equivariant(o8s.predict_posterior(ry_s, u)) is None for u in ho_a8 if ac8[u][0] == 0):
                    a8_st_abst += 1

    # Lifecycle & Provenance Security Regression (14 deterministic adversarial checks)
    osec = RelationalEvidenceObserver(40)
    rs_a, rs_b, rs_m, rs_y = osec.register_relation(2), osec.register_relation(2), osec.register_relation(2), osec.register_relation(2)
    for u in range(40):
        osec.observe(rs_a, u, u % 2, record_support=False); osec.observe(rs_b, u, (u // 2) % 2, record_support=False)
    # (1) Uncertified SHADOW -> ACTIVE rejected
    p_sh_sec = {"child_rid": rs_y, "parent_rids": (rs_a,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()}
    e_sh = osec.install_edge(p_sh_sec, status="SHADOW")
    sec1_ok = False
    try:
        osec.set_edge_status(e_sh, "ACTIVE")
    except ValueError:
        sec1_ok = True
    # (2) Certificate reuse on wrong map rejected
    c_ok = osec.certify_predictive(p_sh_sec, list(range(40)), lambda u, w: u % 2, random.Random(7), max_per_block=18, assimilate=False)
    sec2_ok = False
    try:
        osec.install_edge({"child_rid": rs_y, "parent_rids": (rs_a,), "cell_to_label": {(0,): 1, (1,): 0}, "discovery_units": frozenset()}, status="ACTIVE", cert_info=c_ok)
    except ValueError:
        sec2_ok = True
    # (3) Opposite-direction SHADOW -> ACTIVE cycle rejected transactionally BEFORE mutation
    e_c1 = osec.install_edge({"child_rid": rs_b, "parent_rids": (rs_a,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()}, status="SHADOW")
    e_c2 = osec.install_edge({"child_rid": rs_a, "parent_rids": (rs_b,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()}, status="SHADOW")
    osec.set_edge_status(e_c1, "ACTIVE", oracle_fixture=True)
    sec3_ok = False
    try:
        osec.set_edge_status(e_c2, "ACTIVE", oracle_fixture=True)
    except ValueError:
        sec3_ok = (osec.edges[e_c2]["status"] == "SHADOW")
    # (4) Fail-closed downstream invalidation on ALREADY-ACTIVE edges (parallel install, SUPERSEDED, AND disjoint-parent support-contrast owner change!)
    osec2 = RelationalEvidenceObserver(60)
    rx1, rm1, rx2, rz2, ry2s = (
        osec2.register_relation(2), osec2.register_relation(2), osec2.register_relation(2),
        osec2.register_relation(2), osec2.register_relation(2),
    )
    for u in range(60):
        osec2.observe(rx1, u, u % 2, record_support=False)
        osec2.observe(rx2, u, (u // 2) % 2, record_support=False)
        osec2.observe(rz2, u, (u // 2) % 2, record_support=False)
    eu1 = osec2.install_edge({"child_rid": rm1, "parent_rids": (rx1,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()}, status="ACTIVE", oracle_fixture=True)
    osec2.edges[eu1]["cal_counts"][1] = (20, 20)
    p_ed1 = {"child_rid": ry2s, "parent_rids": (rm1,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()}
    c_ed1 = osec2.certify_predictive(p_ed1, list(range(60)), lambda u, w: u % 2, random.Random(8), max_per_block=20, assimilate=False)
    ed1 = osec2.install_edge(p_ed1, status="ACTIVE", cert_info=c_ed1)
    osec2.edges[ed1]["cal_counts"][1] = (20, 20)
    # Disjoint-parent active certified support-contrast edge on ed1's support relation (parent rz2 is disjoint from rx1/rm1/ry2s!)
    sc_ed1_p = {"child_rid": osec2.edges[ed1]["support_rid"], "parent_rids": (rz2,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()}
    cs_ed1 = osec2.certify_support_contrast(ed1, sc_ed1_p, list(range(60)), lambda u, w: (u % 2) if ((u // 2) % 2) == 1 else (1 - (u % 2)), random.Random(81), max_pairs=24, assimilate=False)
    sc_ed1_e = osec2.install_edge(sc_ed1_p, status="ACTIVE", cert_info=cs_ed1)
    ed2 = osec2.install_edge({"child_rid": ry2s, "parent_rids": (rx2,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()}, status="ACTIVE", oracle_fixture=True)
    anc_before = osec2.edges[ed1]["ancestors"]
    pair_d = frozenset({ed1, ed2})
    osec2.equiv_checked.add(pair_d)
    votes_before = (argmax_equivariant(osec2.predict_posterior(ry2s, 1)) == 1)
    eu2 = osec2.install_edge({"child_rid": rm1, "parent_rids": (rx1,), "cell_to_label": {(0,): 1, (1,): 0}, "discovery_units": frozenset()}, status="ACTIVE", oracle_fixture=True)
    sec4a = (
        votes_before
        and (osec2.edges[ed1]["status"] == "SUSPENDED")
        and (c_ed1["j_slot"] in osec2._revoked_slots)
        and (osec2.edges[sc_ed1_e]["status"] == "SUSPENDED")
        and (cs_ed1["j_slot"] in osec2._revoked_slots)
        and (not osec2.edges[ed1]["cal_counts"])
        and (osec2.edges[ed1]["ancestors"] == anc_before)
        and (pair_d not in osec2.equiv_checked)
        and (argmax_equivariant(osec2.predict_posterior(ry2s, 1)) is None)
    )
    osec2.set_edge_status(ed1, "ACTIVE", oracle_fixture=True)
    osec2.edges[ed1]["cal_counts"][1] = (20, 20)
    osec2.equiv_checked.add(pair_d)
    osec2.set_edge_status(eu2, "SUPERSEDED")
    sec4_ok = (
        sec4a
        and (osec2.edges[ed1]["status"] == "SUSPENDED")
        and (osec2.edges[ed1]["ancestors"] == anc_before)
        and (pair_d not in osec2.equiv_checked)
        and (argmax_equivariant(osec2.predict_posterior(ry2s, 1)) is None)
    )
    # (5) Support-certificate target ownership (mismatched child_rid at certify AND cross-wired/forged dict at install)
    osec3 = RelationalEvidenceObserver(40)
    r3a, r3b, r3y = osec3.register_relation(2), osec3.register_relation(2), osec3.register_relation(2)
    for u in range(40):
        osec3.observe(r3a, u, u % 2, record_support=False); osec3.observe(r3b, u, (u // 2) % 2, record_support=False)
    e3a = osec3.install_edge({"child_rid": r3y, "parent_rids": (r3a,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()}, status="SHADOW")
    e3b = osec3.install_edge({"child_rid": r3y, "parent_rids": (r3b,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()}, status="SHADOW")
    s3a, s3b = osec3.edges[e3a]["support_rid"], osec3.edges[e3b]["support_rid"]
    sc_for_a = {"child_rid": s3a, "parent_rids": (r3b,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()}
    sc_for_b = {"child_rid": s3b, "parent_rids": (r3b,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()}
    sec5a = False
    try:
        osec3.certify_support_contrast(e3a, sc_for_b, list(range(40)), lambda u, w: (u % 2) if ((u // 2) % 2) == 1 else (1 - (u % 2)), random.Random(11), max_pairs=20, assimilate=False)
    except ValueError:
        sec5a = True
    cs_3a = osec3.certify_support_contrast(e3a, sc_for_a, list(range(40)), lambda u, w: (u % 2) if ((u // 2) % 2) == 1 else (1 - (u % 2)), random.Random(11), max_pairs=20, assimilate=False)
    sec5b = False
    if cs_3a["certified"]:
        forged_b = dict(cs_3a, rule_fp=osec3._rule_fingerprint(s3b, (r3b,), {(0,): 0, (1,): 1}, None))
        try:
            osec3.install_edge(sc_for_b, status="ACTIVE", cert_info=forged_b)
        except ValueError as exc:
            sec5b = ("canonical record" in str(exc))
    sec5_ok = sec5a and sec5b
    # (6) Stale support_contrast certificate rejected after base edge version increments
    osec3.set_edge_status(e3a, "SUSPENDED")
    sec6_ok = False
    try:
        osec3.install_edge(sc_for_a, status="ACTIVE", cert_info=cs_3a)
    except ValueError as exc:
        sec6_ok = ("target_edge_version" in str(exc))
    # (7) Support-node self-loop AND active scope-mediated cycle rejected transactionally
    sec7a = False
    try:
        osec3.install_edge({"child_rid": s3a, "parent_rids": (s3a,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()}, status="SHADOW")
    except ValueError:
        sec7a = True
    osec4 = RelationalEvidenceObserver(10)
    r4a, r4c, r4y = osec4.register_relation(2), osec4.register_relation(2), osec4.register_relation(2)
    e4_1 = osec4.install_edge({"child_rid": r4y, "parent_rids": (r4a,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()}, status="ACTIVE", oracle_fixture=True)
    osec4.install_edge({"child_rid": r4c, "parent_rids": (r4y,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()}, status="ACTIVE", oracle_fixture=True)
    sc4_cyc = osec4.install_edge({"child_rid": osec4.edges[e4_1]["support_rid"], "parent_rids": (r4c,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()}, status="ACTIVE", oracle_fixture=True)
    sec7b = False
    try:
        osec4.set_edge_scope(e4_1, sc4_cyc, oracle_fixture=True)
    except ValueError:
        sec7b = (osec4.edges[e4_1]["scope_eid"] is None)
    sec7_ok = sec7a and sec7b
    # (8) Retracted edge cannot be reactivated without fresh cert OR with its revoked old cert
    e_ret = osec.install_edge(p_sh_sec, status="ACTIVE", cert_info=c_ok)
    osec.set_edge_status(e_ret, "RETRACTED")
    sec8a = sec8b = False
    try:
        osec.set_edge_status(e_ret, "ACTIVE")
    except ValueError:
        sec8a = True
    try:
        osec.set_edge_status(e_ret, "ACTIVE", cert_info=c_ok)
    except ValueError as exc:
        sec8b = ("revoked" in str(exc) and osec.edges[e_ret]["status"] == "RETRACTED")
    sec8_ok = sec8a and sec8b
    # (9) Strict single-use registry & reason isolation: duplicate live install (consumed), SUSPENDED replay (revoked), C0->C1->RETRACT->unscope->C0 (revoked), unissued dict (not issued)
    osec5 = RelationalEvidenceObserver(80)
    r5a, r5b, r5y = osec5.register_relation(2), osec5.register_relation(2), osec5.register_relation(2)
    for u in range(80):
        osec5.observe(r5a, u, u % 2, record_support=False); osec5.observe(r5b, u, (u // 2) % 2, record_support=False)
    p5_base = {"child_rid": r5y, "parent_rids": (r5a,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()}
    c5_0 = osec5.certify_predictive(p5_base, list(range(80)), lambda u, w: u % 2, random.Random(12), max_per_block=24, assimilate=False)
    e5_0 = osec5.install_edge(p5_base, status="ACTIVE", cert_info=c5_0)
    sec9_dup = False
    try:
        osec5.install_edge(p5_base, status="ACTIVE", cert_info=c5_0)  # Duplicate local install while e5_0 is STILL ACTIVE -> isolated consumed check!
    except ValueError as exc:
        sec9_dup = ("already consumed" in str(exc))
    osec5.set_edge_status(e5_0, "SUSPENDED")
    sec9a = False
    try:
        osec5.set_edge_status(e5_0, "ACTIVE", cert_info=c5_0)  # SUSPENDED same-cert replay -> revoked!
    except ValueError as exc:
        sec9a = ("revoked" in str(exc))
    c5_a = osec5.certify_predictive(p5_base, list(range(80)), lambda u, w: u % 2, random.Random(13), max_per_block=24, assimilate=False)
    e5_1 = osec5.install_edge(p5_base, status="ACTIVE", cert_info=c5_a)
    sc5_p = {"child_rid": osec5.edges[e5_1]["support_rid"], "parent_rids": (r5b,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()}
    sc5_e = osec5.install_edge(sc5_p, status="ACTIVE", oracle_fixture=True)
    c5_b = osec5.certify_predictive(p5_base, list(range(80)), lambda u, w: u % 2, random.Random(14), max_per_block=24, scope_proposal=sc5_p, assimilate=False)
    osec5.set_edge_scope(e5_1, sc5_e, pred_cert=c5_b)
    osec5.set_edge_status(e5_1, "RETRACTED")
    sc5_auto_susp = (osec5.edges[sc5_e]["status"] == "SUSPENDED")  # Owner retraction auto-suspends owned contrast edge!
    osec5.set_edge_scope(e5_1, None)
    sec9b = sec9c = False
    try:
        osec5.set_edge_status(e5_1, "ACTIVE", cert_info=c5_a)  # C0->C1->RETRACT->unscope->C0 replay -> revoked!
    except ValueError as exc:
        sec9b = ("revoked" in str(exc))
    try:
        osec5.install_edge(p5_base, status="ACTIVE", cert_info={"certified": True, "cert_type": "predictive", "j_slot": 9999, "rule_fp": c5_a["rule_fp"]})
    except ValueError as exc:
        sec9c = ("not issued" in str(exc))
    sec9_ok = sec9_dup and sec9a and sec9b and sec9c and sc5_auto_susp
    # (10) Atomic state reset on set_edge_scope, direct reactivation, AND SUSPENDED->SHADOW->ACTIVE hop + inactive scope cert guard
    osec5.set_edge_status(sc5_e, "ACTIVE", oracle_fixture=True)
    osec5.edges[e5_1]["cal_counts"][0] = (20, 20)
    osec5.edges[e5_1]["block_tracks"][1] = DynamicBeliefTrack(2)
    had_oos_before = osec5._oos_authorized(osec5.edges[e5_1])
    osec5.set_edge_scope(e5_1, sc5_e, oracle_fixture=True)
    sec10a = had_oos_before and (not osec5._oos_authorized(osec5.edges[e5_1])) and (not osec5.edges[e5_1]["cal_counts"]) and (not osec5.edges[e5_1]["block_tracks"])
    osec5.edges[e5_0]["cal_counts"][0] = (20, 20)
    osec5.edges[e5_0]["block_tracks"][1] = DynamicBeliefTrack(2)
    c5_re = osec5.certify_predictive(p5_base, list(range(80)), lambda u, w: u % 2, random.Random(15), max_per_block=24, assimilate=False)
    osec5.set_edge_status(e5_0, "ACTIVE", cert_info=c5_re)
    sec10b = (not osec5.edges[e5_0]["cal_counts"]) and (not osec5.edges[e5_0]["block_tracks"])
    # Intervening SHADOW hop: ACTIVE -> SUSPENDED -> SHADOW -> ACTIVE MUST also wipe cal_counts, block_tracks, & OOS auth!
    osec5.set_edge_status(e5_0, "SUSPENDED")
    osec5.set_edge_status(e5_0, "SHADOW")
    osec5.edges[e5_0]["cal_counts"][0] = (20, 20)
    osec5.edges[e5_0]["block_tracks"][1] = DynamicBeliefTrack(2)
    c5_sh_hop = osec5.certify_predictive(p5_base, list(range(80)), lambda u, w: u % 2, random.Random(151), max_per_block=24, assimilate=False)
    sec10d = False
    try:
        osec5.set_edge_scope(e5_0, sc5_e, pred_cert=c5_sh_hop)  # Inactive edge MUST reject unvalidated pred_cert!
    except ValueError as exc:
        sec10d = ("inactive edge" in str(exc))
    osec5.set_edge_status(e5_0, "ACTIVE", cert_info=c5_sh_hop)
    sec10c = (not osec5._oos_authorized(osec5.edges[e5_0])) and (not osec5.edges[e5_0]["cal_counts"]) and (not osec5.edges[e5_0]["block_tracks"])
    # Same-owner scoped activation (SHADOW -> ACTIVE) & ACTIVE -> ACTIVE refresh MUST keep attached scope ACTIVE + non-uniform vote!
    oso = RelationalEvidenceObserver(100)
    so_x, so_z, so_y = oso.register_relation(2), oso.register_relation(2), oso.register_relation(2)
    for u in range(100):
        oso.observe(so_x, u, u % 2, record_support=False)
        oso.observe(so_z, u, (u // 2) % 2, record_support=False)
    p_so_base = {"child_rid": so_y, "parent_rids": (so_x,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()}
    eb_so = oso.install_edge(p_so_base, status="SHADOW")
    p_so_sc = {"child_rid": oso.edges[eb_so]["support_rid"], "parent_rids": (so_z,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()}
    q_so = lambda u, w: (u % 2) if ((u // 2) % 2) == 1 else (1 - (u % 2))
    c_so_sc = oso.certify_support_contrast(eb_so, p_so_sc, list(range(50)), q_so, random.Random(152), max_pairs=24, assimilate=False)
    esc_so = oso.install_edge(p_so_sc, status="ACTIVE", cert_info=c_so_sc)
    oso.set_edge_scope(eb_so, esc_so)
    c_so_p1 = oso.certify_predictive(p_so_base, list(range(50, 96)), q_so, random.Random(153), max_per_block=20, scope_proposal=p_so_sc, assimilate=False)
    oso.set_edge_status(eb_so, "ACTIVE", cert_info=c_so_p1)
    oso.edges[eb_so]["cal_counts"][1] = (c_so_p1["cert_hits"], c_so_p1["cert_n"])
    # Unit 99: so_x=1, so_z=1 (in-scope -> predicts 1); Unit 97: so_x=1, so_z=0 (out-of-scope -> abstains None!)
    vote_in_1 = argmax_equivariant(oso.predict_posterior(so_y, 99))
    vote_out_1 = argmax_equivariant(oso.predict_posterior(so_y, 97))
    same_owner_shadow_act = (
        c_so_sc["certified"]
        and c_so_p1["certified"]
        and oso.edges[eb_so]["status"] == "ACTIVE"
        and oso.edges[eb_so]["scope_eid"] == esc_so
        and oso.edges[esc_so]["status"] == "ACTIVE"
        and c_so_p1["j_slot"] not in oso._revoked_slots
        and c_so_sc["j_slot"] not in oso._revoked_slots
        and vote_in_1 == 1
        and vote_out_1 is None
    )
    # ACTIVE -> ACTIVE scoped refresh: revokes old base slot, clears stale cal/monitors (GPT P0-3), preserves attached scope ACTIVE!
    c_so_p2 = oso.certify_predictive(p_so_base, list(range(50, 96)), q_so, random.Random(154), max_per_block=20, scope_proposal=p_so_sc, assimilate=False)
    oso.set_edge_status(eb_so, "ACTIVE", cert_info=c_so_p2)
    refresh_cleared_cal = (not oso.edges[eb_so]["cal_counts"]) and (not oso.edges[eb_so]["block_tracks"])
    oso.edges[eb_so]["cal_counts"][1] = (c_so_p2["cert_hits"], c_so_p2["cert_n"])
    vote_in_2 = argmax_equivariant(oso.predict_posterior(so_y, 99))
    vote_out_2 = argmax_equivariant(oso.predict_posterior(so_y, 97))
    same_owner_active_refresh = (
        c_so_p2["certified"]
        and refresh_cleared_cal
        and oso.edges[eb_so]["status"] == "ACTIVE"
        and oso.edges[esc_so]["status"] == "ACTIVE"
        and c_so_p1["j_slot"] in oso._revoked_slots
        and c_so_p2["j_slot"] not in oso._revoked_slots
        and c_so_sc["j_slot"] not in oso._revoked_slots
        and vote_in_2 == 1
        and vote_out_2 is None
    )
    # Retracting the owner afterward STILL suspends & revokes its owned scope edge!
    oso.set_edge_status(eb_so, "RETRACTED")
    same_owner_retract_suspends_scope = (
        oso.edges[esc_so]["status"] == "SUSPENDED" and c_so_sc["j_slot"] in oso._revoked_slots
    )
    # Non-oracle ACTIVE -> ACTIVE refresh of an oracle scope MUST clear oracle_fixture and enforce same-base-rule check!
    oor = RelationalEvidenceObserver(100)
    ox1, ox2, oz, oy = (oor.register_relation(2) for _ in range(4))
    for u in range(100):
        oor.observe(ox1, u, u % 2, record_support=False)
        oor.observe(ox2, u, (u // 4) % 2, record_support=False)
        oor.observe(oz, u, (u // 2) % 2, record_support=False)
    eb1_or = oor.install_edge({"child_rid": oy, "parent_rids": (ox1,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()}, status="SHADOW")
    p_sc_or = {"child_rid": oor.edges[eb1_or]["support_rid"], "parent_rids": (oz,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()}
    esc_or = oor.install_edge(p_sc_or, status="ACTIVE", oracle_fixture=True)
    was_oracle = (oor.edges[esc_or]["oracle_fixture"] is True)
    c_sc_real = oor.certify_support_contrast(eb1_or, p_sc_or, list(range(50)), lambda u, w: (u % 2) if ((u // 2) % 2) == 1 else (1 - (u % 2)), random.Random(155), max_pairs=24, assimilate=False)
    oor.set_edge_status(esc_or, "ACTIVE", cert_info=c_sc_real)  # oracle_fixture=False refresh!
    p_other_or = {"child_rid": oy, "parent_rids": (ox2,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()}
    c_other_p = oor.certify_predictive(p_other_or, list(range(50, 96)), lambda u, w: (u // 4) % 2, random.Random(156), max_per_block=20, scope_proposal=p_sc_or, assimilate=False)
    diff_base_rejected = False
    try:
        oor.install_edge(p_other_or, status="ACTIVE", scope_eid=esc_or, cert_info=c_other_p)
    except ValueError as exc:
        diff_base_rejected = ("same base rule" in str(exc))
    oracle_refresh_clears_exemption = (
        was_oracle
        and c_sc_real["certified"]
        and c_other_p["certified"]
        and (oor.edges[esc_or]["oracle_fixture"] is False)
        and diff_base_rejected
    )
    # Non-oracle set_edge_scope revision on an oracle ACTIVE binary world edge MUST also clear oracle_fixture!
    oor2 = RelationalEvidenceObserver(100)
    ox2_1, oz2, ow_sc, oy2 = (oor2.register_relation(2) for _ in range(4))
    for u in range(100):
        oor2.observe(ox2_1, u, (u // 4) % 2, record_support=False)
        oor2.observe(oz2, u, (u // 2) % 2, record_support=False)
    p_or_w = {"child_rid": ow_sc, "parent_rids": (oz2,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()}
    e_or_w = oor2.install_edge(p_or_w, status="ACTIVE", oracle_fixture=True)
    was_oracle_w = (oor2.edges[e_or_w]["oracle_fixture"] is True)
    c_or_w = oor2.certify_predictive(p_or_w, list(range(50)), lambda u, w: (u // 2) % 2, random.Random(157), max_per_block=20, assimilate=False)
    oor2.set_edge_scope(e_or_w, None, pred_cert=c_or_w)  # oracle_fixture=False revision!
    p_other_w = {"child_rid": oy2, "parent_rids": (ox2_1,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()}
    c_other_w = oor2.certify_predictive(p_other_w, list(range(50, 96)), lambda u, w: (u // 4) % 2, random.Random(158), max_per_block=20, scope_proposal=p_or_w, assimilate=False)
    world_scope_rejected = False
    try:
        oor2.install_edge(p_other_w, status="ACTIVE", scope_eid=e_or_w, cert_info=c_other_w)
    except ValueError as exc:
        world_scope_rejected = ("same base rule" in str(exc))
    oracle_scope_revision_clears_exemption = (
        was_oracle_w
        and c_or_w["certified"]
        and c_other_w["certified"]
        and (oor2.edges[e_or_w]["oracle_fixture"] is False)
        and world_scope_rejected
    )
    sec10_ok = (
        sec10a and sec10b and sec10c and sec10d
        and same_owner_shadow_act and same_owner_active_refresh
        and same_owner_retract_suspends_scope and oracle_refresh_clears_exemption
        and oracle_scope_revision_clears_exemption
    )
    # (11) Isolated inactive-owner scope-parent cycle (suspend BOTH owner e6_own AND sc6_c so sc6_c is NOT in eval_edges!)
    osec6 = RelationalEvidenceObserver(10)
    r6a, r6c, r6y = osec6.register_relation(2), osec6.register_relation(2), osec6.register_relation(2)
    e6_own = osec6.install_edge({"child_rid": r6y, "parent_rids": (r6a,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()}, status="ACTIVE", oracle_fixture=True)
    s6_own = osec6.edges[e6_own]["support_rid"]
    sc6_c = osec6.install_edge({"child_rid": s6_own, "parent_rids": (r6c,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()}, status="ACTIVE", oracle_fixture=True)
    osec6.set_edge_scope(e6_own, sc6_c, oracle_fixture=True)
    osec6.set_edge_status(e6_own, "SUSPENDED")
    osec6.set_edge_status(sc6_c, "SUSPENDED")  # Isolates elif oeid in self.edges scope-parent branch!
    sec11_ok = False
    try:
        osec6.install_edge({"child_rid": r6c, "parent_rids": (s6_own,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()}, status="ACTIVE", oracle_fixture=True)
    except ValueError:
        sec11_ok = True
    # (12) Protected monotone ledger, read-only alpha_lifetime/slot_count, duplicate issuance rejection,
    #      transfer_alpha_ledger failed-W1 handoff, & exclusive transfer_certified_edge + chained W1->W2->W3!
    sub12: Dict[str, bool] = {}
    try:
        RelationalEvidenceObserver(10, alpha_lifetime=float("nan"))
        sub12["alpha_nan_rejected"] = False
    except ValueError:
        sub12["alpha_nan_rejected"] = True
    otr_src = RelationalEvidenceObserver(60)
    try:
        otr_src.alpha_lifetime = 0.2  # type: ignore[misc]
        sub12["alpha_readonly"] = False
    except AttributeError:
        sub12["alpha_readonly"] = True
    try:
        otr_src.slot_count = 0  # type: ignore[misc]
        sub12["slot_count_readonly"] = False
    except AttributeError:
        sub12["slot_count_readonly"] = True
    t_x, t_y, t_y2 = otr_src.register_relation(2), otr_src.register_relation(2), otr_src.register_relation(2)
    for u in range(60): otr_src.observe(t_x, u, u % 2, record_support=False)
    p_tr = {"child_rid": t_y, "parent_rids": (t_x,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()}
    p_tr_b = {"child_rid": t_y2, "parent_rids": (t_x,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()}
    # Failed cert attempt STILL advances monotone slot_count (0 -> 1); next cert gets j_slot == 2!
    c_tr_fail = otr_src.certify_predictive(p_tr, list(range(60)), lambda u, w: 0, random.Random(159), max_per_block=6, assimilate=False)
    c_tr = otr_src.certify_predictive(p_tr, list(range(60)), lambda u, w: u % 2, random.Random(16), max_per_block=20, assimilate=False)
    c_tr_b = otr_src.certify_predictive(p_tr_b, list(range(60)), lambda u, w: u % 2, random.Random(160), max_per_block=20, assimilate=False)
    sub12["monotone_across_fail_and_pass"] = (
        (not c_tr_fail["certified"]) and c_tr_fail["j_slot"] == 1 and c_tr["j_slot"] == 2 and c_tr_b["j_slot"] == 3 and otr_src.slot_count == 3
    )
    try:
        otr_src._record_issued_cert(c_tr["j_slot"], dict(c_tr))
        sub12["duplicate_issuance_rejected"] = False
    except ValueError as exc:
        sub12["duplicate_issuance_rejected"] = ("Duplicate certificate issuance" in str(exc))
    e_tr_ok = otr_src.install_edge(p_tr, status="ACTIVE", cert_info=c_tr)
    e_tr_ok2 = otr_src.install_edge(p_tr_b, status="ACTIVE", cert_info=c_tr_b)
    e_tr_or = otr_src.install_edge(p_tr, status="ACTIVE", cert_info=c_tr, oracle_fixture=True)
    otr_dst1 = RelationalEvidenceObserver(60)
    _pad0, _pad1, dst1_x = otr_dst1.register_relation(2), otr_dst1.register_relation(2), otr_dst1.register_relation(2)
    try:
        otr_dst1.transfer_certified_edge(otr_src, e_tr_or, {t_x: dst1_x})
        sub12["oracle_spoof_rejected"] = False
    except ValueError:
        sub12["oracle_spoof_rejected"] = True
    otr_bad_alpha = RelationalEvidenceObserver(60, alpha_lifetime=0.05 + 1e-12); bad_x = otr_bad_alpha.register_relation(2)
    try:
        otr_bad_alpha.transfer_certified_edge(otr_src, e_tr_ok, {t_x: bad_x})
        sub12["non_exact_alpha_rejected"] = False
    except ValueError as exc:
        sub12["non_exact_alpha_rejected"] = ("alpha_lifetime" in str(exc))
    tr_r2, tr_e2 = otr_dst1.transfer_certified_edge(otr_src, e_tr_ok, {t_x: dst1_x})
    otr_dst2 = RelationalEvidenceObserver(60); d2_x = otr_dst2.register_relation(2)
    try:
        otr_dst2.transfer_certified_edge(otr_src, e_tr_ok, {t_x: d2_x})
        sub12["repeat_same_edge_rejected"] = False
    except ValueError:
        sub12["repeat_same_edge_rejected"] = True
    spend_blocked = fork_blocked = False
    try:
        otr_src.spend_slot()
    except ValueError as exc:
        spend_blocked = ("transferred" in str(exc))
    try:
        otr_src.fork_counterfactual()
    except ValueError as exc:
        fork_blocked = ("transferred" in str(exc))
    sub12["post_transfer_source_sealed"] = spend_blocked and fork_blocked
    otr_dst2b = RelationalEvidenceObserver(60); d2b_x = otr_dst2b.register_relation(2)
    try:
        otr_dst2b.transfer_certified_edge(otr_src, e_tr_ok2, {t_x: d2b_x})
        sub12["second_edge_export_rejected"] = False
    except ValueError as exc:
        sub12["second_edge_export_rejected"] = ("already transferred" in str(exc))
    # Chained W1->W2->W3 transfer uses locally canonical rule_fp, seals W2, and keeps monotone spend count!
    otr_w3 = RelationalEvidenceObserver(60); _p3 = otr_w3.register_relation(2); w3_x = otr_w3.register_relation(2)
    tr_r3, tr_e3 = otr_w3.transfer_certified_edge(otr_dst1, tr_e2, {dst1_x: w3_x})
    w2_sealed = False
    try:
        otr_dst1.spend_slot()
    except ValueError:
        w2_sealed = True
    j_after_w3, _ = otr_w3.spend_slot()
    sub12["chained_w1_w2_w3_monotone"] = w2_sealed and (otr_w3.edges[tr_e3]["parent_rids"] == (w3_x,)) and (j_after_w3 == 4)
    # Explicit failed-W1 ledger continuation via transfer_alpha_ledger seals source & continues monotonically!
    oled_src = RelationalEvidenceObserver(20); oled_src.spend_slot(); oled_src.spend_slot()
    oled_dst = RelationalEvidenceObserver(20)
    oled_dst.transfer_alpha_ledger(oled_src)
    led_src_sealed = False
    try:
        oled_src.spend_slot()
    except ValueError:
        led_src_sealed = True
    j_led_next, _ = oled_dst.spend_slot()
    sub12["transfer_alpha_ledger_monotone"] = led_src_sealed and (j_led_next == 3)
    otr_src2 = RelationalEvidenceObserver(60)
    t2_x, t2_y = otr_src2.register_relation(2), otr_src2.register_relation(2)
    for u in range(60): otr_src2.observe(t2_x, u, u % 2, record_support=False)
    p_tr2 = {"child_rid": t2_y, "parent_rids": (t2_x,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()}
    c_tr2 = otr_src2.certify_predictive(p_tr2, list(range(60)), lambda u, w: u % 2, random.Random(17), max_per_block=20, assimilate=False)
    e_tr2 = otr_src2.install_edge(p_tr2, status="ACTIVE", cert_info=c_tr2)
    otr_spent = RelationalEvidenceObserver(60); sp_x = otr_spent.register_relation(2); otr_spent.spend_slot()
    try:
        otr_spent.transfer_certified_edge(otr_src2, e_tr2, {t2_x: sp_x})
        sub12["spent_destination_rejected"] = False
    except ValueError:
        sub12["spent_destination_rejected"] = True
    otr_src2.edges[e_tr2]["cell_to_label"] = {(0,): 1, (1,): 0}
    otr_dst3 = RelationalEvidenceObserver(60); d3_x = otr_dst3.register_relation(2)
    try:
        otr_dst3.transfer_certified_edge(otr_src2, e_tr2, {t2_x: d3_x})
        sub12["tampered_source_map_rejected"] = False
    except ValueError:
        sub12["tampered_source_map_rejected"] = True
    otr_src3 = RelationalEvidenceObserver(60)
    t3_r, t3_d, t3_y = otr_src3.register_relation(2), otr_src3.register_relation(2), otr_src3.register_relation(2)
    for u in range(60): otr_src3.observe(t3_r, u, u % 2, record_support=False)
    e3_def = otr_src3.install_edge({"child_rid": t3_d, "parent_rids": (t3_r,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()}, status="ACTIVE", oracle_fixture=True)
    otr_src3.edges[e3_def]["cal_counts"][1] = (20, 20)
    p_tr3 = {"child_rid": t3_y, "parent_rids": (t3_d,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()}
    c_tr3 = otr_src3.certify_predictive(p_tr3, list(range(60)), lambda u, w: u % 2, random.Random(171), max_per_block=20, assimilate=False)
    e_tr3 = otr_src3.install_edge(p_tr3, status="ACTIVE", cert_info=c_tr3)
    otr_src3.set_edge_status(e3_def, "SUSPENDED")
    derived_auto_susp = (otr_src3.edges[e_tr3]["status"] == "SUSPENDED")
    otr_dst4 = RelationalEvidenceObserver(60); d4_x = otr_dst4.register_relation(2)
    derived_tr_rej = False
    try:
        otr_dst4.transfer_certified_edge(otr_src3, e_tr3, {t3_d: d4_x})
    except ValueError:
        derived_tr_rej = True
    otr_sup = RelationalEvidenceObserver(60)
    ts_a, ts_y0, ts_y1 = otr_sup.register_relation(2), otr_sup.register_relation(2), otr_sup.register_relation(2)
    e_sup_own = otr_sup.install_edge({"child_rid": ts_y0, "parent_rids": (ts_a,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()}, status="SHADOW")
    s_par = otr_sup.edges[e_sup_own]["support_rid"]
    for u in range(60): otr_sup.observe(s_par, u, u % 2, record_support=False)
    p_sup_tr = {"child_rid": ts_y1, "parent_rids": (s_par,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()}
    c_sup_tr = otr_sup.certify_predictive(p_sup_tr, list(range(60)), lambda u, w: u % 2, random.Random(172), max_per_block=20, assimilate=False)
    e_sup_tr = otr_sup.install_edge(p_sup_tr, status="ACTIVE", cert_info=c_sup_tr)
    sup_par_rej = False
    try:
        otr_dst4.transfer_certified_edge(otr_sup, e_sup_tr, {s_par: d4_x})
    except ValueError as exc:
        sup_par_rej = ("not a raw world relation" in str(exc))
    sub12["derived_and_support_parent_rejected"] = derived_auto_susp and derived_tr_rej and sup_par_rej
    sec12_ok = all(sub12.values())
    # (13) Persistent upstream version binding + transient callback mutation guards (incl. exact threshold-crossing
    #      terminal-write guards for BOTH equiv & dep, loop-exit guard, diagnostic-only confounded mode, & uncertain-parent gap!)
    sub13: Dict[str, bool] = {}
    oup = RelationalEvidenceObserver(60)
    u_a, u_x, u_ctx, u_y, u_z = (
        oup.register_relation(2), oup.register_relation(2), oup.register_relation(2),
        oup.register_relation(2), oup.register_relation(2),
    )
    for u in range(60):
        oup.observe(u_a, u, u % 2, record_support=False)
        oup.observe(u_x, u, (u // 2) % 2, record_support=False)
        oup.observe(u_z, u, (u // 2) % 2, record_support=False)
    e_ctx = oup.install_edge({"child_rid": u_ctx, "parent_rids": (u_x,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()}, status="ACTIVE", oracle_fixture=True)
    oup.edges[e_ctx]["cal_counts"][1] = (20, 20)
    e_base_u = oup.install_edge({"child_rid": u_y, "parent_rids": (u_a,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()}, status="SHADOW")
    sc_up_p = {"child_rid": oup.edges[e_base_u]["support_rid"], "parent_rids": (u_ctx,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()}
    cs_up = oup.certify_support_contrast(e_base_u, sc_up_p, list(range(60)), lambda u, w: (u % 2) if ((u // 2) % 2) == 1 else (1 - (u % 2)), random.Random(18), max_pairs=24, assimilate=False)
    p_up_pred = {"child_rid": u_y, "parent_rids": (u_ctx,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()}
    cp_up = oup.certify_predictive(p_up_pred, list(range(60)), lambda u, w: (u // 2) % 2, random.Random(19), max_per_block=20, assimilate=False)
    base_ver_before = oup.edges[e_base_u]["version"]
    oup.set_edge_status(e_ctx, "SUPERSEDED")
    e_ctx2 = oup.install_edge({"child_rid": u_ctx, "parent_rids": (u_x,), "cell_to_label": {(0,): 1, (1,): 0}, "discovery_units": frozenset()}, status="ACTIVE", oracle_fixture=True)
    oup.edges[e_ctx2]["cal_counts"][1] = (20, 20)
    sub13["stale_scope_parent_upstream_rejected"] = False
    if oup.edges[e_base_u]["version"] == base_ver_before and cs_up["certified"]:
        try:
            oup.install_edge(sc_up_p, status="ACTIVE", cert_info=cs_up)
        except ValueError as exc:
            sub13["stale_scope_parent_upstream_rejected"] = ("upstream defining-edge or fusion-gate version" in str(exc))
    sub13["stale_pred_parent_upstream_rejected"] = False
    if cp_up["certified"]:
        try:
            oup.install_edge(p_up_pred, status="ACTIVE", cert_info=cp_up)
        except ValueError as exc:
            sub13["stale_pred_parent_upstream_rejected"] = ("upstream defining-edge or fusion-gate version" in str(exc))
    sc_raw_p = {"child_rid": oup.edges[e_base_u]["support_rid"], "parent_rids": (u_x,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()}
    mut_sc = [False]
    def _mut_transient_sc(u: int, w: int) -> int:
        if not mut_sc[0]:
            mut_sc[0] = True
            e_tmp = oup.install_edge({"child_rid": u_x, "parent_rids": (u_z,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()}, status="ACTIVE", oracle_fixture=True)
            oup.set_edge_status(e_tmp, "SUSPENDED")
        return (u % 2) if ((u // 2) % 2) == 1 else (1 - (u % 2))
    sub13["support_contrast_transient_mut_refused"] = False
    try:
        oup.certify_support_contrast(e_base_u, sc_raw_p, list(range(60)), _mut_transient_sc, random.Random(20), max_pairs=24, assimilate=False)
    except ValueError as exc:
        sub13["support_contrast_transient_mut_refused"] = ("mutated" in str(exc))
    p_raw_pred = {"child_rid": u_y, "parent_rids": (u_x,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()}
    mut_pr = [False]
    def _mut_transient_pr(u: int, w: int) -> int:
        if not mut_pr[0]:
            mut_pr[0] = True
            e_tmp2 = oup.install_edge({"child_rid": u_x, "parent_rids": (u_z,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()}, status="ACTIVE", oracle_fixture=True)
            oup.set_edge_status(e_tmp2, "SUSPENDED")
        return (u // 2) % 2
    sub13["predictive_transient_mut_refused"] = False
    try:
        oup.certify_predictive(p_raw_pred, list(range(60)), _mut_transient_pr, random.Random(21), max_per_block=20, assimilate=False)
    except ValueError as exc:
        sub13["predictive_transient_mut_refused"] = ("mutated" in str(exc))
    # Retraction excludes scope discovery_units AND refuses mid-callback transient mutation
    oret = RelationalEvidenceObserver(40)
    rr_a, rr_s, rr_y = oret.register_relation(2), oret.register_relation(2), oret.register_relation(2)
    for u in range(40):
        oret.observe(rr_a, u, u % 2, record_support=False); oret.observe(rr_s, u, 1, record_support=False)
    er_base = oret.install_edge({"child_rid": rr_y, "parent_rids": (rr_a,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset(range(10))}, status="ACTIVE", oracle_fixture=True)
    er_sc = oret.install_edge({"child_rid": oret.edges[er_base]["support_rid"], "parent_rids": (rr_s,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset(range(10, 25))}, status="ACTIVE", oracle_fixture=True)
    oret.set_edge_scope(er_base, er_sc, oracle_fixture=True)
    queried_ret: List[int] = []
    oret.certify_failure_retraction(er_base, list(range(40)), lambda u, w: (queried_ret.append(u) or (u % 2)), random.Random(22), max_queries=20)
    sub13["retraction_excludes_scope_disc"] = (len(queried_ret) == 15 and all(u >= 25 for u in queried_ret))
    mut_rf = [False]
    def _mut_ret(u: int, w: int) -> int:
        if not mut_rf[0]:
            mut_rf[0] = True
            e_t3 = oret.install_edge({"child_rid": rr_y, "parent_rids": (rr_a,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()}, status="SHADOW")
            oret.set_edge_status(e_t3, "SUSPENDED")
        return 1 - (u % 2)
    sub13["retraction_transient_mut_refused"] = False
    try:
        oret.certify_failure_retraction(er_base, list(range(25, 40)), _mut_ret, random.Random(23), max_queries=15)
    except ValueError as exc:
        sub13["retraction_transient_mut_refused"] = ("mutated" in str(exc))
    # Split-read contract: distinct/unscoped, EXACT threshold-crossing terminal-write guards for BOTH equiv & dep,
    # loop-exit mutation guard, diagnostic-only confounded mode, AND uncertain-parent hard-MAP vs soft-vote discrepancy!
    def _mk_sp_obs() -> Tuple[RelationalEvidenceObserver, int, int, int, int, int, int]:
        os_i = RelationalEvidenceObserver(200)
        s1, s2, ss, sy = os_i.register_relation(2), os_i.register_relation(2), os_i.register_relation(2), os_i.register_relation(2)
        for u in range(200):
            os_i.observe(s1, u, u % 2, record_support=False)
            os_i.observe(s2, u, (u // 2) % 2, record_support=False)
            os_i.observe(ss, u, 1, record_support=False)
        e1 = os_i.install_edge({"child_rid": sy, "parent_rids": (s1,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()}, status="ACTIVE", oracle_fixture=True)
        e2 = os_i.install_edge({"child_rid": sy, "parent_rids": (s2,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()}, status="ACTIVE", oracle_fixture=True)
        return os_i, s1, s2, ss, sy, e1, e2

    osp, sp_1, sp_2, sp_s, sp_y, esp1, esp2 = _mk_sp_obs()
    sub13["split_same_edge_rejected"] = sub13["split_scoped_edge_rejected"] = False
    try:
        osp.certify_split_read_dependence(esp1, esp1, list(range(200)), lambda u, w: (0, 0), random.Random(24))
    except ValueError as exc:
        sub13["split_same_edge_rejected"] = ("distinct" in str(exc))
    esp_sc = osp.install_edge({"child_rid": osp.edges[esp1]["support_rid"], "parent_rids": (sp_s,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()}, status="ACTIVE", oracle_fixture=True)
    osp.set_edge_scope(esp1, esp_sc, oracle_fixture=True)
    try:
        osp.certify_split_read_dependence(esp1, esp2, list(range(200)), lambda u, w: (0, 0), random.Random(25))
    except ValueError as exc:
        sub13["split_scoped_edge_rejected"] = ("unscoped" in str(exc))
    # Exact threshold-crossing pair count for j=1 (thresh=80.0): equiv (d=0 -> eps_equiv=0.14) and dep (d=+1.0)
    log_thr80 = math.log(80.0)
    log_two = math.log(2.0)
    ev_sim, k_eq_cross = [0.0] * len(BET_LAMBDAS), 0
    while _eproc_step_log(ev_sim, 0.14) < log_thr80:
        k_eq_cross += 1
    k_eq_cross = max(30, k_eq_cross + 1)
    ev_dpos, ev_dneg, k_dep_cross = [0.0] * len(BET_LAMBDAS), [0.0] * len(BET_LAMBDAS), 0
    while (logsumexp([_eproc_step_log(ev_dpos, 1.0), _eproc_step_log(ev_dneg, -1.0)]) - log_two) < log_thr80:
        k_dep_cross += 1
    k_dep_cross += 1
    # (i) Exact threshold-crossing terminal-write guard on EQUIV branch (mutates ONLY on final read of pair k_eq_cross!)
    osp_eq, s1_e, _, _, sy_e, e1_e, e2_e = _mk_sp_obs()
    eq_calls = [0]
    def _mut_eq_terminal(u: int, w: int) -> Tuple[int, int]:
        eq_calls[0] += 1
        if eq_calls[0] == 2 * k_eq_cross:
            et = osp_eq.install_edge({"child_rid": sy_e, "parent_rids": (s1_e,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()}, status="SHADOW")
            osp_eq.set_edge_status(et, "SUSPENDED")
        return (u % 2, (u // 2) % 2)
    sub13["split_equiv_threshold_write_refused"] = False
    try:
        osp_eq.certify_split_read_dependence(e1_e, e2_e, list(range(200)), _mut_eq_terminal, random.Random(26), max_pairs=90, min_equiv_pairs=30)
    except ValueError as exc:
        sub13["split_equiv_threshold_write_refused"] = (
            ("mutated" in str(exc))
            and (eq_calls[0] == 2 * k_eq_cross)
            and (frozenset({e1_e, e2_e}) not in osp_eq.equiv_checked)
        )
    # (ii) Exact threshold-crossing terminal-write guard on DEP branch (mutates ONLY on final read of pair k_dep_cross!)
    osp_dp, s1_d, _, _, sy_d, e1_d, e2_d = _mk_sp_obs()
    dp_calls = [0]
    def _mut_dep_terminal(u: int, w: int) -> Tuple[int, int]:
        dp_calls[0] += 1
        if dp_calls[0] == 2 * k_dep_cross:
            et = osp_dp.install_edge({"child_rid": sy_d, "parent_rids": (s1_d,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()}, status="SHADOW")
            osp_dp.set_edge_status(et, "SUSPENDED")
        return (u % 2, (u // 2) % 2) if (dp_calls[0] % 2 == 1) else (1 - (u % 2), 1 - ((u // 2) % 2))
    sub13["split_dep_threshold_write_refused"] = False
    try:
        osp_dp.certify_split_read_dependence(e1_d, e2_d, list(range(200)), _mut_dep_terminal, random.Random(27), max_pairs=40)
    except ValueError as exc:
        sub13["split_dep_threshold_write_refused"] = (
            ("mutated" in str(exc))
            and (dp_calls[0] == 2 * k_dep_cross)
            and (frozenset({e1_d, e2_d}) not in osp_dp.dep_links)
        )
    # (iii) Loop-exit mutation guard on non-crossing run (max_pairs=5 -> never crosses 80.0!)
    osp_lx, s1_l, _, _, sy_l, e1_l, e2_l = _mk_sp_obs()
    lx_calls = [0]
    def _mut_loop_exit(u: int, w: int) -> Tuple[int, int]:
        lx_calls[0] += 1
        if lx_calls[0] == 10:
            et = osp_lx.install_edge({"child_rid": sy_l, "parent_rids": (s1_l,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()}, status="SHADOW")
            osp_lx.set_edge_status(et, "SUSPENDED")
        return (u % 2, (u // 2) % 2)
    sub13["split_loop_exit_mutation_refused"] = False
    try:
        osp_lx.certify_split_read_dependence(e1_l, e2_l, list(range(200)), _mut_loop_exit, random.Random(28), max_pairs=5)
    except ValueError as exc:
        sub13["split_loop_exit_mutation_refused"] = ("mutated" in str(exc)) and (lx_calls[0] == 10)
    # (iv) single_read_confounded=True is strictly diagnostic-only (NEVER writes dep_links even when dependent=True!)
    cf_calls = [0]
    def _cf_q(u: int, w: int) -> Tuple[int, int]:
        cf_calls[0] += 1
        v = (u % 2) if (cf_calls[0] % 2 == 1) else (1 - (u % 2))
        return (v, 0)
    # Align ec1 and ec2 to cf_x so single-read hits match identically on every pair -> guaranteed crossing with d=+1
    osp_cf2 = RelationalEvidenceObserver(60)
    cf_x, cf_y = osp_cf2.register_relation(2), osp_cf2.register_relation(2)
    for u in range(60): osp_cf2.observe(cf_x, u, u % 2, record_support=False)
    ec1 = osp_cf2.install_edge({"child_rid": cf_y, "parent_rids": (cf_x,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()}, status="ACTIVE", oracle_fixture=True)
    ec2 = osp_cf2.install_edge({"child_rid": cf_y, "parent_rids": (cf_x,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()}, status="ACTIVE", oracle_fixture=True)
    r_cf = osp_cf2.certify_split_read_dependence(ec1, ec2, list(range(60)), _cf_q, random.Random(29), max_pairs=30, single_read_confounded=True)
    sub13["split_confounded_diagnostic_only"] = (r_cf["dependent"] is True) and (frozenset({ec1, ec2}) not in osp_cf2.dep_links)
    # (v) Uncertain-parent binary AND discrepancy: hard MAP predicts 1 (both parents P(1) in (0.5, 0.707)) while soft vote favors 0!
    ounc = RelationalEvidenceObserver(2)
    ux1, ux2, uy_and = ounc.register_relation(2), ounc.register_relation(2), ounc.register_relation(2)
    ounc.observe(ux1, 0, 1, record_support=False); ounc.observe(ux2, 0, 1, record_support=False)
    ounc.advance_clock(60)  # Decays each parent P(1) into (0.5, 0.707) -> P(1)^2 < 0.5!
    e_and = ounc.install_edge(
        {"child_rid": uy_and, "parent_rids": (ux1, ux2), "cell_to_label": {(0, 0): 0, (0, 1): 0, (1, 0): 0, (1, 1): 1}, "discovery_units": frozenset()},
        status="ACTIVE", oracle_fixture=True,
    )
    ounc.edges[e_and]["cal_counts"][1] = (1000, 1000)
    p1_u = ounc.predict_posterior(ux1, 0)[1]
    hard_and = ounc._cell_map_pred(ounc.edges[e_and], 0)
    soft_and_dist, _ = ounc._eval_edge_soft_dist(ounc.edges[e_and], 0)
    sub13["uncertain_parent_hard_vs_soft_gap"] = (0.5 < p1_u < 0.7071) and (hard_and == 1) and (soft_and_dist[0] > 0.5)
    # (vi) Shared child_rid check & versioned fusion-gate invalidation (both directions, active/contrast/pending/mid-callback, hard-MAP flip!)
    ofus = RelationalEvidenceObserver(300)
    fa1, fa2, fz, fd, fy, fy2 = (ofus.register_relation(2) for _ in range(6))
    for u in range(300):
        b_u = u % 2
        for _ in range(3):
            ofus.observe(fa1, u, b_u, record_support=False)
            ofus.observe(fa2, u, b_u, record_support=False)
        ofus.observe(fz, u, (u // 2) % 2, record_support=False)
        if u % 4 == 1:
            ofus.observe(fd, u, 0, record_support=False)  # Direct ~5.85:1 for 0 vs two 3:1 incoming edges for 1!
    fe1 = ofus.install_edge({"child_rid": fd, "parent_rids": (fa1,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()}, status="ACTIVE", oracle_fixture=True)
    fe2 = ofus.install_edge({"child_rid": fd, "parent_rids": (fa2,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()}, status="ACTIVE", oracle_fixture=True)
    ofus.edges[fe1]["cal_counts"][1] = (14, 18)  # (14+1)/(18+2) = 0.75 (3:1 odds)
    ofus.edges[fe2]["cal_counts"][1] = (14, 18)
    fe_other = ofus.install_edge({"child_rid": fy2, "parent_rids": (fa1,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()}, status="ACTIVE", oracle_fixture=True)
    sub13["split_diff_child_rejected"] = False
    try:
        ofus.certify_split_read_dependence(fe1, fe_other, list(range(300)), lambda u, w: (0, 0), random.Random(300))
    except ValueError as exc:
        sub13["split_diff_child_rejected"] = ("same child_rid" in str(exc))
    ofus.set_edge_status(fe_other, "SUPERSEDED")
    hard_d_closed = argmax_equivariant(ofus.predict_posterior(fd, 1))  # 3:1 vs ~5.85:1 -> 0
    p_fd_y = {"child_rid": fy, "parent_rids": (fd,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()}
    p_fd_y2 = {"child_rid": fy2, "parent_rids": (fd,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()}
    q_fd_match = lambda u, w: argmax_equivariant(ofus.predict_posterior(fd, u)) or 0
    c_fd1 = ofus.certify_predictive(p_fd_y, list(range(300)), q_fd_match, random.Random(301), max_per_block=20, assimilate=False)
    e_fd = ofus.install_edge(p_fd_y, status="ACTIVE", cert_info=c_fd1)
    p_fd_sc = {"child_rid": ofus.edges[e_fd]["support_rid"], "parent_rids": (fz,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()}
    q_fd_sc = lambda u, w: q_fd_match(u, w) if ((u // 2) % 2) == 1 else (1 - q_fd_match(u, w))
    c_sc1 = ofus.certify_support_contrast(e_fd, p_fd_sc, list(range(300)), q_fd_sc, random.Random(302), max_pairs=24, assimilate=False)
    e_sc1 = ofus.install_edge(p_fd_sc, status="ACTIVE", cert_info=c_sc1)
    c_pend1 = ofus.certify_predictive(p_fd_y2, list(range(300)), q_fd_match, random.Random(303), max_per_block=20, assimilate=False)
    # Direction 1: neither -> equiv opens product fusion gate (3*3=9:1 > 5.85:1 -> hard MAP of fd at u=1 flips 0 -> 1!)
    r_f_open = ofus.certify_split_read_dependence(fe1, fe2, list(range(300)), lambda u, w: (u % 2, u % 2), random.Random(304), max_pairs=140, min_equiv_pairs=30)
    hard_d_open = argmax_equivariant(ofus.predict_posterior(fd, 1))
    pend1_rejected = False
    try:
        ofus.install_edge(p_fd_y2, status="ACTIVE", cert_info=c_pend1)
    except ValueError as exc:
        pend1_rejected = ("upstream" in str(exc))
    sub13["fusion_gate_open_invalidates_downstream"] = (
        r_f_open["equiv_certified"]
        and hard_d_closed == 0
        and hard_d_open == 1
        and ofus.edges[e_fd]["status"] == "SUSPENDED"
        and c_fd1["j_slot"] in ofus._revoked_slots
        and ofus.edges[e_sc1]["status"] == "SUSPENDED"
        and c_sc1["j_slot"] in ofus._revoked_slots
        and pend1_rejected
    )
    # Direction 2: equiv -> dep closes product fusion gate (hard MAP flips back 1 -> 0; suspends recertified downstream & rejects pending!)
    c_fd2 = ofus.certify_predictive(p_fd_y, list(range(300)), q_fd_match, random.Random(305), max_per_block=20, assimilate=False)
    ofus.set_edge_status(e_fd, "ACTIVE", cert_info=c_fd2)
    c_sc2 = ofus.certify_support_contrast(e_fd, p_fd_sc, list(range(300)), q_fd_sc, random.Random(306), max_pairs=24, assimilate=False)
    e_sc2 = ofus.install_edge(p_fd_sc, status="ACTIVE", cert_info=c_sc2)
    c_pend2 = ofus.certify_predictive(p_fd_y2, list(range(300)), q_fd_match, random.Random(307), max_per_block=20, assimilate=False)
    dep_calls2 = [0]
    def _q_dep_close(u: int, w: int) -> Tuple[int, int]:
        dep_calls2[0] += 1
        v = (u % 2) if (dep_calls2[0] % 2 == 1) else (1 - (u % 2))
        return (v, v)
    r_f_close = ofus.certify_split_read_dependence(fe1, fe2, list(range(300)), _q_dep_close, random.Random(308), max_pairs=60)
    hard_d_reclosed = argmax_equivariant(ofus.predict_posterior(fd, 1))
    pend2_rejected = False
    try:
        ofus.install_edge(p_fd_y2, status="ACTIVE", cert_info=c_pend2)
    except ValueError as exc:
        pend2_rejected = ("upstream" in str(exc))
    sub13["fusion_gate_close_invalidates_downstream"] = (
        r_f_close["dependent"]
        and hard_d_reclosed == 0
        and ofus.edges[e_fd]["status"] == "SUSPENDED"
        and c_fd2["j_slot"] in ofus._revoked_slots
        and ofus.edges[e_sc2]["status"] == "SUSPENDED"
        and c_sc2["j_slot"] in ofus._revoked_slots
        and pend2_rejected
    )
    # Mid-callback fusion-gate flip (none -> equiv on a fresh pair) during certify_predictive MUST refuse issuance!
    ocbf = RelationalEvidenceObserver(300)
    ca1, ca2, cfd, cy2 = (ocbf.register_relation(2) for _ in range(4))
    for u in range(300):
        b_u = u % 2
        for _ in range(3):
            ocbf.observe(ca1, u, b_u, record_support=False)
            ocbf.observe(ca2, u, b_u, record_support=False)
    cfe1 = ocbf.install_edge({"child_rid": cfd, "parent_rids": (ca1,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()}, status="ACTIVE", oracle_fixture=True)
    cfe2 = ocbf.install_edge({"child_rid": cfd, "parent_rids": (ca2,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()}, status="ACTIVE", oracle_fixture=True)
    ocbf.edges[cfe1]["cal_counts"][1] = (14, 18)
    ocbf.edges[cfe2]["cal_counts"][1] = (14, 18)
    p_cb_y2 = {"child_rid": cy2, "parent_rids": (cfd,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()}
    cb_flipped = [False]
    def _q_cb_flip(u: int, w: int) -> int:
        if not cb_flipped[0]:
            cb_flipped[0] = True
            ocbf.certify_split_read_dependence(cfe1, cfe2, list(range(300)), lambda u2, w2: (u2 % 2, u2 % 2), random.Random(309), max_pairs=140, min_equiv_pairs=30)
        return u % 2
    sub13["fusion_gate_mid_callback_refused"] = False
    try:
        ocbf.certify_predictive(p_cb_y2, list(range(300)), _q_cb_flip, random.Random(310), max_per_block=20, assimilate=False)
    except ValueError as exc:
        sub13["fusion_gate_mid_callback_refused"] = ("mutated" in str(exc)) and cb_flipped[0]
    # (vii) Directly observed support relation (SHADOW owner fed by fused relation; NO active edge defining S):
    #       flipping upstream fusion gate MUST both revoke an installed consumer AND refuse a pending consumer of S!
    osof = RelationalEvidenceObserver(300)
    sa1, sa2, sfd, sy_own, sy_act, sy_pend = (osof.register_relation(2) for _ in range(6))
    for u in range(300):
        b_u = u % 2
        for _ in range(3):
            osof.observe(sa1, u, b_u, record_support=False)
            osof.observe(sa2, u, b_u, record_support=False)
    sfe1 = osof.install_edge({"child_rid": sfd, "parent_rids": (sa1,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()}, status="ACTIVE", oracle_fixture=True)
    sfe2 = osof.install_edge({"child_rid": sfd, "parent_rids": (sa2,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()}, status="ACTIVE", oracle_fixture=True)
    osof.edges[sfe1]["cal_counts"][1] = (14, 18)
    osof.edges[sfe2]["cal_counts"][1] = (14, 18)
    e_sh_own = osof.install_edge({"child_rid": sy_own, "parent_rids": (sfd,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()}, status="SHADOW")
    s_own = osof.edges[e_sh_own]["support_rid"]
    for u in range(300):
        osof.observe(sy_own, u, 0, record_support=True)  # Generates direct support observations on s_own (no active defining edge on s_own!)
    p_act_s = {"child_rid": sy_act, "parent_rids": (s_own,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()}
    p_pend_s = {"child_rid": sy_pend, "parent_rids": (s_own,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()}
    q_s_match = lambda u, w: 1 - (u % 2)
    c_act_s = osof.certify_predictive(p_act_s, list(range(300)), q_s_match, random.Random(311), max_per_block=20, assimilate=False)
    e_act_s = osof.install_edge(p_act_s, status="ACTIVE", cert_info=c_act_s)
    c_pend_s = osof.certify_predictive(p_pend_s, list(range(300)), q_s_match, random.Random(312), max_per_block=20, assimilate=False)
    r_sof_open = osof.certify_split_read_dependence(sfe1, sfe2, list(range(300)), lambda u, w: (u % 2, u % 2), random.Random(313), max_pairs=140, min_equiv_pairs=30)
    pend_s_rejected = False
    try:
        osof.install_edge(p_pend_s, status="ACTIVE", cert_info=c_pend_s)
    except ValueError as exc:
        pend_s_rejected = ("upstream" in str(exc))
    sub13["support_owner_fusion_invalidates_installed_and_pending"] = (
        c_act_s["certified"]
        and c_pend_s["certified"]
        and bool(c_pend_s["upstream_versions"])
        and r_sof_open["equiv_certified"]
        and osof.edges[e_act_s]["status"] == "SUSPENDED"
        and c_act_s["j_slot"] in osof._revoked_slots
        and pend_s_rejected
    )
    # (viii) Nested support stream (E1->S1->E2->S2->consumer & E3 contrast on S2) with ALREADY-INSTALLED partial scope:
    #        attaching partial scope to E1 preserves E2/sc_part while suspending installed S2 consumer & E3 contrast,
    #        rejecting pending certs, preserving transitive ancestry, AND resetting stale S1/S2 tracks & snapshots!
    onst = RelationalEvidenceObserver(100)
    nx, np_r, nz, ny, nw1, nw2, nq, nq2, nz_obs = (onst.register_relation(2) for _ in range(9))
    for u in range(100):
        onst.observe(nx, u, u % 2, record_support=False)
        onst.observe(np_r, u, (u // 2) % 2, record_support=False)
        onst.observe(nz, u, (u // 4) % 2, record_support=False)
        onst.observe(nq, u, (u // 4) % 2, record_support=False)
        onst.observe(nq2, u, (u // 4) % 2, record_support=False)
    p_e1_n = {"child_rid": ny, "parent_rids": (nx,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()}
    e1_n = onst.install_edge(p_e1_n, status="ACTIVE", oracle_fixture=True)
    s1_n = onst.edges[e1_n]["support_rid"]
    p_sc_part = {"child_rid": s1_n, "parent_rids": (np_r,), "cell_to_label": {(1,): 1}, "discovery_units": frozenset()}
    sc_part = onst.install_edge(p_sc_part, status="ACTIVE", oracle_fixture=True)  # Installed BEFORE preparing S2 consumers/contrasts!
    e2_n = onst.install_edge({"child_rid": s1_n, "parent_rids": (nz,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()}, status="ACTIVE", oracle_fixture=True)
    s2_n = onst.edges[e2_n]["support_rid"]
    for u in range(100):
        onst.observe(ny, u, u % 2, record_support=True, snapshot_parents=[nq])  # Recursive: s1_n=1, s2_n=((u//4)%2) + e2_n cal/mon + snaps!
    e2_had_cal_mon_before = bool(onst.edges[e2_n]["cal_counts"]) and bool(onst.edges[e2_n]["block_tracks"])
    p_cons1 = {"child_rid": nw1, "parent_rids": (s2_n,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()}
    p_cons2 = {"child_rid": nw2, "parent_rids": (s2_n,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()}
    q_s2_match = lambda u, w: (u // 4) % 2
    c_cons1 = onst.certify_predictive(p_cons1, list(range(100)), q_s2_match, random.Random(314), max_per_block=20, assimilate=False)
    e_cons1 = onst.install_edge(p_cons1, status="ACTIVE", cert_info=c_cons1)
    onst.edges[e_cons1]["cal_counts"][1] = (20, 20)
    # Cache world relation nw1's derived posterior (which depends on old S2 stream!) as a parent snapshot on nz_obs:
    onst.observe(nz_obs, 0, 0, record_support=False, snapshot_parents=[nw1])
    snap_nw1_before = onst._aligned_post(nz_obs, nw1, 0)
    c_cons2_pend = onst.certify_predictive(p_cons2, list(range(100)), q_s2_match, random.Random(315), max_per_block=20, assimilate=False)
    # Disjoint-parent contrast edges targeting S2 (both installed E3 AND pending contrast certificate)!
    p_e3 = {"child_rid": s2_n, "parent_rids": (nq,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()}
    c_e3_inst = onst.certify_support_contrast(e2_n, p_e3, list(range(100)), lambda u, w: 1, random.Random(317), max_pairs=24, assimilate=False)
    e3_n = onst.install_edge(p_e3, status="ACTIVE", cert_info=c_e3_inst)
    e3_anc_before = set(onst.edges[e3_n]["ancestors"])
    p_e3_pend = {"child_rid": s2_n, "parent_rids": (nq2,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()}
    c_e3_pend = onst.certify_support_contrast(e2_n, p_e3_pend, list(range(100)), lambda u, w: 1, random.Random(318), max_pairs=24, assimilate=False)
    c_e1_sc = onst.certify_predictive(p_e1_n, list(range(100)), lambda u, w: u % 2, random.Random(316), max_per_block=20, scope_proposal=p_sc_part, assimilate=False)
    onst.set_edge_scope(e1_n, sc_part, pred_cert=c_e1_sc)
    pend_n_rejected = False
    try:
        onst.install_edge(p_cons2, status="ACTIVE", cert_info=c_cons2_pend)
    except ValueError as exc:
        pend_n_rejected = ("upstream" in str(exc))
    pend_e3_rejected = False
    try:
        onst.install_edge(p_e3_pend, status="ACTIVE", cert_info=c_e3_pend)
    except ValueError as exc:
        pend_e3_rejected = ("upstream" in str(exc))
    # GPT P0-5 check: stale pre-scope S1/S2 tracks, preserved e2_n cal/monitors, AND cached derived world snapshot nw1 MUST reset!
    stale_s_reset_ok = (
        e2_had_cal_mon_before
        and (snap_nw1_before is not None and abs(snap_nw1_before[0] - 0.5) > 0.1)
        and (not onst.edges[e2_n]["cal_counts"])
        and (not onst.edges[e2_n]["block_tracks"])
        and (onst._aligned_post(nz_obs, nw1, 0) is None)
        and (not onst.relations[s1_n].has_obs(0))
        and (not onst.relations[s2_n].has_obs(0))
        and ((s1_n, 0, 0) not in onst._aligned_snaps)
        and ((s2_n, 0, 0) not in onst._aligned_snaps)
        and (argmax_equivariant(onst.predict_posterior(s1_n, 0)) is None)
        and (argmax_equivariant(onst.predict_posterior(s2_n, 0)) is None)
        and (onst.discover_support_scope(e2_n, [nq], list(range(100)), max_arity=1, rng_tie=random.Random(319)) is None)
        and (not onst.certify_predictive(p_cons1, list(range(100)), q_s2_match, random.Random(3191), max_per_block=20, assimilate=False)["certified"])
    )
    onst.observe(ny, 0, 0, record_support=True, snapshot_parents=[nq])  # Excluded unit (np_r(0)=0): MUST NOT write S1/S2!
    onst.observe(ny, 2, 0, record_support=True, snapshot_parents=[nq])  # In-scope unit (np_r(2)=1): writes fresh S1 & S2!
    post_scope_stream_ok = (
        (not onst.relations[s1_n].has_obs(0))
        and (not onst.relations[s2_n].has_obs(0))
        and onst.relations[s1_n].has_obs(2)
        and onst.relations[s2_n].has_obs(2)
    )
    sub13["nested_support_stream_partial_scope_invalidation"] = (
        c_cons1["certified"]
        and c_cons2_pend["certified"]
        and c_e3_inst["certified"]
        and c_e3_pend["certified"]
        and c_e1_sc["certified"]
        and (not (e3_anc_before & {nx, np_r, ny, nz, s1_n, s2_n}))
        and onst.edges[sc_part]["status"] == "ACTIVE"
        and onst.edges[e2_n]["status"] == "ACTIVE"
        and onst.edges[e_cons1]["status"] == "SUSPENDED"
        and c_cons1["j_slot"] in onst._revoked_slots
        and onst.edges[e3_n]["status"] == "SUSPENDED"
        and c_e3_inst["j_slot"] in onst._revoked_slots
        and pend_n_rejected
        and pend_e3_rejected
        and {nx, np_r, ny, nz, s1_n}.issubset(onst.rel_meta[s2_n]["ancestors"])
        and stale_s_reset_ok
        and post_scope_stream_ok
    )
    # (ix) Recursive observe() freezes all precommits against pre-event state (named sibling state equality to 15 decimal places across BOTH insertion orders!)
    sib_states: Dict[str, Dict[str, Any]] = {}
    sib_ok = True
    for sib_order in ("ab", "ba"):
        osib = RelationalEvidenceObserver(4)
        sx_r, sy_r = osib.register_relation(2), osib.register_relation(2)
        osib.observe(sx_r, 0, 1, record_support=False)
        p_sib = {"child_rid": sy_r, "parent_rids": (sx_r,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()}
        if sib_order == "ab":
            ea_s = osib.install_edge(p_sib, status="SHADOW")
            eb_s = osib.install_edge(p_sib, status="SHADOW")
        else:
            eb_s = osib.install_edge(p_sib, status="SHADOW")
            ea_s = osib.install_edge(p_sib, status="SHADOW")
        sa_r, sb_r = osib.edges[ea_s]["support_rid"], osib.edges[eb_s]["support_rid"]
        e_nest_s = osib.install_edge({"child_rid": sb_r, "parent_rids": (sa_r,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()}, status="SHADOW")
        s_nest_r = osib.edges[e_nest_s]["support_rid"]
        osib.observe(sy_r, 0, 1, record_support=True, snapshot_parents=[sx_r])
        cur_st: Dict[str, Any] = {}
        for nm, e_id, s_id in (("A", ea_s, sa_r), ("B", eb_s, sb_r)):
            cur_st[nm] = {
                "post": tuple(round(v, 15) for v in osib.direct_posterior(s_id, 0)),
                "n_obs": osib.relations[s_id].n_obs(0),
                "snaps": {p: tuple(round(v, 15) for v in pv) for p, pv in osib._aligned_snaps.get((s_id, 0, 0), {}).items()},
                "cal": dict(osib.edges[e_id]["cal_counts"]),
                "mon": {
                    k: (tr.n_obs(0), tuple(round(v, 15) for v in tr.posterior_at(0, osib.phys_clock, 0)))
                    for k, tr in osib.edges[e_id]["block_tracks"].items()
                },
            }
        sib_states[sib_order] = cur_st
        if not (
            osib.relations[sa_r].has_obs(0)
            and osib.relations[sb_r].has_obs(0)
            and (not osib.relations[s_nest_r].has_obs(0))
            and (not osib.edges[e_nest_s]["cal_counts"])
            and (not osib.edges[e_nest_s]["block_tracks"])
        ):
            sib_ok = False
    sub13["recursive_observe_no_same_event_sibling_leakage"] = (
        sib_ok
        and sib_states["ab"] == sib_states["ba"]
        and sib_states["ab"]["A"] == sib_states["ab"]["B"]
        and sib_states["ab"]["A"]["n_obs"] == 1
        and sib_states["ab"]["A"]["cal"] == {1: (1, 1)}
        and 1 in sib_states["ab"]["A"]["mon"]
        and sx_r in sib_states["ab"]["A"]["snaps"]
    )
    # (x) Full target-data selection footprint excluded from certification (BOTH predictive & support-contrast):
    #     row u_leak scores a losing candidate, lacks winner's endpoint snapshot, yet has winner's current posterior!
    odf = RelationalEvidenceObserver(40)
    p_win, p_lose, y_df = (odf.register_relation(2) for _ in range(3))
    for u in range(16):
        odf.observe(p_win, u, u % 2, record_support=False)
        odf.observe(p_lose, u, (u // 2) % 2, record_support=False)
        odf.observe(y_df, u, u % 2, record_support=False, snapshot_parents=[p_win, p_lose])
    # Row 16: endpoint snapshot ONLY for losing candidate p_lose, then later current posterior for p_win!
    odf.observe(p_lose, 16, 0, record_support=False)
    odf.observe(y_df, 16, 0, record_support=False, snapshot_parents=[p_lose])
    odf.observe(p_win, 16, 0, record_support=False)
    for u in range(17, 40):
        odf.observe(p_win, u, u % 2, record_support=False)
    prop_df = odf.discover_predictive_relation(y_df, [p_win, p_lose], list(range(17)), max_arity=1, rng_tie=random.Random(320))
    queried_df: List[int] = []
    def _q_df(u: int, w: int) -> int:
        queried_df.append(u)
        return u % 2
    cert_df = (
        odf.certify_predictive(prop_df, [16] + list(range(17, 40)), _q_df, random.Random(321), max_per_block=24, assimilate=False)
        if prop_df is not None else {"certified": False}
    )
    # Same full-footprint exclusion check for discover_support_scope -> certify_support_contrast!
    odf2 = RelationalEvidenceObserver(60)
    x_sc, z_win, z_lose, y_sc = (odf2.register_relation(2) for _ in range(4))
    eb_sc = odf2.install_edge({"child_rid": y_sc, "parent_rids": (x_sc,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()}, status="SHADOW")
    for u in range(20):
        odf2.observe(x_sc, u, u % 2, record_support=False)
        odf2.observe(z_win, u, (u // 2) % 2, record_support=False)
        odf2.observe(z_lose, u, (u // 4) % 2, record_support=False)
        odf2.observe(y_sc, u, (u % 2) if ((u // 2) % 2) == 1 else (1 - (u % 2)), record_support=True, snapshot_parents=[z_win, z_lose])
    # Row 20: support obs with snapshot ONLY for z_lose, then later current posterior for z_win!
    odf2.observe(x_sc, 20, 0, record_support=False)
    odf2.observe(z_lose, 20, 0, record_support=False)
    odf2.observe(y_sc, 20, 1, record_support=True, snapshot_parents=[z_lose])
    odf2.observe(z_win, 20, 0, record_support=False)
    for u in range(21, 60):
        odf2.observe(x_sc, u, u % 2, record_support=False)
        odf2.observe(z_win, u, (u // 2) % 2, record_support=False)
    sc_prop_df = odf2.discover_support_scope(eb_sc, [z_win, z_lose], list(range(21)), max_arity=1, rng_tie=random.Random(322))
    queried_sc_df: List[int] = []
    def _q_sc_df(u: int, w: int) -> int:
        queried_sc_df.append(u)
        return (u % 2) if ((u // 2) % 2) == 1 else (1 - (u % 2))
    cert_sc_df = (
        odf2.certify_support_contrast(eb_sc, sc_prop_df, [20] + list(range(21, 60)), _q_sc_df, random.Random(323), max_pairs=24, assimilate=False)
        if sc_prop_df is not None else {"certified": False}
    )
    sub13["discovery_full_footprint_excluded"] = (
        prop_df is not None
        and prop_df["parent_rids"] == (p_win,)
        and 16 in prop_df["discovery_units"]
        and 16 not in prop_df["fit_units"]
        and cert_df["certified"]
        and 16 not in queried_df
        and sc_prop_df is not None
        and sc_prop_df["parent_rids"] == (z_win,)
        and 20 in sc_prop_df["discovery_units"]
        and 20 not in sc_prop_df["fit_units"]
        and cert_sc_df["certified"]
        and 20 not in queried_sc_df
    )
    # (xi) Context-bound authorization, lifecycle isolation & strict integer context validation (GPT P0-4 & P0-5):
    #      w=0 edge MUST NOT vote/calibrate in w=1; w=1 structural edits MUST NOT invalidate w=0 consumers/pending certs;
    #      opposite-direction edges in distinct contexts MUST be allowed; non-int w (0.5, True) MUST raise ValueError!
    ocw = RelationalEvidenceObserver(80)
    cx, cy, cy_p2, cq_w1 = (ocw.register_relation(2) for _ in range(4))
    for u in range(80):
        ocw.observe(cx, u, u % 2, w=0, record_support=False)
        ocw.observe(cx, u, u % 2, w=1, record_support=False)
        ocw.observe(cq_w1, u, u % 2, w=1, record_support=False)
    for u in range(16):
        ocw.observe(cy, u, u % 2, w=0, record_support=False, snapshot_parents=[cx])
    p_w0 = ocw.discover_predictive_relation(cy, [cx], list(range(16)), max_arity=1, w=0, rng_tie=random.Random(324))
    c_w0 = ocw.certify_predictive(p_w0, list(range(16, 60)), lambda u, w: u % 2, random.Random(325), max_per_block=20, w=0, assimilate=False) if p_w0 else {"certified": False}
    e_w0 = ocw.install_edge(p_w0, status="ACTIVE", cert_info=c_w0) if (p_w0 and c_w0["certified"]) else -1
    if e_w0 >= 0:
        ocw.edges[e_w0]["cal_counts"][1] = (20, 20)
    vote_w0_ok = (e_w0 >= 0 and argmax_equivariant(ocw.predict_posterior(cy, 70, w=0)) == 0)
    vote_w1_closed = (e_w0 >= 0 and argmax_equivariant(ocw.predict_posterior(cy, 70, w=1)) is None)
    for u in range(71, 75):
        ocw.observe(cy, u, 1 - (u % 2), w=1, record_support=True)
    cal_w1_unchanged = (e_w0 >= 0 and ocw.edges[e_w0]["cal_counts"] == {1: (20, 20)})
    supp_w1_empty = (e_w0 >= 0 and (not ocw.relations[ocw.edges[e_w0]["support_rid"]].has_obs(71, w=1)))
    slots_before_err = ocw.slot_count
    cert_mismatch_rejected = False
    try:
        if p_w0 is not None:
            ocw.certify_predictive(p_w0, list(range(16, 60)), lambda u, w: u % 2, random.Random(326), max_per_block=20, w=1, assimilate=False)
    except ValueError as exc:
        cert_mismatch_rejected = ("context" in str(exc))
    retract_mismatch_rejected = False
    try:
        if e_w0 >= 0:
            ocw.certify_failure_retraction(e_w0, list(range(16, 60)), lambda u, w: 1 - (u % 2), random.Random(327), max_queries=20, w=1)
    except ValueError as exc:
        retract_mismatch_rejected = ("context" in str(exc))
    no_spend_on_ctx_err = (ocw.slot_count == slots_before_err)
    c_w0_b = ocw.certify_predictive(p_w0, list(range(16, 60)), lambda u, w: u % 2, random.Random(328), max_per_block=20, w=0, assimilate=False) if p_w0 else {"certified": False}
    install_ctx_mismatch_rejected = False
    try:
        if p_w0 is not None and c_w0_b["certified"]:
            ocw.install_edge({**p_w0, "context_w": 1}, status="ACTIVE", cert_info=c_w0_b)
    except ValueError as exc:
        install_ctx_mismatch_rejected = ("context_w" in str(exc))
    # Cross-context lifecycle non-interference: prepare a pending w=0 cert on cx -> cy_p2, then install cq_w1 -> cx in w=1!
    p_w0_p2 = {"child_rid": cy_p2, "parent_rids": (cx,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset(), "context_w": 0}
    c_w0_p2 = ocw.certify_predictive(p_w0_p2, list(range(16, 60)), lambda u, w: u % 2, random.Random(331), max_per_block=20, w=0, assimilate=False)
    ocw.install_edge({"child_rid": cx, "parent_rids": (cq_w1,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset(), "context_w": 1}, status="ACTIVE", oracle_fixture=True)
    e_w0_p2 = ocw.install_edge(p_w0_p2, status="ACTIVE", cert_info=c_w0_p2) if c_w0_p2["certified"] else -1
    w0_survives_w1_edit = (e_w0 >= 0 and ocw.edges[e_w0]["status"] == "ACTIVE" and e_w0_p2 >= 0 and ocw.edges[e_w0_p2]["status"] == "ACTIVE")
    # Opposite-direction edges in distinct contexts (cx -> cy in w=0, cy -> cx in w=1) allowed; cy -> cx in w=0 rejected!
    opp_w1_ok = False
    try:
        ocw.install_edge({"child_rid": cx, "parent_rids": (cy,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset(), "context_w": 1}, status="ACTIVE", oracle_fixture=True)
        opp_w1_ok = True
    except ValueError:
        opp_w1_ok = False
    same_w0_cyc_rejected = False
    try:
        ocw.install_edge({"child_rid": cx, "parent_rids": (cy,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset(), "context_w": 0}, status="ACTIVE", oracle_fixture=True)
    except ValueError as exc:
        same_w0_cyc_rejected = ("Cyclic" in str(exc))
    # Non-integer contexts (float 0.5, bool True) MUST raise ValueError at entry!
    bad_w_rejected = True
    for bad_w in (0.5, True):
        for fn_bad in (
            lambda bw=bad_w: ocw.observe(cx, 0, 1, w=bw, record_support=False),  # type: ignore[arg-type]
            lambda bw=bad_w: ocw.predict_posterior(cy, 0, w=bw),  # type: ignore[arg-type]
            lambda bw=bad_w: ocw.install_edge({"child_rid": cy, "parent_rids": (cx,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset(), "context_w": bw}, status="SHADOW"),
        ):
            try:
                fn_bad()
                bad_w_rejected = False
            except ValueError:
                pass
    # Genuine w=1 certification & deployment coexists independently with w=0!
    ocw2 = RelationalEvidenceObserver(80)
    cx2, cy2_c = ocw2.register_relation(2), ocw2.register_relation(2)
    for u in range(80):
        ocw2.observe(cx2, u, u % 2, w=0, record_support=False)
        ocw2.observe(cx2, u, u % 2, w=1, record_support=False)
    for u in range(16):
        ocw2.observe(cy2_c, u, u % 2, w=0, record_support=False, snapshot_parents=[cx2])
        ocw2.observe(cy2_c, u, 1 - (u % 2), w=1, record_support=False, snapshot_parents=[cx2])
    pw0_2 = ocw2.discover_predictive_relation(cy2_c, [cx2], list(range(16)), max_arity=1, w=0, rng_tie=random.Random(324))
    cw0_2 = ocw2.certify_predictive(pw0_2, list(range(16, 60)), lambda u, w: u % 2, random.Random(325), max_per_block=20, w=0, assimilate=False) if pw0_2 else {"certified": False}
    ew0_2 = ocw2.install_edge(pw0_2, status="ACTIVE", cert_info=cw0_2) if (pw0_2 and cw0_2["certified"]) else -1
    pw1_2 = ocw2.discover_predictive_relation(cy2_c, [cx2], list(range(16)), max_arity=1, w=1, rng_tie=random.Random(329))
    cw1_2 = ocw2.certify_predictive(pw1_2, list(range(16, 60)), lambda u, w: 1 - (u % 2), random.Random(330), max_per_block=20, w=1, assimilate=False) if pw1_2 else {"certified": False}
    ew1_2 = ocw2.install_edge(pw1_2, status="ACTIVE", cert_info=cw1_2) if (pw1_2 and cw1_2["certified"]) else -1
    if ew0_2 >= 0 and ew1_2 >= 0:
        ocw2.edges[ew0_2]["cal_counts"][1] = (20, 20)
        ocw2.edges[ew1_2]["cal_counts"][1] = (20, 20)
    coexist_ok = (
        ew0_2 >= 0 and ew1_2 >= 0
        and pw1_2 is not None and pw1_2["context_w"] == 1
        and cw1_2["context_w"] == 1
        and ocw2.edges[ew1_2]["context_w"] == 1
        and argmax_equivariant(ocw2.predict_posterior(cy2_c, 70, w=0)) == 0
        and argmax_equivariant(ocw2.predict_posterior(cy2_c, 70, w=1)) == 1
    )
    sub13["context_w_binding_and_isolation"] = (
        p_w0 is not None and p_w0["context_w"] == 0
        and c_w0["certified"] and c_w0["context_w"] == 0
        and vote_w0_ok and vote_w1_closed
        and cal_w1_unchanged and supp_w1_empty
        and cert_mismatch_rejected and retract_mismatch_rejected and no_spend_on_ctx_err
        and install_ctx_mismatch_rejected
        and w0_survives_w1_edit and opp_w1_ok and same_w0_cyc_rejected and bad_w_rejected
        and coexist_ok
    )
    # (xii) GPT P0-3: Non-erasing dependence veto (dependence -> equivalence on the SAME unchanged pair):
    #       subsequent equivalence pass MUST NOT erase dep_links or enable product fusion!
    odv = RelationalEvidenceObserver(300)
    dv1, dv2, dvy = (odv.register_relation(2) for _ in range(3))
    for u in range(300):
        for _ in range(3):
            odv.observe(dv1, u, u % 2, record_support=False)
            odv.observe(dv2, u, u % 2, record_support=False)
    de1 = odv.install_edge({"child_rid": dvy, "parent_rids": (dv1,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()}, status="ACTIVE", oracle_fixture=True)
    de2 = odv.install_edge({"child_rid": dvy, "parent_rids": (dv2,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()}, status="ACTIVE", oracle_fixture=True)
    odv.edges[de1]["cal_counts"][1] = (14, 18)
    odv.edges[de2]["cal_counts"][1] = (14, 18)
    # Pass 1: certify nonzero dependence on (de1, de2)
    r_dv_dep = odv.certify_split_read_dependence(
        de1, de2, list(range(150)), lambda u, w: ((u % 2) ^ int(u % 4 == 0), (u % 2) ^ int(u % 4 == 0)),
        random.Random(332), max_pairs=70, min_equiv_pairs=30,
    )
    # Pass 2: on the SAME unchanged (de1, de2), certify equivalence |E[d]| < 0.14!
    r_dv_eq = odv.certify_split_read_dependence(
        de1, de2, list(range(150, 300)), lambda u, w: (u % 2, u % 2),
        random.Random(333), max_pairs=70, min_equiv_pairs=30,
    )
    dv_pair = frozenset({de1, de2})
    p_dv_g = odv.predict_posterior(dvy, 0, fusion_mode="guarded_equiv")
    p_dv_c = odv.predict_posterior(dvy, 0, fusion_mode="conservative_pool")
    p_dv_n = odv.predict_posterior(dvy, 0, fusion_mode="naive_product")
    sub13["dependence_veto_survives_equivalence_pass"] = (
        r_dv_dep["dependent"]
        and r_dv_eq["equiv_certified"]
        and (dv_pair in odv.dep_links)
        and (dv_pair in odv.equiv_checked)
        and abs(p_dv_g[0] - p_dv_c[0]) < 1e-12
        and abs(p_dv_g[0] - p_dv_n[0]) > 0.05
    )
    # (xiii) GPT P0-1: Unmapped base cells fail CLOSED to uniform (no soft extrapolation from residual tail mass!)
    oub = RelationalEvidenceObserver(4)
    ua_b, ub_b, uy_b = (oub.register_relation(2) for _ in range(3))
    # Give unit 0 uncertain parents: P(ua=1) ~ 0.90, P(ub=1) ~ 0.90 -> P((1,1)) ~ 0.81 (unmapped base cell!), ~0.19 on mapped cells!
    oub.observe(ua_b, 0, 1, record_support=False)
    oub.observe(ub_b, 0, 1, record_support=False)
    e_ub = oub.install_edge(
        {"child_rid": uy_b, "parent_rids": (ua_b, ub_b), "cell_to_label": {(0, 0): 0, (0, 1): 1, (1, 0): 1}, "discovery_units": frozenset()},
        status="ACTIVE", oracle_fixture=True,
    )
    oub.edges[e_ub]["cal_counts"][1] = (20, 20)
    dist_ub, rho_ub = oub._eval_edge_soft_dist(oub.edges[e_ub], 0)
    sub13["unmapped_base_cell_fails_closed"] = (
        abs(dist_ub[0] - 0.5) < 1e-12
        and abs(dist_ub[1] - 0.5) < 1e-12
        and abs(rho_ub - 0.5) < 1e-12
        and argmax_equivariant(oub.predict_posterior(uy_b, 0)) is None
    )
    # (xiv) GPT P0-4: [2D] positive recertification passing path consumes cert, clears oracle_fixture, and updates cal_counts!
    o2d = RelationalEvidenceObserver(100)
    r2d_a, r2d_m, r2d_y = (o2d.register_relation(2) for _ in range(3))
    for u in range(100):
        for _ in range(3):
            o2d.observe(r2d_a, u, u % 2, record_support=False)
    e2d_1 = o2d.install_edge({"child_rid": r2d_m, "parent_rids": (r2d_a,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()}, status="ACTIVE", oracle_fixture=True)
    e2d_2 = o2d.install_edge({"child_rid": r2d_y, "parent_rids": (r2d_m,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()}, status="ACTIVE", oracle_fixture=True)
    o2d.edges[e2d_1]["cal_counts"][1] = (18, 18)
    o2d.edges[e2d_2]["cal_counts"][1] = (18, 18)
    cr_2d = o2d.certify_predictive(
        {"child_rid": r2d_y, "parent_rids": (r2d_m,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()},
        list(range(24, 84)), lambda u, w: u % 2, random.Random(334), max_per_block=24, assimilate=False,
    )
    if cr_2d["certified"]:
        o2d.set_edge_status(e2d_2, "ACTIVE", cert_info=cr_2d)
        o2d.edges[e2d_2]["cal_counts"][1] = (cr_2d["cert_hits"], cr_2d["cert_n"])
    sub13["recert_2d_passing_path_deploys_certified_edge"] = (
        cr_2d["certified"]
        and o2d._issued_certs[cr_2d["j_slot"]]["consumed"] is True
        and o2d._issued_certs[cr_2d["j_slot"]]["consumed_by_eid"] == e2d_2
        and o2d.edges[e2d_2]["oracle_fixture"] is False
        and o2d.edges[e2d_2]["cal_counts"][1] == (cr_2d["cert_hits"], cr_2d["cert_n"])
        and o2d.edges[e2d_2]["cal_counts"][1] != (18, 18)
        and argmax_equivariant(o2d.predict_posterior(r2d_y, 90)) == 0
        and argmax_equivariant(o2d.predict_posterior(r2d_y, 91)) == 1
    )
    # (xv) GPT P0-6: Outer multi-proposal selection merges disjoint target footprints so losing-proposal rows are excluded!
    oof = RelationalEvidenceObserver(64)
    of_a, of_b, of_y = (oof.register_relation(2) for _ in range(3))
    for u in range(64):
        oof.observe(of_a, u, u % 2, record_support=False)
        oof.observe(of_b, u, (u // 2) % 2, record_support=False)
    for u in range(16):
        oof.observe(of_y, u, u % 2, record_support=False, snapshot_parents=[of_a])
    for u in range(16, 32):
        oof.observe(of_y, u, (u // 2) % 2, record_support=False, snapshot_parents=[of_b])
    pa_out = oof.discover_predictive_relation(of_y, [of_a], list(range(16)), max_arity=1, rng_tie=random.Random(335))
    pb_out = oof.discover_predictive_relation(of_y, [of_b], list(range(16, 32)), max_arity=1, rng_tie=random.Random(336))
    merged_out = oof.merge_selection_footprint(pa_out, list(range(32))) if pa_out is not None else None
    q_out_log: List[int] = []
    def _q_out(u: int, w: int) -> int:
        q_out_log.append(u)
        return u % 2
    c_out = (
        oof.certify_predictive(merged_out, list(range(16, 64)), _q_out, random.Random(337), max_per_block=24, assimilate=False)
        if merged_out is not None else {"certified": False}
    )
    sub13["outer_selection_footprint_merged"] = (
        pa_out is not None and pb_out is not None and merged_out is not None
        and set(range(16, 32)).isdisjoint(pa_out["discovery_units"])
        and set(range(32)).issubset(merged_out["discovery_units"])
        and set(range(16, 32)).isdisjoint(merged_out["fit_units"])
        and c_out["certified"]
        and set(range(16, 32)).isdisjoint(q_out_log)
    )
    # (xvi) Opus P2 #2: Unvalidated cert_info on an inactive edge MUST NOT revoke another edge's live slot on deactivation!
    oso_g = RelationalEvidenceObserver(60)
    sg_x, sg_y, sg_y2 = (oso_g.register_relation(2) for _ in range(3))
    for u in range(60):
        oso_g.observe(sg_x, u, u % 2, record_support=False)
    p_sg = {"child_rid": sg_y, "parent_rids": (sg_x,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()}
    c_sg = oso_g.certify_predictive(p_sg, list(range(60)), lambda u, w: u % 2, random.Random(338), max_per_block=20, assimilate=False)
    e_sg_live = oso_g.install_edge(p_sg, status="ACTIVE", cert_info=c_sg)
    e_sg_rogue = oso_g.install_edge({"child_rid": sg_y2, "parent_rids": (sg_x,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()}, status="SHADOW", cert_info=c_sg)
    oso_g.set_edge_status(e_sg_rogue, "RETRACTED")
    sub13["slot_ownership_guard_on_deactivation"] = (
        c_sg["certified"]
        and oso_g.edges[e_sg_live]["status"] == "ACTIVE"
        and c_sg["j_slot"] not in oso_g._revoked_slots
    )
    # (xvii) GPT P0-1: support_contrast authorizes role='scope_selector' ONLY (excluded from S_R voting, recursive scoring,
    #        failure retraction, and split-read tests; verified on same-side .96 vs .60 fixture + downstream S_R consumer!)
    oss = RelationalEvidenceObserver(240)
    ss_x, ss_z, ss_y, ss_out = (oss.register_relation(2) for _ in range(4))
    for u in range(240):
        oss.observe(ss_x, u, u % 2, record_support=False)
        oss.observe(ss_z, u, (u // 2) % 2, record_support=False)
    eb_ss = oss.install_edge({"child_rid": ss_y, "parent_rids": (ss_x,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()}, status="SHADOW")
    s_base_ss = oss.edges[eb_ss]["support_rid"]
    def _q_ss(u: int, w: int) -> int:
        xv, zv, blk = u % 2, (u // 2) % 2, u // 4
        s_hit = (blk % 25 != 0) if zv == 1 else (blk % 5 < 3)  # Same-side 96% vs 60%: modal S=1 in BOTH partitions!
        return xv if s_hit else (1 - xv)
    p_sc_ss = {"child_rid": s_base_ss, "parent_rids": (ss_z,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()}
    cs_ss = oss.certify_support_contrast(eb_ss, p_sc_ss, list(range(200)), _q_ss, random.Random(339), max_pairs=100, assimilate=False)
    bad_role_rejected = False
    try:
        oss.install_edge(p_sc_ss, status="ACTIVE", cert_info=cs_ss, role="predictive")
    except ValueError as exc:
        bad_role_rejected = ("role" in str(exc))
    esc_ss = oss.install_edge(p_sc_ss, status="ACTIVE", cert_info=cs_ss)
    # Even if calibration counts were manually populated on esc_ss, scope_selector MUST NOT vote on S_R or feed consumers!
    oss.edges[esc_ss]["cal_counts"][1] = (20, 20)
    oss.edges[esc_ss]["cal_counts"][0] = (20, 20)
    e_down_ss = oss.install_edge({"child_rid": ss_out, "parent_rids": (s_base_ss,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()}, status="ACTIVE", oracle_fixture=True)
    oss.edges[e_down_ss]["cal_counts"][1] = (20, 20)
    u_lo_ss = 200  # ss_z(200) == 0 (lower-rate partition where modal S is STILL 1, NOT 0!)
    p_s_lo = oss.predict_posterior(s_base_ss, u_lo_ss)
    p_out_lo = oss.predict_posterior(ss_out, u_lo_ss)
    oss.observe(ss_y, u_lo_ss, u_lo_ss % 2, record_support=True)  # Writes S=1 to s_base_ss; MUST skip esc_ss recursive scoring!
    ret_sc_rej = split_sc_rej = disc_sc_rej = con_sc_rej = False
    slots_before_sc = oss.slot_count
    try:
        oss.discover_support_scope(esc_ss, [ss_x, ss_z], list(range(200)), rng_tie=random.Random(3402))
    except ValueError:
        disc_sc_rej = True
    try:
        oss.certify_support_contrast(
            esc_ss,
            {"child_rid": oss.edges[esc_ss]["support_rid"], "parent_rids": (ss_x,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()},
            list(range(200, 240)), lambda u, w: 1, random.Random(3403), max_pairs=10, assimilate=False,
        )
    except ValueError:
        con_sc_rej = True
    slots_after_sc_rej = oss.slot_count
    try:
        oss.certify_failure_retraction(esc_ss, list(range(200, 240)), lambda u, w: 1, random.Random(340), max_queries=10)
    except ValueError:
        ret_sc_rej = True
    esc_ss2 = oss.install_edge({"child_rid": s_base_ss, "parent_rids": (ss_z,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()}, status="ACTIVE", oracle_fixture=True, role="scope_selector")
    try:
        oss.certify_split_read_dependence(esc_ss, esc_ss2, list(range(200, 240)), lambda u, w: (1, 1), random.Random(3401), max_pairs=10)
    except ValueError:
        split_sc_rej = True
    sub13["scope_selector_excluded_from_support_voting"] = (
        cs_ss["certified"]
        and bad_role_rejected
        and oss.edges[esc_ss]["role"] == "scope_selector"
        and abs(p_s_lo[0] - 0.5) < 1e-12
        and abs(p_out_lo[0] - 0.5) < 1e-12
        and oss.relations[s_base_ss].has_obs(u_lo_ss)
        and (not oss.relations[oss.edges[esc_ss]["support_rid"]].has_obs(u_lo_ss))
        and (not oss.edges[esc_ss]["block_tracks"])
        and disc_sc_rej
        and con_sc_rej
        and (slots_after_sc_rej == slots_before_sc)  # Zero alpha slot spent on rejected selector base edge!
        and ret_sc_rej
        and split_sc_rej
    )
    # (xviii) GPT P0-3 + Opus P2-4: Joint eligible-mass abstention rule (0.6*0.6=0.36 <= 0.5 fails closed; OOS-enabled 0.60 votes;
    #         unmapped scope cell never inherits OOS -> 0.36 fails closed) AND 0.49/0.51 hard-MAP vs soft-majority boundary pinned!
    ojm = RelationalEvidenceObserver(4, eta_grid=(0.40,), drift_grid=(0.0,), p_reenter=0.0)
    ja, jb, jy = (ojm.register_relation(2) for _ in range(3))
    ojm.observe(ja, 0, 1, record_support=False)  # P(ja=1) = 0.60 exact
    ojm.observe(jb, 0, 1, record_support=False)  # P(jb=1) = 0.60 exact
    ejm = ojm.install_edge({"child_rid": jy, "parent_rids": (ja,), "cell_to_label": {(1,): 1}, "discovery_units": frozenset()}, status="ACTIVE", oracle_fixture=True)
    esjm = ojm.install_edge({"child_rid": ojm.edges[ejm]["support_rid"], "parent_rids": (jb,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()}, status="ACTIVE", oracle_fixture=True, role="scope_selector")
    ojm.set_edge_scope(ejm, esjm, new_cal_counts={1: (20, 20)}, oracle_fixture=True)
    d_36, r_36 = ojm._eval_edge_soft_dist(ojm.edges[ejm], 0)
    # Authorize OOS sv==0 -> joint eligible mass becomes P(ja=1, jb in {0,1}) = 0.60 > 0.5 -> votes 1!
    ojm.edges[ejm]["cal_counts"][0] = (20, 20)
    m_oos60 = argmax_equivariant(ojm.predict_posterior(jy, 0))
    # Remove (0,) from scope -> sv is None on jb=0 -> unmapped scope cell NEVER inherits OOS -> eligible mass drops back to 0.36!
    ojm.edges[esjm]["cell_to_label"] = {(1,): 1}
    d_36_unmap, r_36_unmap = ojm._eval_edge_soft_dist(ojm.edges[ejm], 0)
    # Opus P2-4 boundary: P(ka=1)=P(kb=1)=0.70 -> unmapped (1,1) has mass 0.49, mapped mass = 0.51 > 0.5!
    ojm2 = RelationalEvidenceObserver(4, eta_grid=(0.30,), drift_grid=(0.0,), p_reenter=0.0)
    ka, kb, ky = (ojm2.register_relation(2) for _ in range(3))
    ojm2.observe(ka, 0, 1, record_support=False)
    ojm2.observe(kb, 0, 1, record_support=False)
    ekm = ojm2.install_edge({"child_rid": ky, "parent_rids": (ka, kb), "cell_to_label": {(0, 0): 0, (0, 1): 0, (1, 0): 0}, "discovery_units": frozenset()}, status="ACTIVE", oracle_fixture=True)
    ojm2.edges[ekm]["cal_counts"][1] = (20, 20)
    sub13["joint_eligible_mass_abstention_and_hard_soft_boundary"] = (
        abs(d_36[0] - 0.5) < 1e-12 and abs(r_36 - 0.5) < 1e-12
        and m_oos60 == 1
        and abs(d_36_unmap[0] - 0.5) < 1e-12 and abs(r_36_unmap - 0.5) < 1e-12
        and (ojm2._cell_map_pred(ojm2.edges[ekm], 0) is None)
        and (argmax_equivariant(ojm2.predict_posterior(ky, 0)) == 0)
    )
    # (xix) GPT P0-4: Canonical cert-bound discovery_units (incl. extra_discovery_units) propagate through install/scope/observe/retract/split!
    ocb = RelationalEvidenceObserver(100)
    bx, bx2, by = (ocb.register_relation(2) for _ in range(3))
    for u in range(100):
        ocb.observe(bx, u, u % 2, record_support=False)
        ocb.observe(bx2, u, u % 2, record_support=False)
    p_cb = {"child_rid": by, "parent_rids": (bx,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset({1})}
    c_cb = ocb.certify_predictive(p_cb, list(range(100)), lambda u, w: u % 2, random.Random(341), max_per_block=20, assimilate=False, extra_discovery_units={77})
    e_cb = ocb.install_edge(dict(p_cb, discovery_units=frozenset()), status="ACTIVE", cert_info=c_cb)  # Deliberately stripped proposal!
    ocb.observe(by, 77, 1, record_support=True)  # Excluded unit 77 MUST NOT record support/cal/monitor!
    q_rf_log: List[int] = []
    def _q_rf_cb(u: int, w: int) -> int:
        q_rf_log.append(u)
        return 1 - (u % 2)
    ocb.certify_failure_retraction(e_cb, [1, 77] + list(range(2, 40)), _q_rf_cb, random.Random(342), max_queries=24)
    e_cb2 = ocb.install_edge({"child_rid": by, "parent_rids": (bx2,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()}, status="ACTIVE", oracle_fixture=True)
    q_sp_log: List[int] = []
    def _q_sp_cb(u: int, w: int) -> Tuple[int, int]:
        q_sp_log.append(u)
        return (u % 2, u % 2)
    ocb.certify_split_read_dependence(e_cb, e_cb2, [1, 77] + list(range(2, 40)), _q_sp_cb, random.Random(343), max_pairs=20)
    sub13["cert_bound_discovery_footprint_propagates_downstream"] = (
        c_cb["certified"]
        and {1, 77}.issubset(ocb._issued_certs[c_cb["j_slot"]]["discovery_units"])
        and {1, 77}.issubset(ocb.edges[e_cb]["discovery_units"])
        and (not ocb.relations[ocb.edges[e_cb]["support_rid"]].has_obs(77))
        and (not ocb.edges[e_cb]["cal_counts"])
        and (not ocb.edges[e_cb]["block_tracks"])
        and bool(q_rf_log) and (1 not in q_rf_log) and (77 not in q_rf_log)
        and bool(q_sp_log) and (1 not in q_sp_log) and (77 not in q_sp_log)
    )
    # (xx) GPT P0-2: Non-binary M>2 child rejected in split-read, require_full_resolution enforced, AND resolution-selection negative control!
    osr = RelationalEvidenceObserver(400)
    sr_x1, sr_x2 = osr.register_relation(2), osr.register_relation(2)
    sr_y3 = osr.register_relation(3)
    e_sr3_1 = osr.install_edge({"child_rid": sr_y3, "parent_rids": (sr_x1,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()}, status="ACTIVE", oracle_fixture=True)
    e_sr3_2 = osr.install_edge({"child_rid": sr_y3, "parent_rids": (sr_x2,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()}, status="ACTIVE", oracle_fixture=True)
    slots_before_m3 = osr.slot_count
    m3_split_rejected = False
    try:
        osr.certify_split_read_dependence(e_sr3_1, e_sr3_2, list(range(20)), lambda u, w: (0, 0), random.Random(344), max_pairs=10)
    except ValueError as exc:
        m3_split_rejected = ("M==2" in str(exc))
    sr_y2 = osr.register_relation(2)
    e_sr2_1 = osr.install_edge({"child_rid": sr_y2, "parent_rids": (sr_x1,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()}, status="ACTIVE", oracle_fixture=True)
    e_sr2_2 = osr.install_edge({"child_rid": sr_y2, "parent_rids": (sr_x2,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()}, status="ACTIVE", oracle_fixture=True)
    # require_full_resolution=True MUST raise ValueError when parents are unresolved!
    full_res_rejected = False
    try:
        osr.certify_split_read_dependence(e_sr2_1, e_sr2_2, list(range(10)), lambda u, w: (0, 0), random.Random(3441), max_pairs=5, require_full_resolution=True)
    except ValueError as exc:
        full_res_rejected = ("require_full_resolution" in str(exc))
    # Negative control: underlying A1, A2 are INDEPENDENT Bern(0.60), yet reveal only resolves units where A1 == A2!
    rng_sel = random.Random(345)
    y_sel = [rng_sel.randrange(2) for _ in range(400)]
    a1_sel = [int(rng_sel.random() < 0.60) for _ in range(400)]
    a2_sel = [int(rng_sel.random() < 0.60) for _ in range(400)]
    x1_sel = [y_sel[u] if a1_sel[u] else (1 - y_sel[u]) for u in range(400)]
    x2_sel = [y_sel[u] if a2_sel[u] else (1 - y_sel[u]) for u in range(400)]
    def _rev_sel(u: int, w: int) -> None:
        if a1_sel[u] == a2_sel[u]:
            osr.observe(sr_x1, u, x1_sel[u], w=w, record_support=False)
            osr.observe(sr_x2, u, x2_sel[u], w=w, record_support=False)
    r_sel = osr.certify_split_read_dependence(
        e_sr2_1, e_sr2_2, list(range(400)), lambda u, w: (y_sel[u], y_sel[u]),
        random.Random(346), max_pairs=200, reveal_parents_fn=_rev_sel, require_full_resolution=False,
    )
    sub13["split_read_binary_guard_and_resolution_selection_control"] = (
        m3_split_rejected
        and (osr.slot_count == slots_before_m3 + 2)  # m3 spent 0; full_res spent 1; r_sel spent 1
        and full_res_rejected
        and r_sel["skipped_unresolved_pairs"] > 0
        and r_sel["estimand"] == "resolved_pair_increment_covariance"
        and r_sel["dependent"] is True
    )
    # (xxi) GPT P0-6/P2-1 + Opus P2-1/P2-4: Invalid constructor grids (incl. positive subnormals 1e-310 & 5e-324),
    #       ev_id/bool/label/cell_to_label/query-cap/callback checks, AND transactional observe preservation!
    inv_ok = True
    def _must_raise_ve(fn: Callable[[], Any]) -> None:
        nonlocal inv_ok
        try:
            fn()
            inv_ok = False
        except ValueError:
            pass
    _must_raise_ve(lambda: DynamicBeliefTrack(1))
    _must_raise_ve(lambda: DynamicBeliefTrack(True))  # type: ignore[arg-type]
    _must_raise_ve(lambda: DynamicBeliefTrack(2, eta_grid=(0.0,)))
    _must_raise_ve(lambda: DynamicBeliefTrack(2, eta_grid=(1.0,)))
    _must_raise_ve(lambda: DynamicBeliefTrack(2, eta_grid=(1e-310,)))
    _must_raise_ve(lambda: DynamicBeliefTrack(4, eta_grid=(5e-324,)))
    _must_raise_ve(lambda: DynamicBeliefTrack(2, eta_grid=(1.0 - 1e-13,)))
    _must_raise_ve(lambda: DynamicBeliefTrack(2, drift_grid=(-0.1,)))
    _must_raise_ve(lambda: DynamicBeliefTrack(2, drift_grid=(1.0,)))
    _must_raise_ve(lambda: DynamicBeliefTrack(2, drift_grid=(5e-324, 5e-324), p_reenter=0.5))
    _must_raise_ve(lambda: DynamicBeliefTrack(2, drift_grid=(0.7,), p_reenter=0.0))
    _must_raise_ve(lambda: DynamicBeliefTrack(2, drift_grid=(0.0, 0.01), p_reenter=5e-324))
    _must_raise_ve(lambda: DynamicBeliefTrack(2, drift_grid=(0.0, 0.01), p_reenter=1.0 - 1e-13))
    _must_raise_ve(lambda: DynamicBeliefTrack(2, p_reenter=1.5))
    _must_raise_ve(lambda: DynamicBeliefTrack(10**400))
    _must_raise_ve(lambda: DynamicBeliefTrack(2, eta_grid=(10**400,)))
    _must_raise_ve(lambda: DynamicBeliefTrack(2, drift_grid=(10**400,)))
    _must_raise_ve(lambda: DynamicBeliefTrack(2, p_reenter=10**400))
    _must_raise_ve(lambda: RelationalEvidenceObserver(10, alpha_lifetime=5e-324))
    _must_raise_ve(lambda: RelationalEvidenceObserver(10, alpha_lifetime=1e-13))
    _must_raise_ve(lambda: RelationalEvidenceObserver(10, alpha_lifetime=10**400))
    bt_inv = DynamicBeliefTrack(2)
    bt_inv.observe(0, 1, 5, ev_id=10)
    post_inv_before = bt_inv.posterior_at(0, 5)
    _must_raise_ve(lambda: bt_inv.observe(0, 0.5, 5))  # type: ignore[arg-type]
    _must_raise_ve(lambda: bt_inv.observe(0, True, 5))
    _must_raise_ve(lambda: bt_inv.observe(0, 2, 5))
    _must_raise_ve(lambda: bt_inv.observe(0, 0, 5, ev_id=True))  # type: ignore[arg-type]
    _must_raise_ve(lambda: bt_inv.observe(0, 0, 5, ev_id=1.5))  # type: ignore[arg-type]
    _must_raise_ve(lambda: bt_inv.observe(0, 0, 4))  # Backwards tick MUST NOT mutate existing track!
    if bt_inv.posterior_at(0, 5) != post_inv_before or bt_inv.n_obs(0) != 1:
        inv_ok = False
    # Boundary alpha_lifetime=1e-12 works on slot 1 with finite threshold, and unrepresentable slot fails closed WITHOUT advancing ledger!
    o_lim = RelationalEvidenceObserver(20, alpha_lifetime=1e-12)
    lx_l, ly_l = o_lim.register_relation(2), o_lim.register_relation(2)
    for u in range(20):
        o_lim.observe(lx_l, u, u % 2, record_support=False)
    p_lim = {"child_rid": ly_l, "parent_rids": (lx_l,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()}
    c_lim1 = o_lim.certify_predictive(p_lim, list(range(20)), lambda u, w: u % 2, random.Random(3469), max_per_block=2, assimilate=False)
    if not (c_lim1["alpha_j"] > 0.0 and math.isfinite(2.0 / c_lim1["alpha_j"])):
        inv_ok = False
    for big_j in (10**150, 10**155):
        o_lim._ledger[1] = big_j
        _must_raise_ve(lambda: o_lim.certify_predictive(p_lim, list(range(20)), lambda u, w: u % 2, random.Random(3468), max_per_block=2, assimilate=False))
        if o_lim.slot_count != big_j:
            inv_ok = False
    oinv = RelationalEvidenceObserver(40)
    ix1, ix2, iy = (oinv.register_relation(2) for _ in range(3))
    for u in range(40):
        oinv.observe(ix1, u, u % 2, record_support=False)
        oinv.observe(ix2, u, (u // 2) % 2, record_support=False)
    _must_raise_ve(lambda: oinv.observe(iy, 0, 0.5))  # type: ignore[arg-type]
    _must_raise_ve(lambda: oinv.observe(iy, 0, True))
    _must_raise_ve(lambda: oinv.observe(iy, 0, 0, ev_id=True))  # type: ignore[arg-type]
    _must_raise_ve(lambda: oinv.observe(iy, 0, 0, record_support=1))  # type: ignore[arg-type]
    _must_raise_ve(lambda: oinv.install_edge({"child_rid": iy, "parent_rids": (ix1,), "cell_to_label": {(0,): 2}, "discovery_units": frozenset()}, status="SHADOW"))
    _must_raise_ve(lambda: oinv.install_edge({"child_rid": iy, "parent_rids": (ix1,), "cell_to_label": {(0, 1): 0}, "discovery_units": frozenset()}, status="SHADOW"))
    p_inv = {"child_rid": iy, "parent_rids": (ix1,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()}
    ei1 = oinv.install_edge(p_inv, status="ACTIVE", oracle_fixture=True)
    ei2 = oinv.install_edge({"child_rid": iy, "parent_rids": (ix2,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()}, status="ACTIVE", oracle_fixture=True)
    p_inv_sc = {"child_rid": oinv.edges[ei1]["support_rid"], "parent_rids": (ix2,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()}
    _must_raise_ve(lambda: oinv.certify_predictive(p_inv, list(range(20)), lambda u, w: 0.5, random.Random(347), max_per_block=4, assimilate=False))  # type: ignore[arg-type,return-value]
    _must_raise_ve(lambda: oinv.certify_predictive(p_inv, list(range(20)), lambda u, w: 0, random.Random(3471), max_per_block=-1, assimilate=False))
    _must_raise_ve(lambda: oinv.certify_predictive(p_inv, list(range(20)), lambda u, w: 0, random.Random(3472), max_per_block=4, assimilate=1))  # type: ignore[arg-type]
    _must_raise_ve(lambda: oinv.certify_support_contrast(ei1, p_inv_sc, list(range(20)), lambda u, w: 0.5, random.Random(348), max_pairs=4, assimilate=False))  # type: ignore[arg-type,return-value]
    _must_raise_ve(lambda: oinv.certify_support_contrast(ei1, p_inv_sc, list(range(20)), lambda u, w: 0, random.Random(3481), max_pairs=-1, assimilate=False))
    _must_raise_ve(lambda: oinv.certify_failure_retraction(ei1, list(range(20)), lambda u, w: 0.5, random.Random(349), max_queries=4))  # type: ignore[arg-type,return-value]
    _must_raise_ve(lambda: oinv.certify_failure_retraction(ei1, list(range(20)), lambda u, w: 0, random.Random(3491), max_queries=-1))
    _must_raise_ve(lambda: oinv.certify_split_read_dependence(ei1, ei2, list(range(20)), lambda u, w: (0.5, 0), random.Random(350), max_pairs=4))  # type: ignore[arg-type,return-value]
    _must_raise_ve(lambda: oinv.certify_split_read_dependence(ei1, ei2, list(range(20)), lambda u, w: (0, 0), random.Random(3501), max_pairs=-1))
    _must_raise_ve(lambda: oinv.certify_split_read_dependence(ei1, ei2, list(range(20)), lambda u, w: (0, 0), random.Random(351), max_pairs=4, eps_equiv=1.0))
    _must_raise_ve(lambda: oinv.certify_split_read_dependence(ei1, ei2, list(range(20)), lambda u, w: (0, 0), random.Random(352), max_pairs=4, eps_equiv=0.0))
    _must_raise_ve(lambda: oinv.certify_split_read_dependence(ei1, ei2, list(range(20)), lambda u, w: (0, 0), random.Random(353), max_pairs=4, min_equiv_pairs=0))
    _must_raise_ve(lambda: oinv.certify_split_read_dependence(ei1, ei2, list(range(20)), lambda u, w: (0, 0), random.Random(354), max_pairs=4, min_equiv_pairs=True))
    _must_raise_ve(lambda: oinv.certify_split_read_dependence(ei1, ei2, list(range(20)), lambda u, w: (0, 0), random.Random(355), max_pairs=4, eps_equiv=10**400))
    sub13["invalid_evidence_inputs_rejected"] = inv_ok
    # (xxii) GPT R15 P0-1: Deterministic alternating +1,-1,+1,-1,... increments are OUTSIDE the fixed-direction union null
    #        H0_+ U H0_-: at eps=0.14, lam=0.05, 2-step growth = (1+0.05*(0.14-1))*(1+0.05*(0.14+1)) = 1.011549 > 1 -> equiv fires!
    oalt = RelationalEvidenceObserver(2400)
    ax1, ax2, ay = (oalt.register_relation(2) for _ in range(3))
    for u in range(2400):
        oalt.observe(ax1, u, 0, record_support=False)
        oalt.observe(ax2, u, 0, record_support=False)
    ea1 = oalt.install_edge({"child_rid": ay, "parent_rids": (ax1,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()}, status="ACTIVE", oracle_fixture=True)
    ea2 = oalt.install_edge({"child_rid": ay, "parent_rids": (ax2,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()}, status="ACTIVE", oracle_fixture=True)
    alt_calls = [0]
    def _q_alt(u: int, w: int) -> Tuple[int, int]:
        c = alt_calls[0]
        alt_calls[0] += 1
        pair_idx, is_second = c // 2, c % 2
        if pair_idx % 2 == 0:
            return (0, 0) if is_second == 0 else (1, 1)  # d = (1 - 0)*(1 - 0) = +1
        return (0, 1) if is_second == 0 else (1, 0)      # d = (1 - 0)*(0 - 1) = -1
    r_alt = oalt.certify_split_read_dependence(
        ea1, ea2, list(range(2400)), _q_alt, random.Random(359),
        max_pairs=1200, eps_equiv=0.14, min_equiv_pairs=30, require_full_resolution=True,
    )
    two_step_factor = (1.0 + 0.05 * (0.14 - 1.0)) * (1.0 + 0.05 * (0.14 + 1.0))
    sub13["split_read_alternating_sign_outside_fixed_direction_null"] = (
        abs(two_step_factor - 1.011549) < 1e-12
        and r_alt["equiv_null"] == "fixed_direction_union"
        and r_alt["dependent"] is False
        and r_alt["equiv_certified"] is True
        and r_alt["skipped_unresolved_pairs"] == 0
    )
    # (xxiii) GPT R15 P0-2: Scoped predictive cert MUST cover deployed selector's canonical footprint (both install_edge & set_edge_scope)!
    osp2 = RelationalEvidenceObserver(160)
    s2x, s2z, s2y = (osp2.register_relation(2) for _ in range(3))
    for u in range(160):
        osp2.observe(s2x, u, u % 2, record_support=False)
        osp2.observe(s2z, u, (u // 2) % 2, record_support=False)
    p2_base = {"child_rid": s2y, "parent_rids": (s2x,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()}
    eb_s2 = osp2.install_edge(p2_base, status="SHADOW")
    p2_sc = {"child_rid": osp2.edges[eb_s2]["support_rid"], "parent_rids": (s2z,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()}
    def _q_s2_sc(u: int, w: int) -> int:
        return (u % 2) if ((u // 2) % 2 == 1) else (1 - (u % 2))
    u_leak = 78  # (78 // 2) % 2 == 1 -> resolves IN-SCOPE!
    cs_s2 = osp2.certify_support_contrast(eb_s2, p2_sc, list(range(76)), _q_s2_sc, random.Random(360), max_pairs=36, assimilate=False, extra_discovery_units={u_leak})
    esc_s2 = osp2.install_edge(p2_sc, status="ACTIVE", cert_info=cs_s2)
    q_bad_log: List[int] = []
    def _q_s2_bad(u: int, w: int) -> int:
        q_bad_log.append(u)
        return u % 2
    c_s2_bad = osp2.certify_predictive(p2_base, [u_leak] + list(range(80, 128)) + [131], _q_s2_bad, random.Random(361), max_per_block=24, scope_proposal=p2_sc, assimilate=False)
    inst_leak_rej = setsc_leak_rej = both_arg_rej = False
    try:
        osp2.install_edge(p2_base, status="ACTIVE", scope_eid=esc_s2, cert_info=c_s2_bad)
    except ValueError:
        inst_leak_rej = True
    e_s2_live = osp2.install_edge(p2_base, status="ACTIVE", oracle_fixture=True)
    try:
        osp2.set_edge_scope(e_s2_live, esc_s2, pred_cert=c_s2_bad)
    except ValueError:
        setsc_leak_rej = True
    c_bad_unconsumed = (osp2._issued_certs[c_s2_bad["j_slot"]]["consumed"] is False)
    try:
        osp2.certify_predictive(p2_base, list(range(80, 160)), lambda u, w: u % 2, random.Random(3611), max_per_block=4, scope_proposal=p2_sc, scope_eid=esc_s2, assimilate=False)
    except ValueError:
        both_arg_rej = True
    q_ok1_log: List[int] = []
    def _q_s2_ok1(u: int, w: int) -> int:
        q_ok1_log.append(u)
        return u % 2
    c_s2_ok1 = osp2.certify_predictive(p2_base, [u_leak] + list(range(80, 160)), _q_s2_ok1, random.Random(362), max_per_block=24, scope_eid=esc_s2, assimilate=False)
    e_s2_inst = osp2.install_edge(p2_base, status="ACTIVE", scope_eid=esc_s2, cert_info=c_s2_ok1)
    q_ok2_log: List[int] = []
    def _q_s2_ok2(u: int, w: int) -> int:
        q_ok2_log.append(u)
        return u % 2
    c_s2_ok2 = osp2.certify_predictive(p2_base, [u_leak] + list(range(80, 160)), _q_s2_ok2, random.Random(363), max_per_block=24, scope_eid=esc_s2, assimilate=False)
    osp2.set_edge_scope(e_s2_live, esc_s2, pred_cert=c_s2_ok2)
    sub13["scoped_predictive_cert_must_cover_selector_footprint"] = (
        cs_s2["certified"]
        and (u_leak in osp2.edges[esc_s2]["discovery_units"])
        and c_s2_bad["certified"]
        and (u_leak in q_bad_log)
        and inst_leak_rej
        and setsc_leak_rej
        and c_bad_unconsumed
        and both_arg_rej
        and c_s2_ok1["certified"] and (u_leak not in q_ok1_log)
        and osp2._issued_certs[c_s2_ok1["j_slot"]]["consumed"] is True
        and osp2.edges[e_s2_inst]["scope_eid"] == esc_s2
        and c_s2_ok2["certified"] and (u_leak not in q_ok2_log)
        and osp2._issued_certs[c_s2_ok2["j_slot"]]["consumed"] is True
        and osp2.edges[e_s2_live]["scope_eid"] == esc_s2
    )
    # (xxiv) GPT R15 P0-3: ACTIVE -> ACTIVE refresh clears stale cal_counts, block_tracks, and support track for newly excluded unit!
    oref = RelationalEvidenceObserver(100)
    rf_x, rf_y = oref.register_relation(2), oref.register_relation(2)
    for u in range(100):
        oref.observe(rf_x, u, u % 2, record_support=False)
    p_rf = {"child_rid": rf_y, "parent_rids": (rf_x,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()}
    c_rf1 = oref.certify_predictive(p_rf, list(range(60)), lambda u, w: u % 2, random.Random(364), max_per_block=20, assimilate=False)
    e_rf = oref.install_edge(p_rf, status="ACTIVE", cert_info=c_rf1)
    oref.observe(rf_y, 77, 77 % 2, record_support=True, update_calibration=True, update_monitor=True)
    pre_rf_populated = (
        bool(oref.edges[e_rf]["cal_counts"])
        and bool(oref.edges[e_rf]["block_tracks"])
        and oref.relations[oref.edges[e_rf]["support_rid"]].has_obs(77)
    )
    c_rf2 = oref.certify_predictive(p_rf, list(range(60, 100)), lambda u, w: u % 2, random.Random(365), max_per_block=18, assimilate=False, extra_discovery_units={77})
    oref.set_edge_status(e_rf, "ACTIVE", cert_info=c_rf2)
    sub13["active_refresh_clears_stale_excluded_unit_evidence"] = (
        c_rf1["certified"] and c_rf2["certified"]
        and pre_rf_populated
        and (77 in oref.edges[e_rf]["discovery_units"])
        and (not oref.edges[e_rf]["cal_counts"])
        and (not oref.edges[e_rf]["block_tracks"])
        and (not oref.relations[oref.edges[e_rf]["support_rid"]].has_obs(77))
    )
    # (xxv) GPT R15 P0-5 + Opus R16 P2-2: Public API forbids cross-context write to owned support relation,
    #       DynamicBeliefTrack.clear_context isolates contexts, AND _invalidate_downstream_pairs preserves other context!
    oxc = RelationalEvidenceObserver(16)
    xc_x, xc_y = oxc.register_relation(2), oxc.register_relation(2)
    for u in range(16):
        oxc.observe(xc_x, u, u % 2, w=0, record_support=False)
        oxc.observe(xc_x, u, u % 2, w=1, record_support=False)
    e_xc0 = oxc.install_edge({"child_rid": xc_y, "parent_rids": (xc_x,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset(), "context_w": 0}, status="ACTIVE", oracle_fixture=True)
    e_xc1 = oxc.install_edge({"child_rid": xc_y, "parent_rids": (xc_x,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset(), "context_w": 1}, status="ACTIVE", oracle_fixture=True)
    s_xc0, s_xc1 = oxc.edges[e_xc0]["support_rid"], oxc.edges[e_xc1]["support_rid"]
    oxc.observe(xc_y, 0, 0, w=0, record_support=True)
    oxc.observe(xc_y, 0, 0, w=1, record_support=True)
    xc_obs_rej = False
    try:
        oxc.observe(s_xc0, 0, 1, w=1)
    except ValueError:
        xc_obs_rej = True
    oxc.set_edge_status(e_xc0, "RETRACTED")  # Invalidates context 0 ONLY; context 1 edge/support stays intact!
    bt_ctx = DynamicBeliefTrack(2)
    bt_ctx.observe(0, 1, 0, w=0)
    bt_ctx.observe(0, 0, 0, w=1)
    p_ctx1_before = bt_ctx.posterior_at(0, 0, w=1)
    bt_ctx.clear_context(0)
    sub13["cross_context_owned_support_isolation"] = (
        xc_obs_rej
        and (not oxc.relations[s_xc0].has_obs(0, w=0))
        and oxc.edges[e_xc1]["status"] == "ACTIVE"
        and oxc.relations[s_xc1].has_obs(0, w=1)
        and (not bt_ctx.has_obs(0, w=0))
        and bt_ctx.has_obs(0, w=1)
        and bt_ctx.posterior_at(0, 0, w=1) == p_ctx1_before
    )
    # (xxvi) GPT R15 P0-6 + R16 P0-2: Pure log-space HMM exact long-static (L=400, no 1e-300 floor), zero-drift positive-gap
    #        preservation, coupled default-grid long-static finite forecast, boundary eta=1e-12, min drift=1e-12, AND
    #        mixed static + max-depolarizing (0.0, 0.5) over L=400 successive ticks (all strictly finite, zero underflow)!
    bt_st = DynamicBeliefTrack(2, eta_grid=(0.01,), drift_grid=(0.0,), p_reenter=0.0)
    bt_z2 = DynamicBeliefTrack(2, eta_grid=(0.01,), drift_grid=(0.0, 0.0), p_reenter=0.2)
    bt_def = DynamicBeliefTrack(2)
    bt_mix_max = DynamicBeliefTrack(2, eta_grid=(0.01,), drift_grid=(0.0, 0.5), p_reenter=0.0)
    for t_step in range(400):
        bt_st.observe(0, 0, 0)
        bt_z2.observe(0, 0, 0)
        bt_def.observe(0, 0, 0)
        bt_mix_max.observe(0, 0, t_step)
    exp_l0, exp_l1 = 400.0 * math.log(0.99), 400.0 * math.log(0.01)
    ll_st_0 = bt_st.dynamic_log_likelihood_at(0, 0)[0]
    ll_st_1k = bt_st.dynamic_log_likelihood_at(0, 1000)[0]
    ll_z2_1k = bt_z2.dynamic_log_likelihood_at(0, 1000)[0]
    ll_def_1 = bt_def.dynamic_log_likelihood_at(0, 1)
    p_def_1 = bt_def.posterior_at(0, 1)
    ll_mix_max = bt_mix_max.dynamic_log_likelihood_at(0, 400)[0]
    p_mix_max = bt_mix_max.posterior_at(0, 400)
    bt_tiny = DynamicBeliefTrack(2, eta_grid=(1e-12,), drift_grid=(0.0,), p_reenter=0.0)
    bt_tiny.observe(0, 0, 0)
    bt_tiny.observe(0, 1, 0)
    p_tiny = bt_tiny.posterior_at(0, 0)
    bt_min_d = DynamicBeliefTrack(2, eta_grid=(0.05,), drift_grid=(1e-12, 1e-12), p_reenter=0.5)
    bt_min_d.observe(0, 0, 0)
    ll_min_d = bt_min_d.dynamic_log_likelihood_at(0, 1)[0]
    p_min_d = bt_min_d.posterior_at(0, 1)
    sub13["hmm_log_space_long_static_and_zero_drift_gap"] = (
        abs(ll_st_0[0] - exp_l0) < 1e-9 and abs(ll_st_0[1] - exp_l1) < 1e-9
        and abs(ll_st_1k[0] - exp_l0) < 1e-9 and abs(ll_st_1k[1] - exp_l1) < 1e-9
        and abs(ll_z2_1k[0] - exp_l0) < 1e-9 and abs(ll_z2_1k[1] - exp_l1) < 1e-9
        and all(math.isfinite(v) for row in ll_def_1 for v in row)
        and all(math.isfinite(v) for v in p_def_1) and abs(math.fsum(p_def_1) - 1.0) < 1e-12
        and all(math.isfinite(v) for v in ll_mix_max)
        and all(math.isfinite(v) for v in p_mix_max) and abs(math.fsum(p_mix_max) - 1.0) < 1e-12
        and all(math.isfinite(v) for v in p_tiny) and abs(p_tiny[0] - 0.5) < 1e-12 and abs(p_tiny[1] - 0.5) < 1e-12
        and all(math.isfinite(v) for v in ll_min_d)
        and all(math.isfinite(v) for v in p_min_d) and abs(p_min_d[0] - 0.95) < 1e-9
    )
    # (xxvii) GPT R15 P0-7: [4B] trigger classification (init failure & inactive reacquisition separate from S2/S3 active triggers)
    #         AND fail-closed batch denial allowing subsequent smaller batches without unit recycling!
    pool_t = list(range(30))
    used_t: Set[int] = set()
    b_den1, ptr_t, d1_t = _reserve_fresh_batch(pool_t, 0, 64, used_t)
    b_ok1, ptr_t, d2_t = _reserve_fresh_batch(pool_t, ptr_t, 20, used_t)
    b_den2, ptr_t, d3_t = _reserve_fresh_batch(pool_t, ptr_t, 20, used_t)
    b_ok2, ptr_t, d4_t = _reserve_fresh_batch(pool_t, ptr_t, 10, used_t)
    sub13["stream_4b_counter_and_batch_denial_semantics"] = (
        _classify_4b_trigger("Local_1CellDrift_A9", 24, 60, 140, had_active_edge=False) == "INACTIVE_REACQ"
        and _classify_4b_trigger("Local_1CellDrift_A9", 96, 60, 140, had_active_edge=False) == "INACTIVE_REACQ"
        and _classify_4b_trigger("Null_Stationary", 120, 60, 140, had_active_edge=False) == "INACTIVE_REACQ"
        and _classify_4b_trigger("Null_Stationary", 120, 60, 140, had_active_edge=True) == "ACTIVE_PRE_OR_NULL"
        and _classify_4b_trigger("Local_1CellDrift_A9", 50, 60, 140, had_active_edge=True) == "ACTIVE_PRE_OR_NULL"
        and _classify_4b_trigger("Local_1CellDrift_A9", 80, 60, 140, had_active_edge=True) == "ACTIVE_DET1"
        and _classify_4b_trigger("Global_Rebirth_3Stg", 80, 60, 140, had_active_edge=True) == "ACTIVE_DET1"
        and _classify_4b_trigger("Global_Rebirth_3Stg", 160, 60, 140, had_active_edge=True) == "ACTIVE_DET2"
        and (b_den1 == [] and d1_t is True)
        and (len(b_ok1) == 20 and d2_t is False)
        and (b_den2 == [] and d3_t is True)
        and (len(b_ok2) == 10 and d4_t is False)
        and ptr_t == 30 and len(used_t) == 30
    )
    # (xxviii) GPT R16 P0-1 + Opus R16 P2-1: Base rule's declared discovery_units MUST be covered by cert on install_edge,
    #          set_edge_status, AND set_edge_scope (rejects stripped cert BEFORE consuming slot; inspects actual query logs)!
    obf = RelationalEvidenceObserver(160)
    bf_x, bf_z, bf_y = (obf.register_relation(2) for _ in range(3))
    for u in range(160):
        obf.observe(bf_x, u, u % 2, record_support=False)
        obf.observe(bf_z, u, (u // 2) % 2, record_support=False)
    u_base = 10  # 10 % 2 == 0, (10 // 2) % 2 == 1 -> resolves even AND in-scope!
    p_bf_strip = {"child_rid": bf_y, "parent_rids": (bf_x,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()}
    p_bf_decl = {"child_rid": bf_y, "parent_rids": (bf_x,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset({u_base})}
    e_bf_sh = obf.install_edge(p_bf_decl, status="SHADOW")
    # Exact minimum-crossing 8-even + 8-odd pool at slot 1 (thresh=40 -> 7 hits gives 23.8 < 40, 8 hits gives 40.9 >= 40 -> u_base MUST be queried!)
    q_bf_log: List[int] = []
    def _q_bf_strip(u: int, w: int) -> int:
        q_bf_log.append(u)
        return u % 2
    pool_bf1 = [u_base] + [2 * k for k in range(10, 17)] + [2 * k + 1 for k in range(10, 18)]
    c_bf_strip = obf.certify_predictive(p_bf_strip, pool_bf1, _q_bf_strip, random.Random(366), max_per_block=20, assimilate=False)
    bf_inst_rej = bf_stat_rej = bf_scope_rej = False
    try:
        obf.install_edge(p_bf_decl, status="ACTIVE", cert_info=c_bf_strip)
    except ValueError:
        bf_inst_rej = True
    try:
        obf.set_edge_status(e_bf_sh, "ACTIVE", cert_info=c_bf_strip)
    except ValueError:
        bf_stat_rej = True
    e_bf_live = obf.install_edge(p_bf_decl, status="ACTIVE", oracle_fixture=True)
    sc_bf_p = {"child_rid": obf.edges[e_bf_live]["support_rid"], "parent_rids": (bf_z,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()}
    sc_bf_e = obf.install_edge(sc_bf_p, status="ACTIVE", oracle_fixture=True, role="scope_selector")
    # Exact minimum-crossing 10-even + 10-odd pool at slot 2 (thresh=120 -> 9 hits gives 71.1 < 120, 10 hits gives 124.8 >= 120 -> u_base MUST be queried!)
    q_bf_sc_log: List[int] = []
    def _q_bf_sc(u: int, w: int) -> int:
        q_bf_sc_log.append(u)
        return u % 2
    in_sc_even = [u for u in range(40, 96) if u % 2 == 0 and (u // 2) % 2 == 1][:9]
    in_sc_odd = [u for u in range(40, 96) if u % 2 == 1 and (u // 2) % 2 == 1][:10]
    c_bf_sc_strip = obf.certify_predictive(p_bf_strip, [u_base] + in_sc_even + in_sc_odd, _q_bf_sc, random.Random(367), max_per_block=24, scope_eid=sc_bf_e, assimilate=False)
    try:
        obf.set_edge_scope(e_bf_live, sc_bf_e, pred_cert=c_bf_sc_strip)
    except ValueError:
        bf_scope_rej = True
    bf_unconsumed = (
        obf._issued_certs[c_bf_strip["j_slot"]]["consumed"] is False
        and obf._issued_certs[c_bf_sc_strip["j_slot"]]["consumed"] is False
    )
    q_bf_ok_log: List[int] = []
    def _q_bf_ok(u: int, w: int) -> int:
        q_bf_ok_log.append(u)
        return u % 2
    c_bf_ok = obf.certify_predictive(p_bf_decl, [u_base] + list(range(40, 140)), _q_bf_ok, random.Random(368), max_per_block=24, assimilate=False)
    obf.set_edge_status(e_bf_sh, "ACTIVE", cert_info=c_bf_ok)
    sub13["base_discovery_footprint_must_be_covered_by_cert"] = (
        c_bf_strip["certified"] and (u_base in q_bf_log)
        and c_bf_sc_strip["certified"] and (u_base in q_bf_sc_log)
        and bf_inst_rej and bf_stat_rej and bf_scope_rej and bf_unconsumed
        and c_bf_ok["certified"] and (u_base not in q_bf_ok_log)
        and obf._issued_certs[c_bf_ok["j_slot"]]["consumed"] is True
        and obf.edges[e_bf_sh]["status"] == "ACTIVE"
    )
    # (xxix) GPT R16 P0-3: Rejected observe() due to monitor elapsed-gap overflow (dt=2^31) MUST commit ZERO partial writes!
    oat = RelationalEvidenceObserver(10)
    at_x, at_y = oat.register_relation(2), oat.register_relation(2)
    oat.observe(at_x, 0, 0, record_support=False)
    e_at = oat.install_edge({"child_rid": at_y, "parent_rids": (at_x,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()}, status="ACTIVE", oracle_fixture=True)
    oat.observe(at_y, 0, 0, record_support=True, update_calibration=True, update_monitor=True, snapshot_parents=[at_x])
    oat.advance_clock((1 << MAX_TIME_BITS) - 1)
    oat.advance_clock(1)  # phys_clock == 2^31; monitor track last_t == 0 -> gap == 2^31!
    oat.observe(at_x, 1, 0, record_support=False)  # Fresh unit 1 has dt=0 on at_x, at_y, s_at!
    at_overflow_rej = False
    try:
        oat.observe(at_y, 1, 0, record_support=True, update_calibration=True, update_monitor=True, snapshot_parents=[at_x])
    except ValueError:
        at_overflow_rej = True
    sub13["observe_atomic_on_monitor_gap_overflow"] = (
        at_overflow_rej
        and (not oat.relations[at_y].has_obs(1))
        and (not oat.relations[oat.edges[e_at]["support_rid"]].has_obs(1))
        and ((at_y, 1, 0) not in oat._aligned_snaps)
        and oat.edges[e_at]["cal_counts"].get(1) == (1, 1)
        and oat.edges[e_at]["block_tracks"][1].n_obs(0) == 1
    )
    # (xxx) GPT R17 P0-1: Split-read log-domain betting handles delayed equivalence past float64 overflow (1.765^2000 > 1e308)!
    osr_ov = RelationalEvidenceObserver(4000)
    sr_x1, sr_x2, sr_y = (osr_ov.register_relation(2) for _ in range(3))
    for u in range(4000):
        osr_ov.observe(sr_x1, u, 0, record_support=False)
        osr_ov.observe(sr_x2, u, 0, record_support=False)
    sr_e1 = osr_ov.install_edge({"child_rid": sr_y, "parent_rids": (sr_x1,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()}, status="ACTIVE", oracle_fixture=True)
    sr_e2 = osr_ov.install_edge({"child_rid": sr_y, "parent_rids": (sr_x2,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()}, status="ACTIVE", oracle_fixture=True)
    r_ov = osr_ov.certify_split_read_dependence(
        sr_e1, sr_e2, list(range(4000)), lambda u, w: (0, 0), random.Random(369),
        max_pairs=2000, eps_equiv=0.9, min_equiv_pairs=2000, require_full_resolution=True,
    )
    sub13["split_read_log_domain_no_overflow_delayed_equiv"] = (
        r_ov["dependent"] is False
        and r_ov["equiv_certified"] is True
        and r_ov["pairs"] == 2000
        and r_ov["skipped_unresolved_pairs"] == 0
        and math.isfinite(r_ov["log_e_eq"]) and r_ov["log_e_eq"] > 1100.0
        and math.isfinite(r_ov["log_e_dep"]) and abs(r_ov["log_e_dep"]) < 1e-12
        and r_ov["e_eq"] == math.inf
        and frozenset({sr_e1, sr_e2}) in osr_ov.equiv_checked
    )
    # (xxxi) GPT R17 P0-2: Root stale-event replay returns False BEFORE parent snapshot forecasting (even at parent dt=2^31),
    #        AND missing ev_id sentinel is None (not -1), so untagged obs followed by ev_id=-1 is accepted and replay -1 rejected!
    ost = RelationalEvidenceObserver(4)
    st_x, st_y = ost.register_relation(2), ost.register_relation(2)
    ost.observe(st_x, 0, 1, record_support=False)
    ost.observe(st_y, 0, 0, ev_id=10, record_support=False, snapshot_parents=[st_x])
    snap_before_stale = dict(ost._aligned_snaps[(st_y, 0, 0)])
    ost.advance_clock((1 << MAX_TIME_BITS) - 1)
    ost.advance_clock(1)  # Parent st_x elapsed gap is now 2^31; stale root replay MUST return False without raising!
    stale_ret = ost.observe(st_y, 0, 1, ev_id=10, snapshot_parents=[st_x])
    bt_neg = DynamicBeliefTrack(2)
    bt_neg.observe(0, 1, 0)  # Untagged first observation -> last_ev_id remains None!
    acc_neg1 = bt_neg.observe(0, 0, 0, ev_id=-1)
    rej_neg1 = bt_neg.observe(0, 1, 0, ev_id=-1)
    rej_neg2 = bt_neg.observe(0, 1, 0, ev_id=-2)
    acc_untag2 = bt_neg.observe(0, 0, 0, ev_id=None)
    rej_neg1_after_untag = bt_neg.observe(0, 1, 0, ev_id=-1)
    sub13["observe_stale_replay_before_snapshot_and_neg_ev_id"] = (
        (stale_ret is False)
        and ost.relations[st_y].n_obs(0) == 1
        and ost._aligned_snaps[(st_y, 0, 0)] == snap_before_stale
        and (acc_neg1 is True)
        and (rej_neg1 is False)
        and (rej_neg2 is False)
        and (acc_untag2 is True)
        and (rej_neg1_after_untag is False)
        and bt_neg.n_obs(0) == 3
    )
    # (xxxii) GPT R17 P0-3 + R18 P0-1: set_edge_scope() validates and stages new_cal_counts (including exact-float64
    #         magnitude bounds <= 10^15 on BOTH partitions 0 and 1) BEFORE any slot revocation/consumption or edge write!
    osc = RelationalEvidenceObserver(120)
    sc_x, sc_z, sc_y = (osc.register_relation(2) for _ in range(3))
    for u in range(120):
        osc.observe(sc_x, u, u % 2, record_support=False)
        osc.observe(sc_z, u, (u // 2) % 2, record_support=False)
    p_sc_b = {"child_rid": sc_y, "parent_rids": (sc_x,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()}
    e_sc_sh = osc.install_edge(p_sc_b, status="SHADOW")
    e_sc1 = osc.install_edge(
        {"child_rid": osc.edges[e_sc_sh]["support_rid"], "parent_rids": (sc_z,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()},
        status="ACTIVE", oracle_fixture=True, role="scope_selector",
    )
    c_sc0 = osc.certify_predictive(p_sc_b, list(range(10, 90)), lambda u, w: u % 2, random.Random(370), max_per_block=24, scope_eid=e_sc1, assimilate=False)
    e_sc_live = osc.install_edge(p_sc_b, status="ACTIVE", scope_eid=e_sc1, cert_info=c_sc0)
    old_sc_slot = c_sc0["j_slot"]
    osc.observe(sc_y, 2, 0, record_support=True, update_calibration=True, update_monitor=True)  # u=2: sc_x=0, sc_z=1 (in-scope)
    c_sc_new = osc.certify_predictive(p_sc_b, list(range(20, 120)), lambda u, w: u % 2, random.Random(371), max_per_block=24, assimilate=False)
    new_sc_slot = c_sc_new["j_slot"]
    ver_sc_before = osc.edges[e_sc_live]["version"]
    bad_cal_all_rej = True
    for bad_cal in (
        {0: (20, 10)}, "bad", {2: (1, 1)}, {True: (1, 1)}, {0: (-1, 5)}, {0: (1, True)}, {0: (1,)},
        {1: (1, 10**400)}, {0: (1, 10**400)}, {1: (1, 10**15 + 1)}, {0: (1, 10**15 + 1)},
    ):
        try:
            osc.set_edge_scope(e_sc_live, None, pred_cert=c_sc_new, new_cal_counts=bad_cal)  # type: ignore[arg-type]
            bad_cal_all_rej = False
        except ValueError:
            pass
    preserved_after_rej = (
        osc.edges[e_sc_live]["scope_eid"] == e_sc1
        and osc.edges[e_sc_live]["cal_counts"] == {1: (1, 1)}
        and osc.edges[e_sc_live]["block_tracks"][1].n_obs(0) == 1
        and osc.edges[e_sc_live]["version"] == ver_sc_before
        and (old_sc_slot not in osc._revoked_slots)
        and osc._issued_certs[old_sc_slot]["consumed_by_eid"] == e_sc_live
        and osc._issued_certs[new_sc_slot]["consumed"] is False
        and (new_sc_slot not in osc._revoked_slots)
    )
    good_cal = {1: (10**15, 10**15), 0: (1, 10**15)}
    osc.set_edge_scope(e_sc_live, None, pred_cert=c_sc_new, new_cal_counts=good_cal)
    good_cal[0] = (99, 1)  # Caller mutation after commit MUST NOT corrupt staged cal_counts!
    p_sc_after = osc.predict_posterior(sc_y, 1)
    sub13["set_edge_scope_validates_and_stages_cal_counts_atomically"] = (
        c_sc0["certified"] and c_sc_new["certified"]
        and bad_cal_all_rej
        and preserved_after_rej
        and osc.edges[e_sc_live]["scope_eid"] is None
        and osc.edges[e_sc_live]["cal_counts"] == {1: (10**15, 10**15), 0: (1, 10**15)}
        and (old_sc_slot in osc._revoked_slots)
        and osc._issued_certs[new_sc_slot]["consumed"] is True
        and all(math.isfinite(v) for v in p_sc_after) and abs(math.fsum(p_sc_after) - 1.0) < 1e-12
    )
    # (xxxiii) GPT R18 P0-2 + Opus R18 P2-2: certify_predictive() validates wor_finite_N BEFORE spend_slot() AND freezes
    #          wor_finite_N + proposal snapshots BEFORE callbacks so mid-query caller mutation has ZERO effect!
    ow1, ow2 = RelationalEvidenceObserver(40), RelationalEvidenceObserver(40)
    wx1, wy1 = ow1.register_relation(2), ow1.register_relation(2)
    wx2, wy2 = ow2.register_relation(2), ow2.register_relation(2)
    for u in range(40):
        ow1.observe(wx1, u, u % 2, record_support=False)
        ow2.observe(wx2, u, u % 2, record_support=False)
    p_wor_clean = {"child_rid": wy1, "parent_rids": (wx1,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()}
    p_wor_mut = {"child_rid": wy2, "parent_rids": (wx2,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()}
    # Exact 10/20 hits per block (exact N//2 null)
    y_wor = {u: (u % 2 if u < 20 else 1 - (u % 2)) for u in range(40)}
    wor_bad_rej = True
    for bad_wor in ("bad", {0: -1}, {2: 20}, {True: 20}, {0: True}):
        try:
            ow1.certify_predictive(p_wor_clean, list(range(40)), lambda u, w: y_wor[u], random.Random(372), max_per_block=20, wor_finite_N=bad_wor, assimilate=False)  # type: ignore[arg-type]
            wor_bad_rej = False
        except ValueError:
            pass
    wor_no_spend_on_bad = (ow1.slot_count == 0)
    wor_dict_clean = {0: 20, 1: 20}
    wor_dict_mut = {0: 20, 1: 20}
    mut_fired = [False]
    def _q_wor_mut(u: int, w: int) -> int:
        if not mut_fired[0]:
            mut_fired[0] = True
            wor_dict_mut[0] = 19
            del wor_dict_mut[1]
            p_wor_mut["parent_rids"] = ()
        return y_wor[u]
    r_wor_clean = ow1.certify_predictive(p_wor_clean, list(range(40)), lambda u, w: y_wor[u], random.Random(373), max_per_block=20, wor_finite_N=wor_dict_clean, assimilate=False)
    r_wor_mut = ow2.certify_predictive(p_wor_mut, list(range(40)), _q_wor_mut, random.Random(373), max_per_block=20, wor_finite_N=wor_dict_mut, assimilate=False)
    sub13["wor_finite_n_and_proposal_frozen_across_callbacks"] = (
        wor_bad_rej
        and wor_no_spend_on_bad
        and mut_fired[0]
        and wor_dict_mut == {0: 19}
        and r_wor_mut["certified"] == r_wor_clean["certified"]
        and r_wor_mut["queries"] == r_wor_clean["queries"]
        and r_wor_mut["log_e_min"] == r_wor_clean["log_e_min"]
        and r_wor_mut["rule_fp"] == r_wor_clean["rule_fp"]
    )
    # (xxxiv) GPT R19 P0-1: Activating SHADOW edge via stored e['cert'] overwrites altered noncanonical metadata with canonical record!
    oshc = RelationalEvidenceObserver(60)
    shx, shy = oshc.register_relation(2), oshc.register_relation(2)
    for u in range(60):
        oshc.observe(shx, u, u % 2, record_support=False)
    p_shc = {"child_rid": shy, "parent_rids": (shx,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()}
    c_shc = oshc.certify_predictive(p_shc, list(range(60)), lambda u, w: u % 2, random.Random(374), max_per_block=20, assimilate=False)
    tampered_cert = {**c_shc, "alpha_j": 0.999, "cert_hits": 999}
    e_shc = oshc.install_edge(p_shc, status="SHADOW", cert_info=tampered_cert)
    oshc.set_edge_status(e_shc, "ACTIVE")
    canon_rec = oshc._issued_certs[c_shc["j_slot"]]
    sub13["shadow_activation_replaces_altered_cert_metadata"] = (
        c_shc["certified"]
        and oshc.edges[e_shc]["status"] == "ACTIVE"
        and oshc.edges[e_shc]["cert"] == canon_rec
        and oshc.edges[e_shc]["cert"]["alpha_j"] == c_shc["alpha_j"]
        and oshc.edges[e_shc]["cert"]["cert_hits"] == c_shc["cert_hits"]
        and oshc.edges[e_shc]["cert"]["consumed"] is True
    )
    # (xxxv) GPT R19 P0-2: install_edge() freezes list parent_rids to an immutable tuple (no TypeError in _eval_edge_soft_dist or caller mutation)!
    omutp = RelationalEvidenceObserver(60)
    mpx, mpy = omutp.register_relation(2), omutp.register_relation(2)
    for u in range(60):
        omutp.observe(mpx, u, u % 2, record_support=False)
    list_parents = [mpx]
    p_list = {"child_rid": mpy, "parent_rids": list_parents, "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()}
    c_list = omutp.certify_predictive(p_list, list(range(60)), lambda u, w: u % 2, random.Random(375), max_per_block=20, assimilate=False)
    e_list = omutp.install_edge(p_list, status="ACTIVE", cert_info=c_list)
    omutp.edges[e_list]["cal_counts"][1] = (16, 16)
    list_parents.append(mpy)
    p_list_post = omutp.predict_posterior(mpy, 0)
    sub13["install_edge_freezes_mutable_list_parents"] = (
        c_list["certified"]
        and isinstance(omutp.edges[e_list]["parent_rids"], tuple)
        and omutp.edges[e_list]["parent_rids"] == (mpx,)
        and omutp.edges[e_list]["version"] == 1
        and all(math.isfinite(v) for v in p_list_post)
        and p_list_post[0] > 0.8
    )
    # (xxxvi) GPT R19 P0-3 + Opus R19 P2-2/3/4: wor_finite_N block-size mismatch, partial keys, bad extra_discovery_units,
    #         and out-of-range proposal labels ALL fail closed with ValueError BEFORE spend_slot() and with ZERO target queries!
    owm = RelationalEvidenceObserver(40)
    wmx, wmy = owm.register_relation(2), owm.register_relation(2)
    for u in range(40):
        owm.observe(wmx, u, u % 2, record_support=False)
    p_wm = {"child_rid": wmy, "parent_rids": (wmx,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()}
    p_wm_badlbl = {"child_rid": wmy, "parent_rids": (wmx,), "cell_to_label": {(0,): 2, (1,): 1}, "discovery_units": frozenset()}
    wm_calls = [0]
    def _q_wm_cnt(u: int, w: int) -> int:
        wm_calls[0] += 1
        return u % 2
    wm_all_rej = True
    for fn_wm in (
        lambda: owm.certify_predictive(p_wm, list(range(40)), _q_wm_cnt, random.Random(376), max_per_block=20, wor_finite_N={0: 19, 1: 20}, assimilate=False),
        lambda: owm.certify_predictive(p_wm, list(range(40)), _q_wm_cnt, random.Random(377), max_per_block=20, wor_finite_N={0: 20}, assimilate=False),
        lambda: owm.certify_predictive(p_wm, list(range(40)), _q_wm_cnt, random.Random(378), max_per_block=20, extra_discovery_units=123, assimilate=False),  # type: ignore[arg-type]
        lambda: owm.certify_predictive(p_wm_badlbl, list(range(40)), _q_wm_cnt, random.Random(379), max_per_block=20, assimilate=False),
    ):
        try:
            fn_wm()
            wm_all_rej = False
        except ValueError:
            pass
    sub13["wor_finite_n_size_mismatch_and_partial_reject_before_spend"] = (
        wm_all_rej and wm_calls[0] == 0 and owm.slot_count == 0
    )
    # (xxxvii) GPT R19 P0-4 + Opus R19 P2-1: Non-oracle set_edge_scope() with predictive cert promotes oracle role='scope_selector'
    #          world edge to role='predictive' (restoring voting & support recording), AND certify_support_contrast freezes scope_proposal!
    orl = RelationalEvidenceObserver(80)
    rlx, rlz, rly = (orl.register_relation(2) for _ in range(3))
    for u in range(80):
        orl.observe(rlx, u, u % 2, record_support=False)
        orl.observe(rlz, u, (u // 2) % 2, record_support=False)
    p_rl = {"child_rid": rly, "parent_rids": (rlx,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()}
    e_rl = orl.install_edge(p_rl, status="ACTIVE", oracle_fixture=True, role="scope_selector")
    orl.edges[e_rl]["cal_counts"][1] = (16, 16)
    p_before_role = orl.predict_posterior(rly, 0)  # Skipped while role=='scope_selector' -> uniform [0.5, 0.5]
    c_rl = orl.certify_predictive(p_rl, list(range(10, 80)), lambda u, w: u % 2, random.Random(380), max_per_block=24, assimilate=False)
    orl.set_edge_scope(e_rl, None, pred_cert=c_rl, new_cal_counts={1: (16, 16)})
    p_after_role = orl.predict_posterior(rly, 0)
    orl.observe(rly, 4, 0, record_support=True, update_calibration=False, update_monitor=False)
    # Opus P2-1 twin test: mutating scope_proposal inside certify_support_contrast callback has ZERO effect!
    osc_c1, osc_c2 = RelationalEvidenceObserver(80), RelationalEvidenceObserver(80)
    cx1, cz1, cy1 = (osc_c1.register_relation(2) for _ in range(3))
    cx2, cz2, cy2 = (osc_c2.register_relation(2) for _ in range(3))
    for u in range(80):
        osc_c1.observe(cx1, u, u % 2, record_support=False); osc_c1.observe(cz1, u, (u // 2) % 2, record_support=False)
        osc_c2.observe(cx2, u, u % 2, record_support=False); osc_c2.observe(cz2, u, (u // 2) % 2, record_support=False)
    eb_c1 = osc_c1.install_edge({"child_rid": cy1, "parent_rids": (cx1,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()}, status="SHADOW")
    eb_c2 = osc_c2.install_edge({"child_rid": cy2, "parent_rids": (cx2,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()}, status="SHADOW")
    sc_c1 = {"child_rid": osc_c1.edges[eb_c1]["support_rid"], "parent_rids": (cz1,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()}
    sc_c2 = {"child_rid": osc_c2.edges[eb_c2]["support_rid"], "parent_rids": (cz2,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()}
    sc_mut_flag = [False]
    def _q_sc_clean(u: int, w: int) -> int:
        return (u % 2) if ((u // 2) % 2 == 1) else (1 - (u % 2))
    def _q_sc_mut(u: int, w: int) -> int:
        if not sc_mut_flag[0]:
            sc_mut_flag[0] = True
            sc_c2["parent_rids"] = ()
        return _q_sc_clean(u, w)
    rc_c1 = osc_c1.certify_support_contrast(eb_c1, sc_c1, list(range(80)), _q_sc_clean, random.Random(381), max_pairs=24, assimilate=False)
    rc_c2 = osc_c2.certify_support_contrast(eb_c2, sc_c2, list(range(80)), _q_sc_mut, random.Random(381), max_pairs=24, assimilate=False)
    sub13["set_edge_scope_promotes_oracle_selector_role_and_contrast_callback_frozen"] = (
        c_rl["certified"]
        and abs(p_before_role[0] - 0.5) < 1e-12
        and orl.edges[e_rl]["role"] == "predictive"
        and orl.edges[e_rl]["oracle_fixture"] is False
        and orl.edges[e_rl]["cert"] == orl._issued_certs[c_rl["j_slot"]]
        and p_after_role[0] > 0.8
        and orl.relations[orl.edges[e_rl]["support_rid"]].has_obs(4)
        and sc_mut_flag[0]
        and rc_c1["certified"] is True
        and rc_c2["certified"] == rc_c1["certified"]
        and rc_c2["queries"] == rc_c1["queries"]
        and rc_c2["log_e_val"] == rc_c1["log_e_val"]
        and rc_c2["rule_fp"] == rc_c1["rule_fp"]
    )
    # (xxxviii) GPT R20 P0-1: Owner refresh expanding discovery_units with a unit actually queried by its contrast selector
    #           MUST refuse keeping that selector (without consuming cert) and MUST suspend/revoke any unattached sibling selector!
    orsc = RelationalEvidenceObserver(180)
    rsx, rsz, rsy = (orsc.register_relation(2) for _ in range(3))
    for u in range(180):
        orsc.observe(rsx, u, u % 2, record_support=False)
        orsc.observe(rsz, u, (u // 2) % 2, record_support=False)
    p_rown = {"child_rid": rsy, "parent_rids": (rsx,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()}
    e_rown = orsc.install_edge(p_rown, status="SHADOW")
    p_rsel = {"child_rid": orsc.edges[e_rown]["support_rid"], "parent_rids": (rsz,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()}
    q_rsel_log: List[int] = []
    def _q_rsel(u: int, w: int) -> int:
        q_rsel_log.append(u)
        return (u % 2) if ((u // 2) % 2 == 1) else (1 - (u % 2))
    cs_r1 = orsc.certify_support_contrast(e_rown, p_rsel, list(range(60)), _q_rsel, random.Random(382), max_pairs=24, assimilate=False)
    e_rsel1 = orsc.install_edge(p_rsel, status="ACTIVE", cert_info=cs_r1)
    cs_r2 = orsc.certify_support_contrast(e_rown, p_rsel, list(range(60)), _q_rsel, random.Random(383), max_pairs=24, assimilate=False)
    e_rsel2 = orsc.install_edge(p_rsel, status="ACTIVE", cert_info=cs_r2)
    orsc.set_edge_scope(e_rown, e_rsel1)
    cp_r0 = orsc.certify_predictive(p_rown, list(range(60, 120)), lambda u, w: u % 2, random.Random(384), max_per_block=24, scope_eid=e_rsel1, assimilate=False)
    orsc.set_edge_status(e_rown, "ACTIVE", cert_info=cp_r0)
    u_q_contrast = q_rsel_log[0]  # Actually queried during cs_r1 -> NOT in cs_r1['discovery_units']!
    cp_rex = orsc.certify_predictive(p_rown, list(range(120, 180)), lambda u, w: u % 2, random.Random(385), max_per_block=24, scope_eid=e_rsel1, extra_discovery_units={u_q_contrast}, assimilate=False)
    refresh_uncovered_rej = False
    try:
        orsc.set_edge_status(e_rown, "ACTIVE", cert_info=cp_rex)
    except ValueError:
        refresh_uncovered_rej = True
    pre_detach_ok = (
        refresh_uncovered_rej
        and orsc._issued_certs[cp_rex["j_slot"]]["consumed"] is False
        and (u_q_contrast not in orsc.edges[e_rown]["discovery_units"])
        and orsc.edges[e_rsel1]["status"] == "ACTIVE"
        and orsc.edges[e_rsel2]["status"] == "ACTIVE"
    )
    cp_runsc = orsc.certify_predictive(p_rown, list(range(120, 180)), lambda u, w: u % 2, random.Random(386), max_per_block=24, extra_discovery_units={u_q_contrast}, assimilate=False)
    orsc.set_edge_scope(e_rown, None, pred_cert=cp_runsc)
    sub13["owner_refresh_rejects_and_suspends_uncovered_contrast_selector"] = (
        cs_r1["certified"] and cs_r2["certified"] and cp_r0["certified"] and cp_rex["certified"] and cp_runsc["certified"]
        and (u_q_contrast not in cs_r1["discovery_units"])
        and pre_detach_ok
        and (u_q_contrast in orsc.edges[e_rown]["discovery_units"])
        and orsc.edges[e_rsel1]["status"] == "SUSPENDED"
        and orsc.edges[e_rsel2]["status"] == "SUSPENDED"
        and (cs_r1["j_slot"] in orsc._revoked_slots)
        and (cs_r2["j_slot"] in orsc._revoked_slots)
    )
    # (xxxix) GPT R20 P0-2: Binary-incompatible observer config rejected up front, AND failed register_relation /
    #         transfer_certified_edge track construction leaves zero partial ID/revision/relation/ledger state!
    bin_cfg_rej = False
    try:
        RelationalEvidenceObserver(10, drift_grid=(0.6,), p_reenter=0.0)
    except ValueError:
        bin_cfg_rej = True
    oatom = RelationalEvidenceObserver(10, eta_grid=(1e-12,), drift_grid=(0.0,), p_reenter=0.0)
    r_at0 = oatom.register_relation(2)
    rid_before, rev_before = oatom._next_rid, oatom._struct_rev
    reg_fail_rej = False
    try:
        oatom.register_relation(10**4)  # 1e-12 / (10^4 - 1) < 1e-15 -> fails DynamicBeliefTrack!
    except ValueError:
        reg_fail_rej = True
    reg_atomic_ok = (
        reg_fail_rej
        and oatom._next_rid == rid_before
        and oatom._struct_rev == rev_before
        and len(oatom.relations) == 1
        and len(oatom.rel_meta) == 1
        and r_at0 == 0
    )
    # Atomic transfer failure when source child cardinality M exceeds destination eta_grid's representable M:
    osrc_tr = RelationalEvidenceObserver(80, eta_grid=(0.1,), drift_grid=(0.0,), p_reenter=0.0)
    sx_tr, sy_tr = osrc_tr.register_relation(2), osrc_tr.register_relation(10**4)
    for u in range(80):
        osrc_tr.observe(sx_tr, u, u % 2, record_support=False)
    p_tr_hi = {"child_rid": sy_tr, "parent_rids": (sx_tr,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()}
    c_tr_hi = osrc_tr.certify_predictive(p_tr_hi, list(range(80)), lambda u, w: u % 2, random.Random(387), max_per_block=24, assimilate=False)
    e_tr_hi = osrc_tr.install_edge(p_tr_hi, status="ACTIVE", cert_info=c_tr_hi)
    odst_tr = RelationalEvidenceObserver(80, eta_grid=(1e-12,), drift_grid=(0.0,), p_reenter=0.0)
    dx_tr = odst_tr.register_relation(2)
    dst_rid0, dst_eid0, dst_rev0 = odst_tr._next_rid, odst_tr._next_eid, odst_tr._struct_rev
    src_rev0 = osrc_tr._struct_rev
    tr_fail_rej = False
    try:
        odst_tr.transfer_certified_edge(osrc_tr, e_tr_hi, {sx_tr: dx_tr})
    except ValueError:
        tr_fail_rej = True
    sub13["binary_incompatible_config_and_atomic_relation_edge_transfer"] = (
        bin_cfg_rej
        and reg_atomic_ok
        and c_tr_hi["certified"]
        and tr_fail_rej
        and odst_tr._next_rid == dst_rid0
        and odst_tr._next_eid == dst_eid0
        and odst_tr._struct_rev == dst_rev0
        and len(odst_tr.relations) == 1
        and len(odst_tr.edges) == 0
        and osrc_tr._ledger[0] == id(osrc_tr)
        and (e_tr_hi not in osrc_tr._transferred_eids)
        and osrc_tr._struct_rev == src_rev0
    )
    # (xl) GPT R20 P0-3 + GPT P2-1 + Opus P2-1: Uninformative soft vote under uniform parent is detected by
    #      argmax_equivariant(soft_dist, rng_tie=None) is None (even when eff_rho=21/22), non-dict scope_proposal raises
    #      ValueError before spend, and non-iterable candidate_units raises ValueError before spend in all 4 certifiers!
    onu = RelationalEvidenceObserver(10)
    nux1, nux2, nuy = (onu.register_relation(2) for _ in range(3))
    enu1 = onu.install_edge({"child_rid": nuy, "parent_rids": (nux1,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()}, status="ACTIVE", oracle_fixture=True)
    enu2 = onu.install_edge({"child_rid": nuy, "parent_rids": (nux2,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()}, status="ACTIVE", oracle_fixture=True)
    onu.edges[enu1]["cal_counts"][1] = (20, 20)
    soft_nu, rho_nu = onu._eval_edge_soft_dist(onu.edges[enu1], 0)  # Unobserved parent -> uniform [0.5, 0.5] despite eff_rho=21/22!
    p_nu = {"child_rid": nuy, "parent_rids": (nux1,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()}
    p_nu_sc = {"child_rid": onu.edges[enu1]["support_rid"], "parent_rids": (nux2,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()}
    pre_spend_ok = True
    for bad_fn in (
        lambda: onu.certify_predictive(p_nu, [0, 1], lambda u, w: 0, random.Random(388), scope_proposal="bad", assimilate=False),  # type: ignore[arg-type]
        lambda: onu.certify_predictive(p_nu, 123, lambda u, w: 0, random.Random(389), assimilate=False),  # type: ignore[arg-type]
        lambda: onu.certify_support_contrast(enu1, p_nu_sc, 123, lambda u, w: 0, random.Random(390), assimilate=False),  # type: ignore[arg-type]
        lambda: onu.certify_failure_retraction(enu1, 123, lambda u, w: 0, random.Random(391)),  # type: ignore[arg-type]
        lambda: onu.certify_split_read_dependence(enu1, enu2, 123, lambda u, w: (0, 0), random.Random(392)),  # type: ignore[arg-type]
    ):
        try:
            bad_fn()
            pre_spend_ok = False
        except ValueError:
            pass
    sub13["null_uninf_soft_dist_tie_and_certifier_pre_spend_guards"] = (
        abs(rho_nu - (21.0 / 22.0)) < 1e-12
        and abs(soft_nu[0] - 0.5) < 1e-12 and abs(soft_nu[1] - 0.5) < 1e-12
        and (argmax_equivariant(soft_nu, rng_tie=None) is None)
        and pre_spend_ok
        and onu.slot_count == 0
    )
    # (xli) GPT R21 P0-1: Upstream calibration changes via observe(update_calibration=True) or set_edge_calibration()
    #       can flip downstream MAP predictions on disjoint cohorts -> MUST suspend & revoke installed consumers AND
    #       reject pending certificates; ALSO preflight observe calibration bound 10^15 atomically!
    ocal = RelationalEvidenceObserver(120)
    cz, cx, cy, cy2 = (ocal.register_relation(2) for _ in range(4))
    for u in range(120):
        for _ in range(3):
            ocal.observe(cz, u, u % 2, record_support=False)
    e_zx = ocal.install_edge(
        {"child_rid": cx, "parent_rids": (cz,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()},
        status="ACTIVE", oracle_fixture=True,
    )
    # Validation units 0..59: X has 1 direct read opposite to Z; with empty Z->X cal_counts, X MAP == 1 - (u % 2)!
    for u in range(60):
        ocal.observe(cx, u, 1 - (u % 2), record_support=False)
    x_map_before = [argmax_equivariant(ocal.predict_posterior(cx, u)) for u in range(4)]
    p_xy1 = {"child_rid": cy, "parent_rids": (cx,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()}
    p_xy2 = {"child_rid": cy2, "parent_rids": (cx,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()}
    c_xy1 = ocal.certify_predictive(p_xy1, list(range(60)), lambda u, w: 1 - (u % 2), random.Random(393), max_per_block=24, assimilate=False)
    c_xy2 = ocal.certify_predictive(p_xy2, list(range(60)), lambda u, w: 1 - (u % 2), random.Random(394), max_per_block=24, assimilate=False)
    e_xy1 = ocal.install_edge(p_xy1, status="ACTIVE", cert_info=c_xy1)
    # On a DISJOINT cohort 60..119, accumulate Z->X calibration counts until Z->X outweighs the 1 direct read on 0..59!
    for u in range(60, 120):
        ocal.observe(cx, u, u % 2, record_support=True, update_calibration=True, update_monitor=False)
    x_map_after = [argmax_equivariant(ocal.predict_posterior(cx, u)) for u in range(4)]
    pend_xy2_rej = False
    try:
        ocal.install_edge(p_xy2, status="ACTIVE", cert_info=c_xy2)
    except ValueError as exc:
        pend_xy2_rej = ("stale" in str(exc) or "upstream" in str(exc))
    # Also verify set_edge_calibration() invalidates BOTH installed and pending consumers, AND observe() preflights 10^15!
    ocal2 = RelationalEvidenceObserver(80)
    cz2, cx2, cy2a, cy2b = (ocal2.register_relation(2) for _ in range(4))
    for u in range(80):
        for _ in range(3):
            ocal2.observe(cz2, u, u % 2, record_support=False)
        ocal2.observe(cx2, u, 1 - (u % 2), record_support=False)
    e_zx2 = ocal2.install_edge(
        {"child_rid": cx2, "parent_rids": (cz2,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()},
        status="ACTIVE", oracle_fixture=True,
    )
    p2a = {"child_rid": cy2a, "parent_rids": (cx2,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()}
    p2b = {"child_rid": cy2b, "parent_rids": (cx2,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()}
    c2a = ocal2.certify_predictive(p2a, list(range(60)), lambda u, w: 1 - (u % 2), random.Random(395), max_per_block=24, assimilate=False)
    c2b = ocal2.certify_predictive(p2b, list(range(60)), lambda u, w: 1 - (u % 2), random.Random(396), max_per_block=24, assimilate=False)
    e2a = ocal2.install_edge(p2a, status="ACTIVE", cert_info=c2a)
    ocal2.set_edge_calibration(e_zx2, {1: (10**15, 10**15)})
    pend_2b_rej = False
    try:
        ocal2.install_edge(p2b, status="ACTIVE", cert_info=c2b)
    except ValueError:
        pend_2b_rej = True
    n_obs_cx2_before = ocal2.relations[cx2].n_obs(79)
    cal_cap_rej = False
    try:
        ocal2.observe(cx2, 79, 1, record_support=True, update_calibration=True, update_monitor=False)
    except ValueError:
        cal_cap_rej = True
    sub13["upstream_calibration_invalidates_pending_and_installed_consumers"] = (
        c_xy1["certified"] and c_xy2["certified"]
        and x_map_before == [1, 0, 1, 0]
        and x_map_after == [0, 1, 0, 1]
        and ocal.edges[e_zx]["status"] == "ACTIVE"
        and ocal.edges[e_zx]["cal_counts"].get(1) == (60, 60)
        and ocal.edges[e_xy1]["status"] == "SUSPENDED"
        and (c_xy1["j_slot"] in ocal._revoked_slots)
        and pend_xy2_rej
        and ocal._issued_certs[c_xy2["j_slot"]]["consumed"] is False
        and c2a["certified"] and c2b["certified"]
        and ocal2.edges[e2a]["status"] == "SUSPENDED"
        and (c2a["j_slot"] in ocal2._revoked_slots)
        and pend_2b_rej
        and cal_cap_rej
        and ocal2.relations[cx2].n_obs(79) == n_obs_cx2_before
    )
    # (xlii) GPT R21 P0-2: Malformed cert_info/pred_cert (non-dict or non-int/unhashable j_slot) is rejected
    #        BEFORE any ID/relation/edge/slot mutation across install_edge, set_edge_status, and set_edge_scope,
    #        AND _revoke_owned_slot safely ignores non-int/unhashable keys!
    omc = RelationalEvidenceObserver(60)
    mc_x, mc_y = omc.register_relation(2), omc.register_relation(2)
    for u in range(60):
        omc.observe(mc_x, u, u % 2, record_support=False)
    p_mc = {"child_rid": mc_y, "parent_rids": (mc_x,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()}
    c_mc = omc.certify_predictive(p_mc, list(range(60)), lambda u, w: u % 2, random.Random(397), max_per_block=24, assimilate=False)
    e_mc_live = omc.install_edge(p_mc, status="ACTIVE", cert_info=c_mc)

    def _mc_snap(o_ref: RelationalEvidenceObserver) -> Tuple[Any, ...]:
        return (
            o_ref._next_rid, o_ref._next_eid, o_ref._struct_rev,
            set(o_ref.relations.keys()), set(o_ref.rel_meta.keys()), set(o_ref.edges.keys()),
            {k: (v["status"], v["version"], dict(v["cert"]), v["scope_eid"]) for k, v in o_ref.edges.items()},
            {k: (v.get("consumed"), v.get("consumed_by_eid")) for k, v in o_ref._issued_certs.items()},
            frozenset(o_ref._revoked_slots),
        )

    snap_mc0 = _mc_snap(omc)
    mc_all_atomic = True
    for bad_op in (
        lambda: omc.install_edge(p_mc, status="SHADOW", cert_info=1),  # type: ignore[arg-type]
        lambda: omc.install_edge(p_mc, status="SHADOW", cert_info={"j_slot": []}),  # type: ignore[dict-item]
        lambda: omc.install_edge(p_mc, status="ACTIVE", oracle_fixture=True, cert_info=1),  # type: ignore[arg-type]
        lambda: omc.set_edge_status(e_mc_live, "RETRACTED", cert_info=1),  # type: ignore[arg-type]
        lambda: omc.set_edge_status(e_mc_live, "SHADOW", cert_info={"j_slot": []}),  # type: ignore[dict-item]
        lambda: omc.set_edge_scope(e_mc_live, None, pred_cert=1, oracle_fixture=True),  # type: ignore[arg-type]
        lambda: omc.set_edge_scope(e_mc_live, None, pred_cert={"j_slot": []}, oracle_fixture=True),  # type: ignore[dict-item]
    ):
        raised_val = False
        try:
            bad_op()
        except ValueError:
            raised_val = True
        if (not raised_val) or (_mc_snap(omc) != snap_mc0):
            mc_all_atomic = False
    # Defense-in-depth: even if private e['cert'] held an unhashable j_slot, _revoke_owned_slot & set_edge_status never crash!
    e_mc_sh = omc.install_edge(p_mc, status="SHADOW")
    omc.edges[e_mc_sh]["cert"] = {"j_slot": []}
    omc._revoke_owned_slot(e_mc_sh, [])
    omc.set_edge_status(e_mc_sh, "RETRACTED")
    sub13["malformed_cert_metadata_atomic_and_slot_type_guarded"] = (
        c_mc["certified"]
        and mc_all_atomic
        and omc.edges[e_mc_live]["status"] == "ACTIVE"
        and (c_mc["j_slot"] not in omc._revoked_slots)
        and omc.edges[e_mc_sh]["status"] == "RETRACTED"
    )
    # (xliii) GPT R22 P0-1: Calibration change on predictive edge E: Z -> S_B (targeting support relation S_B) MUST
    #         suspend & revoke installed nested support-contrast selector C_inst AND reject pending C_pend, while
    #         world-target calibration change on B: X -> Y preserves B's own unchanged contrast selector S_B_sel!
    onsc = RelationalEvidenceObserver(100)
    nb_x, nb_y, nb_wb, nb_z, nb_q1, nb_q2 = (onsc.register_relation(2) for _ in range(6))
    for u in range(100):
        onsc.observe(nb_x, u, u % 2, record_support=False)
        onsc.observe(nb_wb, u, (u // 2) % 2, record_support=False)
        onsc.observe(nb_z, u, (u // 4) % 2, record_support=False)
        onsc.observe(nb_q1, u, (u // 4) % 2, record_support=False)
        onsc.observe(nb_q2, u, (u // 4) % 2, record_support=False)
    e_b_nsc = onsc.install_edge(
        {"child_rid": nb_y, "parent_rids": (nb_x,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()},
        status="ACTIVE", oracle_fixture=True,
    )
    sb_nsc = onsc.edges[e_b_nsc]["support_rid"]
    p_sb_sel = {"child_rid": sb_nsc, "parent_rids": (nb_wb,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()}
    c_sb_sel = onsc.certify_support_contrast(
        e_b_nsc, p_sb_sel, list(range(100)),
        lambda u, w: (u % 2) if ((u // 2) % 2 == 1) else (1 - (u % 2)),
        random.Random(398), max_pairs=24, assimilate=False,
    )
    e_sb_sel = onsc.install_edge(p_sb_sel, status="ACTIVE", cert_info=c_sb_sel)
    e_nest_pred = onsc.install_edge(
        {"child_rid": sb_nsc, "parent_rids": (nb_z,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()},
        status="ACTIVE", oracle_fixture=True,
    )
    se_nest = onsc.edges[e_nest_pred]["support_rid"]
    p_c_inst = {"child_rid": se_nest, "parent_rids": (nb_q1,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()}
    p_c_pend = {"child_rid": se_nest, "parent_rids": (nb_q2,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()}
    c_nest_inst = onsc.certify_support_contrast(e_nest_pred, p_c_inst, list(range(100)), lambda u, w: 1, random.Random(399), max_pairs=24, assimilate=False)
    e_nest_inst = onsc.install_edge(p_c_inst, status="ACTIVE", cert_info=c_nest_inst)
    c_nest_pend = onsc.certify_support_contrast(e_nest_pred, p_c_pend, list(range(100)), lambda u, w: 1, random.Random(400), max_pairs=24, assimilate=False)
    # World-target calibration change on B MUST preserve B's own selector e_sb_sel (and unrelated nested selector):
    onsc.set_edge_calibration(e_b_nsc, {1: (20, 20)})
    world_cal_preserved = (
        onsc.edges[e_sb_sel]["status"] == "ACTIVE"
        and (c_sb_sel["j_slot"] not in onsc._revoked_slots)
        and onsc.edges[e_nest_inst]["status"] == "ACTIVE"
    )
    # Support-target calibration change on E: Z -> S_B MUST suspend & revoke e_nest_inst AND reject pending c_nest_pend!
    onsc.set_edge_calibration(e_nest_pred, {1: (20, 20)})
    nest_pend_rej = False
    try:
        onsc.install_edge(p_c_pend, status="ACTIVE", cert_info=c_nest_pend)
    except ValueError as exc:
        nest_pend_rej = ("stale" in str(exc) or "upstream" in str(exc))
    sub13["nested_support_contrast_invalidated_by_target_calibration"] = (
        c_sb_sel["certified"] and c_nest_inst["certified"] and c_nest_pend["certified"]
        and world_cal_preserved
        and onsc.edges[e_nest_pred]["status"] == "ACTIVE"
        and onsc.edges[e_sb_sel]["status"] == "ACTIVE"
        and onsc.edges[e_nest_inst]["status"] == "SUSPENDED"
        and (c_nest_inst["j_slot"] in onsc._revoked_slots)
        and nest_pend_rej
        and onsc._issued_certs[c_nest_pend["j_slot"]]["consumed"] is False
    )
    # (xliv) GPT R22 P0-2 + Opus R22 P2 #1-#3: Iterative DAG evaluation handles depth > sys.getrecursionlimit()
    #        (1100 active unary hops, both empty-cal and calibrated) without RecursionError, AND unknown/unhashable
    #        eid/rid/fusion_mode/parent_map inputs raise ValueError consistently!
    deep_n = max(1100, sys.getrecursionlimit() + 100)
    odeep = RelationalEvidenceObserver(2)
    drids = [odeep.register_relation(2) for _ in range(deep_n + 1)]
    odeep.observe(drids[0], 0, 1, record_support=False)
    for idx in range(deep_n):
        eid_d = odeep.install_edge(
            {"child_rid": drids[idx + 1], "parent_rids": (drids[idx],), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()},
            status="ACTIVE", oracle_fixture=True,
        )
        if idx >= deep_n - 3:
            odeep.edges[eid_d]["cal_counts"][1] = (20, 20)
    p_tail_empty_mid = odeep.predict_posterior(drids[-1], 0)  # Intermediate edges uncalibrated -> uniform tail, NO RecursionError!
    s_tail_edge, _ = odeep._eval_edge_soft_dist(odeep.edges[deep_n - 1], 0)
    m_tail_map = odeep._cell_map_pred(odeep.edges[deep_n - 1], 0)
    # Now test calibrated deep chain propagation across ALL THREE entry points (signal reaches tail without RecursionError!):
    for eid_d in range(deep_n):
        odeep.edges[eid_d]["cal_counts"][1] = (1000, 1000)
    p_tail_cal = odeep.predict_posterior(drids[-1], 0)
    s_tail_cal, _ = odeep._eval_edge_soft_dist(odeep.edges[deep_n - 1], 0)
    m_tail_cal = odeep._cell_map_pred(odeep.edges[deep_n - 1], 0)
    # Small public-API calibrated chain via set_edge_calibration():
    oc3 = RelationalEvidenceObserver(2)
    c3_r = [oc3.register_relation(2) for _ in range(4)]
    oc3.observe(c3_r[0], 0, 1, record_support=False)
    for i_c3 in range(3):
        ec3 = oc3.install_edge(
            {"child_rid": c3_r[i_c3 + 1], "parent_rids": (c3_r[i_c3],), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()},
            status="ACTIVE", oracle_fixture=True,
        )
        oc3.set_edge_calibration(ec3, {1: (20, 20)})
    p_c3_tail = oc3.predict_posterior(c3_r[-1], 0)
    api_val_ok = True
    for bad_call in (
        lambda: odeep.set_edge_status(999999, "RETRACTED"),
        lambda: odeep.set_edge_status([], "RETRACTED"),  # type: ignore[arg-type]
        lambda: odeep.set_edge_scope(999999, None, oracle_fixture=True),
        lambda: odeep.set_edge_calibration(999999, {1: (1, 1)}),
        lambda: odeep.predict_posterior(drids[-1], 0, fusion_mode="bogus"),
        lambda: odeep.predict_posterior(999999, 0),
        lambda: oc3.install_edge({"child_rid": c3_r[1], "parent_rids": (c3_r[0],), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()}, scope_eid=[]),  # type: ignore[arg-type]
        lambda: oc3.discover_support_scope([], [c3_r[0]], [0]),  # type: ignore[arg-type]
        lambda: oc3.certify_predictive({"child_rid": c3_r[1], "parent_rids": (c3_r[0],), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()}, [0], lambda u, w: 0, random.Random(402), scope_eid=[]),  # type: ignore[arg-type]
        lambda: oc3.certify_support_contrast([], {"child_rid": c3_r[1], "parent_rids": (c3_r[0],), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()}, [0], lambda u, w: 0, random.Random(403)),  # type: ignore[arg-type]
        lambda: oc3.certify_failure_retraction([], [0], lambda u, w: 0, random.Random(404)),  # type: ignore[arg-type]
        lambda: oc3.certify_split_read_dependence([], 0, [0], lambda u, w: (0, 0), random.Random(405)),  # type: ignore[arg-type]
    ):
        try:
            bad_call()
            api_val_ok = False
        except ValueError:
            pass
    # Unhashable parent_map destination ID and src_eid raise ValueError cleanly in transfer_certified_edge:
    otr_uh_src, otr_uh_dst = RelationalEvidenceObserver(60), RelationalEvidenceObserver(60)
    uh_x, uh_y = otr_uh_src.register_relation(2), otr_uh_src.register_relation(2)
    for u in range(60):
        otr_uh_src.observe(uh_x, u, u % 2, record_support=False)
    p_uh = {"child_rid": uh_y, "parent_rids": (uh_x,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()}
    c_uh = otr_uh_src.certify_predictive(p_uh, list(range(60)), lambda u, w: u % 2, random.Random(401), max_per_block=24, assimilate=False)
    e_uh = otr_uh_src.install_edge(p_uh, status="ACTIVE", cert_info=c_uh)
    uh_pmap_rej = uh_seid_rej = False
    try:
        otr_uh_dst.transfer_certified_edge(otr_uh_src, e_uh, {uh_x: []})  # type: ignore[dict-item]
    except ValueError:
        uh_pmap_rej = True
    try:
        otr_uh_dst.transfer_certified_edge(otr_uh_src, [], {uh_x: 0})  # type: ignore[arg-type]
    except ValueError:
        uh_seid_rej = True
    sub13["deep_dag_iterative_eval_and_value_error_api_guards"] = (
        abs(p_tail_empty_mid[0] - 0.5) < 1e-12
        and abs(s_tail_edge[0] - 0.5) < 1e-12
        and m_tail_map is None
        and all(math.isfinite(v) for v in p_tail_cal)
        and abs(math.fsum(p_tail_cal) - 1.0) < 1e-12
        and p_tail_cal[1] > p_tail_cal[0]
        and s_tail_cal[1] > s_tail_cal[0]
        and m_tail_cal == 1
        and p_c3_tail[1] > p_c3_tail[0]
        and api_val_ok
        and c_uh["certified"]
        and uh_pmap_rej
        and uh_seid_rej
    )
    # (xlv) GPT R23 P0-1: Public register_relation() rejects external kind!='world', predeclared owner_eid, or
    #       custom ancestors BEFORE any state mutation (preventing ownership self-cycles)!
    oown = RelationalEvidenceObserver(10)
    own_rej_all = True
    for bad_reg in (
        lambda: oown.register_relation(2, kind="support", owner_eid=0),
        lambda: oown.register_relation(2, kind="support"),
        lambda: oown.register_relation(2, owner_eid=0),
        lambda: oown.register_relation(2, ancestors=frozenset({0})),
    ):
        try:
            bad_reg()
            own_rej_all = False
        except ValueError:
            pass
    sub13["register_relation_rejects_external_ownership"] = (
        own_rej_all
        and oown._next_rid == 0
        and oown._next_eid == 0
        and oown._struct_rev == 0
        and len(oown.relations) == 0
        and len(oown.rel_meta) == 0
        and len(oown.edges) == 0
    )
    # (xlvi) GPT R23 P0-2: Switching a certified ACTIVE edge to oracle_fixture=True via set_edge_status() OR
    #        attaching an oracle scope without pred_cert via set_edge_scope() MUST immediately retire (revoke)
    #        the previously consumed slot AND clear stale certified metadata from e['cert']!
    oort = RelationalEvidenceObserver(80)
    or_x, or_z, or_y1, or_y1b, or_y2 = (oort.register_relation(2) for _ in range(5))
    for u in range(80):
        oort.observe(or_x, u, u % 2, record_support=False)
        oort.observe(or_z, u, (u // 2) % 2, record_support=False)
    p_or1 = {"child_rid": or_y1, "parent_rids": (or_x,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()}
    p_or1b = {"child_rid": or_y1b, "parent_rids": (or_x,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()}
    p_or2 = {"child_rid": or_y2, "parent_rids": (or_x,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()}
    c_or1 = oort.certify_predictive(p_or1, list(range(80)), lambda u, w: u % 2, random.Random(406), max_per_block=24, assimilate=False)
    c_or1b = oort.certify_predictive(p_or1b, list(range(80)), lambda u, w: u % 2, random.Random(4061), max_per_block=24, assimilate=False)
    c_or2 = oort.certify_predictive(p_or2, list(range(80)), lambda u, w: u % 2, random.Random(407), max_per_block=24, assimilate=False)
    e_or1 = oort.install_edge(p_or1, status="ACTIVE", cert_info=c_or1)
    e_or1b = oort.install_edge(p_or1b, status="ACTIVE", cert_info=c_or1b)
    e_or2 = oort.install_edge(p_or2, status="ACTIVE", cert_info=c_or2)
    # (a) set_edge_status -> ACTIVE oracle_fixture=True with cert_info={} AND with cert_info=None (e_or1b):
    oort.set_edge_status(e_or1, "ACTIVE", oracle_fixture=True, cert_info={})
    oort.set_edge_status(e_or1b, "ACTIVE", oracle_fixture=True, cert_info=None)
    st_or_ok = (
        (c_or1["j_slot"] in oort._revoked_slots)
        and oort.edges[e_or1]["oracle_fixture"] is True
        and oort.edges[e_or1]["cert"] == {}
        and oort._issued_certs[c_or1["j_slot"]]["consumed_by_eid"] == e_or1
        and (c_or1b["j_slot"] in oort._revoked_slots)
        and oort.edges[e_or1b]["oracle_fixture"] is True
        and oort.edges[e_or1b]["cert"] == {}
    )
    oort.set_edge_status(e_or1, "RETRACTED")
    # (b) set_edge_scope -> attach non-None oracle scope with pred_cert=None, oracle_fixture=True:
    sc_or2 = oort.install_edge(
        {"child_rid": oort.edges[e_or2]["support_rid"], "parent_rids": (or_z,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()},
        status="ACTIVE", oracle_fixture=True, role="scope_selector",
    )
    oort.set_edge_scope(e_or2, sc_or2, pred_cert=None, oracle_fixture=True)
    sc_or_ok = (
        (c_or2["j_slot"] in oort._revoked_slots)
        and oort.edges[e_or2]["oracle_fixture"] is True
        and oort.edges[e_or2]["scope_eid"] == sc_or2
        and oort.edges[e_or2]["cert"] == {}
    )
    sub13["oracle_transition_retires_old_slot_and_clears_stale_cert"] = (
        c_or1["certified"] and c_or1b["certified"] and c_or2["certified"]
        and st_or_ok
        and (c_or1["j_slot"] in oort._revoked_slots)
        and oort.edges[e_or1]["status"] == "RETRACTED"
        and sc_or_ok
    )
    # (xlvii) GPT R24 P0-1 + Opus R24 P2 #3: Attaching a partial scope to base edge B MUST drop BOTH equiv_checked
    #         AND dep_links fusion gates on edges targeting B's support stream S_B (even though E1/E2 stay ACTIVE),
    #         so recalibrating E1/E2 afterward does NOT restore product multiplication on predict_posterior(S_B)!
    osfg = RelationalEvidenceObserver(420)
    fg_x, fg_p, fg_y, fg_z1, fg_z2, fg_z3 = (osfg.register_relation(2) for _ in range(6))
    rng_fg = random.Random(408)
    fg_s_tr = [rng_fg.randrange(2) for _ in range(420)]
    for u in range(420):
        osfg.observe(fg_x, u, u % 2, record_support=False)
        osfg.observe(fg_p, u, (u // 2) % 2, record_support=False)
        # z1 and z2 have independent 20% errors vs fg_s_tr (for equiv_checked); z3 echoes z1 (for dep_links)!
        e1_bit = fg_s_tr[u] ^ int(rng_fg.random() < 0.20)
        e2_bit = fg_s_tr[u] ^ int(rng_fg.random() < 0.20)
        osfg.observe(fg_z1, u, e1_bit, record_support=False)
        osfg.observe(fg_z2, u, e2_bit, record_support=False)
        osfg.observe(fg_z3, u, e1_bit, record_support=False)
    p_fg_b = {"child_rid": fg_y, "parent_rids": (fg_x,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()}
    e_fg_b = osfg.install_edge(p_fg_b, status="ACTIVE", oracle_fixture=True)
    sb_fg = osfg.edges[e_fg_b]["support_rid"]
    sc_fg_part = osfg.install_edge(
        {"child_rid": sb_fg, "parent_rids": (fg_p,), "cell_to_label": {(1,): 1}, "discovery_units": frozenset()},
        status="ACTIVE", oracle_fixture=True, role="scope_selector",
    )
    e_fg1 = osfg.install_edge({"child_rid": sb_fg, "parent_rids": (fg_z1,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()}, status="ACTIVE", oracle_fixture=True)
    e_fg2 = osfg.install_edge({"child_rid": sb_fg, "parent_rids": (fg_z2,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()}, status="ACTIVE", oracle_fixture=True)
    e_fg3 = osfg.install_edge({"child_rid": sb_fg, "parent_rids": (fg_z3,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()}, status="ACTIVE", oracle_fixture=True)
    r_fg_eq = osfg.certify_split_read_dependence(
        e_fg1, e_fg2, list(range(360)), lambda u, w: (fg_s_tr[u], fg_s_tr[u]), random.Random(409),
        max_pairs=180, eps_equiv=0.14, min_equiv_pairs=30,
    )
    r_fg_dep = osfg.certify_split_read_dependence(
        e_fg1, e_fg3, list(range(360)), lambda u, w: (fg_s_tr[u], fg_s_tr[u]), random.Random(410),
        max_pairs=180, eps_equiv=0.14, min_equiv_pairs=30,
    )
    pair_fg_eq, pair_fg_dep = frozenset({e_fg1, e_fg2}), frozenset({e_fg1, e_fg3})
    osfg.set_edge_calibration(e_fg1, {1: (14, 18)})  # rho = 15/20 = 0.75 (3:1 odds)
    osfg.set_edge_calibration(e_fg2, {1: (14, 18)})
    u_fg_agree = next(u for u in range(360, 420) if argmax_equivariant(osfg.direct_posterior(fg_z1, u)) == 1 and argmax_equivariant(osfg.direct_posterior(fg_z2, u)) == 1)
    pz1_fg = osfg.direct_posterior(fg_z1, u_fg_agree)[1]
    eff_fg = pz1_fg * 0.75 + (1.0 - pz1_fg) * 0.25  # 0.854*0.75 + 0.146*0.25 = 0.677
    prod_fg = (eff_fg * eff_fg) / (eff_fg * eff_fg + (1.0 - eff_fg) ** 2)  # ~0.8146
    p_sb_before = osfg.predict_posterior(sb_fg, u_fg_agree)[1]  # Multiplied via equiv_checked -> prod_fg (~0.8146)!
    frev_before = osfg._fusion_rev.get((sb_fg, 0), 0)
    # Attach partial scope to base edge B (E1, E2, E3 remain ACTIVE, but their target support stream S_B changed!):
    osfg.set_edge_scope(e_fg_b, sc_fg_part, oracle_fixture=True)
    gates_dropped_ok = (
        (pair_fg_eq not in osfg.equiv_checked)
        and (pair_fg_dep not in osfg.dep_links)
        and osfg._fusion_rev.get((sb_fg, 0), 0) > frev_before
        and osfg.edges[e_fg1]["status"] == "ACTIVE"
        and osfg.edges[e_fg2]["status"] == "ACTIVE"
        and (not osfg.edges[e_fg1]["cal_counts"])
        and (not osfg.edges[e_fg2]["cal_counts"])
    )
    # Recalibrating E1 and E2 afterward MUST NOT restore product multiplication (conservative pool -> eff_fg=0.677, NOT prod_fg=0.8146!):
    osfg.set_edge_calibration(e_fg1, {1: (14, 18)})
    osfg.set_edge_calibration(e_fg2, {1: (14, 18)})
    p_sb_after = osfg.predict_posterior(sb_fg, u_fg_agree)[1]
    rid_val_ok = True
    for bad_r_call in (
        lambda: osfg.direct_posterior(999999, 0),
        lambda: osfg.direct_posterior([], 0),  # type: ignore[arg-type]
        lambda: osfg.observe(999999, 0, 0),
        lambda: osfg.observe([], 0, 0),  # type: ignore[arg-type]
    ):
        try:
            bad_r_call()
            rid_val_ok = False
        except ValueError:
            pass
    sub13["support_stream_scope_change_drops_fusion_gates"] = (
        r_fg_eq["equiv_certified"]
        and (not r_fg_eq["dependent"])
        and r_fg_dep["dependent"]
        and abs(p_sb_before - prod_fg) < 1e-12
        and gates_dropped_ok
        and abs(p_sb_after - eff_fg) < 1e-12
        and (p_sb_before - p_sb_after) > 0.13
        and rid_val_ok
    )
    sec13_ok = all(sub13.values())
    # (14) Non-overlapping per-trigger precedence AND regime-first [4B] routing (null recovery NEVER enters C2_Full/Sc!)
    sec14_ok = (
        _classify_trigger_outcome(True, True) == "FULL"
        and _classify_trigger_outcome(False, True) == "SCOPE"
        and _classify_trigger_outcome(True, False) == "FULL"
        and _classify_trigger_outcome(False, False) is None
        and _route_4b_trigger_outcome("Null_Stationary", 200, 120, 260, True, False) == "NULL_FULL"
        and _route_4b_trigger_outcome("Null_ParentDrift", 50, 120, 260, False, True) == "NULL_SCOPE"
        and _route_4b_trigger_outcome("Null_Stationary", 200, 120, 260, True, True) == "NULL_FULL"
        and _route_4b_trigger_outcome("Local_1CellDrift_A9", 50, 120, 260, True, False) is None
        and _route_4b_trigger_outcome("Local_1CellDrift_A9", 150, 120, 260, False, True) == "C2_SCOPE"
        and _route_4b_trigger_outcome("Global_Rebirth_3Stg", 150, 120, 260, True, True) == "C2_FULL"
        and _route_4b_trigger_outcome("Global_Rebirth_3Stg", 280, 120, 260, False, True) == "C3_SCOPE"
    )
    sec_named = {
        "01_uncert_shadow": sec1_ok,
        "02_cert_wrong_map": sec2_ok,
        "03_shadow_cycle_tx": sec3_ok,
        "04_downstream_and_owner_contrast_fail_closed": sec4_ok,
        "05_supp_target_owner": sec5_ok,
        "06_stale_supp_ver": sec6_ok,
        "07_supp_and_scope_cycle": sec7_ok,
        "08_retracted_react": sec8_ok,
        "09_single_use_and_reasons": sec9_ok,
        "10_reset_incl_shadow_hop": sec10_ok,
        "11_inact_owner_scope_cyc": sec11_ok,
        "12_protected_ledger_and_transfer": sec12_ok,
        "13_upver_4cert_mut_and_split_contract": sec13_ok,
        "14_trig_prec_and_routing": sec14_ok,
    }
    failed_sec = [k for k, v in sec_named.items() if not v]
    if failed_sec:
        bad12 = [k for k, v in sub12.items() if not v]
        bad13 = [k for k, v in sub13.items() if not v]
        raise RuntimeError(f"Lifecycle/provenance security regression failed: {failed_sec} (bad12={bad12}, bad13={bad13})")

    # A9: Single-cell drift (1/4 cells flips, 4 units/cell) -> scope discovery localizes (1,1)!
    obs_a9 = RelationalEvidenceObserver(128)
    ra9, rb9, ry9 = obs_a9.register_relation(2), obs_a9.register_relation(2), obs_a9.register_relation(2)
    ab9 = [(a, b) for a in (0, 1) for b in (0, 1) for _ in range(32)]
    for u, (a, b) in enumerate(ab9):
        obs_a9.observe(ra9, u, a, record_support=False); obs_a9.observe(rb9, u, b, record_support=False)
    e_a9 = obs_a9.install_edge({"child_rid": ry9, "parent_rids": (ra9,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()}, status="ACTIVE", oracle_fixture=True)
    mon9 = [i * 32 + j for i in range(4) for j in range(4)]
    for u in mon9:
        obs_a9.advance_clock(1); obs_a9.observe(ry9, u, ab9[u][0], record_support=True, snapshot_parents=[ra9, rb9])
    obs_a9.advance_clock(100)
    for _ in range(3):
        for u in mon9:
            obs_a9.advance_clock(1)
            a, b = ab9[u]
            obs_a9.observe(ra9, u, a, record_support=False); obs_a9.observe(rb9, u, b, record_support=False)
            obs_a9.observe(ry9, u, a ^ int(a == 1 and b == 1), record_support=True, snapshot_parents=[ra9, rb9])
    sc_a9 = obs_a9.discover_support_scope(e_a9, [ra9, rb9], mon9, max_arity=2, rng_tie=random.Random(6))
    intact9 = sum(sc_a9["cell_to_label"].get(c) == 1 for c in ((0, 0), (0, 1), (1, 0))) if sc_a9 else 0
    if sc_a9 is None or sc_a9["parent_rids"] != (ra9, rb9) or sc_a9["cell_to_label"].get((1, 1)) != 0 or intact9 != 3:
        raise RuntimeError("A9 localized drift regression failed")

    # A2: Honest non-identifiability boundary (unqueried hidden subgroup -> identical transcripts, TV=0)
    tr_logs: List[List[Tuple[int, int]]] = [[], []]
    for idx_a2, name in enumerate(("comove", "decouple")):
        o2 = RelationalEvidenceObserver(100)
        ra2, ry2 = o2.register_relation(2), o2.register_relation(2)
        for u in range(100):
            o2.observe(ra2, u, 0 if u < 50 else 1, record_support=False)
        p2 = {"child_rid": ry2, "parent_rids": (ra2,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()}
        def _q2(u: int, w: int) -> int:
            v = 0 if u < 50 else (1 if u < 75 else (1 if name == "comove" else 0))
            tr_logs[idx_a2].append((u, v))
            return v
        o2.certify_predictive(p2, list(range(40)) + list(range(50, 75)), _q2, random.Random(99), max_per_block=12)
    if tr_logs[0] != tr_logs[1]:
        raise RuntimeError("A2 boundary trace check failed")

    print(f"  A1 (3rd-label K=3)   : det clean_cert={c_a1_c['certified']} missing_lbl_cert={c_a1_miss['certified']} (PASS) | 30-seed noisy5% FP={a1_noisy_fp}/30")
    print(f"  A3 (Direct+Rel odds) : 1-wrong-read P(0)={p1_a3[0]:.4f} MAP={m1_a3} | 2-reads P(0)={p2_a3[0]:.4f} MAP={m2_a3} (PASS)")
    print(f"  A4 (Silent clock)    : soft P(0) t=10:{pt10:.4f} -> t=20:{pt20:.4f} | stale_snaps_after_update={stale_left} (PASS)")
    print(f"  A5 (O(1) table mem)  : t=100..5000 instance={mems[0]} B constant (shared const table={approx_memory_bytes(_BINARY_POWER_TABLES)} B, PASS)")
    print(f"  A6 (Timed discovery) : dt=500 re-observed discovery recovered {p_a6['cell_to_label']}, errs={a6_errs} (PASS)")
    print(f"  A7 (Equivariance)    : S_2xS_2={s2_ok}/4 (err={s2_max:.1e}) | S_3xS_3={s3_ok}/36 (err={s3_max:.1e}) | tie->None={tie_ok} (PASS)")
    a8_abst_str = f"{a8_st_abst}/{a8_st_cert}" if a8_st_cert else "n/a"
    print(f"  A8 (Scope fail-close): det(seed=1337) v0={c_sc['v0_rate']} v1={c_sc['v1_rate']} OOS=16/16 In=16/16 unmapped/inact=PASS | 30-seed stoch cert={a8_st_cert}/30 abst={a8_abst_str}")
    sec_pass_str = ",".join(f"{k}=OK" for k, v in sec_named.items() if v)
    sub13_pass_str = ",".join(f"{k}=OK" for k, v in sub13.items() if v)
    print(f"  Sec (14x Lifecycle)  : {sum(sec_named.values())}/{len(sec_named)} (PASS) [{sec_pass_str}]")
    print(f"  Sec13 ({len(sub13)}x Details) : {sum(sub13.values())}/{len(sub13)} (PASS) [{sub13_pass_str}]")
    print(f"  A9 (1-cell drift)    : localized (1,1)->{sc_a9['cell_to_label'][(1,1)]}, intact={intact9}/3 from 4 units/cell (PASS)")
    print(f"  A2 (Hidden boundary) : unqueried subgroup transcript identical ({len(tr_logs[0])}q) -> HONEST TV=0 BOUNDARY")


# =============================================================================
# 3. MODULE 2: EXPERIENCE-BORN SCOPE DISCOVERY, LEVEL-3 REVISION & 2G/GIFT I
# =============================================================================

def run_module_2(seed_offset: int) -> None:
    print("\n" + "=" * 78)
    print("MODULE 2: EXPERIENCE-BORN SCOPE DISCOVERY, LEVEL-3 REVISION & 2G/GIFT I")
    print("=" * 78)

    # [2A] Zero-Peeking Experience-Born Scope Discovery in d=6 (64 raw cells, K=3; 30 seeds)
    # World 1: genuine all-6 raw feature discovery (max_arity=3, 56 disc reads) + certification of R_ctx = X0^X1^X2!
    # The ACTUAL certified World-1 edge (map, parents, earned cert counts) is transferred; on W1 failure, arm has NO R_ctx.
    # OracleScope-Ref keeps supplied R_ctx as an explicitly named oracle-scope reference (runs NO contrast test -> Sc=N/A).
    print("\n[2A] Zero-Peeking Experience-Born Scope Discovery (d=6, 64 raw cells, K=3, empirical balanced-pool WOR; 30 seeds; ± = 1 seed SE)")
    print("  Legend (per-seed counts /30): Sc=support-contrast cert passed; DepSc=scoped predictive rule deployed; True64=deployed scope matches true R_ctx on all 64 raw cells; Pr=any W2 predictive rule certified; InHO/OOS_Acc=HO acc (abst=0); OOS_Abst=OOS abstention rate; Cov=non-abstaining HO fraction; W2_Q=W2 target reads only (add W1_Q for transfer arms)")
    N_tot, B_disc_w2, eta_w2 = 384, 56, 0.05  # 320 pool + 64 unqueried-target HO (6 copies of 64 cells; B_disc=56 < 64!)
    arms = [
        "ExpBorn-Recursive",
        "NoPrior-RawOnly",
        "Raw-RoundRobin",
        "Raw-3WaySearch",
        "FrozenTransfer-NoRec",
        "OracleScope-Ref",
    ]
    for reg_name, reg_mode in [("DetFail_Y0", "det"), ("RandFail_UnifK3", "rand"), ("SameSide_96v60", "soft")]:
        st: Dict[str, Dict[str, List[float]]] = {
            a: {"sc": [], "dsc": [], "td": [], "pr": [], "hi": [], "oa": [], "oc": [], "nll": [], "cov": [], "q": []} for a in arms
        }
        w1_cert_n = w1_exact_n = 0
        w1_q_log: List[float] = []
        for seed in range(30):
            rng = random.Random(make_seed(seed_offset, "2A", reg_name, seed))
            feats = [tuple((c >> b) & 1 for b in range(6)) for c in range(64) for _ in range(6)]
            rng.shuffle(feats)
            pool_u, ho_u = list(range(320)), list(range(320, 384))
            r_ctx_true = [f[0] ^ f[1] ^ f[2] for f in feats]
            rep_64 = {feats[u]: u for u in range(N_tot)}  # One representative unit for EVERY raw 6-bit cell (all 64 cells!)

            # Base observer with crisp raw sensory attributes (3 reads -> P=0.984)
            obs_base_raw = RelationalEvidenceObserver(N_tot)
            xr_b = [obs_base_raw.register_relation(2) for _ in range(6)]
            ry_b = obs_base_raw.register_relation(3)
            for u, f in enumerate(feats):
                for bi in range(6):
                    for _ in range(3):
                        obs_base_raw.observe(xr_b[bi], u, f[bi], record_support=False)

            # REAL World 1 acquisition over ALL 6 raw features (ZERO preselection of xr[:3]!)
            obs_w1 = obs_base_raw.fork_counterfactual()
            rc_w1 = obs_w1.register_relation(2)
            w1_disc = pool_u[:56]
            for u in w1_disc:
                obs_w1.observe(rc_w1, u, depolarize_sample(rng, r_ctx_true[u], 2, 0.05), record_support=False, snapshot_parents=xr_b)
            pw1 = obs_w1.discover_predictive_relation(rc_w1, xr_b, w1_disc, max_arity=3, rng_tie=rng)
            cw1 = obs_w1.certify_predictive(pw1, pool_u[56:184], lambda u, w: depolarize_sample(rng, r_ctx_true[u], 2, 0.05), rng, max_per_block=24, assimilate=False) if pw1 else {"certified": False, "queries": 0}
            w1_q_log.append(float(len(w1_disc) + cw1["queries"]))

            e_w1_src: Optional[int] = None
            if cw1["certified"] and pw1 is not None:
                w1_cert_n += 1
                e_w1_src = obs_w1.install_edge(pw1, status="ACTIVE", cert_info=cw1)
                obs_w1.edges[e_w1_src]["cal_counts"][1] = (cw1["cert_hits"], cw1["cert_n"])
                if pw1["parent_rids"] == tuple(xr_b[:3]) and len(pw1["cell_to_label"]) == 8:
                    m_xor = sum(pw1["cell_to_label"][(a, b, c)] == (a ^ b ^ c) for a in (0, 1) for b in (0, 1) for c in (0, 1))
                    if m_xor in (0, 8):
                        w1_exact_n += 1

            # Named Oracle-scope reference observer (supplied true XOR feature)
            obs_base_oracle = obs_base_raw.fork_counterfactual()
            rc_oracle = obs_base_oracle.register_relation(2)
            e_or = obs_base_oracle.install_edge(
                {"child_rid": rc_oracle, "parent_rids": tuple(xr_b[:3]),
                 "cell_to_label": {(a, b, c): a ^ b ^ c for a in (0, 1) for b in (0, 1) for c in (0, 1)},
                 "discovery_units": frozenset()},
                status="ACTIVE", oracle_fixture=True,
            )
            obs_base_oracle.edges[e_or]["cal_counts"][1] = (20, 20)

            # Pre-draw paired World 2 noisy target reads
            y2_reads = []
            for u in range(N_tot):
                x3, in_s = feats[u][3], (r_ctx_true[u] == 1)
                if reg_mode == "det":
                    y2_reads.append(depolarize_sample(rng, (x3 + 1) if in_s else 0, 3, eta_w2))
                elif reg_mode == "rand":
                    y2_reads.append(depolarize_sample(rng, x3 + 1, 3, eta_w2) if in_s else rng.randrange(3))
                else:
                    y2_reads.append(depolarize_sample(rng, x3 + 1, 3, 0.04 if in_s else 0.40))

            for arm in arms:
                r_a = random.Random(make_seed(seed_offset, "2A_arm", reg_name, seed, arm))
                if arm == "OracleScope-Ref":
                    obs, rc_id = obs_base_oracle.fork_counterfactual(), rc_oracle
                elif arm in ("ExpBorn-Recursive", "FrozenTransfer-NoRec"):
                    # Counterfactual arm-wise W1->W2 continuation: each arm receives an exclusive monotone alpha-ledger
                    # handoff from an independent counterfactual W1 fork (arm-wise alpha accounting only; empirical
                    # balanced-pool WOR fixture without nominal fixture-level FWER or a joint bound across arms).
                    obs = obs_base_raw.fork_counterfactual()
                    if e_w1_src is not None:
                        rc_id, _ = obs.transfer_certified_edge(obs_w1.fork_counterfactual(), e_w1_src, {p: p for p in xr_b})
                    else:
                        obs.transfer_alpha_ledger(obs_w1.fork_counterfactual())
                        rc_id = None
                else:
                    obs, rc_id = obs_base_raw.fork_counterfactual(), None
                xr, ry = xr_b, ry_b
                own_cands = xr + ([rc_id] if rc_id is not None else [])
                q_used = 0

                if arm == "Raw-RoundRobin":
                    by_c = defaultdict(list)
                    for u in pool_u:
                        by_c[feats[u]].append(u)
                    ks = list(by_c.keys()); r_a.shuffle(ks)
                    disc_u = [by_c[k][0] for k in ks[:B_disc_w2]]
                elif arm == "OracleScope-Ref":
                    in_p = [u for u in pool_u if r_ctx_true[u] == 1]
                    r_a.shuffle(in_p); disc_u = in_p[:B_disc_w2]
                else:
                    disc_u = list(pool_u); r_a.shuffle(disc_u); disc_u = disc_u[:B_disc_w2]

                # Phase A (24 reads)
                for u in disc_u[:24]:
                    obs.observe(ry, u, y2_reads[u], record_support=False, snapshot_parents=own_cands)
                    q_used += 1

                sc_ok = dep_sc_ok = true_dep_sc = pr_ok = False
                if arm == "OracleScope-Ref":
                    prop_r2 = obs.discover_predictive_relation(ry, xr, disc_u[:24], max_arity=1, rng_tie=r_a)
                    if prop_r2 is not None:
                        sc_or_rid = obs.register_relation(2)
                        sc_or = {"child_rid": sc_or_rid, "parent_rids": (rc_id,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()}
                        fresh_u = [u for u in pool_u if u not in set(disc_u[:24])]
                        cp = obs.certify_predictive(prop_r2, fresh_u, lambda u, w: y2_reads[u], r_a, max_per_block=48, scope_proposal=sc_or)
                        q_used += cp["queries"]
                        if cp["certified"]:
                            sc_eid = obs.install_edge(sc_or, status="ACTIVE", oracle_fixture=True, role="scope_selector")
                            eid = obs.install_edge(prop_r2, status="ACTIVE", scope_eid=sc_eid, cert_info=cp)
                            obs.edges[eid]["cal_counts"][1] = (cp["cert_hits"], cp["cert_n"])
                            obs.edges[eid]["cal_counts"][0] = (0, 20) if reg_mode != "soft" else (12, 20)
                            pr_ok = True  # No contrast test run; scope is supplied -> Sc=N/A, DepSc=N/A(Supplied)
                elif arm == "FrozenTransfer-NoRec":
                    for u in disc_u[24:]:
                        obs.observe(ry, u, y2_reads[u], record_support=False, snapshot_parents=own_cands)
                        q_used += 1
                    p_flat = obs.discover_predictive_relation(ry, own_cands, disc_u, max_arity=2, rng_tie=r_a)
                    fresh_u = [u for u in pool_u if u not in set(disc_u)]
                    if p_flat is not None:
                        cp = obs.certify_predictive(p_flat, fresh_u, lambda u, w: y2_reads[u], r_a, max_per_block=48)
                        q_used += cp["queries"]
                        if cp["certified"]:
                            eid = obs.install_edge(p_flat, status="ACTIVE", cert_info=cp)
                            obs.edges[eid]["cal_counts"][1] = (cp["cert_hits"], cp["cert_n"])
                            pr_ok = True
                else:
                    disc_a = disc_u[:24]
                    null_a = obs._pooled_null_score(ry, disc_a)
                    prop_r2 = obs.discover_predictive_relation(ry, xr, disc_a, max_arity=1, rng_tie=r_a)
                    best_sh, best_sc = prop_r2, (prop_r2["model_score"] if prop_r2 is not None else null_a)
                    slice_pen = math.log(2 * len(own_cands))
                    for z_rid in own_cands:
                        for zv in (0, 1):
                            sm = {u for u in disc_a if argmax_equivariant(obs.predict_posterior(z_rid, u)) == zv}
                            comp = [u for u in disc_a if u not in sm]
                            if len(sm) < 6 or len(comp) < 4:
                                continue
                            cand_sh = obs.discover_predictive_relation(ry, xr, disc_a, max_arity=1, rng_tie=r_a, scope_units=sm)
                            if cand_sh is not None:
                                sc2 = cand_sh["model_score"] + obs._pooled_null_score(ry, comp) - slice_pen
                                if sc2 > best_sc + 1e-12:
                                    best_sc, best_sh = sc2, cand_sh
                    # Carry the FULL outer slice-selection footprint (all of disc_a) in prop_r2['discovery_units']!
                    prop_r2 = obs.merge_selection_footprint(best_sh, disc_a) if best_sh is not None else None

                    if prop_r2 is not None:
                        sh_eid = obs.install_edge(prop_r2, status="SHADOW")
                        for u in disc_u[24:]:
                            obs.observe(ry, u, y2_reads[u], record_support=True, snapshot_parents=own_cands)
                            q_used += 1
                        sc_arity = 3 if arm == "Raw-3WaySearch" else 1
                        sc_prop = obs.discover_support_scope(sh_eid, own_cands, disc_u[24:], max_arity=sc_arity, rng_tie=r_a)
                        fresh_u = [u for u in pool_u if u not in set(disc_u)]
                        r_a.shuffle(fresh_u)
                        if sc_prop is not None:
                            cs = obs.certify_support_contrast(sh_eid, sc_prop, fresh_u[:116], lambda u, w: y2_reads[u], r_a, max_pairs=54)
                            q_used += cs["queries"]
                            sc_ok = cs["certified"]
                            if sc_ok:
                                cp = obs.certify_predictive(prop_r2, fresh_u[116:], lambda u, w: y2_reads[u], r_a, max_per_block=48, scope_proposal=sc_prop, extra_discovery_units=cs["discovery_units"])
                                q_used += cp["queries"]
                                pr_ok = cp["certified"]
                                if pr_ok:
                                    sc_eid = obs.install_edge(sc_prop, status="ACTIVE", cert_info=cs)
                                    eid = obs.install_edge(prop_r2, status="ACTIVE", scope_eid=sc_eid, cert_info=cp)
                                    obs.edges[eid]["cal_counts"][1] = cs["v1_rate"]
                                    obs.edges[eid]["cal_counts"][0] = cs["v0_rate"]
                                    dep_sc_ok = True
                                    true_dep_sc = (
                                        len(rep_64) == 64
                                        and all(obs._cell_map_pred(sc_prop, u64) == r_ctx_true[u64] for u64 in rep_64.values())
                                    )
                            else:
                                cp = obs.certify_predictive(prop_r2, fresh_u[116:], lambda u, w: y2_reads[u], r_a, max_per_block=48)
                                q_used += cp["queries"]
                                pr_ok = cp["certified"]
                                if pr_ok:
                                    eid = obs.install_edge(prop_r2, status="ACTIVE", cert_info=cp)
                                    obs.edges[eid]["cal_counts"][1] = (cp["cert_hits"], cp["cert_n"])
                        else:
                            cp = obs.certify_predictive(prop_r2, fresh_u, lambda u, w: y2_reads[u], r_a, max_per_block=48)
                            q_used += cp["queries"]
                            pr_ok = cp["certified"]
                            if pr_ok:
                                eid = obs.install_edge(prop_r2, status="ACTIVE", cert_info=cp)
                                obs.edges[eid]["cal_counts"][1] = (cp["cert_hits"], cp["cert_n"])
                st[arm]["sc"].append(float(sc_ok)); st[arm]["dsc"].append(float(dep_sc_ok))
                st[arm]["td"].append(float(true_dep_sc)); st[arm]["pr"].append(float(pr_ok))

                # Evaluate unqueried-target HO (ho_u) with symmetric emission-distribution NLL and separated OOS metrics
                in_ok = in_n = oos_ab = oos_ac = oos_n = cov_n = 0
                nlls = []
                for u in ho_u:
                    post = obs.predict_posterior(ry, u)
                    mp = argmax_equivariant(post)
                    cov_n += int(mp is not None)
                    x3, in_s = feats[u][3], (r_ctx_true[u] == 1)
                    if in_s:
                        in_n += 1
                        in_ok += int(mp == (x3 + 1))
                        if reg_mode == "soft":
                            nlls.append(0.96 * nll_brier_multiclass(post, x3 + 1)[0] + 0.02 * sum(nll_brier_multiclass(post, c)[0] for c in range(3) if c != x3 + 1))
                        else:
                            nlls.append((1.0 - eta_w2) * nll_brier_multiclass(post, x3 + 1)[0] + (eta_w2 / 2.0) * sum(nll_brier_multiclass(post, c)[0] for c in range(3) if c != x3 + 1))
                    else:
                        oos_n += 1
                        oos_ab += int(mp is None)
                        if reg_mode == "det":
                            oos_ac += int(mp == 0)
                            nlls.append((1.0 - eta_w2) * nll_brier_multiclass(post, 0)[0] + (eta_w2 / 2.0) * sum(nll_brier_multiclass(post, c)[0] for c in (1, 2)))
                        elif reg_mode == "rand":
                            nlls.append(math.fsum(nll_brier_multiclass(post, c)[0] for c in range(3)) / 3.0)
                        else:
                            oos_ac += int(mp == (x3 + 1))
                            nlls.append(0.60 * nll_brier_multiclass(post, x3 + 1)[0] + 0.20 * sum(nll_brier_multiclass(post, c)[0] for c in range(3) if c != x3 + 1))
                st[arm]["hi"].append(in_ok / max(1, in_n))
                st[arm]["oa"].append(oos_ab / max(1, oos_n))
                st[arm]["oc"].append(oos_ac / max(1, oos_n))
                st[arm]["nll"].append(math.fsum(nlls) / len(nlls))
                st[arm]["cov"].append(cov_n / len(ho_u))
                st[arm]["q"].append(float(q_used))

        print(f"  Regime: {reg_name} (Real W1 3-of-6 XOR: Cert={w1_cert_n}/30, ExactXOR_modSym={w1_exact_n}/30, W1_Q={mean_se(w1_q_log)[0]:.1f}q; empirical balanced-pool WOR, arm-wise W1->W2 ledger)")
        for arm in arms:
            hi, his = mean_se(st[arm]["hi"]); oa, _ = mean_se(st[arm]["oa"]); oc, _ = mean_se(st[arm]["oc"])
            nl, _ = mean_se(st[arm]["nll"]); cv, _ = mean_se(st[arm]["cov"]); qq, _ = mean_se(st[arm]["q"])
            oc_str = "   N/A" if reg_mode == "rand" else f"{100*oc:5.1f}%"
            if arm == "OracleScope-Ref":
                sc_col = f"Sc=N/A DepSc=N/A(Supplied)   Pr={int(sum(st[arm]['pr'])):2d}/30"
            else:
                sc_col = f"Sc={int(sum(st[arm]['sc'])):2d} DepSc={int(sum(st[arm]['dsc'])):2d}(True64={int(sum(st[arm]['td'])):2d}) Pr={int(sum(st[arm]['pr'])):2d}/30"
            print(
                f"    {arm:21s}: {sc_col} | "
                f"InHO={100*hi:5.1f}±{100*his:3.1f}% OOS_Abst={100*oa:5.1f}% OOS_Acc={oc_str} | NLL={nl:.3f} Cov={100*cv:4.1f}% W2_Q={qq:5.1f}"
            )

    # [2B] Misaligned-Past Honest Expected Loss (IDENTICAL b_d=24 & SHARED target noise reads, empirical balanced-pool WOR, 30 seeds)
    print("\n[2B] Misaligned-Past Control (Identical b_d=24 & Paired Reads, empirical balanced-pool WOR: Irrelevant R_ctx in pool, 30 seeds)")
    for sc_name, true_scope in [("ScopeIs_X4", "x4"), ("GlobalNoScope", "global")]:
        fp_rc = fp_any_w = fp_any_no = tp_w = tp_no = 0
        qw, qwo = [], []
        for seed in range(30):
            rng = random.Random(make_seed(seed_offset, "2B", sc_name, seed))
            feats = [tuple((c >> b) & 1 for b in range(6)) for c in range(64) for _ in range(3)]
            rng.shuffle(feats)
            y_sh = [depolarize_sample(rng, (feats[u][3] + 1) if ((feats[u][4] == 1) if true_scope == "x4" else True) else 0, 3, 0.05) for u in range(192)]
            for with_ctx in (True, False):
                ra_disc = random.Random(make_seed(seed_offset, "2B_disc", sc_name, seed))
                ra_cert = random.Random(make_seed(seed_offset, "2B_cert", sc_name, seed))
                obs = RelationalEvidenceObserver(192)
                xr = [obs.register_relation(2) for _ in range(6)]
                for u, f in enumerate(feats):
                    for bi in range(6):
                        obs.observe(xr[bi], u, f[bi], record_support=False)
                cands = list(xr)
                rc_id = None
                if with_ctx:
                    rc_id = obs.register_relation(2)
                    ec = obs.install_edge(
                        {"child_rid": rc_id, "parent_rids": tuple(xr[:3]),
                         "cell_to_label": {(a, b, c): a ^ b ^ c for a in (0, 1) for b in (0, 1) for c in (0, 1)},
                         "discovery_units": frozenset()}, status="ACTIVE", oracle_fixture=True,
                    )
                    obs.edges[ec]["cal_counts"][1] = (20, 20)
                    cands.append(rc_id)
                ry = obs.register_relation(3)
                sh = obs.install_edge({"child_rid": ry, "parent_rids": (xr[3],), "cell_to_label": {(0,): 1, (1,): 2}, "discovery_units": frozenset()}, status="SHADOW")
                b_d = 24
                for u in range(b_d):
                    obs.observe(ry, u, y_sh[u], record_support=True, snapshot_parents=cands)
                sp = obs.discover_support_scope(sh, cands, list(range(b_d)), max_arity=1, rng_tie=ra_disc)
                qt = b_d
                hit_true = 0
                if sp is not None:
                    cs = obs.certify_support_contrast(sh, sp, list(range(b_d, 192)), lambda u, w: y_sh[u], ra_cert, max_pairs=24)
                    qt += cs["queries"]
                    if cs["certified"]:
                        if true_scope == "x4" and sp["parent_rids"] == (xr[4],) and sp["cell_to_label"] == {(0,): 0, (1,): 1}:
                            hit_true = 1
                        else:
                            if with_ctx:
                                fp_any_w += 1
                                if sp["parent_rids"] == (rc_id,): fp_rc += 1
                            else:
                                fp_any_no += 1
                if with_ctx: tp_w += hit_true; qw.append(float(qt))
                else: tp_no += hit_true; qwo.append(float(qt))
        dq, dqs = paired_diff_se(qw, qwo)
        print(f"  {sc_name:15s}: WrongPartCert(w/no)={fp_any_w:2d}/{fp_any_no:2d} (R_ctx={fp_rc:2d}) | TrueX4(w/no)={tp_w:2d}/{tp_no:2d} | Q(w/no)={mean_se(qw)[0]:5.1f}/{mean_se(qwo)[0]:5.1f} (diff={dq:+.1f}±{dqs:.1f}q)")

    # [2C] Level-3 Scope Revision via S_{R_scope} (Bound predictive re-cert + SUPERSEDED + Count-Matched Fixed baseline, empirical balanced-pool WOR!)
    print("\n[2C] Level-3 Scope Revision via S_{R_scope} (Bound Predictive Re-Cert + Count-Matched Fixed Baseline, empirical balanced-pool WOR, 30 seeds)")
    print("  Legend: ScopePolicySuccess = (correct label in true scope OR abstention outside true scope) / all 64 HO units (credits OOS abstention; NOT raw label accuracy); Fixed24 = supplied-R_ctx-partition baseline on the same first 24 monitoring units; FixedCountMatched = supplied-R_ctx-partition baseline on prefix [0..Q) matching total adaptive read count Q (not exact queried indices); ± = 1 seed SE")
    for s_name, s_mode in [("Flip_1minusRctx", "flip"), ("Switch_To_X4", "x4"), ("Null_StationaryScope", "null")]:
        det_c = rev_c = 0
        ho_f, b24_f, bmq_f, q_l3 = [], [], [], []
        for seed in range(30):
            rng = random.Random(make_seed(seed_offset, "2C", s_name, seed))
            feats = [tuple((c >> b) & 1 for b in range(6)) for c in range(64) for _ in range(4)]
            rng.shuffle(feats)
            obs = RelationalEvidenceObserver(256)
            xr = [obs.register_relation(2) for _ in range(6)]
            for u, f in enumerate(feats):
                for bi in range(6):
                    obs.observe(xr[bi], u, f[bi], record_support=False)
            rc_id = obs.register_relation(2)
            ec = obs.install_edge(
                {"child_rid": rc_id, "parent_rids": tuple(xr[:3]),
                 "cell_to_label": {(a, b, c): a ^ b ^ c for a in (0, 1) for b in (0, 1) for c in (0, 1)},
                 "discovery_units": frozenset()}, status="ACTIVE", oracle_fixture=True,
            )
            obs.edges[ec]["cal_counts"][1] = (20, 20)
            ry = obs.register_relation(3)
            r2_e = obs.install_edge({"child_rid": ry, "parent_rids": (xr[3],), "cell_to_label": {(0,): 1, (1,): 2}, "discovery_units": frozenset()}, status="ACTIVE", oracle_fixture=True)
            # Oracle-initialized binary support predictor (valid for 2-sided 0.95 vs 0.05 regime where S_{R2} = R_ctx);
            # learned replacements certified via certify_support_contrast below deploy with role='scope_selector'.
            sc_e1 = obs.install_edge({"child_rid": obs.edges[r2_e]["support_rid"], "parent_rids": (rc_id,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()}, status="ACTIVE", oracle_fixture=True)
            obs.set_edge_scope(r2_e, sc_e1, new_cal_counts={1: (16, 16), 0: (0, 16)}, oracle_fixture=True)
            obs.edges[sc_e1]["cal_counts"][1] = (16, 16)

            obs.advance_clock(120)
            for u, f in enumerate(feats):
                for bi in range(6):
                    obs.observe(xr[bi], u, f[bi], record_support=False)
            def _in2(u: int) -> bool:
                rc = feats[u][0] ^ feats[u][1] ^ feats[u][2]
                return (rc == 1) if s_mode == "null" else ((rc == 0) if s_mode == "flip" else (feats[u][4] == 1))
            y2_p = [depolarize_sample(rng, (feats[u][3] + 1) if _in2(u) else 0, 3, 0.05) for u in range(256)]
            cands = xr + [rc_id]
            q_p2 = 24
            for u in range(24):
                obs.advance_clock(1)
                obs.observe(ry, u, y2_p[u], record_support=True, update_calibration=False, update_monitor=True, snapshot_parents=cands)
            l3_blk = obs.edges[sc_e1]["block_tracks"].get(1)
            p_l3 = l3_blk.predictive_next_obs_at(0, obs.phys_clock, 0)[1] if l3_blk else 1.0
            if p_l3 < 0.68:
                det_c += 1
                new_sc = obs.discover_support_scope(r2_e, cands, list(range(24)), max_arity=1, rng_tie=rng)
                if new_sc is not None:
                    cs2 = obs.certify_support_contrast(r2_e, new_sc, list(range(24, 108)), lambda u, w: y2_p[u], rng, max_pairs=24)
                    q_p2 += cs2["queries"]
                    if cs2["certified"]:
                        cp2 = obs.certify_predictive(obs.edges[r2_e], list(range(108, 192)), lambda u, w: y2_p[u], rng, max_per_block=28, scope_proposal=new_sc, extra_discovery_units=cs2["discovery_units"], assimilate=False)
                        q_p2 += cp2["queries"]
                        if cp2["certified"]:
                            n_eid = obs.install_edge(new_sc, status="ACTIVE", cert_info=cs2)
                            obs.set_edge_scope(r2_e, n_eid, pred_cert=cp2, new_cal_counts={1: cs2["v1_rate"], 0: cs2["v0_rate"]})
                            obs.set_edge_status(sc_e1, "SUPERSEDED")
                            rev_c += 1
            q_l3.append(float(q_p2))
            ok_2c = 0
            for u in range(192, 256):
                mp = argmax_equivariant(obs.predict_posterior(ry, u))
                ok_2c += int(mp == (feats[u][3] + 1)) if _in2(u) else int(mp is None)
            ho_f.append(ok_2c / 64.0)

            # Fixed-Rctx-Part baselines: Fixed24 (first 24) and FixedCountMatched (first q_p2 reads — count-matched, NOT same indices!)
            for b_q, b_list in ((24, b24_f), (min(192, q_p2), bmq_f)):
                c_rc = {0: [0, 0], 1: [0, 0]}
                for u in range(b_q):
                    rc = feats[u][0] ^ feats[u][1] ^ feats[u][2]
                    c_rc[rc][0] += int(y2_p[u] == (feats[u][3] + 1)); c_rc[rc][1] += 1
                b_ok = 0
                for u in range(192, 256):
                    rc = feats[u][0] ^ feats[u][1] ^ feats[u][2]
                    rate = c_rc[rc][0] / max(1, c_rc[rc][1])
                    mp_b = (feats[u][3] + 1) if rate > 0.65 else None
                    b_ok += int(mp_b == (feats[u][3] + 1)) if _in2(u) else int(mp_b is None)
                b_list.append(b_ok / 64.0)
        hf, hfs = mean_se(ho_f); b24, _ = mean_se(b24_f); bmq, bmqs = mean_se(bmq_f)
        print(f"  {s_name:21s}: L3_Trig={det_c:2d}/30 | CertNewSc+Pred={rev_c:2d}/30 (Q={mean_se(q_l3)[0]:4.1f}) | ScopePolicySuccess={100*hf:5.1f}±{100*hfs:3.1f}% (Fixed24={100*b24:5.1f}%, FixedCountMatched={100*bmq:5.1f}±{100*bmqs:3.1f}%)")

    # [2D] 2G Noisy 3-Node Fixture (i.i.d. superpop g_u ~ Unif{0,1,2}, eta=0.09) + Honest Split Surrogates & Gift I/A2 Walls
    # 0..23: pre-change monitored cohort (3 pre-change reads of old a_tr); 24..83: fresh post-change validation cohort (ZERO
    # pre-change reads, so old reads cannot separate groups); 84..143: locked fresh HO. Regime-specific IUT null witnesses:
    #   - TrueDecouple_2A (K=2): groups 0 (new_a=1,new_y=0) & 2 (new_a=1,new_y=1) share identical fresh parent-read laws
    #     with equal prior weight 1/3 (and group 1 has new_y=0), so P(Y_obs=1 | F_{s-1}, u in B_1) <= 1/2 a.s. (witness B_1).
    #   - ThirdLabel_A1_K3 (K=3): latent new_y in {1,2} is NEVER 0, so fresh ternary read hits 0 with prob eta/2=0.045 < 1/2
    #     a.s. on B_0 (witness B_0; B_1 is NOT null here because both groups 0 and 2 have new_y=1).
    print("\n[2D] 2G Noisy 3-Node Fixture (i.i.d. superpop, fresh post-change val, eta=0.09) vs 0Tol-FlipStop / RelContrast-S52Surr (30 seeds)")
    eta_2g = 0.09
    for sc_2g in ("NoisyCascade_3rChk", "NoisyCascade_1rChk", "TrueDecouple_2A", "ThirdLabel_A1_K3"):
        s53_a, s53_h, s53_ab, s53_q = [], [], [], []
        s52_a, s52_h, s52_ab, s52_q = [], [], [], []
        base_lbl = "0Tol-FlipStop" if "Cascade" in sc_2g else "RelContrast-S52Surr"
        for seed in range(30):
            rng = random.Random(make_seed(seed_offset, "2D", sc_2g, seed))
            K_y = 3 if sc_2g == "ThirdLabel_A1_K3" else 2
            N_2d = 144  # 0..23 pre-change monitored, 24..83 fresh post-change val (0 pre-change reads), 84..143 locked HO
            grp = [rng.randrange(3) for _ in range(N_2d)]
            a_tr = [0 if g != 2 else 1 for g in grp]
            obs = RelationalEvidenceObserver(N_2d)
            ra, rm, ry = obs.register_relation(2), obs.register_relation(2), obs.register_relation(K_y)
            for u in range(24):
                for _ in range(3):
                    obs.observe(ra, u, a_tr[u], record_support=False)
            e1 = obs.install_edge({"child_rid": rm, "parent_rids": (ra,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()}, status="ACTIVE", oracle_fixture=True)
            e2 = obs.install_edge({"child_rid": ry, "parent_rids": (rm,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()}, status="ACTIVE", oracle_fixture=True)
            obs.edges[e1]["cal_counts"][1] = (18, 18); obs.edges[e2]["cal_counts"][1] = (18, 18)

            obs.advance_clock(60)
            n_r = 1 if sc_2g == "NoisyCascade_1rChk" else 3
            new_a, new_y = list(a_tr), list(a_tr)
            if sc_2g == "TrueDecouple_2A":
                for u in range(N_2d):
                    if grp[u] == 0: new_a[u] = 1
            elif sc_2g == "ThirdLabel_A1_K3":
                for u in range(N_2d):
                    if grp[u] == 0: new_a[u] = 1; new_y[u] = 1
                    elif grp[u] == 1: new_y[u] = 2

            # Sense noisy post-change ra identically for S53 and surrogate (0..23 pre-change cohort; 24..143 fresh post-change units)
            sensed_a_ho: Dict[int, Optional[int]] = {}
            flips_0 = 0
            for u in range(24):
                obs.advance_clock(1)
                reads = [depolarize_sample(rng, new_a[u], 2, eta_2g) for _ in range(n_r)]
                for y_ra in reads:
                    obs.observe(ra, u, y_ra, record_support=False)
                flips_0 += int((1 if sum(reads) > n_r / 2 else 0) != a_tr[u])
            for u in range(24, N_2d):
                reads_u = [depolarize_sample(rng, new_a[u], 2, eta_2g) for _ in range(3)]
                for y_ra in reads_u:
                    obs.observe(ra, u, y_ra, record_support=False)
                sensed_a_ho[u] = 1 if sum(reads_u) > 1 else 0

            if "Cascade" in sc_2g:
                act52 = (flips_0 == 0)
                q52_u = 0  # Zero-tolerance sensed-flip stop uses 0 target reads (parent check only)
                q53_u = 12
                for u in range(12):
                    obs.observe(ry, u, depolarize_sample(rng, new_y[u], K_y, eta_2g), record_support=True, update_calibration=False, update_monitor=True, snapshot_parents=[rm])
                act53 = True
                if obs.edges[e2]["block_tracks"][1].predictive_next_obs_at(0, obs.phys_clock, 0)[1] < 0.65:
                    rf_2d = obs.certify_failure_retraction(e2, list(range(24, 48)), lambda u, w: depolarize_sample(rng, new_y[u], K_y, eta_2g), rng, max_queries=12)
                    q53_u += rf_2d["queries"]
                    if rf_2d["retracted"]:
                        obs.set_edge_status(e2, "RETRACTED"); act53 = False
            else:
                # Fresh post-change units 24..83 have ZERO pre-change reads -> exact conditional null in F_{s-1}!
                cr = obs.certify_predictive(
                    {"child_rid": ry, "parent_rids": (rm,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()},
                    list(range(24, 84)), lambda u, w: depolarize_sample(rng, new_y[u], K_y, eta_2g),
                    rng, max_per_block=24, assimilate=False,
                )
                q53_u = cr["queries"]
                act53 = cr["certified"]
                if act53:
                    obs.set_edge_status(e2, "ACTIVE", cert_info=cr)
                    obs.edges[e2]["cal_counts"][1] = (cr["cert_hits"], cr["cert_n"])
                else:
                    obs.set_edge_status(e2, "SUSPENDED")
                # Surrogate moved-vs-control relative contrast (supplied fixture group membership grp==0 vs grp==1 on 24..83)
                moved_u = [u for u in range(24, 84) if grp[u] == 0]
                ctrl_u = [u for u in range(24, 84) if grp[u] == 1]
                log_e52, log_ev52, log_thr40, q52_u = [0.0] * len(BET_LAMBDAS), 0.0, math.log(40.0), 0
                for um, uc in zip(moved_u[:18], ctrl_u[:18]):
                    ym = depolarize_sample(rng, new_y[um], K_y, eta_2g)
                    yc = depolarize_sample(rng, new_y[uc], K_y, eta_2g)
                    q52_u += 2
                    log_ev52 = _eproc_step_log(log_e52, float(int(ym == 1) - int(yc == 1)))
                    if log_ev52 >= log_thr40:
                        break
                act52 = (log_ev52 >= log_thr40)

            s53_a.append(float(act53)); s52_a.append(float(act52))
            s53_q.append(float(q53_u)); s52_q.append(float(q52_u))
            preds53 = [argmax_equivariant(obs.predict_posterior(ry, u)) for u in range(84, N_2d)]
            preds52 = [(sensed_a_ho[u] if act52 else None) for u in range(84, N_2d)]
            s53_h.append(sum(int(p == new_y[u]) for p, u in zip(preds53, range(84, N_2d))) / float(N_2d - 84))
            s53_ab.append(sum(int(p is None) for p in preds53) / float(N_2d - 84))
            s52_h.append(sum(int(p == new_y[u]) for p, u in zip(preds52, range(84, N_2d))) / float(N_2d - 84))
            s52_ab.append(sum(int(p is None) for p in preds52) / float(N_2d - 84))
        print(
            f"  {sc_2g:20s}: S53 Act={int(sum(s53_a)):2d}/30 Acc={100*mean_se(s53_h)[0]:5.1f}% Abst={100*mean_se(s53_ab)[0]:5.1f}% Qy={mean_se(s53_q)[0]:4.1f} | "
            f"{base_lbl:19s} Act={int(sum(s52_a)):2d}/30 Acc={100*mean_se(s52_h)[0]:5.1f}% Abst={100*mean_se(s52_ab)[0]:5.1f}% Qy={mean_se(s52_q)[0]:4.1f}"
        )

    # Gift I Unindexed 1/48 exception: paired alarm TPR - FPR vs TV bound q*delta/N (1,000 seeds)
    tpr_g1 = fpr_g1 = 0
    N_g1, q_g1, eta_g1_e = 48, 8, 0.05
    for seed in range(1000):
        rng_g = random.Random(make_seed(seed_offset, "2D_g1", seed))
        ex_u = rng_g.randrange(N_g1)
        qs = rng_g.sample(range(N_g1), q_g1)
        flips = [rng_g.random() < eta_g1_e for _ in range(q_g1)]
        alarm_w0 = any(flips[i] for i in range(q_g1))
        alarm_w1 = any((int(qs[i] == ex_u) ^ int(flips[i])) == 1 for i in range(q_g1))
        fpr_g1 += int(alarm_w0); tpr_g1 += int(alarm_w1)
    a2_sw = []
    for p_ex in (0.0, 0.25, 0.5, 1.0):
        no_cert = 0
        for seed in range(30):
            rng = random.Random(make_seed(seed_offset, "2D_a2", p_ex, seed))
            o = RelationalEvidenceObserver(80)
            ra, ry = o.register_relation(2), o.register_relation(2)
            for u in range(80): o.observe(ra, u, 0 if u < 40 else 1, record_support=False)
            pool_e = list(range(40)) + list(range(40, 60)) + list(range(60, 60 + int(round(20 * p_ex))))
            p = {"child_rid": ry, "parent_rids": (ra,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()}
            no_cert += int(not o.certify_predictive(p, pool_e, lambda u, w: depolarize_sample(rng, 0 if (u < 40 or u >= 60) else 1, 2, 0.05), rng, max_per_block=18, assimilate=False)["certified"])
        a2_sw.append(f"pH={p_ex:.2f}:noCert={no_cert}/30")
    print(f"  Gift I Unindexed 1/{N_g1} (q={q_g1}, eta=.05, 1k): TPR={100*tpr_g1/1000:.1f}% FPR={100*fpr_g1/1000:.1f}% | emp_gap={100*(tpr_g1-fpr_g1)/1000:.1f}%, pop_TV_bound={100*q_g1*(1-2*eta_g1_e)/N_g1:.1f}% (HONEST WALL)")
    print(f"  A2 Hidden-Subgroup Exposure Sweep (empirical balanced-pool WOR): {' | '.join(a2_sw)}")


# =============================================================================
# 4. MODULE 3: CALIBRATED FUSION (A3), SPLIT-READ DEPENDENCE (106.101) & GIFT II
# =============================================================================

def run_module_3(seed_offset: int) -> None:
    print("\n" + "=" * 78)
    print("MODULE 3: CALIBRATED EVIDENCE FUSION (A3), SPLIT-READ DEPENDENCE & GIFT II")
    print("=" * 78)

    # [3A] Direct + Single Relation across Exception Prevalence Sweep (0%, 5%, 15%, 30%)
    print("\n[3A] Direct + Single Relation (A3) across Exception Prevalence Sweep (eta_dir=0.09, 30 seeds)")
    eta_dir = 0.09
    for k_reads in (1, 2):
        print(f"  Direct reads per test unit k={k_reads}:")
        for exc_rate in (0.0, 0.05, 0.15, 0.30):
            ra_m = {m: [] for m in ("ObsAgree-Fusion", "Hard-Direct-First", "Relation-Only")}
            rn_m = {m: [] for m in ("ObsAgree-Fusion", "Hard-Direct-First", "Relation-Only")}
            for seed in range(30):
                rng = random.Random(make_seed(seed_offset, "3A", k_reads, exc_rate, seed))
                obs = RelationalEvidenceObserver(140)
                rx, ry = obs.register_relation(2), obs.register_relation(2)
                for u in range(140):
                    for _ in range(3):
                        obs.observe(rx, u, u % 2, record_support=False)
                y_tr = [(u % 2) ^ (1 if rng.random() < exc_rate else 0) for u in range(140)]
                eid = obs.install_edge(
                    {"child_rid": ry, "parent_rids": (rx,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()},
                    status="ACTIVE", oracle_fixture=True,
                )
                for u in range(40):
                    obs.observe(ry, u, depolarize_sample(rng, y_tr[u], 2, eta_dir), record_support=True, update_calibration=True)
                for u in range(40, 140):
                    for _ in range(k_reads):
                        obs.observe(ry, u, depolarize_sample(rng, y_tr[u], 2, eta_dir), record_support=False)
                for mode in ("ObsAgree-Fusion", "Hard-Direct-First", "Relation-Only"):
                    accs, nlls = [], []
                    for u in range(40, 140):
                        rng_tu = random.Random(make_seed(seed_offset, "3A_tie", k_reads, exc_rate, seed, u))
                        p = (
                            obs.predict_posterior(ry, u, fusion_mode="guarded_equiv") if mode == "ObsAgree-Fusion"
                            else (obs.predict_posterior(ry, u, fusion_mode="direct_first") if mode == "Hard-Direct-First"
                                  else obs._eval_edge_soft_dist(obs.edges[eid], u)[0])
                        )
                        accs.append(float(argmax_equivariant(p, rng_tie=rng_tu) == y_tr[u]))
                        nlls.append(nll_brier_multiclass(p, y_tr[u])[0])
                    ra_m[mode].append(math.fsum(accs) / 100.0)
                    rn_m[mode].append(math.fsum(nlls) / 100.0)
            da, das = paired_diff_se(ra_m["ObsAgree-Fusion"], ra_m["Hard-Direct-First"])
            print(
                f"    exc={100*exc_rate:4.0f}%: ObsAgreeFusion Acc={100*mean_se(ra_m['ObsAgree-Fusion'])[0]:5.1f}% NLL={mean_se(rn_m['ObsAgree-Fusion'])[0]:.3f} | "
                f"Direct1st Acc={100*mean_se(ra_m['Hard-Direct-First'])[0]:5.1f}% NLL={mean_se(rn_m['Hard-Direct-First'])[0]:.3f} | "
                f"RelOnly={100*mean_se(ra_m['Relation-Only'])[0]:5.1f}% | diff={100*da:+5.1f}±{100*das:3.1f}%p"
            )

    # [3B] Blinded-Pair Equivalence-Gated Error-Dependence Discovery (106.101 + Thm 53.3(a)-(b))
    print("\n[3B] Error-Dependence & Equivalence-Gated Fusion (Blinded IID Pairs, require_full_resolution=True, eps_eq=0.14, 30 seeds; ± = 1 seed SE)")
    a_acc, eta_3b = 0.80, 0.05
    for reg_3b in ("IndependentErrors", "SharedErrors_Echo", "ShortcutAncestry", "WeakPartial_30pct"):
        prov_veto = stat_dep = eq_cert = eff_gate_open = skip_tot = 0
        q_sp_l = []
        met = {m: {"acc": [], "nll": [], "brier": []} for m in ("Prov+EquivPool", "Naive-Product", "Conservative-Pool", "Known-Joint-Oracle")}
        for seed in range(30):
            rng = random.Random(make_seed(seed_offset, "3B", reg_3b, seed))
            N_3b = 520  # 0..59 cal, 60..419 BLINDED split-read pairs (180 pairs), 420..519 HO
            y_tr = [rng.randrange(2) for _ in range(N_3b)]
            e1_err = [rng.random() >= a_acc for _ in range(N_3b)]
            if reg_3b == "IndependentErrors":
                e2_err = [rng.random() >= a_acc for _ in range(N_3b)]
            elif reg_3b in ("SharedErrors_Echo", "ShortcutAncestry"):
                e2_err = list(e1_err)
            else:
                e2_err = [e1_err[u] if rng.random() < 0.30 else (rng.random() >= a_acc) for u in range(N_3b)]
            x1_v = [y_tr[u] ^ int(e1_err[u]) for u in range(N_3b)]
            x2_v = [y_tr[u] ^ int(e2_err[u]) for u in range(N_3b)]

            obs = RelationalEvidenceObserver(N_3b)
            rx1, rx2, ry = obs.register_relation(2), obs.register_relation(2), obs.register_relation(2)

            def _rev_parents(u: int, w: int = 0) -> None:
                for _ in range(3):
                    obs.observe(rx1, u, x1_v[u], w=w, record_support=False)
                    if reg_3b != "ShortcutAncestry":
                        obs.observe(rx2, u, x2_v[u], w=w, record_support=False)

            # Observe parents ONLY on cal (0..59) and HO (420..519); 60..419 remain BLINDED until pair-locked!
            for u in list(range(60)) + list(range(420, 520)):
                _rev_parents(u)
            if reg_3b == "ShortcutAncestry":
                em = obs.install_edge(
                    {"child_rid": rx2, "parent_rids": (rx1,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()},
                    status="ACTIVE", oracle_fixture=True,
                )
                obs.edges[em]["cal_counts"][1] = (40, 40)
            eid1 = obs.install_edge(
                {"child_rid": ry, "parent_rids": (rx1,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()},
                status="ACTIVE", oracle_fixture=True,
            )
            eid2 = obs.install_edge(
                {"child_rid": ry, "parent_rids": (rx2,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()},
                status="ACTIVE", oracle_fixture=True,
            )
            for u in range(60):
                obs.observe(ry, u, depolarize_sample(rng, y_tr[u], 2, eta_3b), record_support=True, update_calibration=True)

            # Provenance guard + blinded-pair split-read dependence & equivalence e-process
            pair_3b = frozenset({eid1, eid2})
            if obs.edges[eid1]["ancestors"] & obs.edges[eid2]["ancestors"]:
                prov_veto += 1
                q_sp_l.append(0.0)
            else:
                rsp = obs.certify_split_read_dependence(
                    eid1, eid2, list(range(60, 420)),
                    lambda u, w: (depolarize_sample(rng, y_tr[u], 2, eta_3b), depolarize_sample(rng, y_tr[u], 2, eta_3b)),
                    rng, max_pairs=180, reveal_parents_fn=_rev_parents, eps_equiv=0.14, min_equiv_pairs=30,
                    require_full_resolution=True,
                )
                stat_dep += int(rsp["dependent"])
                eq_cert += int(rsp["equiv_certified"])
                skip_tot += int(rsp["skipped_unresolved_pairs"])
                q_sp_l.append(float(rsp["queries"]))
            eff_open = (
                (not (obs.edges[eid1]["ancestors"] & obs.edges[eid2]["ancestors"]))
                and (pair_3b in obs.equiv_checked)
                and (pair_3b not in obs.dep_links)
            )
            eff_gate_open += int(eff_open)

            def _or_p(x1: int, x2: int) -> List[float]:
                if reg_3b == "IndependentErrors":
                    p1 = (a_acc**2 if x1 == x2 == 1 else ((1 - a_acc)**2 if x1 == x2 == 0 else a_acc * (1 - a_acc)))
                    p0 = ((1 - a_acc)**2 if x1 == x2 == 1 else (a_acc**2 if x1 == x2 == 0 else a_acc * (1 - a_acc)))
                elif reg_3b in ("SharedErrors_Echo", "ShortcutAncestry"):
                    p1 = a_acc if x1 == 1 else 1.0 - a_acc
                    p0 = 1.0 - p1
                else:
                    def _lk(yc: int) -> float:
                        o1, o2 = int(x1 == yc), int(x2 == yc)
                        return 0.30 * ((a_acc if o1 else 1 - a_acc) if o1 == o2 else 0.0) + 0.70 * (a_acc if o1 else 1 - a_acc) * (a_acc if o2 else 1 - a_acc)
                    p0, p1 = _lk(0), _lk(1)
                return [p0 / (p0 + p1), p1 / (p0 + p1)]

            for m_n, fm in [("Prov+EquivPool", "guarded_equiv"), ("Naive-Product", "naive_product"), ("Conservative-Pool", "conservative_pool"), ("Known-Joint-Oracle", "oracle")]:
                ac_l, nl_l, br_l = [], [], []
                for u in range(420, 520):
                    rng_tu = random.Random(make_seed(seed_offset, "3B_tie", reg_3b, seed, u))
                    p = _or_p(x1_v[u], x2_v[u]) if fm == "oracle" else obs.predict_posterior(ry, u, fusion_mode=fm)
                    ac_l.append(float(argmax_equivariant(p, rng_tie=rng_tu) == y_tr[u]))
                    nl, br = nll_brier_multiclass(p, y_tr[u])
                    nl_l.append(nl); br_l.append(br)
                met[m_n]["acc"].append(math.fsum(ac_l) / 100.0)
                met[m_n]["nll"].append(math.fsum(nl_l) / 100.0)
                met[m_n]["brier"].append(math.fsum(br_l) / 100.0)
        print(
            f"  Regime: {reg_3b:18s} | ProvVeto={prov_veto:2d}/30 StatDep={stat_dep:2d}/30 "
            f"EquivCert={eq_cert:2d}/30 EffGateOpen={eff_gate_open:2d}/30 SkipPairs={skip_tot} (SplitQ={mean_se(q_sp_l)[0]:5.1f})"
        )
        for m_n in ("Prov+EquivPool", "Naive-Product", "Conservative-Pool", "Known-Joint-Oracle"):
            ac, acs = mean_se(met[m_n]["acc"]); nl, nls = mean_se(met[m_n]["nll"]); br, _ = mean_se(met[m_n]["brier"])
            print(f"    {m_n:21s}: Acc={100*ac:5.1f}±{100*acs:3.1f}% | NLL={nl:.4f}±{nls:.4f} | Brier={br:.4f}")

    # Dedicated Theorem 53.3(b) Single-Read Channel Confounding Control (Blinded pairs, a=0.88, eta=0.18, 30 seeds)
    sr_fp = sp_fp = sp_eq = 0
    for seed in range(30):
        rng_c = random.Random(make_seed(seed_offset, "3B_conf", seed))
        N_c = 240  # 120 blinded pairs
        y_c = [rng_c.randrange(2) for _ in range(N_c)]
        x1_c = [y_c[u] ^ int(rng_c.random() >= 0.88) for u in range(N_c)]
        x2_c = [y_c[u] ^ int(rng_c.random() >= 0.88) for u in range(N_c)]
        oc = RelationalEvidenceObserver(N_c)
        r1c, r2c, ryc = oc.register_relation(2), oc.register_relation(2), oc.register_relation(2)
        e1c = oc.install_edge({"child_rid": ryc, "parent_rids": (r1c,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()}, status="ACTIVE", oracle_fixture=True)
        e2c = oc.install_edge({"child_rid": ryc, "parent_rids": (r2c,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()}, status="ACTIVE", oracle_fixture=True)
        oc2 = oc.fork_counterfactual()

        def _mk_rev(o_ref: RelationalEvidenceObserver) -> Callable[[int, int], None]:
            def _f(u: int, w: int = 0) -> None:
                o_ref.observe(r1c, u, x1_c[u], w=w, record_support=False)
                o_ref.observe(r2c, u, x2_c[u], w=w, record_support=False)
            return _f

        sr_fp += int(oc.certify_split_read_dependence(
            e1c, e2c, list(range(N_c)), lambda u, w: (depolarize_sample(rng_c, y_c[u], 2, 0.18), 0),
            rng_c, max_pairs=120, single_read_confounded=True, reveal_parents_fn=_mk_rev(oc),
            require_full_resolution=True,
        )["dependent"])
        r_sp = oc2.certify_split_read_dependence(
            e1c, e2c, list(range(N_c)),
            lambda u, w: (depolarize_sample(rng_c, y_c[u], 2, 0.18), depolarize_sample(rng_c, y_c[u], 2, 0.18)),
            rng_c, max_pairs=120, reveal_parents_fn=_mk_rev(oc2), eps_equiv=0.14, min_equiv_pairs=30,
            require_full_resolution=True,
        )
        sp_fp += int(r_sp["dependent"])
        sp_eq += int(r_sp["equiv_certified"])
    print(f"  Thm 53.3(b) Confounding Stress (Indep a=0.88, eta=0.18, 120p): SingleRead_AlarmUnderLatentIndep={sr_fp:2d}/30 vs SplitRead_DepFP={sp_fp:2d}/30 (SplitRead_EquivCert={sp_eq:2d}/30)")

    # [3C] Hallway Gift II Live Inquiry Experiment (5,000 live DynamicBeliefTrack trials; exact Bayes acc = (1+11/500)/2 = 51.1%!)
    print("\n[3C] Hallway Gift II Live Inquiry Experiment (5,000 live DynamicBeliefTrack trials: Full vs D1 vs D1+D2)")
    A_set = {(0, 0, 0, 0), (0, 1, 1, 1), (1, 0, 1, 1), (1, 1, 0, 1)}
    etas_g2, w_g2 = (0.10, 0.40), (1.0 / 12.0, 11.0 / 12.0)
    p_a = {
        (ab, h, i): sum(
            (etas_g2[i] ** sum(y != h for y in x)) * ((1 - etas_g2[i]) ** sum(y == h for y in x))
            for x in itertools.product((0, 1), repeat=4) if int(x in A_set) == ab
        )
        for ab in (0, 1) for h in (0, 1) for i in (0, 1)
    }
    # Verify exact Bayes identity on all 16 4-bit histories via DynamicBeliefTrack
    max_g2_err = 0.0
    for x4_chk in itertools.product((0, 1), repeat=4):
        bt_chk = DynamicBeliefTrack(2, eta_grid=etas_g2, drift_grid=(0.0,), p_reenter=0.0)
        for bit in x4_chk:
            bt_chk.observe(0, bit, 0)
        ll_c = bt_chk.dynamic_log_likelihood_at(0, 0)
        pb0 = sum(w_g2[i] * math.exp(ll_c[i][0]) for i in (0, 1))
        pb1 = sum(w_g2[i] * math.exp(ll_c[i][1]) for i in (0, 1))
        k1c = sum(x4_chk)
        ex0 = sum(w_g2[i] * ((1 - etas_g2[i]) ** (4 - k1c)) * (etas_g2[i] ** k1c) for i in (0, 1))
        ex1 = sum(w_g2[i] * ((1 - etas_g2[i]) ** k1c) * (etas_g2[i] ** (4 - k1c)) for i in (0, 1))
        max_g2_err = max(max_g2_err, abs(pb0 / (pb0 + pb1) - ex0 / (ex0 + ex1)))
    if not (max_g2_err < 1e-13):
        raise RuntimeError(f"Gift II DynamicBeliefTrack mismatch: {max_g2_err}")

    acc_full = acc_d1 = acc_d12 = 0
    d1_hits, d12_hits = [], []
    rng_g2 = random.Random(make_seed(seed_offset, "3C_gift2"))
    bt_live = DynamicBeliefTrack(2, eta_grid=etas_g2, drift_grid=(0.0,), p_reenter=0.0)
    for trial in range(5000):
        h = rng_g2.randrange(2)
        et = etas_g2[0] if rng_g2.random() < w_g2[0] else etas_g2[1]
        x4 = tuple(depolarize_sample(rng_g2, h, 2, et) for _ in range(4))
        d2 = depolarize_sample(rng_g2, 0, 2, et)
        ab = int(x4 in A_set)
        # Live DynamicBeliefTrack forward sufficient state on trial unit
        for bit in x4:
            bt_live.observe(trial, bit, 0)
        ll_t = bt_live.dynamic_log_likelihood_at(trial, 0)
        p0_f = sum(w_g2[i] * math.exp(ll_t[i][0]) for i in (0, 1))
        p1_f = sum(w_g2[i] * math.exp(ll_t[i][1]) for i in (0, 1))
        acc_full += int(argmax_equivariant([p0_f, p1_f], rng_tie=rng_g2) == h)
        # Coarsened D1 only (TV=0 -> exact tie -> 50.0%)
        p0_1 = sum(w_g2[i] * p_a[(ab, 0, i)] for i in (0, 1))
        p1_1 = sum(w_g2[i] * p_a[(ab, 1, i)] for i in (0, 1))
        h1 = int(argmax_equivariant([p0_1, p1_1], rng_tie=rng_g2) == h)
        acc_d1 += h1; d1_hits.append(float(h1))
        # Coarsened D1 + common-truth probe D2 (TV=11/500 -> exact Bayes acc = (1 + 11/500)/2 = 51.1%)
        p0_12 = sum(w_g2[i] * p_a[(ab, 0, i)] * (1 - etas_g2[i] if d2 == 0 else etas_g2[i]) for i in (0, 1))
        p1_12 = sum(w_g2[i] * p_a[(ab, 1, i)] * (1 - etas_g2[i] if d2 == 0 else etas_g2[i]) for i in (0, 1))
        h12 = int(argmax_equivariant([p0_12, p1_12], rng_tie=rng_g2) == h)
        acc_d12 += h12; d12_hits.append(float(h12))
    g2_diff, g2_se = paired_diff_se(d12_hits, d1_hits)
    print(f"  Full-Sufficient(live DynamicBeliefTrack): {fmt_rate(acc_full, 5000)} (16/16 exact err={max_g2_err:.1e})")
    print(f"  Coarsened-1Bit (D1 only)                : {fmt_rate(acc_d1, 5000)} (exact=50.0%, TV=0)")
    print(f"  Coarsened + CommonProbe (D1,D2)         : {fmt_rate(acc_d12, 5000)} (exact=51.1%, TV=11/500; paired gain={100*g2_diff:+.2f}±{100*g2_se:.2f}%p)")


# =============================================================================
# 5. MODULE 4: INTEGER-TICK STREAM, 5 CLOCK INVARIANTS, REBIRTH & GIFT III
# =============================================================================

def run_module_4(seed_offset: int) -> None:
    print("\n" + "=" * 78)
    print("MODULE 4: INTEGER-TICK STREAM, 5 CLOCK INVARIANTS, STREAM RECOVERY & GIFT III")
    print("=" * 78)

    # [4A] All 5 Clock Invariants + Long-Silence Contact Stress + Strict Integer-Tick Validation
    print("\n[4A] Five Clock Invariants, Long-Silence Contact Stress & Tick-Domain Guards (eta=0.05; dt in [0, 2^31))")
    o1 = RelationalEvidenceObserver(4); r1 = o1.register_relation(2)
    o1.observe(r1, 0, 1, ev_id=10); s1 = o1.direct_posterior(r1, 0)
    if not ((not o1.observe(r1, 0, 0, ev_id=10)) and o1.direct_posterior(r1, 0) == s1):
        raise RuntimeError("Clock Inv 1 (Replay 0-delta) failed")

    o2 = RelationalEvidenceObserver(4); r2 = o2.register_relation(2)
    o2.observe(r2, 0, 1, ev_id=1); pb = o2.direct_posterior(r2, 0)[1]
    o2.advance_clock(5000); pa = o2.direct_posterior(r2, 0)[1]
    if not (0.5 < pa < pb and o2.relations[r2].n_obs(0) == 1):
        raise RuntimeError("Clock Inv 2 (Silence decay) failed")

    sil_s = []
    for gap in (0, 64, 256, 1024, 5000):
        fa = 0; dl = []
        for seed in range(30):
            rng_i3 = random.Random(make_seed(seed_offset, "4A_i3", gap, seed))
            o = RelationalEvidenceObserver(16)
            rx, ry = o.register_relation(2), o.register_relation(2)
            for u in range(16): o.observe(rx, u, u % 2, record_support=False)
            eid = o.install_edge(
                {"child_rid": ry, "parent_rids": (rx,), "cell_to_label": {(0,): 0, (1,): 1}, "discovery_units": frozenset()},
                status="ACTIVE", oracle_fixture=True,
            )
            for t in range(16):
                o.advance_clock(1); o.observe(ry, t, depolarize_sample(rng_i3, t % 2, 2, 0.05), record_support=True)
            o.advance_clock(gap)
            blk = o.edges[eid]["block_tracks"][1]
            for ci in range(2):
                o.advance_clock(1); o.observe(rx, ci, ci % 2, record_support=False)
                bp = blk.predictive_next_obs_at(0, o.phys_clock, 0)[1]
                y_c = depolarize_sample(rng_i3, ci % 2, 2, 0.05)
                o.observe(ry, ci, y_c, record_support=True)
                if y_c == (ci % 2):
                    dl.append(blk.predictive_next_obs_at(0, o.phys_clock, 0)[1] - bp)
            fa += int(blk.predictive_next_obs_at(0, o.phys_clock, 0)[1] < 0.55)
        sil_s.append(f"gap={gap}:FA={fa}/30,dP={mean_se(dl)[0]:+.4f}")

    o4 = RelationalEvidenceObserver(4); rt1, rt2 = o4.register_relation(2), o4.register_relation(2)
    o4.observe(rt1, 0, 1, ev_id=1); p4a = o4.direct_posterior(rt1, 0)
    for k in range(20): o4.observe(rt2, 0, k % 2, ev_id=k + 1)
    if not (o4.direct_posterior(rt1, 0) == p4a):
        raise RuntimeError("Clock Inv 4 (Coupled 0-delta) failed")

    o5 = RelationalEvidenceObserver(2); r5 = o5.register_relation(2)
    for k in range(15): o5.observe(r5, 0, 0, ev_id=k + 1)
    o5.advance_clock(1000); o5.observe(r5, 0, 1, ev_id=100); o5.observe(r5, 0, 1, ev_id=101)
    p5_before_stale = o5.direct_posterior(r5, 0)
    stale_acc = o5.observe(r5, 0, 0, ev_id=5)  # Stale past ev_id MUST be rejected with 0-delta!
    p5_after_stale = o5.direct_posterior(r5, 0)
    if not ((not stale_acc) and p5_after_stale == p5_before_stale and p5_after_stale[1] > 0.90):
        raise RuntimeError("Clock Inv 5 (Stale ev_id non-resurrection & post-gap override) failed")

    # Strict tick-domain validation (advance_clock AND unobserved-track forecast APIs!)
    tick_guards_ok = True
    for bad_dt in (1.5, True, -1, 1 << MAX_TIME_BITS):
        og = RelationalEvidenceObserver(1)
        try:
            og.advance_clock(bad_dt)  # type: ignore[arg-type]
            tick_guards_ok = False
        except ValueError:
            pass
    bt_unobs = DynamicBeliefTrack(2)
    for bad_t in (1.5, True, -1):
        try:
            bt_unobs.posterior_at(0, bad_t)  # type: ignore[arg-type]
            tick_guards_ok = False
        except ValueError:
            pass
    if not tick_guards_ok:
        raise RuntimeError("Tick domain guard failed")

    om = RelationalEvidenceObserver(1); rm = om.register_relation(2)
    om.observe(rm, 0, 0); om.advance_clock(500); _ = om.direct_posterior(rm, 0); m0 = approx_memory_bytes(om)
    for _ in range(9500): om.advance_clock(1); _ = om.direct_posterior(rm, 0)
    m10 = approx_memory_bytes(om)
    if not (m0 == m10):
        raise RuntimeError(f"Memory leak across 10k ticks: {m0} -> {m10}")

    print(f"  Inv 1 (Replay 0-delta): PASS | Inv 2 (Silence decay): {pb:.4f}->{pa:.4f} PASS")
    print(f"  Inv 3 (Silence+2 confirm): {' | '.join(sil_s)}")
    print(f"  Inv 4 (Coupled 0-delta): PASS | Inv 5 (Stale ev_id reject=0-delta, P(1)={p5_after_stale[1]:.4f}): PASS | TickGuards=PASS | t=500..10k mem={m0}->{m10} B (PASS)")

    # [4B] Single Persistent Unbroken 220-Step (440-Tick) Exogenous Stream (narrowed to supplied regimes & in-scope trigger policy!)
    # ZERO harness resets, ZERO step>=32 floor, ZERO epoch signal, ZERO fresh-pool unit recycling (fail-closed pool),
    # unconditional Stage-3 world switch, bound predictive re-cert BEFORE scope activation, update_calibration=False on monitoring.
    # Disclosed recovery blind spots of this trigger policy:
    #   (1) With an active edge, full replacement is attempted only after a support-contrast pass or failure-retraction pass.
    #   (2) Once a scope is installed, both triggers monitor in-scope observations only (silent if excluded region turns predictable again).
    print("\n[4B] Persistent 220-Step (440-Tick) Exogenous Stream (supplied regimes, in-scope trigger policy, 0 harness resets, 0 fresh-pool recycling, empirical balanced-pool WOR, 30 seeds)")
    print("  Legend (counts per-seed /30): Init=Stage-1 cert; S2_ActDet=1st ACTIVE-edge trig in Stage-2 window ([60,140) 3-stg / [60,220] 2-stg; NOT repair); S3_ActDet=1st ACTIVE-edge trig in Stage-3 [140,220]; NoS2ActDet=no Stage-2 active trig (3-stg may still fire S3_ActDet); ActFTrig/ActPreT=active-edge null/pre-chg trig; ReacqT=inactive-edge reacq trig; NullUninf=ACTIVE edge returned tied/uninformative soft vote (argmax_equivariant(..., rng_tie=None) is None, tol=1e-12) at monitored in-scope null contact OR abstained on final HO (not edge deactivation); BatchDen=a fresh-batch request did not fit remaining 496-pool; C2_Full/Sc & S3_F/S=per-seed flags (non-exclusive across triggers); UnqTarget_HO=acc on all 32 HO units (abst=0); Alloc=reserved fresh units; Qy=target reads; ±=1 seed SE")
    eta_4b = 0.05
    T_STREAM = 220
    T_CHG1, T_CHG2 = 60, 140
    for st_name in ("Null_Stationary", "Null_ParentDrift", "Local_1CellDrift_A9", "HalfWorld_A_to_AXB", "Global_Rebirth_3Stg"):
        init_ok = false_trig = false_ret = null_ad_full = null_ad_sc = null_uninf_any = batch_den_cnt = reacq_cnt = 0
        det1 = no_act_det1 = cert2_full = cert2_scope = det2 = cert3_full = cert3_scope = 0
        dl1, dl2, alloc_stream_l, qy_stream_l, ho_all, ho_int, ho_brk = [], [], [], [], [], [], []
        for seed in range(30):
            rng = random.Random(make_seed(seed_offset, "4B", st_name, seed))
            # 608 entities: 144 live/cell (576 live) + 8 HO/cell (32 never-queried-target HO)
            ab = [(a, b) for a in (0, 1) for b in (0, 1) for _ in range(144)] + [(a, b) for a in (0, 1) for b in (0, 1) for _ in range(8)]
            ho_u = list(range(576, 608))
            init_d = [c * 144 + j for j in range(4) for c in range(4)]            # 16 units (4/cell)
            init_cert = [c * 144 + 4 + j for j in range(12) for c in range(4)]   # 48 units (12/cell)
            mon_u = [c * 144 + 16 + j for j in range(4) for c in range(4)]       # 16 persistent monitored units (4/cell)
            fresh_pool = [c * 144 + 20 + j for j in range(124) for c in range(4)]  # 496 strictly disjoint fresh units!
            rng.shuffle(fresh_pool)
            pool_ptr = 0
            used_fresh_ids: Set[int] = set()
            seed_batch_denied = False

            def _take_fresh(n: int) -> List[int]:
                nonlocal pool_ptr, seed_batch_denied
                out, pool_ptr, denied = _reserve_fresh_batch(fresh_pool, pool_ptr, n, used_fresh_ids)
                if denied:
                    seed_batch_denied = True
                return out

            obs = RelationalEvidenceObserver(608)
            ra, rb, ry = obs.register_relation(2), obs.register_relation(2), obs.register_relation(2)

            def _sense_ab(u_list: Sequence[int]) -> None:
                for u in u_list:
                    for _ in range(2):
                        obs.observe(ra, u, ab[u][0], record_support=False)
                        obs.observe(rb, u, ab[u][1], record_support=False)

            def _world_law(step: int, u: int) -> int:
                a, b = ab[u]
                if step < T_CHG1 or st_name in ("Null_Stationary", "Null_ParentDrift"):
                    return a
                if st_name == "Local_1CellDrift_A9":
                    return a ^ int(a == 1 and b == 1)
                if st_name == "HalfWorld_A_to_AXB":
                    return a ^ b
                return (1 - a) if step < T_CHG2 else (a ^ b)

            # Stage 1 initialization before stream start (step = 0)
            _sense_ab(range(608))
            qy_used = len(init_d)
            for u in init_d:
                obs.observe(ry, u, depolarize_sample(rng, ab[u][0], 2, eta_4b), record_support=False, snapshot_parents=[ra, rb])
            p1 = obs.discover_predictive_relation(ry, [ra, rb], init_d, max_arity=2, rng_tie=rng)
            c1 = obs.certify_predictive(p1, init_cert, lambda u, w: depolarize_sample(rng, ab[u][0], 2, eta_4b), rng, max_per_block=24) if p1 else {"certified": False, "queries": 0}
            qy_used += c1["queries"]
            act_eid: Optional[int] = None
            if c1["certified"] and p1 is not None:
                init_ok += 1
                act_eid = obs.install_edge(p1, status="ACTIVE", cert_info=c1)
                obs.edges[act_eid]["cal_counts"][1] = (c1["cert_hits"], c1["cert_n"])

            # Single persistent controller state across ALL T_STREAM=220 steps (440 physical ticks; ZERO harness resets!)
            cell_rec: Dict[Tuple[int, int], List[int]] = defaultdict(list)
            next_trig_step = 1
            seed_false_trig = seed_false_ret = seed_null_ad_full = seed_null_ad_sc = seed_null_uninf = seed_reacq_trig = False
            seed_det1_t: Optional[int] = None
            seed_c2_full = seed_c2_scope = False
            seed_det2_t: Optional[int] = None
            seed_c3_full = seed_c3_scope = False

            for step in range(1, T_STREAM + 1):
                obs.advance_clock(2)
                if st_name == "Null_ParentDrift" and step == T_CHG1:
                    for u in range(608):
                        if u % 3 == 0:
                            ab[u] = (1 - ab[u][0], ab[u][1])

                u = mon_u[(step - 1) % 16]
                _sense_ab([u])
                y_o = depolarize_sample(rng, _world_law(step, u), 2, eta_4b)
                qy_used += 1

                # Pre-commit monitoring update (update_calibration=False -> monitoring NEVER erodes cal_counts!)
                yh_cur: Optional[int] = None
                in_sc_cur = True
                if act_eid is not None and obs.edges[act_eid]["status"] == "ACTIVE":
                    se_id = obs.edges[act_eid].get("scope_eid")
                    if se_id is not None:
                        se_obj = obs.edges.get(se_id)
                        in_sc_cur = (
                            se_obj is not None
                            and se_obj["status"] == "ACTIVE"
                            and obs._cell_map_pred(se_obj, u) == 1
                        )
                    yh_cur = obs._cell_map_pred(obs.edges[act_eid], u)
                    if st_name in ("Null_Stationary", "Null_ParentDrift") and in_sc_cur:
                        if argmax_equivariant(obs._eval_edge_soft_dist(obs.edges[act_eid], u)[0], rng_tie=None) is None:
                            seed_null_uninf = True

                obs.observe(ry, u, y_o, record_support=True, update_calibration=False, update_monitor=True, snapshot_parents=[ra, rb])

                if act_eid is not None and obs.edges[act_eid]["status"] == "ACTIVE" and in_sc_cur and yh_cur is not None:
                    ck = (argmax_equivariant(obs.predict_posterior(ra, u)), argmax_equivariant(obs.predict_posterior(rb, u)))
                    if None not in ck:
                        cell_rec[ck].append(int(y_o == yh_cur))  # type: ignore[index]
                        if len(cell_rec[ck]) > 6:
                            cell_rec[ck].pop(0)  # type: ignore[index]

                had_active_edge = (act_eid is not None and obs.edges[act_eid]["status"] == "ACTIVE")
                triggered = False
                if step >= next_trig_step:
                    if not had_active_edge:
                        triggered = (step % 24 == 0)
                    else:
                        blk = obs.edges[act_eid]["block_tracks"].get(1)  # type: ignore[index]
                        p_g = blk.predictive_next_obs_at(0, obs.phys_clock, 0)[1] if (blk is not None and blk.n_obs(0) >= 6) else 1.0
                        bad_c = [ck for ck, vs in cell_rec.items() if len(vs) >= 6 and sum(vs) <= 1]
                        if p_g < 0.25 or bad_c:
                            triggered = True

                if not triggered:
                    continue

                trig_kind = _classify_4b_trigger(st_name, step, T_CHG1, T_CHG2, had_active_edge)
                if trig_kind == "INACTIVE_REACQ":
                    seed_reacq_trig = True
                elif trig_kind == "ACTIVE_PRE_OR_NULL":
                    seed_false_trig = True
                elif trig_kind == "ACTIVE_DET1" and seed_det1_t is None:
                    seed_det1_t = step - T_CHG1
                elif trig_kind == "ACTIVE_DET2" and seed_det2_t is None:
                    seed_det2_t = step - T_CHG2

                diag_u = _take_fresh(20)
                if not diag_u:
                    next_trig_step = step + 20
                    continue
                _sense_ab(diag_u)
                for du in diag_u:
                    obs.observe(ry, du, depolarize_sample(rng, _world_law(step, du), 2, eta_4b), record_support=True, update_calibration=False, update_monitor=True, snapshot_parents=[ra, rb])
                    qy_used += 1

                adapted_full = False
                adapted_scope_only = False
                if had_active_edge and act_eid is not None:
                    sc_p = obs.discover_support_scope(act_eid, [ra, rb], diag_u, max_arity=2, rng_tie=rng)
                    if sc_p is not None:
                        cb_sc = _take_fresh(48)
                        if cb_sc:
                            _sense_ab(cb_sc)
                            cs = obs.certify_support_contrast(
                                act_eid, sc_p, cb_sc,
                                lambda qu, w: depolarize_sample(rng, _world_law(step, qu), 2, eta_4b),
                                rng, max_pairs=24, assimilate=False,
                            )
                            qy_used += cs["queries"]
                            if cs["certified"]:
                                # GPT P0-1 & Opus P0-4: MUST certify predictive accuracy of existing map ON sc_p BEFORE committing scope!
                                cb_sc_pr = _take_fresh(64)
                                if cb_sc_pr:
                                    _sense_ab(cb_sc_pr)
                                    cp_sc = obs.certify_predictive(
                                        obs.edges[act_eid], cb_sc_pr,
                                        lambda qu, w: depolarize_sample(rng, _world_law(step, qu), 2, eta_4b),
                                        rng, max_per_block=24, scope_proposal=sc_p, extra_discovery_units=cs["discovery_units"], assimilate=False,
                                    )
                                    qy_used += cp_sc["queries"]
                                    if cp_sc["certified"]:
                                        old_se = obs.edges[act_eid].get("scope_eid")
                                        sc_e = obs.install_edge(sc_p, status="ACTIVE", cert_info=cs)
                                        obs.set_edge_scope(act_eid, sc_e, pred_cert=cp_sc, new_cal_counts={1: cs["v1_rate"], 0: cs["v0_rate"]})
                                        if old_se is not None:
                                            obs.set_edge_status(old_se, "SUPERSEDED")
                                        adapted_scope_only = True
                                # Separate full-replacement route on independent disjoint batch
                                p_ref = obs.discover_predictive_relation(ry, [ra, rb], diag_u, max_arity=2, rng_tie=rng)
                                if p_ref is not None:
                                    cb_pr = _take_fresh(64)
                                    if cb_pr:
                                        _sense_ab(cb_pr)
                                        cr = obs.certify_predictive(
                                            p_ref, cb_pr,
                                            lambda qu, w: depolarize_sample(rng, _world_law(step, qu), 2, eta_4b),
                                            rng, max_per_block=24, assimilate=False,
                                        )
                                        qy_used += cr["queries"]
                                        if cr["certified"]:
                                            obs.set_edge_status(act_eid, "SUPERSEDED")
                                            act_eid = obs.install_edge(p_ref, status="ACTIVE", cert_info=cr)
                                            obs.edges[act_eid]["cal_counts"][1] = (cr["cert_hits"], cr["cert_n"])
                                            adapted_full = True
                    if not (adapted_scope_only or adapted_full):
                        cb_rf = _take_fresh(24)
                        if cb_rf:
                            _sense_ab(cb_rf)
                            rf = obs.certify_failure_retraction(
                                act_eid, cb_rf,
                                lambda qu, w: depolarize_sample(rng, _world_law(step, qu), 2, eta_4b),
                                rng, max_queries=24,
                            )
                            qy_used += rf["queries"]
                            if rf["retracted"]:
                                obs.set_edge_status(act_eid, "RETRACTED")
                                if st_name in ("Null_Stationary", "Null_ParentDrift"):
                                    seed_false_ret = True
                                p_new = obs.discover_predictive_relation(ry, [ra, rb], diag_u, max_arity=2, rng_tie=rng)
                                if p_new is not None:
                                    cb_pn = _take_fresh(64)
                                    if cb_pn:
                                        _sense_ab(cb_pn)
                                        c_new = obs.certify_predictive(
                                            p_new, cb_pn,
                                            lambda qu, w: depolarize_sample(rng, _world_law(step, qu), 2, eta_4b),
                                            rng, max_per_block=24, assimilate=False,
                                        )
                                        qy_used += c_new["queries"]
                                        if c_new["certified"]:
                                            act_eid = obs.install_edge(p_new, status="ACTIVE", cert_info=c_new)
                                            obs.edges[act_eid]["cal_counts"][1] = (c_new["cert_hits"], c_new["cert_n"])
                                            adapted_full = True
                                        else:
                                            act_eid = None
                                    else:
                                        act_eid = None
                                else:
                                    act_eid = None
                else:
                    p_new = obs.discover_predictive_relation(ry, [ra, rb], diag_u, max_arity=2, rng_tie=rng)
                    if p_new is not None:
                        cb_pn = _take_fresh(64)
                        if cb_pn:
                            _sense_ab(cb_pn)
                            c_new = obs.certify_predictive(
                                p_new, cb_pn,
                                lambda qu, w: depolarize_sample(rng, _world_law(step, qu), 2, eta_4b),
                                rng, max_per_block=24, assimilate=False,
                            )
                            qy_used += c_new["queries"]
                            if c_new["certified"]:
                                act_eid = obs.install_edge(p_new, status="ACTIVE", cert_info=c_new)
                                obs.edges[act_eid]["cal_counts"][1] = (c_new["cert_hits"], c_new["cert_n"])
                                adapted_full = True

                trig_out = _classify_trigger_outcome(adapted_full, adapted_scope_only)
                if trig_out is not None:
                    cell_rec.clear()
                    next_trig_step = step + 12
                    routed = _route_4b_trigger_outcome(st_name, step, T_CHG1, T_CHG2, adapted_full, adapted_scope_only)
                    if routed == "NULL_FULL": seed_null_ad_full = True
                    elif routed == "NULL_SCOPE": seed_null_ad_sc = True
                    elif routed == "C2_FULL": seed_c2_full = True
                    elif routed == "C2_SCOPE": seed_c2_scope = True
                    elif routed == "C3_FULL": seed_c3_full = True
                    elif routed == "C3_SCOPE": seed_c3_scope = True
                else:
                    next_trig_step = step + 20

            if seed_false_trig: false_trig += 1
            if seed_false_ret: false_ret += 1
            if seed_reacq_trig: reacq_cnt += 1
            if seed_null_ad_full: null_ad_full += 1
            if seed_null_ad_sc: null_ad_sc += 1
            if seed_batch_denied: batch_den_cnt += 1
            if seed_det1_t is not None:
                det1 += 1; dl1.append(float(seed_det1_t))
            elif st_name not in ("Null_Stationary", "Null_ParentDrift"):
                no_act_det1 += 1
            if seed_c2_full: cert2_full += 1
            if seed_c2_scope: cert2_scope += 1
            if seed_det2_t is not None:
                det2 += 1; dl2.append(float(seed_det2_t))
            if seed_c3_full: cert3_full += 1
            if seed_c3_scope: cert3_scope += 1
            alloc_stream_l.append(float(pool_ptr))
            qy_stream_l.append(float(qy_used))

            # Evaluate NEVER-QUERIED-TARGET HO (576..607) honestly (even on init failure!)
            _sense_ab(ho_u)
            ok_a = ok_i = ok_b = wr_b = ab_b = ni = nb = ho_ab_cnt = 0
            for u in ho_u:
                mp = argmax_equivariant(obs.predict_posterior(ry, u))
                ho_ab_cnt += int(mp is None)
                hit = int(mp == _world_law(T_STREAM, u))
                ok_a += hit
                if ab[u] == (1, 1):
                    nb += 1
                    ok_b += hit
                    ab_b += int(mp is None)
                    wr_b += int((mp is not None) and (hit == 0))
                else:
                    ni += 1; ok_i += hit
            if st_name in ("Null_Stationary", "Null_ParentDrift") and (seed_null_uninf or (act_eid is not None and obs.edges[act_eid]["status"] == "ACTIVE" and ho_ab_cnt > 0)):
                null_uninf_any += 1
            ho_all.append(ok_a / len(ho_u)); ho_int.append(ok_i / max(1, ni))
            ho_brk.append((ok_b / max(1, nb), wr_b / max(1, nb), ab_b / max(1, nb)))

        d1s = f"{mean_se(dl1)[0]:4.1f}step" if dl1 else "   n/a"
        d2s = f"{mean_se(dl2)[0]:4.1f}step" if dl2 else "   n/a"
        al_m, qy_m = mean_se(alloc_stream_l)[0], mean_se(qy_stream_l)[0]
        if st_name in ("Null_Stationary", "Null_ParentDrift"):
            ex = f" | ActFTrig={false_trig:2d}/30 FRet={false_ret:2d}/30 ReacqT={reacq_cnt:2d} NullAd(F/S)={null_ad_full:2d}/{null_ad_sc:2d} NullUninf={null_uninf_any:2d}/30 BatchDen={batch_den_cnt:2d} Alloc={al_m:.0f} Qy={qy_m:.0f}"
        elif st_name == "Local_1CellDrift_A9":
            c11_acc = mean_se([x[0] for x in ho_brk])[0]
            c11_wr = mean_se([x[1] for x in ho_brk])[0]
            c11_ab = mean_se([x[2] for x in ho_brk])[0]
            ex = f" | ActPreT={false_trig:2d} ReacqT={reacq_cnt:2d} NoS2ActDet={no_act_det1:2d} BatchDen={batch_den_cnt:2d} Alloc={al_m:.0f} Qy={qy_m:.0f} | Intact3={100*mean_se(ho_int)[0]:5.1f}% Cell11_Acc={100*c11_acc:4.1f}% Wrong={100*c11_wr:4.1f}% Abst={100*c11_ab:4.1f}%"
        elif st_name == "Global_Rebirth_3Stg":
            ex = f" | ActPreT={false_trig:2d} ReacqT={reacq_cnt:2d} NoS2ActDet={no_act_det1:2d} S3_ActDet={det2:2d}/30(d={d2s}) S3_F/S={cert3_full:2d}/{cert3_scope:2d} BatchDen={batch_den_cnt:2d} Alloc={al_m:.0f} Qy={qy_m:.0f}"
        else:
            ex = f" | ActPreT={false_trig:2d} ReacqT={reacq_cnt:2d} NoS2ActDet={no_act_det1:2d} BatchDen={batch_den_cnt:2d} Alloc={al_m:.0f} Qy={qy_m:.0f}"
        print(
            f"  {st_name:20s}: Init={init_ok:2d}/30 S2_ActDet={det1:2d}/30(d={d1s}) C2_Full/Sc={cert2_full:2d}/{cert2_scope:2d} | "
            f"UnqTarget_HO={100*mean_se(ho_all)[0]:5.1f}±{100*mean_se(ho_all)[1]:3.1f}%{ex}"
        )

    # [4C] Hallway Gift III: Standalone N=1 Single-Entity 20-Block Fresh-Repeat Stream (eta=0.15, alpha=0.05; distinct from [1B])
    print("\n[4C] Hallway Gift III: Standalone N=1 Single-Entity 20-Block Stream (100 seeds, eta=0.15, alpha=0.05)")
    n_bl = 20
    fwer_n = 0
    b_pow = [0] * n_bl
    b_q = [[] for _ in range(n_bl)]
    for seed in range(100):
        rn = random.Random(make_seed(seed_offset, "4C_n", seed))
        ra = random.Random(make_seed(seed_offset, "4C_a", seed))
        any_fp = False
        for j in range(1, n_bl + 1):
            aj = 0.05 / (j * (j + 1)); log_thr2 = math.log(2.0 / aj)
            cap = 2 * (math.ceil(8 * math.log(1.0 / aj)) | 1)
            e0, e1 = [0.0] * len(BET_LAMBDAS), [0.0] * len(BET_LAMBDAS)
            for _ in range(cap):
                y = rn.randrange(2)
                if _eproc_step_log(e0, 1.0 if y == 0 else -1.0) >= log_thr2 or _eproc_step_log(e1, 1.0 if y == 1 else -1.0) >= log_thr2:
                    any_fp = True; break
            if any_fp: break
        fwer_n += int(any_fp)
        for j in range(1, n_bl + 1):
            aj = 0.05 / (j * (j + 1)); log_thr2 = math.log(2.0 / aj)
            cap = 2 * (math.ceil(8 * math.log(1.0 / aj)) | 1)
            tl = j % 2
            e0, e1 = [0.0] * len(BET_LAMBDAS), [0.0] * len(BET_LAMBDAS)
            got, used = None, 0
            for t in range(1, cap + 1):
                y = depolarize_sample(ra, tl, 2, 0.15); used = t
                if _eproc_step_log(e0, 1.0 if y == 0 else -1.0) >= log_thr2: got = 0; break
                if _eproc_step_log(e1, 1.0 if y == 1 else -1.0) >= log_thr2: got = 1; break
            b_pow[j - 1] += int(got == tl); b_q[j - 1].append(float(used))
    j_str = " | ".join(f"j={j}:pow={b_pow[j-1]}/100,avgQ={mean_se(b_q[j-1])[0]:.1f}(HoeffRef={math.ceil(8*math.log(j*(j+1)/0.05))|1},cap={2*(math.ceil(8*math.log(j*(j+1)/0.05))|1)})" for j in (1, 5, 10, 20))
    print(f"  Lifetime 2-Sided Null FWER (20 blocks, nominal<=5.0%): {fmt_rate(fwer_n, 100)}")
    print(f"  Alternative (eta=0.15) O(log j) scaling: {j_str}")

    # [4D] COMPASS Redline 5: SimpleWorld Resource & Pruning Ledger (BOTH Q_Y and Q_tot; no hardcoded S52 literals!)
    print("\n[4D] SimpleWorld Resource & Pruning Ledger (Honest Overhead vs Direct-Lookup, 30 seeds; ApproxObjMem = recursive sys.getsizeof, distinct from process RSS)")
    da_l, oa_l, dqy_l, oqy_l, dqt_l, oqt_l, dm_l, om_l = [], [], [], [], [], [], [], []
    for seed in range(30):
        rs = random.Random(make_seed(seed_offset, "4D_sw", seed))
        N_sw = 80  # 48 pool + 32 HO
        x_sw = [u % 2 for u in range(N_sw)]
        y_sw = [depolarize_sample(rs, x_sw[u], 2, 0.05) for u in range(N_sw)]
        c_dir = {0: [0, 0], 1: [0, 0]}
        for u in range(12): c_dir[x_sw[u]][y_sw[u]] += 1
        dqy_l.append(12.0); dqt_l.append(12.0 + 12.0 + 32.0)  # 12 target + 12 train-parent + 32 HO-parent reads
        dm_l.append(float(approx_memory_bytes(c_dir)))
        da_l.append(sum(int((1 if c_dir[x_sw[u]][1] > c_dir[x_sw[u]][0] else 0) == x_sw[u]) for u in range(48, 80)) / 32.0)

        osw = RelationalEvidenceObserver(N_sw)
        rx, ry = osw.register_relation(2), osw.register_relation(2)
        for u in range(N_sw): osw.observe(rx, u, x_sw[u], record_support=False)
        for u in range(12): osw.observe(ry, u, y_sw[u], record_support=False, snapshot_parents=[rx])
        psw = osw.discover_predictive_relation(ry, [rx], list(range(12)), rng_tie=rs)
        csw = osw.certify_predictive(psw, list(range(12, 48)), lambda u, w: y_sw[u], rs, max_per_block=18) if psw else {"certified": False, "queries": 0}
        if csw["certified"] and psw is not None:
            esw = osw.install_edge(psw, status="ACTIVE", cert_info=csw)
            osw.edges[esw]["cal_counts"][1] = (csw["cert_hits"], csw["cert_n"])
        qy = 12 + csw["queries"]
        oqy_l.append(float(qy)); oqt_l.append(float(N_sw + qy))
        om_l.append(float(approx_memory_bytes(osw)))
        oa_l.append(sum(int(argmax_equivariant(osw.predict_posterior(ry, u)) == x_sw[u]) for u in range(48, 80)) / 32.0)
    print(f"  Direct-Lookup       : Acc={100*mean_se(da_l)[0]:5.1f}% | Q_Y={mean_se(dqy_l)[0]:4.1f} Q_tot={mean_se(dqt_l)[0]:5.1f} | ApproxObjMem={mean_se(dm_l)[0]:7.0f} B")
    print(f"  Study 53 Observer   : Acc={100*mean_se(oa_l)[0]:5.1f}% | Q_Y={mean_se(oqy_l)[0]:4.1f} Q_tot={mean_se(oqt_l)[0]:5.1f} | ApproxObjMem={mean_se(om_l)[0]:7.0f} B (shared power table={approx_memory_bytes(_BINARY_POWER_TABLES)} B)")


# =============================================================================
# 6. CLI ENTRYPOINT WITH STRICT HELD-OUT RESERVATION GUARDS
# =============================================================================

def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Study 53: Discovering Support Relations")
    parser.add_argument("--seed-offset", type=int, default=None, help="DEV/custom seed offset (530000 reserved)")
    parser.add_argument("--held-out", action="store_true", help="Run ONE-SHOT frozen HELD-OUT (530000)")
    args = parser.parse_args(argv)
    if args.held_out and args.seed_offset is not None:
        print("ERROR: --held-out cannot be combined with --seed-offset.", file=sys.stderr)
        return 2
    if (not args.held_out) and args.seed_offset == HELD_OUT_OFFSET:
        print(f"ERROR: seed offset {HELD_OUT_OFFSET} is reserved for --held-out.", file=sys.stderr)
        return 2
    seed_offset = HELD_OUT_OFFSET if args.held_out else (0 if args.seed_offset is None else args.seed_offset)
    mode = "HELD-OUT" if args.held_out else ("DEV" if seed_offset == 0 else "CUSTOM")
    with open(__file__, "rb") as _fh:
        script_sha = hashlib.sha256(_fh.read()).hexdigest()

    t0 = time.perf_counter()
    print("=" * 78)
    print(f"Study 53: Discovering Support Relations (seed_offset={seed_offset}, mode={mode})")
    print(f"Provenance: sha256={script_sha} | python={sys.version.split()[0]} | argv={list(sys.argv[1:] if argv is None else argv)}")
    print("=" * 78)
    run_module_1(seed_offset)
    run_module_2(seed_offset)
    run_module_3(seed_offset)
    run_module_4(seed_offset)
    print("\n" + "=" * 78)
    print(f"Study 53 COMPLETE in {time.perf_counter() - t0:.2f}s (seed_offset={seed_offset}, mode={mode})")
    print("=" * 78)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
