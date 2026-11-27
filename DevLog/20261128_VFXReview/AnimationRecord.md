# VFX 검수 맵 애니메이션 재생 기록

2026-11-28 한국 시간, `Sprint#33-1-vfx-review`의 독립 작업 사본에서 확인했다. 기존 `AM_Knuckle_Jab`, `AM_GreatSword_Primary01`, `AM_Staff_Primary01` 몽타주와 같은 스켈레톤의 기존 메시를 사용했다. 공격 Data Asset에서 읽은 설계 지연은 각각 0.112초, 0.491초, 0초이다. 몽타주·메시·이펙트 패키지 경로는 검수 목록에 남겼다. [스테이션 목록](../../Feature/doc/evidence/vfx-review-20261128/stations.json)

프로그램으로 시작한 D3D12 PIE에서 세 몽타주의 두 주기별 위치 변화를 관측했다. 전시용 Niagara 발동 로그와 실제 프레임을 확인했으며, 손·무기 궤적, 실제 판정 및 물리 입력은 이번 검수에 포함하지 않았다. [측정 기록](../../Feature/doc/evidence/vfx-review-20261128/rendered-pie.json)
