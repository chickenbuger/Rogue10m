# 백열난무 파동의 잔류와 기존 권투 동작

2026-11-29에 기준 `849d6758` 위의 `Sprint#92-1-knuckle-finisher-air-handoff` 작업 사본에서 Unreal 5.8 Win64 Development Editor를 사용했다. 활성 기술은 `/Game/DataAsset/AttackSkill/ClassCombat/Knuckle/DA_Attack_Knuckle_Primary03`이다. 프로젝트 복싱 원본 `A_BoxingLeftJab_Appearance`, `A_BoxingRightJab_Appearance`에서 파생한 `/Game/Rogue10m/Animation/Combat/Boxing/KnuckleReview/A_KnuckleBoxing_Flurry`와 `/Game/Rogue10m/Animation/Combat/Boxing/KnuckleReview/AM_KnuckleBoxing_Flurry`를 Manny `/Game/Characters/Mannequins/Meshes/SKM_Manny_Simple`으로 재생했다.

고정 60Hz에서 프로그램 K·G 입력으로 축기, 권격과 가드 복귀를 촬영했다. 예정 마지막 타격 포즈는 몽타주 1.8602초이고 관측 위치는 약 1.868초였다. 같은 카메라로 찍은 18개 타이밍과 연속 403프레임에서 양손과 발의 월드 위치를 cm 단위로 대조했다. 기존 165×88cm 범위를 확인했고 시선과 자세는 S91과 일치했다. [타격 뒤 133ms](../../Feature/doc/evidence/knuckle-finisher-air-handoff-20261129/native-wave-133ms.png) · [168ms](air-handoff.png) · [연속 영상](../../Feature/doc/evidence/knuckle-finisher-air-handoff-20261129/skill-review-knuckle-s92-air-handoff.mp4)

StartHub에서 프로그램 입력과 D3D11 렌더링으로 여섯 피해 시각과 양손목의 월드 좌표를 같은 프레임에서 대조했다. [실전 회귀 검증](../../Feature/doc/evidence/knuckle-finisher-air-handoff-20261129/combat-regression.json)
