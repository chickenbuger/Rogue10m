# 백열난무 축기와 전방 방출의 조명

백열난무 5타 뒤 양손 사이의 금빛이 발판과 몸을 비추고 마지막 타격에 가까워질수록 오른주먹으로 모인다. 마지막 권격이 나가면 빛의 중심이 Niagara의 시작 위치에서 진행 방향으로 옮겨가며 옅어진다. 같은 포인트 라이트 하나를 SkillReview와 실전 3인칭 연계에 재사용했다. [참고 영상](https://www.youtube.com/watch?v=AoS3bivvFNQ&t=7s) · [설계](../architect/2026-11-29_knuckle-finisher-light.md)

- 같은 포즈와 카메라의 720p 화면에서 축기 중 발판의 세 지점이 8비트 밝기 중앙값 기준 약 21~30만큼 밝아졌다. 방출 50ms 뒤에는 경로를 따라 25·100·175cm의 지점에서 약 32·38·34만큼 밝아졌다. 101ms 뒤에는 시작점 부근이 기존 밝기로 돌아왔고 175cm에서 약 27만큼 밝았다. 멀리 떨어진 배경의 밝기 변화는 약 1 이하였다. [축기](../../DevLog/20261129_KnuckleFinisherLight/charge-light.png) · [방출 50ms](evidence/knuckle-finisher-light-20261129/release-50ms.png) · [방출 101ms](evidence/knuckle-finisher-light-20261129/release-101ms.png)
- 같은 K 연계에서 방출 17·50·101ms에 빛이 각각 37·101·170cm 전진했고 202ms 캡처에서는 꺼졌다. 피격과 범위 강조를 각각 8회 확인했다. 축기 중 K로 취소하면 광원과 리뷰 카메라가 해제됐고 G로 165×88cm 범위 표시를 전환했다. 축기 중 민트색은 옅어졌지만 네 변의 밝기 경계는 같은 표본 수로 검출됐다. 방출 50ms에 앞쪽 변의 대비가 잠시 낮아졌다. [광원 위치·밝기·공격 범위 실측](evidence/knuckle-finisher-light-20261129/review-render.json) · [동작 기록](../../DevLog/20261129_KnuckleFinisherLight/AnimationRecord.md)
- 첫 광량 후보에서 발판과 인물의 반사가 강해 범위를 읽기 어려웠다. 축기와 방출 최대 광량을 235lm와 820lm로 줄이고 반사 강도를 0.22로 조정한 뒤 같은 구도를 다시 확인했다. [초기 후보의 반사와 범위](evidence/knuckle-finisher-light-20261129/pilot-overexposure-50ms.png)

에디터 빌드와 실제 SkillReview 연계 렌더를 통과했다. 연속 영상 403프레임의 기존 복싱 재생 위치, 타격과 범위 시각, 카메라를 기준 버전과 대조했다. 포인트 라이트는 발사 뒤 200ms 프레임에서 소등됐다. [60fps 연계 영상](evidence/knuckle-finisher-light-20261129/skill-review-knuckle-s79-finisher-light.mp4) · [연속 프레임 검증](evidence/knuckle-finisher-light-20261129/video-verification.json)

참고 영상에서 마지막 파동은 캐릭터 앞쪽의 더 넓은 화면을 채운다. 이 버전은 두 인물과 바닥의 공격 범위를 함께 보여주는 기존 SkillReview 구도에서 검증했다.

StartHub에서 기본 공격 연계를 프로그램 입력으로 실행해 18건·69장과 Unreal 로그 오류 0건을 확인했다. 명중과 빗나감에서 축기·전진 조명이 모두 켜졌고 회복 시에는 꺼졌다. 명중 때는 기존 여섯 피해, 마지막 명중 VFX, 지면 파동이 발생했다. 빗나감 때는 피해와 명중 효과가 발생하지 않았다. 전투 기하 자동화 3건을 통과했다. [실전 회귀 검증](evidence/knuckle-finisher-light-20261129/combat-regression.json)
