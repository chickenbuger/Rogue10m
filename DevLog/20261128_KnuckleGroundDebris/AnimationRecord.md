# 지면 파편과 기존 권투 타격 동기화

2026-11-28 KST, UE 5.8. 작업 사본은 `D:/Project/Rogue10m/tmp/KnuckleGroundDustWorktree20261128`의 `Sprint#50-1-knuckle-impact-debris`이며 기준은 `53505eff`다. 기존 세 권투 시퀀스와 몽타주를 열어 준비, 타격 및 회복과 새 지면 파편의 관계를 확인했다.

| 기술 | 공격 데이터 | 몽타주 · 프로젝트 파생 시퀀스 | 실제 파편을 만든 타격 |
| --- | --- | --- | --- |
| 연환권 | `DA_Attack_Knuckle_Primary01` | `AM_KnuckleBoxing_Jab` · `A_KnuckleBoxing_Jab` | 첫 타격 0.116667초 |
| 붕권 | `DA_Attack_Knuckle_Primary02` | `AM_KnuckleBoxing_BodyStraight` · `A_KnuckleBoxing_BodyStraight` | 첫 타격 0.116667초 |
| 백열난무 | `DA_Attack_Knuckle_Primary03` | `AM_KnuckleBoxing_Flurry` · `A_KnuckleBoxing_Flurry` | 마지막 6타 1.483333초 |

공격 데이터는 `/Game/DataAsset/AttackSkill/ClassCombat/Knuckle` 아래, 애니메이션과 몽타주는 `/Game/Rogue10m/Animation/Combat/Boxing/KnuckleReview` 아래에 있다. Manny 스켈레톤은 `/Game/Characters/Mannequins/Meshes/SK_Mannequin`이다. 동작은 `/Game/Rogue10m/Animation/Combat/Boxing`의 `A_BoxingLeftJab_Appearance`와 `A_BoxingRightJab_Appearance`를 사용한 프로젝트 파생본이다. 연환권과 붕권의 타격 몽타주 시각은 각각 0.150초, 0.160초다. [기존 디딤 기록](../20261128_KnuckleComboStep/AnimationRecord.md) · [기존 백열난무 축기 기록](../20261128_KnuckleFinisherCharge/AnimationRecord.md)

SkillReview 고정 60Hz PIE에서 백열난무의 준비, 6타 후 비행, 소멸을 비교했다. 6타 전 캡처는 해당 타격이 발생하기 전이며, 비행과 소멸은 직전 명중 신호 이후의 월드 시간을 기준으로 촬영했다. 파편은 시작 프레임과 이후 프레임의 월드 위치 및 사원수 회전을 비교했다. StartHub에선 60Hz 프로그램 입력과 실제 3인칭 화면을 사용해 기존 첫 피해 시각과 파편이 같은 프레임에 발생하는지 검증했다. [촬영과 좌표](../../Feature/doc/evidence/knuckle-ground-debris-20261128/review.json) · [실전 로그](../../Feature/doc/evidence/knuckle-ground-debris-20261128/gameplay.txt)
