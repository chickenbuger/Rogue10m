# 너클 기본 3연계 권투 동작 기록

2026-11-28 한국 시간, `Sprint#35-1-knuckle-boxing`의 독립 작업 사본에서 검증했다. `A_BoxingLeftJab_Appearance`와 `A_BoxingRightJab_Appearance`의 가드와 팔 동작을 Manny 스켈레톤을 유지해 120fps로 재표본화했다. 원본 클립의 접촉 앵커는 약 0.333초다. 실제 공격 Data Asset과 신규 시퀀스·몽타주 경로를 기록했다. [바인딩과 원본 좌표](../../Feature/doc/evidence/knuckle-boxing-20261128/bindings.json)

몽타주 처음부터 0.150초, 0.160초, 0.180초를 첫 접촉으로 유지했다. 기본 재생률은 1.34×, 1.40×, 1.24×이다. 백열난무의 마지막 타격은 기본 속도 약 0.720초에 배치했고 몽타주 1.373초부터 공통 가드를 유지한다. SkillReview의 손 위치는 cm 단위 Manny 메시 좌표를 월드 축에 맞춰 측정했다. [실제 발동 시점과 손 위치](../../Feature/doc/evidence/knuckle-boxing-20261128/review-summary.json)

SkillReview의 프로그램 입력과 게임의 프로그램 입력으로 촬영했다. 물리 입력과 전체 런은 별도다. 게임에서는 `after_first_damage`를 기준으로 타격 장면을, SkillReview에서는 해당 시각의 손 궤적과 파티클 활성·회복을 확인했다.
