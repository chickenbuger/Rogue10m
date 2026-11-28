# 백열난무의 마지막 오른손 축기

2026-11-29 KST에 `Sprint#64-1-knuckle-finisher-chamber`에서 제작했다. 시작 기준은 금빛 방출 고리를 포함한 `32ef0854`다. 격리한 Unreal Editor에서 `ApplyKnuckleFinisherChamber.py`의 읽기 전용 검사, 저장, 새 프로세스의 지문 검증을 수행했다. [제작 스크립트](../../Scripts/Editor/ApplyKnuckleFinisherChamber.py)

| 항목 | 경로 |
| --- | --- |
| 공격 데이터 | `/Game/DataAsset/AttackSkill/ClassCombat/Knuckle/DA_Attack_Knuckle_Primary03` |
| 몽타주 | `/Game/Rogue10m/Animation/Combat/Boxing/KnuckleReview/AM_KnuckleBoxing_Flurry` |
| 편집된 시퀀스 | `/Game/Rogue10m/Animation/Combat/Boxing/KnuckleReview/A_KnuckleBoxing_Flurry` |
| 기존 권투 원본 | `/Game/Rogue10m/Animation/Combat/Boxing/A_BoxingLeftJab_Appearance`, `/Game/Rogue10m/Animation/Combat/Boxing/A_BoxingRightJab_Appearance` |
| 스켈레톤이 붙은 원본 메시 | `/Game/Characters/Mannequins/Meshes/SK_Mannequin` |

## 저작 수치와 접촉

- 원본은 인플레이스 120fps, 316프레임, 유효 재생률 1.24다. 171~214번 키의 `upperarm_r` 로컬 회전에 완만한 회수 곡선을 넣었다. 193번 키에서 오른손이 컴포넌트 기준 6.12cm 뒤(+Y의 반대), 8.78cm 아래로 이동했다. 보정량 변화는 RAW 프레임당 최대 1.004cm였다.
- 몽타주 예정 접촉은 0.1800·0.3226·0.4652·0.6078·0.7504·1.8602초다. 양손목과 양쪽 발끝의 위치 차이는 여섯 예정 접촉에서 0.000018cm 이하였다. 연환권 참조 1.3053초, 마지막 접촉 50ms 전 및 100ms 후도 함께 검사했다.
- 초안의 최대 상완 회전 34.73°를 골격 검사에서 발견했다. 수정 후보의 최대 회전은 24.76°였다. 보정 후보는 에디터에서 저장했고 기존 앞발 지지와 새 축기 지문을 이어서 검사했다.

## 같은 구도의 렌더링

- SkillReview 60Hz, 1280×720, FOV 48의 동일한 카메라와 재생 위치를 사용했다. 후기 축기 화면의 오른손은 프로젝트 공격 축에서 6.10cm 뒤, 월드 Z 기준 8.79cm 아래에 있다. 약 50.4ms의 오른손·앞발 지표는 수정 전과 일치한다.
- 렌더에서 후기 축기 중 오른손 섬광은 낮아지며 왼손은 전방에 남는다. 타격이 시작되면 기존 전방 방출로 이어지고 약 201.3ms에는 가드로 복귀한다. [준비](finisher-chamber.png) · [방출](../../Feature/doc/evidence/knuckle-finisher-chamber-20261129/review-release.png) · [회복](../../Feature/doc/evidence/knuckle-finisher-chamber-20261129/review-recovery.png)
- StartHub의 60Hz 프로그램 입력에서 시퀀스 1.602081초를 같은 프레임끼리 대조했다. 오른손은 월드 조준 축에서 8.36cm 뒤, 11.02cm 아래로 움직였고 왼손은 일치했다. 여섯 피해 시각이 이전과 일치했으며 마지막 피해 프레임의 오른손 위치 차이는 0.002cm 이하였다. [실전과 판정 수치](../../Feature/doc/evidence/knuckle-finisher-chamber-20261129/verification.json)
