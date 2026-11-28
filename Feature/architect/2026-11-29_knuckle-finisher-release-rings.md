# 백열난무 마지막 타격의 입체 방출 고리

## 목표

`f74ee2c9`의 앞발 지지와 오른손 방출 동작에 맞춰 주먹 바로 앞에서 고리가 앞으로 커지는 초반 방출을 제작한다. 참고 영상 7.7초대의 겹친 원형 실루엣과 앞뒤 움직임을 관찰했다. 같은 720p 리뷰의 명중 후 50ms와 100ms에서 기존 먼 쪽 황금 고리는 가늘고 파편에 가려지며, 주먹과 낮은 청백색 줄기 사이에 큰 원형 실루엣이 거의 없다. [참고 영상](https://www.youtube.com/watch?v=AoS3bivvFNQ&t=7s) · [기존 앞발 지지](../doc/2026-11-29_knuckle-finisher-weight-transfer.md)

## 제작 범위

- 기존 프로젝트 `NS_KnuckleEnergy_FlurryFinisherLaunch`의 `DirectionalBurst`를 한 개의 메시 파티클로 사용한다. `SM_KnuckleStrikeCoil`에 쓰인 원호 생성 방식과 기존 Niagara 메시 재질을 재사용한다. 전방 깊이와 반경이 다른 열린 고리 세 겹을 담을 전용 메시를 에디터에서 작성한다. 기존 코일은 Jab 등에서 공유하며 세 겹의 간격과 굵기가 필요한 방출에 별도 메시가 적합하다. 외부 팩 의존성은 없다.
- 밝은 황금 원호는 약 0.1초 안에 확장 및 감쇠하도록 튜닝한다. 열린 호 사이로 공격 자세와 청백색 줄기가 읽히게 한다. 기존 `JadeCurrent`는 멀어지는 옅은 잔향으로 사용한다.
- 방출 선택과 에미터 수명은 기존 마지막 타격 경로를 사용한다. 애니메이션, 피해, 공격 폭·길이, 판정 표시와 지면 방전은 기존 데이터로 검증한다. 롤백은 이 브랜치의 전용 메시, 전용 Niagara 변경과 해당 툴 및 기록으로 제한한다.

## 검증 작업

1. **리뷰 기준 확보**. `ValidateKnuckleComboReview.py`로 720p, 60Hz, 동일 카메라에서 명중 직후 17ms 전후와 50·100·200ms를 채집한다. `K`의 피격·범위 반응 각 8회와 `G` 토글을 확인한다.
2. **에디터 제작**. 격리한 작업 사본에서 Unreal GeometryScript로 메시를 저장하고 공식 Niagara MCP에서 에미터와 재질을 읽고 편집한다. 메시 삼각형 및 bounds, 충돌 0, Niagara 오류 및 경고 0, 저장 후 신규 프로세스 재로딩을 확인한다.
3. **통합 검증**. 같은 리뷰 구도와 StartHub에서 고리의 순차 확장, 손과 바닥 윤곽의 가독성을 비교한다. `VerifyMeleeAnimationVfx.ps1 -KnuckleFinisherRelease -Label FlurryRings63 -Resolution 720p`로 일반 발사 5회, 전용 발사 1회, 기존 피해 시각 6개, 판정 밖의 피해·충격·지면 방전 0회를 검사한다. 각 세션의 `-AbsLog`를 검사하고 최종 Sprint 기록과 한국어 DevLog를 작성한다.
