# 연환권과 붕권의 지면 먼지

연환권은 금빛 방전 아래 앞뒤로 흙먼지가 순서대로 퍼진다. 붕권은 청백색 방전과 발밑 원호 사이로 지면이 드러나며, 양쪽과 뒤쪽의 회색 먼지가 벌어진다. 현재 프로젝트의 연무 재질과 구형 Niagara 메시를 다시 배치했다. [설계](../architect/2026-11-28_knuckle-impact-dust.md)

세 층은 연환권이 타격 후 26·43·60ms, 붕권이 33·47·63ms에 시작한다. 각 층은 3~4개 메시 입자로 구성된다. 입자가 바깥으로 나가면서 가로로 빠르게 커지고, 높이는 조금만 자라며 3인칭 명중 효과 종료 전 최대 219ms에 사라진다.

처음에는 한 층당 입자 하나로 겹침을 줄였다. 붕권의 넓은 연무는 없어졌지만 밝은 발판에서 새 먼지가 약했다. 층별 밀도와 높이를 보강한 두 번째 후보에서도 먼지가 희미하게 남았다. 크기 모듈의 `Initial Mesh Scale`은 `Particles.Initial.Scale`에 연결되어 있었다. 시작 크기를 `(1, 1, 1)`로 지정한 뒤 같은 구도의 새 PIE에서 흙빛과 회색 먼지가 뚜렷하게 보였다. [첫 시도](evidence/knuckle-impact-dust-20261128/cross-dust-density-first.png) · [Niagara 판독](evidence/knuckle-impact-dust-20261128/niagara.json)

## 검증

- UE 5.8 Editor를 빌드했다. 연환권과 붕권의 명중 Niagara를 컴파일하고 오류·경고가 없음을 확인했다. 별도 에디터에서 저장된 SkillReview를 열어 스테이션 3개, 타격 8회, 발사·명중 신호 각 8회를 확인했다.
- 같은 카메라에서 타격 직전과 이후를 비교했다. 연환권은 타격 후 79.90ms와 142.18ms, 붕권은 80.61ms와 139.75ms에 캡처를 요청했다. [연환권](evidence/knuckle-impact-dust-20261128/jab-dust.png) · [이전 붕권](evidence/knuckle-impact-dust-20261128/cross-before.png) · [새 붕권](../../DevLog/20261128_KnuckleImpactDust/knuckle-impact-dust.png) · [붕권 후속](evidence/knuckle-impact-dust-20261128/cross-later.png)
- 붕권 타격 약 80ms 뒤에 바닥의 가장 큰 밝은 중성색 변화 영역이 14,169px에서 131px로 줄었다. 새 화면에서는 회색 먼지 덩어리가 바닥 주변에 보였다. 집계는 먼지 외에도 반사광과 그림자, 캐릭터 움직임을 포함한다. [픽셀 비교](evidence/knuckle-impact-dust-20261128/pixel-comparison.json)
- StartHub의 3인칭 프로그램 입력으로 15개 전투와 720p 캡처 53장을 확인했다. 두 기술의 첫 피해는 각각 0.116667초였으며, 백열난무의 여섯 피해 시각도 직전 검증과 일치했다. 붕권을 빗맞히면 방전과 판정 경계가 표시됐다. 에셋 저작과 PIE, 3인칭 전투 검증의 출력 로그 오류는 0건이었다. [전투 기록](evidence/knuckle-impact-dust-20261128/gameplay.txt) · [피해 시각](evidence/knuckle-impact-dust-20261128/gameplay-timing.json) · [실전 붕권](evidence/knuckle-impact-dust-20261128/game-cross-flight.png)

참고 영상과는 공격자의 이동 거리와 카메라 구도, 지면 파편의 양에 차이가 있다. 지면 먼지의 위치는 평지 검증에서 확인했다. [참고 영상](https://www.youtube.com/watch?v=AoS3bivvFNQ&t=3s)
