# 백열난무 방출 구도와 복싱 동작 기록

Unreal Engine 5.8 독립 사본의 `Sprint#82-1-knuckle-release-framing`에서 SkillReview를 고정 60Hz·1280×720 D3D11 PIE로 재생했다. 프로그램 입력 K·G를 사용했다. 기술은 `DA_Attack_Knuckle_Primary03`, 몽타주는 `/Game/Rogue10m/Animation/Combat/Boxing/KnuckleReview/AM_KnuckleBoxing_Flurry`, 120Hz 파생 시퀀스는 `A_KnuckleBoxing_Flurry`, 확인용 인물은 `/Game/Characters/Mannequins/Meshes/SK_Mannequin`이다.

리뷰 카메라의 투영은 달라졌고, 같은 요청 프레임의 몽타주 위치와 뼈의 월드 좌표를 기준과 대조했다. 마지막 권격은 K 시작 뒤 5.533초에 피격이 기록됐다. 최종 명중 포즈의 예정 몽타주 위치는 1.860초, 관측 위치는 1.868초였다. [축기 준비](../../Feature/doc/evidence/knuckle-release-framing-20261129/charge-framing.png) · [방출 구도](release-framing.png) · [회복 자세](../../Feature/doc/evidence/knuckle-release-framing-20261129/ground-202ms.png)

타격 뒤 17·50·101·202ms의 실제 카메라에서 월드 범위를 재투영했다. 각 프레임의 양손과 발 좌표는 카메라 이동으로 달라진 화면 위치와 분리해 검증했다. 타격 관측 뒤 약 0.35초 화면에서 위치와 렌즈가 기준값으로 돌아왔다. [프레임별 좌표](../../Feature/doc/evidence/knuckle-release-framing-20261129/review-camera.json)

StartHub 3인칭의 실제 기본 공격 뒤 피해 시각은 0.150000, 0.266667, 0.383333, 0.483333, 0.600000, 1.483333초였다. 명중과 빗나감의 마지막 방출 및 확인 효과를 별도로 확인했다. [실전 검증](../../Feature/doc/evidence/knuckle-release-framing-20261129/combat-regression.json)
