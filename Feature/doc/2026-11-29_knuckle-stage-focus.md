# K 리뷰의 백열난무 무대와 잔광

SkillReview의 K 연계에 들어가면 주변 진열대와 독립 발판이 리뷰 카메라에서 사라지고, 현재 기술명과 두 인물, 발판, 공격 범위가 남는다. K를 끄거나 다른 카메라로 전환하면 진열대 표시가 돌아온다. 백열난무 마지막 섬광 뒤에도 서늘한 명암을 잠시 남겨 금빛 지면 방전과 공중 연무가 회색 바닥으로 바로 묻히지 않도록 했다. [참고 영상](https://www.youtube.com/watch?v=AoS3bivvFNQ&t=7s) · [설계](../architect/2026-11-29_knuckle-stage-focus.md)

기존 SkillReview의 발판 72개와 표지 15개에 로컬 표시용 태그를 저장했다. 별도 Unreal 에디터에서 맵을 다시 열어 212개 액터의 위치·회전·크기와 기존 태그를 대조했다. 반복 실행에서는 새 태그와 맵 저장이 발생하지 않았다. K에서 로컬 뷰가 가린 항목은 기존 스테이션과 무기를 포함해 200개였다. K 취소와 외부 카메라 전환 직후 이 목록은 0개로 돌아왔고 월드 표시 속성은 같았다. [맵 저장 및 재로드](evidence/knuckle-stage-focus-20261129/map-authoring.json) · [로컬 표시와 복귀](evidence/knuckle-stage-focus-20261129/review-validation.json)

이전 저작 시도는 헤드리스 명령에서 레벨 편집 모듈 초기화가 실패하거나 확대된 기존 백열난무 발판의 위치 확인에서 중단됐다. 실제 발판 경계로 연결을 확인하고 에디터에서 저장한 뒤, 별도 세션에서 맵의 상태와 렌더를 검증했다. [저작 시도 기록](evidence/knuckle-stage-focus-20261129/authoring-diagnostics.json)

고정 60Hz의 같은 720p 렌더에서 먼 바닥의 8비트 밝기 중앙값은 최종 타격 101ms 뒤 **114→89**, 202ms 뒤 **124→93**이었다. 101ms의 청백색과 금빛 표본 상위 10% 경계의 밝기는 기존의 약 100%였다. 두 인물의 자세와 범위 윤곽이 보였고, 202ms에는 최종 밝은 반사 뒤에 지면 방전과 연무를 확인했다. 축기 프레임에서 배경 진열대 영역의 밝은 픽셀 비율은 24.2%에서 0%로 내려갔다. [축기](evidence/knuckle-stage-focus-20261129/charge.png) · [101ms 방출](../../DevLog/20261129_KnuckleStageFocus/stage-focus.png) · [202ms 잔광](evidence/knuckle-stage-focus-20261129/afterglow-202ms.png) · [명암과 윤곽 전후 비교](evidence/knuckle-stage-focus-20261129/stage-light-paired.json)

실제 165×88cm 판정의 월드 위치와 카메라 투영을 확인했다. 피격과 범위 강조는 각각 8회 기록됐다. G의 공격 범위 표시를 끄고 켜는 동안 무대 표시가 유지됐다.

실제 뷰포트 영상 403프레임에서 복싱 동작과 타격·범위·조명 타이밍, 카메라를 기준과 대조했다. 마지막 타격 뒤 약 0.62초에 잔광 명암이 해제됐다. 연속 영상에서 넓은 검은 상단 띠를 검출하지 않았다. 와이드 비율의 일부 프레임에서는 오른쪽 위에 작은 검은 모서리가 남는다. [60fps 영상](evidence/knuckle-stage-focus-20261129/skill-review-knuckle-s83-stage-focus.mp4) · [연속 영상 검증](evidence/knuckle-stage-focus-20261129/video-verification.json)

에디터 빌드와 실제 SkillReview 18장, StartHub 프로그램 입력 18건과 720p 렌더 69장, 전투 지오메트리 자동화 3건을 통과했다. 실전 명중·빗나감의 방출, 피해 시각과 지면 연무를 기준과 대조했다. 최종 에디터와 테스트의 Unreal 로그 오류는 0건이었다. [실전 검증](evidence/knuckle-stage-focus-20261129/combat-regression.json)
