# 백열난무 공중 파동에서 지면 방전으로 이어지는 시간

마지막 권격 직후에 터지는 기운이 상대 너머로 이동하고, 금빛 지면 방전과 낮은 연무가 이어지는 동안 청백색 공중 파동의 끝이 조금 더 남도록 보정했다. 참고 영상에서 첫 방출 뒤 여러 높이의 흐름이 겹쳐 진행하는 구간을 기준으로 삼았다. [참고 장면](https://www.youtube.com/watch?v=AoS3bivvFNQ&t=7s) · [설계](../architect/2026-11-29_knuckle-finisher-air-handoff.md)

기존 마지막 방출 Niagara의 `StormStroke` 청백색 중심 수명은 157→191ms, `PressureWake` 청색 갈래의 수명은 140→182ms로 늘렸다. 입자 생성은 기존 타격 후 각각 8·19ms다. 성장 식을 입자의 실제 초 단위로 계산해 이전과 같은 76.93·95.20ms 전개 구간으로 맞췄고, 초반에 밝기가 과도하게 오르지 않도록 생성 알파를 낮췄다. 기존 입체 메시와 재질을 사용한다.

같은 SkillReview 720p 재생에서 50ms의 청백색 폭은 일치했고 픽셀 분류 면적은 약 2.2% 늘었다. 101ms에는 감쇠가 늦어지면서 밝은 연결 영역이 47,254→58,079px로 늘었다. 초반 입자의 같은 월드 시간에서 배율은 일치했다. 168ms에는 두 이미터의 입자가 각 1개 남아 푸른 윤곽이 보였고, 202ms에는 둘 다 정리됐다. [기준 168ms](evidence/knuckle-finisher-air-handoff-20261129/s91-follow-through-168ms.png) · [수정 168ms](../../DevLog/20261129_KnuckleFinisherAirHandoff/air-handoff.png) · [202ms](evidence/knuckle-finisher-air-handoff-20261129/ground-202ms.png) · [저작과 검증](evidence/knuckle-finisher-air-handoff-20261129/air-handoff-verification.json)

60fps 연속 영상에서는 133~150ms에 중심과 위쪽 갈래가 읽히고, 약 167ms에는 얇은 흔적만 보였다. 두 카메라의 캡처 요청과 실제 프레임 타이밍에 맞춰 각각 비교했다. 같은 403프레임에서 권투 자세, 타격·범위 각 8회와 165×88cm, 조명과 지면 연무의 수명을 대조했다. StartHub 18건·69장과 전투 지오메트리 자동화 3건을 통과했다. 명중 시 여섯 번 피해가 발생했고 범위 밖에서는 공중 방출이 재생되며 피해와 지면 연무가 0회였다. [60fps 영상](evidence/knuckle-finisher-air-handoff-20261129/skill-review-knuckle-s92-air-handoff.mp4) · [133ms](evidence/knuckle-finisher-air-handoff-20261129/native-wave-133ms.png) · [연속 재생 검증](evidence/knuckle-finisher-air-handoff-20261129/native-recording-verification.json) · [화면 비교](evidence/knuckle-finisher-air-handoff-20261129/air-art-comparison.json) · [실전 검증](evidence/knuckle-finisher-air-handoff-20261129/combat-regression.json)

통합 SkillReview의 첫 재생 검증은 맵에 저장된 기본 명중 큐를 백열난무의 마지막 명중에 재생되는 전용 Niagara와 비교해 실패했다. 검증 스크립트에서 Data Asset의 마지막 명중 교체 조건을 적용했다. 새 D3D11 세션에서 72개 스테이션과 190개 VFX 큐, 별도 세션에서 70개 공격의 범위와 판정 표시를 검증했다. 두 세션의 Unreal 오류는 0건이었다. [통합 맵 검증](evidence/knuckle-finisher-air-handoff-20261129/whole-review-verification.json)
