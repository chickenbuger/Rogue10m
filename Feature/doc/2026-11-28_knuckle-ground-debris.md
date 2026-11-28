# 너클 지면 파편과 마지막 타격

연환권과 붕권이 명중하면 타격점 아래에서 돌조각이 튀어 오른다. 연환권은 낮은 부채꼴로 빠르게 흩어지고, 붕권은 양옆으로 더 멀고 높게 퍼진다. 백열난무는 여섯 번째 타격이 맞았을 때 지면 방전 방향으로 3개 무리가 시차를 두고 퍼진다. [설계](../architect/2026-11-28_knuckle-ground-debris.md) · [참고 영상의 잔여 파편](https://www.youtube.com/watch?v=AoS3bivvFNQ&t=8s)

| 기술 | 파편 수 상한 | 최고점 추가 높이 | 비행 시간 |
| --- | ---: | ---: | ---: |
| 연환권 | 7개 | 12–28cm | 0.215–0.290초 |
| 붕권 | 11개 | 24–56cm | 0.255–0.345초 |
| 백열난무 | 18개 | 27–68cm | 0.265–0.385초 |

Epic Starter Content에서 프로젝트에 들어온 `/Game/StarterContent/Props/SM_Rock`과 `M_Rock` 재질을 사용했다. 원본 메시 LOD 0은 삼각형 1,228개다. 컴포넌트당 최대 48개의 충돌 없는 인스턴스를 재사용한다. 발사점과 착지점은 정적 바닥에 투영하고, 큰 높이 차나 경로를 막는 구조물을 발견하면 해당 조각을 생략한다. 착지할 때 한 번 낮게 튀고 축소하며, 마지막 무리를 포함해 타격 후 0.5초 이내에 제거된다.

세 Data Asset에 각 파편 구성을 저장했다. SkillReview는 기존 발사·명중 신호에서 같은 데이터와 3D 렌더링 경로를 사용한다. 실전에서는 유효 피해를 준 경우에만 생성된다.

## 검증

- UE 5.8 Editor를 빌드하고, 새 에디터에서 기술 세 개의 저장 설정과 기존 돌 메시를 읽었다. 초기 검증 코드에서 반복 변수 이름이 클래스 멤버와 겹치는 컴파일 오류가 발생해 이름을 바꿨다. 최종 빌드와 자산 저장 로그는 오류 없이 끝났다. [에셋 판독](evidence/knuckle-ground-debris-20261128/author.json) · [검증 과정](evidence/knuckle-ground-debris-20261128/verification-iterations.txt)
- SkillReview의 고정 60Hz D3D11 PIE에서 최대 7·11·18개를 확인했다. 파편은 각각 약 0.367·0.417·0.483초 만에 사라졌다. 백열난무의 1~5타에는 파편이 없었고 6타에만 생성됐다. 실제 월드 변환으로 상승, 이동과 회전을 측정했다. [연환권](evidence/knuckle-ground-debris-20261128/jab-flight.png) · [붕권](evidence/knuckle-ground-debris-20261128/cross-flight.png) · [백열난무](../../DevLog/20261128_KnuckleGroundDebris/flurry-flight.png) · [판독표](evidence/knuckle-ground-debris-20261128/review.json)
- StartHub 3인칭 프로그램 입력 17건, 720p 캡처 59장이 통과했다. 연환권과 붕권은 피해가 처음 발생한 0.116667초, 백열난무는 6타 피해가 발생한 1.483333초에 한 번씩 파편을 만들었다. 옆, 정면 거리 초과 및 벽 조건에서 붕권의 파편 생성은 0회였다. 출력 로그 오류는 0건이었다. [3인칭 검증](evidence/knuckle-ground-debris-20261128/gameplay.txt) · [실전 붕권 방전](evidence/knuckle-ground-debris-20261128/game-cross-flight.png)

이 단계에서는 영상 4초대와 8.41초의 지면 파편에 맞춰 상승, 분산 및 낙하를 적용했다. 현재 3인칭 카메라 구도와 상대의 피격 동작은 참고 영상과 차이가 있다.
