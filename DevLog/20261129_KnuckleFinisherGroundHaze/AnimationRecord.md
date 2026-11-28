# 백열난무 마지막 타격과 잔류 연무

2026-11-29 KST, 격리 작업본의 `Sprint#67-1-knuckle-finisher-ground-haze`에서 `9128351e`를 기준으로 비교했다. 기존 Manny 권투 좌우 잽을 사용한 시퀀스의 120fps 인플레이스 재생과 몽타주의 유효 재생률 1.24를 사용했다. 이번 시각 변경은 마지막 타격 이후의 지면 Niagara다. [권투 애니메이션 출처와 원래 키](../20261129_KnuckleFinisherChamber/AnimationRecord.md)

| 자산 | 경로 |
| --- | --- |
| 공격 데이터 | `/Game/DataAsset/AttackSkill/ClassCombat/Knuckle/DA_Attack_Knuckle_Primary03` |
| 몽타주 | `/Game/Rogue10m/Animation/Combat/Boxing/KnuckleReview/AM_KnuckleBoxing_Flurry` |
| 시퀀스 | `/Game/Rogue10m/Animation/Combat/Boxing/KnuckleReview/A_KnuckleBoxing_Flurry` |
| 스켈레톤의 기준 메시 | `/Game/Characters/Mannequins/Meshes/SK_Mannequin` |
| 지면 연무 | `/Game/Rogue10m/VFX/Character/Combat/Knuckle/NS_KnuckleEnergy_FlurryGroundHaze` |

- 몽타주에서 마지막 접촉 예정은 1.8602초다. 실제 StartHub 프로그램 입력에서 공격 수락 후 1.483333초에 마지막 피해가 기록됐다. 마지막 피해 프레임의 오른손 월드 위치와 그 뒤 50ms의 오른손 전방 조준 축 이동량은 기준과 각각 0.000cm 차이다. 60Hz의 시뮬레이션 시간과 촬영 요청 프레임으로 타격을 대조했다.
- SkillReview에서는 마지막 명중 50ms의 방출, 201ms의 피격 반응과 연무, 352ms와 519ms의 가드 복귀를 관찰했다. StartHub에서는 같은 기술을 기본 3인칭으로 재생해 마지막 피해로부터 200ms에 명중과 빗나감을 촬영했다. [Review 201ms](ground-haze.png) · [실전 캡처와 수치](../../Feature/doc/2026-11-29_knuckle-finisher-ground-haze.md)
