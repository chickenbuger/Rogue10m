# 백열난무 첫 방출의 금빛 입체 곡면

마지막 권격의 첫 섬광 주위에 앞뒤 깊이와 두께가 다른 금빛 곡면 두 겹을 만들었다. 가까운 원호가 상대 주변에서 빠르게 열리고, 안쪽 압력층은 청백색 중심이 앞으로 뻗는 동안 먼저 나타났다가 걷힌다. [참고 영상](https://www.youtube.com/watch?v=AoS3bivvFNQ&t=7s) · [설계](../architect/2026-11-29_knuckle-finisher-pressure-front.md)

`SM_KnuckleFlurryPressureFront`는 기존 Knuckle 곡선 생성기로 만든 두 개의 닫힌 단면을 사용한다. 총 삼각형은 768개이고 충돌을 두지 않았다. 기존 `M_KnuckleFlurryTerminalSurge`의 깊이 감쇠와 `DirectionalBurst`의 CPU 메시 이미터를 사용했다. 내부 `ReleaseCore`는 같은 기존 곡면을 더 이른 시점에 열어 두 효과를 연결했다. [Niagara 저작 기록](evidence/knuckle-finisher-pressure-front-20261129/release-verification.json)

같은 720p SkillReview에서 상대 앞의 이어진 금빛 영역은 17ms에 **13→3,059px**, 50ms에 **374→7,736px**로 늘었다. 새 원호와 내부 압력층은 101ms 표본에서 사라졌고, 청백색 파동 끝과 202ms의 민트색 범위를 확인했다. 17ms에는 기존 밝은 접촉 섬광이 상대 몸통 일부를 덮는다. [수정 전 17ms](evidence/knuckle-finisher-pressure-front-20261129/baseline-onset-17ms.png) · [수정 후 17ms](evidence/knuckle-finisher-pressure-front-20261129/opening-17ms.png) · [50ms](../../DevLog/20261129_KnuckleFinisherPressureFront/pressure-front.png) · [101ms](evidence/knuckle-finisher-pressure-front-20261129/release-101ms.png)

같은 720p 구도의 18장과 연속 403프레임에서 골반과 주먹의 동작, 타격과 공격 범위 강조 각 8회, G 표시를 확인했다. 바닥의 두 대조 영역은 밝기 차이가 8비트 기준 2 이내였다. 금빛 첫 파동이 열리는 시점과 청백색 중심을 연속 재생에서도 확인했다. [60fps 영상](evidence/knuckle-finisher-pressure-front-20261129/skill-review-knuckle-s87-pressure-front.mp4) · [영상 검증](evidence/knuckle-finisher-pressure-front-20261129/video-verification.json)

StartHub 전투 18건과 720p 캡처 69장, 근접 전투 지오메트리 자동화 3건을 통과했다. 명중은 피해 6회와 지면 명중 효과, 빗나감은 공중 방출과 피해 0회를 확인했다. 마지막 피해 시각은 입력 뒤 1.483333초였으며 최종 저작·렌더·자동화 세션의 새 Unreal 로그 오류는 0건이었다. [실전 검증](evidence/knuckle-finisher-pressure-front-20261129/combat-regression.json)
