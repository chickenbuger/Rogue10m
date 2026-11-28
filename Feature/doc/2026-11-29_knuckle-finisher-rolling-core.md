# 백열난무 마지막 파동의 입체 갈래

청백색 기운이 주먹에서 길게 뻗으면서, 끝부분은 둥근 중심과 서로 다른 높이의 갈래로 펼쳐지게 만들었다. 참고 영상에서 금백색 중심과 주변 기운이 서로 다른 깊이에서 움직이는 방식을 보고, 프로젝트의 기존 백열난무 방출 메시를 바탕으로 조형했다. [참고 장면](https://www.youtube.com/watch?v=AoS3bivvFNQ&t=7s) · [설계](../architect/2026-11-29_knuckle-finisher-rolling-core.md)

`SM_KnuckleFlurryRollingSurge`는 닫힌 단면 세 개와 삼각형 1,136개로 구성했다. 원래 메시의 전후 길이는 367cm이고 파생 메시의 길이는 370cm다. 메시 좌표에서 좌우 폭은 64.77→93.87cm, 높이는 73.16→88.49cm다. `StormStroke`의 Niagara 메시 슬롯에 적용했다. 전용 `M_KnuckleFlurryRollingSurge`에는 기존 깊이 감쇠를 적용하고, 입자 수명에 맞춰 밝은 결이 길이 방향으로 움직이며 끝에서 옅어지게 했다. [조형과 Niagara 검증](evidence/knuckle-finisher-rolling-core-20261129/rolling-core-verification.json)

같은 SkillReview 720p 구도에서 밝은 청백색으로 연결된 영역을 비교했다. 타격 후 50ms에는 21,313→35,532px, 101ms에는 27,019→47,307px였다. 101ms의 가장 밝은 파동 영역의 전방 x좌표 상위 1% 경계는 1,146→1,116px로 당겨졌다. 끝을 투명하게 처리한 뒤에도 금빛 원호 사이의 청백색 갈래가 상대 너머까지 이어졌다. [S88 101ms](evidence/knuckle-finisher-rolling-core-20261129/s88-release-101ms.png) · [S89 50ms](evidence/knuckle-finisher-rolling-core-20261129/release-50ms.png) · [S89 101ms](../../DevLog/20261129_KnuckleFinisherRollingCore/rolling-core.png)

처음 저작에서는 메시 교체 직후 Niagara 컴파일 상태 요청이 시간 초과됐다. 같은 슬롯의 값과 파라미터를 대조해 저장한 뒤 새 세션의 Niagara 컴파일 상태가 UpToDate이고 오류·경고 0건임을 확인했다. 첫 렌더에서는 분리된 갈래를 확인했고, 끝이 균일하게 밝게 보인 부분을 전용 재질로 보정한 뒤 최종 D3D11 60Hz 렌더를 다시 실행했다. [저작과 비교 기록](evidence/knuckle-finisher-rolling-core-20261129/rolling-core-verification.json)

SkillReview K·G 프로그램 입력으로 720p 18장과 60fps 연속 403프레임을 확인했다. 두 사람의 기존 권투 포즈, 타격·범위 각 8회, 조명과 카메라, 165×88cm 판정을 같은 프레임에서 대조했다. StartHub D3D11 18건·69장과 전투 지오메트리 3건을 통과했다. 명중 시 피해 6회, 마지막 피해 1.483333초, 범위 밖 피해와 지면 명중 0회를 확인했다. 최종 세션의 새 Unreal 로그 오류는 0건이었다. [60fps 영상](evidence/knuckle-finisher-rolling-core-20261129/skill-review-knuckle-s89-rolling-core.mp4) · [영상 검증](evidence/knuckle-finisher-rolling-core-20261129/video-verification.json) · [실전 검증](evidence/knuckle-finisher-rolling-core-20261129/combat-regression.json)
