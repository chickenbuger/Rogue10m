# 백열난무 마지막 접촉과 섬광

2026-11-29 KST에 `Sprint#66-1-knuckle-finisher-impact-burst`에서 기존 권투 동작을 사용해 명중 시점과 새 섬광을 비교했다. 기준 커밋은 `bba9411e`다. `DA_Attack_Knuckle_Primary03`의 `AM_KnuckleBoxing_Flurry`는 기존 Manny 좌우 잽에서 파생한 `A_KnuckleBoxing_Flurry`를 재생한다. 원본 시퀀스는 120fps, 유효 재생률은 1.24다. [권투 애니메이션 경로 및 축기 기록](../20261129_KnuckleFinisherChamber/AnimationRecord.md)

- 몽타주에서 마지막 접촉 예정은 1.8602초다. SkillReview 60Hz 프로그램 입력에서는 마지막 피해 반응으로부터 약 17·50·101·201ms 뒤에 같은 카메라로 화면을 요청했다. 앞서 확인한 오른손 궤적을 기준으로 손이 내질러지는 지점의 섬광과 후속 연무를 확인했다. [17ms 섬광](finisher-impact-burst.png) · [50ms 방출](../../Feature/doc/evidence/knuckle-finisher-impact-burst-20261129/review-contact-50ms.png) · [201ms 회복](../../Feature/doc/evidence/knuckle-finisher-impact-burst-20261129/review-recovery-201ms.png)
- 실전 StartHub에서 여섯 번째 피해는 공격 수락 후 1.483333초였고, 3인칭 표시의 마지막 피해 프레임 오른손 위치는 이전 실행과 일치했다. 같은 프로그램 입력에서 최종 발사와 명중 시스템을 50ms에 확인했다. [실전 촬영](../../Feature/doc/evidence/knuckle-finisher-impact-burst-20261129/live-hit-50ms.png)
