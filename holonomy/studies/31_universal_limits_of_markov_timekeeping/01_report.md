# Study 31: Universal Limits of Markov Timekeeping — Convex-Order Optimality, the Thermodynamic Entropy-Production Wall, and the Exponential Symmetry Gap

> **Core Discovery:** How accurately can an arbitrary $B$-state continuous-time Markov chain $(Q, \mu_0)$ estimate an unknown exponential elapsed time $T \sim \mathrm{Exp}(1)$ from its current state $S(T)$ alone? **Two independent physical resources—state-space capacity $B$ and thermodynamic entropy production $\Sigma := \mathbb{E}[\Delta S_{\mathrm{tot}}(T)]$—separately govern the exact fundamental limit:**

> **정오의 날 추보 · 시금석 독립 심사 (2026-12-22 · `HOL-001-10`):** §4 L180의 Study 28 하한 재인용에 정리 28.4의 가정(순환 또는 상수-모듈러스 고유벡터)이 누락되어 있습니다(일반 정상 사슬은 정리 28.3 적용; 본 보고서의 정리 31.1–31.3은 영향 없음). [정오 색인](../../ERRATA.md)
> $$\boxed{\;V(Q, \mu_0) \;:=\; \mathbb{E}\big[\mathrm{Var}(T \mid S(T))\big] \;\ge\; \max\!\left\{\, V_B^*,\;\; \frac{1}{1 + \frac{1}{2}\,\mathbb{E}[\Delta S_{\mathrm{tot}}(T)]} \,\right\}\;}$$
>
> 1. **Theorem 31.1 (Convex-Order Dominance & Exact Uniqueness of the Pure-Birth Clock):** For *every* $B$-state CTMC $(Q, \mu_0)$ (arbitrary cycles, forks, skips, backward edges, complex eigenvalues, or random initialization), the matched-marginal pure-birth chain starting at state $0$ with rates $q_{i, i+1} = S_{i+1}/p_i$ dominates $(Q, \mu_0)$ in **convex order**:
>    $$\mathbb{E}\big[T \,\big|\, S(T)\big] \;\preceq_{\mathrm{cx}}\; \mathbb{E}\big[T \,\big|\, S_{\mathrm{PB}}(T)\big].$$
>    Hence pure-birth chains maximize *every* convex functional of the posterior mean (variance, log-time risk $-\ln x$, cubic moments $x^3$, etc.) at every prescribed stopped distribution $p$. Taking $\phi(x) = x^2$ proves $V(Q, \mu_0) \ge V_B^*$ universally, where $V_1^* = 1$ and $V_B^* = V_{B-1}^* - (V_{B-1}^*)^2/4 = \frac{4}{B + \ln B + O(1)}$ (exact $+1$ logarithmic coefficient!), **uniquely** achieved (up to relabeling) by the deterministic-start inhomogeneous pure-birth chain $q_{r, r+1}^* = \frac{2}{V_{B-1-r}^*} - 1$. This settles Study 30's open general-automaton conjecture completely and establishes an unconditional $\Theta(1/B)$ vs. $\Theta(1/B^2)$ gap between *all* $B$-state Markov clocks and $B$-bin offline quantization.
> 2. **Theorem 31.2 (Universal Entropy-Production & Reversible Free-Energy Wall):** Combining a 4-line Bayesian Cramér–Rao bound with a current-matched path perturbation proves $V(Q, \mu_0) \ge \big(1 + \frac{1}{2}\mathbb{E}[\Delta S_{\mathrm{tot}}(T)]\big)^{-1}$ for *every* finite-state CTMC. For reversible (detailed-balance) CTMCs with strictly positive equilibrium $\pi$, $\mathbb{E}[\Delta S_{\mathrm{tot}}(T)] \le D_{\mathrm{KL}}(\mu_0 \| \pi) =: F_0$, yielding $V(Q, \mu_0) \ge \big(1 + \frac{1}{2} F_0\big)^{-1}$ **independently of state count $B$, graph topology, or spectral gap** (e.g., $F_0 = 1 \implies V \ge 2/3$ even as $B \to \infty$!).
> 3. **Theorem 31.3 (Exponential State-Count Separation of Symmetric vs. Driven Clocks):** For symmetric CTMCs ($Q = Q^\top$, uniform $\pi = \mathbf{1}/B$), $F_0 \le \ln B$ forces $V \ge (1 + \frac{1}{2}\ln B)^{-1}$. Conversely, embedding an $m = \lfloor \log_2 B \rfloor$-dimensional symmetric Ehrenfest hypercube $\{0, 1\}^m$ achieves $\limsup_{m\to\infty} m V_{\mathrm{cube}}(m) \le 16$, proving $V_{\mathrm{sym}}^*(B) = \Theta(1/\ln B)$ (and parallel biased switches prove $V_{\mathrm{rev}}^*(F) = \Theta(1/F)$). Consequently, achieving target error $\varepsilon$ requires **$B_{\mathrm{sym}}(\varepsilon) = e^{\Theta(1/\varepsilon)}$** symmetric states versus **$B_{\mathrm{driven}}(\varepsilon) = \Theta(1/\varepsilon)$** driven/energy-cascaded states—an **exponential state-space separation** (and a $\Theta(B/\ln B)$ variance ratio at fixed $B$).

---

## 1. Motivation: From Study 30's Open Question to Two Universal Laws

In [Study 30](../30_pythagorean_arrow_of_time_and_retrodiction_ladder/01_report.md), we showed that long-dwell retrodiction reduces to estimating an unknown elapsed time $T \sim \mathrm{Exp}(1)$ from a $B$-state internal Markov clock $S(T)$: deterministic automata stagnate at $V \to 1$ ($B^0$), offline $B$-bin oracles reach Panter–Dite $\frac{9}{4 B^2}$ ($B^{-2}$), and feed-forward stochastic clocks achieve $V_B^* \sim 4/B$ ($B^{-1}$). In their post-push review of Study 30, the Hallway Scholars proved via a Z-channel erasure argument that backward transitions cannot improve $B = 2$.

Two fundamental questions remained open:
1. **Can *any* general $B$-state CTMC $(Q, \mu_0)$—with cycles, forks, skips, backward jumps, or complex eigenvalues—beat $V_B^*$?** (An Aldous–Shepp-style universal optimality question, but for Bayesian posterior estimation at an external exponential stop rather than absorption-time coefficient of variation!)
2. **What is the thermodynamic price of Markovian timekeeping?** Our optimal pure-birth clock $V_B^*$ is infinitely irreversible ($\Sigma = +\infty$). What happens if a clock obeys detailed balance ($\pi_i Q_{ij} = \pi_j Q_{ji}$) with bounded initial free energy $F_0 = D_{\mathrm{KL}}(\mu_0 \| \pi)$, or has uniform equilibrium ($Q = Q^\top$, zero energy bias, $F_0 \le \ln B$)?

Both questions turn out to have exact, universal, closed-form answers.

---

## 2. Mathematical Theory

### 2.1 Resolvent Representation & Exact Flux–Dirichlet Identity

Let $S(t)$ be a continuous-time Markov chain on $\{0, \dots, B-1\}$ with generator $Q$ ($Q_{ij} \ge 0$ for $i \ne j$, $Q\mathbf{1} = \mathbf{0}$) and initial distribution $\mu_0$, stopped at an independent $T \sim \mathrm{Exp}(1)$. Let $M := (I - Q)^{-1} = \int_0^\infty e^{-t} e^{tQ}\,dt$ (a stochastic matrix: $M \ge 0, M\mathbf{1} = \mathbf{1}$). The stopped marginal distribution $p$ and first-moment vector $m$ satisfy
$$p^\top = \mu_0^\top M, \qquad m^\top = \int_0^\infty t e^{-t} \mu_0^\top e^{tQ}\,dt = \mu_0^\top M^2 = p^\top M.$$
Discard unreachable states ($p_j = 0$, leaving $B' \le B$ states; since $V_B^*$ strictly decreases with $B$, proving lower bounds for $B'$ implies them for $B$). For each reachable state $j$, the posterior mean is $\hat{t}_j := \mathbb{E}[T \mid S(T) = j] = m_j / p_j > 0$, and the optimal Bayesian estimation variance is
$$V(Q, \mu_0) \;:=\; \mathbb{E}\big[\mathrm{Var}(T \mid S(T))\big] \;=\; 2 - \sum_j p_j \hat{t}_j^2 \;=\; 1 - \chi^2\!\big(p^\top M \,\|\, p^\top\big).$$
Writing the probability fluxes $F_{ij} := p_i Q_{ij} \ge 0$ ($i \ne j$), multiplying $p^\top(I - Q) = \mu_0^\top$ and $m^\top(I - Q) = p^\top$ out componentwise yields the two exact balance laws:
$$p_j + \sum_{k \ne j} F_{jk} = \mu_{0, j} + \sum_{i \ne j} F_{ij} \quad \text{(M1)}, \qquad \hat{t}_j\!\left(p_j + \sum_{k \ne j} F_{jk}\right) = p_j + \sum_{i \ne j} \hat{t}_i F_{ij} \quad \text{(M2)}.$$

**Proposition 31.0 (Exact Flux–Dirichlet Identity & Elementary $1/B$ Wall).** *For every $B$-state CTMC $(Q, \mu_0)$:*
$$V(Q, \mu_0) \;=\; \sum_{j} \mu_{0, j}\,\hat{t}_j^2 \;+\; \sum_{i \ne j} F_{ij}(\hat{t}_j - \hat{t}_i)^2 \;\ge\; \frac{1}{1 + \sum_{k=1}^{B'-1} S_k} \;\ge\; \frac{1}{B}.$$

*Proof:* Subtracting $\hat{t}_j \cdot \text{(M1)}$ from (M2) gives $\mu_{0, j}\hat{t}_j + \sum_{i \ne j} F_{ij}(\hat{t}_j - \hat{t}_i) = p_j$. Multiplying by $2\hat{t}_j$, summing over $j$, using $\sum_j p_j \hat{t}_j = 1$ and $\sum_j (p_j - \mu_{0, j})\hat{t}_j^2 = \sum_{i \ne j} F_{ij}(\hat{t}_j^2 - \hat{t}_i^2)$ (from (M1) times $\hat{t}_j^2$) gives $\sum_j p_j \hat{t}_j^2 + \sum_j \mu_{0, j}\hat{t}_j^2 + \sum_{i \ne j} F_{ij}(\hat{t}_j - \hat{t}_i)^2 = 2$, establishing the Flux–Dirichlet identity. Ordering states $\hat{t}_0 \le \dots \le \hat{t}_{B'-1}$ with increments $\Delta_k := \hat{t}_k - \hat{t}_{k-1} \ge 0$ and upper tails $S_k := \sum_{j \ge k} p_j \in (0, 1]$, expanding each squared displacement into nonnegative increments gives $\sum_j \mu_{0,j}\hat{t}_j^2 \ge \hat{t}_0^2 + \sum_{k=1}^{B'-1}\big(\sum_{j \ge k}\mu_{0,j}\big)\Delta_k^2$ and $\sum_{i \ne j} F_{ij}(\hat{t}_j - \hat{t}_i)^2 \ge \sum_{k=1}^{B'-1}(\Phi_k^+ + \Phi_k^-)\Delta_k^2 \ge \sum_{k=1}^{B'-1}(\Phi_k^+ - \Phi_k^-)\Delta_k^2$, where $\Phi_k^+ := \sum_{i < k \le j} F_{ij}$ and $\Phi_k^- := \sum_{j < k \le i} F_{ij}$. By (M1) summed over $\{k, \dots, B'-1\}$, $\Phi_k^+ - \Phi_k^- + \sum_{j \ge k}\mu_{0, j} = S_k$, so $V \ge \hat{t}_0^2 + \sum_{k=1}^{B'-1} S_k \Delta_k^2$. Since $1 = \sum_j p_j \hat{t}_j = \hat{t}_0 + \sum_{k=1}^{B'-1} S_k \Delta_k$, weighted Cauchy–Schwarz yields $V \ge \big(1 + \sum_{k=1}^{B'-1} S_k\big)^{-1} \ge 1/B$. $\blacksquare$

---

### 2.2 Theorem 31.1 — Convex-Order Dominance & Exact Uniqueness of the Pure-Birth Clock

**Theorem 31.1 (Convex-Order Optimality of Pure-Birth Clocks).** *Let $(Q, \mu_0)$ be any $B$-state CTMC with reachable stopped distribution $p = (p_0, \dots, p_{B'-1})$ ordered by increasing posterior means $\hat{t}_0 \le \dots \le \hat{t}_{B'-1}$, and let $S_{\mathrm{PB}}$ be the pure-birth chain starting deterministically at $0$ with nearest-neighbor rates $q_{i, i+1} := S_{i+1}/p_i$ ($i = 0, \dots, B'-2$, where $S_k = \sum_{j \ge k} p_j$).*
1. *(Prescribed-Marginal Convex-Order Dominance)* $S_{\mathrm{PB}}(T)$ has the **exact same** stopped distribution $p$, and
   $$\mathbb{E}\big[T \,\big|\, S(T)\big] \;\preceq_{\mathrm{cx}}\; \mathbb{E}\big[T \,\big|\, S_{\mathrm{PB}}(T)\big].$$
   Hence for **every** convex function $\phi : (0, \infty) \to \mathbb{R}$, $\mathbb{E}[\phi(\mathbb{E}[T \mid S(T)])] \le \mathbb{E}[\phi(\mathbb{E}[T \mid S_{\mathrm{PB}}(T)])]$.
2. *(Exact Universal Variance Minimum & Uniqueness)* Taking $\phi(x) = x^2$ gives
   $$V(Q, \mu_0) \;\ge\; V_B^*, \qquad V_1^* = 1, \quad V_B^* = V_{B-1}^* - \frac{(V_{B-1}^*)^2}{4} = \frac{4}{B + \ln B + O(1)}.$$
   Equality $V(Q, \mu_0) = V_B^*$ holds **if and only if** (up to state relabeling) $\mu_0 = e_0$ and $Q$ is the pure-birth chain with rates $q_{r, r+1}^* = \frac{2}{V_{B-1-r}^*} - 1$ ($r = 0, \dots, B-2$).

#### Proof
**(1) Moment-Flux Cut Inequality & Convex Order (`gpt-6.3-astra`).** Define $H_k := \sum_{j=k}^{B'-1} p_j(\hat{t}_j - 1)$ for $k = 0, \dots, B'-1$ (so $H_0 = 0$). Rewriting (M2) as $p_j(\hat{t}_j - 1) = \sum_{i \ne j} F_{ij}\hat{t}_i - \sum_{r \ne j} F_{jr}\hat{t}_j$ and summing over the upper set $U_k = \{k, \dots, B'-1\}$ cancels all internal edges in $U_k$, leaving the exact cut identity
$$H_k \;=\; \sum_{i < k \le j} F_{ij}\hat{t}_i - \sum_{j < k \le i} F_{ij}\hat{t}_i.$$
Since $\hat{t}_i \le \hat{t}_{k-1}$ for $i < k$, $\hat{t}_i \ge \hat{t}_{k-1}$ for $i \ge k$, and $\hat{t}_{k-1} > 0$, we obtain
$$H_k \;\le\; \hat{t}_{k-1}\big(\Phi_k^+ - \Phi_k^-\big) \;=\; \hat{t}_{k-1}\!\left(S_k - \sum_{j \ge k}\mu_{0, j}\right) \;\le\; S_k\,\hat{t}_{k-1}. \tag{1}$$
Substituting $p_{k-1}\hat{t}_{k-1} = H_{k-1} - H_k + p_{k-1}$ into $p_{k-1} H_k \le S_k (p_{k-1}\hat{t}_{k-1})$ and using $p_{k-1} + S_k = S_{k-1}$ gives
$$\frac{H_k}{S_k} \;\le\; \frac{H_{k-1}}{S_{k-1}} + \frac{p_{k-1}}{S_{k-1}} \qquad (k = 1, \dots, B'-1).$$
Now for the pure-birth chain $S_{\mathrm{PB}}$ with $q_{i, i+1} = S_{i+1}/p_i$ starting at $0$, competing exponential risks give transition probability $\frac{q_{i, i+1}}{1 + q_{i, i+1}} = \frac{S_{i+1}}{S_i}$, so $\Pr(S_{\mathrm{PB}}(T) \ge k) = \prod_{i=0}^{k-1} \frac{S_{i+1}}{S_i} = S_k$ (identical stopped distribution $p$!). Moreover, every step in (1) holds with **equality** for $S_{\mathrm{PB}}$, with strictly increasing posterior means $\hat{t}_j^{\mathrm{PB}} = \sum_{r=0}^j \frac{p_r}{S_r}$ ($j < B'-1$) and $\hat{t}_{B'-1}^{\mathrm{PB}} = 1 + \sum_{r=0}^{B'-2}\frac{p_r}{S_r}$. Inducting from $H_0 = H_0^{\mathrm{PB}} = 0$ yields $H_k \le H_k^{\mathrm{PB}}$ for all $k$. Because both $X = \mathbb{E}[T \mid S(T)]$ and $Y = \mathbb{E}[T \mid S_{\mathrm{PB}}(T)]$ have mean $1$ and share the same ordered positive quantile grid $u_k = 1 - S_k$, their upper integrated quantile functions $U_X(w) = \int_w^1 F_X^{-1}(u)\,du$ and $U_Y(w) = \int_w^1 F_Y^{-1}(u)\,du$ are piecewise linear between consecutive $u_k$ and satisfy $U_X(u_k) = (1 - u_k) + H_k \le (1 - u_k) + H_k^{\mathrm{PB}} = U_Y(u_k)$ at every breakpoint. Hence $U_X(w) \le U_Y(w)$ for all $w \in [0, 1]$, which is equivalent to convex order $X \preceq_{\mathrm{cx}} Y$. *(Note: `gpt-6.2-sol` also supplied an independent dual-certificate proof via $r_j = \min\{2, (1-d)r_{j+1} + d^2\}$ directly proving $\sum p_j \hat{t}_j^2 \le 2 - V_B^*$.)*

**(2) DP Optimum, Uniqueness, & Asymptotics.** On a $B$-state pure-birth chain starting at $0$ with first exit probability $1 - x = \frac{q_{01}}{1 + q_{01}}$ (so stopping at $0$ has probability $x = \frac{1}{1+q_{01}} \in (0, 1]$), the first holding time is $\mathrm{Exp}(1 + q_{01})$ (variance $x^2$), independent of whether killing or jumping wins; after a jump, the residual problem starts afresh on $B - 1$ states. Hence
$$V_B^* \;=\; \min_{0 \le x \le 1}\big\{x^2 + (1 - x)V_{B-1}^*\big\} \;=\; V_{B-1}^* - \frac{(V_{B-1}^*)^2}{4},$$
whose strictly convex objective uniquely selects $x^* = V_{B-1}^*/2$ (equivalently $q_{01}^* = \frac{2}{V_{B-1}^*} - 1$).

For **uniqueness** over all $B$-state CTMCs: suppose $V(Q, \mu_0) = V_B^*$. Strict decrease of $V_B^*$ forces $B' = B$ (no unused states). Since $X \preceq_{\mathrm{cx}} Y$ and $\mathbb{E}[X^2] = \mathbb{E}[Y^2]$ (strict convexity of $x^2$ via integrated quantiles / Strassen martingale coupling), $X$ and $Y$ must have the **same distribution**. Because both distributions share the same ordered positive probability grid $p_0, \dots, p_{B-1}$, their ordered conditional means coincide coordinatewise: $\hat{t}_j = \hat{t}_j^{\mathrm{PB}}$, which are strictly increasing ($\hat{t}_0 < \hat{t}_1 < \dots < \hat{t}_{B-1}$) and strictly positive ($\hat{t}_0 > 0$). Hence $H_k = H_k^{\mathrm{PB}}$ at every cut $k = 1, \dots, B-1$, forcing equality throughout (1):
- Strict positivity $\hat{t}_{k-1} > 0$ forces $\sum_{j \ge k} \mu_{0, j} = 0$ for all $k \ge 1 \implies \mu_0 = e_0$.
- Strict ordering $\hat{t}_i > \hat{t}_{k-1}$ ($i \ge k$) forces every backward crossing $F_{ij} = 0$ ($i > j$).
- Strict ordering $\hat{t}_i < \hat{t}_{k-1}$ ($i < k-1$) forces every forward skip $F_{ij} = 0$ ($i + 1 < j$).

Thus only nearest-neighbor forward transitions survive, and mass balance uniquely determines $q_{r, r+1} = q_{r, r+1}^*$.

Finally, for the **exact asymptotics** (`gpt-6.3-astra`), set $w_n := 4 / V_n^*$ ($w_1 = 4$). The recurrence becomes
$$w_{n+1} = \frac{4}{V_n^*(1 - V_n^*/4)} = \frac{w_n}{1 - 1/w_n} = w_n + 1 + \frac{1}{w_n - 1}.$$
Since $w_n \ge n + 3$, summing gives $w_n = n + O(\ln n)$; substituting back yields $\frac{1}{w_n - 1} = \frac{1}{n} + O(\ln n / n^2)$, whose remainder is summable. Hence $w_B = B + \ln B + O(1)$ and $V_B^* = \frac{4}{B + \ln B + O(1)}$ with exact logarithmic coefficient $+1$. $\blacksquare$

---

### 2.3 Theorem 31.2 — Universal Entropy-Production & Reversible Free-Energy Clock Wall

Let $\mu(t) = \mu_0^\top e^{tQ}$ be the time-$t$ state law, $a_{ij}(t) := \mu_i(t) Q_{ij}$ the edge flux, $\sigma(t) := \sum_{i < j} (a_{ij}(t) - a_{ji}(t))\ln\frac{a_{ij}(t)}{a_{ji}(t)}$ the instantaneous total entropy-production rate (with $+\infty$ if any reachable edge is strictly one-way), and
$$\Sigma \;:=\; \mathbb{E}\big[\Delta S_{\mathrm{tot}}(T)\big] \;=\; \int_0^\infty e^{-t}\!\left(\int_0^t \sigma(s)\,ds\right) dt \;=\; \int_0^\infty e^{-s}\sigma(s)\,ds.$$

**Theorem 31.2 (Universal Thermodynamic Clock Wall).** *For every finite-state CTMC $(Q, \mu_0)$:*
1. *(Bayesian Cramér–Rao Inequality)* Letting $I_F(t) := \sum_{j : \mu_j(t) > 0} \frac{\dot{\mu}_j(t)^2}{\mu_j(t)}$, we have $\int_0^\infty t^2 e^{-t} I_F(t)\,dt \le \max_i(-Q_{ii}) < \infty$ and
   $$V(Q, \mu_0) \;\ge\; \frac{1}{1 + \int_0^\infty t^2 e^{-t} I_F(t)\,dt}.$$
2. *(Universal Entropy-Production Wall)* Without assuming reversibility,
   $$V(Q, \mu_0) \;\ge\; \frac{1}{1 + \frac{1}{2}\,\mathbb{E}\big[\Delta S_{\mathrm{tot}}(T)\big]}.$$
3. *(Reversible Free-Energy Wall)* If $Q$ obeys detailed balance with respect to a strictly positive equilibrium distribution $\pi$ ($\pi_i Q_{ij} = \pi_j Q_{ji}$), then $\Sigma = D_{\mathrm{KL}}(\mu_0 \| \pi) - \mathbb{E}[D_{\mathrm{KL}}(\mu(T) \| \pi)] \le D_{\mathrm{KL}}(\mu_0 \| \pi) =: F_0$, and consequently
   $$V(Q, \mu_0) \;\ge\; \frac{1}{1 + \frac{1}{2}\, D_{\mathrm{KL}}(\mu_0 \| \pi)},$$
   **independently of state count $B$, graph topology, or spectral gap.**

#### Proof
**(1)** Discard unreachable states. For every reachable state $j$ at directed graph distance $d_j \ge 0$ from $\operatorname{supp}(\mu_0)$, analyticity of $e^{tQ}$ gives $\mu_j(t) \sim c_j t^{d_j}$ as $t \to 0^+$, so $t\dot{\mu}_j(t)/\mu_j(t) \to d_j$ (bounded!) and $t e^{-t} \mu_j(t) \to 0$ at both $t \to 0^+$ and $t \to \infty$. Define the score $\psi(t, j) := (1 - t) + t\frac{\dot{\mu}_j(t)}{\mu_j(t)} = \frac{\partial_t(t e^{-t} \mu_j(t))}{e^{-t}\mu_j(t)}$. To verify global square-integrability cleanly (`gpt-6.3-astra`), apply the uniform speed tilt $Q^\theta := e^\theta Q$: its time-$t$ marginal is $\mu(e^\theta t)$ with derivative $t\dot{\mu}(t)$ at $\theta = 0$, while its path-space Fisher information is the expected jump count $\mathbb{E}[N_t] \le t \max_i(-Q_{ii})$, so Fisher data processing gives $t^2 I_F(t) \le t\max_i(-Q_{ii})$ and $\int_0^\infty t^2 e^{-t} I_F(t)\,dt \le \max_i(-Q_{ii}) < \infty$. Integration by parts gives $\mathbb{E}[(\hat{t}(S) - T)\psi(T, S)] = \sum_j \int_0^\infty t e^{-t}\mu_j(t)\,dt = 1$ (the $\hat{t}(j)$ boundary terms vanish at $0$ and $\infty$). Meanwhile, $\mathbb{E}[\psi^2] = \mathbb{E}[(1-T)^2] + 2\int_0^\infty t(1-t)e^{-t}\big(\sum_j \dot{\mu}_j(t)\big)\,dt + \int_0^\infty t^2 e^{-t} I_F(t)\,dt = 1 + \int_0^\infty t^2 e^{-t} I_F(t)\,dt$ (the cross term vanishes identically since $\sum_j \dot{\mu}_j(t) \equiv 0$). Cauchy–Schwarz yields $1 \le V(Q, \mu_0)\big(1 + \int_0^\infty t^2 e^{-t} I_F(t)\,dt\big)$.

**(2)** Assume $\Sigma < \infty$ (otherwise trivial; hence $Q_{ij} > 0 \iff Q_{ji} > 0$ on reachable edges). Freeze the bounded deterministic measurable skew-symmetric coefficients $c_{ij}(s) := \frac{a_{ij}(s) - a_{ji}(s)}{a_{ij}(s) + a_{ji}(s)} \in [-1, 1]$ ($0/0 := 0$) using the **unperturbed** law $\mu(s)$, and define the time-inhomogeneous current-matched perturbation $Q_{ij}^\theta(s) := Q_{ij} \exp(\theta c_{ij}(s))$ ($i \ne j$, diagonals reset so $Q^\theta(s)\mathbf{1} = \mathbf{0}$). At $\theta = 0$, the first-order forcing satisfies
$$\big(\mu(s)\,\partial_\theta Q^\theta(s)\big|_0\big)_j = \sum_{i \ne j}\big(a_{ij}(s) c_{ij}(s) - a_{ji}(s) c_{ji}(s)\big) = \sum_{i \ne j}(a_{ij}(s) - a_{ji}(s)) = \dot{\mu}_j(s).$$
Hence $u(s) := \partial_\theta \mu^\theta(s)\big|_0$ solves $\dot{u}(s) = u(s) Q + \dot{\mu}(s)$ with $u(0) = 0$, whose unique solution is $u(t) = t\dot{\mu}(t)$. On $[0, t]$, the Girsanov path score is the compensated jump martingale $L_t = \sum_{i \ne j}\int_0^t c_{ij}(s)\big(dN_{ij}(s) - \mathbf{1}_{S(s^-)=i} Q_{ij}\,ds\big)$, whose predictable quadratic variation gives exact path Fisher information
$$\mathbb{E}[L_t^2] = \int_0^t \sum_{i < j} \frac{\big(a_{ij}(s) - a_{ji}(s)\big)^2}{a_{ij}(s) + a_{ji}(s)}\,ds \;\le\; \frac{1}{2}\int_0^t \sigma(s)\,ds,$$
using the elementary inequality $(x - y)\ln(x/y) \ge 2(x - y)^2 / (x + y)$ for $x, y > 0$. By Fisher-information contraction under conditional expectation onto the endpoint $S(t)$ (since $\partial_\theta \mu^\theta(t)|_0 = t\dot{\mu}(t)$), $t^2 I_F(t) \le \mathbb{E}[L_t^2] \le \frac{1}{2}\int_0^t \sigma(s)\,ds$. Integrating against $e^{-t}\,dt$ yields $\int_0^\infty t^2 e^{-t} I_F(t)\,dt \le \frac{1}{2}\Sigma$, and substituting into (1) proves (2).

**(3)** Under detailed balance with strictly positive $\pi$, $-\frac{d}{ds} D_{\mathrm{KL}}(\mu(s) \| \pi) = \sum_{i < j}(a_{ij}(s) - a_{ji}(s))\ln\frac{a_{ij}(s)}{a_{ji}(s)} = \sigma(s)$. Integrating by parts against $e^{-s}\,ds$ gives $\Sigma = D_{\mathrm{KL}}(\mu_0 \| \pi) - \mathbb{E}[D_{\mathrm{KL}}(\mu(T) \| \pi)] \le D_{\mathrm{KL}}(\mu_0 \| \pi)$. $\blacksquare$

Combining Theorems 31.1 and 31.2 yields the two-resource lower bound:
$$V(Q, \mu_0) \;\ge\; \max\!\left\{\, V_B^*,\;\; \frac{1}{1 + \frac{1}{2}\,\mathbb{E}[\Delta S_{\mathrm{tot}}(T)]} \,\right\}.$$

---

### 2.4 Theorem 31.3 — Exponential State-Count Separation of Symmetric vs. Driven Clocks

**Theorem 31.3 (Matching Upper Bounds & Exponential Symmetry Gap).**
1. *(Symmetric $Q = Q^\top$ Clocks — Exact $\Theta(1/\ln B)$ Law)* Let $V_{\mathrm{sym}}^*(B) := \inf_{Q = Q^\top,\, \mu_0} V(Q, \mu_0)$ over all $B$-state symmetric CTMCs ($B \ge 2$; uniform $\pi = \mathbf{1}/B$ is always stationary). Then
   $$\frac{1}{1 + \frac{1}{2}\ln B} \;\le\; V_{\mathrm{sym}}^*(B) \;\le\; \frac{16\ln 2 + o(1)}{\ln B} \qquad (B \to \infty).$$
   Consequently, achieving target estimation error $\varepsilon \in (0, 1)$ requires **$B_{\mathrm{sym}}(\varepsilon) = e^{\Theta(1/\varepsilon)}$** symmetric states versus **$B_{\mathrm{driven}}(\varepsilon) = \Theta(1/\varepsilon)$** driven (pure-birth) states—an **exponential state-space separation** (and a $\Theta(B / \ln B)$ variance ratio at fixed $B$).
2. *(Reversible Energy-Budgeted Clocks — Exact $\Theta(1/F)$ Law)* Let $V_{\mathrm{rev}}^*(F) := \inf V(Q, \mu_0)$ over all finite reversible CTMCs with $D_{\mathrm{KL}}(\mu_0 \| \pi) \le F$. Then
   $$\frac{1}{1 + \frac{1}{2} F} \;\le\; V_{\mathrm{rev}}^*(F) \;\le\; \frac{\frac{45}{4}\ln 3 + o(1)}{F} \approx \frac{12.36 + o(1)}{F} \qquad (F \to \infty).$$

#### Proof
**(1) Symmetric Lower & Hypercube Upper Bound.** For any symmetric $Q = Q^\top$, $\mathbf{1}^\top Q = \mathbf{0}$, so uniform $\pi = \mathbf{1}/B$ satisfies detailed balance and $F_0 = D_{\mathrm{KL}}(\mu_0 \| \mathbf{1}/B) \le \ln B$; Theorem 31.2(3) gives the lower bound immediately. For the upper bound ($B \ge 4$, so $m := \lfloor \log_2 B \rfloor \ge 2$; $B = 2, 3$ are bounded by $V_{\mathrm{sym}}^*(2) \le 0.91$), embed the $m$-dimensional Ehrenfest hypercube $\{0, 1\}^m$ on $2^m \le B$ states with per-coordinate flip rate $1/8$ (total switch relaxation rate $w = 1/4$) and leave the remaining $B - 2^m$ states disconnected with zero initial mass (preserving $Q = Q^\top$ and uniform stationarity $\mathbf{1}^\top Q = \mathbf{0}$, though not uniqueness of $\pi$). Initialize deterministically at the all-zero corner $\mathbf{0} \in \{0, 1\}^m$. By coordinate independence, the Hamming weight $K(t) \in \{0, \dots, m\}$ given $T = t$ satisfies $K(t) \sim \mathrm{Binom}(m, q(t))$ with $q(t) = \frac{1}{2}(1 - e^{-t/4})$. Fix any $\delta \in (0, 1/4)$, set $T_{\max} := \frac{3}{2}\ln m$, and define the capped estimator
$$\tilde{T}(K) \;:=\; -4\ln\!\Big(\max\!\big((1 - 2\delta) m^{-3/8},\; 1 - 2K/m\big)\Big) \;\in\; \big[0,\; \tfrac{3}{2}\ln m - 4\ln(1-2\delta)\big].$$
Split the mean-squared error $\mathbb{E}[(\tilde{T}(K) - T)^2] \ge V(Q, e_{\mathbf{0}})$ across three events:
- **Event 1 ($T > T_{\max}$):** $\mathbb{E}[(T - \tilde{T})^2 \mathbf{1}_{T > T_{\max}}] = O\big((\ln m)^2 e^{-T_{\max}}\big) = O\big((\ln m)^2 m^{-3/2}\big) = o(1/m)$.
- **Event 2 ($T \le T_{\max}$ and $|K/m - q(T)| \ge \delta e^{-T/4}$):** By Hoeffding's inequality, for each $t \le T_{\max}$, $\Pr(|K/m - q(t)| \ge \delta e^{-t/4} \mid T = t) \le 2\exp(-2 m \delta^2 e^{-t/2}) \le 2\exp(-2\delta^2 m^{1/4})$, contributing $O\big((\ln m)^2 e^{-2\delta^2 m^{1/4}}\big) = o(1/m)$.
- **Event 3 ($T \le T_{\max}$ and $|K/m - q(T)| < \delta e^{-T/4}$):** Here $1 - 2K/m > (1 - 2\delta)e^{-t/4} \ge (1 - 2\delta) m^{-3/8}$ (never hits the cap!). By the Mean Value Theorem on $g(x) = -4\ln(1 - 2x)$ (which has $|g'(x)| = \frac{8}{1-2x} \le \frac{8}{1-2\delta} e^{t/4}$ throughout the interval between $q(t)$ and $K/m$),
  $$\mathbb{E}\big[(\tilde{T}(K) - t)^2 \mathbf{1}_{\mathrm{good}} \,\big|\, T = t\big] \;\le\; \frac{64}{(1 - 2\delta)^2} e^{t/2} \cdot \frac{q(t)(1 - q(t))}{m} \;=\; \frac{16}{(1 - 2\delta)^2 m}\big(e^{t/2} - 1\big).$$
  Integrating against $e^{-t}\,dt$ (using $\int_0^\infty e^{-t}(e^{t/2} - 1)\,dt = 1$) gives $\limsup_{m\to\infty} m V_{\mathrm{cube}}(m) \le \frac{16}{(1-2\delta)^2}$. Taking $m \to \infty$ **before** $\delta \downarrow 0$ yields $\limsup_{m\to\infty} m V_{\mathrm{cube}}(m) \le 16$, hence $V_{\mathrm{sym}}^*(B) \le \frac{16\ln 2 + o(1)}{\ln B}$.

**(2) Biased Reversible Parallel Switches ($\Theta(1/F)$).** For $F \ge 2\ln 3$, set $m := \lfloor F / \ln 3 \rfloor$ and take $m$ independent 2-state reversible switches ($0 \leftrightarrow 1$) with forward rate $u = 2/9$ and backward rate $v = 1/9$ ($g = u/v = 2$, $w = u + v = 1/3$, $\pi_0 = 1/3$, total initial free energy $F_0 = m\ln 3 \le F$). Starting at $\mathbf{0}$, the lumped count $K(t) \sim \mathrm{Binom}(m, q(t))$ with $q(t) = \frac{2}{3}(1 - e^{-t/3})$ is an $(m+1)$-state reversible birth–death chain. Using the same 3-event Hoeffding proof on $\tilde{T}(K) := -3\ln\!\big(\max((1 - \frac{3}{2}\delta) m^{-3/8},\; 1 - \frac{3}{2}K/m)\big)$ with $T_{\max} = \frac{9}{8}\ln m$ (so $e^{-T_{\max}} = m^{-9/8} = o(1/m)$ and $m e^{-2 T_{\max}/3} = m^{1/4} \to \infty$) gives $|g'(x)| \le \frac{9}{2(1 - 3\delta/2)} e^{t/3}$ and exact Binomial variance $q(t)(1-q(t))/m = \frac{2}{9m}(1 - e^{-t/3})(1 + 2e^{-t/3})$, hence
$$\limsup_{m \to \infty} m V_{\mathrm{rev}}(m) \;\le\; \frac{9}{2}\int_0^\infty e^{-t}\big(e^{2t/3} + e^{t/3} - 2\big)\,dt \;=\; \frac{9}{2}\!\left(3 + \frac{3}{2} - 2\right) \;=\; \frac{45}{4},$$
giving $V_{\mathrm{rev}}^*(F) \le \frac{45\ln 3 + o(1)}{4 F}$. $\blacksquare$

---

## 3. Experimental Verification (`experiments/study_31_experiments.py`)

All four modules run in pure Python 3.12 with zero external dependencies; full output is archived in [`experiments/results.txt`](experiments/results.txt).

### 3.1 Module 1: Flux–Dirichlet Identity, Convex-Order Dominance & Multistart Sanity Check

- **200 Random General CTMCs ($B \in \{3, 4, 5, 6\}$: dense, strongly driven cyclic, sparse DAG+backward, reversible, random $\mu_0$):**
  - Max Flux–Dirichlet Identity error: **`7.33e-14`**.
  - Cut inequalities $H_k \le H_k^{\mathrm{PB}}$: **`879 / 879 PASS`**.
  - Convex-order dominance across **three** distinct convex functionals: $\phi(x) = x^2$ (`200/200 PASS`, all $V \ge V_B^*$), $\phi(x) = -\ln x$ (`200/200 PASS`), and $\phi(x) = x^3$ (`200/200 PASS`).
- **Unconstrained $B \times B$ Multistart Numerical Sanity Check (25 restarts per $B$, confirming Theorem 31.1):**
  - $B = 2$: exact $V_2^* = 0.75000000$, best found `0.75000000` (`+1.53e-14`).
  - $B = 3$: exact $V_3^* = 0.60937500$, best found `0.60937500` (`+8.28e-11`).
  - $B = 4$: exact $V_4^* = 0.51654053$, best found `0.51654053` (`+4.70e-11`).
  - $B = 5$: exact $V_5^* = 0.44983700$, best found `0.44983700` (`+3.59e-11`).

### 3.2 Module 2: Universal Thermodynamic Wall (`300 / 300 PASS` with $C^2$ $t = s^4$ Quadrature)

Using exact scaling-and-squaring matrix exponentials and $C^2$-smoothing $t = s^4$ composite Simpson quadrature ($N_s = 140$, $t \le 27.98$), we validated all nested bounds of Theorem 31.2 across 150 reversible and 150 driven irreversible random CTMCs ($B \in \{2, 3, 4, 5\}$):
- **Reversible CTMCs (150 tested):** `150/150 PASS` on Bayesian Cramér–Rao $V \ge (1 + J_F)^{-1}$, `150/150 PASS` on Entropy-Production Wall $V \ge (1 + \Sigma/2)^{-1}$, and `150/150 PASS` on Free-Energy Wall $V \ge (1 + F_0/2)^{-1}$. Quadrature cross-check against exact $F_0 - \mathbb{E}[D_{\mathrm{KL}}(\mu(T) \| \pi)]$: max relative / absolute error **`7.52e-06 / 2.61e-05`**. Max observed tightness $(1/V - 1)/(\Sigma/2) = 0.3856 \le 1$.
- **Driven Irreversible CTMCs (150 tested):** `150/150 PASS` on both Bayesian Cramér–Rao and Entropy-Production Wall. Max observed tightness $(1/V - 1)/(\Sigma/2) = 0.5016 \le 1$.

### 3.3 Module 3: Symmetric Hypercube ($B \le 2^{64}$) & Symmetric 1D Cascades vs. Driven $V_B^*$

| Exact Lumped Ehrenfest Hypercube ($Q = Q^\top, w = 1/4$) | $m = 2$ ($2^2$) | $m = 4$ ($2^4$) | $m = 8$ ($2^8$) | $m = 16$ ($2^{16}$) | $m = 32$ ($2^{32}$) | $m = 64$ ($2^{64}$) |
|---|---:|---:|---:|---:|---:|---:|
| $F = \ln B$ | $1.386$ | $2.773$ | $5.545$ | $11.090$ | $22.181$ | $44.361$ |
| Exact $V_{\mathrm{cube}}(m)$ | $0.867574$ | $0.767261$ | $0.625287$ | $0.459890$ | $0.304387$ | **$0.184040$** |
| Theorem 31.2 LB $(1 + \frac{1}{2}\ln B)^{-1}$ | $0.590616$ | $0.419060$ | $0.265070$ | $0.152784$ | $0.082711$ | $0.043139$ |
| $m \cdot V_{\mathrm{cube}}(m)$ (upper bound $\le 16$) | $1.7351$ | $3.0690$ | $5.0023$ | $7.3582$ | $9.7404$ | $11.7786$ |

On small $B \in \{2, 4, 8, 12, 16\}$, optimized symmetric 1D metastable cascades ($Q = Q^\top$) track $(1/V - 1)/\ln B \approx 0.143 \to 0.157$, already lagging behind the driven pure-birth optimum $V_B^*$ by `3.62×` at $B = 16$ (`0.6969` vs. `0.1925`), with the gap growing as $\Theta(B/\ln B)$ at fixed $B$ and exponentially in $1/\varepsilon$ for required states $B(\varepsilon)$.

### 3.4 Module 4: Two-Resource Tradeoff Sweep at Fixed $B = 8$ ($V_8^* = 0.327107$)

Sweeping bias ratio $g = u_r / v_r \in [1.05, 1000]$ along the $B = 8$ inhomogeneous birth–death family cleanly traces the crossover between the two independent walls:
- **Thermodynamic-limited regime ($g \in [1.05, 2.0]$):** $\Sigma$ grows from $1.3887$ to $3.2154$, and the Thermodynamic Wall $(1 + \Sigma/2)^{-1}$ (`0.5902 → 0.3835`) strictly exceeds the State-Capacity Wall `0.3271`, driving actual clock error down from `0.7862` to `0.5671`.
- **State-capacity-limited regime ($g \in [3.0, 1000]$):** Once $\Sigma \gtrsim 4.11$, $(1 + \Sigma/2)^{-1}$ drops below `0.3271`, and increasing dissipation from $\Sigma = 4.46$ to $\Sigma = 21.29$ pushes clock error asymptotically onto the immovable State-Capacity Wall (`0.4778 → 0.327506` vs. $V_8^* = 0.327107$).

---

## 4. Conceptual Synthesis: Closing the Arc of Studies 27–31

Study 31 unifies the entire second half of the Holonomy archive into a single, sharp structural law:
- **Study 27 (Diophantine Price):** Positive Markov representations of coherent oscillations pay a state-space price $N \sim (1-r)^{-1/3}$.
- **Study 28 (Thermodynamic Price):** Stationary positive phase memory pays an irreducible entropy-production price $\sigma \ge a_\infty \log\frac{1+a_\infty}{1-a_\infty}$.

> **[정오의 날 추보 · `HOL-001-10`]** 위 인용은 정리 28.4의 가정(**순환 행렬 또는 상수-모듈러스 고유벡터**)을 빠뜨렸다. Study 28 정리 28.1의 일반 정상 사슬은 $N=4, r=1/2$에서 $\sigma=0.0348 < 0.5493$으로 이 하한 아래에 놓이므로, 일반 정상 사슬에 대해서는 정리 28.3을 인용해야 한다.
- **Study 30 (Retrodiction Ladder):** Online timekeeping in long-dwell retrodiction separates deterministic automata ($B^0$), stochastic clocks ($B^{-1}$), and offline quantization ($B^{-2}$).
- **Study 31 (Universal Limits of Markov Timekeeping):** Every Markovian clock—regardless of graph topology, cycles, or complex eigenvalues—is squeezed from below by **two independent walls**:
  1. A **state-space wall** $V_B^* = \frac{4}{B + \ln B + O(1)}$ uniquely saturated by an inhomogeneous pure-birth cascade (stronger than variance: convex-order dominance over *all* convex posterior risks, complementing Aldous–Shepp's absorption-time theorem).
  2. A **thermodynamic wall** $(1 + \Sigma/2)^{-1}$ (and $(1 + F_0/2)^{-1}$ under detailed balance), rooted in current-tilted finite-time TUR / path-Fisher contraction (Dechant–Sasa, Shiraishi, Koyuk–Seifert). Without energy bias or irreversible driving ($Q = Q^\top$), a clock can only tell time by *entropic volume expansion* (e.g., an Ehrenfest hypercube or nested metastable wells), suffering an exponential state-space penalty $e^{\Theta(1/\varepsilon)}$ vs. $\Theta(1/\varepsilon)$!

---

## 5. External Model Consultation & Adversarial Referee Log

No API keys or secrets were printed, logged, or committed.

| Stage | Model | What Was Sent | Key Feedback Received | Our Independent Judgment & Action |
|---|---|---|---|---|
| **Pre-Study Counsel** | `gpt-6.3-astra` | Flux–Dirichlet identity, $1/B$ proof, numerical $V_B^*$ match, Bayesian Cramér–Rao bound, and reversible $\Theta(1/\ln B)$ observation | 1. **Proved Theorem 31.1 in full generality** via the moment-flux cut inequality & **convex-order dominance** $\mathbb{E}[T \mid S(T)] \preceq_{\mathrm{cx}} \mathbb{E}[T \mid S_{\mathrm{PB}}(T)]$.<br>2. **Proved Theorem 31.2** via current-matched path tilting ($t^2 I_F(t) \le \frac{1}{2}\int_0^t \sigma(s)\,ds$).<br>3. Flagged TUR literature context (Dechant–Sasa, Shiraishi, Koyuk–Seifert) and noted lower bound alone does not establish achievability. | **Independently verified every step line-by-line & accepted.** Extended Theorem 31.1 with our uniqueness proof, and proved the matching constructive upper bounds (Theorem 31.3) via the Ehrenfest hypercube & parallel biased switches. |
| **Pre-Study Counsel** | `gpt-6.2-sol` | Same prompt (independent query) | 1. Independently proved $V(Q, \mu_0) \ge V_B^*$ via a completely different **dual certificate** ($r_j = \min\{2, (1-d)r_{j+1} + d^2\}$).<br>2. Independently proved Theorem 31.2 via exponential current tilting $Q_{ij}\exp(\pm\theta\frac{a-b}{a+b})$.<br>3. Noted Aldous–Shepp contrast and achievability gap. | **Verified & cross-checked.** Having two completely independent proofs of Theorem 31.1 (convex-order vs. dual certificate) gives extraordinary confidence. |
| **Adversarial Referee** | `gpt-6.3-astra` | Full proof sketches of Theorems 31.1–31.3 + full `results.txt` | 1. **31.1:** Confirmed exact $+1$ coefficient on $\ln B$ via $w_{n+1} = w_n + 1 + \frac{1}{w_n-1}$; required closing uniqueness via strict convexity of $x^2$ under convex order $\implies$ equality in distribution.<br>2. **31.2:** Supplied cleaner global integrability proof via uniform speed tilt $Q^\theta = e^\theta Q \implies t^2 I_F \le t\max(-Q_{ii})$; required freezing $c_{ij}(s)$ on unperturbed $\mu(s)$ and strictly positive $\pi$; **rejected `2.34%` quadrature discrepancy** in Module 2.<br>3. **31.3:** Verified 3-event Hoeffding proof & $\limsup m V_{\mathrm{cube}} \le 16$ (taking $m\to\infty$ before $\delta\downarrow 0$, upper bound not proved limit); requested explicit biased-switch proof and exact framing of exponential separation in $B(\varepsilon)$ vs. $\Theta(B/\ln B)$ at fixed $B$. | **Accepted every single critique!** Closed uniqueness explicitly, added the uniform-speed integrability proof & explicit biased-switch proof ($\frac{45}{4}\ln 3 / F$), upgraded Module 2 quadrature to $C^2$ $t = s^4$ (**dropping max rel error 3,100× from `2.34e-02` to `7.52e-06`**), and tightened all experimental wording. |

---

## 6. Epistemic Ledger

| Claim | Status | Scope & Caveats |
|---|---|---|
| **Theorem 31.1** (Convex-order dominance of pure-birth chains; universal $V \ge V_B^* = \frac{4}{B + \ln B + O(1)}$; uniqueness up to relabeling) | **Proved + Verified (`879/879` cuts, `200/200` on $x^2, -\ln x, x^3$)** | Holds for *every* $B$-state CTMC $(Q, \mu_0)$ stopped at $T \sim \mathrm{Exp}(1)$. Module 1B is a multistart numerical check, not the proof (Theorem 31.1 is exact). |
| **Theorem 31.2** ($V \ge (1 + J_F)^{-1} \ge (1 + \Sigma/2)^{-1}$; reversible $V \ge (1 + F_0/2)^{-1}$) | **Proved + Verified (`300/300 PASS`, quad rel err `7.52e-06`)** | Reversible corollary assumes strictly positive $\pi$ (or restriction to its support). Uses current-tilted finite-time TUR machinery applied to Bayesian Cramér–Rao estimation. |
| **Theorem 31.3** ($V_{\mathrm{sym}}^*(B) = \Theta(1/\ln B)$, $V_{\mathrm{rev}}^*(F) = \Theta(1/F)$, exponential state separation $B_{\mathrm{sym}}(\varepsilon) = e^{\Theta(1/\varepsilon)}$ vs. $B_{\mathrm{driven}}(\varepsilon) = \Theta(1/\varepsilon)$) | **Proved + Verified (up to $B = 2^{64}$)** | Constant $16\ln 2$ (hypercube) and $\frac{45}{4}\ln 3$ (biased switches) are proved asymptotic **upper bounds** ($\limsup$), not established sharp optimal constants. |
| **Sharp Optimal Constants for $V_{\mathrm{sym}}^*(B)$ and $V_{\mathrm{rev}}^*(F)$** | **Open** | Lower bound gives $c = 1/2$ in $(1 + c F)^{-1}$, whereas our constructions achieve $\approx 1/11.09$ (hypercube) and $\approx 1/12.36$ (biased switches), and numerical 1D symmetric cascades reach $\approx 0.157$. Determining the exact optimal constant $c^* \in [0.157, 0.5]$ and proving the exact joint $(B, \Sigma)$ Pareto frontier remain open. |
| **Non-Exponential Stopping Laws $T \sim p_T(t)$** | **Open** | Memorylessness of $T \sim \mathrm{Exp}(1)$ drives both the resolvent moments and the recursive DP $V_B^*$; characterizing optimal Markov clocks for Gamma/Weibull/uniform stopping times remains open. |
