# 백열난무 축기 카메라 검증

2026-11-29 Unreal Engine 5.8 독립 사본의 `Sprint#78-1-knuckle-review-charge-light`를 빌드했다. 기존 SkillReview에서 프로그램 입력 K·G로 고정 60Hz D3D11 PIE를 진행했다. 발광 원호와 범위가 같은 포즈에서 읽히는지 확인했다.

사용한 기술은 `DA_Attack_Knuckle_Primary03`, 박싱 몽타주는 `/Game/Rogue10m/Animation/Combat/Boxing/KnuckleReview/AM_KnuckleBoxing_Flurry`, 120Hz 파생 시퀀스는 `A_KnuckleBoxing_Flurry`다. 기준 인물은 `/Game/Characters/Mannequins/Meshes/SK_Mannequin`이다. 5타의 원래 리뷰 예정 시각과 최종 명중 예정 시각을 사용해 카메라의 시야각과 색보정 곡선을 계산했다.

K 시작 뒤 마지막 피격은 5.533초였다. 실제 몽타주 위치는 1.868초였고 예정 포즈는 1.860초였다. 최대 축기와 6타 직후, 회복 화면의 원본 자세와 좌우 손의 월드 좌표를 저장했다. 화면 위치는 실제 48°와 43° 관측값에 맞춰 투영했다. [검증 기록](../../Feature/doc/evidence/knuckle-review-charge-light-20261129/review-camera.json) · [축기](charge-focus.png) · [방출](../../Feature/doc/evidence/knuckle-review-charge-light-20261129/open-release.png)

StartHub에서 실전 여섯 피해 시각을 최초 공격 수락과 대조했다. 각각 0.150000, 0.266667, 0.383333, 0.483333, 0.600000, 1.483333초였고 마지막 발사와 명중 분기가 검증을 통과했다. [전투 검증 기록](../../Feature/doc/evidence/knuckle-review-charge-light-20261129/combat-regression.json)
