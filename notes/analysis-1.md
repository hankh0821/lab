# 원인 분석 1 — 상품 목록이 점점 느려진다

코드는 고치지 않았다. 측정값은 `harness/CONTRACT-1.md` 「문제 기록 · 재현」(`harness/results/1/measure-repro.json`)이다.

## 1. 요청 흐름

`/products/` → `catalog/urls.py:9` → `catalog.views.product_list`(`catalog/views.py:27-40`) → `templates/catalog/product_list.html` → `catalog/models.py`의 `Product` 속성

뷰는 판매 중인 상품만 가져오고(`views.py:29`), 상품에 딸린 종류 · 재료 · 재고 · 리뷰는 함께 가져오지 않는다. 템플릿이 행마다 하나씩 조회한다.

## 2. 원인

| 상품 1개마다 | 템플릿 | 조회하는 코드 | 쿼리 |
|---|---|---|---|
| 종류 이름 | `product_list.html:20` | `product.category`(FK) | 1 |
| 주요 재료 | `product_list.html:23` | `models.py:54` `self.ingredients.order_by("name")` | 1 |
| 재고 | `product_list.html:24` | `models.py:62` `self.stocks...aggregate` | 1 |
| 평균 별점 | `product_list.html:27` (두 번 부른다: class 판단, 값 표시) | `models.py:68` `self.reviews...aggregate` | 2 |

상품 1개에 5번이다. 고정 쿼리는 상품 목록 1번(`views.py:29`), 종류 필터 1번(`views.py:37`), 종류를 골랐을 때 slug 조회 1번(`views.py:33`)이다.

| 화면 | 계산 | 측정값 |
|---|---|---|
| 케이크 | 3 + 20 × 5 = 103 | 103 |
| 식빵·하드빵 | 3 + 120 × 5 = 603 | 603 |
| 전체 | 2 + 600 × 5 = 3,002 | 3,002 |

세 화면 모두 일치한다. 케이크 화면의 반복 쿼리(별점 40, 종류 · 재료 · 재고 각 20, 1번짜리 3개)와도 맞는다.

제외한 후보: 종류 필터(`category_nav`)는 1번뿐이고(`views.py:9-13`), 회원 정보(`context_processors.py`)와 정가 · 회원가 필터는 쿼리를 내지 않는다.

## 3. 고칠 방법 두 가지

| 비교 | A. 관련 행을 모두 미리 가져와 Python에서 계산 | B. 합계는 DB에서 계산, 재료만 미리 가져옴 (추천) |
|---|---|---|
| 방법 | `select_related("category")` + 재료 · 재고 · 리뷰 `prefetch_related` | `select_related("category")` + 재고 합 · 별점 합 · 리뷰 수를 `Subquery`로 붙임 + 재료 `Prefetch`(이름순) |
| 쿼리 수(예상) | 5~6 | 3~4 |
| 가져오는 양 | 리뷰 · 재고 행 전부 | 상품당 숫자 3개 |
| 바꾸는 파일 | `views.py` · `models.py` | `views.py` · `models.py` |
| 주의 | 영업 매장 · 숨김 리뷰 조건을 `Prefetch`에 넣어야 한다 | 두 합계를 join으로 함께 계산하면 값이 부풀려지므로 `Subquery`를 따로 쓴다 |

바꾸는 파일 수가 같으므로 가져오는 양과 쿼리 수가 적은 B를 추천한다. 쿼리 수와 시간은 고치기 전이라 **추측**이다.

B를 고칠 때 지킬 것:
- `models.py`의 세 속성은 미리 붙인 값이 있으면 쓰고, 없으면 지금처럼 조회한다. 상품 상세는 값을 붙이지 않는다.
- 붙이는 값의 이름은 속성 이름(`stock_total` 등)과 다르게 한다.
- 반올림은 지금의 `Decimal` `ROUND_HALF_UP` 코드를 그대로 쓴다(R5). DB의 반올림을 쓰지 않는다.
- 페이지 나누기(제약 1)와 캐시(제약 2)는 쓰지 않는다.
- 템플릿은 바꾸지 않아도 된다. 별점을 두 번 불러도 붙인 값을 쓰면 쿼리가 나가지 않는다.

## 4. 범위

- 수정 파일: `catalog/views.py`(`product_list`), `catalog/models.py`(`ingredient_names`, `stock_total`, `rating_summary`)
- 건드리지 않을 파일: `templates/`, `catalog/shop_views.py`, `catalog/templatetags/`, `catalog/context_processors.py`, `reservations/`, `bakery/`, `docs/`, `harness/`의 `.py`

## 5. 영향을 받는 기능

| 바꿀 코드 | 쓰는 곳(검색 결과) | 영향을 받는 기능 |
|---|---|---|
| `product_list` | `catalog/urls.py:9` | 보이는 상품과 순서(R1, R2), 상품명 링크(R6), 목록 위 상품 수와 종류 선택(새 기능) |
| `ingredient_names` | `product_list.html:23` 한 곳 | 목록의 주요 재료(R3) |
| `stock_total` | `product_list.html:24` 한 곳 | 목록의 재고(R4, R7) |
| `rating_summary` | `product_list.html:27`, **`product_detail.html:21`** | 목록의 별점(R5, R7), **상품 상세의 리뷰 별점**(R5) |

- 상품 상세의 재료 · 재고는 `shop_views.py:24-25`가 따로 조회하므로 영향이 없다.
- 장바구니 · 주문은 이 세 속성을 쓰지 않는다.
- `notes/keep-1.md`는 아직 없다(3단계). 만들 때 「상품 상세의 별점」과 「목록 위 상품 수 · 종류 선택」이 들어 있는지 확인한다.

## 지킬 기능 후보

R1~R7, 상품 상세의 별점, 목록 위 상품 수와 종류 선택.
