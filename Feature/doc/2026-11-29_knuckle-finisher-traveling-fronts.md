# 백열난무 마지막 방출의 전방 원호

백열난무 마지막 주먹에서 나오는 청백색 기운이 몸통 높이로 먼저 진행하고, 먼 구간에서 지면으로 내려간다. 각기 다른 거리에서 열린 금빛 원호가 전방으로 흐른다. [참고 영상](https://www.youtube.com/watch?v=AoS3bivvFNQ&t=7s) · [설계](../architect/2026-11-29_knuckle-finisher-traveling-fronts.md)

## 제작

- 기존 너클 발광 재질 `M_KnuckleEnergyVolume`과 입체 원호 생성 함수를 사용했다. 새 `SM_KnuckleFlurryTravelingFront`는 길이와 두께가 다른 원호 다섯 개를 겹쳐 아래가 열린 형태를 만들었다. UE에서 정점 522개와 삼각형 1,024개를 확인했다.
- `SM_KnuckleFlurryTravelingStream`은 전방 약 324cm까지 이어진다. 중심을 감는 두 줄기와 짧게 갈라지는 다섯 가지를 더했다. 몸통 높이로 이어지는 앞부분과 완만한 하강을 분리했다. 정점 992개와 삼각형 1,952개를 확인했다.

- 전용 Niagara의 청백색 줄기는 처음에는 몸통 높이에서 짧게 열리고, 길이가 늘면서 바닥 쪽으로 굽는다. 금빛 원호는 4·17·33ms에 다른 크기와 중심으로 시작하고, 각각 전진하며 열린다. 같은 방출 시스템을 Review와 StartHub에서 사용한다.
- 첫 렌더에서는 기존 속도 감쇠 때문에 안쪽과 바깥쪽 원호의 중심이 각각 16.40cm, 123.82cm에 고정됐다. 감쇠를 끄고 바깥 원호의 윤곽을 길게 이었다. 두 번째 후보에서는 후방 카메라에서 대부분의 윤곽이 상대와 겹쳤다. 중간과 바깥 원호를 더 높이고 넓게 열고, 청백색 줄기를 넓혔다. [두 번째 후보의 후방 화면](evidence/knuckle-finisher-traveling-fronts-20261129/live-hit-narrow-candidate.png)

## 렌더 검증

- SkillReview에서 60Hz·720p로 너클 세 기술의 피격과 범위 강조를 각각 8회 확인했다. 바닥의 민트색 표시는 165×88cm 공격 판정이고, 그 밖으로 이어지는 청백색과 금빛은 방출 이펙트다. [17ms](evidence/knuckle-finisher-traveling-fronts-20261129/review-release-17ms.png) · [50ms](../../DevLog/20261129_KnuckleFinisherTravelingFronts/traveling-fronts.png) · [101ms](evidence/knuckle-finisher-traveling-fronts-20261129/review-release-101ms.png) · [352ms 회복](evidence/knuckle-finisher-traveling-fronts-20261129/review-recovery-352ms.png)
- 50ms에 원호 중심이 방출 시작점에서 약 27·79·129cm 앞에 놓였다. 17→50ms의 안쪽 원호와 50→101ms의 중간·바깥쪽 원호가 모두 앞쪽으로 이동하며 넓어졌다. 이 위치는 기존 컴포넌트에서 추가 틱 없이 읽은 Niagara 입자 중심이다.
- StartHub 후방 카메라에서 명중 때 상대 어깨 오른쪽으로 바깥 원호가 드러났다. 빗나갈 때도 열린 원호와 청백색 기운이 재생됐다. 후방에서는 청백색의 진행 길이가 측면보다 짧게 보인다. [명중 50ms](evidence/knuckle-finisher-traveling-fronts-20261129/live-hit-50ms.png) · [빗나감 50ms](evidence/knuckle-finisher-traveling-fronts-20261129/live-miss-50ms.png)

## 판정과 회귀 검증

StartHub 프로그램 입력 18건과 720p 캡처 69장, 평지·틈·단차를 포함한 전투 지오메트리 자동화 3건을 통과했다. 여섯 피해 시각은 0.150000·0.266667·0.383333·0.483333·0.600000·1.483333초로 기준 실행과 일치했다. 마지막 피해 때 오른손 위치 차이는 측정 정밀도에서 0.000cm였다. 200ms에 명중 조건에서는 연무 다섯 지점과 잔가지 168개 삼각형이 보였다. 빗나감 조건에서는 피해·명중 이펙트·지면 잔류가 0이었다. Niagara 컴파일 오류와 경고, 최종 실행의 새 로그 오류는 0건이었다. [실측과 검증 결과](evidence/knuckle-finisher-traveling-fronts-20261129/verification.json)
