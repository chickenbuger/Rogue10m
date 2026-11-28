# 백열난무 최종 권격과 파동 기록

`Sprint#84-1-knuckle-terminal-surge`의 Unreal Engine 5.8 독립 작업 사본에서 D3D11 1280×720 고정 60Hz로 SkillReview를 재생했다. 프로그램 K·G 입력을 사용했다. 공격 정의는 `DA_Attack_Knuckle_Primary03`이고, 기존 몽타주 `AM_KnuckleBoxing_Flurry`와 권투 원본을 편집한 120Hz 파생 시퀀스 `A_KnuckleBoxing_Flurry`는 `/Game/Rogue10m/Animation/Combat/Boxing/KnuckleReview`에 있다. 확인용 스켈레탈 메시는 `/Game/Characters/Mannequins/Meshes/SK_Mannequin`이다.

마지막 권격의 예정 위치는 몽타주 1.860초, 관측 위치는 1.868초였다. K 시작 5.533초 뒤 마지막 피격을 확인했다. 손과 발의 월드 좌표 및 카메라 투영은 기준 프레임과 일치했다. 타격 50ms 뒤 중심 파동의 전진, 101ms 뒤 최대 방출, 202ms 뒤 복귀 구간의 발과 바닥 윤곽을 확인했다. [50ms 접촉](../../Feature/doc/evidence/knuckle-terminal-surge-20261129/contact-50ms.png) · [101ms 방출](terminal-surge.png) · [202ms 회복](../../Feature/doc/evidence/knuckle-terminal-surge-20261129/recovery-202ms.png)

StartHub의 프로그램 입력 후 백열난무 피해 시각은 0.150000, 0.266667, 0.383333, 0.483333, 0.600000, 1.483333초였다. 명중·빗나감의 방출과 지면 명중 효과를 각각 확인했다. [실전 비교](../../Feature/doc/evidence/knuckle-terminal-surge-20261129/combat-regression.json)
