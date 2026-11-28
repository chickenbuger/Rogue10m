# 너클 기본 3연계 공격 범위 시각화

연환권·붕권·백열난무에 민트색 바닥 테두리를 추가했다. 실제 전투에서는 피해 판정에 쓰는 쿼리의 중심·회전·크기를 그대로 투영한다. 판정 지점은 명중과 빗나감 모두에서 0.60초 동안 표시된다. 백열난무는 매 타격마다 판정을 다시 계산하며, Sprint#42-1부터 같은 연타의 테두리를 최신 판정으로 갱신한다.

SkillReview의 세 스테이션은 각 공격 데이터를 직접 참조한다. 준비 동작부터 첫 타격 뒤 0.75초까지 기본 범위를 보여준다. 평지에서 세 공격의 기본 판정은 전방 165cm, 가로 88cm다. 전투에서는 그 순간 조준 방향과 범위 보정을 적용한다.

## 검증

- UE 5.8 Editor 빌드를 완료했다. 이전 검수 에디터가 모듈을 사용해 처음 링크가 실패했고, 정상 종료 후 링크에 성공했다.
- `Rogue10m.Combat.MeleeVfx.RangeProjection`와 `ImpactPlacement`를 통과했다. 범위 보정은 거리와 너비에 적용되며, 기울어진 판정 도형의 바닥 투영이 실제 경계와 맞는지 검사했다.
- SkillReview에서 세 기술 모두 165×88cm 범위 메시의 생성과 소멸을 확인했다. 타격 8회와 Niagara 신호 16개를 검증했다. [붕권 준비 자세와 범위](../../DevLog/20261128_KnuckleAttackRange/knuckle-attack-range.png) · [검수 맵 기록](evidence/knuckle-attack-range-20261128/review-summary.json)
- 실제 3인칭 전투 15개와 720p 캡처 53장을 통과했다. 붕권은 범위를 그린 상태에서 명중 시 피해와 명중 효과가 나왔고, 빗나갈 때에는 발사와 바닥 범위가 보였다. 기존 저장 31개를 보존했다. [명중](evidence/knuckle-attack-range-20261128/gameplay-hit.png) · [빗나감](evidence/knuckle-attack-range-20261128/gameplay-miss.png) · [전투 기록](evidence/knuckle-attack-range-20261128/gameplay.txt)
