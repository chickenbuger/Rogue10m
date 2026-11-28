# SkillReview에서 백열난무 마무리를 크게 보는 구도

SkillReview의 K 연계에서 백열난무 5타 뒤 카메라가 앞쪽으로 내려가 양손과 축기 자세를 가까이 보여준다. 마지막 권격 직전부터 앞쪽 파동으로 시선을 옮기고 약 0.33초 뒤 기본 시점으로 복귀한다. 기술명과 165×88cm 범위 안내는 방출 경로에서 화면 왼쪽 위로 옮겼다. K를 취소하거나 다른 기술로 넘어가면 기술명 위치도 돌아간다. [참고 영상](https://www.youtube.com/watch?v=AoS3bivvFNQ&t=7s) · [설계](../architect/2026-11-29_knuckle-release-framing.md)

같은 720p 리뷰의 실제 투영에서 공격자 주요 관절의 세로 폭은 축기 때 **245→340px**, 마지막 타격 101ms 뒤 **216→263px**였다. 방출 카메라의 하향각은 약 **23.4→20.4°**였다. 기존 43° 축기 렌즈와 48° 방출 렌즈를 이용해 이 시점 변화를 별도로 만들었다. 청백색 파동 앞에 겹치던 이름표를 옮기자 주먹에서 앞으로 이어지는 VFX와 금빛 외곽이 한 화면에 보였다. [축기 구도](evidence/knuckle-release-framing-20261129/charge-framing.png) · [방출 101ms](../../DevLog/20261129_KnuckleReleaseFraming/release-framing.png)

공격 범위 네 모서리를 실제 카메라의 위치·각도·렌즈에서 다시 투영해 확인했다. 60Hz에서 피격과 범위 강조 각각 8회, G 범위 전환을 확인했다. 축기 중 K를 눌렀을 때 원래 90° 시점과 기술명 기본 위치가 복구됐고, 취소한 최종 타격은 재생되지 않았다. [회복 202ms](evidence/knuckle-release-framing-20261129/ground-202ms.png)

첫 카메라 후보는 구도를 넓혔지만 화면 위에 레벨 바깥의 검은 띠가 드러났다. 시선을 약간 내리고 이름표의 높이를 다시 조정했다. 상단의 검은 띠가 검출된 720p 캡처는 첫 후보 8장, 최종 후보 0장이었다. 다른 기술의 작은 진열대 일부는 왼쪽 위 배경에 남아 있다. [첫 후보 101ms](evidence/knuckle-release-framing-20261129/pilot-horizon-101ms.png) · [카메라·투영·복귀 기록](evidence/knuckle-release-framing-20261129/review-camera.json)

같은 방출 101ms 프레임에서 청색 기준 픽셀의 중앙 90%가 차지한 화면 폭은 **178→300px**였다. 이 수치는 카메라가 보여준 720p 영역이다. 같은 프레임에서 민트색 공격 범위의 투영 면적은 약 **17,342→20,153px²**였다. [720p 전후 구도 비교](evidence/knuckle-release-framing-20261129/framing-paired.json) · [상단 검은 띠 검증](evidence/knuckle-release-framing-20261129/horizon-720p.json)

연속 실제 뷰포트 403프레임에서 복싱 동작, 렌즈, 조명 및 타격·범위 시점을 기준과 대조했다. 백열난무 구간 97프레임에 시점 변화가 기록됐다. 새 카메라 영상의 프레임 403개에서 넓은 검은 띠 또는 잘못된 시점은 검출되지 않았다. 넓은 화면 비율의 영상에서는 방출 100ms 부근 오른쪽 위에 작은 검은 모서리가 남는다. [60fps 연계 영상](evidence/knuckle-release-framing-20261129/skill-review-knuckle-s82-release-framing.mp4) · [연속 영상 검증](evidence/knuckle-release-framing-20261129/video-verification.json)

에디터 빌드, StartHub 720p 프로그램 입력 18건과 렌더 69장, 전투 지오메트리 자동화 3건을 통과했다. 실전 명중과 빗나감의 방출·피해·지면 효과를 앞 버전과 대조했다. 실제 렌더 로그 오류는 0건이었다. [실전 회귀 검증](evidence/knuckle-release-framing-20261129/combat-regression.json)
