# 백열난무 결정타와 실전 낙하

실제 아자토르에게 백열난무 마지막 타격으로 치명 피해를 주면 적의 상체가 충격 방향으로 젖혀지고 바닥에 닿는다. 적이 바라보던 쪽과 타격 방향이 달라도 마지막 피해의 방향을 따르며, 지면이나 뒤쪽 공간이 부족하면 기본 사망 동작을 재생한다. [설계](../architect/2026-11-28_knuckle-finisher-fall.md)

Garret 네이티브 `A_HumanBoss_Hit`의 시작 자세에서 120Hz로 0.80초 파생 클립을 제작했다. 최종 기울기는 95°이며 골반은 53.99cm, 머리는 131.83cm 물러난다. 0.22~0.62초에 왼쪽 허벅지를 45° 내려 발끝을 바닥 쪽으로 돌렸다. 월드에서 정지해 있는 캡슐과 사망 상태는 기존 전투 경로로 처리하고 메시에서 낙하 방향을 적용한다. [에디터 자산 기록](evidence/knuckle-finisher-fall-20261128/bindings.json) · [초기 후보 기록](evidence/knuckle-finisher-fall-20261128/verification-iterations.txt)

`./Scripts/VerifyKnuckleLiveRecoil.ps1 -FinisherFall -Label FreshFinisherFall`은 StartHub에 실제 아자토르를 소환하고 숙련도 13에서 열린 기본 공격 3연계를 실행한다. 백열난무 앞 다섯 타격이 들어간 다음 체력을 1로 두어 기존 여섯 번째 타격에 쓰러지게 한다. 같은 입력으로 비치명 피격을 비교할 때는 `-FinisherFall`을 생략한다.

## 검증

- StartHub의 고정 60Hz 720p에서 정면과 직각 두 방향으로 실제 백열난무를 명중시켰다. 치명 피해 프레임의 머리 위치 차이는 0.15cm와 0.14cm였다. 0.40초 표본에서 머리는 각각 피해 방향으로 109.62cm와 97.09cm 밀렸다. 적의 액터·캡슐 위치와 방향은 유지됐고, 사망 처리에서 충돌과 움직임이 해제됐다. [명중과 사망 기록](evidence/knuckle-finisher-fall-20261128/results.txt) · [프레임별 자세](evidence/knuckle-finisher-fall-20261128/fall-frames.csv)
- 0.70초부터 두 발 끝은 바닥 위 19.11cm·14.76cm였다. 설정 수명은 0.98초이고 두 사례 모두 60Hz의 0.9833초 프레임에서 만료됐다. 첫 후보에서 높게 남은 왼발과 직각 명중의 한 프레임 자세 변화는 검증 과정에서 수정했다. [정면 착지](../../DevLog/20261128_KnuckleFinisherFall/azathor-frontal.png) · [직각 착지](evidence/knuckle-finisher-fall-20261128/azathor-finisher-orthogonal.png) · [초기 착지 후보](evidence/knuckle-finisher-fall-20261128/settle-left-leg-before.png)
- 연환권 일반 처치와 벽 뒤가 막힌 백열난무 마지막 처치는 기본 사망 몽타주를 재생해 1.15초에 만료됐다. 비치명 연계의 1·1·6회 피해 및 반동, 빗나감, 보스 첫 피해 60프레임과 회복 143프레임도 통과했다. 별도 런 승리 검증은 결과·보상·저장 78건과 재개 17건을 통과했다. [타격 프레임](evidence/knuckle-finisher-fall-20261128/combo-frames.csv) · [회귀 결과](evidence/knuckle-finisher-fall-20261128/regression.txt) · [애니메이션 기록](../../DevLog/20261128_KnuckleFinisherFall/AnimationRecord.md)

렌더는 임시 평지에서 프로그램 입력으로 얻었다. 실제 필드 지형 전체와 멀티플레이는 후속 검증 범위다.
