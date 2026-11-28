# 백열난무 첫 섬광의 초점과 바닥 대비

마지막 타격에서 흰 핵을 좁히고, 몸과 바닥으로 퍼지는 방출 조명을 줄였다. 흰 핵 바깥의 금빛 원호와 청백색 전방 파동이 차례로 읽히도록 했다. [참고 영상](https://www.youtube.com/watch?v=AoS3bivvFNQ&t=7s) · [설계](../architect/2026-11-29_knuckle-finisher-flash-contrast.md)

기존 S87에서 같은 타격 17ms의 화면을 두 번 분리 촬영했다. 전진 조명만 가렸을 때 상대 몸통 표본의 거의 흰 픽셀이 1,762개에서 0개, 범위 내부는 1,339개에서 0개였다. 마지막 명중 이미터를 가렸을 때는 흰 타격 중심의 면적이 줄어들고 몸통과 바닥의 넓은 밝기는 비슷했다. 실제 PIE에만 두 가시성 조건을 적용하고 촬영 뒤 복원했다. [소스 분리 검증](evidence/knuckle-finisher-flash-contrast-20261129/diagnostic.json)

공용 근접 VFX에서 방출 조명의 초기 광량을 820→280lm, 반경을 222→168cm로 조정했다. 이동 중 감쇠에 쓰는 기준 광량은 560lm이고, 상대 가까이 지나갈 때 추가로 감쇠한다. 축기 광원은 222cm 반경을 사용한다. `SM_KnuckleFlurryFocusedFlash`는 기존 최종 섬광 메시의 불티 10개와 중심 길이를 살리고, 닫힌 흰 핵의 폭을 18.32→12.86cm, 높이를 15.94→11.19cm로 줄인 파생본이다. [메시와 렌더 검증](evidence/knuckle-finisher-flash-contrast-20261129/flash-verification.json)

같은 SkillReview 720p 장면에서 마지막 타격 17ms 뒤 거의 흰 픽셀은 상대 몸통의 고정 표본에서 **1,762→1,167개**, 바닥 범위 내부에서 **1,339→0개**였다. 50ms 뒤 같은 몸통 표본은 76→10개였다. 타격점의 밝기는 17ms 프레임의 상위 1% 표본에서 최대치에 도달했다. 상대 몸통 오른쪽에는 첫 프레임에 밝은 부분이 남는다. [수정 전 17ms](evidence/knuckle-finisher-pressure-front-20261129/opening-17ms.png) · [수정 후 17ms](../../DevLog/20261129_KnuckleFinisherFlashContrast/flash-contrast.png) · [50ms](evidence/knuckle-finisher-flash-contrast-20261129/release-50ms.png)

SkillReview의 고정 60Hz 프로그램 입력으로 720p 표본 18장과 연속 영상 403프레임을 확인했다. 타격·범위 각 8회와 기준 165×88cm, 기존 권투 포즈, 광원의 경로와 축기 상태를 같은 시점으로 대조했다. K에서 축기와 방출을 이어서 재생했고 G에서 범위 표시를 확인했다. [60fps 영상](evidence/knuckle-finisher-flash-contrast-20261129/skill-review-knuckle-s88-flash-contrast.mp4) · [영상 검증](evidence/knuckle-finisher-flash-contrast-20261129/video-verification.json) · [애니메이션 기록](../../DevLog/20261129_KnuckleFinisherFlashContrast/AnimationRecord.md)

StartHub 테스트 18건과 720p 캡처 69장, 전투 지오메트리 자동화 3건을 통과했다. 명중은 6회였고 마지막 피해 시각은 1.483333초였다. 빗나감의 공중 방출을 확인했으며 피해와 지면 명중 효과는 0회였다. Win64 Development Editor 빌드가 성공했고 저작·렌더·자동화 세션의 새 Unreal 로그 오류는 0건이었다. [실전 검증](evidence/knuckle-finisher-flash-contrast-20261129/combat-regression.json)
