# 백열난무 최종 방출의 청백색 입체 파동

백열난무의 마지막 권격에서 청백색 중심이 주먹부터 상대 너머까지 이어지며 굵어진다. 청색 압력층과 금빛 바깥 원호가 함께 전진하고 끝부분이 아래로 휘면서 연무와 지면 잔광으로 이어진다. 기존 복싱 몽타주의 타격 순간에 방출을 맞췄다. [참고 영상](https://www.youtube.com/watch?v=AoS3bivvFNQ&t=7s) · [설계](../architect/2026-11-29_knuckle-terminal-surge.md)

`SM_KnuckleFlurryTerminalSurge`는 기존 Knuckle 스트로크 생성기를 사용해 세 개의 닫힌 몸체로 만들었다. 메시 길이는 367cm이고, 삼각형은 816개다. 충돌 없이 Niagara 메시로 사용한다. 전용 `M_KnuckleFlurryTerminalSurge`는 기존 깊이 감쇠 그래프에서 정면 프레넬 최솟값을 0.15에서 0.36으로 높여 파동의 옆면이 읽히게 했다. Unreal 에디터에서 본 메시 재질로 연결하고 `StormStroke`, `PressureWake`, `TravelingFrontOuter`, `DistalFilaments`를 확인했다. [저작 및 검증 수치](evidence/knuckle-terminal-surge-20261129/release-verification.json)

고정 60Hz SkillReview 720p에서 마지막 타격 50ms 뒤 청백색 파동의 연결 영역은 15,655→23,277px, 101ms 뒤에는 12,233→33,305px였다. 101ms의 청백색 끝부분 99백분위는 오른쪽으로 110px 이동했다. 168ms부터 먼쪽 방출이 걷히고, 202ms의 지면과 민트색 범위 윤곽을 다시 확인했다. 같은 포즈, 카메라, 조명과 바닥 범위로 전후 18장을 맞췄다. [50ms 접촉](evidence/knuckle-terminal-surge-20261129/contact-50ms.png) · [101ms 방출](../../DevLog/20261129_KnuckleTerminalSurge/terminal-surge.png) · [202ms 회복](evidence/knuckle-terminal-surge-20261129/recovery-202ms.png)

연속 60fps 영상 403프레임에서 두 인물과 민트색 범위가 파동과 함께 보이고 파동 끝이 화면 안에 들어오는 것을 확인했다. 와이드 뷰포트의 기존 작은 검은 모서리는 일부 프레임에 남는다. [SkillReview 영상](evidence/knuckle-terminal-surge-20261129/skill-review-knuckle-s84-terminal-surge.mp4) · [영상 검증](evidence/knuckle-terminal-surge-20261129/video-verification.json)

StartHub 전투 18건과 렌더 69장, 전투 지오메트리 자동화 3건을 통과했다. 백열난무는 범위 밖에서도 공중 파동이 보이고, 피해와 지면 명중 효과는 0회였다. 범위 안에서는 기존과 같은 타이밍에 피해 6회와 지면 효과가 확인됐다. 저작, 리뷰, 연속 촬영, StartHub, 자동화의 Unreal 로그 오류는 0건이었다. [실전 검증](evidence/knuckle-terminal-surge-20261129/combat-regression.json)
