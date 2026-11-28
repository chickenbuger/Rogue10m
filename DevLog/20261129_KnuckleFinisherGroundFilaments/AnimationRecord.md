# 백열난무 마지막 타격과 방전의 잔가지

2026-11-29 KST에 격리 작업본의 `Sprint#70-1-knuckle-finisher-ground-filaments`에서 `252ae126`을 기준으로 비교했다. 프로젝트의 Manny 권투 좌우 잽을 조합한 `A_KnuckleBoxing_Flurry`를 `AM_KnuckleBoxing_Flurry`로 재생했다. 시퀀스는 120fps이며 재생률은 1.24다. [자산과 권투 원본](../20261129_KnuckleFinisherWeightedRelease/AnimationRecord.md)

- 예정된 마지막 접촉은 몽타주 시간 1.8602초다. StartHub 프로그램 입력에서 여섯 번째 피해는 공격 수락 후 1.483333초였고, 해당 프레임의 오른손 월드 위치는 기준과 일치했다. 바닥 방전은 실제 명중 뒤에 확인했다.
- 60Hz SkillReview에서 준비 자세부터 6타 후 352·519ms의 가드 복귀까지 확인했다. 화면은 마지막 명중에 대한 시뮬레이션 시간을 기준으로 촬영했다. [352ms 방전과 회복](ground-filaments.png) · [제작과 검증](../../Feature/doc/2026-11-29_knuckle-finisher-ground-filaments.md)
