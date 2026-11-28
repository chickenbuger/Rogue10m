# SkillReview 너클 13종 공격 범위

SkillReview에서 너클 13종의 기본 공격 판정을 민트색 바닥 경계로 표시한다. 스테이션을 재생하면 준비와 회복 사이에도 경계가 유지되며, 이름표에서 치수를 확인할 수 있다. 표시의 기준은 스테이션의 발 위치, 정면 조준, 평지, 범위 배율 1배다.

| 기술 | 바닥 경계 |
| --- | --- |
| 연환권 · 붕권 · 백열난무 | 전방 165×88cm |
| 파진각 | 반경 165cm의 88° 부채꼴 |
| 철산고 | 전방 184.8×88cm |
| 유운수 | 전방 140×76cm |
| 금강쇄 | 전방 165×84cm |
| 태산압정 | 중심이 전방 30cm인 반경 220cm 원 |
| 무극패왕권 | 전방 600×200cm |
| 왼손 잽 · 오른손 잽 · 오른손 스트레이트 · 차지 오른손 훅 | 전방 180×80cm |

현재 공격 Data Asset과 실제 전투에서 쓰는 도형 계산을 사용했다. 리뷰 표시는 발판 경계에서 높이가 꺾이지 않도록 한 평면에 그린다. 이름표와 테두리는 표시용이며 실제 전투의 조준, 고도, 범위 보정은 전투 시스템에서 적용된다. [설계](../architect/2026-11-28_knuckle-review-footprints.md)

## 검증

- UE 5.8 Editor 빌드와 `Rogue10m.Combat.MeleeVfx.RangeProjection` 자동화를 통과했다. 저장한 맵에서 스테이션 72개와 Niagara 신호 190개를 읽어 제작 데이터와 대조했다.
- 새 D3D 에디터에서 프로그램으로 PIE를 시작했다. 너클 13개에 비충돌 범위 메시가 하나씩 있었고, 각 동작이 다시 시작된 뒤에도 같은 메시가 남았다. 평면 메시의 중심과 크기는 0.001cm 이내로 일치했다. [검증 수치](evidence/knuckle-review-footprints-20261128/range-review.json)
- 한 세션에서 연속으로 캡처할 때 일부 화면이 편집 뷰로 돌아갔다. 부채꼴과 원형은 각각 새 PIE에서 다시 촬영했다. 최종 720p 화면 4장의 경계와 이름표를 직접 확인했다. 에셋 저장, 캡처, 범위 자동화 로그에 오류가 없었다. [연환권](evidence/knuckle-review-footprints-20261128/jab-range.png) · [파진각](../../DevLog/20261128_KnuckleReviewFootprints/breaking-kick-range.png) · [태산압정](evidence/knuckle-review-footprints-20261128/mountain-slam-range.png) · [무극패왕권](evidence/knuckle-review-footprints-20261128/ultimate-range.png)
