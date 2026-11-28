# 백열난무 주먹 가속과 타격 후 체중

2026-11-29 KST에 격리 작업본의 `Sprint#68-1-knuckle-finisher-weighted-release`에서 작업했다. 이전 지면 연무가 들어간 `2aea1fb6`의 모션과 대조했다. [기존 좌우 잽과 Manny 스켈레톤](../20261129_KnuckleFinisherChamber/AnimationRecord.md)

| 항목 | 경로 |
| --- | --- |
| 공격 데이터 | `/Game/DataAsset/AttackSkill/ClassCombat/Knuckle/DA_Attack_Knuckle_Primary03` |
| 몽타주 | `/Game/Rogue10m/Animation/Combat/Boxing/KnuckleReview/AM_KnuckleBoxing_Flurry` |
| 시퀀스 | `/Game/Rogue10m/Animation/Combat/Boxing/KnuckleReview/A_KnuckleBoxing_Flurry` |
| 기준 메시 | `/Game/Characters/Mannequins/Meshes/SK_Mannequin` |

- 시퀀스는 120fps 316프레임, 유효 재생률 1.24다. 208~222번 키에서 상체를 재보간했고, 242~282번 키에서 골반·가슴·발볼을 맞췄다. 저작상 마지막 접촉은 1.8602초, StartHub의 마지막 피해는 공격 수락 후 1.483333초다.
- 준비, 마지막 6타의 방출과 168·202ms의 체중 회수를 SkillReview에서 확인했다. 60Hz StartHub 시뮬레이션의 두 연속 프레임에서 오른손목 이동량을 월드 좌표의 조준 축에 투영했다. 6타 피해 프레임의 위치 차이는 0.0023cm 이하였다. [회복 화면](weighted-recovery.png) · [렌더 과정과 수치](../../Feature/doc/2026-11-29_knuckle-finisher-weighted-release.md)
