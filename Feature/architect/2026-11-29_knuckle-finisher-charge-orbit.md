# 백열난무 마지막 축기의 황금 원호

## 목표

참고 영상 7.13초와 7.63초에서 공격자 몸 높이를 가로지르는 황금 원호와 손의 집중광을 확인했다. 7.40초에는 원호가 손 쪽에 더 가깝게 나타나고, 7.7초대에 전방 방출로 이어진다. 현재 SkillReview에서 마지막 타격 전까지 양손 중심의 푸른 원호가 보인다. 마지막 축기에 몸을 넓게 감은 뒤 오른손으로 좁아지는 원호를 추가한다. [참고 영상](https://www.youtube.com/watch?v=AoS3bivvFNQ&t=7s) · [기존 축기 모션](../doc/2026-11-29_knuckle-finisher-chamber.md)

## 작업 단위

1. **마지막 축기 연결**. `Rogue10mCombatComponent`와 `Rogue10mSkillReviewStation`에서 기존 5타 뒤 손 축기 경로를 사용한다. 전용 마지막 발사와 마지막 지면 효과를 이미 가진 스킬이 새 스타일을 선택한다. 취소, 접촉 완료와 리뷰 전환은 기존 축기 정리를 사용한다.
2. **월드 공간 원호**. `Rogue10mMeleeVfxComponent`의 깊이 테스트 재질 `M_MeleeReadability`와 쿼드 경로를 재사용한다. 전용 섹션에서 몸통 기준의 기울어진 원호와 낮은 자취를 구성하고 골격의 오른손 소켓으로 수렴시킨다. 앞·뒤의 배치를 표현하려면 골격과 남은 시간에 따라 점이 바뀌므로 고정 에셋 교체보다 기존 메시 경로를 확장하는 방식이 적합하다. 새 Fab 팩과 바이너리 의존성은 없다.
3. **렌더와 정리 검증**. 60Hz·720p SkillReview에서 초반, 가장 넓은 지점, 손 쪽으로 모이는 지점, 방출 직후 및 리뷰 중단을 확인한다. 같은 StartHub 프로그램 입력에서 여섯 피해 시각, 명중과 빗나감의 전용 방출, 지면 반응과 165×88cm 범위 계약을 대조한다. 축기 메시에는 충돌을 두지 않는다.

## 완료 기준과 롤백

- UE 5.8 Editor 격리 빌드, 실제 세션 `-AbsLog` 오류 검사, `ValidateKnuckleComboReview.py` 및 `VerifyMeleeAnimationVfx.ps1 -KnuckleFinisherRelease -Label FlurryOrbit65 -Resolution 720p`를 사용한다.
- 롤백 범위는 마지막 축기 표현, 해당 호출부와 검증 및 기록이다. `2ac26199`의 권투 모션과 기존 Niagara 발사, SkillReview 맵, 공격 데이터의 파일을 기준으로 대조한다.
