# 백열난무에서 축기가 오른손으로 모이는 시점

2026-11-29 KST에 `Sprint#65-1-knuckle-finisher-charge-orbit`에서 기존 Manny 권투 시퀀스를 골격 기준으로 사용했다. 기준 커밋은 `2ac26199`다. `DA_Attack_Knuckle_Primary03`이 `AM_KnuckleBoxing_Flurry`를 재생한다. 기존 120fps의 `A_KnuckleBoxing_Flurry`는 프로젝트 권투의 좌우 잽에서 파생됐다. [원본 경로와 편집 기록](../20261129_KnuckleFinisherChamber/AnimationRecord.md)

- 몽타주에 예정된 마지막 접촉은 1.8602초, 유효 재생률은 1.24다. 새 원호는 축기 종료 예정 시각을 기준으로 약 435ms 전부터 몸통 주변에서 보인다. 보이는 크기를 줄이면서 월드 공간의 `hand_r` 소켓으로 중심을 이동한다.
- `SkillReview`의 동일 720p 60Hz 촬영에서 실제 마지막 피격 약 201ms 전과 84ms 전의 메시 중심을 오른손에 대조했다. 거리는 약 50.7→14.1cm였다. 명중 후 16.7ms에는 축기 섹션이 비었고 전방 방출이 보였다. [축기](finisher-charge-orbit.png) · [수렴](../../Feature/doc/evidence/knuckle-finisher-charge-orbit-20261129/review-near-palm.png) · [방출 시작](../../Feature/doc/evidence/knuckle-finisher-charge-orbit-20261129/review-release-onset.png) · [회복](../../Feature/doc/evidence/knuckle-finisher-charge-orbit-20261129/review-recovery.png)
- StartHub의 60Hz 프로그램 입력에서 수락 후 1.233333초에 축기 화면을 요청하고 완료된 720p 이미지를 확인했다. 여섯 번째 피해는 수락 후 1.483333초였고, 마지막 피해 프레임의 오른손 위치는 이전 실행과 일치했다. 게임 카메라에서도 손과 몸 주변의 원호를 확인했다. [실전 촬영](../../Feature/doc/evidence/knuckle-finisher-charge-orbit-20261129/live-peak.png)
