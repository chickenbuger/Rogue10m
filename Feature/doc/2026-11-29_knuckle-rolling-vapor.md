# 백열난무 마지막 파동의 공중 연무

마지막 권격의 밝은 파동을 따라 서늘한 연무가 한쪽에서 올라가고, 그 뒤로 낮은 회갈색 연무가 반대쪽으로 굴러간다. 파동 위쪽에도 작은 금빛 가지가 갈라진다. 처음 청백색 면이 퍼질 때는 연무가 늦게 나타나 밝은 파동과 두 인물의 자세가 읽힌다. [참고 영상](https://www.youtube.com/watch?v=AoS3bivvFNQ&t=7s) · [설계](../architect/2026-11-29_knuckle-rolling-vapor.md)

기존 방출 Niagara 안에서 공중 연무 두 층과 작은 가지 한 층을 만든다. 연무는 구형 입자에 기존 월드 위치 기반 연기 재질을 입혀 입체로 퍼진다. 가지는 기존 입체 갈래 메시의 크기와 방향을 조절해 재사용한다. 낮은 먼지와 명중 시 생기는 지면 방전은 각기 다른 위치에서 재생된다.

고정 60Hz의 타격 약 168ms 뒤, 위 연무 입자 중심은 발판 위 **94~95cm**, 낮은 층은 **70~71cm**였다. 같은 시점의 높은 금빛 가지 중심은 약 **132cm**였다. 202ms에는 위쪽 가지가 사라지고 연무만 옅게 남았다. 352ms에는 마지막 방출 컴포넌트가 비활성화됐다. 실제 촬영에서 민트색 공격 범위와 두 인물의 회복 자세를 확인했다. [101ms 방출](evidence/knuckle-rolling-vapor-20261129/release-101ms.png) · [168ms 연무](../../DevLog/20261129_KnuckleRollingVapor/rolling-vapor.png) · [202ms 회복](evidence/knuckle-rolling-vapor-20261129/recovery-202ms.png)

첫 후보에서 흐린 밝은 연무가 회색 배경과 섞였다. 위쪽의 푸른 기와 낮은 회갈색을 어둡게 하고 알파를 높였다. 168ms의 같은 공중 영역에서 밝기 변화 방향이 같은 연결 표본은 12px 격자 기준 7→57개였다. 먼 배경 대조군의 평균 밝기 차이는 약 0.45 이하였다. 공격 범위의 변 검출 표본 수는 기준 버전과 같았다. [첫 후보 168ms](evidence/knuckle-rolling-vapor-20261129/pilot-low-contrast-168ms.png) · [전후 화면과 입자 측정](evidence/knuckle-rolling-vapor-20261129/review-paired.json) · [Niagara 설정·컴파일](evidence/knuckle-rolling-vapor-20261129/niagara.json)

실제 SkillReview 연속 영상 403프레임의 복싱 자세, 타격·범위 표시, 조명과 카메라 시각을 기준과 대조했다. 60Hz 리뷰 18장과 K 취소 및 G 공격 범위 전환을 확인했다. 발판에서 보이는 실제 범위는 165×88cm다. [60fps 연계 영상](evidence/knuckle-rolling-vapor-20261129/skill-review-knuckle-s81-rolling-vapor.mp4) · [연속 프레임 검증](evidence/knuckle-rolling-vapor-20261129/video-verification.json)

StartHub의 720p 프로그램 입력 18건과 렌더 69장, 전투 지오메트리 자동화 3건을 통과했다. 명중 상태에서 여섯 피해와 기존 명중 연무가 기록됐다. 빗나감에서는 공중 방출이 한 번 재생되고 피해와 지면 명중 연무는 발생하지 않았다. 검사한 Unreal 로그 오류는 0건이다. [실전 빗나감 200ms](evidence/knuckle-rolling-vapor-20261129/start-hub-miss-200ms.png) · [실전 검증](evidence/knuckle-rolling-vapor-20261129/combat-regression.json)

밝은 훈련장에서 공중 연무는 옅은 잔류층으로 보인다. 참고 영상에서는 연무와 방전이 화면의 더 넓은 부분을 덮는다.
