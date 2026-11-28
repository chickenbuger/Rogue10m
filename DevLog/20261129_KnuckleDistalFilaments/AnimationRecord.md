# 백열난무 방출 뒤 회수 기록

2026-11-29에 독립 Unreal 5.8 사본의 `Sprint#77-1-knuckle-distal-filaments`에서 SkillReview와 StartHub를 프로그램 입력으로 실행했다. 기존 데이터 `DA_Attack_Knuckle_Primary03`, 박싱 몽타주 `AM_KnuckleBoxing_Flurry`와 120Hz 파생 시퀀스 `A_KnuckleBoxing_Flurry`를 썼다. 기준 메시 경로는 `/Game/Characters/Mannequins/Meshes/SK_Mannequin`이다. 마지막 방출의 가지 메시와 Niagara 레이어를 만들고, 각 효과가 쌓이는 시점을 조정했다. [편집과 렌더 기록](../../Feature/doc/evidence/knuckle-distal-filaments-20261129/review-and-asset.json)

고정 60Hz SkillReview에서 5타 뒤 1.500초에 마지막 타격이 발생했다. 마지막 타격 때 현재 몽타주 위치는 약 1.868초였다. 새 가지는 손에 남지 않고 진행 방향으로 방출된 상태에서 펼쳐졌다. 마지막 명중 뒤 50·101·168·202ms에 오른손과 발의 월드 좌표, 촬영 요청·완료 시각, 범위 상태를 기록했다. 168ms에 주먹이 가드로 돌아오는 동안 가는 금빛 선이 전방에서 옅어졌다. [101ms](finisher-filaments.png) · [168ms](../../Feature/doc/evidence/knuckle-distal-filaments-20261129/afterglow-168ms.png)

StartHub 실전의 여섯 피해 시각은 수락 뒤 0.150000, 0.266667, 0.383333, 0.483333, 0.600000, 1.483333초였다. 새 발사 에셋을 불러온 상태에서 실제 명중과 빗나감의 피해·확인 효과 분기를 재검증했다. [실전 검증](../../Feature/doc/evidence/knuckle-distal-filaments-20261129/combat-regression.json)
