# 백열난무 전방 파동의 동작과 렌더 기록

Unreal Engine 5.8 독립 작업 사본의 `Sprint#80-1-knuckle-expanding-wave`에서 SkillReview를 1280×720 D3D11 고정 60Hz PIE로 재생했다. 프로그램 입력으로 K와 G를 시험했다. 기술은 `DA_Attack_Knuckle_Primary03`, 프로젝트용 몽타주는 `/Game/Rogue10m/Animation/Combat/Boxing/KnuckleReview/AM_KnuckleBoxing_Flurry`, 120Hz 파생 시퀀스는 `A_KnuckleBoxing_Flurry`, 확인용 인물은 `/Game/Characters/Mannequins/Meshes/SK_Mannequin`이다. 에셋 편집은 전용 방출 `NS_KnuckleEnergy_FlurryFinisherLaunch`에 적용했다.

리뷰에서 같은 양손 준비 자세와 공격 후 회복, 마지막 명중 자세의 좌표를 대조했다. 최종 권격 예정 포즈는 1.860초, 렌더에서 관측한 몽타주 위치는 1.868초였고 K 시작부터 마지막 피격까지 5.533초였다. 거리 계산은 원래 방출 위치와 진행 방향에서 입자 중심을 투영해 cm로 기록했다. 입자 열람 중 시뮬레이션을 추가로 진행하지 않았다. [50ms 접촉 뒤](../../Feature/doc/evidence/knuckle-expanding-wave-20261129/release-50ms.png) · [101ms 전방 확대](expanding-wave.png)

축기 준비 자세는 기준 촬영과 같은 렌더 위치에서 확인했다. 명중 직후의 곡면 확장과 입자 위치, 바닥 표시가 다시 읽히는 회복을 같은 프레임 진행으로 검증했다. [축기 자세](../20261129_KnuckleFinisherLight/charge-light.png) · [회복 202ms](../../Feature/doc/evidence/knuckle-expanding-wave-20261129/recovery-202ms.png) · [전후 실측](../../Feature/doc/evidence/knuckle-expanding-wave-20261129/review-paired.json)

StartHub의 기본 공격을 프로그램으로 입력했을 때 마지막 기술의 피해는 0.150000, 0.266667, 0.383333, 0.483333, 0.600000, 1.483333초에 기록됐다. 명중과 빗나감의 마지막 방출 관측값을 별도로 대조했고 두 경우에 후방 카메라에서 청백색 곡면을 확인했다. [실전 검증](../../Feature/doc/evidence/knuckle-expanding-wave-20261129/combat-regression.json)
