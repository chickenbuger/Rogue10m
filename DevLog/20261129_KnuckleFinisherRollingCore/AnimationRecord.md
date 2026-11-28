# 백열난무 파동의 입체 갈래와 기존 권투 타격 검증

2026-11-29에 기준 `df0608d6` 위의 `Sprint#89-1-knuckle-finisher-rolling-core` 작업 사본에서 Unreal 5.8 Win64 Development Editor를 사용했다. 활성 기술은 `/Game/DataAsset/AttackSkill/ClassCombat/Knuckle/DA_Attack_Knuckle_Primary03`이다. 기존 복싱 `A_BoxingLeftJab_Appearance`와 `A_BoxingRightJab_Appearance`의 프로젝트 파생 `/Game/Rogue10m/Animation/Combat/Boxing/KnuckleReview/A_KnuckleBoxing_Flurry`와 `/Game/Rogue10m/Animation/Combat/Boxing/KnuckleReview/AM_KnuckleBoxing_Flurry`를 Manny `/Game/Characters/Mannequins/Meshes/SKM_Manny_Simple`으로 재생했다.

고정 60Hz에서 프로그램 K·G 입력으로 준비, 타격 직후 방출, 가드 복귀를 촬영했다. 마지막 타격의 예정 몽타주 포즈는 1.860초이고 관측 포즈는 1.868초였다. S88의 같은 18개 시점과 구도에서 양손의 월드 좌표와 타격·범위 각 8회, 165×88cm 판정을 대조했다. 타격 후 50·101ms에 상대 너머의 파동이 갈라지고, 회수 시점에는 바닥 금빛 가지와 연무가 보인다. [타격 50ms 뒤](../../Feature/doc/evidence/knuckle-finisher-rolling-core-20261129/release-50ms.png) · [대표 화면](rolling-core.png) · [연계 영상](../../Feature/doc/evidence/knuckle-finisher-rolling-core-20261129/skill-review-knuckle-s89-rolling-core.mp4)

StartHub 프로그램 입력 경로에서 타격 시각과 양쪽 손목의 실제 월드 좌표를 센티미터 단위로 비교했다. [실전 검증](../../Feature/doc/evidence/knuckle-finisher-rolling-core-20261129/combat-regression.json)
