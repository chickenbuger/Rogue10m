# 백열난무의 후반 축기와 회복 동작

2026-11-29 KST에 `Sprint#62-1-knuckle-finisher-weight-transfer` 격리 작업본에서 제작했다. 변경 전 기준은 `183bf8f8`이다. 새 Unreal Editor 프로세스에서 `ApplyKnuckleFinisherWeightTransfer.py`의 읽기 전용 검사, 에셋 저장, 새 세션의 재로딩을 각각 실행했다. [제작 스크립트](../../Scripts/Editor/ApplyKnuckleFinisherWeightTransfer.py)

| 항목 | 프로젝트 에셋 |
| --- | --- |
| 공격 데이터 | `/Game/DataAsset/AttackSkill/ClassCombat/Knuckle/DA_Attack_Knuckle_Primary03` |
| 몽타주 | `/Game/Rogue10m/Animation/Combat/Boxing/KnuckleReview/AM_KnuckleBoxing_Flurry` |
| 수정된 파생 시퀀스 | `/Game/Rogue10m/Animation/Combat/Boxing/KnuckleReview/A_KnuckleBoxing_Flurry` |
| 기존 원본 | `/Game/Rogue10m/Animation/Combat/Boxing/A_BoxingLeftJab_Appearance`, `/Game/Rogue10m/Animation/Combat/Boxing/A_BoxingRightJab_Appearance` |
| 원본 스켈레톤 | `/Game/Characters/Mannequins/Meshes/SK_Mannequin` |

## 제작 수치

- 120fps 316프레임에서 160~269번 키 구간의 상체와 다리를 편집했다. UE의 정수 프레임 RAW 골격 자세를 사용했다. 전체 편집 구간 바깥에서 수정 대상 본의 최대 위치 차는 0.00cm였고, 루트 표본도 일치했다.
- 기본 재생률 1.24에서 앞발 고정 구간은 마지막 접촉 약 92.7ms 전부터 122.6ms 뒤까지다. 원본 Manny 기준 앞발 궤적의 이 구간 최대 이탈은 19.342cm, 저장 에셋은 약 0.00006cm였다. 상체와 주먹의 복귀 표본은 최대 약 56ms 늦춰 기존 가드에 합류한다.
- 몽타주 예정 타격 시각은 0.1800·0.3226·0.4652·0.6078·0.7504·1.8602초다. 여섯 예정 접촉을 새로 평가한 양손목의 최대 위치 변화는 0.000084cm다. 연환권 도입이 참조하는 0.9154~1.3053초 구간은 편집보다 앞선다.

## 표시 외형과 전투 판정

- SkillReview의 같은 720p 카메라에서 준비·명중·회복 요청 시각을 기존 빌드와 맞췄다. 마지막 명중 50.0ms와 100.4ms에 왼쪽 앞발 `ball_l`은 바닥 기준 2.03cm였다. 변경 전 표시 값은 각각 16.75cm와 13.75cm였다. 200.8ms의 같은 발끝은 −2.75cm에서 +1.71cm가 됐다.
- SkillReview의 전방 축에서 마지막 명중 100.4ms 뒤 오른손은 53.97→85.70cm에 있었다. 50.0ms에서 100.4ms까지 손목 후퇴량은 30.90→2.78cm였다. 이 값은 공격 범위 시작점을 기준으로 한 표시 본의 위치다.
- StartHub 60Hz 3인칭 프로그램 입력에서 수락 후 0.150000·0.266667·0.383333·0.483333·0.600000·1.483333초에 피해가 발생했다. 마지막 피해 프레임에서 전후 오른손목 위치 차이는 0.003cm, 100ms 뒤 조준 축의 전방 차이는 +32.90cm였다.
- 18건과 720p 65장을 확인했다. 정면 판정 밖에서는 6회 발사와 0회 피해·명중을 확인했다. 실전 기록의 발 높이는 양발 소켓 중 낮은 값을 캡슐 바닥으로부터 잰 값이다. 별도의 발끝 월드 좌표는 SkillReview에서 측정했다.

[준비](../../Feature/doc/evidence/knuckle-finisher-weight-transfer-20261129/review-ready.png) · [명중 50ms](../../Feature/doc/evidence/knuckle-finisher-weight-transfer-20261129/review-contact.png) · [방출 100ms](finisher-weight-transfer.png) · [회복 201ms](../../Feature/doc/evidence/knuckle-finisher-weight-transfer-20261129/review-recovery.png) · [실전 50ms](../../Feature/doc/evidence/knuckle-finisher-weight-transfer-20261129/live-finisher.png)
