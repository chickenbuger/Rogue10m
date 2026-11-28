# Fighter 영상 기준 너클 연출 조정

연환권은 낮은 준비 동작에서 짧게 들어간다. 붕권은 두 주먹을 모은 뒤 골반과 몸통을 먼저 보내고, 백열난무의 여섯 번째 오른손 타격은 앞 타격보다 체중 이동과 뻗는 자세를 강조했다. 기존 권투 원본에서 120fps로 다시 베이크했다. 붕권의 준비 샘플에서 골반 높이는 73.40cm에서 71.60cm로 내려갔다. [영상 6초 구간](https://www.youtube.com/watch?v=AoS3bivvFNQ&t=6s)

타격 순간에는 백색 중심광과 청백색 기운이 터진다. 금빛 원호는 17ms, 금빛 불티는 31ms, 연무는 38ms 뒤에 방출된다. 기존의 넓은 원호 최대 크기를 사용하면서 중심광을 약 41~63ms로 집중시켰다. 마지막 타격이 실제로 명중하면 지면을 따라 짧게 갈라지는 금빛 잔광이 나타난다. [영상 2초 구간](https://www.youtube.com/watch?v=AoS3bivvFNQ&t=2s) · [영상 8초 구간](https://www.youtube.com/watch?v=AoS3bivvFNQ&t=8s)

## 첫 검증에서 발견한 문제

백열난무 데이터는 타격마다 대상을 다시 조회하는 연속 공격이다. 첫 후보의 잔광 조건은 최초 대상 고정 방식만 처리했고, 새 회복 자세 끝에서도 손 궤적이 남았다. 연속 공격의 마지막 명중을 감지하고, 마지막 타격에서 손 궤적 채집을 마쳐 기존 궤적만 자연스럽게 사라지도록 수정했다. 같은 연타에서 새로 계산한 바닥 범위는 직전 범위를 갱신한다.

SkillReview에서는 `Impact06`처럼 번호가 붙은 신호도 연결된 Niagara 에셋으로 식별한다. [초기 후보 진단](evidence/knuckle-fighter-reference-20261128/recovered-candidates.txt)

## 최종 검증

- UE 5.8 Editor 빌드를 완료했다. 두 Niagara 시스템의 컴파일 오류와 경고는 0건이다. [Niagara 설정](evidence/knuckle-fighter-reference-20261128/niagara.json)
- 새 에디터에서 저장한 시퀀스·맵·효과를 로드했다. SkillReview에서 타격 8회와 발사·명중 신호 16개, 준비·접촉·비행·회복·여섯 번째 타격·지면 잔광의 여섯 장면을 확인했다. [준비](evidence/knuckle-fighter-reference-20261128/review-ready.png) · [마지막 타격](evidence/knuckle-fighter-reference-20261128/review-flurry.png) · [바닥 잔광](evidence/knuckle-fighter-reference-20261128/review-afterglow.png)
- 실제 3인칭 자동 전투 15개와 720p 캡처 53장을 검증했다. 백열난무만 바닥 잔광을 만들었고 붕권이 빗나간 패턴에서 피해와 명중 효과는 0회였다. 기존 저장 37개를 보존했고 최종 편집·게임 로그에는 새 오류가 없었다. [전투 검증](evidence/knuckle-fighter-reference-20261128/gameplay.txt)
- 참고 영상과 비교해 축기·섬광·불티·바닥 잔광이 이어지는 순서를 반영했다. 카메라 구도와 번개·잔광의 형태에는 차이가 있다.
