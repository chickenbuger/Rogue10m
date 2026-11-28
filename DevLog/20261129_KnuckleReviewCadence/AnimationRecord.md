# 너클 세 기술의 연계 재생 기록

2026-11-29에 UE 5.8 독립 사본의 `Sprint#75-1-knuckle-review-cadence`를 빌드하고 SkillReview에서 프로그램 입력 K와 G로 고정 60Hz 1280×720 D3D11 PIE를 진행했다. 에디터 실행 로그에서 오류 0건을 확인했다. 일반 전투용 원본의 키나 저장된 타격 시간 편집 없이 리뷰 시간 변환을 적용했다.

기술은 `DA_Attack_Knuckle_Primary01`, `DA_Attack_Knuckle_Primary02`, `DA_Attack_Knuckle_Primary03` 순이다. 각 리뷰가 읽은 프로젝트의 기존 박싱 몽타주, 피격 클립과 에셋 전체 경로, 원본 및 리뷰 타격 시각을 실측 기록에 보존했다. 연환권 앞에는 기존 120Hz 55키 `A_KnuckleBoxing_OpeningGather`가 0.450초간 이어진다. 백열난무는 기존 120Hz `A_KnuckleBoxing_Flurry`의 회수, 체중 이동, 오른 스트레이트, 양발 교대 동작을 재생한다. [실측 기록](../../Feature/doc/evidence/knuckle-review-cadence-20261129/review-timing.json)

| 자세 | K 시작 기준 타이밍 또는 마지막 명중과의 간격 | 확인 내용 |
| --- | ---: | --- |
| 연환권 첫 명중 | 0.567초 | 기존 처음 명중과 범위 펄스 후 회수 속도가 느려짐 |
| 붕권 첫 명중 | 1.833초 | 권격과 상승 효과를 확인한 뒤 다음 컷으로 이동 |
| 백열난무 1·5타 | 2.717·4.033초 | 첫 타 이후 2~5타의 모션과 명중이 함께 벌어짐 |
| 백열난무 6타 | 5.533초 | 원본 몽타주 예정 1.86020초, 실제 샘플 1.86827초 |
| 백열난무 회복 | 마지막 명중 뒤 1.200초까지 | 기존 발 교대 이후 쓰러진 피격 자세를 보여준 뒤 반복 |

축기와 마지막 권격에서 좌우 손목, 골반과 발의 월드 좌표를 cm로 기록했다. 몸통을 감쌀 때 절차 메시의 월드 바운드는 약 130×173×102cm였다. 마지막 타격 약 87ms 전 원호 중심은 오른손 약 3.6cm 근처까지 좁혀졌다. 촬영 요청과 파일 완료 세계 시각은 실측 기록의 해당 장면에 담았다. [축기](flurry-charge.png) · [마지막 방출](../../Feature/doc/evidence/knuckle-review-cadence-20261129/flurry-release.png) · [회복](../../Feature/doc/evidence/knuckle-review-cadence-20261129/flurry-recovery.png)
