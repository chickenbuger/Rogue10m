# 백열난무 마지막 방출의 지면 연무

백열난무 여섯 번째 타격이 명중하면 금빛 방전 양옆에 회갈색 연무가 순차적으로 번진다. 참고 영상의 7.93~8.40초에 섬광이 걷힌 뒤 낮고 너른 먼지가 남는 장면을 기준으로 삼았다. [참고 영상](https://www.youtube.com/watch?v=AoS3bivvFNQ&t=8s) · [설계](../architect/2026-11-29_knuckle-finisher-ground-haze.md)

## 제작과 연결

- `NS_KnuckleEnergy_FlurryGroundHaze`는 기존 백열난무 명중의 `ImpactHaze`를 분리한 Niagara다. 기존 구형 메시와 `M_KnuckleStrikeHaze`를 쓰며 지점마다 3개의 낮은 구형 입자가 부풀어 오른다. 입자 수명은 490~560ms다. 처음 사용한 HLSL `smoothstep`은 CPU Vector VM에서 컴파일이 실패했다. `saturate`와 `pow`로 알파 보간을 바꾼 뒤 Niagara 스택 오류와 경고를 0건으로 확인했다.
- 실제 지면을 따라가는 기존 방전 가지에서 양쪽 위치를 최대 5개 고른다. 명중 약 70~138ms 이후 순차적으로 시작하도록 예약하며, 생성점은 지면 위 17cm에 둔다. 전방 지면이 짧아진 구간은 길이 방향으로 입자 크기를 줄인다.
- SkillReview와 실제 전투가 같은 지면 방전 함수를 사용한다. 실제 전투에서 빗나간 경우 마지막 방출은 재생되고 지면 연무는 생성되지 않는다. 연기 부피는 지점 주변으로 번지므로 단차 검증은 생성점 기준이다.

## SkillReview

- 고정 60Hz·720p, 같은 카메라에서 프로그램 입력 `K`와 `G`를 사용했다. 16장을 촬영했고 피격과 공격 범위 강조 각 8회, 165×88cm 범위를 확인했다. 마지막 명중 17ms와 50ms에 새 연무가 0개, 101ms에 3개, 201·352·519ms에 최대 5개, 853ms에 0개였다.
- 첫 렌더에서는 평평하고 밝은 바닥에 연무가 묻혔다. 좌우 폭과 초기 밀도, 위로 퍼지는 속도를 키웠다. 최종 201·352ms에는 연무 사이로 민트색 범위와 금빛 중심이 보이며 약 519ms에는 흐려진다. 참고 영상에 비해 먼지 덩어리의 둥근 윤곽은 더 선명하다. [첫 후보](evidence/knuckle-finisher-ground-haze-20261129/review-first-candidate-201ms.png) · [최종 201ms](../../DevLog/20261129_KnuckleFinisherGroundHaze/ground-haze.png) · [352ms](evidence/knuckle-finisher-ground-haze-20261129/review-aftermath-352ms.png) · [519ms](evidence/knuckle-finisher-ground-haze-20261129/review-fade-519ms.png)

## 자동화

UE 5.8 Editor 빌드와 전투 지오메트리 세 건을 통과했다. 물리 월드의 평지와 18cm 단차에서 생성점 5개, 44cm 틈 앞에서 3개를 확인했다. 캐릭터를 옮긴 뒤에도 원래 지면 좌표에 남았고, 1.05초 검증 시점에는 생성점, 활성 컴포넌트와 시각화 틱이 모두 정리됐다.

## StartHub

- StartHub에 띄운 테스트 발판에서 기본 3인칭으로 프로그램 입력 18건과 720p 캡처 69장을 확인했다. 마지막 피해 83ms 뒤 첫 연무가 기록됐고, 200ms에 5곳이 활성 상태였다. 판정 밖에서 피해와 연무가 0회였고, 명중 후 회복 시점에도 연무는 모두 사라졌다. 기본 3인칭에서는 두 인물 때문에 방전의 가까운 쪽 일부가 가려진다. [명중 200ms](evidence/knuckle-finisher-ground-haze-20261129/live-hit-aftermath-200ms.png) · [빗나감 200ms](evidence/knuckle-finisher-ground-haze-20261129/live-miss-aftermath-200ms.png)
- 공격 수락 기준 여섯 피해 시각과 마지막 타격 프레임의 오른손 월드 좌표가 이전 실행과 일치했다. 최종 에디터와 게임 로그의 오류는 0건이다. [권투 동작 기록](../../DevLog/20261129_KnuckleFinisherGroundHaze/AnimationRecord.md) · [검증 수치](evidence/knuckle-finisher-ground-haze-20261129/verification.json)
