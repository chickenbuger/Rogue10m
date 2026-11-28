# 붕권의 청백색 상승 방전과 연무

너클 연계의 두 번째 타격인 붕권에서 오른손 주변의 밝은 섬광과 위로 솟는 청백색 가지가 이어진다. 뒤이어 발 근처의 회청색 연무가 세 방향으로 퍼진다. SkillReview의 `K` 연계와 실전 3인칭은 같은 붕권 Niagara 시스템을 읽는다. [참고 영상](https://www.youtube.com/watch?v=AoS3bivvFNQ&t=3s) · [설계](../architect/2026-11-28_knuckle-cross-rising-storm.md)

## 메시와 레이어

- `SM_KnuckleCrossStorm`은 기존 튜브 제작 함수로 만든 세 개의 굵은 흐름과 일곱 갈래의 세부 가지다. 메시 로컬 좌표는 전방 −8~83cm, 가로 −44.9~46cm, 높이 −29~147cm이며 2,240삼각형이다. 기존 `M_KnuckleEnergyVolume`을 쓴다.
- `NS_KnuckleEnergy_CrossLaunch`는 주먹에서 분리돼 공격 방향으로 재생한다. `StormStroke`는 14ms에 나타나 높이가 먼저 크게 자란다. 주변 입자도 위로 향하며 기존 손 주변 코일은 짧게 밝아진다.
- `NS_KnuckleEnergy_CrossImpact`에는 밝은 청백색 중심과 짧은 바닥 고리, 기존 구체를 사용하는 세 갈래 연무가 이어진다. 연무는 약 25~58ms부터 각각 발생한다. 연무 위치는 명중 기준점에 상대적이다.
- 두 Niagara 시스템은 공식 Unreal Niagara 툴셋을 통해 수정·저장했다. 두 시스템은 `UpToDate`였고 도구의 경고와 오류는 0건이었다. [제작 스크립트](../../Scripts/Editor/TuneKnuckleCrossStormMCP.py)

## SkillReview 검증

- 새 Unreal 세션에서 1280×720으로 `K` 연계를 재생했다. 프로그램 키 입력으로 피격 8회와 범위 강조 8회를 확인하고 10장을 저장했다. `G`로 범위를 숨긴 상태가 다음 카메라 전환까지 유지됐고 다시 켤 수 있었다.
- 붕권 명중 후 33.3ms에는 주먹의 섬광과 위로 오르는 가지가 함께 보였다. 67.1ms의 같은 구도에서 기존의 몸을 두르는 타원 대신 위로 열린 형태가 보였다. 234.2ms에는 바닥에 연무와 파편이 남았다.
- 세 프레임 모두 데이터상의 165×88cm 공격 범위를 같은 위치에 그렸다. 33.3ms와 67.1ms에는 명중 시의 강조가, 234.2ms에는 민트색 기본 윤곽이 표시됐다.
- 첫 후보는 상승부가 흰 덩어리처럼 보이고 화면 위쪽을 넘어갔다. 높이와 발광을 낮춘 후보는 67.1ms 화면에서 가장 높은 가지가 화면 상단 가까이에 보인다. 굵은 중심부가 상대 몸통을 일부 가리고, 연무는 참고 영상보다 얇고 지면 가까이에 퍼진다.
- 붕권에는 기존 `AM_KnuckleBoxing_BodyStraight`를 사용한다. 명중 시점과 손목 좌표를 검증했고 클립은 다시 저장하지 않았다. [기존 권투 동작 기록](../../DevLog/20261128_KnuckleComboStep/AnimationRecord.md)

[상승 방전과 공격 범위](../../DevLog/20261128_KnuckleCrossRisingStorm/cross-storm.png) · [67.1ms 방전](evidence/knuckle-cross-rising-storm-20261128/cross-contact.png) · [잔류 연무](evidence/knuckle-cross-rising-storm-20261128/cross-smoke.png)

## 실전 3인칭 검증

`VerifyMeleeAnimationVfx.ps1 -KnuckleComboStep -Label CrossStorm58D3D11 -Resolution 720p`로 StartHub에서 실제 공격 경로를 실행했다. 프로그램 입력 17건, 1280×720 캡처 59장, 엔진 오류 0건, 기존 저장 8개 보존을 확인했다. 첫 재개 시도는 엔진 로그가 생성되기 전에 종료됐다. 새 프로세스에서 재검증했다.

| 붕권 시나리오 | 전진 | 피해 시각 | 발사 / 명중 효과 |
| --- | ---: | ---: | ---: |
| 기본 명중 | 34.00cm | 0.116667초 | 1 / 1 |
| 측면 판정 밖 | | 피해 0회 | 1 / 0 |
| 정면 벽 | 7.24cm | 피해 0회 | 1 / 0 |
| 정면 판정 밖 | 34.00cm | 피해 0회 | 1 / 0 |

발사 후 50ms에 실전 카메라에서도 섬광이 손과 대상 사이에 있고 그 위에 가지가 퍼지는 모습을 확인했다. 리뷰처럼 정면 측면에서 바라보는 구도에 비해 가지들이 화면에서 더 가깝게 겹친다. [실전 3인칭](evidence/knuckle-cross-rising-storm-20261128/live-cross-flight.png) · [검증 수치](evidence/knuckle-cross-rising-storm-20261128/verification.json) · [Niagara 저장 및 컴파일](evidence/knuckle-cross-rising-storm-20261128/niagara.json)
