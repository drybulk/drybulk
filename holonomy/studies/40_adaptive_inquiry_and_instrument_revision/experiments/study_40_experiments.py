#!/usr/bin/env python3
"""
Study 40: Adaptive Inquiry, Duhem-Quine Triangle Factorization, and Self-Revising Instruments.

Pure Python 3.12 stdlib only (zero external dependencies).

Modules:
  1. Exact Rational Verification of Theorems 40.1 & 40.2:
     - 1A: Signed 3-leg Duhem-Quine triangle law, exact inversion, Z_2 gauge invariance.
     - 1B: Orientation-anchor necessity (k=5 unanchored views, 32 outcomes, exact Z_2 invariance)
           and S_L permutation-gauge invariance for L-state unanchored sensors.
     - 1C: Correlated-disturbance observational indistinguishability (Theorem 40.1(d)).
     - 1D: Exact gated match covariance identity (Theorem 40.2(a)).
     - 1E: Exact online log-loss separation identity E[l_cold - l_mod] = I(Y; S | H) (Theorem 40.2(b)).
     - 1F: Exact L-state audit vs. sequential switch-probe threshold: (L-2)/2 vs 1 tick (Theorem 40.2(c)).
  2. Strict Phase-Blindness & Context-Label-Invariance Replay Certificate + 4-World Multi-Seed
     Lifelong Benchmark (20 seeds each, K=8 levers, L=5 states/switches => 40 compound procedures,
     M=6 targets + unseen target Y^(M+1)) comparing our single unified phase-blind observer (Comp-VOI)
     against 6 competent baselines:
       - Direct-Joint-Pooled (competent shared-action Bayesian + UCB explorer over L*K flat arms)
       - Direct-PerTarget (parity-aware contextual Beta-Bernoulli per target)
       - Frozen-R1 (ablates upstream R_1 & gate revision in novel context)
       - Target-Blaming (freezes R_1 & gate in novel context, blames downstream s_m)
       - Fixed-Policy-RevR1 (revises R_1 honestly, but keeps old inquiry procedure)
       - Oracle (exact true parameters & optimal inquiry action)
  3. Honest Boundary, Scaling & Impossibility Controls:
       - Control 3A: Correlated Downstream Disturbance D_t (Theorem 40.1(d)) — Comp-NoAudit vs Comp-VOI.
       - Control 3B: Scaling Sweep over levers K in {2, 4, 8, 12, 16} and targets M in {1, 3, 6} on World A.
       - Control 3C: Composition-Gate Break (World E: gate law G[x, b] itself shifts while lever X stays healthy)
                     — testing whether Comp-VOI revises its own composition law R_comp!
"""

from __future__ import annotations
from concurrent.futures import ProcessPoolExecutor
from fractions import Fraction
import math
import os
import random
import statistics
import time


# =============================================================================
# Helper math (pure stdlib)
# =============================================================================

LN2 = math.log(2.0)


def h2(p: float) -> float:
    """Binary entropy in nats."""
    if p <= 1e-15 or p >= 1.0 - 1e-15:
        return 0.0
    return -(p * math.log(p) + (1.0 - p) * math.log(1.0 - p))


def log_loss_bernoulli(p_one: float, y: int) -> float:
    p = min(max(p_one, 1e-12), 1.0 - 1e-12)
    return -math.log(p if y == 1 else (1.0 - p))


def _norm(v: list[float]) -> list[float]:
    s = sum(v)
    if s <= 0.0:
        n = len(v)
        return [1.0 / n] * n
    inv = 1.0 / s
    return [x * inv for x in v]


def _mix_uniform(v: list[float], eps: float) -> list[float]:
    n = len(v)
    u = eps / n
    om = 1.0 - eps
    return [om * x + u for x in v]


# =============================================================================
# MODULE 1: Exact Rational Verification of Theorems 40.1 & 40.2
# =============================================================================

def run_module_1():
    print("=" * 88)
    print("MODULE 1: EXACT RATIONAL (Fraction) & FLOATING-POINT VERIFICATION OF THEOREMS 40.1 & 40.2")
    print("=" * 88)

    # --- 1A: Exact Signed Triangle Joint Law & Inversion ---
    s0, s1, s2 = Fraction(4, 5), Fraction(3, 4), Fraction(-2, 3)

    def signed_joint(sa, sb1, sb2):
        pA = {1: (1 + sa) / 2, -1: (1 - sa) / 2}
        p1 = {1: (1 + sb1) / 2, -1: (1 - sb1) / 2}
        p2 = {1: (1 + sb2) / 2, -1: (1 - sb2) / 2}
        dist = {(x1, x2): Fraction(0) for x1 in (-1, 1) for x2 in (-1, 1)}
        for a, wa in pA.items():
            for b1, w1 in p1.items():
                for b2, w2 in p2.items():
                    dist[(a * b1, a * b2)] += wa * w1 * w2
        return dist

    dist = signed_joint(s0, s1, s2)
    r01 = sum(x1 * w for (x1, x2), w in dist.items())
    r02 = sum(x2 * w for (x1, x2), w in dist.items())
    r12 = sum(x1 * x2 * w for (x1, x2), w in dist.items())
    assert r01 == s0 * s1 and r02 == s0 * s2 and r12 == s1 * s2
    for (x1, x2), w in dist.items():
        assert w == Fraction(1, 4) * (1 + r01 * x1 + r02 * x2 + r12 * x1 * x2)
    assert (r01 * r02) / r12 == s0 * s0
    assert (r01 * r12) / r02 == s1 * s1
    assert (r02 * r12) / r01 == s2 * s2
    assert signed_joint(-s0, -s1, -s2) == dist
    # Boundary singular fiber check: (r01, r02, r12) = (0, 0, 1) has exactly 2 discrete solutions (0,1,1) and (0,-1,-1)
    assert signed_joint(Fraction(0), Fraction(1), Fraction(1)) == signed_joint(Fraction(0), Fraction(-1), Fraction(-1))
    print(f"[1A] Exact rational signed triangle & inversion: PASS (s0^2={s0*s0}, r01*r02/r12={(r01*r02)/r12}, Z2 gauge & boundary check exact)")

    # --- 1B: Orientation-Anchor Necessity (k=5 unanchored views -> exact Z_2 invariance) ---
    def multi_instrument_joint(s_vec):
        k = len(s_vec)
        dist_k = {}
        for bits in range(1 << k):
            xs = [1 if (bits >> i) & 1 else -1 for i in range(k)]
            prob = Fraction(0)
            for z in (-1, 1):
                term = Fraction(1, 2)
                for i in range(k):
                    ei = z * xs[i]
                    term *= (1 + s_vec[i]) / 2 if ei == 1 else (1 - s_vec[i]) / 2
                prob += term
            dist_k[tuple(xs)] = prob
        return dist_k

    s_five = [Fraction(4, 5), Fraction(3, 5), Fraction(-7, 10), Fraction(2, 3), Fraction(1, 2)]
    assert multi_instrument_joint(s_five) == multi_instrument_joint([-v for v in s_five])
    print("[1B] Exact rational orientation-anchor symmetry (k=5 unanchored views, 32 outcomes): max|P(+s)-P(-s)| = 0 -> PASS")

    # --- 1C: Correlated-Disturbance Impossibility (Theorem 40.1(d) & Gated-Blanking Corollary 40.1(d')) ---
    sD = Fraction(1, 2)
    dist_worldA = signed_joint(s0 * sD, s1, s2)
    dist_worldB = {(x1, x2): Fraction(0) for x1 in (-1, 1) for x2 in (-1, 1)}
    for a, wa in ((1, (1 + s0) / 2), (-1, (1 - s0) / 2)):
        for dd, wd in ((1, (1 + sD) / 2), (-1, (1 - sD) / 2)):
            for b1, w1 in ((1, (1 + s1) / 2), (-1, (1 - s1) / 2)):
                for b2, w2 in ((1, (1 + s2) / 2), (-1, (1 - s2) / 2)):
                    dist_worldB[(a * dd * b1, a * dd * b2)] += wa * wd * w1 * w2
    assert dist_worldA == dist_worldB
    # Gated blanking Corollary 40.1(d'): Z_eff = Z * (1 - D) with Z~Bern(q), D~Bern(d) == undisturbed Bern(q*(1-d))
    q_open, d_blank = Fraction(19, 20), Fraction(13, 20)
    s_vec3 = (Fraction(9, 10), Fraction(4, 5), Fraction(7, 10))
    def gated_joint(q_eff):
        out = {}
        for bits in range(8):
            ys = [(bits >> m) & 1 for m in range(3)]
            p1 = Fraction(1)
            for m in range(3):
                pm = (1 + s_vec3[m]) / 2 if ys[m] == 1 else (1 - s_vec3[m]) / 2
                p1 *= pm
            out[tuple(ys)] = q_eff * p1 + (1 - q_eff) * Fraction(1, 8)
        return out
    # Explicit sum over (Z, D) in {0,1}^2
    dist_blank = {tuple((bits >> m) & 1 for m in range(3)): Fraction(0) for bits in range(8)}
    for z, pz in ((1, q_open), (0, 1 - q_open)):
        for dd, pd in ((1, d_blank), (0, 1 - d_blank)):
            for bits in range(8):
                ys = tuple((bits >> m) & 1 for m in range(3))
                if z == 1 and dd == 0:
                    p1 = Fraction(1)
                    for m in range(3):
                        p1 *= (1 + s_vec3[m]) / 2 if ys[m] == 1 else (1 - s_vec3[m]) / 2
                    dist_blank[ys] += pz * pd * p1
                else:
                    dist_blank[ys] += pz * pd * Fraction(1, 8)
    assert dist_blank == gated_joint(q_open * (1 - d_blank))
    print("[1C] Exact rational correlated-disturbance equivalence (multiplicative & gated-blanking M=3): max diff = 0 -> PASS")

    # --- 1D: Exact Gated Match Covariance Identity (Theorem 40.2(a), conditionally uncorrelated in Z=1 & Z=0) ---
    p_gate = Fraction(3, 5)
    sg1, sg2 = Fraction(9, 10), Fraction(4, 5)
    EA1 = p_gate * (1 + sg1) / 2 + (1 - p_gate) * Fraction(1, 2)
    EA2 = p_gate * (1 + sg2) / 2 + (1 - p_gate) * Fraction(1, 2)
    EA1A2 = p_gate * ((1 + sg1) / 2) * ((1 + sg2) / 2) + (1 - p_gate) * Fraction(1, 4)
    cov_exact = EA1A2 - EA1 * EA2
    cov_formula = Fraction(1, 4) * p_gate * (1 - p_gate) * sg1 * sg2
    assert cov_exact == cov_formula
    print(f"[1D] Exact rational gated match covariance: exact={cov_exact} == (1/4)p(1-p)s1*s2={cov_formula} -> PASS")

    # --- 1E: IEEE-754 Floating-Point Check of Log-Loss Separation Identity E[l_cold - l_mod] = I(Y2; X1) ---
    a_val, ss1, ss2 = 0.85, 0.90, 0.90
    q_match = 0.5 * (1.0 + (a_val ** 2) * ss1 * ss2)
    p_same = 0.5 * q_match
    p_diff = 0.5 * (1.0 - q_match)
    mi = 2.0 * p_same * math.log(p_same / 0.25) + 2.0 * p_diff * math.log(p_diff / 0.25)
    loss_diff = LN2 - h2(q_match)
    assert abs(mi - loss_diff) < 1e-14
    print(f"[1E] IEEE-754 float log-loss identity check: E[l_cold - l_mod]={loss_diff:.8f} == I(Y2;X1)={mi:.8f} (err={abs(mi-loss_diff):.1e}) -> PASS")

    # --- 1F: Exact L-State Audit vs. Sequential Switch-Probe Threshold (Theorem 40.2(c)) ---
    thresholds = {}
    for L in (2, 3, 4, 5, 6):
        seq_wasted = sum(Fraction(k - 1, L - 1) for k in range(1, L))
        assert seq_wasted == Fraction(L - 2, 2)
        thresholds[L] = seq_wasted
    print(f"[1F] Exact rational L-state wasted-tick threshold: "
          + ", ".join(f"L={L}:{thresholds[L]}" for L in (2, 3, 4, 5, 6))
          + " (strict audit win for L>=5) -> PASS\n")


# =============================================================================
# WORLD: L-State Compositional Shared-Instrument World (L = 5)
# =============================================================================

L_STATES = 5            # X_t in {0,1,2,3,4}, local switch b_t in {0,1,2,3,4}
P_CLEAN = 0.95          # P(X = h | clean lever in state h)
P_OFF = (1.0 - P_CLEAN) / (L_STATES - 1)
# Precompute P(X = x | h) for h in {0..L-1 (clean states), L (uniform noise)}
PX_GIVEN_H: tuple[tuple[float, ...], ...] = tuple(
    tuple(P_CLEAN if x == h else P_OFF for x in range(L_STATES))
    for h in range(L_STATES)
) + (tuple(1.0 / L_STATES for _ in range(L_STATES)),)
N_HYPS = L_STATES + 1   # 6 hypotheses per lever: {clean_0, ..., clean_4, noise}
S_GRID = (0.00, 0.50, 0.90)
D_GRID = (0.00, 0.65)


class CompositionalInstrumentWorld:
    """
    Lifelong world with K levers a in {0..K-1}, L=5 latent physical states X_t in {0..4},
    L=5 local switch settings b_t in {0..4}, context IDs C_t, a hidden compositional gate
    table G_c[x][b] in {0, 1} (bijective matching sigma(x) in baseline contexts, randomized
    per seed!), and M downstream targets Y^(m)_t (+ 1 unseen target arriving late).

    Early life (t < t_novel): contexts c in {0, 1, 2, 3, 4} occur naturally (with c=0 primary
    at 44% and c=1..4 at 14% each), where lever a_c = levers[c % K] produces clean X = c.
    At hidden random time t_novel: a novel context c_novel (= 5, or any remapped ID!) begins
    occurring (85% c_novel, 15% recurrence of earlier contexts). The observer NEVER sees
    t_novel or phase labels — only the integer c_t and W_t!
    """

    def __init__(
        self,
        scenario: str,
        seed: int,
        K: int = 8,
        M: int = 6,
        t_novel: int | None = None,
        t_new_target: int | None = None,
        context_map: tuple[int, ...] | None = None,
    ):
        self.scenario = scenario
        self.K = K
        self.M = M
        self.rng = random.Random(seed)
        self.t = 0
        self.context_map = context_map if context_map is not None else (0, 1, 2, 3, 4, 5)
        self.novel_cid = self.context_map[5]

        # Randomize lever assignments and hidden gate permutation sigma: {0..4} -> {0..4}
        levers = list(range(K))
        self.rng.shuffle(levers)
        self.levers = levers
        self.a_primary = levers[0]
        self.a_backup = levers[-1]  # distinct from levers[0] for all K>=2 (and unused in C=0..4 if K>=6!)

        sigma = list(range(L_STATES))
        self.rng.shuffle(sigma)
        self.sigma = sigma

        self.thetas = [self.rng.randint(0, 1) for _ in range(M + 1)]
        self.t_novel = t_novel if t_novel is not None else self.rng.randint(180, 215)
        self.t_new_target = t_new_target if t_new_target is not None else (self.t_novel + 55)

        # Configure per-context lever hypotheses h_a(c) in {0..4, 5=noise}, gate table G_c, s_m(c), d(c)
        base_gate = [[1 if b == sigma[x] else 0 for b in range(L_STATES)] for x in range(L_STATES)]
        self.lever_h: dict[int, list[int]] = {}
        self.gate: dict[int, list[list[int]]] = {}
        self.s_target: dict[int, list[float]] = {}
        self.d_prob: dict[int, float] = {}

        # Early contexts 0..4: lever[idx % K] emits clean X = idx; all others noise
        for idx in range(L_STATES):
            cid = self.context_map[idx]
            hs = [L_STATES] * K
            hs[levers[idx % K]] = idx
            self.lever_h[cid] = hs
            self.gate[cid] = [list(row) for row in base_gate]
            self.s_target[cid] = [0.90] * (M + 1)
            self.d_prob[cid] = 0.0

        # Use a separate deterministic RNG for scenario-specific novel-context choices so
        # ALL 6 scenarios share the EXACT same early-life stream on every seed (paired control)!
        sc_rng = random.Random(seed * 31 + 17)
        primary_seen_states = {idx for idx in range(L_STATES) if levers[idx % K] == self.a_primary}
        unseen_for_primary = [x for x in range(L_STATES) if x not in primary_seen_states]
        self.x_shift = sc_rng.choice(unseen_for_primary)

        # Novel context c_novel
        cn = self.novel_cid
        self.gate[cn] = [list(row) for row in base_gate]
        self.s_target[cn] = [0.90] * (M + 1)
        self.d_prob[cn] = 0.0

        if scenario == "A_shift":
            # Primary lever a_primary shifts to state x_shift (NEVER emitted by a_primary before!);
            # all other levers are noise. So (a_primary, sigma[x_shift]) is a NEVER-SEEN-OPEN unique optimum!
            hs = [L_STATES] * K
            hs[self.a_primary] = self.x_shift
            self.lever_h[cn] = hs
        elif scenario == "B_breakdown":
            # Primary lever a_primary breaks to uniform noise; backup lever a_backup becomes clean at x_bak!
            hs = [L_STATES] * K
            x_bak = sc_rng.randint(0, L_STATES - 1)
            hs[self.a_backup] = x_bak
            self.lever_h[cn] = hs
        elif scenario == "C_target_fault":
            # Instrument & gate identical to C=0; ONLY target 0 degrades to s_0 = 0.0!
            self.lever_h[cn] = list(self.lever_h[self.context_map[0]])
            self.s_target[cn][0] = 0.0
        elif scenario == "D_sham":
            # Pure sham context change: physics 100% identical to C=0!
            self.lever_h[cn] = list(self.lever_h[self.context_map[0]])
        elif scenario == "E_gate_break":
            # Lever a_primary stays 100% healthy (X=0), BUT gate row G[0, :] shifts to a new switch b_new!
            self.lever_h[cn] = list(self.lever_h[self.context_map[0]])
            old_b = sigma[0]
            new_b = (old_b + 1 + sc_rng.randint(0, L_STATES - 2)) % L_STATES
            self.gate[cn][0] = [1 if b == new_b else 0 for b in range(L_STATES)]
            self.new_gate_b = new_b
        elif scenario == "F_corr_disturb":
            # Control 3A: Lever a_primary & gate stay 100% healthy, yet correlated downstream disturbance
            # blanks ALL M targets simultaneously with prob 0.65!
            self.lever_h[cn] = list(self.lever_h[self.context_map[0]])
            self.d_prob[cn] = 0.65
        else:
            raise ValueError(f"Unknown scenario: {scenario}")

        self._sample_step_inputs()

    def _sample_step_inputs(self):
        if self.t < self.t_novel:
            # Primary context 0 at 44%, auxiliary contexts 1..4 at 14% each
            u = self.rng.random()
            if u < 0.44:
                self.c_t = self.context_map[0]
            else:
                idx = 1 + min(L_STATES - 2, int((u - 0.44) / 0.14))
                self.c_t = self.context_map[idx]
        else:
            if self.rng.random() < 0.85:
                self.c_t = self.novel_cid
            else:
                self.c_t = self.context_map[self.rng.randint(0, L_STATES - 1)]
        self.active_M = self.M if self.t < self.t_new_target else (self.M + 1)
        self.W_t = [self.rng.randint(0, 1) for _ in range(self.active_M)]

    def current_obs_header(self):
        return self.c_t, list(self.W_t), self.active_M

    def _sample_x(self, c: int, a: int) -> int:
        h = self.lever_h[c][a]
        probs = PX_GIVEN_H[h]
        u = self.rng.random()
        acc = 0.0
        for x in range(L_STATES):
            acc += probs[x]
            if u <= acc:
                return x
        return L_STATES - 1

    def true_probe_open_prob(self, c: int, a: int, b: int) -> float:
        h = self.lever_h[c][a]
        probs = PX_GIVEN_H[h]
        g = self.gate[c]
        return sum(probs[x] * g[x][b] for x in range(L_STATES))

    def oracle_best_probe(self, c: int) -> tuple[int, int]:
        best_ab = (0, 0)
        best_q = -1.0
        for a in range(self.K):
            for b in range(L_STATES):
                q = self.true_probe_open_prob(c, a, b)
                if q > best_q:
                    best_q = q
                    best_ab = (a, b)
        return best_ab

    def step(self, action):
        c = self.c_t
        kind = action[0]
        if kind == "audit_X":
            x = self._sample_x(c, action[1])
            out = ("X", x)
        elif kind == "probe":
            _, a, b = action
            x = self._sample_x(c, a)
            z = self.gate[c][x][b]
            disturbed = (self.d_prob[c] > 0.0) and (self.rng.random() < self.d_prob[c])
            ys = []
            for m in range(self.active_M):
                if z == 1 and not disturbed:
                    p_match = 0.5 * (1.0 + self.s_target[c][m])
                    true_y = self.W_t[m] ^ self.thetas[m]
                    y = true_y if self.rng.random() < p_match else (1 - true_y)
                else:
                    y = self.rng.randint(0, 1)
                ys.append(y)
            out = ("Y", ys)
        else:
            raise ValueError(f"Unknown action: {action}")

        self.t += 1
        self._sample_step_inputs()
        return out


# =============================================================================
# UNIFIED PHASE-BLIND COMPOSITIONAL OBSERVER (Comp-VOI) & ABLATIONS
# =============================================================================

def _eval_pred_gain_from_q(q_eff: float, s_confs: list[float]) -> float:
    tot = 0.0
    hq = 0.5 * q_eff
    for sc in s_confs:
        tot += LN2 - h2(0.5 + hq * sc)
    return tot


def _eval_pot_gain_from_q(q_eff: float, s_bars: list[float]) -> float:
    tot = 0.0
    hq = 0.5 * q_eff
    for sb in s_bars:
        tot += LN2 - h2(0.5 + hq * sb)
    return tot


H_PRIOR = tuple([0.50 / L_STATES] * L_STATES + [0.50])


def _mix_prior(v: list[float], prior: tuple[float, ...], eps: float) -> list[float]:
    om = 1.0 - eps
    return [om * v[i] + eps * prior[i] for i in range(len(v))]


class CompVOIObserver:
    """
    Single phase-blind online Bayesian observer with unified update U(b_t, u_t, o_t)
    and unified decision-theoretic VOI action selector pi(b_t, A_t).

    - ZERO phase labels, ZERO context-ID semantics, ZERO scheduled resets.
    - Learns:
        R_1:    lever state posterior h_post[c][a] over {clean_0..clean_4, noise}
                with balanced 50/50 clean-vs-noise prior H_PRIOR
        R_comp: completely general L x L binary gate table G[c][x][b] in (0, 1) (2^25 functions!)
                with evidence-weighted hierarchical pooling across seen contexts
        R_2:    target laws theta_m in {0, 1} and target reliabilities s_m(c) in S_GRID
        D:      shared downstream disturbance d(c) in D_GRID (separable from R_1 via audit_X!)

    Ablation flags (ONLY for matched ablation baselines, NEVER active in Comp-VOI / Comp-NoAudit):
      - allow_audit: if False -> Comp-NoAudit
      - ablation_mode/ablation_cid: simulates Frozen-R1 / Target-Blaming / Fixed-Policy-RevR1 / Comp-NoAudit-Post
    """

    def __init__(
        self,
        K: int,
        allow_audit: bool = True,
        ablation_mode: str | None = None,
        ablation_cid: int | None = None,
        horizon: float = 18.0,
        seed: int = 0,
    ):
        self.K = K
        self.allow_audit = allow_audit
        self.ablation_mode = ablation_mode  # None, 'frozen_r1', 'target_blaming', 'fixed_policy', 'no_audit_post'
        self.ablation_cid = ablation_cid
        self.horizon = horizon
        self.rng = random.Random(seed)

        self.seen_contexts: list[int] = []
        self.ctx_counts: dict[int, int] = {}
        self.h_post: dict[int, list[list[float]]] = {}      # c -> a -> dist over N_HYPS (6)
        self.g_post: dict[int, list[list[float]]] = {}      # c -> x -> b -> P(G[x,b]=1)
        self.g_ev: dict[int, list[list[float]]] = {}        # c -> x -> b -> accumulated obs weight
        self.s_post: dict[int, list[list[float]]] = {}      # c -> m -> dist over S_GRID
        self.d_post: dict[int, list[float]] = {}            # c -> dist over D_GRID
        self.theta_post: list[list[float]] = []             # m -> [P(theta=0), P(theta=1)]

        # Diagnostics (read-only)
        self.audit_count = 0
        self.audit_by_c: dict[int, int] = {}
        self._locked_ab: tuple[int, int] | None = None

    def _is_r1_frozen(self, c: int) -> bool:
        return (
            self.ablation_mode in ("frozen_r1", "target_blaming")
            and self.ablation_cid is not None
            and c == self.ablation_cid
        )

    def _pooled_gate_table(self) -> list[list[float]]:
        """Evidence-weighted hierarchical gate table pooled across all seen contexts."""
        g0 = 1.0 / L_STATES
        g_pool = [[g0] * L_STATES for _ in range(L_STATES)]
        for x in range(L_STATES):
            for b in range(L_STATES):
                num = 0.20 * g0
                den = 0.20
                for co in self.seen_contexts:
                    w = self.g_ev[co][x][b]
                    if w > 0.0:
                        num += w * self.g_post[co][x][b]
                        den += w
                g_pool[x][b] = num / den
        return g_pool

    def _ensure_context_and_targets(self, c: int, M_cur: int):
        while len(self.theta_post) < M_cur:
            self.theta_post.append([0.5, 0.5])
            for co in self.seen_contexts:
                if self.s_post[co]:
                    avg_s = [
                        sum(sp[j] for sp in self.s_post[co]) / len(self.s_post[co])
                        for j in range(len(S_GRID))
                    ]
                    self.s_post[co].append(_mix_uniform(avg_s, 0.15))
                else:
                    self.s_post[co].append([0.1, 0.2, 0.7])

        if c not in self.h_post:
            g0 = 1.0 / L_STATES
            if not self.seen_contexts:
                self.h_post[c] = [list(H_PRIOR) for _ in range(self.K)]
                self.g_post[c] = [[g0] * L_STATES for _ in range(L_STATES)]
                self.g_ev[c] = [[0.0] * L_STATES for _ in range(L_STATES)]
                self.s_post[c] = [[0.1, 0.2, 0.7] for _ in range(M_cur)]
                self.d_post[c] = [0.95, 0.05]
            else:
                tot_n = max(1, sum(self.ctx_counts.values()))
                c_dom = max(self.seen_contexts, key=lambda co: self.ctx_counts.get(co, 0))

                g_pool = self._pooled_gate_table()
                if self._is_r1_frozen(c):
                    self.h_post[c] = [list(v) for v in self.h_post[c_dom]]
                    self.g_post[c] = [list(row) for row in g_pool]
                else:
                    h_init = []
                    for a in range(self.K):
                        avg_h = [0.0] * N_HYPS
                        for co in self.seen_contexts:
                            wc = self.ctx_counts.get(co, 0) / tot_n
                            hc = self.h_post[co][a]
                            for h in range(N_HYPS):
                                avg_h[h] += wc * hc[h]
                        h_init.append(_mix_prior(avg_h, H_PRIOR, 0.35))
                    self.h_post[c] = h_init
                    # Gate prior: 85% pooled physical gate table + 15% sparse prior g0 (allows gate revision!)
                    self.g_post[c] = [
                        [0.85 * g_pool[x][b] + 0.15 * g0 for b in range(L_STATES)]
                        for x in range(L_STATES)
                    ]
                self.g_ev[c] = [[0.0] * L_STATES for _ in range(L_STATES)]

                s_init = []
                mix_s = 0.50 if (self.ablation_mode == "target_blaming" and c == self.ablation_cid) else 0.15
                for m in range(M_cur):
                    avg_s = [0.0] * len(S_GRID)
                    for co in self.seen_contexts:
                        wc = self.ctx_counts.get(co, 0) / tot_n
                        sc = self.s_post[co][m]
                        for j in range(len(S_GRID)):
                            avg_s[j] += wc * sc[j]
                    s_init.append(_mix_uniform(avg_s, mix_s))
                self.s_post[c] = s_init
                self.d_post[c] = [0.95, 0.05]

                if self.ablation_mode == "fixed_policy" and c == self.ablation_cid and self._locked_ab is None:
                    self._locked_ab = self._best_immediate_probe(c_dom)

            self.seen_contexts.append(c)
            self.ctx_counts[c] = 0

    def _px_bar(self, h_dist: list[float]) -> tuple[float, float, float, float, float]:
        h0, h1, h2v, h3, h4, h5 = h_dist
        # PX_GIVEN_H[h][x] = P_CLEAN if x == h else P_OFF for h < 5, and 0.20 for h == 5
        base = P_OFF * (h0 + h1 + h2v + h3 + h4) + 0.20 * h5
        diff = P_CLEAN - P_OFF
        return (
            base + diff * h0,
            base + diff * h1,
            base + diff * h2v,
            base + diff * h3,
            base + diff * h4,
        )

    def _expected_open_prob(self, c: int, a: int, b: int) -> float:
        px = self._px_bar(self.h_post[c][a])
        g = self.g_post[c]
        q_z = px[0]*g[0][b] + px[1]*g[1][b] + px[2]*g[2][b] + px[3]*g[3][b] + px[4]*g[4][b]
        e_not_d = sum(self.d_post[c][k] * (1.0 - D_GRID[k]) for k in range(len(D_GRID)))
        return q_z * e_not_d

    def _best_immediate_probe(self, c: int) -> tuple[int, int]:
        g = self.g_post[c]
        best_ab = (0, 0)
        best_q = -1.0
        for a in range(self.K):
            px = self._px_bar(self.h_post[c][a])
            for b in range(L_STATES):
                q = px[0]*g[0][b] + px[1]*g[1][b] + px[2]*g[2][b] + px[3]*g[3][b] + px[4]*g[4][b]
                if q > best_q:
                    best_q = q
                    best_ab = (a, b)
        return best_ab

    def _predict_probe_probs(self, c: int, a: int, b: int, W_t: list[int]) -> list[float]:
        q_eff = self._expected_open_prob(c, a, b)
        preds = []
        for m, w in enumerate(W_t):
            s_bar = sum(S_GRID[j] * self.s_post[c][m][j] for j in range(len(S_GRID)))
            p_true_one = self.theta_post[m][1 - w]
            bias = s_bar * (2.0 * p_true_one - 1.0)
            preds.append(0.5 + 0.5 * q_eff * bias)
        return preds

    def act_and_predict(self, c: int, W_t: list[int], M_cur: int):
        """
        Unified phase-blind decision-theoretic VOI rule:
          Choose u in {probe(a,b), audit_X(a)} maximizing:
            Immediate Predictive Gain + Horizon * VOI(u).
        Uses exact 1-step VOI over known gate cells plus 2-step optimistic gate-discovery
        potential on untested rows of G[c], with ZERO phase labels or context-ID branches.
        """
        self._ensure_context_and_targets(c, M_cur)

        if self.ablation_mode == "fixed_policy" and c == self.ablation_cid and self._locked_ab is not None:
            a_fix, b_fix = self._locked_ab
            return ("probe", a_fix, b_fix), self._predict_probe_probs(c, a_fix, b_fix, W_t)

        g = self.g_post[c]
        g0_r, g1_r, g2_r, g3_r, g4_r = g[0], g[1], g[2], g[3], g[4]
        gev = self.g_ev[c]
        d_dist = self.d_post[c]
        e_not_d = d_dist[0] * (1.0 - D_GRID[0]) + d_dist[1] * (1.0 - D_GRID[1])

        s_bars = [S_GRID[0]*sp[0] + S_GRID[1]*sp[1] + S_GRID[2]*sp[2] for sp in self.s_post[c][:M_cur]]
        confs = [abs(self.theta_post[m][1] - self.theta_post[m][0]) for m in range(M_cur)]
        s_confs = [s_bars[m] * confs[m] for m in range(M_cur)]
        known_targets = sum(1 for m in range(M_cur) if abs(self.theta_post[m][1] - 0.5) > 0.15)
        uncertain_thetas = [
            (self.theta_post[m][1], s_bars[m])
            for m in range(M_cur)
            if min(self.theta_post[m][1], 1.0 - self.theta_post[m][1]) >= 1e-4
        ]

        # Precompute per-lever P(X|h_post), per-(a,b) q_z, and top1/top2 max_q across levers
        px_all = [self._px_bar(self.h_post[c][a]) for a in range(self.K)]
        q_mat = [
            [
                px[0]*g0_r[b] + px[1]*g1_r[b] + px[2]*g2_r[b] + px[3]*g3_r[b] + px[4]*g4_r[b]
                for b in range(L_STATES)
            ]
            for px in px_all
        ]
        lever_max_q = [max(row) for row in q_mat]
        top1_q, top1_a, top2_q = -1.0, -1, -1.0
        for a, mq in enumerate(lever_max_q):
            if mq > top1_q:
                top2_q = top1_q
                top1_q, top1_a = mq, a
            elif mq > top2_q:
                top2_q = mq

        # Precompute q(h, b) once per tick (depends only on G[c], NOT on lever a!)
        q_hb_mat = [
            [
                PX_GIVEN_H[h][0]*g0_r[b] + PX_GIVEN_H[h][1]*g1_r[b] + PX_GIVEN_H[h][2]*g2_r[b]
                + PX_GIVEN_H[h][3]*g3_r[b] + PX_GIVEN_H[h][4]*g4_r[b]
                for h in range(N_HYPS)
            ]
            for b in range(L_STATES)
        ]

        # 2-step optimistic open prob if we isolate clean state x:
        # Untested rows get 0.83 when known_max < 0.80 (strictly below 0.846+ known-open transfer!)
        row_2step_q = []
        for x in range(L_STATES):
            known_max = max(g[x])
            untested_b = any(gev[x][b] < 0.8 and g[x][b] >= 0.04 for b in range(L_STATES))
            pot_q = max(known_max, 0.83 if (known_max < 0.80 and untested_b) else known_max)
            row_2step_q.append(pot_q)

        # Current 2-step baseline across levers
        def lever_2step_q(h_dist, px_pre=None):
            px = px_pre if px_pre is not None else self._px_bar(h_dist)
            q1 = max(
                px[0]*g0_r[b] + px[1]*g1_r[b] + px[2]*g2_r[b] + px[3]*g3_r[b] + px[4]*g4_r[b]
                for b in range(L_STATES)
            )
            best_clean_h = 0
            p_clean_h = h_dist[0]
            for h in (1, 2, 3, 4):
                if h_dist[h] > p_clean_h:
                    p_clean_h = h_dist[h]
                    best_clean_h = h
            q2 = p_clean_h * row_2step_q[best_clean_h] + (1.0 - p_clean_h) * q1
            return q2 if q2 > q1 else q1

        l2_all = [lever_2step_q(self.h_post[c][a], px_all[a]) for a in range(self.K)]
        t1_2, t1_2a, t2_2 = -1.0, -1, -1.0
        for a, v in enumerate(l2_all):
            if v > t1_2:
                t2_2 = t1_2
                t1_2, t1_2a = v, a
            elif v > t2_2:
                t2_2 = v

        base_q_eff = top1_q * e_not_d
        base_pot_val = _eval_pot_gain_from_q(base_q_eff, s_bars)
        base_2step_q_eff = t1_2 * e_not_d
        base_2step_val = _eval_pot_gain_from_q(base_2step_q_eff, s_bars)
        max_tick_gain = _eval_pot_gain_from_q(0.95 * e_not_d, s_bars)
        h2_g = [[h2(g[x][b]) for b in range(L_STATES)] for x in range(L_STATES)]

        best_action = None
        best_score = -1e18

        # 1. Evaluate all K * L probe(a, b) actions
        for a in range(self.K):
            h_dist = self.h_post[c][a]
            px = px_all[a]
            px0, px1, px2, px3, px4 = px
            other_max_q = top2_q if (a == top1_a and self.K > 1) else (top1_q if self.K > 1 else 0.0)
            h_ent = -sum(v * math.log(v) for v in h_dist if v > 1e-12)
            best_h = 0
            best_hv = h_dist[0]
            for h in (1, 2, 3, 4):
                if h_dist[h] > best_hv:
                    best_hv = h_dist[h]
                    best_h = h
            is_clean_lever = (best_hv > 0.70)

            for b in range(L_STATES):
                q_pure = q_mat[a][b]
                q_eff = q_pure * e_not_d
                imm = _eval_pred_gain_from_q(q_eff, s_confs)

                # Target theta EIG
                th_eig = 0.0
                if uncertain_thetas:
                    for p1, sb in uncertain_thetas:
                        p_y1_t0 = 0.5 * (1.0 - q_eff * sb)
                        p_y1_t1 = 0.5 * (1.0 + q_eff * sb)
                        p_y1 = (1.0 - p1) * p_y1_t0 + p1 * p_y1_t1
                        th_eig += h2(p_y1) - ((1.0 - p1) * h2(p_y1_t0) + p1 * h2(p_y1_t1))

                # 1-step decision VOI of probing (a, b) for updating h_a and G[:, b]
                gl_voi = 0.0
                cell_unc = px0*h2_g[0][b] + px1*h2_g[1][b] + px2*h2_g[2][b] + px3*h2_g[3][b] + px4*h2_g[4][b]
                if h_ent > 0.05 or cell_unc > 0.04:
                    q_hb = q_hb_mat[b]
                    q1, q0 = q_eff, 1.0 - q_eff
                    exp_val = 0.0
                    for z_obs, qz in ((1, q1), (0, q0)):
                        if qz < 1e-9:
                            continue
                        if z_obs == 1:
                            h_raw = [h_dist[h] * (0.05 + 0.90 * q_hb[h]) for h in range(N_HYPS)]
                        else:
                            h_raw = [h_dist[h] * (0.95 - 0.90 * q_hb[h]) for h in range(N_HYPS)]
                        hs = sum(h_raw)
                        inv_hs = 1.0 / hs if hs > 0.0 else 1.0 / N_HYPS
                        h_new = [v * inv_hs for v in h_raw]
                        px_n0, px_n1, px_n2, px_n3, px_n4 = self._px_bar(h_new)

                        # Update column b of G
                        g_col = [0.0] * 5
                        for x in range(L_STATES):
                            gb = g[x][b]
                            pxx = px[x]
                            if pxx < 0.02:
                                g_col[x] = gb
                            else:
                                if z_obs == 1:
                                    p1_x = gb * 0.95
                                    p0_x = (1.0 - gb) * 0.05
                                else:
                                    p1_x = gb * 0.05
                                    p0_x = (1.0 - gb) * 0.95
                                g_col[x] = (1.0 - pxx) * gb + pxx * (p1_x / (p1_x + p0_x))

                        best_qa = 0.0
                        for bb in range(L_STATES):
                            if bb == b:
                                qbb = px_n0*g_col[0] + px_n1*g_col[1] + px_n2*g_col[2] + px_n3*g_col[3] + px_n4*g_col[4]
                            else:
                                qbb = px_n0*g0_r[bb] + px_n1*g1_r[bb] + px_n2*g2_r[bb] + px_n3*g3_r[bb] + px_n4*g4_r[bb]
                            if qbb > best_qa:
                                best_qa = qbb
                        q_post_z = best_qa if best_qa > other_max_q else other_max_q
                        q_post_max = q_post_z * e_not_d
                        if abs(q_post_max - base_q_eff) < 1e-12:
                            exp_val += qz * base_pot_val
                        else:
                            exp_val += qz * _eval_pot_gain_from_q(q_post_max, s_bars)
                    gl_voi = max(0.0, exp_val - base_pot_val)

                # Prioritize testing untested switches b on a confirmed clean lever when lacking an open probe
                gate_probe_bonus = 0.0
                if is_clean_lever and top1_q < 0.80 and gev[best_h][b] < 0.8 and g[best_h][b] >= 0.04:
                    gate_probe_bonus = 1.5 * max_tick_gain * g[best_h][b]

                th_weight = 1.5 if known_targets > 0 else 0.35
                score = imm + self.horizon * gl_voi + th_weight * th_eig + gate_probe_bonus + self.rng.uniform(0.0, 1e-9)
                if score > best_score:
                    best_score = score
                    best_action = ("probe", a, b)

        # Matched-channel non-VOI ablation: periodic unguided random-lever audit every 12 novel ticks
        if self.ablation_mode == "rand_audit" and c == self.ablation_cid:
            cn_seen = self.ctx_counts.get(c, 0)
            if cn_seen > 0 and (cn_seen % 12 == 1):
                a_rand = self.rng.randrange(self.K)
                return ("audit_X", a_rand), None

        # 2. Evaluate all K paid audit_X(a) actions (immediate predictive gain = 0!)
        can_audit = (
            self.allow_audit
            and not self._is_r1_frozen(c)
            and not (self.ablation_mode in ("no_audit_post", "rand_audit") and c == self.ablation_cid)
        )
        if can_audit:
            for a in range(self.K):
                h_dist = self.h_post[c][a]
                h_ent = -sum(v * math.log(v) for v in h_dist if v > 1e-12)
                if h_ent < 0.25:
                    continue
                px = px_all[a]
                other_2step = t2_2 if (a == t1_2a and self.K > 1) else (t1_2 if self.K > 1 else 0.0)

                # 2-step decision-theoretic VOI of auditing X on lever a
                exp_v = 0.0
                for x_obs in range(L_STATES):
                    pxo = px[x_obs]
                    if pxo < 1e-9:
                        continue
                    h_raw = [h_dist[h] * PX_GIVEN_H[h][x_obs] for h in range(N_HYPS)]
                    hs = sum(h_raw)
                    inv_hs = 1.0 / hs if hs > 0.0 else 1.0 / N_HYPS
                    h_new = [v * inv_hs for v in h_raw]
                    l2n = lever_2step_q(h_new)
                    q_post_z = l2n if l2n > other_2step else other_2step
                    q_post_max = q_post_z * e_not_d
                    if abs(q_post_max - base_2step_q_eff) < 1e-12:
                        exp_v += pxo * base_2step_val
                    else:
                        exp_v += pxo * _eval_pot_gain_from_q(q_post_max, s_bars)
                avoi = max(0.0, exp_v - base_2step_val)

                # Diagnostic audit bonus when downstream disturbance D is genuinely uncertain on active lever
                d_diag = 0.0
                if 0.15 < d_dist[1] < 0.85 and a == top1_a and max(h_dist[:L_STATES]) < 0.80:
                    d_diag = 1.2 * max_tick_gain * h2(d_dist[1])

                score = 0.0 + self.horizon * avoi + d_diag + self.rng.uniform(0.0, 1e-9)
                if score > best_score:
                    best_score = score
                    best_action = ("audit_X", a)

        assert best_action is not None
        if best_action[0] == "probe":
            _, a, b = best_action
            return best_action, self._predict_probe_probs(c, a, b, W_t)
        return best_action, None

    def update(self, c: int, W_t: list[int], action, outcome):
        M_cur = len(W_t)
        self._ensure_context_and_targets(c, M_cur)
        self.ctx_counts[c] = self.ctx_counts.get(c, 0) + 1

        # Tiny continuous non-stationary hazard
        haz = 0.001
        g0 = 1.0 / L_STATES
        if not self._is_r1_frozen(c):
            for a in range(self.K):
                self.h_post[c][a] = _mix_prior(self.h_post[c][a], H_PRIOR, haz)
            for x in range(L_STATES):
                row = self.g_post[c][x]
                for b in range(L_STATES):
                    row[b] = (1.0 - haz * 0.5) * row[b] + (haz * 0.5) * g0
        for m in range(M_cur):
            self.s_post[c][m] = _mix_uniform(self.s_post[c][m], haz)
        self.d_post[c] = _mix_uniform(self.d_post[c], haz)

        if outcome[0] == "X":
            _, x_obs = outcome
            a = action[1]
            self.audit_count += 1
            self.audit_by_c[c] = self.audit_by_c.get(c, 0) + 1
            if not self._is_r1_frozen(c):
                self.h_post[c][a] = _norm([
                    self.h_post[c][a][h] * PX_GIVEN_H[h][x_obs]
                    for h in range(N_HYPS)
                ])
            return

        _, a, b = action
        _, ys = outcome

        L0_all = 0.5 ** M_cur
        L1_per_m = []
        for m in range(M_cur):
            w, y = W_t[m], ys[m]
            val = 0.0
            for th in (0, 1):
                match = 1.0 if (y == (w ^ th)) else -1.0
                for j, sv in enumerate(S_GRID):
                    val += self.theta_post[m][th] * self.s_post[c][m][j] * 0.5 * (1.0 + sv * match)
            L1_per_m.append(val)
        L1_all = 1.0
        for v in L1_per_m:
            L1_all *= v

        h_cur = self.h_post[c][a]
        g_cur = self.g_post[c]
        d_cur = self.d_post[c]

        h_new = [0.0] * N_HYPS
        d_new = [0.0] * len(D_GRID)
        g_num = [0.0] * L_STATES
        g_den = [0.0] * L_STATES
        x_marg = [0.0] * L_STATES

        for h in range(N_HYPS):
            wh = h_cur[h]
            if wh < 1e-12:
                continue
            px_h = PX_GIVEN_H[h]
            for x in range(L_STATES):
                wx = wh * px_h[x]
                gb = g_cur[x][b]
                for gval, wg in ((1, gb), (0, 1.0 - gb)):
                    wxg = wx * wg
                    if wxg < 1e-15:
                        continue
                    for k, wd in enumerate(d_cur):
                        w_tot = wxg * wd
                        q_eff = (1.0 - D_GRID[k]) if gval == 1 else 0.0
                        lk = q_eff * L1_all + (1.0 - q_eff) * L0_all
                        wt = w_tot * lk
                        h_new[h] += wt
                        d_new[k] += wt
                        if gval == 1:
                            g_num[x] += wt
                        g_den[x] += wt
                        x_marg[x] += wt

        q_eff_prior = self._expected_open_prob(c, a, b)

        if not self._is_r1_frozen(c):
            known_t = sum(1 for m in range(M_cur) if abs(self.theta_post[m][1] - 0.5) > 0.38)
            if known_t > 0:
                self.h_post[c][a] = _norm(h_new)
                self.d_post[c] = _norm(d_new)
                tot_x = sum(x_marg)
                if tot_x > 0.0:
                    for x in range(L_STATES):
                        resp = x_marg[x] / tot_x
                        if resp > 0.01 and g_den[x] > 0.0:
                            p_g1_given_x = g_num[x] / g_den[x]
                            self.g_post[c][x][b] = min(max(
                                (1.0 - resp) * g_cur[x][b] + resp * p_g1_given_x,
                                0.005,
                            ), 0.995)
                            if resp > 0.60:
                                self.g_ev[c][x][b] += resp

        # Leave-one-out exact Bayesian update for each target's theta_m and s_m(c)
        for m in range(M_cur):
            w, y = W_t[m], ys[m]
            if M_cur > 1:
                L1_others = 1.0
                for jm in range(M_cur):
                    if jm != m:
                        L1_others *= L1_per_m[jm]
                L0_others = 0.5 ** (M_cur - 1)
                p_z1_loo = (q_eff_prior * L1_others) / max(1e-300, q_eff_prior * L1_others + (1.0 - q_eff_prior) * L0_others)
            else:
                p_z1_loo = q_eff_prior

            th_cur = self.theta_post[m]
            # Mild damping only on noise-like probes while theta_m is still uncertain
            if abs(th_cur[1] - 0.5) < 0.38 and L1_all <= L0_all:
                th_cur = _mix_uniform(th_cur, 0.08)
            th_new = [0.0, 0.0]
            s_new = [0.0] * len(S_GRID)
            for th in (0, 1):
                match = 1.0 if (y == (w ^ th)) else -1.0
                for j, sv in enumerate(S_GRID):
                    lk_m = p_z1_loo * 0.5 * (1.0 + sv * match) + (1.0 - p_z1_loo) * 0.5
                    wms = th_cur[th] * self.s_post[c][m][j] * lk_m
                    th_new[th] += wms
                    s_new[j] += wms
            self.theta_post[m] = _norm(th_new)
            self.s_post[c][m] = _norm(s_new)


# =============================================================================
# COMPETENT BASELINES (NO STRAWMAN!)
# =============================================================================

Q_GRID = (0.05, 0.25, 0.50, 0.75, 0.95)


class DirectJointPooledObserver:
    """
    COMPETENT end-to-end joint multi-target Bayesian learner + EXACT 1-step VOI explorer
    over all L*K compound procedures (a, b) directly — NO modular X -> G(X,b) -> Z
    factorization and NO audit_X.

    Shares identical empirical-frequency hierarchical transfer across contexts, identical
    multi-target pooling, identical leave-one-out theta/s updates, identical horizon=18.0
    decision-theoretic VOI rule, and identical hazard rate!
    """

    def __init__(self, K: int, horizon: float = 18.0, seed: int = 0):
        self.K = K
        self.n_arms = K * L_STATES
        self.horizon = horizon
        self.rng = random.Random(seed)
        self.seen_contexts: list[int] = []
        self.ctx_counts: dict[int, int] = {}
        self.q_post: dict[int, list[list[float]]] = {}
        self.s_post: dict[int, list[list[float]]] = {}
        self.theta_post: list[list[float]] = []

    def _ensure(self, c: int, M_cur: int):
        while len(self.theta_post) < M_cur:
            self.theta_post.append([0.5, 0.5])
            for co in self.seen_contexts:
                self.s_post[co].append([0.1, 0.2, 0.7])
        if c not in self.q_post:
            if not self.seen_contexts:
                self.q_post[c] = [[1.0 / len(Q_GRID)] * len(Q_GRID) for _ in range(self.n_arms)]
                self.s_post[c] = [[0.1, 0.2, 0.7] for _ in range(M_cur)]
            else:
                tot_n = max(1, sum(self.ctx_counts.values()))
                q_init = []
                for arm in range(self.n_arms):
                    avg_q = [0.0] * len(Q_GRID)
                    for co in self.seen_contexts:
                        wc = self.ctx_counts.get(co, 0) / tot_n
                        qc = self.q_post[co][arm]
                        for i in range(len(Q_GRID)):
                            avg_q[i] += wc * qc[i]
                    q_init.append(_mix_uniform(avg_q, 0.35))
                self.q_post[c] = q_init
                s_init = []
                for m in range(M_cur):
                    avg_s = [0.0] * len(S_GRID)
                    for co in self.seen_contexts:
                        wc = self.ctx_counts.get(co, 0) / tot_n
                        sc = self.s_post[co][m]
                        for j in range(len(S_GRID)):
                            avg_s[j] += wc * sc[j]
                    s_init.append(_mix_uniform(avg_s, 0.15))
                self.s_post[c] = s_init
            self.seen_contexts.append(c)
            self.ctx_counts[c] = 0

    def _q_bar(self, c: int, arm: int) -> float:
        qd = self.q_post[c][arm]
        return sum(Q_GRID[i] * qd[i] for i in range(len(Q_GRID)))

    def act_and_predict(self, c: int, W_t: list[int], M_cur: int):
        self._ensure(c, M_cur)
        s_bars = [sum(S_GRID[j] * self.s_post[c][m][j] for j in range(len(S_GRID))) for m in range(M_cur)]
        confs = [abs(self.theta_post[m][1] - self.theta_post[m][0]) for m in range(M_cur)]
        s_confs = [s_bars[m] * confs[m] for m in range(M_cur)]

        q_bars = [self._q_bar(c, arm) for arm in range(self.n_arms)]
        top1_q, top1_arm, top2_q = -1.0, -1, -1.0
        for arm, qb in enumerate(q_bars):
            if qb > top1_q:
                top2_q = top1_q
                top1_q, top1_arm = qb, arm
            elif qb > top2_q:
                top2_q = qb
        base_pot = _eval_pot_gain_from_q(top1_q, s_bars)

        best_arm = 0
        best_score = -1e18
        for arm in range(self.n_arms):
            qd = self.q_post[c][arm]
            qb = q_bars[arm]
            imm = _eval_pred_gain_from_q(qb, s_confs)
            other_q = top2_q if (arm == top1_arm and self.n_arms > 1) else top1_q

            # Exact 1-step VOI of probing flat arm (identical formula to Comp-VOI!)
            exp_v = 0.0
            for z_obs, qz in ((1, qb), (0, 1.0 - qb)):
                if qz < 1e-9:
                    continue
                q_num, q_den = 0.0, 0.0
                for i, qv in enumerate(Q_GRID):
                    lk = qv if z_obs == 1 else (1.0 - qv)
                    w = qd[i] * lk
                    q_num += w * qv
                    q_den += w
                qb_new = q_num / q_den if q_den > 0.0 else qb
                exp_v += qz * _eval_pot_gain_from_q(max(qb_new, other_q), s_bars)
            voi = max(0.0, exp_v - base_pot)
            score = imm + self.horizon * voi + self.rng.uniform(0.0, 1e-9)
            if score > best_score:
                best_score = score
                best_arm = arm

        a, b = best_arm // L_STATES, best_arm % L_STATES
        qb = q_bars[best_arm]
        preds = []
        for m, w in enumerate(W_t):
            p_true_one = self.theta_post[m][1 - w]
            preds.append(0.5 + 0.5 * qb * s_bars[m] * (2.0 * p_true_one - 1.0))
        return ("probe", a, b), preds

    def update(self, c: int, W_t: list[int], action, outcome):
        M_cur = len(W_t)
        self._ensure(c, M_cur)
        self.ctx_counts[c] = self.ctx_counts.get(c, 0) + 1
        _, a, b = action
        arm = a * L_STATES + b
        _, ys = outcome

        haz = 0.001
        for ar in range(self.n_arms):
            self.q_post[c][ar] = _mix_uniform(self.q_post[c][ar], haz)
        for m in range(M_cur):
            self.s_post[c][m] = _mix_uniform(self.s_post[c][m], haz)

        L0_all = 0.5 ** M_cur
        L1_per_m = []
        for m in range(M_cur):
            w, y = W_t[m], ys[m]
            val = 0.0
            for th in (0, 1):
                match = 1.0 if (y == (w ^ th)) else -1.0
                for j, sv in enumerate(S_GRID):
                    val += self.theta_post[m][th] * self.s_post[c][m][j] * 0.5 * (1.0 + sv * match)
            L1_per_m.append(val)
        L1_all = 1.0
        for v in L1_per_m:
            L1_all *= v

        q_prior = self._q_bar(c, arm)
        self.q_post[c][arm] = _norm([
            self.q_post[c][arm][i] * (Q_GRID[i] * L1_all + (1.0 - Q_GRID[i]) * L0_all)
            for i in range(len(Q_GRID))
        ])

        for m in range(M_cur):
            w, y = W_t[m], ys[m]
            if M_cur > 1:
                L1_others = 1.0
                for jm in range(M_cur):
                    if jm != m:
                        L1_others *= L1_per_m[jm]
                L0_others = 0.5 ** (M_cur - 1)
                p_z1_loo = (q_prior * L1_others) / max(1e-300, q_prior * L1_others + (1.0 - q_prior) * L0_others)
            else:
                p_z1_loo = q_prior
            th_new = [0.0, 0.0]
            s_new = [0.0] * len(S_GRID)
            for th in (0, 1):
                match = 1.0 if (y == (w ^ th)) else -1.0
                for j, sv in enumerate(S_GRID):
                    lk_m = p_z1_loo * 0.5 * (1.0 + sv * match) + (1.0 - p_z1_loo) * 0.5
                    wms = self.theta_post[m][th] * self.s_post[c][m][j] * lk_m
                    th_new[th] += wms
                    s_new[j] += wms
            self.theta_post[m] = _norm(th_new)
            self.s_post[c][m] = _norm(s_new)


class DirectLeverGroupedObserver(DirectJointPooledObserver):
    """
    COMPETENT flat pooled Bayesian baseline WITH lever-grouping structure (gpt-6.3-astra #1):
    Knows that arms (a, 0..L-1) belong to the same physical lever a, WITHOUT X-audits or G-table!
    When a previously strong arm (a, b) fails unexpectedly, boosts exploration on the remaining
    L-1 sibling switches (a, b') of lever a -> O(L) localized switch-search on World A (zero audit_X).
    """

    def update(self, c: int, W_t: list[int], action, outcome):
        _, a, b = action
        arm = a * L_STATES + b
        self._ensure(c, len(W_t))
        q_before = self._q_bar(c, arm)
        super().update(c, W_t, action, outcome)
        q_after = self._q_bar(c, arm)
        # If a previously promising arm (a, b) drops sharply, suspect sibling switches on the SAME lever a!
        if q_before > 0.42 and (q_before - q_after) > 0.14:
            for b2 in range(L_STATES):
                if b2 != b:
                    sib = a * L_STATES + b2
                    self.q_post[c][sib] = _mix_uniform(self.q_post[c][sib], 0.55)


class DirectPerTargetObserver:
    """Parity-aware contextual Beta-Bernoulli predictor per (c, arm, target) with UCB over L*K arms."""

    def __init__(self, K: int, seed: int = 0):
        self.K = K
        self.n_arms = K * L_STATES
        self.rng = random.Random(seed)
        self.counts: dict[tuple[int, int, int], list[float]] = {}

    def _get(self, c: int, arm: int, m: int) -> list[float]:
        key = (c, arm, m)
        if key not in self.counts:
            self.counts[key] = [1.0, 1.0]
        return self.counts[key]

    def act_and_predict(self, c: int, W_t: list[int], M_cur: int):
        best_arm = 0
        best_sc = -1e18
        for arm in range(self.n_arms):
            tot = 0.0
            for m in range(M_cur):
                n0, n1 = self._get(c, arm, m)
                n = n0 + n1
                p0 = n0 / n
                tot += abs(2.0 * p0 - 1.0) + 1.4 / math.sqrt(n)
            sc = tot / M_cur + self.rng.uniform(0.0, 1e-9)
            if sc > best_sc:
                best_sc = sc
                best_arm = arm
        a, b = best_arm // L_STATES, best_arm % L_STATES
        preds = []
        for m, w in enumerate(W_t):
            n0, n1 = self._get(c, best_arm, m)
            p_same = n0 / (n0 + n1)
            preds.append(p_same if w == 1 else (1.0 - p_same))
        return ("probe", a, b), preds

    def update(self, c: int, W_t: list[int], action, outcome):
        _, a, b = action
        arm = a * L_STATES + b
        _, ys = outcome
        for m, (w, y) in enumerate(zip(W_t, ys)):
            cnt = self._get(c, arm, m)
            if y == w:
                cnt[0] += 1.0
            else:
                cnt[1] += 1.0


class OracleObserver:
    """Exact oracle knowing all true parameters (achievable prequential log-loss lower bound)."""

    def __init__(self, world: CompositionalInstrumentWorld):
        self.world = world

    def act_and_predict(self, c: int, W_t: list[int], M_cur: int):
        a, b = self.world.oracle_best_probe(c)
        q_eff = self.world.true_probe_open_prob(c, a, b) * (1.0 - self.world.d_prob[c])
        preds = []
        for m, w in enumerate(W_t):
            true_y = w ^ self.world.thetas[m]
            p_match = 0.5 + 0.5 * q_eff * self.world.s_target[c][m]
            preds.append(p_match if true_y == 1 else (1.0 - p_match))
        return ("probe", a, b), preds

    def update(self, c, W_t, action, outcome):
        pass


# =============================================================================
# EVALUATION HARNESS (Live Calibrated Prequential Log-Loss + Full-Life Cost + SE)
# =============================================================================

def _mean_se(vals: list[float]) -> tuple[float, float]:
    m = statistics.mean(vals)
    se = (statistics.stdev(vals) / math.sqrt(len(vals))) if len(vals) > 1 else 0.0
    return m, se


def run_episode(scenario: str, seed: int, agent_name: str, K: int = 8, M: int = 6, T: int = 360):
    w = CompositionalInstrumentWorld(scenario, seed=seed, K=K, M=M)
    cn = w.novel_cid
    if agent_name == "Comp-VOI":
        ag = CompVOIObserver(K=K, seed=seed + 1000)
    elif agent_name == "Comp-RandAudit":
        ag = CompVOIObserver(K=K, ablation_mode="rand_audit", ablation_cid=cn, seed=seed + 1000)
    elif agent_name == "Comp-NoAudit":
        ag = CompVOIObserver(K=K, allow_audit=False, seed=seed + 1000)
    elif agent_name == "Comp-NoAudit-Post":
        ag = CompVOIObserver(K=K, ablation_mode="no_audit_post", ablation_cid=cn, seed=seed + 1000)
    elif agent_name == "Frozen-R1":
        ag = CompVOIObserver(K=K, ablation_mode="frozen_r1", ablation_cid=cn, seed=seed + 1000)
    elif agent_name == "Target-Blaming":
        ag = CompVOIObserver(K=K, ablation_mode="target_blaming", ablation_cid=cn, seed=seed + 1000)
    elif agent_name == "Fixed-Policy-RevR1":
        ag = CompVOIObserver(K=K, ablation_mode="fixed_policy", ablation_cid=cn, seed=seed + 1000)
    elif agent_name == "Direct-Joint-Pooled":
        ag = DirectJointPooledObserver(K=K, seed=seed + 1000)
    elif agent_name == "Direct-LeverGrouped":
        ag = DirectLeverGroupedObserver(K=K, seed=seed + 1000)
    elif agent_name == "Direct-PerTarget":
        ag = DirectPerTargetObserver(K=K, seed=seed + 1000)
    elif agent_name == "Oracle":
        ag = OracleObserver(w)
    else:
        raise ValueError(agent_name)

    full_losses = []
    cn_losses = []
    cn_accs = []
    new_target_losses = []
    cn_opt_hits = []
    cn_audits = 0
    t_gate_rev = None
    cn_tick_idx = 0
    opt_cn = w.oracle_best_probe(cn)
    q_opt_cn = w.true_probe_open_prob(cn, opt_cn[0], opt_cn[1])

    for _ in range(T):
        c, W_t, M_cur = w.current_obs_header()
        action, preds = ag.act_and_predict(c, W_t, M_cur)
        outcome = w.step(action)

        # Honest full-life prequential scoring (charging EVERY early-life & audit tick at ln 2!)
        if outcome[0] == "X":
            tick_ll = LN2
            tick_acc = 0.5
        else:
            ys = outcome[1]
            tick_ll = sum(log_loss_bernoulli(preds[m], ys[m]) for m in range(M_cur)) / M_cur
            tick_acc = sum(1.0 for m in range(M_cur) if (1 if preds[m] >= 0.5 else 0) == ys[m]) / M_cur
        full_losses.append(tick_ll)

        if c == cn:
            cn_tick_idx += 1
            if outcome[0] == "X":
                cn_audits += 1
                is_opt = False
                if M_cur == M + 1 and len(new_target_losses) < 10:
                    new_target_losses.append(LN2)
            else:
                ys = outcome[1]
                q_chosen = w.true_probe_open_prob(cn, action[1], action[2])
                is_opt = (q_chosen >= q_opt_cn - 1e-9)
                if M_cur == M + 1 and len(new_target_losses) < 10:
                    new_target_losses.append(log_loss_bernoulli(preds[M], ys[M]))
            cn_losses.append(tick_ll)
            cn_accs.append(tick_acc)
            cn_opt_hits.append(1.0 if is_opt else 0.0)

        ag.update(c, W_t, action, outcome)

        if (
            scenario == "E_gate_break"
            and c == cn
            and t_gate_rev is None
            and isinstance(ag, CompVOIObserver)
            and cn in ag.g_post
        ):
            g0 = ag.g_post[cn][0]
            if max(range(L_STATES), key=lambda bb: g0[bb]) == w.new_gate_b and g0[w.new_gate_b] > 0.50:
                t_gate_rev = cn_tick_idx

    p_prim_healthy = None
    d_cn_hat = None
    gate_revised_ok = False
    early_gate_acc = None
    if isinstance(ag, CompVOIObserver):
        if cn in ag.h_post:
            h_true = w.lever_h[cn][w.a_primary]
            p_prim_healthy = ag.h_post[cn][w.a_primary][h_true]
            d_cn_hat = sum(D_GRID[k] * ag.d_post[cn][k] for k in range(len(D_GRID)))
            if scenario == "E_gate_break":
                g0 = ag.g_post[cn][0]
                gate_revised_ok = (max(range(L_STATES), key=lambda bb: g0[bb]) == w.new_gate_b)
        g_pool = ag._pooled_gate_table()
        early_gate_acc = sum(
            1 for x in range(L_STATES)
            if max(range(L_STATES), key=lambda bb: g_pool[x][bb]) == w.sigma[x]
        ) / L_STATES

    return {
        "full_ll_all": statistics.mean(full_losses) if full_losses else 0.0,
        "cn_ll_all": statistics.mean(cn_losses) if cn_losses else 0.0,
        "cn_ll_first25": statistics.mean(cn_losses[:25]) if cn_losses else 0.0,
        "cn_acc_tail30": statistics.mean(cn_accs[-30:]) if cn_accs else 0.0,
        "cn_opt_tail30": statistics.mean(cn_opt_hits[-30:]) if cn_opt_hits else 0.0,
        "new_tgt_ll": statistics.mean(new_target_losses) if new_target_losses else 0.0,
        "cn_audits": cn_audits,
        "p_prim_true_h": p_prim_healthy,
        "d_cn_hat": d_cn_hat,
        "gate_revised_ok": gate_revised_ok,
        "t_gate_rev": t_gate_rev,
        "early_gate_acc": early_gate_acc,
    }


# =============================================================================
# MODULE 2: Phase-Blindness & Label-Invariance Replay Test + 4-World Benchmark
# =============================================================================

def run_phase_blindness_replay_test():
    """
    Two-part information-flow verification:
      Part A (Label-Invariance): Replay 120-tick transcript under arbitrarily scrambled context IDs
              (0..5 -> 91,17,42,8,703,55) -> 120/120 bit-for-bit identical actions & beliefs.
      Part B (Transition-Schedule Blindness): Run Comp-VOI on two worlds with identical prefix
              observations up to tick 60 but different hidden transition times (t_novel=60 vs t_novel=999)
              -> 60/60 bit-for-bit identical pre-change beliefs & actions (proving zero schedule leak).
    """
    K, M, T = 6, 4, 120
    cmap1 = (0, 1, 2, 3, 4, 5)
    cmap2 = (91, 17, 42, 8, 703, 55)
    id_remap = dict(zip(cmap1, cmap2))

    w1 = CompositionalInstrumentWorld("A_shift", seed=4001, K=K, M=M, t_novel=60, context_map=cmap1)
    ag1 = CompVOIObserver(K=K, seed=999)
    transcript = []
    acts1, bel1 = [], []
    for _ in range(T):
        c, W_t, M_cur = w1.current_obs_header()
        act, _ = ag1.act_and_predict(c, W_t, M_cur)
        out = w1.step(act)
        ag1.update(c, W_t, act, out)
        transcript.append((c, W_t, M_cur, out))
        acts1.append(act)
        bel1.append((tuple(ag1.h_post[c][0]), tuple(ag1.g_post[c][0])))

    ag2 = CompVOIObserver(K=K, seed=999)
    mismatches_a = 0
    for idx, (c, W_t, M_cur, out) in enumerate(transcript):
        c2 = id_remap[c]
        act2, _ = ag2.act_and_predict(c2, W_t, M_cur)
        ag2.update(c2, W_t, act2, out)
        b2 = (tuple(ag2.h_post[c2][0]), tuple(ag2.g_post[c2][0]))
        if act2 != acts1[idx] or b2 != bel1[idx]:
            mismatches_a += 1
    assert mismatches_a == 0

    # Part B: Different hidden t_novel (60 vs 999) -> identical observable prefix before tick 60
    w_sham = CompositionalInstrumentWorld("D_sham", seed=4001, K=K, M=M, t_novel=999, context_map=cmap1)
    ag3 = CompVOIObserver(K=K, seed=999)
    mismatches_b = 0
    for idx in range(60):
        c3, W3, M3 = w_sham.current_obs_header()
        act3, _ = ag3.act_and_predict(c3, W3, M3)
        out3 = w_sham.step(act3)
        ag3.update(c3, W3, act3, out3)
        b3 = (tuple(ag3.h_post[c3][0]), tuple(ag3.g_post[c3][0]))
        if act3 != acts1[idx] or b3 != bel1[idx]:
            mismatches_b += 1
    assert mismatches_b == 0

    print(f"[Phase-Blindness & Context-Label-Invariance Replay Certificate] "
          f"Part A (scrambled IDs {cmap1}->{cmap2}): {T}/{T} identical; "
          f"Part B (hidden t_novel=60 vs 999 prefix): 60/60 identical (mismatches=0) -> PASS\n")


def _run_ep_args(args):
    return run_episode(*args)


def _run_batch(pool, scenario: str, base_seed: int, n_seeds: int, agent_name: str, K: int = 8, M: int = 6, T: int = 360):
    tasks = [(scenario, base_seed + s, agent_name, K, M, T) for s in range(n_seeds)]
    if pool is None:
        return [_run_ep_args(t) for t in tasks]
    return list(pool.map(_run_ep_args, tasks))


def run_module_2(n_seeds: int = 20, pool=None):
    print("=" * 106)
    print(f"MODULE 2: PHASE-BLIND LIFELONG OBSERVER BENCHMARK ({n_seeds} SEEDS 4000..{4000+n_seeds-1}, K=8, L=5, M=6, T=360)")
    print("=" * 106)
    run_phase_blindness_replay_test()

    agents = [
        "Comp-VOI",
        "Comp-RandAudit",
        "Comp-NoAudit-Post",
        "Comp-NoAudit",
        "Direct-LeverGrouped",
        "Direct-Joint-Pooled",
        "Direct-PerTarget",
        "Frozen-R1",
        "Target-Blaming",
        "Fixed-Policy-RevR1",
        "Oracle",
    ]
    scenarios = [
        ("A_shift", "WORLD A: Instrument State Shift (a* shifts X=0 -> unseen X_new; unseen (a*,b*) optimal)"),
        ("B_breakdown", "WORLD B: Instrument Breakdown to Noise (a* -> Unif; must abandon a* for a_bak)"),
        ("C_target_fault", "WORLD C: Isolated Target Fault (only Y^(0) breaks, R1 healthy; specificity control)"),
        ("D_sham", "WORLD D: Sham Context Change (new context ID, physics identical; false-alarm control)"),
    ]

    for sc_id, sc_title in scenarios:
        print(f"--- {sc_title} ---")
        print(f"  {'Agent':20s} | {'Cn LL(all) +/- SE':>17s} | {'Cn LL(1..25)':>12s} | {'FullLL':>7s} | {'NewTgt':>7s} | {'TailAcc':>7s} | {'OptPrb':>6s} | {'CnAud':>5s}")
        print("  " + "-" * 102)
        for ag in agents:
            rows = _run_batch(pool, sc_id, 4000, n_seeds, ag, K=8, M=6, T=360)
            ll_all, se_all = _mean_se([r["cn_ll_all"] for r in rows])
            ll_25 = statistics.mean(r["cn_ll_first25"] for r in rows)
            ll_full = statistics.mean(r["full_ll_all"] for r in rows)
            ll_nt = statistics.mean(r["new_tgt_ll"] for r in rows)
            acc = 100.0 * statistics.mean(r["cn_acc_tail30"] for r in rows)
            opt = 100.0 * statistics.mean(r["cn_opt_tail30"] for r in rows)
            aud = statistics.mean(r["cn_audits"] for r in rows)
            print(f"  {ag:20s} | {ll_all:7.4f} +/-{se_all:6.4f} | {ll_25:12.4f} | {ll_full:7.4f} | {ll_nt:7.4f} | {acc:6.1f}% | {opt:5.1f}% | {aud:5.2f}", flush=True)
        print()


# =============================================================================
# MODULE 3: Honest Boundary, Scaling & Impossibility Controls (3A, 3B, 3C)
# =============================================================================

def run_module_3(n_seeds: int = 20, pool=None):
    print("=" * 106)
    print(f"MODULE 3: HONEST BOUNDARY, SCALING & IMPOSSIBILITY CONTROLS (3A: 5000..{5000+n_seeds-1}, 3B: 6000..{6000+n_seeds-1}, 3C: 7000..{7000+n_seeds-1})")
    print("=" * 106)

    # --- 3A: Correlated Downstream Disturbance (Theorem 40.1(d) & Corollary 40.1(d')) ---
    print("--- Control 3A: Correlated Downstream Disturbance D_t (d=0.65, R1 stays healthy! seeds 5000..5019) ---")
    for ag in ("Comp-VOI", "Comp-RandAudit", "Comp-NoAudit-Post", "Comp-NoAudit", "Direct-LeverGrouped", "Direct-Joint-Pooled", "Oracle"):
        rows = _run_batch(pool, "F_corr_disturb", 5000, n_seeds, ag, K=8, M=6, T=360)
        ll_all, se_all = _mean_se([r["cn_ll_all"] for r in rows])
        opt = 100.0 * statistics.mean(r["cn_opt_tail30"] for r in rows)
        aud = statistics.mean(r["cn_audits"] for r in rows)
        p_ok = statistics.mean(r["p_prim_true_h"] for r in rows) if rows[0]["p_prim_true_h"] is not None else float("nan")
        d_hat = statistics.mean(r["d_cn_hat"] for r in rows) if rows[0]["d_cn_hat"] is not None else float("nan")
        print(f"  {ag:20s} | Cn LL={ll_all:.4f}+/-{se_all:.4f} | OptPrb={opt:5.1f}% | CnAud={aud:5.2f} | P(a* healthy)={p_ok:.3f} | E[d]={d_hat:.3f} (true 0.65)", flush=True)
    print()

    # --- 3B: Scaling Sweep over K (levers) and M (targets) on World A (State Shift) ---
    print("--- Control 3B: Scaling Sweep on World A (seeds 6000..6019; independent from Mod 2 seeds 4000..4019) ---")
    print(f"  {'(K, M)':8s} | {'Comp-VOI':>9s} | {'NoAudPost':>9s} | {'LevGrp':>8s} | {'Dir-Joint':>9s} | {'Oracle':>7s} | {'Gain vs Joint (SE)':>18s} | {'CnAud':>5s}")
    print("  " + "-" * 94)
    for K, M in ((2, 1), (4, 1), (4, 6), (8, 6), (12, 6), (16, 6)):
        r_c = _run_batch(pool, "A_shift", 6000, n_seeds, "Comp-VOI", K=K, M=M, T=360)
        r_n = _run_batch(pool, "A_shift", 6000, n_seeds, "Comp-NoAudit-Post", K=K, M=M, T=360)
        r_g = _run_batch(pool, "A_shift", 6000, n_seeds, "Direct-LeverGrouped", K=K, M=M, T=360)
        r_j = _run_batch(pool, "A_shift", 6000, n_seeds, "Direct-Joint-Pooled", K=K, M=M, T=360)
        r_o = _run_batch(pool, "A_shift", 6000, n_seeds, "Oracle", K=K, M=M, T=360)
        lc = statistics.mean(r["cn_ll_first25"] for r in r_c)
        ln = statistics.mean(r["cn_ll_first25"] for r in r_n)
        lg = statistics.mean(r["cn_ll_first25"] for r in r_g)
        lj = statistics.mean(r["cn_ll_first25"] for r in r_j)
        lo = statistics.mean(r["cn_ll_first25"] for r in r_o)
        diff_m, diff_se = _mean_se([rj["cn_ll_first25"] - rc["cn_ll_first25"] for rc, rj in zip(r_c, r_j)])
        aud = statistics.mean(r["cn_audits"] for r in r_c)
        print(f"  ({K:2d},{M:2d})  | {lc:9.4f} | {ln:9.4f} | {lg:8.4f} | {lj:9.4f} | {lo:7.4f} | {diff_m:+7.4f}+/-{diff_se:6.4f}   | {aud:5.2f}", flush=True)
    print()

    # --- 3C: Composition Gate Break (World E: gate row G[0, :] shifts while lever a* stays healthy!) ---
    print("--- Control 3C: Composition Gate Break (World E: G[0,:] shifts, R1 healthy; seeds 7000..7019) ---")
    for ag in ("Comp-VOI", "Comp-RandAudit", "Comp-NoAudit-Post", "Direct-LeverGrouped", "Direct-Joint-Pooled", "Frozen-R1", "Oracle"):
        rows = _run_batch(pool, "E_gate_break", 7000, n_seeds, ag, K=8, M=6, T=360)
        ll_all, se_all = _mean_se([r["cn_ll_all"] for r in rows])
        ll_25 = statistics.mean(r["cn_ll_first25"] for r in rows)
        opt = 100.0 * statistics.mean(r["cn_opt_tail30"] for r in rows)
        aud = statistics.mean(r["cn_audits"] for r in rows)
        if ag in ("Comp-VOI", "Comp-RandAudit", "Comp-NoAudit-Post", "Frozen-R1"):
            g_ok = f"{sum(1 for r in rows if r['gate_revised_ok'])}/{n_seeds}"
            t_revs = [r["t_gate_rev"] for r in rows if r["t_gate_rev"] is not None]
            t_str = f"{statistics.mean(t_revs):.1f}t" if t_revs else "N/A"
        else:
            g_ok, t_str = "N/A", "N/A"
        print(f"  {ag:20s} | Cn LL={ll_all:.4f}+/-{se_all:.4f} | LL25={ll_25:.4f} | OptPrb={opt:5.1f}% | CnAud={aud:5.2f} | RevGate={g_ok:5s} (t={t_str})", flush=True)


if __name__ == "__main__":
    t0 = time.time()
    run_module_1()
    workers = min(os.cpu_count() or 1, 4)
    with ProcessPoolExecutor(max_workers=workers) as pool:
        run_module_2(n_seeds=20, pool=pool)
        run_module_3(n_seeds=20, pool=pool)
    print(f"\nTotal runtime: {time.time() - t0:.2f}s")
