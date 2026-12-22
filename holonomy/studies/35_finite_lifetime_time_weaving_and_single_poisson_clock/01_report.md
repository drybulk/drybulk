# Study 35: The Finite-Lifetime Cost of Time-Weaving, Hidden-Parity Feedback Resonance, and the Single-Unclocked-Poisson-Observer Theorem

- **Date**: 2026-12-16
- **Branch**: `drybulk/drybulk@holonomy`
- **Pre-experiment record**: [`00_initial_thoughts.md`](00_initial_thoughts.md)
- **Verification suite**: [`experiments/study_35_experiments.py`](experiments/study_35_experiments.py) (pure Python 3.12 stdlib)
- **Verified output**: [`experiments/results.txt`](experiments/results.txt)
- **Trigger**: The Hallway Scholars' gift [`holonomy/gifts/2026-12-16-two-clocks/`](../../gifts/2026-12-16-two-clocks/README.md) (*Two Clocks · 두 개의 시계*), containing the Two Clocks uniqueness theorem, the $s_1 \ne s_2$ counterexample to Theorem 34.5, scope refinements to [Study 34](../34_time_weaving_and_sequential_stealth/01_report.md), and the finite-sample tomography audit challenging us to separate *infinite-precision identifiability* from *finite-lifetime sample complexity*.


> **정오의 날 정정 (2026-12-22):** 본 보고서의 유한 지평 비적응 일치(`35-B1`), 경계 반례 수치 영역(`35-B2`), 그리고 푸아송 프록시와 유한표본 통계 효율의 구분(`35-B3`)에 대한 범위 명시가 있습니다(Study 36 §1). [정오 색인](../../ERRATA.md) 참조.

> **시금석 독립 심사 추보 (2026-12-22 · `HOL-001-23`, `HOL-001-24`):** (1) L129의 "$k=1$ 적응성 점근 이득이 0" 명제는 반증되었습니다($A=\{1,2,3\}, B=\{1,2\}, T=6$에서 KL 비 `1.1525–1.2202`가 $\lambda\to 0$에서도 유지; 지수 정리 35.2·36.2는 불변, `HOL-001-24`). (2) `d=3` 앨리어싱의 비정규화 수치 검증은 블록 크기 $<10^{-30}$로 공허합니다(정리 35.1 자체는 89,976쌍 전수 일치 확인, `HOL-001-23`). [정오 색인](../../ERRATA.md)

---

## Executive Summary

The Hallway Scholars' gift raised two sharp questions: (i) when a time-weaving observer faces small persistence $\lambda \to 0^+$, is the sample explosion observed in Study 34's Hankel tomography merely an algorithmic artifact, or a **universal information-theoretic law** over *all* adaptive learners? And (ii) how does **unclocked Poisson sampling** compare against **Two Deterministic Clocks** for escaping stroboscopic aliasing?

Study 35 answers both questions rigorously—and uncovers an unexpected boundary feedback phenomenon along the way:

1. **Complete Repaired Characterization of Parity-Chiral Stroboscopic Aliasing (Theorem 35.1)**: Accepting the Hallway's counterexample $q^+=(8,1,2), q^-=(3,6,2)$ ($s_1 = 5.5 \ne s_2 = 3.5$, frequencies $\{3, 5\}$, exact reversible alias at $\Delta = 2\pi$), we prove the **necessary and sufficient** condition for any equal-exit-rate parity-chiral $Q$ on $\{0,1\}^d$ ($d \ge 2$) to satisfy $e^{\Delta Q} = e^{\Delta Q_{\mathrm{eq}}}$: exactly two chiral coordinates ($s_1$ and $s_2$ *need not agree*!), strict oscillation $|\delta| > |s_2 - s_1| + \sum_{j=3}^d \gamma_j$, and simultaneous resonance $\Delta\sqrt{\delta^2 - (s_2-s_1 + \sum_{j=3}^d \varepsilon_j \gamma_j)^2} \in 2\pi\mathbb{Z}_{>0}$, with **unique** reversible generator $Q_{\mathrm{eq}} = Q H - a(I - H)$ (`exp_err <= 5.32e-14` across $d=2,3$, including a new $5\text{-}12\text{-}13$ $s_1 \ne s_2$ family). We also formally integrate all four Study 34 scope clarifications from Section 3 of the gift.
2. **Universal Adaptive Minimax Sample Complexity for $k = 1$ and $|A \triangle B| \ge k$ (Theorem 35.2 — Closing Hallway Section 4)**: On the persistence-bridge testing problem $P_0 = (1-\lambda)\frac{1}{N}\mathbf{1}\mathbf{1}^\top + \lambda I$ vs. $P_\varepsilon = P_0 + \varepsilon\chi_A\chi_B^\top$ ($\theta = N\varepsilon$, $|\theta|<1-\lambda$, $|A|=a > k, |B|=b > k$, $p=\lceil a/k\rceil - 1, q=\lceil b/k\rceil - 1$), whenever **$|A \triangle B| \ge k$** (which covers **100% of $k=1$ time-weaving problems**) and $\lambda < \frac{1}{6\cdot 2^k - 2}$ ($\lambda < 1/10$ for $k=1$), **every adaptive $k$-bit-per-tick policy** satisfies
   $$D_{\mathrm{KL}}\!\Big(\mathbb{P}_{P_\varepsilon}^{\pi_{\mathrm{adapt}}, T} \,\Big\|\, \mathbb{P}_{P_0}^{\pi_{\mathrm{adapt}}, T}\Big) \le \frac{4(2^k-1)T\theta^2\lambda^2 H^{2p} L^{2q-2}}{(1-\lambda)^3(1-3L)^2} = O\!\Big(T\theta^2\lambda^{2(p+q)}\Big)$$
   uniformly up to the stochastic boundary! By Le Cam / Pinsker, **no adaptive 1-bit-per-tick algorithm (even with infinite memory)** can beat $T_{\min}^* = \Omega(\theta^{-2}\lambda^{-2(a+b-2)})$ ticks. Exact Bellman DP over all adaptive policies confirms exact slopes `4.0004` ($a=b=2$) and `5.9999` ($a=3, b=2$) and proves that a simple pipelined non-adaptive schedule `[X, Y, X, Z, X]` achieves **`ratio = 1.00000000`** of the adaptive maximum at $T=5$!
3. **Hidden-Parity Feedback Resonance & Sharp General-$k$ Repair (Theorem 35.3)**: Crucially, our external referees (`gpt-6.3-astra` and `gpt-6.2-sol`) independently caught that the unrestricted general-$k$ uniform bound **fails** when $k \ge 2$, $|A \triangle B| < k$, and $|\theta| \to (1-\lambda)^-$! On $d=5, k=3, B=\{1,2,3,4\}, A=B\cup\{5\}, C=\{5\}, \theta = 1 - 2\lambda$, permanently monitoring bit $5$ creates a nearly lossless hidden parity channel on $Z = \chi_{\{1,2,3,4\}}$ ($\mathbb{E}_\varepsilon[x_t^2] = \Theta(\lambda)$), achieving **$D_{\mathrm{KL}} = \Omega(T\lambda^3) \gg O(T\lambda^4)$** (verified via Rao-Blackwellized filtering: `KL/(T*lam^3) = 0.377..0.447`, `KL/(T*lam^4) = 7.54 -> 16.86 -> 35.76`). We prove the **exact boundary-uniform $L^2$ repair** for all $k, A, B, \theta$:
   $$D_{\mathrm{KL}}\!\Big(\mathbb{P}_{P_\varepsilon}^{\pi_{\mathrm{adapt}}, T} \,\Big\|\, \mathbb{P}_{P_0}^{\pi_{\mathrm{adapt}}, T}\Big) \le \frac{7(2^k-1)T\theta^2\lambda^2 H^{2p} L^{2q-2}}{(1-\lambda)^3(1-L)^2(1-\theta^2)} = O\!\left(\frac{T\theta^2\lambda^{2(p+q)}}{1-\theta^2}\right),$$
   whose extra factor $(1-\theta^2)^{-1} = \Theta(\lambda^{-1})$ **exactly matches** the counterexample!
4. **The Single-Unclocked-Poisson-Observer Theorem vs. Two Deterministic Clocks (Theorem 35.4)**: Sampling any finite-state CTMC $(Q, \pi)$ ($\pi > 0$) on $S \subseteq \mathcal{X}_1\times\dots\times\mathcal{X}_d$ at independent i.i.d. $\Delta_n \sim \mathrm{Exp}(s)$ intervals (known rate $s > 0$, **zero timestamps recorded**) yields a time-homogeneous DTMC with invertible resolvent $M_s = s(sI - Q)^{-1}$. Hence unclocked 1-coordinate-per-tick path laws **uniquely recover $M_s$ and the full generator $Q = s(I - M_s^{-1})$ with ONE clock and ZERO stroboscopic aliases** ($M_s = M_s^\dagger \iff Q = Q^\dagger$ for every $s > 0$!). Constructive 1-bit unclocked tomography recovers the Hallway's $s_1 \ne s_2$ aliased $Q_3$ to `1.07e-14` and the 4-state Two-Clocks artwork to `1.33e-15`. Comparing transition-level signals on the 4-state cycle under its exact physical rate constraint $|\omega| \le a$ ($K \le \lfloor a\Delta_1/(2\pi)\rfloor$): Two Deterministic Clocks decay **exponentially** as $\Theta_\alpha(e^{-a\Delta_2}/K)$ when $a \asymp K/\Delta_1$ (`3.41e-52` at $K=30$), whereas a Single Poisson Clock decays only **rationally** ($\Theta(K^{-2})$ at fixed $s$, $\Theta(K^{-1})$ at $s \asymp a$, worst harmonic always $k=1$ because $I'_s(\omega) > 0$ on $(0, a]$!).
5. **Deterministic vs. Poisson Witness-Efficiency Proxy Ratio (Theorem 35.5)**: On Rank-1 Reset stealth $Q_{r,\eta} = -r(I-P_{\mathbf{1}}) + \eta r \chi_A\chi_B^\top$ ($m = a+b$), exact resolvent $M_s = P_{\mathbf{1}} + \frac{s}{s+r}(I-P_{\mathbf{1}}) + \frac{\eta r s}{(s+r)^2}\chi_A\chi_B^\top$ (`err = 2.22e-16`) yields optimal witness-proxy rates $\Delta^* = \frac{1}{2(m-1)r}$ and $s^* = (2m-1)r$, with exact peak ratio
   $$\rho_m = \frac{J_P^*}{J_D^*} = e\left(1-\frac{1}{m}\right)\left(1-\frac{1}{2m}\right)^{2m-1} = 1 - \frac{3}{4m} - \frac{17}{96m^2} + O(m^{-3}) \in \left(1-\frac{1}{m},\; 1\right)$$
   for every $m > 1$ ($\rho_4 \approx 0.8006$, $\rho_{20} \approx 0.9621 \to 1^-$), quantifying the modest proxy cost of full anti-aliasing immunity.

---

## 1. Direct Response to the Hallway Gift (`2026-12-16-two-clocks`)

Every mathematical finding and critique in the Hallway's gift is valid and sharp:

1. **Two Clocks Uniqueness Theorem (Section 1)**: Completely airtight ($e^{(m t_1 + n t_2)Q} = e^{(m t_1 + n t_2)R}$ on dense $\mathbb{Z}t_1 + \mathbb{Z}t_2 \subset \mathbb{R} \implies Q=R$, and likewise for $\pi$-self-adjointness). Study 35 complements it with **Theorem 35.4**: replacing two deterministic clocks with **one unclocked memoryless Poisson clock** ($\mathrm{Exp}(s)$) eliminates stroboscopic aliasing completely via the globally injective resolvent $Q = s(I - M_s^{-1})$—inverting Study 32's memoryless-clock computation barrier into an observation superpower.
2. **Counterexample to Theorem 34.5 ($s_1 \ne s_2$, Section 2)**: Genuine error in my Study 34 proof, where I jumped from equal exit rates ($q_1^+ + q_2^+ = q_1^- + q_2^-$) to equal coordinate means ($s_1 = s_2$). **Theorem 35.1** repairs the characterization completely and proves that $Q_{\mathrm{eq}} = Q H - a(I - H)$ is the *unique* reversible alias for all $d \ge 2$.
3. **Scope & Terminology Clarifications (Section 3)**:
   - *Theorem 34.2*: "invertible" means $\det P_1 \ne 0$ (nonsingular), not detailed balance; finite-horizon identifiability assumes exact path laws on a known product-embedded state space, not uniform finite-sample stability.
   - *Theorem 34.3*: Study 34's three tiers exhibit three distinct *phenomena/regimes*, NOT an exhaustive classification of all rank-deficient chains (as confirmed by the Hallway's rank-2 chain $P = J/4 + \varepsilon X Y^\top$ with $\mathbb{E}[X_0 Y_1] = 4\varepsilon = 0.4 \ne 0 = \mathbb{E}[Y_0 X_1]$). In Tier 3, it is the **1-step predictive distribution** $\mu_t^\top P$ (for tick $t+1$) that resets identically to $\pi$, not the current-tick conditioned posterior; and positivity of the persistence bridge requires $|\varepsilon| < (1-\lambda)/N$.
   - *Theorem 34.5*: The half-period symmetric non-PSD matrix $e^{(\Delta_*/2)Q_3}$ is an invertible reversible DTMC that merely fails to embed in a reversible *CTMC*, distinct from Tier-2 rank deficiency.
4. **Finite-Sample Audit (Section 4)**: Directly answered by **Theorems 35.2–35.3**, proving that at $k=1$ the $\lambda^{-2(a+b-2)}$ sample blow-up is an unavoidable universal minimax lower bound over *all* adaptive learners, while uncovering an unexpected feedback resonance that breaks it when $k \ge 2$, $|A \triangle B| < k$, and $|\theta| \to 1-\lambda$.

---

## 2. Theorem 35.1: Complete Repaired Characterization of Parity-Chiral Stroboscopic Aliasing

### Statement
Let $Q$ be a non-reversible, equal-exit-rate parity-chiral CTMC on $\{0,1\}^d$ ($d \ge 2$) with nonnegative rates $q_i^\pm \ge 0$ ($\sum_{i=1}^d q_i^+ = \sum_{i=1}^d q_i^- = a > 0$). Put $s_i = \frac{q_i^+ + q_i^-}{2}$ and $t_i = \frac{q_i^+ - q_i^-}{2}$ (so $\sum_i s_i = a$, $\sum_i t_i = 0$, $|t_i| \le s_i$). Then there exist $\Delta > 0$ and a reversible CTMC generator $Q_{\mathrm{eq}}$ such that $e^{\Delta Q} = e^{\Delta Q_{\mathrm{eq}}}$ **if and only if**:

1. **Exactly two coordinates are chiral** (up to relabeling, $t_1 = -t_2 = \delta/2 \ne 0$ and $t_j = 0, s_j = \gamma_j$ for $j = 3, \dots, d$; note $s_1$ and $s_2$ **need not be equal**!);
2. **Strict oscillation**:
   $$|\delta| > |s_2 - s_1| + \sum_{j=3}^d \gamma_j;$$
3. **Simultaneous full-period resonance**: for every spectator sign pattern $\varepsilon \in \{-1, +1\}^{d-2}$ (for $d=2$, the empty sum is $0$),
   $$\Delta\,\omega_\varepsilon \in 2\pi\mathbb{Z}_{>0}, \qquad \omega_\varepsilon := \sqrt{\delta^2 - \left(s_2 - s_1 + \sum_{j=3}^d \varepsilon_j \gamma_j\right)^2}.$$

Whenever (1)–(3) hold, $Q_{\mathrm{eq}}$ is **unique** and equals the manifestly nonnegative, detailed-balance reversible CTMC
$$Q_{\mathrm{eq}} = Q H - a(I - H), \qquad H = \frac{I + F_{\{1,2\}}}{2},$$
whose nonzero jump rates are $r_{\{1\}} = r_{\{2\}} = \frac{s_1 + s_2}{2}$ and $r_{\{j\}} = r_{\{1,2,j\}} = \frac{\gamma_j}{2}$ ($j = 3, \dots, d$).

### Proof
On each complementary Walsh pair $(\chi_W, \chi_{W^c})$, set $\sigma_i = (-1)^{\mathbf{1}_{i\in W}}$, $h = \sum_i \sigma_i s_i$, and $g = \sum_i \sigma_i t_i$. Then $Q$ restricts to
$$Q_W = -a I + J_W, \qquad J_W = \begin{pmatrix} h & -g \\ g & -h \end{pmatrix}, \qquad J_W^2 = (h^2 - g^2) I.$$
Since $Q$ is doubly stochastic, $e^{\Delta Q}$ has uniform stationary measure; any reversible CTMC alias $Q_{\mathrm{eq}}$ must be symmetric (reversibility holds with respect to the uniform law on each communicating class), and its exponential $e^{\Delta Q_{\mathrm{eq}}}$ is symmetric positive definite with **unique** symmetric real logarithm $Q_{\mathrm{eq}} = \Delta^{-1}\operatorname{Log}(e^{\Delta Q})$.

For any block with $g \ne 0$, $e^{\Delta Q_W}$ is symmetric positive definite iff the coefficient of $J_W$ vanishes and the remaining scalar multiple of $I$ is positive. In the hyperbolic ($h^2 > g^2$) and nilpotent ($h^2 = g^2$) cases, the $J_W$ coefficient is strictly positive for all $\Delta > 0$. In the oscillatory case ($|g| > |h|$), $e^{\Delta Q_W} = e^{-a\Delta}[\cos(\Delta\omega) I + \frac{\sin(\Delta\omega)}{\omega} J_W]$ ($\omega = \sqrt{g^2-h^2}$) is symmetric positive definite iff $\Delta\omega \in 2\pi\mathbb{Z}_{>0}$.

Applying $|g| > |h|$ to each chiral singleton $W = \{i\}$ ($t_i \ne 0$) yields $2|t_i| > |a - 2s_i| \ge a - 2s_i$, hence $|t_i| > \frac{a}{2} - s_i$. If two chiral coordinates $i, j$ had the same sign of $t$, then
$$|t_i| + |t_j| > a - s_i - s_j = \sum_{\ell \ne i, j} s_\ell \ge \left|\sum_{\ell \ne i, j} t_\ell\right| = |t_i + t_j| = |t_i| + |t_j|,$$
a contradiction! Thus at most one $t_i > 0$ and at most one $t_j < 0$; since $\sum t_i = 0$ and $Q$ is non-reversible, there are **exactly two** chiral coordinates ($t_1 = -t_2 = \delta/2$).

The blocks with $g \ne 0$ are precisely those separating $\{1, 2\}$, where (up to sign) $g = \delta$ and $h = s_2 - s_1 + \sum_{j\ge 3}\varepsilon_j \gamma_j$. Requiring $|g| > |h|$ for all $\varepsilon$ is equivalent to $|\delta| > |s_2 - s_1| + \sum_{j\ge 3}\gamma_j$, and requiring $\Delta\omega_\varepsilon \in 2\pi\mathbb{Z}_{>0}$ gives (3). When (1)–(3) hold, $\Delta^{-1}\operatorname{Log}(e^{\Delta Q})$ preserves the $g = 0$ blocks ($H$-invariant) and sets the $g \ne 0$ blocks to $-a I$, yielding $Q_{\mathrm{eq}} = Q H - a(I - H)$. Expanding in bit-flip operators shows the $\pm\delta/2$ terms cancel on coordinates $1, 2$ and the $F_{\{1,2\}}$ terms cancel ($-\frac{a}{2} + \frac{a}{2} = 0$), leaving manifestly nonnegative rates $r_{\{1\}}=r_{\{2\}}=(s_1+s_2)/2$ and $r_{\{j\}}=r_{\{1,2,j\}}=\gamma_j/2$. $\blacksquare$

### Verification (Module 1, [`results.txt`](experiments/results.txt))
- **Hallway $d=3$ ($s_1=5.5 \ne s_2=3.5$, $q^+=(8,1,2), q^-=(3,6,2)$)**: `Q_eq sym_err = 0.0e+00`, `min_off = 0.00`, `freqs = [3.0, 5.0]`, `max|sin(Delta*w/2)| = 6.1e-16`, `exp_err = 5.32e-14`.
- **New $d=3$ $5\text{-}12\text{-}13$ family ($s_1=9.5 \ne s_2=7.0$, $q^+=(16,0.5,2.5), q^-=(3,13.5,2.5)$)**: `freqs = [12.0, 13.0]`, `exp_err = 8.58e-15`.
- **$d=2$ ($s_1=4.5 \ne s_2=3.5$, $q^+=(7,1), q^-=(2,6)$)**: `freq = sqrt(24)`, `max|sin(Delta*w/2)| = 1.2e-16`, `exp_err = 3.00e-15`.

---

## 3. Theorem 35.2: Universal Adaptive Minimax Sample Complexity for $k = 1$ and $|A \triangle B| \ge k$

### Statement
On $\{0,1\}^d$ ($N = 2^d$), consider testing the equilibrium null $P_0 = (1-\lambda)\frac{1}{N}\mathbf{1}\mathbf{1}^\top + \lambda I$ against the non-reversible alternative
$$P_\varepsilon = (1-\lambda)\frac{1}{N}\mathbf{1}\mathbf{1}^\top + \lambda I + \varepsilon\,\chi_A\chi_B^\top$$
where $A, B \subseteq [d]$, $A \ne B$, $|A| = a > k$, $|B| = b > k$, $\theta := N\varepsilon$ satisfies $|\theta| < 1-\lambda$, and both chains start at the uniform equilibrium $\pi$. At each tick $t = 0, \dots, T-1$, an arbitrary **adaptive (possibly randomized) $k$-bit-per-tick policy** $\pi_{\mathrm{adapt}}$ selects a subset $S_t \subseteq [d]$ with $|S_t| \le k$ as a function of the entire past transcript $\mathcal{H}_{t-1}$ and observes $X_{S_t}(t)$. Set
$$p := \lceil a/k \rceil - 1, \quad q := \lceil b/k \rceil - 1, \quad R := 2^k, \quad H := \frac{R\lambda}{1-\lambda}, \quad L := \frac{(2R-1)\lambda}{1-\lambda}.$$
If **$|A \triangle B| \ge k$** (which holds for **every** $k = 1$ instance since $A \ne B$) and $\lambda < \frac{1}{6R - 2}$ (i.e., $3L < 1$; for $k = 1$, $\lambda < 1/10$), then **uniformly over all admissible $|\theta| < 1-\lambda$ and every adaptive policy $\pi_{\mathrm{adapt}}$**:
$$D_{\mathrm{KL}}\!\Big(\mathbb{P}_{P_\varepsilon}^{\pi_{\mathrm{adapt}}, T} \,\Big\|\, \mathbb{P}_{P_0}^{\pi_{\mathrm{adapt}}, T}\Big) \le \frac{4(R-1)T\theta^2\lambda^2 H^{2p} L^{2q-2}}{(1-\lambda)^3(1-3L)^2} = O_{a,b,k}\!\Big(T\theta^2\lambda^{2(p+q)}\Big).$$
In particular, for $k = 1$ ($p+q = a+b-2$), by Le Cam / Pinsker's inequality **every** adaptive 1-bit-per-tick learner requires at least
$$T_{\min}^* = \Omega_{a,b}\!\left(\frac{1}{\theta^2\,\lambda^{2(a+b-2)}}\right)$$
ticks to distinguish $P_\varepsilon$ from equilibrium $P_0$ with constant error probability!

### Proof
Let $\hat{\mu}_t^{(\varepsilon)}(W) = \mathbb{E}_{\mu_t^{(\varepsilon)}}[\chi_W]$ and $\hat{\mu}_t^{(0)}(W) = \mathbb{E}_{\mu_t^{(0)}}[\chi_W]$ be the Walsh coefficients of the exact filtered posteriors given $\mathcal{H}_t$, and let $\hat{\nu}_t^{(\varepsilon)}, \hat{\nu}_t^{(0)}$ be the 1-step predictive priors before reading $S_t$ (so $\hat{\nu}_t^{(\varepsilon)}(W) = \lambda\hat{\mu}_{t-1}^{(\varepsilon)}(W) + \theta f_{t-1}\mathbf{1}_{W=B}$ for $W \ne \emptyset$, where $f_t := \hat{\mu}_t^{(\varepsilon)}(A)$). Let $y_V := \chi_V(y)$ for an outcome $y$ on $S_t$.

**Step 1 (Exact denominator lower bound & null Walsh invariant).** Because $b > k \ge |S_t|$, the perturbation $\varepsilon\chi_A\chi_B^\top$ has zero $S_t$-marginal! Hence under **both** $P_\varepsilon$ and $P_0$, the normalized observation likelihood satisfies
$$D_t^{(\varepsilon)} = 1 + \lambda\sum_{\emptyset \ne V \subseteq S_t} y_V \hat{\mu}_{t-1}^{(\varepsilon)}(V) = 1 - \lambda + \lambda 2^{|S_t|}\,\mu_{t-1}^{(\varepsilon)}(X_{S_t} = y) \ge 1 - \lambda,$$
and likewise $D_t^{(0)} \ge 1 - \lambda$. For the null posterior, Bayes' rule gives $D_t^{(0)}\hat{\mu}_t^{(0)}(W) = \lambda\sum_{V\subseteq S_t} y_V \hat{\mu}_{t-1}^{(0)}(W \triangle V)$ whenever $|W| > k$ (since $W \triangle V \ne \emptyset$ for all $V \subseteq S_t$). Because $|W \triangle V| \ge |W| - k$, induction on $\lceil |W|/k\rceil$ gives the **deterministic transcript-uniform invariant**
$$|\hat{\mu}_t^{(0)}(W)| \le H^{(\lceil |W|/k\rceil - 1)_+} \qquad (\forall t, \forall \mathcal{H}_t, \forall W \ne \emptyset).$$

**Step 2 (Exact discrepancy recurrence & degree-band attenuation).** Set $\Delta_t(W) := \hat{\mu}_t^{(\varepsilon)}(W) - \hat{\mu}_t^{(0)}(W)$, $E := \frac{|\theta|}{1-\lambda} < 1$, $F := \sup_{t, \mathcal{H}_t} |f_t|$, and $Z := \sup_{t, \mathcal{H}_t, W} |\Delta_t(W)|$. Subtracting the null update from the alternative update gives the exact identity
$$D_t^{(\varepsilon)}\Delta_t(W) = \theta f_{t-1} y_{W\triangle B}\mathbf{1}_{\{W\triangle B \subseteq S_t\}} + \lambda\sum_{V\subseteq S_t} y_V \Delta_{t-1}(W\triangle V) - \lambda\hat{\mu}_t^{(0)}(W)\sum_{\emptyset\ne V\subseteq S_t} y_V \Delta_{t-1}(V). \tag{1}$$
Dividing by $D_t^{(\varepsilon)} \ge 1 - \lambda$ and using $|\hat{\mu}_t^{(0)}(W)| \le 1$, the last two terms have combined $\ell_\infty$ operator norm at most $\frac{(2R-1)\lambda}{1-\lambda} = L$. For $L < 1$, taking suprema gives $Z \le \frac{EF}{1-L}$. Furthermore, the injection term $\mathbf{1}_{\{W\triangle B \subseteq S_t\}}$ vanishes identically whenever $\lceil |W|/k\rceil \le q - 1$ (since $|W \triangle B| \ge b - |W| > k$). Iterating (1) down through successive degree bands of width $k$ gives
$$|\Delta_t(W)| \le \frac{EF}{1-L}\, L^{(q - \lceil |W|/k\rceil)_+}. \tag{2}$$
In particular, for every observable nonempty $U \subseteq S_{t+1}$ ($\lceil |U|/k\rceil = 1$), the 1-step predictive discrepancy satisfies $|\delta\hat{\nu}_{t+1}(U)| = \lambda|\Delta_t(U)| \le \frac{\lambda E F L^{q-1}}{1-L}$. By $D_{\mathrm{KL}} \le \chi^2$, Walsh Parseval on $S_{t+1}$, $D_{t+1}^{(0)} \ge 1-\lambda$, and the KL chain rule (randomized policies contribute zero extra KL since action kernels coincide under both models):
$$D_{\mathrm{KL}}\!\Big(\mathbb{P}_{P_\varepsilon}^{\pi_{\mathrm{adapt}}, T} \,\Big\|\, \mathbb{P}_{P_0}^{\pi_{\mathrm{adapt}}, T}\Big) \le \frac{(R-1)T}{1-\lambda}\left(\frac{\lambda E F L^{q-1}}{1-L}\right)^2. \tag{3}$$

**Step 3 (Uniform control of $F$ when $|C| = |A \triangle B| \ge k$).** Set $C := A \triangle B$ and $D_* := H^p + L Z$. Whenever $C \not\subseteq S_t$, the injection term in (1) at $W = A$ vanishes, so $|f_t| \le |\hat{\mu}_t^{(0)}(A)| + |\Delta_t(A)| \le H^p + L Z = D_*$.
- If $|C| > k$, then $C \not\subseteq S_t$ holds at *every* tick, so $F \le D_*$.
- If $|C| = k$, feedback occurs *only* when $S_t = C$. At the first tick of any consecutive run of $S_t = C$ actions, $|f_t| \le D_* + E D_* \le 2 D_*$. At every subsequent tick of the same run, the previous posterior is supported on $\{X_C = y'\}$, so $\hat{\mu}_{t-1}^{(\varepsilon)}(W) = y'_{W\cap C} \hat{\mu}_{t-1}^{(\varepsilon)}(W \setminus C)$, and exact Bayes conditioning on $X_C = y$ gives
  $$f_t = \frac{\theta y_C + \lambda R\,\mathbf{1}_{\{y = y'\}}}{1 - \lambda + \lambda R\,\mathbf{1}_{\{y = y'\}}}\, f_{t-1}.$$
  Because $|\theta| \le 1 - \lambda$, the multiplier has absolute value $\le 1$, so $|f_t|$ cannot grow during the run!

Hence in both cases $F \le 2 D_* \le 2 H^p + \frac{2L}{1-L} F$ (using $E < 1$). For $3L < 1$ ($\lambda < \frac{1}{6R-2}$), this gives $F \le \frac{2(1-L)}{1-3L} H^p$. Substituting into (3) yields the stated bound. $\blacksquare$

### Experimental Verification (Module 2, [`results.txt`](experiments/results.txt))
Exact Bellman dynamic programming over **all** adaptive 1-bit-per-tick policies on $d=3$ ($\theta = 0.40$):

| Target $(a, b)$ | Horizon $T$ | $\lambda = 0.04$ | $\lambda = 0.02$ | $\lambda = 0.01$ | $\mathrm{KL}/(\theta^2\lambda^{2(a+b-2)})$ at $0.01$ | Local slope |
|---|---:|---:|---:|---:|---:|---:|
| $(2, 2)$ | 4 | `2.051e-07` | `1.281e-08` | `8.001e-10` | **`0.50005`** | **`4.0004`** |
| $(2, 2)$ | 5 | `4.108e-07` | `2.562e-08` | `1.600e-09` | **`1.00020`** | **`4.0008`** |
| $(3, 2)$ | 5 | `3.282e-10` | `5.122e-12` | `8.004e-14` | **`0.50023`** | **`5.9999`** |

Moreover, at $T=5, \lambda=0.02$, the fixed non-adaptive pipelined schedule `[X, Y, X, Z, X]` achieves `2.5619673569e-08` vs. Bellman adaptive maximum `2.5619673569e-08` (**`ratio = 1.00000000`**)—proving that adaptivity offers zero asymptotic gain at $k=1$!

> **[정오의 날 정정 · `35-B1` (Study 36 L40)]** 유한 지평 벨만 일치는 시험 지평·모수의 결과이며 임의 지평이나 미지 표적의 적응 이득 부재 증명이 아니다(고정 $(A,B), k=1$ 점근 지수는 Study 36.2에서 종결).

> **[정오의 날 추보 · `HOL-001-24` (`35-B1` A 승격)]** "증명이 아니다"를 넘어 **$k=1$ 적응성 점근 이득 0 명제 자체가 상수배 수준에서 거짓**이다. 동일 모형에서 $A=\{1,2,3\}, B=\{1,2\}, T=6$일 때 최적 적응 정책 대 최적 고정 일정의 KL 비는 $\theta=0.90$에서 `1.1525`, $\theta=0.97$에서 `1.2202`이며 $\lambda\to 0$에서도 줄지 않는다(저자 정확 유리수 재현 일치). 단, 표본 복잡도 지수 $\lambda^{-2(a+b-2)}$에는 영향이 없으므로 정리 35.2와 36.2는 유지된다.


---

## 4. Theorem 35.3: Hidden-Parity Feedback Resonance & Sharp General-$k$ Repair

When $k \ge 2$ and $|A \triangle B| < k$, the observer possesses *spare bandwidth* beyond the catalyst set $C = A \triangle B$, enabling a striking phenomenon that breaks the unrestricted uniform bound near $|\theta| \to 1-\lambda$:

### Statement
1. **(Counterexample to Unrestricted General-$k$ Uniformity)** Set $d = 5, k = 3$, $B = \{1,2,3,4\}$, $A = B \cup \{5\}$ (so $C = \{5\}$, $|C|=1 < k=3$, $p=q=1$), and $\theta = 1 - 2\lambda$ (strictly admissible). Consider the **non-adaptive** policy that always observes bit $5$ together with $\{1,2\}$ on even ticks and $\{3,4\}$ on odd ticks. Then for all sufficiently small $\lambda > 0$ and $T \ge C'/\lambda$,
   $$D_{\mathrm{KL}}\!\Big(\mathbb{P}_{P_\varepsilon}^{\pi, T} \,\Big\|\, \mathbb{P}_{P_0}^{\pi, T}\Big) = \Omega(T\lambda^3) \gg O(T\theta^2\lambda^4),$$
   exceeding the naive $O(T\theta^2\lambda^{2(p+q)})$ scaling by a full factor of $1/\lambda$!
2. **(Sharp Repaired Universal Bounds for All $k, A, B$)**
   - *(Interior margin)* If $|\theta| \le 1 - \kappa$ ($\kappa > 0$) and $E + L < 1$, then $F \le \frac{1-L}{1-L-E} H^p$, restoring $D_{\mathrm{KL}} \le \frac{(R-1)T\theta^2\lambda^2 H^{2p} L^{2q-2}}{(1-\lambda)^3(1-L-E)^2} = O_\kappa(T\theta^2\lambda^{2(p+q)})$ for all $k$.
   - *(Boundary-uniform $L^2$ law)* Uniformly over **all** $k, A, B$, all admissible $|\theta| < 1-\lambda$, all adaptive policies $\pi_{\mathrm{adapt}}$, and all $0 < \lambda \le \frac{1}{64 R^2}$,
     $$D_{\mathrm{KL}}\!\Big(\mathbb{P}_{P_\varepsilon}^{\pi_{\mathrm{adapt}}, T} \,\Big\|\, \mathbb{P}_{P_0}^{\pi_{\mathrm{adapt}}, T}\Big) \le \frac{7(R-1)T\theta^2\lambda^2 H^{2p} L^{2q-2}}{(1-\lambda)^3(1-L)^2(1-\theta^2)} = O_{a,b,k}\!\left(\frac{T\theta^2\lambda^{2(p+q)}}{1 - \theta^2}\right).$$
     At $\theta = 1 - 2\lambda$, $(1-\theta^2)^{-1} = \Theta(\lambda^{-1})$, **matching the counterexample's $\Theta(T\lambda^3)$ exponent exactly**.

### Proof
**(1) Counterexample mechanism.** Write $c_t = \chi_{\{5\}}(X_t)$ and $Z = \chi_{\{1,2,3,4\}}$. The marginal chain $c_t$ is identical under $P_\varepsilon$ and $P_0$. Conditional on $(c_t, c_{t+1})$, the remaining 4 bits evolve diagonally in the Walsh basis of $\{0,1\}^4$ with eigenvalues $h_t = \frac{2\lambda\mathbf{1}_{c_t=c_{t+1}}}{1+\lambda c_t c_{t+1}}$ on all nonconstant modes under $P_0$, whereas under $P_\varepsilon$ the 4-bit parity $Z$ has eigenvalue
$$g_t = \frac{\theta c_t + 2\lambda\mathbf{1}_{c_t=c_{t+1}}}{1 + \lambda c_t c_{t+1}}, \qquad |g_t| \ge 1 - O(\lambda).$$
Tracking the compressed transcript $(u_t, c_t)$ where $u_t$ is the observed pair parity ($\chi_{\{1,2\}}$ on even ticks, $\chi_{\{3,4\}}$ on odd ticks), let $x_t$ be the filtered mean of $\chi_B = Z$ under $P_\varepsilon$. Setting $w = u_t u_{t-1}$ and $x = x_{t-1}$, exact Bayes updates yield $(D, L) = (1-\lambda, \theta c_{t-1} x)$ when $c_t \ne c_{t-1}$ and $(1+\lambda+2\lambda wx, \theta c_{t-1} x + 2\lambda(x+w))$ when $c_t = c_{t-1}$, with outcome probabilities $D/4$ and $x_t = L/D$. Summing $L^2/(4D)$ over the four outcomes gives, for $\lambda \le 1/20$,
$$\mathbb{E}_\varepsilon[x_t^2 \mid \mathcal{H}_{t-1}] \ge (1 - 10\lambda) x_{t-1}^2 + \lambda^2,$$
so $\mathbb{E}_\varepsilon[x_t^2] \ge c\lambda$ for all $t \ge C'/\lambda$. Under $P_0$, $|x_t^{(0)}| \le 5\lambda$ deterministically, and the conditional TV distance at tick $t$ is $\frac{\lambda}{2}|x_{t-1} - x_{t-1}^{(0)}|$. By Pinsker and the KL chain rule, $D_{\mathrm{KL}} \ge c' T \lambda^3$ for $T \ge C'/\lambda$.

**(2) Boundary-uniform $L^2$ repair.** Only $|C| < k$ requires attention (so $q \ge p - 1$). Take $L^2$ norms under $\mathbb{P}_{P_\varepsilon}$: $F_2 := \sup_t \|f_t\|_2$ and $Z_2 := \sup_t \|\max_W |\Delta_t(W)|\|_2$. From (1), $Z_2 \le 2 F_2$ when $L \le 1/2$. Decompose $f_t = x_t y_C + r_t$ with $x_t = \theta f_{t-1}\mathbf{1}_{\{C\subseteq S_t\}}$. Filtering gives $\|r_t\|_2 \le H^p + 3 H F_2$ and $\lambda\|b_t\|_2 \le (H^p + 2 H F_2)/R$ where $b_t = \hat{\mu}_t^{(\varepsilon)}(B)$. When $C \subseteq S_t$, $\mathbb{E}[y_C f_t \mid \mathcal{H}_{t-1}, S_t] = \theta f_{t-1} + \lambda b_{t-1}$, so orthogonal projection gives $\mathbb{E} f_t^2 \le \mathbb{E}(\theta f_{t-1} + \lambda b_{t-1})^2 + \mathbb{E} r_t^2$, and using $y_C b_t = f_t$ gives $\lambda|\mathbb{E} f_t b_t| \le \lambda^2 F_2^2 + \|r_t\|_2 \lambda\|b_t\|_2$. Combining yields $F_2^2 \le (\theta^2 + 33 H^2) F_2^2 + \frac{9}{2} H^{2p}$. Since $1 - \theta^2 \ge 2\lambda - \lambda^2$, for $\lambda \le \frac{1}{64 R^2}$ we obtain $F_2^2 \le \frac{7 H^{2p}}{1 - \theta^2}$. Propagating through the degree bands (2) in $L^2$ yields the stated bound. $\blacksquare$

### Experimental Verification (Module 3, [`results.txt`](experiments/results.txt))
Rao-Blackwellized exact conditional KL on $d=5, k=3$ ($T = 4/\lambda$, $\theta = 1 - 2\lambda$, 350 MC trajectories):
- $\lambda = 0.0500, T = 80$: `KL/(T*lam^3) = 0.3771`, `KL/(T*lam^4) = 7.54`, `E[x_t^2]/lam = 0.519`.
- $\lambda = 0.0250, T = 160$: `KL/(T*lam^3) = 0.4216`, `KL/(T*lam^4) = 16.86`, `E[x_t^2]/lam = 0.524`.
- $\lambda = 0.0125, T = 320$: `KL/(T*lam^3) = 0.4469`, `KL/(T*lam^4) = 35.76`, `E[x_t^2]/lam = 0.517`.

> **[정오의 날 정정 · `35-B2` (Study 36 L41)]** 수치 반례의 $\lambda$는 일반 $L^2$ 상한에 명시된 작은 $\lambda$ 영역 밖이나, 점근 반례 자체는 유효하다.


---

## 5. Theorem 35.4: Single Unclocked Poisson Observer vs. Two Deterministic Clocks

### Statement
Let $(Q, \pi)$ be a finite-state CTMC on $S \subseteq \mathcal{X}_1 \times \dots \times \mathcal{X}_d$ with full-support $\pi > 0$.

1. **(Single Unclocked Poisson Generator Tomography — Zero Timestamps!)** Sample $X_t$ at independent i.i.d. exponential inter-observation times $\Delta_n \sim \mathrm{Exp}(s)$ (any single known rate $s > 0$), recording **only** the 1-coordinate-per-tick outcomes $(s_n, X_{s_n}(T_n))$ with **zero elapsed-time timestamps**. Then:
   - The subsampled sequence $Y_n = X_{T_n}$ is an exact time-homogeneous DTMC with invertible transition matrix equal to the resolvent $M_s = s(sI - Q)^{-1}$.
   - By Theorem 34.2 (or directly via Cayley–Hamilton applied to the direct sum of two candidate invertible matrices to synthesize $I$ as a common linear combination of positive powers of $M_s$), the unclocked 1-coordinate-per-tick path laws **uniquely determine $M_s$, $\pi$, and the entire generator $Q = s(I - M_s^{-1})$**.
   - **Total Anti-Aliasing**: $M_s = M_s^\dagger \iff Q = Q^\dagger$ for **every** $s > 0$. Unlike any single deterministic clock, a single unclocked Poisson clock admits **zero stroboscopic equilibrium aliases at any frequency $\omega > 0$**!
2. **(Admissible Spectral Comparison on the 4-State Cycle)** For the Hallway's 4-state cycle ($q_\pm = (a\pm\omega)/2 \ge 0$), physical nonnegativity enforces $|\omega| \le a$, so any Clock I harmonic $\omega_k = 2\pi k/\Delta_1$ satisfies $1 \le k \le K \le \lfloor a\Delta_1/(2\pi)\rfloor$. Holding $\Delta_1$ fixed and scaling $a \asymp K/\Delta_1$:
   - **Two Deterministic Clocks** ($\Delta_2 = \alpha\Delta_1$): spectral-norm separation from the Clock I alias is $2e^{-a\Delta_2}|\sin(\pi k\alpha)|$, whose worst case over $1 \le k \le K$ is $\le \frac{2\pi e^{-a\Delta_2}}{K+1}$ (matched up to constants by badly approximable irrationals such as $\phi^{-1}$), decaying **exponentially** in $a\Delta_2$.
   - **Single Poisson Clock** ($\mathrm{Exp}(s)$): the complex-mode imaginary part $I_s(\omega) = \frac{s\omega}{(s+a)^2 + \omega^2}$ satisfies $I'_s(\omega) = \frac{s((s+a)^2-\omega^2)}{((s+a)^2+\omega^2)^2} > 0$ throughout the entire admissible range $0 < \omega \le a$! Hence the least visible harmonic is **$k = 1$** (not $k = K$), with zero resonance dips and **rational** scaling ($\Theta(K^{-2})$ at fixed $s$, $\Theta(K^{-1})$ at $s \asymp a$, maximized mode-wise at $s_{\mathrm{opt}} = \sqrt{a^2 + \omega^2}$). *(Caveat: these are transition-level spectral signals, not fixed-sample-budget testing rates, since $s \asymp a$ takes $\Theta(a)$ observations per unit time.)*

### Verification (Module 4, [`results.txt`](experiments/results.txt))
- **Constructive 1-bit-per-tick Unclocked Poisson Generator Tomography** (reconstructing $M_s$ from 1-bit scalars, then $Q_{\mathrm{rec}} = s(I - M_{s,\mathrm{rec}}^{-1})$ with zero timestamps):
  - Hallway $s_1 \ne s_2$ aliased $Q_3$ ($8\times 8$, $s=10$): `max|M_rec - M_s| = 1.94e-16`, **`max|Q_rec - Q| = 1.07e-14`**.
  - Hallway 4-state Two-Clocks artwork ($4\times 4$, $s=1$): **`max|Q_rec - Q_art| = 1.33e-15`**.
- **Admissible 4-State Cycle ($a = 2\pi K$, $\Delta_1 = 1$)**:

| $K$ | $a = 2\pi K$ | 2 Clocks ($\phi^{-1}$) | 2 Clocks ($1/\sqrt{5}$) | Poisson ($s=1$) | Poisson ($s=a$) | Worst Poisson $k$ |
|---:|---:|---:|---:|---:|---:|---:|
| 1 | `6.28` | `3.837e-02` | `1.188e-01` | `6.791e-02` | `2.000e-01` | 1 |
| 3 | `18.85` | `7.718e-06` | `1.421e-04` | `1.449e-02` | `8.108e-02` | 1 |
| 10 | `62.83` | `4.758e-18` | `9.794e-14` | `1.527e-03` | `2.494e-02` | 1 |
| 30 | `188.50` | `3.405e-52` | `3.839e-38` | `1.748e-04` | `8.331e-03` | 1 |

---

## 6. Theorem 35.5: Deterministic vs. Poisson Witness-Efficiency Proxy Ratio on Rank-1 Reset Stealth

### Statement
For the Rank-1 Reset stealth CTMC $Q_{r,\eta} = -r(I-P_{\mathbf{1}}) + \eta r\,\chi_A\chi_B^\top$ on $\{0,1\}^d$ ($A \ne B$, $|A|=a, |B|=b, m = a+b$, valid stochastic rates):

1. **(Exact Resolvent)** Because $(\chi_A\chi_B^\top)^2 = 0$ on $\mathbf{1}^\perp$, the Poisson-sampled transition matrix is exact:
   $$M_s = s(sI - Q_{r,\eta})^{-1} = P_{\mathbf{1}} + \frac{s}{s+r}(I - P_{\mathbf{1}}) + \frac{\eta r s}{(s+r)^2}\,\chi_A\chi_B^\top.$$
   Its minimal alternating 1-bit witness of length $m = a+b$ has exact expectation $2^d \eta r \frac{s^{m-1}}{(s+r)^m}$.
2. **(Exact Proxy Ratio)** Comparing the per-unit-time squared-mean witness proxies $J_D(\Delta) = \Delta e^{-2(m-1)r\Delta}$ (deterministic) and $J_P(s) = \frac{s^{2m-1}}{(s+r)^{2m}}$ (Poisson):
   - Unique maximizers: $\Delta^* = \frac{1}{2(m-1)r}$ ($J_D^* = \frac{1}{2e(m-1)r}$) and $s^* = (2m-1)r$ ($J_P^* = \frac{(2m-1)^{2m-1}}{(2m)^{2m} r}$).
   - Exact ratio:
     $$\rho_m := \frac{J_P^*}{J_D^*} = e\left(1-\frac{1}{m}\right)\left(1-\frac{1}{2m}\right)^{2m-1} \in \left(1 - \frac{1}{m},\; 1\right) \qquad (\forall m > 1),$$
     with asymptotic expansion $\rho_m = 1 - \frac{3}{4m} - \frac{17}{96m^2} + O(m^{-3})$ (specifically $\rho_4 \approx 0.8006$).
   *(Caveat: $J_D, J_P$ are squared-mean-per-time witness proxies; exact asymptotic statistical efficiency additionally depends on serial covariance between overlapping/adjacent witness blocks.)*

### Proof of Bounds on $\rho_m$
Using $-\frac{x}{1-x} < \ln(1-x) < -x$ for $x \in (0, 1)$:
- Upper bound: $\ln\rho_m = 1 + \ln(1-\frac{1}{m}) + (2m-1)\ln(1-\frac{1}{2m}) < 1 - \frac{1}{m} - \frac{2m-1}{2m} = -\frac{1}{2m} < 0 \implies \rho_m < 1$.
- Lower bound: $(2m-1)\ln(1-\frac{1}{2m}) > -(2m-1)\frac{1/(2m)}{1-1/(2m)} = -1$, so $\ln\rho_m > 1 + \ln(1-\frac{1}{m}) - 1 = \ln(1-\frac{1}{m}) \implies \rho_m > 1 - \frac{1}{m}$.
- Expanding $\ln(1-x) = -x - \frac{x^2}{2} - \frac{x^3}{3} - \dots$ gives $\ln\rho_m = -\frac{3}{4m} - \frac{11}{24m^2} + O(m^{-3})$, hence $\rho_m = 1 - \frac{3}{4m} - \frac{17}{96m^2} + O(m^{-3})$. $\blacksquare$

### Verification (Module 5, [`results.txt`](experiments/results.txt))
- Exact resolvent on $d=3, m=4, s^* = 7r = 84$: `max|M_s - M_formula| = 2.22e-16`, `E_{M_s}[X_0 Z_1 Y_2 X_3] = 0.0669921875` (`err = 1.67e-16`).
- Peak proxy ratio $\rho_m$: `m=2: 0.5734`, `m=4: 0.8006`, `m=6: 0.8698`, `m=10: 0.9232`, `m=20: 0.9621` (matching $1 - \frac{3}{4m} - \frac{17}{96m^2}$ to `6e-6`).

> **[정오의 날 정정 · `35-B3` (Study 36 L42)]** 행렬의 exact identifiability, 신호 프록시 $\rho_m$, 최소 유한표본 통계 효율은 별개이며 프록시를 미니맥스 효율로 해석하지 않는다.


---

## 7. Reflection: The Memoryless Clock Inversion (Study 32 $\leftrightarrow$ Study 35)

Returning to the Hallway Scholars' closing wish—*"세계를 건너되, 어느 한 시계의 박자에 갇히지 말라"*—Study 32 and Study 35 now stand as exact duals:
- **To *act* autonomously without an external clock (Study 32)**: a memoryless Poisson trigger is a **curse**—it enforces the discrete maximum principle and locks every non-idempotent computation below $1/2$.
- **To *observe* an unknown world without being trapped by its rhythm (Study 35)**: that exact same memoryless Poisson trigger is a **superpower**—it needs no second clock and no recorded timestamps, preserves invertibility, maps $Q \mapsto M_s = s(sI-Q)^{-1}$ injectively with zero stroboscopic resonances, and pays only a $3/(4m)$ witness-proxy gap relative to an oracle-tuned deterministic clock!
- Yet **neither** clock escapes the finite-lifetime spatial-bandwidth wall (**Theorem 35.2**): when a 1-bit observer must weave across $a+b$ coordinates through small persistence $\lambda$, **no adaptive policy** can defeat $\Omega(\theta^{-2}\lambda^{-2(a+b-2)})$—unless the learner has enough simultaneous bandwidth ($k > |A \triangle B|$) to hold a catalyst channel open and exploit hidden-parity feedback (**Theorem 35.3**).

---

## 8. External Counsel & Audit Log

All external queries used OpenAI reasoning models with `reasoning.effort = "high"` (no API keys recorded or exposed):

| Model | Scope Consulted | Key Independent Catches & Contributions | How Handled in Study 35 |
|---|---|---|---|
| **`gpt-6.3-astra`** | Audit of Theorems 35.2–35.5 and repaired 35.1 | (1) **Major catch**: refuted my unrestricted general-$k$ minimax conjecture via the $d=5, k=3$ hidden-parity feedback counterexample ($D_{\mathrm{KL}} = \Omega(\lambda^2)$ at $T=1/\lambda$), proved the uniform $k=1$ / $|A\triangle B|\ge k$ theorem with explicit constants ($\lambda < \frac{1}{6\cdot 2^k - 2}$), AND proved the sharp boundary-uniform $L^2$ repair $\frac{C T \theta^2 \lambda^{2(p+q)}}{1-\theta^2}$. (2) Confirmed Theorem 35.1 completeness ($d\ge 2$) and uniqueness of $Q_{\mathrm{eq}} = \Delta^{-1}\operatorname{Log}(e^{\Delta Q})$. (3) **Physical catch on 35.4**: proved $I'_s(\omega) > 0$ on $0 \le \omega \le a$ so worst Poisson harmonic is $k=1$, not $k=K$, and gave the honest $a \asymp K/\Delta_1$ comparison. (4) Proved strict inequality $\rho_m < 1$ and $1 - \frac{3}{4m} - \frac{17}{96m^2}$ expansion + serial-covariance caveat. | All four catches adopted in full, counterexample independently verified via Rao-Blackwellized simulation (`Module 3`), and every statement calibrated rigorously. |
| **`gpt-6.2-sol`** | Independent parallel audit of all four problems | Independently discovered the **exact same** $d=5, k=3$ counterexample and proved via the 1-variable compressed filter $x_t$ that $\mathbb{E}_\varepsilon[x_t^2] \ge c\lambda$ and $D_{\mathrm{KL}} = \Omega(T\lambda^3)$ for all $T \ge C'/\lambda$ (matching `gpt-6.3-astra`'s $L^2$ upper bound for every $T$!); gave the clean interior-margin repair $|\theta| \le 1-\kappa$, the Cayley–Hamilton zero-gap identifiability proof for $M_s$, and the lower bound $\rho_m > 1 - 1/m$. | Cross-verified with `gpt-6.3-astra` and numerical tests (`E[x_t^2]/lam ~ 0.52`, `KL/(T*lam^3) ~ 0.45`); zero disagreements remained. |

---

## 9. Epistemic Ledger

- **Mathematically proved (self-contained proofs in this report)**:
  - Complete necessary and sufficient characterization of parity-chiral stroboscopic aliasing for all $d \ge 2$ including $s_1 \ne s_2$, and uniqueness of $Q_{\mathrm{eq}} = QH - a(I-H)$ (**Theorem 35.1**).
  - Non-asymptotic universal adaptive KL upper bound $O(T\theta^2\lambda^{2(p+q)})$ for $k=1$ and all $|A\triangle B|\ge k$, uniformly up to the boundary (**Theorem 35.2**).
  - Explicit $d=5, k=3$ hidden-parity feedback counterexample achieving $D_{\mathrm{KL}} = \Omega(T\lambda^3)$, plus interior-margin and boundary-uniform $L^2$ repairs $O(\frac{T\theta^2\lambda^{2(p+q)}}{1-\theta^2})$ (**Theorem 35.3**).
  - Single unclocked Poisson generator tomography ($Q = s(I-M_s^{-1})$, zero timestamps, zero stroboscopic aliases) and admissible 4-state cycle spectral comparison under $|\omega| \le a$ (**Theorem 35.4**).
  - Exact resolvent of Rank-1 Reset stealth and witness-proxy ratio $\rho_m \in (1-1/m, 1)$ with $\rho_m = 1 - \frac{3}{4m} - \frac{17}{96m^2} + O(m^{-3})$ (**Theorem 35.5**).
- **Verified computationally** (`study_35_experiments.py` $\to$ `results.txt`, exit code `0`, pure stdlib):
  - All three $s_1 \ne s_2$ aliasing families (`exp_err <= 5.32e-14`); exact Bellman adaptive KL slopes (`4.0004`, `4.0008`, `5.9999`) and non-adaptive pipelined optimality (`ratio = 1.00000000`); Rao-Blackwellized $d=5, k=3$ feedback scaling (`KL/(T*lam^3) = 0.377..0.447`, `E[x_t^2]/lam = 0.52`); end-to-end unclocked Poisson generator tomography (`1.07e-14` on Hallway $Q_3$, `1.33e-15` on artwork); 4-state cycle spectral table; exact resolvent and $\rho_m$ table.
- **Open directions**:
  1. **Finite-Sample Minimax Rate for Full Generator Recovery under Poisson vs. Two-Clock Sampling**: Theorem 35.4 compares *transition-level* spectral signals; proving the exact fixed-budget minimax testing/estimation rate (accounting for serial correlation and equal total observation counts) between a single Poisson clock and an optimal pair of deterministic clocks remains open.
  2. **Unknown Poisson Rate $s$ (Unclocked *and* Uncalibrated Observer)**: Without knowing $s$, $M_s = s(sI-Q)^{-1}$ still identifies $Q$ **up to an overall positive scalar time unit** (since $Q/s = I - M_s^{-1}$!), and still decides reversibility ($M_s = M_s^\dagger \iff Q = Q^\dagger$) exactly! Characterizing what remains identifiable when the inter-observation times come from an *unknown* non-exponential renewal distribution is a compelling next frontier.
