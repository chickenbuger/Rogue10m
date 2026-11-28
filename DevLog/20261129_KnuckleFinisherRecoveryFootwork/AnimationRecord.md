# 백열난무의 지지발 교대 기록

2026-11-29 KST에 격리 `Sprint#73-1-knuckle-finisher-recovery-footwork` 작업본을 `2c26be12`와 비교했다. Manny의 좌우 복싱 잽에서 파생한 시퀀스 안의 최종 회복 구간을 편집했다. [복싱 원본과 앞선 체중 회수](../20261129_KnuckleFinisherWeightedRelease/AnimationRecord.md)

| 항목 | 경로 |
| --- | --- |
| 공격 데이터 | `/Game/DataAsset/AttackSkill/ClassCombat/Knuckle/DA_Attack_Knuckle_Primary03` |
| 몽타주 | `/Game/Rogue10m/Animation/Combat/Boxing/KnuckleReview/AM_KnuckleBoxing_Flurry` |
| 파생 시퀀스 | `/Game/Rogue10m/Animation/Combat/Boxing/KnuckleReview/A_KnuckleBoxing_Flurry` |
| 기준 메시 | `/Game/Characters/Mannequins/Meshes/SK_Mannequin` |

- 120fps·316프레임, 유효 재생률 1.24인 기존 시퀀스에서 242~282번 키를 편집했다. 저작상 마지막 접촉은 1.8602초이고 StartHub 실제 마지막 피해는 공격 수락 후 1.483333초다.
- 고정 60Hz의 연속 표본은 마지막 피격 뒤 월드 시뮬레이션 시간을 사용했다. 낮은 측면의 대표 사진은 스크린샷 요청 시점 184.167ms, 완료 시점 184.583ms다. 월드와 메시 공간의 양쪽 발볼, 발목, 뒤꿈치 기준점과 발판 높이를 기록했다.
- SkillReview에서는 준비, 방출, 양발 교대와 가드 복귀를 관찰했다. StartHub에서는 프로그램 입력으로 피해 시각과 마지막 주먹의 월드 좌표를 대조했다. [184ms 지지](recovery-support.png) · [정확한 프레임과 검증](../../Feature/doc/2026-11-29_knuckle-finisher-recovery-footwork.md)
