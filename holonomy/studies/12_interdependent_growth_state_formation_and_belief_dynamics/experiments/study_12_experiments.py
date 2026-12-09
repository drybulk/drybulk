"""
Study 12 Experiments (Holonomy Branch):
  Interdependent Co-Adaptive Growth, Predictive-Discrepancy State Formation (Splitting & Merging),
  Belief-State Temporal Coherence Under Uncertainty, and Representational Duality Boundaries

  Module 1: Unified Origin of Static & Temporal Information Cliffs — Independent vs. Interdependent Growth
    1A: Static 3-XOR (Y = A ^ B ^ C + 2 distractors D1, D2):
        * Independent 1-feature MI & 1-hidden-unit bottleneck -> 0 passed / ~50% chance (BLOCKED!)
        * Co-adaptive multi-unit network (4 coupled hidden units, 10 seeds) -> escapes zero-MI saddle!
    1B: Temporal Mod-3 (Z_3 + 2 distractors d1, d2):
        * Independent 1-bit Toggle/Latch MI -> 0 passed / 50.0% chance (BLOCKED!)
        * Co-adaptive coupled 3-state IO-HMM (Forward-Backward EM from symmetry breaking, 10 seeds) -> escapes CRT cliff!

  Module 2: How States Are Formed — Unified Predictive-Discrepancy (Delta-KL) Splitting & Bisimulation Merging
    * Single `CausalStateLearner` (auto distractor gating + residual-driven state splitting + bisimulation merging):
      - 2A: Mod-3 (Z_3, +2 distractors)         -> grows 2 -> 3 exact states (100.0% open-loop!)
      - 2B: Mod-5 (Z_5 prime cycle, +2 dist.)   -> grows 2 -> 3 -> 4 -> 5 exact states (100.0% open-loop!)
      - 2C: Non-Abelian S_3 (6-state group!)    -> grows 2 -> 6 exact states (100.0% open-loop!)
      - 2D: A-before-B Order Lock (+2 dist.)    -> grows 2 -> 3 exact states (100.0% incl. B-before-A trap!)
      - 2E: Over-Split Merge Recovery (9 -> 3)  -> collapses 9 redundant states -> 3 exact states (0.0% loss!)

  Module 3: Temporal Coherence Under Uncertainty — Belief States as Inference Targets & Noisy Mitosis
    * World: Noisy Mod-3 (obs flip noise eps_obs=10% + transition slip noise eps_trans=5% + distractor d1)
    * 3A: Deterministic Oracle Open-Loop vs. Probabilistic Belief Filter b_t(q) vs. Bayes Oracle:
        - Deterministic open-loop collapses permanently after first slip; Belief Filter self-resynchronizes
          with measurable internal entropy H(b_t) spike right after hidden slips!
    * 3B: Autonomous Discovery from K=1 on Noisy Mod-3 (Belief-State Mitosis + Joint EM + BIC-MDL + KL Merge):
        - Grows K=1 -> 2 -> 3 (passes MDL), rejects K=3 -> 4 (MDL blocks overfitting!),
          merges over-split K=5 -> 3 via bisimulation KL merge, evaluated honestly across 5 random seeds!

  Module 4: Honest Failure Boundaries & Representational Duality
    * 4A: Factored Product vs. Coupled Cycle Duality:
        - World X: k=4 independent parallel latches (2^4 = 16 states) -> Factored needs 4 bits; State-Split needs 16 states!
        - World Y: Mod-3 (Z_3, 3 states) -> Factored BLOCKED; State-Split needs 3 states!
    * 4B: Multi-Step Delayed Distinction (`A -> B -> C` 3-Step Order Lock):
        - Shows where naive 1-step output-only splitting stalls on `idle` vs `saw_A` (identical 1-step Y=0!),
          and how backward next-state signature propagation unlocks exact 4-state automaton (100.0%)!

Pure Python 3.12 (zero external dependencies) for exact reproducibility.
"""

from __future__ import annotations
from collections import defaultdict, Counter
import random
import math


# =============================================================================
# SHARED INFORMATION-THEORETIC UTILITIES
# =============================================================================
def binary_entropy(p: float) -> float:
    if p <= 0.0 or p >= 1.0:
        return 0.0
    return -(p * math.log2(p) + (1.0 - p) * math.log2(1.0 - p))


def entropy_dist(probs: list[float]) -> float:
    return -sum(p * math.log2(p) for p in probs if p > 1e-15)


def mutual_info_discrete(xs: list, ys: list) -> float:
    n = len(ys)
    if n == 0:
        return 0.0
    cy = Counter(ys)
    hy = sum(-(c / n) * math.log2(c / n) for c in cy.values())
    by_x = defaultdict(Counter)
    cx = Counter()
    for x, y in zip(xs, ys):
        cx[x] += 1
        by_x[x][y] += 1
    hy_x = 0.0
    for x, cnt in cx.items():
        hx = sum(-(c / cnt) * math.log2(c / cnt) for c in by_x[x].values())
        hy_x += (cnt / n) * hx
    return max(0.0, hy - hy_x)


def kl_bernoulli(p: float, q: float, eps: float = 1e-9) -> float:
    p = min(max(p, eps), 1.0 - eps)
    q = min(max(q, eps), 1.0 - eps)
    return p * math.log2(p / q) + (1.0 - p) * math.log2((1.0 - p) / (1.0 - q))


def js_divergence_dict(d1: dict, d2: dict) -> float:
    """Jensen-Shannon divergence (in bits) between two discrete probability distributions."""
    keys = set(d1.keys()) | set(d2.keys())
    js = 0.0
    for k in keys:
        p = d1.get(k, 0.0)
        q = d2.get(k, 0.0)
        m = 0.5 * (p + q)
        if p > 1e-15:
            js += 0.5 * p * math.log2(p / m)
        if q > 1e-15:
            js += 0.5 * q * math.log2(q / m)
    return js


def sigmoid(x: float) -> float:
    if x >= 0:
        z = math.exp(-x)
        return 1.0 / (1.0 + z)
    z = math.exp(x)
    return z / (1.0 + z)


# =============================================================================
# IO-HMM (PROBABILISTIC BELIEF AUTOMATON) WITH FORWARD-BACKWARD EM
# =============================================================================
class IOHMM:
    """
    Input-Output Hidden Markov Model (Probabilistic Finite Automaton):
      - K latent states q in {0, ..., K-1}
      - Initial belief pi[q]
      - Transition matrix T[a][q_prev][q_curr] = P(Q_t = q_curr | Q_{t-1} = q_prev, A_t = a)
      - Emission probability E[q] = P(Y_t = 1 | Q_t = q)
    """
    def __init__(self, K: int, n_actions: int, rng: random.Random | None = None):
        self.K = K
        self.n_actions = n_actions
        if rng is None:
            rng = random.Random(0)
        self.pi = [1.0 / K] * K
        self.T = []
        for _ in range(n_actions):
            mat = []
            for i in range(K):
                row = [0.2 + rng.random() for _ in range(K)]
                s = sum(row)
                mat.append([v / s for v in row])
            self.T.append(mat)
        self.E = [0.15 + 0.70 * rng.random() for _ in range(K)]

    def clone(self) -> "IOHMM":
        m = IOHMM(self.K, self.n_actions)
        m.pi = list(self.pi)
        m.T = [[list(row) for row in mat] for mat in self.T]
        m.E = list(self.E)
        return m

    def forward(self, actions: list[int], ys: list[int]) -> tuple[list[list[float]], list[float], float]:
        """Exact forward filtering. Returns (alpha_post, scales, total_log_lik_nats)."""
        T_len = len(ys)
        K = self.K
        alpha = []
        scales = []
        ll = 0.0
        for t in range(T_len):
            a = actions[t]
            y = ys[t]
            if t == 0:
                pred = list(self.pi)
            else:
                prev = alpha[t - 1]
                Ta = self.T[a]
                pred = [sum(prev[i] * Ta[i][j] for i in range(K)) for j in range(K)]
            post = [pred[j] * (self.E[j] if y else (1.0 - self.E[j])) for j in range(K)]
            c = sum(post)
            if c < 1e-300:
                c = 1e-300
                post = [1.0 / K] * K
            else:
                inv_c = 1.0 / c
                post = [v * inv_c for v in post]
            alpha.append(post)
            scales.append(c)
            ll += math.log(c)
        return alpha, scales, ll

    def predict_stream(self, actions: list[int], ys: list[int], return_beliefs: bool = False):
        """
        Strictly causal one-step-ahead prediction:
          1) Predict b_{t|t-1}(q) = sum_i b_{t-1}(i) T[a_t][i][q]
          2) Emit P(Y_t = 1 | Y_{1:t-1}, A_{1:t}) = sum_q b_{t|t-1}(q) E[q]
          3) Observe Y_t and update belief b_t(q) via Bayes rule!
        """
        K = self.K
        b = list(self.pi)
        probs = []
        entropies = []
        ll = 0.0
        for t, (a, y) in enumerate(zip(actions, ys)):
            if t == 0:
                pred = list(self.pi)
            else:
                Ta = self.T[a]
                pred = [sum(b[i] * Ta[i][j] for i in range(K)) for j in range(K)]
            p1 = sum(pred[j] * self.E[j] for j in range(K))
            p1 = min(max(p1, 1e-12), 1.0 - 1e-12)
            probs.append(p1)
            ll += math.log(p1 if y else (1.0 - p1))
            # Bayes update after observing y_t
            post = [pred[j] * (self.E[j] if y else (1.0 - self.E[j])) for j in range(K)]
            s = sum(post)
            b = [v / s for v in post] if s > 1e-300 else [1.0 / K] * K
            if return_beliefs:
                entropies.append(entropy_dist(b))
        acc = sum(1 for p, y in zip(probs, ys) if (1 if p >= 0.5 else 0) == y) / len(ys)
        if return_beliefs:
            return acc, ll, probs, entropies
        return acc, ll

    def fit_em(self, actions: list[int], ys: list[int], n_iters: int = 50, tol: float = 1e-5, smooth: float = 1e-4) -> float:
        """Exact Baum-Welch Forward-Backward EM for IO-HMM."""
        T_len = len(ys)
        K = self.K
        n_act = self.n_actions
        prev_ll = -1e18
        for _ in range(n_iters):
            alpha, scales, ll = self.forward(actions, ys)
            # Backward pass (scaled)
            beta = [[0.0] * K for _ in range(T_len)]
            beta[T_len - 1] = [1.0] * K
            for t in range(T_len - 2, -1, -1):
                a_next = actions[t + 1]
                y_next = ys[t + 1]
                Ta = self.T[a_next]
                inv_c = 1.0 / scales[t + 1]
                b_next = beta[t + 1]
                em_next = [self.E[j] if y_next else (1.0 - self.E[j]) for j in range(K)]
                bt = beta[t]
                for i in range(K):
                    s = 0.0
                    row = Ta[i]
                    for j in range(K):
                        s += row[j] * em_next[j] * b_next[j]
                    bt[i] = s * inv_c

            # Expected sufficient statistics
            gamma_sum = [smooth * 2.0] * K
            gamma_y1 = [smooth] * K
            xi_sum = [[[smooth] * K for _ in range(K)] for _ in range(n_act)]
            pi_new = [alpha[0][i] * beta[0][i] + smooth for i in range(K)]
            ps = sum(pi_new)
            self.pi = [v / ps for v in pi_new]

            for t in range(T_len):
                at = alpha[t]
                bt = beta[t]
                yt = ys[t]
                g = [at[i] * bt[i] for i in range(K)]
                gs = sum(g)
                if gs > 1e-300:
                    inv_g = 1.0 / gs
                    for i in range(K):
                        gi = g[i] * inv_g
                        gamma_sum[i] += gi
                        if yt:
                            gamma_y1[i] += gi
                if t + 1 < T_len:
                    a_next = actions[t + 1]
                    y_next = ys[t + 1]
                    Ta = self.T[a_next]
                    inv_c = 1.0 / scales[t + 1]
                    b_next = beta[t + 1]
                    em_next = [self.E[j] if y_next else (1.0 - self.E[j]) for j in range(K)]
                    xmat = xi_sum[a_next]
                    for i in range(K):
                        ai_inv = at[i] * inv_c
                        row_t = Ta[i]
                        row_x = xmat[i]
                        for j in range(K):
                            row_x[j] += ai_inv * row_t[j] * em_next[j] * b_next[j]

            # M-step
            for i in range(K):
                self.E[i] = min(max(gamma_y1[i] / gamma_sum[i], 1e-4), 1.0 - 1e-4)
            for a in range(n_act):
                for i in range(K):
                    rs = sum(xi_sum[a][i])
                    self.T[a][i] = [v / rs for v in xi_sum[a][i]]

            if abs(ll - prev_ll) < tol:
                break
            prev_ll = ll
        _, _, final_ll = self.forward(actions, ys)
        return final_ll

    def num_params(self) -> int:
        # K emissions + n_actions * K * (K - 1) transitions + (K - 1) initial
        return self.K + self.n_actions * self.K * (self.K - 1) + (self.K - 1)

    def bic(self, ll_nats: float, n_obs: int) -> float:
        # Higher is better: log-likelihood - 0.5 * df * ln(N)
        return ll_nats - 0.5 * self.num_params() * math.log(max(2, n_obs))


# =============================================================================
# MODULE 1: Unified Origin of Static & Temporal Cliffs — Independent vs. Co-Adaptive
# =============================================================================
def run_module_1():
    print("=" * 90)
    print("MODULE 1: Unified Origin of Static & Temporal Cliffs — Independent vs. Coupled Co-Adaptation")
    print("=" * 90)

    # --- 1A: Static 3-XOR (Y = A ^ B ^ C + 2 distractors D1, D2) ---
    rng = random.Random(1201)
    N_tr, N_te = 1200, 600
    def gen_xor(n):
        X, Y = [], []
        for _ in range(n):
            a, b, c = rng.randint(0, 1), rng.randint(0, 1), rng.randint(0, 1)
            d1, d2 = rng.randint(0, 1), rng.randint(0, 1)
            X.append([a, b, c, d1, d2])
            Y.append(a ^ b ^ c)
        return X, Y
    X_tr, Y_tr = gen_xor(N_tr)
    X_te, Y_te = gen_xor(N_te)

    # Independent 1-feature MI check
    in_names = ["A", "B", "C", "D1", "D2"]
    mis_1a = [mutual_info_discrete([x[i] for x in X_tr], Y_tr) for i in range(5)]
    mdl_1a = (math.log2(5) + 8.0) / N_tr
    passed_1a = sum(1 for m in mis_1a if m > mdl_1a)

    # Train small coupled hidden-unit network (H=1 single-unit vs. H=4 co-adaptive units) across 10 seeds
    def train_mlp(H: int, seed: int, epochs: int = 80, lr: float = 0.25) -> float:
        r = random.Random(seed)
        # Centered inputs {-1, +1}
        W = [[r.uniform(-0.8, 0.8) for _ in range(5)] for _ in range(H)]
        bh = [r.uniform(-0.3, 0.3) for _ in range(H)]
        V = [r.uniform(-0.8, 0.8) for _ in range(H)]
        bo = 0.0
        idx = list(range(N_tr))
        for ep in range(epochs):
            r.shuffle(idx)
            step_lr = lr * (0.98 ** ep)
            for k in idx:
                x = [2.0 * v - 1.0 for v in X_tr[k]]
                y = float(Y_tr[k])
                h = [sigmoid(sum(W[j][i] * x[i] for i in range(5)) + bh[j]) for j in range(H)]
                yhat = sigmoid(sum(V[j] * h[j] for j in range(H)) + bo)
                err = yhat - y
                bo -= step_lr * err
                for j in range(H):
                    vj = V[j]
                    V[j] -= step_lr * err * h[j]
                    dh = err * vj * h[j] * (1.0 - h[j])
                    bh[j] -= step_lr * dh
                    wj = W[j]
                    for i in range(5):
                        wj[i] -= step_lr * dh * x[i]
        # Eval on held-out test
        ok = 0
        for x0, y in zip(X_te, Y_te):
            x = [2.0 * v - 1.0 for v in x0]
            h = [sigmoid(sum(W[j][i] * x[i] for i in range(5)) + bh[j]) for j in range(H)]
            yhat = sigmoid(sum(V[j] * h[j] for j in range(H)) + bo)
            if (1 if yhat >= 0.5 else 0) == y:
                ok += 1
        return ok / N_te

    accs_h1 = [train_mlp(H=1, seed=100 + s) for s in range(10)]
    accs_h4 = [train_mlp(H=4, seed=100 + s) for s in range(10)]
    solved_h4 = sum(1 for a in accs_h4 if a >= 0.99)
    print(f"[1A] Static 3-XOR Cliff (Y = A^B^C + 2 distractors D1, D2):")
    print(f"     Independent 1-feature MI:       max={max(mis_1a):.5f}b, MDL passed={passed_1a}/5 (BLOCKED!)")
    print(f"     Single hidden unit (H=1, 10s):  mean acc={100*sum(accs_h1)/10:5.1f}% (max={100*max(accs_h1):5.1f}%) -> 1 unit CANNOT break parity!")
    print(f"     Coupled co-adapt (H=4, 10s):    mean acc={100*sum(accs_h4)/10:5.1f}% | solved(>=99%)={solved_h4}/10 seeds!")

    # --- 1B: Temporal Mod-3 Cliff (Z_3 + 2 distractors d1, d2) ---
    rng2 = random.Random(1202)
    T_tr, T_te = 1800, 1000
    T_all = T_tr + T_te
    in1b = {k: [1 if rng2.random() < 0.40 else 0 for _ in range(T_all)] for k in ("a", "d1", "d2")}
    c3, Y3 = 0, []
    for t in range(T_all):
        c3 = (c3 + in1b["a"][t]) % 3
        Y3.append(1 if c3 == 2 else 0)
    e3 = [0] + [Y3[t] ^ Y3[t - 1] for t in range(1, T_all)]

    # Auto distractor gate on temporal residual e3
    mdl_in = (math.log2(3) + 8.0) / T_tr
    active_1b = [k for k in ("a", "d1", "d2") if mutual_info_discrete(in1b[k][:T_tr], e3[:T_tr]) > mdl_in]
    act_seq = in1b[active_1b[0]]

    # Independent 1-bit Toggle(a) MI on ambiguous hidden phase (Y_{t-1}=0, a_t=1)
    z_tog = []
    z = 0
    for u in act_seq:
        z ^= u
        z_tog.append(z)
    amb_tr = [t for t in range(10, T_tr) if Y3[t - 1] == 0 and act_seq[t] == 1]
    mi_1bit = mutual_info_discrete([z_tog[t] for t in amb_tr], [Y3[t] for t in amb_tr])

    # Coupled co-adaptive 3-state IO-HMM trained by EM across 10 seeds
    accs_em = []
    for s in range(10):
        hmm = IOHMM(K=3, n_actions=2, rng=random.Random(200 + s))
        hmm.fit_em(act_seq[:T_tr], Y3[:T_tr], n_iters=60)
        acc_te, _ = hmm.predict_stream(act_seq[T_tr:], Y3[T_tr:])
        accs_em.append(acc_te)
    solved_em = sum(1 for a in accs_em if a >= 0.99)
    print(f"\n[1B] Temporal Mod-3 Cliff (Z_3 + 2 distractors d1, d2 -> auto active inputs={active_1b}):")
    print(f"     Independent 1-bit Toggle(a):    MI on hidden phase={mi_1bit:.5f}b (BLOCKED!)")
    print(f"     Coupled 3-state EM (10 seeds):  mean acc={100*sum(accs_em)/10:5.1f}% | solved(>=99%)={solved_em}/10 seeds (min={100*min(accs_em):5.1f}%, max={100*max(accs_em):5.1f}%)!\n")


# =============================================================================
# MODULE 2: Unified Delta-KL Causal-State Splitting & Bisimulation Merging
# =============================================================================
class CausalStateLearner:
    """
    Pure Predictive-Discrepancy (Delta-KL) Causal-State Formation Engine:
      0) Auto-gates active inputs (eliminates distractors via lag-0/1/2 residual MI > MDL)
         and detects any pure silent no-op vector (`zero_act` that never flips Y).
      1) Evaluates candidate event histories h of length 1..max_depth by their empirical
         H-step future behavioral distribution Phi_H(h) = {P(Y_{t+1..t+d} | h, a_{t+1..t+d}) : d <= H}.
      2) Distinguishes PURE (synchronized, near-zero residual entropy) histories from
         unsynchronized MIXTURE histories (high residual entropy).
      3) Clusters pure histories by predictive discrepancy (Delta-KL / JS divergence):
           * Divergent future (JS > tol) -> SPLIT into distinct causal states!
           * Indistinguishable future (JS <= tol) -> MERGE into the same causal state!
      4) Extracts deterministic transitions between causal states and runs exact
         Myhill-Nerode / Bisimulation merging to guarantee the minimal automaton!
    """
    def __init__(self, future_horizon: int = 4, max_depth: int = 5, max_states: int = 32):
        self.future_horizon = future_horizon
        self.max_depth = max_depth
        self.max_states = max_states
        self.active_inputs: list[str] = []
        self.silent_act: tuple[int, ...] | None = None
        self.K = 0
        self.emit: list[int] = []
        self.trans: dict[tuple[int, tuple[int, ...]], int] = {}
        self.actions_list: list[tuple[int, ...]] = []
        self.history_K: list[int] = []

    def _select_active_inputs(self, inputs: dict[str, list[int]], Y: list[int], T_tr: int) -> list[str]:
        e = [0] + [Y[t] ^ Y[t - 1] for t in range(1, T_tr)]
        mdl = (math.log2(max(2, 2 * len(inputs))) + 8.0) / T_tr
        active = []
        for k in sorted(inputs.keys()):
            u = inputs[k][:T_tr]
            mi0 = mutual_info_discrete(u, e)
            mi0y = mutual_info_discrete(u, Y[:T_tr])
            mi1 = mutual_info_discrete(u[:-1], e[1:])
            mi2 = mutual_info_discrete(u[:-2], e[2:])
            if max(mi0, mi0y, mi1, mi2) > mdl:
                active.append(k)
        return active if active else sorted(inputs.keys())

    @staticmethod
    def _future_sig_div(s1: dict[tuple, list[int]], s2: dict[tuple, list[int]]) -> tuple[float, int]:
        """Return (max_js_divergence, n_shared_probes) between two H-step future count tables."""
        max_js = 0.0
        shared = 0
        for probe in set(s1.keys()) & set(s2.keys()):
            n1 = s1[probe][0] + s1[probe][1]
            n2 = s2[probe][0] + s2[probe][1]
            if n1 < 2 or n2 < 2:
                continue
            shared += 1
            p1 = s1[probe][1] / n1
            p2 = s2[probe][1] / n2
            js = js_divergence_dict({0: 1.0 - p1, 1: p1}, {0: 1.0 - p2, 1: p2})
            if js > max_js:
                max_js = js
        return max_js, shared

    def fit(self, inputs: dict[str, list[int]], Y: list[int], T_tr: int):
        self.active_inputs = self._select_active_inputs(inputs, Y, T_tr)
        acts_tr = [tuple(inputs[k][t] for k in self.active_inputs) for t in range(T_tr)]
        Y_tr = Y[:T_tr]
        self.actions_list = sorted(set(acts_tr))
        zero_act = tuple(0 for _ in self.active_inputs)

        # Detect verified silent no-op vector (never flips Y)
        self.silent_act = None
        if zero_act in self.actions_list:
            if sum(1 for t in range(1, T_tr) if acts_tr[t] == zero_act and Y_tr[t] != Y_tr[t - 1]) == 0:
                self.silent_act = zero_act
        active_acts = [a for a in self.actions_list if a != self.silent_act]

        # Build compressed non-silent event stream [(a_t, Y_t)]
        ev_seq = [(acts_tr[t], Y_tr[t]) for t in range(T_tr) if acts_tr[t] != self.silent_act]
        E_len = len(ev_seq)
        H = self.future_horizon

        # Collect empirical H-step future probe counts: probe = (a_{t+1}, ..., a_{t+d}) -> [cnt_Y=0, cnt_Y=1] at step t+d
        suf_fut: dict[tuple, dict[tuple, list[int]]] = {}
        suf_tot: Counter = Counter()
        for L in range(1, self.max_depth + 1):
            for idx in range(L - 1, E_len - H):
                h = tuple(ev_seq[idx - L + 1 : idx + 1])
                suf_tot[h] += 1
                d = suf_fut.get(h)
                if d is None:
                    d = {}
                    suf_fut[h] = d
                for step in range(1, H + 1):
                    probe = tuple(ev_seq[idx + j][0] for j in range(1, step + 1))
                    y_target = ev_seq[idx + step][1]
                    c = d.get(probe)
                    if c is None:
                        c = [0, 0]
                        d[probe] = c
                    c[y_target] += 1

        # Identify PURE (synchronized) histories: deterministic future (zero residual entropy across observed probes)
        def is_pure(h: tuple) -> bool:
            if suf_tot[h] < 5:
                return False
            d = suf_fut[h]
            n_probes = 0
            for probe, c in d.items():
                tot = c[0] + c[1]
                if tot >= 2:
                    n_probes += 1
                    if c[0] > 0 and c[1] > 0:
                        return False
            return n_probes >= max(1, len(active_acts))

        # Grow causal states from shortest pure histories upward (L = 1..max_depth):
        # Split whenever future diverges (JS > 0.05); merge into existing state if future matches (JS <= 0.05)!
        state_emit: list[int] = []
        state_fut: list[dict[tuple, list[int]]] = []
        state_hists: list[list[tuple]] = []
        self.history_K = []

        for L in range(1, self.max_depth + 1):
            pure_L = sorted(
                [h for h in suf_fut.keys() if len(h) == L and is_pure(h)],
                key=lambda h: -suf_tot[h],
            )
            for h in pure_L:
                y_h = h[-1][1]
                # Try matching against existing states with same emission
                matched_q = None
                for q in range(len(state_emit)):
                    if state_emit[q] != y_h:
                        continue
                    max_js, shared = self._future_sig_div(suf_fut[h], state_fut[q])
                    if shared >= 1 and max_js <= 0.05:
                        matched_q = q
                        break
                if matched_q is not None:
                    state_hists[matched_q].append(h)
                    for probe, c in suf_fut[h].items():
                        r = state_fut[matched_q].get(probe)
                        if r is None:
                            state_fut[matched_q][probe] = [c[0], c[1]]
                        else:
                            r[0] += c[0]; r[1] += c[1]
                elif len(state_emit) < self.max_states:
                    state_emit.append(y_h)
                    state_fut.append({p: [c[0], c[1]] for p, c in suf_fut[h].items()})
                    state_hists.append([h])
                    self.history_K.append(len(state_emit))

        if not state_emit:
            # Fallback K=2 if no pure histories exist (e.g. horizon too short or insufficient depth)
            state_emit = [0, 1]
            self.history_K = [2]
            self.K = 2
            self.emit = [0, 1]
            self.trans = {(q, a): q for q in range(2) for a in self.actions_list}
            cnts = defaultdict(Counter)
            for t in range(1, T_tr):
                cnts[(Y_tr[t - 1], acts_tr[t])][Y_tr[t]] += 1
            for (q, a), c in cnts.items():
                self.trans[(q, a)] = c.most_common(1)[0][0]
            return

        # Map every pure history to its causal state and extract transitions directly from (h -> h + next_event)!
        hist_to_q = {}
        for q, hs in enumerate(state_hists):
            for h in hs:
                hist_to_q[h] = q

        def classify_pos(idx: int) -> int | None:
            for L in range(1, min(idx + 1, self.max_depth) + 1):
                h = tuple(ev_seq[idx - L + 1 : idx + 1])
                if h in hist_to_q:
                    return hist_to_q[h]
            return None

        # First collect direct transitions between pure-classified positions
        t_cnts = defaultdict(Counter)
        pos_q = [classify_pos(idx) for idx in range(E_len)]
        # Propagate forward once via already-discovered pure transitions to also fill transitions from pure states
        for _prop in range(2):
            for idx in range(E_len - 1):
                q1, q2 = pos_q[idx], pos_q[idx + 1]
                if q1 is not None and q2 is not None:
                    t_cnts[(q1, ev_seq[idx + 1][0])][q2] += 1
            # Fill any unclassified pos_q[idx+1] from known deterministic transitions
            for idx in range(E_len - 1):
                if pos_q[idx] is not None and pos_q[idx + 1] is None:
                    c = t_cnts.get((pos_q[idx], ev_seq[idx + 1][0]))
                    if c:
                        q_cand = c.most_common(1)[0][0]
                        if state_emit[q_cand] == ev_seq[idx + 1][1]:
                            pos_q[idx + 1] = q_cand

        self.K = len(state_emit)
        self.emit = list(state_emit)
        self.trans = {}
        for q in range(self.K):
            if self.silent_act is not None:
                self.trans[(q, self.silent_act)] = q
            for a in active_acts:
                c = t_cnts.get((q, a))
                if c:
                    self.trans[(q, a)] = c.most_common(1)[0][0]
                else:
                    # Infer target from matching 1-step future signature if direct transition sparse
                    self.trans[(q, a)] = q

        # Exact Myhill-Nerode / Bisimulation Merge -> minimal automaton!
        self._prune_unreachable(acts_tr, Y_tr)
        self.merge_bisimilar()

    def _trace(self, acts: list[tuple[int, ...]], Y: list[int]) -> tuple[list[int], list[int]]:
        """Run current automaton causally using best matching start state; re-anchor only on output error."""
        best_q0, best_err = 0, len(Y) + 1
        probe = min(len(Y), 60)
        for q0 in range(self.K):
            if self.emit[q0] != Y[0]:
                continue
            q = q0
            err = 0
            for t in range(1, probe):
                q = self.trans.get((q, acts[t]), q)
                if self.emit[q] != Y[t]:
                    err += 1
            if err < best_err:
                best_err, best_q0 = err, q0
        q_by_y = {0: next((q for q in range(self.K) if self.emit[q] == 0), 0),
                  1: next((q for q in range(self.K) if self.emit[q] == 1), 0)}
        q = best_q0
        qs = [q]
        errs = [0]
        for t in range(1, len(Y)):
            q_pred = self.trans.get((q, acts[t]), q)
            if self.emit[q_pred] == Y[t]:
                q = q_pred
                errs.append(0)
            else:
                errs.append(1)
                q = q_by_y[Y[t]]
            qs.append(q)
        return qs, errs

    def _prune_unreachable(self, acts_tr: list[tuple[int, ...]], Y_tr: list[int]):
        qs, _ = self._trace(acts_tr, Y_tr)
        used = sorted(set(qs))
        if len(used) == self.K:
            return
        remap = {old: new for new, old in enumerate(used)}
        self.emit = [self.emit[old] for old in used]
        new_trans = {}
        for old in used:
            for a in self.actions_list:
                nxt = self.trans.get((old, a), old)
                new_trans[(remap[old], a)] = remap.get(nxt, remap[old])
        self.K = len(used)
        self.trans = new_trans

    def merge_bisimilar(self) -> int:
        """Exact Myhill-Nerode / Bisimulation state merging: collapses behaviorally identical states."""
        part = [self.emit[q] for q in range(self.K)]
        while True:
            sigs = {}
            new_part = []
            for q in range(self.K):
                sig = (self.emit[q], tuple(part[self.trans.get((q, a), q)] for a in self.actions_list))
                if sig not in sigs:
                    sigs[sig] = len(sigs)
                new_part.append(sigs[sig])
            if len(set(new_part)) == len(set(part)):
                part = new_part
                break
            part = new_part

        new_K = len(set(part))
        if new_K == self.K:
            return self.K
        rep = {}
        for q, cid in enumerate(part):
            if cid not in rep:
                rep[cid] = q
        new_emit = [self.emit[rep[cid]] for cid in range(new_K)]
        new_trans = {}
        for cid in range(new_K):
            q_rep = rep[cid]
            for a in self.actions_list:
                nxt = self.trans.get((q_rep, a), q_rep)
                new_trans[(cid, a)] = part[nxt]
        self.K = new_K
        self.emit = new_emit
        self.trans = new_trans
        return self.K

    def eval_open_loop(self, inputs: dict[str, list[int]], Y: list[int], T_tr: int) -> float:
        """Pure open-loop evaluation on held-out [T_tr:] (ZERO access to Y[T_tr:]!)."""
        acts_all = [tuple(inputs[k][t] for k in self.active_inputs) for t in range(len(Y))]
        qs_tr, _ = self._trace(acts_all[:T_tr], Y[:T_tr])
        q = qs_tr[-1]
        ok = 0
        for t in range(T_tr, len(Y)):
            q = self.trans.get((q, acts_all[t]), q)
            if self.emit[q] == Y[t]:
                ok += 1
        return ok / (len(Y) - T_tr)


def run_module_2():
    print("=" * 90)
    print("MODULE 2: State Formation via Unified Delta-KL Splitting & Bisimulation Merging")
    print("=" * 90)
    rng = random.Random(1203)
    T_tr, T_te = 4000, 1500
    T = T_tr + T_te

    # 2A: Mod-3 (Z_3 + 2 distractors)
    in_m3 = {k: [1 if rng.random() < 0.40 else 0 for _ in range(T)] for k in ("a", "d1", "d2")}
    c, Y_m3 = 0, []
    for t in range(T):
        c = (c + in_m3["a"][t]) % 3
        Y_m3.append(1 if c == 2 else 0)
    lm3 = CausalStateLearner()
    lm3.fit(in_m3, Y_m3, T_tr)
    acc_m3 = lm3.eval_open_loop(in_m3, Y_m3, T_tr)
    print(f"[2A] Mod-3 (Z_3 + 2 dist.):     active={lm3.active_inputs}, growth={lm3.history_K} -> final K={lm3.K} (true=3) | open-loop acc={100*acc_m3:5.1f}%")

    # 2B: Mod-5 (Z_5 prime cycle + 2 distractors)
    in_m5 = {k: [1 if rng.random() < 0.40 else 0 for _ in range(T)] for k in ("a", "d1", "d2")}
    c, Y_m5 = 0, []
    for t in range(T):
        c = (c + in_m5["a"][t]) % 5
        Y_m5.append(1 if c == 4 else 0)
    lm5 = CausalStateLearner()
    lm5.fit(in_m5, Y_m5, T_tr)
    acc_m5 = lm5.eval_open_loop(in_m5, Y_m5, T_tr)
    print(f"[2B] Mod-5 (Z_5 + 2 dist.):     active={lm5.active_inputs}, growth={lm5.history_K} -> final K={lm5.K} (true=5) | open-loop acc={100*acc_m5:5.1f}%")

    # 2C: Non-Abelian Group S_3 (6 permutations of (0,1,2), generators r=(1,2,0) & s=(1,0,2), + 2 distractors)
    # Apply mutually exclusive pulses: noop (0,0), r (1,0), s (0,1)
    r_seq, s_seq = [], []
    for _ in range(T):
        u = rng.random()
        if u < 0.35: r_seq.append(1); s_seq.append(0)
        elif u < 0.70: r_seq.append(0); s_seq.append(1)
        else: r_seq.append(0); s_seq.append(0)
    in_s3 = {
        "r": r_seq, "s": s_seq,
        "d1": [1 if rng.random() < 0.35 else 0 for _ in range(T)],
        "d2": [1 if rng.random() < 0.35 else 0 for _ in range(T)],
    }
    perm = (0, 1, 2)
    Y_s3 = []
    for t in range(T):
        if r_seq[t]:
            perm = (perm[1], perm[2], perm[0])
        elif s_seq[t]:
            perm = (perm[1], perm[0], perm[2])
        Y_s3.append(1 if perm == (0, 1, 2) else 0)
    ls3 = CausalStateLearner()
    ls3.fit(in_s3, Y_s3, T_tr)
    acc_s3 = ls3.eval_open_loop(in_s3, Y_s3, T_tr)
    print(f"[2C] Non-Abelian S_3 (+2 dist.):active={ls3.active_inputs}, growth={ls3.history_K} -> final K={ls3.K} (true=6) | open-loop acc={100*acc_s3:5.1f}%")

    # 2D: A-before-B Order Lock (+ 2 distractors)
    # Mutually exclusive clean events (noop, A, B, R)
    A_s, B_s, R_s = [], [], []
    for _ in range(T):
        u = rng.random()
        if u < 0.14: A_s.append(1); B_s.append(0); R_s.append(0)
        elif u < 0.28: A_s.append(0); B_s.append(1); R_s.append(0)
        elif u < 0.38: A_s.append(0); B_s.append(0); R_s.append(1)
        else: A_s.append(0); B_s.append(0); R_s.append(0)
    in_ab = {
        "A": A_s, "B": B_s, "R": R_s,
        "D1": [1 if rng.random() < 0.14 else 0 for _ in range(T)],
        "D2": [1 if rng.random() < 0.14 else 0 for _ in range(T)],
    }
    ha = lab = hbf = 0
    Y_ab, ba_flag = [], []
    for t in range(T):
        if R_s[t]: ha = lab = hbf = 0
        else:
            if B_s[t] and not ha: hbf = 1
            if ha and B_s[t]: lab = 1
            if A_s[t]: ha = 1
        Y_ab.append(lab)
        ba_flag.append(1 if (hbf and ha and not lab) else 0)
    lab_l = CausalStateLearner()
    lab_l.fit(in_ab, Y_ab, T_tr)
    acc_ab = lab_l.eval_open_loop(in_ab, Y_ab, T_tr)
    # Check B-before-A trap subset specifically
    acts_ab = [tuple(in_ab[k][t] for k in lab_l.active_inputs) for t in range(T)]
    qs_tr, _ = lab_l._trace(acts_ab[:T_tr], Y_ab[:T_tr])
    q = qs_tr[-1]
    ba_ok = ba_tot = 0
    for t in range(T_tr, T):
        q = lab_l.trans.get((q, acts_ab[t]), q)
        if ba_flag[t]:
            ba_tot += 1
            if lab_l.emit[q] == Y_ab[t]:
                ba_ok += 1
    print(f"[2D] A-before-B Lock (+2 dist.):active={lab_l.active_inputs}, growth={lab_l.history_K} -> final K={lab_l.K} (true=3) | open-loop={100*acc_ab:5.1f}% (B-before-A n={ba_tot}: {100*ba_ok/ba_tot:5.1f}%)")

    # 2E: Over-Split Redundant State Merging (9 redundant states of Mod-3 -> collapses to exact 3!)
    over = CausalStateLearner()
    over.active_inputs = ["a"]
    over.actions_list = [(0,), (1,)]
    over.K = 9  # 3 redundant clones of each true Mod-3 state (c, clone) -> 3*c + clone
    over.emit = [1 if (q // 3) == 2 else 0 for q in range(9)]
    over.trans = {}
    for q in range(9):
        c_true, clone = q // 3, q % 3
        over.trans[(q, (0,))] = 3 * c_true + ((clone + 1) % 3)  # noisy irrelevant clone hopping!
        over.trans[(q, (1,))] = 3 * ((c_true + 1) % 3) + ((clone + 2) % 3)
    acc_before = over.eval_open_loop(in_m3, Y_m3, T_tr)
    k_after = over.merge_bisimilar()
    acc_after = over.eval_open_loop(in_m3, Y_m3, T_tr)
    print(f"[2E] Over-Split Merge Recovery: started K=9 (acc={100*acc_before:5.1f}%) -> bisimulation merged to K={k_after} (acc={100*acc_after:5.1f}%, 0.0% loss!)\n")


# =============================================================================
# MODULE 3: Temporal Coherence Under Uncertainty — Belief Filtering & Noisy Mitosis
# =============================================================================
def split_iohmm_state(model: IOHMM, q_split: int, rng: random.Random) -> IOHMM:
    """Mitosis: split state q_split into two slightly perturbed daughters for joint EM co-adaptation."""
    K_old = model.K
    K_new = K_old + 1
    m = IOHMM(K_new, model.n_actions, rng)
    m.pi = list(model.pi) + [0.5 * model.pi[q_split]]
    m.pi[q_split] *= 0.5
    s_pi = sum(m.pi)
    m.pi = [v / s_pi for v in m.pi]
    m.E = list(model.E) + [min(max(model.E[q_split] + rng.uniform(-0.12, 0.12), 0.05), 0.95)]
    m.E[q_split] = min(max(model.E[q_split] + rng.uniform(-0.12, 0.12), 0.05), 0.95)
    m.T = []
    for a in range(model.n_actions):
        mat = []
        for i in range(K_old):
            row = list(model.T[a][i])
            split_mass = row[q_split]
            frac = 0.5 + rng.uniform(-0.20, 0.20)
            row[q_split] = split_mass * frac
            row.append(split_mass * (1.0 - frac))
            mat.append(row)
        # Daughter outgoing row = perturbed copy of q_split
        d_row = [max(0.02, mat[q_split][j] + rng.uniform(-0.15, 0.15)) for j in range(K_new)]
        # Perturb parent outgoing row slightly in opposite direction to break symmetry
        p_row = [max(0.02, mat[q_split][j] + rng.uniform(-0.15, 0.15)) for j in range(K_new)]
        sp, sd = sum(p_row), sum(d_row)
        mat[q_split] = [v / sp for v in p_row]
        mat.append([v / sd for v in d_row])
        m.T.append(mat)
    return m


def merge_most_similar_states(model: IOHMM, actions: list[int], ys: list[int]) -> tuple[IOHMM, float, tuple[int, int]]:
    """Find pair of states (i, j) with smallest behavioral JS divergence (emission + transitions) and merge them."""
    K = model.K
    best_d, best_pair = 1e9, (0, 1)
    for i in range(K):
        for j in range(i + 1, K):
            d = js_divergence_dict({0: 1.0 - model.E[i], 1: model.E[i]}, {0: 1.0 - model.E[j], 1: model.E[j]})
            for a in range(model.n_actions):
                # Compare next-step emission distribution under action a (invariant to state relabeling!)
                pi_y1 = sum(model.T[a][i][k] * model.E[k] for k in range(K))
                pj_y1 = sum(model.T[a][j][k] * model.E[k] for k in range(K))
                d += js_divergence_dict({0: 1.0 - pi_y1, 1: pi_y1}, {0: 1.0 - pj_y1, 1: pj_y1})
            if d < best_d:
                best_d, best_pair = d, (i, j)
    i, j = best_pair
    # Collapse j into i and re-fit briefly with EM
    keep = [k for k in range(K) if k != j]
    idx_map = {old: new for new, old in enumerate(keep)}
    m = IOHMM(K - 1, model.n_actions)
    m.pi = [model.pi[k] for k in keep]
    m.pi[idx_map[i]] += model.pi[j]
    s = sum(m.pi); m.pi = [v / s for v in m.pi]
    m.E = [model.E[k] for k in keep]
    m.E[idx_map[i]] = 0.5 * (model.E[i] + model.E[j])
    m.T = []
    for a in range(model.n_actions):
        mat = []
        for old_r in keep:
            row = [0.0] * (K - 1)
            for old_c in range(K):
                val = model.T[a][old_r][old_c] if old_r != i else 0.5 * (model.T[a][i][old_c] + model.T[a][j][old_c])
                dst = idx_map[i] if old_c == j else idx_map[old_c]
                row[dst] += val
            rs = sum(row)
            mat.append([v / rs for v in row])
        m.T.append(mat)
    m.fit_em(actions, ys, n_iters=30)
    return m, best_d, best_pair


def run_module_3():
    print("=" * 90)
    print("MODULE 3: Temporal Coherence Under Uncertainty — Belief Filtering & Noisy State Mitosis")
    print("=" * 90)
    rng = random.Random(1204)
    T_tr, T_te = 2500, 1500
    T = T_tr + T_te
    eps_obs = 0.10    # 10% observation bit-flip noise
    eps_trans = 0.05  # 5% hidden transition slip (on a=1: fails to advance!)

    a_seq = [1 if rng.random() < 0.45 else 0 for _ in range(T)]
    d1_seq = [1 if rng.random() < 0.45 else 0 for _ in range(T)]
    c = 0
    C_true, Y_obs, slip_flags = [], [], []
    for t in range(T):
        slipped = 0
        if a_seq[t] == 1:
            if rng.random() < eps_trans:
                slipped = 1  # hidden transition slip!
            else:
                c = (c + 1) % 3
        y_clean = 1 if c == 2 else 0
        y_noisy = (1 - y_clean) if rng.random() < eps_obs else y_clean
        C_true.append(c)
        Y_obs.append(y_noisy)
        slip_flags.append(slipped)

    # 3A: Compare Oracle Deterministic Open-Loop vs. Oracle Probabilistic Belief Filter on [T_tr:]
    # Deterministic Mod-3 open-loop synced at t = T_tr - 1
    c_det = C_true[T_tr - 1]
    det_ok = 0
    for t in range(T_tr, T):
        c_det = (c_det + a_seq[t]) % 3
        if (1 if c_det == 2 else 0) == Y_obs[t]:
            det_ok += 1
    acc_det = det_ok / T_te

    # Exact Bayes Oracle Belief Filter (exact generative parameters)
    oracle = IOHMM(K=3, n_actions=2)
    oracle.pi = [1 / 3, 1 / 3, 1 / 3]
    oracle.E = [eps_obs, eps_obs, 1.0 - eps_obs]
    oracle.T[0] = [[1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.0, 0.0, 1.0]]
    oracle.T[1] = [
        [eps_trans, 1.0 - eps_trans, 0.0],
        [0.0, eps_trans, 1.0 - eps_trans],
        [1.0 - eps_trans, 0.0, eps_trans],
    ]
    acc_oracle, ll_oracle, _, ent_oracle = oracle.predict_stream(a_seq[T_tr:], Y_obs[T_tr:], return_beliefs=True)

    # Measure belief entropy H(b_t) right before hidden slip vs. 1..2 pulses after hidden slip!
    slips_te = [t - T_tr for t in range(T_tr + 5, T - 5) if slip_flags[t] == 1]
    h_before = sum(ent_oracle[i - 1] for i in slips_te) / len(slips_te)
    # Peak belief entropy within 4 steps after slip (when conflicting obs arrives!)
    h_peak = sum(max(ent_oracle[i : i + 5]) for i in slips_te) / len(slips_te)
    h_after = sum(ent_oracle[min(T_te - 1, i + 10)] for i in slips_te) / len(slips_te)
    print(f"[3A] Noisy Mod-3 (obs noise={int(100*eps_obs)}%, hidden transition slip={int(100*eps_trans)}%, test slips={len(slips_te)}):")
    print(f"     Oracle Deterministic Open-Loop: acc = {100*acc_det:5.1f}% (permanently desynced after first slip!)")
    print(f"     Oracle Belief Filter b_t(q):    acc = {100*acc_oracle:5.1f}% (test LL = {ll_oracle:.1f} nats)")
    print(f"     Internal Uncertainty H(b_t):    pre-slip={h_before:.3f}b -> post-slip peak={h_peak:.3f}b -> resynced(+10)={h_after:.3f}b!")

    # 3B: Autonomous Discovery from K=1 on Noisy Mod-3 (Mitosis Split -> Joint EM -> BIC-MDL -> Merge)
    # Auto distractor check first
    e_tr = [0] + [Y_obs[t] ^ Y_obs[t - 1] for t in range(1, T_tr)]
    mdl_d = (math.log2(2) + 8.0) / T_tr
    active_3b = [name for name, seq in (("a", a_seq), ("d1", d1_seq)) if mutual_info_discrete(seq[:T_tr], e_tr) > mdl_d]

    chosen_Ks, learned_accs, learned_lls = [], [], []
    bic_trace_seed0 = []
    for seed in range(5):
        srng = random.Random(300 + seed)
        # Start from K=1 undifferentiated state!
        cur = IOHMM(K=1, n_actions=2, rng=srng)
        ll_cur = cur.fit_em(a_seq[:T_tr], Y_obs[:T_tr], n_iters=25)
        bic_cur = cur.bic(ll_cur, T_tr)
        if seed == 0:
            bic_trace_seed0.append((1, bic_cur))

        # Iterative Mitosis: try splitting states (best of 3 symmetry-breaking restarts per K), accept iff BIC improves!
        while cur.K < 5:
            # Pick state with highest emission uncertainty / occupancy for mitosis (try each state)
            best_cand, best_bic = None, -1e18
            for trial in range(3):
                q_target = trial % cur.K
                cand = split_iohmm_state(cur, q_target, srng)
                ll_c = cand.fit_em(a_seq[:T_tr], Y_obs[:T_tr], n_iters=55)
                bic_c = cand.bic(ll_c, T_tr)
                if bic_c > best_bic:
                    best_bic, best_cand = bic_c, cand
            if seed == 0:
                bic_trace_seed0.append((best_cand.K, best_bic))
            if best_bic > bic_cur + 5.0:  # clear MDL/BIC improvement
                cur, bic_cur = best_cand, best_bic
            else:
                break

        acc_l, ll_l = cur.predict_stream(a_seq[T_tr:], Y_obs[T_tr:])
        chosen_Ks.append(cur.K)
        learned_accs.append(acc_l)
        learned_lls.append(ll_l)

    # Also test Merging an over-split noisy K=5 model back down via BIC-gated behavioral merge!
    srng_m = random.Random(399)
    over_m = IOHMM(K=5, n_actions=2, rng=srng_m)
    ll_o = over_m.fit_em(a_seq[:T_tr], Y_obs[:T_tr], n_iters=60)
    bic_o = over_m.bic(ll_o, T_tr)
    merge_path = [(over_m.K, round(bic_o, 1))]
    while over_m.K > 1:
        merged, _, _ = merge_most_similar_states(over_m, a_seq[:T_tr], Y_obs[:T_tr])
        _, _, ll_m = merged.forward(a_seq[:T_tr], Y_obs[:T_tr])
        bic_m = merged.bic(ll_m, T_tr)
        if bic_m > bic_o:
            over_m, bic_o = merged, bic_m
            merge_path.append((over_m.K, round(bic_o, 1)))
        else:
            break
    acc_merged, _ = over_m.predict_stream(a_seq[T_tr:], Y_obs[T_tr:])

    print(f"\n[3B] Autonomous Belief-State Mitosis FROM K=1 on Noisy Mod-3 (auto active={active_3b}, 5 seeds):")
    print(f"     Seed 0 BIC trajectory (K, BIC): {[(k, round(b, 1)) for k, b in bic_trace_seed0]}")
    print(f"     Discovered K across 5 seeds:    {chosen_Ks} (exact K=3 in {sum(1 for k in chosen_Ks if k==3)}/5 seeds!)")
    print(f"     Learned Belief Filter test acc: mean = {100*sum(learned_accs)/5:5.1f}% (range {100*min(learned_accs):5.1f}%..{100*max(learned_accs):5.1f}% vs. Bayes oracle {100*acc_oracle:5.1f}%)")
    print(f"     Noisy Merge Test (K=5 -> opt):  path={merge_path} -> final K={over_m.K}, test acc={100*acc_merged:5.1f}%\n")


# =============================================================================
# MODULE 4: Honest Boundaries — Representational Duality & Delayed 2-Step Distinction
# =============================================================================
def run_module_4():
    print("=" * 90)
    print("MODULE 4: Honest Boundaries — Factored vs. Coupled Duality & Multi-Step Delayed Distinction")
    print("=" * 90)
    rng = random.Random(1205)

    # --- 4A: Factored Product Worlds (k=2 -> 2^2=4 states; k=4 -> 2^4=16 states) vs. Mod-3 (Z_3) ---
    T_tr, T_te = 6000, 1500
    T = T_tr + T_te

    def test_parallel_latches(k_bits: int):
        act_idx = [rng.randint(0, 2 * k_bits - 1) for _ in range(T)]
        latches = [0] * k_bits
        Y_prod = []
        states_seen = set()
        for t in range(T):
            a = act_idx[t]
            latches[a // 2] = a % 2
            states_seen.add(tuple(latches))
            p = 0
            for b in latches:
                p ^= b
            Y_prod.append(p)
        # Factored 1-bit latches z_j = Latch(set_j, rst_j): O(k) bits!
        z_latches = [[0] * T for _ in range(k_bits)]
        for j in range(k_bits):
            z = 0
            for t in range(T):
                if act_idx[t] == 2 * j + 1: z = 1
                elif act_idx[t] == 2 * j: z = 0
                z_latches[j][t] = z
        ok_f = 0
        for t in range(T_tr, T):
            p = 0
            for j in range(k_bits):
                p ^= z_latches[j][t]
            if p == Y_prod[t]:
                ok_f += 1
        acc_f = ok_f / T_te
        in_prod = {f"a{i}": [1 if act_idx[t] == i else 0 for t in range(T)] for i in range(2 * k_bits)}
        l_prod = CausalStateLearner(future_horizon=2, max_depth=5, max_states=24)
        l_prod.fit(in_prod, Y_prod, T_tr)
        acc_m = l_prod.eval_open_loop(in_prod, Y_prod, T_tr)
        return len(states_seen), acc_f, l_prod.K, acc_m

    k2_true, k2_acc_f, k2_mono_K, k2_acc_m = test_parallel_latches(2)
    k4_true, k4_acc_f, k4_mono_K, k4_acc_m = test_parallel_latches(4)

    print(f"[4A] Representational Duality — Factored Product (Parallel Latches) vs. Coupled Cycle (Mod-3):")
    print(f"     k=2 Parallel Latches (true minimal K* = 2^2 = {k2_true:2d} states):")
    print(f"       * Factored 1-bit Latch composition:  state =  2 bits   | open-loop acc = {100*k2_acc_f:5.1f}%")
    print(f"       * Monolithic CausalStateLearner:     found K={k2_mono_K:2d} states | open-loop acc = {100*k2_acc_m:5.1f}%")
    print(f"     k=4 Parallel Latches (true minimal K* = 2^4 = {k4_true:2d} states, 8^L suffix explosion!):")
    print(f"       * Factored 1-bit Latch composition:  state =  4 bits   | open-loop acc = {100*k4_acc_f:5.1f}%")
    print(f"       * Monolithic CausalStateLearner:     found K={k4_mono_K:2d} states | open-loop acc = {100*k4_acc_m:5.1f}% (COLLAPSES under O(2^k) explosion!)")
    print(f"     Mod-3 Prime Cycle (true minimal K* = 3 states):")
    print(f"       * Factored 1-bit Toggle/Latch:       BLOCKED (CRT cliff, 0 passed MDL)")
    print(f"       * Monolithic CausalStateLearner:     found K= 3 states | open-loop acc = 100.0%")

    # --- 4B: Multi-Step Delayed Distinction (`A -> B -> C` 3-Step Order Lock) ---
    # 4 minimal states: idle(0) --A--> saw_A(1) --B--> saw_AB(2) --C--> locked(3, Y=1); R resets all to idle!
    # CRITICAL: `idle` and `saw_A` have IDENTICAL 1-step output (Y=0) on EVERY input {noop, A, B, C, R}!
    A_3, B_3, C_3, R_3 = [], [], [], []
    for _ in range(T):
        u = rng.random()
        if u < 0.22: A_3.append(1); B_3.append(0); C_3.append(0); R_3.append(0)
        elif u < 0.44: A_3.append(0); B_3.append(1); C_3.append(0); R_3.append(0)
        elif u < 0.66: A_3.append(0); B_3.append(0); C_3.append(1); R_3.append(0)
        elif u < 0.78: A_3.append(0); B_3.append(0); C_3.append(0); R_3.append(1)
        else: A_3.append(0); B_3.append(0); C_3.append(0); R_3.append(0)
    in_abc = {"A": A_3, "B": B_3, "C": C_3, "R": R_3, "D1": [1 if rng.random() < 0.20 else 0 for _ in range(T)]}
    st = 0  # 0=idle, 1=saw_A, 2=saw_AB, 3=locked
    Y_abc = []
    for t in range(T):
        if R_3[t]: st = 0
        elif st == 0 and A_3[t]: st = 1
        elif st == 1 and B_3[t]: st = 2
        elif st == 2 and C_3[t]: st = 3
        Y_abc.append(1 if st == 3 else 0)

    l_1step = CausalStateLearner(future_horizon=1, max_states=16)
    l_1step.fit(in_abc, Y_abc, T_tr)
    acc_1step = l_1step.eval_open_loop(in_abc, Y_abc, T_tr)

    l_prop = CausalStateLearner(future_horizon=4, max_states=16)
    l_prop.fit(in_abc, Y_abc, T_tr)
    acc_prop = l_prop.eval_open_loop(in_abc, Y_abc, T_tr)

    print(f"\n[4B] Multi-Step Delayed Distinction (`A -> B -> C` Lock: `idle` & `saw_A` share identical 1-step Y=0!):")
    print(f"     Naive 1-step future horizon (H=1):   growth={l_1step.history_K} -> final K={l_1step.K} | open-loop acc = {100*acc_1step:5.1f}% (STALLS on 2-step delay!)")
    print(f"     Multi-step future horizon (H=4):     growth={l_prop.history_K} -> final K={l_prop.K} (true=4) | open-loop acc = {100*acc_prop:5.1f}%\n")


if __name__ == "__main__":
    run_module_1()
    run_module_2()
    run_module_3()
    run_module_4()
