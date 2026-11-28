# 붕권의 권투 모션과 상승 방전 확인

2026-11-29 KST, 격리 `Sprint#74-1-knuckle-cross-branching-storm`에서 `72d41217` 기준과 비교했다. 기존 Manny 오른손 복싱 잽에서 파생한 바디 스트레이트 시퀀스를 기준으로 주먹과 방전의 위치를 관찰했다. [원본과 전진 기록](../20261128_KnuckleComboStep/AnimationRecord.md)

| 항목 | 실제 자산 |
| --- | --- |
| 공격 데이터 | `/Game/DataAsset/AttackSkill/ClassCombat/Knuckle/DA_Attack_Knuckle_Primary02` |
| 몽타주 | `/Game/Rogue10m/Animation/Combat/Boxing/KnuckleReview/AM_KnuckleBoxing_BodyStraight` |
| 파생 시퀀스 | `/Game/Rogue10m/Animation/Combat/Boxing/KnuckleReview/A_KnuckleBoxing_BodyStraight` |
| 기준 메시 | `/Game/Characters/Mannequins/Meshes/SK_Mannequin` |

- 기존 시퀀스는 120fps, 유효 재생률 1.40이다. 데이터상의 저작 접촉은 몽타주 0.160초다. 60Hz StartHub 실전 경로의 첫 피해는 공격 수락 후 0.116667초에 처리됐다.
- SkillReview 프로그램 입력에서 해당 타격의 준비부터 회복을 연속 재생했다. 대표 사진 요청은 마지막 피격 33.333ms 뒤였고, 저장 완료까지 0.417ms의 월드 시뮬레이션 시간이 흘렀다. StartHub 프로그램 입력에서는 피해 프레임의 오른손 소켓 월드 좌표를 기준 실행과 비교했다. [상승 방전](cross-branching-storm.png) · [구현과 측정](../../Feature/doc/2026-11-29_knuckle-cross-branching-storm.md)
