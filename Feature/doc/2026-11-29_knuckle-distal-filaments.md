# 백열난무 마지막 파동의 가지 방전과 연무

마지막 권격의 청백색 중심과 세 금빛 원호가 나간 뒤, 파동 가장자리에서 금빛 가지가 불규칙하게 갈라진다. 굵은 빛이 걷힐 때 가는 갈래가 먼저 남고, 낮은 연무가 진행 방향으로 퍼지다 사라진다. [참고 영상](https://www.youtube.com/watch?v=AoS3bivvFNQ&t=7s) · [설계](../architect/2026-11-29_knuckle-distal-filaments.md)

기존 너클 발광 재질로 닫힌 입체 획 21개를 제작했다. 에디터에서 새 메시의 정점 1,186개와 삼각형 2,288개를 확인했다. 별도 연무는 기존 월드 공간 연무 재질과 구형 메시를 재사용한다. 두 레이어는 기존에 분리된 전방 방출 Niagara 안에서 CPU 로컬 공간과 동적 경계를 사용한다. [편집과 렌더 기록](evidence/knuckle-distal-filaments-20261129/review-and-asset.json)

| 마지막 명중 뒤 | 같은 720p 카메라에서 관측한 결과 |
| --- | --- |
| 50ms | 기존 백금색과 청백색 중심, 금빛 원호가 먼저 보인다. 새 가지와 연무는 아직 나타나지 않았다. |
| 101ms | 가지의 중심은 방출점 앞 약 137cm, 두 연무 입자는 약 143cm였다. 금빛 줄기가 기존 원호 중간과 가장자리에서 갈라진다. |
| 168ms | 밝은 중심이 걷히고 끝부분의 가는 금빛 선이 옅게 남는다. |
| 202ms | 공중 광채가 사라지고 바닥 방전과 민트색 범위 윤곽이 읽힌다. |

[101ms 갈래와 전방 파동](../../DevLog/20261129_KnuckleDistalFilaments/finisher-filaments.png) · [168ms 잔광](evidence/knuckle-distal-filaments-20261129/afterglow-168ms.png) · [202ms 지면 효과](evidence/knuckle-distal-filaments-20261129/ground-202ms.png)

같은 720p 화면 오른쪽 전방 영역 x795~1039, y205~424를 비교했다. 101ms에는 금빛 기준 픽셀이 5,210→7,214개였으며, 기존 윤곽과 2px 여유 바깥에서 약 1,871px의 새 금빛이 나타났다. 168ms에는 금빛 기준 픽셀이 2→339개였고 202ms에는 0개였다. 밝은 선을 제외해 비교한 연무 차이는 168ms 이후 줄었고 352ms에는 미미했다. 이 화면 지표는 같은 구도의 투영값이며, 판정 거리는 게임의 범위 데이터로 확인했다.

SkillReview의 고정 60Hz 렌더에서 연환권·붕권·백열난무의 피격과 공격 범위 강조가 각각 1·1·6회 같은 프레임에 나왔다. K 전환·중단과 G 범위 표시, 165×88cm 범위도 확인했다. [애니메이션 기록](../../DevLog/20261129_KnuckleDistalFilaments/AnimationRecord.md)

연계 영상의 403프레임에서 이전 버전과 프레임 시간, 카메라, 몽타주 위치, 피격과 범위 표시가 일치했다. 773×338 원본에서는 150ms까지 금빛 기준을 넘는 가는 선이 있었고, 720p 확대 검증에서는 168ms에도 옅은 선을 볼 수 있었다. [60fps 연계 영상](evidence/knuckle-distal-filaments-20261129/skill-review-knuckle-s77-distal.mp4) · [동일 프레임 비교](evidence/knuckle-distal-filaments-20261129/video-and-visual-comparison.json)

StartHub 720p 프로그램 입력 18건과 캡처 69장, 전투 지오메트리 자동화 3건을 통과했다. 명중과 빗나감에서 모두 마지막 권격의 방출이 발생했다. 빗나감의 200ms 후방 화면에는 낮은 연무가 옅게 보이고, 확인 명중 효과와 지면 방전은 0회였다. 저장 슬롯 66개를 보존했고 검사한 세션에서 Unreal 오류는 0건이었다. [빗나감 200ms](evidence/knuckle-distal-filaments-20261129/start-hub-miss-200ms.png) · [실전 검증](evidence/knuckle-distal-filaments-20261129/combat-regression.json)

참고 영상은 공중과 지면의 연무가 더 짙고 방출 순간에 배경과의 명암 차이가 크게 바뀐다. 현재 리뷰는 같은 카메라와 조명의 전후 렌더로 가지와 연무의 변화량을 확인했다.
