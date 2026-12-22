# Study 30: The Pythagorean Arrow of Time — Ontological Discontinuity, Exact Thermodynamic Collapse, and the Deterministic–Stochastic–Oracle Retrodiction Ladder

> **Core Discovery:** Does an arbitrarily faint arrow of time ($\sigma_{\mathrm{obs}} \to 0^+$) leave future prediction and past retrodiction nearly symmetric, or does it shatter their symmetry? **Both — depending on whether you demand zero regret or finite resolution, and on whether your internal clock is deterministic or stochastic.**
>
> 1. **Theorem 30.1 (Synchronization Countability Barrier & Double Discontinuity):** For *any* finite irreducible **synchronizing** unifilar forward $\epsilon$-machine $M^+$ (even when $\sigma_{\mathrm{obs}} = +\infty$), reading the original future $Y_{1:\infty}$ up to the first synchronizing word $\tau$ fixes $S_\tau$ and d-separates the past from the far future; hence the reverse causal-state space is **almost surely at most countable** and **$C_\mu^- \le H(Y_{1:\tau}) < \infty$** (an uncountable Cantor fractal is impossible). Yet on a **2-state Reset-Gap family** ($p \in (0,1)$, $\alpha \in (0,1)\setminus\{1/2\}$, $p_i = p + (-1)^i\eta$), any infinitesimal $\eta > 0$ ($\sigma_{\mathrm{obs}} = \Theta(\eta^2) \to 0^+$) leaves forward complexity continuous ($K^+ \equiv 2$, $C_\mu^+ \to 1\text{b}$) while jumping reverse cardinality **$2 \to \aleph_0$** and jumping reverse statistical complexity discontinuously from **$1\text{b}$ to $1 + \frac{h_2(p)}{1-p}$** (arbitrarily large as $p \to 1^-$; preserved even along the discrete sequence of resonant state-merging values $\eta_m \to 0^+$).
> 2. **Theorem 30.2 (Pythagorean Decomposition of $\sigma_{\mathrm{obs}}$ & Impossibility of a 100% Structural Arrow):** Whenever $\sigma_{\mathrm{obs}} < \infty$, the observable entropy production rate decomposes **exactly** on the forward ontology $M^+$ as
>    $$\sigma_{\mathrm{obs}} \;=\; \underbrace{r_{\mathrm{part}}^-(M^+)}_{\text{structural/ontological regret}} \;+\; \underbrace{\Delta_{\mathrm{cal}}(M^+)}_{\text{parametric recalibration gain}}.$$
>    Above tolerance $\epsilon \ge r_{\mathrm{part}}^-(M^+)$, **zero state splitting is needed** ($K_{\min}^-(\epsilon) \le N$). Moreover, **a 100% structural arrow is impossible**: $\Delta_{\mathrm{cal}}(M^+) = 0 \implies \sigma_{\mathrm{obs}} = 0$. Yet on the Reset-Gap family, $\lim_{\eta\to 0^+} r_{\mathrm{part}}^-/\sigma_{\mathrm{obs}} = 1 - \alpha$ sweeps the entire open interval $(0, 1)$ arbitrarily close to $100\%$ (with endpoint $0$ attained exactly at $\alpha = 1$, and endpoint $1$ strictly forbidden).
> 3. **Theorem 30.3 (Two-Regime Resolution Law & Minority-Rate Deep-Tail Acceleration):** Below $r_{\mathrm{part}}^-(M^+)$, optimal retrodiction obeys $K_{\min}^-(\epsilon) = \frac{2}{\log(1/p)}\log(\eta^2/\epsilon) + O(1)$ in the near-reversible linear window ($n\eta \ll 1$, matched in both exponent and factor of $2$ by an unconditional local-window Pigeonhole + Pinsker lower bound), and then **accelerates** in the deep tail ($m \gg p/\eta$) from mean rate $p$ to the **minority-hypothesis rate $p_1 = p - \eta$** with exact prefactor $\mathrm{Regret}_{\mathrm{cap}}(m) \sim \frac{\rho}{2} p_1^m D_{\mathrm{KL}}(G_{p_1} \| G_{p_0})$ (`Ratio = 1.00000` at $m=50$).

> **정오의 날 추보 · 시금석 독립 심사 (2026-12-22 · `HOL-001-21`):** 위 요약 L9의 깊은 꼬리 가속 법칙은 임의의 "최적 역추론(optimal retrodiction)"이 아니라 정리 30.3(2)이 증명한 **상한이 있는 계수기(capped counters)**에 한정됩니다. 공명하는 $\eta$에서는 두 분기가 단일 사슬을 공유해 동일 후회에서 상태 수를 절반(`44` 대 `82`)으로 줄일 수 있습니다(근사 가역 구간 법칙은 불변). [정오 색인](../../ERRATA.md)
> 4. **Theorem 30.4 (The Long-Dwell Retrodiction Ladder: $B^0$ vs. $B^{-1}$ vs. $B^{-2}$):** In the iterated scaling limit $\eta \to 0^+$ followed by $\lambda = 1 - p \to 0^+$ with scarce budget $B$ states per branch ($B \ll 1/\lambda$), normalized retrodictive regret collapses to $\mathbb{E}[\mathrm{Var}(T \mid S)]$ ($T = \lambda K \sim \mathrm{Exp}(1)$) and splits into **three sharp architecture-specific power laws**:
>    - **Online Deterministic Automaton (any $B$-state lasso):** exact discrete residual $p^{B-1}\big(\frac{L(1-p)}{1-p^L}\big)^2 \ge p^{B-1} \to \mathbf{1}$ (**$B^0$**: zero asymptotic gain; $L=1$ capped counter is uniquely optimal among fixed-entry lassos).
>    - **Online Feed-Forward Stochastic Clock:** exact logistic-decay optimum $V_1^* = 1,\; V_B^* = V_{B-1}^* - (V_{B-1}^*)^2/4 \sim \mathbf{4/B}$ (**$B^{-1}$**; uniform Erlang gives $\sim (\ln B + 1)/B$), beating *every* $B$-state DFA by an unbounded factor in regret reduction!
>    - **Offline $B$-Bin Oracle (Bregman-KL DP):** Panter–Dite $\sim \mathbf{9/(4 B^2)}$ (**$B^{-2}$**; **`45.6×`** lower regret than the best DFA at $p = 0.99, B = 10$).

---

## 1. Motivation: The Near-Reversible Blind Spot

In Studies 17–18 we probed whether future prediction and past retrodiction arise from a single underlying relational principle or hide an irreducible asymmetry. In Study 28 we quantified the path-space entropy production rate $\sigma(P)$ required to sustain coherent phase memory. In Study 29 we measured the partition-memory cost of carrying a function through irreversible coalescence.

Those threads converge on a sharp, previously unasked question for our 30th expedition:

> **Suppose a stationary world is *arbitrarily close* to time-reversal symmetry ($\sigma_{\mathrm{obs}} \to 0^+$), so that forward and backward statistics are almost indistinguishable on any short window. Does the gap between the learner's optimal forward ontology and its optimal backward ontology vanish smoothly with $\sigma_{\mathrm{obs}}$ — or can an infinitesimal arrow of time force an unboundedly large ontological expansion?**

Two natural guesses fail immediately—and pre-study mathematical counsel from `gpt-6.2-sol` exposed both traps before we wrote a single line of code:
1. **Trap 1 ("Uncountable fractal blowup at $\sigma_{\mathrm{obs}} \to 0^+$"):** We first guessed that a finite synchronizing forward $\epsilon$-machine $M^+$ with $\sigma_{\mathrm{obs}} \to 0^+$ could induce an *uncountable Cantor fractal* backward causal-state space ($C_\mu^- = \infty$). Theorem 30.1(a) proves this is **strictly impossible** whenever $M^+$ has a finite synchronizing word—even if $\sigma_{\mathrm{obs}} = +\infty$! Instead, the blowup occurs at the level of **cardinality ($2 \to \aleph_0$)** and a **strict finite discontinuous entropy jump ($1 \to 1 + H(G_p)$)** that can be made arbitrarily large as $p \to 1^-$.
2. **Trap 2 ("A 100% structural arrow of time"):** When $\sigma_{\mathrm{obs}}$ decomposes into parametric recalibration $\Delta_{\mathrm{cal}}$ plus structural regret $r_{\mathrm{part}}^-$, we asked whether a process could have $\sigma_{\mathrm{obs}} > 0$ with $\Delta_{\mathrm{cal}} = 0$ (zero benefit from recalibrating the forward ontology). Theorem 30.2(b) proves this is **impossible**: zero calibration gain forces $\sigma_{\mathrm{obs}} = 0$. Yet $r_{\mathrm{part}}^- / \sigma_{\mathrm{obs}}$ can approach $100\%$ arbitrarily closely!

---

## 2. The 2-State Reset-Gap Model & Exact Mathematical Theory

### 2.1 Setup & The 2-State Reset-Gap Family

Let $\mathbb{P}^+$ be a stationary ergodic process over a finite alphabet $\mathcal{A}$, and let $\mathbb{P}^-$ denote its time reversal ($\mathbb{P}^-(y_1 \dots y_L) = \mathbb{P}^+(y_L \dots y_1)$). Notice that block reversal is a bijection on $\mathcal{A}^L$, so the **observable path-space entropy production rate** is strictly symmetric:
$$\sigma_{\mathrm{obs}} \;:=\; \lim_{L \to \infty} \frac{1}{L} D_{\mathrm{KL}}\!\big(\mathbb{P}^+_L \,\|\, \mathbb{P}^-_L\big) \;=\; \lim_{L \to \infty} \frac{1}{L} D_{\mathrm{KL}}\!\big(\mathbb{P}^-_L \,\|\, \mathbb{P}^+_L\big) \;\le\; \sigma_{\mathrm{joint}}(S, Y),$$
where $\sigma_{\mathrm{joint}}(S, Y) := \lim_{L\to\infty}\frac{1}{L} D_{\mathrm{KL}}(\mathbb{P}^+(S_{0:L}, Y_{1:L}) \| \mathbb{P}^-(S_{0:L}, Y_{1:L}))$ is the entropy production rate of the **joint state-and-emission path** (by data processing). *(Hallway correction: in a state-emitting / Moore HMM, $\sigma_{\mathrm{obs}} \le \sigma_{\mathrm{state}}(P)$ holds directly, whereas in an edge-emitting / Mealy HMM such as the 2-state Reset-Gap family below, the state-only 2-state chain automatically obeys detailed balance $\sigma_{\mathrm{state}}(P) = 0$ even while $\sigma_{\mathrm{obs}} > 0$ and $\sigma_{\mathrm{joint}}(S, Y) = +\infty$!)* Throughout, we measure entropy and KL divergence in **bits** ($\log_2$) unless stated otherwise (for Taylor coefficients in nats, divide by $\ln 2$ to get bits).

**The 2-State Reset-Gap Family** (proposed by `gpt-6.2-sol`, parameterized by $p \in (0, 1)$, $\alpha \in (0, 1]$, and $\eta \in [0, \min(p, 1-p))$):
- **States:** $i \in \{0, 1\}$. **Alphabet:** $\mathcal{A} = \{0, 1, c\}$.
- **Forward transitions from state $i$:**
  - Emit $c$ and remain in state $i$ with probability $p_i := p + (-1)^i \eta$ (so $p_0 = p + \eta$, $p_1 = p - \eta$).
  - Otherwise, emit reset symbol $j \in \{0, 1\}$ and jump to state $j$ with probability $(1 - p_i)\, T_{ij}$, where $T = \begin{pmatrix} 1 - \alpha & \alpha \\ \alpha & 1 - \alpha \end{pmatrix}$.
- **Forward structure:** Every reset symbol $j \in \{0, 1\}$ is a **length-1 synchronizing word** (seeing $j$ places the machine deterministically in state $j$). The embedded reset-label chain has symmetric transition matrix $T$ and uniform stationary law $(\tfrac{1}{2}, \tfrac{1}{2})$. The dwell-time gap $K$ after reset label $i$ follows the geometric law $G_{p_i}(k) = (1 - p_i) p_i^k$ ($k \ge 0$), with mean block length $\bar{L} = \frac{1}{2}\!\left(\frac{1}{1-p_0} + \frac{1}{1-p_1}\right)$ and reset frequency $\rho := 1/\bar{L}$. Whenever $\alpha \ne 1/2$ (distinct rows of $T$), the minimal forward $\epsilon$-machine has $K^+(\eta) = 2$ states for all $\eta \ge 0$, with $C_\mu^+(\eta) = h_2\!\big(\frac{\rho}{2(1-p_0)}\big) \to 1\text{ bit}$ continuously as $\eta \to 0^+$.
- **Reverse structure:** Reading the stream in reverse time, after observing reset label $j \in \{0, 1\}$ followed by $k$ copies of $c$ (context $j c^k$), the next (earlier-in-forward-time) reset label $I \in \{0, 1\}$ has exact posterior odds $T_{j0} p_0^k : T_{j1} p_1^k$, stationary context mass
  $$\pi^-(j, k) \;=\; \frac{\rho}{2}\big(T_{j0} p_0^k + T_{j1} p_1^k\big),$$
  and exact 1-step reverse predictive law (writing $w_i := T_{ji} p_i^k$, $w := w_0 + w_1$)
  $$q^-(c \mid j, k) = \frac{w_0 p_0 + w_1 p_1}{w}, \qquad q^-(i \mid j, k) = \frac{w_i (1 - p_i)}{w} \quad (i \in \{0, 1\}).$$
- At $\eta = 0$: $p_0 = p_1 = p$, so gaps are i.i.d. $G_p$ independent of the reversible label chain $T$; hence $\mathbb{P}^- = \mathbb{P}^+$, $\sigma_{\mathrm{obs}}(0) = 0$, $K^-(0) = 2$, and $C_\mu^-(0) = 1\text{ bit}$ (for $\alpha \ne 1/2$).

---

### 2.2 Theorem 30.1 — Synchronization Countability Barrier & Double Discontinuity

**Theorem 30.1.**
1. *(Almost-Sure Countability & Finite Reverse Complexity)* Let $M^+ = (S, \delta^+, q^+)$ be any finite, irreducible, **synchronizing** unifilar forward $\epsilon$-machine (allowing even $\sigma_{\mathrm{obs}} = +\infty$). Then the reverse causal-state space is **almost surely at most countable**, and the reverse statistical complexity is **strictly finite**: $C_\mu^- \le H(Y_{1:\tau}) < \infty$.
2. *(Double Discontinuity at $\sigma_{\mathrm{obs}} \to 0^+$)* On the 2-state Reset-Gap family with $p \in (0, 1)$ and $\alpha \in (0, 1)\setminus\{1/2\}$:
   - At $\eta = 0$: $K^-(0) = 2$ and $C_\mu^-(0) = 1\text{ bit}$.
   - For **every** $\eta \in (0, \min(p, 1-p))$: $K^-(\eta) = \aleph_0$ (even at the discrete resonant values $\eta_m$ where $(p_0/p_1)^m = \big(\frac{1-\alpha}{\alpha}\big)^{\pm 2}$ merges pairs $(0, k)$ and $(1, k+m)$), and
     $$\lim_{\eta \to 0^+} C_\mu^-(\eta) \;=\; 1 + H(G_p) \;=\; 1 + \frac{h_2(p)}{1 - p} \;>\; 1 \;=\; C_\mu^-(0),$$
     holding along *all* sequences $\eta \to 0^+$ (resonant or non-resonant).

#### Proof
**(1)** Conditioning on the reverse-stream past is conditioning on the original chronological future $Y_{1:\infty}$, which is sampled from the stationary forward law $\mathbb{P}^+$ even when $\sigma_{\mathrm{obs}} = +\infty$. Let $w_{\mathrm{sync}}$ be a forward synchronizing word of $M^+$ mapping all states to $s^*$. By finite irreducibility of $M^+$, from every state there is a common horizon $L$ and uniform probability $\delta > 0$ of emitting $w_{\mathrm{sync}}$ within $L$ steps. Iterating blocks of length $L$, the first completion time $\tau$ of $w_{\mathrm{sync}}$ in $Y_{1:\infty}$ satisfies $\Pr[\tau > kL] \le (1-\delta)^k$, so $\tau < \infty$ a.s. with an exponential tail. Given the **stopped prefix** $Y_{1:\tau}$, unifilarity determines $S_\tau = s^*$ deterministically; by the Markov property of $M^+$ at $S_\tau$, the past $Y_{-\infty:0}$ is conditionally independent of $Y_{\tau+1:\infty}$ given $(Y_{1:\tau}, S_\tau = s^*)$. Thus the reverse causal state $S^-(Y_{1:\infty})$ is a.s. a function of the countable set of finite stopped prefixes $Y_{1:\tau}$, and for finite alphabet $\mathcal{A}$,
$$C_\mu^- = H(S^-) \le H(Y_{1:\tau}) \le H(\tau) + \mathbb{E}[\tau]\log_2 |\mathcal{A}| < \infty.$$
(Countability is an almost-sure statement on $\mathbb{P}^+$-typical futures, not a claim about null exceptional sequences or topological closures.)

**(2)** For $\eta > 0$, $p_0 > p_1$, so for each fixed $j \in \{0, 1\}$, the posterior weight $\Pr(I=0 \mid j, k) = \frac{T_{j0}(p_0/p_1)^k}{T_{j0}(p_0/p_1)^k + T_{j1}}$ is strictly increasing in $k$, making $q^-(c \mid j, k)$ strictly increasing in $k \in \mathbb{Z}_{\ge 0}$. Hence each branch $j$ alone already yields $\aleph_0$ distinct 1-step laws, so $K^-(\eta) = \aleph_0$ for every $\eta > 0$. Cross-branch collisions $(0, k_1) \sim (1, k_2)$ occur iff $\frac{T_{00}}{T_{01}}(p_0/p_1)^{k_1} = \frac{T_{10}}{T_{11}}(p_0/p_1)^{k_2}$, i.e., $(p_0/p_1)^{k_2 - k_1} = \big(\frac{1-\alpha}{\alpha}\big)^2$ (for $\alpha < 1/2$, colliding $(0, k)$ with $(1, k+m)$ at integer $m = k_2 - k_1 \ge 1$; for $\alpha > 1/2$, swap branches). For unmerged $(j, k)$, uniform geometric domination yields $\lim_{\eta\to 0^+} H(\pi^-) = 1 + H(G_p) = 1 + h_2(p)/(1-p)$. At a resonant $\eta_m$ ($m \to \infty$ as $\eta_m \to 0^+$), a single binary flag indicating whether the state came from the shifted tail $\{k \ge m\}$ disambiguates every collision; hence the entropy lost by merging relative to the unmerged distribution at the **same** $\eta_m$ is at most $h_2(\Pr\{\text{shifted-branch index} \ge m\}) = h_2(O(p^m)) \to 0$ exponentially. Therefore $\lim_{\eta\to 0^+} C_\mu^-(\eta) = 1 + H(G_p)$ along every sequence $\eta \to 0^+$. $\blacksquare$

---

### 2.3 Theorem 30.2 — Pythagorean Decomposition of $\sigma_{\mathrm{obs}}$ & The Excluded $100\%$ Endpoint

**Theorem 30.2.** *Let $M^+ = (S, \delta^+, q^+)$ be a finite, irreducible, synchronizing unifilar $\epsilon$-machine with $\sigma_{\mathrm{obs}} < \infty$. Feed the reverse-time stream $Y_1, Y_2, \dots \sim \mathbb{P}^-$ into the forward automaton's transition map $\delta^+$ (let $S_t = S^+(Y_{1:t-1})$ denote its stationary synchronized state under $\mathbb{P}^-$, with stationary marginal $\tilde{\pi}$ and optimal recalibrated emission table $\tilde{q}(y \mid s) := \mathbb{P}^-(Y_t = y \mid S_t = s)$).*

1. *(Exact Pythagorean Split & Ontological Collapse Threshold)*
   $$\sigma_{\mathrm{obs}} \;=\; \underbrace{I_{\mathbb{P}^-}\!\big(Y_0;\, Y_{1:\infty} \mid S^+(Y_{1:\infty})\big)}_{r_{\mathrm{part}}^-(M^+)\;\ge\; 0} \;+\; \underbrace{\mathbb{E}_{\tilde{\pi}}\!\Big[D_{\mathrm{KL}}\!\big(\tilde{q}(\cdot \mid S) \,\|\, q^+(\cdot \mid S)\big)\Big]}_{\Delta_{\mathrm{cal}}(M^+)\;\ge\; 0}.$$
   Consequently, for every 1-step retrodictive KL regret tolerance $\epsilon \ge r_{\mathrm{part}}^-(M^+)$, the recalibrated forward ontology $(S, \delta^+, \tilde{q})$ achieves regret $r_{\mathrm{part}}^-(M^+) \le \epsilon$, so **$K_{\min}^-(\epsilon) \le |S|$** (zero state splitting needed).
2. *(Impossibility of a 100% Structural Arrow)* $\Delta_{\mathrm{cal}}(M^+) = 0 \implies \sigma_{\mathrm{obs}} = 0$.
3. *(Exact Range & Limiting Sweep on Reset-Gap)* On the 2-state Reset-Gap family (expressed in nats; divide by $\ln 2$ for bits):
   $$\sigma_{\mathrm{obs}} = \frac{2\alpha}{p(1-p)}\eta^2 + O(\eta^4), \qquad \Delta_{\mathrm{cal}}(M^+) = \frac{2\alpha^2}{p(1-p)}\eta^2 + O(\eta^4), \qquad r_{\mathrm{part}}^-(M^+) = \frac{2\alpha(1-\alpha)}{p(1-p)}\eta^2 + O(\eta^4).$$
   Thus:
   - **Exact attainment of $0$:** at $\alpha = 1$ (deterministic label alternation, where $M^+$ is co-unifilar on resets), $r_{\mathrm{part}}^- / \sigma_{\mathrm{obs}} = 0$ identically for all $\eta > 0$.
   - **Limiting interior range:** as $\eta \to 0^+$, $\lim_{\eta\to 0^+} r_{\mathrm{part}}^-/\sigma_{\mathrm{obs}} = 1 - \alpha$ sweeps $(0, 1)\setminus\{1/2\}$ for minimal $K^+(0) = 2$ (and all of $(0, 1)$ including $\alpha = 1/2$, which still has $K^+(\eta) = 2$ for $\eta > 0$).
   - **Excluded closure endpoint:** $r_{\mathrm{part}}^- / \sigma_{\mathrm{obs}} = 1$ (i.e. $\Delta_{\mathrm{cal}} = 0$ with $\sigma_{\mathrm{obs}} > 0$) is strictly forbidden by (2).

#### Proof
**(1)** Finite $\sigma_{\mathrm{obs}} < \infty$ forbids one-sided zero-probability cylinders (any word with $\mathbb{P}^-(w) > 0, \mathbb{P}^+(w) = 0$ makes $D_{\mathrm{KL}}(\mathbb{P}^-_L \| \mathbb{P}^+_L) = +\infty$ for all $L \ge |w|$). Since reversal preserves block support cardinality, $\mathbb{P}^+$ and $\mathbb{P}^-$ share identical cylinder supports. Because the reversed hidden chain is finite irreducible, the forward synchronizing word $w_{\mathrm{sync}}$ has an exponential-tail first hitting time $\tau^-$ under $\mathbb{P}^-$. On any admissible length-$t$ prefix before synchronization, $-\log \mathbb{P}^+(Y_t \mid Y_{1:t-1}) \le -\log \pi^+_{\min} - t\log q^+_{\min}$ (using the minimum positive stationary/emission probability); after synchronization, it is uniformly bounded by $-\log q^+_{\min}$. Thus the pre-synchronization transient vanishes in expectation as $L \to \infty$ in the block chain rule $\frac{1}{L} D_{\mathrm{KL}}(\mathbb{P}^-_L \| \mathbb{P}^+_L) = \frac{1}{L}\sum_{t=1}^L \mathbb{E}_{\mathbb{P}^-}[D_{\mathrm{KL}}(\mathbb{P}^-(Y_t \mid Y_{1:t-1}) \| \mathbb{P}^+(Y_t \mid Y_{1:t-1}))]$, giving $\sigma_{\mathrm{obs}} = \mathbb{E}_{\mathbb{P}^-}[D_{\mathrm{KL}}(\mathbb{P}^-(Y_0 \mid Y_{1:\infty}) \| q^+(Y_0 \mid S^+(Y_{1:\infty})))]$. Inserting $\tilde{q}(Y_0 \mid S^+(Y_{1:\infty}))$ and using the conditional KL projection identity yields $\sigma_{\mathrm{obs}} = r_{\mathrm{part}}^-(M^+) + \Delta_{\mathrm{cal}}(M^+)$.

**(2)** If $\Delta_{\mathrm{cal}}(M^+) = 0$, then $\tilde{q}(y \mid s) = q^+(y \mid s)$ for every $s \in \operatorname{supp}(\tilde{\pi})$ and every $y \in \mathcal{A}$. By unifilarity $S_{t+1} = \delta^+(S_t, Y_t)$, for every $s' \in S$,
$$\tilde{\pi}(s') = \sum_{s \in \operatorname{supp}(\tilde{\pi}),\, y : \delta^+(s,y)=s'} \tilde{\pi}(s)\,\tilde{q}(y \mid s) = \sum_{s \in S,\, y : \delta^+(s,y)=s'} \tilde{\pi}(s)\,q^+(y \mid s) = (\tilde{\pi} T^+)(s').$$
Thus the *entire* row vector $\tilde{\pi}$ (zeros included) is invariant for the irreducible forward transition matrix $T^+$, which excludes strict support and forces $\tilde{\pi} = \pi^+$. Hence the cross-entropy rate of $M^+$ under $\mathbb{P}^-$ equals $\sum_{s,y} \pi^+(s) q^+(y \mid s)(-\log q^+(y \mid s)) = h(\mathbb{P}^+) = h(\mathbb{P}^-)$, giving $\sigma_{\mathrm{obs}} = h(\mathbb{P}^+) - h(\mathbb{P}^-) = 0$.

**(3)** In nats, the individual KL divergence has a nonzero cubic term $D_{\mathrm{KL}}(G_{p_0} \| G_{p_1}) = \frac{1}{2} I_G(p)(2\eta)^2 + O(\eta^3) = \frac{2\eta^2}{p(1-p)^2} + O(\eta^3)$; because swapping $\eta \mapsto -\eta$ interchanges $p_0 \leftrightarrow p_1$, the symmetrized average cancels the odd $O(\eta^3)$ term to give $\frac{1}{2}\big(D_{\mathrm{KL}}(G_{p_0}\|G_{p_1}) + D_{\mathrm{KL}}(G_{p_1}\|G_{p_0})\big) = \frac{2\eta^2}{p(1-p)^2} + O(\eta^4)$. With $\rho = 1 - p + O(\eta^2)$ (even in $\eta$), this yields $\sigma_{\mathrm{obs}} = \frac{2\alpha}{p(1-p)}\eta^2 + O(\eta^4)$. Similarly, for $\tilde{q}(c \mid 0) = 1 - \big(\frac{1-\alpha}{1-p-\eta} + \frac{\alpha}{1-p+\eta}\big)^{-1} = p + (1-2\alpha)\eta + O(\eta^2)$, the conditional reset distribution given non-$c$ matches $T_{0\cdot}$ identically, so the individual state divergence is $D_{\mathrm{KL}}(\tilde{q}(\cdot \mid 0) \| q^+(\cdot \mid 0)) = \frac{(-2\alpha\eta)^2}{2p(1-p)} + O(\eta^3) = \frac{2\alpha^2}{p(1-p)}\eta^2 + O(\eta^3)$. Averaging over $j \in \{0, 1\}$ with weights $\tilde{\pi}(j)$ is even under $\eta \mapsto -\eta$ (which swaps $j = 0 \leftrightarrow 1$), canceling the $O(\eta^3)$ term to give $\Delta_{\mathrm{cal}} = \frac{2\alpha^2}{p(1-p)}\eta^2 + O(\eta^4)$ and $r_{\mathrm{part}}^- = \sigma_{\mathrm{obs}} - \Delta_{\mathrm{cal}} = \frac{2\alpha(1-\alpha)}{p(1-p)}\eta^2 + O(\eta^4)$. $\blacksquare$

---

### 2.4 Theorem 30.3 — Two-Regime Resolution Law & Minority-Rate Deep-Tail Acceleration

**Theorem 30.3.** *On the 2-state Reset-Gap family ($p \in (0,1)$, $\alpha \in (0, 1)\setminus\{1/2\}$):*
1. *(Near-Reversible Linear Window — Matching Exponent & Factor of 2)*
   - **Upper Bound (Capped Counter, $K = 2(m+1)$ states):** Merging $\{k \ge m\}$ per branch into one state with optimal tail emission achieves, for each fixed $m \ge 0$,
     $$\lim_{\eta \to 0^+} \frac{\mathrm{Regret}_{\mathrm{cap}}(m)}{r_{\mathrm{part}}^-(M^+)} \;=\; p^m,$$
     and uniformly across $m \ge 0$ satisfies $\mathrm{Regret}_{\mathrm{cap}}(m) \le C(p,\alpha)\,\eta^2 p^m$ for small $\eta$.
   - **Unconditional Lower Bound (Arbitrary $K$-Table Codebooks):** Let $n := \lfloor K/2 \rfloor$. Whenever $n\eta \le c_0(p, \alpha)$ is sufficiently small, **every** $K$-state predictor (deterministic automaton or arbitrary $K$-table emission codebook on the reverse stream) incurs 1-step retrodictive KL regret at least $c_1(p, \alpha)\,\eta^2 p^{\lfloor K/2 \rfloor}$. Consequently, throughout the linear window $\epsilon \in \big[\eta^2 p^{c_0/\eta},\, r_{\mathrm{part}}^-\big]$,
     $$K_{\min}^-(\epsilon) \;=\; \frac{2}{\log(1/p)} \log\!\left(\frac{\eta^2}{\epsilon}\right) + O(1).$$
2. *(Deep-Tail Minority-Hypothesis Acceleration)* For fixed $\eta \in (0, \min(p, 1-p))$, as $m \to \infty$ (entering $m \gg p/\eta$), the capped-counter regret accelerates from the mean rate $p$ to the **minority-hypothesis rate $p_1 = p - \eta$** (strictly faster than both $p_0 = p+\eta$ and $p$), obeying the exact asymptotic law (in bits or nats matching $D_{\mathrm{KL}}$):
   $$\mathrm{Regret}_{\mathrm{cap}}(m) \;=\; \frac{\rho}{2}\, p_1^m\, D_{\mathrm{KL}}\!\big(G_{p_1} \,\|\, G_{p_0}\big) + O\!\left(\left(\frac{p_1^2}{p_0}\right)^m\right).$$

#### Proof Sketch
**(1)** For fixed $m$, as $\eta \to 0^+$, the geometric distribution $K \sim G_p$ is memoryless on $\{k \ge m\}$ ($(K - m \mid K \ge m) \stackrel{d}{=} K$) and the first-order perturbation of $q^-(\cdot \mid j, k)$ is affine in $k$, so the conditional variance on $\{k \ge m\}$ equals the unconditional variance scaled by the tail probability $\Pr(K \ge m) = p^m$. For the uniform upper bound, comparing each $k \ge m$ to the $k=m$ law (which stays bounded away from the simplex boundary) yields $\mathrm{Regret}_{\mathrm{cap}}(m) \le C(p,\alpha)\eta^2 p^m$. For the unconditional lower bound (incorporating `gpt-6.2-astra`'s local-window repair of our earlier global-separation argument), consider the $2(n+1) > K$ contexts $\{(j, k) : j \in \{0, 1\},\; 0 \le k \le n\}$ with $n = \lfloor K/2 \rfloor$ and $n\eta \le c_0(p,\alpha)$ small enough that the two branches stay $\Omega(1)$-separated on $[0, n]$. Within each branch, monotonicity and a uniform lower bound on the logistic slope of $\Pr(I=0 \mid j, k)$ separate consecutive reset probabilities $q^-(0 \mid j, k)$ by $\Omega(\eta)$ uniformly on $[0, n]$. Thus all $2(n+1) > K$ laws are **pairwise $\Omega(\eta)$-separated**; by the Pigeonhole Principle, at least one context $(j^*, k^*)$ with mass $\pi^-(j^*, k^*) = \Omega(p^n)$ lies at total-variation distance $\Omega(\eta)$ from every one of the $K$ emission tables. Pinsker's inequality yields regret $\ge c_1 \eta^2 p^{\lfloor K/2 \rfloor}$.

**(2)** Fix $j \in \{0, 1\}$, set $u := p_1/p_0 \in (0, 1)$, $r := k - m \ge 0$, and $A_j := T_{j1}/T_{j0}$. Crucially, we evaluate the ratio for the vanishing minority symbol $y = 1$ **before** sending $m \to \infty$ (Hallway rigor refinement):
$$q^-(1 \mid j, m+r) = \frac{A_j(1-p_1)u^{m+r}}{1 + A_j u^{m+r}}, \qquad \bar{q}_m(1 \mid j) = \frac{A_j u^m}{\frac{1}{1-p_0} + \frac{A_j u^m}{1-p_1}} = A_j(1-p_0)u^m\big(1 + O(u^m)\big),$$
so $A_j u^m$ cancels identically and $\frac{q^-(1 \mid j, m+r)}{\bar{q}_m(1 \mid j)} = \frac{1-p_1}{1-p_0} u^r \big(1 + O(u^m)\big)$. Weighting by $\pi^-(j, m+r) q^-(1 \mid j, m+r) = \frac{\rho}{2} T_{j1}(1-p_1) p_1^{m+r}$ and summing over $r \ge 0$ gives
$$\sum_{r=0}^{\infty} \pi^-(j, m+r)\, q^-(1 \mid j, m+r)\log\frac{q^-(1 \mid j, m+r)}{\bar{q}_m(1 \mid j)} \;=\; \frac{\rho}{2} T_{j1}\, p_1^m\, D_{\mathrm{KL}}\!\big(G_{p_1} \,\|\, G_{p_0}\big) + O\!\big((p_1^2/p_0)^m\big).$$
For the two non-vanishing symbols $y \in \{c, 0\}$ (both bounded away from $0$), expanding $q^-(y)\ln\frac{q^-(y)}{\bar{q}_m(y)} = (q^-(y) - \bar{q}_m(y)) + O\big((q^-(y) - \bar{q}_m(y))^2\big)$ gives a first-order sum $\sum_{y \in \{c, 0\}} (q^-(y) - \bar{q}_m(y)) = -\big(q^-(1) - \bar{q}_m(1)\big)$, whose expectation over $\pi^-(j, m+r)$ vanishes **identically** by definition of the tail average $\bar{q}_m(1 \mid j)$. The remaining quadratic terms are $O\big(\sum_{r \ge 0} p_0^{m+r} u^{2m}\big) = O\big((p_1^2/p_0)^m\big)$. Summing over $j \in \{0, 1\}$ (using $T_{01} + T_{11} = 1$) yields the exact asymptotic formula and remainder. $\blacksquare$

---

### 2.5 Theorem 30.4 — The Long-Dwell Retrodiction Ladder ($B^0$ vs. $B^{-1}$ vs. $B^{-2}$)

Consider a finite budget of $B$ internal states per reset branch $j \in \{0, 1\}$ (total $K = 2B$ states, retaining the reset label $j$ and optimizing emission tables). Take the **iterated limit**: $\eta \to 0^+$ first at fixed $p$ (so the first-order perturbation of $q^-(\cdot \mid j, k)$ is affine in $k$ and the common Fisher factor cancels, reducing normalized KL regret on branch $j$ to $\mathbb{E}[\mathrm{Var}(K \mid S)] / \mathrm{Var}(K)$), followed by the long-dwell limit $\lambda := 1 - p \to 0^+$ (rescaled continuous dwell time $T := \lambda K \sim \mathrm{Exp}(1)$, $\mathrm{Var}(T) = 1$, for encoder families with convergent joint moments).

**Theorem 30.4 (Three-Architecture Retrodiction Ladder).** *Fix $B \ge 1$ states per reset branch.*
1. *(Online Deterministic Automata — Exact $(s, L)$ Lasso Formula & $B^0$ Stagnation)* For any fixed-entry $B$-state deterministic lasso on symbol $c$ (stem length $s \ge 0$, cycle length $L = B - s \ge 1$), the exact discrete normalized residual at $\eta \to 0^+$ is
   $$\lim_{\eta \to 0^+} \frac{\mathrm{Regret}_{\mathrm{lasso}}(s, L)}{r_{\mathrm{part}}^-(M^+)} \;=\; p^s \cdot \frac{L^2 p^{L-1}(1-p)^2}{(1 - p^L)^2} \;=\; p^{B-1}\!\left(\frac{L(1-p)}{1 - p^L}\right)^2 \;\ge\; p^{B-1},$$
   with equality **if and only if $L = 1$** (the pure capped counter). Hence as $\lambda = 1 - p \to 0^+$ at fixed $B$, every $B$-state deterministic lasso satisfies
   $$\lim_{\lambda \to 0^+} \lim_{\eta \to 0^+} \frac{\mathrm{Regret}_{\mathrm{DFA}}(B)}{r_{\mathrm{part}}^-(M^+)} \;=\; \mathbf{1} \qquad \big(\text{specifically } \ge 1 - B\lambda - O(B^2\lambda^2)\big).$$
2. *(Online Feed-Forward Stochastic Clocks — Exact $B^{-1}$ Recursion)* Consider a $B$-state feed-forward (pure-birth) stochastic clock advancing $r \to r+1$ on symbol $c$ with probability $\theta_r = \lambda u_r$ (scaled continuous rate $u_r > 0$, setting $q_r := \frac{u_r}{1+u_r} \in (0, 1)$).
   - **Uniform rate ($u_r \equiv u$):** $\mathbb{E}[\mathrm{Var}(T \mid S)] = (1 - q) + q^B$, uniquely minimized at $q^* = B^{-1/(B-1)}$, yielding $1 - \big(1 - \frac{1}{B}\big) B^{-1/(B-1)} \sim \frac{\ln B + 1}{B}$.
   - **Optimal inhomogeneous rates ($u_0, \dots, u_{B-2}$):** The normalized residual obeys the exact backward recursion
     $$V(q_0, \dots, q_{B-2}) \;=\; (1 - q_0)^2 + q_0\, V(q_1, \dots, q_{B-2}),$$
     uniquely minimized at $q_0^* = 1 - \frac{1}{2} V_{B-1}^*$, giving the exact closed-form optimum
     $$V_1^* = 1, \qquad V_B^* \;=\; V_{B-1}^* - \frac{(V_{B-1}^*)^2}{4} \;=\; \frac{4}{B + \ln B + O(1)} \;\sim\; \frac{4}{B}.$$
   Thus stochastic clocking beats *every* deterministic automaton of the same state count by an unbounded factor in fractional regret reduction as $\lambda \to 0^+$.
3. *(Offline $B$-Bin Oracle — Panter–Dite $B^{-2}$)* An offline $B$-bin quantizer with direct access to $K$ (optimal Bregman-KL DP) achieves
   $$\lim_{\lambda \to 0^+} \lim_{\eta \to 0^+} \frac{\mathrm{Regret}_{\mathrm{Oracle}}(B)}{r_{\mathrm{part}}^-(M^+)} \;=\; \mathrm{MSE}_{\mathrm{opt}}(\mathrm{Exp}(1), B) \;\sim\; \frac{1}{12 B^2}\left(\int_0^\infty e^{-t/3}\,dt\right)^3 \;=\; \frac{9}{4 B^2}.$$

#### Proof Sketch
**(1)** On stem states $k < s$, conditional variance is $0$. On each of the $L$ cycle states $k = s + r + tL$ ($t \ge 0$), $t \sim \mathrm{Geom}(1 - p^L)$ has variance $\frac{p^L}{(1-p^L)^2}$, so $k$ has variance $\frac{L^2 p^L}{(1-p^L)^2}$ with total cycle probability $p^s$. Dividing by $\mathrm{Var}(K) = \frac{p}{(1-p)^2}$ yields $p^{B-1}\big(\frac{L(1-p)}{1-p^L}\big)^2$. Since $1 - p^L = (1-p)\sum_{j=0}^{L-1} p^j < L(1-p)$ strictly for all $L \ge 2$ and $p \in (0, 1)$, $L = 1$ is uniquely optimal.

**(2)** Under independent exponential killing $T \sim \mathrm{Exp}(1)$ racing against transitions of rates $u_0, \dots, u_{B-2}$, conditional on terminal phase $S = b < B-1$, the completed holding times in phases $0, \dots, b$ are independent $\mathrm{Exp}(1+u_r)$ variables with variances $(1-q_r)^2$; conditional on absorbing phase $S = B-1$, an independent $\mathrm{Exp}(1)$ (variance $1$) is added after the $B-1$ completed phases. Since phase $r$ is traversed whenever $S \ge r$ (probability $\prod_{j=0}^{r-1} q_j$), summing gives
$$V(q_0, \dots, q_{B-2}) = \sum_{r=0}^{B-2} (1-q_r)^2 \prod_{j=0}^{r-1} q_j + \prod_{j=0}^{B-2} q_j = (1-q_0)^2 + q_0\, V(q_1, \dots, q_{B-2}).$$
Setting $\partial_{q_0}[(1-q_0)^2 + q_0 V_{B-1}^*] = 0$ gives $q_0^* = 1 - V_{B-1}^*/2 \in (0, 1)$ and $V_B^* = V_{B-1}^* - (V_{B-1}^*)^2/4$. Taking reciprocals, $\frac{1}{V_B^*} = \frac{1}{V_{B-1}^*} + \frac{1}{4} + \frac{V_{B-1}^*}{16} + \dots$, yielding $V_B^* = \frac{4}{B + \ln B + O(1)}$. *(Hallway $B = 2$ remark: for a general two-state bidirectional continuous-time clock with forward rate $u > 0$ and backward rate $v \ge 0$, $P(S(t)=1 \mid S(0)=0) = \frac{u}{u+v}(1 - e^{-(u+v)t})$ is identically a time-independent Z-channel erasure of a pure feed-forward clock of total rate $u+v$; directly, $\mathbb{E}[\mathrm{Var}(T \mid S(T))] = 1 - \frac{u}{(1+v)(1+u+v)^2}$, which strictly exceeds $1 - \frac{u+v}{(1+u+v)^2} \ge \frac{3}{4}$ for every $v > 0$. General optimality for $B \ge 3$ with arbitrary backward/cyclic transitions remains open.)*

**(3)** Standard Panter–Dite high-resolution scalar quantization for $p(t) = e^{-t}$ on $[0, \infty)$ gives $\frac{1}{12 B^2}(\int_0^\infty e^{-t/3} dt)^3 = \frac{9}{4 B^2}$. $\blacksquare$

---

## 3. Experimental Verification (`experiments/study_30_experiments.py`)

All four modules run in pure Python 3.12 with zero external dependencies (~10s runtime); full output is archived in [`experiments/results.txt`](experiments/results.txt).

### 3.1 Module 1: Pythagorean Split, $[0, 1)$ Sweep, Discontinuity & Resonance

| $\alpha$ | $\sigma_{\mathrm{obs}}$ (bits/step, $p=0.7, \eta=10^{-3}$) | $\Delta_{\mathrm{cal}}/\sigma_{\mathrm{obs}}$ (Theory $\alpha$) | $r_{\mathrm{part}}^-/\sigma_{\mathrm{obs}}$ (Theory $1-\alpha$) | Pythagorean Error |
|---:|---:|---:|---:|---:|
| $0.05$ | $6.8700 \times 10^{-7}$ | $0.050001$ ($0.05$) | $0.949999$ ($0.95$) | $4.54 \times 10^{-17}$ |
| $0.25$ | $3.4350 \times 10^{-6}$ | $0.250005$ ($0.25$) | $0.749995$ ($0.75$) | $1.95 \times 10^{-17}$ |
| $0.50$ | $6.8700 \times 10^{-6}$ | $0.500004$ ($0.50$) | $0.499996$ ($0.50$) | $4.63 \times 10^{-17}$ |
| $0.75$ | $1.0305 \times 10^{-5}$ | $0.750002$ ($0.75$) | $0.249998$ ($0.25$) | $6.47 \times 10^{-17}$ |
| $0.95$ | $1.3053 \times 10^{-5}$ | $0.950000$ ($0.95$) | $0.050000$ ($0.05$) | $1.32 \times 10^{-16}$ |
| $1.00$ | $1.3740 \times 10^{-5}$ | $1.000000$ ($1.00$) | $0.000000$ ($0.00$) | $2.69 \times 10^{-19}$ |

- **Double Discontinuity ($p=0.70, \alpha=0.20$, limit $1 + H(G_{0.7}) = 3.937636\text{b}$):** At $\eta = 0$, $C_\mu^+ = C_\mu^- = 1.000000\text{b}$. At $\eta = 10^{-5}$ ($\sigma_{\mathrm{obs}} = 2.7480 \times 10^{-10}\text{b}$), $C_\mu^+ = 1.000000\text{b}$ while **$C_\mu^- = 3.937636\text{b}$** (`+2.937636b` jump!).
- **Resonant Merge Audit:** Along exact resonant values $\eta_m$ where $(p_0/p_1)^m = 16$ merges $(0, k) \equiv (1, k+m)$ for all $k \ge 0$, $C_\mu^-(\eta_m, \text{merged})$ converges smoothly to the exact same discontinuous limit: $m=4 \to 5.3676\text{b}$, $m=8 \to 4.2065\text{b}$, $m=16 \to 4.0344\text{b}$, $m=32 \to 3.9661\text{b}$, $m=64 \to 3.9448\text{b}$ (gap $-0.0072\text{b}$, approaching from above because unmerged entropy at finite $\eta_m$ exceeds the $\eta \to 0$ limit while merge loss is exponentially tiny $h_2(O(p^m))$).

---

### 3.2 Module 2: Linear $p^m$ Regime & Deep-Tail Minority Acceleration ($p=0.7, \alpha=0.2$)

- **Linear Regime ($\eta = 0.001$, $r_{\mathrm{part}}^- = 2.1984 \times 10^{-6}\text{b}$):** $\mathrm{Regret}_{\mathrm{cap}}(m)/r_{\mathrm{part}}^-$ matches $p^m = 0.7^m$ to 5 digits across $m = 0 \dots 16$ (`Ratio = 1.00000` at $m=1$ down to `0.99989` at $m=16$).
- **Deep-Tail Minority Crossover ($\eta = 0.10 \implies p_0 = 0.80,\; p_1 = 0.60$):**

| $m$ | $K = 2(m+1)$ | Exact $\mathrm{Regret}_{\mathrm{cap}}(m)$ (bits) | Asymptotic $\frac{\rho}{2} p_1^m D_{\mathrm{KL}}(G_{p_1} \| G_{p_0})$ | Ratio | Per-Step Rate ($\to p_1 = 0.60$) |
|---:|---:|---:|---:|---:|---:|
| $0$ | $2$ | $2.0905 \times 10^{-2}$ | $5.0326 \times 10^{-2}$ | $0.41540$ | — |
| $5$ | $12$ | $2.7656 \times 10^{-3}$ | $3.9133 \times 10^{-3}$ | $0.70672$ | $0.667278$ |
| $10$ | $22$ | $2.7507 \times 10^{-4}$ | $3.0430 \times 10^{-4}$ | $0.90393$ | $0.630273$ |
| $20$ | $42$ | $1.8288 \times 10^{-6}$ | $1.8400 \times 10^{-6}$ | $0.99389$ | $0.605720$ |
| $30$ | $62$ | $1.1122 \times 10^{-8}$ | $1.1126 \times 10^{-8}$ | $0.99965$ | $0.600347$ |
| $40$ | $82$ | $6.7272 \times 10^{-11}$ | $6.7273 \times 10^{-11}$ | $0.99998$ | $0.600020$ |
| $50$ | $102$ | **$4.0677 \times 10^{-13}$** | **$4.0677 \times 10^{-13}$** | **$1.00000$** | **$0.600001$** |

---

### 3.3 Module 3: The Long-Dwell Retrodiction Ladder ($p = 0.99$, $\lambda = 0.01$, mean gap $99$, $\alpha = 0.2, \eta = 10^{-4}$)

| $B$ / branch | Best DFA (Exhaustive $(s, L)$) | Uniform Erlang Clock | Inhomogeneous Clock | Closed-Form $V_B^*$ | Offline Oracle DP | `DFA / Inhom` | `DFA / Oracle` |
|---:|---:|---:|---:|---:|---:|---:|---:|
| $1$ | $1.0000$ `(0,1)` | $1.0000$ | $1.0000$ | $1.0000$ | $1.0000$ | $1.00\times$ | $1.00\times$ |
| $2$ | $0.9899$ `(1,1)` | $0.7465$ | $0.7465$ | $0.7500$ | $0.3513$ | $1.33\times$ | $2.82\times$ |
| $3$ | $0.9800$ `(2,1)` | $0.6099$ | $0.6041$ | $0.6094$ | $0.1789$ | $1.62\times$ | $5.48\times$ |
| $4$ | $0.9701$ `(3,1)` | $0.5213$ | $0.5102$ | $0.5165$ | $0.1084$ | $1.90\times$ | $8.95\times$ |
| $6$ | $0.9507$ `(5,1)` | $0.4103$ | $0.3917$ | $0.3992$ | $0.0521$ | $2.43\times$ | $18.25\times$ |
| $8$ | $0.9317$ `(7,1)` | $0.3420$ | $0.3189$ | $0.3271$ | $0.0305$ | $2.92\times$ | $30.51\times$ |
| $10$ | $0.9130$ `(9,1)` | $0.2949$ | $0.2692$ | $0.2778$ | **$0.0200$** | **$3.39\times$** | **$45.56\times$** |

*(Full $p = 0.95$ and $p = 0.99$ tables in [`experiments/results.txt`](experiments/results.txt).)* Every single exhaustive lasso check selected `(B-1, 1)` (capped counter), confirming Theorem 30.4(1) identically; at $B = 2$ ($p = 0.99$), a single probabilistic tick cuts regret by **`25.35%`** vs. only **`1.01%`** for the optimal deterministic 2-state automaton (**`25.1×` more regret reduction** with identical memory!).

---

### 3.4 Module 4: End-to-End Online Trajectory Verification ($1{,}000{,}000$ Reversed Steps)

Running a live $1{,}000{,}000$-step stationary Reset-Gap stream ($p = 0.90, \alpha = 0.20, \eta = 0.04$), reversing it in time, synchronizing at step $t_{\mathrm{sync}} = 10$, and scoring five online retrodictors over $999{,}989$ steps:
- Empirical entropy rate $h_\mu^- = 0.464403\text{b/step}$ (exact $h_\mu^+ = 0.465125\text{b/step}$).
- **Literal Forward $M^+$ ($K=2$):** empirical regret `0.010524b` (exact $\sigma_{\mathrm{obs}} = 0.010266\text{b}$).
- **Recalibrated Forward $M^+_{\mathrm{cal}}$ ($K=2$):** empirical regret `0.007949b` (exact $r_{\mathrm{part}}^- = 0.007700\text{b}$); empirical calibration gain `0.002575b` vs. exact $\Delta_{\mathrm{cal}} = 0.002566\text{b}$.
- **Best 4-State DFA ($K=4, m=1$):** empirical regret `0.007076b` (theory `0.006892b`, cutting `11%` of $r_{\mathrm{part}}^-$).
- **4-State Stochastic Clock ($K=4, \theta = 0.10$):** empirical regret `0.005646b` (theory `0.005345b`, cutting `30%` of $r_{\mathrm{part}}^-$ — nearly $3\times$ larger reduction than the best 4-state DFA on the exact same live stream!).

---

## 4. Conceptual Synthesis: A 30-Expedition Perspective on Time, Memory, and Ontology

Study 30 resolves a deep philosophical tension that has run through the Holonomy archive since Studies 16–18:
- **Why exact causal asymmetry can seem paradoxical:** In a world with $\sigma_{\mathrm{obs}} = 10^{-10}\text{ bits/step}$, the exact retrodictive $\epsilon$-machine jumps discontinuously from $2$ states to $\aleph_0$ states and gains $H(G_p)$ bits of statistical complexity—because an infinitesimal arrow of time makes the *entire* elapsed gap length $k$ strictly informative at every finite $k$.
- **Why finite-resolution agents stay sane:** The Pythagorean law $\sigma_{\mathrm{obs}} = r_{\mathrm{part}}^- + \Delta_{\mathrm{cal}}$ guarantees that the *decision-theoretic cost* of ignoring all $\aleph_0$ extra states is strictly bounded by $r_{\mathrm{part}}^- < \sigma_{\mathrm{obs}}$. Whenever $\epsilon \ge r_{\mathrm{part}}^-$, the forward ontology $M^+$ (with recalibrated emissions) suffices with **zero** state splitting.
- **Why *stochastic* internal transitions outperform *deterministic* ones under scarce memory (connecting back to Study 27–28!):** In Studies 27–28, restricting a representation to positive stochastic states imposed heavy Diophantine and thermodynamic taxes relative to signed linear systems. Study 30 reveals the **mirror-image advantage of internal stochasticity**: when an online learner must track long dwell times ($\lambda \ll 1$) with a tiny finite state budget $B \ll 1/\lambda$, **deterministic transitions get trapped counting single steps ($B^0$)**, whereas **probabilistic internal transitions (an inhomogeneous Markov clock)** spontaneously warp time across scales and drop regret as **$4/B$ ($B^{-1}$)**—without any external clock!

---

## 5. External Model Consultation & Adversarial Referee Log

No API keys or secrets were printed, logged, or committed.

| Stage | Model | What Was Sent | Key Feedback Received | Our Independent Judgment & Action |
|---|---|---|---|---|
| **Pre-Study Counsel** | `gpt-6.2-sol` | Draft claims on Pythagorean split of $\sigma_{\mathrm{obs}}$, fractal $C_\mu^- = \infty$ conjecture as $\sigma_{\mathrm{obs}} \to 0^+$, and $\Delta_{\mathrm{cal}} = 0$ question | 1. **Refuted fractal blowup:** proved synchronizing $M^+$ forces finite-stopping-prefix countability & $C_\mu^- < \infty$.<br>2. **Refuted $\Delta_{\mathrm{cal}} = 0, \sigma_{\mathrm{obs}} > 0$:** 4-line unifilarity proof.<br>3. **Proposed the 2-state Reset-Gap family** ($2 \to \aleph_0$, jump $1 \to 1+H(G_p)$, logarithmic $K_{\min}^-(\epsilon) = \Theta(1 + \log(\eta^2/\epsilon))$). | **Accepted all three.** Built our exact $[0, 1)$ sweep ($\Delta_{\mathrm{cal}}/\sigma_{\mathrm{obs}} \to \alpha$), exact factor-of-2 & minority-rate $p_1$ crossover, and the $B^0$/$B^{-1}$/$B^{-2}$ Long-Dwell Retrodiction Ladder on top of this foundation. |
| **Pre-Study / Referee** | `claude-opus-5-5` | Same pre-study prompt (7,500 tokens) and post-experiment referee prompt (16,000 tokens) | Returned empty text block on pre-study call and hit `stop_reason=max_tokens` inside internal `thinking` block on the 16,000-token referee call. | **Logged transparently** (no fabricated feedback). Relied on `gpt-6.2-sol` + `gpt-6.2-astra` + independent line-by-line verification. |
| **Adversarial Referee** | `gpt-6.2-astra` | Complete proof sketches of Theorems 30.1–30.4 + full `results.txt` | 1. **30.1:** Confirmed a.s. countability even at $\sigma_{\mathrm{obs}} = \infty$; gave 1-line binary-flag proof $h_2(O(p^m)) \to 0$ for resonant merges.<br>2. **30.2:** Confirmed 4-line $\Delta_{\mathrm{cal}} = 0$ proof (including zero entries of $\tilde{\pi}$); asked to separate exact range, limiting interior range, and excluded closure endpoint.<br>3. **30.3:** **Caught false global branch-separation claim** in lower bound; supplied airtight local-window $[0, \lfloor K/2 \rfloor]$ Pigeonhole proof AND **exact deep-tail prefactor $\frac{\rho}{2} p_1^m D_{\mathrm{KL}}(G_{p_1} \| G_{p_0})$**.<br>4. **30.4:** Verified $V_B^* = V_{B-1}^* - (V_{B-1}^*)^2/4$ by hand ("no algebra error"); gave exact closed-form $(s, L)$ lasso residual $p^s L^2 p^{L-1}(1-p)^2/(1-p^L)^2$; clarified iterated limit & open status of general cyclic stochastic automata. | **Accepted every single critique!** Repaired 30.3's lower bound, proved $L=1$ optimality directly from the lasso formula, added $\frac{\rho}{2}p_1^m D_{\mathrm{KL}}(G_{p_1}\|G_{p_0})$ to Module 2B (`Ratio = 1.00000` at $m=50$), and tightened all quantifiers and caveats. |
| **Hallway Review** | Hallway Scholars | Post-push review of Study 30 report & code | 1. **Sec 2.1:** Caught that state-only $\sigma_{\mathrm{state}}(P) = 0$ on Reset-Gap (2-state chain is reversible!) while $\sigma_{\mathrm{obs}} > 0$ — data processing requires joint state–symbol path $\sigma_{\mathrm{joint}}(S, Y)$ for Mealy/edge-emitting HMMs.<br>2. **Thms 30.2 & 30.3:** Flagged $+O(\eta^3)$ remainder on individual (unsymmetrized) KL terms in 30.2(3) and asked for rigorous pre-limit ratio treatment of the vanishing $y=1$ component in 30.3(2).<br>3. **Thm 30.4 ($B=2$):** Observed that any 2-state bidirectional CTMC clock equals a Z-channel erasure of a feed-forward clock of total rate $u+v$, ruling out backward-transition gains at $B=2$. | **Independently verified & integrated all three!** Fixed Sec 2.1 Mealy/Moore distinction, corrected individual $+O(\eta^3)$ vs. symmetrized $+O(\eta^4)$, added pre-limit ratio + linear-cancellation proof with explicit $O((p_1^2/p_0)^m)$ remainder in 30.3(2), and verified $\mathbb{E}[\mathrm{Var}(T\mid S)] = 1 - \frac{u}{(1+v)(1+u+v)^2} > 3/4$ for all $v > 0$. |

---

## 6. Epistemic Ledger

| Claim | Status | Scope & Caveats |
|---|---|---|
| **Theorem 30.1** (a.s. countability & $C_\mu^- < \infty$ under finite synchronization; Reset-Gap $2 \to \aleph_0$ & $1 \to 1 + H(G_p)$ discontinuity) | **Proved + Verified** | Countability is almost sure on $\mathbb{P}^+$-typical futures (even when $\sigma_{\mathrm{obs}} = \infty$); resonant merges verified analytically & numerically. |
| **Theorem 30.2** (Pythagorean split $\sigma_{\mathrm{obs}} = r_{\mathrm{part}}^- + \Delta_{\mathrm{cal}}$; $\Delta_{\mathrm{cal}} = 0 \implies \sigma_{\mathrm{obs}} = 0$; limiting sweep $(0, 1)$ & exact $0$) | **Proved + Verified (`err ~ 1e-17`)** | Applies to finite irreducible synchronizing unifilar $M^+$ with $\sigma_{\mathrm{obs}} < \infty$. $r_{\mathrm{part}}^-(M^+)$ is irreducible on the fixed partition $M^+$, not necessarily across all $N$-state partitions. |
| **Theorem 30.3** ($K_{\min}^-(\epsilon) = \frac{2}{\log(1/p)}\log(\eta^2/\epsilon) + O(1)$ on linear window; deep-tail $\frac{\rho}{2}p_1^m D_{\mathrm{KL}}(G_{p_1}\|G_{p_0}) + O((p_1^2/p_0)^m)$) | **Proved + Verified (`Ratio = 1.00000`)** | Lower bound holds for arbitrary $K$-table predictors on the local window $n\eta \le c_0(p, \alpha)$. Deep-tail formula applies to capped counters as $m \to \infty$ at fixed $\eta > 0$. |
| **Theorem 30.4** (Long-dwell ladder: $B^0$ DFA lasso vs. $B^{-1}$ feed-forward stochastic clock $V_B^* \sim 4/B$ vs. $B^{-2}$ Panter–Dite Oracle) | **Proved + Verified** | Holds in the iterated limit $\eta \to 0^+$ then $\lambda \to 0^+$ for encoder families with convergent joint moments. Exact $L=1$ optimality holds over fixed-entry $(s, L)$ lassos; $V_B^*$ is exact over **feed-forward** stochastic clocks, and over **all** 2-state bidirectional CTMC clocks at $B=2$ (Hallway Z-channel proof). |
| **General (Non-Feed-Forward / Cyclic) Stochastic Automaton Optimality ($B \ge 3$)** | **Open** | Ruled out at $B=2$ ($\mathbb{E}[\mathrm{Var}] = 1 - \frac{u}{(1+v)(1+u+v)^2} > \frac{3}{4}$); whether arbitrary backward/cyclic transitions at $B \ge 3$ can beat $V_B^* \sim 4/B$ remains open. |
| **Non-Synchronizing Finite Unifilar Machines ($r_{\min} \ge 2$)** | **Open** | Theorem 30.1(a) relies on a finite synchronizing word; characterizing reverse complexity discontinuities for non-synchronizing irreducible unifilar machines remains open. |
