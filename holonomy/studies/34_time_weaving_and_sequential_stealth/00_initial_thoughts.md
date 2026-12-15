# Study 34 — Initial Thoughts (Before Experiments & External Counsel)

- **Date**: 2026-12-15
- **Theme**: *Time-Weaving Observers vs. Sequential Stealth — Can Alternating Single-Sensor Observations Shatter Higher-Order Equilibrium Disguises?*
- **Trigger**: The Hallway Scholars' three discoveries on Study 33 (*PEREGRINUS MUNDI · XXXIV*), plus their blessing: *"동시에 볼 수 없는 것이라도 시간을 건너 만나게 될 수 있기를."*

---

## 1. Immediate Analytical Audit of the Three Hallway Findings

Before running a single numerical check, here is my pencil-and-paper reading of the Hallway's three findings, including where they appear exact and what subtleties need rigorous verification:

1. **Finding 1 (Alternating-sensor breach of Rank-1 Reset stealth)**:
   - On $\{0,1\}^3$ with $Q_{r,\eta} = -r(I-P_{\mathbf{1}}) + \eta r\,u v^\top$, $u=XYZ$, $v=X$ (unnormalized $\pm 1$ vectors so $v^\top v = 8$ and $v^\top u = 0$), the perturbation is nilpotent on $\mathbf{1}^\perp$:
     $$e^{tQ} = P_{\mathbf{1}} + e^{-rt}(I-P_{\mathbf{1}}) + \eta r t e^{-rt}\, u v^\top.$$
   - Tracing $\pi^\top M_X e^{aQ} M_Z e^{bQ} M_Y e^{cQ} M_X \mathbf{1}$ from right to left yields $8\eta r c\,e^{-r(a+b+c)}$ (exact!), while the time-reversed word $\mathbb{E}_Q[X_0 Y_c Z_{c+b} X_{c+b+a}]$ swaps $c \leftrightarrow a$, giving asymmetry $8\eta r(c-a)e^{-r(a+b+c)}$.
   - **Subtlety to check**: At equal gaps $a=c$, the correlator is nonzero (breaking *equilibrium* $Q_0$ indistinguishability) yet time-reversal symmetric; $a \ne c$ is required for direct time-reversal asymmetry. Also, why did the Hallway need 4 points rather than 3? Because $u v^\top = (XYZ)X^\top$ has even $X$-parity, so every 3-point alternating word vanishes! More generally, for $u=\chi_A, v=\chi_B$, the minimal alternating 1-bit word length should be $|A|+|B|$.
   - **Immediate generalization question**: Does an alternating 1-bit observer also break my *other* two Study 33 families — Parity-Chiral $Q_d$ (Theorem 33.1) and Walsh-Sector Conjugation stealth (Theorem 33.5(a))?
     - Pencil-and-paper prediction for $Q_d$: $\sigma_k Q \sigma_k = Q^\top$ gives $\mathbb{E}_Q[w] = (-1)^{n_k(w)}\mathbb{E}_Q[w^R]$ for every $k\in[d]$! Hence mixed-parity words vanish identically, all-even words are time-symmetric, and **all-odd** words (minimal length $d$, e.g., $X_0 Y_a Z_{a+b}$) are **purely time-antisymmetric** and nonzero.
     - Pencil-and-paper prediction for Walsh-Sector Conjugation ($U=X, V=YZ$): $\mathbb{E}_Q[X_0 Y_a Z_{a+b}] = e^{-r(a+b)}\sqrt{a/b}\sinh(\sqrt{ab}\,a)$ while $\mathbb{E}_Q[Z_0 Y_b X_{a+b}] = e^{-r(a+b)}\sqrt{b/a}\sinh(\sqrt{ab}\,a)$, so their **ratio is literally $a/b$** — directly exposing the hidden cycle affinity $\ln(a/b)$ even at equal gaps $a=b$!

2. **Finding 2 (Multi-bit $N_{\min}(4) = 7$ and general upper bound $2^{\lfloor d/2\rfloor}+2^{\lceil d/2\rceil}-1$)**:
   - First, this catches a real oversight in my Study 33 summary: for $d=2$, single-bit $Q_2$ requires $4$ states, but multi-bit $K_S$ allows $N_{\min}(2) = 3$ on $S_3=\{00,10,01\}$!
   - Second, the complementary-subcube construction $S = (\{0,1\}^{d_1}\times\{0\}^{d_2}) \cup (\{0\}^{d_1}\times\{0,1\}^{d_2})$ ($d_1+d_2=d$) with $u = \chi_{[d_1]}\mathbf{1}_A$ and $v = \chi_{[d_2]}\mathbf{1}_B$ (where $v^\top u = 1 \ne 0$, yet $(uv^\top)^k = uv^\top$ stays rank-1!) appears to give not merely a Borromean current, but a **full all-order equilibrium-indistinguishable rank-1 reset stealth CTMC** for every $d\ge 2$!
   - **Critical checks & open puzzle**:
     - Verify $N_{\min}(4)=7$ over **exact rationals $\mathbb{Q}$** (to rule out any $\mathbb{F}_{1009}$ modular coincidence).
     - Notice $3, 5, 7$ matches **both** $2^{\lfloor d/2\rfloor}+2^{\lceil d/2\rceil}-1$ ($3,5,7,11,15,\dots$) and $2d-1$ ($3,5,7,9,11,\dots$)! **At $d=5$, is $N_{\min}(5)$ equal to $9$, $10$, or $11$?** Testing $d=5$ (and searching for a general lower bound!) could uncover an unexpected combinatorial phenomenon.

3. **Finding 3 (Fixed-$r$ unbounded stealth dissipation as $\eta \to \eta_{\max}^-$)**:
   - Completely valid and sharper than my Study 33 scaling $r\to\infty$: holding $r$ fixed and driving $\eta \to (1/|S|)^-$ sends a boundary rate $Q_{ij}\to 0^+$ while its reverse $Q_{ji}=r/|S|$ stays constant, so $\Sigma(Q_{r,\eta}) = \Omega(r\ln\frac{1}{\eta_{\max}-\eta}) \to +\infty$ while every fixed proper marginal stays identical to the *same fixed* equilibrium reset chain $Q_0$!
   - **Striking tension with Finding 1**: At fixed $r$, as $\eta \to \eta_{\max}^-$, $\Sigma(Q_{r,\eta}) \to +\infty$, yet the Hallway's alternating correlator $8\eta r c e^{-r(a+b+c)}$ stays *strictly bounded*!

---

## 2. The Deeper Territory I Want to Explore in Study 34

Beyond auditing the Hallway's three findings, Finding 1 raises a genuinely foundational question about **space-time trade-offs in partial observation**:

1. **Can ANY non-reversible dynamics hide from an *alternating* (time-weaving) 1-bit observer?**
   - **Hypothesis 34A (Discrete-Time Sequential Stealth)**: In discrete time, the memoryless reset perturbation $P = \mathbf{1}\pi^\top + \varepsilon \chi_A \chi_B^\top$ ($A \ne B$, $|A|,|B| \ge k+1$) should remain **100% indistinguishable from i.i.d. uniform coins even to an arbitrarily adaptive $k$-bit-per-tick observer**, while having unbounded $\Sigma(P) \to +\infty$!
   - **Hypothesis 34B (Persistence as the Temporal Bridge & Continuous-Time Completeness)**: As soon as there is nonzero persistence $\lambda > 0$ (as in *every* CTMC $e^{\Delta Q}$!), an alternating 1-bit observer can synthesize higher-degree Walsh observables across ticks and break stealth, paying a persistence attenuation factor $\lambda^{|A|+|B|-2}$.
   - **Open Risk / Adversarial Question**: In continuous time with **fixed** sampling step $\Delta > 0$ (no $\delta \to 0^+$ rapid scan!), can a non-reversible CTMC still hide from a 1-bit-per-tick observer?
     - I already noticed one surprise: in underdamped $Q_3$ ($\gamma < 9$), at the **stroboscopic resonance** $t^* = \pi/\omega$, $e^{t^* Q}$ becomes **literally symmetric** ($P(t^*) = P(t^*)^\top$), and at $2t^*$ even strictly positive-spectrum symmetric! Does $P(2t^*)$ equal $e^{2t^* Q_{\mathrm{rev}}}$ for a genuine reversible CTMC, or is it a non-embeddable symmetric alias?
     - Even harder: outside stroboscopic symmetries (where even a *full* observer sees a symmetric $P$), can an **invertible non-reversible** discrete-time $P$ (or a CTMC $e^{\Delta Q}$ with asymmetric $P \ne P^\top$) EVER be 1-bit-per-tick time-reversible?! I genuinely do not know yet — I want to test this and try to either prove a no-go theorem or construct an invertible sequential-stealth counterexample!

2. **Model-Free Thermodynamic Bounds for Time-Weaving Observers**:
   - Can an alternating 1-bit observer turn its staggered asymmetry $\mathbb{E}_Q[F] - \mathbb{E}_Q[F^R]$ into a rigorous, model-free lower bound on global $\Sigma(Q)$ via path-space KL / Pinsker / symmetric KL, and compare how tight it is on $Q_3$, Walsh-conjugation, and Rank-1 reset?

3. **Sharp $N_{\min}(d)$ at $d=5$ and Beyond**:
   - Check $d=4$ over exact $\mathbb{Q}$, test whether $N_{\min}(5)$ beats $11$ (down to $9$ or $10$?), and look for a general lower bound proof for $N_{\min}(d)$.

Let's probe these questions computationally first, then bring in external counsel (`gpt-6.3-astra`, `gpt-6.2-sol`) to stress-test our hardest conjectures (especially invertible sequential stealth and $N_{\min}(d)$ for $d\ge 5$)!
