# 기능별 참조 지도 개발 결과

## 결과

`Docs/ProjectReferenceMap.md`를 저장소의 기능별 탐색 인덱스로 추가했다. 이후 Codex 작업은 이 문서에서 작업 유형을 분류하고 1차 참조 경로만 확인한 뒤, 실제 의존성이 확인될 때 연관 경로로 확장한다.

## 주요 변경

- 캐릭터 코드는 `Source/Rogue10m/Character/`에서 탐색을 시작한다.
- Widget Blueprint는 `Content/Widget/`과 기능별 하위 폴더에서 탐색을 시작한다.
- 전투, GAS, UI, 몬스터, Core, Data Asset, World의 C++ 소유 경로를 구분했다.
- Widget, Data Asset, 캐릭터, 몬스터, 무기, 입력 콘텐츠의 시작 경로를 구분했다.
- 설정, 빌드, 패키징, 기능 문서와 DevLog의 시작 경로를 연결했다.
- 전체 검색 허용 조건과 생성·캐시 폴더 제외 규칙을 명시했다.
- `AGENTS.md` 및 하네스 파이프라인에서 참조 지도를 기본 탐색 규칙으로 연결했다.

## 완료한 Packet

- Packet 1: 현재 구조의 좁은 인덱싱
- Packet 2: 참조 지도 및 하네스 연결
- Packet 3: 기록과 정적 검증

## 검증

- 문서 내 경로와 현재 디렉터리 구조 대조
- `ProjectReferenceMap` 연결 위치 검색
- 생성물 변경 검사 및 `git diff --check`

## 운영 규칙

새 기능 폴더 추가, 소유 경로 이동, 반복 작업 유형 추가 시 `Docs/ProjectReferenceMap.md`를 같은 변경에서 갱신한다.
