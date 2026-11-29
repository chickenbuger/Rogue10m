# 연환권 첫 명중과 반복 명중

기존 `A_BoxingLeftJab_Appearance`에서 파생한 `/Game/Rogue10m/Animation/Combat/Boxing/KnuckleReview/A_KnuckleBoxing_Jab`와 `AM_KnuckleBoxing_Jab`를 `/Game/DataAsset/AttackSkill/ClassCombat/Knuckle/DA_Attack_Knuckle_Primary01`에서 재생했다. [초기 권투 작업](../../Feature/doc/2026-11-28_knuckle-boxing.md)

별도의 StartHub 60Hz PIE에서 프로그램 입력으로 실제 Primary를 두 번 사용했다. 두 번의 첫 피해에서 몽타주 소스 위치는 0.156333초였다. 새 프로세스의 첫 입력 뒤 촬영 시점은 피해 기준 16.667ms와 약 56ms다. 반복 타격 전 시작 위치, 상대 위치, 카메라 위치와 각도를 다시 맞췄다. [실제 렌더](starthub-first-56ms.png) · [계측](../../Feature/doc/evidence/knuckle-jab-first-contact-20261129/verification.json)

별도의 실제 입력 경로에서 입력 후 예정 타격 109.745ms, 관측 첫 피해 116.667ms, 접촉 시점 소스 포즈 0.159460초와 22cm 전진을 확인했다. SkillReview 연계에서 같은 타격의 손발과 카메라 위치 및 165×88cm 판정 표시를 함께 대조했다. [측면 화면](../../Feature/doc/evidence/knuckle-jab-first-contact-20261129/skillreview-jab-contact.png)
