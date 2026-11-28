# 백열난무 마지막 방출 뒤의 낮은 연무

마지막 권격의 큰 기운이 걷힌 뒤 금빛 가지 양옆에 넓고 낮은 회갈색 연무가 남도록 조정했다. 참고 영상에서 방출 뒤 잠시 남는 먼지와 금빛 방전의 겹침을 기준으로 삼았다. [참고 영상](https://www.youtube.com/watch?v=AoS3bivvFNQ&t=8s) · [설계](../architect/2026-11-29_knuckle-finisher-dust-wake.md)

기존 명중 전용 `NS_KnuckleEnergy_FlurryGroundHaze`에서 구형 메시의 좌우 반경 상한은 지점 배율 적용 전 57.9→90.0cm로 늘었고, 수직 반경 상한은 21.2→18.9cm로 줄었다. 먼지 색을 따뜻한 회갈색으로 조정하고 생성 알파를 낮췄다. 입자 세 개와 지점 다섯 개, 490~560ms의 수명을 사용한다. 메시 반경과 가능한 최대 전진 이동을 합한 전방 상한은 49.7cm로 기존 지점의 52cm 예산 안에 든다.

첫 후보는 202ms의 낮은 연무가 작게 나뉘어 보였다. 두 번째 후보는 좌우 폭을 늘리고 밀도를 다시 맞췄다. 같은 720p 화면에서 기존 버전 대비 따뜻하고 약간 어두워진 가까운 쪽을 11px 타일로 측정했다. 첫 후보에서 최종 후보로 바꾼 뒤 가장 넓게 이어지는 구간의 타일 수는 202ms에 2→5개, 352ms에 6→13개였다. 519ms에는 얕은 연무가 남고 853ms에는 연무가 정리됐다. 파편 뒤 먼 쪽 연무는 은은하게 보인다. [기준 352ms](evidence/knuckle-finisher-dust-wake-20261129/s90-aftermath-352ms.png) · [최종 352ms](../../DevLog/20261129_KnuckleFinisherDustWake/dust-wake.png) · [519ms](evidence/knuckle-finisher-dust-wake-20261129/fade-519ms.png) · [화면 비교 기준](evidence/knuckle-finisher-dust-wake-20261129/warm-bank-comparison.json)

별도 에디터에 다시 불러온 Niagara는 UpToDate였고 스택 오류와 경고는 0건이었다. 60Hz SkillReview의 18개 짝에서 카메라와 권투 자세, 타격·범위 각 8회, 조명, 지면 방전과 기존 청백색 방출의 시점을 대조했다. [저작과 일반 리뷰 검증](evidence/knuckle-finisher-dust-wake-20261129/dust-wake-verification.json)

SkillReview 60fps 연속 403프레임에서 다섯 연무 지점과 165×88cm 판정을 확인했다. 첫 연무는 마지막 명중 뒤 약 83ms에 시작했고 약 733ms에 모두 정리됐다. StartHub 18건·69장과 단차·틈을 포함한 전투 지오메트리 3건을 통과했다. 여섯 피해 시각이 기준과 일치했고 범위 밖 피해와 지면 연무는 0회였다. Unreal 저작·렌더·전투 세션의 새 로그 오류는 0건이었다. [60fps 영상](evidence/knuckle-finisher-dust-wake-20261129/skill-review-knuckle-s91-dust-wake.mp4) · [영상 검증](evidence/knuckle-finisher-dust-wake-20261129/video-verification.json) · [실전 검증](evidence/knuckle-finisher-dust-wake-20261129/combat-regression.json)
