# 너클 발사·명중 효과 3배 확대

연환권·붕권·백열난무가 공유하는 발사·명중 Niagara 두 개를 수정했다. 8개 메시 이미터의 X·Y·Z 배율을 각각 3배로 높였다. 붕권의 청백색 발사 중심 메시 폭은 약 46cm에서 137cm, 명중 원호의 최대 폭은 약 1.78m에서 5.33m가 됐다. 명중 불티, 파편과 연무의 확산 속도를 3배로 높여 섬광 주변을 더 넓게 채운다.

발사와 명중에 기존 프로젝트의 메시와 재질을 사용했다. 두 시스템과 각 이미터의 바운드는 동적으로 계산된다. [Niagara 배율과 컴파일 기록](evidence/knuckle-vfx-scale-20261128/niagara.json)

## 검증

- 저장 에셋을 새 에디터에서 로드해 SkillReview를 실행했다. 타격 8번에 맞춘 효과 16개와 백열난무의 여섯 번째 타격을 확인했다. 검증 세션 출력 로그 오류는 0건이었다. [붕권](../../DevLog/20261128_KnuckleVfxScale/knuckle-scale3-impact.png) · [백열난무](evidence/knuckle-vfx-scale-20261128/review-flurry.png) · [검수 기록](evidence/knuckle-vfx-scale-20261128/review-summary.json)
- 실제 3인칭 자동 전투 15개 케이스와 720p 캡처 53장을 확인했다. 붕권의 명중과 빗나감을 직접 비교했고, 백열난무는 피해와 발사를 각각 여섯 번 기록했다. 테스트 로그 오류는 0건이며 기존 저장 29개를 보존했다. [명중](evidence/knuckle-vfx-scale-20261128/gameplay-hit.png) · [빗나감](evidence/knuckle-vfx-scale-20261128/gameplay-miss.png) · [실전 검증 기록](evidence/knuckle-vfx-scale-20261128/gameplay.txt)
- 같은 720p 전투 구도의 시뮬레이션 0.050초에 찍은 빗나간 붕권에서, 발사 색상의 픽셀 범위는 77×53에서 186×210으로 커졌다. SkillReview 명중 화면의 금빛 픽셀 범위는 240×192에서 468×299로 커졌다. 두 수치는 정지 화면의 색 범위에 해당하며 화면상 면적과 원근의 영향을 받는다.

## 재시도 기록

- 첫 백그라운드 에디터는 포트 8013이 기존 에디터에 묶여 있었다. 별도 포트에서 편집한 뒤 저장했다. 첫 SkillReview 촬영은 115초 제한 안에 세 장을 기록했고, 새 세션에서 제한 시간을 늘려 다섯 장을 모두 기록했다.
- 추가 1인칭 검증은 기존 스크립트의 `/Game/FirstPerson/Lvl_FirstPerson` 맵 로드 오류로 시작하지 못했다. StartHub에서는 첫 공격 전인 0프레임에 피해 대상이 없었고 1프레임부터 머리·카메라 검사가 실패했다. 1인칭 명중 화면 검증은 미완료다. [1인칭 진단 기록](evidence/knuckle-vfx-scale-20261128/first-person-diagnostics.txt)
