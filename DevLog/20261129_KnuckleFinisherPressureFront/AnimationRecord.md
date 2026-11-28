# 백열난무 첫 방출과 기존 권투 동작 검증

`Sprint#87-1-knuckle-finisher-pressure-front` 작업 사본에서 Unreal 5.8과 기존 Manny `/Game/Characters/Mannequins/Meshes/SKM_Manny_Simple`을 사용했다. 활성 기술 정의는 `/Game/DataAsset/AttackSkill/ClassCombat/Knuckle/DA_Attack_Knuckle_Primary03`이다. 활성 시퀀스와 몽타주는 `/Game/Rogue10m/Animation/Combat/Boxing/KnuckleReview/A_KnuckleBoxing_Flurry`, `/Game/Rogue10m/Animation/Combat/Boxing/KnuckleReview/AM_KnuckleBoxing_Flurry`이며, 프로젝트의 복싱 `A_BoxingLeftJab_Appearance`와 `A_BoxingRightJab_Appearance`에서 파생됐다.

고정 60Hz에서 프로그램 K·G 입력으로 준비, 타격 직후 방출, 가드로 돌아가는 구간을 확인했다. 마지막 타격의 예정 포즈는 몽타주 1.860초이고 관측 포즈는 1.868초였다. 마지막 피해 17ms 뒤 금빛 첫 원호, 50ms 뒤 청백색 파동과 원호의 겹침, 101ms 뒤 이전부터 쓰던 전방 파동과 잔광을 비교했다. [17ms](../../Feature/doc/evidence/knuckle-finisher-pressure-front-20261129/opening-17ms.png) · [50ms](pressure-front.png) · [101ms](../../Feature/doc/evidence/knuckle-finisher-pressure-front-20261129/release-101ms.png)

StartHub 프로그램 입력 뒤 0.150000, 0.266667, 0.383333, 0.483333, 0.600000, 1.483333초에 피해를 기록했다. 시작과 마지막의 손목 좌표를 기준과 대조하고 기존 165×88cm 판정과 지면 효과를 확인했다. [실전 비교](../../Feature/doc/evidence/knuckle-finisher-pressure-front-20261129/combat-regression.json)
