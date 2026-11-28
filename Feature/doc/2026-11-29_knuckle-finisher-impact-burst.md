# 백열난무 마지막 명중의 백금 섬광과 지면 연무

백열난무 여섯 번째 타격이 명중하면 짧은 백금색 섬광이 크게 퍼진다. 낮게 이어지는 세 갈래 연무는 바깥으로 밀려나며 기존 전방 고리와 청백색 줄기, 금빛 지면 방전 사이에 깊이를 더한다. [참고 영상](https://www.youtube.com/watch?v=AoS3bivvFNQ&t=7s) · [설계](../architect/2026-11-29_knuckle-finisher-impact-burst.md)

## 제작과 연결

- 기존 붕권 명중 시스템에서 `NS_KnuckleEnergy_FlurryFinisherImpact`를 파생했다. 첫 렌더에서는 기존 섬광을 확대하자 흰 중심부가 뻗는 손과 상대 허리를 덮었다. `SM_KnuckleFlurryFinisherFlash`는 기존 섬광의 광선을 활용해 중심 폭을 줄이고, 짧은 발광을 타격 방향으로 길게 펼친다.
- `M_KnuckleStrikeHaze`를 쓰는 구형 입자의 시작을 세 번으로 나누고 발 주변에서 겹치던 입자를 줄였다. 먼지가 19·37·52ms부터 낮게 바깥으로 움직인다. 프로젝트의 섬광과 연무 재질, 기존 리뷰 맵을 사용했다.
- 공격 데이터의 선택적 `FinalImpactEffect`는 정해진 마지막 펄스에서 피해가 확정됐을 때 적용된다. SkillReview의 `Impact06`은 같은 데이터에서 효과를 선택한다. 앞 다섯 타격, 기존 축기와 발사, 뒤따르는 피격과 지면 반응도 같은 전투 경로로 검증했다.

## SkillReview 검증

- 언리얼의 메시 제작에서 정점 558개와 삼각형 1,072개를 확인했다. 섬광은 기존 발광 재질을 쓰며 Niagara 스택의 오류와 경고는 각각 0건이다.
- 기존과 같은 60Hz·720p·FOV 48에서 마지막 피격 약 17ms에는 섬광이 타격 방향으로 뻗는다. 50ms에는 금빛 고리와 청백색 줄기가 보이고, 약 101ms에는 낮은 연무 사이로 지면 방전과 파편이 드러난다. 201ms에는 지면 효과와 회복 자세가 보인다. 최종 렌더에서도 17ms 섬광의 중심은 밝게 포화되어 접촉 부위를 잠깐 가린다. [수정 전 명중](evidence/knuckle-finisher-impact-burst-20261129/review-before-onset.png) · [수정 후 명중](../../DevLog/20261129_KnuckleFinisherImpactBurst/finisher-impact-burst.png) · [50ms](evidence/knuckle-finisher-impact-burst-20261129/review-contact-50ms.png) · [101ms 연무](evidence/knuckle-finisher-impact-burst-20261129/review-ground-haze-101ms.png) · [201ms 회복](evidence/knuckle-finisher-impact-burst-20261129/review-recovery-201ms.png)
- 프로그램 입력 `K`와 `G`로 촬영한 15장, 피격·판정 강조 각 8회, 165×88cm를 확인했다. 백열난무의 1~5타는 공용 시스템, 6타는 전용 시스템을 재생했다.
- 17ms의 동일한 접촉 영역에서 지정 RGB 문턱 이상의 픽셀 수가 2,011개에서 6,545개로 증가했다. 이 집계에는 섬광 외에도 캐릭터, 배경과 다른 이펙트가 포함된다.

## StartHub 검증

- 기본 3인칭에서 프로그램 입력 18건과 720p 이미지 67장, 기존 저장 30개 보존을 확인했다. 명중에서 공용 명중 효과 5회와 전용 효과 1회를 기록했다. 최종 발사 시계 50ms에 전용 명중 시스템도 활성 상태였다. 실전 화면에서는 두 캐릭터가 닿는 부위 옆에 백금색 광선이 보인다. [명중](evidence/knuckle-finisher-impact-burst-20261129/live-hit-50ms.png)
- 판정 밖에서는 일반 발사 5회와 마지막 전방 방출 1회가 보였다. 피해·명중 이펙트·지면 방전은 각각 0회였다. 기존 여섯 피해 시각은 그대로였으며 마지막 피해는 수락 후 1.483333초다. [빗나감](evidence/knuckle-finisher-impact-burst-20261129/live-miss-50ms.png)
- UE 5.8 Editor 빌드와 `Rogue10m.Combat.MeleeVfx` 지오메트리 3건을 통과했다. 에디터와 게임에 기록된 신규 오류는 0건이다. [최종 검증 기록](evidence/knuckle-finisher-impact-burst-20261129/verification.json)
