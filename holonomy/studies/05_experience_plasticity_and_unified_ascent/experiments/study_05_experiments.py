"""
Study 05 Experiments (Holonomy Branch):
  Module 1: Path-Dependent Learnability & The Plasticity-Hysteresis Phase Diagram
    1A: Crossing the 4-var Information Cliff (W_cliff: Y = x0^x1^x2^x3) under strict finite
        capacity K=4 across 4 experience histories (Naive, Aligned, Alt-Factor, Misaligned).
    1B: Retention/Pruning Policy Comparison under finite capacity K=4 & tight capacity K=2:
        - Zero-retention (forgets bridge across tasks -> fails W_cliff)
        - FIFO recency eviction (evicts bridge after intervening tasks -> fails W_cliff)
        - Sticky Lock-in (no decay -> NEGATIVE HYSTERESIS / cognitive entrenchment on new task!)
        - Decaying Amortized-MDL (sweet spot: crosses W_cliff AND adapts to new weaker task!)
    1C: Unbounded Hoarding (K = inf) -> MDL Dilution / Cognitive Clutter Blindness on weak signal!

  Module 2: ONE Unified Flat Dimensionless Engine (Residual-Reification + Pairwise Composition)
    - ZERO level numbers, ZERO dimension numbers, ZERO world-specific branches, ZERO Stage B!
    - Strict provenance acyclicity (target_raw not in src(predictor)) verified by assertion!
    - Tested on:
        * W2: 3-level concept composition Y = ((x0^x1)&(x2^x3)) | ((x4^x5)&(x6^x7))
        * W3: Meta-inference on inducted rule violations viol(R3) = viol(R1) ^ viol(R2)
        * W4: 3-level META-META-INFERENCE (exceptions to exceptions!):
              viol(R3) = (viol(R1) ^ viol(R2)) ^ (viol(R4) & viol(R5))
        * Meta-Abduction: inverting learned W3 meta-rule to diagnose unobserved rule failure & x3!

  Module 3: Emergent Heterogeneous Dimensionality (Simplicial Interpretation WITHOUT Simplices)
    - Single flat 17-variable self-supervised world with 5 hidden regions (NO external label Y):
        * Region D (x10,x11): pure noise                    -> emergent dim 0
        * Region A (x0,x1): pairwise correlation            -> emergent dim 1
        * Region B (x2,x3,x4): 3-way XOR                    -> emergent dim 2
        * Region C (x5..x9): 5-var 2-level hierarchy        -> emergent dim 4
        * Region E (x12..x16): embedded 5-var parity cliff  -> dim 0 (naive) -> dim 4 (experienced!)

  Module 4: Honest Failure Analysis — Dimensional Collapse under Data Scarcity & Asymmetric Residuals
    - Sweep N in [150, 300, 600, 1200, 3000] on the multi-region world to measure the exact
      sample-complexity phase transition where high-dimensional simplices collapse first!
    - Test asymmetric noisy rule (x0 & x1 -> x2) to observe forward vs. backward residual behavior.

Pure Python 3.12 (zero external dependencies) for exact reproducibility.
"""

from __future__ import annotations
from itertools import combinations
from collections import defaultdict
import random
import math


# =============================================================================
# SHARED INFORMATION-THEORETIC UTILITIES
# =============================================================================
def binary_entropy(p: float) -> float:
    if p <= 0.0 or p >= 1.0:
        return 0.0
    return -(p * math.log2(p) + (1.0 - p) * math.log2(1.0 - p))


def cond_entropy_1var(x_col: list[int], y_col: list[int]) -> float:
    n = len(y_col)
    c0 = c1 = y0 = y1 = 0
    for x, y in zip(x_col, y_col):
        if x == 0:
            c0 += 1
            y0 += y
        else:
            c1 += 1
            y1 += y
    h = 0.0
    if c0:
        h += (c0 / n) * binary_entropy(y0 / c0)
    if c1:
        h += (c1 / n) * binary_entropy(y1 / c1)
    return h


def cond_entropy_set(cols: list[list[int]], y_col: list[int]) -> float:
    n = len(y_col)
    buckets = defaultdict(lambda: [0, 0])
    for i in range(n):
        buckets[tuple(c[i] for c in cols)][y_col[i]] += 1
    h = 0.0
    for n0, n1 in buckets.values():
        tot = n0 + n1
        h += (tot / n) * binary_entropy(n1 / tot)
    return h


def fit_1var_rule(x_tr: list[int], y_tr: list[int]) -> tuple[int, int]:
    """Return majority prediction (pred_if_0, pred_if_1) for single binary atom."""
    c00 = c01 = c10 = c11 = 0
    for x, y in zip(x_tr, y_tr):
        if x == 0:
            if y == 0:
                c00 += 1
            else:
                c01 += 1
        else:
            if y == 0:
                c10 += 1
            else:
                c11 += 1
    return (1 if c01 > c00 else 0, 1 if c11 > c10 else 0)


def apply_1var_rule(rule: tuple[int, int], col: list[int]) -> list[int]:
    p0, p1 = rule
    return [p1 if x else p0 for x in col]


def acc_list(pred: list[int], true: list[int]) -> float:
    return sum(1 for a, b in zip(pred, true) if a == b) / len(true)


OPS = [
    ("AND", lambda a, b: a & b),
    ("OR",  lambda a, b: a | b),
    ("XOR", lambda a, b: a ^ b),
]
OPS_DICT = dict(OPS)


# =============================================================================
# MODULE 1: Path-Dependent Learnability & Plasticity-Hysteresis Phase Diagram
# =============================================================================
class PersistentConceptLearner:
    """
    Lifelong flat learner with symbolic concept recipes and configurable bounded memory policy:
      policy in {'zero', 'fifo', 'sticky', 'amortized_decay', 'unbounded'}
    """
    def __init__(self, policy: str = "amortized_decay", capacity: int | None = 4, decay: float = 0.95):
        self.policy = policy
        self.capacity = capacity
        self.decay = decay
        # concept_name -> dict(expr, src, score, last_task, uses)
        self.memory: dict[str, dict] = {}
        self.task_idx = 0

    def _eval_expr(self, expr, X: dict[str, list[int]], cache: dict[str, list[int]]) -> list[int]:
        if expr[0] == "RAW":
            return X[expr[1]]
        _, op_name, left_expr, right_expr, cname = expr
        if cname in cache:
            return cache[cname]
        lv = self._eval_expr(left_expr, X, cache)
        rv = self._eval_expr(right_expr, X, cache)
        fn = OPS_DICT[op_name]
        res = [fn(a, b) for a, b in zip(lv, rv)]
        cache[cname] = res
        return res

    def _admit_concept(self, name: str, expr, src: frozenset[str], gain_bits: float) -> bool:
        """Attempt to store a newly discovered concept under the active capacity/eviction policy."""
        if name in self.memory:
            self.memory[name]["score"] += gain_bits
            self.memory[name]["last_task"] = self.task_idx
            self.memory[name]["uses"] += 1
            return True

        if self.policy == "unbounded" or self.capacity is None or len(self.memory) < self.capacity:
            self.memory[name] = {
                "expr": expr, "src": src, "score": gain_bits,
                "last_task": self.task_idx, "uses": 1,
            }
            return True

        if self.capacity == 0:
            return False

        if self.policy == "fifo":
            victim = min(self.memory.keys(), key=lambda k: (self.memory[k]["last_task"], k))
            del self.memory[victim]
            self.memory[name] = {
                "expr": expr, "src": src, "score": gain_bits,
                "last_task": self.task_idx, "uses": 1,
            }
            return True

        if self.policy in ("sticky", "amortized_decay"):
            victim = min(self.memory.keys(), key=lambda k: (self.memory[k]["score"], self.memory[k]["last_task"], k))
            if gain_bits > self.memory[victim]["score"] + 1e-9:
                del self.memory[victim]
                self.memory[name] = {
                    "expr": expr, "src": src, "score": gain_bits,
                    "last_task": self.task_idx, "uses": 1,
                }
                return True
            return False  # Refused! (Entrenchment if sticky!)

        return False

    def experience_task(
        self, X_tr: dict[str, list[int]], y_tr: list[int],
        X_te: dict[str, list[int]], y_te: list[int],
        max_rounds: int = 2
    ) -> dict:
        self.task_idx += 1
        if self.policy == "zero":
            self.memory.clear()
        elif self.policy == "amortized_decay":
            for meta in self.memory.values():
                meta["score"] *= self.decay

        N_tr = len(y_tr)
        h_y = binary_entropy(sum(y_tr) / N_tr)

        # Materialize raw atoms + persistent memorized concepts on THIS world's data
        tr_cols = {k: v for k, v in X_tr.items()}
        te_cols = {k: v for k, v in X_te.items()}
        exprs = {k: ("RAW", k) for k in X_tr}
        srcs = {k: frozenset({k}) for k in X_tr}

        cache_tr, cache_te = {}, {}
        for cname, meta in self.memory.items():
            # Only materialize if all required raw variables exist in this world
            if meta["src"].issubset(X_tr.keys()):
                tr_cols[cname] = self._eval_expr(meta["expr"], X_tr, cache_tr)
                te_cols[cname] = self._eval_expr(meta["expr"], X_te, cache_te)
                exprs[cname] = meta["expr"]
                srcs[cname] = meta["src"]

        def best_single():
            best_n, best_h = None, h_y
            for k, col in tr_cols.items():
                h = cond_entropy_1var(col, y_tr)
                if h < best_h:
                    best_h, best_n = h, k
            mdl0 = (math.log2(max(2, len(tr_cols))) + 6.0) / N_tr
            if best_n is not None and (h_y - best_h) > mdl0:
                rule = fit_1var_rule(tr_cols[best_n], y_tr)
                acc = acc_list(apply_1var_rule(rule, te_cols[best_n]), y_te)
                return best_n, best_h, acc
            maj = 1 if sum(y_tr) * 2 >= N_tr else 0
            return None, h_y, sum(1 for y in y_te if y == maj) / len(y_te)

        best_n, cur_h, cur_acc = best_single()
        total_cands_evaluated = 0
        admitted_this_task = []
        blocked_by_entrenchment = False

        # If an existing memorized concept already solves/helps this task, credit its usage!
        if best_n in self.memory:
            self.memory[best_n]["last_task"] = self.task_idx
            self.memory[best_n]["uses"] += 1
            if self.policy == "amortized_decay":
                self.memory[best_n]["score"] = max(self.memory[best_n]["score"], h_y - cur_h)

        for _ in range(max_rounds):
            if cur_h < 0.005:
                break
            pool_keys = list(tr_cols.keys())
            pairs = [(pool_keys[i], pool_keys[j]) for i in range(len(pool_keys)) for j in range(i + 1, len(pool_keys))]
            num_cands = max(1, len(pairs) * len(OPS))
            total_cands_evaluated += num_cands
            mdl_th = (math.log2(num_cands) + 6.0) / N_tr

            seen_sigs = {tuple(c) for c in tr_cols.values()}
            seen_sigs |= {tuple(1 - x for x in c) for c in tr_cols.values()}

            best_cand = None
            for u, v in pairs:
                cu, cv = tr_cols[u], tr_cols[v]
                h_par = min(cond_entropy_1var(cu, y_tr), cond_entropy_1var(cv, y_tr))
                for op_name, fn in OPS:
                    col = [fn(a, b) for a, b in zip(cu, cv)]
                    sig = tuple(col)
                    if sig in seen_sigs:
                        continue
                    h_c = cond_entropy_1var(col, y_tr)
                    mi = h_y - h_c
                    gain_par = h_par - h_c
                    if mi > mdl_th and gain_par > mdl_th and (h_c < cur_h - mdl_th):
                        if best_cand is None or h_c < best_cand[0]:
                            best_cand = (h_c, mi, op_name, u, v, col)

            if best_cand is None:
                break

            h_c, mi, op_name, u, v, col_tr = best_cand
            # Canonical sorted name for commutative ops
            a_n, b_n = sorted([u, v])
            cname = f"{op_name}({a_n},{b_n})"
            cexpr = ("OP", op_name, exprs[a_n], exprs[b_n], cname)
            csrc = srcs[a_n] | srcs[b_n]

            # Try to admit into persistent memory (under finite capacity K!)
            ok = self._admit_concept(cname, cexpr, csrc, mi)
            if not ok:
                blocked_by_entrenchment = True
                break

            # Credit parent memorized concepts used to build this new concept!
            for par in (a_n, b_n):
                if par in self.memory:
                    self.memory[par]["last_task"] = self.task_idx
                    self.memory[par]["uses"] += 1

            fn = OPS_DICT[op_name]
            tr_cols[cname] = col_tr
            te_cols[cname] = [fn(a, b) for a, b in zip(te_cols[a_n], te_cols[b_n])]
            exprs[cname] = cexpr
            srcs[cname] = csrc
            admitted_this_task.append(cname)
            best_n, cur_h, cur_acc = best_single()

        return {
            "acc": cur_acc,
            "h_res": cur_h,
            "best": best_n,
            "admitted": admitted_this_task,
            "memory_keys": sorted(self.memory.keys()),
            "cands_eval": total_cands_evaluated,
            "entrenched": blocked_by_entrenchment,
        }


def run_module_1():
    print("=" * 84)
    print("MODULE 1: Path-Dependent Learnability & Plasticity-Hysteresis Phase Diagram")
    print("=" * 84)
    rng = random.Random(501)
    N_tr, N_te = 2000, 800
    N_tot = N_tr + N_te

    def make_world(n_vars: int, fn_y):
        X = {f"x{i}": [rng.randint(0, 1) for _ in range(N_tot)] for i in range(n_vars)}
        Y = [fn_y(X, t) for t in range(N_tot)]
        return (
            {k: v[:N_tr] for k, v in X.items()}, Y[:N_tr],
            {k: v[N_tr:] for k, v in X.items()}, Y[N_tr:],
        )

    # --- 1A: 4 Experience Histories Facing W_cliff (Y = x0 ^ x1 ^ x2 ^ x3) under K=4 ---
    print("[1A] Crossing the 4-var Information Cliff (W_cliff: Y = x0^x1^x2^x3) under capacity K=4:")
    histories = [
        ("H_naive (no prior)",       []),
        ("H_aligned (x0^x1, x2^x3)", [lambda X, t: X["x0"][t] ^ X["x1"][t],
                                      lambda X, t: X["x2"][t] ^ X["x3"][t]]),
        ("H_alt (x0^x2, x1^x3)",     [lambda X, t: X["x0"][t] ^ X["x2"][t],
                                      lambda X, t: X["x1"][t] ^ X["x3"][t]]),
        ("H_misaligned (AND, AND)",  [lambda X, t: X["x0"][t] & X["x1"][t],
                                      lambda X, t: X["x2"][t] & X["x3"][t]]),
    ]
    w_cliff = make_world(8, lambda X, t: X["x0"][t] ^ X["x1"][t] ^ X["x2"][t] ^ X["x3"][t])
    for hname, prior_fns in histories:
        learner = PersistentConceptLearner(policy="amortized_decay", capacity=4, decay=0.95)
        for pfn in prior_fns:
            learner.experience_task(*make_world(8, pfn))
        res = learner.experience_task(*w_cliff)
        print(f"     {hname:26s} -> W_cliff acc={100*res['acc']:5.1f}% | best={str(res['best']):26s} | mem={res['memory_keys']}")

    # --- 1B: Plasticity-Hysteresis Trade-Off across Retention Policies ---
    print("\n[1B] Plasticity-Hysteresis Trade-Off (Bridge Survival vs. Cognitive Entrenchment):")
    # Test I (Bridge Survival, K=4): T1(x0^x1, 1.0b) -> T2(x2^x3, 1.0b) -> T3(x4&x5, 0.81b) -> T4(x6&x7, 0.81b) -> T5(x4|x6, 0.81b) -> T6(W_cliff!)
    bridge_tasks = [
        make_world(8, lambda X, t: X["x0"][t] ^ X["x1"][t]),
        make_world(8, lambda X, t: X["x2"][t] ^ X["x3"][t]),
        make_world(8, lambda X, t: X["x4"][t] & X["x5"][t]),
        make_world(8, lambda X, t: X["x6"][t] & X["x7"][t]),
        make_world(8, lambda X, t: X["x4"][t] | X["x6"][t]),
        w_cliff,
    ]
    # Test II (Entrenchment, tight K=2): T1(x0^x1, 1.0b) -> T2(x2^x3, 1.0b) -> 5 noise/idle worlds -> T8(new weaker target x4&x5, 0.81b!)
    entrench_tasks = [
        make_world(8, lambda X, t: X["x0"][t] ^ X["x1"][t]),
        make_world(8, lambda X, t: X["x2"][t] ^ X["x3"][t]),
    ] + [make_world(8, lambda X, t: rng.randint(0, 1)) for _ in range(5)] + [
        make_world(8, lambda X, t: X["x4"][t] & X["x5"][t]),
    ]

    policies = [
        ("zero (wipe each task)",    "zero",            4, 2, 1.00),
        ("fifo (recency-only)",      "fifo",            4, 2, 1.00),
        ("sticky (no decay)",        "sticky",          4, 2, 1.00),
        ("amortized_decay (g=0.95)", "amortized_decay", 4, 2, 0.95),
    ]
    print(f"     {'Policy':26s} | {'Bridge W_cliff (K=4)':>20s} | {'New AND Task (K=2)':>18s} | {'Entrenched?':>11s}")
    print("     " + "-" * 83)
    for label, pol, cap_b, cap_e, dec in policies:
        lb = PersistentConceptLearner(policy=pol, capacity=cap_b, decay=dec)
        for task in bridge_tasks:
            res_b = lb.experience_task(*task)
        le = PersistentConceptLearner(policy=pol, capacity=cap_e, decay=dec)
        for task in entrench_tasks:
            res_e = le.experience_task(*task)
        print(f"     {label:26s} | {100*res_b['acc']:19.1f}% | {100*res_e['acc']:17.1f}% | {str(res_e['entrenched']):>11s}")

    # --- 1C: Unbounded Hoarding (K = inf) -> MDL Dilution / Cognitive Clutter Blindness ---
    print("\n[1C] Unbounded Hoarding (K = inf) -> MDL Dilution on Weak Signal (noisy x0^x1, p_flip=0.34, N=250, 20 trials):")
    N_weak_tr, N_weak_te = 250, 1000
    n_raw = 12
    n_trials_1c = 20

    # Pre-build a list of 60 valid prior concepts on distractors x2..x11 (never touching x0, x1)
    distractor_pairs = [(f"x{i}", f"x{j}") for i in range(2, n_raw) for j in range(i + 1, n_raw)]
    prior_pool = []
    for (u, v) in distractor_pairs:
        for op_name in ("AND", "XOR"):
            prior_pool.append((op_name, u, v))

    # Pre-generate 20 identical weak-signal worlds so every M is evaluated on the EXACT same 20 worlds
    weak_worlds = []
    for s in range(n_trials_1c):
        rng_w = random.Random(600 + s)
        Xw_tr = {f"x{i}": [rng_w.randint(0, 1) for _ in range(N_weak_tr)] for i in range(n_raw)}
        Yw_tr = [(Xw_tr["x0"][t] ^ Xw_tr["x1"][t]) ^ (1 if rng_w.random() < 0.34 else 0) for t in range(N_weak_tr)]
        Xw_te = {f"x{i}": [rng_w.randint(0, 1) for _ in range(N_weak_te)] for i in range(n_raw)}
        Yw_te = [(Xw_te["x0"][t] ^ Xw_te["x1"][t]) ^ (1 if rng_w.random() < 0.34 else 0) for t in range(N_weak_te)]
        weak_worlds.append((Xw_tr, Yw_tr, Xw_te, Yw_te))

    print(f"     {'Hoarded M':>10s} | {'|V|':>4s} | {'Cands Eval':>10s} | {'MDL (bits)':>10s} | {'Detection Rate':>14s} | {'Mean Test Acc':>13s}")
    print("     " + "-" * 78)
    for M in [0, 8, 20, 40, 60]:
        det = 0
        accs = []
        for Xw_tr, Yw_tr, Xw_te, Yw_te in weak_worlds:
            lu = PersistentConceptLearner(policy="unbounded", capacity=None)
            for op_name, u, v in prior_pool[:M]:
                cname = f"{op_name}({u},{v})"
                lu.memory[cname] = {
                    "expr": ("OP", op_name, ("RAW", u), ("RAW", v), cname),
                    "src": frozenset({u, v}),
                    "score": 0.9, "last_task": 0, "uses": 1,
                }
            res_w = lu.experience_task(Xw_tr, Yw_tr, Xw_te, Yw_te, max_rounds=1)
            if res_w["best"] == "XOR(x0,x1)":
                det += 1
            accs.append(res_w["acc"])
        v_cnt = n_raw + M
        cands = (v_cnt * (v_cnt - 1) // 2) * 3
        mdl_val = (math.log2(max(1, cands)) + 6.0) / N_weak_tr
        print(f"     {M:10d} | {v_cnt:4d} | {cands:10d} | {mdl_val:10.4f} | {det:2d}/{n_trials_1c} ({100*det/n_trials_1c:5.1f}%) | {100*sum(accs)/len(accs):12.1f}%")
    print()


# =============================================================================
# MODULE 2: ONE Unified Flat Dimensionless Engine (W2 + W3 + W4 + Meta-Abduction)
# =============================================================================
class UnifiedFlatEngine:
    """
    A SINGLE flat, dimensionless local inference engine with:
      - NO level index, NO dimension counter, NO world-specific branches!
      - Universal atom pool A containing raw observables, pairwise compositions, and
        AUTO-EMITTED residuals (prediction errors) of every imperfect induced rule.
      - Strict Provenance Acyclicity: when predicting target_raw (or any residual chain
        whose root is target_raw), ONLY atoms with `target_raw not in atom['src']` are
        admissible (verified by assertion -> ZERO data leakage!).
    """
    def __init__(self, X_tr: dict[str, list[int]], X_te: dict[str, list[int]]):
        self.raw_names = sorted(X_tr.keys())
        self.N_tr = len(next(iter(X_tr.values())))
        self.N_te = len(next(iter(X_te.values())))
        # Flat atom pool: name -> dict(tr, te, src, kind, parents)
        self.atoms: dict[str, dict] = {}
        self.seen_sigs: set[tuple[int, ...]] = set()
        for k in self.raw_names:
            self._add_atom(k, X_tr[k], X_te[k], frozenset({k}), "raw", ())

    def _add_atom(
        self, name: str, tr: list[int], te: list[int], src: frozenset[str],
        kind: str, parents: tuple, allow_dup_sig: bool = False
    ) -> bool:
        if name in self.atoms:
            return False
        sig = tuple(tr)
        if not allow_dup_sig and sig in self.seen_sigs:
            return False
        self.atoms[name] = {
            "tr": tr, "te": te, "src": src, "kind": kind, "parents": parents,
        }
        self.seen_sigs.add(sig)
        self.seen_sigs.add(tuple(1 - x for x in tr))
        return True

    def discover_self_supervised_residuals(self) -> list[tuple[str, str, float, str]]:
        """
        Universal Local Rule Induction (NO external target designated!):
        For every pair of raw atoms, if u predicts v beyond MDL AND the rule is imperfect
        (non-zero residual), automatically emit its residual stream e = pred(u) ^ v
        into the SAME flat atom pool A!
        """
        mdl_1 = (math.log2(max(2, len(self.raw_names) * (len(self.raw_names) - 1))) + 8.0) / self.N_tr
        discovered = []
        for y_name in self.raw_names:
            y_tr, y_te = self.atoms[y_name]["tr"], self.atoms[y_name]["te"]
            h_y = binary_entropy(sum(y_tr) / self.N_tr)
            best_u, best_h = None, h_y
            for u_name in self.raw_names:
                if u_name == y_name:
                    continue
                h_u = cond_entropy_1var(self.atoms[u_name]["tr"], y_tr)
                if h_u < best_h:
                    best_h, best_u = h_u, u_name
            if best_u is not None and (h_y - best_h) > mdl_1:
                rule = fit_1var_rule(self.atoms[best_u]["tr"], y_tr)
                pred_tr = apply_1var_rule(rule, self.atoms[best_u]["tr"])
                pred_te = apply_1var_rule(rule, self.atoms[best_u]["te"])
                acc_tr = acc_list(pred_tr, y_tr)
                if 0.005 < best_h:  # Imperfect rule -> emit residual atom!
                    err_tr = [a ^ b for a, b in zip(pred_tr, y_tr)]
                    err_te = [a ^ b for a, b in zip(pred_te, y_te)]
                    a_n, b_n = sorted([best_u, y_name])
                    ename = f"err({a_n}~{b_n})"
                    added = self._add_atom(
                        ename, err_tr, err_te,
                        self.atoms[best_u]["src"] | self.atoms[y_name]["src"],
                        "residual", (best_u, y_name),
                    )
                    if added:
                        discovered.append((best_u, y_name, acc_tr, ename))
        return discovered

    def solve_target(self, target_raw: str, max_rounds: int = 5, max_lifts_per_round: int = 4) -> dict:
        """
        Solve ANY target raw variable `target_raw` using ONE unified loop:
          At every round, compare purely by conditional entropy:
            - Direct single-atom / pairwise prediction of `target_raw` (Direct Composition, e.g. W2), vs.
            - Single-atom / pairwise prediction of the current rule's residual `e_cur` (Residual Chasing, e.g. W3 & W4)!
          Whichever achieves strictly lower conditional entropy wins!
          Strictly enforces `target_raw not in atom['src']` for every predictor!
        """
        y_tr = self.atoms[target_raw]["tr"]
        y_te = self.atoms[target_raw]["te"]
        h_y = binary_entropy(sum(y_tr) / self.N_tr)

        maj = 1 if sum(y_tr) * 2 >= self.N_tr else 0
        pred_tr = [maj] * self.N_tr
        pred_te = [maj] * self.N_te
        cur_h = h_y
        cur_acc = acc_list(pred_te, y_te)
        used_raw_inputs: set[str] = set()
        chain_rules = []
        applicability_notes = []
        trace = []

        def admissible_atoms():
            return [k for k, meta in self.atoms.items() if target_raw not in meta["src"]]

        # Round 0: check if any SINGLE existing admissible atom already predicts target_raw
        adm = admissible_atoms()
        mdl0 = (math.log2(max(2, len(adm))) + 8.0) / self.N_tr
        best_0, best_h0 = None, h_y
        for k in adm:
            h = cond_entropy_1var(self.atoms[k]["tr"], y_tr)
            if h < best_h0:
                best_h0, best_0 = h, k
        if best_0 is not None and (h_y - best_h0) > mdl0:
            rule0 = fit_1var_rule(self.atoms[best_0]["tr"], y_tr)
            pred_tr = apply_1var_rule(rule0, self.atoms[best_0]["tr"])
            pred_te = apply_1var_rule(rule0, self.atoms[best_0]["te"])
            cur_h = best_h0
            cur_acc = acc_list(pred_te, y_te)
            used_raw_inputs |= set(self.atoms[best_0]["src"])
            chain_rules.append(("BASE", best_0, target_raw, rule0))
        trace.append((0, "BASE", best_0, cur_h, cur_acc, []))

        for rnd in range(1, max_rounds + 1):
            if cur_h < 0.005:
                break

            adm = admissible_atoms()
            # Deduplicate ONLY against existing ADMISSIBLE predictor atoms (NEVER against target_raw!)
            adm_sigs = {tuple(self.atoms[k]["tr"]) for k in adm}
            adm_sigs |= {tuple(1 - x for x in self.atoms[k]["tr"]) for k in adm}

            has_base = len(chain_rules) > 0
            err_tr = [a ^ b for a, b in zip(pred_tr, y_tr)]
            err_te = [a ^ b for a, b in zip(pred_te, y_te)]
            h_err = binary_entropy(sum(err_tr) / self.N_tr)

            targets_to_try = [("DIRECT", y_tr, h_y)]
            if has_base and h_err > 0.005:
                targets_to_try.append(("RESIDUAL", err_tr, h_err))

            # 1) Check single admissible atoms against RESIDUAL
            best_single_res = None
            if has_base and h_err > 0.005:
                mdl_s = (math.log2(max(2, len(adm))) + 8.0) / self.N_tr
                for k in adm:
                    h_k = cond_entropy_1var(self.atoms[k]["tr"], err_tr)
                    if (h_err - h_k) > mdl_s and h_k < cur_h - mdl_s:
                        if best_single_res is None or h_k < best_single_res[0]:
                            best_single_res = (h_k, k)

            # 2) Search pairwise compositions over admissible atoms for BOTH DIRECT and RESIDUAL
            pairs = [(adm[i], adm[j]) for i in range(len(adm)) for j in range(i + 1, len(adm))]
            num_cands = max(1, len(pairs) * len(OPS))
            mdl_p = (math.log2(num_cands) + 8.0) / self.N_tr

            mode_candidates: dict[str, list] = {"DIRECT": [], "RESIDUAL": []}
            for mode, t_tr, h_t in targets_to_try:
                for u, v in pairs:
                    cu, cv = self.atoms[u]["tr"], self.atoms[v]["tr"]
                    h_par = min(cond_entropy_1var(cu, t_tr), cond_entropy_1var(cv, t_tr))
                    for op_name, fn in OPS:
                        col = [fn(a, b) for a, b in zip(cu, cv)]
                        sig = tuple(col)
                        if sig in adm_sigs:
                            continue
                        h_c = cond_entropy_1var(col, t_tr)
                        mi = h_t - h_c
                        gain_par = h_par - h_c
                        if mi > mdl_p and gain_par > mdl_p:
                            mode_candidates[mode].append((h_c, mi, gain_par, op_name, u, v, col))

            best_dir_h = min((c[0] for c in mode_candidates["DIRECT"]), default=9.9)
            best_res_h = min(
                [c[0] for c in mode_candidates["RESIDUAL"]] + ([best_single_res[0]] if best_single_res else []),
                default=9.9,
            )

            if best_dir_h >= cur_h - mdl_p and best_res_h >= cur_h - mdl_p:
                break

            if best_res_h + 1e-6 < best_dir_h:
                res_pairs = sorted(mode_candidates["RESIDUAL"], key=lambda x: (x[0], -x[2]))
                if res_pairs and (best_single_res is None or res_pairs[0][0] < best_single_res[0] - mdl_p):
                    h_c, mi, gp, op_name, u, v, col_tr = res_pairs[0]
                    a_n, b_n = sorted([u, v])
                    cname = f"{op_name}({a_n},{b_n})"
                    fn = OPS_DICT[op_name]
                    col_te = [fn(a, b) for a, b in zip(self.atoms[a_n]["te"], self.atoms[b_n]["te"])]
                    csrc = self.atoms[a_n]["src"] | self.atoms[b_n]["src"]
                    assert target_raw not in csrc
                    self._add_atom(cname, col_tr, col_te, csrc, "op", (a_n, b_n), allow_dup_sig=True)
                    pred_atom = cname
                    lifted = [cname]
                else:
                    pred_atom = best_single_res[1]
                    lifted = []

                rule_r = fit_1var_rule(self.atoms[pred_atom]["tr"], err_tr)
                if rule_r == (0, 0) or rule_r == (1, 1):
                    # Context atom predicts rule RELIABILITY (applicability condition) without changing majority flip!
                    col_te = self.atoms[pred_atom]["te"]
                    rel_0 = sum(1 for c, e in zip(col_te, err_te) if c == 0 and e == 0) / max(1, sum(1 for c in col_te if c == 0))
                    rel_1 = sum(1 for c, e in zip(col_te, err_te) if c == 1 and e == 0) / max(1, sum(1 for c in col_te if c == 1))
                    applicability_notes.append((pred_atom, rel_0, rel_1))
                    trace.append((rnd, "APPLICAB", pred_atom, best_res_h, cur_acc, lifted))
                    break

                e_hat_tr = apply_1var_rule(rule_r, self.atoms[pred_atom]["tr"])
                e_hat_te = apply_1var_rule(rule_r, self.atoms[pred_atom]["te"])
                pred_tr = [p ^ e for p, e in zip(pred_tr, e_hat_tr)]
                pred_te = [p ^ e for p, e in zip(pred_te, e_hat_te)]
                used_raw_inputs |= set(self.atoms[pred_atom]["src"])
                new_err_tr = [a ^ b for a, b in zip(pred_tr, y_tr)]
                cur_h = binary_entropy(sum(new_err_tr) / self.N_tr)
                cur_acc = acc_list(pred_te, y_te)
                chain_rules.append(("META_RES", pred_atom, f"err_step_{rnd}", rule_r))
                trace.append((rnd, "RESIDUAL", pred_atom, cur_h, cur_acc, lifted))
            else:
                dir_pairs = sorted(mode_candidates["DIRECT"], key=lambda x: (x[0], -x[2]))
                lifted = []
                lifted_cols = []
                for h_c, mi, gp, op_name, u, v, col_tr in dir_pairs:
                    if len(lifted) >= max_lifts_per_round:
                        break
                    sig = tuple(col_tr)
                    if sig in adm_sigs:
                        continue
                    hb = cond_entropy_set(lifted_cols, y_tr) if lifted_cols else h_y
                    ha = cond_entropy_set(lifted_cols + [col_tr], y_tr)
                    if (hb - ha) > mdl_p:
                        a_n, b_n = sorted([u, v])
                        cname = f"{op_name}({a_n},{b_n})"
                        fn = OPS_DICT[op_name]
                        col_te = [fn(a, b) for a, b in zip(self.atoms[a_n]["te"], self.atoms[b_n]["te"])]
                        csrc = self.atoms[a_n]["src"] | self.atoms[b_n]["src"]
                        assert target_raw not in csrc
                        if self._add_atom(cname, col_tr, col_te, csrc, "op", (a_n, b_n), allow_dup_sig=True):
                            adm_sigs.add(sig)
                            adm_sigs.add(tuple(1 - x for x in col_tr))
                            lifted.append(cname)
                            lifted_cols.append(col_tr)
                            if h_c < 0.005:
                                break
                if not lifted:
                    break
                best_k = min(lifted, key=lambda k: cond_entropy_1var(self.atoms[k]["tr"], y_tr))
                rule_d = fit_1var_rule(self.atoms[best_k]["tr"], y_tr)
                pred_tr = apply_1var_rule(rule_d, self.atoms[best_k]["tr"])
                pred_te = apply_1var_rule(rule_d, self.atoms[best_k]["te"])
                cur_h = cond_entropy_1var(self.atoms[best_k]["tr"], y_tr)
                cur_acc = acc_list(pred_te, y_te)
                used_raw_inputs = set(self.atoms[best_k]["src"])
                chain_rules = [("DIRECT", best_k, target_raw, rule_d)]
                trace.append((rnd, "DIRECT", best_k, cur_h, cur_acc, lifted))

        assert target_raw not in used_raw_inputs, f"DATA LEAKAGE: {target_raw} in {used_raw_inputs}"
        return {
            "acc": cur_acc,
            "h_res": cur_h,
            "used_raw": sorted(used_raw_inputs),
            "chain": chain_rules,
            "applicability": applicability_notes,
            "trace": trace,
        }


def run_module_2():
    print("=" * 84)
    print("MODULE 2: ONE Unified Flat Dimensionless Engine (W2 + W3 + W4 Meta-Meta + Abduction)")
    print("=" * 84)
    rng = random.Random(502)
    N_tr, N_te = 3000, 1000
    N_tot = N_tr + N_te

    def split_dict(X):
        return {k: v[:N_tr] for k, v in X.items()}, {k: v[N_tr:] for k, v in X.items()}

    # --- W2: 3-level nested concept composition through the EXACT SAME unified engine ---
    X2 = {f"x{i}": [rng.randint(0, 1) for _ in range(N_tot)] for i in range(8)}
    X2["Y"] = [
        ((X2["x0"][t] ^ X2["x1"][t]) & (X2["x2"][t] ^ X2["x3"][t]))
        | ((X2["x4"][t] ^ X2["x5"][t]) & (X2["x6"][t] ^ X2["x7"][t]))
        for t in range(N_tot)
    ]
    eng2 = UnifiedFlatEngine(*split_dict(X2))
    disc2 = eng2.discover_self_supervised_residuals()
    res2 = eng2.solve_target("Y")
    print(f"[W2] 3-Level Concept Composition (self-supervised residuals emitted={len(disc2)}):")
    for rnd, mode, pred, h, acc, lifted in res2["trace"]:
        print(f"     Round {rnd} [{mode:8s}]: H={h:.4f} bits | test_acc={100*acc:5.1f}% | pred={pred} | lifted={lifted}")

    # --- W3: Meta-Inference on Inducted Rule Violations (ZERO hand-coded Stage B!) ---
    X3 = {f"x{i}": [] for i in range(6)}
    for _ in range(N_tot):
        x0, x2, x4 = rng.randint(0, 1), rng.randint(0, 1), rng.randint(0, 1)
        v1 = 1 if rng.random() < 0.25 else 0
        v2 = 1 if rng.random() < 0.25 else 0
        v3 = v1 ^ v2
        X3["x0"].append(x0); X3["x1"].append(x0 ^ v1)
        X3["x2"].append(x2); X3["x3"].append(x2 ^ v2)
        X3["x4"].append(x4); X3["x5"].append(x4 ^ v3)
    X3_tr, X3_te = split_dict(X3)
    eng3 = UnifiedFlatEngine(X3_tr, X3_te)
    disc3 = eng3.discover_self_supervised_residuals()
    res3 = eng3.solve_target("x5")
    print(f"\n[W3] Unified Rule-Violation Meta-Inference (NO Stage B! auto-residuals={[d[3] for d in disc3]}):")
    for rnd, mode, pred, h, acc, lifted in res3["trace"]:
        print(f"     Round {rnd} [{mode:8s}]: H={h:.4f} bits | x5 test_acc={100*acc:5.1f}% | pred={pred} | lifted={lifted}")
    print(f"     Zero-leakage verified: raw inputs used to deduce x5 = {res3['used_raw']}")

    # --- W3 Meta-Abduction Test: mask x3 (unobserved!), observe x0,x1,x2,x4,x5 -> abduce err(x2~x3) & x3! ---
    meta_step = [c for c in res3["chain"] if c[0] == "META_RES"][0]
    assert meta_step[1] == "XOR(err(x0~x1),err(x2~x3))", f"Unexpected W3 meta atom: {meta_step[1]}"
    meta_rule_map = meta_step[3]
    abd_e2_ok = 0
    abd_x3_ok = 0
    for t in range(N_te):
        e1_obs = X3_te["x0"][t] ^ X3_te["x1"][t]
        e3_obs = X3_te["x4"][t] ^ X3_te["x5"][t]
        e2_hat = 0 if meta_rule_map[e1_obs ^ 0] == e3_obs else 1
        e2_true = X3_te["x2"][t] ^ X3_te["x3"][t]
        x3_hat = X3_te["x2"][t] ^ e2_hat
        if e2_hat == e2_true:
            abd_e2_ok += 1
        if x3_hat == X3_te["x3"][t]:
            abd_x3_ok += 1
    print(f"     [Meta-Abduction] Verified atom={meta_step[1]} -> mask x3 -> abduced err(x2~x3)={100*abd_e2_ok/N_te:5.1f}%, recovered x3={100*abd_x3_ok/N_te:5.1f}%")

    # --- W4: 3-LEVEL META-META-INFERENCE (Exceptions to Exceptions!) ---
    X4 = {f"x{i}": [] for i in range(10)}
    for _ in range(N_tot):
        x0, x2, x4, x6, x8 = [rng.randint(0, 1) for _ in range(5)]
        v1 = 1 if rng.random() < 0.25 else 0
        v2 = 1 if rng.random() < 0.25 else 0
        v4 = 1 if rng.random() < 0.30 else 0
        v5 = 1 if rng.random() < 0.30 else 0
        m_err = v4 & v5             # Meta-exception (9% prob)!
        v3 = (v1 ^ v2) ^ m_err      # Exception to the meta-rule!
        X4["x0"].append(x0); X4["x1"].append(x0 ^ v1)
        X4["x2"].append(x2); X4["x3"].append(x2 ^ v2)
        X4["x4"].append(x4); X4["x5"].append(x4 ^ v3)
        X4["x6"].append(x6); X4["x7"].append(x6 ^ v4)
        X4["x8"].append(x8); X4["x9"].append(x8 ^ v5)
    eng4 = UnifiedFlatEngine(*split_dict(X4))
    disc4 = eng4.discover_self_supervised_residuals()
    res4 = eng4.solve_target("x5")
    print(f"\n[W4] 3-Level META-META-INFERENCE (Exceptions to Exceptions! auto-residuals={len(disc4)}):")
    for rnd, mode, pred, h, acc, lifted in res4["trace"]:
        print(f"     Round {rnd} [{mode:8s}]: H={h:.4f} bits | x5 test_acc={100*acc:5.1f}% | pred={pred} | lifted={lifted}")
    print(f"     Zero-leakage verified: raw inputs used to deduce x5 = {res4['used_raw']}\n")


# =============================================================================
# MODULE 3: Emergent Heterogeneous Dimensionality (NO Hardcoded Simplices!)
# =============================================================================
def run_emergent_dimension_world(N_tr: int, N_te: int, seed: int, prior_concepts: list | None = None):
    rng = random.Random(seed)
    N_tot = N_tr + N_te
    X = {f"x{i}": [rng.randint(0, 1) for _ in range(N_tot)] for i in range(17)}
    X["x1"] = [X["x0"][t] ^ (1 if rng.random() < 0.10 else 0) for t in range(N_tot)]
    X["x4"] = [X["x2"][t] ^ X["x3"][t] for t in range(N_tot)]
    X["x9"] = [(X["x5"][t] ^ X["x6"][t]) & (X["x7"][t] ^ X["x8"][t]) for t in range(N_tot)]
    X["x16"] = [X["x12"][t] ^ X["x13"][t] ^ X["x14"][t] ^ X["x15"][t] for t in range(N_tot)]

    X_tr = {k: v[:N_tr] for k, v in X.items()}
    X_te = {k: v[N_tr:] for k, v in X.items()}

    regions = {
        "Region_D (noise: x10,x11)":    ("x11", {"x10", "x11"}),
        "Region_A (edge: x0,x1)":       ("x1",  {"x0", "x1"}),
        "Region_B (XOR: x2..x4)":       ("x4",  {"x2", "x3", "x4"}),
        "Region_C (hier: x5..x9)":      ("x9",  {"x5", "x6", "x7", "x8", "x9"}),
        "Region_E (cliff: x12..x16)":   ("x16", {"x12", "x13", "x14", "x15", "x16"}),
    }

    region_stats = {}
    for rname, (rep_var, rvars) in regions.items():
        eng = UnifiedFlatEngine(X_tr, X_te)
        if prior_concepts:
            for cname, op_name, u, v in prior_concepts:
                fn = OPS_DICT[op_name]
                eng._add_atom(
                    cname,
                    [fn(a, b) for a, b in zip(X_tr[u], X_tr[v])],
                    [fn(a, b) for a, b in zip(X_te[u], X_te[v])],
                    frozenset({u, v}),
                    "op", (u, v),
                )
        res = eng.solve_target(rep_var, max_rounds=3, max_lifts_per_round=4)
        simplex = set(res["used_raw"]) | {rep_var}
        eff_dim = len(simplex) - 1
        region_stats[rname] = (eff_dim, res["acc"], sorted(simplex))
    return region_stats


def run_module_3():
    print("=" * 84)
    print("MODULE 3: Emergent Heterogeneous Dimensionality (Simplicial Lens, NO Simplices Coded)")
    print("=" * 84)
    naive_stats = run_emergent_dimension_world(3000, 1000, seed=503, prior_concepts=None)
    exp_stats = run_emergent_dimension_world(
        3000, 1000, seed=503,
        prior_concepts=[("XOR(x12,x13)", "XOR", "x12", "x13"), ("XOR(x14,x15)", "XOR", "x14", "x15")],
    )
    print(f"{'Region (Hidden from Learner)':28s} | {'Naive Dim / Acc':>17s} | {'Experienced Dim / Acc':>22s} | {'Emergent Simplex (Exp)'}")
    print("-" * 102)
    for rname in naive_stats:
        nd, na, _ = naive_stats[rname]
        ed, ea, es = exp_stats[rname]
        print(f"{rname:28s} | dim={nd} ({100*na:5.1f}%) | dim={ed} ({100*ea:5.1f}%)        | {es}")
    print()


# =============================================================================
# MODULE 4: Honest Failure Analysis — Dimensional Collapse & Asymmetric Rules
# =============================================================================
def run_module_4():
    print("=" * 84)
    print("MODULE 4: Failure & Boundary Analysis (Dimensional Collapse & Applicability Condition)")
    print("=" * 84)

    # 4A: Dimensional Collapse under Data Scarcity (N_train sweep on the 17-var flat world)
    print("[4A] Dimensional Collapse Cascade under Data Scarcity (17-var flat world, Naive):")
    print(f"     {'N_train':>7s} | {'Reg D (0)':>10s} | {'Reg A (1)':>10s} | {'Reg B (2)':>10s} | {'Reg C (4)':>10s} | {'Reg E (cliff)':>13s}")
    print("     " + "-" * 74)
    for n_tr in [30, 50, 80, 150, 300, 600, 1500, 3000]:
        st = run_emergent_dimension_world(n_tr, 1000, seed=504, prior_concepts=None)
        vals = [st[k][0] for k in st]
        accs = [st[k][1] for k in st]
        print(
            f"     {n_tr:7d} | d={vals[0]} ({100*accs[0]:4.0f}%) | d={vals[1]} ({100*accs[1]:4.0f}%) | "
            f"d={vals[2]} ({100*accs[2]:4.0f}%) | d={vals[3]} ({100*accs[3]:4.0f}%) | d={vals[4]} ({100*accs[4]:4.0f}%)   "
        )

    # 4B: Asymmetric Noisy Rule Test (x2 = (x0 & x1) ^ noise(10%)): Applicability Condition Discovery!
    print("\n[4B] Asymmetric Rule & Spontaneous Applicability Condition Discovery (x2 = (x0 & x1) ^ noise(10%)):")
    rng = random.Random(505)
    N_tr, N_te = 3000, 1000
    N_tot = N_tr + N_te
    Xa = {
        "x0": [rng.randint(0, 1) for _ in range(N_tot)],
        "x1": [rng.randint(0, 1) for _ in range(N_tot)],
    }
    Xa["x2"] = [(Xa["x0"][t] & Xa["x1"][t]) ^ (1 if rng.random() < 0.10 else 0) for t in range(N_tot)]
    eng_a = UnifiedFlatEngine(
        {k: v[:N_tr] for k, v in Xa.items()},
        {k: v[N_tr:] for k, v in Xa.items()},
    )
    disc_a = eng_a.discover_self_supervised_residuals()
    res_x2 = eng_a.solve_target("x2")
    res_x0 = eng_a.solve_target("x0")
    print(f"     Self-supervised 1-var residuals emitted: {[(u, v, round(a, 3), en) for u, v, a, en in disc_a]}")
    print(f"     Forward  (x2 from x0,x1): acc={100*res_x2['acc']:5.1f}%, H={res_x2['h_res']:.4f}, trace={[(r, m, p) for r, m, p, *_ in res_x2['trace']]}")
    print(f"     Backward (x0 from x1,x2): acc={100*res_x0['acc']:5.1f}%, H={res_x0['h_res']:.4f}, trace={[(r, m, p) for r, m, p, *_ in res_x0['trace']]}")
    for cond_atom, rel0, rel1 in res_x0["applicability"]:
        print(f"     -> Auto-discovered APPLICABILITY CONDITION for backward rule (x2->x0) via '{cond_atom}':")
        print(f"        when {cond_atom}=0: rule reliability = {100*rel0:5.1f}% (NOT applicable / chance!)")
        print(f"        when {cond_atom}=1: rule reliability = {100*rel1:5.1f}% (APPLICABLE / Bayes-optimal!)")
    print()


if __name__ == "__main__":
    run_module_1()
    run_module_2()
    run_module_3()
    run_module_4()
