# 기본 카메라에서 보이는 연환권 금빛 방출

`NS_KnuckleEnergy_JabLaunch`의 `StormStroke`에 연결된 기존 입체 메시 `SM_KnuckleJabDischarge`의 로컬 가로 배율을 1.14→1.62로 높였다. 타격점에서 앞과 낮은 쪽으로 뻗는 방향을 유지하면서 공격자 양옆으로 드러나는 금빛을 넓혔다. [설계](../architect/2026-11-29_knuckle-jab-rear-readability.md) · [참고 장면](https://www.youtube.com/watch?v=AoS3bivvFNQ&t=2s)

StartHub D3D11의 범위 밖 83.3ms 표본에서 공격자 오른쪽의 고정 구역에 잡힌 금빛 분류 픽셀은 2,049→2,675개이고 가로 폭은 82→96px다. 측면 SkillReview 66.7ms에서는 상대 뒤의 금빛 분류 면적이 17,755→20,984px이었다. 첫 명중의 전후 사진에는 셰이더 준비 표시가 나타났다. 그 프레임은 화면 수치 비교에서 제외하고 실패 단서와 해시를 기록했다. [StartHub 기준](evidence/knuckle-jab-rear-readability-20261129/starthub-before.png) · [StartHub 수정](../../DevLog/20261129_KnuckleJabRearReadability/starthub-jab-83ms.png) · [SkillReview 수정](evidence/knuckle-jab-rear-readability-20261129/skillreview-jab-67ms.png)

프로그램 입력으로 StartHub 19건·73장과 SkillReview 18장, 너클 세 기술의 타격·공격 범위 각 8회를 확인했다. 연환권은 22cm 전진 뒤 첫 피해가 116.7ms에 관측됐다. 범위 밖에서는 공중 방출이 재생됐고 피해와 명중 효과가 발생하지 않았다. 저장 후 새 에디터에서 `UpToDate`와 Niagara 경고·오류 0건을 확인했다. [비교와 Unreal 로그 결과](evidence/knuckle-jab-rear-readability-20261129/verification.json) · [동작 기록](../../DevLog/20261129_KnuckleJabRearReadability/AnimationRecord.md)
