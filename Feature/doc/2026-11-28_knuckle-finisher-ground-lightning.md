# 백열난무 마지막 타격의 금빛 지면 방전

백열난무 여섯 번째 명중 뒤 금빛 지면 방전이 더 일찍 전방으로 뻗고 양옆으로 크게 갈라진다. 열린 황금 고리와 청백색 방출 아래에 지면 가지가 이어지는 참고 영상 8초대를 기준으로 작업했다. [참고 영상](https://www.youtube.com/watch?v=AoS3bivvFNQ&t=8s) · [설계](../architect/2026-11-28_knuckle-finisher-ground-lightning.md)

- 굵은 중심선과 주요 가지, 가는 보조 가지가 같은 지면을 따라 진행한다. 방향과 가장자리가 퍼지는 폭은 지면 충돌을 따라 계산한다. 그을음은 몸통을 넓히고 끝에 가까운 구간까지 남긴다.
- 기존 근접 표시 재질과 그을음 재질을 사용한다. `WorldStatic`에서 얻은 기존 높이와 법선을 사용하고, 지면 확인이 끝난 지점에서 방전을 멈춘다. 방전은 피해 처리와 별도로 생성된다.
- 기존 권투 애니메이션을 재생하면서 0.10·0.20·0.52초 화면을 비교했다. 첫 메시 검사에서 Unreal Python 이름을 C++ 클래스 이름으로 썼다가 조회가 중단됐다. UE 5.8의 실제 Python 바인딩인 `ProceduralMeshLibrary`를 사용해 재검증했다. [기존 권투와 접촉 시각](../../DevLog/20261128_KnuckleFinisherCharge/AnimationRecord.md)

## 같은 구도의 720p 전후 비교

| 마지막 명중 이후 | 변경 전 | 변경 후 |
| --- | ---: | ---: |
| 100.4ms의 금빛 메시 폭 | 98.41cm | 149.76cm |
| 200.8ms의 금빛 메시 폭 | 133.86cm | 157.67cm |
| 200.8ms의 금빛 메시 삼각형 | 460개 | 648개 |
| 517.9ms의 그을음 폭 | 143.54cm | 178.71cm |

명중 200.8ms 뒤 발판의 공격 범위 바깥쪽 비교 영역에서 금색 기준을 충족한 픽셀은 854→2,948개였다. 517.9ms에는 두 버전 모두 금빛 메시가 사라지고 그을음이 남는다. 발판 끝 쪽의 고정 영역에서 준비 화면보다 명도값이 35 이상 낮은 픽셀은 266→1,543개였다. 165×88cm 공격 범위는 두 조건 모두 데이터와 일치했다. [전후 픽셀 수치와 색상 기준](evidence/knuckle-finisher-ground-lightning-20261128/pixels.json)

금빛 가지가 초반 청백색 방출과 겹치면서 전방으로 퍼진다. 현재 금빛은 참고 영상의 빠르게 갈라지는 미세한 방전보다 굵고 매끈해 보인다. [200ms 수정 전](evidence/knuckle-finisher-ground-lightning-20261128/gold-wake-before.png) · [200ms 수정 후](../../DevLog/20261128_KnuckleFinisherGroundLightning/gold-wake.png) · [초반 방출과 지면 가지](evidence/knuckle-finisher-ground-lightning-20261128/early-wake-and-release.png) · [잔류 그을음](evidence/knuckle-finisher-ground-lightning-20261128/scorch-after.png)

## 지면 투영과 판정

- UE 5.8 Editor 빌드 후 `Rogue10m.Combat.MeleeVfx` 자동화 3건을 통과했다. 평지에서는 전방 305.25cm·너비 157.86cm까지 금빛 메시가 이어졌다. 18cm 옆 단차의 상단에서는 너비 89.03cm였고, 44cm 폭의 틈 앞에서는 전방 154.24cm에서 끝났다. 이 테스트는 월드 시간을 150ms 진행한 뒤 프로덕션 컴포넌트의 틱을 호출해 실제 삼각형을 읽는다. 첫 테스트는 임시 월드의 일반 틱에서 메시가 생성되지 않아 실패했다.
- 새 SkillReview 720p에서 프로그램 `K`·`G` 입력, 피격과 범위 강조 각 8회 및 캡처 12장을 확인했다. 517.9ms에는 금빛 메시 0개와 그을음 메시를 확인했다.
- StartHub 3인칭 프로그램 입력은 18건과 720p 캡처 65장을 통과했다. 여섯 번째 타격은 수락 후 1.483333초였다. 마지막 방출은 명중과 정면 빗나감에서 각 한 번 재생됐고 지면 방전은 명중에서 한 번 나타났다. 정면 빗나감의 피해와 명중 효과는 0회였다. [검증 수치](evidence/knuckle-finisher-ground-lightning-20261128/verification.json)
