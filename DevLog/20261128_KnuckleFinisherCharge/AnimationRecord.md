# 백열난무 마지막 타격 축기 동작

2026-11-28 16:13 KST, `Sprint#44-1-knuckle-finisher-charge`의 미커밋 후보를 `D:/Project/Rogue10m/tmp/Rogue10mMain20261119`에서 제작했다. 기준 커밋은 `83460b58`이다. 격리 UE 5.8 에디터에서 `SkillReview`를 연 뒤 `Scripts/Editor/ApplyKnuckleStrikePresentation.py`를 실행했다. 이 기록의 수치는 제작 전후 에셋 표본과 설정값에서 읽었다. [제작 데이터](../../Feature/doc/evidence/knuckle-finisher-charge-20261128/motion.json)

| 사용처 | 프로젝트 경로 |
| --- | --- |
| 백열난무 공격 Data Asset | `/Game/DataAsset/AttackSkill/ClassCombat/Knuckle/DA_Attack_Knuckle_Primary03` |
| 수정한 권투 파생 몽타주 | `/Game/Rogue10m/Animation/Combat/Boxing/KnuckleReview/AM_KnuckleBoxing_Flurry` |
| 수정한 권투 파생 시퀀스 | `/Game/Rogue10m/Animation/Combat/Boxing/KnuckleReview/A_KnuckleBoxing_Flurry` |
| 프로젝트 기존 왼잽 | `/Game/Rogue10m/Animation/Combat/Boxing/A_BoxingLeftJab_Appearance` |
| 프로젝트 기존 오른잽 | `/Game/Rogue10m/Animation/Combat/Boxing/A_BoxingRightJab_Appearance` |
| 원본과 파생 동작의 스켈레톤 | `/Game/Characters/Mannequins/Meshes/SK_Mannequin` |

## 접촉 시각과 클립 길이

120fps로 기존 시퀀스를 다시 베이크했다. 몽타주 길이는 200프레임에서 316프레임으로 늘었고, 중립 유효 재생률은 1.24배를 유지한다. 일반 타격 간격은 0.115초이며, 마지막 간격은 0.895초다. 중립 재생 시각은 에셋 접촉 시각을 유효 재생률로 나눈 값이다.

| 타격 | 몽타주 접촉 초, 변경 전 → 후 | 중립 재생 초, 변경 전 → 후 |
| --- | ---: | ---: |
| 1타 | 0.180000 → 0.180000 | 0.145161 → 0.145161 |
| 2타 | 0.322600 → 0.322600 | 0.260161 → 0.260161 |
| 3타 | 0.465200 → 0.465200 | 0.375161 → 0.375161 |
| 4타 | 0.607800 → 0.607800 | 0.490161 → 0.490161 |
| 5타 | 0.750400 → 0.750400 | 0.605161 → 0.605161 |
| 6타 | 0.893000 → 1.860200 | 0.720161 → 1.500161 |

1~5타의 접촉 시각은 일치한다. 6타는 중립 재생에서 0.780000초 늦어졌다. 6타 접촉부터 몽타주 끝까지의 길이는 0.773667초에서 0.773133초로 바뀌었고, 프레임 정렬로 인한 차이는 약 −0.000533초다.

## 마지막 축기 자세 표본

Manny 시퀀스의 컴포넌트 공간에서 거리 단위는 cm다. 가로 간격은 두 손목의 X축 차이이며 +Y축이 전방이다.

| 자세 | 몽타주 시각 | 중립 재생 시각 | 양손 가로 간격 |
| --- | ---: | ---: | ---: |
| 5타 접촉 | 0.750400초 | 0.605161초 | 33.29cm |
| 양팔을 벌린 준비 | 0.915400초 | 0.738226초 | 70.40cm |
| 축기를 유지하며 오른손을 뒤로 당긴 자세 | 1.305300초 | 1.052661초 | 69.50cm |
| 6타 오른손 접촉 | 1.860200초 | 1.500161초 | 15.96cm |

기존 6타와 이번 6타의 접촉 시점에서 오른손목 위치의 직선 거리는 0.322cm다. 발사 위치를 정하는 에셋의 손목 표본은 1~4타가 일치했고, 5타의 위치 차이는 0.126cm였다.

## 실제 재생

SkillReview의 프로그램 입력에서는 5타 효과 뒤 0.327초와 0.671초에 축기를 촬영했다. 최소 69.11cm의 손 가로 간격을 30개 연속 표본에서 0.497초간 확인했다. 6타의 섬광을 명중 신호 뒤 0.0138초에 촬영 요청한 뒤 시뮬레이션 시간 0.002초 이내에 저장했다. [SkillReview 기록](../../Feature/doc/evidence/knuckle-finisher-charge-20261128/review-summary.json)

StartHub의 60Hz 3인칭 프로그램 입력에서 백열난무가 수락된 뒤 0.150, 0.267, 0.383, 0.483, 0.600, 1.483초에 피해를 기록했다. 앞 다섯 시점은 이전 빌드의 같은 검증과 일치했다. 5타에서 6타까지 관측 간격은 0.883초였다. [실제 피해 시간](../../Feature/doc/evidence/knuckle-finisher-charge-20261128/gameplay-timing.json)
