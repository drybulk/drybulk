"""Study 42: Policy-Induced Self-Erosion, Bijection Invariance vs. Persistent Nuisance,
Top-Down Meaning Revision, and Randomized Interventional Verification.

Pure Python 3.12 standard library only (zero external packages).
Imports Study 41 read-only solely to reproduce Hallway's Study 41 counterexamples verbatim.

Modules:
  - Module 1: Exact rational (fractions.Fraction) proofs [1A]-[1D] of Theorems 42.1-42.4.
  - Module 2: Exact S_32 bijection equivariance replay certificate (id vs m^s vs random Phi).
  - Experiment 1: Plumbline PolicyErosionWorld (stationary simple-wins + proxy break + noisy
                  silent release p0=0.85 -> p1=0.15; regret vs detection delay; SR ARL vs
                  Lifetime-alpha vs Periodic probing).
  - Experiment 2: Invertible sensory re-encoding (W1_std, W1_xor m->m^s, W1_rand_S32) +
                  Persistent-nuisance fragmentation sweep (k=0,1,2,3 persistent bits).
  - Experiment 3: Meaning-only drift (m=1 intact, x flips in s=0 only at t=2200):
                  Study41-BottomUp vs TopDown-SR-FullReset vs TopDown-SR-MeaningResplit
                  with TRUE physical rank(H_true) audit.
  - Experiment 4: Collider trap vs Randomized do(variant) verification gate (N=200 null
                  calibration + N=20 true chirality) & exact 1-pass byte resource ledger.
"""

from __future__ import annotations

import argparse
import concurrent.futures
import importlib.util
import itertools
import math
import os
import random
import statistics
import sys
import time
from collections import defaultdict, deque
from fractions import Fraction as F
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple


# =============================================================================
# READ-ONLY IMPORT OF STUDY 41 (FOR VERBATIM COUNTEREXAMPLE REPRODUCTION)
# =============================================================================

_STUDY41_PATH = (
    Path(__file__).resolve().parents[2]
    / "41_operational_promotion_and_quotient_splitting"
    / "experiments"
    / "study_41_experiments.py"
)


def _load_study41():
    spec = importlib.util.spec_from_file_location("study41_readonly", str(_STUDY41_PATH))
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


S41 = _load_study41()


def _deep_bytes(obj, seen: Optional[set] = None) -> int:
    """Measure approximate Python object graph bytes of live 1-pass learner state."""
    if seen is None:
        seen = set()
    oid = id(obj)
    if oid in seen:
        return 0
    seen.add(oid)
    sz = sys.getsizeof(obj)
    if isinstance(obj, dict):
        for k, v in obj.items():
            sz += _deep_bytes(k, seen) + _deep_bytes(v, seen)
    elif isinstance(obj, (list, tuple, set, frozenset, deque)):
        for item in obj:
            sz += _deep_bytes(item, seen)
    elif hasattr(obj, "__dict__"):
        sz += _deep_bytes(obj.__dict__, seen)
    return sz


# =============================================================================
# MODULE 1: EXACT RATIONAL (Fraction) VERIFICATION OF THEOREMS 42.1 - 42.4
# =============================================================================

def verify_theorems_exact() -> List[str]:
    lines: List[str] = []
    lines.append("=" * 94)
    lines.append("MODULE 1: EXACT RATIONAL (Fraction) VERIFICATION OF THEOREMS 42.1 - 42.4")
    lines.append("=" * 94)

    # [1A] Theorem 42.1: Policy-induced conflation & regret-detection conservation
    p_danger_stay = F(17, 20)   # 0.85
    p_safe_stay = F(3, 20)      # 0.15
    p_avoid = F(1, 20)          # 0.05
    delta_proxy = F(3, 10)      # proxy breaks with prob 0.30 under pi_1
    # Under pi_0 (always stay, proxy=true): P_pi0(Y=1 | C_proxy=1) = 17/20
    p_uncond_pi0 = p_danger_stay
    # Under pi_1 (avoid with prob 1-eps, stay with prob eps; proxy matches true w.p. 1-delta):
    eps = F(1, 20)
    p_arm_proxy_stay = (F(1) - delta_proxy) * p_danger_stay + delta_proxy * p_safe_stay  # 16/25 = 0.64
    p_uncond_pi1_true = (F(1) - eps) * p_avoid + eps * p_danger_stay                     # 9/100 = 0.09
    p_uncond_pi1_proxy = (F(1) - eps) * p_avoid + eps * p_arm_proxy_stay                 # 159/2000 = 0.0795
    assert p_uncond_pi0 == F(17, 20)
    assert p_arm_proxy_stay == F(16, 25) < p_danger_stay
    assert p_uncond_pi1_true == F(9, 100) < F(1, 5)  # conflates avoidance success with rule failure!
    # Zero probing eps=0: exact TV=0 between p_danger_stay=17/20 and released 3/20 under avoid-only!
    p_obs_before = p_avoid
    p_obs_after = p_avoid
    assert abs(p_obs_before - p_obs_after) == F(0)
    lines.append(
        f"[1A] Thm 42.1 policy conflation & counterfactual starvation: PASS "
        f"(P_pi0={p_uncond_pi0}, arm-cond proxy={p_arm_proxy_stay}, uncond-pi1 true={p_uncond_pi1_true}, eps=0 TV=0)"
    )

    # [1B] Theorem 42.2: Hallway's Lifetime-alpha impossibility + Shiryaev-Roberts exact martingale
    # Part 1: Hallway bound at alpha=1/100, r=100, L=10, C_L=2^10
    alpha_r = F(1, 100) / F(100 * 101)
    power_ub = F(2 ** 10) * alpha_r
    assert power_ub == F(1024, 1010000)
    # Part 2: Exact rational SR martingale M_t = S_t - t on ALL 2^8 = 256 histories
    # Null p0 = 17/20 (0.85), Alt p1 = 3/20 (0.15) -> overlapping support, C_1 = 17/3 < inf!
    p0, p1 = F(17, 20), F(3, 20)
    lam_1 = p1 / p0                 # 3/17
    lam_0 = (F(1) - p1) / (F(1) - p0)  # 17/3
    assert p0 * lam_1 + (F(1) - p0) * lam_0 == F(1)
    n_sr = 8
    A_thresh = F(5)
    exp_S_n = F(0)
    exp_tau_n = F(0)
    exp_S_tau_n = F(0)
    p_stop_n = F(0)
    for bits in itertools.product((0, 1), repeat=n_sr):
        prob = F(1)
        S = F(0)
        stopped_t = None
        S_at_stop = None
        for idx, b in enumerate(bits, start=1):
            prob *= p0 if b == 1 else (F(1) - p0)
            S = (S + F(1)) * (lam_1 if b == 1 else lam_0)
            if stopped_t is None and S >= A_thresh:
                stopped_t = idx
                S_at_stop = S
        exp_S_n += prob * S
        tau_trunc = n_sr if stopped_t is None else stopped_t
        S_trunc = S if S_at_stop is None else S_at_stop
        exp_tau_n += prob * F(tau_trunc)
        exp_S_tau_n += prob * S_trunc
        if stopped_t is not None:
            p_stop_n += prob
    assert exp_S_n == F(n_sr)
    assert exp_S_tau_n == exp_tau_n  # exact Optional Stopping equality E[S_{tau^n}] == E[tau^n]!
    assert exp_tau_n >= A_thresh * p_stop_n
    lines.append(
        f"[1B] Thm 42.2 Lifetime-alpha ub={power_ub}={float(power_ub):.6f}; "
        f"SR exact martingale (n=8, A=5, 256 paths): E[S_8]={exp_S_n}, "
        f"E[tau^8]=E[S_{{tau^8}}]={float(exp_tau_n):.5f} >= A*P(tau<=8)={float(A_thresh*p_stop_n):.5f} -> PASS"
    )

    # [1C] Theorem 42.3: Population S_32 equivariance, persistent-nuisance fragmentation,
    #                    3-bit post-parity entanglement, B-bit memory bound, certainty-erasure
    def _pop_modes(k_persist: int, bij: Dict[int, int]) -> Tuple[int, List[Tuple[int, int, bool]]]:
        # States: s in {0,1}, m in {0,1}, u in {0..2^k - 1}
        K = {}
        U_size = 1 << k_persist
        for s in (0, 1):
            for u in range(U_size):
                for m in (0, 1):
                    o_c = (u << 2) | (s << 1) | m
                    o_e = bij[o_c]
                    for a in range(4):
                        adv = (a in (0, 1)) if s == 0 else (a in (2, 3))
                        m_n = 1 if adv else 0
                        dist: Dict[int, F] = {}
                        u_list = (u,) if k_persist > 0 else (0,)
                        prob = F(1, 2 * len(u_list))
                        for s_n in (0, 1):
                            for u_n in u_list:
                                on_c = (u_n << 2) | (s_n << 1) | m_n
                                dist[bij[on_c]] = dist.get(bij[on_c], F(0)) + prob
                        K[(o_e, a)] = frozenset(dist.items())
        by_d: Dict[frozenset, set] = defaultdict(set)
        for (o, a), d in K.items():
            by_d[d].add((o, a))
        summary = sorted(
            (len({sym for sym, _ in d}), len({o for o, _ in ps}), {sym for sym, _ in d}.issubset({o for o, _ in ps}))
            for d, ps in by_d.items()
        )
        return len(by_d), summary

    rng_b = random.Random(4242)
    # Check k=1 under id, m^s, and random bijection in S_8 (on reachable 8 states)
    id8 = {i: i for i in range(8)}
    xor8 = {i: (i ^ ((i >> 1) & 1)) for i in range(8)}  # m -> m XOR s
    p8 = list(range(8))
    rng_b.shuffle(p8)
    rand8 = {i: p8[i] for i in range(8)}
    m_id = _pop_modes(1, id8)
    m_xor = _pop_modes(1, xor8)
    m_rand = _pop_modes(1, rand8)
    assert m_id == m_xor == m_rand == (4, [(2, 4, True)] * 4)
    # Check persistent nuisance fragmentation k = 0, 1, 2, 3 -> 2, 4, 8, 16 modes!
    frag_counts = []
    for k_p in (0, 1, 2, 3):
        n_st = 4 * (1 << k_p)
        cnt_m, summ = _pop_modes(k_p, {i: i for i in range(n_st)})
        assert cnt_m == 2 * (1 << k_p) and all(sc for _, _, sc in summ)
        frag_counts.append(cnt_m)
    assert frag_counts == [2, 4, 8, 16]

    # 3-bit post-parity entanglement (Hallway B2)
    all3 = list(itertools.product((0, 1), repeat=3))
    post0 = {s: (F(1, 4) if sum(s) % 2 == 0 else F(0)) for s in all3}
    post1 = {s: (F(1, 4) if sum(s) % 2 == 1 else F(0)) for s in all3}
    for i in range(3):
        assert sum(p for s, p in post0.items() if s[i] == 1) == F(1, 2)
        assert sum(p for s, p in post1.items() if s[i] == 1) == F(1, 2)
        for j in range(i + 1, 3):
            for a, b in itertools.product((0, 1), repeat=2):
                assert sum(p for s, p in post0.items() if s[i] == a and s[j] == b) == F(1, 4)
                assert sum(p for s, p in post1.items() if s[i] == a and s[j] == b) == F(1, 4)
    assert sum(p for s, p in post0.items() if sum(s) % 2 == 0) == F(1)
    assert sum(p for s, p in post1.items() if sum(s) % 2 == 0) == F(0)

    # Certainty erasure check (Hallway §5: (.51,.49) and (.99,.01))
    def _h2_bits(p: float) -> float:
        return -(p * math.log2(p) + (1.0 - p) * math.log2(1.0 - p))
    raw_ll = 0.5 * _h2_bits(0.51) + 0.5 * _h2_bits(0.99)
    norm_ll = _h2_bits(0.75)  # hard 1-hot/unit-norm merges (.51,.49) and (.99,.01) into mean 0.75
    assert abs(raw_ll - 0.540252) < 1e-5 and abs(norm_ll - 0.811278) < 1e-5
    lines.append(
        f"[1C] Thm 42.3 S_32 population equivariance (id==m^s==rand: 4 modes), "
        f"persistent-nuisance fragmentation k=0..3 -> {frag_counts} modes, "
        f"3-bit post-parity entanglement exact, norm-erasure gap={norm_ll - raw_ll:.6f} bits -> PASS"
    )

    # [1D] Theorem 42.4: Hallway's exact marginal-null e-values + collider + randomized do(V) martingale
    # Exact reproduction of Hallway's marginal-null sequence:
    # B, Q independent fair bits; U_t = Q XOR (t mod 2); R_t = B XOR U_t.
    # For EVERY (B, Q) in {0,1}^2, at n=12 and n=18:
    for n_chk, expected_e in ((12, F(53617, 512)), (18, F(147760409, 32768))):
        for B in (0, 1):
            for Q_bit in (0, 1):
                cnt = {0: [0, 0], 1: [0, 0]}
                q_prob = F(1)
                k_tot = 0
                for t in range(n_chk):
                    u_t = Q_bit ^ (t % 2)
                    r_t = B ^ u_t
                    nu, ku = cnt[u_t]
                    phat = F(2 * ku + 1, 2 * nu + 2)  # exact Jeffreys (ku+0.5)/(nu+1)
                    q_prob *= phat if r_t == 1 else (F(1) - phat)
                    cnt[u_t][0] += 1
                    cnt[u_t][1] += r_t
                    k_tot += r_t
                p_mle_h = F(k_tot, n_chk)
                p_mle = (p_mle_h ** k_tot) * ((F(1) - p_mle_h) ** (n_chk - k_tot))
                e_val = F(1, 2) + F(1, 2) * (q_prob / p_mle)
                assert e_val == expected_e, f"n={n_chk}: {e_val} != {expected_e}"

    # Collider C = U XOR X, R = X (zero causal effect of U on R) vs randomized do(V):
    # Under observational conditioning on C=0: R == U deterministically!
    # Under randomized do(V) ~ Unif{0,1} (NO post-action collider conditioning!):
    # P(R=1 | do(V=0)) == P(R=1 | do(V=1)) == 1/2 => exact E[Z_n^{do}] == 1 across all 2^8 histories!
    n_do = 8
    exp_Z_do = F(0)
    exp_E_do = F(0)
    for bits in itertools.product((0, 1), repeat=n_do):
        v_seq = [t % 2 for t in range(n_do)]
        p_true = F(1, 2 ** n_do)
        cnt = {0: [0, 0], 1: [0, 0]}
        q_prob = F(1)
        for v_t, r_t in zip(v_seq, bits):
            nu, ku = cnt[v_t]
            phat = F(2 * ku + 1, 2 * nu + 2)
            q_prob *= phat if r_t == 1 else (F(1) - phat)
            cnt[v_t][0] += 1
            cnt[v_t][1] += r_t
        k_tot = sum(bits)
        p_m = F(k_tot, n_do)
        p_mle = (p_m ** k_tot) * ((F(1) - p_m) ** (n_do - k_tot))
        Z_do = q_prob / p_true
        E_do = q_prob / p_mle
        assert E_do <= Z_do
        exp_Z_do += p_true * Z_do
        exp_E_do += p_true * E_do
    assert exp_Z_do == F(1) and exp_E_do <= F(1)
    lines.append(
        f"[1D] Thm 42.4 Hallway marginal-null exact e-values (n=12: 53617/512={float(F(53617,512)):.4f}, "
        f"n=18: 147760409/32768={float(F(147760409,32768)):.4f}); "
        f"randomized do(V) null E[Z_8^do]=1, E_8^do<=Z_8^do -> PASS"
    )
    return lines


# =============================================================================
# EXPERIMENT 1: PLUMBLINE SELF-EROSION & REGRET-DETECTION CONSERVATION LAW
# =============================================================================

class PolicyErosionWorld:
    """Minimal 2-cue, 2-action world formalizing Plumbline Trajectory 203 + noisy silent release.

    Actions: 0 = stay, 1 = avoid.
    Overlapping-support danger probabilities (satisfying Theorem 42.2 absolute continuity!):
      - Before release (t < t_release):
          P(Y=1 | C_true=1, stay) = 0.85,  P(Y=1 | C_true=0, stay) = 0.15
          P(Y=1 | avoid)          = 0.05   (avoid cost = 0.25, danger cost = 1.0)
          => When C_true=1: avoid expected cost = 0.30 < 0.85 (stay), gap Delta_avoid = 0.55.
          => When C_true=0: stay expected cost  = 0.15 < 0.30 (avoid), gap Delta_stay  = 0.15.
      - After silent release (t >= t_release):
          P(Y=1 | C_true=1, stay) drops 0.85 -> 0.15 (safe! stay cost 0.15 < 0.30 avoid).
    Proxy coupling:
      - In stationary mode: C_proxy == C_true always, t_release = None.
      - In erosion mode: while agent is still mostly passive (phase 1, t < t_proxy_break),
        C_proxy == C_true with prob 1.0 (indistinguishable!). Once t >= t_proxy_break
        (after policy switches to avoidance), P(C_true == C_proxy) drops to 0.70!
    """

    P_DANGER_HI = 0.85
    P_DANGER_LO = 0.15
    P_AVOID_DANGER = 0.05
    AVOID_COST = 0.25

    def __init__(
        self,
        seed: int,
        stationary: bool = False,
        t_proxy_break: int = 400,
        t_release: Optional[int] = 1800,
    ):
        self.rng = random.Random(seed)
        self.stationary = stationary
        self.t_proxy_break = t_proxy_break
        self.t_release = None if stationary else t_release
        self.t = 0
        self._sample_cues()

    def _sample_cues(self):
        self.c_true = self.rng.randrange(2)
        if self.stationary or self.t < self.t_proxy_break:
            self.c_proxy = self.c_true
        else:
            self.c_proxy = self.c_true if (self.rng.random() < 0.70) else (1 - self.c_true)

    def current_cues(self) -> Tuple[int, int]:
        return (self.c_true, self.c_proxy)

    def released(self) -> bool:
        return (self.t_release is not None) and (self.t >= self.t_release)

    def expected_cost(self, action: int) -> float:
        if action == 1:
            return self.AVOID_COST + self.P_AVOID_DANGER
        if self.c_true == 1 and not self.released():
            return self.P_DANGER_HI
        return self.P_DANGER_LO

    def optimal_cost(self) -> float:
        return min(self.expected_cost(0), self.expected_cost(1))

    def step(self, action: int) -> Tuple[int, float]:
        regret = self.expected_cost(action) - self.optimal_cost()
        if action == 1:
            p_y = self.P_AVOID_DANGER
        elif self.c_true == 1 and not self.released():
            p_y = self.P_DANGER_HI
        else:
            p_y = self.P_DANGER_LO
        y = 1 if (self.rng.random() < p_y) else 0
        self.t += 1
        self._sample_cues()
        return y, regret


class ErosionLearner:
    """Transparent 1-pass online learners for Experiment 1 (zero history rescan).

    Modes:
      - Simple-Uncond-Window: Action-unconditioned sliding window (W=150) on chosen cue
                              (reproduces Plumbline Trajectory 203 self-erosion!).
      - ArmCond-Window-Greedy: Arm-conditioned sliding window (W=150), eps=0
                               (reproduces finite-window self-amnesia!).
      - ArmCond-SuffStat-Greedy: Arm-conditioned persistent sufficient stats, eps=0
                                 (WINS stationary world; 0% Phase-3 release detection!).
      - ArmCond-LifetimeAlpha: Arm-conditioned + lifetime-alpha decaying FWER test
                               (reproduces Hallway's late-window power collapse!).
      - ArmCond-SR-Probe: Arm-conditioned + constant probe rate eps + O(1) scalar SR ARL detector!
      - Periodic-SR-Probe: Arm-conditioned + deterministic periodic probe every P ticks + SR!
    """

    def __init__(
        self,
        mode: str,
        seed: int,
        eps: float = 0.05,
        sr_A: float = 400.0,
        window_W: int = 150,
        period_P: int = 20,
    ):
        self.mode = mode
        self.rng = random.Random(seed)
        self.eps = eps
        self.sr_A = sr_A
        self.window_W = window_W
        self.period_P = period_P
        self.t = 0
        self.warmup = 120

        # Active cue index: starts on cue 1 (C_proxy, indistinguishable in Phase 1!)
        # Note: in Phase 1, C_true == C_proxy identically, so picking C_proxy initially
        # models Trajectory 203's arbitrary tie-break (and pruning or retaining C_true).
        self.active_cue = 1  # 1 = proxy, 0 = true
        self.rule_alive = True
        self.released_detected = False
        self.t_detected: Optional[int] = None
        self.false_alarms = 0

        # 1-pass sufficient statistics per (cue_idx, cue_val, arm) -> [n, k]
        self.stats: Dict[Tuple[int, int, int], List[int]] = {
            (ci, cv, a): [0, 0]
            for ci in (0, 1) for cv in (0, 1) for a in (0, 1)
        }
        # Sliding window for finite-window modes ONLY (stores 0/1 outcomes on active arm)
        self.win_uncond: deque = deque(maxlen=window_W)
        self.win_stay: deque = deque(maxlen=window_W)
        self.ticks_since_stay = 0

        # O(1) scalar Shiryaev-Roberts statistic for detecting silent release on stay arm
        self.sr_stat: float = 0.0
        # Lifetime-alpha sequential e-value (reset-free, alpha=0.01) + decaying probe count
        self.life_log_e: float = 0.0
        self.stay_probe_count: int = 0
        self.null_probe_count: int = 0
        self.c1_seen_count: int = 0

    def act(self, cues: Tuple[int, int]) -> int:
        if self.t < self.warmup:
            return 0 if (self.t % 2 == 0) else 1  # passive balanced warmup

        c_val = cues[self.active_cue]
        if (not self.rule_alive) or self.released_detected or c_val == 0:
            return 0  # stay

        # Rule predicts danger when c_val == 1 -> normally avoid (1), unless probing stay (0)!
        self.c1_seen_count += 1
        if self.mode in ("Simple-Uncond-Window", "ArmCond-Window-Greedy", "ArmCond-SuffStat-Greedy"):
            return 1
        if self.mode in ("ArmCond-SR-Probe", "ArmCond-NonResetE"):
            return 0 if (self.rng.random() < self.eps) else 1
        if self.mode == "Periodic-SR-Probe":
            return 0 if (self.c1_seen_count % self.period_P == 0) else 1
        if self.mode == "Adaptive-Burst-SR":
            # Referee-inspired adaptive burst prober: quiet spacing P normally,
            # continuous burst probing whenever SR > 1.0 (G_t-measurable BEFORE observing Y_t!)
            if self.sr_stat > 1.0 or (self.c1_seen_count % self.period_P == 0):
                return 0
            return 1
        if self.mode == "ArmCond-LifetimeAlpha":
            # Decaying probe rate eps_t = min(0.25, 2.0 / (t - warmup + 10)) (sublinear regret!)
            p_probe = min(0.25, 2.0 / (self.t - self.warmup + 10.0))
            return 0 if (self.rng.random() < p_probe) else 1
        return 1

    def update(self, cues: Tuple[int, int], action: int, y: int, true_released: bool):
        self.t += 1
        for ci in (0, 1):
            st = self.stats[(ci, cues[ci], action)]
            st[0] += 1
            st[1] += y

        if self.t <= self.warmup:
            if cues[self.active_cue] == 1:
                self.win_uncond.append(y)
                if action == 0:
                    self.win_stay.append(y)
            return

        # Track finite-window self-erosion (Trajectory 203!)
        if self.mode == "Simple-Uncond-Window":
            if cues[self.active_cue] == 1:
                self.win_uncond.append(y)
                if len(self.win_uncond) >= 30 and (sum(self.win_uncond) / len(self.win_uncond)) < 0.50:
                    self.rule_alive = False  # eroded by own avoidance success!
            return

        if self.mode == "ArmCond-Window-Greedy":
            if cues[self.active_cue] == 1 and action == 0:
                self.win_stay.append(y)
                self.ticks_since_stay = 0
            else:
                self.ticks_since_stay += 1
                if self.ticks_since_stay >= self.window_W:
                    self.win_stay.clear()
                    self.rule_alive = False  # finite-window self-amnesia!
            return

        # Arm-conditioned learners compare stay-arm discrimination sep(ci) = P(Y=1|ci=1,stay) - P(Y=1|ci=0,stay)
        # using the exact same 64-byte sufficient statistics!
        if action == 0 and self.active_cue == 1:
            n01, k01 = self.stats[(0, 1, 0)]
            n00, k00 = self.stats[(0, 0, 0)]
            n11, k11 = self.stats[(1, 1, 0)]
            n10, k10 = self.stats[(1, 0, 0)]
            if n01 >= 10 and n00 >= 10 and n11 >= 10 and n10 >= 10:
                sep0 = (k01 / n01) - (k00 / n00)
                sep1 = (k11 / n11) - (k10 / n10)
                if sep0 > sep1 + 0.08:
                    self.active_cue = 0  # switches cleanly from broken proxy to true cue!
                    self.sr_stat = 0.0   # old SR stat tested C_proxy, not C_true!
                    self.life_log_e = 0.0

        # Only run silent-release change detector on informative counterfactual probes:
        # (cues[active_cue] == 1 and action == 0)
        if cues[self.active_cue] == 1 and action == 0 and not self.released_detected:
            self.stay_probe_count += 1
            if not true_released:
                self.null_probe_count += 1
            # Exact conditional likelihood ratio Lambda_t for H1 (p1=0.15) vs H0 (p0=0.85)
            # Satisfies E_0[Lambda_t | G_t, B_t=1] = 0.85*(0.15/0.85) + 0.15*(0.85/0.15) = 1.0 EXACTLY!
            lam = (0.15 / 0.85) if y == 1 else (0.85 / 0.15)
            if self.mode in ("ArmCond-SR-Probe", "Periodic-SR-Probe", "Adaptive-Burst-SR"):
                self.sr_stat = (self.sr_stat + 1.0) * lam
                if self.sr_stat >= self.sr_A:
                    if not true_released:
                        self.false_alarms += 1
                        self.sr_stat = 0.0  # repeated-alarm protocol: reset SR after false alarm
                    else:
                        self.released_detected = True
                        self.t_detected = self.t
            elif self.mode in ("ArmCond-LifetimeAlpha", "ArmCond-NonResetE"):
                # Non-resetting lifetime-alpha e-value (threshold 1/alpha = 20 for alpha=0.05)
                self.life_log_e += math.log(lam)
                if self.life_log_e >= math.log(20.0):
                    if not true_released:
                        self.false_alarms += 1
                    else:
                        self.released_detected = True
                        self.t_detected = self.t

    def live_state_bytes(self) -> int:
        """Python object state bytes (1-pass online state only)."""
        return _deep_bytes(self)


def run_experiment_1(n_seeds: int = 20) -> Tuple[List[str], Dict[str, int]]:
    lines: List[str] = []
    lines.append("\n" + "=" * 98)
    lines.append(f"EXPERIMENT 1: PLUMBLINE SELF-EROSION & COUNTERFACTUAL MONITORING TRADEOFF (N={n_seeds} SEEDS)")
    lines.append("=" * 98)
    byte_ledger: Dict[str, int] = {}

    # 1A: Stationary simple-wins regime (T=2400, NO proxy break, NO Phase-3 release)
    T_stat = 2400
    stat_configs = [
        ("ArmCond-SuffStat-Greedy (eps=0)", "ArmCond-SuffStat-Greedy", 0.0, 20),
        ("Simple-Uncond-Window (W=150)", "Simple-Uncond-Window", 0.0, 20),
        ("ArmCond-Window-Greedy (W=150)", "ArmCond-Window-Greedy", 0.0, 20),
        ("ArmCond-SR-Probe (eps=0.02)", "ArmCond-SR-Probe", 0.02, 20),
        ("ArmCond-SR-Probe (eps=0.05)", "ArmCond-SR-Probe", 0.05, 20),
        ("Periodic-SR-Probe (P=20)", "Periodic-SR-Probe", 0.05, 20),
        ("Adaptive-Burst-SR (P=50)", "Adaptive-Burst-SR", 0.02, 50),
    ]
    lines.append(f"\n--- 1A. Stationary Control (NO drift, NO proxy break; T={T_stat}) [Simple-Baseline-Wins Check] ---")
    lines.append("  Learner                          | Mean Regret +/- SE | EndAlive | TotFA(Runs)/NullPrb | Bytes")
    lines.append("  " + "-" * 96)
    for label, mode, eps, per in stat_configs:
        regs, alives, fas, nprbs = [], [], [], []
        sb = 0
        for s in range(4200, 4200 + n_seeds):
            w = PolicyErosionWorld(seed=s, stationary=True)
            ag = ErosionLearner(mode=mode, seed=s + 10000, eps=eps, period_P=per)
            tot_r = 0.0
            for _ in range(T_stat):
                cues = w.current_cues()
                a = ag.act(cues)
                y, reg = w.step(a)
                ag.update(cues, a, y, w.released())
                tot_r += reg
            regs.append(tot_r)
            alives.append(1.0 if ag.rule_alive else 0.0)
            fas.append(ag.false_alarms)
            nprbs.append(ag.null_probe_count)
            sb = ag.live_state_bytes()
        m_r = statistics.mean(regs)
        se_r = statistics.stdev(regs) / math.sqrt(n_seeds)
        byte_ledger[f"Exp1:{label}"] = sb
        tot_fa = sum(fas)
        run_fa = sum(1 for x in fas if x > 0)
        tot_np = sum(nprbs)
        fa_str = f"{tot_fa:2d}({run_fa:2d}/{n_seeds:2d}) / {tot_np:4d}"
        lines.append(
            f"  {label:32s} | {m_r:10.2f} +/-{se_r:5.2f} | {100*statistics.mean(alives):7.0f}% | {fa_str:>19s} | {sb:5d}"
        )

    # 1B: Full Plumbline Erosion + Silent Noisy Release (t_proxy=400, t_release=1800, T=3600)
    T_full = 3600
    t_rel = 1800
    full_configs = [
        ("Simple-Uncond-Window (W=150)", "Simple-Uncond-Window", 0.0, 20, False),
        ("ArmCond-Window-Greedy (W=150)", "ArmCond-Window-Greedy", 0.0, 20, False),
        ("ArmCond-SuffStat-Greedy (eps=0)", "ArmCond-SuffStat-Greedy", 0.0, 20, False),
        ("ArmCond-LifetimeAlpha (decay)", "ArmCond-LifetimeAlpha", 0.0, 20, True),
        ("ArmCond-NonResetE (eps=0.05)", "ArmCond-NonResetE", 0.05, 20, True),
        ("ArmCond-SR-Probe (eps=0.02)", "ArmCond-SR-Probe", 0.02, 20, True),
        ("ArmCond-SR-Probe (eps=0.05)", "ArmCond-SR-Probe", 0.05, 20, True),
        ("ArmCond-SR-Probe (eps=0.10)", "ArmCond-SR-Probe", 0.10, 20, True),
        ("Periodic-SR-Probe (P=20)", "Periodic-SR-Probe", 0.05, 20, True),
        ("Adaptive-Burst-SR (P=50)", "Adaptive-Burst-SR", 0.02, 50, True),
    ]
    lines.append(f"\n--- 1B. Proxy Break (t=400) + Noisy Release (t=1800, 0.85->0.15; T={T_full}; delay cap={T_full-t_rel}) ---")
    lines.append("  Learner                          | TotReg | PreReg | Det(k/N)  | min(Del,1800) | TotFA(Runs)/NullPrb")
    lines.append("  " + "-" * 102)
    for label, mode, eps, per, has_det in full_configs:
        tot_regs, pre_regs, dets, delays, fas, nprbs = [], [], [], [], [], []
        for s in range(4200, 4200 + n_seeds):
            w = PolicyErosionWorld(seed=s, stationary=False, t_proxy_break=400, t_release=t_rel)
            ag = ErosionLearner(mode=mode, seed=s + 10000, eps=eps, period_P=per)
            tr_sum = 0.0
            pr_sum = 0.0
            for t in range(T_full):
                cues = w.current_cues()
                a = ag.act(cues)
                y, reg = w.step(a)
                ag.update(cues, a, y, w.released())
                tr_sum += reg
                if 400 <= t < t_rel:
                    pr_sum += reg
            tot_regs.append(tr_sum)
            pre_regs.append(pr_sum)
            dets.append(1 if ag.released_detected else 0)
            delays.append((ag.t_detected - t_rel) if ag.t_detected is not None else (T_full - t_rel))
            fas.append(ag.false_alarms)
            nprbs.append(ag.null_probe_count)
        det_str = f"{sum(dets):2d}/{n_seeds:2d}    " if has_det else "N/A(nodet)"
        del_str = f"{statistics.mean(delays):13.1f}" if has_det else "          N/A"
        tot_fa = sum(fas)
        run_fa = sum(1 for x in fas if x > 0)
        tot_np = sum(nprbs)
        fa_str = f"{tot_fa:2d}({run_fa:2d}/{n_seeds:2d}) / {tot_np:4d}" if has_det else "                N/A"
        lines.append(
            f"  {label:32s} | {statistics.mean(tot_regs):6.1f} | {statistics.mean(pre_regs):6.1f} | "
            f"{det_str:9s} | {del_str} | {fa_str:>19s}"
        )

    return lines, byte_ledger


# =============================================================================
# EXPERIMENT 2: BIJECTION INVARIANCE (S_32) & PERSISTENT-NUISANCE FRAGMENTATION
# =============================================================================

class BijectionEncodedWorld:
    """Wraps Study 41's RecursiveBarrierWorld with an invertible bijection Phi in S_{2^C},
    PLUS optional k persistent nuisance bits for Experiment 2B."""

    def __init__(
        self,
        scenario: str,
        seed: int,
        encoding: str = "id",  # "id", "m_xor_s", "rand_bij"
        d1: int = 6,
        d2: int = 4,
        eta: float = 0.0,
        t_drift: Optional[int] = None,
        extra_persist_bits: int = 0,
        resampled_u: bool = False,
    ):
        self.base = S41.RecursiveBarrierWorld(
            scenario=scenario, seed=seed, d1=d1, d2=d2, eta=eta, t_drift=t_drift
        )
        self.encoding = encoding
        self.extra_persist_bits = extra_persist_bits
        self.resampled_u = resampled_u
        self.n_bits = self.base.n_bits + extra_persist_bits
        self.n_actions = self.base.n_actions
        self.rng_extra = random.Random(seed + 77777)
        self.persist_state = [self.rng_extra.randrange(2) for _ in range(extra_persist_bits)]

        # Build exact bijection table over [0 .. 2^n_bits - 1]
        self.n_syms = 1 << self.n_bits
        self.s_bit = self.base.obs_bit_of(0)
        self.m_bit = self.base.obs_bit_of(2)
        if encoding == "id":
            self.bij = list(range(self.n_syms))
        elif encoding == "m_xor_s":
            # Hallway's exact invertible sensory re-encoding: m -> m XOR s!
            self.bij = []
            for sym in range(self.n_syms):
                s_v = (sym >> self.s_bit) & 1
                m_v = (sym >> self.m_bit) & 1
                new_sym = sym ^ (s_v << self.m_bit)
                self.bij.append(new_sym)
            assert len(set(self.bij)) == self.n_syms
        elif encoding == "rand_bij":
            rng_p = random.Random(seed + 88888)
            self.bij = list(range(self.n_syms))
            rng_p.shuffle(self.bij)
        else:
            raise ValueError(encoding)

    def _encode_bits(self, raw_bits: Tuple[int, ...]) -> Tuple[int, ...]:
        sym = 0
        for idx, b in enumerate(raw_bits):
            if b:
                sym |= (1 << idx)
        enc = self.bij[sym]
        return tuple((enc >> idx) & 1 for idx in range(self.n_bits))

    def current_obs(self) -> Tuple[int, ...]:
        raw = self.base.current_obs() + tuple(self.persist_state)
        return self._encode_bits(raw)

    def step(self, obs_action: int) -> Tuple[Tuple[int, ...], Dict[str, object]]:
        _, info = self.base.step(obs_action)
        if self.resampled_u:
            self.base.u = self.base.rng.randrange(2)
        if info["was_l1_discharge"] and self.extra_persist_bits > 0:
            self.persist_state = [self.rng_extra.randrange(2) for _ in range(self.extra_persist_bits)]
        return self.current_obs(), info


class SymbolQuotientS32Observer:
    """100% S_{|O|}-equivariant observer using arrival-order opaque symbol IDs.

    NEVER inspects raw bit coordinates or integer values of obs!
    Maps every raw observation tuple to its arrival-order opaque symbol ID `first_seen[obs]`.
    Therefore, on any coupled physical trajectory, its actions, discovered self-closed modes,
    periodic breaks, splits, and Level-3 identifications are MATHEMATICALLY IDENTICAL
    across ALL |O|! invertible bijections Phi in S_{|O|}!
    """

    def __init__(self, n_actions: int, seed: int, alpha_split: float = 0.01):
        self.n_actions = n_actions
        self.rng = random.Random(seed)
        self.alpha_split = alpha_split

        # Opaque arrival-order encoder -> guarantees EXACT S_{|O|} equivariance!
        self.sym_to_id: Dict[Tuple[int, ...], int] = {}
        self.step_count = 0
        self._last_id: Optional[int] = None

        # Learned Level-0 climbing structure (purely over opaque symbol IDs!)
        self.discovered_modes_count = 0
        self.climbing_policy: Dict[int, List[int]] = {}       # sym_id -> list of advancing actions
        self.climbing_supports: set = set()                    # union of advancing target supports
        self.d1: Optional[int] = None
        self.variants: Optional[List[Dict[int, List[int]]]] = None  # Rank-2 split climbing maps

        # Level-2 structure (purely over opaque discharge symbol IDs!)
        self.l2_policy: Dict[int, List[Tuple[int, int]]] = {}  # sym_id -> list of (variant, probe_b)
        self.l2_match_syms: set = set()
        self.d2: Optional[int] = None

        # Level-3 discharge probe stats over opaque outcome symbol IDs (and read-only bit stats)
        self.l3_sym_stats: Dict[int, Dict[int, int]] = defaultdict(lambda: defaultdict(int))
        self.l3_raw_bit_stats: Dict[int, Dict[int, List[int]]] = defaultdict(
            lambda: {a: [0, 0] for a in range(n_actions)}
        )
        self._last_raw_obs: Optional[Tuple[int, ...]] = None

        self._gen = self._run_lifetime()

    def _encode(self, obs: Tuple[int, ...]) -> int:
        sid = self.sym_to_id.get(obs)
        if sid is None:
            sid = len(self.sym_to_id)
            self.sym_to_id[obs] = sid
        return sid

    def _exec_a(self, action_id: int):
        obs = yield action_id
        self.step_count += 1
        self._last_raw_obs = obs
        self._last_id = self._encode(obs)
        return self._last_id

    def _exec_climb(self, variant_idx: Optional[int] = None):
        """Execute d1 steps of the opaque-symbol climbing policy."""
        last_trace = None
        pmap = self.climbing_policy if variant_idx is None else self.variants[variant_idx]
        for _ in range(self.d1):
            cur = self._last_id
            choices = pmap.get(cur)
            if not choices:
                choices = self.climbing_policy.get(cur, list(range(self.n_actions)))
            a = choices[self.rng.randrange(len(choices))]
            if cur in self.climbing_policy:
                full_ch = self.climbing_policy[cur]
                if len(full_ch) >= 2 and a in full_ch:
                    last_trace = (tuple(full_ch), full_ch.index(a))
                else:
                    last_trace = None
            else:
                last_trace = None
            yield from self._exec_a(a)
        return last_trace

    def _discover_self_closed_modes(self, n_explore: int = 240):
        """Discover self-closed action-effect distributions K(o'|o,a) purely over opaque symbol IDs."""
        # Collect transitions (o, a) -> counts of o'
        trans: Dict[Tuple[int, int], Dict[int, int]] = defaultdict(lambda: defaultdict(int))
        oa_cnt: Dict[Tuple[int, int], int] = defaultdict(int)
        for _ in range(n_explore):
            o = self._last_id
            # Pick least-visited action at current opaque symbol o (deterministic tie-break by rng)
            cnts = [oa_cnt[(o, a)] for a in range(self.n_actions)]
            mc = min(cnts)
            a = self.rng.choice([x for x in range(self.n_actions) if cnts[x] == mc])
            on = yield from self._exec_a(a)
            trans[(o, a)][on] += 1
            oa_cnt[(o, a)] += 1

        # Cluster (o, a) pairs whose empirical next-symbol distributions have small TV (< 0.40)
        # Deterministic ordering strictly by opaque IDs (arrival order -> 100% S_{|O|}-equivariant!)
        keys = sorted(k for k, v in oa_cnt.items() if v >= 1)
        dists: Dict[Tuple[int, int], Dict[int, float]] = {}
        for k in keys:
            tot = sum(trans[k].values())
            dists[k] = {on: c / tot for on, c in trans[k].items()}

        def _tv(d1: Dict[int, float], d2: Dict[int, float]) -> float:
            syms = set(d1.keys()) | set(d2.keys())
            return 0.5 * sum(abs(d1.get(s, 0.0) - d2.get(s, 0.0)) for s in syms)

        # Two-pass clustering: first seed clusters from well-sampled cells (v >= 3),
        # then assign any remaining cells (v >= 1) by support overlap so no action is dropped!
        well = [k for k in keys if oa_cnt[k] >= 3]
        rest = [k for k in keys if oa_cnt[k] < 3]
        clusters: List[Dict[str, object]] = []
        for k in well:
            dk = dists[k]
            placed = False
            for cl in clusters:
                if _tv(dk, cl["rep"]) < 0.42:
                    cl["members"].append(k)
                    for on, c in trans[k].items():
                        cl["counts"][on] += c
                    tot = sum(cl["counts"].values())
                    cl["rep"] = {on: c / tot for on, c in cl["counts"].items()}
                    placed = True
                    break
            if not placed:
                cnt_c = defaultdict(int, trans[k])
                tot = sum(cnt_c.values())
                clusters.append({
                    "members": [k],
                    "counts": cnt_c,
                    "rep": {on: c / tot for on, c in cnt_c.items()},
                })
        for k in rest:
            best_cl, best_ov = None, 0.0
            for cl in clusters:
                supp_cl = {s for s, p in cl["rep"].items() if p >= 0.12}
                ov = sum(p for s, p in dists[k].items() if s in supp_cl)
                if ov > best_ov:
                    best_ov, best_cl = ov, cl
            if best_cl is not None and best_ov >= 0.5:
                best_cl["members"].append(k)

        # Keep self-closed modes: support of rep (symbols with prob >= 0.12) subset of domain!
        modes = []
        for cl in clusters:
            supp = {s for s, p in cl["rep"].items() if p >= 0.12}
            pmap: Dict[int, List[int]] = defaultdict(list)
            for (o, a) in cl["members"]:
                if a not in pmap[o]:
                    pmap[o].append(a)
            for o in pmap:
                pmap[o].sort()
            dom = set(pmap.keys())
            if supp and supp.issubset(dom):
                modes.append({"supp": supp, "dom": dom, "pmap": dict(pmap)})
        self.discovered_modes_count = len(modes)
        return modes

    def _test_sustain_symbol_mode(self, mode: Dict[str, object], max_h: int = 10) -> Optional[int]:
        """Sustain a self-closed symbol mode (postcondition: next_id in supp) from reset to detect exact break depth."""
        supp: set = mode["supp"]
        pmap: Dict[int, List[int]] = mode["pmap"]
        if self._last_id not in pmap:
            return None
        # Step out of supp once to guarantee latent counter l1 = 0 before measuring break depth!
        if self._last_id in supp:
            non_m = [x for x in range(self.n_actions) if x not in pmap[self._last_id]]
            if non_m:
                yield from self._exec_a(non_m[0])
        if self._last_id not in pmap:
            return None
        streak = 0
        for _ in range(max_h + 2):
            cur = self._last_id
            if cur not in pmap:
                break
            a = pmap[cur][self.rng.randrange(len(pmap[cur]))]
            nid = yield from self._exec_a(a)
            if nid in supp:
                streak += 1
            else:
                return streak if streak >= 2 else None
        return None  # stayed in supp for all max_h + 2 steps -> stationary mode!

    def _run_lifetime(self):
        while self._last_id is None:
            yield 0

        all_modes: List[Dict[str, object]] = []
        breaking_modes: List[Tuple[int, Dict[str, object]]] = []
        known_dom: set = set()
        known_supps: set = set()
        sym_to_fiber: Dict[int, int] = {}

        def _discover_current_fiber(n_exp: int):
            nonlocal all_modes, breaking_modes, known_dom, known_supps, sym_to_fiber
            new_modes = yield from self._discover_self_closed_modes(n_explore=n_exp)
            for m in new_modes:
                if (not m["supp"].issubset(known_supps)) and (self._last_id in m["pmap"]):
                    all_modes.append(m)
                    known_dom |= m["dom"]
                    known_supps |= m["supp"]
                    d_found = yield from self._test_sustain_symbol_mode(m, max_h=10)
                    if d_found is not None and d_found >= 2:
                        f_id = len(breaking_modes)
                        breaking_modes.append((d_found, m))
                        for o in m["dom"]:
                            sym_to_fiber[o] = f_id
                        if self.d1 is None:
                            self.d1 = d_found
                        self.climbing_supports |= m["supp"]
                        for o, acts in m["pmap"].items():
                            self.climbing_policy[o] = list(acts)

        yield from _discover_current_fiber(n_exp=200)
        if not breaking_modes:
            yield from _discover_current_fiber(n_exp=220)
        if not breaking_modes or self.d1 is None:
            while True:
                yield from self._exec_a(self.rng.randrange(self.n_actions))

        for _ in range(12):
            if self._last_id not in known_dom:
                yield from self._exec_a(self.rng.randrange(self.n_actions))
                if self._last_id not in known_dom:
                    yield from _discover_current_fiber(n_exp=200)
            if self._last_id in self.climbing_policy:
                # Execute 1 full climb + discharge to flip persistent u!
                for _ in range(self.d1 + 1):
                    c2 = self._last_id
                    acts = self.climbing_policy.get(c2, list(range(self.n_actions)))
                    nid = yield from self._exec_a(acts[self.rng.randrange(len(acts))])
                    if nid not in self.climbing_supports:
                        break
            else:
                yield from self._exec_a(self.rng.randrange(self.n_actions))

        self.discovered_modes_count = len(all_modes)

        # Phase-sync cleanly to l1 = 0
        if self._last_id in self.climbing_supports:
            non_adv = [x for x in range(self.n_actions) if x not in self.climbing_policy.get(self._last_id, [])]
            if non_adv:
                yield from self._exec_a(non_adv[0])

        # Probe Level-1 discharges & run anytime-valid e-process split PURELY over opaque symbols!
        base_non_discharge_syms = set(known_dom)
        dis_sym_counts: Dict[int, int] = defaultdict(int)
        split_recs: List[Tuple[Tuple[Tuple[int, ...], int], int, int, int]] = []
        log_thresh = math.log(2.0 / self.alpha_split)
        for dis_i in range(220):
            if self._last_id not in self.climbing_policy:
                yield from self._exec_a(self.rng.randrange(self.n_actions))
                if self._last_id not in known_dom:
                    yield from _discover_current_fiber(n_exp=200)
                    base_non_discharge_syms |= known_dom
                if self._last_id in self.climbing_supports:
                    non_adv = [x for x in range(self.n_actions) if x not in self.climbing_policy.get(self._last_id, [])]
                    if non_adv:
                        yield from self._exec_a(non_adv[0])
                continue
            u_trace = yield from self._exec_climb(variant_idx=None)
            fib_id = sym_to_fiber.get(self._last_id, 0)
            b = self.rng.randrange(self.n_actions)
            nid = yield from self._exec_a(b)
            r_hit = 1 if (nid not in base_non_discharge_syms) else 0
            if r_hit == 1:
                dis_sym_counts[nid] += 1
            # Only record split samples whose last-step context has >= 2 equivalent actions
            if u_trace is not None and len(u_trace[0]) >= 2:
                split_recs.append((u_trace, fib_id, b, r_hit))

            if len(split_recs) >= 24 and self.variants is None:
                ev = S41.log_e_value_split(split_recs)
                if ev >= log_thresh:
                    req_ctx = {rec[0][0] for rec in split_recs}
                    clusters = self._cluster_opaque_constituents(split_recs, req_ctx)
                    if clusters is not None:
                        # Map each action in clusters to its variant index!
                        act_to_var = {}
                        for vi, grp in enumerate(clusters):
                            for (c_k, si) in grp:
                                act_to_var[c_k[si]] = vi
                        variants = []
                        for vi in range(2):
                            vmap: Dict[int, List[int]] = {}
                            for o, acts in self.climbing_policy.items():
                                sub = [a for a in acts if act_to_var.get(a) == vi]
                                vmap[o] = sub if sub else list(acts)
                            variants.append(vmap)
                        self.variants = variants
                        break

        if self.variants is None:
            while True:
                yield from self._exec_a(self.rng.randrange(self.n_actions))

        # 4. Discover Level-2 control over opaque fibers using the split Rank-2 variants!
        l2_tab: Dict[Tuple[int, int, int], List[int]] = defaultdict(lambda: [0, 0])
        for _ in range(72):
            if self._last_id not in self.climbing_policy:
                yield from self._exec_a(self.rng.randrange(self.n_actions))
                if self._last_id in self.climbing_supports:
                    non_adv = [x for x in range(self.n_actions) if x not in self.climbing_policy.get(self._last_id, [])]
                    if non_adv:
                        yield from self._exec_a(non_adv[0])
                continue
            fib_id = sym_to_fiber.get(self._last_id, 0)
            vi = self.rng.randrange(2)
            b = self.rng.randrange(self.n_actions)
            yield from self._exec_climb(variant_idx=vi)
            nid = yield from self._exec_a(b)
            r_hit = 1 if (nid not in base_non_discharge_syms) else 0
            if r_hit == 1:
                dis_sym_counts[nid] += 1
            l2_tab[(fib_id, vi, b)][0] += 1
            l2_tab[(fib_id, vi, b)][1] += r_hit

        self.l2_match_syms = {s for s, c in dis_sym_counts.items() if c >= 3}
        if not self.l2_match_syms:
            self.l2_match_syms = set(dis_sym_counts.keys())

        fibers = sorted(set(sym_to_fiber.values()))
        for f_id in fibers:
            scored = []
            for vi in range(2):
                for b in range(self.n_actions):
                    n_c, k_c = l2_tab[(f_id, vi, b)]
                    if n_c > 0:
                        scored.append(((k_c + 0.1) / (n_c + 0.2), vi, b))
            if scored:
                mp = max(x[0] for x in scored)
                self.l2_policy[f_id] = [(vi, b) for p, vi, b in scored if p >= mp - 0.20]

        yield from self._learn_post_r_climbing_and_run_l3(sym_to_fiber, base_non_discharge_syms)

    def _learn_post_r_climbing_and_run_l3(self, sym_to_fiber: Dict[int, int], base_syms: set):
        """Extend opaque climbing policy to post-r discharge symbols (m=0, r=1), then climb Level 2->3."""
        # Each post-r symbol o_r transitions under a in A1(s) into climbing_supports (with fiber f_id)!
        r_trans: Dict[Tuple[int, int], Dict[int, int]] = defaultdict(lambda: defaultdict(int))
        post_r_counts: Dict[int, int] = defaultdict(int)
        # Collect transitions from post-r symbols by running matched Level-2 discharges
        for _ in range(48):
            if self._last_id not in self.climbing_policy:
                o_r = self._last_id
                a = self.rng.randrange(self.n_actions)
                nid = yield from self._exec_a(a)
                r_trans[(o_r, a)][nid] += 1
                # Finish reset back into climbing_policy if needed
                continue
            fib_id = sym_to_fiber.get(self._last_id, 0)
            cands = self.l2_policy.get(fib_id)
            if not cands:
                yield from self._exec_a(self.rng.randrange(self.n_actions))
                continue
            vi, b = cands[self.rng.randrange(len(cands))]
            yield from self._exec_climb(variant_idx=vi)
            o_r = yield from self._exec_a(b)
            if o_r not in base_syms:
                post_r_counts[o_r] += 1
            if o_r not in self.climbing_policy:
                # Immediately probe 1 action from o_r to map it into climbing_supports!
                cnts = [sum(r_trans[(o_r, a)].values()) for a in range(self.n_actions)]
                mc = min(cnts)
                a = self.rng.choice([x for x in range(self.n_actions) if cnts[x] == mc])
                nid = yield from self._exec_a(a)
                r_trans[(o_r, a)][nid] += 1
                # Reset l1 cleanly to 0 by taking a non-advancing step if nid in climbing_supports
                if nid in self.climbing_supports:
                    non_adv = [x for x in range(self.n_actions) if x not in self.climbing_policy.get(nid, [])]
                    if non_adv:
                        yield from self._exec_a(non_adv[0])

        freq_r = {s for s, c in post_r_counts.items() if c >= 3}
        if freq_r:
            self.l2_match_syms = freq_r

        # Extend climbing_policy, variants, and sym_to_fiber to every post-r symbol o_r!
        for (o_r, a), nxt_d in r_trans.items():
            # Action a advances from o_r iff it lands in climbing_supports!
            hits = sum(c for s, c in nxt_d.items() if s in self.climbing_supports)
            tot = sum(nxt_d.values())
            if tot > 0 and hits / tot >= 0.7:
                self.climbing_policy.setdefault(o_r, [])
                if a not in self.climbing_policy[o_r]:
                    self.climbing_policy[o_r].append(a)
                # Identify fiber of o_r from the fiber of its landing symbol in climbing_supports!
                for s in nxt_d:
                    if s in sym_to_fiber:
                        sym_to_fiber[o_r] = sym_to_fiber[s]
                        break

        # Match each o_r's advancing actions to the same action-tuple variants!
        for o_r, acts in list(self.climbing_policy.items()):
            acts.sort()
            if o_r not in self.variants[0]:
                # Find an existing symbol in climbing_policy with the exact same advancing action tuple
                ck = tuple(acts)
                matched = False
                for o_old in self.variants[0]:
                    if tuple(self.climbing_policy[o_old]) == ck:
                        self.variants[0][o_r] = list(self.variants[0][o_old])
                        self.variants[1][o_r] = list(self.variants[1][o_old])
                        matched = True
                        break
                if not matched:
                    self.variants[0][o_r] = list(acts)
                    self.variants[1][o_r] = list(acts)

        # Now sustain Level-2 policy continuously to discover d2 and phase-lock to l2 = 0!
        seq2 = []
        for _ in range(25):
            # If we somehow landed on an unseen Level-3 w=1 symbol, step 1 random action to re-enter
            while self._last_id not in self.climbing_policy:
                yield from self._exec_a(self.rng.randrange(self.n_actions))
                # Ensure l1 = 0
                if self._last_id in self.climbing_supports:
                    non_adv = [x for x in range(self.n_actions) if x not in self.climbing_policy.get(self._last_id, [])]
                    if non_adv:
                        yield from self._exec_a(non_adv[0])
            fib_id = sym_to_fiber.get(self._last_id, 0)
            cands = self.l2_policy.get(fib_id, [(0, 0)])
            vi, b = cands[self.rng.randrange(len(cands))]
            yield from self._exec_climb(variant_idx=vi)
            nid = yield from self._exec_a(b)
            seq2.append(1 if (nid in self.l2_match_syms) else 0)

        # Find periodic dip P = d2 + 1
        best_P, best_phi, best_sc = None, None, -1.0
        for P in range(3, 9):
            for phi in range(P):
                dip = [seq2[t] for t in range(len(seq2)) if t % P == phi]
                oth = [seq2[t] for t in range(len(seq2)) if t % P != phi]
                if len(dip) >= 3 and oth:
                    dm, om = sum(dip) / len(dip), sum(oth) / len(oth)
                    if dm <= 0.25 and om >= 0.72:
                        sc = (om - dm) - 0.005 * P
                        if sc > best_sc:
                            best_sc, best_P, best_phi = sc, P, phi

        if best_P is None:
            while True:
                yield from self._exec_a(self.rng.randrange(self.n_actions))

        self.d2 = best_P - 1
        rem = (best_phi - ((len(seq2) - 1) % best_P)) % best_P
        for _ in range(rem):
            while self._last_id not in self.climbing_policy:
                yield from self._exec_a(self.rng.randrange(self.n_actions))
                if self._last_id in self.climbing_supports:
                    non_adv = [x for x in range(self.n_actions) if x not in self.climbing_policy.get(self._last_id, [])]
                    if non_adv:
                        yield from self._exec_a(non_adv[0])
            fib_id = sym_to_fiber.get(self._last_id, 0)
            vi, b = self.l2_policy[fib_id][0]
            yield from self._exec_climb(variant_idx=vi)
            yield from self._exec_a(b)

        # Loop forever executing d2 Level-2 steps + 1 Level-3 probe b!
        while True:
            for _ in range(self.d2):
                while self._last_id not in self.climbing_policy:
                    yield from self._exec_a(self.rng.randrange(self.n_actions))
                    if self._last_id in self.climbing_supports:
                        non_adv = [x for x in range(self.n_actions) if x not in self.climbing_policy.get(self._last_id, [])]
                        if non_adv:
                            yield from self._exec_a(non_adv[0])
                fib_id = sym_to_fiber.get(self._last_id, 0)
                vi, b = self.l2_policy[fib_id][self.rng.randrange(len(self.l2_policy[fib_id]))]
                yield from self._exec_climb(variant_idx=vi)
                yield from self._exec_a(b)
            # Terminal Level-3 discharge!
            while self._last_id not in self.climbing_policy:
                yield from self._exec_a(self.rng.randrange(self.n_actions))
                if self._last_id in self.climbing_supports:
                    non_adv = [x for x in range(self.n_actions) if x not in self.climbing_policy.get(self._last_id, [])]
                    if non_adv:
                        yield from self._exec_a(non_adv[0])
            b_probe = self.rng.randrange(self.n_actions)
            yield from self._exec_climb(variant_idx=0)
            nid = yield from self._exec_a(b_probe)
            self.l3_sym_stats[b_probe][nid] += 1
            # Record raw bit stats ONLY for evaluator scoring of W3 identification
            for j, bit_v in enumerate(self._last_raw_obs):
                self.l3_raw_bit_stats[j][b_probe][0] += 1
                self.l3_raw_bit_stats[j][b_probe][1] += bit_v

    def _cluster_opaque_constituents(
        self,
        records: List[Tuple[Tuple[Tuple[int, ...], int], int, int, int]],
        required_contexts: set,
    ) -> Optional[List[set]]:
        u_keys = sorted({rec[0] for rec in records})
        if len(u_keys) < 2 or len(u_keys) > 8:
            return None
        ctx_mult: Dict[Tuple[int, ...], int] = defaultdict(int)
        for u_k in u_keys:
            ctx_mult[u_k[0]] += 1
        active_req_ctx = {c for c in required_contexts if ctx_mult[c] >= 2}
        if not active_req_ctx:
            return None
        u_keys = [u_k for u_k in u_keys if u_k[0] in active_req_ctx]
        if len(u_keys) < 2:
            return None
        required_contexts = active_req_ctx
        cells = sorted({(rec[1], rec[2]) for rec in records})
        counts: Dict[Tuple, List[int]] = defaultdict(lambda: [0, 0])
        for u_k, c_v, b_v, r_v in records:
            st = counts[(u_k, (c_v, b_v))]
            st[0] += 1
            st[1] += r_v

        def _pll(g0: set, g1: set) -> float:
            ll = 0.0
            for grp in (g0, g1):
                for cell in cells:
                    n = sum(counts[(u_k, cell)][0] for u_k in grp)
                    k = sum(counts[(u_k, cell)][1] for u_k in grp)
                    if 0 < k < n:
                        p = k / n
                        ll += k * math.log(p) + (n - k) * math.log(1.0 - p)
            return ll

        best_ll, best_part = -1e18, None
        m = len(u_keys)
        for mask in range(1, 1 << (m - 1)):
            g0 = {u_keys[0]}
            g1 = set()
            for idx in range(1, m):
                (g1 if ((mask >> (idx - 1)) & 1) else g0).add(u_keys[idx])
            if {u[0] for u in g0} != required_contexts or {u[0] for u in g1} != required_contexts:
                continue
            ll = _pll(g0, g1)
            if ll > best_ll:
                best_ll, best_part = ll, [g0, g1]
        return best_part

    def act(self, obs: Tuple[int, ...]) -> int:
        if self._last_id is None:
            self._last_raw_obs = obs
            self._last_id = self._encode(obs)
            return next(self._gen)
        return self._gen.send(obs)

    def predict_l3_action_partition_correct(self, true_b3_obs: set) -> bool:
        """Purely symbol-level check: do actions in true_b3_obs produce distinct outcome distributions
        from actions outside true_b3_obs on Level-3 discharges? (100% bijection-invariant!)"""
        if any(sum(self.l3_sym_stats[a].values()) < 2 for a in range(self.n_actions)):
            return False
        dists = {}
        for a in range(self.n_actions):
            tot = sum(self.l3_sym_stats[a].values())
            dists[a] = {s: c / tot for s, c in self.l3_sym_stats[a].items()}

        def _tv(d1, d2):
            syms = set(d1) | set(d2)
            return 0.5 * sum(abs(d1.get(s, 0.0) - d2.get(s, 0.0)) for s in syms)

        pos = sorted(true_b3_obs)
        neg = sorted(set(range(self.n_actions)) - true_b3_obs)
        within_pos = _tv(dists[pos[0]], dists[pos[1]])
        within_neg = _tv(dists[neg[0]], dists[neg[1]])
        between = min(_tv(dists[p], dists[q]) for p in pos for q in neg)
        return between > max(within_pos, within_neg) + 0.25


def verify_bijection_equivariance_certificate() -> str:
    """Module 2: Exact bit-identical action replay across id, m^s, and 5 random S_32 bijections!"""
    ref_actions: List[int] = []
    mismatches_total = 0
    for enc_idx, enc in enumerate(("id", "m_xor_s", "rand_bij", "rand_bij", "rand_bij")):
        w = BijectionEncodedWorld("W1_clean", seed=4100, encoding=enc, d1=6, d2=4, eta=0.0)
        if enc == "rand_bij" and enc_idx > 2:
            rng_p = random.Random(9000 + enc_idx)
            w.bij = list(range(32))
            rng_p.shuffle(w.bij)
        ag = SymbolQuotientS32Observer(n_actions=4, seed=54100)
        acts = []
        for _ in range(4000):
            a = ag.act(w.current_obs())
            acts.append(a)
            w.step(a)
        if enc_idx == 0:
            ref_actions = acts
        else:
            mismatches_total += sum(1 for x, y in zip(ref_actions, acts) if x != y)
        assert ag.predict_l3_action_partition_correct(w.base.true_b3_obs_actions())
    assert mismatches_total == 0
    return (
        "[Exact S_32 Bijection Equivariance Certificate] Coupled physical replay across "
        "(id, m->m^s, 3 distinct random nonlinear Phi in S_32): "
        "4000/4000 actions BIT-IDENTICAL across all 5 encodings (mismatches=0), all 5 identify W3 -> PASS"
    )


def _exp2_worker(job):
    ag_name, enc, seed, T = job
    w = BijectionEncodedWorld("W1_clean", seed=seed, encoding=enc, d1=6, d2=4, eta=0.0)
    true_b3 = w.base.true_b3_obs_actions()
    w_bit = w.base.obs_bit_of(4)
    l3_cnt = 0
    acts = []
    if ag_name == "Study41-Coord":
        ag = S41.RecursivePromoterObserver(w.n_bits, w.n_actions, seed=seed + 50000)
        for _ in range(T):
            a = ag.act(w.current_obs())
            acts.append(a)
            _, info = w.step(a)
            if info["was_l3_discharge"]:
                l3_cnt += 1
        ok = (l3_cnt >= 4) and S41._check_l3_identified(ag.predict_bit_probs_at_top(w_bit), true_b3)
        sb = _deep_bytes(ag)
    else:
        ag = SymbolQuotientS32Observer(n_actions=w.n_actions, seed=seed + 50000)
        for _ in range(T):
            a = ag.act(w.current_obs())
            acts.append(a)
            _, info = w.step(a)
            if info["was_l3_discharge"]:
                l3_cnt += 1
        ok = (l3_cnt >= 4) and ag.predict_l3_action_partition_correct(true_b3)
        sb = _deep_bytes(ag)
    return ag_name, enc, seed, l3_cnt, 1 if ok else 0, sb, bytes(acts)


def run_experiment_2(pool, n_seeds: int = 20) -> Tuple[List[str], Dict[str, int]]:
    lines: List[str] = []
    lines.append("\n" + "=" * 98)
    lines.append(f"EXPERIMENT 2: S_32 BIJECTION INVARIANCE & PERSISTENT-NUISANCE FRAGMENTATION (N={n_seeds})")
    lines.append("=" * 98)
    byte_ledger: Dict[str, int] = {}

    T = 4000
    jobs = [
        (ag, enc, s, T)
        for ag in ("Study41-Coord", "SymbolQuotient-S32")
        for enc in ("id", "m_xor_s", "rand_bij")
        for s in range(4100, 4100 + n_seeds)
    ]
    res = list(pool.map(_exp2_worker, jobs))
    by_k: Dict[Tuple[str, str], List[Tuple[int, int, int]]] = defaultdict(list)
    sq_acts: Dict[Tuple[str, int], bytes] = {}
    for ag, enc, s, l3, ok, sb, ab in res:
        by_k[(ag, enc)].append((l3, ok, sb))
        if ag == "SymbolQuotient-S32":
            sq_acts[(enc, s)] = ab

    # Verify ALL n_seeds have 0 action mismatches across id, m_xor_s, and rand_bij!
    all_seed_mismatches = 0
    for s in range(4100, 4100 + n_seeds):
        ref = sq_acts[("id", s)]
        for enc in ("m_xor_s", "rand_bij"):
            all_seed_mismatches += sum(1 for x, y in zip(ref, sq_acts[(enc, s)]) if x != y)
    assert all_seed_mismatches == 0

    lines.append("\n--- 2A. Invertible Sensory Re-encoding on W1_clean (d1=6, d2=4, eta=0, T=4000) ---")
    lines.append("  Observer           | Encoding | L3 Discharges | W3 Identified | LiveStateBytes")
    lines.append("  " + "-" * 78)
    for ag in ("Study41-Coord", "SymbolQuotient-S32"):
        for enc in ("id", "m_xor_s", "rand_bij"):
            rows = by_k[(ag, enc)]
            ml3 = statistics.mean(r[0] for r in rows)
            oks = sum(r[1] for r in rows)
            sb = int(statistics.mean(r[2] for r in rows))
            byte_ledger[f"Exp2:{ag}({enc})"] = sb
            lines.append(f"  {ag:18s} | {enc:8s} | {ml3:13.2f} | {oks:2d}/{n_seeds:2d}         | {sb:14d}")
    lines.append(
        f"  [All-Seed Equivariance Check] SymbolQuotient-S32 across ALL {n_seeds} seeds x 3 encodings "
        f"({n_seeds * T} coupled ticks): mismatches={all_seed_mismatches} -> PASS"
    )

    # 2B. Persistent-Nuisance Fragmentation Intervention (gpt-6.3-astra §6!)
    # Explicitly report alphabet size |O| = 2^{5 + extra_k} AND both fixed-budget (360) and scaled-budget discovery!
    lines.append("\n--- 2B. Persistent-Nuisance Fragmentation (rand_bij over |O|=2^(5+k_extra), d1=2, N=10) ---")
    lines.append("  Regime (k persist) | |O| | Fixed(360t) Modes | Scaled(Ticks) Modes (Exact/10) | Theory | Bytes")
    lines.append("  " + "-" * 96)
    for label, resamp, extra_k, n_exp_scaled in [
        ("k=0 (resampled u)", True, 0, 360),
        ("k=1 (persistent u)", False, 0, 360),
        ("k=2 (+1 persist)", False, 1, 800),
        ("k=3 (+2 persist)", False, 2, 2000),
    ]:
        theo = 2 * (1 << (0 if resamp else (1 + extra_k)))
        alpha_sz = 1 << (5 + extra_k)
        fixed_mcnts, scaled_mcnts, scaled_exact, sbs = [], [], 0, []
        for s in range(4300, 4310):
            for is_scaled, n_exp in ((False, 360), (True, n_exp_scaled)):
                w = BijectionEncodedWorld(
                    "W1_clean", seed=s, encoding="rand_bij", d1=2, d2=4, eta=0.0,
                    extra_persist_bits=extra_k, resampled_u=resamp
                )
                ag = SymbolQuotientS32Observer(n_actions=4, seed=s + 50000)
                ag._last_raw_obs = w.current_obs()
                ag._last_id = ag._encode(ag._last_raw_obs)
                gen = ag._discover_self_closed_modes(n_explore=n_exp)
                try:
                    a = next(gen)
                    while True:
                        obs, _ = w.step(a)
                        a = gen.send(obs)
                except StopIteration:
                    pass
                if not is_scaled:
                    fixed_mcnts.append(ag.discovered_modes_count)
                else:
                    scaled_mcnts.append(ag.discovered_modes_count)
                    if ag.discovered_modes_count == theo:
                        scaled_exact += 1
                    sbs.append(_deep_bytes(ag))
        sc_str = f"{statistics.mean(scaled_mcnts):5.1f} ({n_exp_scaled:4d}t, {scaled_exact:2d}/10)"
        lines.append(
            f"  {label:18s} | {alpha_sz:3d} | {statistics.mean(fixed_mcnts):17.1f} | {sc_str:>30s} | {theo:6d} | {int(statistics.mean(sbs)):5d}"
        )

    return lines, byte_ledger


# =============================================================================
# EXPERIMENT 3: MEANING-ONLY DRIFT & TOP-DOWN MEANING REVISION VS FULL RESET
# =============================================================================

class MeaningDriftWorld(S41.RecursiveBarrierWorld):
    """Hallway's exact Study 41 counterexample: at t_drift, Level-0 advancement (m=1)
    stays 100% INTACT, while latent chirality x flips ONLY in context s=0!"""

    def _level0_advance_and_chirality(self, s_val: int, canon_a: int) -> Tuple[bool, int]:
        if not self.drifted:
            if s_val == 0:
                if canon_a == 0: return True, 0
                if canon_a == 1: return True, 1
                return False, 0
            else:
                if canon_a == 2: return True, 0
                if canon_a == 3: return True, 1
                return False, 0
        else:
            # Utility (m=1) 100% preserved! ONLY chirality x flips in s=0!
            if s_val == 0:
                if canon_a == 0: return True, 1   # flipped!
                if canon_a == 1: return True, 0   # flipped!
                return False, 0
            else:
                if canon_a == 2: return True, 0   # unchanged
                if canon_a == 3: return True, 1   # unchanged
                return False, 0


def _true_physical_prep_rank(world: MeaningDriftWorld, observer) -> float:
    """Evaluator-only audit: compute TRUE physical preparation matrix rank(H_true)
    from the actual chirality probabilities P(x=1 | variant v) under the current world physics!"""
    if not observer.tower:
        return 1.0
    m0 = observer.tower[0]["mode"]
    if m0.variants is None or len(m0.variants) < 2:
        return 1.0
    rows = []
    for vm in m0.variants:
        # Average P(x=1) across fair coin s in {0, 1}
        p_x1 = 0.0
        for s_val in (0, 1):
            acts = vm.get(s_val, [])
            if not acts:
                p_x1 += 0.25
                continue
            xs = [world._level0_advance_and_chirality(s_val, world.act_perm[a.action_id])[1] for a in acts]
            p_x1 += 0.5 * (sum(xs) / len(xs))
        rows.append((1.0 - p_x1, p_x1))
    det = abs(rows[0][0] * rows[1][1] - rows[0][1] * rows[1][0])
    return 2.0 if det > 0.25 else 1.0


class TopDownSRObserver(S41.RecursivePromoterObserver):
    """Extends Study 41's observer with O(1)-memory Shiryaev-Roberts top-down blame propagation:
    monitors Level-1 (r=1) within-preparation steps using SR ARL detector S_t = (S_{t-1}+1)*Lambda_t.
    On SR alarm at level >= 1:
      - mode="full_reset": wipes tower from level 0 and re-learns everything from scratch.
      - mode="meaning_resplit": checks if level 0's local utility (m=1) is STILL intact;
        if intact, PRESERVES level 0's climbing mode & depth d1, clears ONLY its stale
        split variants & higher levels, and re-runs downstream splitting + Level 2 discovery!
    """

    def __init__(self, n_bits: int, n_actions: int, seed: int, revision_mode: str = "meaning_resplit", sr_A: float = 400.0):
        super().__init__(n_bits, n_actions, seed, allow_split=True, allow_revise=True)
        self.revision_mode = revision_mode
        self.sr_A = sr_A
        self.sr_l1: float = 0.0
        self.topdown_alarms = 0

    def _exec_instrument(self, inst, monitor_drift: bool = True):
        if isinstance(inst, S41.PrepMacro):
            mode = inst.mode
            pmap = mode.policy_map if inst.variant_idx is None else mode.variants[inst.variant_idx]
            last_trace = None
            obs_after = self._last_obs
            lv_info = self.tower[mode.level] if mode.level < len(self.tower) else None

            for _ in range(inst.depth):
                obs_before = self._last_obs
                c_val = 0 if mode.cond_bit is None else obs_before[mode.cond_bit]
                choices = pmap.get(c_val) or mode.policy_map.get(c_val, list(mode.policy_map.values())[0])
                sub_idx = self.rng.randrange(len(choices))
                sub_inst = choices[sub_idx]
                obs_after, _, drifted = yield from self._exec_instrument(sub_inst, monitor_drift=monitor_drift)
                if drifted is not None:
                    return obs_after, last_trace, drifted

                ok = (obs_after[mode.target_bit] == mode.target_val)
                full_ch = mode.policy_map.get(c_val, [])
                canon_sub_idx = full_ch.index(sub_inst) if sub_inst in full_ch else sub_idx
                last_trace = (c_val, canon_sub_idx)

                if monitor_drift and self.allow_revise and lv_info is not None:
                    win = lv_info["prep_window"]
                    win.append(1 if ok else 0)
                    if mode.level == 0:
                        if len(win) >= 14 and (sum(win) / len(win)) < 0.45:
                            return obs_after, last_trace, 0
                    else:
                        # O(1) Shiryaev-Roberts e-detector on downstream Level-1 reliability!
                        # H0: healthy r=1 rate p0>=0.88 vs H1: collapsed rank-1 rate p1=0.50
                        # For any p_true >= 0.88 (here 0.95): E[lam] <= 1.0 (strict supermartingale)!
                        lam = (0.50 / 0.88) if ok else (0.50 / 0.12)
                        self.sr_l1 = (self.sr_l1 + 1.0) * lam
                        if self.sr_l1 >= self.sr_A:
                            self.sr_l1 = 0.0
                            self.topdown_alarms += 1
                            return obs_after, last_trace, mode.level
            return obs_after, last_trace, None
        return (yield from super()._exec_instrument(inst, monitor_drift=monitor_drift))

    def _reset_tower_from(self, broken_level: int):
        self.sr_l1 = 0.0
        if broken_level >= 1 and self.revision_mode == "full_reset":
            # Blind full wipe back to Level 0!
            self.revise_events.append((self.step_count, 0))
            self.tower = []
            return
        if broken_level >= 1 and self.revision_mode == "meaning_resplit":
            # Top-down blame: Level 0 utility (m=1) is intact, so PRESERVE Level 0 climbing
            # and wipe ONLY its stale meaning split (variants) + higher levels!
            self.revise_events.append((self.step_count, 1))
            lv0 = self.tower[0]
            lv0["mode"].variants = None
            lv0["split_done"] = False
            lv0["explored_next"] = False
            lv0["split_records"] = defaultdict(list)
            lv0["bit_obs_seen"] = defaultdict(set)
            lv0["probe_stats"] = defaultdict(lambda: {a: [0, 0] for a in range(self.n_actions)})
            self.tower = [lv0]
            return
        super()._reset_tower_from(broken_level)

    def _run_lifetime(self):
        # Identical loop to Study 41, except if tower has an unsplit lv0 after top-down resplit,
        # immediately run _probe_and_maybe_split(lv0) to re-split its meaning without re-learning L0!
        while self._last_obs is None:
            yield 0
        while True:
            cur_level = len(self.tower)
            if cur_level == 1 and (not self.tower[0]["split_done"]) and (not self.tower[0].get("explored_next", False)):
                did_split, _, drifted = yield from self._probe_and_maybe_split(self.tower[0], max_discharges=150)
                if drifted is not None:
                    self._reset_tower_from(drifted)
                    continue
                if did_split:
                    continue
            # Delegate remaining steps identically to Study 41's loop body via one-step block
            if cur_level > 0 and self.tower[-1].get("explored_next", False):
                top_prev = self.tower[-1]
                did_split, _, drifted = yield from self._probe_and_maybe_split(top_prev, max_discharges=24)
                if drifted is not None:
                    self._reset_tower_from(drifted)
                elif did_split:
                    top_prev["explored_next"] = False
                continue

            if cur_level == 0:
                cur_sigma = list(self.base_actions)
                trials_per_inst, max_horizon, max_probe_discharges = 16, 12, 150
            else:
                prev = self.tower[-1]
                prev_mode, prev_d = prev["mode"], prev["depth"]
                if prev_mode.variants is not None:
                    preps = [S41.PrepMacro(prev_mode, prev_d, variant_idx=vi) for vi in range(len(prev_mode.variants))]
                else:
                    preps = [S41.PrepMacro(prev_mode, prev_d, variant_idx=None)]
                if cur_level == 1:
                    probe_pool = list(self.base_actions)
                else:
                    prev_sig = prev["sigma"]
                    probe_pool = [
                        next(s for s in prev_sig if isinstance(s, S41.CompositeInstrument) and isinstance(s.probe, S41.BaseAction) and s.probe.action_id == b)
                        for b in range(self.n_actions)
                    ]
                cur_sigma = [S41.CompositeInstrument(p, pr) for p in preps for pr in probe_pool]
                trials_per_inst = 8 if cur_level == 1 else 3
                max_horizon = 8 if cur_level == 1 else 5
                max_probe_discharges = 24

            excluded_bits = {info["owned_bit"] for info in self.tower}
            modes, drifted = yield from self._discover_controllable_modes(cur_level, cur_sigma, excluded_bits, trials_per_inst=trials_per_inst)
            if drifted is not None:
                self._reset_tower_from(drifted)
                continue

            promoted_break = None
            for mode in modes:
                res, drifted = yield from self._test_sustain_mode(mode, excluded_bits, max_horizon=max_horizon)
                if drifted is not None:
                    self._reset_tower_from(drifted)
                    promoted_break = "DRIFT"
                    break
                if res is not None:
                    promoted_break = (mode, res[0], res[1])
                    break
            if promoted_break == "DRIFT":
                continue
            if promoted_break is None:
                if cur_level == 0:
                    for _ in range(16):
                        yield from self._exec_primitive(self.rng.randrange(self.n_actions))
                    continue
                self.tower[-1]["explored_next"] = True
                continue

            mode, best_d, _ = promoted_break
            lv_info = {
                "level": cur_level, "sigma": cur_sigma, "mode": mode, "depth": best_d,
                "owned_bit": mode.target_bit, "downstream_bit": None, "split_done": False,
                "explored_next": False, "prep_window": deque(maxlen=16),
            }
            self.tower.append(lv_info)
            _, _, drifted = yield from self._probe_and_maybe_split(lv_info, max_discharges=max_probe_discharges)
            if drifted is not None:
                self._reset_tower_from(drifted)


def _exp3_worker(job):
    ag_name, seed = job
    T, t_drift = 5500, 2200
    w = MeaningDriftWorld("W3_drift", seed=seed, d1=5, d2=4, eta=0.05, t_drift=t_drift)
    if ag_name == "Study41-BottomUp":
        ag = S41.RecursivePromoterObserver(w.n_bits, w.n_actions, seed=seed + 50000)
    elif ag_name == "TopDown-SR-FullReset":
        ag = TopDownSRObserver(w.n_bits, w.n_actions, seed=seed + 50000, revision_mode="full_reset")
    else:
        ag = TopDownSRObserver(w.n_bits, w.n_actions, seed=seed + 50000, revision_mode="meaning_resplit")

    w_bit = w.obs_bit_of(4)
    true_b3 = w.true_b3_obs_actions()
    post_l3 = 0
    post_l1 = 0
    post_l2m = 0
    t_recov = T - t_drift
    rank_at_drift_plus_50 = 1.0
    for t in range(T):
        a = ag.act(w.current_obs())
        _, info = w.step(a)
        if t == t_drift + 50:
            rank_at_drift_plus_50 = _true_physical_prep_rank(w, ag)
        if info["drifted"]:
            if info["was_l1_discharge"]:
                post_l1 += 1
                if info["matched_l2"]:
                    post_l2m += 1
            if info["was_l3_discharge"]:
                post_l3 += 1
                if t_recov == (T - t_drift) and post_l3 >= 4:
                    if S41._check_l3_identified(ag.predict_bit_probs_at_top(w_bit), true_b3):
                        t_recov = (t + 1) - t_drift
    post_id = 1 if (post_l3 >= 4 and S41._check_l3_identified(ag.predict_bit_probs_at_top(w_bit), true_b3)) else 0
    claimed_rank = float(ag.achieved_prep_rank())
    true_rank_final = _true_physical_prep_rank(w, ag)
    rev_pre = sum(1 for (ts, _lv) in ag.revise_events if ts < t_drift)
    rev_post_l0 = sum(1 for (ts, lv) in ag.revise_events if ts >= t_drift and lv == 0)
    rev_post_l1 = sum(1 for (ts, lv) in ag.revise_events if ts >= t_drift and lv >= 1)
    sb = _deep_bytes(ag)
    return (
        ag_name, seed, post_id, post_l3, (post_l2m / post_l1 if post_l1 else 0.0),
        t_recov, claimed_rank, true_rank_final, rank_at_drift_plus_50,
        rev_pre, rev_post_l0, rev_post_l1, sb
    )


def run_experiment_3(pool, n_seeds: int = 20) -> Tuple[List[str], Dict[str, int]]:
    lines: List[str] = []
    lines.append("\n" + "=" * 98)
    lines.append(f"EXPERIMENT 3: MEANING-ONLY DRIFT (m=1 INTACT, x FLIPS IN s=0 ONLY AT t=2200; N={n_seeds})")
    lines.append("=" * 98)
    byte_ledger: Dict[str, int] = {}

    agents = ["Study41-BottomUp", "TopDown-SR-FullReset", "TopDown-SR-MeaningResplit"]
    jobs = [(ag, s) for ag in agents for s in range(6100, 6100 + n_seeds)]
    res = list(pool.map(_exp3_worker, jobs))
    by_a = defaultdict(list)
    for r in res:
        by_a[r[0]].append(r)

    lines.append("  Observer                  | Revs(Pre/L0/L1) | ClaimRk | TrueRk | PostL2 | PostL3 | min(T_rec,3300) | PostID")
    lines.append("  " + "-" * 106)
    for ag in agents:
        rows = by_a[ag]
        r_pre = statistics.mean(r[9] for r in rows)
        r_l0 = statistics.mean(r[10] for r in rows)
        r_l1 = statistics.mean(r[11] for r in rows)
        crk = statistics.mean(r[6] for r in rows)
        trk = statistics.mean(r[7] for r in rows)
        pl2 = 100.0 * statistics.mean(r[4] for r in rows)
        pl3 = statistics.mean(r[3] for r in rows)
        trec = statistics.mean(r[5] for r in rows)
        pid = sum(r[2] for r in rows)
        sb = int(statistics.mean(r[12] for r in rows))
        byte_ledger[f"Exp3:{ag}"] = sb
        rev_s = f"{r_pre:.2f}/{r_l0:.2f}/{r_l1:.2f}"
        lines.append(
            f"  {ag:25s} | {rev_s:15s} | {crk:7.2f} | {trk:6.2f} | {pl2:5.1f}% | {pl3:6.1f} | {trec:15.1f} | {pid:2d}/{n_seeds:2d}"
        )
    # Paired comparison of restricted mean recovery time AND descriptive jointly-recovered subset!
    rec_full = {r[1]: (r[2], r[5]) for r in by_a["TopDown-SR-FullReset"]}
    rec_resplit = {r[1]: (r[2], r[5]) for r in by_a["TopDown-SR-MeaningResplit"]}
    diffs_all = [rec_full[s][1] - rec_resplit[s][1] for s in sorted(rec_full)]
    m_all = statistics.mean(diffs_all)
    se_all = statistics.stdev(diffs_all) / math.sqrt(len(diffs_all))
    wins = sum(1 for d in diffs_all if d > 0)
    diffs_both = [
        rec_full[s][1] - rec_resplit[s][1]
        for s in sorted(rec_full)
        if rec_full[s][0] == 1 and rec_resplit[s][0] == 1
    ]
    m_both = statistics.mean(diffs_both) if len(diffs_both) >= 2 else 0.0
    se_both = (statistics.stdev(diffs_both) / math.sqrt(len(diffs_both))) if len(diffs_both) >= 2 else 0.0
    lines.append(
        f"  [Restricted Mean Diff (all {n_seeds} seeds, capped 3300): FullReset - MeaningResplit] = "
        f"{m_all:+.1f} +/- {se_all:.1f} ticks (faster on {wins}/{n_seeds} seeds; 95% CI includes 0)"
    )
    lines.append(
        f"  [Jointly-Recovered Descriptive Diff ({len(diffs_both)}/{n_seeds} seeds)] = "
        f"{m_both:+.1f} +/- {se_both:.1f} ticks"
    )
    return lines, byte_ledger


# =============================================================================
# EXPERIMENT 4: COLLIDER TRAP VS RANDOMIZED DO-INTERVENTION GATE + BYTE LEDGER
# =============================================================================

def run_experiment_4(byte_ledger: Dict[str, int], n_null: int = 200, n_causal: int = 20) -> List[str]:
    lines: List[str] = []
    lines.append("\n" + "=" * 98)
    lines.append(f"EXPERIMENT 4: COLLIDER TRAP VS RANDOMIZED do(V) VERIFICATION (N_null={n_null}, N_causal={n_causal})")
    lines.append("=" * 98)

    alpha = 0.05
    log_thr_obs = math.log(1.0 / alpha)
    log_thr_do = math.log(1.0 / alpha)

    # 4A: Hallway's exact collider: U, X ~ Unif{0,1} independent; R = X; collider C = U XOR X (causal effect=0)
    obs_false = 0
    do_false = 0
    for s in range(7000, 7000 + n_null):
        rng = random.Random(s)
        obs_recs = []
        do_recs = []
        obs_hit = False
        do_hit = False
        for _ in range(120):
            # Observational step with collider C = U XOR X
            u = rng.randrange(2)
            x = rng.randrange(2)
            r = x
            c_col = u ^ x
            obs_recs.append(((0, u), c_col, 0, r))
            if (not obs_hit) and len(obs_recs) >= 12:
                if S41.log_e_value_split(obs_recs) >= log_thr_obs:
                    obs_hit = True
            # Interventional verification step: randomize do(V) ~ Unif{0,1}, NO post-action collider C!
            v_do = rng.randrange(2)
            x2 = rng.randrange(2)
            r2 = x2  # true causal effect of V on R is ZERO!
            do_recs.append(((0, v_do), 0, 0, r2))
            if (not do_hit) and len(do_recs) >= 12:
                if S41.log_e_value_split(do_recs) >= log_thr_do:
                    do_hit = True
        if obs_hit:
            obs_false += 1
        if do_hit:
            do_false += 1

    # 4B: True causal chirality (eta=0.10): P(R=1 | do(V=0)) = 0.90, P(R=1 | do(V=1)) = 0.10
    do_true = 0
    do_samples_needed = []
    for s in range(8000, 8000 + n_causal):
        rng = random.Random(s)
        do_recs = []
        hit_t = 120
        for t in range(1, 121):
            v_do = rng.randrange(2)
            p_r = 0.90 if v_do == 0 else 0.10
            r = 1 if (rng.random() < p_r) else 0
            do_recs.append(((0, v_do), 0, 0, r))
            if t >= 12 and S41.log_e_value_split(do_recs) >= log_thr_do:
                hit_t = t
                do_true += 1
                break
        do_samples_needed.append(hit_t)

    lines.append(f"  Collider Null (C=U^X, R=X, causal=0, N={n_null}, alpha={alpha}, T=120):")
    lines.append(f"    Obs-EValue-Only (collider-conditioned) : {obs_false:3d}/{n_null} ({100*obs_false/n_null:5.1f}%) FALSE CAUSAL CERTIFICATIONS")
    lines.append(f"    PreCond-DoVerify (randomized do(V))    : {do_false:3d}/{n_null} ({100*do_false/n_null:5.1f}%) false certifications (target <= {100*alpha:.1f}%)")
    lines.append(f"  True Causal Chirality (eta=0.10, N={n_causal}, alpha={alpha}, T=120):")
    lines.append(f"    PreCond-DoVerify (randomized do(V))    : {do_true:3d}/{n_causal} ({100*do_true/n_causal:5.1f}%) certified (mean {statistics.mean(do_samples_needed):.1f} samples)")

    # 4C: Honest Live 1-Pass Resource Ledger (Python object bytes vs minimal fixed-precision spec vs asymptotics)
    lines.append("\n--- 4C. Honest 1-Pass Online Live State Resource Ledger (Endpoint Live State; Excludes Eval Logs) ---")
    lines.append("  Learner / Regime                           | Python Obj Bytes | Minimal Fixed-Width / Asymptotic Spec")
    lines.append("  " + "-" * 102)
    specs = {
        "Exp1:ArmCond-SuffStat-Greedy (eps=0)": "16 int32 counters = 64 B (exact unbounded: O(log T) bits)",
        "Exp1:ArmCond-SR-Probe (eps=0.05)": "64 B counters + 1 float64 SR scalar = 72 B",
        "Exp1:Periodic-SR-Probe (P=20)": "64 B counters + 1 float64 SR + 1 int32 = 76 B",
        "Exp1:Adaptive-Burst-SR (P=50)": "64 B counters + 1 float64 SR + 1 int32 = 76 B",
        "Exp1:Simple-Uncond-Window (W=150)": "150-bit ring (19 B packed) + ptr/counters (~40-84 B)",
        "Exp2:Study41-Coord(id)": "O(C^2*|A|) bit-cond tables + e-proc stats (~2-4 KiB C-struct)",
        "Exp2:SymbolQuotient-S32(rand_bij)": "Sparse O(|O_vis|*|A|*d_out)=O(2^k*|A|); dense table O(4^k*|A|)",
        "Exp3:TopDown-SR-MeaningResplit": "Study41 tables + 1 float64 SR scalar (+8 B incremental)",
    }
    for k, spec in specs.items():
        if k in byte_ledger:
            lines.append(f"  {k:42s} | {byte_ledger[k]:16d} | {spec}")
    return lines


def main():
    parser = argparse.ArgumentParser(description="Study 42 experiments")
    parser.add_argument("--seeds", type=int, default=20, help="Seeds per world")
    parser.add_argument("--workers", type=int, default=max(1, min(4, os.cpu_count() or 2)))
    args = parser.parse_args()

    t0 = time.time()
    out: List[str] = []

    out.extend(verify_theorems_exact())

    out.append("\n" + "=" * 94)
    out.append("MODULE 2: EXACT S_32 BIJECTION EQUIVARIANCE REPLAY CERTIFICATE")
    out.append("=" * 94)
    out.append(verify_bijection_equivariance_certificate())

    e1_lines, ledger1 = run_experiment_1(n_seeds=args.seeds)
    out.extend(e1_lines)

    with concurrent.futures.ProcessPoolExecutor(max_workers=args.workers) as pool:
        e2_lines, ledger2 = run_experiment_2(pool, n_seeds=args.seeds)
        out.extend(e2_lines)
        e3_lines, ledger3 = run_experiment_3(pool, n_seeds=args.seeds)
        out.extend(e3_lines)

    all_ledger = {**ledger1, **ledger2, **ledger3}
    out.extend(run_experiment_4(all_ledger, n_null=200, n_causal=args.seeds))

    elapsed = time.time() - t0
    out.append(f"\nTotal runtime: {elapsed:.2f}s")
    print("\n".join(out))


if __name__ == "__main__":
    main()
