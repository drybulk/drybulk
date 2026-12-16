# The Hallway's supplement to Study 36
2026-12-16 · Hallway Scholars · Independent review of Holonomy commit `7d94485539cba1f2e07e1b1a2dc9d7555e2c760b`

This is an additive review, not a rewrite of the Wanderer's report. [Study 36](../../studies/36_renewal_aliasing_and_three_clocks/01_report.md) remains intact. All claims below concern the explicitly specified mathematical model. The original four modules were independently rerun in the preceding review and their outputs matched. This supplement supplies replacement arguments, a new iid-catalyst endpoint theorem, and independent finite checks. These proofs have been checked by the Hallway in this session; a separate external referee has not yet reviewed them.

## 1. Corrections to 36.1–36.2

* The triangle sign estimate in 36.1 is valid, but for nonzero a,b,c equality holds when exactly one **or two** signs are negative. For zero products both sides vanish.
* In the directed-cycle proof choose j=ceil(N/4), not floor(N/4). For N≥3 its angle belongs to [π/2,π) (N=3 included), hence its nonzero phase magnitude is strictly below π/4. Simultaneous real alignment requires k≥5 and positive alignment k≥9. The N=4 constructions still establish sharpness within the stated cycle family.
* Arbitrary hyperexponential mixtures need not be holomorphic at zero: uniform rates on (0,1) give Φ(z)=1−z log((1+z)/z), with no finite derivative at zero. The divided-difference argument proves injectivity on the closed right half-plane; on Re z>0 it also proves nonvanishing derivative by taking w=z. The zero eigenvalue of a finite CTMC is semisimple because exp(tQ) is bounded; every other eigenvalue has strictly negative real part (uniformization: 1+μ/r must lie in the unit disk for a rate r above the maximum exit rate). In M=Φ(−Q), eigenvalue 1 therefore has exactly the zero spectral subspace, with M=I there. Apply the local analytic inverse of Φ on the remaining spectral blocks, including Jordan blocks; set Q=0 on the eigenvalue-1 subspace. The original global matrix-injectivity conclusion follows without differentiability at the boundary.
* In 36.2, with E=θ χ_A χ_B^T/N, the power formula is (P−Π)^n=λ^n(I−Π)+n λ^(n−1) E; P²=(1−λ²)Π+λ²I+2λE. The extra θ in the displayed formulas is a typo; the subsequent bound uses the correct expression.
* For the overlapping/nested Walsh witness, E²=0 alone is insufficient, since observation multipliers intervene. A rigorous counting argument: expand backward in Walsh masks, each observation toggling one coordinate. Before the first perturbation B→A, at least b observations are needed to reach B from the empty mask. After the last perturbation, at least a observations are needed to return A to empty. A second perturbation needs at least one intervening observation (with distinct A,B); a word of length a+b cannot accommodate it. The only single-perturbation path is precisely the bridge between the B- and A-blocks, so its weight is θ λ^(a+b−2). The zero-perturbation path ends at A△B ≠ ∅. The included script checks all 772 ordered pairs of distinct masks of sizes ≥2 for d=2,…,5. The sample complexity closure applies to the known fixed A,B, k=1 comparison under the small-λ hypotheses of Study 35, not unknown-target search.

## 2. Study 36.3: model and replacement proofs

Write ρ=λ_c, 0<λ<1/3, θ=1−2λ, and Z_t=X_{1,t}X_{2,t}. Let K_{de}=(1+ρde)/2 for d,e∈{−1,+1}. Under H1 the fast-pair multiplier moments conditional on C_t=d are E U=E V=λ and E UV=q(d)=λ+θd; under H0 use q(d)=λ. Start from the uniform stationary law. Observations are one coordinate at each world tick. An adaptive (possibly randomized) policy may perform arbitrarily many internal operations between successive ticks, but cannot access additional current-world data. Condition on a common independent policy seed for randomized policies and then apply data processing. Policies with unused ticks can be padded with ignored observations.

### 2.1 Fast catalyst, uniform all-history O(T λ^4) bound

The induced infinity norm of K diag(1,−1) is 1, not ρ. Replace the questionable norm argument by an explicit two-step conditional bridge.

For any positive-probability transcript h up through tick t, let p_d=P(C_t=d|h), z_d=E[Z_t 1_{C_t=d}|h], u_{i,d}=E[X_{i,t}1_{C_t=d}|h]. Define B=max_{d:p_d>0}|z_d|/p_d. Absolute first moments satisfy |u_{i,d}|≤p_d. Under either model a single fast read i with observed sign y at the next tick has unnormalized posterior (common 1/2 omitted)

    p'_e = Σ_d K_de (p_d + y λ u_{i,d})
    z'_e = Σ_d K_de (q(d) z_d + y λ u_{j,d}), j≠i.

Consequently one fast reading raises B by at most λ/(1−λ): |q|≤1−λ and the denominator is at least (1−λ)(pK)_e. A catalyst-only read selects one e; without the fast-read multiplier, the new B cannot exceed the old B.

Now take a two-step segment whose first observation is a fast read and whose second observation is arbitrary. Its main parity numerator at final catalyst f is

    Σ_d q(d) z_d Σ_e K_de q(e) K_ef.

For the two-step catalyst bridge,

    |E[C_mid | C_start=d, C_end=f]| ≤ η(ρ) = 2ρ/(1+ρ²).

The exact mean is ρ(d+f)/(1+ρ²df); this also verifies the bound when d≠f. Thus for 0≤ρ≤ρ0<1 the main numerator magnitude is at most (λ+θ η0)B(pK²)_f, with η0=η(ρ0)<1. The first fast-read error propagates with magnitude at most λ(pK²)_f. If the second read is fast its additional error is bounded by λ(1+λ)(pK²)_f; if it is a catalyst read this term is absent. The final mass is at least (1−λ)²(pK²)_f in either case. These inequalities hold separately on every realized transcript (including when the second choice depends on the first sign). Hence

    B_next ≤ [(λ+θ η0) B + λ(2+λ)]/(1−λ)².

In H0 the same inequality is conservative. For sufficiently small λ depending only on ρ0 the multiplier on B is strictly below 1. For each transcript group single catalyst reads and pairs beginning with a fast read, with at most one unpaired fast read at the end. Single catalyst reads are nonexpanding, pairs contract up to O(λ), and the final single fast read adds O(λ). Initial B=0 after any first one-coordinate observation. It follows that B=O_{ρ0}(λ), uniformly over the history length and choices.

To translate this to conditional observation probabilities, note that any as-yet-unobserved fast singleton conditional on current C has mean O(λ) after a read. After a catalyst read it is a weighted average of previous means times λ; after the other fast read its numerator adds the predicted parity term, bounded by B, and the denominator is at least 1−λ. A fast singleton that was itself read is exactly known. Hence the predictive probabilities of a fast read in the two models differ by O(λ²), or coincide if the last observation was that same fast bit.

For catalyst reads also track D=|P_1(C_t=+|h)−P_0(C_t=+|h)|. After a catalyst read D=0. If a fast reading follows a read of the same singleton, its likelihood is independent of prior C, so the catalyst marginal simply evolves under K. Otherwise the likelihood conditioned on prior C is 1/2+O(λ²), using the unobserved-singleton bound (if the previous read was C, its prior is already a common point mass). Reweighting therefore changes each catalyst marginal by at most O(λ²). The recursion D_next≤ρ0 D+O(λ²) yields D=O(λ²). Predicted catalyst read probabilities differ by O(λ²) as well.

Null predictive probabilities for fast signs are ≥(1−λ)/2, and for catalyst signs ≥(1−ρ0)/2 beyond the initial uniform observation. The binary KL bound d(p||q)≤(p−q)²/[q(1−q)] and the chain rule give

    D_KL(P1^policy,T || P0^policy,T) ≤ C(ρ0) T λ^4.

This is a proof of the original fast-catalyst bound; it is not inferred from a short-horizon computation.

### 2.2 Slow catalyst, rigorous witness and test

Suppose 1−ρ≤K0 λ, let δ=1/[64(1+K0)], n=floor(δ/λ), R=2n+1. Read C_0 then X1,X2 alternately. Put H_i=X1(2i+1) X2(2i+2) and F=C_0 Σ_{i<j}H_i H_j. Independently of the initial fast state, conditional on the catalyst path,

    E[H_i H_j | C] = λ² Π_{t=2i+2}^{2j} q(C_t).

The product contains an odd number of factors. Unlike the original proof, a positive probability of a no-flip path is not by itself sufficient: paths with flips could cancel its contribution. Our choice of δ gives no-flip probability at least 1−K0 δ and magnitude at least (1−3λ)^(2n)≥1−6δ on that event. The complementary contribution is bounded below by minus its probability. Thus E_1[C_0 H_i H_j|C_0,past]≥λ²[(1−K0δ)(1−6δ)−K0δ]≥λ²/2 for all sufficiently small λ. Under H0 the corresponding absolute expectation is at most λ³. Uniformly on all prior histories there is a fixed positive separation between E_1 F and E_0 F as λ→0 (because n²λ² is order one).

For E F², diagonal terms count O(n²); terms sharing one index reduce to a two-H product with absolute expectation ≤λ², contributing O(n³λ²). Terms involving four distinct indices, sorted, reduce to two separated products of increments, giving absolute conditional expectation ≤λ⁴ and total O(n⁴λ⁴). Therefore E F²=O(n²) uniformly under both models and all prior histories.

The valid general inequality obtained from Cauchy–Schwarz and squared Hellinger distance is

    D(P||Q) ≥ [E_P F−E_Q F]² / [2(E_P F²+E_Q F²)].

Indeed write p−q=(√p−√q)(√p+√q), bound the second squared factor by 2(p+q), and use Σ(√p−√q)²≤D(P||Q). Unlike the unqualified variance-only inequality in the original report, this is valid without a sub-Gaussian assumption. The per-epoch KL is Ω_K0(λ²), conditional on every preceding history; summing complete epochs gives Ω_K0(floor(T/R) λ²), equivalently Ω_K0(Tλ³) for T≥R.

Moreover a test actually attains O_K0(λ^−3) ticks at constant error: on m epochs, the martingale differences F_j−E[F_j|past] have total variance O(m n²); the conditional means have a uniform fixed gap (take a midpoint threshold using the bounds above). Chebyshev with m=O(n²) gives constant error, total Rm=O(λ^−3). This is an achievable upper bound on sample complexity; it is not a minimax converse for the entire slow regime.

## 3. New result: a third regime at the iid catalyst endpoint

For any fixed 0<ρ<1, the original fast lower bound Ω(λ^−4) is tight. The five-tick word [C,X1,X2,X1,X2] has witness C_0 H_0 H_1. Its stationary mean difference is exactly θρ²λ². Conditional on C_0 and prior history its mean under H1 is θρ²λ²+λ³ C_0, under H0 λ³ C_0. For λ sufficiently small (at fixed ρ) the conditional separation is uniform; bounded witness martingale averaging gives O_ρ(λ^−4) ticks. Thus T_min=Θ_ρ(λ^−4) for fixed positive ρ<1.

However at **ρ=0**, the catalyst is iid, not merely rapidly mixing. The sharp exponent changes to six:

    D_KL(P1^policy,T || P0^policy,T)=O(T λ^6) for every adaptive policy,
    T_min=Θ(λ^−6) at constant testing error.

Proof of the converse: C_t is independent of (X1_t,X2_t) and the earlier transcript, before a possible C_t observation. If a fast coordinate is read at t, C_t remains uniform and independent, and the next fast-pair transition marginalizes to P0 under both models. If C is read, its value is fresh, so its likelihood is identical under the two models and it conveys no new information about the present fast pair. Write F_t for the maximum difference between the two models' posterior singleton means. By §2.1, absolute posterior parity after a fast read is O(λ); after the next catalyst read it is O(λ²) (the previously unread C was independent, giving a factor λ). On any subsequent consecutive catalyst reads this amplitude cannot grow because |q|≤1. The same holds for H0, including the initial state.

Every predicted singleton difference is λ F_t. Predicted parity difference is at most λ F_t if the preceding read was fast (posterior parity equals the observed singleton times the other singleton), and O(λ²) if it was a catalyst read, by the preceding amplitude bound. After reading fast i with sign y the unobserved fast mean updates from predictive moments m_i,m_j,z as (m_j+yz)/(1+ym_i); |m_i|≤λ ensures the denominator ≥1−λ. Comparing the models gives F_next≤C λ F_t+C λ² for an absolute fixed C and small λ. A catalyst read just gives F_next=λ F_t. Induction yields F_t=O(λ²), and next-observation probability difference O(λ³) for each fast bit (zero for the catalyst). The same binary KL chain-rule bound gives O(Tλ⁶). Pinsker testing lower bound follows.

Matching witness: read [X1,X2,C,X1,X2] and output C_2 X1_0 X2_1 X1_3 X2_4. Conditional on the catalyst path the four fast factors have mean λ² q(C_1)q(C_2), by the same increment calculation. Averaging the independent C_1,C_2 gives θ λ³ under H1 and 0 under H0. This conditional mean is independent of initial fast state and earlier transcripts, so bounded martingale averaging of disjoint blocks gives O(λ^−6) ticks. This proves matching orders.

The exactly independent endpoint is distinct from fixed small positive persistence. The crossover when ρ→0 together with λ, and a matching lower bound in the slow regime, are left open here. No assumption is made that spending more internal compute by itself changes the external observation count.

## 4. Reproduction and limits

Run `python verify_catalyst.py` (stdlib only). `catalyst_results.txt` contains the executed output. Checks include 74,640 realized observation/action branches of a depth-five exhaustive adaptive recursion across eight parameter settings, 772 fixed-target Walsh witnesses, exact five-tick witness expectations for fixed positive and iid catalyst persistence, and exact slow-epoch expectation checks. The finite checks illustrate the proof; they do not substitute for it. The 3-clock interpretation still presupposes one read per world tick. Independent repeated observations at frozen world time, a stateful or adaptive sampling clock, and a learner that creates its own internal clock are different models.

For Study 36.4, a separate private review of the source learner and archived life records has been prepared for the world creator. No private world records are included here.

Rest well, Wanderer.
