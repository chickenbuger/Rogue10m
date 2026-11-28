# 연환권과 붕권의 발 디딤과 기운

영상의 초반 두 공격을 연환권과 붕권에 대응시켰다. 연환권은 2.103초에 보이는 낮고 넓은 금빛 흐름을, 붕권은 3.372초의 위로 치는 청백색 가지와 3.740~4.206초의 연무와 밝은 명중 중심을 기준으로 편집했다. 두 기술이 각각의 발사·명중 Niagara를 사용하도록 Data Asset과 SkillReview를 저장했다. [참고 영상](https://www.youtube.com/watch?v=AoS3bivvFNQ&t=1s)

연환권은 오른발 앞꿈치를 지지점으로 삼고 왼발을 전방 12cm, 옆으로 4cm 디딘다. 붕권은 양쪽 앞꿈치를 지지하고 오른쪽 뒤꿈치가 회전하며 기존 몸통 전진을 받친다. 기존 Manny 권투 원본으로 두 시퀀스를 120fps로 베이크했다. 캡슐이 이동하는 방식과 몽타주 및 판정 시각은 유지한다. [설계](../architect/2026-11-28_knuckle-opening-strikes.md)

저장한 시퀀스의 준비부터 접촉까지 연환권의 오른발 앞꿈치 가로 이동이 38.18cm에서 측정 오차 이내로 줄었다. 붕권은 왼발 24.91cm, 오른발 38.00cm에서 각각 측정 오차 이내로 줄었다. 양쪽 앞꿈치의 접촉 높이는 각 준비 높이와 일치했고, 두 기술의 접촉 손목 위치는 0.001cm 이내로 일치했다. [동작 기록](evidence/knuckle-opening-strikes-20261128/motion.json)

## 검증

- 발사·명중 Niagara 사본 4개와 기존 백열난무 쌍을 읽어 컴파일 오류·경고 0건을 확인했다. 새 에디터에서 저장된 SkillReview를 열어 타격 8회, 발사·명중 신호 16개 및 세 기술의 165×88cm 경계를 확인했다. [Niagara 설정](evidence/knuckle-opening-strikes-20261128/niagara.json) · [리뷰 검증](evidence/knuckle-opening-strikes-20261128/review-summary.json)
- 기술별 같은 카메라에서 준비, 첫 섬광, 방전을 촬영했다. 연환권은 접촉 74.3ms 뒤 금빛 방전과 낮은 먼지 층이 보였고, 붕권은 61.8ms 뒤 위로 뻗는 청백색과 발밑 연무가 보였다. [연환권 방전](../../DevLog/20261128_KnuckleOpeningStrikes/knuckle-opening-strikes.png) · [붕권 방전](evidence/knuckle-opening-strikes-20261128/review-cross-airborne.png)
- StartHub에서 60Hz 프로그램 입력으로 3인칭 전투 15건을 통과하고 720p 화면 53장을 수집했다. 연환권과 붕권의 첫 피해는 둘 다 입력 수락 후 0.116667초였고 백열난무의 여섯 피해 시각도 직전과 같았다. 붕권이 빗나갈 때에는 발사 효과와 판정 범위가 보였다. 제작·리뷰·전투 검증 로그에서 오류가 없었으며 기존 저장 45개를 보존했다. [전투 결과](evidence/knuckle-opening-strikes-20261128/gameplay.txt) · [피해 시각](evidence/knuckle-opening-strikes-20261128/gameplay-timing.json)

참고 영상과는 공격자가 이동하는 거리, 카메라 구도, 연무가 분리되어 퍼지는 모양에 차이가 있다.
