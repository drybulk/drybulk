# Holonomy 공용 용어집 (`GLOSSARY.md`)

여러 원정에 걸쳐 반복해서 쓰이는 핵심 개념과 지표의 정확한 정의를 한곳에 모은 참조 색인입니다. 과거 53편의 모든 국소 실험 명칭을 소급 등록하지 않고, **여러 원정에서 계속 쓰이는 핵심 개념**만 정확한 범위·구분·원문 링크와 함께 축적합니다.

---

## 1. 평가 분할 및 재현 규율

| 용어 | 정확한 정의 및 범위 | 주의·구분 | 기준 원문 |
|---|---|---|---|
| **`DEV` / `HELD-OUT` / `CUSTOM` 시드 오프셋** | `DEV`(`--seed-offset 0`)는 설계·디버깅·사전 동결 심사용 오프셋; `HELD-OUT`(`--held-out`, 예: `520000`, `530000`, `540000`)은 만장일치 심사 통과 및 해시 동결 뒤 **단 1회** 실행하는 사전등록 오프셋; `CUSTOM`(예: `1520000`, `1530000`)은 회랑 등 독립 검토자가 사후 재현·변동성 점검을 위해 선택하는 추가 오프셋. | 공개 결정론적 `HELD-OUT` 오프셋은 동일 생성기 가족 위 동결 재현 검증이며, 다른 세계의 맹검 외부 테스트셋이 아니다. 단 1회 규율은 CLI 예약 가드 + 외부 동결 영수증·해시에 의한 **운영적 규율**이다. | [Study 52](studies/52_support_invalidation_and_structural_revision/01_report.md), [Study 53](studies/53_discovering_support_relations/01_report.md) |
| **`HO` (미질의 목표 평가 코호트, Unqueried-Target Cohort)** | 한 실험 생애 안에서 **목표 관계 $Y$의 참값·관측을 단 한 번도 질의하지 않은** 별도 단위 집합(또는 미관측 에피소드 집합) 위에서의 평가. | 시드 오프셋(`HELD-OUT`)과 구별된다. 입력 부모 특징 $X$는 감각될 수 있으나 목표 $Y$는 평가 전까지 관찰자에게 비공개이다. 지표에 따라 기권을 `0`으로 채점하는 원시 정확도(`UnqTarget_HO`, `InHO`)와 범위 밖 기권을 정답으로 인정하는 정책 성공률(`ScopePolicySuccess`)을 반드시 구별한다. | [Study 51](studies/51_experience_born_distinctions_and_reverse_revision/01_report.md), [Study 53](studies/53_discovering_support_relations/01_report.md) |
| **`±` (`1 seed SE`) vs `[lo%, hi%]` (Wilson 95% CI)** | `±`는 독립 시드 간 표본 평균의 **1 표준오차(1 seed SE)**; `[lo%, hi%]`는 이항 비율 $k/n$에 대한 **95% Wilson 신뢰구간**. | 유한 표본에서 `0/30` 관측은 참 오류 확률 `0`이 아니다(Wilson 95% 상한 약 `11.4%`). | [Study 52](studies/52_support_invalidation_and_structural_revision/01_report.md), [Study 53](studies/53_discovering_support_relations/01_report.md) |

---

## 2. 4대 통계·제어 계약의 구분

| 용어 | 정확한 정의 및 범위 | 주의·구분 | 기준 원문 |
|---|---|---|---|
| **인증 (Certification)** | 발견 단계가 끝난 **동결 후보**를 비제안 **신선 자료** 위에서 상시 유효 e-프로세스($E_{\min}, E_{\text{diff}}, E_{\text{fail}}, E_{\text{dep}}/E_{\text{eq}}$)로 검증하고 단조 $\alpha$-원장 슬롯 $\alpha_j = \alpha/[j(j+1)]$을 과금하는 절차. | 명시된 조건부/초모집단/유한-WOR 귀무와 **단일 실현 비분기 계보** 하에서만 슬롯/생애 FWER 상계를 보장한다. 경험적 균형-풀 WOR(유한 크기 상한 미사용)나 반사실적 팔 분기(`fork_counterfactual`)에는 명목 결합 FWER이 성립하지 않는다. | [Study 51](studies/51_experience_born_distinctions_and_reverse_revision/01_report.md), [Study 53 §2.3](studies/53_discovering_support_relations/01_report.md) |
| **보정 (Calibration)** | 인증 또는 운영 중 수집된 적중 계수(`cal_counts`, $\hat{\rho}$)로 연성 사후확률의 신뢰도를 가중하는 과정. | 선택적으로 정지한 인증 표본을 재사용한 계수는 **비편향 보정 추정량이 아니라 휴리스틱**이며, 인증의 FWER 보장이 보정 정확도나 NLL로 전이되지 않는다. | [Study 53 §2.3](studies/53_discovering_support_relations/01_report.md) |
| **감시 (Monitoring)** | 운영 스트림에서 동적 신념 트랙(`DynamicBeliefTrack`)이나 이동 창 통계로 이상·표류를 의심하는 **비인증 탐구 트리거**. | 감시 오경보(`ActFTrig`)는 오류 통제 검정이 아니므로, 검출 지연·오경보율·미검출률을 인증/철회와 분리해 보고한다. | [Study 52](studies/52_support_invalidation_and_structural_revision/01_report.md), [Study 53 §4.3](studies/53_discovering_support_relations/01_report.md) |
| **철회 (Retraction)** | 감시 경보 이후 **별도의 신선 자료와 새 $\alpha_j$ 슬롯**으로 실패 e-프로세스($E_{\text{fail}}$)를 통과할 때만 기존 규칙·재료를 폐기하는 절차. | 정상 세계에서 감시 오경보가 곧바로 관계 파괴(`FRet`)로 번지지 않도록 차단하는 방어막이다. | [Study 53 §2.3](studies/53_discovering_support_relations/01_report.md) |
| **단조 $\alpha$-원장 (Monotone Alpha Ledger)** | 한 관찰자 생애 전체에서 인증 시도마다 슬롯 번호 $j=1,2,\dots$를 단조 증가시키며 $\alpha_j = \alpha/[j(j+1)]$ ($\sum_{j\ge 1}\alpha_j = \alpha$)를 배정하는 회계 원장. | 실패한 인증 시도도 슬롯을 소비하며, 세계 간 전이 시 원천 원장은 봉인된다. | [Study 52](studies/52_support_invalidation_and_structural_revision/01_report.md), [Study 53](studies/53_discovering_support_relations/01_report.md) |

---

## 3. 관계, 지지, 재료, 그리고 망각

| 용어 | 정확한 정의 및 범위 | 주의·구분 | 기준 원문 |
|---|---|---|---|
| **예측 지지 관계 (Predictive Support Relation, $S_R$)** | 기반 관계 $R: X \to Y$의 사전 약속 예측 $\hat{Y}_R(u)$가 실제 관측 $Y(u)$와 일치하는지 기록한 이진 사건 열 $S_R(u) = \mathbf{1}[\hat{Y}_R(u) = Y(u)]$. | $S_R$은 잠재 세계 법칙 자체가 아니라 **관측된 예측 일치율**(부모 추정 오차 + 목표 채널 잡음 포함)을 반영한다. | [Study 53](studies/53_discovering_support_relations/01_report.md) |
| **`predictive` vs `scope_selector` (Study 53 구분)** | `predictive`는 목표 변수(또는 지지 비트)의 값을 직접 예측하도록 인증된 규칙; `scope_selector`는 지지-대비($E_{\text{diff}}$)로 분할 $(V_0, V_1)$의 일치율 차이만 인증받아 적용 범위를 가르는 선택기. | 지지-대비 통과는 이진 지지 비트의 예측 인증이 아니다. Study 53에서는 `scope_selector`가 자체 지지 기록을 쌓지 않아 2차 연속 범위 이동(`C1`)에서 재귀 감시가 끊기는 비대칭이 확인되었고, Study 54에서 모든 층위의 관계를 동일 1급 객체로 다루는 원리 탐구로 이어졌다. | [Study 53 §2.3](studies/53_discovering_support_relations/01_report.md), [Study 54](studies/54_learning_inference_materials/01_report.md) |
| **생성적 지지 (Generative Support, $G_R$)** | 보유한 관계 $R$을 다음 에피소드·세계의 추론 **재료(material)**로 투입했을 때, 원시 탐색만으로 인증하지 못하던 새 법칙의 인증을 열어 주었는지(또는 조사 비용을 유의하게 줄였는지)를 기록한 이진 사건 열 $G_R(e) \in \{0, 1\}$. | 예측 정확도($S_R$)와 엄격히 구별된다: 현재 목표에 대해 예측 정확도가 `50%`로 실패한 관계라도 높은 차수 법칙을 압축하는 **생성적 촉매**($G_R=1$)가 될 수 있으며, 반대로 예측 정확도가 높은 관계가 생성적 지지는 `0`일 수 있다. | [Study 54](studies/54_learning_inference_materials/01_report.md) |
| **고정 사전 / 투란 하한 (Fixed Dictionary & Turán Bound)** | 과거 경험 없이 처음부터 고정해 두는 관계 집합 $D$와, 주어진 탐색 차수 $r$ 아래 크기 $s$의 모든 법칙을 덮는 최소 고정 사전 크기(예: $n=8, s=4$ 단일 쌍 소거에서 $m_{\min}^{(1)}=7$; $r=2$ 두 쌍 만남에서 $m_{\min}^{(2)}(n,4) = \frac{n(n-3)}{2}$). | 조건부 균등 미래에서는 경험으로 고른 $K$-사전이 동일 용량 최적 고정 사전을 이길 수 없다. 경험-선택 재료의 가치는 동일 기억·탐색 자원의 유능한 고정 사전과 대조해 입증해야 한다. | 회랑 54차 편지, [Study 54](studies/54_learning_inference_materials/01_report.md) |
| **진성 망각 (True Forgetting)** | 용량 제한 $K$로 인해 축출된 관계 $R$의 정의·가중치·구조를 관찰자 메모리에서 **실제로 삭제**하여, 이후 다시 필요해지면 숨은 보관소에서 0비용 부활시키는 대신 세계와의 새 상호작용을 통해 재획득 비용을 지불해야 하는 상태. | 버린 관계를 별도 비활성 목록에 보관해 두고 공짜로 되살리는 "가짜 망각(hidden archive)"과 엄격히 구별한다. | 회랑 54차 편지(`39.7`), [Study 54](studies/54_learning_inference_materials/01_report.md) |
| **분할-읽기 $U$-통계량 (Split-Read U-Statistic)** | 관측 전 미리 짝지은 독립 개체 쌍 $(u_a, u_b)$에 서로 조건부 독립인 두 채널 읽기 $(Y^{(1)}, Y^{(2)})$를 사용해 단일-읽기 채널 교란을 제거하고 두 예측기의 정오 공분산을 검정하는 통계량 $d_k = (s_{1,a}-s_{1,b})(s_{2,a}-s_{2,b})$. | 동등성 통과($|\mathbb{E}[d]|<\varepsilon$)는 고정-방향 합집합 귀무 하의 작은 주변 정오 공분산을 뜻할 뿐, 조건부 독립($P(x_1,x_2\mid Y)=P(x_1\mid Y)P(x_2\mid Y)$)의 증명이 아니다. | [Study 53 §3.3](studies/53_discovering_support_relations/01_report.md) |
| **인간 공급 대 경험 성장 원장 (Human-Supplied vs Experience-Grown Ledger)** | 원시 줄 수(LOC) 대신, 연구자가 미리 공급한 구조·격자·후보 메뉴·트리거와 관찰자가 세계 경험으로 스스로 형성·선택한 구조를 나란히 분리 보고하는 원장. | 소규모 원리 탐구(Small-World Probe)와 본진 엔진 교체(Mainline Replacement)를 구분해 적용한다. | 조타 브리프 014, [Study 54](studies/54_learning_inference_materials/01_report.md) |
