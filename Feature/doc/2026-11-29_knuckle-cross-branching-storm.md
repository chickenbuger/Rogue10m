# 붕권의 갈라지는 상승 방전과 낮은 연무

붕권이 닿으면 주먹 앞의 짧은 백청색 섬광에서 청백색 가지가 솟는다. 낮은 곡선은 몸 양옆으로 휘어지고, 명중 지점 주변에 따뜻한 회색 연무가 남는다. 참고 영상 3.31~3.43초의 낮은 섬광과 상승 가지, 3.53~3.73초의 낮은 연무를 기준으로 보정했다. [직접 비교한 구간](https://www.youtube.com/watch?v=AoS3bivvFNQ&t=3s) · [설계](../architect/2026-11-29_knuckle-cross-branching-storm.md)

## 제작

- 기존 붕권의 입체 튜브 생성 함수와 `M_KnuckleEnergyVolume`을 사용해 `SM_KnuckleCrossForkedRise`를 저장했다. 높이가 다른 가는 상승 가지와 좌우로 휘어 낮아지는 두 갈래를 포함한다. 에디터 검증에서 닫힌 획 9개, 정점 1,106개와 삼각형 2,176개를 확인했다.
- 기존 방출의 `StormStroke`가 이 메시의 높이와 폭을 키운다. 명중 시에만 생기는 세 연무 레이어에는 백열난무에서 검증된 `M_KnuckleFlurryDriftingDust`를 연결했다. 짧은 하단 원호는 금빛으로 조정했다.
- 첫 234ms 렌더에서는 연무가 발판에 묻혀 가장자리가 거의 읽히지 않았다. 두 번째 후보에 세 연무의 높이와 알파를 조정했다. [첫 후보 234ms](evidence/knuckle-cross-branching-storm-20261129/first-candidate-smoke.png)
- 기존 연계 촬영 세션이 두 Niagara 파일을 사용 중이라 첫 저장이 실패했다. 시점별 로그와 기존 패키지 해시를 비교했고, 녹화 프로세스 종료 뒤 두 시스템을 저장했다. UE에서 두 시스템의 컴파일 오류와 경고는 0건이었다.

## 렌더 검증

- 새 세션에서 720p·고정 60Hz로 SkillReview 18장을 검증했다. 33ms에는 낮은 섬광에 붙은 갈래가 먼저 보이고, 67ms에는 폭이 분리된 높은 가지와 좌우 곡선이 보인다. 같은 67ms 상단 화면 영역의 청색 조건 픽셀은 28,609개에서 17,268개로 줄었다. 이 수치는 위쪽에서 밝은 색이 덮는 면적을 나타낸다. [33ms](../../DevLog/20261129_KnuckleCrossBranchingStorm/cross-branching-storm.png) · [이전 67ms](evidence/knuckle-cross-branching-storm-20261129/baseline-rise-67ms.png) · [최종 67ms](evidence/knuckle-cross-branching-storm-20261129/review-rise-67ms.png)
- 234ms에는 발판 주변에 밝은 회갈색 연무가 얇게 남는다. 참고 영상의 같은 단계에서는 연무가 더 짙고 넓다. [234ms 회복](evidence/knuckle-cross-branching-storm-20261129/review-smoke-234ms.png)
- StartHub 프로그램 입력 18건·렌더 69장, 전투 기하 자동화 3건을 통과했다. 붕권의 피해는 수락 후 0.116667초, 전진은 34cm였고 오른손 월드 좌표는 기준과 일치했다. 측면 빗나감과 정면 판정 밖, 벽 앞에서 피해와 명중 효과가 0회였다. 벽 앞 전진은 7.240546cm였다. 리뷰에서 165×88cm 범위를 확인했다. [준비](evidence/knuckle-cross-branching-storm-20261129/live-ready.png) · [실전 명중](evidence/knuckle-cross-branching-storm-20261129/live-hit.png) · [실전 빗나감](evidence/knuckle-cross-branching-storm-20261129/live-miss.png) · [검증 수치](evidence/knuckle-cross-branching-storm-20261129/verification.json)

## 연환권부터 백열난무까지의 연속 재생

SkillReview에서 `K`로 연환권 축기부터 마지막 피격자의 낙하와 정리까지 4.95초를 담았다. 각 고정 60Hz 틱의 게임 화면을 그대로 이어 297프레임을 만들었다. 연환권 명중은 0.550초, 붕권 명중은 1.400초, 백열난무 마지막 명중은 3.750초였다. 기준과 동일한 카메라 위치, 애니메이션 시간, 피격·범위 강조 횟수를 모든 프레임에서 확인했다. 영상의 인코딩 크기는 774×338이며 위의 정지 캡처는 1280×720이다. [세 기술 연계 영상](evidence/knuckle-cross-branching-storm-20261129/skill-review-knuckle-60hz.mp4)

참고 영상에서는 첫 타격이 약 2.10초, 상승 방전이 3.31초대, 짧은 별도 섬광이 4.19초, 큰 전방 방출이 7.73초에 보인다. 현재 리뷰의 기술 간격과 카메라 전환은 이보다 압축돼 있다. [참고 영상 전체](https://www.youtube.com/watch?v=AoS3bivvFNQ)

첫 연속 녹화에는 에디터 뷰포트가 다섯 프레임에 섞였다. 해당 시점에는 뷰포트 크기를 지정한 캡처를 요청해 전체 연계를 다시 녹화했다. 최종 297프레임 모두 크기와 에디터 화면 여부를 점검하고 MP4 전체 디코딩을 확인했다.
