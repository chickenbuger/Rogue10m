# 브랜치 통합, 애니메이션 예시 맵, 시작 장비

GitHub main `29ac8652`에서 물리적 작업 사본을 만들고 미통합 변경이 있는 다음 브랜치 다섯 개를 합쳤다. 원래 작업 폴더의 미커밋 변경은 보존했다.

| 브랜치 | 반영 내용 |
| --- | --- |
| `Sprint#3-1-project-reference-map` | 참조 지도와 하네스 문서 |
| `Sprint#14-3-start-hub-departure-dialogue` | 관문 F 상호작용과 출발 확인 |
| `Sprint#14-5-start-hub-detail` | 서비스 구역과 접근 동선 마감 |
| `Sprint#17-1-combat-key-remap` | OpenRunMap 복구와 45타일 축소 |
| `Sprint#30-2-female-earth-wall-retarget` | HumanFemale·OrcFemale EarthSplitter 리타깃 |

OpenRunMap 패키지 충돌은 검증했던 축소 브랜치의 외부 액터를 선택했다. 시작 마을 액터 22개에서 누락된 재질을 확인해 세 인스턴스와 부모 재질을 원래 패키지로 복구했다. 통합 에디터에서 StartHub와 OpenRunMap을 재로드했고, OpenRunMap의 렌더·충돌 컴포넌트가 각각 45개였다.

## 애니메이션 확인

콘텐츠 브라우저에서 `/Game/Rogue10m/Maps/Preview/AnimationReview`를 열고 **Play**를 누른다. 이동·피격, 너클, 대검, 기타 무기, 아린, 아자토르, 필드 몬스터의 200개 예시가 반복 재생된다. 아웃라이너에서 원하는 클립 액터를 선택한 뒤 뷰포트에서 **F**로 해당 위치를 확인할 수 있다. PIE에서는 WASD와 마우스로 이동한다.

너클·대검에는 기존 무기 메시를 부착했다. 예시의 단일 클립 재생에서는 전투 상태와 환경에 따른 런타임 IK, VFX와 타격 판정을 별도로 검증한다.

## 시작 인벤토리와 검증

새 캐릭터는 시작 너클, 철제 대검, 철제 투구, 수호자의 투구, 가죽 갑옷 및 가죽 장화를 한 개씩 받는다. 기존 저장의 복원은 종전 방식을 사용한다.

UE 5.8 Editor 빌드 성공, 저장된 예시 맵 재로드, PIE에서 200개 액터의 두 시점 재생 위치 변화, 정상 GameMode의 지면에 선 플레이어로 여섯 장비 지급 및 너클·대검 순차 장착을 확인했다. 최종 검사 구간의 신규 오류는 0개였다. 기존 한국어 시작 자체 테스트 메시지, 재질 복구 전 종속성 오류, 빙의되지 않은 테스트 캐릭터의 장착 거부는 앞선 검사 기록에 남겼다.

[클립·메시·스켈레톤 목록](evidence/animation-review-20261126/stations.json) · [장비 검증](evidence/animation-review-20261126/starter-qa.json) · [영상이 재생된 실제 화면](../../DevLog/20261126_AnimationReview/animation-review.png)
