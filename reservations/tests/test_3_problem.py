"""문제 3 재현 테스트: 받으면 안 되는 픽업 예약이 들어온다. 고치기 전에는 실패가 정상이고, 고친 뒤 통과한다.

지금 = 2026-12-01(화) 14:00, 본점 08:00~20:00 월요일 휴무, 호두 깜빠뉴 하루 한도 12개. 정답은 업무 규칙 RP1 · RP6이다.
"""

from reservations.tests.flow import frozen_now, make_pickup_store
from reservations.tests.test_3_features import (
    DONE,
    MSG_DAYS,
    MSG_LEFT_2,
    NOW,
    THU,
    WED,
    PickupTestCase,
)

MSG_CLOSED = "선택한 날(월요일)은 본점 휴무일입니다."


class ClosedWeekdayTest(PickupTestCase):
    # 기능: 휴무 요일에는 거절하고, 휴무가 아닌 요일에는 받는다 (C1) · F-PICKUP-008 · T-PICKUP-008-REG-001
    def test_c1_rejects_only_the_closed_weekday(self):
        sunday_off = make_pickup_store("강남점", opens=8, closes=20, closed_weekday=6)
        main = self.store
        rows = [  # Given: (무엇, 매장, 픽업 날짜, 시각, 정답)
            ("본점 월요일(휴무)", main, "2026-12-07", "11:00", MSG_CLOSED),
            ("본점 일요일", main, "2026-12-06", "11:00", DONE),
            ("본점 화요일", main, "2026-12-08", "11:00", DONE),
            ("휴무 + 영업시간 → 휴무 안내", main, "2026-12-07", "07:59", MSG_CLOSED),
            ("8일 넘은 월요일 → 날짜 안내", main, "2026-12-14", "11:00", MSG_DAYS),
            ("일요일 휴무 매장의 일요일", sunday_off, "2026-12-06", "11:00", "선택한 날(일요일)은 강남점 휴무일입니다."),
            ("일요일 휴무 매장의 월요일", sunday_off, "2026-12-07", "11:00", DONE),
        ]
        with frozen_now(NOW):
            for what, store, pickup_date, pickup_time, expected in rows:
                with self.subTest(what):
                    self.clear_reservations()
                    self.assert_booking(expected, 2, pickup_date, pickup_time, store=store)  # When · Then


class SameDayLimitTest(PickupTestCase):
    # 기능: 하루 한도는 시각이 달라도 그날 합계로 센다 (C2) · F-PICKUP-009 · T-PICKUP-009-REG-001
    def test_c2_sums_the_whole_day(self):
        # Given: (무엇, 먼저 있던 예약 (수량, 날짜, 시각), 이번 예약 (수량, 시각) — 날짜는 12-02, 정답)
        rows = [
            ("11:00에 10개 + 12:00에 3개", [(10, WED, "11:00")], (3, "12:00"), MSG_LEFT_2),
            ("11:00에 10개 + 12:00에 2개", [(10, WED, "11:00")], (2, "12:00"), DONE),
            ("08:00에 10개 + 12:00에 3개", [(10, WED, "08:00")], (3, "12:00"), MSG_LEFT_2),
            ("08:00에 10개 + 12:00에 2개", [(10, WED, "08:00")], (2, "12:00"), DONE),
            ("12:00에 10개 + 08:00에 3개", [(10, WED, "12:00")], (3, "08:00"), MSG_LEFT_2),
            ("08:00 · 19:30에 5개씩 + 12:00에 3개", [(5, WED, "08:00"), (5, WED, "19:30")], (3, "12:00"), MSG_LEFT_2),
            ("다음 날 08:00의 10개는 세지 않는다", [(10, THU, "08:00")], (10, "12:00"), DONE),
        ]
        with frozen_now(NOW):
            for what, priors, (quantity, pickup_time), expected in rows:
                with self.subTest(what):
                    self.clear_reservations()
                    for prior in priors:
                        self.assert_booking(DONE, *prior)
                    self.assert_booking(expected, quantity, WED, pickup_time)  # When · Then
