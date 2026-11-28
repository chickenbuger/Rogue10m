# 백열난무 잔광과 복싱 동작 기록

Unreal Engine 5.8 독립 작업 사본 `Sprint#83-1-knuckle-stage-focus`에서 고정 60Hz 1280×720 D3D11 PIE로 SkillReview를 재생했다. 프로그램 입력 K·G를 사용했다. 기술은 `DA_Attack_Knuckle_Primary03`, 기존 몽타주는 `/Game/Rogue10m/Animation/Combat/Boxing/KnuckleReview/AM_KnuckleBoxing_Flurry`, 120Hz 파생 시퀀스는 `A_KnuckleBoxing_Flurry`, 확인용 인물은 `/Game/Characters/Mannequins/Meshes/SK_Mannequin`이다.

마지막 타격의 예정 포즈는 몽타주 위치 1.860초, 관측 포즈는 1.868초였다. K 시작 뒤 마지막 피격은 5.533초였다. 양손과 발의 같은 월드 좌표를 기준 버전과 대조하고 101ms의 방출과 약 202ms의 회복을 확인했다. [축기 자세](../../Feature/doc/evidence/knuckle-stage-focus-20261129/charge.png) · [101ms 방출](stage-focus.png) · [202ms 회복](../../Feature/doc/evidence/knuckle-stage-focus-20261129/afterglow-202ms.png)

StartHub의 프로그램 입력 뒤 백열난무 피해 시각은 0.150000, 0.266667, 0.383333, 0.483333, 0.600000, 1.483333초였다. 명중과 빗나감의 마지막 방출과 지면 확인 효과를 분리해 검증했다. [실전 비교](../../Feature/doc/evidence/knuckle-stage-focus-20261129/combat-regression.json)
