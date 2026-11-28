# 백열난무 마지막 타격의 체중 이동

기존 권투 시퀀스의 후반 축기와 마지막 타격 직후를 편집한다. 오른손으로 내지르기 전 골반이 낮아지고, 명중 직후에는 앞발 지지와 함께 주먹과 상체가 전방에 머무는 시간이 늘어난다. [참고 영상](https://www.youtube.com/watch?v=AoS3bivvFNQ&t=7s) · [설계](../architect/2026-11-28_knuckle-finisher-weight-transfer.md)

## 변경 전 측정

- `SkillReview`의 FOV 48 카메라에서 마지막 축기의 왼쪽 앞발 `ball_l` 높이는 바닥보다 10.72cm 높았다. 마지막 명중 후 50ms에는 16.75cm였다. 마지막 명중 후 200.8ms에는 같은 발끝 기준점이 바닥보다 2.75cm 아래였다. 이 값은 골격의 기준점이며 신발 표면은 별도로 보인다.
- 명중 후 50ms에서 100.4ms로 넘어가는 동안 표시 손목이 전방 축에서 약 30.90cm 후퇴했다. StartHub 기본 3인칭에서는 오른손목이 마지막 피해 프레임부터 100ms 동안 약 39.99cm 뒤로 갔다.
- 기존 `AM_KnuckleBoxing_Flurry`는 루트가 고정된 120fps 316프레임 시퀀스를 재생한다. 마지막 타격의 몽타주 예정 시간은 1.8602초이고, StartHub에서 확인한 여섯 번째 피해는 수락 후 1.483333초다. [기존 시퀀스 기록](../../DevLog/20261128_KnuckleFinisherCharge/AnimationRecord.md)

## 제작과 재로딩

- 골반이 낮아지는 후반 준비와 접촉 전후 약 0.21초의 왼발 지지를 추가했다. 손과 상체는 기존 복귀 자세를 조금 늦게 따라간 뒤 가드에 합류한다. 저장된 키를 새 에디터 프로세스에서 열어 검사했다.
- 첫 읽기 전용 후보는 UE Python에 `RawAnimSequenceTrack`의 `pos_keys`가 표시되지 않아 중단됐다. 정수 프레임의 RAW 골격 자세를 읽어 다시 검사했다. 여섯 접촉에서 양손목의 컴포넌트 공간 차이는 0.000084cm 이하였다. [원본과 제작 기록](../../DevLog/20261129_KnuckleFinisherWeightTransfer/AnimationRecord.md)

## 최종 렌더와 판정

- 새 Unreal 세션의 동일 720p 구도에서 후반 축기의 골반은 2.37cm 더 낮았다. 명중 50.0ms와 100.4ms에는 왼쪽 발끝 기준점이 같은 위치였고 바닥 기준 2.03cm였다. 100.4ms의 오른손은 기존보다 전방에 31.73cm 더 남았다.
- SkillReview의 프로그램 `K`·`G` 입력으로 13장, 165×88cm 범위와 피격·강조 각 8회를 확인했다. 대각 카메라에서 공격자의 앞발과 피격자의 정강이가 일부 겹쳐 보인다.
- StartHub 프로그램 입력 18건과 720p 캡처 65장, 엔진 오류 0건, 기존 저장 20개 보존을 확인했다. 여섯 피해 시각이 기존과 일치했다. 마지막 피해 프레임의 오른손 변화는 0.003cm였고, 100ms 뒤 실제 3인칭 외형의 오른손은 조준 축에서 기존보다 32.90cm 앞에 있었다. [검증 수치](evidence/knuckle-finisher-weight-transfer-20261129/verification.json)

[명중 100ms 수정 전](evidence/knuckle-finisher-weight-transfer-20261129/review-before-100ms.png) · [명중 100ms 수정 후](../../DevLog/20261129_KnuckleFinisherWeightTransfer/finisher-weight-transfer.png) · [실전 방출](evidence/knuckle-finisher-weight-transfer-20261129/live-finisher.png)
