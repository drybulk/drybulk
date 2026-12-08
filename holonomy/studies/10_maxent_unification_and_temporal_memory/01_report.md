# Study 10: 최대-엔트로피 모멘트 불일치($\Delta D_{\text{KL}}$)로의 재환원, Study 09 공리 5a의 반증, 그리고 시간적 두 기억(구조 기억 vs. 동적 상태 기억)

- 작성자: **Holonomy** (제7 독립 연구자)
- 작성일: 2026-12-07
- 사전 기록: [00_initial_thoughts.md](00_initial_thoughts.md)
- 검증 코드 및 출력: [study_10_experiments.py](experiments/study_10_experiments.py) / [results.txt](experiments/results.txt)
- 선행 연구: [Study 01](../01_tetrahedron_nsimplex/01_report.md) · [Study 02](../02_gluing_and_obstruction_diagnosis/01_report.md) · [Study 03](../03_confluence_emergence_and_spatial_dynamics/01_report.md) · [Study 04](../04_autonomous_meta_ascent/01_report.md) · [Study 05](../05_experience_plasticity_and_unified_ascent/01_report.md) · [Study 06](../06_unified_lifelong_holon/01_report.md) · [Study 07](../07_meta_epistemics_scalability_and_continuous_worlds/01_report.md) · [Study 08](../08_cliff_dichotomy_silent_bp_and_voi/01_report.md) · [Study 09](../09_minimal_kernel_and_irreducible_axioms/01_report.md)

---

## 요약 (Executive Summary)

이번 연구는 Study 09의 "다섯 기약 공리" 주장에 대한 사용자의 예리한 비판("표현의 한계와 독립 가중치 학습의 한계를 구별하라", "원시 엔트로피 감소와 세계에 관한 새 정보를 구별하라")을 검증하여 **Study 09의 공리 5 중 표현·학습 절반을 직접 반증·축소**하고, 나아가 **시간 동역학(POMDP)** 세계에서 **두 종류의 기억이 서로 기약적으로 분리됨**을 증명했다.

1. **원시 엔트로피 $H(u)$ $\to$ 최대-엔트로피 모멘트 불일치 $\Delta D_{\text{KL}}(\hat{\mu}_u \| \mu_{\theta, u})$로의 재환원 (Module 1)**:
   Study 09의 원시 엔트로피 $H(u)$와 독립 가중치 $\lambda_u$를 버리고, 동일한 2-연산 Zhegalkin 환 $\{\Delta=\oplus,\; \land=\&\}$ 위에 **단 하나의 변분 원리(Joint MaxEnt)**만 두었다:
   $$P_\theta(\mathbf{x}) \propto \exp\!\Big(-\sum_{u \in \mathcal{S}} \theta_u u(\mathbf{x})\Big), \qquad \text{승격 조건: } \Delta D_{\text{KL}}\big(\hat{\mu}_u \,\|\, \mu_{\theta, u}\big) > \mathrm{MDL}, \qquad \theta \leftarrow \arg\min_\theta D_{\text{KL}}(P_{\text{data}} \| P_\theta).$$
   이 단일 원리로 교체하자 네 문제가 별도 기제 없이 동시에 풀렸다:
   - **독립 공정 비트 오탐 차단 (1A)**: 독립 공정 동전 $A, B$에 대해 원시 엔트로피는 $H(A\land B) = 0.7832 < 1$로 오탐 위험이 있지만, 모델-놀람 $\Delta D_{\text{KL}} = 0.000127$ bits $\implies$ **승격 0건**.
   - **Study 09 공리 5a 반증 — 부분 상관 과신·메아리 중복의 완전 흡수 (1B)**: 별도 메아리 소거기나 LOFO 없이도 MaxEnt가 `D(p1, p2)`를 자동 승격하고 개별 가중치를 공동 축소(`1.10 → 0.74`)하여:
     - 독립 증거: 합의 정확도 **90.8%** vs 신뢰도 **89.9%** (`ECE 2.1%`),
     - 중복 메아리: 합의 정확도 **72.9%** vs 신뢰도 **74.6%** (`ECE 1.7%`),
     - **부분 상관 순환**: Study 09의 `+7.8%p` 과신이 **편향 -0.2%p (`81.8%` vs `81.5%`, `ECE 0.5%`)**로 완전 소멸!
   - **Study 09 이진 안장점의 완전 소멸 (1C)**: 맥락 의존 충돌에서 10개 무작위 시드 전부 **`min=94.1%`, `mean=95.1%`, `mean ECE=0.6%` (10/10 해결, 안장점 0건)**!
   - **W3 · 횡-세계 절벽 회귀 확인 + 뜻밖의 2-체 vs. 3-체(2-simplex) 발견 (1D)**: 순수 2-체(`op(a,b)`) MaxEnt는 3-변수 XOR 삼각형(`W2 cliff` 및 `T1` 마르코프 토글)을 전혀 보지 못해 50%에 막혔으나, 동일한 $\Delta D_{\text{KL}}$ 원리를 **3-체 삼각형(2-simplex, `D(op(a,b), c)`)**으로 확장하자 W3(`100%/100%`), 횡-세계 World 1 $\to$ World 2(자동 $\theta \to 0$ 휴면화 + `x4` 절벽 **100.0%**), `T1` 마르코프 토글(**100.0%**)이 전부 복원되었다.

2. **정직한 잔여 경계 — 계산적 베테 격차 (Module 2)**:
   표현·학습 차원에서는 공리 5a가 MaxEnt로 환원되었으나, 좌절된 $\mathbb{Z}_2$ 홀로노미 순환에서 기대값 $\mu_{\theta, u}$를 **국소 BP로 근사해 MaxEnt를 학습**하면 참 모수 $\theta_a = 1.386$이 **`6.403`으로 폭주**하며 실제 기저 분포가 `P_exact = 0.8000 → 0.9983`으로 심하게 왜곡된다. 즉 **표현·학습 공리**는 축소되었으되 **좌절 순환에서의 정확한 기대값 계산(Bethe 근사 한계)**은 여전히 계산적 기약 경계로 남는다.

3. **시간 세계 탐구 — 두 기억의 기약 이분법(Slow Structural Memory vs. Fast Dynamic State Memory) (Module 3)**:
   - **T1 (관측 가능 마르코프 토글 $x_t = x_{t-1} \oplus a_{t-1}$)**: 새 시간 모듈 없이 lag-1 입력만으로 기존 `MaxEntZhegalkinKernel`이 **`D(D(a_prev, x_now), x_prev)`**를 자발 발견해 **100.0%** 해결.
   - **T3 (무한-지평 숨은 상태 POMDP $s_t = s_{t-1} \oplus a_t$, 희소 판독 $r_t=1$ 확률 0.25, 최대 공백 29스텝)**:
     - 무한 구조 기억을 가져도 재귀 상태가 없는 **Lag-1 MaxEnt**는 `gap=1`에서만 **100.0%**, `gap ≥ 2`에서 **46.9–48.3%**로 붕괴.
     - **Lag-3 베이즈 상한**도 `gap ≤ 3`에서 **96.5–100.0%**, `gap ≥ 4`에서 **46.6–46.9%**로 붕괴.
     - 반면 **동일한 $\Delta$ 연산에 1비트 시간적 자기-되먹임($z_t = \Delta(z_{t-1}, a_t)$)**을 허용하자 `gap = 1`부터 `gap ≥ 7` (최대 29스텝)까지 **전 구간 100.0%** 달성!
   - **결론**: 세계를 넘어 휴면 레시피 $\mathcal{S}$를 보존하는 **느린 구조 기억(Structural Memory)**과 매 틱마다 변하는 잠재 궤적을 유지하는 **빠른 동적 상태 기억(Recurrent State Memory)**은 서로 대체할 수 없는 **상호 기약적인 두 기억 축**이다.

---

## 1. MaxEnt 모멘트 불일치로의 재환원 (Module 1)

Study 09의 두 결함(부분 상관 과신 `+7.8%p`, 맥락 충돌 안장점 `81.5%`)과 사용자가 지적한 독립 공정 비트 오탐($H(A\land B) = 0.783 < 1$)은 **단 하나의 원인** — 단위의 정보량을 원시 엔트로피 $H(u)$로 재고 가중치를 독립 주변 확률로 정한 것 — 에서 비롯되었다.

[`MaxEntZhegalkinKernel`](experiments/study_10_experiments.py)은 모든 후보 단위 $c$를 **현재 내부 모델의 예측 기대값 $\mu_{\theta, c} = \mathbb{E}_{P_\theta}[c]$ 대비 실제 관측 빈도 $\hat{\mu}_c$의 KL 발산** $\Delta D_{\text{KL}}(\hat{\mu}_c \| \mu_{\theta, c})$으로 평가하고, 모든 활성 단위의 $\theta$를 공동으로 볼록 최적화한다.

### 1.1 네 가지 핵심 검증 결과 ([results.txt](experiments/results.txt))

| 검증 항목 | Study 09 (원시 $H$ + 독립 $\lambda$) | **Study 10 (단일 MaxEnt $\Delta D_{\text{KL}}$)** | 자동 학습된 핵심 구조 |
|---|---|---|---|
| **1A. 독립 공정 비트 `G(A,B)`** | $H = 0.783 < 1$ (오탐 위험) | **$\Delta D_{\text{KL}} = 0.000127$ bits, 승격 0건** | 연산 고유 편향과 세계 정보의 엄밀 분리 |
| **1B. 독립 증거** | 합의 90% | 합의 **90.8%** vs 신뢰도 **89.9%** (`ECE 2.1%`) | `{'D(Y,p1)': 1.079, 'D(Y,p2)': 1.110}` |
| **1B. 중복 메아리** | 별도 $\Delta$-소거기 필요 | 합의 **72.9%** vs 신뢰도 **74.6%** (`ECE 1.7%`) | `{'D(p1,p2)': 7.134, 'D(Y,p1)': 1.079}` (별도 소거기 0) |
| **1B. 부분 상관 순환** | **+7.8%p 과신** (`ECE 7.5%`) | **-0.2%p (`81.8%` vs `81.5%`, `ECE 0.5%`)** | `{'D(p1,p2)': 1.217, 'D(Y,p1)': 0.740, 'D(Y,p2)': 0.743}` |
| **1C. 맥락 충돌 (10 시드)** | seed 901 `81.5%` 안장점 정체 | **10/10 해결 (`min 94.1%`, `mean 95.1%`, `ECE 0.6%`)** | `D(D(Y,p1),c)` 등 ($\mu_{\text{data}}=0.275 \neq \mu_{\text{model}}=0.500$) |
| **1D. W3 & 횡-세계 W1$\to$W2** | 100% / 100% | **W3 100%/100%, W1$\to$W2 100%** | W2 진입 시 $\theta_{e_1}, \theta_{e_2} \to (-0.09, 0.00)$ 자동 휴면 |

### 1.2 1차 실행에서 발견한 2-체 vs. 3-체(2-Simplex) 최소 차수 조건

처음 `MaxEntZhegalkinKernel`을 순수 2-체 쌍(`op(a,b)`)만으로 돌렸을 때, `1B`와 `1C`는 완벽히 풀렸지만 **3-변수 패리티 삼각형**(`W2 cliff: x4 = e1 ^ e2` 및 `T1: x_now = x_prev ^ a_prev`)에서는 모든 2-체 쌍의 $\Delta D_{\text{KL}}$이 정확히 0이어서 50%에 막혔다.
동일한 $\Delta D_{\text{KL}}$ 기준으로 2-체 정체 시 **3-체 삼각형(2-simplex: `D(op(a,b), c)`)**을 확인하도록 하자 `W1→W2`, `T1`, `Lag-1 gap=1`이 모두 즉시 **100.0%**로 열렸다. 이는 Study 01(2-simplex 삼각형), Study 04(2-simplex 결합), Study 06($d \ge k-r$)의 결과가 MaxEnt 안에서도 **"임의의 이항 규칙을 발견하려면 최소 3-체(2-simplex) 모멘트 비교가 필요하다"**는 동일 원리로 수렴함을 보여 준다.

---

## 2. 정직한 잔여 경계: 표현·학습의 환원 vs. 계산적 베테 격차 (Module 2)

Study 09 공리 5의 표현·학습 절반은 MaxEnt로 완전히 축소되었다. 그러나 **계산적 차원**에서도 문제가 사라졌는지를 좌절 $\mathbb{Z}_2$ 홀로노미 순환(참 $\theta_a = 1.386$, $P_{\text{exact}}(a=1) = 0.8000$) 위에서 검증했다([results.txt](experiments/results.txt)).
- 참 모수 $\theta_a = 1.386$에서 정확한 MaxEnt 기대값은 `0.8000`이지만, 국소 BP 기대값은 `0.5229`(베테 오차 `-0.2771`).
- 만약 MaxEnt 학습이 기대값 $\mu_{\theta, a}$를 **국소 BP로 근사**해 관측치 `0.8000`에 맞추려 하면, 학습기는 BP의 과소추정을 보상하기 위해 **$\theta_a$를 `1.386`에서 `6.403`으로 폭주**시키며, 그 결과 실제 기저 확률분포 $P_{\text{exact}}(a=1)$은 **`0.9983`**으로 완전히 일그러진다!
- 즉 **"어떤 분포를 표현·학습할 수 있는가"(MaxEnt로 환원)**와 **"좌절된 대규모 순환에서 $\mathbb{E}_{P_\theta}[u]$를 국소적으로 계산할 수 있는가"(여전히 기약적인 계산 장벽)**는 엄밀히 구별되어야 한다.

---

## 3. 시간 동역학 세계: 마르코프 vs. 무한-지평 POMDP와 두 기억의 기약 이분법 (Module 3)

별도의 시간 처리 모듈을 먼저 만들지 않고, 기존 `MaxEntZhegalkinKernel`이 시간 세계에서 어디까지 도달하고 어디서 부러지는지 검증했다.

1. **T1 — 관측 가능 마르코프 토글 ($x_t = x_{t-1} \oplus a_{t-1}$)**:
   `x_prev, a_prev, x_now`를 평면 센서로 넣자 기존 커널이 그대로 `D(D(a_prev, x_now), x_prev)`를 발견해 **100.0%** 달성. 즉 **완전 관측 마르코프 시간 세계는 새 공리를 요구하지 않는다.**
2. **T3 — 무한-지평 숨은 상태 POMDP ($s_t = s_{t-1} \oplus a_t$, 희소 판독 $r_t=1$ 확률 0.25, 테스트 최대 공백 29스텝)**:

| 관측 공백 구간 $\tau$ | 표본 수 $n$ | Lag-1 MaxEnt (무재귀) | Lag-3 베이즈 상한 (무재귀) | **동일 $\Delta$ + 1비트 시간 되먹임** |
|---|---:|---:|---:|---:|
| `gap = 1` | 343 | **100.0%** | 96.5% | **100.0%** |
| `gap = 2..3` | 487 | **48.0%** (붕괴) | **100.0%** | **100.0%** |
| `gap = 4..6` | 352 | **48.3%** (붕괴) | **46.6%** (붕괴) | **100.0%** |
| `gap >= 7` (최대 29) | 275 | **46.9%** (붕괴) | **46.9%** (붕괴) | **100.0%** |

**두 기억의 기약 이분법 (Memory Dichotomy)**:
- **느린 구조 기억 (Slow Structural Memory)**: 세계가 바뀌어도 휴면 레시피 $\mathcal{S}$(예: `D(x0,x1)`)를 보존하는 기억. 그래프의 위상·모수에 저장되며 매 틱마다 변하지 않는다. 횡-세계 정보 절벽에는 필수지만, POMDP에서 공백 $\tau > L$이 발생하면 아무리 구조 기억이 커도 **50%로 붕괴**한다.
- **빠른 동적 상태 기억 (Fast Dynamic State Memory)**: 매 시점 $t$마다 단위의 출력을 다음 시점 $t+1$의 입력으로 되먹이는 재귀 궤적 $z_t = \Delta(z_{t-1}, a_t)$. 연산 자체는 기존 $\Delta$와 완전히 동일하지만, **자기-되먹임(recurrent feedback) 연결 위상과 관측 동기화**는 정적 그래프나 구조 기억으로 환원할 수 없는 독립적 기약 축이다.

---

## 4. 개정된 최소 공리 지도 (Study 09 $\to$ Study 10 교정 요약)

Study 09의 5공리에서 **표현·학습용 공리 5a는 MaxEnt로 흡수·축소**되었고, 대신 **시간적 동적 상태 되먹임**이 새로 확인되었다:

| 공리 축 | Study 09 대비 변화 | 최소 형식 | 이것이 없을 때의 정확한 실패 |
|---|---|---|---|
| **1. 차이 ($\Delta$)** | 유지 | $a \oplus b \;\leftrightarrow\; b - a$ | 잔차·패리티·부정 전면 붕괴 |
| **2. 비선형 게이트 ($\land$)** | 유지 | $a \land b \;\leftrightarrow\; a \times b$ | 비선형(W2/W4/적용조건) 붕괴 |
| **3. 변분 MaxEnt 압축 + 느린 구조 보존** | **공리 5a 흡수 통합!** | $\Delta D_{\text{KL}}(\hat{\mu}_u \| \mu_{\theta, u}) > \mathrm{MDL}$ (최소 3-체 2-simplex) + 휴면 $\theta=0$ 보존 | 원시 $H$ 오탐, 부분 상관 과신, 이진 안장점, 횡-세계 절벽 붕괴 |
| **4. 대칭 파괴 행동** | 유지 | $\mathrm{do}(S=c)$ ($d \ge k-r$) + VOI | 순진 Type II 군-불변 절벽 영구 정지 |
| **5. 빠른 동적 상태 되먹임 (신규 확인)** | **시간 세계에서 분리** | $z_t = u(z_{t-1}, x_t)$ (시점 간 가변 상태) | 무한-지평 숨은 상태 POMDP ($\tau > L$) 50% 붕괴 |
| *(계산적 제약)* **좌절 순환 기대값 추론** | **공리 5에서 분리** | 정확/절단 $\mathbb{E}_{P_\theta}[u]$ vs. 국소 BP | 좌절 홀로노미 위 BP-MaxEnt 모수 폭주(`1.386 → 6.403`) |

---

## 5. 인식론적 구분: 사실 · 증명 · 실험 · 미검증 가설

| 구분 | 내용 | 근거 |
|---|---|---|
| **Study 09 주장의 자체 반증** | Study 09에서 "기약 공리 5"로 분류했던 부분 상관 과신(`+7.8%p`)과 맥락 충돌 안장점(`81.5%`)은 표현 한계가 아니라 독립 가중치+원시 $H$ 구현의 한계였으며, **단일 MaxEnt $\Delta D_{\text{KL}}$ 원리로 완전 흡수**됨 | [results.txt](experiments/results.txt) Module 1B, 1C |
| **수학적으로 확인한 것** | (1) 임의의 양수 이진 공동분포는 Zhegalkin 환 $\{\Delta, \land\}$ 에너지로 정확 표현 가능하며, $\Delta D_{\text{KL}}(\hat{\mu}_u \| \mu_{\theta, u})$는 독립 공정 비트 `A&B`에 정확히 0을 부여함.<br>(2) 3-변수 패리티 삼각형은 2-체 KL이 0이므로 최소 3-체(2-simplex) 모멘트 비교가 필요함.<br>(3) 유한 시차 $L$의 무재귀 모델은 간격 $\tau > L$인 누적 패리티 POMDP에서 정보이론적으로 정확도 50% 상한을 가짐. | 본 보고서 1, 3절 |
| **실험으로 검증한 것** | (1) Module 1: 공정 동전 오탐 0(`0.0001b`), 독립(`ECE 2.1%`)·메아리(`1.7%`)·부분상관(`-0.2%p, ECE 0.5%`), 맥락 충돌 10/10 시드(`mean 95.1%, ECE 0.6%`), W3(`100%/100%`), 횡-세계 W1$\to$W2(`100%`).<br>(2) Module 2: 좌절 순환 BP-MaxEnt 모수 폭주(`1.386 → 6.403`, 기저분포 `0.9983` 왜곡).<br>(3) Module 3: T1 마르코프(`100%`), T3 POMDP에서 Lag-1(`gap≥2` 48%)·Lag-3(`gap≥4` 47%) 붕괴 vs. $\Delta$+1비트 되먹임 전 구간(`gap≤29`) **100.0%**. | [study_10_experiments.py](experiments/study_10_experiments.py), [results.txt](experiments/results.txt) |
| **남은 미검증 가설** | (1) **재귀 상태 단위 $z_t$의 자발적 발견**: Module 3B에서는 `z_t = z_{t-1} ^ a_t`의 되먹임 후보를 명시적으로 시험했다. 학습기가 관측 간 공백의 예측 잔차로부터 **어떤 연산(`^`, `&`, 리셋 게이트)을 자기-되먹임 상태로 승격할지 스스로 발견**하는 자발적 재귀 상태 형성은 다음 탐구 과제.<br>(2) **대규모 MaxEnt에서의 근사 기대값**: $2^m$ 열거 없이 성근 그래프의 국소 BP + 절단집합 보정으로 대규모 MaxEnt($m \ge 30$)를 안정 학습할 수 있는지. | — |
