# Rogue10m 기능별 참조 지도

## 목적

이 문서는 Codex가 매 요청마다 저장소 전체를 스캔하지 않고, 작업 종류에 맞는 좁은 경로에서 탐색을 시작하도록 안내하는 인덱스다.

기본 원칙은 다음과 같다.

1. 요청을 아래 기능 영역 중 하나 이상으로 분류한다.
2. 먼저 `1차 참조 경로` 안에서만 파일 목록과 심볼을 찾는다.
3. 실제 include, 상속, 에셋 참조, 호출 관계가 확인될 때만 `연관 참조 경로`로 넓힌다.
4. 경로 이동, 공통 심볼 변경, 모듈 설정, 이름 변경처럼 영향 범위를 좁힐 수 없는 경우에만 저장소 전체 검색을 허용한다.
5. `Binaries/`, `Intermediate/`, `Saved/`, `DerivedDataCache/`는 탐색 및 수정 대상에서 제외한다.

## 작업 시작 절차

```text
사용자 요청
-> Docs/ProjectReferenceMap.md에서 기능 영역 선택
-> 1차 참조 경로만 파일 목록 확인
-> 관련 파일과 직접 의존성 확인
-> 필요할 때만 연관 참조 경로 확장
-> 변경 종류에 맞는 검증 실행
```

좁은 탐색 예시:

```powershell
rg --files Source/Rogue10m/Character
rg "검색할심볼" Source/Rogue10m/Character
rg --files Content/Widget
```

## C++ 기능 지도

| 기능 영역 | 1차 참조 경로 | 연관 참조 경로 | 대표 책임 |
| --- | --- | --- | --- |
| 캐릭터 | `Source/Rogue10m/Character/` | `Source/Rogue10m/Components/`, `Source/Rogue10m/Core/`, `Source/Rogue10m/Data/` | 플레이어 캐릭터, 외형, 무기 타입, 캐릭터 스탯과 커스터마이징 타입 |
| 전투 컴포넌트 | `Source/Rogue10m/Components/` | `Source/Rogue10m/Ability/`, `Source/Rogue10m/Character/`, `Source/Rogue10m/Data/` | 전투, 피격 대상, 인벤토리, 생명력 재생, 플레이어 피드백 |
| GAS·능력 | `Source/Rogue10m/Ability/` | `Source/Rogue10m/Components/`, `Source/Rogue10m/Data/` | Ability System Component, Attribute Set, 공격 Gameplay Ability |
| UI C++ | `Source/Rogue10m/UI/` | `Source/Rogue10m/UI/Widgets/`, `Source/Rogue10m/Core/`, `Source/Rogue10m/Components/` | HUD, 위젯 부모, 드래그 앤 드롭, 프리뷰 Actor |
| 몬스터 | `Source/Rogue10m/Enemy/` | `Source/Rogue10m/Data/`, `Source/Rogue10m/Components/` | 기본 몬스터 동작과 몬스터 데이터 연결 |
| 게임 프레임워크·저장 | `Source/Rogue10m/Core/` | `Source/Rogue10m/Character/`, `Source/Rogue10m/UI/` | GameMode, GameState, PlayerState, Controller, SaveGame, Subsystem, Camera |
| Data Asset 스키마 | `Source/Rogue10m/Data/` | 해당 데이터를 소비하는 기능 폴더 | 캐릭터, 아이템, 몬스터, 공격 스킬, 스킬 로드아웃 데이터 정의 |
| 월드 오브젝트 | `Source/Rogue10m/World/` | `Source/Rogue10m/Core/`, `Source/Rogue10m/Data/` | 포털, 맵 데이터, 드롭 아이템, 파괴 가능 Actor |
| 모듈 설정 | `Source/Rogue10m/Rogue10m.Build.cs` | 변경된 C++ 기능 폴더 | 모듈 의존성 및 빌드 설정 |

## Widget Blueprint 지도

Widget Blueprint 작업은 기본적으로 `Content/Widget/`만 확인한다. C++ 부모나 데이터 공급 API가 필요할 때만 `Source/Rogue10m/UI/`로 확장한다.

| Widget 기능 | 1차 참조 경로 | 연관 C++ 경로 | 관련 문서 |
| --- | --- | --- | --- |
| 메인 HUD | `Content/Widget/WBP_Rogue10mMainHUD.uasset`, `Content/Widget/BP_Rogue10mHUD.uasset` | `Source/Rogue10m/UI/`, `Source/Rogue10m/UI/Widgets/` | `Docs/WidgetBlueprintHUDGuide.md` |
| HUD 부품 | `Content/Widget/Parts/` | `Source/Rogue10m/UI/Widgets/` | `Docs/WidgetBlueprintHUDGuide.md` |
| 캐릭터 로비 | `Content/Widget/Character/` | `Source/Rogue10m/UI/Widgets/`, `Source/Rogue10m/Core/`, `Source/Rogue10m/Character/` | `Docs/CharacterDataOwnership.md` |
| 데미지 표시 | `Content/Widget/Damage/` | `Source/Rogue10m/UI/Widgets/`, `Source/Rogue10m/Components/` | `Docs/WidgetBlueprintHUDGuide.md` |
| 인벤토리 메뉴 | `Content/Widget/Menu/Inventory/` | `Source/Rogue10m/UI/Widgets/`, `Source/Rogue10m/Components/` | `Docs/GridInventoryAndMenuWindowsGuide.md` |
| 장비 메뉴 | `Content/Widget/Menu/Equipment/` | `Source/Rogue10m/UI/`, `Source/Rogue10m/UI/Widgets/`, `Source/Rogue10m/Components/` | `Docs/GridInventoryAndMenuWindowsGuide.md` |
| 스킬 트리 메뉴 | `Content/Widget/Menu/SkillTree/` | `Source/Rogue10m/UI/Widgets/`, `Source/Rogue10m/Data/`, `Source/Rogue10m/Ability/` | `Docs/SkillTreeLoadoutGuide.md` |

`.uasset`는 직접 텍스트 편집하지 않는다. 구조 확인이나 수정이 필요하면 Unreal Editor 또는 프로젝트의 검증 스크립트를 사용한다.

## 콘텐츠와 데이터 지도

| 기능 영역 | 1차 참조 경로 | 연관 참조 경로 |
| --- | --- | --- |
| 캐릭터 콘텐츠 | `Content/Character/`, `Content/Character/Customization/` | `Content/StylizedCharacter/`, `Content/Characters/`, `Source/Rogue10m/Character/` |
| 공격 스킬 데이터 | `Content/DataAsset/AttackSkill/` | `Source/Rogue10m/Data/`, `Source/Rogue10m/Ability/` |
| 회피 스킬 데이터 | `Content/DataAsset/DodgeSkill/` | `Source/Rogue10m/Data/`, `Source/Rogue10m/Character/` |
| 캐릭터 데이터 | `Content/DataAsset/Character/` | `Source/Rogue10m/Data/`, `Source/Rogue10m/Character/` |
| 아이템 데이터 | `Content/DataAsset/Item/` | `Source/Rogue10m/Data/`, `Source/Rogue10m/Components/` |
| 몬스터 데이터 | `Content/DataAsset/Monster/` | `Source/Rogue10m/Data/`, `Source/Rogue10m/Enemy/` |
| 레벨 데이터 | `Content/DataAsset/Level/` | `Source/Rogue10m/Data/`, `Source/Rogue10m/World/` |
| NPC 데이터 | `Content/DataAsset/NPC/` | `Source/Rogue10m/Data/`, `Source/Rogue10m/World/` |
| 스킬 프로필 | `Content/DataAsset/SkillProfile/` | `Source/Rogue10m/Data/`, `Source/Rogue10m/Ability/` |
| 몬스터 콘텐츠 | `Content/Monster/` | `Source/Rogue10m/Enemy/`, `Content/DataAsset/Monster/` |
| 무기 콘텐츠 | `Content/Weapons/` | `Source/Rogue10m/Character/`, `Content/DataAsset/Item/` |
| 입력 에셋 | `Content/Input/` | `Config/DefaultInput.ini`, `Source/Rogue10m/Character/`, `Source/Rogue10m/Core/` |

외부 팩이나 원본 에셋 폴더는 실제 참조가 확인될 때만 탐색한다. 예: `StarterContent/`, `Polyart/`, `Stylized_Village/`, `MonsterForSurvivalGame/`.

## 설정·빌드·문서 지도

| 작업 종류 | 1차 참조 경로 | 검증 또는 연관 경로 |
| --- | --- | --- |
| 입력 설정 | `Config/DefaultInput.ini`, `Content/Input/` | 캐릭터 또는 Controller 코드 |
| 게임·맵 설정 | `Config/DefaultGame.ini`, `Config/DefaultEngine.ini` | `Source/Rogue10m/Core/`, `Docs/WorldStructure.md` |
| 에디터 설정 | `Config/DefaultEditor.ini`, `Config/DefaultEditorPerProjectUserSettings.ini` | 요청과 직접 관련된 에디터 작업 |
| C++ 빌드 | 변경한 `Source/Rogue10m/<기능>/` | `Scripts/BuildEditor.ps1` |
| 생성물 오염 검사 | Git 변경 파일 | `Scripts/CheckGeneratedChanges.ps1` |
| 패키징 | `Scripts/PackageWindows.ps1`, `Scripts/PackageAndroid.ps1` | `Docs/PlatformBuildModes.md` |
| 기능 설계·결과 | `Feature/architect/`, `Feature/doc/` | `Docs/HarnessPipeline.md`, `Docs/LazyCodexHarness.md` |
| 일일 기록 | `DevLog/YYYYMMDD.txt` | `Docs/SprintChangeLog.md` |

## 탐색 범위를 넓혀도 되는 조건

다음 중 하나가 실제로 확인된 경우에만 다음 범위로 확장한다.

- 현재 파일의 `#include`, 부모 클래스, 인터페이스 또는 함수 호출이 다른 기능 폴더를 가리킨다.
- C++ 속성이 Data Asset, Widget Blueprint, Input Action 또는 다른 콘텐츠 에셋을 직접 참조한다.
- 컴파일 오류가 모듈 의존성이나 공용 타입 변경을 가리킨다.
- 이름 변경, 파일 이동, 공용 API 변경으로 모든 사용처 검색이 필요하다.
- 지도에 작업 영역이 없거나 실제 디렉터리 구조와 불일치한다.

전체 검색이 필요하더라도 먼저 구체적인 파일명, 클래스명, 심볼 또는 에셋명을 사용한다. 단순히 관련 파일이 있을 수 있다는 이유만으로 전체 파일 목록을 수집하지 않는다.

## 지도 유지 규칙

- 새 기능 폴더를 만들거나 기존 기능의 소유 경로를 옮기면 같은 변경에서 이 문서를 갱신한다.
- 이 문서는 탐색 인덱스이며 실제 코드와 에셋의 참조 관계가 최종 근거다.
- 지도와 실제 구조가 다르면 좁은 확인으로 실제 위치를 찾은 뒤 지도를 함께 수정한다.
- 새 작업 유형이 반복되면 표에 1차 경로, 연관 경로, 검증 방법을 추가한다.
