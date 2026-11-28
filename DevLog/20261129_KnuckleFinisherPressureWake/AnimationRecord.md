# 백열난무 복싱 모션과 청백색 방출 검증

2026-11-29 KST에 `Sprint#72-1-knuckle-finisher-pressure-wake`의 격리 작업본을 `3be1b7e7`과 비교했다. 기존 Manny 권투 좌우 잽 파생 시퀀스를 그대로 재생해 마지막 주먹과 추가 방출이 동시에 읽히는지 확인했다. [기존 좌우 잽 출처와 체중 회수 보정](../20261129_KnuckleFinisherWeightedRelease/AnimationRecord.md)

| 항목 | 경로 |
| --- | --- |
| 공격 데이터 | `/Game/DataAsset/AttackSkill/ClassCombat/Knuckle/DA_Attack_Knuckle_Primary03` |
| 몽타주 | `/Game/Rogue10m/Animation/Combat/Boxing/KnuckleReview/AM_KnuckleBoxing_Flurry` |
| 시퀀스 | `/Game/Rogue10m/Animation/Combat/Boxing/KnuckleReview/A_KnuckleBoxing_Flurry` |
| 기준 메시 | `/Game/Characters/Mannequins/Meshes/SK_Mannequin` |

- 시퀀스는 120fps 316프레임이며 유효 재생률은 1.24다. 저작상 마지막 접촉은 몽타주 시간 1.8602초다. StartHub 프로그램 입력의 마지막 피해는 수락 뒤 1.483333초였다. 여섯 피해 시각과 마지막 타격의 오른손 월드 좌표를 기준 실행과 대조했다.
- SkillReview에서 60Hz 고정으로 준비, 마지막 주먹과 회복을 재생했다. StartHub의 방출 캡처는 마지막 발사 기준 50ms, 공격과 피해 시각은 실제 월드 후틱 기준이다. [StartHub 50ms](pressure-wake.png) · [동작과 이펙트 검증](../../Feature/doc/2026-11-29_knuckle-finisher-pressure-wake.md)
