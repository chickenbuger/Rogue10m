# 연환권 금빛 명중 원호 복구

연환권에는 주먹에서 낮게 뻗는 발사 효과와 맞은 지점에서 퍼지는 원호가 있다. `main`의 실제 Niagara를 읽어 보니 `NS_KnuckleEnergy_JabImpact`의 `JadeSeal`은 입자가 생성됐지만 메시 배율이 `(0, 0, 0)`이었다. 기존 `SM_KnuckleStrikeCoil`의 초기 배율을 단위 벡터로 지정했다. 원호는 명중 Niagara 시작 8ms에 생성되며, 생성할 때부터 넓게 열리고 밝기가 빠르게 가라앉는다. [설계](../architect/2026-11-29_knuckle-jab-first-contact.md) · [실제 입자 비교](evidence/knuckle-jab-first-contact-20261129/zero-scale-diagnostic.json)

같은 위치의 StartHub 첫 명중 약 56ms에서 발사 아래에 낮은 금빛 원호가 보였다. 화면 하단 고정 영역의 금빛 분류 픽셀은 995→1,234개였다. 반복 명중의 약 55ms 표본에서는 982→1,188개였다. 약 17ms 첫 명중에서는 입자의 배율이 양수로 바뀌었고, 후방 화면의 금빛 면적은 비슷했다. [첫 명중 기준](evidence/knuckle-jab-first-contact-20261129/starthub-first-56ms-before.png) · [첫 명중 수정](../../DevLog/20261129_KnuckleJabFirstContact/starthub-first-56ms.png) · [계측](evidence/knuckle-jab-first-contact-20261129/verification.json)

초기 두 시안에서 화면이 안 바뀐 이유를 확인하기 위해 실제 CPU 입자 캐시를 읽었다. 돌 파편 재질의 별도 실험으로 셰이더 준비 작업이 4→2개로 줄어도 금빛 원호는 보이지 않았다. 실험 후 StarterContent의 원본 재질을 복구했다. [돌 파편 재질 실험](evidence/knuckle-jab-first-contact-20261129/rock-usage-diagnostic.json) · [초기 시안 비교](evidence/knuckle-jab-first-contact-20261129/first-arc-candidate.json)

StartHub의 프로그램 입력 회귀 검증 19건과 SkillReview의 연계에서 실제 타격과 범위 표시를 대조했다. 명중은 22cm 전진 뒤 피해 1회였고, 범위 밖에서는 발사 1회, 피해와 명중 효과 0회였다. 기본 공격 범위는 165×88cm다. [SkillReview 명중 화면](evidence/knuckle-jab-first-contact-20261129/skillreview-jab-contact.png) · [동작 기록](../../DevLog/20261129_KnuckleJabFirstContact/AnimationRecord.md)
