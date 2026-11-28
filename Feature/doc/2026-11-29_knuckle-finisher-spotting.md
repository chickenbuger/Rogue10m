# 백열난무 마지막 권격의 시선

마지막 권격에서 몸통이 회전하는 동안 머리가 상대 쪽을 더 바라보도록 기존 권투 시퀀스를 보정했다. 축기에서 타격으로 갈 때 고개를 조금 들고, 타격 순간에는 턱을 당긴다. 팔을 거두면서 머리가 원래 가드 자세로 돌아간다. [참고 장면](https://www.youtube.com/watch?v=AoS3bivvFNQ&t=7s) · [설계](../architect/2026-11-29_knuckle-finisher-spotting.md)

`A_KnuckleBoxing_Flurry` RAW 204~255번에서 `head` 회전만 계산했다. 타격 포즈에 대응하는 224번에서 공격 방향과 머리 정면의 수평 각도는 60.98→39.22°, 타격 직후 234번에서는 65.65→43.65°였다. 224번에서 머리는 약 19° 아래를 향한다. 저장 전 89개 트랙을 읽어 머리 회전 이외의 위치·회전·스케일과 윈도 양쪽 포즈를 대조했다.

첫 시안의 120Hz 머리 키 최대 이동량은 9.99°였고, 보정값을 평균 낸 두 번째 시안은 5.34°였다. 두 시안은 저장 전 계산에서 종료됐다. 상대 쪽 회전량을 최대 22°로 맞추고 가드로 돌아가는 구간에 더 긴 감쇠를 적용한 최종 시안의 최대 이동량은 한 키에 4.92°였다. 기준 동작은 3.21°였다.

고정 60Hz 측면의 실제 상대 가슴 기준으로 수평 각도 차이는 접촉 직후 **55.0→33.2°**, 약 70ms 뒤 **60.1→38.1°**였다. 같은 21개 자세 표본과 9장 캡처에서 목·몸통·손·발과 타격 시간을 대조했다. 일반 SkillReview의 18개 프레임에서도 손·발 위치, 조명, 금빛과 청백색 방출, 타격·범위 각 8회를 확인했다. [기준 70ms](evidence/knuckle-finisher-spotting-20261129/s89-side-plus-067.png) · [보정 70ms](../../DevLog/20261129_KnuckleFinisherSpotting/spotting.png) · [측면 수치](evidence/knuckle-finisher-spotting-20261129/side-gaze-verification.json) · [RAW 키와 일반 리뷰](evidence/knuckle-finisher-spotting-20261129/authoring-and-review.json)

일반 SkillReview에서 K 연계 403프레임을 연속으로 녹화하고 G의 165×88cm 범위를 확인했다. StartHub의 D3D11 테스트 18건·69장, 전투 지오메트리 자동화 3건을 통과했다. 명중 시 피해 6회와 마지막 피해 1.483333초가 기준과 일치했다. 범위 밖 피해와 지면 명중은 0회였으며 최종 저작·재로딩·렌더·자동화 세션의 새 Unreal 오류는 0건이었다. [60fps 영상](evidence/knuckle-finisher-spotting-20261129/skill-review-knuckle-s90-spotting.mp4) · [영상 검증](evidence/knuckle-finisher-spotting-20261129/video-verification.json) · [실전 검증](evidence/knuckle-finisher-spotting-20261129/combat-regression.json)
