# 백열난무 마지막 축기와 지면 흔적

백열난무의 1~5타 뒤에 두 팔을 벌리는 축기를 두었다. 마지막 오른손 접촉은 몽타주 0.8930초에서 1.8602초로 이동했다. 기본 공격 속도에서 5타와 6타 사이가 0.115초에서 0.895초로 늘어난다. 두 손에 푸른 원호와 금백색 불티가 모였다가 마지막 발사로 이어진다. [참고 영상의 축기](https://www.youtube.com/watch?v=AoS3bivvFNQ&t=6s)

기존 연타 스킬의 타이머는 기존 간격을 사용하고 백열난무는 마지막 간격만 선택해 바꾼다. 프로젝트의 기존 Manny 권투 좌우 잽을 베이크한 파생 시퀀스와 슬롯을 사용했다. 마지막 오른손의 접촉 자세와 후속 자세를 보존하며, 콤보 입력과 조준 방향, 판정 데이터에서 읽는 범위와 피해량도 유지한다.

연타가 이어지는 동안 새 공격으로 축기 몽타주를 덮는 입력을 받지 않는다. 기존 전투 취소는 예약한 마지막 판정과 손의 축기를 지운다. 몽타주가 다른 이유로 이미 멈췄으면 예약 시각에 피해를 발생시키지 않는다.

마지막 명중의 금빛 방전 아래에 불규칙한 어두운 자국이 남는다. 금빛 가지는 0.46초 동안 사라지고, 그을음은 최대 약 0.84초까지 이어진다. 효과는 평지에서 기본 사거리의 1.85배까지 퍼지고, 지면 높이가 급하게 바뀌면 그 경계에서 멈춘다. SkillReview의 민트색 판정 경계는 전방 165cm, 가로 88cm다. [참고 영상의 지면 흔적](https://www.youtube.com/watch?v=AoS3bivvFNQ&t=8s) · [설계](../architect/2026-11-28_knuckle-finisher-charge.md)

## 제작과 검증

- 에셋을 생성한 NullRHI 세션은 에셋 작업 전에 한국어 엔진 자체 테스트에서 기존의 `Condition failed` 15건을 기록했다. 제작 시작 이후 오류는 0건이며 새 몽타주·시퀀스, 스킬 Data Asset, SkillReview를 저장했다. [기존 한국어 초기화 이슈](../../Docs/OutputLogErrorWorkflow.md)
- 최종 UE 5.8 Editor 빌드를 완료했다. 저장본을 새 에디터에서 열고 SkillReview 타격 8회와 효과 신호 16개를 검사했다. 5타 뒤 0.327초와 0.671초에 양손 축기를 촬영했다. 30개 연속 표본의 최소 양손 간격은 69.11cm이고 확인한 시간은 0.497초다. 6타 섬광은 명중 신호 뒤 0.014초에 촬영을 요청했다. [타이밍과 메시 측정](evidence/knuckle-finisher-charge-20261128/review-summary.json) · [양손 축기](evidence/knuckle-finisher-charge-20261128/review-finisher-hold.png) · [여섯 번째 타격](evidence/knuckle-finisher-charge-20261128/review-finisher-contact.png)
- 높이 13cm인 단차를 PIE에서 발판 전방 133cm에 배치했다. 방전은 전방 128.98cm, 그을음은 120.68cm에서 끝났다. 같은 높이로 연장한 평지에서는 그을음이 전방 305.25cm까지 이어졌고 최대 폭은 147.87cm였다. 명중 0.730초 뒤에는 그을음이 희미하게 남았다. [평지 검증 화면](../../DevLog/20261128_KnuckleFinisherCharge/knuckle-finisher-charge.png) · [단차 화면](evidence/knuckle-finisher-charge-20261128/review-afterglow-step.png)
- 실제 3인칭 프로그램 입력 15건과 720p 캡처 53장을 통과했다. 백열난무의 앞 다섯 타격은 이전 빌드의 같은 60Hz 테스트와 일치했고, 마지막 피해는 0.717초에서 1.483초로 이동했다. 기존 저장 41개를 보존했고 최종 리뷰·게임 로그의 오류는 0건이었다. [게임 검증](evidence/knuckle-finisher-charge-20261128/gameplay.txt) · [피해 시간 비교](evidence/knuckle-finisher-charge-20261128/gameplay-timing.json)
- 구형 이동 공격 fixture에는 마지막 간격을 포함하도록 기대값을 반영했다. 실행기에 지정된 `/Game/FirstPerson/Lvl_FirstPerson` 패키지가 현재 체크아웃에 없어 해당 1인칭 fixture의 실행은 확인하지 못했다.

영상과 현재 프로젝트 화면에는 섬광의 강도, 기운의 형태와 카메라 구도에서 차이가 남아 있다.
