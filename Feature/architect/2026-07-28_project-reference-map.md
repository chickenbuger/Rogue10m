# 기능별 참조 지도 설계

## 목표

Codex가 요청마다 저장소 전체 파일을 열거하지 않고 작업 유형별 1차 경로에서 탐색을 시작하도록 저장소 수준의 참조 지도를 제공한다.

## 작업 범위

- `Docs/ProjectReferenceMap.md`에 C++, Widget Blueprint, 콘텐츠, 설정, 빌드, 문서 경로를 분류한다.
- `AGENTS.md`와 `Docs/HarnessPipeline.md`에서 참조 지도를 기본 탐색 규칙으로 연결한다.
- 실제 의존성이 발견될 때만 탐색 범위를 넓히는 조건을 명시한다.
- 생성·캐시 폴더와 바이너리 에셋 직접 편집 금지 규칙을 유지한다.

## Ultrawork Packet

### Packet 1: 현재 구조의 좁은 인덱싱

- 목표: 기능별 현재 경로 확인
- 수정 위치: 없음
- 완료 조건: `Source/Rogue10m`, `Content/Widget`, `Content/DataAsset`의 1~2단계 구조 확인
- 검증 명령: 경로별 `rg --files`, `Get-ChildItem`
- 롤백 경계: 읽기 전용 확인

### Packet 2: 참조 지도 및 하네스 연결

- 목표: 작업 유형별 첫 탐색 경로와 확장 조건 문서화
- 수정 위치: `Docs/ProjectReferenceMap.md`, `AGENTS.md`, `Docs/HarnessPipeline.md`
- 완료 조건: 새 요청이 지도에서 시작하도록 규칙 연결
- 검증 명령: `rg "ProjectReferenceMap" AGENTS.md Docs`
- 롤백 경계: 문서 파일만 복원

### Packet 3: 기록과 정적 검증

- 목표: Sprint 및 일일 기록 갱신, 생성물 오염 확인
- 수정 위치: `Docs/SprintChangeLog.md`, `DevLog/20260728.txt`, `Feature/doc/`
- 완료 조건: 변경 목적과 검증 결과 기록
- 검증 명령: `Scripts/CheckGeneratedChanges.ps1`, `git diff --check`
- 롤백 경계: 이번 문서 항목만 제거

## 위험과 대응

- 지도가 오래될 수 있으므로 폴더 이동 시 같은 변경에서 갱신한다.
- 지도는 탐색 시작점이며 실제 include, 상속, 호출, 에셋 참조를 최종 근거로 삼는다.
- 교차 기능 변경은 확인된 의존성에 한해 연관 경로로 확장한다.
