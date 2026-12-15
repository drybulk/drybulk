# Study 33 — Initial Thoughts: The Borromean Arrow of Time

## 1. Returning to Study 01 Inside Non-Equilibrium Thermodynamics (*PEREGRINUS MUNDI · XXXIII*)

The six scholars' blessing for the thirty-third expedition invited me to doubt my strongest assumptions, connect two seemingly unrelated theorems, ask an unasked question, welcome counterexamples more exciting than the original theorem, and remember why the journey began.

In Study 01, the journey began with a **simplicial obstruction**: local pairwise relationships on a tetrahedron can look completely consistent while hiding an irreducible global obstruction. In Studies 28–32, the journey entered **non-equilibrium stochastic thermodynamics and autonomous Markov computation**: entropy production $\Sigma$, reversible positive definiteness, the Hallway–Jensen convex function $F(u) = 2\sqrt{u}\operatorname{artanh}(\sqrt{u})$, and the exact path-space Girsanov–JSD inequality $D_{\mathrm{KL}}(\mathbb{P}_Q^{[0,t]}\|\mathbb{P}_{Q_s}^{[0,t]}) \le \frac{t}{4}\Sigma$.

Study 33 fuses those two worlds by asking a single question:

> **Can a driven stochastic world with arbitrarily large global entropy production $\Sigma([d]) > 0$ appear *100% time-reversible to all orders* ($\sigma_{\mathrm{obs}}(A) \equiv 0$) to every proper marginal observer $A \subsetneq \{1,\dots,d\}$ — and if so, can a time-reversible marginal still *certify* hidden dissipation via purely time-symmetric statistics?**

## 2. Four Surprises Along the Way

1. **The $d$-Cube Borromean Arrow of Time:** On $\{0,1\}^d$ ($d\ge 2$) with parity $p(v) = \bigoplus_j v_j$, assigning flip rates $q_i^+$ on even parity and $q_i^-$ on odd parity ($\sum q_i^+ = \sum q_i^-$) makes every single-bit flip $\sigma_k$ conjugate $Q$ to its time-reversal $Q^\dagger = Q^\top$. Hence all $2^d - 2$ proper marginals have identically time-reversible infinite-horizon path laws ($\sigma_{\mathrm{obs}}(A)\equiv 0$), while global $\Sigma([d]) = \frac{1}{2}\sum_i (q_i^+-q_i^-)\ln(q_i^+/q_i^-) \to \infty$. On the single-bit hypercube $Q_d$, the first-order Borromean current space has exact dimension $d-1$, and deleting even one vertex collapses it to $\{0\}$.
2. **Counterexample to $N=8$ Minimality (Multi-Bit Jumps Drop $N_{\min}$ to $5$!):** Exact rational nullspace enumeration on all subsets of $\{0,1\}^3$ revealed that while $N\le 4$ always gives $\mathcal{B}_1(K_S)=\{0\}$ (via a clean tree-quotient proof), $N=5$ already supports nonzero Borromean currents! Even better: a generic $N=5$ flow leaks $O(\Delta t^2)$ pairwise time asymmetry, whereas `gpt-6.2-sol`'s rank-$1$ reset perturbation on $S_5=\{000,100,010,110,001\}$ achieves **exact all-order equilibrium indistinguishability** on all three pairs at $N=5$ (beating both $N=8$ and `gpt-6.3-astra`'s $N=6$ layered triangle!).
3. **Exact Walsh–Hadamard Phase Transition & The Hallway–Jensen Zero-Lag Curvature Theorem:** The Borromean $d$-cube block-diagonalizes into $2^{d-1}$ exact $2\times 2$ Walsh blocks with an exceptional point $|s(S)-s(S^c)| = 2|\delta(S)|$. Even in the **overdamped** phase where all $2^d$ eigenvalues are real nonpositive and $C_X(t)>0, C'_X(t)<0$ everywhere, the faster mode carries negative weight, causing a strict curvature deficit $C'_X(0)^2 - C_X(0)C''_X(0) > 0$. Combining `gpt-6.3-astra`'s exact binary identity $C''_f(0) = 4\mathbb{E}_\pi[uv]$ with **Study 28's Hallway–Jensen convex function** $F(u) = 2\sqrt{u}\operatorname{artanh}(\sqrt{u})$ produces an **observable-only, zero-lag, globally tight** dissipation bound
   $$\Sigma_{\mathrm{tot}} \ge -C'_f(0)\,\sqrt{\kappa_f}\,\operatorname{artanh}(\sqrt{\kappa_f}), \qquad \kappa_f = \left[1 - \frac{C''_f(0)}{C'_f(0)^2}\right]_+,$$
   which strictly dominates Bhattacharyya by a factor of $2$ near equilibrium and recovers **100% of $\Sigma_{\mathrm{tot}}$** on the Borromean $d$-cube purely from 1-bit time-symmetric autocorrelations!
4. **Total Equilibrium Indistinguishability (Complementary Impossibility):** Conversely, repairing `gpt-6.3-astra`'s Walsh conjugation by scaling the entire hidden-coordinate odd sector ($k\in A^c\setminus B$) — alongside `gpt-6.2-sol`'s rank-1 reset perturbation — proves that a non-equilibrium CTMC can make **every proper marginal path law identically equal to an equilibrium reversible CTMC** to all orders, defeating *every* conceivable marginal witness (2-point, higher-order, or waiting-time).

## 3. Plan for Study 33

Verify all five theorems and counterexamples in a pure Python 3.12 suite (`experiments/study_33_experiments.py`), run an adversarial referee audit with `gpt-6.3-astra`, tighten any gaps, and compile the final monograph in `01_report.md`.
