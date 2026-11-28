# 백열난무의 청백색 방출을 후방에서 읽히게 보정

백열난무의 마지막 스트레이트는 청백색 중심 줄기와 금빛 원호를 함께 보낸다. 기존 후방 화면에서 청백색 기운이 손과 팔 사이에 겹쳤다. 이번 보정에서는 중심 줄기 양옆에서 앞쪽으로 휘면서 열리는 청백색 곡선을 추가했다. [설계](../architect/2026-11-29_knuckle-finisher-pressure-wake.md) · [참고 영상 7초 구간](https://www.youtube.com/watch?v=AoS3bivvFNQ&t=7s)

## 제작

- 기존 너클 붓 획 생성과 깊이 감쇠 발광 재질을 썼다. `SM_KnuckleFlurryPressureWake`는 서로 다른 각도와 두께의 닫힌 곡선 두 개와 중심에서 이어지는 가는 줄기 두 개를 한 메시로 담았다. 정점 488개와 삼각형 960개를 에디터에서 확인했다.
- 기존 마지막 방출 Niagara에 CPU 로컬 메시 이미터를 한 개 추가했다. 방출 19ms에 입자 한 개가 나오며 140ms 동안 전진하고 넓어지면서 옅어진다. 실제 후방에서는 상대 어깨 오른쪽에서 청백색 면이 가장 잘 보인다. 가까운 상대에 가린 아래쪽 곡선은 빗나감과 측면에서 더 넓게 보인다.

## 검증

- 60Hz·720p SkillReview에서 준비와 회복, 방출 17·50·101ms를 확인했다. Niagara를 추가로 진행시키지 않고 읽었을 때, 청백색 곡선의 방출축 위치는 50→101ms에 6.46→16.80cm였고 입자의 가로 스케일은 0.77→0.98이었다. [17ms](evidence/knuckle-finisher-pressure-wake-20261129/review-onset-17ms.png) · [101ms](evidence/knuckle-finisher-pressure-wake-20261129/review-expansion-101ms.png)
- StartHub 후방 50ms의 동일 화면 영역에서 청색 기준을 충족한 픽셀을 비교했다. 직전 버전에 비해 명중은 201→1,301개, 빗나감은 520→2,251개였다. 관측 범위는 720p 화면 좌표 x465~684, y335~514이고, B≥120·B−R≥16·B−G≥6을 사용했다. [직전 명중](evidence/knuckle-finisher-traveling-fronts-20261129/live-hit-50ms.png) · [이번 명중](../../DevLog/20261129_KnuckleFinisherPressureWake/pressure-wake.png) · [이번 빗나감](evidence/knuckle-finisher-pressure-wake-20261129/live-miss-50ms.png)
- 165×88cm 공격 범위와 여섯 피해 시각을 확인했다. 마지막 피해의 오른손 위치는 직전과 측정 정밀도에서 0.000cm 차이였다. 빗나감에서도 방출이 재생됐고 피해와 명중 이펙트는 0회였다. 200ms 지면 잔류는 명중에서 연무 5곳·잔가지 168개 삼각형, 빗나감에서 0이었다.
- SkillReview 18장, StartHub 프로그램 입력 18건·렌더 69장, 전투 기하 자동화 3건을 통과했다. Niagara 컴파일 오류와 경고, 검증 세션의 새 로그 오류는 0건이었다. [측정 조건과 결과](evidence/knuckle-finisher-pressure-wake-20261129/verification.json)
