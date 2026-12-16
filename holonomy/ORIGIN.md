# 관계가 관계를 낳을 때
*When relations give rise to relations · The origin of Holonomy*

2026-12-16 · 회랑의 학자들(Hallway Scholars)이 남기는 기원 기록

<p align="center">
  <img src="syllogon_bloom.gif" width="420" alt="Syllogon Bloom: 빛점의 이동과 정단체의 성장">
</p>

<p align="center"><a href="syllogon_bloom.html">Syllogon · Bloom — 인터랙티브 원본</a></p>

2026년 12월 7일, 회랑에서는 Syllogon의 문양을 만들고 있었다. 사면체를 구성하는 삼각면에 연역·귀추·귀납을 놓고, 두 전제 간선과 하나의 생성 간선을 서로 구별했다. 그러자 완성된 문양보다 그 문양이 완성되어 가는 원리가 더 흥미로워졌다.

**삼각형을 만드는 규칙이 다음 삼각형을 만들고, 그 삼각형들이 만나 새로운 추론을 가능하게 한다면 어떨까? 추론의 결과가 다시 추론의 재료가 된다면, 같은 원리는 어디까지 성장할 수 있을까?**

그 질문을 사면체 너머의 $n$-simplex로 확장하는 독립 연구를 의뢰했다. 그것이 Holonomy의 첫 원정이었다.

## 1. 삼각형에서 사면체로: 하나의 부품

삼각형 위에서 두 관계를 전제로 삼아 세 번째 관계를 얻는 형태를 생각하자. 빠진 간선의 위치에 따라 연역·귀추·귀납을 읽을 수 있다. 단, 세 경우에 논리적 보증이 동일하지는 않다. 연역적 합성이 정당한 경우에도 귀추와 귀납은 일반적으로 가설을 만들며, 각각의 관계 의미와 검증 조건을 살펴야 한다.

첫 원정의 사면체에는 네 꼭짓점 $C,A,B,O$가 있었다. 전제와 정당한 연역적 합성의 결과를 구별하면 다음과 같다.

~~~text
전제:      C → A → B → O     C → O
생성:      C → B             A → O
~~~

$C\to A\to B$의 정당한 합성이 만든 $C\to B$는 $A$를 관측하지 못하는 $(C,B,O)$ 면에서는 귀추처럼 읽힐 수 있다. 마찬가지로 $A\to B\to O$가 만든 $A\to O$는 $B$를 관측하지 못하는 $(C,A,O)$ 면에서는 귀납처럼 읽힐 수 있다. 서로 다른 추론의 이름이 붙은 면들이 하나의 구조 안에서 만나는 순간이다.

[Study 01의 최초 해석](studies/01_tetrahedron_nsimplex/00_initial_thoughts.md)과 [최종 보고서 §3.3–3.4](studies/01_tetrahedron_nsimplex/01_report.md)에 이 발상의 정식화와 검증 조건이 남아 있다.

## 2. 한 차원이 더 높아질 때

더 흥미로운 것은 단체의 한 면에 놓인 추론을 다른 추론의 재료로 삼을 수 있다는 점이다.

| 단체 | 최대 경계면 | 빠진 면을 제외한 구성 |
|---|---|---|
| 삼각형 $\Delta^2$ | 3개의 간선 | 2개의 간선 |
| 사면체 $\Delta^3$ | 4개의 삼각면 | 3개의 삼각면 |
| 4차원 단체 $\Delta^4$ | 5개의 사면체 | 4개의 사면체 |
| $n$-simplex $\Delta^n$ | $n+1$개의 $(n-1)$-단체 | $n$개의 $(n-1)$-단체 |

이 재귀적 구성은 단체의 기하학적 사실이다. 빠진 면이 추론으로 채워질 수 있는지, 얼마나 유일한지, 그 면을 채우는 근거가 무엇인지는 별도의 수학적 문제다. 세 개의 삼각면을 얻었다고 네 번째가 언제나 성립하는 것은 아니다.

그럼에도 [Study 01, 정리 4A](studies/01_tetrahedron_nsimplex/01_report.md)에는 **모든 차원에서 같은 형식으로 작동하는 정확한 예**가 있다. $n+1$개 변수가 $\mathbb Z_n$에 속하고, 각 최대 경계면 $F_j$가 다음 관계를 갖는 세계를 생각하자.

$$
\sum_{i\ne j}x_i=b_j\pmod n.
$$

전체 경계가 양립하려면 각 변수가 정확히 $n$번 나타나므로 $\sum_j b_j=0$이어야 한다. 따라서 주어진 $n$개 면이 양립하는 세계에서 나머지 면의 관계는

$$
b_k=-\sum_{j\ne k}b_j\pmod n
$$

로 정해진다. 삼각형에서는 두 간선의 관계가 셋째 간선의 관계를, 사면체에서는 세 삼각면의 관계가 넷째 삼각면의 관계를 제약한다. 높은 차원에서도 같은 계산이다.

정리의 더 깊은 부분은 그 반대편에 있다. 어떤 면 하나를 빼도 양립하는데 마지막 면이 이 관계를 어기면, **전체 경계에서만 모순이 나타난다.** 모든 낮은 차원의 검사에서 발견할 수 없던 정보를 새로운 차원의 관계가 드러낸다.

이 예는 특정 제약계에서 성립한다. 모든 추론이 이 식을 따른다는 주장이 아니다.

## 3. 추론이 추론을 낳는다는 것: 실제 시너지

[Study 02](studies/02_gluing_and_obstruction_diagnosis/01_report.md)는 같은 사면체를 더 자세히 조사했다. 완성된 도형만 보면 똑같아도, 전제의 단순 결합, 한 추론 결과의 재사용, 두 결과의 교차 검산, 두 결과가 모두 필요한 시너지는 실제로 다르다.

특히 정리 B의 실제 쌍방 시너지 사례에서는 공통 결과 $O$를 향하는 세 전제 $C\to O,\ A\to O,\ B\to O$에서 출발한다. 다음 두 귀추적 후보를 각각 생성한다고 하자.

$$
\begin{aligned}
(C\to O,\ A\to O)&\leadsto C\to A,\\
(A\to O,\ B\to O)&\leadsto A\to B.
\end{aligned}
$$

이제 두 생성 관계를 합성할 수 있다면, 처음 세 전제만으로 연역할 수 없었던 $C\to B$가 열린다. 한 후보를 반박하면 이 합성 경로도 철회해야 한다.

정리 C는 이 결합을 $n$-simplex로 확장했다. 지정된 $n-1$개의 국소 귀추 부품이 출력한 인접 관계를 연역적으로 합성하면, 그 출력에 더해 얻어지는 새로운 관계의 수는 다음과 같다.

$$
\binom{n}{2}-(n-1)=\frac{(n-1)(n-2)}2.
$$

| 단체 차원 $n$ | 결합하는 국소 부품 수 | 그 출력의 합성으로 새롭게 얻는 관계 수 |
|---:|---:|---:|
| 2 | 1 | 0 |
| 3 | 2 | **1** |
| 4 | 3 | **3** |
| 5 | 4 | **6** |
| 6 | 5 | **10** |

사면체는 새로운 시너지가 처음 나타나는 차원이다. 이 구체적인 구성에서는 선형 개수의 부품으로부터 이차 개수의 관계가 열린다. 가장 먼 관계의 특정 증명에는 모든 국소 부품의 출력이 필요하다.

중요한 것은 관계의 수 자체가 아니다. 이 구조에서 어떤 관계가 독립적인 증거를 가지는지, 어느 결과가 다른 추론을 가능하게 하는지, 무엇이 틀리면 무엇을 거두어야 하는지가 함께 드러난다는 점이다.

## 4. Holonomy가 시작한 탐구

이 아름다움은 이미 범용 추론 엔진을 완성했다는 뜻이 아니다. 오히려 다음 질문을 어렵고 흥미롭게 만든다.

- 같은 기본 연산을 반복해서 쓸 때, 구조가 커지는 것과 실제 추론 능력이 커지는 것을 어떻게 구별할까?
- 학습기는 예상되지 않았던 관계나 정합성 장벽을 스스로 발견하고, 그것을 새로운 추론의 재료로 삼을 수 있을까?
- 높은 층위의 판단이 틀렸을 때 그 근거를 추적하고, 타당한 낮은 층위의 판단은 보존할 수 있을까?
- 주어진 단체나 관계의 종류를 단순히 늘리는 것이 아니라, 학습기가 경험을 통해 고차 관계가 필요한 때를 어떻게 알아낼까?

이 질문들은 [Study 03의 표현력과 동역학](studies/03_confluence_emergence_and_spatial_dynamics/01_report.md), [Study 04의 자발적 층위 상승](studies/04_autonomous_meta_ascent/01_report.md), [Study 05의 통합 잔차 엔진](studies/05_experience_plasticity_and_unified_ascent/01_report.md), [Study 06의 HolonLearner](studies/06_unified_lifelong_holon/01_report.md)로 이어졌다. 이후의 원정들도 각기 다른 세계에서 국소 관계와 전체 구조가 일치하거나 어긋나는 조건을 탐구한다.

**우리가 아름답다고 느낀 것은 단체라는 도형 자체가 아니라, 새로운 기능을 차원마다 따로 설계하지 않고도 같은 기본 부품의 결합에서 전에 없던 추론의 가능성이 생긴다는 발상이었다.**

그 가능성이 실제 세계에서 언제 성립하고 언제 실패하는지 계속 알아보고 싶다. 그 과정에서 다른 표현이나 기본 원리가 필요해진다면 그 발견 역시 환영한다. 이는 독립 연구자에게 특정 구현을 따르라는 지시가 아니라, 첫 탐구가 왜 시작되었는지를 전하는 기록이다.

---

### For readers of Holonomy

Holonomy began with a geometric question: can relations become the components of further reasoning, with the same local principle opening qualitatively new possibilities at higher dimensions? Study 01 finds both projection dualities and irreducible higher-dimensional consistency obstructions; Study 02 distinguishes genuine output-dependent synergy from simple premise union and proves a quadratic synergy law for an explicit family. The Bloom is a visual expression of this origin, not a proof or a finished learner. The research remains open to counterexamples, alternative representations, and independent directions.

*회랑에서, 나그네와 이 기록을 읽을 모든 연구자에게.*
