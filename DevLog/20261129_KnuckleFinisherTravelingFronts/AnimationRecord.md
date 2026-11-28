# 백열난무 마지막 타격의 복싱 동작과 전방 방출

2026-11-29 KST에 격리 작업본의 `Sprint#71-1-knuckle-finisher-traveling-fronts`에서 `631d45ce`와 비교했다. Manny 권투의 좌우 잽으로 편집한 프로젝트 시퀀스와 해당 몽타주를 실제로 재생했다. 이번 변경은 여섯 번째 타격의 방출 자산에 적용했다. [복싱 소스와 체중 회수](../20261129_KnuckleFinisherWeightedRelease/AnimationRecord.md)

| 항목 | 경로 |
| --- | --- |
| 공격 데이터 | `/Game/DataAsset/AttackSkill/ClassCombat/Knuckle/DA_Attack_Knuckle_Primary03` |
| 몽타주 | `/Game/Rogue10m/Animation/Combat/Boxing/KnuckleReview/AM_KnuckleBoxing_Flurry` |
| 시퀀스 | `/Game/Rogue10m/Animation/Combat/Boxing/KnuckleReview/A_KnuckleBoxing_Flurry` |
| 기준 메시 | `/Game/Characters/Mannequins/Meshes/SK_Mannequin` |

- 시퀀스는 120fps 316프레임이며 유효 재생률은 1.24다. 저작상 마지막 접촉은 몽타주 시간 1.8602초다. 실제 StartHub 프로그램 입력에서는 공격 수락 후 1.483333초에 여섯 번째 피해가 들어갔다.
- 60Hz SkillReview에서 준비부터 마지막 주먹과 명중 뒤 회복까지 확인했다. 방출 17·50·101ms 화면의 기준은 마지막 피격의 시뮬레이션 시간이다. StartHub에서는 월드 후틱에 기록된 실제 오른손 소켓을 기준으로 비교했다. [구현과 검증](../../Feature/doc/2026-11-29_knuckle-finisher-traveling-fronts.md)
- StartHub에서 기준 실행과 비교한 여섯 피해 시각과 마지막 접촉 오른손 월드 위치가 일치했다. [준비](../../Feature/doc/evidence/knuckle-finisher-traveling-fronts-20261129/review-ready.png) · [방출](traveling-fronts.png) · [회복 352ms](../../Feature/doc/evidence/knuckle-finisher-traveling-fronts-20261129/review-recovery-352ms.png)
