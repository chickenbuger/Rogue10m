# 백열난무 지면 연무와 기존 권투 동작 검증

2026-11-29에 기준 `0baef2c0` 위의 `Sprint#91-1-knuckle-finisher-dust-wake` 작업 사본에서 Unreal 5.8 Win64 Development Editor를 사용했다. 활성 기술은 `/Game/DataAsset/AttackSkill/ClassCombat/Knuckle/DA_Attack_Knuckle_Primary03`이다. 프로젝트의 복싱 원본 `A_BoxingLeftJab_Appearance`와 `A_BoxingRightJab_Appearance`에서 만든 프로젝트 파생 `/Game/Rogue10m/Animation/Combat/Boxing/KnuckleReview/A_KnuckleBoxing_Flurry`, `/Game/Rogue10m/Animation/Combat/Boxing/KnuckleReview/AM_KnuckleBoxing_Flurry`를 Manny `/Game/Characters/Mannequins/Meshes/SKM_Manny_Simple`으로 재생했다.

고정 60Hz에서 프로그램 K·G 입력으로 양손 축기, 마지막 주먹, 가드 복귀를 확인했다. 예정 최종 타격 포즈는 1.8602초이고 관측 포즈는 약 1.868초였다. 18개의 같은 카메라와 월드 시각에서 양손과 발의 월드 위치를 cm 단위로 대조했다. 마지막 타격 뒤 202ms에 지면 방전과 파편이 보이고, 352ms에 낮은 연무가 방전 양옆에 남는다. 확인한 기본 판정은 165×88cm다. [202ms](../../Feature/doc/evidence/knuckle-finisher-dust-wake-20261129/ground-202ms.png) · [352ms](dust-wake.png) · [연속 영상](../../Feature/doc/evidence/knuckle-finisher-dust-wake-20261129/skill-review-knuckle-s91-dust-wake.mp4)

StartHub는 프로그램 입력과 실제 D3D11 렌더링으로 확인했다. 여섯 타격의 피해 시각과 마지막 권격의 손목 좌표를 같은 월드 프레임에서 비교했다. [실전 회귀 검증](../../Feature/doc/evidence/knuckle-finisher-dust-wake-20261129/combat-regression.json)
