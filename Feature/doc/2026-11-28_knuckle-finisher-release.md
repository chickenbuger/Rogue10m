# 백열난무 마지막 타격의 낮은 전방 방출

백열난무 여섯 번째 타격의 발사에 청백색 줄기와 열린 황금 고리를 추가한다. 주먹에서 출발한 줄기가 전방으로 내려가고, 명중이 확인되면 기존 금빛 지면 방전과 그을음이 뒤따른다. 참고 영상의 8초대에서 보이는 방출과 지면 연출을 기준으로 했다. [참고 영상](https://www.youtube.com/watch?v=AoS3bivvFNQ&t=8s) · [설계](../architect/2026-11-28_knuckle-finisher-release.md)

## 에셋과 연동

- 프로젝트 Niagara `NS_KnuckleEnergy_Launch`에서 마지막 타격용 `NS_KnuckleEnergy_FlurryFinisherLaunch`를 파생했다. `StormStroke`와 `JadeCurrent`가 각각 낮은 흐름과 열린 고리를 시간에 따라 펼친다.
- 새 입체 메시 `SM_KnuckleFlurryFinisherStream`은 중심과 세부 가지 9개로 구성된다. 정점 858개, 삼각형 1,680개이며 로컬 전방은 −3~275cm, 좌우는 −25~26cm, 높이는 −110.17~1cm다. 기존 Niagara 메시용 에너지 재질을 사용한다.
- 기존 권투 몽타주 `AM_KnuckleBoxing_Flurry`에서 오른손의 마지막 타격이 발사 기준점이다. 선택적 발사 에셋을 실전의 마지막 펄스와 SkillReview의 `Launch06`에 연결하고, 앞 다섯 타격은 기존 `NS_KnuckleEnergy_Launch`를 사용한다. [기존 모션과 타격 기록](../../DevLog/20261128_KnuckleFinisherCharge/AnimationRecord.md)

## 첫 후보에서 수정한 부분

- 첫 720p 리뷰에서는 액션을 따라가는 경사가 읽혔지만 흰 줄기가 리본처럼 굵고 황금 고리가 파편에 가려졌다. 줄기의 폭과 발광을 낮추고, 고리의 위치를 조금 높여 회전과 빛을 조정했다.
- 첫 실전 검증은 개별 타격 시각 배열이 있다고 가정해 테스트 초기화 중 종료됐다. 백열난무의 실제 `Continuous` 6타 스케줄은 타격 간격을 읽는다. 초기 검사는 스케줄 양쪽을 허용하고 실전에서 발사 순서와 실제 피해를 기록하도록 수정했다.

## 최종 검증

- UE 5.8 Editor 빌드와 Niagara 저장을 확인했다. `SkillReview`를 새 프로세스에서 720p로 실행해 프로그램 `K`·`G` 입력, 피격과 판정 강조 각 8회 및 캡처 12장을 확인했다. 백열난무의 일반 발사는 앞 다섯 번, 전용 발사는 마지막 한 번 활성화됐다. 개별 스테이션 3곳에서도 발사와 명중 큐 각 8회를 확인했다.
- 같은 FOV 48 구도의 명중 후 50ms에서 기존 몸통 높이의 짧은 가지와 비교했다. 새 줄기는 오른손에서 내려가면서 바닥 가까이 이어지고 황금 고리가 옆으로 열린다. 100.4ms에는 밝기가 줄어든 줄기가 지면의 금빛 가지와 겹치고, 200.8ms에는 지면 방전과 그을음이 남는다.
- Review의 165×88cm 명중 영역은 기존 데이터와 일치한다. 발사 줄기의 끝은 판정 영역을 넘어 보인다. 참고 영상보다 황금 고리가 옅고, 실전 카메라는 방출 방향을 따라 바라봐 길이가 더 짧게 보인다.
- StartHub 3인칭의 프로그램 입력은 18건과 720p 캡처 65장, 엔진 오류 0건, 저장 14개 보존을 통과했다. 여섯 번째 타격은 수락 후 1.483333초였다. 실제 명중과 정면 판정 밖 모두에서 일반 발사 5회와 전용 방출 1회가 있었고, 발사 후 50ms를 캡처했다. 판정 밖에서 피해, 명중 효과, 지면 방전은 각각 0회였다.

[50ms 수정 전](evidence/knuckle-finisher-release-20261128/review-before-50ms.png) · [50ms 수정 후](../../DevLog/20261128_KnuckleFinisherRelease/finisher-release.png) · [100ms 방출](evidence/knuckle-finisher-release-20261128/review-100ms.png) · [실전 명중](evidence/knuckle-finisher-release-20261128/live-finisher-hit.png) · [실전 판정 밖](evidence/knuckle-finisher-release-20261128/live-finisher-miss.png) · [검증 수치](evidence/knuckle-finisher-release-20261128/verification.json) · [Niagara 설정](evidence/knuckle-finisher-release-20261128/niagara.json)
