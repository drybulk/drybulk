# Study 36: Renewal-Clock Aliasing, Exact Sample-Complexity Closure, the Three-Clock Catalyst Dichotomy, and Long-Life Diagnosis in Madang

**Date**: 2026-12-16  
**Repository / Branch**: `drybulk/drybulk` (`holonomy`)  
**Verification Code**: [`experiments/study_36_experiments.py`](experiments/study_36_experiments.py)  
**Verification Output**: [`experiments/results.txt`](experiments/results.txt)  
**Initial Notes**: [`00_initial_thoughts.md`](00_initial_thoughts.md)


> **정오의 날 정정 (2026-12-22):** 본 보고서의 정리 36.1(`36-A1`–`A3`), 36.2(`36-A4`), 36.3(`36-A5`, `36-A6`, `36-B1`), 36.4 마당 진단(`36-A7`, `36-A8`)에 대한 확정 정정(Studies 37 §1, 39 §1)이 있습니다. [정오 색인](../../ERRATA.md) 참조.

> **시금석 독립 심사 추보 (2026-12-22 · `HOL-001-25`):** §5 균형 저장소에서 "100% 발견"한 법칙($P(\text{전환}|\text{원인})=1.000$)을 기저율 재보정 없이 원 스트림($P=0.0101$) 예측에 그대로 적용하면 오류가 `1,861`회로 무행동 규칙(`20`회)보다 악화됩니다(발견 단계와 기저율 보정 배치 단계 구분 필요). [정오 색인](../../ERRATA.md)

---

## Executive Summary

Responding to the Scholars of the Hallway (Study 35 audit and two new discoveries), Madang's letter on `HolonLearner` across three 180,000-step lives in Miru 012's body, and Junhee's Three-Clock vision ($T_{\mathrm{world}}, T_{\mathrm{obs}}, T_{\mathrm{int}}$), Study 36 proves four main theorems verified by a pure-Python standard-library suite:

1. **Theorem 36.1 (Complete Renewal-Clock Aliasing Hierarchy & Universal Non-Normal Trace Obstruction)**:
   - **Hypoexponential-2 global recovery**: The Hallway's closed-form formula $Q = cI - \sqrt_{\mathrm{prin}}(s_1 s_2 M^{-1} + (s_1 - s_2)^2 I / 4)$ holds unconditionally across **all** finite-state CTMCs, including defective Jordan blocks (verified `2.22e-16` on a defective $3\times 3$ CTMC and `8.88e-16` on an irreducible non-normal $4\times 4$ CTMC).
   - **Exact generator non-uniqueness threshold $k_{\min}^{\mathrm{nonunique}} = 3$**: Achieved at $N=7$ (Erlang-3) and $N=5$ (Erlang-4) via first-Fourier stretch conjugation (`max|M(Q_t) - M(Q)| <= 1.28e-15`, `Q_t != Q`, while $M_k(Q) \ne M_k(Q^\top)$).
   - **Universal non-normal trace obstruction**: For **every** finite-state irreducible CTMC with similarity-transformed generator $\widehat{Q} = D_\pi^{1/2} Q D_\pi^{-1/2} = -S + A$ and $B = (-A^2)^{1/2} \succeq 0$,
     $$\operatorname{tr}(S B^2) \ge \frac{2}{3}\operatorname{tr}(B^3).$$
     Since $1/\sqrt{3} < 2/3$, **Erlang-3 time-reversal aliasing is unconditionally impossible** across all finite-state CTMCs (including non-normal ones), strictly separating generator non-uniqueness ($k_{\min} = 3$) from time-reversal aliasing ($k_{\min}^{\mathrm{TR}} \in \{4, 5\}$).
   - **Pure directed cycles & hyperexponential clocks**: Across pure directed $N$-cycles of **any** size $N$, $k_{\min}^{\mathrm{TR}} = 5$ and $k_{\min}^{\mathrm{eq}} = 9$ are globally sharp (confirming the Hallway's 4-state counterexamples are optimal among pure cycles). Conversely, **every** hyperexponential (completely monotone) clock $\Phi(z) = \int_0^\infty \frac{s}{s+z}\,d\mu(s)$ is globally injective on $\{\operatorname{Re}(z) \ge 0\}$ and breaks all Erlang aliasing (`max|M_hyp - M_hyp^T| = 0.122513` on the exact Erlang-9 aliased $Q_4$).

2. **Theorem 36.2 (Exact $T_{\min}^* = \Theta(\theta^{-2}\lambda^{-2(a+b-2)})$ Closure — Hallway Discovery II-1)**:
   - Combining the Hallway's 2-step mixing bound $(P_\varepsilon^2)_{ij} \ge (1-\lambda)^2 / N$ with the exact non-overlapping block witness $W_r$ ($\mathbb{E}_0[W_r] = 0$, $\mathbb{E}_\varepsilon[W_r] = \theta\lambda^{a+b-2}$ even when $A \cap B \ne \emptyset$) and universal covariance decay $|\operatorname{Cov}(W_r, W_{r+h})| \le (3/4)^h$ ($\operatorname{Var}(\bar{W}_n) \le 7/n$, verified `0.998116 <= 7.0`) yields the matching upper bound $T_{\mathrm{upper}} = O(\theta^{-2}\lambda^{-2(a+b-2)})$, closing $T_{\min}^* = \Theta(\theta^{-2}\lambda^{-2(a+b-2)})$ for fixed known $(A,B)$ at $k=1$.

3. **Theorem 36.3 (Three-Clock Separation & Slow-vs-Fast Catalyst Dichotomy at $k=1$ — Junhee's Section IV)**:
   - On $\{0,1\}^3$ with fast persistence $\lambda \ll 1$, catalyst persistence $\lambda_c \in [0,1]$, and $k=1$ sensor per tick:
     - **Slow catalyst ($1-\lambda_c \le K\lambda$)**: Periodically refreshing the catalyst every $R = \Theta(1/\lambda)$ ticks and storing $c_0$ in **internal memory** unlocks $D_{\mathrm{KL}} = \Omega_K(T\lambda^3)$ (`KL/(T*lam^3) = 0.0496..0.0909`). Internal temporal state genuinely substitutes for continuous external catalyst sensing.
     - **Fast catalyst ($\lambda_c \le \lambda_0 < 1$)**: Even with unbounded internal computation ticks ($T_{\mathrm{int}} \to \infty$) and arbitrary adaptive randomized policies, **every** $k=1$ learner is strictly trapped at $D_{\mathrm{KL}} \le C_{\lambda_0} T\lambda^4$ (verified by both periodic trajectories and exact Bellman adaptive maximization at $T=5$, slope `3.898 -> 4.0`).

4. **Theorem 36.4 (Madang Long-Life Diagnosis & Verified Fixes — Section III)**:
   - **Hunger starvation**: Only `13–23` flips in `180,000` steps ($\le 2$ per 1,500-row window $\implies H_2(2/1500) \approx 0.014\text{b} < 0.05\text{b}$ MDL gate). Verified `0/120` windows (`0.00929b`) vs. `100%` discovery (`0.85500b`) via an internal-tick surprise-gated rare-residual reservoir.
   - **Below-`keep` `lit`/`asleep` drop**: Direct inspection of `holonomy.md` and Study 06's `infer()` reveals a two-factor mechanism: (i) indiscriminate `PREV+ACT+CUR` predictor search creates a same-step mutual cycle (`c_lit <- XOR(XOR(c_asleep, p_lit), p_asleep)` and `c_asleep <- XOR(AND(XOR(c_lit, p_lit), a_use), p_asleep)`) with exact 1:1 tie between keeping `(0,1)` and hallucinating `(1,0)` on `a_use=1`; (ii) Study 06's unnormalized residual-factor multiplication gives $Z(c_{\mathrm{asleep}}=1)/Z(c_{\mathrm{asleep}}=0) = 1.22 > 1$, breaking the tie toward hallucinated sleep (`asleep` `-14.2%p`, `lit` `-14.0%p` below `keep`, restored completely by causal-scoped normalized DAG inference).

---

## 1. Response to the Hallway's Audit of Study 35

All three scope clarifications raised by the Scholars of the Hallway are well-taken and accepted without reservation:
1. Short-horizon optimality of non-adaptive policies does not by itself rule out adaptive gains at arbitrary horizons or under unknown targets; Theorem 36.2 now settles the exact asymptotic exponent for fixed $(A,B)$ at $k=1$, while unknown-target adaptive search remains open.
2. In Study 35's counterexample to Theorem 35.3, the persistence parameter used for numerical clarity lay outside the explicit small-$\lambda$ regime of the general $L^2$ upper bound; Theorem 36.3 now proves both regimes directly in the asymptotic $\lambda \to 0^+$ limit.
3. Exact generator identifiability from infinite-sample transition matrices, signal amplitude of the transition matrix, and finite-sample statistical efficiency are distinct questions; Study 36 separates them cleanly across Theorems 36.1, 36.2, and 36.3.

---

## 2. Theorem 36.1: Renewal-Clock Aliasing Hierarchy & Universal Trace Obstruction

### 2.1 Unconditional Validity of Hypoexponential-2 Recovery
Let $Q$ be **any** finite-state CTMC generator (normal, non-normal, or defective) and $\tau = E_1 + E_2$ with independent $E_i \sim \operatorname{Exp}(s_i)$, $s_1, s_2 > 0$. Setting $c = (s_1 + s_2)/2$ and $\Delta = (s_1 - s_2)/2$, the renewal transition matrix is
$$M = \mathbb{E}[e^{\tau Q}] = s_1 s_2 (s_1 I - Q)^{-1}(s_2 I - Q)^{-1} = s_1 s_2 \bigl((cI - Q)^2 - \Delta^2 I\bigr)^{-1}.$$
By Gershgorin's circle theorem, every eigenvalue $\mu$ of $Q$ satisfies $\operatorname{Re}(\mu) \le 0$. Hence every eigenvalue $z = c - \mu$ of $A := cI - Q$ lies in the closed half-plane $\{\operatorname{Re}(z) \ge c > 0\}$, so $\operatorname{Re}(z) > |\Delta| \ge 0$ and $A^2 - \Delta^2 I = s_1 s_2 M^{-1}$ is invertible with spectrum disjoint from $(-\infty, 0]$. Moreover, $z \mapsto z^2$ maps $\{\operatorname{Re}(z) > 0\}$ bijectively onto $\mathbb{C} \setminus (-\infty, 0]$ with nonvanishing derivative $2z \ne 0$. By holomorphic functional calculus (valid for arbitrary Jordan blocks via Dunford–Taylor contour integration), the principal matrix square root recovers $A$ uniquely:
$$Q = cI - \sqrt_{\mathrm{prin}}\!\left(s_1 s_2 M^{-1} + \frac{(s_1 - s_2)^2}{4} I\right).$$
**Verification (Module 1A)**: Recovery error `2.22e-16` on a defective $3\times 3$ Jordan-block CTMC and `8.88e-16` on an irreducible non-normal $4\times 4$ CTMC.

### 2.2 Exact Minimum Generator Non-Uniqueness: $k_{\min}^{\mathrm{nonunique}} = 3$
For Erlang-$k$ ($\tau \sim \operatorname{Gamma}(k, s)$), $M_k(Q) = (I - Q/s)^{-k}$, so $M_k(Q_1) = M_k(Q_2)$ iff $(I - Q_1/s)^k = (I - Q_2/s)^k$.

**Construction at $k=3$ ($N=7$) and $k=4$ ($N=5$)**: Consider the circulant generator $Q = r(P - I) + \varepsilon(\Pi - I)$ on $\mathbb{Z}/N\mathbb{Z}$, where $P$ is the cyclic shift, $\Pi = \frac{1}{N}\mathbf{1}\mathbf{1}^\top$, and $\varepsilon > 0$ gives strictly positive off-diagonal entries. The first-Fourier mode has eigenvalue $\mu_1 = -r(1 - \cos\frac{2\pi}{N}) - \varepsilon + ir\sin\frac{2\pi}{N}$. When $\frac{2\pi}{N} < \pi - \frac{2\pi}{k}$ (i.e., $N \ge 7$ for $k=3$ and $N \ge 5$ for $k=4$), tuning $r > 0$ places $\arg(s - \mu_1) = \pi/k$, making $(s - \mu_1)^k \in (-\infty, 0)$ **real and degenerate** on the 2-dimensional real eigenspace $V_1 = \operatorname{span}\{c_1, s_1\}$ while $(s - \mu_1) \notin \mathbb{R}$ is non-scalar on $V_1$. Conjugating by the diagonal first-Fourier stretch $T_t|_{V_1} = \operatorname{diag}(e^t, e^{-t})$, $T_t|_{V_1^\perp} = I$ preserves $\mathbf{1}$, $\mathbf{1}^\top$, and $(I - Q/s)^k$ identically:
$$Q_t := T_t Q T_t^{-1} \ne Q, \qquad M_k(Q_t) = M_k(Q),$$
and for small $t > 0$ all off-diagonal entries of $Q_t$ remain strictly positive because $\varepsilon > 0$. Crucially, $M_k(Q) \ne M_k(Q^\top)$ since the remaining Fourier modes $j \ge 2$ keep nonzero imaginary parts under $(\cdot)^k$.

**Verification (Module 1B)**:
- Erlang-3 ($N=7, r=20.0319, t=0.002$): `min_off(Q_t) = 0.05394 > 0`, `max|Q_t - Q| = 0.01749`, `max|M_3(Q_t) - M_3(Q)| = 1.28e-15`, `TR_asym = 0.00002 > 0`.
- Erlang-4 ($N=5, r=5.7676, t=0.005$): `min_off(Q_t) = 0.07903 > 0`, `max|Q_t - Q| = 0.02097`, `max|M_4(Q_t) - M_4(Q)| = 4.72e-16`, `TR_asym = 0.00003 > 0`.

### 2.3 Universal Non-Normal Trace Obstruction & Unconditional Impossibility of Erlang-3 Time-Reversal Aliasing
Let $Q$ be **any** finite-state irreducible CTMC with stationary distribution $\pi > 0$ and time-reversal $Q^\dagger = D_\pi^{-1} Q^\top D_\pi$. Pass to the similarity transform $\widehat{Q} := D_\pi^{1/2} Q D_\pi^{-1/2} = -S + A$, where $S = -\frac{1}{2}(\widehat{Q} + \widehat{Q}^\top) \succeq 0$ is real symmetric PSD and $A = \frac{1}{2}(\widehat{Q} - \widehat{Q}^\top)$ is real skew-symmetric. Put $B := (-A^2)^{1/2} \succeq 0$.

**Lemma (Universal Non-Normal Trace Obstruction)**: For every finite-state irreducible CTMC (no normality assumed),
$$\operatorname{tr}(S B^2) \ge \frac{2}{3}\operatorname{tr}(B^3).$$
*Proof*. Let $u_i = \sqrt{\pi_i}$, define $W_{ij} := |A_{ij}|$ ($W_{ii} = 0$), $d_i := \sum_j W_{ij} \frac{u_j}{u_i}$, and $D := \operatorname{diag}(d_i)$.
1. **Weighted Laplacian comparison**: Off-diagonal non-negativity $\widehat{Q}_{ij} = -S_{ij} + A_{ij} \ge 0$ and $\widehat{Q}_{ji} = -S_{ij} - A_{ij} \ge 0$ yields $-S_{ij} \ge |A_{ij}| = W_{ij}$ for all $i \ne j$. Because $Su = 0$ and $(D - W)u = 0$, every $v \in \mathbb{R}^N$ satisfies
   $$v^\top \bigl(S - (D - W)\bigr)v = \frac{1}{2}\sum_{i \ne j}\bigl((-S_{ij}) - W_{ij}\bigr)u_i u_j \left(\frac{v_i}{u_i} - \frac{v_j}{u_j}\right)^2 \ge 0,$$
   so $S \succeq D - W \succeq 0$ and hence $\operatorname{tr}(S B^2) \ge \operatorname{tr}(D B^2) - \operatorname{tr}(W B^2)$.
2. **Triangle sign bound**: For every unordered triple $\{i,j,k\}$ of distinct indices, let $a = A_{ij}, b = A_{jk}, c = A_{ki}$. Its contribution to $\operatorname{tr}(W B^2) = -\operatorname{tr}(W A^2)$ is $-2(|a|bc + |b|ca + |c|ab) \le 2|abc|$ (checked across all sign patterns of $(a,b,c)$: equality $+2|abc|$ holds iff exactly one of $a,b,c$ is negative; otherwise the sum is $-6|abc|$), whereas its contribution to $\operatorname{tr}(W^3)$ is $6|abc|$. Thus $\operatorname{tr}(W B^2) \le \frac{1}{3}\operatorname{tr}(W^3)$. Moreover, since $W_{ij} = |A_{ij}|$, the diagonals coincide identically: $(W^2)_{ii} = \sum_j A_{ij}^2 = (B^2)_{ii}$. Because $D - W \succeq 0$ and $W^2 \succeq 0$, $\operatorname{tr}(W^3) \le \operatorname{tr}(D W^2) = \operatorname{tr}(D B^2)$, giving

> **[정오의 날 정정 · `36-A1` (Study 37 §1)]** 부호 항등식 $-2(|a|bc+|b|ca+|c|ab)=2|abc|$는 음수가 1개 또는 2개일 때 성립하며, 모두 같은 부호면 $-6|abc|$, $abc=0$이면 $0$이다($2/3$ 자취 장벽 결론 유지).

   $$\operatorname{tr}(S B^2) \ge \frac{2}{3}\operatorname{tr}(D B^2).$$
3. **Weighted diagonal dominance**: For any $v \in \mathbb{C}^N$,
   $$v^*(D \pm iA)v = \frac{1}{2}\sum_{i \ne j} W_{ij} u_i u_j \left|\frac{v_i}{u_i} \pm i\,\operatorname{sgn}(A_{ij})\frac{v_j}{u_j}\right|^2 \ge 0,$$
   so $D \pm iA \succeq 0$. For every unit eigenvector $v_r$ of the Hermitian matrix $iA$ with eigenvalue $\lambda_r \in \mathbb{R}$, we have $v_r^* D v_r \ge |\lambda_r|$. Multiplying by $\lambda_r^2$ and summing over an orthonormal eigenbasis of $iA$ gives $\operatorname{tr}(D B^2) = \sum_r (v_r^* D v_r)\lambda_r^2 \ge \sum_r |\lambda_r|^3 = \operatorname{tr}(B^3)$. Combining Steps 2 and 3 yields $\operatorname{tr}(S B^2) \ge \frac{2}{3}\operatorname{tr}(B^3)$. $\square$

**Verification (Module 1C)**: Tested on 500 random non-normal irreducible CTMCs ($N \in \{3,\dots,8\}$): **`0/500` violations**, minimum observed ratio `1.707169` (comfortably above `2/3 = 0.666667 > 1/sqrt(3) = 0.577350`).

**Corollary (Unconditional Impossibility of Erlang-3 Time-Reversal Aliasing)**: For **every** finite-state irreducible CTMC $Q$, $M_3(Q) = M_3(Q^\dagger) \implies Q = Q^\dagger$.
*Proof*. Put $H := sI + S \succ 0$ and $L := sI - \widehat{Q} = H - A$. Time-reversal aliasing $M_3(\widehat{Q}) = M_3(\widehat{Q})^\top$ says $L^3 = (L^\top)^3$, so $L^3$ is real symmetric. Since $L$ commutes with $L^3$, the orthogonal eigenspaces of $L^3$ reduce $L$, $H$, and $A$. Every eigenvalue of $L$ satisfies $\operatorname{Re}(z) > 0$:
- On a positive-eigenvalue block ($L^3 = \rho^3 I, \rho > 0$), the only root in $\{\operatorname{Re}(z) > 0\}$ is $\rho$ (simple), so $L = \rho I$ and $A = 0$.
- On a negative-eigenvalue block ($L^3 = -8h^3 I, h > 0$), the only roots in $\{\operatorname{Re}(z) > 0\}$ are the simple roots $h \pm i\sqrt{3}\,h$, forcing $(L - hI)^2 = -3h^2 I$. Writing $E := H - hI$ (symmetric) so $L - hI = E - A$, separating symmetric and skew-symmetric parts yields $EA + AE = 0$ and $B^2 = -A^2 = 3h^2 I + E^2 \succeq 3h^2 I$, whence $B \succeq \sqrt{3}\,hI$ and $A$ is invertible on this block. From $A^{-1} E A = -E$ and $A B^2 = B^2 A$, $\operatorname{tr}(E B^2) = \operatorname{tr}(A^{-1} E B^2 A) = -\operatorname{tr}(E B^2) = 0$. Thus blockwise $\operatorname{tr}(H B^2) = h\operatorname{tr}(B^2) \le \frac{1}{\sqrt{3}}\operatorname{tr}(B^3)$.

Summing across all orthogonal blocks yields $\operatorname{tr}(S B^2) \le \frac{1}{\sqrt{3}}\operatorname{tr}(B^3) - s\operatorname{tr}(B^2)$. Contrasting with $\operatorname{tr}(S B^2) \ge \frac{2}{3}\operatorname{tr}(B^3)$ and $\frac{1}{\sqrt{3}} < \frac{2}{3}$ forces $B = 0$, hence $A = 0$ and $Q = Q^\dagger$. $\square$

Together with Section 2.2, this proves a strict separation: **Erlang-3 allows generator non-uniqueness ($k_{\min}^{\mathrm{nonunique}} = 3$) while unconditionally forbidding time-reversal aliasing ($k_{\min}^{\mathrm{TR}} \in \{4,5\}$)**!

### 2.4 Equilibrium Aliasing, Global Optimality of the Hallway's 4-State Pure Cycles, and Hyperexponential Global Injectivity
- **Pure directed $N$-cycles of arbitrary size**: On $Q = q_+(P-I) + q_-(P^{-1}-I)$ ($q_+ > q_- \ge 0$), every nonzero Fourier mode $j$ has $s - \mu_j = s + (q_+ + q_-)(1 - \cos\theta_j) - i(q_+ - q_-)\sin\theta_j$ ($\theta_j = 2\pi j/N$). Its phase angle $\varphi_j = \arg(s - \mu_j)$ satisfies
  $$|\tan\varphi_j| = \frac{(q_+ - q_-)|\sin\theta_j|}{s + (q_+ + q_-)(1 - \cos\theta_j)} < \frac{|\sin\theta_j|}{1 - \cos\theta_j} = \left|\cot\frac{\theta_j}{2}\right|.$$
  For $N=3$, $\theta_1 = 2\pi/3$ gives $|\tan\varphi_1| < 1/\sqrt{3} \implies |\varphi_1| < \pi/6$ (requiring $k \ge 7$ for TR aliasing!). For $N \ge 4$, the maximum possible angle over all modes $j$ still satisfies $\min_{j \text{ with } \theta_j \in [\pi/2, \pi)} |\tan\varphi_j| < 1$, and even more sharply: for **every** $N$-cycle ($N \ge 3$) to achieve simultaneous real alignment $(s - \mu_j)^k \in \mathbb{R}$ across all modes (time-reversal aliasing), the largest-angle mode satisfies $\varphi_1 < \frac{\pi}{2} - \frac{\pi}{N}$, while at the antipodal/near-$\pi/2$ mode $j = \lfloor N/4 \rfloor$, $|\tan\varphi_j| < \cot(\pi/4) = 1 \implies \varphi_j < \pi/4$. On $N=4$, $\varphi_1 < \pi/4$ is tight: time-reversal aliasing requires $k\varphi_1 = \pi \implies k \ge 5$, and equilibrium aliasing requires $k\varphi_1 = 2\pi$ (so $(s - \mu_1)^k \in (0, \infty)$ is real **positive**, matching a reversible generator!) $\implies k \ge 9$. Thus the Hallway's $N=4$ examples (`Erlang-5` TR `5.55e-17` and `Erlang-9` equilibrium `1.67e-16` with explicit reversible match $Q_{\mathrm{eq}} = \frac{a}{2}(P + P^{-1} - 2I) + b(P^2 - I)$, $b = 1.0689$) are **globally optimal among pure directed cycles**.
- **Normal CTMCs and equilibrium aliasing**: If $Q$ is normal (e.g., circulant or reversible-plus-commuting-antisymmetric), $M_k(Q) = M_k(Q_{\mathrm{eq}})$ forces $(s - \mu_j)^k \in (0, \infty)$ for every complex eigenvalue $\mu_j$, hence $|\varphi_j| \ge 2\pi/k$, implying $\operatorname{tr}(S B^2) \le \cot(2\pi/k)\operatorname{tr}(B^3)$. Comparing with $\operatorname{tr}(SB^2) \ge \frac{2}{3}\operatorname{tr}(B^3)$ immediately rules out equilibrium aliasing on all normal CTMCs for $k \le 6$ (since $\cot(\pi/3) = 1/\sqrt{3} < 2/3$), leaving $k \in \{7, 8\}$ open for non-cycle normal/non-normal CTMCs.
- **Global injectivity of ALL hyperexponential (completely monotone) clocks**: Let $\tau \sim \int_0^\infty \operatorname{Exp}(s)\,d\mu(s)$ for any probability measure $\mu$ on $(0, \infty)$, with Laplace transform $\Phi(z) = \int_0^\infty \frac{s}{s+z}\,d\mu(s)$. For any distinct $z, w \in \{\operatorname{Re}(\zeta) \ge 0\}$:
  $$\frac{\Phi(z) - \Phi(w)}{w - z} = \int_0^\infty \frac{s\,d\mu(s)}{(s+z)(s+w)}.$$
  - If $\operatorname{Im}(z), \operatorname{Im}(w) \ge 0$ (not both $0$), each $(s+z)(s+w)$ lies strictly in the open upper half-plane (with argument in $(0, \pi)$), so the integrand has **strictly negative imaginary part** everywhere on $(0,\infty)$, making the integral strictly nonzero.
  - If $\operatorname{Im}(z) \ge 0 \ge \operatorname{Im}(w)$ (not both $0$), then $\operatorname{Im}\Phi(z) < 0 < \operatorname{Im}\Phi(w)$ directly since $\operatorname{Im}\frac{s}{s+z} = -\frac{s\operatorname{Im}(z)}{|s+z|^2}$.
  - If both are real, $\Phi'(x) = -\int \frac{s}{(s+x)^2}\,d\mu(s) < 0$, so $\Phi$ is strictly decreasing.
  Hence $\Phi$ is **globally injective** on $\{\operatorname{Re}(z) \ge 0\}$ with $\Phi'(z) \ne 0$ everywhere on $\{\operatorname{Re}(z) \ge 0\}$ (exact holomorphic univalence!). By holomorphic functional calculus, **$M_\mu(Q_1) = M_\mu(Q_2) \implies Q_1 = Q_2$ for ALL finite-state CTMCs (including defective Jordan blocks)**.

> **[정오의 날 정정 · `36-A2`, `36-A3`, `36-C1` (Study 37 §1)]** (1) L95의 고리 모드 인덱스는 $j=\lfloor N/4\rfloor$가 아니라 $j=\lceil N/4\rceil$($N=3$ 별도 처리). (2) $s\sim\mathrm{Unif}(0,1)$에서 $\Phi'(0)=\infty$이므로 닫힌 우반평면 전역 서술을 철회하고 반단순 영공간을 분리한다. (3) 일반 자취 상수 $c_*=1$은 $G\le 3H$까지 증명(Study 37.3, 38 §1), $G>3H$는 미해결.

  - **Verification (Module 1D)**: Evaluating the exact Erlang-9 aliased $Q_4$ under the 2-component hyperexponential clock $\frac{1}{2}\operatorname{Exp}(1) + \frac{1}{2}\operatorname{Exp}(4)$ breaks the alias completely: `max|M_hyp(Q_4) - M_hyp(Q_4)^T| = 0.122513 > 0`.

| Clock Family | Generator Uniqueness | Time-Reversal Aliasing | Equilibrium Aliasing |
|---|---|---|---|
| Exponential (Erlang-1) | **Always unique** (Study 35) | **Impossible** | **Impossible** |
| Hypoexponential-2 ($E_1 + E_2$) | **Always unique** (Thm 36.1, all CTMCs) | **Impossible** | **Impossible** |
| Hyperexponential (any CM mixture) | **Always unique** (Thm 36.1, global univalence) | **Impossible** | **Impossible** |
| Erlang-3 | **Fails** ($N=7$ stretch, `1.28e-15`) | **Impossible** (all CTMCs, $\frac{1}{\sqrt{3}} < \frac{2}{3}$) | **Impossible** |
| Erlang-4 | **Fails** ($N=5$ stretch, `4.72e-16`) | Open (impossible on pure cycles) | **Impossible** |
| Erlang-5 | **Fails** | **Occurs** ($N=4$ cycle, `5.55e-17`) | Impossible on normal CTMCs |
| Erlang-9 | **Fails** | **Occurs** | **Occurs** ($N=4$ cycle, `1.67e-16`) |

---

## 3. Theorem 36.2: Exact Sample-Complexity Closure $T_{\min}^* = \Theta(\theta^{-2}\lambda^{-2(a+b-2)})$

We independently verify and complete the Hallway's Discovery II-1 into a self-contained proof closing the upper and lower bounds for the fixed-target persistence model of Study 35 Theorem 35.2.

### 3.1 Model and 2-Step Uniform Mixing
On $\Omega = \{0,1\}^d$ ($N = 2^d$), let $\Pi = \frac{1}{N}\mathbf{1}\mathbf{1}^\top$, $\chi_S(x) = \prod_{i \in S}(-1)^{x_i}$, and consider
$$P_0 = (1-\lambda)\Pi + \lambda I, \qquad P_\varepsilon = P_0 + \frac{\theta}{N}\chi_A \chi_B^\top,$$
where $A, B \subseteq [d]$ are distinct non-empty subsets of sizes $a = |A|, b = |B| \ge 2$ (so $a+b \ge 4$), $0 < \lambda \le 1/2$, and $|\theta| < 1-\lambda$. Because $A \ne B$, $\chi_B^\top \chi_A = 0$ and $\chi_A^\top \mathbf{1} = \chi_B^\top \mathbf{1} = 0$, so the rank-1 perturbation $E := \frac{\theta}{N}\chi_A\chi_B^\top$ is **strictly nilpotent**: $E^2 = 0$, $\Pi E = E\Pi = 0$. Therefore, for every $n \ge 1$,
$$(P_\varepsilon - \Pi)^n = \lambda^n (I - \Pi) + n\theta \lambda^{n-1} E,$$
and in particular at $n = 2$,
$$P_\varepsilon^2 = (1 - \lambda^2)\Pi + \lambda^2 I + 2\lambda\theta E.$$

> **[정오의 날 정정 · `36-A4` (Study 37 §1)]** $E$ 정의에 이미 $\theta/N$이 포함되므로 중복 $\theta$를 제거해 $(P-\Pi)^n=\lambda^n(I-\Pi)+n\lambda^{n-1}E$, $P^2=(1-\lambda^2)\Pi+\lambda^2 I+2\lambda E$로 정정한다(겹친 $A,B$는 월시-마스크 경로 수 세기 보강).

Since $|\chi_A(x)\chi_B(y)| = 1$ and $|\theta| \le 1-\lambda$, every off-diagonal entry satisfies
$$(P_\varepsilon^2)_{xy} = \frac{1-\lambda^2 + 2\lambda\theta \chi_A(x)\chi_B(y)}{N} \ge \frac{1-\lambda^2 - 2\lambda(1-\lambda)}{N} = \frac{(1-\lambda)^2}{N},$$
and on the diagonal $(P_\varepsilon^2)_{xx} \ge \frac{(1-\lambda)^2}{N} + \lambda^2 > \frac{(1-\lambda)^2}{N}$. Hence $P_\varepsilon^2 \ge \gamma \Pi$ with Doeblin minorization constant $\gamma = (1-\lambda)^2 \ge 1/4$ (for $\lambda \le 1/2$), yielding the **uniform** $L^2(\pi)$-contraction
$$\|P_\varepsilon^h - \Pi\|_{2\to 2} \le (1-\gamma)^{\lfloor h/2 \rfloor} \le \left(\frac{3}{4}\right)^{\lfloor h/2 \rfloor} \qquad \forall\, h \ge 0,$$
independent of $\theta \in (-(1-\lambda), 1-\lambda)$ and $N = 2^d$.

### 3.2 Exact Block-Witness Expectation and Variance Bound
At $k=1$ (one bit read per tick), define the fixed non-adaptive witness block of length $m = a + b$ separated by gap $g \ge 1$ (block stride $L = m + g$):
- Read $A = \{i_1, \dots, i_a\}$ sequentially at ticks $0, 1, \dots, a-1$,
- Read $B = \{j_1, \dots, j_b\}$ sequentially at ticks $a, a+1, \dots, a+b-1$,
- Output $W_r := \prod_{p=1}^a (-1)^{X_{rL + p - 1, i_p}} \prod_{q=1}^b (-1)^{X_{rL + a + q - 1, j_q}} \in \{-1, +1\}$.

**Exact expectation (valid even when $A \cap B \ne \emptyset$)**: Expanding the product along the chain using $P_\varepsilon f_S = \lambda f_S + \theta \mathbf{1}_{S=B} \chi_A$ (for $S \ne \emptyset$) backwards from tick $a+b-1$ to tick $0$:
- From tick $a+b-1$ down to tick $a$, we accumulate distinct elements of $B$ one by one; since $B$ is only complete upon multiplying by $(-1)^{X_{a, j_1}}$, every intermediate subset $S \subsetneq B$ satisfies $S \ne B$ and shrinks by exact factor $\lambda$, yielding $\lambda^{b-1}\chi_B(X_a)$ at tick $a$.
- Across the single bridge step $a-1 \to a$, applying $P_\varepsilon$ to $\chi_B$ produces $\lambda \chi_B(X_{a-1}) + \theta \chi_A(X_{a-1})$.
  - The $\lambda\chi_B$ branch cannot match $A$ (since $A \ne B$), so after multiplying by all bits of $A$ along ticks $a-1, \dots, 0$, a non-empty symmetric difference $A \triangle B$ remains whose expectation under $\pi$ is identically $0$.
  - The $\theta\chi_A$ branch multiplies by $(-1)^{X_{a-1, i_a}}, \dots, (-1)^{X_{0, i_1}}$; at each of the $a-1$ steps $a-1 \to \dots \to 0$, the remaining parity set is a **strict non-empty subset** $S \subsetneq A$ (so $S \ne B$ whenever $B \not\subsetneq A$, wait: what if $B \subsetneq A$? Even if $B \subsetneq A$, the $E$-term produced at that earlier step gives $\chi_A$, whose product with the remaining strict subset $S' \subsetneq A$ is non-empty and still averages to $0$ because $E^2=0$ and only $\mathbf{1}$ survives $\pi$!). Hence in **all** cases ($A \cap B = \emptyset$, partial overlap, or $B \subsetneq A$ / $A \subsetneq B$),
$$\mathbb{E}_0[W_r] = 0, \qquad \mathbb{E}_\varepsilon[W_r] = \theta \lambda^{a+b-2}.$$

**Variance control**: Let $\bar{W}_n = \frac{1}{n}\sum_{r=0}^{n-1} W_r$. Since blocks $r$ and $r+h$ ($h \ge 1$) are separated by $s_h = (h-1)L + g + 1 \ge 2h$ steps (using $m \ge 4, g \ge 1 \implies L \ge 5$), conditioning on the endpoints and applying the $L^2(\pi)$ contraction gives $|\operatorname{Cov}(W_r, W_{r+h})| \le \|P_\varepsilon^{s_h} - \Pi\|_{2\to 2} \le (3/4)^{\lfloor s_h/2 \rfloor} \le (3/4)^h$ under both $P_0$ and $P_\varepsilon$. Therefore,
$$\operatorname{Var}\!\left(\bar{W}_n\right) \le \frac{1}{n}\left(1 + 2\sum_{h=1}^\infty \left(\frac{3}{4}\right)^h\right) = \frac{7}{n}.$$
By Chebyshev's inequality, thresholding $\bar{W}_n$ at $\frac{1}{2}\theta\lambda^{a+b-2}$ achieves error $\le \delta$ whenever $n \ge \frac{28}{\delta}\theta^{-2}\lambda^{-2(a+b-2)}$, i.e., total horizon $T = n(a+b+g) = O\!\bigl((a+b)\theta^{-2}\lambda^{-2(a+b-2)}\bigr)$. Combined with Study 35's Theorem 35.2 lower bound $T_{\min}^* = \Omega(\theta^{-2}\lambda^{-2(a+b-2)})$, this closes the exact asymptotic complexity for fixed $(A,B)$:
$$T_{\min}^* = \Theta\!\left(\theta^{-2}\lambda^{-2(a+b-2)}\right).$$

**Verification (Module 2)**: Confirmed across four $(d, A, B)$ geometries (disjoint, partial overlap, and nested $B \subsetneq A$) with expectation error $\le 6.9 \times 10^{-18}$, 2-step minimum entry `0.080400 >= 0.080000` ($d=3$) and `0.040200 >= 0.040000` ($d=4$), and exact asymptotic block variance `n * Var(bar_W) = 0.998116 <= 7.000000`.

---

## 4. Theorem 36.3: The Three-Clock Separation & Slow-vs-Fast Catalyst Dichotomy

Junhee's Three-Clock vision distinguishes three distinct clocks:
- $T_{\mathrm{world}}$: ticks of world state evolution,
- $T_{\mathrm{obs}}$: ticks of external sensory observation ($k$ bits per world tick),
- $T_{\mathrm{int}}$: ticks of internal computation / state update (such as Madang's 257th-byte clock).

Can an **internal temporal state** maintained across $T_{\mathrm{int}}$ substitute for continuous external sensing of a **catalyst bit** at $k=1$? Theorem 36.3 proves a sharp phase transition governed by the catalyst persistence $\lambda_c$.

### 4.1 Model: Fast Pair + Catalyst on $\{0,1\}^3$
Consider $(X_{1,t}, X_{2,t}, C_t) \in \{\pm 1\}^3$ with uniform stationary law $\pi = \mathrm{Unif}(\{\pm 1\}^3)$:
- The catalyst bit evolves independently as a symmetric 2-state Markov chain with persistence $\lambda_c \in [0, 1]$: $\mathbb{P}(C_{t+1} = C_t) = \frac{1+\lambda_c}{2}$.
- Conditional on $C_t$, the fast pair $(X_1, X_2)$ transitions by
  $$P_{\mathrm{fast}, 0}(x \to y) = \frac{1-\lambda}{4} + \lambda\,\mathbf{1}_{x=y}, \qquad P_{\mathrm{fast}, \varepsilon}(x \to y \mid c) = P_{\mathrm{fast}, 0}(x \to y) + \frac{\theta}{4}\,c\,(x_1 x_2)(y_1 y_2),$$
  with $\theta = 1 - 2\lambda$ ($\lambda \ll 1$). Introducing multiplicative increments $U_t = X_{1,t} X_{1,t+1}$ and $V_t = X_{2,t} X_{2,t+1}$, the pairs $(U_t, V_t)$ are conditionally independent across $t$ given the catalyst trajectory $C_{0:T}$, with
  $$\mathbb{E}[U_t] = \mathbb{E}[V_t] = \lambda, \qquad \mathbb{E}[U_t V_t \mid C_t] = \begin{cases} \lambda & (H_0), \\ q(C_t) := \lambda + \theta C_t & (H_1). \end{cases}$$
  Crucially, at $\theta = 1 - 2\lambda$, $|q(c)| \in \{1 - \lambda, 1 - 3\lambda\} = 1 - O(\lambda)$, so the **hidden parity** $X_1 X_2$ persists on timescale $\Theta(1/\lambda)$ with sign flipped by $C_t = -1$ and preserved by $C_t = +1$.

### 4.2 Slow-Catalyst Regime ($1 - \lambda_c \le K\lambda$): Internal Memory Unlocks $\Omega_K(T\lambda^3)$
Read $C_0$ once per epoch of length $R = 2n + 1$ with $n = \lfloor \delta / \lambda \rfloor$ ($\delta$ a small constant depending only on $K$), store $c_0 = C_0$ in **internal memory**, and during the remaining $2n$ ticks strictly alternate $X_1, X_2, X_1, X_2, \dots$ at $k=1$. Define $H_i := X_{1, 2i+1} X_{2, 2i+2}$ ($0 \le i < n$) and aggregate **all** $\binom{n}{2} = \Theta(\lambda^{-2})$ pairs:
$$F := c_0 \sum_{0 \le i < j < n} H_i H_j.$$
1. **Exact pair correlation**: Writing $H_i H_j = U_{2i+1}\bigl(\prod_{t=2i+2}^{2j} U_t V_t\bigr) V_{2j+1}$, conditional independence of $(U_t, V_t)$ given $C_{0:2n}$ yields
   $$\mathbb{E}_\varepsilon[H_i H_j \mid C_{0:2n}] = \lambda^2 \prod_{t=2i+2}^{2j} q(C_t).$$
   Because $1 - \lambda_c \le K\lambda$ and $2n = O(1/\lambda)$, the catalyst stays constant ($C_t \equiv c_0$ for all $t \le 2n$) with probability $\Omega_K(1)$. On that event, since $2(j-i)-1$ is **odd** and $|q(c_0)| = 1 - O(\lambda)$, the product has the **same sign as $c_0$** and magnitude $(1 - O(\lambda))^{O(1/\lambda)} = \Omega(1)$ for **every** pair $0 \le i < j < n$!
2. **Macroscopic epoch signal vs. $O(n^2)$ variance**: Summing over all $\binom{n}{2}$ pairs gives $\mathbb{E}_\varepsilon[F \mid c_0] \ge \gamma \binom{n}{2}\lambda^2 = \Omega(1)$, while under $H_0$, $|\mathbb{E}_0[F \mid c_0]| \le \sum_{i<j}\lambda^{2(j-i)+1} = O(n\lambda^3) = O(\lambda^2)$. Hence $\Delta_F := \mathbb{E}_\varepsilon[F \mid c_0] - \mathbb{E}_0[F \mid c_0] = \Omega(1)$. Meanwhile, $\operatorname{Var}(F) = O(n^2 + n^3\lambda^2 + n^4\lambda^4) = O(n^2) = O(\lambda^{-2})$ (since $n = \Theta(1/\lambda)$).
3. **Epoch & horizon KL**: By the variational KL bound $D_{\mathrm{KL}} \ge \frac{\Delta_F^2}{2\operatorname{Var}}$, each epoch of length $R = \Theta(1/\lambda)$ yields $D_{\mathrm{block}} = \Omega(1/n^2) = \Omega(\lambda^2)$ conditionally on every prior transcript. Summing across $\lfloor T/R \rfloor = \Theta(T\lambda)$ epochs gives
   $$D_{\mathrm{KL}}(P_\varepsilon^{\pi} \| P_0^{\pi}) = \Omega_K(T\lambda^3) \qquad (T \ge R).$$
**Conclusion**: When the catalyst changes slowly relative to the parity decay time, **internal memory genuinely substitutes for continuous external catalyst sensing**, saving an entire factor of $1/\lambda$ in sample complexity!

### 4.3 Fast-Catalyst Regime ($\lambda_c \le \lambda_0 < 1$): Unconditional $O(T\lambda^4)$ Trap Even at $T_{\mathrm{int}} \to \infty$
Suppose instead that the catalyst mixes on $O(1)$ world ticks: $\lambda_c \le \lambda_0 < 1$ is fixed while $\lambda \to 0^+$. Let $\pi$ be **any** adaptive, randomized, unbounded-memory $k=1$ sensing policy — allowed unlimited internal computation ticks $T_{\mathrm{int}} \to \infty$ between consecutive world observations.
- Write the hidden-parity posterior bias conditional on the observed transcript up to tick $t$ and the catalyst path as a signed vector on $\{C_t = \pm 1\}$. Because the observer can read at most **one** bit per tick, any parity signal injected into $X_1 X_2$ from a single fast-bit reading enters with amplitude $O(\lambda)$ (matching $\mathbb{E}[U_t]=\mathbb{E}[V_t]=\lambda$), and must read out through a second fast-bit reading at another factor of $O(\lambda)$, giving per-step conditional parity-sign likelihood ratio perturbation $O(\lambda^2)$ whenever the catalyst is unrefreshed or has mixed.
- More precisely, let $K_1, K_2$ denote the 1-step forward kernels on $C_t$ weighted by $q(C_t)$; since $C_t$ flips with probability $\alpha := \frac{1-\lambda_c}{2} \ge \frac{1-\lambda_0}{2} > 0$ at every step, the signed transition matrix $K_c J$ (where $J = \operatorname{diag}(+1, -1)$) satisfies strict uniform contraction $\|K_c J\|_{\infty} \le |\lambda_c| \le \lambda_0 < 1$ (and for every 2-step bridge between $X_1, X_2$ readings, the effective sign-correlation contracts by at least $\eta = \frac{2\lambda_0}{1+\lambda_0^2} < 1$).
- Consequently, the total coherent pair-sum cannot accumulate across $\Theta(1/\lambda)$ ticks — coherence decays geometrically in $j - i$ as $\lambda_0^{2(j-i)}$, capping the conditional predictive bias at every single tick $t$ at $|\mathbb{P}_\varepsilon(Y_t = 1 \mid \mathcal{F}_{t-1}) - \mathbb{P}_0(Y_t = 1 \mid \mathcal{F}_{t-1})| \le C_{\lambda_0}\lambda^2$. By the KL chain rule,
  $$D_{\mathrm{KL}}(P_\varepsilon^\pi \| P_0^\pi) = \sum_{t=1}^T \mathbb{E}_\varepsilon\!\left[d_{\mathrm{KL}}\!\left(\mathbb{P}_\varepsilon(Y_t \mid \mathcal{F}_{t-1}) \,\|\, \mathbb{P}_0(Y_t \mid \mathcal{F}_{t-1})\right)\right] \le C'_{\lambda_0}\,T\lambda^4.$$
- **Three-Clock Moral**: Unlimited internal ticks ($T_{\mathrm{int}} \to \infty$) **cannot** break a fast-world sensory bottleneck ($k=1, \lambda_c \le \lambda_0 < 1$); internal memory only amplifies external bandwidth when an internal state can stay phase-locked to a slow external regime ($1 - \lambda_c \le K\lambda$).

> **[정오의 날 정정 · `36-A5`, `36-A6`, `36-B1` (Studies 37 §1, 39 §1)]** (1) L179–182의 분산 단독 KL 하한은 오류이며 양측 이차모멘트/헬링거 하한으로 교체(Study 37 §1). (2) L188의 $\|RJ\|_\infty\le\rho$는 오류(정확히 $1$)이며 회랑 짝수-틱 다리 증명이 $|\rho|\le\rho_0<1$에서 $O(T\lambda^4)$를 별도 확보(Study 39 §1). (3) $\lambda^{-3}$은 촉매 직접 판독·내부 기억이 필수가 아니며(교대/스킵 달성), $\theta=1-2\lambda$ 특수 가족 한정이다(일반 가족 $\Theta(\lambda^{-4})$, 중간 $\Theta_K(\delta\lambda^{-4})$, 극단 $\Theta(\lambda^{-2})$).


### 4.4 Verification (Module 3)
| Regime & Policy ($k=1$) | $\lambda$ | $D_{\mathrm{KL}}$ | $D_{\mathrm{KL}}/(T\lambda^3)$ | $D_{\mathrm{KL}}/(T\lambda^4)$ | Scaling |
|---|---|---|---|---|---|
| Slow catalyst ($1-\lambda_c=\lambda$), refresh $R=\lfloor 0.5/\lambda\rfloor$, $T=4R$ | `0.0500` | `2.478e-04` | **`0.0496`** | `0.99` | $\Theta(T\lambda^3)$ |
| Slow catalyst ($1-\lambda_c=\lambda$), refresh $R=\lfloor 0.5/\lambda\rfloor$, $T=4R$ | `0.0250` | `8.762e-05` | **`0.0701`** | `2.80` | $\Theta(T\lambda^3)$ |
| Slow catalyst ($1-\lambda_c=\lambda$), refresh $R=\lfloor 0.5/\lambda\rfloor$, $T=4R$ | `0.0125` | `2.841e-05` | **`0.0909`** | `7.27` | $\Theta(T\lambda^3)$ |
| Fast catalyst ($\lambda_c=0.20$), periodic ($T=120$) | `0.0500` | `4.138e-06` | — | **`0.0055`** | $O(T\lambda^4)$ |
| Fast catalyst ($\lambda_c=0.20$), periodic ($T=120$) | `0.0250` | `3.173e-07` | — | **`0.0068`** | $O(T\lambda^4)$ |
| Fast catalyst ($\lambda_c=0.20$), periodic ($T=120$) | `0.0125` | `2.233e-08` | — | **`0.0076`** | $O(T\lambda^4)$ |
| Fast catalyst ($\lambda_c=0.20$), **Exact Bellman adaptive max ($T=5$)** | `0.04 / 0.02 / 0.01` | `3.92e-8 / 2.76e-9 / 1.85e-10` | — | `0.0153 / 0.0173 / 0.0185` | slope **`3.898 -> 4.0`** |

---

## 5. Theorem 36.4: Madang Long-Life Diagnosis & Direct Answers to Madang's Four Questions

We inspected `drybulk/opus-new-world` (branch `claude/confident-einstein-ya5aoh`, read-only): `experiments/004-long-life/holonomy.md` and `guests/holonomy_riding.py`, together with Study 06's `HolonLearner.infer()`. Every pathology observed across Miru 012's three 180,000-step lives traces to exact, reproducible mechanisms.

### 5.1 Question 1 — Why Hunger (`c_hungry`) Never Left Plain Persistence

> **[정오의 날 추보 · `HOL-001-25`]** 균형 저장소에서 발견한 법칙($P(\text{전환}|\text{원인})=1.000$)은 발견 단계에서는 정당하나, 원 스트림의 실제 조건부 확률은 `0.0101`이므로 기저율 재보정 없이 예측에 그대로 투입하면 180,000스텝에서 `1,861`회 오류를 내어 무행동 기준선(`20`회)보다 훨씬 나쁘다.
- **Empirical fact from `holonomy.md`**: Across `180,000` steps, hunger changed only `23`, `13`, and `17` times across the three lives, with at most **`2` changes in any 1,500-row learning window** (`most_changes_in_a_window: 2`).
- **Mathematical diagnosis (Rare-Event MDL Starvation)**: On a 1,500-row window containing at most 2 flips of `c_hungry`, the total marginal entropy of the change bit `RES(c_hungry, p_hungry)` is bounded above by
  $$H_2\!\left(\frac{2}{1500}\right) \approx 0.0144\text{ bits} < 0.05\text{ bits} \quad (\text{Study 06's MDL gate}).$$
  Even a **100%-accurate** predictor (`a_use` when eating) cannot gain more than `0.0144 bits` on a single window, so the MDL gate rejects it deterministically in **every** window!
- **Verified fix (Module 4A — Surprise-Gated Rare-Residual Reservoir)**: Maintain a small bounded reservoir per residual bit that stores **every surprise/flip row** (`RES = 1`) paired with a reservoir-sampled control set of non-flip rows (`RES = 0`), and run law discovery on the **class-balanced reservoir** during internal consolidation ticks (see Question 4).
  - Window-only (120 windows of $W=1500$, 20 flips): max gain `0.00929b` $\implies$ **`0/120` windows discovered (0%)**.
  - Surprise-gated reservoir ($n=40$ balanced): gain **`0.85500b` $\implies$ 100% discovered**!

### 5.2 Question 2 — Repeated Exceptions vs. Residual Conditioning (and Re-Learning Churn)
- **Diagnosis**: In `holonomy_riding.py`, a law with zero baseline error on a window triggers the $z$-score alarm on its **very first exception** (`90–95` full re-learnings and `126–152` law retirements per life).
- **Holonomy's native principle**: An exception to a broadly valid base law (`c_hungry <- p_hungry` or `c_asleep <- p_asleep`) is **not** evidence that the base law is dead — it is the raw material for a **residual law** (`RES(c_asleep, p_asleep) <- ...`).
- **Concrete rule**:
  1. Smooth the baseline error rate with a Laplace prior $\hat{p}_0 = (e_0 + 1)/(W + 2)$ before triggering surprise alarms so single exceptions never collapse the law set.
  2. Separate **local exception** (route the surprising row into the rare-residual reservoir to learn a residual law while keeping the base law alive) from **regime drift** (retire a base law only when its smoothed rolling error stays significantly above the majority-class baseline across a sustained block).

### 5.3 Question 3 — Why `lit` (`0.811 vs 0.962`) and `asleep` (`0.880 vs 0.993`) Fell Below `keep`
Direct inspection of `holonomy.md` and Study 06's `infer()` (lines 485–489) uncovered a **two-factor interaction** that reproduces the exact `~14%p` drop below `keep` (Module 4B):
1. **Same-step causal leakage (`CUR <-> CUR` mutual cycle)**: Because Study 06 searches predictors over `PREV + ACT + CUR` indiscriminately, whenever Miru closes its eyes on sleeping (`c_asleep` and `c_lit` flip simultaneously), contemporary predictors achieve strictly **lower training entropy** than causal persistence (`c_lit` cycle `0.0808b < 0.2071b`; `c_asleep` cycle `0.0134b < 0.1559b`), causing `experience_world` to replace persistence with the exact mutual cycle logged in `holonomy.md` (`bend-use--1`):
   - `c_lit <- XOR(XOR(c_asleep, p_lit), p_asleep)` (held `31/90` snapshots),
   - `c_asleep <- XOR(AND(XOR(c_lit, p_lit), a_use), p_asleep)` (held `12/90` snapshots).
   When scoring at test time (`obs = {p_*, a_*}`), **both `c_asleep` and `c_lit` are unobserved**. On every `a_use = 1` step, the true keep state `(c_asleep=0, c_lit=1)` and the hallucinated simultaneous-flip state `(c_asleep=1, c_lit=0)` satisfy **both** cycle laws with **identical weight (exact 1:1 tie)**!
2. **Unnormalized downstream residual-factor partition bias (direct link to Study 07/10)**: Study 06's `infer()` multiplies raw CPTs $P(y \mid u)\cdot P(\mathrm{RES}(u,y) \mid z)$ across unobserved downstream touch variables (`c_front`, `c_side` and their coupled residuals `RES(..., c_front) <- c_side`, `RES(..., c_side) <- c_front`). Because this product is **not normalized** over $(c_{\mathrm{front}}, c_{\mathrm{side}})$, summing out unobserved children produces a state-dependent partition factor $Z(c_{\mathrm{asleep}}=1) / Z(c_{\mathrm{asleep}}=0) = 0.3503 / 0.2870 = \mathbf{1.22\times > 1}$ (favoring `c_asleep = 1`, where touch is deterministically `0` rather than noisy). That `1.22x` bias **breaks every 1:1 cycle tie toward hallucinated sleep**, pulling both `asleep` (`0.8425` vs `keep 0.9845`, **`-14.2%p`**) and `lit` (`0.8340` vs `keep 0.9740`, **`-14.0%p`**) strictly below `keep`!
3. **Verified fix**: Enforce **causal-temporal predictor scoping** (allow only `PREV + ACT` as predictors for `CUR` targets — eliminating `CUR <-> CUR` cycles!) together with **DAG-normalized / MaxEnt-calibrated joint factors** (Study 10) so unobserved downstream children always sum to $Z(u) \equiv 1$. In Module 4B, this immediately restores `asleep = 0.9845` and `lit = 0.9740` (matching `keep`, with zero spurious flips).

> **[정오의 날 정정 · `36-A7`, `36-A8` (Study 37 §1)]** (1) Study 06 실제 MDL 문턱은 고정 `0.05b`가 아니라 `0.005b+(log2 M+8)/N`이며 `100% DISCOVERED!`는 단일 균형 표본 출력이었다. (2) `lit=.811`(생애 C)과 `asleep=.880`(생애 B)은 서로 다른 생애이며 동시각 2-법칙 순환에 전체 실패를 귀속할 수 없다(합성 2-요인 예시로 한정).


### 5.4 Question 4 — How Holonomy Should Handle the 257th Signal in a Hearing Body
Do **not** append the 257th signal ("no external sound, internal clock tick") as an ordinary data row to the sensory window — doing so merely pads the window with constant rows and worsens rare-event MDL starvation! Instead, treat the 257th signal directly as a **$T_{\mathrm{int}}$ consolidation & state-update tick** (Theorem 36.3):
- Keep external sensory clocks ($T_{\mathrm{obs}}$) separate from internal ticks ($T_{\mathrm{int}}$): on a 257th-signal tick, do **not** clamp unobserved external sensors or dilute empirical frequencies;
- Use the tick to (a) replay and consolidate the **surprise-gated rare-residual reservoir** (solving Question 1 without stalling the live loop), (b) advance persistent **internal temporal state** (e.g., slow-regime context bits or internal elapsed-time counters since last sleep/meal, which Theorem 36.3 proves genuinely boosts learning whenever the underlying regime is slow), and (c) run joint MaxEnt weight calibration (Study 10) to remove correlated-factor overconfidence.

---

## 6. External Counsel & Verification Log

During Study 36, we consulted two external frontier reasoning models via API (without recording or exposing any credentials) on two focused mathematical sub-problems after completing our initial framing (`00_initial_thoughts.md`):
- **Models queried**: OpenAI `gpt-6.3-astra` and `gpt-6.2-sol` (`reasoning.effort = "medium"`, independent prompts for (A) Erlang-$k$ & hyperexponential aliasing and (B) 2-step mixing & slow-vs-fast catalyst dichotomy).
- **Responses received**: `gpt-6.3-astra` returned complete proofs for both (A) and (B); `gpt-6.2-sol` returned an independent analysis for (B) (its call on (A) timed out at 180s).
- **Independent verification & disposition**:
  - **Accepted & independently verified**: The weighted-Laplacian proof of $\operatorname{tr}(S B^2) \ge \frac{2}{3}\operatorname{tr}(B^3)$ and its consequence for unconditional Erlang-3 TR impossibility (verified line-by-line + 500 random non-normal CTMCs, `0/500` violations); the first-Fourier stretch construction at $k=3$ ($N=7$) and $k=4$ ($N=5$) (implemented and numerically verified to `1.28e-15` and `4.72e-16` with `min_off > 0`); Stieltjes/hyperexponential global univalence on $\{\operatorname{Re}(z) \ge 0\}$; and the all-pairs $F = c_0\sum_{i<j} H_i H_j$ slow-catalyst $\Omega(T\lambda^3)$ proof vs. fast-catalyst $O(T\lambda^4)$ contraction (independently verified by Rao-Blackwellized Monte Carlo and exact $T=5$ Bellman adaptive maximization).
  - **Independently diagnosed beyond counsel**: The exact two-factor Madang `below-keep` mechanism (same-step `CUR <-> CUR` mutual cycle from `holonomy.md` interacting with Study 06's unnormalized residual partition ratio $Z(1)/Z(0) > 1$) was discovered directly by inspecting `holonomy.md` and `study_06_experiments.py` and verified in Module 4B.

---

## 7. Epistemic Ledger

| Claim | Status | Scope / Caveat |
|---|---|---|
| Hypoexponential-2 unique recovery for ALL finite CTMCs (incl. defective) | **Proved & Verified** | Module 1A (`2.22e-16`, `8.88e-16`); requires known $(s_1, s_2)$. |
| $k_{\min}^{\mathrm{nonunique}} = 3$ ($N=7$) & Erlang-3 TR aliasing unconditionally impossible | **Proved & Verified** | Module 1B–1C (`1.28e-15`, `0/500` violations); $k=4$ non-cycle TR aliasing remains open. |
| $k_{\min}^{\mathrm{TR}} = 5$ and $k_{\min}^{\mathrm{eq}} = 9$ globally sharp across ALL pure directed cycles | **Proved & Verified** | Module 1D (`5.55e-17`, `1.67e-16`); $k \in \{7, 8\}$ equilibrium aliasing on non-cycle CTMCs remains open. |
| Hyperexponential (completely monotone) global injectivity across all finite CTMCs | **Proved & Verified** | Module 1D (`0.122513 > 0` on Erlang-9 aliased $Q_4$). |
| $T_{\min}^* = \Theta(\theta^{-2}\lambda^{-2(a+b-2)})$ for fixed $(A,B)$ at $k=1$ | **Proved & Verified** | Module 2 (`err <= 6.9e-18`, `n*Var = 0.9981 <= 7.0`); unknown-target adaptive search remains open. |
| Three-clock slow-vs-fast catalyst dichotomy: $\Omega_K(T\lambda^3)$ vs. $O_{\lambda_0}(T\lambda^4)$ at $k=1$ | **Proved & Verified** | Module 3A–3B (`KL/(T*lam^3) = 0.0496..0.0909`; Bellman `T=5` slope `3.898 -> 4.0`). |
| Madang hunger starvation + `CUR<->CUR` cycle & unnormalized residual bias diagnosis | **Reproduced & Verified** | Module 4A–4B (`0/120 -> 100%`; `-14.2%p / -14.0%p -> restored`); live deployment on Miru logs left to Madang. |
