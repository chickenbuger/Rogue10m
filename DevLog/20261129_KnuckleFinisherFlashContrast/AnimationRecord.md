# 백열난무 동작과 첫 섬광 검증

2026-11-29에 `Sprint#88-1-knuckle-finisher-flash-contrast` 작업 사본의 Unreal 5.8 Win64 Development Editor에서 검증했다. 기준 커밋은 `9e8adf0a`다. 활성 기술은 `/Game/DataAsset/AttackSkill/ClassCombat/Knuckle/DA_Attack_Knuckle_Primary03`이다. 활성 시퀀스와 몽타주는 `/Game/Rogue10m/Animation/Combat/Boxing/KnuckleReview/A_KnuckleBoxing_Flurry`와 `/Game/Rogue10m/Animation/Combat/Boxing/KnuckleReview/AM_KnuckleBoxing_Flurry`다. 프로젝트의 복싱 `A_BoxingLeftJab_Appearance`와 `A_BoxingRightJab_Appearance`에서 파생한 기존 권투 동작을 Manny `/Game/Characters/Mannequins/Meshes/SKM_Manny_Simple`에 재생했다. 변경은 방출 광원과 마지막 명중 Niagara의 메시 렌더러에 적용했다.

고정 60Hz SkillReview 프로그램 K·G 입력으로 준비, 권격 직후 방출, 가드 복귀를 녹화했다. 마지막 타격의 예정 몽타주 포즈는 1.860초이고 관측 포즈는 1.868초였다. 같은 월드 시각과 카메라로 찍은 18개의 고정 프레임에서 양손의 월드 좌표, 타격·범위 각 8회와 165×88cm 경계를 기준과 대조했다. 마지막 타격 후 17ms에는 상대 몸통 일부에 밝은 영역이 남았고 50ms에는 두 인물과 판정선, 전방 파동이 보였다. [첫 타격 프레임](flash-contrast.png) · [50ms](../../Feature/doc/evidence/knuckle-finisher-flash-contrast-20261129/release-50ms.png) · [연속 영상](../../Feature/doc/evidence/knuckle-finisher-flash-contrast-20261129/skill-review-knuckle-s88-flash-contrast.mp4)

StartHub 프로그램 입력 후 여섯 타격의 피해 시각과 양손목의 월드 좌표를 센티미터 단위로 대조했다. 마지막 피해는 1.483333초였다. 두 렌더 검증에는 프로그램 입력을 사용했다. [실전 회귀 검증](../../Feature/doc/evidence/knuckle-finisher-flash-contrast-20261129/combat-regression.json)
