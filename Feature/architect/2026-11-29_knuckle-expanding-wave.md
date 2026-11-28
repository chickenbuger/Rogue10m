# 백열난무 마지막 권격의 넓어지는 입체 파동

참고 영상의 마지막 권격에서 파동은 캐릭터 앞 여러 높이를 덮고 바깥쪽이 빠르게 커진다. S79에서는 입체 원호와 조명이 전진하지만 밝은 청백색 면은 중앙에 몰린다. 기존 전방 Niagara의 곡면을 중심에서 옆과 위로 넓혀, 조명 변화만으로는 만들 수 없는 넓은 실루엣을 구현한다. [참고 영상](https://www.youtube.com/watch?v=AoS3bivvFNQ&t=7s) · [비교 기준](../doc/2026-11-29_knuckle-finisher-light.md)

| 작업 | 완료 조건과 검증 | 되돌릴 경계 |
| --- | --- | --- |
| 청백색 곡면 확장 | 기존 발광 재질과 압력 곡면 메시를 활용한다. 50ms와 101ms에 측면과 뒤에서 넓어진 단면을 확인한다. 청백색 바깥 곡면을 먼저 앞으로 보내 금빛 원호까지 이어지게 한다. 기존 발사 기준 위치, 스폰·수명, 진행 방향과 곡면의 위치를 각각 대조한다. | 마지막 전방 Niagara의 PressureWake 및 ReleaseCore |
| 원호와 끝부분 | 기존 금빛 원호와 가지가 늘어난 푸른 곡면을 감싸도록 바깥쪽을 넓힌다. 같은 초점·조명에서 별도 면이 보이고 상대 자세와 공격 범위를 읽을 수 있는지 확인한다. | JadeCurrent, TravelingFrontOuter, DistalFilaments |
| 실전 회귀 | SkillReview 60Hz 캡처와 연속 영상, K 취소와 G 범위, StartHub 명중·빗나감과 지오메트리 자동화를 통과한다. 실제 마지막 권격의 위치와 165×88cm 범위를 대조한다. | 검증 산출물 |

프로젝트에 이미 적용된 자산 `NS_KnuckleEnergy_FlurryFinisherLaunch`, `SM_KnuckleFlurryPressureWake`, `SM_KnuckleFlurryTravelingFront`, `SM_KnuckleFlurryDistalFilaments`와 `M_KnuckleEnergyVolume`을 사용한다. 이 버전에서 새 Fab 자산을 반입할 필요는 없다. 전용 Niagara의 각 레이어에 필요한 축의 크기와 색을 적용하고, 손 근처 중심과 지면 연무는 기존 이펙트와 이어지게 한다.
