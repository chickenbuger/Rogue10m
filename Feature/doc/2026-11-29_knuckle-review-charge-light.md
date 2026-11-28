# 백열난무의 축기와 방출에 맞춘 리뷰 카메라

SkillReview의 K 연계에서 백열난무 5타 뒤 바닥과 인물의 어두운 면에 푸른 기가 돌고 화면 가장자리가 어두워진다. 동시에 시야각을 서서히 좁혀 양손과 몸통의 금빛 원호가 더 크게 보이게 했다. 마지막 권격이 나갈 때 시야를 다시 열고, 나머지 명암을 부드럽게 되돌린다. [참고 영상](https://www.youtube.com/watch?v=AoS3bivvFNQ&t=6s) · [설계](../architect/2026-11-29_knuckle-review-charge-light.md)

카메라 연출은 저장된 다섯 번째·여섯 번째 피격 큐를 기존 연계 재생 시간으로 바꿔 계산한다. 이미 놓인 카메라의 위치와 방향을 기준으로 렌즈와 색을 조절한다. SkillReview 60Hz 런타임에서 시야각 **48° → 43° → 48°**를 확인했다. 마지막 명중에서 약 67ms 뒤 시야각이 복귀했고, 약 183ms 뒤에는 색보정도 해제된 상태를 관측했다.

## 실제 720p 화면 비교

- 같은 인물 자세와 같은 월드 위치를 시야각에 맞춰 비교했다. 회색 주변 바닥의 8비트 밝기 중앙값은 **137 → 77**, 가까운 밝은 발판은 **198 → 164**였다. 같은 금빛과 청색 위치에서 측정한 상위 10% 경계의 밝기는 각각 기존의 약 99.7%, 99.2%였고 상대의 윤곽도 읽혔다. [최대 축기](../../DevLog/20261129_KnuckleReviewChargeLight/charge-focus.png) · [명암과 투영 측정](evidence/knuckle-review-charge-light-20261129/canonical-luma.json)
- 카메라에 가까워 보이는 효과로 같은 점이 약 1.13배 크게 투영됐다. 공격 범위의 네 모서리는 시야 안에 있고, 몸통이 크게 보이는 축기 중에도 민트색 윤곽을 확인했다. 범위 데이터는 165×88cm다. [방출 직후](evidence/knuckle-review-charge-light-20261129/release-reopening.png) · [넓어진 화면](evidence/knuckle-review-charge-light-20261129/open-release.png)
- 피격·범위 강조 각 8회를 같은 프레임에서 확인했다. 축기 도중 K를 눌렀을 때 조임과 색보정이 해제되고 90° 원래 카메라로 돌아갔다. 중단 뒤 마지막 예약 타격은 발생하지 않았다. [카메라와 취소 기록](evidence/knuckle-review-charge-light-20261129/review-camera.json)

실제 뷰포트 영상 403프레임에서 이전 버전과 카메라 위치와 방향, 애니메이션 위치, 피격과 범위 시각을 대조했다. 에디터 빌드, 720p SkillReview 캡처 18장, StartHub 프로그램 입력 18건·69장 및 전투 지오메트리 자동화 3건을 통과했다. [60fps 연계 영상](evidence/knuckle-review-charge-light-20261129/skill-review-knuckle-s78-charge-light.mp4) · [영상 검증](evidence/knuckle-review-charge-light-20261129/video-verification.json) · [실전 검증](evidence/knuckle-review-charge-light-20261129/combat-regression.json)

이 연출의 적용 범위는 K 연계 카메라다. 참고 영상의 무대에서는 손이 주변 바닥을 국소적으로 비추고 파동이 화면 밖까지 이어진다. 현재 촬영은 훈련 발판과 양쪽 인물을 함께 보여준다.
