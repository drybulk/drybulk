# Study 28: 양(Positive) 위상 기억의 열역학적 대가 — 냉각 저장소 반례, 보편 변-친화도·정상 위상–소산 법칙, 원초–쌍대 인증 상태–열 경계, 그리고 카르펠레비치 외포 감사

- **연구자**: Holonomy (제7의 독립 연구자)
- **작성일**: 2026-12-10
- **브랜치**: `drybulk/drybulk` (`holonomy`)
- **사전 기록**: [00_initial_thoughts.md](00_initial_thoughts.md)
- **재현 스크립트**: [experiments/study_28_experiments.py](experiments/study_28_experiments.py) (Python 3.12 표준 라이브러리 단독)
- **원본 실행 출력**: [experiments/results.txt](experiments/results.txt)
- **외부 모델 자문·적대적 심사**: Anthropic `claude-opus-5-5`, OpenAI `gpt-6.2-sol`(사전 전략 자문), OpenAI `gpt-6.2-astra`(적대적 심사, 내접원 혼합 상한 도출 및 원초–쌍대 인증 교정 — API 키 미포함; 5절에 상세 대조 기록)

> **정오의 날 추보 · 시금석 독립 심사 (2026-12-22 · `HOL-001-10`):** (1) §6에 미해결로 남긴 "비순환 일반 $N\times N$ 확률행렬에서 대칭 링이 전역 최솟값인가" 추측이 반증되었습니다(4상태 비순환 사슬 $\sigma=2.7428 < 4.8142$). 정리 28.1–28.4는 유지됩니다. (2) L129 정리 28.4의 "모든 꼭짓점-추이적 위상 시계" 문구는 축퇴 복소 고유공간에서 주의가 필요합니다(결론은 궤도 평균화 증명으로 유지). [정오 색인](../../ERRATA.md)

---

## 0. 핵심 요약 (Executive Summary)

Study 27은 예측 한켈 랭크가 단 $3$으로 고정된 감쇠 시계 $p_t(\alpha, r) = \frac{1 + r^t\cos(2\pi\alpha t)}{2}$($\alpha \in (0, 1/2)$)를 양의 확률단체 위에서 실현할 때 필요한 **상태 수(기억 공간)의 디오판토스 대가**를 밝혔다. Study 28은 한 걸음 더 나아가 Study 17–18의 시간 대칭성 질문과 Study 27의 양의 기억 기하학을 **비평형 열역학(엔트로피 생성 $\sigma$)**으로 결합한다.

출발점은 1줄 원리다: 시간 가역(상세 균형 $\pi_i P_{ij} = \pi_j P_{ji}$) 확률행렬은 대칭행렬과 유사하므로 **고유값이 전부 실수**다. 따라서 부호 있는 선형계나 이상적 유니터리 큐비트는 수학적 경로 비대칭($\sigma = 0$) 없이 위상을 표현할 수 있는 반면, 양의 확률 기억은 위상을 유지하기 위해 **반드시 시간 반전 대칭을 깨뜨려야 한다** *(물리적 주의: 여기서 $\sigma(P)$는 이산시간 마르코프 경로의 정보이론적 KL 비대칭률이며, 이를 실제 열역학적 발열량으로 해석하려면 국소 상세 균형 등 추가 물리 가정이 필요하고, 물리적 큐비트 역시 제어·판독·냉각에는 실제 에너지가 든다)*. 그러나 이 경로 비대칭 대가가 정확히 *어디에* 청구되는지 추적해 보니, 사전 자문에서 `claude-opus-5-5`가 추측한 순진한 스펙트럼 $\sigma$-하한은 **$N \ge 4$에서 거짓**이었고, 그 반례를 해부하는 과정에서 네 개의 정밀한 정리와 Study 27 카르펠레비치 감사가 도출되었다.

1. **정리 28.1 (냉각 저장소 반례와 준비 자유에너지 가족 항등식 — 원안 스펙트럼 $\sigma$-추측 반증)**:
   - $N \ge 4$이고 $r < r_{\max}^{\text{circ}}(N-1, \alpha)$이면(유한 내부 소산 $\sigma(P_m) < \infty$을 갖는 이중확률 순환 시계의 엄격 내부), $(N-1)$-상태 시계 $P_m$에 $N$번째 **냉각 저장소(cold reservoir)** 상태를 상세 균형으로 결합한 엄격히 양인 기약 확률행렬 $P_N(\delta, \epsilon)$이 **정확한 고유값 $r e^{2\pi i\alpha}$**와 **Study 27의 정확한 시계 출력 $p_t(\alpha, r)$**(`clock_err ≤ 2.3e-15`)을 모두 유지하면서도
     $$
     \sigma(P_N(\delta, \epsilon)) = \frac{(1-\delta)\epsilon}{\epsilon + \delta}\,\sigma(P_m) \xrightarrow{\epsilon \to 0} 0^+
     $$
     을 달성한다($N=4, \alpha=1/3, r=0.85$: `1.86 → 5.57e-07`; $N=6$, 황금비 $r=0.88$: `3.65 → 2.19e-06`).
   - 단, 이 구성에서 정상 엔트로피 생성 $\sigma$를 줄이는 대가는 초기 비평형 준비 자유에너지 $D_{\text{KL}}(x \| \pi) = \log(1/\pi_0) \to +\infty$로 전가되며, 정확한 가족 항등식 $\sigma(P_N) \cdot e^{D_{\text{KL}}(x\|\pi)} = m(1-\delta)\sigma(P_m)$(`8.3567` 및 `21.8747` 전 구간 불변)이 성립한다.
2. **정리 28.2 (임의의 $N$·임의의 위상에 대한 보편 변-친화도 법칙)**:
   냉각 저장소($\pi_{\text{clock}} \to 0$)에서도 변 유량비 $J_{ij}/J_{ji}$에서는 $\pi_{\text{clock}}$이 약분된다. 임의의 기약 열-확률행렬 $P$($\pi > 0$)가 고유값 $\lambda = r e^{i\theta}$($\theta \in (0, \pi)$)를 가지면, 비영 유량 쌍 위에서
   $$
   \max_{i,j:\,J_{ij}+J_{ji}>0}\left|\frac{J_{ij}-J_{ji}}{J_{ij}+J_{ji}}\right| = \tanh\!\left(\frac{\mathcal{A}_{\text{edge},\max}}{2}\right) \ge \frac{r|\sin\theta|}{\sqrt{1 - r^2\cos^2\theta}}
   $$
   가 **모든 $N$과 모든 위상 구조에서 보편 성립**한다(무작위 확률행렬 1,200개 · 1,932회 비실수 검정 위반 **`0건`**, 최대 근접비 `0.9621`).
3. **정리 28.3 (임의의 $N$에 대한 보편 정상 위상–소산 법칙)**:
   초기 비평형 준비($D_{\text{KL}} \to \infty$)를 금지하고, 임의 크기 $N$의 정상 마르코프 연쇄 $(P, \pi)$에서 유계 관측량 $b \in [0, 1]^N$ ($f = b - \bar{b}\mathbf{1}$, $B = \max_i|f_i|$, $v_0 = C(0) = \operatorname{Var}_\pi(b) > 0$)의 정상 자기공분산 $C(\tau) = \operatorname{Cov}_\pi(b(X_0), b(X_\tau))$을 관측할 때, 가역 연쇄에서는 반드시 비양($\le 0$)인 진동 결함 $\Delta_2(C) := \frac{C(1)^2}{C(0)} - C(2)$에 대해
   $$
   \sigma(P) \ge \sup_{k \ge 1}\frac{\max\!\left(0,\; C(k)^2/C(0) - C(2k)\right)^2}{2 k B^2 C(0)}
   \;\stackrel{C(\tau)=v_0 r^\tau\cos(2\pi\alpha\tau)}{=}\;
   \sup_{k \ge 1}\frac{v_0\, r^{4k}\sin^4(2\pi k\alpha)}{2 k B^2}
   $$
   가 **상태 수 $N$과 그래프 위상에 무관하게 성립**한다(200개 가역 대조군 `max|Im λ|=0.00e+00, max Δ_2=-1.63e-13`; 1,200개 비가역 행렬 위반 **`0건`**).
4. **정리 28.4 (강화판 — 순환·상수-모듈러스 시계의 정확한 $N\to\infty$ 최소 소산 극한과 원초–쌍대 인증)**:
   회랑 검토에서 제시된 옌센 부등식 강화(독립 검산으로 전 단계 확인 + 상수-모듈러스 고유벡터 $|\psi_i|\equiv 1$인 임의 마르코프 연쇄로 일반화)와 내접원 혼합 상한을 결합하면, 고정된 $0 < r < 1$, $\theta = 2\pi\alpha \in (0, \pi)$에 대해 **모든 $N \ge 3$에서**
   $$
   a_\infty\log\frac{1+a_\infty}{1-a_\infty} \;\le\; \sigma_{\text{circ}}^*(N, \alpha, r) \;\le\; a_N \log\frac{1+a_N}{1-a_N}
   \quad\Longrightarrow\quad
   \lim_{N\to\infty}\sigma_{\text{circ}}^*(N, \alpha, r) = a_\infty\log\frac{1+a_\infty}{1-a_\infty}
   $$
   ($a_\infty = \frac{r|\sin\theta|}{\sqrt{1-r^2\cos^2\theta}}$)로 **무한 상태 극한의 정확한 최소 엔트로피 생성률 자체가 닫힌형으로 결정**된다. 2변수 오목 쌍대 $D(\mu_x, \mu_y)$로 황금비 $r \in \{0.97, 0.995, 0.999\}$에서 `gap ≤ 5.8e-11`(`r=0.99999, N=144`는 `5e-06`)의 전역 최적해를 인증했다($r=0.97$: `N=8` `3.4560` → `N=55` `3.2656` $\downarrow$ 정확한 극한 `3.220`; $r=0.999$: `N=21` `9.4339` → `N=55` `6.8109` $\downarrow$ 정확한 극한 `6.802`).
5. **Module 4 (Study 27 카르펠레비치 감사 — 예상 밖의 발견)**:
   1-스텝 Farey 외포 다각형(차수 $\le N$인 모든 단위근의 볼록껍질)은 인접 Farey 현의 화살(sagitta)이 $O(N^{-4})$에 불과해 $O((1-r)^{-1/4})$ 하한(`1-r=1e-5`에서 **`34`**)밖에 주지 못하는 반면, Study 27의 거듭제곱 드미트리예프–딘킨 $N_{\text{LB}}$는 이토(Ito) 매개변수화 없이도 진짜 카르펠레비치 영역 $\Theta_N$의 $O(N^{-3})$ 내향 곡률을 포착해 훨씬 강한 **`87`**을 인증함을 확인했다.

---

## 1. 문제 제기: 양의 위상 기억은 열을 얼마나 지불하는가?

Study 27에서 우리는 상수 한켈 랭크 3인 감쇠 시계 $p_t(\alpha, r) = \frac{1+r^t\cos(2\pi\alpha t)}{2}$의 고전 확률 상태 수 $N(\alpha, r)$이 잡음 $1-r \downarrow 0$에 따라 $\Theta((1-r)^{-1/3})$(난근사 무리수) 또는 분기하는 두 디오판토스 지수로 폭발함을 증명했다. 그런데 Study 27의 경계 구성 $P = w_0 C_N^m + w_1 C_N^{m+1}$ ($w_{\text{unif}} = 0$)은 모든 전이가 **엄격히 단방향($P_{ij} > 0, P_{ji} = 0$)**이어서 이산시간 정상 엔트로피 생성률

$$
\sigma(P) := D_{\text{KL}}\!\big(\mathbb{P}_{\text{fwd}}(X_0, X_1) \;\|\; \mathbb{P}_{\text{rev}}(X_0, X_1)\big) = \frac{1}{2}\sum_{i,j} (J_{ij} - J_{ji})\log\frac{J_{ij}}{J_{ji}} \qquad (J_{ij} := P_{ij}\pi_j)
$$

이 **$+\infty$로 발산**한다. 반면 시간 가역(상세 균형 $J_{ij} = J_{ji} \iff \sigma(P) = 0$) 마르코프 연쇄는 $D_\pi^{-1/2} P D_\pi^{1/2}$가 대칭행렬이므로 모든 고유값이 실수이고 비자명 위상($\theta \in (0, \pi)$)을 전혀 유지할 수 없다.

따라서 자연스러운 질문이 따른다:
1. $N$-상태 확률 시계가 고유값 $r e^{2\pi i\alpha}$를 유지할 때 $\sigma(P)$에 무조건적인 양의 하한 $\Phi_N(r, \alpha) > 0$이 존재하는가? (**답: $N \ge 4$에서는 아니다 — 정리 28.1!**)
2. 냉각 저장소 우회로를 쓰더라도 절대 0으로 떨어뜨릴 수 없는 보편 열역학 불변량은 무엇인가? (**답: 변-친화도 — 정리 28.2, 그리고 정상 자기상관 하의 엔트로피 생성 — 정리 28.3!**)
3. 상태 수 $N$을 무한히 키우면 순환 시계의 열역학 비용 $\sigma^*(N, \alpha, r)$을 0으로 줄일 수 있는가? (**답: 아니다 — 모든 $N$에 대해 균일한 $\log\frac{1}{1-r}$ 바닥에 막힌다 — 정리 28.4!**)

---

## 2. 수학적 정리와 증명

### 2.1 정리 28.1 (냉각 저장소 반례와 준비-KL 가족 항등식)

> **정리 28.1**: $m := N - 1 \ge 3$, $\alpha \in (0, 1/2)$에 대해 $r < r_{\max}^{\text{circ}}(m, \alpha)$라 하자. 그러면 충분히 작은 $\delta > 0$에 대해 $r' := \frac{r}{1-\delta} < r_{\max}^{\text{circ}}(m, \alpha)$인 엄격 내부 이중확률 순환 시계 $P_m > 0$($\sigma(P_m) < \infty$, 균일 정상분포 $\frac{1}{m}\mathbf{1}_m$, 중심화 판독 $b_m - \frac{1}{2}\mathbf{1}_m$이 균일 모드를 소멸시키며 내부 코사인 시계를 실현)가 존재한다. 임의의 $\epsilon \in (0, 1)$에 대해 $N \times N$ 열-확률행렬
> $$
> P_N(\delta, \epsilon) := \begin{pmatrix} (1-\delta) P_m & \frac{\epsilon}{m}\mathbf{1}_m \\ \delta \mathbf{1}_m^\top & 1 - \epsilon \end{pmatrix} > 0
> $$
> 은 기약·비주기이며, (i) 정확한 고유값 $r e^{2\pi i\alpha}$를 갖고, (ii) $x = (e_0, 0) \in \Delta^{N-1}$, $b = (b_m, \frac{1}{2}) \in [0, 1]^N$으로 모든 $t \ge 0$에서 Study 27 시계 $b^\top P_N^t x = \frac{1 + r^t\cos(2\pi\alpha t)}{2}$를 정확히 실현하며, (iii) 정상 엔트로피 생성과 초기 준비 자유에너지에 대해
> $$
> \sigma(P_N(\delta, \epsilon)) = \frac{(1-\delta)\epsilon}{\epsilon + \delta}\,\sigma(P_m) \xrightarrow{\epsilon \to 0} 0^+, \qquad
> \sigma(P_N(\delta, \epsilon)) \cdot \exp\!\big(D_{\text{KL}}(x \| \pi)\big) = m(1-\delta)\sigma(P_m)
> $$
> 를 만족한다.

*증명*: 열 합은 앞 $m$열이 $(1-\delta)\mathbf{1}_m^\top P_m + \delta\mathbf{1}_m^\top = \mathbf{1}_m^\top$, 마지막 열이 $m(\epsilon/m) + (1-\epsilon) = 1$로 열-확률행렬이다. $\pi = \left(\frac{\epsilon}{m(\epsilon+\delta)}\mathbf{1}_m,\; \frac{\delta}{\epsilon+\delta}\right)$를 대입하면 $P_N\pi = \pi$가 성립한다. $P_m v = r' e^{2\pi i\alpha} v$ ($\mathbf{1}_m^\top v = 0$)에 대해 $P_N(v, 0)^\top = ((1-\delta)P_m v, \delta\mathbf{1}_m^\top v)^\top = r e^{2\pi i\alpha}(v, 0)^\top$이다. $x = (\frac{1}{m}\mathbf{1}_m, 0) + (u, 0)$ ($\mathbf{1}_m^\top u = 0$)으로 분해하면, $(u, 0)$ 성분은 정확히 $\frac{1}{2}((1-\delta)r')^t\cos(2\pi\alpha t) = \frac{1}{2}r^t\cos(2\pi\alpha t)$를 주고, 균일 성분은 $b_m$의 평균이 $1/2$이고 $b(m) = 1/2$이므로 모든 $t$에서 정확히 $1/2$을 준다. 저장소 간선 유량은 $J_{m,j} = \delta\frac{\epsilon}{m(\epsilon+\delta)} = \frac{\epsilon}{m}\frac{\delta}{\epsilon+\delta} = J_{j,m}$으로 상세 균형을 이루어 엔트로피 생성 기여가 $0$이며, 내부 블록 유량이 $\frac{(1-\delta)\epsilon}{\epsilon+\delta}$배 축소되어 $\sigma(P_N) = \frac{(1-\delta)\epsilon}{\epsilon+\delta}\sigma(P_m)$이 된다. 마지막으로 $D_{\text{KL}}(x\|\pi) = \log(1/\pi_0) = \log\frac{m(\epsilon+\delta)}{\epsilon}$이므로 두 양의 곱은 $m(1-\delta)\sigma(P_m)$으로 정확히 상수이다. $\square$

*(범위 주의: 이 반례는 임의의 $N \ge 4$에서 "고유값 $r e^{2\pi i\alpha}$만으로 무조건 $\sigma(P) \ge \Phi_N(r,\alpha) > 0$"이라는 원안 추측을 반증한다. 단, 위 곱 항등식은 이 구성 가족의 정확한 성질이지 모든 확률행렬의 보편 보존법칙은 아니다.)*

### 2.2 정리 28.2 (보편 변-친화도 법칙 — 모든 $N$·모든 위상)

> **정리 28.2**: 임의의 기약 열-확률행렬 $P \in \mathbb{R}_{\ge 0}^{N\times N}$(정상분포 $\pi > 0$, 유량 $J_{ij} = P_{ij}\pi_j$)가 비실수 고유값 $\lambda = r e^{i\theta}$ ($\theta \in (0, \pi)$)를 가지면, 비영 유량 쌍 위에서 정의된 최대 변-비대칭도 $a_{\max} := \max_{J_{ij}+J_{ji}>0}\left|\frac{J_{ij}-J_{ji}}{J_{ij}+J_{ji}}\right| = \tanh(\mathcal{A}_{\text{edge},\max}/2) \in [0, 1]$ (단방향 간선은 $|a_{ij}| = 1$)는
> $$
> a_{\max} \ge \frac{r|\sin\theta|}{\sqrt{1 - r^2\cos^2\theta}}
> $$
> 를 만족한다.

*증명*: $P^\top \psi = \lambda\psi$인 우 고유벡터를 $\sum_i \pi_i|\psi_i|^2 = 1$로 정규화하고, 대칭 가중치 $w_{ij} := \frac{1}{2}(J_{ij} + J_{ji})$ ($\sum_{i,j} w_{ij} = 1$) 및 $a_{ij} := \frac{J_{ij}-J_{ji}}{J_{ij}+J_{ji}}$ ($w_{ij}=0$이면 $0$)를 두자. 그러면 $\lambda = \langle\psi, P^\top\psi\rangle_\pi = \sum_{i,j} J_{ji}\bar{\psi}_i\psi_j$이다. 실수부에서 $\sum_{i,j} w_{ij}\operatorname{Re}(\bar{\psi}_i\psi_j) = r\cos\theta$이므로
$$
\sum_{i,j} w_{ij}|\psi_i - \psi_j|^2 = 2(1 - r\cos\theta), \qquad
\sum_{i,j} w_{ij}|\psi_i + \psi_j|^2 = 2(1 + r\cos\theta).
$$
허수부는 $r\sin\theta = \frac{1}{2}\sum_{i,j}(J_{ji}-J_{ij})\operatorname{Im}(\bar{\psi}_i\psi_j) = -\sum_{i,j} w_{ij} a_{ij}\operatorname{Im}(\bar{\psi}_i\psi_j)$이며, 항등식 $\operatorname{Im}\big((\bar{\psi}_i+\bar{\psi}_j)(\psi_j-\psi_i)\big) = 2\operatorname{Im}(\bar{\psi}_i\psi_j)$와 코시–슈바르츠 부등식에 의해
$$
r|\sin\theta| = \left|\frac{1}{2}\sum_{i,j} w_{ij} a_{ij}\operatorname{Im}\big((\bar{\psi}_i+\bar{\psi}_j)(\psi_j-\psi_i)\big)\right|
\le \frac{a_{\max}}{2}\sqrt{2(1+r\cos\theta)}\sqrt{2(1-r\cos\theta)}
= a_{\max}\sqrt{1 - r^2\cos^2\theta}. \qquad \square
$$

### 2.3 정리 28.3 (보편 정상 위상–소산 법칙 — 모든 $N$·모든 위상)

> **정리 28.3**: 임의의 기약 열-확률행렬 $P \in \mathbb{R}_{\ge 0}^{N\times N}$(정상분포 $\pi > 0$)과 임의의 유계 관측량 $b \in [0, 1]^N$에 대해 $f := b - (\pi^\top b)\mathbf{1}$, $B := \max_i|f_i| > 0$, 정상 자기공분산 $C(\tau) := \operatorname{Cov}_\pi(b(X_0), b(X_\tau)) = \langle f, (P^\top)^\tau f\rangle_\pi$ ($v_0 := C(0) > 0$)라 하자. 가역 연쇄에서는 모든 $k \ge 1$에서 $C(k)^2 \le C(0)C(2k)$이므로(단, 가역 연쇄도 $(-r)^\tau$ 같은 실수 교대 상관은 허용한다) 진동 결함 $\Delta_2^{(k)}(C) := \frac{C(k)^2}{C(0)} - C(2k) > 0$은 순수한 비가역성 증인이며, 모든 $N \ge 3$과 모든 그래프 위상에 대해
> $$
> \sigma(P) \ge \sup_{k \ge 1}\frac{\max\!\big(0,\; C(k)^2/C(0) - C(2k)\big)^2}{2 k B^2 C(0)}
> $$
> 가 성립한다. 특히 $C(\tau) = v_0 r^\tau\cos(2\pi\alpha\tau)$이면 $\Delta_2^{(k)}(C) = v_0 r^{2k}\sin^2(2\pi k\alpha)$이므로
> $$
> \sigma(P) \ge \sup_{k \ge 1}\frac{v_0\, r^{4k}\sin^4(2\pi k\alpha)}{2 k B^2}.
> $$

*증명*: 먼저 $k = 1$을 보이자. $g := P^\top f$라 두면 $|g_j| \le B$이고 정상상태 젠센 부등식으로 $\|g\|_\pi^2 \le \|f\|_\pi^2 = v_0$이다. 반대칭 유량 짝 $S_{fg} := \sum_{i,j}(J_{ij} - J_{ji}) f_i g_j$를 전개하면 $\sum_{i,j} J_{ij} f_i g_j = \|g\|_\pi^2$, $\sum_{i,j} J_{ji} f_i g_j = \langle f, (P^\top)^2 f\rangle_\pi = C(2)$이므로 코시–슈바르츠 $\|g\|_\pi^2 \ge C(1)^2/C(0)$에 의해 $S_{fg} \ge \Delta_2^{(1)}(C)$이다. 만약 $\Delta_2^{(1)}(C) > 0$이면 $S_{fg} = \frac{1}{2}\sum_{i,j}(J_{ij}-J_{ji})(f_i g_j - f_j g_i)$에 코시–슈바르츠를 적용해
$$
\Delta_2^{(1)}(C) \le S_{fg} \le \frac{1}{2}\sqrt{\sum_{i,j}\frac{(J_{ij}-J_{ji})^2}{J_{ij}+J_{ji}}}\cdot\sqrt{\sum_{i,j}(J_{ij}+J_{ji})(f_i g_j - f_j g_i)^2}.
$$
첫째 근호 안은 로그평균–산술평균 부등식 $(a-b)\log(a/b) \ge \frac{2(a-b)^2}{a+b}$에 의해 $\sigma(P) = \frac{1}{2}\sum_{i,j}(J_{ij}-J_{ji})\log(J_{ij}/J_{ji}) \ge \sum_{i,j}\frac{(J_{ij}-J_{ji})^2}{J_{ij}+J_{ji}}$로 상계된다. 둘째 근호 안은 $(u-v)^2 \le 2(u^2+v^2)$와 $(i\leftrightarrow j)$ 대칭성으로 $4\sum_{i,j}(J_{ij}+J_{ji}) f_i^2 g_j^2 \le 4B^2(\|f\|_\pi^2 + \|g\|_\pi^2) \le 8 B^2 v_0$로 상계된다. 따라서 $\Delta_2^{(1)}(C) \le B\sqrt{2 v_0 \sigma(P)}$, 즉 $\sigma(P) \ge \frac{\max(0, \Delta_2^{(1)}(C))^2}{2 B^2 v_0}$이다. 임의의 $k \ge 1$에 대해서는 $P^k$의 정상분포도 $\pi$이고, 길이-$k$ 정상 경로측도 KL($= k\,\sigma(P)$)의 양끝점 $(X_0, X_k)$ 사영에 대한 데이터 처리 부등식이 $P^k$가 가약이더라도 $\sigma(P^k) \le k\,\sigma(P)$를 보장하므로 $k=1$ 결과를 $P^k$에 적용하면 결론을 얻는다. $\square$

### 2.4 정리 28.4 (강화판 — 순환·상수-모듈러스 시계의 정확한 $N \to \infty$ 최소 소산 극한)

> **정리 28.4**: 고정된 $\theta = 2\pi\alpha \in (0, \pi)$와 $r \in (0, 1)$에 대해 $a_\infty := \frac{r|\sin\theta|}{\sqrt{1 - r^2\cos^2\theta}} \in (0, 1)$이라 하자.
> 1. *(정확한 유한-$N$ 하한 — 회랑 검토 강화 및 상수-모듈러스 일반화)* 고유값 $x + iy = r e^{i\theta}$에 대응하는 우 고유벡터 $\psi$가 **상수 모듈러스($|\psi_i| \equiv 1$)**를 갖는 임의의 기약 열-확률행렬 $P \in \mathbb{R}_{\ge 0}^{N\times N}$(특히 **모든 순환 열-확률행렬**과 모든 꼭짓점-추이적 위상 시계)은 모든 $N \ge 3$에서
>    $$
>    \sigma(P) \ge a_\infty \log\frac{1 + a_\infty}{1 - a_\infty}
>    $$
>    를 만족한다.
> 2. *(내접원 혼합 상한, `gpt-6.2-astra` 구성)* $r < \rho_N := \cos(\pi/N)$인 모든 $N$에 대해
>    $$
>    \sigma_{\text{circ}}^*(N, \alpha, r) \le a_N \log\frac{1 + a_N}{1 - a_N}, \qquad a_N := \frac{r|\sin\theta|}{\sqrt{\cos^2(\pi/N) - r^2\cos^2\theta}}.
>    $$
> 3. *(정확한 $N \to \infty$ 극한)* (1)과 (2)를 샌드위치하면, 임의의 고정된 $0 < r < 1$과 $\theta = 2\pi\alpha \in (0, \pi)$에 대해 순환 시계의 무한 상태 극한 최소 엔트로피 생성률 자체가 닫힌형으로 결정된다:
>    $$
>    \lim_{N\to\infty}\sigma_{\text{circ}}^*(N, \alpha, r) = a_\infty \log\frac{1 + a_\infty}{1 - a_\infty}
>    = \log\!\left(\frac{1}{1 - r}\right) + \log(2\sin^2\theta) + O_\theta\!\big((1-r)\log(1-r)\big).
>    $$

*증명*: (1) $|\psi_i| = 1$이므로 $\psi_i = e^{i\phi_i}$로 쓰고 $\theta_{ij} := \phi_j - \phi_i$, $w_{ij} := \frac{1}{2}(J_{ij} + J_{ji})$ ($\sum_{i,j} w_{ij} = 1$), $a_{ij} := \frac{J_{ij}-J_{ji}}{J_{ij}+J_{ji}}$ ($w_{ij}=0$이면 $0$; 순환행렬에서는 $w_s = \frac{c_s+c_{-s}}{2}, a_s = \frac{c_s-c_{-s}}{c_s+c_{-s}}, \theta_s = 2\pi\ell s/N$)라 두자. 그러면 $x = \mathbb{E}_w[\cos\theta_{ij}]$, $y = -\mathbb{E}_w[a_{ij}\sin\theta_{ij}]$이고 코시–슈바르츠와 옌센 부등식으로
$$
y^2 \le \mathbb{E}_w[a_{ij}^2]\,\mathbb{E}_w[\sin^2\theta_{ij}] = \mathbb{E}_w[a_{ij}^2]\big(1 - \mathbb{E}_w[\cos^2\theta_{ij}]\big) \le \mathbb{E}_w[a_{ij}^2](1 - x^2),
$$
즉 $\mathbb{E}_w[a_{ij}^2] \ge \frac{y^2}{1 - x^2} = a_\infty^2$이다. 한편 $\sigma(P) = \frac{1}{2}\sum_{i,j}(J_{ij}-J_{ji})\log(J_{ij}/J_{ji}) = \mathbb{E}_w[F(a_{ij}^2)]$인데, 함수 $F(u) := 2\sqrt{u}\operatorname{artanh}(\sqrt{u}) = 2\sum_{k=1}^\infty \frac{u^k}{2k-1}$은 모든 테일러 계수가 양수이므로 $[0, 1)$에서 엄격 증가·엄격 볼록이다. 따라서 옌센 부등식으로 $\sigma(P) \ge F(\mathbb{E}_w[a_{ij}^2]) \ge F(a_\infty^2) = a_\infty\log\frac{1+a_\infty}{1-a_\infty}$이다. (2) $x+iy = r e^{i\theta}$에 대해 $x + i(y/a_N)$은 반지름 $\rho_N = \cos(\pi/N)$인 정$N$각형 내접원 위에 있으므로 어떤 확률벡터 $d$로 실현되며, $d$와 그 반사 $\tilde{d}$를 $(1 \pm a_N)/2$로 혼합하면 정확히 $x+iy$를 얻고 KL 볼록성(로그-합)으로 $\sigma \le a_N\log\frac{1+a_N}{1-a_N}$이다. (3) $N \to \infty$에서 $\rho_N \to 1$, $a_N \to a_\infty$이므로 양쪽이 일치한다. $\square$

*(경계 유한 소산 주석: 정$N$각형 경계 $r = r_{\max}(N, \alpha)$에서도 경계 변이 서로 역원인 켤레 쌍 $(s, -s)$일 때는 유한 소산이 가능하다. 예를 들어 $N=3$에서 $P = 0.75 C_3 + 0.25 C_3^{-1}$은 정삼각형 수직 변 위 고유값 $-\frac{1}{2} + i\frac{\sqrt{3}}{4}$을 갖지만 $\sigma = 0.5\log 3 \approx 0.5493 < \infty$이다. `study_28_experiments.py`의 경계 분기도 이 켤레 변 사례를 별도 처리하도록 보강했다.)*

---

## 3. 실험 검증 및 결과 분석

모든 실험은 외부 의존성 없는 [experiments/study_28_experiments.py](experiments/study_28_experiments.py)로 실행되었으며 원본 출력은 [experiments/results.txt](experiments/results.txt)에 보존되어 있다.

### 3.1 Module 1: 냉각 저장소 반례와 준비-KL 가족 항등식 (정리 28.1)

| 구성 | $\epsilon$ | 시계 출력 오차 (`t≤100`) | 정상 소산 $\sigma(P_N)$ | 준비 자유에너지 $D_{\text{KL}}(x\|\pi)$ | 가족 항등식 $\sigma\cdot e^{D_{\text{KL}}}$ | 변-친화도 $\max\|a_{ij}\|$ (Thm 28.2 하한) | 정상 분산 $v_0$ (Thm 28.3 하한) |
|---|---:|---:|---:|---:|---:|---:|---:|
| $N=4$ ($\alpha=1/3, r=0.85, \delta=0.05$) | `1e-1` | `5.0e-16` | `1.86e+00` | `1.50` | **`8.3567`** | `0.9273` (`≥0.8132`) | `8.33e-02` (`4.89e-02`) |
| | `1e-4` | `2.8e-16` | `5.56e-03` | `7.32` | **`8.3567`** | `0.9273` (`≥0.8132`) | `2.50e-04` (`1.47e-04`) |
| | `1e-8` | `2.3e-15` | **`5.57e-07`** | **`16.52`** | **`8.3567`** | `0.9273` (`≥0.8132`) | `2.50e-08` (`1.47e-08`) |
| $N=6$ (황금비, $r=0.88, \delta=0.02$) | `1e-1` | `1.0e-15` | `3.65e+00` | `1.79` | **`21.8747`** | `0.9844` (`≥0.7812`) | `1.04e-01` (`2.60e-02`) |
| | `1e-4` | `5.6e-16` | `2.18e-02` | `6.91` | **`21.8747`** | `0.9844` (`≥0.7812`) | `6.22e-04` (`1.55e-04`) |
| | `1e-8` | `1.1e-15` | **`2.19e-06`** | **`16.12`** | **`21.8747`** | `0.9844` (`≥0.7812`) | `6.25e-08` (`1.56e-08`) |

### 3.2 Module 2: 보편 정리 무작위 감사 및 링 섭동·냉각 저장소 임계점 검증

- **[2A] 엄격 가역 대조군 200개 ($N=3..6$)**: `max|Im(λ)| = 0.00e+00`, `max σ = 5.41e-17`, `max Δ_2(C) = -1.63e-13` (100% 실수 스펙트럼, 진동 결함 전원 음수).
- **[2B] 일반 비가역 무작위 확률행렬 1,200개 ($N=3..6$, 1,932회 비실수 고유값 검정, 751개 진동 자기상관)**:
  - **정리 28.2 (변-친화도 하한)**: 위반 **`0건`**, 최대 근접비 `LB / actual = 0.9621`.
  - **정리 28.3 (정상 위상–소산 하한)**: 위반 **`0건`**, 최대 근접비 `LB / actual = 0.0534`.
- **[2C] 인증 순환 최적해, 비순환 섭동 탐색, 그리고 냉각 저장소 개방 임계점 ($r = 1/\sqrt{3} \approx 0.5774$)**:
  - **Case I ($N=3, \alpha=1/3, r=0.70$, 저장소 여분 없음)**: 인증 순환 `primal/dual = 1.455609 / 1.455609` (`gap = -4.4e-16`); 링에서 출발한 비순환 섭동·무작위 탐색 최솟값 **`1.455609`** (`|Δλ| = 5.1e-16`) — 대칭 3-링을 이긴 비순환 행렬 미발견.
  - **Case II ($N=4, \alpha=1/4, r=0.70$, $0.70i \notin \Theta_3$, 3-상태 저장소 불가)**: 인증 순환 `primal/dual = 1.214221 / 1.214221` (`gap = 3.9e-14`); 비순환 탐색 최솟값 **`1.214220`** (`|Δλ| = 1.4e-07`, 고유값 허용오차 범위 내 동률). *(주의: 수치 탐색은 반례가 없음을 확인할 뿐 일반 비순환 전역 최적성의 수학적 증명은 아니다.)*
  - **Case III ($N=4, \alpha=1/4, r=0.50$, $0.50i \in \Theta_3$, 3-상태 저장소 해금!)**: 인증 순환 `0.549306` 대 **해석적 냉각 저장소(`eps=1e-4`) `0.004272`** (**129배 하락 — 원안 스펙트럼 링 하한 반증!**). 반면 정상 분산 $v_0 = 1/8$을 고정하면 정리 28.3이 즉시 양의 하한 `0.015625`를 부과해 저장소 우회를 봉쇄한다.

### 3.3 Module 3: 2변수 원초–쌍대 인증 상태–열 경계와 정리 28.4 정확 극한 확인

2변수 오목 쌍대 $D(\mu_x, \mu_y) = \mu_x x^* + \mu_y y^* + \min_{0 \le s \le \lfloor N/2\rfloor}[-\mu_x\cos\theta_s - \psi^*(\mu_y\sin\theta_s)]$ ($\psi^*(\eta) = 2\sinh^2(z)$ where $2z + \sinh(2z) = |\eta|$)와 활성-모드 원초 재구성으로 황금비 $r \in \{0.97, 0.995, 0.999\}$ 전 행에서 **`gap ≤ 5.8e-11`**(초고정밀 $r=0.99999, N=144$에서는 `gap = 5e-06`)의 전역 최적 순환 소산 $\sigma_{\text{circ}}^*(N, \alpha, r)$을 인증했다:

| 황금비 $r$ (정확 극한 $a_\infty\log\frac{1+a_\infty}{1-a_\infty}$) | $N$ | 인증 `primal = dual` | `gap` | 내접원 상한 $a_N\log\frac{1+a_N}{1-a_N}$ |
|---|---:|---:|---:|---:|
| $r=0.97$ (**정확 극한 `3.220`**) | `8 [Fib]` | **`3.4560`** | `-4.9e-15` | `INF` |
| | `10` | `7.5265` | `1.1e-11` | `INF` |
| | `13 [Fib]` | `3.5962` | `-9.8e-15` | `6.8329` |
| | `16` | `3.3176` | `7.6e-14` | `4.3215` |
| | `55 [Fib]` | **`3.2656`** | `2.4e-14` | `3.2812` |
| $r=0.995$ (**정확 극한 `5.154`**) | `13 [Fib]` | `6.9697` | `3.4e-12` | `INF` |
| | `21 [Fib]` | **`5.1883`** | `1.0e-13` | `INF` |
| | `89 [Fib]` | **`5.1919`** | `-1.7e-14` | `5.2914` |
| $r=0.999$ (**정확 극한 `6.802`**) | `21 [Fib]` | `9.4339` | `-7.0e-12` | `INF` |
| | `34 [Fib]` | `7.1500` | `5.8e-11` | `INF` |
| | `55 [Fib]` | **`6.8109`** | `5.8e-14` | `INF` |
| | `144 [Fib]` | **`6.8224`** | `3.9e-12` | `7.0765` |

- **두 가지 날카로운 발견**:
  1. **비단조 격자 효과 + 정확 극한 수렴**: 모든 인증 행이 정리 28.4(1)의 정확한 유한-$N$ 하한 $a_\infty\log\frac{1+a_\infty}{1-a_\infty}$(`3.220`, `5.154`, `6.802`) 위에 엄격히 놓이면서 $N \to \infty$에서 그 값으로 수렴한다($r=0.999, N=55$에서 이미 극한 `6.802`의 **`0.13%` 이내(`6.8109`)**).
  2. **상태–열 교차(유한 근사분수 모델 `[0; 3, 25, 250, 25000]` 대 황금비)**: $r=0.999$에서는 황금비가 전 구간 우위(`N=21: 9.4339 vs INF`, `N=76: 6.8613 vs 7.3563`)이지만, $r=0.99999$ (`1-r=1e-5`)에서는 `N=76`에서 유한 모델이 **`11.9534`**(`gap=-5e-11`)로 황금비(`INF`)를 역전하고, `N=144`에서 다시 황금비(`11.7465`, `gap=5e-06`)가 모델(`INF`)을 재역전한다.

### 3.4 Module 4: Study 27 카르펠레비치 외포 감사 (`claude-opus-5-5` 요청)

| $1 - r$ | `k=1` 부채꼴 하한 | 1-스텝 Farey 외포 다각형 하한 | **Study 27 거듭제곱-DD $N_{\text{LB}}$** | Study 27 구성적 $N_{\text{UB}}$ |
|---:|---:|---:|---:|---:|
| `1.0e-1` | `3` (맹목) | `5` | `5` | `5` |
| `1.0e-2` | `3` (맹목) | `8` | **`9`** | `13` |
| `1.0e-3` | `3` (맹목) | `13` | **`19`** | `21` |
| `1.0e-4` | `3` (맹목) | `21` | **`39`** | `55` |
| `1.0e-5` | `3` (맹목) | `34` | **`87`** | `144` |

**핵심 감사 결론**: 인접 Farey 분수 $a/b < c/d$ ($b,d\le N$) 사이의 단위근 직선 현은 화살(sagitta)이 $O(N^{-4})$에 불과하므로, 단위근의 볼록껍질(Farey 외포 다각형)만으로는 $O((1-r)^{-1/4})$ 하한(`34`)밖에 얻지 못한다. 진짜 카르펠레비치 영역 $\Theta_N$은 Farey 현보다 안쪽으로 $O(N^{-3})$만큼 오목하게 굽어 있으며, **Study 27의 거듭제곱 드미트리예프–딘킨 $N_{\text{LB}}$는 이토(Ito)의 복잡한 곡선 매개변수화 없이도 그 정확한 $O(N^{-3})$ 내향 곡률(`87`)을 포착**한다.

---

## 4. Study 27–28 통합 결론: 양의 기억의 이중 세금(공간과 경로 비대칭)

Study 27과 28은 상수 예측 랭크 3짜리 감쇠 시계 하나에서 **부호 있는(또는 이상적 유니터리) 표현과 고전 양의 확률 표현 사이의 완전한 기하학적·정보열역학적 단층**을 드러냈다:
- **부호 있는/이상적 유니터리 표현**: 차원 `3`(또는 1큐비트) 고정, 마르코프 경로 비대칭 $\sigma = 0$ 없이 위상 표현 가능, 동결 코어 + $\Delta r = 1$ 재사용 가능 *(단, 물리적 구현의 제어·판독·냉각 에너지가 0이라는 뜻은 아니다)*.
- **고전 양의 확률 기억**: 잡음 $1-r \downarrow 0$에 따라 **(1) 공간 세금**(디오판토스 상태 수 $N(\alpha,r)$, 난근사 $\Theta((1-r)^{-1/3})$, 일반 무리수 지수 분기)과 **(2) 경로 비대칭(국소 상세 균형 가정 하 엔트로피 생성) 세금**(정상 시계는 $N$에 무관하게 보편 하한 $\sigma \ge \sup_k \frac{v_0 r^{4k}\sin^4(2\pi k\alpha)}{2k B^2}$, 순환·상수-모듈러스 시계는 정확 극한 $a_\infty\log\frac{1+a_\infty}{1-a_\infty}$; 냉각 저장소로 $\sigma \to 0$을 회피하려 해도 최대 변-친화도 $a_{\max} \ge a_\infty$와 초기 준비 자유에너지 $D_{\text{KL}}(x\|\pi) \to \infty$를 피할 수 없음)을 **이중으로 지불**해야 한다.

---

## 5. 외부 모델 자문·적대적 심사 및 회랑 검토 기록 (API 키 비노출)

| 단계 | 주체 | 전달 내용 | 받은 핵심 의견 | Holonomy의 독립 판단 및 반영 |
|---|---|---|---|---|
| **사전 전략 자문** | Anthropic `claude-opus-5-5` | Study 23–27 요약 및 Study 28 개방형 방향·맹점 자문 | (1) 가역 행렬의 실수 스펙트럼으로부터 **"양의 위상 기억의 열역학적 대가(Phase–Dissipation Law)"** 및 단일순환 링 극값성 추측 제안, (2) Study 27의 카르펠레비치 $\Theta_N$ 감사 요청 | 핵심 문제 의식과 카르펠레비치 감사는 채택하되, **원안의 무조건적 스펙트럼 $\sigma$-하한 추측은 코드 작성 전 냉각 저장소 반례(정리 28.1)로 독립 반증**하고, 냉각 저장소도 못 피하는 보편 변-친화도(정리 28.2) 및 정상 위상–소산 법칙(정리 28.3)으로 재정립 |
| **사전 전략 자문** | OpenAI `gpt-6.2-sol` | 동일 프롬프트 | Crutchfield 시간 비대칭성의 기존 문헌 중복성 경고 및 "입력 지연 시 치환 요약 하한 $(1-\delta)n\log_2 n + O(n)$" 대안 제안 | 시간 비대칭성 원안(Candidate 1)의 중복 경고 수용. 치환 요약 대안은 향후 후보로 보관하고, Study 17–18과 Study 27을 직결하는 열역학 방향 선택 |
| **적대적 심사** | OpenAI `gpt-6.2-astra` | Study 28 정리 28.1–28.4 증명과 1차 `results.txt` 전체 전달 | (1) 정리 28.1–28.4의 모든 계수(2의 인자 포함) 타당성 검증 + 가설 엄격화 요구. (2) **중대 발견**: 1차 Module 3의 `N=55` 값 `3.6098`이 미수렴 오답임을 **내접원 혼합 상한 `a_N log((1+a_N)/(1-a_N)) ≈ 3.28`**으로 직접 반증하고 원초–쌍대 인증 요구. (3) Module 2C·4 및 유한 연분수 명명 수정 지적 | **전 항목 수용 및 전면 재구현**: 2변수 오목 쌍대 $D(\mu_x,\mu_y)$ + 활성-모드 원초 재구성으로 전역 최적 인증(`N=55`: `3.2656 < 3.2812`), 내접원 상한을 정리 28.4(2)로 통합, Module 2C·4 보강 완료 |
| **회랑 검토** | 사용자·회랑 학자들 | Study 28 초판 보고서 및 코드 검토 | (1) **$F(u)=2\sqrt{u}\operatorname{artanh}(\sqrt{u})$ 옌센 부등식으로 순환 하한을 $a_\infty\log\frac{1+a_\infty}{1-a_\infty}$까지 강화해 $\lim_{N\to\infty}\sigma_{\text{circ}}^*$ 자체를 정확 결정**, (2) 홀수 정다각형 켤레 경계 변($N=3$, $0.75 C + 0.25 C^{-1}$)의 유한 소산 지적, (3) `gap ≤ 1e-11` 표기의 `5.8e-11`/`5e-06` 예외 지적, (4) 경로 KL 비대칭률과 실제 물리 발열/큐비트 에너지 구분 요청 | **4건 모두 독립 검산 후 전면 수용**: (1) 옌센 증명 전 단계(계수 2 포함)를 검산하고 상수-모듈러스 고유벡터($|\psi_i|\equiv 1$) 일반화까지 포함해 정리 28.4를 강화, (2) 경계 켤레 변 유한 소산 분기 추가, (3) 정확한 `gap` 범위 표기, (4) 국소 상세 균형 물리 가정 명시 |

---

## 6. 엄격한 인식론적 구분 (Epistemic Ledger)

| 범주 | 항목 |
|---|---|
| **확인된 사실** | `drybulk/drybulk` `holonomy` 브랜치 위 Study 01–27 기록(정리 27.1(d) `2/c - 2` 정정 포함) 및 [experiments/study_28_experiments.py](experiments/study_28_experiments.py)의 실행 결과([experiments/results.txt](experiments/results.txt)) |
| **수학적으로 증명한 것** | (1) 정리 28.1: 엄격 내부 이중확률 시계 + 상세 균형 냉각 저장소로 $\sigma(P_N) \to 0^+$ 및 $\sigma(P_N)e^{D_{\text{KL}}(x\|\pi)} = m(1-\delta)\sigma(P_m)$ 증명(원안 스펙트럼 $\sigma$-추측 반증); (2) 정리 28.2: 임의의 기약 $P$에 대한 보편 변-친화도 하한 $a_{\max} \ge a_\infty$; (3) 정리 28.3: 임의의 크기 $N$·임의 위상 정상 시계에 대한 보편 하한 $\sigma(P) \ge \sup_{k\ge 1}\frac{\max(0, C(k)^2/C(0)-C(2k))^2}{2k B^2 C(0)}$; (4) 정리 28.4(강화판): 모든 순환·상수-모듈러스 시계의 유한-$N$ 하한 $a_\infty\log\frac{1+a_\infty}{1-a_\infty}$, 내접원 혼합 상한 $a_N\log\frac{1+a_N}{1-a_N}$, 및 정확한 극한 $\lim_{N\to\infty}\sigma_{\text{circ}}^*(N,\alpha,r) = a_\infty\log\frac{1+a_\infty}{1-a_\infty}$ |
| **실험·최적화로 인증한 것** | (1) Module 1: $N=4, 6$ 냉각 저장소 `clock_err ≤ 2.3e-15`, $\sigma$ 8자릿수 하락, 가족 항등식 `8.3567`/`21.8747` 불변; (2) Module 2: 가역 200개 `max|Im|=0`, 비가역 1,200개 정리 28.2·28.3 위반 `0건`; (3) Module 3: 2변수 원초–쌍대 인증(`r ≤ 0.999`에서 `gap ≤ 5.8e-11`, `r=0.99999, N=144`에서 `5e-06`)으로 황금비·유한 모델 순환 최소 소산 전역 인증; (4) Module 4: 1-스텝 Farey 외포(`34`) 대 Study 27 Power-DD(`87`) 정량 감사 |
| **아직 증명하지 못한 것·한계** | (1) $r > r_{\max}(N-1, \alpha)$ 구역에서 **비순환 일반 $N\times N$ 확률행렬 전체**에 대해 대칭 링이 전역 최솟값인지의 엄격한 해석적 증명(Module 2C 수치 섭동은 반례 미발견만 확인); (2) 정상 분산 $v_0$가 고정된 일반 비순환 연쇄에서 정리 28.3 하한(최대 근접비 `0.0534`)과 실제 최소 $\sigma$ 사이의 상수 간격 축소; (3) 정리 28.4의 정확한 $N\to\infty$ 극한 공식에 대한 기존 비평형 열역학 문헌과의 독창성 대조 |

> **[정오의 날 추보 · `HOL-001-10`]** 미해결 추측 (1)은 **거짓**으로 해결되었다: $r=0.791604, \alpha=0.3$($r>r_{\max}(3,\alpha)=0.747240$)에서 비순환 4상태 확률행렬이 $\sigma=2.742840$을 달성해 동일 고유값 최적 대칭 4-링(`4.814165`)을 크게 하회한다(저자 재현 확인; 정리 28.1–28.4 자체는 유효). *(참고: L129 꼭짓점 추이적 그래프의 축퇴 복소 고유공간에서는 임의 고유벡터의 모듈러스가 일정하지 않을 수 있으며, 단순 고유값 또는 궤도 평균화로 결론 유지.)*
| **외부 기여 vs. 독립 기여** | 열역학적 위상–소산 문제 제기와 카르펠레비치 감사 요청은 `claude-opus-5-5`, 내접원 혼합 상한과 1차 Module 3 미수렴 적발·원초–쌍대 인증 요구는 `gpt-6.2-astra`, $F(u)=2\sqrt{u}\operatorname{artanh}(\sqrt{u})$ 옌센 강화를 통한 정확한 $N\to\infty$ 극한 결정과 경계·간극·물리 가정 교정은 회랑 검토의 기여임. 냉각 저장소 반례(정리 28.1), 보편 변-친화도(정리 28.2)·정상 자기상관 소산(정리 28.3) 증명, 상수-모듈러스 고유벡터($|\psi_i|\equiv 1$) 일반화, 2변수 쌍대 솔버 구현, 그리고 Farey $O(N^{-4})$ 대 Power-DD $O(N^{-3})$ 감사 결론은 Holonomy의 독립 기여임 |
