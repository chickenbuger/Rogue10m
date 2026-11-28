# 연환권과 붕권의 전진과 손발 궤적

2026-11-28 KST. UE 5.8 개발 Editor를 별도 작업 폴더에서 실행했다. 브랜치는 `Sprint#49-1-knuckle-combo-step`이고 기준 커밋은 `e3188a35`다. 런타임의 지상 전진에 맞춰 두 프로젝트 권투 시퀀스를 120fps로 저장했다.

| 기술 | 공격 데이터 | 몽타주와 파생 시퀀스 | 타격 시각과 전진 |
| --- | --- | --- | --- |
| 연환권 | `DA_Attack_Knuckle_Primary01` | `AM_KnuckleBoxing_Jab`, `A_KnuckleBoxing_Jab` | 0.150초, 유효 배속 1.34배, 전진 22cm |
| 붕권 | `DA_Attack_Knuckle_Primary02` | `AM_KnuckleBoxing_BodyStraight`, `A_KnuckleBoxing_BodyStraight` | 0.160초, 유효 배속 1.40배, 전진 34cm |

공격 데이터는 `/Game/DataAsset/AttackSkill/ClassCombat/Knuckle`에 있다. 시퀀스는 `/Game/Rogue10m/Animation/Combat/Boxing`의 프로젝트 원본 `A_BoxingLeftJab_Appearance`와 `A_BoxingRightJab_Appearance`에서 파생했다. 시퀀스와 몽타주는 같은 폴더의 `KnuckleReview` 아래에 있으며 Manny의 `/Game/Characters/Mannequins/Meshes/SK_Mannequin` 스켈레톤을 사용한다.

앞발이 디딘 뒤 뒷발이 따라오도록 조정했다. 첫 붕권 후보에서 몽타주 0.108333초의 뒷다리 도달 길이가 기준을 초과했다. 수정 뒤 새 에디터에서 121개 연환권 표본과 122개 붕권 표본을 읽었다. 컴포넌트 공간의 접촉 손목과 루트 좌표는 직전 시퀀스와 일치했다. 플레이어 전진을 합성한 좌표에서 두 발 중 하나가 디딤 높이를 유지했다. 전진 완료 후 앞발은 준비 자세보다 연환권 34cm, 붕권 42cm 앞에 위치했다. [발끝 표본](../../Feature/doc/evidence/knuckle-combo-step-20261128/foot-probe.json) · [제작 및 좌표 검증](../../Feature/doc/evidence/knuckle-combo-step-20261128/motion.json)

SkillReview 프로그램 PIE에서 준비, 디딤, 접촉 및 회복을 같은 카메라로 비교했다. 전진 중간에 연환권은 9.76cm, 붕권은 19.88cm 이동했다. 접촉과 회복 시에는 22cm와 34cm에 도달했다. [캡처 시각과 투영](../../Feature/doc/evidence/knuckle-combo-step-20261128/review.json)

StartHub의 60Hz 프로그램 입력에서 두 기술은 첫 피해를 0.116667초에 처리했다. 최종 3인칭 측정에서 타격 손의 월드 이동 거리는 각각 69.77cm와 68.37cm였다. 벽 시험에서 붕권은 7.24cm 이동하고 장애물 앞에서 멈췄다. [이동·타격 프레임](../../Feature/doc/evidence/knuckle-combo-step-20261128/step-contact-frames.csv) · [3인칭 검증](../../Feature/doc/evidence/knuckle-combo-step-20261128/gameplay.txt)
