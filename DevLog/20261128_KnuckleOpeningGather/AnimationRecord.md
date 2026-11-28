# 연환권 양손 축기 애니메이션 기록

- 작업 브랜치는 `Sprint#56-1-knuckle-opening-gather`, 기준은 `6e0d693b`다. 2026-11-28에 물리 사본 `KnuckleOpeningGatherWorktree20261128`에서 UE 5.8로 저장했다.
- `/Game/Rogue10m/Animation/Combat/Boxing/KnuckleReview/A_KnuckleBoxing_OpeningGather`는 기존 `A_KnuckleBoxing_Jab` 프레임 0을 시작·끝 자세로 공유한다. `A_KnuckleBoxing_Flurry`의 0.9154~1.3053초에서 척추와 양팔 회전을 가져와 기존 Manny에 120Hz로 베이크했다.
- 연환권 참조는 같은 폴더의 `AM_KnuckleBoxing_Jab`과 `/Game/DataAsset/AttackSkill/ClassCombat/Knuckle/DA_Attack_Knuckle_Primary01`이다. Manny 스켈레톤 `/Game/Characters/Mannequins/Meshes/SK_Mannequin`과 `SKM_Manny_Simple` 메시를 사용했다.
- 클립 기준 센티미터 계측에서 손목 거리 23.57→77.19cm, 최대 거리 시각 0.2333초, 열린 구간 손 이동 2.47cm다. 프레임 0·54에서 발, 골반, 손목의 기본 자세 위치 오차는 0.001cm 미만이다. [제작 계측](../../Feature/doc/evidence/knuckle-opening-gather-20261128/opening-gather-author.json)
- D3D11·720p·고정 60Hz PIE의 프로그램 `K` 입력으로 확인했다. 골반 기준 손 이동은 좌 24.82cm·우 33.59cm, 바닥 좌표계 앞꿈치 이동은 좌우 0.00cm다. 준비 0.450초 뒤 기본 가드로 돌아와 기존 몽타주가 시작됐고 첫 피격은 그로부터 0.1167초 뒤였다.
- 발과 손 자세는 60Hz 게임 프레임에서 표본을 뽑았다. 화면 요청은 준비 0.200초와 첫 피격 후 0.0667초이며 캡처 완료 프레임은 실행 계측에 보존했다. [축기](jab-gather.png) · [첫 피격](../../Feature/doc/evidence/knuckle-opening-gather-20261128/jab-contact.png) · [실행 계측](../../Feature/doc/evidence/knuckle-opening-gather-20261128/verification.json)
