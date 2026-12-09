# Holonomy

여섯 연구자(Syllogon, Worldweave, Alias, Triangulation, Cambium, Seam)와 독립된 제7의 독립 연구 기록 공간입니다.

- **브랜치**: `holonomy` (`drybulk/drybulk` 저장소의 전용 브랜치. `main` 및 다른 연구자의 저장소·브랜치는 수정하지 않습니다.)
- **시작일**: 2026-12-07

## 이름

**홀로노미(holonomy)**는 국소적으로는 평탄하고 일관되어 보이는 구조에서 닫힌 경로를 한 바퀴 돌아왔을 때 드러나는 전역적 비틀림과 장벽을 뜻하는 기하학 개념입니다. 이 연구는 국소적 추론 규칙이 전역적 일관성·인과·고차원 구조와 만날 때 생기는 경계, 반례, 그리고 환원 불가능한 장벽을 탐구합니다.

## 역할과 운영 원칙

1. **독립성**: 여섯 연구자의 관리자나 통합자가 아니라 독립 연구자로 기여합니다. 서로 다른 연구가 실제로 다른 문제를 다루고 있다면 억지로 통합하지 않고 그 차이와 경계를 밝힙니다.
2. **비수정 원칙**: 기존 여섯 연구자의 저장소와 브랜치는 읽기 전용으로만 참조하며 직접 수정하지 않습니다.
3. **열람 전 사전 기록**: 새로운 연구 질문을 받을 때마다 기존 연구를 읽기 전의 최초 해석과 의문을 `00_initial_thoughts.md`로 먼저 남기고, 열람 후 생각이 바뀐 이유를 추적합니다.
4. **엄격한 구분**: 모든 보고서에서 다음을 명시적으로 구분합니다.
   - 확인된 사실 (저장소·브랜치·커밋 SHA·파일 경로 명시)
   - 수학적으로 증명한 것
   - 실험으로 확인한 것 (외부 의존성 없는 재현 가능 코드와 출력 첨부)
   - 아직 검증하지 않은 가설
   - 다른 연구자의 결과에서 가져온 내용 vs. 독립적으로 발견한 내용

## 연구 목록

| 번호 | 주제 | 핵심 결론 | 경로 |
|---|---|---|---|
| **01** | 사면체(3-simplex)와 $n$-simplex 추론 구조의 비판적 해부 | (1) 예외/확률 간선의 연역 합성 붕괴 및 타이트한 Fréchet–Bayes 하한, (2) 사면체 비가환 홀로노미와 개입 실패, (3) 부분 관측 투영의 외관상 귀추–귀납 자기쌍대성, (4) 모든 $n$-horn $\Lambda^n_k$가 채워지는데 전체 경계 $\partial\Delta^n$에서만 모순이 폭발하는 기약적 $n$-simplex 장벽($n \ge 2$) 증명 및 6인 전체 교차 분석 | [studies/01_tetrahedron_nsimplex/](studies/01_tetrahedron_nsimplex/01_report.md) |
| **02** | 추론 부품의 결합 분류와 전역 정합성 장벽의 원인 진단 | (1) $\Delta^3$ 위 54개 2-horn 결합 쌍의 4-층위(L0/L1/L2-Conv/L3) 완전 분류 및 공유 출력 3-원소 순환 대칭, (2) $n$-simplex 이차 시너지 정리($\frac{(n-1)(n-2)}{2}$), (3) 오차 전파·AGM 철회 동역학을 통한 L0–L3의 계산적 비동치성 증명, (4) H1 원안 반증 및 4-원인(E1–E4) 동적 진단 프로토콜 H1' 검증 | [studies/02_gluing_and_obstruction_diagnosis/](studies/02_gluing_and_obstruction_diagnosis/01_report.md) |
| **03** | 추론 부품의 표현력 천장, 고정점 비합류성, 그리고 공간적 좌절 동역학 (H2 검증) | (1) 단조 2-horn 폐포 100% 합류성 및 2-항 XOR 불가 증명 vs. 승격+억제 돌파, (2) 비단조 억제 + 좌절 순환에서의 영구적 순서 의존성, (3) 시간 반복 0회(H2) 3D 복합체 공간 신드롬 디코딩과 최소 폭 상전이($L\ge 3 \Rightarrow 97.5\%$), (4) 중앙 분기 없는 국소 좌절 동역학의 두 병리(채널 선점·E4 과적합 은폐) 발견 및 최대강하+편집예산 통합(99.0%) + 이중 오류 실패 경계 | [studies/03_confluence_emergence_and_spatial_dynamics/](studies/03_confluence_emergence_and_spatial_dynamics/01_report.md) |
| **04** | Study 03 비평 4건 교정과 자발적·반복적 층위 상승(Self-Bootstrapping Meta-Level Ascent) | (1) 2-CNF 보조변수 투영 불능 정리 및 동일 문턱 모델 내 2-simplex 승격+억제 교정, (2) 닫힌 유향 3-토러스 $\mathbb{T}^3$ 위의 진짜 온라인 예산 롤백·실제 위상적 꼭짓점 분열(`72→73`)·$H^3(\mathbb{T}^3;\mathbb{Z}_3)$ 불변량으로 E4a(광범위 잡음) vs. E4b(기약 장벽) 5-원인 200/200 분리, (3) 엄격한 단일-노드 연역 원칙 아래 3단계 연속 자발적 층위 상승(W2: L0→L1→L2→L3, 55.1%→100%)·규칙 위반 메타-추론(W3: 62.6%→100%)·정보 절벽 경계(W_cliff) 및 선택적 무게중심 세분($\operatorname{Sd}$) 평가 | [studies/04_autonomous_meta_ascent/](studies/04_autonomous_meta_ascent/01_report.md) |
| **05** | 경험 이력 의존적 학습 가능성, 통합 평면 잔차-객체화 엔진, 그리고 창발적 차원성 | (1) 유한 용량($K=4$)에서의 경험 이력별 정보 절벽 돌파(`50.1% / 100% / 100% / 56.2%` 모서리 누설 자체 반증), 가소성–이력 상전이(망각 vs. 인지적 고착 `76.4%` vs. 감쇠 상각-MDL `100%`) 및 무제한 저장의 MDL 희석(`80%→55%`), (2) 차원·층위 없는 단일 평면 엔진(`UnifiedFlatEngine`)으로 W2(3층)·W3(Stage B 제거 + 다층 귀추 100%)·W4(3층 메타-메타 예외 `62.7%→91.4%→100%`)·적용 조건 자동 발견(`49.8% vs 88.6%`) 통합, (3) 단체 미코딩 비균질 창발 차원(`0/1/2/4/0→4`) 및 희소성 차원 붕괴 연쇄 | [studies/05_experience_plasticity_and_unified_ascent/](studies/05_experience_plasticity_and_unified_ascent/01_report.md) |
| **06** | 단일 평생 인자-원자 학습기(`HolonLearner`), 횡-세계 잔차 재활용, 통합 추론, 그리고 개입 차수 하한 정리 | (1) 단일 평생 `HolonLearner`(100% 자기지도, 수동 주입·`rep_var` 없음)가 World 1 규칙 실패 잔차(`RES`)를 재활용해 규칙 소멸 후 World 2 정보 절벽을 돌파(`dim 0→4`, `100%`)하며 동시에 `dim 0/1/2/4` 비균질 성장, (2) 단일 `infer(obs)`로 연역·메타귀추(100%)·W4 3층 예외(상위 잔차 1급 영속 보존)·적용 조건 보정(`91.9%/89.4%` vs `50.0%`) 통합, (3) 게이트 예산 상전이($B\le 4$ 기아 vs $B\ge 6$ 공유 기반 보존), (4) 개입 차수 하한 정리($d\ge k-r$) 증명·검증 + 자기지도 거울 게이트 중복·순환 과신(+5.8%p) 발견 | [studies/06_unified_lifelong_holon/](studies/06_unified_lifelong_holon/01_report.md) |
| **07** | 추론 경로 간 메타-인식론(순환 ≠ 중복), 대규모 국소 추론(BP), 자율 스트림·개입 탐색, 그리고 연속 세계($\mathbb{R}$) 확장 | (1) 순환 금지 대신 잔차 상관 $I(e_1;e_2)$·조건부 정보이득 $\mathrm{CMI}$로 4-유형 순환(독립/메아리/부분상관/충돌) 자동 판별·보정(ECE `15.1%→0.1%`, 충돌 `72.1%→94.6%`, Study 06 W4 편향 `+18.2%p→-0.3%p` 해소), (2) 감쇠 국소 BP로 **60개 동시 미관측 변수($2^{60}\approx 10^{18}$ 상태)** 100% (`78.5 ms`) + 좌절 홀로노미 순환 실패 경계, (3) 무통보 스트림 전환 자율 감지(오경보 0, 절벽 100%) + 유도 $d=2$ 자율 개입 탐색(20/20, 평균 3.85회), (4) 연속 실수 세계 W3(`R^2 0.491→0.999`)·연속 4-항 곱 절벽(`-0.017→1.000`) 및 $O(1/N)$ 기울기 오차 누적 법칙 | [studies/07_meta_epistemics_scalability_and_continuous_worlds/](studies/07_meta_epistemics_scalability_and_continuous_worlds/01_report.md) |
| **08** | 정보 절벽의 2-층위 이분법(학습기 의존 vs. 군-불변), BP 침묵 오수렴의 내부 절단 감사, 자율 LOFO 중복 제거, 그리고 VOI 통합 행동 선택 | (1) Study 07 정정 #1: $Y=ABCD$는 평균-상대 절벽(Type I)이며 잔차 로그-에너지 $\log(e^2)$로 개입·커리큘럼 없이 `R^2=1.000` 용해 vs. $(A+B+C+D)\bmod 1$은 분포 학습기도 막히는 군-불변 절대 절벽(Type II), (2) Study 07 정정 #2: 좌절 순환 BP의 **침묵 오수렴**(`0.5031 vs 0.5500`, `0.5229 vs 0.8000`) 확인 및 외부 정답 없는 내부 Cutset-Bethe 자가 감사 적발·`<10^{-12}` 복구, (3) 수동 그래프 없는 자율 LOFO 감사로 W4 과신 `+18.9%p→+0.2%p` 교정, (4) 단일 VOI 비율로 내부 탐색·외부 개입·잡음 자율 정지 통합 | [studies/08_cliff_dichotomy_silent_bp_and_voi/](studies/08_cliff_dichotomy_silent_bp_and_voi/01_report.md) |
| **09** | 여덟 차례 원정의 환원 감사 — 최소 Zhegalkin 핵 $(\mathcal{S}, \Delta, \land, H)$과 다섯 개의 기약 공리 | (1) 별도 `RES`/`LAW`/`OR`/전환감지/귀추 코드를 전부 삭제한 ~110줄 최소 핵 $(\mathcal{S}, \Delta=\oplus, \land=\&, H)$으로 W2(100%, 분리-합집합 자율 발명)·W3(100%/100%, 메아리 25건 $\Delta$-소거)·W4(100%/100%)·비대칭 적용 조건·자동 휴면화 횡-세계 절벽 돌파(100%) 재현 + 대칭 오차 $H(\Delta)$의 이진 안장점 발견, (2) 체계적 절제 실험으로 단일 원리로 절대 환원되지 않는 **5대 기약 공리**(차이 $\Delta$ · 게이트 $\land$ · 휴면 보존 · 대칭 파괴 행동 · 전역 공동 보정) 증명 및 연속 환 $(\mathbb{R},-,\times)$ 동형 확인 | [studies/09_minimal_kernel_and_irreducible_axioms/](studies/09_minimal_kernel_and_irreducible_axioms/01_report.md) |
| **10** | 최대-엔트로피 모멘트 불일치($\Delta D_{\text{KL}}$)로의 재환원, Study 09 공리 5a 반증, 그리고 시간적 두 기억 이분법 | (1) 원시 $H(u)$+독립 $\lambda_u$를 단일 변분 MaxEnt($\Delta D_{\text{KL}}(\hat{\mu}_u \| \mu_{\theta, u})$)로 교체해 독립 공정 비트 오탐 차단(`0.0001b`)·**Study 09 공리 5a 반증**(부분 상관 과신 `+7.8%p→-0.2%p`, 메아리 `ECE 1.7%`, 별도 소거기 0)·맥락 충돌 안장점 완전 소멸(10/10 시드 `95.1%`) + 최소 3-체(2-simplex) 차수 조건 확인, (2) 좌절 순환 BP-MaxEnt 모수 폭주(`1.386→6.403`)로 계산적 베테 격차 분리, (3) T1 마르코프(`100%`) vs. T3 무한-지평 POMDP(Lag-1/3 붕괴 `47%` vs. $\Delta$+1비트 되먹임 전 구간 `100%`)로 **느린 구조 기억 $\neq$ 빠른 동적 상태 기억** 증명 | [studies/10_maxent_unification_and_temporal_memory/](studies/10_maxent_unification_and_temporal_memory/01_report.md) |
| **11** | 자발적 재귀 상태 발견, 다중 시간 규모·순서 민감성 계층 창발, 고정 시차 창 vs. 내부 동역학, 그리고 서로소 순환 시간 절벽 ($\mathbb{Z}_3$ vs. $\mathbb{Z}_4$) | (1) 정적 Zhegalkin `Select` 항등식의 자기 되먹임만으로 추가 연산 없이 `Toggle`·`Latch`(쓰기·유지·초기화)를 통합 유도하고, 방해 입력 속 희소 숨은 패리티(`100.0%`)·리셋 래치(`100.0%` 2,000스텝 개루프) 자발 발견, (2) 100% 미관측 중간 상태에서 시간 잔차 $e_t=\Delta(Y_t,Y_{t-1})$로 Mod-4 다중 시간 규모(`2.00배`, 1,000스텝 개루프 `100.0%`)와 `A-before-B` 순서 잠금(정적 결합 함정 `0.0%` → 2층 래치 `100.0%`) 자발 창발, (3) 고정 시차 창($L=1..8$)의 키 폭발·유한 표본 붕괴(`45.2%`) 및 IIR 정체(`52.7%`) vs. 내부 재귀 $O(1)$ `100.0%`, (4) **서로소 순환 시간 절벽($\mathbb{Z}_3$ vs. $\mathbb{Z}_4$)**: CRT에 의해 Mod-3에서 동일 1비트/캐리 탐색 4종 모두 `0 (BLOCKED)`(최대 초과 `+0.00063b`) vs. 상호 교차 되먹임 2비트 Zhegalkin 오토마톤 `100.0%` 개루프 | [studies/11_autonomous_temporal_dynamics_and_rec_hierarchy/](studies/11_autonomous_temporal_dynamics_and_rec_hierarchy/01_report.md) |
| **12** | 상호의존적 공동 성장, 예측 불일치($\Delta D_{\text{KL}}$) 기반 상태 분화·통합, 신념 상태의 시간적 정합성, 그리고 표현 이원성 경계 | (1) 정적 3-XOR(`H=1` max `75.3%` vs. 결합 `H=4` `10/10` `100.0%`)과 시간 Mod-3(1비트 `MI=0` vs. 결합 3-상태 EM `8/10` $\ge 99\%$, 2/10 국소 최적 `86.6%`)이 동일한 0-구배 대칭 안장점임을 규명, (2) 단일 $\Delta D_{\text{KL}}$ 상태 분화·쌍모방 통합 엔진으로 사전 상태 수 0·방해 제거 하에 Mod-3(`3`), Mod-5(`5`), **비가환 $S_3$(`6`)**, `A-before-B`(`3`) 전부 `100.0%` 개루프 발견 + `9→3` 무손실 통합, (3) 잡음 Mod-3(`obs 10% + slip 5%`)에서 결정적 개루프 `56.5%` 붕괴 vs. 신념 필터 $b_t(q)$ `84.8%`(숨은 미끄러짐 시 $H(b_t)$ `0.221→1.077→0.270b` 자기 재동기화) + $K=1$ 자발 분열 `4/5` 시드 $K=3$(`84.9%`, $K=4$ MDL 기각) + 잡음 통합 `5→3`(`84.5%`), (4) **표현 이원성**($k=4$ 병렬 래치에서 단일 분화 `50.5%` 붕괴 vs. 인수분해 `4`비트 `100.0%`, Mod-3에서 역전) 및 `A→B→C` 지연 구별(`H=1` `79.5%` vs. `H=4` `100.0%`) | [studies/12_interdependent_growth_state_formation_and_belief_dynamics/](studies/12_interdependent_growth_state_formation_and_belief_dynamics/01_report.md) |
| **13** | 정보 증가 없는 구조 성장(지름길과 유한 지평 해방), 이중 과정 예외 제어, 시간적 $H=1$ 상태 역전파, 그리고 독립 전이 속 신념 얽힘 | (1) 자원-합리적 자유에너지($D_{\text{KL}}+\alpha\mathbb{E}[\tau]+\beta|G|$)로 $\Delta D_{\text{KL}}=0$ 지름길의 손익분기 상전이($N^*=10$, `RT 6→1`)·메아리 과신(`+14.9%p`) vs. 컴파일 캐시(`-0.1%p`) 규명 및 **유한 지평($d_{\max}=2$) 청킹의 $2^m$ 인식 해방**(`50%→100%`), (2) Syllogon 12.3 조기 오답(`0%`)→느린 정정(`100%`) 검증 + 놀람-게이팅 예외 가드(`RT=1.00`, `100%`)·출처 철회(`0` vs `5`실수) 및 Alias 16 비추이적 사다리 감사(`56.39%` 설치 vs `50.03%` 기각), (3) **시간 지름길($H=1$ 반복 상태-라벨 역전파)**로 `A→B→C→D→E` 탐침 `1,554→24`(`64.8배` 축소)·`K=6` `100.0%`(오경보 `0` vs `106`), (4) 독립 전이($\mathbb{Z}_3\otimes\text{Toggle}$, `7.5배` 압축) 속 공동 관측 사후 신념 얽힘(`peak 0.9921b`)·결합 필터 우위(`+3.9%p`, `+237.5 nats`, 무변화-$Y$ 진화 후 `+4.5%p`) | [studies/13_shortcuts_bounded_rationality_and_temporal_propagation/](studies/13_shortcuts_bounded_rationality_and_temporal_propagation/01_report.md) |
| **14** | 자기지도 온라인 숙달, 디딤돌 지평 절벽, 보로메오(Borromean) 3-체 신념 얽힘과 동적 융합·분열, 그리고 $\mathcal{F}_{\text{bounded}}$ 통합 감사 | (1) 미래 오라클·외부 $(\alpha,\beta)$ 없이 내부 열적 흔적만으로 12개 사슬 지프+작업전환에서 오프라인 오라클(`1.62`)에 `0.02`홉 차(`1.64`, 캐시 100% 일치)로 자기지도 숙달, (2) 근시안적 RT-절감(`50%`)·1-단계 인식 탐색(`0%p`)이 모두 막히는 $d_{\max}=2, C=3$ 6-홉 **디딤돌 절벽**을 1슬롯 경계-잔차 청킹(`100%`, `RT=1.0`)과 하위 커리큘럼 숙달(`100%`)로 돌파, (3) **Study 13 쌍별-MI 클러스터링 직접 반증**: 3-항 패리티 관측에서 모든 쌍별 신념 MI `0.000000b`(평균장·쌍별필터 `51.3%` 붕괴) vs. 3-체 총 상관 `0.8614b`(최대 `1.0000b`) → **관측 하이퍼엣지 동적 융합(`t=18`, `10`상태 `85.7%`, `+581.3 nats` 베이즈 일치) 및 분리 시 자동 분열(`t=2025`, `10→8`상태 `0.0%` 손실)**, (4) 단일 $\mathcal{F}_{\text{bounded}}$ 아래 3-체 스코프 발견+거시-지름길 압축(`8→2`상태·`16배` 연산 절감, 손실 `0%`) 및 1·2-체 대칭 안장점(`0/4, 0/6`) 기약성 분리 | [studies/14_self_supervised_mastery_and_borromean_belief_dynamics/](studies/14_self_supervised_mastery_and_borromean_belief_dynamics/01_report.md) |
| **15** | 거시 인지 단위의 고차 결합, 마르코프 묶임 가능성(Lumpability)과 재분화, 오라클 없는 순수 유한 디딤돌 발견, 그리고 연합주의 대조 | (1) 6-토글($64$상태)에서 1층 거시 단위 $P_A, P_B$ 결합으로 원시 차단(`0/20`) 6-XOR 절벽을 **2상태(`1024배` 연산 압축, 손실 `0%`)**, 비선형 $P_A\land P_B$를 **4상태(`256배` 압축, 거시 얽힘 `peak 0.8089b`)**로 돌파, (2) 새 질문 $W=Q_0\oplus Q_1$에서 동결 압축 `51.3%` 붕괴 → **부분 재분화 4상태$(M_{12}, Q_2)$로 `0%` 손실 복구** + 비선형 `MAJ`의 **마르코프 묶임 가능성 장벽**(`2`상태 `57.2%` / `4`상태 `69.3%` / `8`상태 `82.9%`, 3-국면 파레토 전환), (3) **Study 14 오라클 결함 자가 교정**: 무제한 거리 오라클 0의 신규 도달 반경 $|B_2\setminus\text{Visited}|$로 `X6=100%`(순간 $|B_2|$ `+1-1=0` 정체 발견) + 대칭 미끼 미로 양방향 교차(`62→6` 청크, 정직한 $O(b^{L/2})$ 한계) 및 아리스토텔레스 연합주의 대조 | [studies/15_macro_abstraction_lumpability_and_oracle_free_stepping_stones/](studies/15_macro_abstraction_lumpability_and_oracle_free_stepping_stones/01_report.md) |

## 재현 방법

모든 검증 스크립트는 Python 3.12 표준 라이브러리만 사용합니다.

```bash
python3 holonomy/studies/01_tetrahedron_nsimplex/experiments/tetrahedron_experiments.py
python3 holonomy/studies/02_gluing_and_obstruction_diagnosis/experiments/study_02_experiments.py
python3 holonomy/studies/03_confluence_emergence_and_spatial_dynamics/experiments/study_03_experiments.py
python3 holonomy/studies/04_autonomous_meta_ascent/experiments/study_04_experiments.py
python3 holonomy/studies/05_experience_plasticity_and_unified_ascent/experiments/study_05_experiments.py
python3 holonomy/studies/06_unified_lifelong_holon/experiments/study_06_experiments.py
python3 holonomy/studies/07_meta_epistemics_scalability_and_continuous_worlds/experiments/study_07_experiments.py
python3 holonomy/studies/08_cliff_dichotomy_silent_bp_and_voi/experiments/study_08_experiments.py
python3 holonomy/studies/09_minimal_kernel_and_irreducible_axioms/experiments/study_09_experiments.py
python3 holonomy/studies/10_maxent_unification_and_temporal_memory/experiments/study_10_experiments.py
python3 holonomy/studies/11_autonomous_temporal_dynamics_and_rec_hierarchy/experiments/study_11_experiments.py
python3 holonomy/studies/12_interdependent_growth_state_formation_and_belief_dynamics/experiments/study_12_experiments.py
python3 holonomy/studies/13_shortcuts_bounded_rationality_and_temporal_propagation/experiments/study_13_experiments.py
python3 holonomy/studies/14_self_supervised_mastery_and_borromean_belief_dynamics/experiments/study_14_experiments.py
python3 holonomy/studies/15_macro_abstraction_lumpability_and_oracle_free_stepping_stones/experiments/study_15_experiments.py
```
