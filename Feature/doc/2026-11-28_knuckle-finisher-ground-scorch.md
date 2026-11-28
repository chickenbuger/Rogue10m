# 백열난무 마지막 타격의 지면 그을음

백열난무 여섯 번째 명중 뒤의 금빛 방전 아래에 어두운 흔적이 남는다. SkillReview의 기존 `K` 연계에서 방전이 지나가는 순간과 파편이 정리된 뒤를 같은 카메라로 비교한다. [설계](../architect/2026-11-28_knuckle-finisher-ground-scorch.md)

## 재질과 720p 비교

- `M_KnuckleGroundScorch`의 기존 표현식 6개와 연무 텍스처를 재사용했다. UV와 가장자리 마스크를 연결해 가운데는 짙게, 양옆은 질감에 따라 다르게 흐리게 만들었다. 지면 그을음의 위치와 페이드는 기존 지면 투영을 따른다.
- 새 Unreal 세션에서 동일한 FOV 48과 같은 카메라 위치로 고정했다. 프로그램 `K`·`G` 입력으로 연계 피격과 범위 강조 각 8회, 전·후 11장씩을 확인했다. 마지막 명중 후 200.4ms에는 금빛 가지와 돌조각 사이로 짙은 그을음이 보이고, 517.5ms에는 기본 녹색 범위와 그을음이 함께 남는다.
- 517.5ms에 기술 범위 밖 중앙 바닥 영역 3,600픽셀에서, 직전 준비 화면보다 명도값이 35 이상 낮은 픽셀은 1,508에서 3,084개로 늘었다. 끝 쪽 영역에서는 21에서 168개로 늘었고, 가장 먼 금빛 가지 끝은 여전히 그을음보다 앞에 보인다. 색상은 8비트 Rec.709 명도값을 사용했다. [픽셀 비교 수치](evidence/knuckle-finisher-ground-scorch-20261128/luma.json)
- 백열난무의 기존 `AM_KnuckleBoxing_Flurry`와 피격 동작을 재생해 같은 타이밍에서 비교했다. [기존 모션과 접촉 시각](../../DevLog/20261128_KnuckleFinisherCharge/AnimationRecord.md)

[방전과 그을음](../../DevLog/20261128_KnuckleFinisherGroundScorch/flurry-ground.png) · [517.5ms 수정 전](evidence/knuckle-finisher-ground-scorch-20261128/flurry-scorch-before.png) · [517.5ms 수정 후](evidence/knuckle-finisher-ground-scorch-20261128/flurry-scorch-after.png)

## 실전 3인칭

- `VerifyMeleeAnimationVfx.ps1 -KnuckleComboStep -Label Scorch59Hardware -Resolution 720p`에서 프로그램 입력 17건, 720p 캡처 59장, 엔진 오류 0건, 저장 10개 보존을 확인했다.
- 백열난무의 피해 시각은 0.150, 0.267, 0.383, 0.483, 0.600, 1.483초였고, 여섯 번째 명중을 처리하는 기존 경로에서 지면 방전이 나타났다. 3인칭 회복 화면에서는 대상 뒤편의 그을음이 보이고 가까운 쪽은 캐릭터에 일부 가려진다. [실전 회복 화면](evidence/knuckle-finisher-ground-scorch-20261128/live-flurry-recovery.png) · [검증 기록](evidence/knuckle-finisher-ground-scorch-20261128/verification.json)

## 제작 중 확인한 문제

첫 재질 저장 시도에서 UE 5.8의 `DeleteAllMaterialExpressions`가 이미 로드된 표현식을 제거하는 중 `!IsRooted()` 단언으로 종료됐다. 해당 시도의 원본 `.uasset`은 변경되지 않았다. 기존 표현식의 연결과 속성을 편집하는 방식으로 재시도했다.

클린 D3D11 리뷰에서 StarterContent `M_Rock`의 인스턴싱 사용 플래그 경고가 전·후 동일하게 기록됐다.
