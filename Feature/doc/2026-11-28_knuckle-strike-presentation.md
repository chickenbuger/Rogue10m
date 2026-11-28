# 너클의 준비 동작과 타격 잔광

참고 영상의 21~24초에서 낮은 준비 자세와 빠른 몸통 가속, 짧게 이어지는 청백색 잔광, 접촉 다음에 퍼지는 연무를 확인했다. 2초대에서는 주황빛 섬광이 어두운 주변부와 대비된다. 이 순서와 밝기 대비를 Rogue10m의 연환권·붕권·백열난무에 적용했다. [참고 영상](https://www.youtube.com/watch?v=q01GiYbgPwU&t=21s)

## 움직임

기존 왼잽·오른손 스트레이트 소스의 팔 동작을 바탕으로, 내지르기 전에 골반을 낮추고 팔이 펴질 때 몸통을 앞으로 내보낸다. 붕권의 준비가 가장 깊다. 발의 위치와 방향을 보정하고 몽타주에 기록된 타격 손과 시간을 보존했다. 연환권·붕권·백열난무는 각각 한 번, 한 번, 여섯 번 공격한다. 백열난무의 타격은 0.115초 간격이다.

## 효과

- 앞을 향하는 `SM_KnuckleStormFilaments`는 길쭉하고 불규칙하게 갈라지는 작은 3D 빛줄기다. 발사 순간에 가는 밝은 중심과 그 주변의 작은 잔광이 뻗는다.
- 명중 지점은 따뜻한 금빛 파편과 넓어지며 사라지는 차가운 원호로 표시한다. 실내나 검수 맵에서 주변 표면을 비추는 순간광과 낮은 회청색 연무가 뒤따른다.
- 기존 깊이 검사 발광 재질과 프로젝트 StarterContent의 연기 텍스처를 사용한다. 연무는 수명, 표면 각도, 지형과 만나는 거리에 따라 부드럽게 옅어진다.

## 다시 보기

`ApplyKnuckleStrikePresentation.py`가 권투 시퀀스와 몽타주 접촉 위치를 갱신하고 `SkillReview`의 세 스테이션을 동기화한다. `ROGUE_KNUCKLE_STRIKE_CAPTURE=1`로 `ValidateKnuckleBoxingReview.py`를 실행하면 붕권의 준비·타격·비행·회복과 백열난무 여섯 번째 발사를 기록한다. 실제 3인칭 전투는 `Scripts/VerifyMeleeAnimationVfx.ps1 -KnuckleVolume`로 검증한다.

## 검증

- 저장된 시퀀스의 준비 프레임에서 골반이 이전보다 연환권 6.3cm, 붕권 9.0cm, 백열난무 6.3cm 낮아졌다. 붕권 첫 타격에서는 골반이 앞쪽으로 8.0cm 움직였다. 좌표와 기준 프레임을 별도로 기록했다. [애니메이션 기록](../../DevLog/20261128_KnuckleStrike/AnimationRecord.md) · [이전과 최종 좌표](evidence/knuckle-strike-20261128/motion.json)
- 렌더링 PIE에서 타격 8회, 발사·명중 16개를 확인했다. 타격 시각 차이는 최대 19.1ms, 렌더링 손바닥과 효과 원점 사이 거리는 최대 12.6cm였다. 새 로그 오류와 두 Niagara의 오류·경고는 0건이다. [붕권 타격](../../DevLog/20261128_KnuckleStrike/knuckle-strike.png) · [회차와 촬영 시각](evidence/knuckle-strike-20261128/review-summary.json) · [Niagara 검사](evidence/knuckle-strike-20261128/niagara.json)
- 실제 3인칭 D3D11 720p에서 전투 입력을 자동 재생해 15개 케이스와 53장 캡처를 통과했다. 대상에게 맞은 연환권·붕권·백열난무는 각각 1·1·6회 발사와 피해를 기록했다. 빗나간 붕권은 발사 1회, 피해 0회, 명중 효과 0회였다. 기존 저장 25개가 보존됐다. [전투 로그](evidence/knuckle-strike-20261128/gameplay.txt)
