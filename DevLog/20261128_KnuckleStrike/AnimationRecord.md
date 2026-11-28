# 너클 체중 이동과 타격 기록

2026-11-28 한국 시간에 독립 사본 `Rogue10mMain20261119`의 `Sprint#38-1-knuckle-strike-presentation`에서 검증했다. 원본 `A_BoxingLeftJab_Appearance`와 `A_BoxingRightJab_Appearance`의 팔 동작을 바탕으로, 120fps Manny 파생 시퀀스 3개를 재편집했다. 기존 `AM_KnuckleBoxing_Jab`, `AM_KnuckleBoxing_BodyStraight`, `AM_KnuckleBoxing_Flurry`가 같은 경로에서 새 시퀀스 데이터를 사용한다.

기존 몽타주 길이 1.0·1.0·1.6667초와 기본 재생률 1.34·1.40·1.24를 사용했다. 몽타주 첫 타격 시각은 0.150·0.160·0.180초다. 백열난무는 왼손부터 좌우 교대로 여섯 번, 실시간 0.115초 간격을 사용한다. 소스의 타이밍을 재표본화하면서 준비 자세의 골반 이동과 전신의 타격 회전을 추가했다. 고정 루트와 다리 길이를 보존하고, 재표본화된 기존 발목 위치 및 방향에 맞춰 다리를 보정했다.

Manny의 컴포넌트 공간 좌표를 cm로 기록했다. 각 첫 접촉의 40% 시점에서 골반 높이가 6.3·9.0·6.3cm 낮아지고, 첫 접촉 시점에 골반이 5.0·8.0·5.9cm 앞쪽으로 이동했다. 저장된 몽타주의 접촉 좌표와 PIE에서 보인 양손을 맞췄다. [골반·발·손 좌표](../../Feature/doc/evidence/knuckle-strike-20261128/motion.json)

SkillReview에서 붕권 준비 0.073초, 접촉 0.163초, 비행 0.259초, 회복 0.713초를 몽타주 위치로 촬영했다. 백열난무의 여섯 번째 발사 후 약 0.052초도 기록했다. 검수 맵과 실제 게임에서 프로그램 입력으로 검증했고, 수동 입력이나 1인칭 전체 플레이는 검증 범위 밖이었다. [사진 요청 및 완료 시각](../../Feature/doc/evidence/knuckle-strike-20261128/review-summary.json) · [실제 전투 최초 피해 시각](../../Feature/doc/evidence/knuckle-strike-20261128/gameplay.txt)
