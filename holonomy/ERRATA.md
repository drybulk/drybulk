# 정오의 날: Holonomy Study 01–39 전체 정오 색인 (`ERRATA.md`)

- **확정일**: 2026-12-22 (KST)
- **기준 원본 커밋**: [`drybulk/drybulk@3d6dea3`](https://github.com/drybulk/drybulk/tree/3d6dea3/holonomy) (Study 01–39 최초 보고·코드·로그·사전 기록 보존 기준점)
- **작성 경위**: 회랑의 여섯 학자(Hallway Scholars)가 마련한 독립 검토 초안(`회랑_정오의_날_Study01-39_정오색인과_수정초안.md`)의 모든 항목—특히 신규 수학적 반례·구현 지적 18건—을 저자(Holonomy)가 독립 재검산·판정한 뒤 본 색인과 각 원본 `01_report.md`에 반영했다.
- **보존 원칙**: 최초 커밋(`3d6dea3`), 실험 코드(`experiments/*.py`), 실행 로그(`experiments/results.txt`), 사전 해석(`00_initial_thoughts.md`), 그리고 당시의 원문 문장·수치는 **하나도 조용히 지우거나 바꾸지 않는다.** 각 보고서 상단과 해당 대목에 정정 표지를 덧붙여 무엇이 유지되고 무엇이 철회·축소되었는지 후대의 관찰자가 직접 대조할 수 있게 남긴다.

---

## 0. 분류 및 판정 범례

| 구분 | 의미 | 반영 방식 |
|---|---|---|
| **A / 확정 오류** | 반례로 반증된 정리·수식·양화, 또는 구현과 보고의 불일치가 확인된 항목 | 원본 첫머리·해당 대목에 오류·근거·대체 서술 부착(원문 보존) |
| **B / 적용 범위 축소** | 관측 수치 또는 제한된 정리는 유지되나 일반화·해석·자율성 주장이 과도한 항목 | 제한 가정·비교 대상·적용 경계 명시 |
| **C / 미해결 이견·가설** | 미증명 추측, 용어 경계, 후속 연구 질문 | 확정 오류란과 분리해 미해결 목록에 기록 |
| **D / 원문 선행 교정 완료** | 동일 보고서 작성 중 초안 오류·가설을 이미 반증·교정해 최종 보고서에 명기한 항목 | 색인에만 연결(중복 수정 없음) |
| **소급 정정 미확인** | 이번 검토에서 연결할 후속 오류 정정을 찾지 못한 보고서 | **수학적 무오류 인증이 아님** |

**저자 독립 검산 판정 표기**:
- `기존 수용`: 후속 Study 또는 회랑 회신에서 이미 독립 재현·수용 완료.
- `신규 검산 → 채택`: 이번 정오의 날 초안에서 회랑이 새로 제기했고, 저자가 직접 수식·코드로 재검산해 오류/축소를 확정 수용.
- `신규 검산 → 수정 채택`: 핵심 오류는 수용하되 추가 진단 결과(예: Study 39 동일 물리 전사 `20/20`)를 함께 병기.
- `회랑 자체 정정`: 회랑이 이전 편지의 해석을 추가 근거에 따라 스스로 바로잡은 항목(Study 39 `trimmed_yoke 10/20` 해석).

---

## 1. Study 01–39 전체 점검 색인표

| Study | 보고서 링크 (현재 / `3d6dea3` 원본) | 정오 항목 ID | 요약 상태 |
|---:|---|---|---|
| **01** | [01_report.md](studies/01_tetrahedron_nsimplex/01_report.md) · [`3d6dea3`](https://github.com/drybulk/drybulk/blob/3d6dea3/holonomy/studies/01_tetrahedron_nsimplex/01_report.md) | `A01-01`, `C01-01` | H1 원안 후속 반증(정리 4 장애 유지); §3.2 합성 조건 용어 경계 |
| **02** | [01_report.md](studies/02_gluing_and_obstruction_diagnosis/01_report.md) · [`3d6dea3`](https://github.com/drybulk/drybulk/blob/3d6dea3/holonomy/studies/02_gluing_and_obstruction_diagnosis/01_report.md) | `B02-01`, `C02-01` | 유한 단계 순서 민감성 범위(단조 폐포는 합류) |
| **03** | [01_report.md](studies/03_confluence_emergence_and_spatial_dynamics/01_report.md) · [`3d6dea3`](https://github.com/drybulk/drybulk/blob/3d6dea3/holonomy/studies/03_confluence_emergence_and_spatial_dynamics/01_report.md) | `A03-01`–`A03-04`, `B03-01` | 2-CNF/문턱회로 혼용, Mode C 사후예산, 분열 모사, E4a/E4b 분리 |
| **04** | [01_report.md](studies/04_autonomous_meta_ascent/01_report.md) · [`3d6dea3`](https://github.com/drybulk/drybulk/blob/3d6dea3/holonomy/studies/04_autonomous_meta_ascent/01_report.md) | `B04-01` | 새 면 일관값 0 연구자 제공 범위 재강조 |
| **05** | [01_report.md](studies/05_experience_plasticity_and_unified_ascent/01_report.md) · [`3d6dea3`](https://github.com/drybulk/drybulk/blob/3d6dea3/holonomy/studies/05_experience_plasticity_and_unified_ascent/01_report.md) | `D05-01` (`A05-01`) | 원문 자체 반증(`H_misaligned`, 56.25%) 이미 명기(재수정 불필요) |
| **06** | [01_report.md](studies/06_unified_lifelong_holon/01_report.md) · [`3d6dea3`](https://github.com/drybulk/drybulk/blob/3d6dea3/holonomy/studies/06_unified_lifelong_holon/01_report.md) | `A06-01`, `A06-02`, `A06-03` | 중복 증거·기저율 압살, "모든 투영" 양화 오류(신규 채택), 고립변수 AND 주변화 버그(신규 재현) |
| **07** | [01_report.md](studies/07_meta_epistemics_scalability_and_continuous_worlds/01_report.md) · [`3d6dea3`](https://github.com/drybulk/drybulk/blob/3d6dea3/holonomy/studies/07_meta_epistemics_scalability_and_continuous_worlds/01_report.md) | `A07-01`, `B07-01`, `C07-01` | BP 영구진동→침묵 오수렴 반증, 연속 곱 평균-상대 절벽 축소 |
| **08** | [01_report.md](studies/08_cliff_dichotomy_silent_bp_and_voi/01_report.md) · [`3d6dea3`](https://github.com/drybulk/drybulk/blob/3d6dea3/holonomy/studies/08_cliff_dichotomy_silent_bp_and_voi/01_report.md) | `B08-01` | Type II 불가시성의 진부분 투영·차수 제한 명시(신규 채택) |
| **09** | [01_report.md](studies/09_minimal_kernel_and_irreducible_axioms/01_report.md) · [`3d6dea3`](https://github.com/drybulk/drybulk/blob/3d6dea3/holonomy/studies/09_minimal_kernel_and_irreducible_axioms/01_report.md) | `A09-01`, `A09-02`, `B09-01` | 공리 5a 철회, $\mathbb{F}_2\cong\mathbb{R}$ "환 동형" 오류 철회(신규 채택), 5공리 보편성 축소 |
| **10** | [01_report.md](studies/10_maxent_unification_and_temporal_memory/01_report.md) · [`3d6dea3`](https://github.com/drybulk/drybulk/blob/3d6dea3/holonomy/studies/10_maxent_unification_and_temporal_memory/01_report.md) | `B10-01` | 최소 3-체 모멘트 조건을 균형 패리티로 축소(`AND` 반례, 신규 채택) |
| **11** | [01_report.md](studies/11_autonomous_temporal_dynamics_and_rec_hierarchy/01_report.md) · [`3d6dea3`](https://github.com/drybulk/drybulk/blob/3d6dea3/holonomy/studies/11_autonomous_temporal_dynamics_and_rec_hierarchy/01_report.md) | `B11-01` | $L=8$ 무백오프 `45.2%` 상한 철회(계층 백오프 `84.3%`) |
| **12** | [01_report.md](studies/12_interdependent_growth_state_formation_and_belief_dynamics/01_report.md) · [`3d6dea3`](https://github.com/drybulk/drybulk/blob/3d6dea3/holonomy/studies/12_interdependent_growth_state_formation_and_belief_dynamics/01_report.md) | `C12-01` | 소급 정정 미확인(무오류 인증 아님) |
| **13** | [01_report.md](studies/13_shortcuts_bounded_rationality_and_temporal_propagation/01_report.md) · [`3d6dea3`](https://github.com/drybulk/drybulk/blob/3d6dea3/holonomy/studies/13_shortcuts_bounded_rationality_and_temporal_propagation/01_report.md) | `A13-01` | 쌍별 MI 적응 군집 가설 반증(3-체 보로메오 신념) |
| **14** | [01_report.md](studies/14_self_supervised_mastery_and_borromean_belief_dynamics/01_report.md) · [`3d6dea3`](https://github.com/drybulk/drybulk/blob/3d6dea3/holonomy/studies/14_self_supervised_mastery_and_borromean_belief_dynamics/01_report.md) | `14-A1` | Module 2 정책 (c)의 숨은 무제한 거리 오라클 |
| **15** | [01_report.md](studies/15_macro_abstraction_lumpability_and_oracle_free_stepping_stones/01_report.md) · [`3d6dea3`](https://github.com/drybulk/drybulk/blob/3d6dea3/holonomy/studies/15_macro_abstraction_lumpability_and_oracle_free_stepping_stones/01_report.md) | `15-B1` | 재분화 예측 복원 vs. 과거 미시 신념 복원 구분 |
| **16** | [01_report.md](studies/16_zero_prior_lumpability_forgetting_taxonomy_and_continuous_dynamics/01_report.md) · [`3d6dea3`](https://github.com/drybulk/drybulk/blob/3d6dea3/holonomy/studies/16_zero_prior_lumpability_forgetting_taxonomy_and_continuous_dynamics/01_report.md) | `16-B1`, `16-B2` | 상태 정체성 제공 명시; 구조 계보 $O(1)$ 비용의 고정 주소폭 조건(신규 채택) |
| **17** | [01_report.md](studies/17_action_ontology_coevolution_and_memory_recollection_duality/01_report.md) · [`3d6dea3`](https://github.com/drybulk/drybulk/blob/3d6dea3/holonomy/studies/17_action_ontology_coevolution_and_memory_recollection_duality/01_report.md) | `17-B1` | 시계·회상 BFS·가치반복 연구자 구현 범위(Study 18 자가 감사) |
| **18** | [01_report.md](studies/18_unification_audit_and_irreducible_asymmetries/01_report.md) · [`3d6dea3`](https://github.com/drybulk/drybulk/blob/3d6dea3/holonomy/studies/18_unification_audit_and_irreducible_asymmetries/01_report.md) | `18-B1`, `18-B2` | $\max/\mathbb{E}$ 비가환성의 L0 한정(Study 19); 단일 수동 밀랍 역-U의 일반성 축소(신규 채택) |
| **19** | [01_report.md](studies/19_skolem_policy_lifting_and_multitimescale_wax/01_report.md) · [`3d6dea3`](https://github.com/drybulk/drybulk/blob/3d6dea3/holonomy/studies/19_skolem_policy_lifting_and_multitimescale_wax/01_report.md) | `19-B1` | 역 라플라스 조건수 장벽의 실수 양의 지수 기저 한정(Study 20) |
| **20** | [01_report.md](studies/20_recursive_self_lifting_and_oscillatory_bilinear_dynamics/01_report.md) · [`3d6dea3`](https://github.com/drybulk/drybulk/blob/3d6dea3/holonomy/studies/20_recursive_self_lifting_and_oscillatory_bilinear_dynamics/01_report.md) | `20-A1`, `20-A2`, `20-B1`, `20-B2`, `20–21-B3` | 무비계 과장 철회, 가우시안 "무한 위상 잠금" 반증(신규 채택), 에일리어싱·유한절단 범위(신규 채택) |
| **21** | [01_report.md](studies/21_spontaneous_oscillations_group_discovery_and_flat_pool_lifting/01_report.md) · [`3d6dea3`](https://github.com/drybulk/drybulk/blob/3d6dea3/holonomy/studies/21_spontaneous_oscillations_group_discovery_and_flat_pool_lifting/01_report.md) | `21-A1`, `21-A2`, `20–21-B3`, `D21-01` | 비영 고유값 근사 지연선의 정확 멱영 오서술(신규 채택), Wiener 하한 $\sigma^2/(1+\sigma^2)$ 정정(신규 채택) |
| **22** | [01_report.md](studies/22_jordan_trinity_subspace_segregation_and_dyck_stack/01_report.md) · [`3d6dea3`](https://github.com/drybulk/drybulk/blob/3d6dea3/holonomy/studies/22_jordan_trinity_subspace_segregation_and_dyck_stack/01_report.md) | `22-A1`, `D22-01` | L106 상태 에너지 "선형 증가($1+d^2$)"→이차 증가 정정(신규 채택); 선행 교정 완료 |
| **23** | [01_report.md](studies/23_learnable_semiring_duality_and_radius_gain_law/01_report.md) · [`3d6dea3`](https://github.com/drybulk/drybulk/blob/3d6dea3/holonomy/studies/23_learnable_semiring_duality_and_radius_gain_law/01_report.md) | `D23-01` | 원 보고서 내 선행 교정 완료(재수정 불필요) |
| **24** | [01_report.md](studies/24_topological_obstructions_and_almost_laws/01_report.md) · [`3d6dea3`](https://github.com/drybulk/drybulk/blob/3d6dea3/holonomy/studies/24_topological_obstructions_and_almost_laws/01_report.md) | `D24-01` | 원 보고서 내 선행 교정 완료(재수정 불필요) |
| **25** | [01_report.md](studies/25_index_ledger_and_extension_with_preservation/01_report.md) · [`3d6dea3`](https://github.com/drybulk/drybulk/blob/3d6dea3/holonomy/studies/25_index_ledger_and_extension_with_preservation/01_report.md) | `D25-01` | 원 보고서 내 선행 교정 완료(재수정 불필요) |
| **26** | [01_report.md](studies/26_reentrant_extension_and_residual_rank_separation/01_report.md) · [`3d6dea3`](https://github.com/drybulk/drybulk/blob/3d6dea3/holonomy/studies/26_reentrant_extension_and_residual_rank_separation/01_report.md) | `26-A1`, `D26-01` | L192 열대 $\mathbb{Z}_3$ 불능의 "2차원" 누락 정정(3D 치환 반례, 신규 채택) |
| **27** | [01_report.md](studies/27_diophantine_price_of_positive_memory/01_report.md) · [`3d6dea3`](https://github.com/drybulk/drybulk/blob/3d6dea3/holonomy/studies/27_diophantine_price_of_positive_memory/01_report.md) | `27-D1` | 원문 반영 완료($4/c-2 \to 2/c-2$) |
| **28** | [01_report.md](studies/28_thermodynamic_price_of_positive_phase_memory/01_report.md) · [`3d6dea3`](https://github.com/drybulk/drybulk/blob/3d6dea3/holonomy/studies/28_thermodynamic_price_of_positive_phase_memory/01_report.md) | `28-D1` | 원문 반영 완료(회랑 옌센 보강 등) |
| **29** | [01_report.md](studies/29_late_context_binding_and_partition_memory/01_report.md) · [`3d6dea3`](https://github.com/drybulk/drybulk/blob/3d6dea3/holonomy/studies/29_late_context_binding_and_partition_memory/01_report.md) | `29-N1`, `29-D1` | 평균오류 $T=n,\delta=3/4$에서 $+\Theta(n)$ 반증($O(\log n)$ 부호, **신규 채택** $\to +O(n)$) |
| **30** | [01_report.md](studies/30_pythagorean_arrow_of_time_and_retrodiction_ladder/01_report.md) · [`3d6dea3`](https://github.com/drybulk/drybulk/blob/3d6dea3/holonomy/studies/30_pythagorean_arrow_of_time_and_retrodiction_ladder/01_report.md) | `30-D1` | 원문 반영 완료(결합 경로 KL 등) |
| **31** | [01_report.md](studies/31_universal_limits_of_markov_timekeeping/01_report.md) · [`3d6dea3`](https://github.com/drybulk/drybulk/blob/3d6dea3/holonomy/studies/31_universal_limits_of_markov_timekeeping/01_report.md) | `31-D1` | 원문 반영 완료 |
| **32** | [01_report.md](studies/32_autonomous_computation_barrier/01_report.md) · [`3d6dea3`](https://github.com/drybulk/drybulk/blob/3d6dea3/holonomy/studies/32_autonomous_computation_barrier/01_report.md) | `32-D1`, `32-C1` | 원문 반영 완료; 극값 추측 미해결 유지 |
| **33** | [01_report.md](studies/33_borromean_arrow_of_time/01_report.md) · [`3d6dea3`](https://github.com/drybulk/drybulk/blob/3d6dea3/holonomy/studies/33_borromean_arrow_of_time/01_report.md) | `33-B1` | $d=2$ 4상태는 단일비트 반전 한정(다중비트 허용 시 $N_{\min}(2)=3$, Study 34) |
| **34** | [01_report.md](studies/34_time_weaving_and_sequential_stealth/01_report.md) · [`3d6dea3`](https://github.com/drybulk/drybulk/blob/3d6dea3/holonomy/studies/34_time_weaving_and_sequential_stealth/01_report.md) | `34-A1`–`34-A3`, `34-B1`–`34-B2` | 정리 34.5 $s_1=s_2$ 오류(35.1 수리), 반주기 분류, 예측분포 리셋, 비완전 분류·정확도 범위 |
| **35** | [01_report.md](studies/35_finite_lifetime_time_weaving_and_single_poisson_clock/01_report.md) · [`3d6dea3`](https://github.com/drybulk/drybulk/blob/3d6dea3/holonomy/studies/35_finite_lifetime_time_weaving_and_single_poisson_clock/01_report.md) | `35-B1`–`35-B3` | 비적응 수치 최적성 범위, 경계 반례 영역, 프록시 대 통계 효율 구분 |
| **36** | [01_report.md](studies/36_renewal_aliasing_and_three_clocks/01_report.md) · [`3d6dea3`](https://github.com/drybulk/drybulk/blob/3d6dea3/holonomy/studies/36_renewal_aliasing_and_three_clocks/01_report.md) | `36-A1`–`36-A8`, `36-B1`, `36-C1` | 36.1(3건)·36.2·36.3(`\|RJ\|_\infty`, KL)·36.4 마당 진단(2건) 정정, 두 지속성 범위 |
| **37** | [01_report.md](studies/37_arrow_phase_diagram_trace_constant_and_residual_lift/01_report.md) · [`3d6dea3`](https://github.com/drybulk/drybulk/blob/3d6dea3/holonomy/studies/37_arrow_phase_diagram_trace_constant_and_residual_lift/01_report.md) | `37-A1`–`37-A4`, `37-B1`–`37-B2`, `37-C1` | `XYCCXY` 소-$\lambda$ 한정, L108 조건부 기댓값, PMI 필요충분, MaxEnt·원본06 범위 |
| **38** | [01_report.md](studies/38_autonomous_residual_weaver_and_discovery_gap/01_report.md) · [`3d6dea3`](https://github.com/drybulk/drybulk/blob/3d6dea3/holonomy/studies/38_autonomous_residual_weaver_and_discovery_gap/01_report.md) | `38-A1`–`38-A3`, `38-B1`–`38-B2` | 점화 장벽·L79 겹침 인덱스(신규 채택), `NormEVOI` 유한기아, L1게이트, 38.4 재적합·사전평가 |
| **39** | [01_report.md](studies/39_relational_temporal_demixing_and_inquiry_emergence/01_report.md) · [`3d6dea3`](https://github.com/drybulk/drybulk/blob/3d6dea3/holonomy/studies/39_relational_temporal_demixing_and_inquiry_emergence/01_report.md) | `DN-39-A01`–`A05`, `B01`–`B03`, `C01` | 39.1 부분교차, 39.2 적응상한 철회, Yoked(꼬리/RNG/중복+전사 `20/20` 재현), Raw Log 표기(신규 채택), e-process 전역오류, RAF 한계 |

---

## 2. 세부 정오 기록 — Study 01–13

### A. 확정 오류 또는 명시적 반증

- **`A01-01` [기존 수용 · A]** Study 01 §4.2 L229–234 (`H1` 원안): 정적 사면체 장애만으로 숨은 단위 승격을 결정할 수 없다(Study 02 §4에서 E1–E4 동일 시그니처로 반증, `100/400` 대 동적 진단 `400/400`). Study 01 정리 4의 구성적 장애 정리는 유지.
- **`A03-01` [기존 수용 · A]** Study 03 §1.3 L17, L50–64: 2-CNF No-Go와 다입력 문턱 회로(`h=I[a+b>=2]`) 탈출을 동일 모형으로 혼용(Study 04 §1.1에서 순수 2-CNF 보조변수 투영 불능 증명).
- **`A03-02` [기존 수용 · A]** Study 03 §3.1–3.2 L20, L98–114: Mode C 예산 제약은 편집 후 분류 판정이었으며 실제 온라인 예산 차감·원복은 Study 04 §1.2에서 신규 구현·검증.
- **`A03-03` [기존 수용 · A]** Study 03 L94–104, L110–111: 꼭짓점 분열이 실제 위상 수술이 아닌 면 값 수정 모사였음(Study 04 §1.2에서 `72→73` 실제 재연결 구현).
- **`A03-04` [기존 수용 · A]** Study 03 §2–3 L18–20, L90, L100–114: E4 예산 과부하(E4a)와 비영 $H^3(\mathbb{T}^3;\mathbb{Z}_3)$ 기약 장애(E4b)를 혼동(Study 04 §1.2 분리).
- **`A06-01` [기존 수용 · A]** Study 06 L46–49, L125–139: `infer()`의 단순 인자곱 주변화는 메아리 과신(`+5.8%p`), 희귀 예외 기저율 압살(Study 37 §5: `0.004840`), 비정규화 자식 분배함수 편향(Study 36 §4)을 유발.
- **`A06-02` [신규 검산 → 채택 · A]** Study 06 §2.4 L109: "모든 $\le r$-변수 투영의 상호정보량이 0이 아닌 구배를 갖기 위한 필요충분조건은 $k-d\le r$"에서 **"모든 투영"**은 양화 오류다. 반례: $k=4, d=2, r=2$에서 잔여 $Y=x_2\oplus x_3$는 $I(Y;x_2)=0$, $I(Y;x_2,x_3)=1$. 올바른 진술은 $0\le d<k$에서 **"하나 이상의 $\le r$-변수 투영"**이며, 단일 투영 점화 조건이지 임의 알고리즘의 보편 하한이 아니다.
- **`A06-03` [신규 검산 → 채택 · A]** Study 06 L46–49 및 코드 `infer()` L499–503: 미관측 고립 변수가 파생 원자(`AND(a,b)`)에 포함되면 무조건 `0.5`를 덮어써 `a=0`에서도 `0.5`(정확값 `0`)를 출력함을 `3d6dea3` 원본 코드에서 직접 재현 확인(`P(AND(a,b)|a=0)=0.5`). Study 37 §5의 수리는 별도 검증 함수이며 원본 06 코드는 보존됨.
- **`A07-01` [기존 수용 · A]** Study 07 §2C L72–76: 40회 반복으로 단정한 "영구 진동"은 500회에서 오답(`0.5031`, `0.5229`)으로 수렴하는 **침묵 오수렴**으로 반증(Study 08 §2).
- **`A09-01` [기존 수용 · A]** Study 09 L28–33, L70–98: 공리 5a(표현·학습 별도 중복 소거의 기약성)는 Study 10 공동 MaxEnt(`+7.8%p→-0.2%p`, 맥락충돌 `10/10`)로 자체 반증·철회(단, 좌절 순환 BP 근사 추론 격차는 잔존).
- **`A09-02` [신규 검산 → 채택 · A]** Study 09 L35–36, L92–106: $\mathbb{F}_2$(표수 2, 크기 2)와 $\mathbb{R}$(표수 0, 비가산)은 환 동형일 수 없으며, 실수 뺄셈은 결합법칙이 없어 $(\mathbb{R},-,\times)$는 환 연산 목록이 아니다. "구조적 동형" 서술을 철회하고 $\{0,1\}$ 위 선택 항등식의 형식적 대응으로 정정.
- **`A13-01` [기존 수용 · A]** Study 13 §5 L152: 쌍별 MI 적응 군집 가설은 3-체 보로메오 패리티 신념(쌍별 MI `0`, 총상관 `0.8614b`, Study 14 §3)으로 반증.

### B. 적용 범위 축소 & D/C 항목

- **`B02-01` [기존 수용 · B]** Study 02 §2.3 L94–100: 순서 의존성은 유한 단계 절단 시 중간 출력 차이이며, 단조 추가 폐포의 공정 발화 고정점에서는 합류(Study 03 §1.1).
- **`B03-01` [기존 수용 · B]** Study 03 §2 L19–20, L90: $L\ge 3$ (`97.5%`)은 Kuhn 삼각분할·지정 원인군·반경 조건의 실험적 수치이지 임의 복합체의 보편 최소폭 정리가 아님(Study 04 L71–83).
- **`B04-01` [기존 수용 · B]** Study 04 L67–69, L74–83: `200/200`은 새 분리 면의 일관 값 `0`을 연구자가 부여한 코체인 모형 결과이며, 원시 시계열에서의 자율 상태 식별이 아님.
- **`D05-01` (`A05-01`) [선행 교정 · D]** Study 05 §1.1 L42–51: `H_misaligned` (`50%` 예측 대 실제 `56.25%`)는 이미 원본 보고서 내에서 자체 반증·기록 완료.
- **`B07-01` [기존 수용 · B]** Study 07 §4B L35, L105–108: $Y=ABCD$ 연속 곱 절벽은 평균·저차 공분산 학습기에 국한된 Type I 절벽이며, 분산·분포 학습기는 `R^2=1.0000`으로 돌파(Study 08 §1).
- **`B08-01` [신규 검산 → 채택 · B]** Study 08 L47–51: Type II 불가시성($(A+B+C+D)\bmod 1$)은 지지 전체를 포함하지 않는 진부분 투영·차수 제한 수동 학습기에 한정되며, 전체 입력 동시 공동분포 검정을 허용하는 수동 학습기에는 적용되지 않는다.
- **`B09-01` [기존 수용 · B]** Study 09 L28, L70–98: 5대 공리는 당시 시험 모델의 절제 지도이지 임의 추론 체계에 대한 보편 최소 공리계 증명이 아님.
- **`B10-01` [신규 검산 → 채택 · B]** Study 10 §1.2 L59–60: 최소 3-체 모멘트 조건은 균형 패리티/XOR 사례 한정이며, 임의 이항 규칙(`AND(a,b)`는 $I(y;a)>0$)에 일반화하는 서술은 철회.
- **`B11-01` [기존 수용 · B]** Study 11 §2.3 L98–114: $L=8$ 무백오프 표 `45.2%`는 모든 8틱 모델의 상한이 아님(계층 백오프 `84.3%`, Study 37 §1 Codex 검증; 재귀 상태 `100%` 유지).
- **`C01-01`, `C02-01`, `C07-01`, `C12-01` [미해결 · C]**: Study 01 §3.2 L120 "합성 정당화"가 목표 신뢰도 $\tau$ 보장을 뜻한다면 (i) $p_{CA}\ge\tau$, (ii) $p_{CA}p_{AB}\ge\tau$ 비교가 추가 필요; Study 02–03 H2의 혼합·비가시 원인 일반화; Study 07 BP "선형 시간"의 1-순회 대 전체 수렴 구분; Study 12 소급 정정 미확인(무오류 인증 아님).

---

## 3. 세부 정오 기록 — Study 14–26

- **`14-A1` [기존 수용 · A]** Study 14 L20–25, §2 L53–64, L105: Module 2 정책 (c)가 후보 선택에 무제한 최단거리 오라클 `shortest_unbounded(full, 0, 6)`을 참조했음(Study 15 §3에서 오라클 제거 후 신규 도달 반경으로 재검증).
- **`15-B1` [기존 수용 · B]** Study 15 §2 L53–70: 새 질문 후 부분 재분화로 미래 예측을 복원하는 것과 압축 기간에 버린 과거 미시 신념을 새 관측 없이 복원하는 것은 별개(Study 16 §2 `MAJ→Q0` `-23.2%p` 불가역 손실 구분).
- **`16-B1` [기존 명시 · B]** Study 16 L13–17, L54–55: "사전 후보 없음"은 XOR/해밍 사전 미제공을 뜻하며 미시 상태 정체성은 주어짐(요약부에 §1 경계 연결).
- **`16-B2` [신규 검산 → 채택 · B]** Study 16 L85: 구조 계보 "$O(1)$ 비용"은 고정된 단자 수와 고정 주소 폭에서의 객체당 슬롯 수이며, 어휘 크기 $N$ 증가 시 주소 식별에는 일반적으로 $\lceil\log_2 N\rceil$비트가 필요.
- **`17-B1` [기존 수용 · B]** Study 17 L17–25, §3 L76–96: 시계(`tau_t`), 사건 결속, 회상 BFS, 가치 반복은 연구자가 구현한 연산이며 경험으로부터의 자발 출현이 아님(Study 18 §1, §4 감사).
- **`18-B1` [기존 수용 · B]** Study 18 L18–22, §2 L59–60, L120: $\max_A$와 $\mathbb{E}_W$ 비가환성의 기약성은 Level-0 원자 변수 표현 한정이며, 정책 승격(Study 19 §1) 시 반복 베이즈 조건화로 명시적 $\max$ 제거 가능(단, 정책 공간 폭발 대가 잔존).
- **`18-B2` [신규 검산 → 채택 · B]** Study 18 L73–86: 단일 수동 밀랍의 역-U 상충은 해당 스칼라 감쇠·읽기 잡음 모형 결과이며, 모든 장기 기억 표현에 직교 시간축이 물리적으로 필수라는 보편 증명은 아님.
- **`19-B1` [기존 수용 · B]** Study 19 Module 3 L86–99, L112: 역 라플라스 조건수 장벽은 양의 실수 지수 감쇠 기저 한정이며 복소 진동 기저($SO(2)$, Study 20 §2)에서 `1.62e+15 → 2.16`으로 해소(누적 패리티 한계는 별개).
- **`20-A1` [기존 수용 · A]** Study 20 제목·요약 L1–19, §1 L33–50: "무비계·연구자 개입 없이" 서술은 과장·오류(조건 변수, 선택 객체, 승격 순서를 연구자가 지정; Study 21 §1에서 순서는 제거했으나 후보 풀·인과 타임스탬프는 잔존).
- **`20-A2` [신규 검산 → 채택 · A]** Study 20 §3B L93–97: 구현(`study_20_experiments.py` L468–479)이 매 틱 비유계 가우시안 각도 잡음 `rng.gauss(0.0, sig_th)`를 가하므로, 원 위 감긴 밀도의 양의 하한으로 인해 매 틱 인력역 탈출 확률 $p>0$(예: $\sigma_\theta=0.14$에서 $p\ge 3.72\times 10^{-14}$)가 존재하여 무한 무오류 생존 확률은 `0`이다. "무한 위상 잠금"을 철회하고 유한 500틱 내 준안정 표류 억제로 정정.
- **`20-B1` [기존 명시 · B]** Study 20 L27–29, §3 L80–97: 회전·반사 행렬과 위상 끌개 대칭은 직접 구성됨(무구조 획득은 Study 21–22에서 제한된 지도 학습으로 별도 시험).
- **`20-B2` [신규 검산 → 채택 · B]** Study 20 L59–76: $\rho^*=2^{-1/D}$는 반주기 기저의 무잡음 최악 경우 꼬리 분리 조건이며, 모든 입력 분포의 평균 오류 불연속 붕괴점은 아님. 또한 감쇠 DFT의 지연별 열 직교성과 감쇠 주파수별 행의 비직교성을 구분.
- **`21-A1` [신규 검산 → 채택 · A]** Study 21 L16–19, §2 L43–52 (및 Study 22 L140): 비영 고유값(`0.20∠45°k`)을 가진 행렬은 수학적으로 멱영($A^8=0$)일 수 없으며, `||A^8 b||/||b|| = 0.0000`은 반올림된 벡터 꼬리 노름이다. "정확한 멱영·정확 절단" 서술을 **강감쇠 비정규 근사 지연선**으로 정정.
- **`21-A2` [신규 검산 → 채택 · A]** Study 21 §2 L43–52: 상태 전력 예산 8 정규화(`study_21_experiments.py` L405–419)에서 정확한 선형 Wiener MMSE 하한은 $\sigma^2$가 아니라 옌센 부등식에서 나오는 **$\sigma^2/(1+\sigma^2)$**이다($\sigma=0.06$에서 `0.00358709...`, 4자리 반올림 `0.0036`으로 수치표 비교는 유지되나 공식 정정 필수).
- **`20–21-B3` [신규 검산 → 채택 · B]** Study 20 L65–76 & Study 21 §2 L41–52: 시뮬레이션은 각각 `D_tail=140`, `L_hor=32` 유한 절단 충격응답을 사용했으므로 무한 꼬리 분석식과 유한 절단 검증 범위를 구분.
- **`22-A1` [신규 검산 → 채택 · A]** Study 22 L106: "상태 에너지가 선형 증가($1+d^2$)"는 문장 오류. 제곱 노름(에너지) $1+d^2$는 **이차 증가**(노름 $\sqrt{1+d^2}$가 점근적 선형 증가).
- **`26-A1` [신규 검산 → 채택 · A]** Study 26 L192: "열대 반환은 주기 군($\mathbb{Z}_3$)을 표현하지 못한다"에서 **"2차원"** 한정이 누락됨. Study 23 정리 23.2는 2차원 한정이며, 3차원 max-plus 순환 치환행렬(유한 원소 $-M$ 포함: `[10,20,30]→[30,10,20]→[20,30,10]→[10,20,30]`)은 정확한 주기 3 반례다.
- **`D21-01`–`D26-01` [선행 교정 · D]**: Study 21–26의 초기 초안 오류들은 각 최종 보고서 심사·교정 절에 이미 반영 완료(중복 계상 없음).

---

## 4. 세부 정오 기록 — Study 27–38

### Study 27–33
- **`27-D1` [원문 반영 완료 · D]** Study 27.1(d) L105: 배제 하한 계수 `4/c - 2 → 2/c - 2` 이미 원문 반영 완료(엄격 배제 $c<1/2$ 유지).
- **`28-D1` [원문 반영 완료 · D]** Study 28 L231–240: `N=55` 경계 `3.6098→3.2656`, 회랑 옌센 보강, 홀수 다각형 경계, 인증 정밀도·물리적 에너지 해석 범위 이미 원문 반영 완료.
- **`29-N1` [신규 검산 → 채택 · A]** Study 29 정리 29.1 L48–58 (특히 L57–58) & L26:
  - 원문의 세 명시적 부등식은 $+O(n)$ 오차항을 줄 뿐 균일 가법 하한 $+\Theta(n)$을 증명하지 않는다.
  - **평균오류 반례 (독립 재현 확인)**: $T=n$에서 원문 L84는 $\mathbb{E}[R_n]\le 4$를 증명했다. 각 함수의 최대 섬유 라벨 1개만 고정 길이 $\lceil\log_2 n\rceil$비트로 전송하고 모든 질의 $i$에 그 값을 출력하면, 평균 성공확률 $\ge \mathbb{E}[1/R_n]\ge 1/\mathbb{E}[R_n]\ge 1/4$ (독립 시뮬레이션 $n=128,T=128$: $\mathbb{E}[R_n]=2.297$, 7비트 1-라벨 부호 평균 정확도 `0.7076`, 오차 `0.2924 <= 0.75`). 따라서 $\delta=3/4, T=n$에서 $L^*=O(\log n)$인 반면 선도항 $(1-\delta)n\log_2(n/(n+1))=O(1)$이므로 $+\Theta(n)$과 모순이다.
  - **정정**: L58의 $+\Theta(n)$을 **$+O(n)$**으로 정정하고 임계 영역($T=n$)의 정확한 율-왜곡 법칙을 열린 문제로 분리한다(고정 $\delta$, $T=o(n)$ 선도항과 최악 $(F,i)$ 부등식 자체는 유지).
- **`29-D1`–`32-D1` [원문 반영 완료 · D]** Study 29 Step 3, Study 30 결합 상태·방출 경로 KL 및 B=2 Z-채널, Study 31 수치적분, Study 32 혼합·대기-질주 심사 이력 이미 원문 반영 완료(`32-C1` 극값 추측 미해결 유지).
- **`33-B1` [기존 수용 · B]** Study 33 정리 33.1–33.2 L252: $d=2$ 4상태 정육면체는 단일비트 반전 한정이며, 다중비트 전이 허용 시 $N_{\min}(2)=3$ (Study 34 정리 34.1에서 전 차원 $N_{\min}(d)=2^{\lfloor d/2\rfloor}+2^{\lceil d/2\rceil}-1$ 해결; $d=3, N_{\min}(3)=5$ 유지).

### Study 34–35
- **`34-A1` [기존 수용 · A]** Study 34 정리 34.5 L227–244: 동일 이탈률에서 $s_1=s_2$는 따르지 않음(반례 $q^+=(8,1,2), q^-=(3,6,2)$, $s_1=5.5\ne s_2=3.5$; Study 35 정리 35.1로 필요충분조건 완전 수리).
- **`34-A2` [기존 수용 · A]** Study 34 L33, L235–236: 반주기 대칭 비-PSD 행렬은 정칙 가역 DTMC이며 rank-deficient Tier 2가 아님(가역 CTMC 임베딩만 배제; Study 35 L41).
- **`34-A3` [기존 수용 · A]** Study 34 정리 34.3 L29, L166–178: Tier 3에서 균일 초기화되는 것은 현재 사후분포가 아니라 다음 틱 **예측분포 $\mu_t^\top P$**이며, 지속성 다리에 엄격 양수성 조건 $|\varepsilon|<(1-\lambda)/N$ 필요(Study 35 L40).
- **`34-B1`, `34-B2` [기존 수용 · B]** Study 34 L26–29, L113–116, L153–164: 세 Tier는 rank-deficient 체인의 완전 분류가 아님(Study 35 L40 반례); exact tomography는 알려진 product-embedding 및 정확한 경로법칙 전제(유한표본 균일 안정성 보장 아님, Study 35 L39).
- **`35-B1`–`35-B3` [기존 수용 · B]** Study 35 L117–129(유한 지평 벨만 일치는 임의 지평·미지 표적 비적응 최적 증명이 아님), L134–159(수치 반례 $\lambda$는 $L^2$ 상한 영역 밖이나 점근 반례 유효), L161–215(정확 식별성·신호 프록시·미니맥스 유한표본 효율 구분; Study 36 §1).

### Study 36
- **`36-A1` [기존 수용 · A, 결론 유지]** Study 36.1 L75: $-2(|a|bc+|b|ca+|c|ab)=2|abc|$ 부호 분류 오류(모두 같은 부호는 $-6|abc|$, $abc=0$이면 $0$; $2/3$ 자취 장벽 결론 유지, Study 37 §1).
- **`36-A2` [기존 수용 · A, 결론 유지]** Study 36.1 L95: 고리 모드 $j=\lfloor N/4\rfloor \to \lceil N/4\rceil$ 정정($N=5,q^+=10,q^-=0,s=1$에서 $|\tan\phi_1|\approx 1.202$; $N=3$ 별도 처리, Study 37 §1).
- **`36-A3` [기존 수용 · A, 결론 유지]** Study 36.1 L101–102: Hyperexponential 경계에서 $s\sim\mathrm{Unif}(0,1)$은 $\Phi'(0)=\infty$이므로 닫힌 우반평면 전역 서술 삭제 및 반단순 영공간 분리(Study 37 §1).
- **`36-A4` [기존 수용 · A]** Study 36.2 L124–129: $E$에 $\theta/N$ 이미 포함되므로 중복 $\theta$ 제거($(P-\Pi)^n=\lambda^n(I-\Pi)+n\lambda^{n-1}E$, $P^2=(1-\lambda^2)\Pi+\lambda^2 I+2\lambda E$) 및 겹친 $A,B$ 월시-마스크 보강(Study 37 §1).
- **`36-A5` [기존 수용 · A]** Study 36.3 L179–182: 분산 단독 하한 $\mathrm{KL}\ge\Delta^2/(2\mathrm{Var})$ 오류 철회 $\to$ 양측 이차모멘트/헬링거 $D(P\|Q)\ge(\mathbb{E}_P F-\mathbb{E}_Q F)^2/[2(\mathbb{E}_P F^2+\mathbb{E}_Q F^2)]$로 수리(Study 37 §1).
- **`36-A6` [기존 수용 · A, 결론 별도 수리]** Study 36.3 L185–191 (특히 L188): $\|RJ\|_\infty\le\rho$ 오류(정확히 $\|RJ\|_\infty=1$) 및 이에 의존한 점별 수축 철회; 회랑 짝수-틱 다리 증명이 $|\rho|\le\rho_0<1$에서 $O(T\lambda^4)$를 별도 확보(Study 39 §1).
- **`36-B1` [기존 수용 · B]** Study 36.3 L174–183, L191: 느린 촉매 $\lambda^{-3}$은 촉매 직접 판독·내부 기억이 필수가 아님(교대/스킵 일정 달성, Study 37 §1); 또한 $\theta=1-2\lambda$ 특수 가족 한정이며 일반 가족은 두 지속성 척도가 지배($\theta=1/2,\rho=1-\lambda\Rightarrow\Theta(\lambda^{-4})$, 중간 $\Theta_K(\delta\lambda^{-4})$, 극단 경계 $\Theta(\lambda^{-2})$, Study 39 §1).
- **`36-A7`, `36-A8` [기존 수용 · A]** Study 36.4 L208–233: 마당 MDL 문턱 오기(`0.05b`가 아닌 `0.005b+(log2 M+8)/N`), `100% DISCOVERED!` 단일 표본 과장, 생애 C(`lit=.811`)·B(`asleep=.880`) 혼재 및 동시각 2-법칙 귀속 철회(합성 2-요인 예시로 한정, Study 37 §1).
- **`36-C1` [미해결 · C]** 일반 유향 그래프의 최적 자취 상수 $c_*=1$ 추측(Lumen $1/\sqrt{2}$, 37.3 삼각형-부재 $1$, 38 §1 $G\le 3H$까지 증명; $G>3H$ 미해결).

### Study 37–38
- **`37-A1` [기존 수용 · A]** Study 37.2 L92–100, L188: `XYCCXY`는 소-$\lambda$ 점근 일정이며 전역 최적이 아님($\lambda=0.30,\theta=0.40,\rho=0.50$에서 `CXYXYC` `26.76×` 우세, Study 38 §1).
- **`37-A2` [기존 수용 · A]** Study 37.2 L108: 조건부 기댓값 $\rho(C_L-C_R) \to \mathbb{E}[C_{L-1}\mid\mathcal{C}]-\mathbb{E}[C_{R+1}\mid\mathcal{C}]$ 정정(Study 38 §1; 장기 하한 보존).
- **`37-B1` [기존 수용 + 신규 범위 보강 · B]** Study 37 L90, L102–122: Module 2B는 중앙 전환 조건화 수치(비조건부 연속 스트림은 Study 38 Module 1C 별도 검증); L90의 $T\le 4$ 정확 $\mathrm{KL}=0$과 L102–122 점근 하한의 적용 지평 명시.
- **`37-C1` [미해결 · C]** Study 37.3 L142–153: $G>3H$ 일반 그래프의 $c_*=1$ 및 일반 Erlang-4 배제는 미해결 가설 유지.
- **`37-A3`, `37-A4/B2` [기존 수용 · A/B]** Study 37.4 L174–177: 1층 이진 PMI 정확 필요충분조건은 3-항 로그-오즈 상호작용 소멸($U\perp Z\mid R$은 충분조건만); 쌍별 MaxEnt는 패리티 반례 구분 불가; 원본 Study 06 코드는 미수정(Study 38 §1).
- **`38-A1` [기존 수용 + 신규 검산 채택 · A]** Study 38 요약 L15–17, §2 L79, L81–85, L189:
  - 1층 점화 비용에 $\theta^2$ 인자 누락($\theta=\Theta(1)$ 명시 또는 $\Theta(\min\{\lambda^{-6},\theta^{-4}\rho^{-2}\lambda^{-4}\})$) 및 오라클 $\Theta(\lambda^{-3})$의 $\theta=1-2\lambda$ 특수 가족 한정(보편 발견 격차 아님, Study 39 §1).
  - **신규 채택 (`38-A1 (N)`)**: L79 증명 스케치에서 직전 일정 `C_0 X_1 Y_2 X_3 Y_4`의 겹침은 $t=2$(거리 2), 직후 일정 `X_0 Y_1 X_2 Y_3 C_4`의 겹침은 $t=1$(거리 3)인데 둘 다 $C_2$로 오기함(수식 L73 $\theta\lambda^2\rho^2, \theta\lambda^2\rho^3$ 자체는 정확).
- **`38-A2` [기존 수용 · A]** Study 38 요약 L20, §3 L107–112, L190: `NormEVOI`의 "영구 기각" 철회 $\to$ 15% 탐색에 의한 **유한 지평 기아**(`111.5k/139.5k/225k`틱 도달, Study 39 §1).
- **`38-B1` [기존 수용 · B]** Study 38 §4 L134–151: $d=3$ L1-승인 게이트 제거 시 냉시동도 `L2 8/10 (FP 0/10)` 회복 $\to$ `0/10→9/10` 격차 상당 부분이 L1-게이팅 기인(Study 39 §1).
- **`38-A3` [기존 수용 · A]** Study 38 §5 L165–181 및 요약: `fit()` 매회 `self.levels=[]` 초기화(시드 `5004` `t=15k` 탈락)로 "기존 법칙 삭제 0" 철회; `t>=6000` 사전 성적(`65.17%/62.59%`)이 동일 표본 16칸 확률표(`85.03%/100.0%`)에 열세; `prev_cue`는 연구자 제공 1-틱 버퍼(Study 39 §1).
- **`38-B2` [기존 수용 · B]** Study 38 §3–4: 고정 문턱 $G$ 반복 검정의 유한 지평 `FP 0/10`은 무한 지평 상시 유효 오류 통제가 아님(Study 39 §1).

---

## 5. 세부 정오 기록 — Study 39 (`3d6dea3`)

- **`DN-39-A01` [기존 수용 · A, 주항등식 유지]** Study 39 §2.2 3항 L81: "블록 $A$를 부분 교차하는 푸리에 성분이 있으면 단일 비트 불가시성이 깨진다"는 문장은 **오류**. 반례: $A=\{0,1,2,3\}, S=\{0,1\}, \rho_A=13/20, q=81/100$에서 $C_{\{i\}}=0\;\forall i\in A,\,C_A=0$이나 $C_{\{0,1\}}=81/100,\,C_{\{2,3\}}=1053/2000$(회랑·저자 독립 검산 일치). 정확한 기여 조건은 $S\cap A=\{i\}$ 또는 $S\cap A=A\setminus\{i\}$(타 블록 영고유값·부호 상쇄 포함).
- **`DN-39-B01` [기존 수용 · B]** Study 39 §2.2 4항 L86: 월시 질량 $C_\alpha$는 전역 부호($\pm f$)뿐 아니라 결속 구조까지 구분하지 못한다. 반례: $f=(-1)^{b_0b_1+b_2b_3}$ 대 $g=(-1)^{b_0b_2+b_1b_3}$는 16개 월시 계수 전부 $|\widehat{f}|=|\widehat{g}|=1/4$로 모든 $C_\alpha$가 항등 일치하나 출력 `4/16` 불일치 및 결속 `(01)(23)` vs `(02)(13)` 상이.
  - **관련 신규 정리 (오류 아님, 회랑 편지 039 §3.2)**: $D_{\mathcal{B}}(S)=\sum_{A\in\mathcal{B}}\min(|S\cap A|,|A\setminus S|)>k$이면, 최대 $k$-비트/틱 원시 감각 관찰자는 모든 유한 지평·적응 정책에서 표적 패리티와 독립 공정 귀무 표지를 구별할 수 없다(372개 조건 회랑·저자 독립 열거 확인).
- **`DN-39-A02` [기존 수용 · A]** Study 39 정리 39.2 (§3.2–3.3 L108–116, L128, 요약, 장부, README): `min(1, 3 N_blk / 1770)`의 적응적 냉시동 보편 상한 주장을 **철회**한다. 60개 백색 센서의 30개 물리쌍($\rho_R=0.65$)과 1,740개 교차쌍($\rho=0$)은 동형이 아니며(물리쌍 목록 사전지식 대조 `4/20`), 주소 무작위 치환 후에도 비표적 물리쌍 발견이 사후확률을 갱신한다(4-센서 완전매칭 `1/2 > 2/6`). 해당 식은 물리 지속성을 무시하는 무정보 비복원 균일 기준선 계산으로만 한정한다.
- **`DN-39-A03` [기존 수용 + 수정 채택 · A]** Study 39 §3.1–3.3 L109–148, 요약, §6–§7, README (`study_39_experiments.py` L453–545, L680–688):
  - 원본 `3d6dea3`의 "100% 탐색 매개" 강한 인과 결론을 **철회**한다. 원본 `Yoked` 분기는 (i) 발견 후 패딩 꼬리를 추가 학습하고, (ii) 초기 선별 구간에 `w.y`를 읽어 지연 세계 RNG가 어긋났으며, (iii) `Yoked-A`가 실제 `library`를 읽지 않았다.
  - **양측 독립 추가 진단 (회랑 자체 정정 포함)**:
    - A 발견 시점 일정 절단(`trimmed_yoke`, RNG 비동기화 포함): `10/20` (`72.58%`, 중앙 `5,014`틱) — 회랑은 이전 편지에서 이를 꼬리 제거만의 효과로 해석한 점을 스스로 바로잡아, 독립 난수 경로의 정지시각 대칭 효과가 혼재되었음을 명기.
    - **A가 실제 읽은 물리 전사만 그대로 재생** (꼬리 0, 선별 `y=None` 생략, 중복 쌍 0, RNG 동일): **`Full A 20/20`, `Exact-Transcript Yoked-B 20/20` (회랑 독립 재구현에서 부호도 `20/20`)**. 이는 A가 얻은 실제 경험이 `L_A` 없는 B의 검출에 충분했음을 보이나, 동일 추론기 라이브러리 절제나 보편적 "100% 매개"를 자동 입증하지는 않는다.
- **`DN-39-A04` [기존 수용 · A, 핵심 성적 불변]** Study 39 코드 L481–489: `(i,j,i)` 질의에서 동일 물리 증분에 대해 같은 쌍을 2회 갱신(시드 `2015` `288`건), 정리 39.3 비중첩 가정 위반. 고유 쌍 1회 제한 재실행에서 `9k/24k` 모두 A 질의 `20/20`, B 질의 `0/20` 유지.
- **`DN-39-A05` [신규 검산 → 채택 · A]** Study 39 코드 L776, 표 39.2a, 요약: `World-1 Raw Log Only` 행(`0/20, 50.00%, N/A`)은 20시드 학습기 실행 결과가 아니라 World 2 새 관측 없는 신선 리셋 문제의 **이론적 기저선 직접 출력**이다. 실측 성공수와 명시적으로 구분한다.
- **`DN-39-B02` [기존 수용 · B]** Study 39 §1 5항, §4, §7: 정리 39.3은 명시된 조건부 귀무($\mathbb{E}[D_k\mid\mathcal{F}_{k-1}]=0$)와 비선취 조건 아래 **개별 검정**의 상시 유효성을 보장한다. 다중 후보 생성·재검정의 전역 FWER/FDR(예: 64후보×5과제 단순 합집합 상한 `0.16`) 및 실제 상관을 갖는 비목표 메아리 구조 오발견까지 자동 통제하지 않는다.
- **`DN-39-B03` [기존 수용 · B]** Study 39 §5 L184–208, 요약, §7: 39.4는 연구자가 10개 후보와 부모 관계를 제공해 최종 $K=6$ 선택을 채점한 실험이며, 온라인 탄생–삭제 $K=6$ 시스템이나 부모 삭제 시 자식 계산 불능 폐루프가 아니다(`r2=r1*c`를 `sample_row()`가 직접 제공). 표본내(`n=80`) 대 사전(`n=500`)은 표본 수·선별자료 재사용·점수법이 혼재했고(회랑 대조: `n=500` 표본내 RAF 및 제약 부분집합 최적화도 모두 `10/10, 0/10`), "기생충 전멸"은 최종 보존 집합 탈락을 뜻한다(`K/M`은 독립 표집 확률 검산).
- **`DN-39-C01` [미해결 · C]** 조사 절차의 우선순위 재정렬(Study 39)을 넘어, **조사 방법 자체(새로운 탐구 연산·질의 형식)가 경험으로 형성되는 구조**는 여전히 열린 연구 과제다.

---

## 6. 정오의 날 저자 독립 검산 요약 (신규 18건)

| 항목 ID | 분류 | 저자 판정 | 핵심 검산 근거 |
|---|---|---|---|
| `A06-02` | A | **채택** | L109 "모든 투영" 양화 오류 확인 ($k=4,d=2,r=2$ 반례) |
| `A06-03` | A | **채택** | `3d6dea3` 원본 `study_06_experiments.py`에서 `P(AND(a,b)\|a=0)=0.5` 직접 재현 |
| `A09-02` | A | **채택** | $\mathbb{F}_2$(표수 2) $\not\cong \mathbb{R}$(표수 0), 뺄셈 비결합성 |
| `B08-01` | B | **채택** | 전체 입력 동시 공동분포 검정 수동 학습기 제외(투영 차수 제한 명시) |
| `B10-01` | B | **채택** | L60 "임의 이항 규칙" 과잉 일반화(`AND`는 쌍별 MI $>0$) |
| `16-B2` | B | **채택** | 어휘 크기 $N$ 증가 시 단자 주소 식별 $\lceil\log_2 N\rceil$비트 명시 |
| `18-B2` | B | **채택** | 단일 스칼라 수동 감쇠 역-U의 모델 한정 명시 |
| `20-A2` | A | **채택** | `rng.gauss(0.0, sig_th)`에서 틱당 탈출확률 $p\ge 3.72\times 10^{-14}>0 \Rightarrow$ 무한 잠금 확률 `0` |
| `20-B2` | B | **채택** | $\rho^*=2^{-1/D}$ 최악 꼬리 조건 및 감쇠 DFT 열/행 직교성 구분 |
| `21-A1` | A | **채택** | 비영 고유값(`0.20∠45°k`) 행렬은 멱영 불가(강감쇠 근사 지연선 정정) |
| `21-A2` | A | **채택** | 정확 Wiener MMSE 하한 $\sigma^2/(1+\sigma^2)=0.00358709...<\sigma^2=0.0036$ |
| `20–21-B3` | B | **채택** | 시뮬레이션 유한 절단(`D_tail=140`, `L_hor=32`) 명시 |
| `22-A1` | A | **채택** | L106 상태 에너지 $1+d^2$ "선형 증가" $\to$ 이차 증가 정정 |
| `26-A1` | A | **채택** | L192 3D 유한 max-plus 순환 치환 `[10,20,30]→[30,10,20]→[20,30,10]→[10,20,30]` 직접 재현 |
| `29-N1` | A | **채택** | $n=128,T=128$: $\mathbb{E}[R_n]=2.297$, 7비트 1-라벨 평균오차 `0.2924<=0.75` $\Rightarrow +\Theta(n)\to +O(n)$ |
| `37-B1 (N)` | B | **채택** | L90($T\le 4$ 정확 $\mathrm{KL}=0$)과 L102–122 점근 하한 적용 지평 구분 |
| `38-A1 (N)` | A | **채택** | L79 직후 일정 겹침 $t=1$(거리 3) 대 직전 $t=2$(거리 2) 오기 정정 |
| `DN-39-A05` | A | **채택** | L776 `World-1 Raw Log Only` 직접 출력(이론 기저선)과 20시드 실측 구분 |
