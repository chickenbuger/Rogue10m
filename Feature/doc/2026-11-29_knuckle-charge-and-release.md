# 백열난무의 축기와 마지막 전방 방출

양 주먹의 청색 기운을 감싼 금빛 원호가 더 일찍 몸통 전체로 펼쳐지고, 마지막 오른주먹으로 모인다. 마지막 타격은 흰 섬광으로 시작하며 넓어진 세 겹의 원호가 앞쪽으로 움직인다. 섬광이 잦아든 뒤에는 기존 입체 곡면을 재사용한 백금색 층이 청백색 기운과 금빛 원호 사이에서 짧게 번진다. 이 축기와 방출은 SkillReview 및 StartHub에서 같은 구현을 사용한다. [참고 영상](https://www.youtube.com/watch?v=AoS3bivvFNQ&t=6s) · [설계](../architect/2026-11-29_knuckle-charge-and-release.md)

## 60Hz에서 확인한 연출

- 백열난무 5타 뒤 0.700초의 원호는 3축으로 약 140×197×117cm였다. 원호 중심과 몸통 중심의 수평 거리는 3.7cm였다. 6타 직전에는 원호 중심이 오른손 2.8cm 근처에 모였다. K 연계를 중단하면 원호와 마지막 예약 타격이 함께 해제된다.
- 같은 720p 카메라에서 마지막 타격 50ms 뒤 전방 영역의 흰색 기준 픽셀이 6,119→13,083개였다. 101ms 뒤에는 금빛 기준 픽셀의 가로 폭이 118→223px였다. 배경과 훈련 표지판을 줄이기 위해 같은 구도의 방출 직전 프레임으로 영역을 마스킹하고, 폭은 밝은 표본 x좌표의 2~98분위수로 잰 값이다. 증가한 백금색과 겹치는 구간에서는 청색 기준을 충족한 픽셀이 줄었다. [50ms 렌더](../../DevLog/20261129_KnuckleChargeAndRelease/finisher-release.png) · [101ms 렌더](evidence/knuckle-charge-and-release-20261129/release-101ms.png)
- 마지막 전용 Niagara에는 기존 청백색 층, 전진하는 입체 원호 3개와 청색 곡면, 추가한 백금색 곡면이 있다. 새 층의 입자는 28ms에 스폰되고 94ms 동안 유지된다. 실제 Niagara를 추가 틱 없이 읽었을 때 중심이 50→101ms에 방출점 앞 29.6→44.5cm로 움직였다. 원래 메시와 실제 50ms 스케일을 곱한 바깥 원호의 발사축 직교면은 약 126×99→156×114cm로 넓어졌다. 공식 Niagara 도구에서 컴파일 오류와 경고는 0건이었다. [에셋과 프레임 검증](evidence/knuckle-charge-and-release-20261129/review-and-asset.json)

## 타격과 범위

고정 60Hz에서 연환권·붕권·백열난무 1·1·6타의 피격과 범위 강조가 각각 같은 프레임에 나왔다. 실제 공격 범위는 165×88cm로 표시된다. 연계에서 마지막 타격은 시작 뒤 5.533초이며 뒤 1.20초까지 회복을 볼 수 있다. 고정 카메라에서 202ms에는 전방의 금빛 방출층이 사라지고 지면 방전과 민트색 범위 윤곽이 읽힌다. [동작 기록](../../DevLog/20261129_KnuckleChargeAndRelease/AnimationRecord.md)

6.72초 실제 뷰포트 영상 403프레임에서 이전 버전과 각 프레임의 시간, 애니메이션 위치, 카메라와 누적 타격 수를 대조했다. 같은 금빛 원호 기준에 5타 뒤 0.900→0.550초에 도달했다. 0.700초의 원호 사진도 같은 연속 렌더에서 보존했다. [연계 영상](evidence/knuckle-charge-and-release-20261129/skill-review-knuckle-s76-charge-release.mp4) · [5타 뒤 700ms](evidence/knuckle-charge-and-release-20261129/charge-700ms-after-fifth.png) · [영상 전후 비교](evidence/knuckle-charge-and-release-20261129/video-and-visual-comparison.json) · [입체 메시 치수](evidence/knuckle-charge-and-release-20261129/release-mesh-axis.json)

StartHub의 프로그램 입력 18건과 720p 캡처 69장, 전투 지오메트리 자동화 3건을 통과했다. 50ms 후방 렌더에서 명중과 빗나감 모두 청백색과 금빛 원호가 진행 방향으로 겹쳐 보였다. 피해와 확인 섬광, 지면 방전은 명중 조건에서 확인했다. 빗나감에서 피해와 확인 효과는 0회였다. 저장 슬롯 64개를 보존했고 실행 로그 오류는 0건이었다. [후방 명중](evidence/knuckle-charge-and-release-20261129/start-hub-hit-50ms.png) · [후방 빗나감](evidence/knuckle-charge-and-release-20261129/start-hub-miss-50ms.png) · [실전 검증](evidence/knuckle-charge-and-release-20261129/combat-regression.json)

참고 영상의 말단 파동은 불규칙한 방전과 연무가 더 촘촘하게 겹치며, 카메라와 배경의 명암 차이도 크다. 현재 렌더에서는 가장 먼 청백색 층이 반투명 곡선으로 보인다.
