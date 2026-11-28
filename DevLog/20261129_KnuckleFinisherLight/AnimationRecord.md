# 백열난무 조명과 동작 기록

Unreal Engine 5.8 독립 사본에서 고정 60Hz D3D11 PIE와 1280×720 렌더로 검증했다. SkillReview 맵에서 프로그램 입력으로 K 연계와 취소, G 범위 표시를 시험했다. 사용한 기술은 `DA_Attack_Knuckle_Primary03`이다. 몽타주는 `/Game/Rogue10m/Animation/Combat/Boxing/KnuckleReview/AM_KnuckleBoxing_Flurry`, 120Hz 파생 시퀀스는 `A_KnuckleBoxing_Flurry`, 확인용 인물은 `/Game/Characters/Mannequins/Meshes/SK_Mannequin`이다.

5타 뒤 발광 위치를 `hand_l`과 `hand_r`의 월드 좌표 사이에서 측정했다. 리뷰 최종 권격의 예정 포즈는 1.860초, 렌더에서 관측한 몽타주 위치는 1.868초였다. K 시작 뒤 마지막 피격은 5.533초였다. 이때 방출에 쓰인 `NS_KnuckleEnergy_FlurryFinisherLaunch`의 활성화 위치와 방향을 기준으로 광원의 전진 거리를 측정했다. 이후 회복 캡처에서는 광량이 0lm였다. [축기 자세](charge-light.png) · [명중 자세](../../Feature/doc/evidence/knuckle-finisher-light-20261129/release-50ms.png) · [손·발의 좌표와 회복](../../Feature/doc/evidence/knuckle-finisher-light-20261129/review-render.json)

StartHub 렌더에서 실제 기본 공격 입력 뒤 피해가 기록된 시각은 0.150000, 0.266667, 0.383333, 0.483333, 0.600000, 1.483333초였다. 명중과 빗나감 모두 최대 축기 표본에서 약 210lm, 방출 구간 표본에서 약 551lm와 70.5cm 전진을 확인했다. 회복 시 광원이 비활성화됐다. [실전 피해와 조명 기록](../../Feature/doc/evidence/knuckle-finisher-light-20261129/combat-regression.json)
