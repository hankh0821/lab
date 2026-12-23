"""문제 2 회귀 테스트: 회원가에서 고친 뒤에도 그대로여야 하는 기능. 정답은 업무 규칙 P1~P4로 계산한 값이다.

- 할인율은 운영팀이 설정 한 줄로 바꾸므로(제약 1), 정답 데이터셋의 10%를 테스트 안에서 고정한다.
- 골드 등급에서 버릴 끝자리가 5 이상인 상품(4,350원)의 장바구니 금액은 지금 틀리는 알려진 문제라
  여기서 확인하지 않고 재현 테스트(C1)가 맡는다.
"""

from django.test import TestCase, override_settings

from catalog.models import Order
from catalog.tests.factories import make_category, make_product
from catalog.tests.pricing_flow import _rows, _text, screen_prices, set_tier


def same_price(unit, total):
    """한 상품을 담았을 때 모든 화면에 같은 단가가 보이는 경우의 기대값(screen_prices의 키)."""
    return {
        "list": unit, "detail": unit, "cart_unit": unit, "cart_line": total,
        "cart_total": total, "order_unit": unit, "order_total": total,
    }


def lines_of(html):
    """장바구니 · 주문 표 → {slug: (단가, 줄 금액)}."""
    return {row["slug"]: (row["unit_price"], row["line_total"]) for row in _rows(html, "data-line")}


@override_settings(MEMBER_DISCOUNT_RATES={"basic": 0, "gold": 10})
class MemberPriceFeatureTest(TestCase):
    def setUp(self):
        bread = make_category("하드빵", "hard-bread")
        make_product("호두 깜빠뉴", bread, price=4350, slug="walnut-campagne")
        make_product("버터 바게트", bread, price=5000, slug="butter-baguette")
        make_product("통밀 빵", bread, price=2995, slug="wheat-bread")
        make_product("호밀 빵", bread, price=2990, slug="rye-bread")

    # 기능: 일반 등급에는 모든 화면에서 정가가 보인다 (P1) · F-PRICING-001 · T-PRICING-001-FUNC-001
    def test_p1_basic_sees_list_price_on_every_screen(self):
        # Given: 정답 데이터셋 한 줄 = 한 행 (상품, 등급, 수량, 화면에 보여야 하는 값)
        rows = [
            ("walnut-campagne", "basic", 2, {**same_price("4,350원", "8,700원"), "banner": ""}),
            # 같은 상품을 골드로 (장바구니는 C1이 맡는다)
            ("walnut-campagne", "gold", 2,
             {"list": "3,910원", "detail": "3,910원", "order_unit": "3,910원", "order_total": "7,820원"}),
            ("wheat-bread", "basic", 3, {**same_price("2,995원", "8,985원"), "banner": ""}),
        ]
        for slug, tier, quantity, expected in rows:
            with self.subTest(slug=slug, tier=tier):
                # When: 제공 도구로 목록 → 상세 → 장바구니 → 주문을 따라 한다
                seen = screen_prices(self.client, slug, quantity=quantity, tier=tier)
                # Then
                self.assertEqual({key: seen[key] for key in expected}, expected)

    # 기능: 골드 회원가는 정가에서 할인율만큼 깎고 10원 미만을 버린 값이다 (P2) · F-PRICING-002 · T-PRICING-002-FUNC-001
    def test_p2_gold_price_floors_to_10won(self):
        # Given: 버릴 끝자리가 있는 정가와 없는 정가
        rows = [
            # 4,350 × 90 ÷ 100 = 3,915 → 3,910 (장바구니는 C1이 맡는다)
            ("walnut-campagne", ["list", "detail", "order_unit"], "3,910원"),
            # 5,000 × 90 ÷ 100 = 4,500
            ("butter-baguette", ["list", "detail", "cart_unit", "order_unit"], "4,500원"),
            # 2,990 × 90 ÷ 100 = 2,691 → 2,690
            ("rye-bread", ["list", "detail", "cart_unit", "order_unit"], "2,690원"),
        ]
        for slug, screens, expected in rows:
            with self.subTest(slug=slug):
                # When
                seen = screen_prices(self.client, slug, quantity=1, tier="gold")
                # Then
                self.assertEqual({key: seen[key] for key in screens}, dict.fromkeys(screens, expected))

    # 기능: 줄 금액은 단가 × 수량이고, 합계는 줄 금액을 더한 값이다 (P3) · F-PRICING-003 · T-PRICING-003-FUNC-001
    def test_p3_line_amount_and_total(self):
        # Given: 골드 주문 (담을 상품, 장바구니도 보나, {상품: (단가, 줄 금액)}, 합계)
        rows = [
            ([("walnut-campagne", 2)], False, {"walnut-campagne": ("3,910원", "7,820원")}, "7,820원"),
            ([("walnut-campagne", 2), ("butter-baguette", 1)], False,
             {"walnut-campagne": ("3,910원", "7,820원"), "butter-baguette": ("4,500원", "4,500원")}, "12,320원"),
            # 장바구니까지: 4,500 × 2 + 2,690 × 1 = 11,690
            ([("butter-baguette", 2), ("rye-bread", 1)], True,
             {"butter-baguette": ("4,500원", "9,000원"), "rye-bread": ("2,690원", "2,690원")}, "11,690원"),
        ]
        for items, check_cart, lines, total in rows:
            with self.subTest(items=items):
                set_tier(self.client, "gold")
                self.client.post("/cart/clear/")
                for slug, quantity in items:
                    self.client.post(f"/cart/add/{slug}/", {"quantity": quantity})
                orders_before = Order.objects.count()

                # When / Then: 장바구니
                if check_cart:
                    cart = self.client.get("/cart/").content.decode("utf-8")
                    self.assertEqual(lines_of(cart), lines)
                    self.assertEqual(_text(cart, "cart-total"), total)

                # When: 주문한다
                order_page = self.client.post("/order/", follow=True).content.decode("utf-8")

                # Then: 주문 완료 화면의 금액과 저장된 주문 수
                self.assertEqual(lines_of(order_page), lines)
                self.assertEqual(_text(order_page, "order-total"), total)
                self.assertEqual(Order.objects.count(), orders_before + 1)
                self.assertEqual(Order.objects.latest("id").lines.count(), len(items))

    # 기능: 헤더 배너의 할인율은 실제로 적용하는 할인율과 같다 (P4) · F-PRICING-004 · T-PRICING-004-FUNC-001
    def test_p4_banner_rate_matches_applied_rate(self):
        # Given: 등급별 (배너 문구, 상세의 회원가, 머리글 등급 선택). 배너는 골드에게만 보인다
        rows = [
            ("gold", "골드 회원 10% 할인", "3,910원",
             '<option value="basic">일반</option><option value="gold" selected>골드</option>'),
            ("basic", "", "",
             '<option value="basic" selected>일반</option><option value="gold">골드</option>'),
        ]
        for tier, banner, applied, options in rows:
            set_tier(self.client, tier)
            self.client.post("/cart/clear/")
            self.client.post("/cart/add/walnut-campagne/", {"quantity": 1})
            order_path = self.client.post("/order/", follow=True).request["PATH_INFO"]
            screens = ["/", "/products/", "/products/walnut-campagne/", "/cart/", order_path, "/reservations/new/"]
            for path in screens:
                with self.subTest(tier=tier, path=path):
                    # When
                    response = self.client.get(path)
                    html = response.content.decode("utf-8")
                    # Then: 배너, 그리고 지금 등급이 골라진 선택 상자
                    self.assertEqual(_text(html, "member-banner"), banner)
                    self.assertContains(response, f'<select name="tier" id="tier-select">{options}</select>', html=True)
                    self.assertContains(response, f'<input type="hidden" name="next" value="{path}">', html=True)
            with self.subTest(tier=tier, check="실제 적용"):
                detail = self.client.get("/products/walnut-campagne/").content.decode("utf-8")
                self.assertEqual(_text(detail, "member-price"), applied)
