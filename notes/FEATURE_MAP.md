# 기능–코드–테스트 매핑

기능 하나가 한 행이다. 파일을 고치면 「코드」 칸에서 그 파일을 찾아 「테스트」 칸의 테스트를 먼저 돌린다(CLAUDE.md 「공통 규칙」).

- 「(공용)」은 모든 화면이 실행하는 파일이다. 공용 파일이나 이 표에 없는 앱 파일을 고치면 전부 돌린다.
- 「테스트」 칸이 빈 행은 아직 테스트를 만들기 전이다. ID 검사는 이 칸을 건너뛴다.
- 문제 2의 번호는 `F-PRICING-001~007`(P1~P4 · C1 · G1 · G2)을 쓴다. 그래서 문제 1의 골드 회원가 칸(C3)은 `F-PRICING-008`이다.
- 문제 1의 테스트는 베이스라인 뒤라 주석에 ID를 넣지 않았다. 문제 1의 행은 테스트 이름으로 잇는다.

| 기능 ID | 기능 | 코드(파일:함수) | 테스트(ID → 이름) | 검증 기준 번호 |
|---|---|---|---|---|
| F-CATALOG-001 | 판매 중인 상품만 목록에 보인다 | `catalog/views.py:product_list` · `templates/catalog/product_list.html` | T-CATALOG-001-FUNC-001 → test_r1_only_active_products<br>T-CATALOG-001-FUNC-002 → test_r1_count_and_category_filter | 문제 1 R1 |
| F-CATALOG-002 | 종류 순서대로, 같은 종류 안에서는 상품명 가나다순으로 나열한다 | `catalog/views.py:product_list` | T-CATALOG-002-FUNC-001 → test_r2_category_order_then_name | 문제 1 R2 |
| F-CATALOG-003 | 주요 재료는 가나다순 3개까지 보이고, 더 있으면 「외 N개」로 줄인다 | `catalog/models.py:Product.ingredient_names` · `catalog/views.py:product_list` · `templates/catalog/product_list.html` | T-CATALOG-003-FUNC-001 → test_r3_limit_boundary_and_order | 문제 1 R3 |
| F-CATALOG-004 | 재고는 영업 중인 매장만 더하고, 0이면 「품절」로 보인다 | `catalog/models.py:Product.stock_total` · `catalog/views.py:product_list` · `templates/catalog/product_list.html` | T-CATALOG-004-FUNC-001 → test_r4_open_stores_only | 문제 1 R4 |
| F-CATALOG-005 | 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다 | `catalog/models.py:Product.rating_summary` · `catalog/views.py:product_list` · `catalog/shop_views.py:product_detail` · `templates/catalog/product_list.html` · `templates/catalog/product_detail.html` | T-CATALOG-005-FUNC-001 → test_r5_list_rating<br>T-CATALOG-005-FUNC-002 → test_r5_many_stocks_and_reviews_are_not_multiplied<br>T-CATALOG-005-FUNC-003 → test_r5_detail_rating | 문제 1 R5 |
| F-CATALOG-006 | 상품명을 누르면 그 상품의 상세 화면으로 간다 | `templates/catalog/product_list.html` · `catalog/urls.py` · `catalog/shop_views.py:product_detail` | T-CATALOG-006-FUNC-001 → test_r6_link_to_detail | 문제 1 R6 |
| F-CATALOG-007 | 재고 · 리뷰를 바꾸면 다음 요청에 바로 보인다 | `catalog/models.py:Product.stock_total` · `catalog/models.py:Product.rating_summary` · `catalog/views.py:product_list` | T-CATALOG-007-FUNC-001 → test_r7_changes_show_on_next_request | 문제 1 R7 |
| F-CATALOG-008 | 종류 칸에 그 상품의 종류 이름이 보인다 | `catalog/views.py:product_list` · `templates/catalog/product_list.html` | T-CATALOG-008-FUNC-001 → test_c1_category_name_per_row | 문제 1 C1 |
| F-CATALOG-009 | 정가 칸에 정가가 「4,350원」 형식으로 보인다 | `templates/catalog/product_list.html` · `catalog/templatetags/bakery_format.py:won` | T-CATALOG-009-FUNC-001 → test_c2_list_price | 문제 1 C2 |
| F-CATALOG-010 | 목록을 여는 쿼리 수가 상품 수와 무관하다 | `catalog/views.py:product_list` · `catalog/models.py:Product.ingredient_names` · `catalog/models.py:Product.stock_total` · `catalog/models.py:Product.rating_summary` | T-CATALOG-010-REG-001 → test_g1_query_count_does_not_grow | 문제 1 G1 |
| F-PRICING-008 | 골드 회원에게만 회원가 칸이 보이고, 정가에서 할인해 10원 미만을 버린다 | `catalog/templatetags/member.py:member_price` · `templates/catalog/product_list.html` · `catalog/context_processors.py:member`(공용) · `catalog/shop_views.py:set_tier` | T-PRICING-008-FUNC-001 → test_c3_member_price_for_gold_only | 문제 1 C3 |
| F-PRICING-001 | 일반 등급에는 모든 화면에서 정가가 보인다 | `catalog/views.py:product_list` · `catalog/shop_views.py:set_tier` · `catalog/shop_views.py:product_detail` · `catalog/shop_views.py:cart_view` · `catalog/shop_views.py:order_create` · `catalog/shop_views.py:order_complete` · `templates/catalog/product_list.html` · `templates/catalog/product_detail.html` · `templates/catalog/cart.html` · `templates/catalog/order_complete.html` · `catalog/templatetags/bakery_format.py:won` · `catalog/context_processors.py:member`(공용) |  | 문제 2 P1 |
| F-PRICING-002 | 골드 회원가는 정가에서 할인율만큼 깎고 10원 미만을 버린 값이다 | `catalog/templatetags/member.py:member_price` · `catalog/shop_views.py:product_detail` · `catalog/shop_views.py:cart_view` · `catalog/shop_views.py:order_create` · `catalog/shop_views.py:order_complete` · `templates/catalog/product_list.html` · `templates/catalog/product_detail.html` · `templates/catalog/cart.html` · `templates/catalog/order_complete.html` · `catalog/templatetags/bakery_format.py:won` · `bakery/settings.py`(공용) · `catalog/context_processors.py:member`(공용) |  | 문제 2 P2 |
| F-PRICING-003 | 줄 금액은 단가 × 수량이고, 합계는 줄 금액을 더한 값이다 | `catalog/shop_views.py:cart_view` · `catalog/shop_views.py:order_create` · `catalog/shop_views.py:order_complete` · `templates/catalog/cart.html` · `templates/catalog/order_complete.html` · `catalog/templatetags/bakery_format.py:won` |  | 문제 2 P3 |
| F-PRICING-004 | 헤더 배너의 할인율은 실제로 적용하는 할인율과 같다 | `templates/partials/header_extra.html`(공용) · `templates/base.html`(공용) · `catalog/context_processors.py:member`(공용) · `bakery/settings.py`(공용) |  | 문제 2 P4 |
| F-PRICING-005 | 장바구니 단가도 상세 화면의 회원가와 같다 | `catalog/shop_views.py:product_detail` · `catalog/shop_views.py:cart_view` · `catalog/shop_views.py:order_create` · `catalog/shop_views.py:order_complete` · `templates/catalog/product_detail.html` · `templates/catalog/cart.html` · `templates/catalog/order_complete.html` · `catalog/templatetags/bakery_format.py:won` |  | 문제 2 C1 |
| F-PRICING-006 | 할인율 설정만 바꾸면 다섯 화면이 모두 따라간다 | `bakery/settings.py`(공용) · `catalog/templatetags/member.py:member_price` · `catalog/shop_views.py:product_detail` · `catalog/shop_views.py:cart_view` · `catalog/shop_views.py:order_create` · `templates/catalog/product_list.html` · `templates/partials/header_extra.html`(공용) |  | 문제 2 G1 |
| F-PRICING-007 | 할인율은 설정 한 곳에서만 읽고, 화면 코드에 숫자를 적지 않는다 | `bakery/settings.py`(공용) · `catalog/templatetags/member.py:member_price` · `catalog/shop_views.py:product_detail` · `catalog/shop_views.py:cart_view` · `catalog/shop_views.py:order_create` · `templates/partials/header_extra.html`(공용) |  | 문제 2 G2 |
| F-PICKUP-001 | 규칙을 모두 지킨 예약은 받고, 예약 1건과 매장 알림 1건을 저장한다 | `reservations/views.py:reservation_new` · `reservations/models.py:Reservation` · `templates/reservations/done.html` |  | 문제 3 OK |
| F-PICKUP-002 | 픽업 시각은 영업시간 안, 마감 30분 전까지만 받는다 | `reservations/views.py:reservation_new` · `reservations/models.py:PickupSetting` · `bakery/settings.py`(공용) · `templates/reservations/new.html` |  | 문제 3 RP2 |
| F-PICKUP-003 | 픽업은 지금부터 2시간 뒤부터 받는다 | `reservations/views.py:reservation_new` · `bakery/settings.py`(공용) · `templates/reservations/new.html` |  | 문제 3 RP3 |
| F-PICKUP-004 | 픽업 날짜는 오늘부터 7일 이내만 받는다 | `reservations/views.py:reservation_new` · `bakery/settings.py`(공용) · `templates/reservations/new.html` |  | 문제 3 RP4 |
| F-PICKUP-005 | 한 번에 1~10개만 받는다 | `reservations/views.py:reservation_new` · `bakery/settings.py`(공용) · `templates/reservations/new.html` |  | 문제 3 RP5 |
| F-PICKUP-006 | 같은 시각에 몰린 예약이 하루 한도를 넘으면 남은 수량을 안내하고 거절한다 | `reservations/views.py:reservation_new` · `reservations/models.py:DailyCapacity` · `bakery/settings.py`(공용) · `templates/reservations/new.html` |  | 문제 3 RP6 |
| F-PICKUP-007 | 여러 규칙을 함께 어기면 우선순위가 가장 높은 안내 하나만 보인다 | `reservations/views.py:reservation_new` · `templates/reservations/new.html` |  | 문제 3 PRIO |
| F-PICKUP-008 | 휴무 요일에는 거절하고, 휴무가 아닌 요일에는 받는다 | `reservations/views.py:reservation_new` · `reservations/models.py:PickupSetting` · `templates/reservations/new.html` · `templates/reservations/done.html` |  | 문제 3 C1 |
| F-PICKUP-009 | 하루 한도는 시각이 달라도 그날 합계로 센다 | `reservations/views.py:reservation_new` · `reservations/models.py:DailyCapacity` · `templates/reservations/new.html` · `templates/reservations/done.html` |  | 문제 3 C2 |
