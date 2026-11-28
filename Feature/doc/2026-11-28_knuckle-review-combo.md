# SkillReview 너클 3연계 카메라

기존 `/Game/Rogue10m/Maps/Preview/SkillReview`를 열고 Play를 누른 뒤 K를 누르면 한 발판 위에서 연환권, 붕권, 백열난무가 이어진다. K를 다시 누르면 처음 보고 있던 시점으로 돌아온다. 월드 아웃라이너의 `Skill Review/Knuckle/Combo` 폴더에는 발판, `너클 3연계` 스테이션과 양손 너클이 있다. [설계](../architect/2026-11-28_knuckle-review-combo.md) · [맵과 에셋 참조](evidence/knuckle-review-combo-20261128/stage.json)

하나의 Manny 공격자와 Quinn 피격 대상이 세 기술을 끝까지 연기한다. 저장된 개별 스테이션의 공격·피격 클립, Niagara, 기술명과 판정 데이터를 읽는다. 앞의 두 기술에서 전진한 22cm와 34cm는 다음 구도까지 이어지며, 분리형 이펙트와 바닥 판정도 누적 위치에서 시작한다. 세 구도는 공격 축의 같은 쪽에 두고, 마지막에는 양팔 축기와 뒤로 넘어지는 자리, 지면 방전이 보이도록 넓힌다.

첫 검증에서 다음 반복으로 넘어간 33ms 시점까지 피격 몽타주의 블렌드가 남아 대상이 곧게 서지 않았다. 새 연계 시작에는 피격을 즉시 해제하고 이전 반복의 범위, 지면 잔광과 파편을 정리한다. K는 키를 뗄 때까지 한 번만 처리한다. [실행별 검증](evidence/knuckle-review-combo-20261128/verification-iterations.txt)

## 검증

- UE 5.8 Editor를 빌드하고 맵을 새 세션에서 열었다. 시작부터 두 카메라 컷은 0.850초와 1.800초, 다시 첫 구도로 돌아가는 시점은 4.517초였다. 카메라를 265프레임 추적해 같은 축에 있음을 확인했다. 두 컷 당시 공격자는 누적 22cm와 56cm 앞에 있었고, 전환 프레임에서 두 메시의 이동은 0cm였다.
- 피격과 범위 강조가 기술마다 1·1·6회였다. 마지막에는 머리가 134.11cm 물러나 골반과의 높이 차가 1.36cm가 됐다. 새 반복에서 기준점 두 개가 모두 초기 위치로 돌아왔다. 프로그램 K 입력으로 기존 시점에서 들어갔다가 같은 시점으로 복귀했다. [프레임과 키 입력 기록](evidence/knuckle-review-combo-20261128/knuckle-combo-review.json) · [애니메이션 기록](../../DevLog/20261128_KnuckleReviewCombo/AnimationRecord.md)
- 720p 화면 5장에서 두 명중, 백열난무 준비, 지면 방전과 마지막 누운 자세를 확인했다. 프레임 상단에 인접한 이동 기술 발판 일부가 들어온다. [연환권](evidence/knuckle-review-combo-20261128/jab-contact.png) · [붕권](evidence/knuckle-review-combo-20261128/cross-contact.png) · [축기](evidence/knuckle-review-combo-20261128/flurry-ready.png) · [지면 방전](../../DevLog/20261128_KnuckleReviewCombo/flurry-ground.png) · [누운 자세](evidence/knuckle-review-combo-20261128/flurry-held.png)

개별 스테이션 72개와 너클 검수 카메라 세 구도를 별도 PIE에서 불러왔다. 개별 너클 시각 검사도 8회 피격과 사진 5장으로 통과했다. 동일한 빌드의 StartHub 실전 피격 검사에서 1·1·6회 반동과 보스의 첫 피해 60프레임, 회복 143프레임을 재확인했다. 이 카메라 연계는 SkillReview에서 재생한다. [회귀 검증](evidence/knuckle-review-combo-20261128/regression.txt)
