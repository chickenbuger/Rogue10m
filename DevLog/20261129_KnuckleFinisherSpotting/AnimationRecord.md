# 백열난무 마지막 주먹의 시선 기록

2026-11-29에 기준 `ac1875ca` 위의 `Sprint#90-1-knuckle-finisher-spotting` 작업 사본에서 Unreal 5.8 Win64 Development Editor를 사용했다. 활성 기술은 `/Game/DataAsset/AttackSkill/ClassCombat/Knuckle/DA_Attack_Knuckle_Primary03`이다. 프로젝트 복싱 원본 `A_BoxingLeftJab_Appearance`와 `A_BoxingRightJab_Appearance`에서 파생한 `/Game/Rogue10m/Animation/Combat/Boxing/KnuckleReview/A_KnuckleBoxing_Flurry`와 `/Game/Rogue10m/Animation/Combat/Boxing/KnuckleReview/AM_KnuckleBoxing_Flurry`를 Manny `/Game/Characters/Mannequins/Meshes/SKM_Manny_Simple`과 연결된 `SK_Mannequin`에서 확인했다.

최종 권격 전후의 RAW 204~255번에서 머리 회전 키를 보정했다. 120Hz 원본 길이, 1.24배 재생률, 몽타주와 소켓·방출 연결을 유지했다. 예정 최종 타격 포즈는 1.8602초, 일반 SkillReview의 관측 포즈는 약 1.868초다. 측면 카메라에서는 여섯 번째 타격의 월드 시간에 맞춘 표본을 사용했다. 상대 가슴에 대한 수평 각도 오차는 타격 직후 약 22° 감소했다. 월드 거리 단위는 cm다. [준비](../../Feature/doc/evidence/knuckle-finisher-spotting-20261129/side-ready.png) · [타격 직후](../../Feature/doc/evidence/knuckle-finisher-spotting-20261129/side-contact.png) · [70ms](spotting.png)

SkillReview와 StartHub는 프로그램 입력과 실제 D3D11 렌더링으로 확인했다. 고정 60Hz의 양손목, 발볼과 판정선을 같은 타격 시점에서 대조했다. [60fps 연계](../../Feature/doc/evidence/knuckle-finisher-spotting-20261129/skill-review-knuckle-s90-spotting.mp4) · [실전 검증](../../Feature/doc/evidence/knuckle-finisher-spotting-20261129/combat-regression.json)
