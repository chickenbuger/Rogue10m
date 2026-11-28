# 백열난무 마지막 타격의 입체 방출 고리

오른주먹이 닿은 직후 열린 황금 고리 세 겹이 타격 방향을 따라 앞으로 커진다. 다른 깊이와 크기의 원호가 기존 청백색 줄기와 겹치고, 명중 후 약 0.20초에는 기존 지면 방전과 그을음이 이어진다. [참고 영상](https://www.youtube.com/watch?v=AoS3bivvFNQ&t=7s) · [설계](../architect/2026-11-29_knuckle-finisher-release-rings.md)

## 메시와 Niagara

- 기존 `SM_KnuckleStrikeCoil`의 원호 생성 로직과 `M_KnuckleEnergyVolume` 재질을 사용했다. 전용 `SM_KnuckleFlurryFinisherRings`의 세 단면은 정점 1,106개, 삼각형 2,176개다. 메시의 로컬 앞뒤 범위는 7.26~104.37cm이며 단순 충돌은 0개다.
- `NS_KnuckleEnergy_FlurryFinisherLaunch`의 `DirectionalBurst` 한 파티클에서 4ms에 시작해 96ms 수명 동안 펼친다. 니아가라 컴파일 `UpToDate`, 오류와 경고 각 0건을 확인했다. `StormStroke`의 청백색 경로와 `JadeCurrent`의 전방 잔광을 함께 사용한다.
- 첫 후보는 `Velocity` 방향을 상속해 고리가 머리 위로 눕는 모습이 보였다. 렌더러를 시스템 전방 축에 맞추고 이 에미터의 중력을 0으로 설정한 뒤 새 에디터에서 다시 촬영했다.

## SkillReview

- 수정 전후를 같은 720p, 60Hz, FOV 48 구도로 비교했다. +16.7ms에 고리가 주먹 앞에서 보이고 +50.4ms에 앞쪽으로 확대된다. +201.3ms에는 고리 대신 지면 가지가 남는다. 열린 원호는 대각 구도에서 밝은 호로, 방출 축을 따라 보는 구도에서는 더 둥글게 겹쳐 보인다.
- 프로그램 `K`·`G` 입력으로 피격과 범위 강조 각 8회, 165×88cm, 캡처 14장을 기록했다. 수동 입력이나 일반 필드 완주는 이번 검증에 포함되지 않았다.

[수정 전 50ms](evidence/knuckle-finisher-release-rings-20261129/review-before-50ms.png) · [수정 후 50ms](../../DevLog/20261129_KnuckleFinisherReleaseRings/finisher-rings.png) · [수정 후 17ms](evidence/knuckle-finisher-release-rings-20261129/review-onset.png) · [지면 방전](evidence/knuckle-finisher-release-rings-20261129/review-ground.png)

## StartHub

- 기본 3인칭 카메라에서 프로그램 입력 18건, 렌더 캡처 65장, 엔진 신규 오류 0건, 기존 저장 22개 보존을 확인했다. 실전 명중은 0.150000·0.266667·0.383333·0.483333·0.600000·1.483333초에 기존처럼 피해가 들어갔다. 여섯 번째 피해 프레임의 오른손 위치는 이전 실행과 같았다. [기존 모션 기록](../../DevLog/20261129_KnuckleFinisherWeightTransfer/AnimationRecord.md)
- 명중과 판정 밖에서 일반 발사 5회와 마지막 방출 1회를 각각 기록했다. 판정 밖의 피해·충격 이펙트·지면 방전은 0회였다. 명중 장면에서는 캐릭터 외형이 고리 일부를 가리고, 판정 밖 장면에서는 세 곡선이 더 많이 보인다. [명중](evidence/knuckle-finisher-release-rings-20261129/live-hit.png) · [판정 밖](evidence/knuckle-finisher-release-rings-20261129/live-miss.png) · [검증 결과](evidence/knuckle-finisher-release-rings-20261129/verification.json)
