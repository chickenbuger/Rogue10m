# 백열난무 마지막 권격의 몸통과 주먹 기록

`Sprint#86-1-knuckle-flurry-body-drive` 작업 사본에서 Unreal 5.8의 Manny `/Game/Characters/Mannequins/Meshes/SKM_Manny_Simple`과 프로젝트에 있던 `A_BoxingLeftJab_Appearance`, `A_BoxingRightJab_Appearance` 파생 키를 사용했다. 활성 기술 정의는 `/Game/DataAsset/AttackSkill/ClassCombat/Knuckle/DA_Attack_Knuckle_Primary03`이다. 시퀀스와 몽타주는 `/Game/Rogue10m/Animation/Combat/Boxing/KnuckleReview/A_KnuckleBoxing_Flurry`, `/Game/Rogue10m/Animation/Combat/Boxing/KnuckleReview/AM_KnuckleBoxing_Flurry`다.

316구간·317개 키의 120Hz 인플레이스 시퀀스를 게임에서 재생 배율 1.24로 사용한다. RAW 키 202~221에서 골반·가슴, 오른팔 회전과 발 지지용 다리를 조정했다. 마지막 타격 예정 포즈는 몽타주 1.860초, SkillReview에서 관측한 포즈는 1.868초였다. [저작과 검증](../../Feature/doc/2026-11-29_knuckle-flurry-body-drive.md)

SkillReview의 프로그램 K·G 입력을 사용해 −X를 전진, +Z를 위로 삼아 월드 cm 좌표를 쟀다. 고정 60Hz의 마지막 타격 약 183ms 전부터 150ms 후까지 연속 표본 21개를 기록했다. 가까운 측면 화면은 카메라를 고정해 디딤과 자세 변화가 읽히는 시점에서 촬영했다. [타격 약 83ms 전](body-drive.png) · [타격 직후](../../Feature/doc/evidence/knuckle-flurry-body-drive-20261129/side-contact.png) · [방출 직후 회수 시작](../../Feature/doc/evidence/knuckle-flurry-body-drive-20261129/side-plus-100ms.png)

StartHub의 프로그램 입력 뒤 0.150000, 0.266667, 0.383333, 0.483333, 0.600000, 1.483333초에 피해를 기록했다. 직전 소켓 표본은 입력 1.466667초, 시퀀스 위치 1.855041초였다. 좌표와 맞닿는 높이를 비교한 60Hz 표본, 피해 시각, 빗나감의 피해 0회를 남겼다. [실전 비교](../../Feature/doc/evidence/knuckle-flurry-body-drive-20261129/combat-regression.json)
