# 백열난무 지면 연무의 불규칙한 퍼짐

백열난무 마지막 명중 뒤에 남는 회갈색 연무의 경계를 나누고, 안쪽 밀도와 이동이 장면에서 읽히도록 조정했다. 참고 영상에서 먼지가 금빛 방전과 함께 낮게 흘러가는 구간을 기준으로 삼았다. [참고 영상](https://www.youtube.com/watch?v=AoS3bivvFNQ&t=8s) · [설계](../architect/2026-11-29_knuckle-finisher-drifting-dust.md)

## 제작

- 전용 `M_KnuckleFlurryDriftingDust`는 기존 연무가 쓰는 `T_Smoke_Tiled_D`를 두 방향의 월드 위치에서 샘플링한다. 두 UV를 입자 수명에 따라 각기 다른 방향으로 옮긴다. 구형 메시의 가장자리와 내부 농도에 각각 노이즈를 반영하고 바닥과 만나는 지점은 17cm 깊이 페이드로 이어준다.
- `NS_KnuckleEnergy_FlurryGroundHaze`는 입자 수명에 따라 진행 방향, 좌우 폭과 높이를 다르게 확대한다. 낮은 부피에 전진·횡이동을 더해 연무가 방전 옆으로 흩어지도록 했다. 지면 투영에서 확보한 52cm 진행 방향 상한을 기준으로 메시 반경과 이동 속도를 맞췄다.

## 첫 후보

- 두 차례의 에디터 그래프 제작에서 입력 핀 이름이 맞지 않았다. 저장 전에 중단했고, 엔진에 맞는 출력과 단일 입력 연결로 수정했다. 전용 Niagara 메시 셰이더를 확인했다.
- 첫 렌더는 렌더 수와 기능 검사를 통과했다. 그러나 같은 카메라에서 명중 약 202ms 뒤 반투명 입자 세 개가 겹치는 부분이 불투명한 타원으로 나타났다. 연무 가장자리 감쇠와 중첩 농도를 다시 조정했다.
- 첫 후보를 에디터에서 다시 저작하는 시도 중 UE의 전체 그래프 삭제 API가 `IsRooted` 검증에서 중단됐다. 실패한 첫 후보의 에셋과 캡처를 작업 증거로 보존하고 새 파생 재질을 에디터에서 제작했다.

## 최종 렌더

- 두 질감의 좌표를 명시적으로 반복 설정하고, 연무 가장자리 감쇠를 연속 곡선으로 넓혔다. 입자 알파 1.05에서는 밝은 바닥에서 연무가 너무 옅었다. 최종 Niagara는 알파 1.45와 높이 비율 0.40을 사용했다. D3D11에서 Niagara 메시 셰이더의 재로딩을 확인했으며 스택 오류와 경고는 0건이다.
- 같은 FOV 48의 60Hz·720p SkillReview에서 202·352ms 연무의 경계가 부드럽게 이어지고, 519ms에는 옅은 층이 바닥에 섞인다. 금빛 중심과 민트색 165×88cm 범위가 보인다. 참고 영상보다 먼 쪽 연무는 폭과 밀도가 약하다. [첫 후보](evidence/knuckle-finisher-drifting-dust-20261129/review-first-candidate-202ms.png) · [이전 버전](evidence/knuckle-finisher-weighted-release-20261129/review-ground-202ms.png) · [최종 202ms](../../DevLog/20261129_KnuckleFinisherDriftingDust/drifting-dust.png) · [352ms](evidence/knuckle-finisher-drifting-dust-20261129/review-aftermath-352ms.png) · [519ms](evidence/knuckle-finisher-drifting-dust-20261129/review-fade-519ms.png)
- 같은 화면의 캐릭터와 공격 범위를 피해 고른 지면 일부에서 202ms 경계 명암차의 90백분위가 0.0852에서 0.0397로 감소했다. 잔류 화면을 기준으로 삼은 합성 이미지 비교이며, 이 영역에서는 연무 평균 신호도 약해졌다.

## 통합 검증

SkillReview에서 프로그램 입력 `K`, `G`로 18장, 피격과 범위 강조 각각 여덟 번을 확인했다. 약 202·352·519ms에는 다섯 생성 지점이 활성 상태였고 약 853ms에 정리됐다. 격리 물리 월드의 단차·틈, 타격 위치, 범위 투영 자동화 세 건을 통과했다. [측정 결과](evidence/knuckle-finisher-drifting-dust-20261129/verification.json)

StartHub 테스트 발판에서 기본 3인칭 프로그램 입력 18건과 720p 캡처 69장을 확인했다. 명중 후 약 83ms에 연무가 시작했고, 200ms에는 명중과 빗나감에서 각 5곳과 0곳이었다. 여섯 피해 시각과 마지막 피해 프레임의 오른손 위치가 기준과 일치했다. 최종 에디터·렌더·게임 세션의 새 오류는 0건이다. [실전 200ms](evidence/knuckle-finisher-drifting-dust-20261129/live-hit-200ms.png)
