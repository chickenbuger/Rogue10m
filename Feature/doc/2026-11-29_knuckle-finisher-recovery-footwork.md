# 백열난무 마지막 타격 뒤의 발 교대

마지막 주먹을 거두는 동안, 앞발을 디딘 자세에서 뒷발이 먼저 안으로 들어온다. 뒷발이 닿은 뒤 앞발을 거두면서 가드 간격을 되찾는다. 참고 영상 7초 후반에 남는 낮은 자세를 기존 Manny 복싱 동작으로 이어가는 보정이다. 발을 교대하는 순서는 이전 시퀀스의 움직임과 실제 발판 검증을 바탕으로 정했다. [참고 영상](https://www.youtube.com/watch?v=AoS3bivvFNQ&t=7s) · [설계](../architect/2026-11-29_knuckle-finisher-recovery-footwork.md)

## 제작

- 기존 `A_KnuckleBoxing_Flurry`의 120Hz RAW 키 242~282에서 양쪽 다리와 발의 IK 기준을 조정했다. 241번과 283번은 기존 끝점으로 삼았고, 262번에서 뒷발 지지로 교대한다. 발볼을 고정하고 발목과 무릎을 푸는 기존 Manny 솔버와 원본 골반 궤적을 사용했다.
- 여섯 접촉, 마지막 접촉 후 100ms와 양쪽 경계의 손·발볼에서 원본 대비 최대 위치 차이는 0.00004cm였다. 에디터에서 저장한 키를 새 세션에서 다시 읽었고, 체중 이동부터 이번 회복까지의 지문을 확인했다.

## 실제 렌더

- 60Hz SkillReview에서 마지막 피격 후 167~200ms, 앞발의 첫 표본 대비 최대 수평 이동은 9.36cm에서 0.004cm로 줄었다. 같은 카메라와 발판에서 액터, 메시 및 루트 이동을 대조했다. 최종 뒷발 볼의 높이는 약 167ms에서 10.87cm, 앞발 볼은 약 317ms에서 7.85cm로 정점을 찍었다. 수치는 실제 접촉 압력이 아닌 발판 대비 본 위치를 나타낸다. [이전 184ms](evidence/knuckle-finisher-recovery-footwork-20261129/baseline-side-184ms.png) · [최종 184ms](../../DevLog/20261129_KnuckleFinisherRecoveryFootwork/recovery-support.png)
- 약 252ms에 뒷발의 볼과 보정 뒤꿈치가 발판 위 약 1.58cm 높이에서 안정됐고, 336ms에는 앞발 밑창과 바닥 사이가 보인다. 약 387ms 화면에서는 양발이 가드의 낮은 높이로 돌아왔다. 286ms 화면에서는 파편이 앞발을 일부 가린다. [뒷발 지지 252ms](evidence/knuckle-finisher-recovery-footwork-20261129/rear-replant-252ms.png) · [앞발 회수 336ms](evidence/knuckle-finisher-recovery-footwork-20261129/lead-swing-336ms.png)

## 전투 확인

기본 SkillReview 18장, 낮은 측면 후보 9장과 연속 표본 18개, StartHub 프로그램 입력 18건과 69장, 전투 기하 자동화 3건을 검증했다. 165×88cm 공격 범위, 여섯 피해 시각, 명중과 빗나감의 방출을 확인했다. StartHub 마지막 피해의 오른손 위치 차이는 0.001cm였다. 최종 에디터·게임 세션의 새 로그 오류는 0건이었다. [준비](evidence/knuckle-finisher-recovery-footwork-20261129/review-ready.png) · [방출 50ms](evidence/knuckle-finisher-recovery-footwork-20261129/review-release-50ms.png) · [재현과 실측](evidence/knuckle-finisher-recovery-footwork-20261129/verification.json)
