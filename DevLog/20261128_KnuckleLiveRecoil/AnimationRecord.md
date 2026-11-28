# 실전 아자토르의 너클 피격

2026-11-28 KST, UE 5.8, `Sprint#52-1-knuckle-live-recoil` 검증 사본. 기준 커밋은 `3cb9a239`이다. StartHub의 격리된 저장 접두사에서 기본 공격 경로에 프로그램 입력을 넣었다. 1280×720 D3D11과 고정 60Hz를 사용했다.

공격의 기존 Data Asset은 `/Game/DataAsset/AttackSkill/ClassCombat/Knuckle/DA_Attack_Knuckle_Primary01`부터 `Primary03`까지다. 공격 애니메이션은 `/Game/Rogue10m/Animation/Combat/Boxing/KnuckleReview`의 `AM_KnuckleBoxing_Jab`, `AM_KnuckleBoxing_BodyStraight`, `AM_KnuckleBoxing_Flurry`와 각각의 `A_KnuckleBoxing_` 시퀀스를 사용한다. [에셋 경로와 설정](../../Feature/doc/evidence/knuckle-live-recoil-20261128/bindings.json)

상대는 `DA_OW_AbyssOverlordAzathor`에 연결된 Polyart `SK_Garret_FullBody`의 원본 골격, `PHYS_Garret_FullBody_PhysicsAsset`, `DA_HumanBoss_AttackProfile`을 사용한다. 관측한 기본 훅은 `/Game/Rogue10m/Characters/Boss/AzathorHuman20261110`의 기존 `AM_HumanBoss_Attack`과 `A_HumanBoss_Hook_Raw`다. 이번 변경은 공격자의 시퀀스와 히트 지연을 편집하지 않고, 상대의 `spine_02`와 `spine_04`에 표시 회전을 더한다. [원본 훅의 이전 검증](../../Feature/doc/2026-11-21_azathor-walk-hook-handoff.md)

연환권은 보스 훅 수락 후 12프레임에 입력했고 19프레임에 첫 피해가 적용됐다. 표시용 상체는 같은 월드 프레임의 원본보다 머리에서 최대 8.5575cm, 흉부에서 1.7129cm 변위가 있었고, 골반과 양발 발볼은 수치상 일치했다. 13개 프레임에서 반동을 관측했다. 몬스터의 첫 피해는 60프레임에, 공격 종료는 143프레임에 각각 발생했다. [연환권 명중 장면](../../Feature/doc/evidence/knuckle-live-recoil-20261128/azathor-jab.png)

같은 대상의 실제 기본 공격 3연계에서 첫 입력을 0프레임으로 두었다. 피해와 반동은 연환권 7프레임, 붕권 18프레임, 백열난무 31·38·45·52·59·113프레임에 각각 발생했다. 원본과 표시용 관절의 월드 좌표 차이는 센티미터로 기록했다. 대표 사진에는 마지막 타격의 반동과 파편이 함께 들어 있다. [3연계 프레임](../../Feature/doc/evidence/knuckle-live-recoil-20261128/combo-frames.csv) · [훅과 연환권 프레임](../../Feature/doc/evidence/knuckle-live-recoil-20261128/frames.csv)
