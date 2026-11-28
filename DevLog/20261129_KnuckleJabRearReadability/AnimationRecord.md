# 연환권 방출과 기존 권투 동작

기존 `A_BoxingLeftJab_Appearance`에서 파생한 `/Game/Rogue10m/Animation/Combat/Boxing/KnuckleReview/A_KnuckleBoxing_Jab`와 `AM_KnuckleBoxing_Jab`가 `/Game/DataAsset/AttackSkill/ClassCombat/Knuckle/DA_Attack_Knuckle_Primary01`에 연결된다. [원본과 기존 자세 검증](../../Feature/doc/2026-11-28_knuckle-boxing.md)

StartHub QA가 기록한 예정 타격은 입력 후 109.745ms였다. 첫 피해는 입력 후 116.667ms, 소스 포즈 0.159460초에 관측됐다. 직전 전진 거리는 22cm였다. 같은 83.333ms의 발사 표본에서 월드 원점·전진 방향·100cm 조준 표본의 화면 위치가 각각 일치했다. SkillReview의 60Hz 타임라인에서 권투 재생과 타격·바닥 범위 각 8회, 접촉 장면의 손발과 카메라 좌표를 대조했다. [StartHub 방출](starthub-jab-83ms.png) · [SkillReview 접촉과 판정](../../Feature/doc/evidence/knuckle-jab-rear-readability-20261129/skillreview-jab-67ms.png) · [검증 기록](../../Feature/doc/evidence/knuckle-jab-rear-readability-20261129/verification.json)
