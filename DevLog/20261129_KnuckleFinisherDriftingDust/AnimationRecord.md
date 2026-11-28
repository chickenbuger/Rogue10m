# 백열난무 마지막 명중과 연무의 여운

2026-11-29 KST, 격리 작업본의 `Sprint#69-1-knuckle-finisher-drifting-dust`에서 `dfdb8c63`를 기준으로 비교했다. Manny 권투 좌우 잽 파생 `/Game/Rogue10m/Animation/Combat/Boxing/KnuckleReview/A_KnuckleBoxing_Flurry`가 `AM_KnuckleBoxing_Flurry`에서 유효 재생률 1.24로 재생된다. 기준 시퀀스는 120fps이며, 마지막 예정 접촉은 1.8602초다. [권투 자산과 골격 기록](../20261129_KnuckleFinisherWeightedRelease/AnimationRecord.md)

- 고정 60Hz의 SkillReview에서 같은 준비 자세, 마지막 접촉과 재생 후 가드 자세를 확인했다. 화면은 명중 후 시뮬레이션 시점에 맞춰 촬영했다. 최종 202ms의 상체, 앞발과 지면 연무가 함께 보인다. [최종 리뷰](drifting-dust.png)
- 검증 측정은 StartHub 프로그램 입력과 리뷰 고정 스텝으로 수행했다. 실제 마지막 피해는 공격 수락 후 1.483333초다. 오른손목 위치는 6타 피해 프레임의 월드 좌표를 기준으로 이전과 대조했다. [통합 검증](../../Feature/doc/2026-11-29_knuckle-finisher-drifting-dust.md)
