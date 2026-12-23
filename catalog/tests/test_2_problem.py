"""문제 2 재현 테스트: 골드 회원 금액이 화면마다 다르다. 고치기 전에는 실패가 정상이고, 고친 뒤 통과해야 한다.

정답은 업무 규칙(P2 · P3 · 제약 1 · 2)으로 계산한 값이다. G1 · G2의 잣대는 측정과 같은 함수를 쓴다.
"""

from django.test import TestCase, override_settings

from catalog.tests.factories import make_category, make_product
from catalog.tests.pricing_flow import screen_prices
from harness.problems.p2_member_price import describe_follow, follow_report, source_report


@override_settings(MEMBER_DISCOUNT_RATES={"basic": 0, "gold": 10})
class MemberPriceProblemTest(TestCase):
    def setUp(self):
        bread = make_category("하드빵", "hard-bread")
        make_product("호두 깜빠뉴", bread, price=4350, slug="walnut-campagne")

    # 기능: 장바구니 단가도 상세 화면의 회원가와 같다 (C1) · F-PRICING-005 · T-PRICING-005-REG-001
    def test_c1_cart_price_equals_detail_price(self):
        # Given: 골드, 호두 깜빠뉴(정가 4,350원) 2개
        # When
        seen = screen_prices(self.client, "walnut-campagne", quantity=2, tier="gold")
        # Then: 4,350 × 90 ÷ 100 = 3,915 → 3,910원, × 2 = 7,820원
        self.assertEqual(seen["detail"], "3,910원")
        self.assertEqual(seen["cart_unit"], seen["detail"])
        self.assertEqual(seen["order_total"], "7,820원")
        self.assertEqual(seen["cart_total"], seen["order_total"])

    # 기능: 할인율 설정만 바꾸면 다섯 화면이 모두 따라간다 (G1) · F-PRICING-006 · T-PRICING-006-REG-001
    def test_g1_every_screen_follows_rate_setting(self):
        # Given: 테스트 안에서만 골드 할인율을 15%로 덮어쓴다
        with override_settings(MEMBER_DISCOUNT_RATES={"basic": 0, "gold": 15}):
            # When
            report = follow_report(screen_prices(self.client, "walnut-campagne", quantity=2, tier="gold"))
        # Then: 다섯 곳 모두 따른다
        following = sum(ok for ok, _ in report.values())
        self.assertEqual(following, len(report), describe_follow(report))

    # 기능: 할인율은 설정 한 곳에서만 읽고, 화면 코드에 숫자를 적지 않는다 (G2) · F-PRICING-007 · T-PRICING-007-REG-001
    def test_g2_rate_has_one_source_and_no_literals(self):
        # Given: 앱의 화면 코드(catalog/의 .py, templates/의 .html)
        # When
        found = source_report()
        # Then: 하드코딩 0곳, 설정 참조 1곳
        self.assertEqual(len(found["literals"]), 0, f"하드코딩 {len(found['literals'])}곳: {found['literals']}")
        reads = found["setting_reads"]
        self.assertEqual(len(reads), 1, f"설정 참조 {len(reads)}곳: {reads}")
