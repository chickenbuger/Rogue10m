# VFX 검수 맵 설계

애니메이션 검수 레벨 옆에 `/Game/Rogue10m/Maps/Preview/VFXReview`를 만든다. Play에서 무기 시전·차징·타격, 이동, 몬스터와 보스 Niagara를 구역별로 반복 재생한다. 대표 기본 공격은 Data Asset에 연결된 몽타주와 명중 Niagara를 함께 재생한다. 스테이션 이름을 아웃라이너에서 찾고 뷰포트에서 F로 이동할 수 있게 한다.

## 배치 및 재생

`Docs/FabAssetReuseGuide.md`를 따라 현재 사본에 있는 프로젝트 Niagara 파생본, Manny와 기존 무기 메시, 기본 도형을 재사용한다. 새 원본이나 외부 Fab 패키지를 반입하지 않는다. 기본 공격 세 가지의 원본 경로, 재생률, 첫 접촉 시점은 각 `URogue10mAttackSkillData`에서 읽는다. 독립 스테이션은 효과 자체를 보여 주며, 짝지은 스테이션은 중립 공격 속도의 첫 접촉 시점을 사용한다. 설치된 에셋의 시각 검수용 배치이므로 실제 피해, 이동, 첫인칭 오버라이드, 런타임 무기 궤적은 `OpenRunMap`에서 확인한다.

## 작업 단위 및 검증

| 목표 | 변경 범위 | 완료 조건과 검증 | 롤백 경계 |
| --- | --- | --- | --- |
| 유한 Niagara 반복 및 애니메이션 연동 | 검수 전용 네이티브 액터 | Development Editor 빌드 후 `ValidateVFXReview.py`로 두 주기와 첫 접촉 지연을 확인 | 검수 액터 헤더와 소스 |
| 검수 레벨 저작 및 실제 보기 | Preview 맵과 Editor Python | `CreateVFXReview.py`로 생성 후 새 세션에서 맵을 다시 열어 스테이션 참조를 확인. 렌더링 PIE를 캡처하고 `CheckUnrealOutputLog.py`로 신규 오류 검사 | VFXReview 맵, 저작 및 검증 스크립트 |

`GameModeBase`를 검수 레벨에 지정한다. 제작 레벨과 기본 시작 맵, 전투 데이터는 기존 설정을 사용한다. 게임 배포 맵 목록에는 검수 레벨을 추가하지 않는다.
