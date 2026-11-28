# 너클 연계의 타격과 축기 호흡

SkillReview의 `K` 연계에서 연환권은 첫 명중 뒤 주먹을 거두는 구간이 더 길다. 붕권 직후에는 다음 컷으로 조금 빨리 넘어간다. 백열난무는 첫 타격을 기존 속도로 시작하고 2~5타를 벌려 보여준다. 다섯 번째 타격 뒤 양 주먹에 청색 기운을 모으고, 금빛 원호가 몸통을 감싼 뒤 오른주먹에 좁혀진다. 마지막 권격부터는 원래 속도로 돌아와 입체 전방 방출과 바닥 방전이 이어진다. [참고 영상](https://www.youtube.com/watch?v=AoS3bivvFNQ&t=4s)

기존 복싱 몽타주와 Niagara를 그대로 로드한다. 연계 리뷰 스테이션의 구간별 재생률에 맞춰 명중, 피격, 범위 표시, 손 축기의 시간을 함께 계산한다. 기존 실전과 개별 리뷰는 원래 호흡으로 재생되며, 저장된 판정 시간이나 공격 데이터 편집은 필요 없었다. [설계](../architect/2026-11-29_knuckle-review-cadence.md)

| 실제 60Hz PIE에서 관측한 항목 | 이전 | 현재 |
| --- | ---: | ---: |
| 연환권에서 붕권까지의 명중 간격 | 0.850초 | 1.267초 |
| 백열난무 1~5타 간격 | 0.467초 | 1.317초 |
| 백열난무 5타 이후 마지막 타격까지 | 0.900초 | 1.500초 |
| 전체 반복 재생 | 4.967초 | 6.733초 |

첫 반복에서 여덟 번 모두 피격과 범위 강조가 같은 프레임에 나왔다. 명중 시 실제 몽타주 위치와 의도한 위치는 최대 약 11.2ms 차이였다. 범위는 각 기술 165×88cm였으며, 프로그램 입력으로 G 표시 해제·복원과 K 축기 중단 뒤 예약된 마지막 큐가 사라지는 것을 확인했다. 금빛 원호는 몸통을 감싼 뒤 우측 손에 가까워졌고 마지막 방출에 자리를 내줬다. [실측 기록](evidence/knuckle-review-cadence-20261129/review-timing.json) · [축기 화면](../../DevLog/20261129_KnuckleReviewCadence/flurry-charge.png) · [방출 직후](evidence/knuckle-review-cadence-20261129/flurry-release.png)

참고 영상에서는 넓은 금빛 원호가 조금 더 일찍 나타나며, 마지막 타격이 화면을 덮는 정도와 카메라 연출에도 차이가 있다. [동작 기록](../../DevLog/20261129_KnuckleReviewCadence/AnimationRecord.md)

별도 실제 뷰포트 녹화에서 연환권부터 백열난무 회복까지 60Hz 403프레임을 연속으로 캡처했다. H.264 디코딩과 모든 원본 프레임의 카메라 검사를 통과했다. [6.72초 연계 영상](evidence/knuckle-review-cadence-20261129/skill-review-knuckle-s75-cadence.mp4) · [동영상 검증](evidence/knuckle-review-cadence-20261129/video-verification.json)

StartHub 720p 프로그램 입력 회귀에서 18건과 렌더 69장을 확인했다. 백열난무의 실전 피해는 0.150, 0.267, 0.383, 0.483, 0.600, 1.483초에 발생했다. 명중과 빗나감 모두 마지막 전방 효과가 발사됐으며, 명중한 경우에만 6타의 확인 섬광과 지면 방전이 나왔다. 저장 슬롯 62개를 보존했다. FinisherGroundWake, ImpactPlacement, RangeProjection 자동화 3건을 통과했고 실행 로그 오류는 0건이었다. [전투 검증 기록](evidence/knuckle-review-cadence-20261129/combat-regression.json)
