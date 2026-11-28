# 백열난무 마지막 권격의 가드 복귀

백열난무의 마지막 주먹이 아래로 튕기는 구간을 짧게 만들었다. 주먹이 펴진 뒤 오른팔이 몸 쪽으로 들어오고, 앞발을 지지한 상태에서 가드 높이로 올라온다. 참고 영상의 축기와 방출 뒤 낮게 남는 자세를 기존 Manny 권투 동작에 반영했다. [참고 영상](https://www.youtube.com/watch?v=AoS3bivvFNQ&t=7s) · [설계](../architect/2026-11-29_knuckle-flurry-arm-recovery.md)

`A_KnuckleBoxing_Flurry`의 120Hz RAW 키 241~273에서 오른쪽 위팔·아래팔·손 회전 키를 조정했다. 기존 손목이 들어오고 나가는 끝점과 방향을 사용해 중간 경로를 만들었다. 위팔과 아래팔 길이에 맞춰 팔꿈치를 풀었다. 여섯 타격, 첫 100ms의 방출 자세, 회수 경계의 양손과 발볼을 대조했을 때 최대 위치 차이는 0.000024cm였다.

첫 회전 보간은 손목의 키 사이 최대 이동을 5.28cm에서 7.41~8.32cm로 키워 저장 전에 제외했다. 끝점의 진행 방향과 팔 길이를 이용한 다음 후보에서는 120Hz 손목의 최대 키 사이 이동이 **5.28→2.80cm**, 최대 상승 폭이 **4.05→1.08cm**, 회수 중 초기 손 높이 아래로 내려간 깊이가 **7.54→1.21cm**였다. [저작·재로드 검증](evidence/knuckle-flurry-arm-recovery-20261129/asset-verification.json)

같은 측면에서 60Hz로 재생했다. 타격 100ms의 손 높이를 기준으로 가장 깊은 하강은 **7.83→1.99cm**, 타격 167~200ms의 상승은 **15.05→3.47cm**, 100~300ms의 최고 손목 속도는 **669→415cm/s**였다. 양발과 왼손을 포함한 대조 본의 최대 위치 차이는 0.004cm 미만이었다. 측면 검증 화면은 오른팔과 발을 가까이 보여 주며 먼 파동 일부와 상단 배경이 잘려 보인다. [기존 167ms](evidence/knuckle-flurry-arm-recovery-20261129/baseline-side-167ms.png) · [개선 167ms](../../DevLog/20261129_KnuckleFlurryArmRecovery/arm-recovery.png) · [17개 관측 표본](evidence/knuckle-flurry-arm-recovery-20261129/review-comparison.json)

일반 SkillReview 720p 18장의 카메라와 범위 투영, 여덟 타격과 범위 강조, G의 표시 상태를 기준과 대조했다. 준비와 마지막 파동까지 기존 본과의 최대 위치 차이는 0.002cm 미만이었다. 일반 뷰포트의 연속 403프레임에서 마지막 파동과 바닥 판정을 다시 확인했다. [60fps 리뷰 영상](evidence/knuckle-flurry-arm-recovery-20261129/skill-review-knuckle-s85-arm-recovery.mp4) · [영상 검증](evidence/knuckle-flurry-arm-recovery-20261129/video-verification.json)

StartHub 프로그램 입력 18건, 렌더 69장과 근접 전투 기하 자동화 3건을 통과했다. 피해 6회의 시각과 피해량이 0인 빗나감, 마지막 방출과 지면 효과 조건을 확인했다. 마지막 피해의 양손 좌표는 기준과 일치했다. 로그의 타격 거리 출력은 최대 0.001cm 차이였다. 피해량은 기존 난수와 치명타 굴림 때문에 실행마다 달랐다. 최종 저작·리뷰·StartHub·자동화에 새 Unreal 로그 오류는 0건이었다. [실전 검증](evidence/knuckle-flurry-arm-recovery-20261129/combat-regression.json)
