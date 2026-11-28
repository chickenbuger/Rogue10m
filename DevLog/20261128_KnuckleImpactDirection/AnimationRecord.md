# 너클 3연계의 피격 자세와 카메라

2026-11-28 KST, UE 5.8. `D:/Project/Rogue10m/tmp/KnuckleGroundDustWorktree20261128`에서 `Sprint#51-1-knuckle-impact-direction`을 진행했다. 기준은 `a956fb53`이다. SkillReview를 새로 열고 실제 60Hz D3D11 렌더 및 StartHub 프로그램 입력을 사용했다.

공격 데이터는 `/Game/DataAsset/AttackSkill/ClassCombat/Knuckle`의 `DA_Attack_Knuckle_Primary01`, `Primary02`, `Primary03`이다. 공격 몽타주와 시퀀스는 `/Game/Rogue10m/Animation/Combat/Boxing/KnuckleReview`의 기존 `AM_KnuckleBoxing_Jab`, `AM_KnuckleBoxing_BodyStraight`, `AM_KnuckleBoxing_Flurry`와 각 `A_` 시퀀스다.

| 표시 | 원본 및 적용 |
| --- | --- |
| 대상 | `/Game/Characters/Mannequins/Meshes/SKM_Quinn_Simple`, Manny `SK_Mannequin` 스켈레톤 |
| 대기 | `/Game/Characters/Mannequins/Anims/Unarmed/MM_Idle` |
| 연환권과 백열난무 1~5타 | `MM_HitReact_Front_Lgt_01`에서 파생한 `A_KnuckleDefender_Light` |
| 붕권 | `MM_HitReact_Front_Hvy_01`에서 파생한 `A_KnuckleDefender_Heavy` |
| 백열난무 6타 | 강한 피격의 첫 0.28초에서 파생한 `A_KnuckleDefender_Fall`. 120fps, 0.80초 |

기존 피격 원본들은 `/Game/Characters/Mannequins/Anims/Rifle/HitReact`에 있다. 새 시퀀스 3개는 공격 몽타주와 같은 KnuckleReview 폴더에 저장했다. 마지막 동작은 피격자의 골반을 중심으로 뒤로 88° 기울이며, 골반을 최대 54cm 물리고 주요 관절의 지면 여유에 맞췄다.

PIE에서 피격 시작과 각 Impact 큐가 같은 프레임이었다. 최종 자세 지표는 월드 센티미터로 머리 이동 133.44cm, 골반 뒤로 63.78cm, 머리·골반 높이 차 1.36cm였다. StartHub의 확인된 첫 피해는 연환권·붕권 0.116667초이고 백열난무 마지막 피해는 1.483333초였다. 카메라 중심과 조준 방향을 매 프레임 따로 측정했다. [촬영·관절 위치](../../Feature/doc/evidence/knuckle-impact-direction-20261128/review.json) · [실제 전투](../../Feature/doc/evidence/knuckle-impact-direction-20261128/gameplay.txt)
