# 백열난무 마지막 타격 동작 기록

2026-11-28, Sprint#43-1. 격리 체크아웃에서 `PrepareKnuckleBoxingMotion.py`와 `ApplyKnuckleStrikePresentation.py`로 프로젝트 Manny 권투 왼손·오른손 원본을 백열난무 전용 시퀀스로 다시 베이크했다. 실제 사용한 `DA_Attack_Knuckle_Primary03`, `AM_KnuckleBoxing_Flurry`, `A_KnuckleBoxing_Flurry`와 원본 경로를 [동작 기록](../../Feature/doc/evidence/knuckle-fighter-discharge-20261128/motion.json)에 남겼다.

| 몽타주 시각 | 단계 | 제작 자세 확인 |
| --- | --- | --- |
| 0.822초 | 여섯 번째 타격 준비 | 양손 가로 간격 27.06→70.13cm. 오른손을 뒤로 두고 왼팔을 옆으로 벌린다. |
| 0.893초 | 오른손 접촉 | 오른손이 준비 자세에서 앞으로 79.16cm 이동한다. 기존 접촉 표본과 오른손 위치 차이는 0.001cm 미만이다. |
| 0.955초 | 타격 후속 | 기록한 종료 자세는 기존 표본과 일치한다. |

위 수치는 120fps Manny 시퀀스의 컴포넌트 공간 표본이다. 마지막 준비의 두 발 위치 변화는 0.001cm 미만이다. 재생 배율은 1.24이며 마지막 접촉 예정 시각은 시작 후 약 0.720초다. 발사·명중 신호와 실제 피해 기록은 별도로 확인한다.

StartHub 3인칭의 60Hz 프로그램 입력에서는 시작 후 0.150, 0.267, 0.383, 0.483, 0.600, 0.717초에 피해를 기록했다. 런타임 손 궤적은 70개 표본으로 구성되며 표본 사이 이동의 누적은 111.711cm다. [전투 기록](../../Feature/doc/evidence/knuckle-fighter-discharge-20261128/gameplay.txt)

SkillReview PIE에서 촬영을 요청한 몽타주 0.801초에 두 손 사이의 가로 간격은 56.18cm였다. 여섯 번째 발사 신호 직전이며, 요청과 저장 사이의 시뮬레이션 시간은 1.52ms였다. 최종 잔광은 여섯 번째 명중 신호 뒤 0.281초에 촬영했다. [PIE 렌더링 기록](../../Feature/doc/evidence/knuckle-fighter-discharge-20261128/review-summary.json)
