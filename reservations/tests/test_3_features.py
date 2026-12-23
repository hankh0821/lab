"""문제 3 회귀 테스트: 픽업 예약에서 고친 뒤에도 그대로여야 하는 기능. 정답은 업무 규칙 RP2~RP6 · 제약 1~3으로 정한 결과다.

지금 = 2026-12-01(화) 14:00, 본점 08:00~20:00 월요일 휴무, 호두 깜빠뉴 하루 한도 12개.
픽업 날짜는 화~토요일만 쓴다(월 · 일요일은 휴무 요일 판단이라 재현 테스트가 맡는다).
"""

from django.test import TestCase

from catalog.tests.factories import make_category, make_product
from reservations.models import DailyCapacity, Reservation
from reservations.tests.flow import frozen_now, make_pickup_store, reserve, saved_counts

NOW = "2026-12-01 14:00"  # 화요일

DONE = "예약 완료"
MSG_QUANTITY = "한 번에 1~10개까지 예약할 수 있습니다."
MSG_DAYS = "픽업은 오늘부터 7일 이내로만 예약할 수 있습니다."
MSG_HOURS = "픽업 시각은 08:00~19:30 사이여야 합니다."
MSG_LEAD = "픽업은 지금부터 2시간 뒤부터 예약할 수 있습니다."
MSG_LEFT_2 = "선택한 날의 예약 가능 수량을 넘었습니다(남은 수량 2개)."
MSG_LEFT_0 = "선택한 날의 예약 가능 수량을 넘었습니다(남은 수량 0개)."

TUE, WED, THU = "2026-12-01", "2026-12-02", "2026-12-03"  # TUE는 오늘이다


class PickupTestCase(TestCase):
    """본점과 상품 둘. 호두 깜빠뉴만 하루 한도 행(12개)이 있고, 우유 식빵은 기본 한도(20개)를 쓴다."""

    def setUp(self):
        self.store = make_pickup_store("본점", opens=8, closes=20, closed_weekday=0)
        bread = make_category("식빵", "bread")
        walnut = make_product("호두 깜빠뉴", bread, slug="walnut-campagne")
        make_product("우유 식빵", bread, slug="milk-bread")
        DailyCapacity.objects.create(store=self.store, product=walnut, daily_limit=12)

    def clear_reservations(self):
        Reservation.objects.all().delete()  # subTest 행마다 빈 예약에서 시작한다(알림도 함께 지워진다)

    def assert_booking(self, expected, quantity, pickup_date, pickup_time, *, store=None, slug="walnut-campagne"):
        """예약을 보내고 화면 안내와 저장 수를 확인한다. 접수면 예약 · 알림이 1건씩 늘고, 거절이면 그대로다(제약 2)."""
        before = saved_counts()
        result = reserve(self.client, store or self.store, slug, quantity, pickup_date, pickup_time)
        self.assertEqual(DONE if result["ok"] else result["message"], expected)
        added = 1 if expected == DONE else 0
        self.assertEqual(saved_counts(), {kind: count + added for kind, count in before.items()})


class AcceptTest(PickupTestCase):
    # 기능: 규칙을 모두 지킨 예약은 받고, 예약 1건과 매장 알림 1건을 저장한다 (OK) · F-PICKUP-001 · T-PICKUP-001-FUNC-001
    def test_ok_accepts_and_saves_reservation_and_notification(self):
        with frozen_now(NOW):
            for quantity, pickup_date, pickup_time in [(2, WED, "11:00")]:  # Given: 정답 데이터셋 한 줄 = 한 행
                with self.subTest(pickup=f"{pickup_date} {pickup_time}", quantity=quantity):
                    self.clear_reservations()
                    # When: 화면에 예약을 보낸다
                    result = reserve(self.client, self.store, "walnut-campagne", quantity, pickup_date, pickup_time)
                    # Then: 확인 번호가 보이고 예약 1건 · 알림 1건이 저장된다
                    self.assertRegex(result["message"], r"^예약 완료: 확인 번호 P\d{5}$")
                    self.assertEqual(saved_counts(), {"reservations": 1, "notifications": 1})


class PickupTimeTest(PickupTestCase):
    # 기능: 픽업 시각은 영업시간 안, 마감 30분 전까지만 받는다 (RP2) · F-PICKUP-002 · T-PICKUP-002-FUNC-001
    def test_rp2_opening_and_last_pickup_boundaries(self):
        rows = [  # Given: (픽업 시각, 정답)
            ("19:30", DONE),
            ("19:31", MSG_HOURS),
            ("08:00", DONE),
            ("07:59", MSG_HOURS),
        ]
        with frozen_now(NOW):
            for pickup_time, expected in rows:
                with self.subTest(pickup_time=pickup_time):
                    self.clear_reservations()
                    self.assert_booking(expected, 2, WED, pickup_time)  # When · Then


class LeadTimeTest(PickupTestCase):
    # 기능: 픽업은 지금부터 2시간 뒤부터 받는다 (RP3) · F-PICKUP-003 · T-PICKUP-003-FUNC-001
    def test_rp3_two_hours_from_now_boundary(self):
        rows = [("16:00", DONE), ("15:59", MSG_LEAD)]  # Given: 지금 14:00, (오늘 픽업 시각, 정답)
        with frozen_now(NOW):
            for pickup_time, expected in rows:
                with self.subTest(pickup_time=pickup_time):
                    self.clear_reservations()
                    self.assert_booking(expected, 2, TUE, pickup_time)  # When · Then


class DateRangeTest(PickupTestCase):
    # 기능: 픽업 날짜는 오늘부터 7일 이내만 받는다 (RP4) · F-PICKUP-004 · T-PICKUP-004-FUNC-001
    def test_rp4_seven_days_boundary(self):
        rows = [  # Given: (무엇, 픽업 날짜, 정답)
            ("7일째", "2026-12-08", DONE),
            ("8일째", "2026-12-09", MSG_DAYS),
            ("오늘", TUE, DONE),
            ("지난 날짜", "2026-11-28", MSG_DAYS),
        ]
        with frozen_now(NOW):
            for what, pickup_date, expected in rows:
                with self.subTest(what):
                    self.clear_reservations()
                    self.assert_booking(expected, 2, pickup_date, "18:00")  # When · Then


class QuantityTest(PickupTestCase):
    # 기능: 한 번에 1~10개만 받는다 (RP5) · F-PICKUP-005 · T-PICKUP-005-FUNC-001
    def test_rp5_quantity_boundaries(self):
        rows = [(1, DONE), (10, DONE), (0, MSG_QUANTITY), (11, MSG_QUANTITY)]  # Given: (수량, 정답)
        with frozen_now(NOW):
            for quantity, expected in rows:
                with self.subTest(quantity=quantity):
                    self.clear_reservations()
                    self.assert_booking(expected, quantity, WED, "11:00")  # When · Then


class DailyLimitTest(PickupTestCase):
    # 기능: 같은 시각에 몰린 예약이 하루 한도를 넘으면 남은 수량을 안내하고 거절한다 (RP6) · F-PICKUP-006 · T-PICKUP-006-FUNC-001
    def test_rp6_limit_at_same_time_and_what_is_not_counted(self):
        other_store = make_pickup_store("강남점", opens=8, closes=20, closed_weekday=0)
        main, walnut = self.store, "walnut-campagne"
        # Given: (무엇, 먼저 있던 예약 (매장, 상품, 수량, 날짜), 이번 예약 (상품, 수량), 정답). 시각은 모두 12:00
        rows = [
            ("한도 12: 10개 + 2개", [(main, walnut, 10, WED)], (walnut, 2), DONE),
            ("한도 12: 10개 + 3개", [(main, walnut, 10, WED)], (walnut, 3), MSG_LEFT_2),
            ("다른 날의 10개는 세지 않는다", [(main, walnut, 10, THU)], (walnut, 10), DONE),
            ("다른 매장의 10개는 세지 않는다", [(other_store, walnut, 10, WED)], (walnut, 10), DONE),
            ("다른 상품의 10개는 세지 않는다", [(main, "milk-bread", 10, WED)], (walnut, 10), DONE),
            ("한도 행이 없으면 20: 10개 + 10개", [(main, "milk-bread", 10, WED)], ("milk-bread", 10), DONE),
            ("한도 행이 없으면 20: 20개 + 1개", [(main, "milk-bread", 10, WED)] * 2, ("milk-bread", 1), MSG_LEFT_0),
        ]
        with frozen_now(NOW):
            for what, priors, (slug, quantity), expected in rows:
                with self.subTest(what):
                    self.clear_reservations()
                    for store, prior_slug, prior_quantity, prior_date in priors:
                        self.assert_booking(DONE, prior_quantity, prior_date, "12:00", store=store, slug=prior_slug)
                    self.assert_booking(expected, quantity, WED, "12:00", slug=slug)  # When · Then


class PriorityTest(PickupTestCase):
    # 기능: 여러 규칙을 함께 어기면 우선순위가 가장 높은 안내 하나만 보인다 (PRIO) · F-PICKUP-007 · T-PICKUP-007-FUNC-001
    def test_prio_first_broken_rule_message_only(self):
        # Given: (어긴 규칙, 먼저 있던 예약 (수량, 날짜, 시각), 이번 예약 (수량, 날짜, 시각), 정답)
        rows = [
            ("수량 + 8일째 + 07:59", [], (11, "2026-12-09", "07:59"), MSG_QUANTITY),
            ("8일째 + 07:59", [], (2, "2026-12-09", "07:59"), MSG_DAYS),
            ("영업시간 + 2시간", [], (2, TUE, "07:59"), MSG_HOURS),
            ("영업시간 + 한도", [(10, WED, "11:00")], (3, WED, "07:59"), MSG_HOURS),
            ("2시간 + 한도", [(10, TUE, "18:00")], (3, TUE, "15:30"), MSG_LEAD),
        ]
        with frozen_now(NOW):
            for what, priors, booking, expected in rows:
                with self.subTest(what):
                    self.clear_reservations()
                    for prior in priors:
                        self.assert_booking(DONE, *prior)
                    self.assert_booking(expected, *booking)  # When · Then: 안내 하나만 보이고 저장하지 않는다
