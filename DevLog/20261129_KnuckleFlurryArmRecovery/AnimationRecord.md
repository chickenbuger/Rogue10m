# 백열난무 마지막 주먹 회수의 동작 기록

`Sprint#85-1-knuckle-flurry-arm-recovery` 작업 사본에서 기존 권투 파생 시퀀스, SkillReview와 StartHub의 프로그램 입력을 사용했다. 기술 정의는 `/Game/DataAsset/AttackSkill/ClassCombat/Knuckle/DA_Attack_Knuckle_Primary03`이고 활성 몽타주와 시퀀스는 `/Game/Rogue10m/Animation/Combat/Boxing/KnuckleReview/AM_KnuckleBoxing_Flurry`, `/Game/Rogue10m/Animation/Combat/Boxing/KnuckleReview/A_KnuckleBoxing_Flurry`다. 시퀀스는 `/Game/Characters/Mannequins/Meshes/SKM_Manny_Simple`의 스켈레톤을 사용하는 `A_BoxingLeftJab_Appearance`와 `A_BoxingRightJab_Appearance`에서 파생됐다.

전체 316구간·317개 키, RAW 샘플레이트 120Hz, 게임 재생 배율 1.24에서 오른쪽 위팔·아래팔·손의 키 241~273 사이 회전만 편집했다. 공격 준비와 여섯 접촉, 마지막 권격 뒤 100ms의 포즈를 저장 전후로 비교했다. 마지막 타격의 예정 위치는 몽타주 1.860초이고 SkillReview에서 관측한 포즈는 1.868초였다. [제작 및 검증 기록](../../Feature/doc/2026-11-29_knuckle-flurry-arm-recovery.md)

고정 60Hz에서 실제 위치를 월드 cm 단위로 비교했다. 주먹은 −X로 나가고 +Z가 위다. 마지막 타격 약 83~350ms의 각 시점에서 오른손·팔꿈치·상체·발을 대조하고 준비, 후속 방출과 회수 화면을 남겼다. [축기](../../Feature/doc/evidence/knuckle-flurry-arm-recovery-20261129/charge.png) · [타격 50ms 뒤](../../Feature/doc/evidence/knuckle-flurry-arm-recovery-20261129/release-50ms.png) · [회수 167ms](arm-recovery.png) · [관측 시각과 좌표](../../Feature/doc/evidence/knuckle-flurry-arm-recovery-20261129/review-comparison.json)

StartHub에서는 프로그램 입력 뒤 0.150000, 0.266667, 0.383333, 0.483333, 0.600000, 1.483333초에 피해 6회가 기록됐다. 마지막 타격의 손 좌표와 빗나감의 피해 0회를 대조했다. [실전 검증](../../Feature/doc/evidence/knuckle-flurry-arm-recovery-20261129/combat-regression.json)
