# 너클 명중 카메라와 피격 동작

SkillReview의 연환권, 붕권, 백열난무 스테이션에 각각 공격자를 마주 보는 Quinn 피격 대상을 연결했다. 연환권은 가볍게 젖혀지고 붕권은 크게 움츠러든다. 백열난무는 앞 다섯 타격에 짧게 반응하다가 6타에서 뒤로 넘어져 다음 반복 전까지 자세를 유지한다. 공격자, 상대, 방전과 바닥 영역을 한 화면에 담는 높은 카메라 세 개를 `Skill Review/Knuckle/Cameras` 폴더에 저장했다. [설계](../architect/2026-11-28_knuckle-impact-direction.md) · [참고 영상](https://www.youtube.com/watch?v=AoS3bivvFNQ&t=4s)

피격 대상은 기존 Manny 스켈레톤과 호환되는 `SKM_Quinn_Simple`을 사용한다. `MM_HitReact_Front_Lgt_01`과 `MM_HitReact_Front_Hvy_01`은 프로젝트용 비가산 시퀀스로 파생했다. 마지막 동작은 강한 피격 자세의 골반을 중심으로 뒤로 기울이며 지면 높이에 맞춰 만든 `A_KnuckleDefender_Fall`을 사용한다. 대상의 메시 컴포넌트는 한 위치에서 충돌 없이 자세를 재생한다.

실제 3인칭의 연환권·붕권·백열난무는 확정된 마지막 타격에 약 0.18초 동안 화면을 넓힌다. FOV와 롤 목표는 각각 1.5° 및 −0.45°, 3° 및 0.75°, 4.5° 및 1.05°다. 플레이어의 소유 카메라에 적용하며 화면 중심과 조준점은 기본 플레이 카메라를 따른다.

첫 리뷰 후보인 `A_CommonGroundedDefeat`는 머리 높이가 낮아졌으나 실제 화면에서 발을 지탱한 채 웅크렸다. 이후 검증은 머리가 공격 방향으로 물러난 거리와 골반 뒤로 누운 거리, 머리와 골반의 높이 차까지 확인한다. 첫 게임 검증에서는 스프링 암 컴포넌트의 늦은 갱신을 이미 계산된 화면과 비교해 위치 오류로 읽었다. 카메라 효과 전후를 한 프레임의 같은 계산에서 비교하도록 바꾸고 실제 조준 확인은 별도로 유지했다.

## 최종 검증

- UE 5.8 Editor를 빌드하고, 별도 D3D11 고정 60Hz PIE에서 저장한 맵과 세 카메라를 다시 열었다. 연환권·붕권·백열난무의 피격 동작은 각각 1·1·6회 발생했고 해당 명중 큐와 같은 프레임이었다. 세 스테이션의 사각 판정은 165×88cm였다. [에셋 판독](evidence/knuckle-impact-direction-20261128/author.json) · [PIE 기록](evidence/knuckle-impact-direction-20261128/review.json)
- 마지막 0.80초 낙하 클립 후 머리가 대기 위치보다 공격 방향으로 133.44cm 물러났다. 머리는 골반 뒤로 63.78cm 이동했고 골반과의 높이 차는 1.36cm였다. 준비, 타격 및 누운 자세를 포함한 720p 캡처 5장을 렌더링했다. [명중](evidence/knuckle-impact-direction-20261128/flurry-response.png) · [최종 자세](../../DevLog/20261128_KnuckleImpactDirection/flurry-held.png) · [첫 웅크림 후보](evidence/knuckle-impact-direction-20261128/initial-crouch.png)
- StartHub의 60Hz 실제 3인칭 프로그램 입력 17건, 720p 캡처 59장이 통과했다. 명중 시 시야각 증가는 1.498°·2.996°·4.493°였고 백열난무의 앞 5타와 세 빗나감에서는 0°였다. 해당 화면의 중심과 위치 오차, 조준 원점 및 대상 캡슐 이동은 모두 0으로 기록됐다. 에셋 저장, 최종 렌더와 전투 출력 로그 오류는 0건이었다. [3인칭 검증](evidence/knuckle-impact-direction-20261128/gameplay.txt) · [프레임별 카메라 값](evidence/knuckle-impact-direction-20261128/knuckle-camera.csv)

넘어지는 Quinn은 SkillReview에서 연출을 확인하는 대상이다. StartHub 검증은 플레이어 카메라를 확인했고, 몬스터별 피격 동작과 영상의 연속 카메라 전환에는 차이가 남아 있다.
