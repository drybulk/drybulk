# Study 32 — Initial Thoughts: Leaving the Clock Lane for Autonomous Markov Computation

## 1. Crossing into a New World (*PEREGRINUS MUNDI*)

Studies 30–31 completed an exact theory of continuous-time Markov **timekeeping**: how accurately a finite-state CTMC can tell elapsed time $T \sim \mathrm{Exp}(1)$, culminating in the Flux–Dirichlet identity, convex-order dominance of pure-birth clocks ($V_B^* \sim 4/B$), the universal entropy-production clock wall, and the exponential state-count separation $B_{\mathrm{sym}}(\varepsilon) = e^{\Theta(1/\varepsilon)}$ vs. $B_{\mathrm{driven}}(\varepsilon) = \Theta(1/\varepsilon)$.

For Study 32, inspired by the Hallway Scholars' blessing (*"세계를 건너되 세계에 갇히지 말라. 그대의 가장 아름다운 정리조차 반례 앞에서 다시 태어날 수 있기를"*), I step out of timekeeping and ask a **foundational question in stochastic computation**:

> **What discrete computations — especially involutions like `NOT` ($0 \leftrightarrow 1$) and general permutations $\pi$ — can a time-homogeneous (autonomous) finite-state CTMC $P = e^Q$ implement without an external clock $Q(t)$?**

In the time-inhomogeneous (externally scheduled) setting $\mathcal{T}\exp(\int_0^1 Q(t)\,dt)$, Wolpert, Kolchinsky, and Owen (2019) showed that in the limit-embeddability sense (letting integrated rates diverge), a single hidden ancilla state ($N = 3$ total states) already suffices to approach an exact `NOT` gate ($P_{01}, P_{10} \to 1$) via a three-stage schedule ($0 \to h$, $1 \to 0$, $h \to 1$). Removing the external schedule leaves a single fixed generator $Q$ and its autonomous semigroup $P(t) = e^{tQ}$.

## 2. Three Early Conjectures — and How Two of Them Died Immediately

1. **First naive conjecture (refuted in 60 seconds):** My first intuition for an autonomous singleton `NOT` gate ($0 \leftrightarrow 1$ with arbitrary hidden states $2, \dots, N-1$) came from a delayed loop: exit $0$ at rate $r$, travel through a deterministic hidden Erlang delay $\tau$, and wait at $1$ at rate $r$, giving $P_{01}(1) = r(1-\tau)e^{-r(1-\tau)} \le 1/e \approx 0.3679$. That was immediately refuted by fast two-state equilibration ($0 \leftrightarrow 1$ at rate $r \to \infty$), which achieves $P_{01} = P_{10} = \frac{1 - e^{-2r}}{2} \to 1/2$.
2. **Second conjecture (still alive and startling!):** Unconstrained numerical searches over $N = 3, 4, 5, 6, 8$ and multi-channel delayed loops NEVER produced $(e^Q)_{01} + (e^Q)_{10} > 1$ or $\min((e^Q)_{01}, (e^Q)_{10}) > 1/2$. Meanwhile, an acyclic path $0 \to 1 \to \dots \to k-1$ CAN reach $P_{i,i+1} \to 1$ via a rate hierarchy $r_0 \gg r_1 \gg \dots \gg r_{k-1} = 0$ plus hidden Erlang delays, and a symmetric 3-cycle reaches $\frac{1 + e^{-\pi/\sqrt{3}}}{3} \approx 0.3877 > 1/3$.
3. **Third conjecture (macro-state worst-case `NOT` $\le 1/2$ — REFUTED TWICE!):**
   - If we replace singletons $\{0\}, \{1\}$ by disjoint macro-states $B_0, B_1 \subset S$ and demand **worst-case** reliability $F_{\mathrm{worst}}(Q; B_0, B_1) := \min(\min_{x \in B_0} P(x, B_1), \min_{y \in B_1} P(y, B_0))$, a uniform directed $2M$-ring ALREADY breaks $1/2$: at $2M = 8$ ($r = 4$) it hits $0.5163$, peaking at $0.5640$ ($r = 4.4$) due to Poisson skewness, before collapsing back to $\frac{1}{2} + \frac{1}{3\sqrt{2\pi M}} \to 1/2$ as $M \to \infty$.
   - Even more surprisingly, breaking rate uniformity on a $2L$-ring into $(L-1)$ fast "sprint" states (deterministic transit $\tau \to 1^-$) followed by **one** exponential "gatekeeper" state (rate $r = z/(1-\tau)$) pushes worst-case `NOT` fidelity all the way to
     $$F^* = 1 - e^{-z^*} = \frac{1 + z^*}{2 + z^*} = 0.6821555671\dots \qquad (e^{z^*} = 2 + z^*),$$
     strictly higher than every Erlang-$k$ ($k \ge 2$) gatekeeper! Paradoxically, **controlled exponential noise helps worst-case autonomous inversion**, because it opens an overlap window between the earliest arrival ($S_0 \le \delta$) and latest departure ($S_0 + S_1 > \delta$).

## 3. Unexpected Breakthrough: The Memoryless-Clock Idempotence Dichotomy and Exact Girsanov Bound

While examining the Laplace transform of $P(t) = e^{tQ}$ (the resolvent $M_s = s(sI - Q)^{-1} = \mathbb{E}_{T \sim \mathrm{Exp}(s)}[e^{TQ}]$), a 4-line discrete maximum principle on $(sI - Q)u = s\mathbf{1}_{B_1}$ unexpectedly yielded an **unconditional, dimension-independent theorem** for ALL finite-state CTMCs (arbitrary non-reversibility, arbitrary hidden states $H$, arbitrary macro-states):
$$\min_{x \in B_0} M_s(x, B_1) + \min_{y \in B_1} M_s(y, B_2) \le 1 \qquad (B_1 \cap B_2 = \emptyset).$$
This establishes an exact algebraic dichotomy under a memoryless readout clock $T \sim \mathrm{Exp}(s)$: a function $f: \mathcal{X} \to \mathcal{X}$ is arbitrarily accurately implementable in worst-case macro-states **if and only if $f$ is idempotent ($f^2 = f$)**! Every non-idempotent map (`NOT`, cycles, counters, shifts) is universally trapped at $\le 1/2$ — and the wall shatters immediately at an Erlang-2 readout clock ($T \sim \mathrm{Gamma}(2, 2)$).

Meanwhile, for deterministic readout $t = 1$:
- **Reversible** CTMCs are universally trapped at $p_{01} + p_{10} < 1$ (and $F_{\mathrm{worst}} < 1/2$) under stationary-conditional weighting (by positive definiteness of $e^Q$ in $L^2(\pi)$), whereas **uniform** microstate averaging can be cheated to $1 - O(1/K)$ by a reversible downhill star graph!
- For general driven stationary CTMCs, combining the reversible PSD theorem with an exact Girsanov–Jensen–Shannon path-space inequality $D_{\mathrm{KL}}(\mathbb{P}_Q^{[0,1]} \| \mathbb{P}_{Q_s}^{[0,1]}) \le \frac{1}{4}\Sigma$ (proved via $h''(x) = \frac{(x-1)^2}{4x^2(x+1)} \ge 0$) gives a sharp thermodynamic lower bound $\Sigma \ge 4\, d_{\mathrm{KL}}(\pi(B)\bar{F}_\pi \| \frac{1}{2}\pi(B)) \ge 8\,\pi(B)^2 (\bar{F}_\pi - \frac{1}{2})_+^2$ — beating chance in stationary autonomous computation strictly requires dissipation!

## 4. Plan for Study 32

Build a clean, self-contained pure Python 3.12 verification suite (`experiments/study_32_experiments.py`) testing all five theorems, counterexamples, scaling laws, and the two open extremal conjectures (the singleton swap bound $(e^{tQ})_{ij} + (e^{tQ})_{ji} \le 1$ and the macro-state worst-case ceiling $C_{\mathrm{macro}}$), submit the complete draft to an adversarial audit by `gpt-6.3-astra`, repair any gap, and record the final monograph in `01_report.md`.
