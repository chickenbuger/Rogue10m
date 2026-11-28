# 너클 3연계의 카메라와 피격 동작

2026-11-28 KST, UE 5.8, `Sprint#53-1-knuckle-review-combo`. 기준 커밋은 `e370ae3b`다. 현재 SkillReview를 따로 열어 하드웨어 D3D11 1280×720 고정 60Hz로 재생했다.

공격자는 `SKM_Manny_Simple`, 상대는 같은 Manny 스켈레톤의 `SKM_Quinn_Simple`이다. 동작은 `/Game/Rogue10m/Animation/Combat/Boxing/KnuckleReview`의 기존 `AM_KnuckleBoxing_Jab`, `AM_KnuckleBoxing_BodyStraight`, `AM_KnuckleBoxing_Flurry`와 그 권투 시퀀스, 같은 폴더의 `A_KnuckleDefender_Light`, `A_KnuckleDefender_Heavy`, `A_KnuckleDefender_Fall`을 이어 재생한다. 이펙트와 공격 범위는 기존 너클 Data Asset과 저장된 세 개별 스테이션의 Niagara 큐에서 가져온다. [적용 에셋과 입력값](../../Feature/doc/evidence/knuckle-review-combo-20261128/stage.json)

누적 이동은 무대 좌표상 공격 방향인 −X축에서 센티미터로 측정했다. 카메라 전환 순간의 두 메시 기준점은 그대로 이어졌다. 애니메이션의 준비, 접촉과 회복을 마치고 구도를 바꾼다. 마지막 구도에서는 축기, 파편과 지면 방전, 누운 자세를 따로 촬영했다.

각 구도 시작을 0초로 두면 연환권과 붕권의 피격은 0.117초였다. 백열난무는 0.150·0.267·0.383·0.500·0.617·1.517초였다. 붕권 컷은 첫 구도에서 0.850초 후, 백열난무 컷은 1.800초 후였다. 세 구도에서 입력은 프로그램 K 키를 사용했고, 수치 기록은 속도 1.0으로 얻었다. 개별 사진은 재생 중 감속한 다음 찍고 정상 속도로 돌아갔다. [시각과 관절 측정](../../Feature/doc/evidence/knuckle-review-combo-20261128/knuckle-combo-review.json)
