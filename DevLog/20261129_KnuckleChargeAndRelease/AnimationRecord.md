# 백열난무 축기와 방출 검증

2026-11-29 독립 Unreal 5.8 사본의 `Sprint#76-1-knuckle-charge-and-release`에서 SkillReview와 StartHub를 프로그램 입력으로 실행했다. 기존 박싱 몽타주 `/Game/Rogue10m/Animation/Combat/Boxing/KnuckleReview/AM_KnuckleBoxing_Flurry`와 120Hz 파생 시퀀스 `A_KnuckleBoxing_Flurry`는 같은 버전을 재생한다. 실제 기술 데이터는 `/Game/DataAsset/AttackSkill/ClassCombat/Knuckle/DA_Attack_Knuckle_Primary03`이다. 양손에 붙는 축기와 마지막 Niagara의 시간, 폭과 밝기를 편집했다.

| 60Hz 리뷰의 관측 구간 | 실제 애니메이션과 효과 |
| --- | --- |
| 5타 뒤 0.700초 | 양손에 청색 기운이 있고 지지 자세 주위로 금빛 원호가 넓게 펼쳐진다. |
| 6타 약 0.087초 전 | 골반과 어깨가 전진을 준비할 때 원호가 오른손 가까이 좁혀진다. |
| 6타 및 이후 50ms | 마지막 오른주먹이 접촉하면서 앞쪽 백금색 곡면을 열고 전방 원호를 보낸다. |
| 6타 이후 약 0.35초 | 주먹을 회수하고 지면 잔류가 옅어진다. |

실제 6타의 몽타주 위치는 1.86827초였으며, 원래 몽타주 예정 위치는 1.86020초다. 준비와 명중, 회복의 손·발 좌표와 화면 캡처 시간은 검증 기록에 보존했다. 같은 50ms 프레임에서 오른손 월드 위치를 비교했다. StartHub의 프로그램 입력에서는 0.150000, 0.266667, 0.383333, 0.483333, 0.600000, 1.483333초에 실제 피해가 기록됐다. [좌표와 타격 검증](../../Feature/doc/evidence/knuckle-charge-and-release-20261129/review-and-asset.json) · [방출 50ms](finisher-release.png) · [회복](../../Feature/doc/evidence/knuckle-charge-and-release-20261129/recovery.png)
