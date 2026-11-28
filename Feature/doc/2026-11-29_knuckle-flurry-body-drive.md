# 백열난무 마지막 권격의 체중 이동

마지막 주먹을 내기 전에 골반이 먼저 앞으로 나가고, 가슴과 오른주먹이 뒤따르도록 기존 권투 파생 동작을 보정했다. 원래 디딤과 뒷발 밀기를 사용해 주먹이 나가기 전 체중이 실리는 구간을 만들었다. [참고 영상](https://www.youtube.com/watch?v=AoS3bivvFNQ&t=7s) · [설계](../architect/2026-11-29_knuckle-flurry-body-drive.md)

`A_KnuckleBoxing_Flurry`의 120Hz RAW 키 202~221에서 골반 전진과 하강, 가슴 기울기, 오른팔 회전을 조정했다. 양발은 같은 키의 발볼·발목 위치로 맞췄다. 첫 후보에서는 골반과 주먹이 전진 거리 절반에 같은 키에 도달해, 골반 전진과 오른팔의 회전 시차를 다시 조정했다. 최종 RAW 절반 도달은 골반 218→209번, 가슴 219→214번, 오른주먹 216→216번이었다. 골반의 후퇴 합은 1.09→0.16cm, 오른손목의 키 사이 최고 전진 거리는 8.26→7.24cm였다. [저작과 재로드 검증](evidence/knuckle-flurry-body-drive-20261129/asset-verification.json)

RAW 222번부터 마지막 타격과 회수까지의 키를 보존했다. 여섯 타격 포즈와 실전 최종 타격 직전 소켓 시점, 회수 표본의 손·발볼 위치를 저장 전후 대조했다. 최대 위치 차이는 0.0001cm 미만이었다.

같은 60Hz SkillReview에서 타격 167ms 전부터 타격까지의 전진 거리를 대조했다. 절반 지점에 도달한 시각은 골반이 타격 **46→102ms 전**, 가슴이 **38→68ms 전**, 오른주먹이 **60→61ms 전**이었다. 오른주먹보다 골반이 약 41ms 먼저 전진 거리의 절반에 도달했다. 타격 83ms 전의 같은 프레임에서 골반은 기존보다 5.07cm 앞, 2.19cm 아래였고 양발의 프레임별 위치 차이는 최대 0.008cm였다. [이전 측면](evidence/knuckle-flurry-body-drive-20261129/baseline-side-minus-83ms.png) · [수정 측면](../../DevLog/20261129_KnuckleFlurryBodyDrive/body-drive.png) · [21개 관측 표본](evidence/knuckle-flurry-body-drive-20261129/review-comparison.json)

일반 SkillReview의 720p 18장에서는 기존과 같은 카메라, G 표시, 여덟 타격과 범위 강조, 최종 165×88cm 윤곽을 확인했다. 연속 403프레임에서 축기 조명이 바뀐 손 위치를 따라가고 마지막 권격의 분리된 방출 축은 일치했다. 축기 섬광과 카메라 블러가 있는 전체 영상에서는 낮은 측면 화면보다 골반의 차이가 작게 보인다. [60fps 리뷰 영상](evidence/knuckle-flurry-body-drive-20261129/skill-review-knuckle-s86-hip-lead.mp4) · [영상 검증](evidence/knuckle-flurry-body-drive-20261129/video-verification.json)

StartHub 프로그램 입력 18건, 720p 렌더 69장, 근접 전투 기하 자동화 3건을 통과했다. 마지막 피해는 입력 뒤 1.483333초이며 명중 6회와 빗나감 0회, 기존 방출과 지면 효과 타이밍을 확인했다. 체중 이동 중 두 발목에서 낮은 쪽 높이의 전후 차이는 최대 0.186cm였고 캡슐 바닥은 일치했다. 마지막 타격 직전 소켓부터 가드 회수까지의 실전 손 위치 차이는 최대 0.006cm 미만이었다. 최종 검증 세션의 새 Unreal 로그 오류는 0건이었다. [실전 검증](evidence/knuckle-flurry-body-drive-20261129/combat-regression.json)
