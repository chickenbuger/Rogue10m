# 너클 발사와 명중 VFX 가독성 강화

직전 SkillReview 측면에서는 발사 잔광의 길이를 읽을 수 있지만, 후방의 실제 전투 카메라에서는 화면상 폭이 작다. 새 참고 영상의 2초대 연타와 7~8초대 방출에서 청백색의 짧은 중심광, 금빛 호와 방사형 불티, 낮게 퍼지는 분진을 확인했다. 너클의 발사 단면과 명중의 대비를 이 방향으로 조정한다. [참고 영상](https://www.youtube.com/watch?v=AoS3bivvFNQ&t=2s)

| 작업 | 변경 위치 | 확인 | 복구 범위 |
| --- | --- | --- | --- |
| 에셋 조정 | `NS_KnuckleEnergy_Launch`, `NS_KnuckleEnergy_Impact` | 입체 메시 단면, 초기 명중 원호, 섬광과 파편 강도를 조정한다. 두 시스템의 컴파일과 스택을 확인한다. | 해당 Niagara 에셋 둘 |
| 비교 | SkillReview와 3인칭 기존 전투 검증 | 동일 카메라에서 붕권 명중 및 빗나감과 백열난무의 여섯 번째 발사를 확인한다. | 기존 검증 스크립트의 임시 촬영 기록 |

기존 프로젝트의 `SM_KnuckleStormFilaments`, `SM_KnuckleWuxiaCurrent`, `SM_KnuckleWuxiaSeal`, `SM_KnuckleEnergyWisp`, `M_KnuckleEnergyVolume`과 엔진의 기본 구체에 의존한다. 기존 맵과 공격 데이터가 참조하는 두 Niagara를 수정한다. 타격 판정과 시간을 데이터 그대로 검증한다.
