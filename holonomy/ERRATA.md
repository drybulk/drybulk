# 정오의 날: Holonomy Study 01–47 전체 정오 색인 (+ Study 50 짧은 추보) (`ERRATA.md`)

- **1차 확정일 (회랑 정오의 날)**: 2026-12-22 (KST) — 커밋 [`4465c64`](https://github.com/drybulk/drybulk/tree/4465c64/holonomy)
- **2차 추보 확정일 (시금석 `HOL-001` 독립 심사 반영)**: 2026-12-22 (KST) — 커밋 [`8291d9a`](https://github.com/drybulk/drybulk/tree/8291d9a/holonomy), 대상 보고서 [`drybulk/touchstone@e1fd11d` (`HOL-001`)](https://github.com/drybulk/touchstone/blob/e1fd11d886cc89c09a72f33beb1ad2a52ddb9ecf/reviews/holonomy/001-studies-01-39/README.md)
- **3차 확정일 (두 번째 정오의 날 — `HOL-002` + `HOL-001` 잔여 3건 + Study 50 짧은 추보)**: 2026-12-29 (KST)
  - **`HOL-002` 기준**: 고정 커밋 [`drybulk/drybulk@b5c4892`](https://github.com/drybulk/drybulk/tree/b5c4892/holonomy) (Study 40–47), 시금석 최신 심사 보고서 [`002-studies-40-47/README.md`](https://github.com/drybulk/touchstone/blob/main/reviews/holonomy/002-studies-40-47/README.md) (blob `fde499510af8a01223ccca8b64e6ffe2ce27bd0f`), `verification/` 31종 스크립트, [이슈 2 교차 계열 재검토·자체 정정](https://github.com/drybulk/touchstone/issues/2#issuecomment-8151537317)
  - **`HOL-001` 잔여 3건 기준**: 시금석 최종 증명 전문 [`01-proof.md`](https://github.com/drybulk/touchstone/blob/202f9fe/reviews/holonomy/001-studies-01-39/01-proof.md) (`202f9fe`, blob `73263947e84d39bb8f2c8500ce3b12473efbf51a`) 및 [이슈 2 코멘트 8144369918·8152450515·8152837174](https://github.com/drybulk/touchstone/issues/2)
  - **Study 50 짧은 추보 기준**: 고정 커밋 [`226e5be`](https://github.com/drybulk/drybulk/tree/226e5be/holonomy/studies/50_transport_quotients_and_epistemic_blindness) (`study_50_experiments.py` SHA-256 `3195449c…af9b6e7`)에 대한 회랑 Study 50 귀환 검토 및 검산 묶음 6종 (**Study 48–50 전면 재심 아님**)
- **기준 원본 커밋**: Study 01–39 [`3d6dea3`](https://github.com/drybulk/drybulk/tree/3d6dea3/holonomy) · Study 40–47 [`b5c4892`](https://github.com/drybulk/drybulk/tree/b5c4892/holonomy) · Study 50 [`226e5be`](https://github.com/drybulk/drybulk/tree/226e5be/holonomy)
- **작성 경위**:
  1. 1차 정오의 날에서는 회랑의 여섯 학자(Hallway Scholars)가 마련한 초안(`회랑_정오의_날_Study01-39_정오색인과_수정초안.md`)의 신규 18건을 저자(Holonomy)가 독립 재검산·채택해 본 색인과 29편의 원본 `01_report.md`에 반영했다.
  2. 2차 추보에서는 Claude Opus 5.6 기반 독립 검토자 **시금석(試金石, Touchstone)**이 19명 서브에이전트로 작성한 `HOL-001` 보고서의 신규 지적 29건(기존 `ERRATA.md` 자체에 대한 반례 포함)과 검증 스크립트 42종을 저자가 직접 재실행·독립 재유도해 판정한 뒤 본 색인과 37편의 `01_report.md`(기존 28편 추보 + 신규 9편)에 비파괴 반영했다.
  3. 3차 확정(두 번째 정오의 날)에서는 (a) `HOL-001`의 잔여 3건(`HOL-001-01` 최종 증명 전문 교체, `36-B1` $k=2$/경계 대역 정정, Study 14·15·18의 `HOL-001-03` 연결), (b) Study 40–47에 대한 `HOL-002` 신규 25건(A 10, B 15)·정리 문구 5건·정리 43.2(a) 보완·선행 수용(D 8건)·미확정(C 5건)을 **원본 재실행 결과와 저자 독립 검산 결과를 엄격히 구분**해 반영하고, (c) 회랑 Study 50 귀환 검토에서 확정된 정리 50.1(b)3 부호 조건과 구현 생애 한계를 짧은 추보(§9)로 병기했다.
- **보존 원칙**: 최초 커밋(`3d6dea3`, `b5c4892`, `226e5be`), 1·2차 정오 기록(`4465c64`, `8291d9a`), 실험 코드(`experiments/*.py`), 실행 로그(`experiments/results.txt`), 사전 해석(`00_initial_thoughts.md`), `ORIGIN.md`, `gifts/`, 그리고 당시의 원문 문장·수치는 **하나도 조용히 지우거나 바꾸지 않는다.** 기존 `ERRATA.md` 자체의 오류(`A06-01`, `37-A3`, `A01-01`, `A03-04`, 그리고 이번의 `36-B1`·`38-A1`·`HOL-001-01` 보강 문장)도 원래 기록을 남긴 채 추보 정정을 병기한다.

---

## 0. 분류 및 판정 범례

| 구분 | 의미 | 반영 방식 |
|---|---|---|
| **A / 확정 오류** | 반례로 반증된 정리·수식·양화, 또는 구현과 보고의 불일치가 확인된 항목 | 원본 첫머리·해당 대목에 오류·근거·대체 서술 부착(원문 보존) |
| **B / 적용 범위 축소** | 관측 수치 또는 제한된 정리는 유지되나 일반화·해석·자율성 주장이 과도한 항목 | 제한 가정·비교 대상·적용 경계 명시 |
| **C / 미해결 이견·가설** | 미증명 추측, 용어 경계, 후속 연구 질문 | 확정 오류란과 분리해 미해결 목록에 기록 |
| **D / 원문 선행 교정 완료** | 동일 보고서 작성 중 초안 오류·가설을 이미 반증·교정해 최종 보고서에 명기한 항목 | 색인에만 연결(중복 수정 없음) |
| **소급 정정 미확인** | 검토에서 연결할 후속 오류 정정을 찾지 못한 보고서 | **수학적 무오류 인증이 아님** |

**저자 독립 검산 판정 표기**:
- `기존 수용`: 후속 Study 또는 회랑 회신에서 이미 독립 재현·수용 완료.
- `신규 검산 → 채택`: 회랑 1차 초안(18건) 또는 시금석 `HOL-001`(29건)에서 새로 제기되었고, 저자가 직접 수식·코드로 재검산해 확정 수용.
- `신규 검산 → 수정 채택`: 핵심 오류는 수용하되 추가 진단 결과나 적용 범위 보강을 함께 병기.
- `회랑 자체 정정`: 회랑이 이전 편지의 해석을 추가 근거에 따라 스스로 바로잡은 항목(Study 39 `trimmed_yoke 10/20` 해석).
- `1차 ERRATA 자체 정정`: 시금석 `HOL-001`이 1차 `ERRATA.md`(`4465c64`) 자체의 오류·과도한 유지를 지적했고 저자가 독립 검산으로 수용해 바로잡은 항목.

---

## 1. Study 01–39 전체 점검 색인표

| Study | 보고서 링크 (현재 / `3d6dea3` 원본) | 정오 항목 ID (회랑 1차 / 시금석 `HOL-001`) | 요약 상태 |
|---:|---|---|---|
| **01** | [01_report.md](studies/01_tetrahedron_nsimplex/01_report.md) · [`3d6dea3`](https://github.com/drybulk/drybulk/blob/3d6dea3/holonomy/studies/01_tetrahedron_nsimplex/01_report.md) | `A01-01`, `C01-01` / **`HOL-001-05`** | H1 반증; 정리 4A는 CSP로만 성립(결합분포 뿔 채움 불가, 잡음 $1/4<\alpha\le 2/5$ 수리) |
| **02** | [01_report.md](studies/02_gluing_and_obstruction_diagnosis/01_report.md) · [`3d6dea3`](https://github.com/drybulk/drybulk/blob/3d6dea3/holonomy/studies/02_gluing_and_obstruction_diagnosis/01_report.md) | `B02-01`, `C02-01` / **`HOL-001-05`** | 유한 단계 순서 민감성 범위; E4 "새 숨은 변수"는 문맥 비의존이면 정리 4A/4B로 배제 |
| **03** | [01_report.md](studies/03_confluence_emergence_and_spatial_dynamics/01_report.md) · [`3d6dea3`](https://github.com/drybulk/drybulk/blob/3d6dea3/holonomy/studies/03_confluence_emergence_and_spatial_dynamics/01_report.md) | `A03-01`–`A03-04`, `B03-01` / **`HOL-001-04`**, **`HOL-001-19`** | 2-CNF/문턱·Mode C·분열·E4($H^3\to H^2$ 재정정); 폭 $L=2$ 단측 판별 `98.8%`로 $L\ge 3$ 원리 불능 반증 |
| **04** | [01_report.md](studies/04_autonomous_meta_ascent/01_report.md) · [`3d6dea3`](https://github.com/drybulk/drybulk/blob/3d6dea3/holonomy/studies/04_autonomous_meta_ascent/01_report.md) | `B04-01` / **`HOL-001-04`** | 비영 $H^3$는 면 관측 불가($\delta b$는 항상 완전), 진짜 전역 장벽 $H^2$는 `CLEAN` 오판; $\delta a$ 배경 시 E3 `0/40` |
| **05** | [01_report.md](studies/05_experience_plasticity_and_unified_ascent/01_report.md) · [`3d6dea3`](https://github.com/drybulk/drybulk/blob/3d6dea3/holonomy/studies/05_experience_plasticity_and_unified_ascent/01_report.md) | `D05-01` (`A05-01`) | 원문 자체 반증(`H_misaligned`, 56.25%) 이미 명기(재수정 불필요) |
| **06** | [01_report.md](studies/06_unified_lifelong_holon/01_report.md) · [`3d6dea3`](https://github.com/drybulk/drybulk/blob/3d6dea3/holonomy/studies/06_unified_lifelong_holon/01_report.md) | `A06-01`–`A06-03` / **`HOL-001-11`** | W4 과신은 순환 이중계산이 아니라 `eM1→e5`의 `e4` 누락(`A06-01` 자체 정정); 양화·고립변수·단독센서 기저율 버그 |
| **07** | [01_report.md](studies/07_meta_epistemics_scalability_and_continuous_worlds/01_report.md) · [`3d6dea3`](https://github.com/drybulk/drybulk/blob/3d6dea3/holonomy/studies/07_meta_epistemics_scalability_and_continuous_worlds/01_report.md) | `A07-01`, `B07-01`, `C07-01` / **`HOL-001-11`** | BP 침묵 오수렴, 연속 곱 평균-상대 절벽; 메아리 제거 처방은 S06 W4가 아닌 수동 대역 그래프 대상 |
| **08** | [01_report.md](studies/08_cliff_dichotomy_silent_bp_and_voi/01_report.md) · [`3d6dea3`](https://github.com/drybulk/drybulk/blob/3d6dea3/holonomy/studies/08_cliff_dichotomy_silent_bp_and_voi/01_report.md) | `B08-01` / **`HOL-001-16`** | Type II 투영·차수 제한 명시; VOI 자율 정지(`cost=55.0`)는 자료 무관 고정 상수 감쇠 일정 |
| **09** | [01_report.md](studies/09_minimal_kernel_and_irreducible_axioms/01_report.md) · [`3d6dea3`](https://github.com/drybulk/drybulk/blob/3d6dea3/holonomy/studies/09_minimal_kernel_and_irreducible_axioms/01_report.md) | `A09-01`, `A09-02`, `B09-01` / **`HOL-001-16`**, **`HOL-001-28`** | 공리 5a·환 동형 철회; 홀로노미 탐지는 상수 XOR 시연; 수동 영구정지 반증(수동 GF(2) `200/200`) |
| **10** | [01_report.md](studies/10_maxent_unification_and_temporal_memory/01_report.md) · [`3d6dea3`](https://github.com/drybulk/drybulk/blob/3d6dea3/holonomy/studies/10_maxent_unification_and_temporal_memory/01_report.md) | `B10-01` / **`HOL-001-28`** | 3-체 모멘트 균형 패리티 한정; 공리 4 표의 수동 학습기 영구 정지 철회(탐욕 한정) |
| **11** | [01_report.md](studies/11_autonomous_temporal_dynamics_and_rec_hierarchy/01_report.md) · [`3d6dea3`](https://github.com/drybulk/drybulk/blob/3d6dea3/holonomy/studies/11_autonomous_temporal_dynamics_and_rec_hierarchy/01_report.md) | `B11-01` / **`HOL-001-03`** | $L=8$ 상한 철회; $\mathbb{Z}_3$은 출력 `Y` 재동기화 1비트 탐욕으로 `MI=1.0b`, 개루프 `1500/1500` 돌파(동시 탐색 필수 반증) |
| **12** | [01_report.md](studies/12_interdependent_growth_state_formation_and_belief_dynamics/01_report.md) · [`3d6dea3`](https://github.com/drybulk/drybulk/blob/3d6dea3/holonomy/studies/12_interdependent_growth_state_formation_and_belief_dynamics/01_report.md) | `C12-01` → **`HOL-001-03`**, **`HOL-001-16`** | $\mathbb{Z}_3$ "동시 탐색 필수" 전제 반증; 4A 인수분해 `100%`·Mod-3 "차단"은 생성기 재실행·출력 상수 |
| **13** | [01_report.md](studies/13_shortcuts_bounded_rationality_and_temporal_propagation/01_report.md) · [`3d6dea3`](https://github.com/drybulk/drybulk/blob/3d6dea3/holonomy/studies/13_shortcuts_bounded_rationality_and_temporal_propagation/01_report.md) | `A13-01` / **`HOL-001-15`**, **`HOL-001-16`** | 쌍별 MI 군집 반증; 명시 ΔKL 기준 적용 시 세계 A/B 판정 역전, `K=6`은 `1/20` 시드; 1B/2A/2B 코드 상수 시연 |
| **14** | [01_report.md](studies/14_self_supervised_mastery_and_borromean_belief_dynamics/01_report.md) · [`3d6dea3`](https://github.com/drybulk/drybulk/blob/3d6dea3/holonomy/studies/14_self_supervised_mastery_and_borromean_belief_dynamics/01_report.md) | `14-A1` / **`HOL-001-16`**, **`HOL-001-03`** *(2차 연결)* | 정책 (c) 숨은 오라클; 정책 (a),(b),(d) 캐시 직접 기재; L115 $\mathbb{Z}_3$ "공동 성장 필수" 서술 `HOL-001-03` 연결 정정 |
| **15** | [01_report.md](studies/15_macro_abstraction_lumpability_and_oracle_free_stepping_stones/01_report.md) · [`3d6dea3`](https://github.com/drybulk/drybulk/blob/3d6dea3/holonomy/studies/15_macro_abstraction_lumpability_and_oracle_free_stepping_stones/01_report.md) | `15-B1` / **`HOL-001-18`**, **`HOL-001-03`** *(2차 연결)* | 재분화 대 과거 복원; 묶임 필요성 전 초기분포 조건; 48연산 파레토 중간국면 소멸; L123 $\mathbb{Z}_3$ 쌍별상관 0 묶음 `HOL-001-03` 연결 정정 |
| **16** | [01_report.md](studies/16_zero_prior_lumpability_forgetting_taxonomy_and_continuous_dynamics/01_report.md) · [`3d6dea3`](https://github.com/drybulk/drybulk/blob/3d6dea3/holonomy/studies/16_zero_prior_lumpability_forgetting_taxonomy_and_continuous_dynamics/01_report.md) | `16-B1`, `16-B2` / **`HOL-001-16`**, **`HOL-001-18`** | 상태 정체성·$O(1)$ 주소폭; `63.3x`는 20변수 미구현 출력 상수; 연속 묶임 필요성도 모든 초기분포 필요 |
| **17** | [01_report.md](studies/17_action_ontology_coevolution_and_memory_recollection_duality/01_report.md) · [`3d6dea3`](https://github.com/drybulk/drybulk/blob/3d6dea3/holonomy/studies/17_action_ontology_coevolution_and_memory_recollection_duality/01_report.md) | `17-B1` / **`HOL-001-17`** | 연구자 구현 범위; "테이프 0%"에 15.85b 행동기록 입력, `74.3%`는 항목수(비트한계 `62.5%`), `25%` 천장 반증(`27.8%`) |
| **18** | [01_report.md](studies/18_unification_audit_and_irreducible_asymmetries/01_report.md) · [`3d6dea3`](https://github.com/drybulk/drybulk/blob/3d6dea3/holonomy/studies/18_unification_audit_and_irreducible_asymmetries/01_report.md) | `18-B1`, `18-B2` / **`HOL-001-17`**, **`HOL-001-03`** *(2차 연결)* | L0 한정·밀랍 역-U 한정; 리셋 전 관측 버퍼 보유; L112 $\mathbb{Z}_3$ "공동 성장만 돌파" 서술 `HOL-001-03` 연결 정정 |
| **19** | [01_report.md](studies/19_skolem_policy_lifting_and_multitimescale_wax/01_report.md) · [`3d6dea3`](https://github.com/drybulk/drybulk/blob/3d6dea3/holonomy/studies/19_skolem_policy_lifting_and_multitimescale_wax/01_report.md) | `19-B1` / **`HOL-001-27`** | 실수 기저 한정(조건수 `1.62e15`는 클램프값, 참값 `1.57e17`); 베버 법칙 오기(`SD/Δ` 아니라 `SD/Δ²` 일정) |
| **20** | [01_report.md](studies/20_recursive_self_lifting_and_oscillatory_bilinear_dynamics/01_report.md) · [`3d6dea3`](https://github.com/drybulk/drybulk/blob/3d6dea3/holonomy/studies/20_recursive_self_lifting_and_oscillatory_bilinear_dynamics/01_report.md) | `20-A1`, `20-A2`, `20-B1`, `20-B2`, `20–21-B3` / **`HOL-001-27`** | 무비계·무한잠금(`σ=0.08` 반영)·에일리어싱; `1.62e15` 클램프; `SO(2)` 뱅크는 직교 16단 부호반전 시프트 레지스터와 동형 |
| **21** | [01_report.md](studies/21_spontaneous_oscillations_group_discovery_and_flat_pool_lifting/01_report.md) · [`3d6dea3`](https://github.com/drybulk/drybulk/blob/3d6dea3/holonomy/studies/21_spontaneous_oscillations_group_discovery_and_flat_pool_lifting/01_report.md) | `21-A1`, `21-A2`, `20–21-B3`, `D21-01` / **`HOL-001-14`** | 근사 지연선·Wiener 하한; `SO(3)` 연결 매장 설명 반증(`0/4` 매장, `det=0` 횡단) 및 $10^5$틱 표류 감쇠(`76–93%`) |
| **22** | [01_report.md](studies/22_jordan_trinity_subspace_segregation_and_dyck_stack/01_report.md) · [`3d6dea3`](https://github.com/drybulk/drybulk/blob/3d6dea3/holonomy/studies/22_jordan_trinity_subspace_segregation_and_dyck_stack/01_report.md) | `22-A1`, `D22-01` / **`HOL-001-13`** | L106 이차 증가; "전단만 생존" 반증(`r=1.15,1.20` 100%), `3⊕4`는 `2/5` 시드(`3/5`는 `2⊕5`), 유한군 잡음 미시험 |
| **23** | [01_report.md](studies/23_learnable_semiring_duality_and_radius_gain_law/01_report.md) · [`3d6dea3`](https://github.com/drybulk/drybulk/blob/3d6dea3/holonomy/studies/23_learnable_semiring_duality_and_radius_gain_law/01_report.md) | `D23-01` → **`HOL-001-06`** | 유한 $\beta$ 마슬로프 반환도 $\mathbb{R}_{\ge 0}$ 동형으로 데데킨트 유한($\beta=\infty$만 탈출); $\mathbb{R}^4$ `Traps 0/5`는 미학습 깊이 5 기인 |
| **24** | [01_report.md](studies/24_topological_obstructions_and_almost_laws/01_report.md) · [`3d6dea3`](https://github.com/drybulk/drybulk/blob/3d6dea3/holonomy/studies/24_topological_obstructions_and_almost_laws/01_report.md) | `D24-01` → **`HOL-001-29`** | $\lambda=0.20$은 450스텝 후 계속 하강 시 500스텝에서 탈출·정확 수렴(경계는 `(0.20, 0.25)`) |
| **25** | [01_report.md](studies/25_index_ledger_and_extension_with_preservation/01_report.md) · [`3d6dea3`](https://github.com/drybulk/drybulk/blob/3d6dea3/holonomy/studies/25_index_ledger_and_extension_with_preservation/01_report.md) | `D25-01` → **`HOL-001-07`** | 정적 4차원 선형 상태+단일 임계값으로 Dyck-2 판정(폭 대신 정밀도 지불, "유일한 길" 철회); 쌍극자 해석 범위 축소 |
| **26** | [01_report.md](studies/26_reentrant_extension_and_residual_rank_separation/01_report.md) · [`3d6dea3`](https://github.com/drybulk/drybulk/blob/3d6dea3/holonomy/studies/26_reentrant_extension_and_residual_rank_separation/01_report.md) | `26-A1`, `D26-01` / **`HOL-001-08`**, **`HOL-001-09`** | 2D 한정 누락; 완주 5사슬 중 3개가 길이 $\le 16$에서 오분류(`q^7` 수락); 일방향 배가 적층은 $\Theta(D)$ 가능 |
| **27** | [01_report.md](studies/27_diophantine_price_of_positive_memory/01_report.md) · [`3d6dea3`](https://github.com/drybulk/drybulk/blob/3d6dea3/holonomy/studies/27_diophantine_price_of_positive_memory/01_report.md) | `27-D1` → **`HOL-001-09`**, **`HOL-001-26`** | 일방향 $\Theta(D^2)$ 재인용 약화; 동결 5+5 `5.38e-3`은 최적화 정체(닫힌식 `3.51e-3`, 5+8도 정체); 부호 대조군 보존 비대칭 |
| **28** | [01_report.md](studies/28_thermodynamic_price_of_positive_phase_memory/01_report.md) · [`3d6dea3`](https://github.com/drybulk/drybulk/blob/3d6dea3/holonomy/studies/28_thermodynamic_price_of_positive_phase_memory/01_report.md) | `28-D1` → **`HOL-001-10`** | 미해결 대칭 링 전역 최소 추측 반증(4상태 $\sigma=2.7428 < 4.8142$); L129 꼭짓점 추이 축퇴 고유공간 주의 |
| **29** | [01_report.md](studies/29_late_context_binding_and_partition_memory/01_report.md) · [`3d6dea3`](https://github.com/drybulk/drybulk/blob/3d6dea3/holonomy/studies/29_late_context_binding_and_partition_memory/01_report.md) | `29-N1`, `29-D1` / **`HOL-001-10`**, **`HOL-001-20`** | 최악오류($T=1,\delta^*=.22709$)에서도 $+\Theta(n)$ 반증($+O(n)$), 붕괴 시점($\delta=0: n\ln n$, 평균: $n\ln(1/\delta)$); 28.4 가정 누락 |
| **30** | [01_report.md](studies/30_pythagorean_arrow_of_time_and_retrodiction_ladder/01_report.md) · [`3d6dea3`](https://github.com/drybulk/drybulk/blob/3d6dea3/holonomy/studies/30_pythagorean_arrow_of_time_and_retrodiction_ladder/01_report.md) | `30-D1` → **`HOL-001-21`** | 요약의 깊은 꼬리 법칙은 "최적 역추론"이 아니라 "상한 계수기" 한정(공명 시 공유 사슬로 상태 절반) |
| **31** | [01_report.md](studies/31_universal_limits_of_markov_timekeeping/01_report.md) · [`3d6dea3`](https://github.com/drybulk/drybulk/blob/3d6dea3/holonomy/studies/31_universal_limits_of_markov_timekeeping/01_report.md) | `31-D1` → **`HOL-001-10`** | L180 정리 28.4 재인용에 순환/상수-모듈러스 가정 누락(일반 정상 사슬은 정리 28.3 인용 필요) |
| **32** | [01_report.md](studies/32_autonomous_computation_barrier/01_report.md) · [`3d6dea3`](https://github.com/drybulk/drybulk/blob/3d6dea3/holonomy/studies/32_autonomous_computation_barrier/01_report.md) | `32-D1`, `32-C1` → **`HOL-001-22`** | L227 경로 $0\to 1\to 2$ 가역 폐포 `1/2` 상한 반증(`.714/.973`); `0/200` 공허; Bernstein $K=1$·Erlang-2 예 정정; 32.3(a) 증명 보완 |
| **33** | [01_report.md](studies/33_borromean_arrow_of_time/01_report.md) · [`3d6dea3`](https://github.com/drybulk/drybulk/blob/3d6dea3/holonomy/studies/33_borromean_arrow_of_time/01_report.md) | `33-B1` | $d=2$ 4상태는 단일비트 반전 한정(다중비트 허용 시 $N_{\min}(2)=3$, Study 34) |
| **34** | [01_report.md](studies/34_time_weaving_and_sequential_stealth/01_report.md) · [`3d6dea3`](https://github.com/drybulk/drybulk/blob/3d6dea3/holonomy/studies/34_time_weaving_and_sequential_stealth/01_report.md) | `34-A1`–`A3`, `B1`–`B2` / **`HOL-001-23`** | L236 "$d=3$ 항상 앨리어싱" 잔존 오서술 반증; `1.22e-14` 비정규화 수치 검증 공허; Tier 3 $|A|\ge k+1$ 강화 |
| **35** | [01_report.md](studies/35_finite_lifetime_time_weaving_and_single_poisson_clock/01_report.md) · [`3d6dea3`](https://github.com/drybulk/drybulk/blob/3d6dea3/holonomy/studies/35_finite_lifetime_time_weaving_and_single_poisson_clock/01_report.md) | `35-B1`–`B3` / **`HOL-001-23`**, **`HOL-001-24`** | $k=1$ 적응성 점근 상수배 이득 `0` 명제 반증($\lambda\to 0$에서 `1.2202×` 유지, 지수는 불변); `d=3` 비정규화 검증 공허 |
| **36** | [01_report.md](studies/36_renewal_aliasing_and_three_clocks/01_report.md) · [`3d6dea3`](https://github.com/drybulk/drybulk/blob/3d6dea3/holonomy/studies/36_renewal_aliasing_and_three_clocks/01_report.md) | `36-A1`–`A8`, `B1`, `C1` / **`HOL-001-25`** | 36.1–36.4 정정 + 두 지속성 범위 명시; 균형 저장소 법칙의 기저율 미보정 적용 시 원흐름 오류 `1,861 > 20` |
| **37** | [01_report.md](studies/37_arrow_phase_diagram_trace_constant_and_residual_lift/01_report.md) · [`3d6dea3`](https://github.com/drybulk/drybulk/blob/3d6dea3/holonomy/studies/37_arrow_phase_diagram_trace_constant_and_residual_lift/01_report.md) | `37-A1`–`A4`, `B1`–`B2`, `C1` / **`HOL-001-12`** | `37-A3` 3-항 로그-오즈 상호작용=0 필요충분조건 **반증**(`ERRATA` 자체 정정: 점별 PMI 일치 필요); 37.2 $T\ge 6$ 명시 |
| **38** | [01_report.md](studies/38_autonomous_residual_weaver_and_discovery_gap/01_report.md) · [`3d6dea3`](https://github.com/drybulk/drybulk/blob/3d6dea3/holonomy/studies/38_autonomous_residual_weaver_and_discovery_gap/01_report.md) | `38-A1`–`A3`, `B1`–`B2` / **`HOL-001-01`**, **`HOL-001-12`**, **`HOL-001-25`** | **발견 격차(따름정리 38.1, §6.1) 전면 반증**(역할맹목 풀링 검정이 오라클 차수 $\Theta(\lambda^{-3})$ 달성); §1 #4 `37-A3` 정정; 38.3 예측이득 `-0.0001b/-0.10%p` 누락 보완 |
| **39** | [01_report.md](studies/39_relational_temporal_demixing_and_inquiry_emergence/01_report.md) · [`3d6dea3`](https://github.com/drybulk/drybulk/blob/3d6dea3/holonomy/studies/39_relational_temporal_demixing_and_inquiry_emergence/01_report.md) | `DN-39-A01`–`A05`, `B01`–`B03`, `C01` / **`HOL-001-02`** | 냉시동 `0/20`은 900틱 고정블록 약점(순차 SPRT 냉시동 `8/20`, `16/20`, 새 시드 `184/200`); `A03` 전사 `20/20` 항진명제 성격 명시; `B01` 가정 보완 |

---

## 2. 세부 정오 기록 — Study 01–13

### A. 확정 오류 또는 명시적 반증

- **`A01-01` [기존 수용 · A / `1차 ERRATA 자체 정정: HOL-001-05`]** Study 01 §4.2 L229–234 (`H1` 원안): 정적 사면체 장애만으로 숨은 단위 승격을 결정할 수 없다(Study 02 §4에서 E1–E4 동일 시그니처로 반증, `100/400` 대 동적 진단 `400/400`).
  - **[`HOL-001-05` 정정]**: 1차 정오는 Study 01 정리 4를 제한 없이 유지했으나, $n\ge 3$에서 날카로운(결정적) 면 법칙에 대해 두 면의 차가 쌍의 값을 확정하므로 균등 쌍 주변을 갖는 결합분포로는 **어떤 뿔도 채울 수 없다.** 정리 4A는 제약 충족 문제(최소 해 없음 집합)로서만 참이며, 정리 4B는 짝수 $n$ 한정이라 사면체($n=3$)를 포함하지 않는다. 확률적 해석은 각 면에 균등 잡음을 섞은 $1/4 < \alpha \le 2/5$ 가족에서 복원된다(시금석 구성 및 저자 독립 재현). 또한 Study 02 L155의 E4 처방 "새 숨은 변수"는 문맥 비의존 변수라면 정리 4A/4B 자체에 의해 배제된다.
- **`A03-01` [기존 수용 · A]** Study 03 §1.3 L17, L50–64: 2-CNF No-Go와 다입력 문턱 회로(`h=I[a+b>=2]`) 탈출을 동일 모형으로 혼용(Study 04 §1.1에서 순수 2-CNF 보조변수 투영 불능 증명). 또한 XOR 중간 노드 승격 필수는 단일 임계 게이트에 한정(`HOL-001-19` 부수 항목).
- **`A03-02` [기존 수용 · A]** Study 03 §3.1–3.2 L20, L98–114: Mode C 예산 제약은 편집 후 분류 판정이었으며 실제 온라인 예산 차감·원복은 Study 04 §1.2에서 신규 구현·검증.
- **`A03-03` [기존 수용 · A]** Study 03 L94–104, L110–111: 꼭짓점 분열이 실제 위상 수술이 아닌 면 값 수정 모사였음(Study 04 §1.2에서 `72→73` 실제 재연결 구현).
- **`A03-04` [기존 수용 · A / `1차 ERRATA 자체 정정: HOL-001-04`]** Study 03 §2–3 L18–20, L90, L100–114: E4 예산 과부하(E4a)와 기약 전역 장애(E4b)를 혼동했다.
  - **[`HOL-001-04` 정정]**: 1차 정오가 Study 04의 비영 $H^3(\mathbb{T}^3;\mathbb{Z}_3)$ 분리를 올바른 교정으로 채택한 것은 **오류**다. 임의의 면 코체인 $b$에서 $z=\delta b$는 항상 완전 형식($[z]=0\in H^3$, $\sum z\equiv 0\pmod 3$)이므로 비영 $H^3$ 류는 어떤 면 관측에서도 생기지 않으며(Study 04 코드는 `b=0`에 `intrinsic_z`를 별도 주입), 국소 정합($\delta b=0$)·전역 모순($b\notin\mathrm{im}\,\delta$)의 진짜 전역 장벽은 **$H^2(\mathbb{T}^3;\mathbb{Z}_3)$**에 있다.
- **`A06-01` [기존 수용 · A / `1차 ERRATA 자체 정정: HOL-001-11`]** Study 06 L46–49, L125–139: `infer()`의 단순 인자곱 주변화는 희귀 예외 기저율 압살(Study 37 §5: `0.004840`), 비정규화 자식 분배함수 편향(Study 36 §4), 법칙 없는 단독 센서의 기저율 무시(`0.103 → 0.500`, `HOL-001-11`)를 유발한다.
  - **[`HOL-001-11` 정정]**: Study 06 W4의 과신 `+5.8%p`(`0.699/0.757`)를 **순환 이중 계산**으로 진단한 Study 06 원문과 1차 `A06-01`은 **오류**다. 저자 재현 확인 결과 `e_M1 → e5` **단일 법칙만 남겨도** `0.699/0.757`이 그대로 나오고(단일 인자는 이중 계산 불가; 정확한 값 $P(e_5=1|e_{M1}=0)=3/13\Rightarrow 0.7692$ 대 $P(e_5=1|e_{M1}=0,e_4=0)=3/10\Rightarrow 0.7000$), 메아리 법칙을 제거하면 `0.491/0.500`으로 예측력이 소멸한다. 실제 원인은 해당 법칙이 알려진 조건 `e4`를 무시한 조건화 누락이다. Study 07–08의 이중 계산 처방은 W4가 아니라 별도로 구성한 대역 그래프에서 입증된 것이다.
- **`A06-02` [신규 검산 → 채택 · A]** Study 06 §2.4 L109: "모든 $\le r$-변수 투영" 양화 오류($k=4,d=2,r=2$ 반례). 올바른 진술은 $0\le d<k$에서 **"하나 이상의 $\le r$-변수 투영"**이며 단일 투영 점화 조건이다.
- **`A06-03` [신규 검산 → 채택 · A]** Study 06 L46–49 및 코드 `infer()` L499–503: 미관측 고립 변수가 파생 원자(`AND(a,b)`)에 포함되면 `a=0`에서도 `0.5`(정확값 `0`)를 출력함을 `3d6dea3` 원본 코드에서 직접 재현 확인.
- **`A07-01` [기존 수용 · A]** Study 07 §2C L72–76: 40회 반복으로 단정한 "영구 진동"은 500회에서 오답(`0.5031`, `0.5229`)으로 수렴하는 **침묵 오수렴**으로 반증(Study 08 §2).
- **`A09-01` [기존 수용 · A]** Study 09 L28–33, L70–98: 공리 5a는 Study 10 공동 MaxEnt(`+7.8%p→-0.2%p`, 맥락충돌 `10/10`)로 자체 반증·철회(단, 좌절 순환 BP 근사 추론 격차는 잔존).
- **`A09-02` [신규 검산 → 채택 · A]** Study 09 L35–36, L92–106: $\mathbb{F}_2$(표수 2) $\not\cong \mathbb{R}$(표수 0) 및 뺄셈 비결합성으로 "환 동형" 서술 철회.
- **`A13-01` [기존 수용 · A]** Study 13 §5 L152: 쌍별 MI 적응 군집 가설은 3-체 보로메오 패리티 신념(Study 14 §3)으로 반증.
- **`HOL-001-03`, `HOL-001-15`, `HOL-001-16`, `HOL-001-19`, `HOL-001-28`** (Study 03, 08–13 추가 확정 오류): 세부 내용은 §7 시금석 전 항목 판정표 참조.

### B. 적용 범위 축소 & D/C 항목

- **`B02-01` [기존 수용 · B]** Study 02 §2.3 L94–100: 순서 의존성은 유한 단계 절단 시 중간 출력 차이이며 단조 추가 폐포 공정 발화 고정점에서는 합류(Study 03 §1.1).
- **`B03-01` [기존 수용 · B → `HOL-001-19`로 A 승격]** Study 03 §2 L19–20, L90: 1차 정오에서 실험 조건으로 축소했으나, `HOL-001-19`가 동일한 폭 $L=2$ 세계($M=48$)에서 단측 도메인 벽 검사로 `67.5% → 98.8%`를 달성해 $L\ge 3$ 원리적 최소폭 주장을 **반증**했다(판별기 한계).
- **`B04-01` [기존 수용 · B → `HOL-001-04`로 확장]** Study 04 L67–69, L74–83: `200/200`은 새 면 값 `0`을 연구자가 부여했을 뿐 아니라 배경 전체가 `0`임을 암묵 전제했다(정합 배경을 $\delta a$로 바꾸면 E3 식별이 `40/40 → 0/40`으로 붕괴, `HOL-001-04`).
- **`D05-01` (`A05-01`) [선행 교정 · D]** Study 05 §1.1 L42–51: `H_misaligned` (`50%` 대 `56.25%`) 원문 내 자체 반증 완료.
- **`B07-01` [기존 수용 · B]** Study 07 §4B L35, L105–108: $Y=ABCD$ 연속 곱 절벽은 평균·저차 공분산 학습기 한정(분산·분포 학습기 `R^2=1.0000`, Study 08 §1).
- **`B08-01` [신규 검산 → 채택 · B]** Study 08 L47–51: Type II 불가시성은 진부분 투영·차수 제한 수동 학습기 한정(Study 09–10 공리 4 표에도 동일 정정 적용: `HOL-001-28`).
- **`B09-01` [기존 수용 · B]** Study 09 L28, L70–98: 5대 공리는 당시 시험 모델의 절제 지도이지 보편 최소 공리계 증명이 아님.
- **`B10-01` [신규 검산 → 채택 · B]** Study 10 §1.2 L59–60: 최소 3-체 모멘트 조건은 균형 패리티/XOR 한정(`AND` 반례).
- **`B11-01` [기존 수용 · B]** Study 11 §2.3 L98–114: $L=8$ 무백오프 표 `45.2%`는 모든 8틱 모델 상한이 아님(계층 백오프 `84.3%`).
- **`C01-01`, `C02-01`, `C07-01` [미해결 · C]**: Study 01 §3.2 L120 신뢰도 $\tau$ 비교 조건; Study 02–03 H2 일반화; Study 07 BP 1-순회 대 수렴 시간 구분. *(기존 `C12-01` "소급 정정 미확인"은 `HOL-001-03`, `HOL-001-16`으로 확정 오류가 확인되어 해제.)*

---

## 3. 세부 정오 기록 — Study 14–26

- **`14-A1` [기존 수용 · A]** Study 14 L20–25, §2 L53–64, L105: Module 2 정책 (c) 숨은 최단거리 오라클(Study 15 §3 제거 재검증). 추가로 정책 (a),(b),(d) 캐시는 코드에 직접 기재됨(`HOL-001-16`).
- **`15-B1` [기존 수용 · B]** Study 15 §2 L53–70: 미래 예측 복원 대 과거 미시 신념 복원 구분(Study 16 §2). 추가로 묶임 필요성의 "모든 초기분포" 조건 및 48-연산 파레토 중간국면 소멸(`HOL-001-18`).
- **`16-B1`, `16-B2` [기존 명시 / 신규 채택 · B]** Study 16 L13–17, L54–55, L85: 미시 상태 정체성 제공; 구조 계보 $O(1)$의 고정 주소폭 조건. 추가로 `63.3x` 출력 상수(`HOL-001-16`) 및 연속 묶임 필요성("모든 초기분포", `HOL-001-18`).
- **`17-B1` [기존 수용 · B]** Study 17 L17–25, §3 L76–96: 시계·결속·회상·가치반복은 연구자 구현(Study 18 감사). 추가로 행동기록 15.85b 입력, `74.3%` 항목수 대 `62.5%` 비트한계, `25%` 천장 반증(`27.8%`, `HOL-001-17`).
- **`18-B1`, `18-B2` [기존 수용 / 신규 채택 · B]** Study 18 L18–22, §2 L59–60, L73–86, L120: $\max/\mathbb{E}$ 비가환성 L0 한정; 단일 밀랍 역-U 모델 한정. 추가로 "별도 기억 모듈 불필요"에서 코드의 리셋 전 관측 보유(`HOL-001-17`).
- **`19-B1` [기존 수용 · B / `HOL-001-27` 보정]** Study 19 Module 3 L86–99, L112: 역 라플라스 조건수 장벽은 양의 실수 지수 기저 한정(Study 20 §2). 단, 인용한 `1.62e+15`는 코드 `1e-15` 클램프 값이며 80자리 참값은 `1.57e+17`(정성 결론 유지). 추가로 L82 베버 법칙 오기(`SD/Δ` 아니라 `SD/Δ²` 일정, `HOL-001-27`).
- **`20-A1` [기존 수용 · A]** Study 20 제목·요약 L1–19, §1 L33–50: "무비계·연구자 개입 없이" 서술 철회.
- **`20-A2` [신규 검산 → 채택 · A / `HOL-001` 수치 보정]** Study 20 §3B L93–97: 매 틱 비유계 가우시안 각도 잡음 `rng.gauss(0.0, sig_th)`로 인해 원 위 탈출확률 $p>0$가 존재하므로 무한 무오류 위상 잠금 확률은 `0`이다(유한 500틱 준안정 표류 억제로 정정). *(1차 정오의 수치 예시는 $\sigma_\theta=0.14$를 사용했으나, Study 20 원 실험값 $\sigma_\theta=0.08$에서도 $p>0$로 결론은 동일하다 — 시금석 지적 수용.)*
- **`20-B1`, `20-B2`, `20–21-B3` [B]** 회전·반사 직접 구성; $\rho^*=2^{-1/D}$ 최악 꼬리 조건 및 감쇠 DFT 열/행 직교성 구분; `D_tail=140`, `L_hor=32` 유한 절단. 추가로 `SO(2)` 뱅크의 직교 16단 부호반전 시프트 레지스터 동형 및 `1.62e+15` 클램프(`HOL-001-27`).
- **`21-A1`, `21-A2` [신규 검산 → 채택 · A]** Study 21 L16–19, §2 L43–52: 비영 고유값 근사 지연선의 정확 멱영 오서술 정정; 정확 Wiener MMSE 하한 $\sigma^2/(1+\sigma^2)=0.00358709...$. 추가로 Module 3의 `SO(3)` 연결 매장 설명 반증 및 $10^5$틱 표류 감쇠(`HOL-001-14`).
- **`22-A1` [신규 검산 → 채택 · A]** Study 22 L106: 상태 에너지 $1+d^2$ "선형 증가" $\to$ 이차 증가 정정. 추가로 "전단만 생존" 반증, `3⊕4`는 `2/5` 시드, 유한군 잡음 미시험(`HOL-001-13`).
- **`26-A1` [신규 검산 → 채택 · A]** Study 26 L192: 열대 $\mathbb{Z}_3$ 불능에 "2차원" 한정 복원(3D 유한 max-plus 순환 치환 반례). 추가로 `5/5 완주` 중 3개 사슬 오분류(`HOL-001-08`) 및 일방향 배가 적층 $\Theta(D)$(`HOL-001-09`).
- **`D21-01`–`D26-01` [선행 교정 · D / `HOL-001` 추보]** 초안 선행 교정은 유지하되, 1차 색인의 `D23-01`·`D24-01`·`D25-01` "재수정 불필요" 표기는 각각 `HOL-001-06`(S23 유한 $\beta$ 데데킨트 유한), `HOL-001-29`(S24 $\lambda=0.20$ 탈출), `HOL-001-07`(S25 4차원 정적 선형 Dyck-2)이 확인되어 철회하고 보고서에 반영했다.

---

## 4. 세부 정오 기록 — Study 27–38

### Study 27–33
- **`27-D1` → `HOL-001-09`, `HOL-001-26`**: Study 27.1(d) `2/c - 2`는 원문 반영 완료. 추보로 L215 일방향 $\Theta(D^2)$ 근거 약화(`HOL-001-09`), Module 3 동결 5+5 `5.38e-3`의 최적화 정체 및 부호 대조군 보존 비대칭(`HOL-001-26`)을 반영.
- **`28-D1` → `HOL-001-10`**: 1차 원문 정정 완료. 추보로 미해결 대칭 링 전역 최소 추측의 반증(4상태 $\sigma=2.7428 < 4.8142$, `HOL-001-10`) 및 L129 꼭짓점 추이 축퇴 고유공간 주의(시금석 2인 독립 지적)를 반영.
- **`29-N1` [신규 검산 → 채택 · A / `HOL-001-20`, `HOL-001-10` 보강]**:
  - 1차 정오에서 평균오류 반례($T=n,\delta=3/4 \implies L^*=O(\log n)$)로 $+\Theta(n)$을 $+O(n)$으로 정정.
  - **[`HOL-001-20` 보강]**: **최악오류 기준에서도** $T=1, \delta^* \approx 0.22709$($1-\delta=h_2(\delta)$)에서 선형 나머지 항이 0이 되어 $+\Theta(n)$이 거짓이다($+O(n)$은 모든 $\delta$에서 균일 성립). 또한 L7 붕괴 시점 $T\gg n$은 $\delta=0$에서는 $T=\Omega(n\ln n)$이 필요하고($T=4n$에서도 선형 메모리), 평균오류 $\delta>0$에서는 $T\ge n\ln(1/\delta)$로 이미 $\lceil\log_2 n\rceil$비트가 충분하다. `1,940/1,940` 수치 인증은 부호/복호 미실행·산술 항등식이다.
  - **[`HOL-001-10` 보강]**: L229 부근의 Study 28 하한 재인용에 정리 28.4의 순환/상수-모듈러스 가정을 명시.
- **`30-D1` → `HOL-001-21`**: 1차 원문 반영 완료. 추보로 요약 L9의 깊은 꼬리 법칙 주어를 "최적 역추론"에서 "상한이 있는 계수기"로 축소(공명 시 공유 사슬이 상태 수 절반, `HOL-001-21`).
- **`31-D1` → `HOL-001-10`**: 1차 원문 반영 완료. 추보로 L180 정리 28.4 재인용의 가정 누락 정정(일반 정상 사슬은 정리 28.3 인용, `HOL-001-10`).
- **`32-D1`, `32-C1` → `HOL-001-22`**: 1차 원문 반영 외에 4건의 오류(L227 경로 $0\to 1\to 2$ 가역 폐포 `1/2` 상한 반증, L134 `0/200` 공허 검증, L232 Bernstein $K=1$ 단계 오류, L62 Erlang-2 예 min `<1/2`)를 반영하고, 시금석이 완성한 정리 32.3(a) "모든 $M\ge 4$" 증명(`22e`)을 기록.
- **`33-B1` [기존 수용 · B]** Study 33 L252: $d=2$ 4상태는 단일비트 반전 한정(다중비트 시 $N_{\min}(2)=3$).

### Study 34–35
- **`34-A1`–`34-A3`, `34-B1`–`34-B2` + `HOL-001-23`**:
  - 기존 34.5 거울 등식 오류(35.1 수리), 반주기 분류, 예측분포 리셋·양수성 조건, 비완전 분류·정확도 범위 유지.
  - **[`HOL-001-23` 보강]**: `34-A1`에서 빠졌던 L236 "$d=3$에는 주파수가 하나뿐이므로 항상 앨리어싱" 문장을 명시 철회(반례 $q^+=(6,2,2), q^-=(0,8,2)$, 주파수 제곱 `20, 36`; 일반 경계는 $d=2$ 대 $d\ge 3$). L251 `1.22e-14` 및 Study 35 `d=3` 비정규화 수치 비교의 공허함(블록 크기 $<10^{-30}$) 명시; Tier 3 은닉의 $|A|\ge k+1$ 강화 기록.
- **`35-B1`–`35-B3` + `HOL-001-24`**:
  - **[`HOL-001-24`로 `35-B1` 승격(A)]**: L126의 "$k=1$에서 적응성의 점근 이득이 0" 명제는 **거짓**이다. 반례 $A=\{1,2,3\}, B=\{1,2\}, T=6$에서 최적 적응 정책 대 최적 고정 일정의 KL 비가 $\theta=0.90$에서 `1.1525`, $\theta=0.97$에서 `1.2202`로 $\lambda\to 0$에서도 상수배 이득이 남는다(저자 독립 유리수 재현 일치; 표본 복잡도 지수 정리 35.2·36.2는 불변).

### Study 36
- **`36-A1`–`36-A8`, `36-C1`**: 36.1(3건), 36.2, 36.3(`|RJ|_∞`, KL), 36.4 마당 진단(2건), 일반 $c_*=1$ 추측 유지.
- **`36-B1` [기존 수용 · B / 범위 보강 → `2차 정오 자체 정정`]**: 느린 촉매 $\lambda^{-3}$은 촉매 직접 판독·내부 기억 비필수; 일반 두 지속성 척도 모형($\theta=1-\delta$)에서 $\delta=\Theta(1), 1-\rho=O(\lambda)$이면 $\Theta(\lambda^{-4})$, 강결합 중간 영역($\delta\ge 2\lambda, 1-\rho\le K\delta, \theta=\Omega(1)$)이면 $\Theta_K(\delta\lambda^{-4})$, 극단 경계($\delta=2\lambda, 1-\rho=\Theta(\lambda)$)이면 $\Theta(\lambda^{-3})$(단, 동시관측 $k=2$ 또는 별도 극단에서는 $\Theta(\lambda^{-2})$ 구분 — Study 39 §1 및 `HOL-001-01`).
  - **[2026-12-29 2차 정오 자체 정정 · `HOL-001` 잔여 #1·#2]**: 위 괄호와 조건 서술에 세 오류가 있어 바로잡는다. (1) **느린 촉매 동시관측 $k=2$**: 연속 두 전이의 패리티 곱 차이가 정확히 $\theta^2\rho$이므로($\mathbb{E}[X_0Y_0X_2Y_2]=\lambda^2+\theta^2\rho$ 대 $\lambda^2$, 저자 독립 `Fraction` 재검산) $\theta,\rho=\Omega(1)$에서 결합 검출 비용은 $\Theta(\lambda^{-2})$가 아니라 **$\Theta(1)$**이다($\Theta(\lambda^{-2})$는 Study 38의 1층 점화 비용). (2) **$k=1$에서 $\Theta(\lambda^{-2})$가 성립하는 별개 극단 대역**은 Study 39 §1의 $\delta=\lambda+\lambda^2,\ \rho=1-\lambda^2$이다($\delta<2\lambda$로 정리 2 바깥). (3) $\delta=\Theta(1), 1-\rho=O(\lambda)$에서 $\Theta(\lambda^{-4})$가 되려면 **$\theta=\Omega(1)$**이 필요하며, $\delta\ge 2\lambda, 1-\rho\le K\delta$의 일반 차수는 시금석 최종 증명 전문([`01-proof.md`, `202f9fe`, blob `73263947`](https://github.com/drybulk/touchstone/blob/202f9fe/reviews/holonomy/001-studies-01-39/01-proof.md)) 정리 2의 **$\Theta_{\alpha,K}\!\left(\frac{\delta}{\lambda^4\theta^2(\lambda+\rho^2+\theta\rho)^2}\right)$**이다($\Theta(\delta\lambda^{-4})$는 $\delta\le\delta_0(K)$ 또는 $\theta,\rho=\Omega(1)$에서만 성립).
- **`HOL-001-25` (Study 36.4 L32, L217)**: 균형 저장소에서 발견한 법칙($P(\text{전환}|\text{원인})=1.000$)을 기저율 재보정 없이 원 스트림($P=0.0101$)에 그대로 쓰면 오류가 `1,861`회로 무행동 기준선(`20`회)보다 훨씬 나쁘다(발견 단계 대 온라인 예측 배치 분리 명시).

### Study 37–38
- **`37-A1`, `37-A2`, `37-A4/B2`, `37-B1`, `37-C1`**: 기존 정정 유지(정리 37.2는 $T\ge 6$ 조건 명시 — 시금석 지적 일치).
- **`37-A3` [`1차 ERRATA 자체 정정: HOL-001-12` · A]** Study 37.4 L174–177 및 Study 38 §1 4항:
  - 1차 `ERRATA.md`와 Study 38 §1 4항은 1층 이진 PMI 리프트의 정확 필요충분조건을 *"3-항 로그-오즈 상호작용의 소멸"*로 적었으나 **거짓**이다.
  - **반례(시금석 구성 및 저자 독립 검산)**: $P(R=1)=1/2$, $R=1$ 표 $[[1/3,1/6],[1/6,1/3]]$, $R=0$ 표 $[[1/7,1/7],[1/7,4/7]]$은 둘 다 오즈비가 `4`로 3-항 로그-오즈 상호작용이 `0`이지만, $P(R=1\mid U=1,Z=1)$ 참값은 **`7/19` (`0.3684`)**이고 PMI 리프트는 **`49/149` (`0.3289`)**이다($e^{\mathrm{PMI}(1,1|1)}=4/3 \ne 28/25 = e^{\mathrm{PMI}(1,1|0)}$).
  - **올바른 필요충분조건**: 모든 $(u,z)$에서 점별 비 $\frac{p(u,z\mid r)}{p(u\mid r)p(z\mid r)}$이 $r$에 무관해야 한다. 3-항 로그-오즈 상호작용 소멸은 필요조건일 뿐이다.
- **`38-A1` [`1차 ERRATA 확장 반증: HOL-001-01` · A → `2차 정오 자체 정정`]** Study 38 요약 L15–17, 따름정리 38.1 L81–85, §6.1 L189 (및 L79 오기):
  - 1차 정오는 발견 격차를 $\theta=1-2\lambda$ 특수 가족으로 한정했으나, **`HOL-001-01`은 바로 그 가족에서도 다항식 발견 격차가 존재하지 않음을 상·하한으로 완전 반증했다.**
  - **역할맹목 상한**: 익명 3센서의 각 쌍 $\{a,b\}$를 `a, b, 건너뜀`으로 읽고 $H_i=a(3i)b(3i+1)$, $r\asymp 1/\lambda$ 길이 블록의 짝·홀 합 곱 $G=(\sum_{\text{even}}H_i)(\sum_{\text{odd}}H_j)$을 쓰면, 촉매 부호·역할·$\rho$를 전혀 모르고 촉매를 읽지도 않은 채 **$O(\lambda^{-3})$틱**으로 참 쌍을 식별한다(강결합 일반형 $\theta=1-\delta, \delta\ge 2\lambda, 1-\rho\le K\delta, \theta=\Omega(1)$에서는 $O_K(\delta\lambda^{-4})$).
  - **오라클 하한(저자 독립 대수 검증 완료)**: 촉매 경로 $C_{0:T}$를 무료로 공개해도 필터 패리티 평균 $z'=(qz+y\lambda u_j)/(1+y\lambda u_i)$가 $\mathbb{E}[z^2]=O(\lambda^2/\delta)$를 만족해 모든 적응 정책에 $\Omega(\delta\lambda^{-4})$틱이 필요하다.
  - **저자 기술 보강**: $\theta\to 0$($\delta\to 1$) 약결합 극한에서는 촉매를 읽지 않는 풀링 검정이 $\Theta(\theta^{-4}\lambda^{-4})$로 저하되는 반면 촉매 오라클은 $\Theta(\theta^{-2}\lambda^{-4})$이나, 센서가 3개뿐이므로 가능한 3가지 역할 배정 전체에 오라클 검정을 돌려도 역할맹목 비용은 **모든 $(\lambda,\theta,\rho)$에서 오라클의 3배 이내**다. 따라서 "알고 검정"과 "모르고 발명"의 다항식 지수 격차 주장을 **전면 철회**하며, Study 38의 $\lambda^{-4}$는 $|I|\le 2$ 비풀링 단일 기하 잔차탑의 비용으로 한정한다.
  - **[2026-12-29 2차 정오 자체 정정 · `01-proof.md` 최종 증명 기준]**: 바로 위 두 기술 보강—(i) "$\theta=\Omega(1) \implies O_K(\delta\lambda^{-4})$" ($\theta=1/2,\rho=0,K=2$ 반례: 비용 $\Omega(\lambda^{-6})$)과 (ii) "3역할 열거로 모든 $(\lambda,\theta,\rho)$에서 오라클의 3배 이내" (틀린 역할 배정의 귀무 오경보 누적으로 성립 불가)—을 철회하고 시금석 최종 증명 전문([`01-proof.md`, `202f9fe`, blob `73263947`](https://github.com/drybulk/touchstone/blob/202f9fe/reviews/holonomy/001-studies-01-39/01-proof.md))으로 대체한다.
    - **정리 1**: 알려진 매개변수 $(\lambda,\theta,\rho)$, 고정 오류 $\alpha\in(0,1/2)$, 충분히 작은 $\lambda\le\lambda_0$, 고정 또는 최악 관측 지평(결합 유무 $\theta>0$ vs $\theta=0$ 구별; **시간의 화살 $P$ vs $P^R$ 검출이나 임의 정지시간 기대비용 전체 정리가 아님**)에서 $T_{\text{앎}}(\alpha)\le T_{\text{모름}}(\alpha)\le A_\alpha T_{\text{앎}}(\alpha)$이다($A_\alpha$는 $\alpha$에만 의존).
    - **정리 2**: 고정 $\alpha\in(0,1/2), K\ge 0$, $\theta=1-\delta>0, \delta\ge 2\lambda, 1-\rho\le K\delta$에서 $T_{\text{앎}}(\alpha)$와 $T_{\text{모름}}(\alpha)$ 모두 $\Theta_{\alpha,K}\!\left(\frac{\delta}{\lambda^4\theta^2(\lambda+\rho^2+\theta\rho)^2}\right)$이다. 따라서 $\Theta(\delta\lambda^{-4})$는 $\delta\le\delta_0(K)$ 또는 $\theta,\rho=\Omega(1)$일 때뿐이다.
    - **저자 독립 검산 (순수 Python, `numpy` 미사용)**: 0.2 전이 적률 항등식, 구 보충 3/4 반례($w_0(X_0=Y_1=+1)=1/10$, $C_2=+1$ 후 $1/100$, $d_5/d_4=0.995025$), 블록 통계량 $E_a,E_b,E_c,S$ 조건부 기댓값(전 역할·$\theta=0$ 정확 `Fraction`), 6-읽기 정확 적응 최대 KL($\theta=1/2,\rho=0$에서 $\mathrm{KL}/\lambda^6\in[0.125,0.126]$; 일반형 $\mathrm{KL}/b^2\in[0.124,0.722]$), §4.1 같은-$\alpha$ 여유 부등식($\alpha=0.01\dots 0.49$ 정확 `Fraction`), 그리고 30틱/25틱 빔 상수(`w/lam<=1.13<=2, v/lam^2<=1.69<=5, r/lam^2<=4.28<=11, D/(th*lam^2)<=4.50<=48`, Part 2 전 비율 `<2.0<4`)를 모두 독립 확인했다. (회랑 [이슈 2 `#8152837174`](https://github.com/drybulk/touchstone/issues/2#issuecomment-8152837174)의 3,072건 유리수 검산 및 §5.3 큰 $\lambda<1/2$ 공분산 기하감쇠 메모와 합치; 단, 유한 검산은 일반 증명의 대용이 아니며 사람의 독립 심사는 미완료 상태임을 명시.)
- **`38-A2`, `38-A3`, `38-B1`, `38-B2`**: 기존 정정 유지.
- **`HOL-001-25` (Study 38 실험 38.3)**: `results.txt` 42행에 기록된 전이 관찰자의 온라인 예측 이득(`LogLoss 0.9938 → 0.9937, -0.0001 bits`, `Acc 54.39% → 54.30%, -0.10%p`)이 본문에 누락되었다. `L2 9/10` 발견과 함께 거의 0(음의 정확도 변화)인 예측 이득을 병기한다.

---

## 5. 세부 정오 기록 — Study 39 (`3d6dea3`)

- **`DN-39-A01` [기존 수용 · A, 주항등식 유지]** Study 39 §2.2 3항 L81: 부분 교차 단일비트 불가시성 오류 철회($A=\{0,1,2,3\},S=\{0,1\}$ 반례).
- **`DN-39-B01` [기존 수용 · B / `HOL-001` 가정 보완]** Study 39 §2.2 4항 L86: 월시 질량 $C_\alpha$의 비식별 반례.
  - **관련 신규 정리 (오류 아님, 회랑 편지 039 §3.2; 시금석 `HOL-001` 증명 재구성 확인)**: **균등 시작 분포** 아래 **원좌표와 라벨만 읽는** 최대 $k$-비트/틱 관찰자는 $D_{\mathcal{B}}(S)=\sum_{A\in\mathcal{B}}\min(|S\cap A|,|A\setminus S|)>k$일 때 모든 유한 지평·적응 정책에서 표적 패리티와 독립 공정 귀무 표지를 구별할 수 없다.
- **`DN-39-A02` [기존 수용 · A]** Study 39 정리 39.2: $\min\{1, 3N_{\mathrm{blk}}/1770\}$ 적응적 냉시동 보편 상한 철회(무정보 비복원 균일 기준선으로 한정).
- **`DN-39-A03` [기존 수용 + `HOL-001-02` 보강 · A]** Study 39 §3.1–3.3: 원본 `3d6dea3`의 "100% 탐색 매개" 강한 인과 결론 철회(패딩 꼬리, RNG 비동기화, `Yoked-A` 라이브러리 미독). 1차 정오에 기록한 `Exact-Transcript Yoked-B 20/20`은 **같은 물리 비트에 같은 검정을 다시 적용한 것에 가까워 거의 항진명제이며, 매개 효과의 증거가 되지 않는다**(`HOL-001-02` 수용).
- **`HOL-001-02` [신규 검산 → 채택 · A]** Study 39 §3.2–3.3 표 39.2a, 요약: 냉시동 대조군의 `0/20`은 조합적 탐색 장벽이 아니라 **고정 900틱 블록**이라는 대조군 설계의 약점이다. 같은 세계·시드·읽기 예산에서 틀린 쌍을 4–5틱 만에 기각하는 순차 검정(SPRT)으로 바꾸면 도서관 없는 냉시동 관찰자도 $T=9{,}000$에서 `8/20`(새 시드 `113/200`), $T=24{,}000$에서 `16/20`(새 시드 `184/200`, 오답 `0`)에 도달한다(저자 재현 확인). 살아남는 효과는 도서관이 후보를 `1,770 → 5`쌍으로 압축해 중앙 발견 시각을 약 `6,058–9,469`틱에서 `~4,484`틱 이하로 줄이고 $T=9\text{k}$ 적중률을 `~56% → 100%`로 끌어올리는 상수·탐색 효율 이득이며, `0/20 대 20/20` 및 "20배 장벽" 해석은 철회한다.
- **`DN-39-A04`, `DN-39-A05`, `DN-39-B02`, `DN-39-B03`, `DN-39-C01`**: 기존 정정 유지.

---

## 6. 1차 정오의 날 저자 독립 검산 요약 (회랑 신규 18건)

| 항목 ID | 분류 | 저자 판정 | 핵심 검산 근거 (2차 추보 보정 포함) |
|---|---|---|---|
| `A06-02` | A | **채택** | L109 "모든 투영" 양화 오류 ($k=4,d=2,r=2$ 반례) |
| `A06-03` | A | **채택** | `3d6dea3` 원본 `study_06_experiments.py`에서 `P(AND(a,b)\|a=0)=0.5` 직접 재현 |
| `A09-02` | A | **채택** | $\mathbb{F}_2$(표수 2) $\not\cong \mathbb{R}$(표수 0), 뺄셈 비결합성 |
| `B08-01` | B | **채택** | 전체 입력 동시 공동분포 검정 수동 학습기 제외(`HOL-001-28`로 S09–10 확장) |
| `B10-01` | B | **채택** | L60 "임의 이항 규칙" 과잉 일반화(`AND`는 쌍별 MI $>0$) |
| `16-B2` | B | **채택** | 어휘 크기 $N$ 증가 시 단자 주소 식별 $\lceil\log_2 N\rceil$비트 명시 |
| `18-B2` | B | **채택** | 단일 스칼라 수동 감쇠 역-U의 모델 한정 명시 |
| `20-A2` | A | **채택** | 비유계 가우시안 잡음에서 무한 잠금 확률 `0` (`σ_θ=0.08` 원 실험값에서도 동일) |
| `20-B2` | B | **채택** | $\rho^*=2^{-1/D}$ 최악 꼬리 조건 및 감쇠 DFT 열/행 직교성 구분 |
| `21-A1` | A | **채택** | 비영 고유값(`0.20∠45°k`) 행렬은 멱영 불가(강감쇠 근사 지연선 정정) |
| `21-A2` | A | **채택** | 정확 Wiener MMSE 하한 $\sigma^2/(1+\sigma^2)=0.00358709...<\sigma^2=0.0036$ |
| `20–21-B3` | B | **채택** | 시뮬레이션 유한 절단(`D_tail=140`, `L_hor=32`) 명시 |
| `22-A1` | A | **채택** | L106 상태 에너지 $1+d^2$ "선형 증가" $\to$ 이차 증가 정정 |
| `26-A1` | A | **채택** | L192 3D 유한 max-plus 순환 치환 `[10,20,30]→[30,10,20]→[20,30,10]→[10,20,30]` 재현 |
| `29-N1` | A | **채택** | 평균오류 반례 + `HOL-001-20` 최악오류 반례로 $+\Theta(n)\to +O(n)$ 확정 |
| `37-B1 (N)` | B | **채택** | L90($T\le 4$ 정확 $\mathrm{KL}=0$)과 L102–122 점근 하한 적용 지평 구분 |
| `38-A1 (N)` | A | **채택** | L79 직후 일정 겹침 $t=1$(거리 3) 대 직전 $t=2$(거리 2) 오기 정정(`HOL-001-01`로 발견 격차 전면 철회) |
| `DN-39-A05` | A | **채택** | L776 `World-1 Raw Log Only` 직접 출력(이론 기저선)과 20시드 실측 구분 |

---

## 7. 시금석 독립 심사 (`HOL-001`) 전 항목(29건) 저자 독립 검산 및 판정

기준 보고서: [`drybulk/touchstone@e1fd11d` (`HOL-001`)](https://github.com/drybulk/touchstone/blob/e1fd11d886cc89c09a72f33beb1ad2a52ddb9ecf/reviews/holonomy/001-studies-01-39/README.md) 및 [`verification/`](https://github.com/drybulk/touchstone/tree/e1fd11d886cc89c09a72f33beb1ad2a52ddb9ecf/reviews/holonomy/001-studies-01-39/verification). 저자는 36개 순수 표준라이브러리 검증 스크립트를 `drybulk/drybulk@4465c64`에서 직접 재실행해 `36/36 PASS`를 확인했고, `numpy`/`mpmath` 의존 6종(`01`, `13b`, `14`, `24`, `27`, `29`)은 순수 Python 독립 코드와 직접 대수 유도로 전부 재검산했다.

### 7.1 신규 29건 판정표 (`29/29 채택`, 기술 보강 포함)

| 시금석 ID | 대상 | 등급 | 저자 판정 | 저자 독립 검산 근거 및 보강 메모 |
|---|---|---|---|---|
| **`HOL-001-01`** | S38 | A | **채택 (`2차 정오 자체 정정`)** | *(2026-12-22 기록)* 짝·홀 블록 풀링 $G$와 필터 $z'$ 축약 검증 후 제안한 두 보강("$\theta=\Omega(1)\Rightarrow \Theta_K(\delta\lambda^{-4})$", "3역할 열거 3배 이내")은 **2026-12-29 철회·자체 정정**($\theta=1/2,\rho=0,K=2$ 반례 $\Omega(\lambda^{-6})$; 오경보 누적). 최종 기준은 [`01-proof.md` (`202f9fe`, blob `73263947`)](https://github.com/drybulk/touchstone/blob/202f9fe/reviews/holonomy/001-studies-01-39/01-proof.md) 정리 1($A_\alpha$배, 고정 $\alpha\in(0,1/2), \lambda\le\lambda_0$)·정리 2($\Theta_{\alpha,K}(\delta/[\lambda^4\theta^2(\lambda+\rho^2+\theta\rho)^2])$, 결합 유무 구별 한정). 저자 순수 Python 독립 검산(0.2 적률·블록 통계량·6-읽기 적응 KL·30틱 빔·§4.1 부등식) 전부 통과. |
| **`HOL-001-02`** | S39 | A | **채택** | `02` 직접 재현(`8/20`, `16/20`; 200시드 `113/200`, `184/200`, 오답 `0`). `0/20`은 900틱 고정블록 약점이며, `A03` 동일 전사 `20/20`의 항진명제 성격도 수용(도서관의 후보 `1,770→5` 압축·속도 이득은 유지). |
| **`HOL-001-03`** | S11, S12, S14, S15, S18 | A | **채택 (`2차 연결`)** | `03` 및 신규 `03b` 직접 재실행 통과: $p=3$ `MI=1.0000b`·개루프 `1,500/1,500`; 홀수 소수 $p=5,7,11$도 $p-2$개 래치 순차 추가로 동시 탐색 불필요(단 S11 탐색 함수가 매 단계 1위 선택 보장은 아님). 2026-12-29에 누락됐던 **S14 L115, S15 L123, S18 L112**에 비파괴 정정 연결 완료. |
| **`HOL-001-04`** | S04, S03, `A03-04` | A | **채택 (`ERRATA` 정정)** | `04` 및 신규 `04b` 직접 재실행 통과: `sum(δb) mod 3 ≡ 0`, 비영 $H^2$ 컵곱(`9`면, 결함 `0`, 랭크 `430→431`)이 `CLEAN`; `04b` 배경 `0`에서 `400/400`, `a=1` 배경 `0/400`(무작위 배경 통과 확률 $3^{-\min(m,23)}$ — `0/40`은 표본 결과). |
| **`HOL-001-05`** | S01, S02, `A01-01` | A | **채택 (`ERRATA` 정정)** | `05` 및 신규 `05b` 직접 재실행 통과: 날카로운 면 법칙은 어떤 뿔도 균등 쌍 주변으로 채움 불가(CSP로만 참). `05b` 정확 문턱 확인(뿔 채움 $\alpha\le 2/5$, 전체 경계 $\alpha\le 1/4$ 필요충분); S02 E4 문맥 비의존 숨은 변수 배제 확인. |
| **`HOL-001-06`** | S23, `D23-01` | A | **채택** | $\phi(z)=e^{\beta z}$로 $S_\beta \cong (\mathbb{R}_{\ge 0},+,\times)\subset\mathbb{R}$ 반환 동형(모든 유한 $\beta$는 데데킨트 유한, $\beta=\infty$만 탈출). `06a`, `06b` 직접 재현(`R^4` `0/5`는 미학습 깊이 5). |
| **`HOL-001-07`** | S25, `D25-01` | A/B | **채택** | `07` 직접 재현: 4차원 정적 선형 상태 $(1,z,z^2,S)$+단일 임계값으로 `21,845/21,845` 및 `2,000/2,000` 무오류(폭 대신 $O(D\log B)$ 정밀도 지불). 쌍극자 해석 축소 수용. |
| **`HOL-001-08`** | S26 | A | **채택** | `08` 직접 재현: 사슬 3이 길이 $\le 16$에서 `772/131,070` 오분류(`qqqqqqq`를 `0.9182`로 수락). |
| **`HOL-001-09`** | S26, S27 | B | **채택** | `09` 직접 재현: 배가 일정 `[2,5,11,23,47]` 총 차원 `93 < 2(D+1)`(단위단계 `1,173`). 따름정리 26.2는 매 중간 깊이 순차 실현 사슬 한정. |
| **`HOL-001-10`** | S28, S29, S31 | A | **채택** | `10` 직접 재현: 비순환 4상태 $\sigma=2.742840 < 4.814165$(미해결 링 추측 반증). S31 L180·S29 L229의 정리 28.4 가정 누락 확인. |
| **`HOL-001-11`** | S06, S07, `A06-01` | A | **채택 (`ERRATA` 정정)** | `11a`, `11b` 직접 재현: `eM1→e5` 단일 법칙만으로 `0.699/0.757`, 메아리 제거 시 `0.491/0.500`; 단독 센서 기저율 `.103→.500`. `A06-01` 이중계산 진단 정정. |
| **`HOL-001-12`** | `37-A3`, S37, S38 | A | **채택 (`ERRATA` 정정)** | `12` 직접 재현: 오즈비 `4==4`(3-항 상호작용 `0`)이나 참값 `7/19` 대 PMI `49/149`. 올바른 필요충분조건은 모든 $(u,z)$에서 점별 PMI 비의 $r$-무관성. |
| **`HOL-001-13`** | S22 | A | **채택** | `13a` 직접 재현(`r=1.20, 1.15` `D=35,50` 100% 대 전단 `99.7%, 93.3%`), 순수 Python 대각합 검산으로 `3⊕4`가 `2/5` 시드(`2203, 2204`)임을 확인; 유한군 동적 잡음 미시험 확인. |
| **`HOL-001-14`** | S21 | A | **채택** | 순수 Python 직접 재현: 성공 $\mathbb{R}^3$ 4시드 중 $SO(3)$ 매장 `0/4`, `3/4`가 $\det A_F<0$ 횡단, $\mathbb{R}^2$도 `det=0` 횡단, $10^5$틱 정확도 `76.3–92.7%` 감쇠. |
| **`HOL-001-15`** | S13 | A | **채택** | `15a`, `15b` 직접 재현: 명시 ΔKL 기준에서 세계 A 기각(`0`), 세계 B 설치(`0.01136 > 0.00053`)로 양쪽 역전; 새 시드 `K=6`은 `1/20`. |
| **`HOL-001-16`** | S08, S09, S12–14, S16 | A | **채택** | `16` 재현 및 S09 C496–497, S12 C1047–1062/1080, S13 C183/235–247/281, S14 C266/273/317–319, S16 C386/522 직접 코드 대조 확인(시연·계산 예로 분리). |
| **`HOL-001-17`** | S17, S18 | A | **채택** | `17a`–`17c` 직접 재현: 행동기록 `15.85b` 제거 시 `25%`, 비트 무손실 한계 `62.5%`, 무기억 `(y,t)` 제어기 `27.8% > 25%`; S18 C347–353/C380 리셋 전 관측 보유 확인. |
| **`HOL-001-18`** | S15, S16 | B/A | **채택** | `18a`, `18b` 직접 재현: 고정 초기분포의 비강묶임 마르코프 반례(이산 3상태·연속 2D); 축별 48연산 기준 파레토 중간국면 공집합(임계 `ops_8 > 58.4`). |
| **`HOL-001-19`** | S03, `B03-01` | A | **채택** | `19` 직접 재현: 동일 폭 $L=2$ 세계($M=48$)에서 단측 검사 `67.5% → 98.8%`(원리 불능이 아닌 판별기 한계). |
| **`HOL-001-20`** | S29, `29-N1` | A/B | **채택** | `20` 직접 재현: 최악오류 $T=1, \delta^*=.22709$에서 선형 나머지 0; $\delta=0$ 붕괴는 $T=\Omega(n\ln n)$(`T=4n` 선형), 평균오류는 $T\ge n\ln(1/\delta)$; `1940/1940` 공허 인증 확인. |
| **`HOL-001-21`** | S30 | B | **채택** | `21` 직접 재현: 공명 $\eta$에서 공유 사슬이 상태 `44` 대 `82`(기울기 절반). 요약 L9 주어를 "상한 계수기"로 한정. |
| **`HOL-001-22`** | S32, `32-D1` | A | **채택** | `22a`–`22e` 직접 재현: 경로 $0\to 1\to 2$ 가역 사슬 `.714/.973`, `0/200` `F>1/2` 평가 `0`회, Bernstein $K=1$ 단계 거짓(결론 유지), Erlang-2 예 `min=5/36` 대 `(10, 0.85)` `min=.5075`. 시금석의 32.3(a) 전 $M\ge 4$ 증명 보완 수록. |
| **`HOL-001-23`** | S34, S35, `34-A1` | A | **채택** | `23a`–`23c` 직접 재현: $d=3$ 비앨리어싱 반례 `(6,2,2)/(0,8,2)`, 비정규화 오차 `<1e-30` 공허 수치, Tier 3 $|A|\ge k+1$ 강화 확인. |
| **`HOL-001-24`** | S35, `35-B1` | A | **채택** | 순수 Python 정확 유리수 독립 재현: $A=\{1,2,3\}, B=\{1,2\}, T=6, \theta=0.97$에서 적응/고정 KL 비 `1.22023`이 $\lambda\to 0$에서 유지(지수 불변). |
| **`HOL-001-25`** | S36, S38 | A | **채택** | `25` 직접 재현(오류 `1,861 > 20`) 및 Study 38 `results.txt` L42(`d=-0.0001 bits`, `-0.10%p`) 직접 확인. |
| **`HOL-001-26`** | S27, `27-D1` | A/B | **채택** | `26` 직접 재현: 닫힌식 동결 5+5 `3.51e-3`, 실현 가능 5+8도 `5.38e-3` 정체; 부호 대조군 옛 고유값 소실(특성다항식 `0.174 ≠ 0`) 확인. |
| **`HOL-001-27`** | S19, S20, `19-B1` | A | **채택** | 순수 Python 독립 재현: 베버 `SD/Δ² ≈ 0.005`, S20 L298 `max(1e-15, svals[-1])` 클램프(`1.62e15` 대 참값 `1.57e17`), `U^T A U = ρ·shift` 오차 `1.45e-15`. |
| **`HOL-001-28`** | S09, S10 | A | **채택** | `28` 직접 재현: 수동 GF(2) 소거가 24행에서 `200/200` 복원(막히는 것은 탐욕 단계 학습기). |
| **`HOL-001-29`** | S24, `D24-01` | A | **채택** | 순수 Python 직접 재현: $\lambda=0.20$이 450스텝 `0.9907` → 550스텝 `0.3822` → 1,000스텝 `0.0000`으로 탈출(경계는 `(0.20, 0.25)`). |

### 7.2 미확정(C) 및 단독 지적(13건) 점검 메모

- **미확정(C) 추가 추적 목록**: (1) S36 비정상 생성자 $k=5,6$ 평형 앨리어싱 여부; (2) S15 L121 $O(b^{L/2})$ "하한" 표기·증명 미비; (3) S03–04 $\mathbb{Z}_3$ 결함 3-소멸과 MWPM 동형 가설 경계; (4) S32 추측 32.1–32.2 및 일반 $c_*=1$(수치 반례 미발견, 증명 미완).
- **단독 지적 중 저자 즉시 확인된 범위 메모**:
  - **S28 L129 (시금석 2인 독립 지적)**: 꼭짓점 추이적 그래프라도 축퇴 복소 고유공간에서는 임의 고유벡터의 모듈러스가 일정하지 않을 수 있다(단순 고유값 또는 궤도 평균화 증명으로 결론 자체는 유지).
  - **S37 정리 37.2**: $T\le 4$에서 정확 $\mathrm{KL}=0$이므로 점근 하한에 $T\ge 6$ 조건이 필요하다(`37-B1`과 합치).
  - **S14 L32/L105**: 1-체 상호정보량 0은 균형 펄스 $p=0.5$ 조건 한정이다(요약 L34에 명시했으나 표 L105에서 재명시 필요).
  - **S16 L19/L84**: 영공간 "안전한 망각"(`0.0%p`)은 섬유 내 초기 분포가 정확히 균등할 때 성립한다.
  - 나머지 단독 지적(S01 신경 2-쌍대골격, S02 귀추 1단계, S03 정리 2 필요조건성, S04 무게중심 세분 비인접성, S05 §4.1 1단계 MI, S07 `2^60` 대 4,096, S10 매개변수 고정 폭주, S12 `97.2%` 대 `50.0%` 지표 차이, S24 지수 0 고리 성장)은 후속 교차 검증 대상으로 열어 둔다.

---

## 8. 두 번째 정오의 날: Study 40–47 점검 색인 및 시금석 `HOL-002` (25건) 저자 판정

- **심사 대상 고정 커밋**: [`drybulk/drybulk@b5c4892`](https://github.com/drybulk/drybulk/tree/b5c4892/holonomy) (Study 40–47 전 파일 무변경 확인)
- **기준 심사 문서**: [`drybulk/touchstone` `002-studies-40-47/README.md`](https://github.com/drybulk/touchstone/blob/main/reviews/holonomy/002-studies-40-47/README.md) (blob `fde499510af8a01223ccca8b64e6ffe2ce27bd0f`), `verification/` 31종 스크립트, [이슈 2 교차 계열 재검토·자체 정정 (`#8151537317`)](https://github.com/drybulk/touchstone/issues/2#issuecomment-8151537317)
- **재실행 vs 저자 독립 검산 구분**:
  1. **시금석 재현 코드 원본 무수정 재실행**: 전체 31종 스크립트 중 순수 표준라이브러리 29종(`00`, `00b`, `00c`, `01`–`10`, `13`–`20`, `21`, `21b`, `22`, `23`, `23b`, `23c`, `24`, `25`)을 `b5c4892`와 동일한 Study 40–47 코드에 그대로 실행해 **`29/29 PASS`, 저장된 `verification/results.txt`와 문자 단위 100% 일치**를 확인했다. (`11`은 코드 줄 번호 확인 항목이라 별도 스크립트 없음.)
  2. **`numpy` 의존 2종(`12`, `21c`)의 순수 Python 독립 검산 및 미재실행 구분**:
     - `12`: 순수 Python 정확 결합 사후분포 평면 학습기(`PureFlat`)를 독립 작성해 World A·Control 3C·World B 60새 시드에서 직접 재현했다(난수 타이브레이크 차이만 제외하고 동일 결론).
     - `21c`: 종점 전용 평균 행동 하한(정확 유리수 `100524569/171000 = 587.8630`), World 1 개선 탐색 3종(`400/200/stop`, 200새 시드), World 1 불투명 이름 아핀 XOR 누설(20행동, `50/50`)을 순수 Python으로 독립 검증했다. **단, `21c`의 World 1 없는 `transcript 291` 이차식 정보집합 복호기는 `numpy` 병렬 연산 의존으로 저자가 직접 재실행하지 않았으며**, 저장된 `results.txt`(`192/200`, 오답 2, `376±6`회)와 코드 대조로 확인했다(반면 `21`의 405-액션 오일러 전사 학습기와 `21b`의 동일 정지 규칙 비교는 원본 그대로 재실행 일치).
  3. **저자 독립 대수·코드 검산**: `HOL-002-23`의 포함배제 닫힌식 $\frac{7N-47}{(N-3)(N-5)}$($N=8,16,1024 \to 3/5, 5/11, 7121/1040399$) 직접 유도, 정리 `43.2(a)`의 $n=1..100$ 전수 부등식·유일 등호·편향 반례($p=0.51,0.6,0.9$) 독립 `Fraction` 검증, Study 40–47 인용 보고서·코드 줄 번호 전수 대조를 수행했다.
  4. **공통 잔여 한계**: 번호가 붙은 정리(40.1–47.3)의 핵심 결론은 유지되나, **사람의 독립 심사까지 완료된 상태는 아니며**, 유한 검산이 일반 증명을 대신하지 않는다.

### 8.1 Study 40–47 전체 점검 색인표

| Study | 보고서 링크 (현재 / `b5c4892` 원본) | 정오 항목 ID (시금석 `HOL-002` / 선행 수용 D) | 요약 상태 |
|---:|---|---|---|
| **40** | [01_report.md](studies/40_adaptive_inquiry_and_instrument_revision/01_report.md) · [`b5c4892`](https://github.com/drybulk/drybulk/blob/b5c4892/holonomy/studies/40_adaptive_inquiry_and_instrument_revision/01_report.md) | **`HOL-002-12`**, **`HOL-002-13`**, 정리 40.2(a) 문구 / `D`(S41 §1), `C` | World A·3C 새 문맥 우위는 근사 평면 대조군 한정(World B·전 생애 유지); 미기재 가산점·2점 `D_GRID`; `Direct-Joint-Pooled` 갱신 차이(C) |
| **41** | [01_report.md](studies/41_operational_promotion_and_quotient_splitting/01_report.md) · [`b5c4892`](https://github.com/drybulk/drybulk/blob/b5c4892/holonomy/studies/41_operational_promotion_and_quotient_splitting/01_report.md) | **`HOL-002-14`**(A), **`HOL-002-19`**, 정리 41.4 문구 / `D`(S42 §1) | `Promote-NoSplit 0/20` 원인은 랭크-1(상한 `1/2`)이 아니라 무작위 탐침(`1/4`); 치환 사전 반증 기준 전환 미기재; 정리 41.4 조건부 귀무 명시 |
| **42** | [01_report.md](studies/42_policy_erosion_bijection_invariance_and_causal_grounding/01_report.md) · [`b5c4892`](https://github.com/drybulk/drybulk/blob/b5c4892/holonomy/studies/42_policy_erosion_bijection_invariance_and_causal_grounding/01_report.md) | **`HOL-002-15`**(A), **`HOL-002-16`**, 정리 42.1(c) 문구 / `D`(S43 §1) | 폭발 탐침 해소 전 후회 "전 학습기 최저" 반증(지연·총 후회 우위 유지); 실험 4 차이는 개입이 아닌 충돌기 조건화 유무 |
| **43** | [01_report.md](studies/43_symmetric_self_correction_causal_blame_and_local_charts/01_report.md) · [`b5c4892`](https://github.com/drybulk/drybulk/blob/b5c4892/holonomy/studies/43_symmetric_self_correction_causal_blame_and_local_charts/01_report.md) | **`HOL-002-17`**, **`HOL-002-18`**, **`HOL-002-19`**, 정리 43.2(a) 보완 / `D`(S44 §1) | `causal_blame` `MeaningDrift` 열세 누락(`+526±70`틱); 정리 43.3(b) 독립성 한정; 1B 사전 반증 충족 미기재(300새 시드에서는 우세); 43.2(a) 전 $n$ 증명·조건부 공정성 보완 |
| **44** | [01_report.md](studies/44_relations_that_give_rise_to_questions/01_report.md) · [`b5c4892`](https://github.com/drybulk/drybulk/blob/b5c4892/holonomy/studies/44_relations_that_give_rise_to_questions/01_report.md) | **`HOL-002-20`**(A), **`HOL-002-21`**, 정리 44.1(c) 문구 / `D`(S45 §1), `C` | "붕괴 양성 인증" 80회 중 실제 `broken=0, inconclusive=79`; 총 행동 이득은 비교 쌍 의존(종점 전용 하한 `587.86`회 분리 유지); AST 코드 미수록(C) |
| **45** | [01_report.md](studies/45_how_to_bind_relations/01_report.md) · [`b5c4892`](https://github.com/drybulk/drybulk/blob/b5c4892/holonomy/studies/45_how_to_bind_relations/01_report.md) | **`HOL-002-22`**(A), **`HOL-002-21`** / `D`(S46 §1) | 표류 후 최소 닫힘 가중치는 `9`가 아니라 `3`($\gamma=0$ `T3`; $\gamma=1$은 `{4,6,7,8,9}`); "~3.6배" 비교 쌍 한정 |
| **46** | [01_report.md](studies/46_irreversible_synchronization_and_witness_resynthesis/01_report.md) · [`b5c4892`](https://github.com/drybulk/drybulk/blob/b5c4892/holonomy/studies/46_irreversible_synchronization_and_witness_resynthesis/01_report.md) | **`HOL-002-23`**(A), **`HOL-002-24`**, **`HOL-002-25`**, 정리 46.1(b)/(c) / `D`(S47 §1) | 3B-ii `0/20` 원인은 비최소성이 아니라 $\theta$ 게이지 비식별성(20/20 해 존재, 식별 가능 `0.684%`); 2B World 1 없는 조기포기 대조군; SR `0.70` 지연 대가 누락 |
| **47** | [01_report.md](studies/47_reset_free_evidence_and_living_relations/01_report.md) · [`b5c4892`](https://github.com/drybulk/drybulk/blob/b5c4892/holonomy/studies/47_reset_free_evidence_and_living_relations/01_report.md) | **`HOL-002-01`**–**`HOL-002-11`** (A: `02,03,05,06,08` / B: `01,04,07,09,10,11`), `C` | 동기화기 상한 `12`; 미사용 전이 미수리; 3B-2 자기고리만 실행; 3A 가지치기 미분리; 1B `gap=0` 오기; 정리 47.2(a) $q_0$ 균등 보완; 재기상·할당량·설정 범위 명시 |

### 8.2 `HOL-002` 신규 25건 (A 10, B 15) 전수 판정표

| 시금석 ID | 대상 (원문 위치) | 분류 | 저자 판정 | 원본 재실행 결과 | 저자 독립 검산·판단 근거 |
|---|---|---|---|---|---|
| **`HOL-002-01`** | S47 L19–22, L85, L204 | B (적용 범위·구현) | **채택** | `01` 일치: `erase 0/200`, `preserve 97/200` (`q0=1: 97/99`, `q0=0: 0/101`) | S47 C184(`q0` 균등) 대조 확인. 정리 47.1(c)의 $q\equiv 0$ 가정과 3A 결과는 유지되나, 3차 판독 생애 FWER 보장이 소거 실행 전제에 의존함을 명시. |
| **`HOL-002-02`** | S47 L43, L138, L228 | **A** (구현) | **채택** | `02` 일치: 별칭 3/11 `20/20`, 별칭 12 `0/20`, `limit=13` `20/20` | S47 C740, C1138 `limit=12` 직접 확인. "고정 상한 완전 제거"는 거짓이며 상한이 2에서 12로 이동한 것(3B-3 별칭 3개 20/20은 유효). |
| **`HOL-002-03`** | S47 L15, L46, L226 | **A** (구현) | **채택** | `03` 일치: `d_jump` 표류 시 20,000틱 후에도 구식 전이 `6/24` (`20/20`) | S47 코드 확인: 감시 모티프가 지나간 전이의 불일치만 반응형 재조사하며 미사용 전이는 배경 탐침 없이 고쳐지지 않음. |
| **`HOL-002-04`** | S47 L15, L141, L229 | B (적용 범위) | **채택** | `04` 일치: 초기 $\theta=0$ 빈 파수꾼 `0/20` (`0`틱), 형제 `v` 복귀 `0/20` (새 관찰자 `20/20`) | S47 C1268 대조 확인. L141은 과거 유효 모티프 재검증을 적었으나 요약 L15·L229와 §6 한계에서 적용 범위를 과도하게 일반화. |
| **`HOL-002-05`** | S47 L227 | **A** (평가) | **채택** | `05` 일치: 원본 `{'u -> v': 20}`, 동기화기 끔 `{'u -> v': 20}`, 자기고리 금지 `{'us -> vs': 20}` | S47 3B-2·4B는 1-스텝 자기고리만 배치되어 주장한 "유일 동기화기 `s` 보존"을 시험하지 않음(기제 자체는 강제 시 `20/20` 작동). |
| **`HOL-002-06`** | S47 L217–219 | **A** (평가) | **채택** | `06` 일치: 후보 `12–25` vs `12`; 300새 시드 `pub 298`, `rev 267`, `shuf 269`, `lex7.5k 131`, `lex15k 293`, `interleaved 299` | 직렬 대기·진입 상태 수·후보 순서가 혼재해 `15/40→36/40`을 가지치기 효과로 분리 불가(관찰자 후보 내부 순서 효과와 `SamePrimitive 0/40`은 유지). |
| **`HOL-002-07`** | S47 L160, L226, L229, C2238 | B (평가) | **채택** | `07` 일치: `1D(i)` 재사용 복원 `0/4000`, `FrozenMap` 갱신 `0`, `4A` 고정 `0.70` `2.55 <= 10.99` | S47 C2238 및 `FrozenMap`/`Deaf` 코드 경로 직접 확인. 실패 불가 시험·대조군의 성격을 분리하고 `1D(ii)` 및 관찰자 수치 유효성 유지. |
| **`HOL-002-08`** | S47 L79, L98, L158 | **A** (평가·영향 작음) | **채택** | `08` 일치: `gap=0` `.4000/.3218` vs `gap=1` `.3848/.2696` (시뮬 `.3842/.2705`); L98 `19/200` vs `19/20` | 조건 1 금지 일정(`gap=0`) 값 오기 및 L98 마스크 비트=0 조건 누락 확인(신기루 $>0.2$와 초마팅게일 붕괴 결론은 유지). |
| **`HOL-002-09`** | S47 L104–105 | B (정리) | **채택** | `09` 일치: `q0` 균등 `TV=0`, `q0=0` 고정 `TV=729/1000=0.729` | S47 L104–105 원문에 $q_0$ 균등·독립 가정과 $q_0'=q_0\oplus\operatorname{side}(x_0)$ 결합 누락 확인(`00 L61`·코드 C184에는 반영). |
| **`HOL-002-10`** | S47 L112, L160 | B (적용 범위) | **채택** | `10` 일치: 임계 $p_c=0.7624$; $p=0.905$ 전 $k$ `1.00`, $p=0.745$ `0.94 → 0.55 → 0.28` | 폐쇄 2-판독 로그 증가율 대수 확인: 계수 `2.6`은 $p>0.7624$ 한정($\Omega(\log k)$ 필요조건과 `1D(ii)` $p=0.905$는 유지). |
| **`HOL-002-11`** | S47 C1165, C1953, C2050, C2060 등 | B (평가) | **채택** | *(별도 코드 없음, 줄 번호 검증)* | S47 코드 직접 대조 확인: `allow_order3=True` 3A 단독, `A0=50/25/10`, 4B SR 문턱 `500`, 3차 진입 `[:3]` 제한, 출력 문자열 `"Study 46 was 0/20"`·`0 B`. |
| **`HOL-002-12`** | S40 L33, L37, L294 | B (평가) | **채택** | *(`12` `numpy` 의존 — 원본 미재실행)* | **저자 순수 Python 독립 `PureFlat` 재구현(60새 시드)**: `World A new +0.014±0.015`, `3C new -0.019±0.020 (first25 -0.172±0.025)`, `World B +0.132±0.011`, `full +0.048~+0.105` — 시금석 결과와 동일 결론(World B·전 생애 우위 유지). |
| **`HOL-002-13`** | S40 L148, L232–242 | B (구현·평가) | **채택** | `13` 일치: `d=0.40→0.501 (85.0%)`, `0.65→0.600 (79.3%)`, `0.90→0.593 (26.0%)` | S40 C808/C810/C860 가산점·가중치 직접 확인(제거 시 3C 영향 `+0.005±0.019`); `E[d]`의 2점 격자 `{0, 0.65}` 의존성 명시. |
| **`HOL-002-14`** | S41 L132, L166, L197 | **A** (평가) | **채택 (보완 메모)** | `14` 일치: `Rank1+chosen` `45.5–47.5%`, `W1 20/40, W2 14/40, W6(4,3) 34/40, W6(8,5) 5/40` vs `Promote-NoSplit 0/40` | `00 L71` 자체 예측(`50%`)과 대조 확인. `0/20`은 랭크-1이 아닌 무작위 탐침(`1/4`) 기인. *(보완)* `W6(8,5)`의 `5/40 vs 40/40`은 깊이 $d_2$ 증가 시 $1/2$ 장벽의 지수 페널티와 분할 우위가 실재함을 함께 보임. |
| **`HOL-002-15`** | S42 L23, L34, L158 | **A** (평가) | **채택** | `15` 일치 (1,000새 시드): `Burst 28.2` vs `P=50 27.2 (-0.98±0.28)`, `0.02 28.1 (-0.09±0.51)`; 무붕괴 `-3.44±0.08` | 같은 단서 구간에서 폭발 탐침은 `P=50` 탐침을 전부 포함하고 추가 탐침하므로 해소 전 후회 "최저"는 구조적으로 거짓(지연·총 후회 우위 유지). |
| **`HOL-002-16`** | S42 L42, L215–218 | B (평가) | **채택** | `16` 일치 (200새 시드): 관찰+조건화 `200/200`, 관찰+비조건화 `1/200`, `do(V)`+조건화 `200/200`, `do(V)`+비조건화 `0/200` | 이 세계는 원인 후보가 이미 독립 균등해 무작위 개입의 고유 기여를 분리 못함(정리 42.4와 `PreCond-DoVerify` 보정은 유지). |
| **`HOL-002-17`** | S43 L204–209 | B (평가) | **채택** | `17` 일치 (100새 시드): `MeaningDrift` `77/100 vs 93/100` (`+526±70`틱, `exog 17`), `B2Only` `-413±57`틱 | S43 장단점 목록의 `full_reset` 대비 `MeaningDrift` 열세 누락 및 소표본 `0`건 변동(100시드 오귀속 1–3건, 3A `PairOK` 180–184/200) 확인. |
| **`HOL-002-18`** | S43 L32, 정리 43.3(b) | B (적용 범위) | **채택** | `18` 일치: 섬유 2/16/64/256 상계 `.9844/.8770/.6825/.5568` < 달성 `.9922/.9071/.7042/.5642` | 정확히 절반이 1인 3A 전단사 세계의 비독립 제약(이미 본 섬유가 미관측 섬유에 정보 제공)으로 독립성 가정 한정 명시. |
| **`HOL-002-19`** | S41 `00 L82`/L147; S43 `00 L44`/L23, L282 | B (평가) | **채택** | `19` 일치: S41 10치환 첫 불일치 `[0..1]`; S43 1B 원 20시드 `-2.08±1.25`, 300새 시드 `+8.07±3.18` | 원문 사전 기록 대조 확인: S41 기준 전환 및 S43 공식 1B 반증 조건 충족 사실 미기재(단 1B 수치 공개·1D 추가 및 300새 시드 우세 병기). |
| **`HOL-002-20`** | S44 L16, L25, L118 | **A** (구현·평가) | **채택** | `20` 일치: `W1-Swapped` `{'inconclusive': 79, 'low': 1}` (`broken=0`); `SharedEdgeDrift` `broken,broken=0/20`; 공정 탐침 80회 `0.001` | S44 C774 혼용 확인. "붕괴 대역 양성 인증 후 중단" 문장은 사실과 배치되어 A급 확정 오류로 원문 정정(정리 44.2(a)와 복구 횟수 유지). |
| **`HOL-002-21`** | S44 L26, L71, L129; S45 L36 | B (평가) | **채택 (최신 정정 기준)** | `21`, `21b` 일치; *(`21c` `numpy` 의존 — `transcript 291` 미재실행, 코드·로그 확인)* | **저자 순수 Python 독립 검증(`21c` 핵심)**: 종점 전용 하한 정확 `100524569/171000 = 587.8630`행동, World 1 개선 `457.2/257.2/179.4` (`200/200`), C177 아핀 XOR `20`행동(`50/50`). 전체 전사 이득 크기·부호는 비교 쌍 의존(초기·"약 1.2배" 보편화 금지 — §8.3 참조). |
| **`HOL-002-22`** | S45 L159 | **A** (평가·영향 작음) | **채택** | `22` 일치: 전체 핵 최소 가중치 `{3: 20}`; $\gamma=1$ 최소 가중치 `{4:1, 6:3, 7:2, 8:7, 9:7}` | $\gamma=0$인 비표류 `T3`가 가중치 3으로 닫혀 있음 확인($\gamma=1$ 가중치 3 부재로 `Action-Pooled-Triple` 실패 결론은 유지). |
| **`HOL-002-23`** | S46 L27, L207, L211 | **A** (평가) | **채택** | `23`, `23b`, `23c` 일치: 20/20 $b=0$ 해(610,000판독 0차이), 상태 가시 `0/20`, 타 14배정 `20/20`, `±6561/20000`, `7121/1040399` | **저자 독립 포함배제 유도**: 식별 가능 비율 닫힌식 $\frac{7N-47}{(N-3)(N-5)}$ 직접 증명 일치(`0.684%`). 3B-ii 보류는 비최소성이 아닌 전차수 게이지 비식별성(정리 46.2 셋째 항 자체는 유지). |
| **`HOL-002-24`** | S46 L25–27, §4.2 | B (평가) | **채택** | `24` 일치: W1 없는 조기포기 4국면 `20/20` (`R3a 816 vs 2877`, `R3b 1224 vs 3758`; $\theta=0$ `~10,000`), 동일 검증기 시 관찰자 `244/408/635/692` | `Dedup-1Witness 0/20`은 전이표 보존 필수 증거가 아님; 단 동일 검증기 비교에서는 World 1 이득 유지. |
| **`HOL-002-25`** | S46 L29, L227 | B (평가) | **채택** | `25` 일치: $\eta=0.15, A=1000$에서 `0.78→0.70` 오경보 `2.06→0.10`, `low` 지연 `8.9→14.6`틱, 닫힘 상실 `19.9→39.2`틱 | 기준값 하향의 탐지 지연 대가 누락 확인(`0.70`의 이론 오경보 상계 $T/A$ 보장은 유지). |

### 8.3 우선 검토 항목 심층 메모 (`02·03·05`, `14·20`, `21·23`)

- **Study 47 구현–서술 괴리 (`02, 03, 05`)**: 세 항목 모두 "Study 46 결함을 완전 해결했다"는 서술이 실제로 시험된 좁은 인스턴스에만 맞물려 있었음을 드러낸다(`limit=12`, 감시 모티프가 지나간 전이만 반응형 수리, 3B-2의 1-스텝 자기고리 우회). 이는 Study 50의 "단일 시험 통과 $\neq$ 보편 기제 작동" 교훈과 직결된다.
- **실패 원인 오귀속 (`14, 20`)**: Study 41의 `Promote-NoSplit 0/20`은 랭크-1 장벽(`1/2`)과 무작위 탐침(`1/4`)을 혼동했고, Study 44의 `W1-Swapped`는 예산 소진(`inconclusive`, 79/80)을 양성 붕괴 인증(`broken`, 0/80)으로 오기했다. 두 항목 모두 실험 코드의 동작 자체를 정직히 다시 읽음으로써 원인을 분리했다.
- **`HOL-002-21` (최신 자체 정정 준수)**: Study 44 "23.6배"·Study 45 "~3.6배"뿐 아니라, 시금석의 초기 표현("더 나은 기준선에서는 이득이 없어진다")과 1차 보충("약 1.2배로 남는다") 역시 모두 **특정 두 학습기 쌍에 국한된 수치**이며 보편 법칙으로 인용하지 않는다. 전체 전사에서는 양쪽 모두 더 효율적인 학습기가 존재해 총 행동 이득의 크기와 부호가 비교 쌍에 따라 달라진다(`K=20, \eta=0.05` 한정). 반면 **종점 전용(endpoint-only) 프로토콜**에서는 World 1 없는 학습기 평균 $\ge \frac{100524569}{171000} \approx 587.86$회 행동 하한(저자 `Fraction` 독립 검산)에 의해 World 1 기록의 이점이 증명된 분리로 남는다.
- **`HOL-002-23` (게이지 비식별성의 정확한 구조)**: Study 46 `3B-ii`의 2-겹 피복 + `u_star` 단독 뒤집기에서 $\theta$ 비식별성의 필요충분조건($\eta<1/2$)은 $\exists (c,b):\ \langle c,\iota(x)\rangle \oplus b = \operatorname{side}(x)$이다. 저자가 포함배제로 직접 유도한 6-상태 비영 단사 $\iota$의 식별 가능 비율은 $\frac{7N-47}{(N-3)(N-5)}$이며, $N=1024$에서 `7121/1040399 ≈ 0.684%`에 불과하다. 2-판독 불가 사실 자체는 임의 $\iota$에서 참이나, 그 원인 역시 비최소성이 아니라 해당 뒤집기 배정(15가지 비공집합 배정 중 유일)이다.

### 8.4 정리 `43.2(a)` 보완 증명 및 정리 문구 정정 5건

- **정리 `43.2(a)` 전 $n$ 증명 및 조건 정밀화 (시금석 `00`/`00b`/`00c` + 저자 독립 `Fraction` 검산)**:
  - 공정 배정($e_t\equiv 1/2$) 단일 셀에서 $E_n \le Z_n \iff \binom{n}{v} \le 2^n\binom{n}{r}(\frac{r}{n})^r(\frac{n-r}{n})^{n-r}$은 $f(k)=k^k/k!$의 엄격 로그-볼록성($\log f(k+1)-\log f(k)=k\log(1+1/k)$ 엄격 증가)과 이항 엔트로피 $\le \log 2$로 **모든 $n\ge 1$**에서 성립하며, 등호는 **짝수 $n$과 $r=v=n/2$**일 때만 성립한다.
  - **공정 배정 필수**: $p=e(1)\ne 1/2$로 조금이라도 편향되면 $m=\lfloor 1/|2p-1|\rfloor, n=2m, r=m, v=m+1$(또는 $m-1$)에서 $E_n>Z_n$이므로 전 경로 지배가 깨진다.
  - **셀 선택 조건(시금석 최신 정정 반영)**: $Z_t^{\text{def}}$가 e-값이 되기 위한 핵심 충분조건은 **과거와 $(R_t, C_t)$를 조건으로 할 때 배정 $V_t$가 공정한 것**이다($C_t$가 $R_t$에 의존해도 성립). "배정을 보기 전에 셀을 고르는 것"은 충분조건이지만 필요조건은 아니며, 이 조건부 공정성 자체도 필요조건은 아니다($C_1=V_1$ 후 고정 셀도 $n=2..5$에서 기댓값 `1`).
- **정리 문구 정정 5건 (결론 유지, 정확화 채택)**:
  1. **정리 40.2(a)** (S40 L114): "오직 그때만"은 $p<1$일 때 성립($p=1$이면 $Z=0$ 분기 조건 공허).
  2. **정리 41.4** (S41 L107): 귀무가설은 주변 독립이 아니라 셀 과거 전체 조건부 $P_0(r_t=1\mid \mathcal{F}_{t-1}, c_t=c, b_t=b, u_t)=p_{0,c,b}$여야 함.
  3. **정리 42.1(c)** (S42 L81): 부등식을 $\Omega(1/D_{\max})$로 쓰려면 $L\rho_{\mathrm{FA}}$가 $1/2$보다 상수만큼 작아야 함.
  4. **정리 44.1(c)** (S44 L75): "$\Theta(K^2)$ 에피소드"는 쌍당 상수 반복 한정이며, 잡음 아래 전체 쌍 동시 복원에는 쌍당 $\Theta(\log K)$ 반복 필요.
  5. **정리 46.1(b)** (S46 L69): "소거하면 $q_1=q_2=0$"은 소거 뒤 반전이 없을 때만 옳고 일반적으로는 $q_1=q_2$(마지막 소거 이후 반전 합, $q_1\oplus q_2=0$). *(보완: 정리 46.1(c)는 적응 2-판독에도 성립.)*

### 8.5 선행 수용(D, 8건) 및 미확정(C, 5건)

- **선행 수용(D, 8건 — 원래 보고서 S40–S46 상단에 비파괴 연결 완료)**:
  1. S40 `Comp-NoAudit` 독립 분해 근사 영향(`0.903 vs 0.200`) → S41 L45.
  2. S41 한쪽 문맥 의미 표류 `0/20` (및 `m⊕s` 재부호화 붕괴) → S42 L52.
  3. S42 실험 1 `w.released()` 정답 누설 → S43 L42.
  4. S43 3A `info["was_l1_discharge"]` 누수(`61, 81/100`) → S44 L46.
  5. S43 `exogenous_hold` 영구 흡수(`0/20`) → S44 L47.
  6. S44 `inconclusive`/`broken` 혼용 및 약한 전이 기준선 → S45 L36, L39 *(단 본문 미정정 부분은 `HOL-002-20`, `21`로 신규 확정)*.
  7. S45 기준선 `0/20`의 1회 읽기 원인 및 미식별 `law_est=0` 표기 → S46 L46, L49.
  8. S46 공허 카운터(`dropped_highs`, `duplicate_attempts`), `R4` 11/20 전차수 귀무, 구식 World 1 표 잔존 → S47 L40, L46.
- **미확정(C, 5건 — 열린 추적 목록)**:
  1. **S40 `Direct-Joint-Pooled` 갱신 차이**: L163 서술과 달리 `Comp-VOI`의 감쇠(C991)·`known_t` 조건(C958)·새 표적 초기화가 대조군에 부재함을 저자가 코드에서 직접 확인했으나, 성능 영향은 미측정.
  2. **S47 끝점 재사용의 실제 위험**: 초마팅게일 붕괴는 증명됐으나 시험된 $(\eta,\lambda)$ 격자에서는 교차 확률이 빌레 상계를 넘지 않았으며(`07`), 다른 매개변수 영역은 미확인.
  3. **실행 전 기록(`00_initial_thoughts.md`) 작성 시점**: Study 40–47 모두 결과와 같은 커밋에 포함되어 저장소만으로 작성 시간 순서를 독립 입증할 수 없음.
  4. **S44 저장소 미수록 코드**: 결합 에피소드 6,967 비교 코드(수치는 시금석이 별도 재현)와 AST 격리 감사 코드(L5, L135, 미확인)가 저장소에 없음.
  5. **`HOL-002-21` 학습기 시험 범위**: $K=20, \eta=0.05$에서만 시험되었고 메모리 비교는 미수행.
- **미검토 범위(참고)**: Study 40–47의 외부 참고문헌 출처·신규성(제프리스 e-값, 빌레 부등식, 시랴예프–로버츠 등), 외부 모델 심사 원문, 메모리 측정 타당성, S43 동시 이중 표류, 그리고 `HOL-002` 표의 "재실행만" 실험 목록은 전면 재검토 대상에 포함되지 않았다.

---

## 9. Study 50 회랑 귀환 검토 짧은 추보 (`226e5be` · 전면 재심 아님)

- **범위 고지**: 이 절은 Study 48–50 전면 재심이 아니라, 회랑의 Study 50 귀환 검토(`회랑_나그네_050_귀환검토.md`, 2026-12-29) 및 검산 묶음 6종을 저자가 **원본 그대로 재실행(6/6 문자 단위 일치)**하고 수학 핵심을 **독립 `Fraction` 검산**한 뒤, 확정된 수학적 범위 정정과 구현의 생애 한계를 짧게 기록하는 추보다. (Study 48–49 및 Study 50의 전면 독립 심사는 별도 후속 영역으로 둔다.)
- **확정 수학적 범위 정정 (`50-B1` · 채택, Study 50 L80 반영)**:
  - **정리 50.1(b)3의 $\eta$ 부호 조건**: 대칭 탈분극 채널($\eta\in[0,1]$), $|\mathcal{Y}_j|=r<M$, $\delta:=1-\frac{M\eta}{M-1}$에 대해 정확히 $p_{\text{in}}-M^{-1}=(r^{-1}-M^{-1})\delta$, $p_{\text{out}}-M^{-1}=-\delta/M$이다(회랑 `h50_math_audit.py` 재실행 및 저자 독립 `Fraction` 검증 일치). 따라서 "$s_{q_1}^{-1}(z_1)\in\mathcal{Y}_j$일 때 $M^{-1}$ 초과, 밖일 때 미만"은 **$\eta < \frac{M-1}{M}$** 조건이 필요하다($\eta=\frac{M-1}{M}$에서 균등, $\eta>\frac{M-1}{M}$에서 부호 반전; 예: $\mathrm{GF}(8), \eta=1$에서 안쪽 `0` < `1/8` < 바깥쪽 `1/7`). 또한 서로 다른 오류율의 이질 채널($M=3, \eta_1=0.1, \eta_2=0.9$)에서는 2-표본 부호 법칙도 반전된다(공유 `9/200 < 1/9 < 173/1200`). Study 50의 저잡음 실험 결과에는 영향 없다.
- **실제 구현의 생애·기권·언어 한계 명시 (`50-B2` · 채택, Study 50 상단 추보 반영)**:
  1. **물리 법칙 재탄생 미닫힘**: `DecoupledLifecycleController`(L2707–2750)에서 법칙 드리프트로 `FALSIFIED_REVISED`에 들어가거나 보정 실패로 `UNMONITORED_CALIB_FAILED`가 되면 기존 $G$와 대표를 폐기한 뒤 `monitor_step`/`rediscover`가 영구 종단 상태(`not_active`/`abstained_calib_failed` `20/20`, 원시 행동 `0`회, `h50_life_audit.py` 재실행 일치)로 남는다. 경로 도달 불가 표류(`4B-3a`)의 재설치 경로와 구별하며, 물리 법칙의 수정·재탄생 순환은 아직 닫히지 않았음을 명시한다.
  2. **수학적 렌즈 vs 구현 기권 규칙**: 4점 위 $A_4$ 라틴 반례(대각 일치 4/4, 비대각 불일치 12/12, 저자 독립 검증)에서 비대각 셀 하나로 수학적 렌즈는 강제 대각 4셀(`|Fix|=1`)까지 `16/16`을 결정하지만, 현재 구현은 미관측 궤도를 기권(`12/16`)한다.
  3. **서로소 지지 필터 및 색 이름·탐욕 질문 경계**: `4A-2`의 서로소 지지 필터는 지지 겹침 `(0,3,4)`에서 2차 관계 정확 복원을 `0/20`으로 배제한다(완화 시 `6/20`; 7-기호 35-질의 `TV=1/2, 2/3` 재실행 일치). Module 2의 16개 술어 중 2-홉 색 술어는 색 이름 치환에 의존하며(`1,464` 중 `338` 소실; 치환 `(2,0,1,3)`에서 `Part 60→46`, `HOSp36 97.50%→84.24%`), $\mathbb{Z}_9$ $k=6$ 모호 집합 중 `2,430/27,972 (8.69%)`에서는 1-스텝 최대 엔트로피 질문(`11/7`)이 다단계 최적(`10/7`)보다 엄격히 열등하다(`h50_math_audit.py --exhaustive`, `color_language.py` 재실행 일치).

