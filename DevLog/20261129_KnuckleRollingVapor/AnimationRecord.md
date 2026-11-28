# 백열난무 공중 연무와 방전의 동작 기록

Unreal Engine 5.8 독립 사본의 `Sprint#81-1-knuckle-rolling-vapor`에서 SkillReview를 720p D3D11 고정 60Hz PIE로 재생했다. 프로그램 입력 K·G를 사용했다. 실제 기술은 `DA_Attack_Knuckle_Primary03`, 프로젝트 복싱 몽타주는 `/Game/Rogue10m/Animation/Combat/Boxing/KnuckleReview/AM_KnuckleBoxing_Flurry`, 120Hz 파생 시퀀스는 `A_KnuckleBoxing_Flurry`, 확인용 인물은 `/Game/Characters/Mannequins/Meshes/SK_Mannequin`이다.

변경한 자산은 마지막 권격의 `NS_KnuckleEnergy_FlurryFinisherLaunch`다. 공격 손의 애니메이션 위치와 실제 마지막 권격 시점을 기준과 대조하고, 방출 방향을 기준으로 공중 연무의 월드 위치를 cm로 측정했다.

최종 권격의 예정 포즈 1.860초와 관측 몽타주 위치 1.868초를 대조했다. K를 누른 뒤 마지막 피격은 5.533초였다. 타격 뒤 101·168·202·352ms에 방출축 기준 입자 중심과 발판 높이를 기록했다. 입자 읽기는 기존 Niagara를 더 진행시키지 않았다. [준비 자세](../20261129_KnuckleFinisherLight/charge-light.png) · [입자와 공격축](../../Feature/doc/evidence/knuckle-rolling-vapor-20261129/review-paired.json) · [168ms 시야](rolling-vapor.png) · [202ms 회복](../../Feature/doc/evidence/knuckle-rolling-vapor-20261129/recovery-202ms.png)

StartHub의 실제 입력 뒤 백열난무 피해 시각은 0.150000, 0.266667, 0.383333, 0.483333, 0.600000, 1.483333초였다. 명중·빗나감의 공중 방출, 실제 피해 및 지면 연무 분기를 대조했다. [실전 타격 검증](../../Feature/doc/evidence/knuckle-rolling-vapor-20261129/combat-regression.json)
