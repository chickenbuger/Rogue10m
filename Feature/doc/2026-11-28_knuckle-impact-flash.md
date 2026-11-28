# 너클 타격점 섬광과 방전

명중 지점에 부피가 있는 짧은 금백색 섬광을 추가했다. 닫힌 중심 둘레에 길이가 다른 광선 10개를 두고, 정면에서 중심이 밝게 보이며 가장자리에서 투명해지는 가산 재질을 사용한다. 발광은 입자가 나이를 먹으며 줄어든다. 한 입자에 연결된 접촉 광원은 섬광과 함께 끝난다. [설계](../architect/2026-11-28_knuckle-impact-flash.md)

명중 섬광의 수명은 43~52ms다. 큰 청백색 발사 가지는 발사 신호 34ms 뒤에 나타나며, 작은 발사 입자는 10ms에 시작해 빗나간 장면에서도 발사 진행 방향을 보여준다. 금빛 원호와 불티가 이어서 퍼지고 기존 연무가 남는다. 백열난무의 여섯 타격과 차지, 네이티브 판정 경계는 같은 데이터로 재생한다. [참고 영상](https://www.youtube.com/watch?v=AoS3bivvFNQ)

## 검증

- 두 Niagara 시스템의 설정을 다시 읽고 컴파일 오류·경고 0건을 확인했다. 새로운 섬광 메시의 1,072개 삼각형과 재질 연결을 검증했다. [설정 기록](evidence/knuckle-impact-flash-20261128/niagara.json)
- SkillReview에서 타격 8회, 발사·명중 신호 16개, 전방 165cm와 가로 88cm의 판정 범위를 확인했다. 같은 카메라에서 이전 명중 후 13.8ms와 이번 11.1ms의 중심 밝은 흰색·금색 픽셀은 705개에서 1,067개로 늘었다. 이번 62.8ms에는 청백색 가지가 보였고 119.3ms에는 금빛과 지면 흔적이 남았다. [첫 섬광](../../DevLog/20261128_KnuckleImpactFlash/knuckle-impact-flash.png) · [중간 방전](evidence/knuckle-impact-flash-20261128/review-impact-060.png) · [잔광](evidence/knuckle-impact-flash-20261128/review-impact-120.png)
- 실제 3인칭 자동 입력 15건과 720p 캡처 53장을 검증했다. 백열난무의 여섯 피해 시각이 직전 버전과 모두 일치했다. 빗나간 붕권에서 발사만 관측했고, 기존 저장 43개를 보존했다. 에셋 제작·리뷰 맵·실전 로그의 오류는 0건이다. 프로젝트 C++는 직전 검증 빌드를 사용했다. [피해 시각 비교](evidence/knuckle-impact-flash-20261128/gameplay-timing.json) · [실전 검증](evidence/knuckle-impact-flash-20261128/gameplay.txt)

섬광은 참고 영상보다 중심이 단단하게 맺히는 형태이며, 주변에 퍼지는 빛과 카메라 구도에도 차이가 있다.
