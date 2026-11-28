# 백열난무 첫 방출을 감싸는 금빛 파동

현재 SkillReview의 마지막 타격 17ms 프레임은 접촉 섬광과 청백색 중심이 밝고, 그 옆의 금빛 원호는 가는 선으로 보인다. 참고 영상의 방출 초반처럼 주먹 가까이에서 두꺼운 금빛 원호가 빠르게 열리고, 그 안쪽에서 청백색 파동이 전방으로 이어지게 한다. [참고 영상](https://www.youtube.com/watch?v=AoS3bivvFNQ&t=7s) · [앞선 청백색 파동](../doc/2026-11-29_knuckle-terminal-surge.md)

| 작업 | 완료 조건과 검증 | 되돌릴 경계 |
| --- | --- | --- |
| 입체 첫 원호 | 기존 Knuckle 스트로크 저작과 깊이 감쇠 재질을 사용해 두께와 앞뒤 간격이 다른 두 금빛 곡면을 만든다. 첫 17~50ms에 금빛이 접촉과 청백색 중심 주변에서 읽혀야 한다. | 새 충돌 없는 정적 메시와 기존 `DirectionalBurst` 설정 |
| 첫 원호와 후속 파동의 연결 | 기존 압력층의 시작과 채도를 맞춰, 금빛 원호가 걷힌 뒤 청백색 파동과 지면 잔광이 이어지게 한다. 101ms의 먼 파동과 202ms의 민트색 범위를 대조한다. | `ReleaseCore` 설정 |
| 실전 비교 | SkillReview K·G와 StartHub의 프로그램 명중·빗나감에서 165×88cm 판정, 기존 타격·조명·잔광을 확인한다. | 검증 기록 |

기존 `SM_KnuckleFlurryTravelingFront`, `SM_KnuckleFlurryPressureWake`와 `M_KnuckleFlurryTerminalSurge`의 프로젝트 안 제작 방식과 재질을 재사용한다. 두 원호의 깊이와 틈을 따로 조절할 수 있도록 첫 방출에 쓰는 메시를 파생한다.
