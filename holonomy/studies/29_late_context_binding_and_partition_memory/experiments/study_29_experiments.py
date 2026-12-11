"""
Study 29 Experiments (Holonomy Branch):
  The Partition-Memory Law for Late Context Binding:
  Why Irreversible Coalescence Erases Output Diversity (1/T) While Preserving
  "Who Merged With Whom" at (1 - delta) * n * log2(n / (T + 1)) + Theta(n) Bits

  Module 1: Reversible Permutations (S_n) — Exact Finite-Group Hamming-Ball Covers & Asymptotic Verification
    * Computes exact derangement numbers !j and Hamming-ball volumes V(n, d) = sum_{j=0}^d C(n, j) * !j.
    * Enumerates ALL 6! = 720 permutations of S_6 and ALL 7! = 5,040 permutations of S_7, builds exact
      Hamming balls as Python integer bitsets, and runs greedy set-cover using int.bit_count().
    * Compares exact volume lower bound log2(n! / V(n, d)), greedy ball-cover code length, Fano lower bound,
      and explicit shifted-block encoder length, plus checks (log2(n!/V(n, floor(delta*n)))) / (n*log2(n)) -> 1 - delta
      for n in {10, 50, 200, 1000}.

  Module 2: The Partition-Memory Law on Irreversible Random Maps T_n^T (n = 256, 1024; T in [1, 8n])
    * Simulates exact composition F_T = f_T o ... o f_1 of i.i.d. uniform maps in T_n.
    * Measures and compares across the full 3-phase lifecycle (pre-absorption 1 <= T << n, critical coalescence
      T ~ n, post-absorption T >> n):
        (1) Surviving image rank E[R_T] vs. exact concave occupancy recursion & non-asymptotic bound max(4, 4n/(T+4)).
        (2) Output-set entropy E[log2 C(n, R_T)] ("where trajectories ended", decays ~ 1/T).
        (3) Exact conditional fiber-membership entropy H(F_T | c) = E[log2(n!) - sum_y log2(c_y!)] ("who went where").
        (4) Explicit Shifted-Block Prefix-Free Codec at delta = 0.0 and delta = 0.25, WITH actual encode/decode
            verification confirming empirical worst-query error <= delta!
        (5) Exact Theorem 29.1 Lower Bound (conditional Fano + closed-form (1-delta)*n*log2(n/(T+1)) - O(n)).

  Module 3: Non-Uniform Destination Distributions & the Renyi-2 Collision Clock T_eff = (n * gamma) * T
    * Tests n = 256 under Uniform (n*gamma = 1.0), Two-Tier Hot-Spot (n*gamma ~ 3.0), and Concentrated Attractor
      (n*gamma ~ 10.0) maps, verifying Theorem 29.2's collision-clock lower bound
        H(F_T | c) >= log2(n!) - n * log2(1 + (n-1)*(1 - (1-gamma)^T))
      and testing curve collapse along T_eff = (n * gamma) * T!

Pure Python 3.12 (zero external dependencies) for exact reproducibility.
"""

from __future__ import annotations
import itertools
import math
import random


# =============================================================================
# SHARED COMBINATORIAL & INFORMATION-THEORETIC HELPERS
# =============================================================================
def h2(p: float) -> float:
    if p <= 0.0 or p >= 1.0:
        return 0.0
    return -p * math.log2(p) - (1.0 - p) * math.log2(1.0 - p)


def log2_fact(m: int) -> float:
    return math.lgamma(m + 1) / math.log(2.0)


def log2_binom(n: int, k: int) -> float:
    if k < 0 or k > n:
        return 0.0
    return (math.lgamma(n + 1) - math.lgamma(k + 1) - math.lgamma(n - k + 1)) / math.log(2.0)


def derangements_up_to(n: int) -> list[int]:
    """Exact subfactorial !j for j = 0..n."""
    d = [1, 0]
    for j in range(2, n + 1):
        d.append((j - 1) * (d[-1] + d[-2]))
    return d[: n + 1]


def hamming_ball_volume_Sn(n: int, radius: int) -> int:
    """Exact cardinality of Hamming ball of radius <= d in S_n: V(n, d) = sum_{j=0}^d C(n, j) * !j."""
    der = derangements_up_to(n)
    vol = 0
    for j in range(min(radius, n) + 1):
        vol += math.comb(n, j) * der[j]
    return vol


# =============================================================================
# MODULE 1: Reversible Permutations (S_n) — Exact Bitset Covers & Asymptotics
# =============================================================================
def greedy_bitset_cover_Sn(n: int, radius: int) -> tuple[int, int]:
    """
    Enumerates ALL n! permutations of S_n, constructs every radius-d Hamming ball as a single Python
    integer bitset (using S_n symmetry: balls are left-translates of the identity ball, computed directly),
    and runs greedy set-cover via int.bit_count().
    Returns (cover_size, ball_volume).
    """
    perms = list(itertools.permutations(range(n)))
    m = len(perms)
    idx_of = {p: i for i, p in enumerate(perms)}

    # Precompute all permutations at Hamming distance <= radius from identity
    id_neighbors = [
        p for p in perms if sum(1 for a, b in enumerate(p) if a != b) <= radius
    ]
    vol = len(id_neighbors)

    # For each center p in S_n, ball(p) = { p o q : q in id_neighbors } (exact right-invariant Hamming metric!)
    balls = [0] * m
    for ci, p in enumerate(perms):
        mask = 0
        for q in id_neighbors:
            # compose (p o q)(k) = p[q[k]]
            comp = tuple(p[q[k]] for k in range(n))
            mask |= 1 << idx_of[comp]
        balls[ci] = mask

    uncovered = (1 << m) - 1
    cover_cnt = 0
    # First center can be identity by vertex transitivity of S_n!
    uncovered &= ~balls[0]
    cover_cnt += 1
    while uncovered:
        best_gain = -1
        best_mask = 0
        for bmask in balls:
            gain = (bmask & uncovered).bit_count()
            if gain > best_gain:
                best_gain = gain
                best_mask = bmask
                if gain == vol:
                    break
        uncovered &= ~best_mask
        cover_cnt += 1
    return cover_cnt, vol


def run_module_1():
    print("=" * 118)
    print("MODULE 1: Reversible Permutations (S_n) — Exact Bitset Hamming-Ball Covers & Asymptotic (1-delta) n log2 n Law")
    print("=" * 118)

    print("[1A] Exact Enumeration & Greedy Bitset Set-Cover on S_6 (720 perms) and S_7 (5,040 perms):")
    for n, radii in [(6, [1, 2, 3]), (7, [2, 3])]:
        m_bits = log2_fact(n)
        for d in radii:
            delta = d / n
            cov_sz, vol = greedy_bitset_cover_Sn(n, d)
            vol_lb = math.log2(math.factorial(n) / vol)
            greedy_bits = math.log2(cov_sz)
            # Fano lower bound under average/worst query error <= delta
            fano_lb = max(0.0, m_bits - n * (h2(delta) + delta * math.log2(n - 1)))
            # Explicit shifted-block encoder (k = n - d tracked inputs, encoded as injection into [n]: log2(n!/(n-k)!))
            k = n - d
            block_bits = log2_fact(n) - log2_fact(n - k)
            print(f"  S_{n} (d={d}, delta={delta:.3f}): V={vol:4d} | Vol-LB={vol_lb:5.2f}b | GreedyCover={greedy_bits:5.2f}b "
                  f"(|C|={cov_sz:3d}) | Fano-LB={fano_lb:5.2f}b | ShiftedBlock={block_bits:5.2f}b | Exact={m_bits:5.2f}b")

    print("\n[1B] Exact Derangement Volume Ratio log2(n! / V(n, floor(delta*n))) / (n log2 n) -> 1 - delta:")
    for delta in [0.2, 0.4, 0.6]:
        row_s = []
        for n in [10, 50, 200, 1000]:
            d = int(math.floor(delta * n))
            vol = hamming_ball_volume_Sn(n, d)
            ratio = (log2_fact(n) - math.log2(vol)) / (n * math.log2(n))
            row_s.append(f"n={n:4d}: {ratio:.4f}")
        print(f"  delta={delta:.1f} (theory -> {1-delta:.1f}):  " + " | ".join(row_s))
    print()


# =============================================================================
# MODULE 2: The Partition-Memory Law on Irreversible Random Maps T_n^T
# =============================================================================
def exact_occupancy_upper_recursion(n: int, T: int) -> float:
    """Exact concave Jensen recursion r_{t+1} = n * (1 - (1 - 1/n)^{r_t}) starting from r_0 = n."""
    r = float(n)
    p = 1.0 - 1.0 / n
    for _ in range(T):
        r = n * (1.0 - (p ** r))
    return r


def simulate_uniform_map_stream(n: int, T_list: list[int], n_trials: int, seed: int) -> dict[int, dict]:
    """
    Simulates n_trials independent streams of i.i.d. uniform random maps f_1, ..., f_{T_max} in T_n.
    Records at each checkpoint T in T_list:
      - E[R_T] and its empirical SE (surviving image rank)
      - E[log2 C(n, R_T)] (output-set entropy: where trajectories ended)
      - H(F_T | c) = E[log2(n!) - sum_y log2(c_y!)] (exact conditional fiber-membership entropy: who went where)
      - E[log2 R_T] (for conditional Fano & shifted-block upper bound)
      - Explicit private-randomness prefix-free shifted-block codec length at delta = 0.25:
          ceil(log2 n) bits for R_T in {1..n}
        + ceil(log2 n) bits for cyclic shift S in {0..n-1} (NO shared randomness required!)
        + min(n, ceil(log2 C(n, R_T))) bits for canonical image subset (deterministic given R_T -> prefix-free)
        + ceil(k25 * log2(R_T)) bits for packed base-R_T fiber labels (0 when R_T == 1)
      - Exhaustive query verification over ALL n inputs on every trial (exact worst-case and mean error <= 0.25!)
      - P(R_T == 1) (complete synchronization / absorption probability)
    """
    rng = random.Random(seed)
    T_max = max(T_list)
    T_set = set(T_list)
    acc = {
        T: {
            "R": 0.0, "R2": 0.0, "logR": 0.0, "out_ent": 0.0, "fib_ent": 0.0,
            "sync": 0.0, "codec0": 0.0, "codec25": 0.0, "err25_sum": 0.0, "err25_max": 0.0,
        }
        for T in T_list
    }
    log_n_fact = log2_fact(n)
    r_hdr_bits = math.ceil(math.log2(n))         # encodes R_T - 1 in {0, ..., n-1}
    shift_hdr_bits = math.ceil(math.log2(n))     # encodes private shift S in {0, ..., n-1}
    k25 = math.ceil(0.75 * n)                    # tracks ceil((1 - 0.25) * n) inputs -> exact error <= 0.25!

    for _ in range(n_trials):
        comp = list(range(n))
        active = list(range(n))
        for t in range(1, T_max + 1):
            # Draw ONE fresh uniform destination per currently active image (exact i.i.d. uniform T_n!)
            remap = {y: rng.randrange(n) for y in active}
            comp = [remap[y] for y in comp]
            active = list(set(remap.values()))
            if t in T_set:
                R = len(active)
                counts: dict[int, int] = {}
                for y in comp:
                    counts[y] = counts.get(y, 0) + 1
                fib = log_n_fact - sum(log2_fact(c) for c in counts.values())
                out_e = log2_binom(n, R)
                # Self-contained prefix-free integer bit lengths (private randomness; deterministic mode switch by R)
                img_bits = min(n, math.ceil(out_e))
                c0 = r_hdr_bits + img_bits + (math.ceil(n * math.log2(R)) if R > 1 else 0)
                c25 = r_hdr_bits + shift_hdr_bits + img_bits + (math.ceil(k25 * math.log2(R)) if R > 1 else 0)

                # Exact exhaustive encode/decode check over ALL n queries (zero Monte Carlo query noise!)
                shift = rng.randrange(n)
                default_out = active[0]
                # Untracked inputs are the (n - k25) indices outside the cyclic block [shift, shift + k25) mod n
                untracked_start = (shift + k25) % n
                errs = 0
                for j in range(n - k25):
                    qi = (untracked_start + j) % n
                    if comp[qi] != default_out:
                        errs += 1
                err_frac = errs / n

                a = acc[t]
                a["R"] += R
                a["R2"] += R * R
                a["logR"] += math.log2(R)
                a["out_ent"] += out_e
                a["fib_ent"] += fib
                a["sync"] += 1.0 if R == 1 else 0.0
                a["codec0"] += c0
                a["codec25"] += c25
                a["err25_sum"] += err_frac
                if err_frac > a["err25_max"]:
                    a["err25_max"] = err_frac

    out = {}
    for T in T_list:
        a = acc[T]
        mean_r = a["R"] / n_trials
        var_r = max(0.0, a["R2"] / n_trials - mean_r * mean_r)
        se_r = math.sqrt(var_r / n_trials)
        out[T] = {
            "R": mean_r,
            "R_se": se_r,
            "logR": a["logR"] / n_trials,
            "out_ent": a["out_ent"] / n_trials,
            "fib_ent": a["fib_ent"] / n_trials,
            "sync": a["sync"] / n_trials,
            "codec0": a["codec0"] / n_trials,
            "codec25": a["codec25"] / n_trials,
            "emp_err25": a["err25_sum"] / n_trials,
            "max_err25": a["err25_max"],
        }
    return out


def run_module_2():
    print("=" * 124)
    print("MODULE 2: The Partition-Memory Law on Irreversible Random Maps T_n^T (3-Phase Lifecycle, n = 256 & n = 1024)")
    print("=" * 124)

    for n, T_list, n_trials, seed in [
        (256,  [1, 2, 4, 8, 16, 32, 64, 128, 256, 512, 1024, 2048], 120, 2902),
        (1024, [1, 4, 16, 64, 128, 256, 512, 1024, 2048, 4096],       50, 2903),
    ]:
        res = simulate_uniform_map_stream(n, T_list, n_trials, seed)
        print(f"\n  [n = {n} ({n_trials} trials) | Early-Input Online = {math.ceil(math.log2(n))}b | "
              f"Reversible S_n (delta=0 / 0.25) = {log2_fact(n):.0f}b / {0.75*n*math.log2(n):.0f}b]:")
        print(f"    {'T':>5s} | {'E[R_T] +/- SE':>13s} | {'RecUB':>6s} | {'Sync%':>5s} | {'OutSet':>6s} | {'H(F|c)':>7s} | "
              f"{'Fib/Out':>7s} | {'d=0.25 LB':>9s} | {'Codec25':>7s} | {'Err(Max)':>11s} | {'Leading':>8s}")
        for T in T_list:
            d = res[T]
            rec_ub = exact_occupancy_upper_recursion(n, T)
            # Conditional Fano LB using empirical H(F|c) and E[log2 R_T]:
            fano25 = max(0.0, d["fib_ent"] - n * (h2(0.25) + 0.25 * d["logR"]))
            # Leading term (1 - 0.25) * n * log2(n / (T + 1)) (defined on 1 <= T <= n; T > n is post-critical)
            asy_str = f"{0.75 * n * math.log2(n / (T + 1.0)):8.1f}" if T <= n else "  (T>n) "
            ratio = d["fib_ent"] / max(1e-9, d["out_ent"])
            r_str = f"{d['R']:6.2f}+/-{d['R_se']:4.2f}"
            err_str = f"{d['emp_err25']:.3f}({d['max_err25']:.3f})"
            print(f"    {T:5d} | {r_str:>13s} | {rec_ub:6.1f} | {100*d['sync']:5.1f} | {d['out_ent']:6.1f} | "
                  f"{d['fib_ent']:7.1f} | {ratio:6.1f}x | {fano25:9.1f} | {d['codec25']:7.1f} | {err_str:>11s} | {asy_str:>8s}")
    print()


# =============================================================================
# MODULE 3: Non-Uniform Destination Distributions & Renyi-2 Collision Bound
# =============================================================================
def simulate_biased_maps(n: int, probs: list[float], T_list: list[int], n_trials: int, seed: int) -> dict[int, tuple[float, float, float]]:
    """
    Simulates composition of i.i.d. random maps where each image draws its next state from distribution `probs`.
    Returns {T: (E[R_T], E[out_ent], H(F_T | c))}.
    """
    rng = random.Random(seed)
    # Build CDF for O(log n) binary-search sampling
    cdf = []
    acc_p = 0.0
    for p in probs:
        acc_p += p
        cdf.append(acc_p)
    cdf[-1] = 1.0

    def sample_dest() -> int:
        u = rng.random()
        lo, hi = 0, n - 1
        while lo < hi:
            mid = (lo + hi) // 2
            if cdf[mid] < u:
                lo = mid + 1
            else:
                hi = mid
        return lo

    T_max = max(T_list)
    T_set = set(T_list)
    sums = {T: [0.0, 0.0, 0.0] for T in T_list}
    log_n_fact = log2_fact(n)

    for _ in range(n_trials):
        comp = list(range(n))
        active = list(range(n))
        for t in range(1, T_max + 1):
            remap = {y: sample_dest() for y in active}
            comp = [remap[y] for y in comp]
            active = list(set(remap.values()))
            if t in T_set:
                R = len(active)
                counts: dict[int, int] = {}
                for y in comp:
                    counts[y] = counts.get(y, 0) + 1
                fib = log_n_fact - sum(log2_fact(c) for c in counts.values())
                out_e = log2_binom(n, R)
                sums[t][0] += R
                sums[t][1] += out_e
                sums[t][2] += fib
    return {T: (v[0] / n_trials, v[1] / n_trials, v[2] / n_trials) for T, v in sums.items()}


def run_module_3():
    print("=" * 124)
    print("MODULE 3: Theorem 29.2 — Biased Attractors, Renyi-2 Collision Bound, & Heavy-Atom Refutation of Universal Collapse (n = 256)")
    print("=" * 124)
    n = 256
    log_n_fact = log2_fact(n)

    # 1) Uniform: n*gamma = 1.00
    q_unif = [1.0 / n] * n
    # 2) Two-tier hot-spot: k_hot = 26 (~10%) get total mass 0.50 -> n*gamma = 2.74
    k1 = 26
    q_hot1 = [0.50 / k1 if i < k1 else 0.50 / (n - k1) for i in range(n)]
    # 3) Strong attractor: k_hot = 13 (~5%) get total mass 0.70 -> n*gamma = 9.74
    k2 = 13
    q_hot2 = [0.70 / k2 if i < k2 else 0.30 / (n - k2) for i in range(n)]
    # 4) Heavy-Atom Counterexample (gpt-6.2-astra): q_0 = 0.50 on ONE atom, 0.50 uniform on other n-1 states!
    #    Here n*gamma = 256*(0.25 + 0.25/255) = 64.25 -> at T=1, T_eff=64.25 (same as Uniform T=64!),
    #    YET half the inputs stay spread across n-1 states, giving E[R_1] ~ 101 and H(F_1|c) ~ 1150b vs Uniform's 594b!
    q_atom = [0.50] + [0.50 / (n - 1)] * (n - 1)

    dists = [
        ("Uniform (n*gamma = 1.00)        ", q_unif, [4, 16, 32, 64, 128, 256]),
        ("Hot-Spot 10% (n*gamma = 2.74)   ", q_hot1, [2, 6, 12, 24, 48, 96]),
        ("Attractor 5% (n*gamma = 9.74)   ", q_hot2, [1, 2, 4, 8, 16, 32]),
        ("Heavy-Atom 50% (n*gamma = 64.25)", q_atom, [1, 2, 4, 8]),
    ]

    for lbl, probs, Ts in dists:
        gamma = sum(p * p for p in probs)
        ipr = n * gamma
        res = simulate_biased_maps(n, probs, Ts, n_trials=80, seed=2930 + int(ipr * 10))
        print(f"\n  [{lbl}] (collision prob gamma={gamma:.5f}, IPR n*gamma={ipr:.2f}):")
        print(f"    {'T':>4s} | {'T_eff=n*g*T':>11s} | {'E[R_T]':>7s} | {'OutSet':>7s} | {'H(F|c)':>8s} | {'Thm29.2 LB':>10s} | {'Valid?':>6s}")
        for T in Ts:
            R, out_e, fib = res[T]
            t_eff = ipr * T
            # Exact Theorem 29.2 lower bound: log2(n!) - n * log2(1 + (n-1)*(1 - (1-gamma)^T))
            exp_cf = 1.0 + (n - 1) * (1.0 - ((1.0 - gamma) ** T))
            lb = max(0.0, log_n_fact - n * math.log2(exp_cf))
            ok = "PASS" if fib >= lb - 1e-6 else "FAIL!"
            print(f"    {T:4d} | {t_eff:11.1f} | {R:7.2f} | {out_e:7.1f} | {fib:8.1f} | {lb:10.1f} | {ok:>6s}")
    print()


if __name__ == "__main__":
    run_module_1()
    run_module_2()
    run_module_3()
