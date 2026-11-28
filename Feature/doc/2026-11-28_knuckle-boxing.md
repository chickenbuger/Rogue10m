# 너클 기본 연계에 권투 모션 적용

`SkillReview` 입구의 **연환권**, **붕권**, **백열난무**와 게임의 실제 공격 Data Asset 세 개가 같은 권투 파생 몽타주를 사용한다. 연환권은 왼잽, 붕권은 오른손 스트레이트, 백열난무는 좌우를 번갈아 쓰는 6연타다.

원본은 프로젝트의 Boxing 근접전 리타깃에서 파생된 `A_BoxingLeftJab_Appearance`, `A_BoxingRightJab_Appearance`다. 두 원본의 가드와 살짝 돌아오는 어깨·팔 동작을 사용했다. 120fps로 재표본화해 첫 타격 시점에 맞췄고, 반복 구간은 한 손이 회수되는 동안 다른 손이 나가도록 배치했다. 새로운 Manny 호환 시퀀스와 몽타주는 `Rogue10m/Animation/Combat/Boxing/KnuckleReview`에 있다.

기본 속도에서 첫 타격은 약 0.112초·0.114초·0.145초다. 백열난무의 타격 간격은 0.075초에서 0.115초로 조정했다. 세 공격의 타수, 피해 속성, 사거리, 입력과 연계 창을 보존했다.

시전 시 파란 고리를 재생하던 Niagara와 그 레거시 참조를 제거했다. 기존 Brawler 효과에 남아 있던 넓은 입자 무리는 `NS_Monster_IronShell`에서 파생한 `NS_KnuckleBoxing_Impact`로 정리했다. 이 시스템은 5개 입자를 한 번만 방출하며, 입자 수명은 0.085~0.105초다. 실제 전투에서는 피해가 적용된 대상의 접촉 위치에서 재생한다. SkillReview에서는 각 타격 시점의 손 위치를 샘플링해 배치하므로 손이 회수되면서 효과가 함께 끌려가지 않는다.

## 재현

`ApplyKnuckleBoxingReview.py`로 세 공격과 SkillReview를 적용한다. `ValidateKnuckleBoxingReview.py`는 저장된 맵을 열어 8회 타격 시간과 좌표를 대조하고 준비·접촉·회복을 캡처한다. `VerifyMeleeAnimationVfx.ps1 -LogicOnly`는 별도 저장 프로필로 실제 전투 흐름을 검증한다.

## 검증

- UE 5.8 Development Editor 빌드 및 저장본 재로드를 완료했다. SkillReview의 세 스테이션에서 타격 8개의 효과 시작과 손 위치를 두 번 이상 반복 검사했다. 예상 발동 시각과의 차이는 최대 18.2ms였고, 재생 중 효과 중심과 손바닥 사이 거리는 최대 14.4cm였다. 붕권을 1280×720에서 촬영해 타격 손에 나타난 섬광이 회복 구간에서 사라지는 것을 확인했다.
- 별도 프로필로 실제 전투 입력을 자동 재생한 D3D11 720p 검증에서 14개 케이스와 이미지 46장이 통과했다. 연환권·붕권·백열난무의 피해 적용은 각각 1·1·6회였다. 해당 실행에서 오류가 없었고 기존 저장 17개를 보존했다.
- 첫 논리 검증에서 백열난무의 회복 판정에 궤적 표본이 2개 남았다. 가드 복귀를 재편집한 후 해당 검사도 통과했다. 기존 명중 효과는 회복 시점에도 넓게 보였고, 최종 Niagara 파생본은 0.16초 동안 한 번만 방출하도록 구성했다. 재사용 Niagara 컴포넌트가 활성으로 표기된 회복 시점은 프레임 이미지로 확인했다.

[스킬 데이터 연결](evidence/knuckle-boxing-20261128/bindings.json) · [검수 맵 타격 기록](evidence/knuckle-boxing-20261128/review-summary.json) · [Niagara 검증](evidence/knuckle-boxing-20261128/niagara.json) · [실제 전투 검증](evidence/knuckle-boxing-20261128/gameplay.txt) · [붕권 접촉 화면](../../DevLog/20261128_KnuckleBoxing/knuckle-straight.png)
