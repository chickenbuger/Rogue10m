# 옥빛 장력과 금빛 명중 파편

연환권·붕권·백열난무의 기운에 무협풍을 적용했다. 앞쪽으로 휘는 옥빛 기류 두 줄기가 손에서 나가고, 실제로 맞은 위치에서는 깨진 원호와 금빛 파편이 퍼진다. 붕권의 기류가 가장 크다. 백열난무는 한 타의 크기를 줄여 왼손과 오른손의 연속 방출을 읽을 수 있게 했다.

## 에셋과 재생

- `SM_KnuckleWuxiaCurrent`는 길이 115cm의 비대칭 기류 메시다. `SM_KnuckleWuxiaSeal`은 폭 약 106cm의 열린 원호 두 조각으로 구성한다. 두 에셋은 닫힌 표면과 표면 법선을 사용한다.
- `NS_KnuckleEnergy_Launch`의 기존 금빛 기운과 `JadeCurrent`를 타격 손에서 함께 발사한다. `NS_KnuckleEnergy_Impact`는 대상의 충돌 표면에 `JadeSeal`과 금빛 방출기를 재생한다. 두 시스템은 기존 깊이 검사 재질 `M_KnuckleEnergyVolume`를 사용한다.
- 발사 스케일은 연환권 0.92, 붕권 1.18, 백열난무 0.82다. 명중 스케일은 0.72, 1.00, 0.69다. 1인칭 발사 배율은 0.24로 조정하고 1인칭 명중 스케일을 0.14로 제한했다.
- 기존 권투 클립의 재생 타이밍에서 발사한다. 백열난무는 실시간 타격 간격 0.115초로 여섯 번 번갈아 친다. 기존 피해 판정과 입력을 사용한다. [권투 애니메이션 기록](../../DevLog/20261128_KnuckleBoxing/AnimationRecord.md)

## 검수 방법

`SkillReview`의 입구에서 세 기술을 나란히 볼 수 있다. `ApplyKnuckleEnergyReview.py`로 현재 기술과 맵을 동기화한다. 렌더링 검증에서 `ROGUE_KNUCKLE_WUXIA_CAPTURE=1`을 지정하면 `ValidateKnuckleBoxingReview.py`가 붕권의 네 단계에 백열난무 여섯 번째 타격을 추가로 기록한다. 실제 3인칭 전투는 `Scripts/VerifyMeleeAnimationVfx.ps1 -KnuckleVolume`로 확인한다.

## 결과

- `JadeCurrent`는 전방으로 초속 420cm로 움직인다. `JadeSeal`은 닿은 표면 앞에서 옆·위 방향으로 0.36배에서 1.12배까지 커지며 사라진다. 기존 깊이 검사 재질을 썼고, 두 Niagara의 컴파일과 스택 검사는 오류·경고 0건이다.
- SkillReview에서 8타에 연결된 발사·명중 16개와 붕권의 준비·접촉·비행·회복, 백열난무의 여섯 번째 발사를 확인했다. 발동 시각 차이의 최댓값은 28.8ms였다. 첫 재생은 에디터 창이 최소화된 상태에서 초당 3프레임으로 제한되어 시간 검사를 마치지 못했다. 창을 복원한 최종 세션에서 새 로그 오류는 발생하지 않았다.
- 실제 720p D3D11 3인칭 전투 15개 케이스와 이미지 53장을 통과했다. 너클의 세 기술은 1·1·6회 발사했다. 빗나간 붕권은 발사 1회, 피해 0회, 명중 효과 0회였다. 기존 세이브 23개가 보존됐다. 1인칭은 크기와 시간 설정을 확인했다.

[붕권 장력](../../DevLog/20261128_KnuckleWuxia/knuckle-wuxia-airborne.png) · [백열난무 여섯 번째 타격](evidence/knuckle-wuxia-20261128/review-flurry.png) · [실제 전투 검증](evidence/knuckle-wuxia-20261128/gameplay.txt) · [Niagara 검사](evidence/knuckle-wuxia-20261128/niagara.json)
