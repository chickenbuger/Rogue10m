# 연환권과 붕권의 발 디딤

2026-11-28 16:43 KST, `Sprint#46-1-knuckle-opening-strikes`의 미커밋 후보를 `D:/Project/Rogue10m/tmp/Rogue10mMain20261119`에서 제작했다. 기준 커밋은 `29e9453a`다. 격리 UE 5.8 에디터에서 `SkillReview`를 열고 `Scripts/Editor/ApplyKnuckleStrikePresentation.py`를 실행했다. 아래 수치는 제작 전후 같은 시각에 평가한 에셋 표본이다. [제작 데이터](../../Feature/doc/evidence/knuckle-opening-strikes-20261128/motion.json)

| 사용처 | 연환권 | 붕권 |
| --- | --- | --- |
| 기존 공격 Data Asset | `/Game/DataAsset/AttackSkill/ClassCombat/Knuckle/DA_Attack_Knuckle_Primary01` | `/Game/DataAsset/AttackSkill/ClassCombat/Knuckle/DA_Attack_Knuckle_Primary02` |
| 기존 몽타주 | `/Game/Rogue10m/Animation/Combat/Boxing/KnuckleReview/AM_KnuckleBoxing_Jab` | `/Game/Rogue10m/Animation/Combat/Boxing/KnuckleReview/AM_KnuckleBoxing_BodyStraight` |
| 수정한 파생 시퀀스 | `/Game/Rogue10m/Animation/Combat/Boxing/KnuckleReview/A_KnuckleBoxing_Jab` | `/Game/Rogue10m/Animation/Combat/Boxing/KnuckleReview/A_KnuckleBoxing_BodyStraight` |
| 프로젝트 기존 권투 원본 | `/Game/Rogue10m/Animation/Combat/Boxing/A_BoxingLeftJab_Appearance` | `/Game/Rogue10m/Animation/Combat/Boxing/A_BoxingRightJab_Appearance` |

두 원본과 파생 에셋은 Manny 스켈레톤 `/Game/Characters/Mannequins/Meshes/SK_Mannequin`을 사용한다. 격리 에디터에서 `SKM_Manny_Simple`을 기준으로 평가했다.

## 접촉과 회복 시각

파생 시퀀스를 120fps로 다시 베이크했다. 두 몽타주의 길이는 1.000000초이고, 접촉 시각과 중립 유효 재생률은 제작 전후 같다. 중립 접촉 시각은 몽타주 접촉 시각을 유효 재생률로 나눈 값이다.

| 기술 | 중립 유효 재생률 | 접촉 몽타주 초 | 중립 접촉 초 | 접촉 후 몽타주 종료까지 | 후속 자세 표본 | 회복 자세 표본 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 연환권 | 1.34배 | 0.150000 | 0.111940 | 0.850000초 | 0.210000초 | 0.860000초 |
| 붕권 | 1.40배 | 0.160000 | 0.114286 | 0.840000초 | 0.220000초 | 0.860000초 |

접촉 시점의 연환권 왼손목과 붕권 오른손목 위치는 각각 제작 전과 일치했다. 연환권은 타격 전에 왼발을 전방 12cm, 바깥쪽 4cm 옮겨 디딘다. 붕권은 왼발을 준비 위치에 두고 기존 몸통 전진을 받친다. 오른발은 앞꿈치를 중심으로 연환권에서 9°, 붕권에서 14° 회전한다.

## 준비 자세 대비 발 위치

수치는 Manny 스켈레탈 메시의 컴포넌트 공간이며 단위는 cm다. 전방은 +Y축이다. 앞꿈치 표본은 `ball_l`과 `ball_r` 뼈에서 읽었다. 뒤꿈치 대리점은 준비 자세에서 발목의 후방 8cm, 준비 앞꿈치와 같은 높이에 둔 점을 발 뼈에 따라 이동시킨 값이다. 메시의 뒤꿈치 표면과 바닥 사이 거리를 판단하려면 별도의 실전 지면 검증이 필요하다.

| 접촉 시점의 변화 | 연환권 변경 전 → 후 | 붕권 변경 전 → 후 |
| --- | ---: | ---: |
| 오른발 앞꿈치 수평 이동 | 38.175 → 0.00003 | 38.001 → 0.00003 |
| 오른발 앞꿈치 높이 증가 | 5.552 → 약 0 | 5.475 → 약 0 |
| 왼발 앞꿈치 높이 증가 | 14.392 → 약 0 | 14.321 → 약 0 |
| 오른발 뒤꿈치 대리점 높이 증가 | 9.846 → 3.617 | 9.902 → 5.586 |

연환권의 0.080초 준비 표본에서 왼발 앞꿈치는 3.506cm 들렸다. 새 동작의 전체 기록 표본에서 오른발 앞꿈치의 최대 3차원 위치 차이는 연환권 0.0084cm 미만, 붕권 0.0135cm 미만이다. 연환권의 후속 자세 표본은 디딘 왼발 위치를 유지하고, 두 기술의 회복 자세 표본에서 양발 앞꿈치는 준비 위치로 돌아온다.

## 실제 재생

SkillReview에서 기술마다 같은 카메라로 준비, 접촉, 방전을 캡처했다. 연환권 접촉은 발사 신호 14.2ms 뒤, 방전은 74.3ms 뒤 촬영한 표본이다. 붕권 접촉은 14.3ms 뒤, 방전은 61.8ms 뒤 표본이다. [렌더링 검증](../../Feature/doc/evidence/knuckle-opening-strikes-20261128/review-summary.json)

StartHub 3인칭에서 60Hz 프로그램 입력으로 재생했다. 연환권과 붕권의 첫 피해는 입력 수락 후 0.116667초로 직전 검증과 같았다. 백열난무의 여섯 피해 시각도 일치했다. [실전 피해 시각](../../Feature/doc/evidence/knuckle-opening-strikes-20261128/gameplay-timing.json)
