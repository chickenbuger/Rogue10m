# 연환권·붕권 명중 효과의 동작 검증

2026-11-28 KST, `Sprint#48-1-knuckle-impact-dust`의 기준 커밋 `a9042aca`에서 `D:/Project/Rogue10m/tmp/KnuckleGroundDustWorktree20261128`를 만들었다. UE 5.8 SkillReview를 새 에디터에서 열고 프로그램 입력으로 재생했다. 이 작업은 두 기술의 기존 권투 동작 위에 지면 먼지 Niagara를 조정하는 범위다.

| 기술 | 런타임 공격 데이터 | 기존 몽타주와 파생 시퀀스 | 기존 준비·접촉·회복 |
| --- | --- | --- | --- |
| 연환권 | `DA_Attack_Knuckle_Primary01` | `AM_KnuckleBoxing_Jab`, `A_KnuckleBoxing_Jab` | 몽타주 접촉 0.150초 · 유효 배속 1.34배 |
| 붕권 | `DA_Attack_Knuckle_Primary02` | `AM_KnuckleBoxing_BodyStraight`, `A_KnuckleBoxing_BodyStraight` | 몽타주 접촉 0.160초 · 유효 배속 1.40배 |

공격 데이터는 `/Game/DataAsset/AttackSkill/ClassCombat/Knuckle`에 있다. 두 동작은 각각 프로젝트의 `A_BoxingLeftJab_Appearance`, `A_BoxingRightJab_Appearance`에서 Manny로 파생했다. 기존 몽타주와 파생 시퀀스는 `/Game/Rogue10m/Animation/Combat/Boxing/KnuckleReview`에 있다. 이전 변경에서 측정한 발 끝과 손목의 궤적과 전체 에셋 경로를 함께 참고했다. [기존 애니메이션 기록](../20261128_KnuckleOpeningStrikes/AnimationRecord.md)

SkillReview의 프로그램 PIE에서 준비 자세, 타격 후 약 80ms 및 약 140ms를 촬영했다. 연환권과 붕권은 준비 자세부터 손을 뻗은 뒤 회수하는 구간까지 기존 권투 클립을 재생했다. 기존 백열난무를 포함해 세 기술의 8타에 발사와 명중 신호가 각각 8회 작동했다. [캡처 시각](../../Feature/doc/evidence/knuckle-impact-dust-20261128/capture-timing.json)

StartHub 평지의 60Hz 프로그램 입력에서 연환권과 붕권의 첫 피해는 입력 수락 후 0.116667초다. 두 기술과 백열난무의 피해 시각은 이전 3인칭 기록과 일치했다. 실제 플레이어 카메라의 붕권 방전, 명중점, 판정 경계를 검사했다. [실전 피해 시각](../../Feature/doc/evidence/knuckle-impact-dust-20261128/gameplay-timing.json) · [붕권 방전](../../Feature/doc/evidence/knuckle-impact-dust-20261128/game-cross-flight.png)
