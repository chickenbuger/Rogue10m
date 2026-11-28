# 백열난무 결정타의 아자토르 낙하

2026-11-28 KST, UE 5.8, `Sprint#54-1-knuckle-finisher-fall`. 기준 커밋은 `236b0631`이다. 실제 장착·숙련도·기본 공격 경로를 사용한 StartHub 프로그램 입력과 1280×720 D3D11, 고정 60Hz의 결과를 기록한다.

대상은 `DA_OW_AbyssOverlordAzathor`와 `DA_HumanBoss_AttackProfile`을 사용하는 Polyart `SK_Garret_FullBody`다. 기존 프로젝트의 같은 골격 `A_HumanBoss_Hit` 처음 0.28초를 소스로 `/Game/Rogue10m/Characters/Boss/AzathorHuman20261110/A_HumanBoss_KnuckleFinisherFall`을 120Hz로 구웠다. `A_HumanBoss_Death_Right`와 `AM_HumanBoss_Death_Right`는 일반 사망과 낙하 공간이 막힌 경우에 사용한다. [원본과 파생 에셋](../../Feature/doc/evidence/knuckle-finisher-fall-20261128/bindings.json)

백열난무의 공격자는 기존 `DA_Attack_Knuckle_Primary03`와 `AM_KnuckleBoxing_Flurry`의 피해 시점을 사용한다. 현장 측정은 대상의 세계 좌표에서 첫 피해와 낙하 전 머리 위치, 피해 방향으로의 이동과 바닥으로부터의 발 높이를 센티미터로 기록한다. 실제 게임의 회전은 충돌이 해제된 메시에서 적용한다.

정면과 직각 타격에서 치명 피해 프레임의 머리 위치는 직전 샘플에서 각각 0.1516cm와 0.1354cm 움직였다. 0.40초 표본에서 머리는 피해 방향으로 각각 109.618cm와 97.092cm 이동했다. 0.70초에는 몸통이 낮아지고 양 발끝 높이는 19.109cm와 14.760cm였다. 두 자세는 각각 0.9833초에 만료됐다. [실전 프레임과 관측값](../../Feature/doc/evidence/knuckle-finisher-fall-20261128/fall-frames.csv) · [정면 렌더](azathor-frontal.png)
