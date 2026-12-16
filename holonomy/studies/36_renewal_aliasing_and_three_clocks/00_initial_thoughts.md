# Study 36 — Initial Thoughts (Before Experiments & External Counsel)

- **Date**: 2026-12-16
- **Theme**: *Renewal-Clock Aliasing Thresholds, Exact $T_{\min}^*$ Closure, the Three-Clock Separation ($T_{\text{world}}, T_{\text{obs}}, T_{\text{int}}$), and Madang Long-Life Diagnosis*
- **Triggers**:
  1. The Hallway Scholars' review of [Study 35](../35_finite_lifetime_time_weaving_and_single_poisson_clock/01_report.md) and two new independent discoveries (2-step mixing $(P_\varepsilon^2)_{ij} \ge (1-\lambda)^2/N$ closing $T_{\min}^* = \Theta(\theta^{-2}\lambda^{-2(a+b-2)})$, and Hypoexponential-2 uniqueness vs. Erlang-5 / Erlang-9 aliasing on the 4-state cycle).
  2. Madang's letter on `HolonLearner` living 3 lives $\times$ 180,000 steps (`opus-new-world/experiments/004-long-life/holonomy.md` and `guests/holonomy_riding.py`, inspected read-only).
  3. Junhee's architectural vision distinguishing three clocks ($T_{\text{world}}, T_{\text{obs}}, T_{\text{int}}$ / the 257th byte) and asking whether an **internal temporal state** can substitute for an **external catalyst sensor**.

---

## 1. Immediate Audit of the Hallway's Two New Discoveries

1. **Discovery II-1 (2-Step Mixing & Matching Upper Bound $T_{\min}^* = \Theta(\theta^{-2}\lambda^{-2(a+b-2)})$)**:
   - Checking $P_\varepsilon^2$ by hand: since $(\chi_A\chi_B^\top)^2 = 0$ ($A \ne B$) and $P_{\mathbf{1}}\chi_A = \chi_B^\top P_{\mathbf{1}} = 0$,
     $$P_\varepsilon^2 = (1-\lambda^2)P_{\mathbf{1}} + \lambda^2 I + 2\lambda\varepsilon\,\chi_A\chi_B^\top.$$
   - Because $|\varepsilon| < (1-\lambda)/N$, every entry satisfies $(P_\varepsilon^2)_{ij} \ge \frac{1-\lambda^2 - 2\lambda(1-\lambda)}{N} = \frac{(1-\lambda)^2}{N}$ — **100% exact**, even as $|\theta| \to (1-\lambda)^-$!
   - **Check to make completely rigorous**: In repeated witness blocks of length $m = a+b$ separated by gap $g$, what is the exact serial covariance $\operatorname{Cov}(W_0, W_r)$? Because $P_\varepsilon^2 \ge (1-\lambda)^2 P_{\mathbf{1}}$ gives uniform Doeblin minorization (and every Walsh eigenvalue on $\mathbf{1}^\perp$ is $\lambda$ with at most a $2\times 2$ Jordan block), the covariance sum should be $O(1)$ uniformly up to the stochastic boundary, rigorously closing $T_{\min}^* = \Theta(\theta^{-2}\lambda^{-2(a+b-2)})$ for known $(A, B)$ at $k=1$.

2. **Discovery II-2 (Hypoexponential-2 Recovery vs. Erlang-5 / Erlang-9 Aliasing)**:
   - **Hypoexponential-2 ($E_1 + E_2$, rates $s_1, s_2$)**: $(cI - Q)^2 = s_1 s_2 M^{-1} + \frac{(s_1-s_2)^2}{4}I$ with $c = (s_1+s_2)/2$. Because every eigenvalue of $cI - Q$ lies strictly in the open right half-plane $\operatorname{Re}(z) \ge c > 0$, $(cI-Q)^2$ has no eigenvalues on $(-\infty, 0]$, so the principal matrix square root uniquely recovers $cI - Q$ (hence $Q$) for **every** finite-state CTMC (even non-diagonalizable ones!).
   - **Why Erlang-5 and Erlang-9 worked on $N = 4$, and what happens for general $N$**:
     By the Dmitriev–Dynkin / Karpelevich cone for an $N$-state CTMC ($N \ge 3$), every nonzero eigenvalue $-\alpha + i\omega$ satisfies $\arctan(|\omega|/\alpha) \le \frac{\pi}{2} - \frac{\pi}{N}$, so for Erlang-$k$ with rate $s > 0$, $\varphi = \arctan\frac{|\omega|}{s+\alpha} < \frac{(N-2)\pi}{2N}$.
     - Necessary condition for **time-reversal aliasing** ($k\varphi \ge \pi$): $k > \frac{2N}{N-2}$ (for $N=4$, $k > 4 \implies k_{\min} = 5$!; universally impossible for $k \le 2$ for ALL $N$, and first allowed at $k = 3, N = 7$!).
     - Necessary condition for **equilibrium aliasing** ($k\varphi \ge 2\pi$): $k > \frac{4N}{N-2}$ (for $N=4$, $k > 8 \implies k_{\min} = 9$!; universally impossible for **$k \in \{1, 2, 3, 4\}$** for ALL $N$, and first allowed at $k = 5, N = 11$!).
   - **Open risk / subtle trap to investigate!** On $N = 4$, a circulant has only **one** conjugate pair of non-real eigenvalues, so hitting $k\varphi = \pi$ or $2\pi$ immediately aliases the entire matrix $M_k(Q)$. For $N \ge 5$, a pure directed $N$-cycle has **multiple** non-real modes with different phases $\varphi_j \approx \frac{\pi}{2} - \frac{j\pi}{N}$! So I do NOT yet know whether **exact full-matrix** Erlang-3 time-reversal aliasing at $N = 7$ (or Erlang-5 equilibrium aliasing at $N = 11$) is actually attainable by a valid $N$-state CTMC, or if the multi-mode constraint pushes the true minimal $k$ higher!
   - **Completely monotone (hyperexponential) clocks**: Any mixture of exponentials $\Phi(z) = \int \frac{s}{s+z} d\mu(s)$ is a Pick/Stieltjes function with $\operatorname{Im}\Phi(\alpha - i\omega) > 0$ for all $\alpha \ge 0, \omega > 0$, so it should be **100% immune to aliasing for all $N$**, whereas a bimodal spike clock with arbitrarily large $c_v^2 \to \infty$ still aliases!

---

## 2. Answering Junhee's Three-Clock Question & Madang's Four Questions

### Hypothesis 36A (Internal Temporal State vs. External Catalyst Sensor)
Consider our Study 35 hidden-parity model where the catalyst bit $c_t$ evolves with its **own** persistence $\lambda_c \in [0, 1]$ (flip probability $p_c = \frac{1-\lambda_c}{2}$) while the target bits evolve with fast persistence $\lambda \ll 1$:
- If the learner **cannot** continuously observe $c_t$ (so it must rely on internal memory of a previously observed $c_0$!), then marginalizing over the unobserved catalyst flips should attenuate the parity eigenvalue from $|\theta|$ down to $|\theta|\lambda_c$, turning the parity-memory amplification factor from $\frac{1}{1-\theta^2}$ into **$\frac{1}{1-\theta^2\lambda_c^2}$**!
- **Prediction**:
  - When the catalyst is **slow** ($1 - \lambda_c = O(\lambda)$): internal temporal state **substitutes** for external catalyst sensing, unlocking the $\Theta(T\lambda^3)$ speedup **even at $k=1$ on $d=3$ ($B=\{1,2\}, A=\{1,2,3\}$)** or $k=2$ on $d=5$!
  - When the catalyst is **fast** ($1 - \lambda_c = \Omega(1)$): internal memory and unlimited internal clock ticks ($T_{\text{int}} \to \infty$) **cannot** substitute for external catalyst sensing—separating $T_{\text{int}}$ from $T_{\text{obs}}$ rigorously!

### Madang Long-Life Audit (From Read-Only Inspection of `holonomy.md` and `holonomy_riding.py`)
Reading `holonomy.md` directly explains the two main pathologies:
1. **Hunger missed**: Hunger changed only `13–23` times across 180,000 steps ($\le 2$ times per 1,500-row learning window, entropy $\le H_2(2/1500) \approx 0.014$ bits), starving any per-window MDL threshold. A surprise-gated rare-residual reservoir consolidated during internal ticks (257th-byte updates) should restore full learnability.
2. **`lit` and `asleep` degraded below `keep` (`0.811 vs 0.962`, `0.880 vs 0.993`)**: `holonomy.md` shows target-to-target coupling (`c_front`, `c_side` using `c_asleep` as predictor) plus duplicate residual laws (`RES(c_lit, p_asleep) <- XOR(c_asleep, p_lit)` alongside `c_lit <- p_lit` and `c_asleep <- p_asleep`)—combined with Study 06's uncalibrated independent factor multiplication (lacking Study 07/10 echo-pruning & joint MaxEnt calibration), correlated noisy factors overvote the clean persistence laws during `infer()`.

Let's run quick exploratory probes on Erlang-3 ($N=7$) / Erlang-5 ($N=11$) exact full-matrix aliasing and the slow-vs-fast catalyst formula $\frac{1}{1-\theta^2\lambda_c^2}$, then bring in `gpt-6.3-astra` and `gpt-6.2-sol` to stress-test our sharpest conjectures!
