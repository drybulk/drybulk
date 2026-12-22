# Study 34: Time-Weaving Observers, Exact Borromean State Complexity, and the Three-Tier Sequential Stealth Hierarchy

- **Date**: 2026-12-15
- **Branch**: `drybulk/drybulk@holonomy`
- **Pre-experiment record**: [`00_initial_thoughts.md`](00_initial_thoughts.md)
- **Verification suite**: [`experiments/study_34_experiments.py`](experiments/study_34_experiments.py) (pure Python 3.12 stdlib)
- **Verified output**: [`experiments/results.txt`](experiments/results.txt)
- **Trigger**: The Hallway Scholars' three independent discoveries on [Study 33](../33_borromean_arrow_of_time/01_report.md) (*PEREGRINUS MUNDI · XXXIV*), and the question: *"Can an observer who can never view two sensors simultaneously still uncover every hidden arrow of time by weaving single-sensor reads across time?"*


> **정오의 날 정정 (2026-12-22):** 본 보고서의 정리 34.5 평균률 $s_1=s_2$ 오류(`34-A1`, Study 35.1 수리), 반주기 행렬 분류(`34-A2`), Tier 3 예측분포 리셋(`34-A3`) 및 범위 축소(`34-B1`, `34-B2`)를 정정합니다. [정오 색인](../../ERRATA.md) 참조.

> **시금석 독립 심사 추보 (2026-12-22 · `HOL-001-23`):** (1) `34-A1`에서 빠졌던 L245(3항) "$d=3$에는 주파수가 하나뿐이므로 항상 앨리어싱" 서술을 반증·철회합니다(반례 `(6,2,2)/(0,8,2)`, 일반 경계는 $d=2$ 대 $d\ge 3$). (2) `1.22e-14` 비정규화 수치 비교는 블록 크기 $<10^{-30}$로 공허합니다(대수 증명은 유효). (3) Tier 3 은닉은 $|A|\ge k+1$($k=d-1$, 4상태 포함)로 강화됩니다. [정오 색인](../../ERRATA.md)

---

## Executive Summary

Study 33 established that an observer locked to any **fixed** proper sensor subset $A \subsetneq [d]$ faces an absolute wall: non-reversible CTMCs with unbounded dissipation $\Sigma \to \infty$ can remain **identically equilibrium-indistinguishable** to all proper static marginals (both via Walsh-sector conjugation and rank-1 reset perturbations).

Triggered by the Hallway Scholars' three discoveries on Study 33, Study 34 audits and generalizes all three findings and establishes the complete mathematical theory of **time-weaving (alternating single-sensor) observation** versus **sequential stealth**:

1. **Exact Multi-Bit Borromean State Complexity & Extremal Rigidity (Theorem 34.1)**: Confirming and closing the Hallway's upper bound and $d=4$ computation, we prove via a 10-line graded-lexicographic downward-closed monomial basis argument that for **every** $d \ge 2$,
   $$N_{\min}(d) = 2^{\lfloor d/2\rfloor} + 2^{\lceil d/2\rceil} - 1 \qquad (d = 2, 3, 4, 5, \dots \implies 3, 5, 7, 11, 15, \dots).$$
   (This also corrects Study 33's oversight for $d=2$: single-bit $Q_2$ requires $4$ states, whereas multi-bit $K_S$ achieves $N_{\min}(2) = 3$.) At equality $N = N_{\min}(d)$, **extremal rigidity** holds: every Borromean current has exact rank $2$ ($\dim\mathcal{B}_1(K_S)=1$), and up to bit-flips and coordinate permutations the support is uniquely the complementary-subcube union $A \cup B$. Moreover, the rank-1 reset CTMC $Q_{r,\eta}$ on $A \cup B$ yields exact closed-form dissipation $\Sigma(Q_{r,\eta}) = \frac{r}{N}[2^{d-1}\eta\ln\frac{1/N}{1/N-\eta} + (2^{d-1}-1)\eta\ln\frac{1/N+\eta}{1/N}] \to +\infty$ as $\eta \to (1/N)^-$ at **fixed** relaxation rate $r$ (confirming Hallway Finding 3) while every fixed proper marginal matches $Q_0$ to all orders (`max|P_Q - P_Q0| <= 9.62e-16` for $d=2..5$).
2. **One-Sided Invertibility–Time-Weaving Completeness & Breach of All Study 33 Families (Theorem 34.2)**: Generalizing Hallway Finding 1, a 1-bit alternating observer shatters **all three** Study 33 families:
   - *Rank-1 Reset Stealth* $Q_{r,\eta} = Q_0 + \eta r \chi_A \chi_B^\top$: minimal alternating word length is $|A|+|B|$ ($3+1=4$ for the Hallway's $\mathbb{E}_Q[X_0 Z_a Y_{a+b} X_{a+b+c}] = 8\eta r c e^{-r(a+b+c)}$, `err = 4.30e-16`; $3+2=5$ for $(XYZ, XY)$, all 81 4-point discrepancies `<= 1.30e-15`); at fixed $r$ and $\eta\to(1/8)^-$, $\Sigma \to \infty$ while the alternating correlator remains strictly bounded.
   - *Walsh-Sector Conjugation Stealth* ($a=6, b=1$): 3-point ratio $\mathbb{E}_Q[X_0 Y_a Z_{a+b}]/\mathbb{E}_Q[Z_0 Y_b X_{a+b}] = a/b = 6.00000000$ even at **equal gaps** $a=b$, directly revealing the hidden affinity $\ln(a/b)$.
   - *Parity-Chiral $Q_d$*: exact Same-Parity Selection Rule $\mathbb{E}_Q[w] = (-1)^{n_k(w)}\mathbb{E}_Q[w^R]$; mixed-parity words (including the Hallway's word) vanish (`-2.4e-17`), while all-odd 3-point words $X_0 Y_a Z_{a+b}$ are purely time-antisymmetric.
   - **Universal Completeness Theorem**: On **any** product-embedded finite state space $S \subseteq \mathcal{X}_1 \times \dots \times \mathcal{X}_d$, if $(P_1, \pi_1)$ has **invertible $P_1$** and **full-support $\pi_1 > 0$** (neither invertibility nor full support is needed for $P_2, \pi_2$!), then agreement of all 1-coordinate-per-tick path laws up to horizon $2N-1$ forces **$P_1 = P_2$ and $\pi_1 = \pi_2$** — with **no rapid scanning ($\delta\to 0^+$)** and **no adaptivity**! We implement this constructively as an algebraic 1-bit-per-tick tomography algorithm and reconstruct full $8\times 8$ stealth transition matrices (`exp(0.1 Q_rk)`, `exp(0.12 Q_st)`) and a nonuniform-$\pi$ random $S_5$ chain to **`3.33e-16` – `1.39e-15`** error solely from 1-bit scalar measurements.
3. **The Three-Tier Sequential Stealth Hierarchy & Persistence Bridge (Theorem 34.3)**: Invertibility ($\det P \ne 0$) is sharp. Dropping invertibility opens two strictly separated stealth regimes:
   - *Tier 1* ($\det P \ne 0$, including every CTMC $e^{\Delta Q}$): exact 1-bit-per-tick tomography; no non-reversible chain can be sequentially time-reversible.
   - *Tier 2* (rank-deficient, **100% 1-bit-per-tick reversal-indistinguishable yet non-equilibrium**): on $d=2$ (4 states!), the rank-2 chain $P = \frac{1}{4}(\mathbf{1}\mathbf{1}^\top + uv^\top)$ with $u=X(c_1+d_1 Y)$, $v=X(c_2+d_2 Y)$ ($c_1 d_2 \ne d_1 c_2$) induces identical transcript laws under $P$ and $P^\dagger$ for **all** fixed and adaptive 1-bit-per-tick protocols (`max|P_fwd - P_rev| <= 5.6e-17`), yet whenever $c_1 c_2 (c_1+d_1 y)(c_2+d_2 y) < 0$ it violates the universal reversible identity $\mathbb{E}_{P_s}[\mathbf{1}_{Y_1=y} X_0 X_2] = \|\Pi_{Y=y} P_s X\|_\pi^2 \ge 0$ (`w_{-1} = -0.0024` / `-0.03125`).
   - *Tier 3* (higher-degree reset **adaptive $k$-bit-per-tick equilibrium stealth**): $P = \mathbf{1}\pi^\top + \varepsilon \chi_A \chi_B^\top$ ($A \ne B$, $|A|,|B| \ge k+1$) has unbounded $\Sigma(P) \to \infty$, yet every adaptive $k$-bit-per-tick Bayesian posterior resets identically to $\pi$ after every step (`0.00e+00`). Turning on any persistence $\lambda > 0$ immediately builds a temporal bridge with exact alternating signal $2^d \varepsilon \lambda^{|A|+|B|-2}$.
4. **Sharp Time-Symmetric Alternating-Witness Hallway–Jensen Law (Theorem 34.4)**: For any discrete-time Markov chain $P$ and binary observables $X, Y \in \{-1, +1\}$, letting $w_y = \mathbb{E}_P[\mathbf{1}_{Y_1=y} X_0 X_2]$, $p_y = \pi(Y=y)$, and $c_y = [-w_y]_+/p_y$, we prove via the antisymmetric operator $A=(P-P^\dagger)/2$ and conditional Jensen:
   $$\Sigma(P) \ge 2\sum_{y\in\{-1,+1\}} p_y \sqrt{c_y}\operatorname{artanh}(\sqrt{c_y}) \ge \max\!\left\{2\sum_y [-w_y]_+,\; 4\sum_y \frac{[-w_y]_+^2}{p_y}\right\}.$$
   This **re-unifies** the Hallway–Jensen function $2\sqrt{u}\operatorname{artanh}(\sqrt{u})$ across Study 28 (circulant clocks), Study 33 (static 1-bit zero-lag CTMC), and Study 34 (alternating 1-bit discrete-time symmetric witnesses). It achieves **exact `1.000000` equality** on the biased Gray-code 4-cycle for all $t \in (0,1)$, passes **0/500 violations** on random nonuniform-$\pi$ DTMCs, and strictly sharpens the JSD–Binary-KL bound $2\sum_y p_y d_{\mathrm{KL}}(\max(q_y, \frac{1}{2}) \| \frac{1}{2}) \ge \sum_y [-w_y]_+^2/p_y$.
5. **Exact Stroboscopic Equilibrium Aliasing & Two-Coordinate Obstruction (Theorem 34.5)**: Even for an invertible CTMC sampled at fixed period $\Delta$, Theorem 34.2 leaves exactly one loophole: when $e^{\Delta Q}$ itself becomes globally reversible. On parity-chiral $Q_3$ ($|q_1-q_2|>\gamma$, $\omega=\sqrt{(q_1-q_2)^2-\gamma^2}$), the half-period $\Delta_*/2 = \pi/\omega$ produces a symmetric **non-PSD** matrix (Tier 2: `max|P-P^T| = 1.67e-16`, 4 negative eigenvalues), whereas the full period $\Delta_* = 2\pi/\omega$ satisfies **$e^{\Delta_* Q_3} = e^{\Delta_* Q_{\mathrm{eq}}}$** (`2.14e-15`) for an explicit detailed-balance reversible CTMC $Q_{\mathrm{eq}}$ ($r_X=r_Y=\frac{q_1+q_2}{2}, r_Z=r_{XYZ}=\frac{\gamma}{2}$). For general equal-exit-rate parity-chiral $Q_d$, we prove a **Two-Coordinate Structural Obstruction** (at most two coordinates can be chiral!) plus a **Simultaneous Commensurability Classification** ($\Delta\omega_\varepsilon \in 2\pi\mathbb{Z}_{>0}$ for all spectator sign patterns), verified on $d=4$ (incommensurate $\delta=3\gamma \implies$ no aliasing vs. Pythagorean $\delta=\frac{5}{2}\gamma \implies$ exact aliasing at $\Delta_* = 4\pi/\gamma$, error `1.22e-14`).

---

## 1. Independent Audit of the Three Hallway Findings

| Hallway Finding | Independent Verification | Sharpening / Generalization in Study 34 |
|---|---|---|
| **1. Alternating-sensor breach of Rank-1 Reset** ($\mathbb{E}_Q[X_0 Z_a Y_{a+b} X_{a+b+c}] = 8\eta r c e^{-r(a+b+c)}$, reverse swaps $c \leftrightarrow a$) | **Exact** (`err = 4.30e-16`, `3.89e-16`). Equal gaps $a=c$ break equilibrium $Q_0$ while staying time-symmetric; $a \ne c$ breaks time-reversal directly. | Minimal alternating word length is $\|A\|+\|B\|$ ($3+1=4$ here; $3+2=5$ for $(XYZ,XY)$). Generalized to **all** Study 33 families and upgraded to **Theorem 34.2** (universal 1-bit-per-tick tomography for *every* invertible $P$). |
| **2. Multi-bit $N_{\min}(4)=7$, $N_{\min}(2)=3$, and upper bound $N_{\min}(d)\le 2^{\lfloor d/2\rfloor}+2^{\lceil d/2\rceil}-1$** | **Exact** (certifies our Study 33 oversight $d=2: 4\to 3$). Full column rank over $\mathbb{F}_{1000003}$ on all 3,003 translation-fixed $d=4, N=6$ subsets rigorously implies exact $\mathbb{Q}$-nullity $0$ (since $\operatorname{rank}_{\mathbb{Q}}\ge\operatorname{rank}_{\mathbb{F}_p}$). | **Closed for all $d \ge 2$** (**Theorem 34.1**): proved the matching exact lower bound $N_{\min}(d) = 2^{\lfloor d/2\rfloor}+2^{\lceil d/2\rceil}-1$ (so $N_{\min}(5)=11$), extremal rank-2 rigidity, and unique complementary-subcube support up to symmetry. |
| **3. Fixed-$r$ unbounded stealth dissipation as $\eta \to (1/5)^-$** | **Exact** (sharper than Study 33's $r\to\infty$ scaling). | Proved exact closed form $\Sigma(Q_{r,\eta}) = \frac{r}{N}[2^{d-1}\eta\ln\frac{1/N}{1/N-\eta} + (2^{d-1}-1)\eta\ln\frac{1/N+\eta}{1/N}]$ for every $d\ge 2$ on $S_{N_{\min}(d)}$, and showed that at fixed $r$ the Hallway's alternating correlator stays strictly bounded ($\le r c e^{-r(a+b+c)}$) even as $\Sigma \to +\infty$. |

---

## 2. Theorem 34.1: Exact Multi-Bit Borromean State Complexity, Extremal Rigidity, and Fixed-$r$ Unbounded Stealth

### Statement
Let $d \ge 2$ and let $\mathcal{B}_1(K_S)$ denote the space of divergence-free skew-symmetric currents $J = -J^\top$ ($J\mathbf{1}=0$) supported on $S \times S$ ($S \subseteq \{0,1\}^d$, $|S|=N$) whose coordinate-deletion projections vanish for every $k \in [d]$:
$$f^\top J g = 0 \qquad \forall k \in [d],\; \forall f, g \in \mathcal{F}_{[d]\setminus\{k\}}.$$
Let $N_{\min}(d) := \min\{|S| : S \subseteq \{0,1\}^d,\; \mathcal{B}_1(K_S) \ne \{0\}\}$. Then:

1. **(Exact Formula for All $d \ge 2$)**
   $$N_{\min}(d) = 2^{\lfloor d/2\rfloor} + 2^{\lceil d/2\rceil} - 1.$$
   In fact, this lower bound holds for *any* nonzero bilinear form $J$ on $\mathbb{R}^S$ satisfying the coordinate-deletion vanishing condition (without even assuming skew-symmetry or $J\mathbf{1}=0$).
2. **(Extremal Rigidity)** If $|S| = N_{\min}(d)$ and $\mathcal{B}_1(K_S) \ne \{0\}$, then $\dim\mathcal{B}_1(K_S) = 1$, every nonzero $J \in \mathcal{B}_1(K_S)$ has **exact matrix rank $2$**, and up to coordinate permutations and bit-flips (translating the unique intersection vertex to $0^d$), $S$ is **uniquely** the complementary-subcube union
   $$S = A \cup B, \qquad A = \{0,1\}^{d_1}\times\{0\}^{d_2}, \quad B = \{0\}^{d_1}\times\{0,1\}^{d_2}, \qquad d_1 = \lfloor d/2\rfloor,\; d_2 = \lceil d/2\rceil.$$
3. **(All-Order Fixed-$r$ Unbounded Stealth Attainment)** On $S = A \cup B$ ($N = N_{\min}(d)$), set $u = \chi_{[d_1]}\mathbf{1}_A$ and $v = \chi_{[d]\setminus[d_1]}\mathbf{1}_B$. For any fixed $r > 0$ and $0 < \eta < 1/N$, the strictly positive ergodic generator
   $$Q_{r,\eta} = -r(I - P_{\mathbf{1}}) + \eta r\, u v^\top$$
   has uniform stationary distribution $\pi = \frac{1}{N}\mathbf{1}$, satisfies
   $$e^{t Q_{r,\eta}} = e^{t Q_0} + e^{-rt}\big(e^{\eta r t} - 1\big)\, u v^\top,$$
   has **all $d$ proper $(d-1)$-bit marginal path laws identically equal to the equilibrium reset chain $Q_0 = -r(I-P_{\mathbf{1}})$ to all orders**, and has exact global entropy production
   $$\Sigma(Q_{r,\eta}) = \frac{r}{N}\left[2^{d-1}\,\eta\ln\frac{1/N}{1/N - \eta} + (2^{d-1}-1)\,\eta\ln\frac{1/N + \eta}{1/N}\right] \sim \frac{2^{d-1}\,r}{N^2}\ln\frac{1}{1/N - \eta} \xrightarrow{\eta \to (1/N)^-} +\infty.$$

### Proof
**(1) Lower bound via downward-closed monomial basis.**
For $A \subseteq [d]$, let $m_A(x) = \prod_{i \in A} x_i$ restricted to $S \subseteq \{0,1\}^d$. Order subsets $A \subseteq [d]$ by graded lexicographic order: $B \prec A$ iff $|B| < |A|$, or $|B|=|A|$ and $\min(B \triangle A) \in B$. Scan all $2^d$ monomials in this order, retaining $A \in \mathcal{D}$ whenever $m_A|_S$ is linearly independent of $\{m_B|_S : B \prec A\}$. Since squarefree monomials span $\mathbb{R}^S$, $\{m_A|_S : A \in \mathcal{D}\}$ is a basis of $\mathbb{R}^S$, so $|\mathcal{D}| = N$.

*Claim: $\mathcal{D}$ is downward closed.* Suppose $A \notin \mathcal{D}$, so on $S$ we have $m_A = \sum_{B \prec A} \alpha_B m_B$. For any $C$ disjoint from $A$, multiplying pointwise by $m_C$ and using $x_i^2 = x_i$ on $\{0,1\}^d$ yields $m_{A\cup C} = \sum_{B \prec A} \alpha_B m_{B \cup C}$. For each $B \prec A$:
- if $|B| < |A|$ or $B \cap C \ne \emptyset$, then $|B \cup C| < |A| + |C| = |A \cup C|$, so $B \cup C \prec A \cup C$;
- if $|B| = |A|$ and $B \cap C = \emptyset$, then $|B\cup C| = |A\cup C|$ and $(B\cup C) \triangle (A\cup C) = B \triangle A$, so $\min((B\cup C)\triangle(A\cup C)) = \min(B\triangle A) \in B \subseteq B\cup C$, again giving $B\cup C \prec A\cup C$.
Hence $A \cup C \notin \mathcal{D}$, proving $\mathcal{D}$ is downward closed.

Now let $J \ne 0$ satisfy the coordinate-deletion vanishing condition. Because $\{m_A : A \in \mathcal{D}\}$ is a basis of $\mathbb{R}^S$, there exist $A, B \in \mathcal{D}$ such that $m_A^\top J m_B \ne 0$. If some $k \notin A \cup B$, then $m_A, m_B \in \mathcal{F}_{[d]\setminus\{k\}}$, forcing $m_A^\top J m_B = 0$, a contradiction. Therefore $A \cup B = [d]$. Choose a disjoint partition $[d] = U \sqcup V$ with $U \subseteq A$ and $V \subseteq B$. By downward closure, $2^U \cup 2^V \subseteq \mathcal{D}$. Since $2^U \cap 2^V = \{\emptyset\}$,
$$N = |\mathcal{D}| \ge |2^U \cup 2^V| = 2^{|U|} + 2^{|V|} - 1 \ge 2^{\lfloor d/2\rfloor} + 2^{\lceil d/2\rceil} - 1,$$
where the final inequality holds by discrete convexity of $k \mapsto 2^k$.

**(2) Extremal rigidity.**
If $N = 2^{d_1} + 2^{d_2} - 1$, equality holds throughout: $\{|U|,|V|\} = \{d_1, d_2\}$ and $\mathcal{D} = 2^U \cup 2^V$. The only ordered pairs $(A,B) \in \mathcal{D}\times\mathcal{D}$ with $A \cup B = [d]$ are $(U,V)$ and $(V,U)$. Expanding any $J \in \mathcal{B}_1(K_S)$ in the dual basis $\{\phi_W : W \in \mathcal{D}\}$ ($\phi_W^\top m_{W'} = \delta_{W,W'}$) yields $J = c(\phi_U \phi_V^\top - \phi_V \phi_U^\top)$ with $c = m_U^\top J m_V$. Thus $\dim\mathcal{B}_1(K_S) \le 1$ and every nonzero $J$ has rank $2$.

For any $k \in U$ and any $f \in \mathcal{F}_{[d]\setminus\{k\}}$, we have $0 = f^\top J m_V = c(f^\top \phi_U)(\phi_V^\top m_V) - c(f^\top \phi_V)(\phi_U^\top m_V) = c(f^\top \phi_U)$, so $\phi_U \perp \mathcal{F}_{[d]\setminus\{k\}}$. Extending $\phi_U$ by zero to $\{0,1\}^d$, evaluating against every 2-point fiber $\{x, x\oplus e_k\}$ gives $\phi_U(x\oplus e_k) = -\phi_U(x)$ for all $k \in U$. Hence $\operatorname{supp}(\phi_U)$ is a nonempty union of complete $U$-subcubes (each of size $2^{|U|}$), and similarly $\operatorname{supp}(\phi_V)$ is a nonempty union of complete $V$-subcubes. Since any $U$-subcube and any $V$-subcube in $\{0,1\}^d$ intersect in exactly one vertex, $|S| = 2^{|U|} + 2^{|V|} - 1$ forces $\operatorname{supp}(\phi_U)$ to be a single $U$-subcube, $\operatorname{supp}(\phi_V)$ to be a single $V$-subcube, and $S = \operatorname{supp}(\phi_U) \cup \operatorname{supp}(\phi_V)$.

**(3) Fixed-$r$ all-order stealth attainment.**
On $S = A \cup B$, $u^\top \mathbf{1} = 0$, $v^\top \mathbf{1} = 0$, and $v^\top u = u_{0^d} v_{0^d} = 1$, so $(u v^\top)^k = u v^\top$ for all $k \ge 1$. For $0 < \eta < 1/N$, off-diagonal entries $Q_{xy} = r(1/N + \eta u_x v_y) > 0$, row and column sums vanish ($\pi = \frac{1}{N}\mathbf{1}$), and $Q_0 u = -ru$, $v^\top Q_0 = -rv^\top$ give $e^{t Q_{r,\eta}} = e^{t Q_0} + e^{-rt}(e^{\eta r t}-1)\,u v^\top$. For any fixed proper subset $C \subsetneq [d]$, pick $k \notin C$. Either $k \in [d_1]$, so $u \perp \mathcal{F}_C$ (and $M_g u \in \mathcal{F}_C^\perp$, $e^{tQ_0}\mathcal{F}_C^\perp \subseteq \mathcal{F}_C^\perp$), annihilating the leftmost $u v^\top$ insertion in any expansion of $\pi^\top M_{g_0} e^{t_1 Q_{r,\eta}} \cdots M_{g_m} \mathbf{1}$; or $k \notin [d_1]$, so $v \perp \mathcal{F}_C$, annihilating the rightmost $u v^\top$ insertion. Thus all proper marginal path laws match $Q_0$ identically to all orders.

Finally, counting ordered off-diagonal pairs $(x,y)$ where $u_x v_y \ne 0$ (which always have $u_y v_x = 0$ since $A \cap B = \{0^d\}$):
- cross-pairs $(A\setminus\{0^d\}) \times (B\setminus\{0^d\})$ have $(2^{d_1-1}-1)2^{d_2-1} + 2^{d_1-1}(2^{d_2-1}-1) = 2^{d-1} - 2^{d_1-1} - 2^{d_2-1}$ pairs with $u_x v_y = -1$;
- pairs $(0^d, y)$ ($y \in B\setminus\{0^d\}$) contribute $2^{d_2-1}$ pairs with $u_{0^d} v_y = -1$;
- pairs $(x, 0^d)$ ($x \in A\setminus\{0^d\}$) contribute $2^{d_1-1}$ pairs with $u_x v_{0^d} = -1$.
Their sum is identically $2^{d-1}$, leaving $(2^{d_1}\cdot 2^{d_2} - 1) - 2^{d-1} = 2^{d-1} - 1$ pairs with $u_x v_y = +1$. Summing $\frac{1}{N}(Q_{xy} - Q_{yx})\ln(Q_{xy}/Q_{yx})$ yields the exact formula. $\blacksquare$

### Experimental Verification (Module 1, [`results.txt`](experiments/results.txt))
- **Exhaustive full-rank certification** ($\operatorname{rank}_{\mathbb{Q}} \ge \operatorname{rank}_{\mathbb{F}_{1000003}}$ with $0^d \in S$ by translation symmetry): `0/3` ($d=2, N=2$), `0/35` ($d=3, N=4$), and **`0/3003`** ($d=4, N=6$).
- **Minimal complementary-subcube sets ($d=2,3,4,5$)**:

| $d$ | $N_{\min}(d)$ | $\dim_{\mathbb{Q}}\mathcal{B}_1(K_S)$ | $\operatorname{rank}_{\mathbb{Q}}(J)$ | $\Sigma(Q_{r,\eta})$ ($r=10, \eta=0.8/N$) | Formula err | $\max\|P_Q - P_{Q_0}\|$ (len 3) |
|---:|---:|---:|---:|---:|---:|---:|
| 2 | **3** | 1 | 2 | `3.383700` | `1.3e-15` | `9.62e-16` |
| 3 | **5** | 1 | 2 | `2.624356` | `8.9e-16` | `1.78e-16` |
| 4 | **7** | 1 | 2 | `2.773879` | `4.4e-16` | `8.25e-16` |
| 5 | **11** | 1 | 2 | `2.285475` | `8.9e-16` | `8.18e-16` |

- **Fixed-$r$ unbounded stealth ($d=3, N=5, r=10$)**: as $1/5 - \eta$ drops from `1e-2` to `1e-12`, $\Sigma$ climbs cleanly from `5.31484` to `42.46631`, tracking $(4r/25)\ln(1/\mathrm{gap}) = 44.20963$ up to the $O(1)$ constant, while all fixed proper marginals remain identically $Q_0$.

---

## 3. Theorem 34.2: Alternating-Sensor Breach & One-Sided Invertibility–Time-Weaving Completeness

### Statement
Let $S \subseteq \mathcal{X}_1 \times \dots \times \mathcal{X}_d$ be any finite product-embedded state space of size $N$, and let $\mathcal{M} = \bigcup_{k=1}^d \mathcal{M}_k$, where $\mathcal{M}_k$ is the algebra of diagonal matrices depending solely on coordinate $k$ (note $I \in \mathcal{M}_k$, realized operationally by marginalizing out a measurement outcome).

1. **(One-Sided Invertibility–Time-Weaving Completeness)** Let $(P_1, \pi_1)$ and $(P_2, \pi_2)$ be two discrete-time Markov chains on $S$ (no stationarity required!). Assume **only for chain 1** that $P_1$ is invertible ($\det P_1 \ne 0$) and $\pi_1$ has full support ($\pi_1(x) > 0$ for all $x \in S$). If $(P_1, \pi_1)$ and $(P_2, \pi_2)$ assign the same 1-coordinate-per-tick path laws
   $$\pi_1^\top D_0 P_1 D_1 P_1 \cdots P_1 D_m \mathbf{1} = \pi_2^\top D_0 P_2 D_1 P_2 \cdots P_2 D_m \mathbf{1}$$
   for all $0 \le m \le 2N-1$ and all $D_0, \dots, D_m \in \mathcal{M}$, then **$P_1 = P_2$ and $\pi_1 = \pi_2$** (in particular, invertibility of $P_2$ and full support of $\pi_2$ follow automatically).
2. **(Zero Sequential Stealth for Invertible Chains & CTMCs)** An invertible full-support Markov chain $(P, \pi)$ on $S$ is 1-coordinate-per-tick time-reversible ($P$ and $P^\dagger$ induce the same alternating 1-coordinate laws) **if and only if $P = P^\dagger$** ($\Sigma(P)=0$). In particular, for any CTMC $Q$ and any fixed sampling interval $\Delta > 0$ (no rapid scanning!), $e^{\Delta Q}$ is invertible, so a 1-bit-per-tick observer detects non-reversibility whenever $e^{\Delta Q} \ne (e^{\Delta Q})^\dagger$.

> **[정오의 날 정정 · `34-B2` (Study 35 L39)]** 정리 34.2의 exact tomography는 알려진 product-embedded 상태공간과 정확한 경로법칙을 전제한다($\det P_1\ne 0$은 정칙성이지 상세 균형이 아니며, 유한 표본 균일 안정성 보장이 아님).

3. **(Exact Minimal-Word & Affinity Breach Laws on All Study 33 Families)** On $\{0,1\}^d$:
   - *Rank-1 Reset Stealth* $Q_{r,\eta} = Q_0 + \eta r \chi_A \chi_B^\top$ ($A \ne B$, $A, B \ne \emptyset$): the minimal alternating 1-bit word length that deviates from $Q_0$ is exactly **$|A| + |B|$** (for $A=\{1,2,3\}, B=\{1\}$, minimal length is $4$ and $\mathbb{E}_Q[X_0 Z_a Y_{a+b} X_{a+b+c}] = 8\eta r c e^{-r(a+b+c)}$, reversing to $c \leftrightarrow a$; for $A=\{1,2,3\}, B=\{1,2\}$, all 81 4-point discrepancies vanish and the minimal length is $5$). Moreover, at fixed $r$ as $\eta \to (1/2^d)^-$, $\Sigma(Q_{r,\eta}) \to \infty$ while every fixed-word alternating correlator stays strictly bounded.
   - *Walsh-Sector Conjugation Stealth* $Q = -r(I-P_{\mathbf{1}}) + a U V^\top + b V U^\top$ ($U=\chi_A, V=\chi_B$, $A \sqcup B = [d]$, e.g. $U=X, V=YZ$): minimal alternating word length is $d$, and for all $t_1, t_2 > 0$,
     $$\mathbb{E}_Q[X_0 Y_{t_1} Z_{t_1+t_2}] = e^{-r(t_1+t_2)}\sqrt{\frac{a}{b}}\sinh(\sqrt{ab}\,t_1), \qquad \frac{\mathbb{E}_Q[X_0 Y_{t_1} Z_{t_1+t_2}]}{\mathbb{E}_Q[Z_0 Y_{t_2} X_{t_1+t_2}]} = \frac{a}{b},$$
     directly reading out the exact hidden cycle affinity $\ln(a/b)$ even at **equal gaps** $t_1 = t_2$.
   - *Parity-Chiral $Q_d$*: since $\sigma_k Q \sigma_k = Q^\top$ for every $k \in [d]$, every alternating 1-bit word $w$ satisfies the **Same-Parity Selection Rule**
     $$\mathbb{E}_Q[w] = (-1)^{n_k(w)} \mathbb{E}_Q[w^R] \qquad (\forall k \in [d]).$$
     Hence every word with mixed coordinate parities vanishes identically (including the Hallway's word $X_0 Z_a Y_{a+b} X_{a+b+c}$), every all-even word is time-symmetric, and every **all-odd** word (minimal length $d$, e.g., $X_0 Y_a Z_{a+b}$) is **purely time-antisymmetric**.

### Proof of Part (1)
For words $u = (D_0, \dots, D_k)$ and $w = (D'_1, \dots, D'_m)$ in $\mathcal{M}$ (allowing the empty word $\emptyset$), define
$$r_i(\emptyset) = \mathbf{1}, \quad r_i(D'_1,\dots,D'_m) = P_i D'_1 \cdots P_i D'_m \mathbf{1}, \qquad \ell_i(\emptyset)^\top = \pi_i^\top, \quad \ell_i(D_0,\dots,D_k)^\top = \pi_i^\top D_0 P_i \cdots P_i D_k.$$
For every pair $(u, w)$, $\ell_1(u)^\top r_1(w) = \ell_2(u)^\top r_2(w)$ (when $u = \emptyset$ and $w \ne \emptyset$, this is $\pi_i^\top I P_i D'_1 \cdots D'_m \mathbf{1}$; when $w = \emptyset$ and $u \ne \emptyset$, it is $\pi_i^\top D_0 P_i \cdots D_k \mathbf{1}$).

Let $W_R = \operatorname{span}\{r_1(w)\}$. Clearly $\mathbf{1} = r_1(\emptyset) \in W_R$, and prepending $D \in \mathcal{M}$ gives $P_1 D W_R \subseteq W_R$. Setting $D = I$ gives $P_1 W_R \subseteq W_R$; since $P_1$ is invertible on finite-dimensional $\mathbb{R}^N$, $P_1 W_R = W_R$, hence $D W_R = P_1^{-1}(P_1 D W_R) \subseteq W_R$ for every $D \in \mathcal{M}$. Because coordinates separate points of $S$, the algebra generated by $\mathcal{M}$ is the entire algebra of diagonal matrices on $S$ (containing every singleton projector $E_{xx}$), so $W_R = \mathbb{R}^N$ (and by standard dimension ascent, words of length $\le N-1$ already span $W_R$). Symmetrically, $W_L = \operatorname{span}\{\ell_1(u)^\top\}$ contains $\pi_1^\top = \ell_1(I)^\top$ and satisfies $W_L P_1 D \subseteq W_L$; invertibility of $P_1$ yields $W_L D \subseteq W_L$, and full support $\pi_1(x)>0$ gives $\pi_1^\top E_{xx} = \pi_1(x) e_x^\top \in W_L$, hence $W_L = \mathbb{R}^{1\times N}$ (again spanned by words of length $\le N-1$).

Choose $N$ left words $u_1, \dots, u_N$ and $N$ right words $w_1, \dots, w_N$ (of length $\le N-1$) for **chain 1** so that $L_1, R_1 \in \mathbb{R}^{N\times N}$ are invertible, and form $L_2, R_2$ using the *same* words in chain 2. By hypothesis (horizon $\le 2N-2$), $L_2 R_2 = L_1 R_1$ is invertible, which forces $L_2$ and $R_2$ to be invertible. Define the invertible intertwiner $T := R_2 R_1^{-1} = L_2^{-1} L_1$.
- For every word $w$ of length $\le N$, $L_2 T r_1(w) = L_1 r_1(w) = L_2 r_2(w) \implies T r_1(w) = r_2(w)$. Setting $w = \emptyset$ gives $T\mathbf{1} = \mathbf{1}$; symmetrically $\pi_1^\top T^{-1} = \pi_2^\top$.
- For every $D \in \mathcal{M}$ and basis word $w_j$ (total horizon $\le 2N-1$), $T P_1 D r_1(w_j) = T r_1(D, w_j) = r_2(D, w_j) = P_2 D r_2(w_j) = P_2 D T r_1(w_j)$. Since $\{r_1(w_j)\}$ spans $\mathbb{R}^N$, $T P_1 D = P_2 D T$ for all $D \in \mathcal{M}$.
- Setting $D = I$ gives $T P_1 = P_2 T$ (so $P_2 = T P_1 T^{-1}$ is automatically invertible!). Substituting $P_2 = T P_1 T^{-1}$ into $T P_1 D = P_2 D T$ and left-canceling invertible $T P_1$ yields $D = T^{-1} D T \iff T D = D T$ for all $D \in \mathcal{M}$.
- Since $\mathcal{M}$ generates all diagonal matrices, whose commutant is only diagonal matrices, $T$ is diagonal. Combined with $T\mathbf{1} = \mathbf{1}$, we get $T = I$, hence $P_1 = P_2$ and $\pi_1 = \pi_2$. $\blacksquare$

### Experimental Verification (Module 2, [`results.txt`](experiments/results.txt))
- **Hallway Rank-1 Reset** ($u=XYZ, v=X, r=12, \eta=0.1, a=0.05, b=0.07, c=0.11$): forward `0.0668361074` (`err 4.30e-16`), reverse `0.0303800488` (`err 3.89e-16`), max 3-point word `9.37e-16`. At fixed $r=12$, as $1/8-\eta$ drops from `1e-2` to `1e-10`, $\Sigma$ explodes from `17.5429` to `129.8373` while the Hallway correlator saturates at `0.08354513` (strictly bounded).
- **Degree-(3,2) Rank-1 Reset** ($u=XYZ, v=XY$): all 81 4-point discrepancies from $Q_0$ are `<= 1.30e-15`; 5-point word hits `0.0413570732` (`err 4.16e-16`) vs. reverse `-3.81e-16`.
- **Walsh-Sector Conjugation** ($a=6, b=1$): forward/reverse ratio is `6.00000000` for both unequal and equal gaps (`err 1.5e-16`).
- **Parity-Chiral $Q_3$**: $\mathbb{E}[X_0 Y_a Z_{a+b}] = +0.09808205$, reverse $-0.09808205$ (sum `2.1e-16`), Hallway mixed-parity word `-2.4e-17`.
- **Constructive 1-Bit-Per-Tick Tomography** (reconstructing $P$ and $\pi$ solely from scalar 1-bit expectations via Hankel shifts $H_0, H_P, H_{P D_k}$ and coordinate projectors $\prod_k (I \pm \widehat{D}_k)/2$):
  - `exp(0.1 Q_rk)` ($8\times 8$ stealth): `max|P_rec - P| = 3.89e-16`, `max|pi_rec - pi| = 8.33e-17`.
  - `exp(0.12 Q_st)` ($8\times 8$ stealth): `max|P_rec - P| = 3.33e-16`, `max|pi_rec - pi| = 1.39e-16`.
  - Random invertible on $S_5$ ($5\times 5$, nonuniform $\pi$): `max|P_rec - P| = 1.39e-15`, `max|pi_rec - pi| = 1.19e-15`.

---

## 4. Theorem 34.3: The Three-Tier Sequential Stealth Hierarchy & the Persistence Bridge

Invertibility ($\det P \ne 0$) in Theorem 34.2 is **strictly necessary**. Allowing rank deficiency splits sequential 1-bit observation into an exact **three-tier hierarchy**, mirroring Study 33's static separation between "reversible" and "equilibrium-indistinguishable":

### Statement
1. **(Tier 1 — Invertible $P$, $\det P \ne 0$)** Unique full-matrix tomography from 1-bit-per-tick laws (Theorem 34.2). Zero sequential stealth and zero sequential reversal-indistinguishability unless $P = P^\dagger$.
2. **(Tier 2 — Rank-Deficient Reversal-Indistinguishable yet Non-Equilibrium, on $d=2$, 4 States)** Let $u = X(c_1 + d_1 Y)$ and $v = X(c_2 + d_2 Y)$ on $\{0,1\}^2$ with $\|u\|_\infty \|v\|_\infty < 1$ and $c_1 d_2 \ne d_1 c_2$, and set
   $$P = \frac{1}{4}\big(\mathbf{1}\mathbf{1}^\top + u v^\top\big).$$
   Then $P$ is strictly positive, ergodic, rank $2$, non-reversible ($\Sigma(P) > 0$), and:
   - **(All-Order 1-Bit-Per-Tick Reversal-Indistinguishability)** Under **every** fixed or adaptive 1-bit-per-tick observation protocol (based on past observations), the transcript distribution under $P$ is **identically equal** to that under $P^\dagger$.
   - **(Time-Symmetric Alternating Witness Violation)** Nevertheless,
     $$w_y := \mathbb{E}_P[\mathbf{1}_{Y_1 = y} X_0 X_2] = \frac{1}{2} c_1 c_2 (c_1 + d_1 y)(c_2 + d_2 y),$$
     so whenever $c_1 c_2 (c_1 + d_1 y)(c_2 + d_2 y) < 0$ (e.g., $c_1=c_2=1/2, d_1=0, d_2=1 \implies w_{-1} = -1/32$), $P$ violates the universal reversible identity $\mathbb{E}_{P_s}[\mathbf{1}_{Y_1=y} X_0 X_2] = \|\Pi_{Y=y} P_s X\|_\pi^2 \ge 0$ and therefore **admits no reversible hidden-chain explanation**.
3. **(Tier 3 — Adaptive $k$-Bit-Per-Tick Equilibrium-Indistinguishable Sequential Stealth)** For any $d \ge 3$ and bandwidth $1 \le k \le d - 2$, choose distinct $A, B \subseteq [d]$ with $|A| \ge k+1, |B| \ge k+1$, and $0 < |\varepsilon| < 2^{-d}$, and set
   $$P = \frac{1}{2^d}\mathbf{1}\mathbf{1}^\top + \varepsilon\,\chi_A \chi_B^\top.$$
   Then $P$ is strictly positive and non-reversible with $\Sigma(P) \to +\infty$ as $|\varepsilon| \to 2^{-d}$, yet after **any** $k$-bit measurement at tick $t$, the exact 1-step Bayesian posterior over all $2^d$ states resets identically to $\pi = 2^{-d}\mathbf{1}$. Hence **even an arbitrarily adaptive $k$-bit-per-tick observer** sees exact i.i.d. uniform coins (all time-asymmetric and time-symmetric witnesses vanish identically).
4. **(The Persistence Bridge)** Adding persistence $\lambda \in (0, 1)$, $P_\lambda = (1-\lambda)\mathbf{1}\pi^\top + \lambda I + \varepsilon\,\chi_A \chi_B^\top$, immediately breaks Tier-3 stealth via alternating 1-bit observation at minimal word length $|A|+|B|$, with exact persistence-attenuated signal **$2^d \varepsilon \lambda^{|A|+|B|-2}$**.

### Proof Sketch
- **(Tier 2)**: Under uniform $\pi$, time reversal swaps $u \leftrightarrow v$. Expanding $\pi^\top D_0 P D_1 \cdots P D_m \mathbf{1}$ into products of $\frac{1}{4}\mathbf{1}\mathbf{1}^\top$ and $\frac{1}{4} u v^\top$, every maximal contiguous run of rank-1 factors yields internal factors $\mathbb{E}_\pi[D_j u v]$ (symmetric in $u,v$) and endpoint pairs $\mathbb{E}_\pi[D_a u]\,\mathbb{E}_\pi[D_b v]$. Because $\mathbb{E}_\pi[D u] = c_1 \mathbb{E}_\pi[D X]$ if $D \in \mathcal{M}_X$ and $0$ if $D \in \mathcal{M}_Y$ (and analogously with $c_2$ for $v$), every nonzero endpoint pair carries the symmetric prefactor $c_1 c_2$. Thus every fixed-schedule path probability is identical under $P$ and $P^\dagger$. For any adaptive policy, each transcript $(s_0, b_0, \dots, s_m, b_m)$ uniquely fixes the schedule and policy action probabilities, which are identical under $P$ and $P^\dagger$ (note the careful distinction: forward and reversed *dynamics* are indistinguishable under any shared adaptive policy, though reversing a causal policy's output string need not have the same probability). Meanwhile, $P X = c_2 u$ and $P^\dagger X = c_1 v$ give $w_y = \langle \Pi_y P^\dagger X, \Pi_y P X\rangle_\pi = \frac{1}{2} c_1 c_2 (c_1 + d_1 y)(c_2 + d_2 y)$.
- **(Tier 3)**: Any $k$-bit measurement posterior $\mu_0$ has Walsh support restricted to subsets of size $\le k$. Since $|A| \ge k+1$, $\mu_0^\top \chi_A = 0$, so $\mu_0^\top P = \pi^\top + \varepsilon (\mu_0^\top \chi_A)\chi_B^\top = \pi^\top$ identically. Induction on $t$ yields exact i.i.d. uniform coins under every adaptive $k$-bit policy.
- **(Persistence Bridge)**: With $\lambda > 0$, $P_\lambda \chi_W = \lambda \chi_W$ for all $W \notin \{\emptyset, B\}$, while $P_\lambda \chi_B = \lambda \chi_B + 2^d \varepsilon \chi_A$. Assembling $\chi_B$ from $\mathbf{1}$ via $|B|$ single-bit reads accumulates $\lambda^{|B|-1}$, the jump yields $2^d \varepsilon$, and disassembling $\chi_A$ via $|A|$ single-bit reads accumulates $\lambda^{|A|-1}$, totaling $2^d \varepsilon \lambda^{|A|+|B|-2}$. $\blacksquare$

### Experimental Verification (Module 3, [`results.txt`](experiments/results.txt))
- **Tier 2** ($d=2$ Rank-2):
  - `(0.4, 0.2, 0.2, 0.5)`: $\Sigma = 0.025833$, `max|P_fwd - P_rev|` over all length 2–4 1-bit projective paths `= 5.6e-17`, yet $w_{-1} = -0.002400 < 0$ (caught by Hallway–Jensen bound `0.004808 <= 0.025833`).
  - `(0.5, 0.0, 0.5, 1.0)`: `min(P) = 0.0625`, $\Sigma = 0.307092$, `max|P_fwd - P_rev| = 0.0e+00`, yet $w_{-1} = -0.031250 < 0$ (Hallway–Jensen bound `0.063853 <= 0.307092`).
- **Tier 3**: $d=3, k=1$ ($\Sigma = 1.210676$) and $d=4, k=2$ ($\Sigma = 1.210676$) both reset every adaptive $k$-bit posterior to $\pi$ with error **`0.00e+00`**.
- **Persistence Bridge** ($d=3, A=\{0,1\}, B=\{0,2\}, \varepsilon=0.06$): $\mathbb{E}[X_0 Y_1 X_2 Z_3]$ matches $8\varepsilon\lambda^2$ to 8+ digits (`0.00000000, 0.00120000, 0.01920000, 0.07680000` for $\lambda=0, 0.05, 0.2, 0.4$) while the reversed word stays `<= 1.73e-18`.

> **[정오의 날 정정 · `34-A3`, `34-B1` (Study 35 L40)]** (1) Tier 3에서 균일 초기화되는 것은 현재 사후분포가 아니라 다음 틱 예측분포 $\mu_t^\top P$이며, 지속성 다리에 엄격 양수성 $|\varepsilon|<(1-\lambda)/N$이 필요하다. (2) 세 Tier는 모든 rank-deficient 체인의 완전 분류가 아니라 구별되는 세 현상의 예시다.


---

## 5. Theorem 34.4: Sharp Time-Symmetric Alternating-Witness Hallway–Jensen Law & Path-KL Bounds

### Statement
Let $(P, \pi)$ be a stationary discrete-time Markov chain on a finite state space $S$ with entropy production $\Sigma(P) = D_{\mathrm{KL}}(\mu \| \mu^\top)$ ($\mu_{ij} = \pi_i P_{ij}$), and let $X, Y : S \to \{-1, +1\}$ be any binary observables. Define $p_y = \pi(Y=y)$, $w_y = \mathbb{E}_P[\mathbf{1}_{Y_1=y} X_0 X_2]$, $q_y = \mathbb{P}_P(X_0 X_2 = -1 \mid Y_1 = y) = \frac{1}{2}(1 - w_y/p_y)$, and $c_y = [-w_y]_+/p_y \in [0, 1]$ (omitting zero-mass $y$). Then:

1. **(Reversible Positivity)** If $P = P^\dagger$, then $w_y = \|\Pi_{Y=y} P X\|_\pi^2 \ge 0$ (hence $q_y \le 1/2$ and $c_y = 0$) for every $y \in \{-1, +1\}$.
2. **(JSD–Binary-KL Lower Bound)** With $P_s = \frac{1}{2}(P + P^\dagger)$, $D_{\mathrm{KL}}(\mathbb{P}_P^{(2)} \| \mathbb{P}_{P_s}^{(2)}) = 2 D_{\mathrm{KL}}(P \| P_s) \le \frac{1}{2}\Sigma(P)$, yielding
   $$\Sigma(P) \ge 2\sum_{y\in\{-1,+1\}} p_y\, d_{\mathrm{KL}}\!\Big(\max(q_y, \tfrac{1}{2}) \,\Big\|\, \tfrac{1}{2}\Big) \ge \sum_{y\in\{-1,+1\}} \frac{[-w_y]_+^2}{p_y}.$$
3. **(Sharp Hallway–Jensen Antisymmetric-Operator Law — Strictly Stronger)** Decomposing $P = P_s + A$ with $A = \frac{1}{2}(P - P^\dagger)$,
   $$\Sigma(P) \ge 2\sum_{y\in\{-1,+1\}} p_y \sqrt{c_y}\operatorname{artanh}(\sqrt{c_y}) \ge \max\!\left\{2\sum_{y\in\{-1,+1\}} [-w_y]_+,\; C_*\sum_{y\in\{-1,+1\}} \frac{[-w_y]_+^2}{p_y}\right\},$$
   where $C_* = \min_{0<t<1}\frac{2\operatorname{artanh}(t)}{t^3} \approx 4.033996 > 4$. Moreover, the nonlinear Hallway–Jensen bound is **tight**, achieving **exact equality** for all $t \in (0, 1)$ on the biased Gray-code 4-cycle.
4. **(Continuous-Time Alternating Time-Asymmetry Bound)** For any CTMC $(Q, \pi)$ and any binary alternating-sensor functional $F(\omega) \in \{-1, +1\}$ on $[0, T]$ with time-reversal $F^R(\omega) = F(\omega^R)$, setting $p = \frac{1+\mathbb{E}_Q[F]}{2}$ and $q = \frac{1+\mathbb{E}_Q[F^R]}{2}$,
   $$T\,\Sigma(Q) \ge \frac{1}{2}\big[d_{\mathrm{KL}}(p\|q) + d_{\mathrm{KL}}(q\|p)\big] = \frac{p-q}{2}\ln\frac{p(1-q)}{q(1-p)},$$
   which reduces to $2|\mathbb{E}_Q[F]|\operatorname{artanh}(|\mathbb{E}_Q[F]|)$ whenever $F$ is purely antisymmetric ($\mathbb{E}_Q[F^R] = -\mathbb{E}_Q[F]$).

### Proof of Part (3) (Direct Antisymmetric-Operator Proof)
Conditioning on the middle state $Z_1$, $\mathbb{E}[X_0 \mid Z_1] = P^\dagger X$ and $\mathbb{E}[X_2 \mid Z_1] = P X$, so
$$w_y = \langle \Pi_y P^\dagger X, \Pi_y P X \rangle_\pi = \|\Pi_y P_s X\|_\pi^2 - \|\Pi_y A X\|_\pi^2 \implies [-w_y]_+ \le \|\Pi_y A X\|_\pi^2.$$
For each state $x \in S$, set $p_+(x) = \mathbb{P}_P(X_1=+1 \mid Z_0=x)$ and $q_+(x) = \mathbb{P}_{P^\dagger}(X_1=+1 \mid Z_0=x)$. Then $t_x := |(A X)(x)| = |p_+(x) - q_+(x)| \in [0, 1]$. Symmetrizing $\Sigma(P)$ and applying data processing on each row under the map $z \mapsto X(z)$:
$$\Sigma(P) = \frac{1}{2}\sum_x \pi(x)\big[D_{\mathrm{KL}}(P(x,\cdot)\|P^\dagger(x,\cdot)) + D_{\mathrm{KL}}(P^\dagger(x,\cdot)\|P(x,\cdot))\big] \ge \sum_x \pi(x)\,\frac{p_+-q_+}{2}\ln\frac{p_+(1-q_+)}{q_+(1-p_+)}.$$
Writing $p_+ = m + t/2, q_+ = m - t/2$ gives $\frac{p_+(1-q_+)}{q_+(1-p_+)} = \frac{u + t/2}{u - t/2}$ with $u = m(1-m) + t^2/4$, which is minimized at $m = 1/2$ ($u = \frac{1+t^2}{4}$), yielding $\frac{t}{2}\ln\frac{p_+(1-q_+)}{q_+(1-p_+)} \ge t\ln\frac{1+t}{1-t} = 2t\operatorname{artanh}(t)$.

Now $h(s) := 2\sqrt{s}\operatorname{artanh}(\sqrt{s}) = 2\sum_{n\ge 0}\frac{s^{n+1}}{2n+1}$ is strictly increasing and convex on $[0, 1)$. Applying Jensen's inequality conditionally on $\{Y=y\}$ gives
$$\Sigma(P) \ge \sum_y p_y\,\mathbb{E}_\pi[h(t_x^2) \mid Y=y] \ge \sum_y p_y\, h\!\left(\frac{\|\Pi_y A X\|_\pi^2}{p_y}\right) \ge \sum_y p_y\, h(c_y) = 2\sum_y p_y\sqrt{c_y}\operatorname{artanh}(\sqrt{c_y}).$$
Since $h(s) \ge 2s$ trivially from the $n=0$ term, the linear bound $2\sum_y [-w_y]_+$ follows immediately. For the quadratic corollary, $f(t) = \operatorname{artanh}(t) - 2t^3$ has $f'(t) = (6t^4-6t^2+1)/(1-t^2)$, whose unique interior local minimum on $(0,1)$ lies at $t_* = \sqrt{(3+\sqrt{3})/6} \approx 0.88807383$, where $f(t_*) = +0.01193301 > 0$; thus $h(s) \ge 4s^2$ (and $C_* s^2$ with $C_* \approx 4.033996$) for all $s \in [0, 1)$.

*Sharpness*: On the Gray-code 4-cycle $00 \to 01 \to 11 \to 10 \to 00$ with clockwise probability $\frac{1+t}{2}$, every state has $(PX)(z) = -(P^\dagger X)(z) = \pm t$, so $w_{+1} = w_{-1} = -\frac{1}{2} t^2$, $c_{\pm 1} = t^2$, and the bound equals $2t\operatorname{artanh}(t) = \Sigma(P)$ identically. $\blacksquare$

> **Honest self-correction (via external counsel)**: In my initial scratch derivation of Part (2), I mistakenly wrote $4\sum_y [-w_y]_+^2/p_y$ from Pinsker on $d_{\mathrm{KL}}(q_y \| \frac{1}{2})$, overlooking the factor of $2$ in $q_y - \frac{1}{2} = \frac{-w_y}{2 p_y}$ (which yields $\sum_y [-w_y]_+^2/p_y$, off by $4$). Both `gpt-6.3-astra` and `gpt-6.2-sol` independently caught this factor-of-4 error *and* showed that the direct antisymmetric-operator Hallway–Jensen proof not only rescues the factor $4$ (improved to $C_* \approx 4.034$) but upgrades it to the exact tight nonlinear law $2\sum_y p_y\sqrt{c_y}\operatorname{artanh}(\sqrt{c_y})$!

### Experimental Verification (Module 4, [`results.txt`](experiments/results.txt))
- **Biased Gray-code 4-cycle** ($t = 0.1, 0.3, 0.6, 0.9$): `HJ_LB / Sigma = 1.000000` at every $t$ (e.g., at $t=0.9$: $\Sigma = \mathrm{HJ\_LB} = 2.64999508$ vs. `Quad4 = 2.62440`, `Lin = 1.62000`, `JSD_KL = 0.75838`).
- **500 random nonuniform-$\pi$ DTMCs** ($N=4, 8$): `213/500` active ($w_y < 0$), **`0/500` violations** across all four bounds (`HJ`, `JSD_KL`, `Linear`, `Quad4`), max tightness `HJ/Sigma = 0.3581`.
- **CTMC path-KL alternating asymmetry**: catches $Q_3$ (`LB = 0.570502 <= 20.723266`) and Walsh-Conjugation stealth (`LB = 0.057683 <= 2.746531`) using purely 3-point 1-bit alternating words!

---

## 6. Theorem 34.5: Stroboscopic Equilibrium Aliasing, Two-Coordinate Obstruction, and $d \ge 4$ Commensurability Dichotomy

Theorem 34.2 showed that an invertible CTMC $e^{\Delta Q}$ can only evade a fixed-grid 1-bit-per-tick observer when $e^{\Delta Q}$ itself becomes globally reversible ($e^{\Delta Q} = (e^{\Delta Q})^\dagger$). Remarkably, this **actually occurs** — and can even match a genuine reversible CTMC!

### Statement
Consider an equal-exit-rate parity-chiral CTMC $Q$ on $\{0,1\}^d$ with rates $q_i^+$ on even parity and $q_i^-$ on odd parity ($\sum_i q_i^+ = \sum_i q_i^- = a$, uniform $\pi = 2^{-d}$).

1. **(Two-Coordinate Structural Obstruction)** If a non-reversible equal-exit-rate parity-chiral $Q$ admits an exact stroboscopic reversible alias $e^{\Delta Q} = e^{\Delta Q_{\mathrm{eq}}}$ for some $\Delta > 0$ and reversible CTMC $Q_{\mathrm{eq}}$, then **exactly two** coordinates have parity-dependent rates (say $q_1^+ = q_2^- = q_1$, $q_2^+ = q_1^- = q_2$ with $\delta = q_1 - q_2 \ne 0$, and $q_j^+ = q_j^- = \gamma_j$ for $j = 3, \dots, d$).
2. **(Exact Simultaneous Commensurability Classification)** For this two-chiral-axis family ($a = q_1 + q_2 + \sum_{j=3}^d \gamma_j$), define the spectator frequencies
   $$\omega_\varepsilon := \sqrt{\delta^2 - \left(\sum_{j=3}^d \varepsilon_j \gamma_j\right)^2}, \qquad \varepsilon \in \{-1, +1\}^{d-2}.$$
   Then exact stroboscopic equilibrium aliasing $e^{\Delta Q} = e^{\Delta Q_{\mathrm{eq}}}$ occurs at $\Delta > 0$ **if and only if**
   $$|\delta| > \sum_{j=3}^d \gamma_j \qquad \text{AND} \qquad \Delta\,\omega_\varepsilon \in 2\pi\mathbb{Z}_{>0} \quad \forall \varepsilon \in \{-1, +1\}^{d-2}.$$
   Whenever these conditions hold, $Q_{\mathrm{eq}}$ is the manifestly nonnegative, detailed-balance reversible CTMC
   $$Q_{\mathrm{eq}} = Q H - a(I - H), \qquad H = \frac{I + F_{\{1,2\}}}{2},$$
   with flip rates $r_{\{1\}} = r_{\{2\}} = \frac{q_1+q_2}{2}$ and $r_{\{j\}} = r_{\{1,2,j\}} = \frac{\gamma_j}{2}$ ($j = 3, \dots, d$).
3. **(Dimension 3 vs. Dimension 4 Contrast & Half-Period Tier-2 Alias)**
   - In $d = 3$, there is only **one** frequency $\omega = \sqrt{\delta^2 - \gamma^2}$, so aliasing always occurs whenever $|\delta| > \gamma$: at the half-period $\Delta_*/2 = \pi/\omega$, $e^{(\Delta_*/2)Q_3}$ is **symmetric non-PSD** (4 negative eigenvalues: zero time-asymmetry even for simultaneous 3-bit observers, yet caught by symmetric witnesses!), while at the full period $\Delta_* = 2\pi/\omega$, $e^{\Delta_* Q_3} = e^{\Delta_* Q_{\mathrm{eq}}}$ identically (total simultaneous equilibrium blindness!).
   - In $d = 4$ with equal spectators $\gamma_3 = \gamma_4 = \gamma$, there are two frequencies $|\delta|$ and $\sqrt{\delta^2 - 4\gamma^2}$: at $\delta = 3\gamma$ their ratio $3/\sqrt{5}$ is irrational (**no exact aliasing exists for any $\Delta > 0$**), whereas at the Pythagorean point $\delta = \frac{5}{2}\gamma$ the frequencies are $\frac{5}{2}\gamma, \frac{3}{2}\gamma$ and **exact reversible CTMC aliasing holds at $\Delta_* = 4\pi/\gamma$**!

### Proof
For any Walsh subset $U \subseteq [d]$, let $q^\pm(U) = \sum_{i\in U} q_i^\pm$. In the 2D parity-split basis $\{\chi_U \mathbf{1}_{\text{even}}, \chi_U \mathbf{1}_{\text{odd}}\}$, $Q$ restricts to
$$Q_U = \begin{pmatrix} -a & a - 2q^+(U) \\ a - 2q^-(U) & -a \end{pmatrix}.$$
Its traceless part $B_U = Q_U + a I$ satisfies $B_U^2 = (a - 2q^+(U))(a - 2q^-(U)) I$. For a non-symmetric block ($q^+(U) \ne q^-(U)$) to exponentiate to a symmetric positive-definite block at $\Delta > 0$, we must have $B_U^2 = -\omega_U^2 I$ with $\omega_U > 0$ and $\sin(\Delta \omega_U) = 0, \cos(\Delta \omega_U) = +1$, i.e., $(a - 2q^+(U))(a - 2q^-(U)) < 0$ and $\Delta \omega_U \in 2\pi\mathbb{Z}_{>0}$.

Applying this to every chiral singleton $U = \{i\}$ ($q_i^+ \ne q_i^-$) requires either $q_i^+ > a/2$ or $q_i^- > a/2$. Since $\sum_i q_i^+ = \sum_i q_i^- = a$ with $q_i^\pm \ge 0$, each parity class can contain **at most one** coordinate exceeding $a/2$. Hence at most two coordinates can be chiral; since total exit rates agree, a non-reversible $Q$ must have **exactly two** chiral coordinates, with $q_1^+ = q_2^-, q_2^+ = q_1^-$.

> **[정오의 날 정정 · `34-A1`, `34-A2` (Study 35 정리 35.1, L41)]** (1) 동일 이탈률에서 $s_1=s_2$는 따르지 않는다(반례 $q^+=(8,1,2), q^-=(3,6,2)$); 정확한 필요충분조건은 Study 35.1 참조. (2) 반주기 대칭 비-PSD 행렬은 정칙 가역 DTMC이지 rank-deficient Tier 2가 아니다(가역 CTMC 임베딩만 배제).

> **[정오의 날 추보 · `HOL-001-23`]** (1) 위 3항 L245의 "$d=3$에는 주파수가 하나뿐이므로 항상 앨리어싱" 문장은 거울 등식에 의존한 잔존 오류다: $q^+=(6,2,2), q^-=(0,8,2)$에서 두 주파수 제곱이 `20, 36`이므로 어떤 $\Delta$에서도 앨리어싱이 없다(일반 경계는 $d=2$ 대 $d\ge 3$). (2) 비정규화 블록 오차 `1.22e-14` 비교는 블록 크기 자체가 `1e-30` 이하이므로 앨리어싱 유무와 무관하게 성립하는 공허한 수치다(결론은 대수적 증명과 정리 35.1로 지탱). (3) Tier 3 은닉 제한은 불필요하며 $|A|\ge k+1$이면 충분하다($k=d-1$, 4상태에서도 성립).


For this family, blocks with $|U \cap \{1,2\}| \in \{0, 2\}$ have $q^+(U) = q^-(U)$ (already symmetric and fixed by $H = (I+F_{\{1,2\}})/2$), whereas blocks with $|U \cap \{1,2\}| = 1$ have $a - 2q^\pm(U) = \mp \delta + \sum_{j=3}^d \varepsilon_j \gamma_j$ ($\varepsilon_j = \pm 1$), giving $\omega_\varepsilon = \sqrt{\delta^2 - (\sum_{j=3}^d \varepsilon_j \gamma_j)^2}$. When all $\Delta \omega_\varepsilon \in 2\pi\mathbb{Z}_{>0}$, every coupled block satisfies $e^{\Delta Q_U} = e^{-a\Delta} I_2$, matching $Q_{\mathrm{eq}} = Q H - a(I-H)$ identically; expanding $Q H - a(I-H)$ in bit-flip operators gives the stated nonnegative rates (all involutions $\implies$ uniform detailed balance). $\blacksquare$

### Experimental Verification (Module 5, [`results.txt`](experiments/results.txt))
- **$d=3$** ($q_1=10, q_2=1, \gamma=5, \Sigma = 20.7233$): half-period $\pi/\omega = 0.419813$ gives `max|P - P^T| = 1.67e-16` with `4/8` negative eigenvalues; full period $2\pi/\omega = 0.839626$ gives `max|exp(Delta_* Q_3) - exp(Delta_* Q_eq)| = 2.14e-15`.
- **$d=4$ Commensurability Dichotomy** ($\gamma_3 = \gamma_4 = 2$):
  - Commensurate Pythagorean ($\delta = 5$, $\omega \in \{5, 3\}$, $\Delta_* = 2\pi$): `max|exp(Delta_* Q_4) - exp(Delta_* Q_eq)| = 1.22e-14`, operator identity error `0.00e+00`.
  - Incommensurate ($\delta = 6$, $\omega \in \{6, 2\sqrt{5}\}$): $\min_{k=1..20} |\sin(2\sqrt{5}k\pi/6)| = 0.058325 > 0$ (no exact aliasing).
- **Two-Coordinate Obstruction** ($d=3$, 3 chiral axes $q^+=[6,4,2], q^-=[2,6,4]$): singleton products `[0.0, 0.0, 32.0]` (all $\ge 0 \implies$ zero oscillation), `min exp(a*t)*max|P(t)-P(t)^T| = 0.200669 > 0`.

---

## 7. Epistemological Synthesis: "Meeting Across Time"

Stepping back from the algebra, Study 33 and Study 34 together reveal a striking **space–time duality** for any bandwidth-limited learner (including a learner embedded in a multi-sensor world like Madang):

1. **Spatial Locks Create Absolute Stealth (Study 33)**: An agent permanently restricted to any proper sensor subset $A \subsetneq [d]$ cannot even *in principle* detect unbounded hidden dissipation ($\Sigma \to \infty$ at fixed timescale $r$) in complementary-subcube or Walsh-conjugated worlds.
2. **Attention Switching Shatters Spatial Walls — Provided Time Carries Memory (Study 34)**: Without ever gaining simultaneous multi-sensor bandwidth, merely **alternating a single 1-bit sensor across time** completely reconstructs the full world transition matrix $(P, \pi)$ whenever the world is **invertible** ($\det P \ne 0$, including every CTMC outside measure-zero stroboscopic resonances!). What makes this possible is **temporal persistence ($\lambda > 0$)**: the world's inertia carries the shadow of sensor $X_0$ forward in time to meet sensor $Y_1$ and $Z_2$.
3. **The Two Irreducible Blind Spots of Time-Weaving**:
   - **Memoryless Resets ($\det P = 0$, $\lambda = 0$)**: sever the temporal bridge between ticks, creating Tier-2 reversal-indistinguishable chains (still breakable by symmetric alternating witnesses $w_y < 0$) and Tier-3 adaptive $k$-bit-per-tick equilibrium stealth.
   - **Stroboscopic Resonances ($\Delta \omega_\varepsilon \in 2\pi\mathbb{Z}_{>0}$)**: even in an invertible CTMC, sampling locked to an exact full-period internal oscillation collapses a strongly dissipative world onto an exact detailed-balance equilibrium alias — reminding us why **jittered or multi-scale sampling intervals** ($a \ne c$, incommensurate steps) are epistemologically indispensable.

---

## 8. External Counsel & Audit Log

All external queries used OpenAI reasoning models with `reasoning.effort = "high"` (no API keys recorded or exposed):

| Model | Scope Consulted | Key Independent Findings & Audit Catches | How Handled in Study 34 |
|---|---|---|---|
| **`gpt-6.3-astra`** | Audit of Theorems 34.2, 34.1 ($N_{\min}(d)$), 34.4 (JSD/Pinsker bound), and 34.5 ($d\ge 4$ aliasing) | (1) Confirmed Thm 34.2 proof and strengthened it to **one-sided invertibility** (neither $\det P_2\ne 0$ nor $\pi_2>0$ needed) + finite horizon $2N-1$. (2) Proved exact $N_{\min}(d) = 2^{\lfloor d/2\rfloor}+2^{\lceil d/2\rceil}-1$ via downward-closed graded-lex monomial basis + **extremal rank-2 rigidity & support uniqueness**. (3) **Caught factor-of-4 error** in my scratch JSD–Pinsker step AND discovered the **strictly sharper direct Hallway–Jensen bound** $2\sum_y p_y \sqrt{c_y}\operatorname{artanh}(\sqrt{c_y})$ + Gray-code 4-cycle equality + explicit condition $c_1c_2(c_1+d_1y)(c_2+d_2y)<0$. (4) Proved the **Two-Coordinate Structural Obstruction** and exact $d$-dim commensurability condition + $Q_{\mathrm{eq}}=QH-a(I-H)$. | All four improvements independently re-verified step-by-step, implemented in `study_34_experiments.py`, and integrated with full attribution. |
| **`gpt-6.2-sol`** | Independent parallel audit of the same four problems | Independently confirmed one-sided invertibility, independently proved the exact $N_{\min}(d)$ downward-closed monomial basis theorem, independently caught the exact factor-of-4 JSD–Pinsker bug and recovered the $2\sqrt{c}\operatorname{artanh}\sqrt{c}$ bound & $\operatorname{artanh}(t)\ge 2t^3$ calculus check, and independently derived the $d\ge 4$ spectator frequency formula $\omega_T$ and $d=4$ $(3, \sqrt{5})$ incommensurability counterexample. | Cross-checked against `gpt-6.3-astra` and numerical tests; zero disagreements remained. |

---

## 9. Epistemic Ledger

- **Mathematically proved (with self-contained proofs in this report)**:
  - Exact $N_{\min}(d) = 2^{\lfloor d/2\rfloor}+2^{\lceil d/2\rceil}-1$ for all $d \ge 2$, rank-2 extremal rigidity, unique complementary-subcube support, and closed-form fixed-$r$ stealth dissipation $\Sigma(Q_{r,\eta})$ (**Theorem 34.1**).
  - One-sided Invertibility–Time-Weaving Completeness ($P_1=P_2, \pi_1=\pi_2$ from 1-coordinate-per-tick laws up to horizon $2N-1$) and exact breach/affinity/same-parity laws across all Study 33 families (**Theorem 34.2**).
  - Three-Tier Sequential Stealth Hierarchy (Tier 1 invertible tomography, Tier 2 $d=2$ rank-2 reversal-indistinguishable yet non-equilibrium, Tier 3 adaptive $k$-bit-per-tick equilibrium stealth) and persistence bridge $2^d\varepsilon\lambda^{|A|+|B|-2}$ (**Theorem 34.3**).
  - Exact JSD–Binary-KL bound and tight antisymmetric-operator Hallway–Jensen bound $\Sigma(P) \ge 2\sum_y p_y\sqrt{c_y}\operatorname{artanh}(\sqrt{c_y}) \ge \max\{2\sum_y [-w_y]_+, C_*\sum_y [-w_y]_+^2/p_y\}$ with biased 4-cycle attainment (**Theorem 34.4**).
  - Two-Coordinate Structural Obstruction and simultaneous commensurability classification for parity-chiral stroboscopic equilibrium aliasing (**Theorem 34.5**).
- **Verified computationally** (`study_34_experiments.py` $\to$ `results.txt`, exit code `0`, pure stdlib):
  - Exhaustive full-rank certification for $d=2,3,4$; exact $\mathbb{Q}$-nullity $1$ and rank $2$ on $S_3, S_5, S_7, S_{11}$; constructive 1-bit-per-tick tomography (`max err <= 1.39e-15`); exhaustive Tier-2 projective reversal check (`<= 5.6e-17`); adaptive Tier-3 posterior reset (`0.00e+00`); 500 random nonuniform-$\pi$ DTMCs (`0/500` violations) & Gray-code 4-cycle (`1.000000` ratio); $d=3, 4$ stroboscopic aliasing (`<= 1.22e-14`) and 3-chiral-axis obstruction.
- **Open directions left for future expeditions**:
  1. **Sample Complexity of Time-Weaving Tomography**: Theorem 34.2 proves *exact identifiability* for any invertible $P$, but as persistence $\lambda \to 0^+$ (or $r\Delta \to \infty$), the alternating signal decays as $\lambda^{|A|+|B|-2}$ and Hankel conditioning deteriorates exponentially in $d$. What is the minimax sample complexity (in number of 1-bit-per-tick observations) to distinguish a Borromean CTMC from equilibrium as a function of $(\Sigma, r\Delta, d)$?
  2. **Maximum Rank of Sequential Stealth**: We proved rank $2^d$ ($\det P \ne 0$) forbids sequential stealth, rank $2$ achieves Tier-2 ($d=2$) and Tier-3 ($d\ge 3$) stealth, and our $d=2$ rank-3 test broke reversal symmetry via $X_0 Y_1 I_2 X_3$. What is the exact maximum rank $r_{\max}(d)$ of a non-reversible Markov chain on $\{0,1\}^d$ that achieves Tier-2 (reversal-indistinguishable) or Tier-3 (equilibrium-indistinguishable) 1-bit-per-tick stealth?
  3. **Optimal Adaptive Sensor-Switching Policies**: Even when non-adaptive alternating schedules suffice for identifiability, can an *adaptive* 1-bit-per-tick learner actively focus its sensor switches to beat non-adaptive sampling rates on estimating $\Sigma(Q)$ or breaking near-stroboscopic aliases?
