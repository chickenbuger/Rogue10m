# 연환권 전방 방전과 잔류 먼지

연환권의 첫 타격에서 주먹 가까이 모인 금빛이 공격 방향으로 길게 펼쳐진다. 금빛이 가라앉을 때에는 발밑을 따라 세 층의 먼지가 남는다. SkillReview의 `K` 너클 연계와 실제 3인칭 플레이가 같은 발사·명중 에셋을 읽는다. [참고 영상](https://www.youtube.com/watch?v=AoS3bivvFNQ&t=2s) · [설계](../architect/2026-11-28_knuckle-jab-forward-discharge.md)

## 메시와 Niagara

- `SM_KnuckleJabDischarge`는 기존 튜브 생성 도구와 `M_KnuckleEnergyVolume` 재질을 사용한다. 굵은 흐름 네 줄과 가는 가지 다섯 줄의 입체 메시다. 주먹을 기준으로 메시 로컬 좌표는 전방 −8~220cm, 가로 −43.71~45.10cm, 높이 −64.40~2cm다. 총 2,416삼각형이다.
- `NS_KnuckleEnergy_JabLaunch`의 `StormStroke`는 시뮬레이션 시작 16ms 뒤 한 번 발생한다. 수명 초반에 X축을 더 빠르게 늘려 주먹 앞에서 낮은 전방으로 펼쳐진다. 손 주변의 `JadeCurrent`는 12ms에 시작해 짧게 사라지고, 가는 발산 입자는 기존 타격 위치에서 이어진다.
- `NS_KnuckleEnergy_JabImpact`의 기존 구체 연무를 넓히고 볼륨 중심을 발 근처 위로 올렸다. `ImpactHaze`, `GroundDustNear`, `GroundDustFar`가 각각 20·36·50ms에 시작한다. 세 층의 입자는 최대 약 0.285초까지 남는다. 먼지 높이는 명중 이펙트의 기준점에 상대적이다.
- 두 Niagara 에셋을 공식 Unreal Niagara 툴셋으로 편집해 에디터에서 저장했다. 도구의 두 시스템 컴파일 결과는 `UpToDate`, 경고와 오류는 0개였다. [제작 스크립트](../../Scripts/Editor/TuneKnuckleJabDischargeMCP.py)

## 화면과 실전 검증

- 새 UE 5.8 에디터의 720p, 고정 60Hz PIE에서 프로그램 `K`로 실행했다. 연환권 첫 피격 66.7ms 뒤 새 금빛 기운이 상대 뒤까지 이어졌고 133.8ms 뒤에는 발 근처의 먼지가 남았다. 피격과 판정 강조는 1·1·6회였다. [첫 방전](../../DevLog/20261128_KnuckleJabForwardDischarge/jab-forward-discharge.png) · [잔류 먼지](evidence/knuckle-jab-forward-discharge-20261128/review-dust.png)
- 동일한 카메라와 66.7ms 위치의 기존 화면과 비교했다. 화면 오른쪽의 고정 250×230픽셀 구역에서 밝은 금빛 기준을 넘은 픽셀은 기존 0개, 최종 5,336개였다.
- StartHub의 실제 3인칭 입력으로 기본기, 판정 밖 빗나감, 장애물 조건을 포함한 18건과 화면 63장을 통과했다. 연환권은 22cm 전진 및 입력 수락 후 첫 피해 0.1167초를 기록했고, 공격 상자는 165×88cm였다. 정면 판정 밖의 대상에는 피해·명중 효과가 0회, 손에서 분리된 발사만 1회 발생했다. 최종 명중·빗나감의 발사 사진은 모두 Niagara 시뮬레이션 83.3ms 시점에 요청했다. [실전 빗나감](evidence/knuckle-jab-forward-discharge-20261128/live-forward-miss.png) · [검증 계측](evidence/knuckle-jab-forward-discharge-20261128/verification.json)
- 실전 첫 명중 사진에는 이전 기준 실행에도 있던 개발 셰이더 준비 표시가 남았다. 정면 3인칭 화면에서는 공격축이 주로 깊이 방향이라 금빛이 측면 리뷰보다 짧게 보인다. 제작·빌드 이후 에디터 및 StartHub 런타임 로그의 새 오류는 0건이었다.

기존 권투 몽타주와 연계의 출처, 발 디딤과 접촉 자세는 애니메이션 기록에 있다. [양손 축기와 연환권](../../DevLog/20261128_KnuckleOpeningGather/AnimationRecord.md) · [최종 Niagara 설정](evidence/knuckle-jab-forward-discharge-20261128/niagara.json)
