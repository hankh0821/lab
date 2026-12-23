"""문제 1 회귀 테스트: 상품 목록에서 고친 뒤에도 그대로여야 하는 기능. 정답은 업무 규칙 R1~R7로 계산한 값이다."""

from django.test import TestCase

from catalog.models import Review, Stock
from catalog.tests.factories import make_category, make_product, make_store
from catalog.tests.pages import by_name, names, read_rows


class ListTestCase(TestCase):
    def setUp(self):
        self.cake = make_category("케이크", "cake", display_order=1)

    def rows(self, url="/products/"):
        return by_name(read_rows(self.client.get(url).content))


class VisibleProductTest(ListTestCase):
    # 판매 중인 상품만 목록에 보인다
    def test_r1_only_active_products(self):
        for name in ["가", "나", "다"]:
            make_product(name, self.cake)
        make_product("중지", self.cake, is_active=False)
        self.assertEqual(sorted(self.rows()), ["가", "나", "다"])

    # 판매 중인 상품만 목록에 보인다
    def test_r1_count_and_category_filter(self):
        bread = make_category("식빵", "bread", display_order=2)
        make_product("녹차 롤", self.cake)
        make_product("호두 롤", self.cake)
        make_product("중지 롤", self.cake, is_active=False)
        make_product("우유 식빵", bread)

        whole = self.client.get("/products/")
        self.assertContains(whole, 'id="row-count">3개<')
        self.assertContains(whole, "케이크 (2)")

        filtered = self.client.get("/products/?category=cake")
        self.assertContains(filtered, 'id="row-count">2개<')
        self.assertEqual(names(read_rows(filtered.content)), ["녹차 롤", "호두 롤"])


class OrderTest(ListTestCase):
    # 종류 순서대로, 같은 종류 안에서는 상품명 가나다순으로 나열한다
    def test_r2_category_order_then_name(self):
        bread = make_category("식빵", "bread", display_order=2)
        make_product("우유 식빵", bread)
        make_product("호두 롤", self.cake)
        make_product("녹차 롤", self.cake)
        rows = read_rows(self.client.get("/products/").content)
        self.assertEqual(names(rows), ["녹차 롤", "호두 롤", "우유 식빵"])


class IngredientTest(ListTestCase):
    # 주요 재료는 가나다순 3개까지 보이고, 더 있으면 「외 N개」로 줄인다
    def test_r3_limit_boundary_and_order(self):
        make_product("셋", self.cake, ingredients=["호두", "버터", "밀가루"])
        make_product("넷", self.cake, ingredients=["호두", "버터", "밀가루", "설탕"])
        make_product("다섯", self.cake, ingredients=["호두", "버터", "밀가루", "설탕", "달걀"])
        rows = self.rows()
        self.assertEqual(rows["셋"]["ingredients"], "밀가루, 버터, 호두")
        self.assertEqual(rows["넷"]["ingredients"], "밀가루, 버터, 설탕 외 1개")
        self.assertEqual(rows["다섯"]["ingredients"], "달걀, 밀가루, 버터 외 2개")


class StockTest(ListTestCase):
    # 재고는 영업 중인 매장만 더하고, 0이면 「품절」로 보인다
    def test_r4_open_stores_only(self):
        first, second = make_store("본점"), make_store("강남점")
        closed = make_store("수원점", is_open=False)
        make_product("합", self.cake, stocks=[(first, 3), (second, 4), (closed, 10)])
        make_product("휴업만", self.cake, stocks=[(first, 0), (closed, 5)])
        make_product("하나", self.cake, stocks=[(first, 1)])
        make_product("재고 없음", self.cake)
        rows = self.rows()
        self.assertEqual(rows["합"]["stock"], "7개")
        self.assertEqual(rows["휴업만"]["stock"], "품절")
        self.assertEqual(rows["하나"]["stock"], "1개")
        self.assertEqual(rows["재고 없음"]["stock"], "품절")


class RatingTest(ListTestCase):
    # 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다
    def test_r5_list_rating(self):
        make_product("반올림", self.cake, reviews=[4, 4, 5, 4, (1, True)])
        make_product("없음", self.cake)
        make_product("숨김만", self.cake, reviews=[(5, True)])
        make_product("하나", self.cake, reviews=[5])
        rows = self.rows()
        self.assertEqual(rows["반올림"]["rating"], "4.3 (4)")
        self.assertEqual(rows["없음"]["rating"], "리뷰 없음")
        self.assertEqual(rows["숨김만"]["rating"], "리뷰 없음")
        self.assertEqual(rows["하나"]["rating"], "5.0 (1)")

    # 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다
    def test_r5_many_stocks_and_reviews_are_not_multiplied(self):
        stores = [make_store("본점"), make_store("강남점")]
        make_product("여럿", self.cake, stocks=[(stores[0], 3), (stores[1], 4)], reviews=[5, 4, 3])
        row = self.rows()["여럿"]
        self.assertEqual((row["stock"], row["rating"]), ("7개", "4.0 (3)"))

    # 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다
    def test_r5_detail_rating(self):
        rated = make_product("반올림", self.cake, reviews=[4, 4, 5, 4, (1, True)])
        empty = make_product("없음", self.cake)
        for product, expected in [(rated, "4.3 (4)"), (empty, "리뷰 없음")]:
            response = self.client.get(f"/products/{product.slug}/")
            self.assertContains(response, f'리뷰 <span class="muted">{expected}</span>')


class LinkTest(ListTestCase):
    # 상품명을 누르면 그 상품의 상세 화면으로 간다
    def test_r6_link_to_detail(self):
        make_product("링크", self.cake, slug="cake-001")
        href = self.rows()["링크"]["href"]
        self.assertEqual(href, "/products/cake-001/")
        self.assertContains(self.client.get(href), "링크")


class FreshValueTest(ListTestCase):
    # 재고 · 리뷰를 바꾸면 다음 요청에 바로 보인다
    def test_r7_changes_show_on_next_request(self):
        first, second = make_store("본점"), make_store("강남점")
        product = make_product("갱신", self.cake, stocks=[(first, 3), (second, 4)])
        before = self.rows()["갱신"]
        self.assertEqual((before["stock"], before["rating"]), ("7개", "리뷰 없음"))

        Stock.objects.filter(product=product, store=first).update(quantity=8)
        Review.objects.create(product=product, rating=5)
        after = self.rows()["갱신"]
        self.assertEqual((after["stock"], after["rating"]), ("12개", "5.0 (1)"))


class PriceAndCategoryTest(ListTestCase):
    # 종류 칸에 그 상품의 종류 이름이 보인다
    def test_c1_category_name_per_row(self):
        bread = make_category("식빵", "bread", display_order=2)
        make_product("롤", self.cake)
        make_product("우유", bread)
        rows = self.rows()
        self.assertEqual((rows["롤"]["category"], rows["우유"]["category"]), ("케이크", "식빵"))

    # 정가 칸에 정가가 「4,350원」 형식으로 보인다
    def test_c2_list_price(self):
        make_product("큰 값", self.cake, price=4350)
        make_product("작은 값", self.cake, price=900)
        rows = self.rows()
        self.assertEqual((rows["큰 값"]["price"], rows["작은 값"]["price"]), ("4,350원", "900원"))

    # 골드 회원에게만 회원가 칸이 보이고, 정가에서 할인해 10원 미만을 버린다
    def test_c3_member_price_for_gold_only(self):
        make_product("회원가", self.cake, price=4350)
        self.assertNotIn("member_price", self.rows()["회원가"])

        self.client.post("/member/tier/", {"tier": "gold"})
        row = self.rows()["회원가"]
        self.assertEqual((row["price"], row["member_price"]), ("4,350원", "3,910원"))
