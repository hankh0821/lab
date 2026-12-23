# 문제 3 픽업 예약 — 두 번째 리뷰

## 리뷰 범위

- 변경: `git diff fixed-2 fixed-3`. `reservations/views.py` 1개 파일, 2줄(`:51` 휴무 요일, `:66` 그날 예약 합계).
- 기준: CLAUDE.md 「공통 규칙」 · `.claude/skills/review-diff/SKILL.md` · `.claude/skills/requesting-code-review/code-reviewer.md` · `docs/request-3.md` · `docs/rules-3.md` · `harness/CONTRACT-3.md`
- 범위: 바뀐 파일은 「문제 기록」의 수정 파일과 같다. `git diff baseline-3 HEAD --stat`에 테스트와 `harness/`는 없다(그 밖의 파일은 `fixed-2..fixed-3`의 변경이 아니다).
- 요청: 완료 조건을 채웠다. 요일은 `pickup_date.weekday()`(0=월)로 세어 설정(`reservations/models.py:14`)과 번호가 같고, 합계는 서울 날짜(`pickup_at__date`)로 거른다. 안내 문구 · 판단 순서 · 저장과 알림 코드는 바뀌지 않았다.
- 자정 · 시간대: `pickup_at__date`(현재 시간대 `Asia/Seoul`)와 「예약 현황」의 `timezone.localtime(...).date()`(`reservations/status.py:25`)가 같은 날짜 기준이다. UTC로는 전날인 08:00 예약도 C2의 행(`reservations/tests/test_3_problem.py:48-49`)이 확인한다.
- 「예약 현황」과의 일치: 판단과 표가 같은 묶음(서울 날짜 · 매장 · 상품)과 같은 한도(한도 행, 없으면 20)를 쓴다.
- 판정: 그대로 합쳐도 된다(필수 수정 없음).
- 판단에서 뺀 동작(이번 변경 전부터 있었고 요청서 · 규칙 밖):
  - 예약 완료 화면에서 새로고침해 다시 보내면 예약이 한 건 더 생긴다(`reservations/views.py:78-84`, 코드로만 확인). 이번 수정과 관계없다.
  - 화면의 시각 입력이 보내지 않는 꼴(예: `11:00+09:00`)을 직접 만들어 보내면 `:58`의 비교에서 오류가 날 수 있다(추측, 재현하지 않음).

## 검사 출력 요약 줄

`.venv/Scripts/python.exe harness/check.py 3` 1회 실행(콘솔에서 `?`로 깨진 글자는 `—`로 적었다). `--label`을 붙이지 않아 `[범위]` 줄은 없다.

```
[영향 범위] 바꿀 코드 6곳 → 영향을 받는 기능 7개 · 그중 테스트가 없는 기능 0개
[회귀 테스트] 7개 중 7개 통과
  ★ = 이번 수정의 영향을 받는 기능(검증 기준 「영향 범위」 표) — 5개 중 5개 통과
[재현 테스트] 2개 중 2개 통과
[그 밖의 테스트] test_3_ids.py — 3개 중 3개 통과
```

## 지적

필수 수정: 없음

| 구분 | 파일:줄 | 문제 | 고칠 방법 |
|---|---|---|---|
| 참고 | `reservations/views.py:63-78` | 합계를 읽고 저장하기까지 트랜잭션이나 잠금이 없다. 같은 날 · 매장 · 상품에 두 요청이 거의 동시에 오면 둘 다 통과해 하루 한도를 넘길 수 있다. 이번 변경 전부터 있던 구조이고, 동시 요청은 재현하지 않았다(코드로만 확인) | 별도 과제로 정한다. 합계 확인과 저장을 한 트랜잭션에 묶고 쓰기 잠금을 먼저 잡는다. SQLite에서는 `select_for_update`만으로는 잠기지 않아 DB 설정(`bakery/settings.py`)도 검토해야 한다 |
| 참고 | `reservations/views.py:51, 63-70` · `templates/reservations/_status.html:12` | 고치기 전에 저장된 월요일 예약과 한도 초과 예약은 그대로 남고 매장 알림도 이미 나갔다. 「예약 현황」은 한도 초과는 「한도 초과」로 보여 주지만 휴무일 예약은 「정상」으로 보일 수 있다. 한도를 이미 넘은 날의 새 예약은 「남은 수량 0개」로 거절된다 | 코드는 고치지 않는다. 운영팀이 「예약 현황」에서 휴무 요일 날짜와 「한도 초과」 행을 확인해 고객에게 연락할지 정한다(실습 데이터는 seed로 처음 상태가 된다) |
