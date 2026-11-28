# 백열난무 마지막 권격의 넓어지는 입체 파동

마지막 권격 뒤 백청색 곡면이 금빛 원호를 향해 빠르게 나가면서 옆과 위로 벌어진다. 청색과 백금색 곡면의 시작점을 좌우로 나누어 한 덩어리로 겹치는 구간을 줄였고, 중간·외곽 원호와 가지도 새 곡면에 맞춰 넓혔다. SkillReview와 실전 3인칭은 같은 Niagara를 쓴다. [참고 영상](https://www.youtube.com/watch?v=AoS3bivvFNQ&t=7s) · [설계](../architect/2026-11-29_knuckle-expanding-wave.md)

공중의 청색 곡면 중심은 마지막 타격 50ms 뒤 방출점 앞 **6.5→41.6cm**, 101ms 뒤 **16.8→62.3cm**였다. 청색 메시 렌더러는 가로 1.56배와 세로 1.42배로 넓히고, 백금색 곡면은 밝기를 낮추면서 가로 약 1.35배와 세로 약 1.30배로 넓혔다. 기존 너클용 닫힌 곡면 메시와 발광 재질을 사용했다. Unreal의 Niagara 컴파일 오류와 경고는 0건이었다. [50ms 렌더](evidence/knuckle-expanding-wave-20261129/release-50ms.png) · [101ms 렌더](../../DevLog/20261129_KnuckleExpandingWave/expanding-wave.png) · [Niagara 실측](evidence/knuckle-expanding-wave-20261129/niagara.json)

고정 60Hz SkillReview 전후를 동일한 카메라·동작·타격 시각·광원 위치에서 비교했다. 피격과 범위 강조가 각각 8회 기록됐다. 165×88cm 판정 범위는 G로 확인했고, K로 축기 중 취소했을 때 기존 카메라로 복귀했다. 방출 202ms 뒤에는 바닥에 민트색 범위 윤곽이 다시 읽혔다. [동작 기록](../../DevLog/20261129_KnuckleExpandingWave/AnimationRecord.md)

같은 720p 화면에서 배경과 표지판, 바닥 표시를 제외하고 공중의 청색 픽셀을 셌다. 방출 50ms에는 **504→2,239px**, 101ms에는 **1,047→3,885px**였다. 50ms의 백청색 띠는 공격 방향에 직각인 화면 폭이 약 **115→179px**로 넓어졌다. 같은 표본의 앞쪽 범위 경계는 섬광 때 일부 대비가 낮아졌고, 168ms부터 기준 버전과 같은 수로 검출됐다. [720p 전후 비교](evidence/knuckle-expanding-wave-20261129/review-paired.json) · [202ms 회복](evidence/knuckle-expanding-wave-20261129/recovery-202ms.png)

연속 실제 뷰포트 403프레임에서 타격·범위 표시와 복싱 재생 위치, 조명과 카메라를 기준과 대조했다. 로드한 관련 패키지 중 해시가 바뀐 곳은 마지막 방출 Niagara 한 개였다. [60fps 영상](evidence/knuckle-expanding-wave-20261129/skill-review-knuckle-s80-expanding-wave.mp4) · [영상 검증](evidence/knuckle-expanding-wave-20261129/video-verification.json)

StartHub의 720p 프로그램 입력 18건과 캡처 69장, 전투 지오메트리 자동화 3건을 통과했다. 실전 후방 렌더에서 청색 상단 곡면과 넓어진 금빛 외곽을 확인했다. 명중과 빗나감 모두 마지막 파동이 한 번 나왔고, 명중에만 여섯 피해와 확인 효과가 기록됐다. 검사한 Unreal 로그 오류는 0건이었다. [실전 빗나감 50ms](evidence/knuckle-expanding-wave-20261129/start-hub-miss-50ms.png) · [실전 회귀 검증](evidence/knuckle-expanding-wave-20261129/combat-regression.json)

현재 방출은 훈련 구도에서 넓은 입체 곡면과 원호로 보인다. 참고 영상에서는 말단 연무와 방전이 더 촘촘하게 겹치고 파동이 화면의 더 넓은 부분을 덮는다.
