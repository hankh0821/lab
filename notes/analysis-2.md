# 원인 분석 2 — 골드 회원 금액이 화면마다 다르다

문제 2 담당 서브에이전트의 분석이다(`analyze-cause` 절차). 코드는 고치지 않았다. 화면 값은 `harness/CONTRACT-2.md` 「문제 기록 · 재현」이다.

## 1. 요청 흐름

| 화면 | 흐름 | 회원가 계산 | 설정을 읽나 |
|---|---|---|---|
| 상품 목록 | `catalog/urls.py:9` → `views.py` `product_list` → `product_list.html:22` | `templatetags/member.py:16-18` | 읽는다 |
| 상품 상세 | `urls.py:10` → `shop_views.py:14` → `product_detail.html:9` | `shop_views.py:17-19` | 읽는다 |
| 장바구니 | `urls.py:12` → `shop_views.py:59` → `cart.html:13,15,20` | `shop_views.py:68-72` | 안 읽는다(`0.9`) |
| 주문 | `urls.py:15` → `shop_views.py:79` → `order_complete.html:12,14,19` | `shop_views.py:91-94` | 안 읽는다(`0.9`) |
| 헤더 배너 | `base.html:57` → `header_extra.html:11` | 문구 「골드 회원 10% 할인」을 직접 적음 | 안 읽는다 |

장바구니 세션에는 수량만 담고 단가는 화면을 열 때마다 계산한다. 주문 완료는 저장한 값을 보여 준다.

## 2. 원인

| 화면 | 식 | 4,350원의 결과 |
|---|---|---|
| 목록 · 상세 | `price * (100 - rate) // 100` 뒤 `d - d % 10` | 3,915 → 3,910원 |
| 장바구니 | `Decimal(price * 0.9).quantize(Decimal("1E1"), ROUND_HALF_UP)` | 3,915 → **3,920원**, × 2 = 7,840원 |
| 주문 | `int(price * 0.9) // 10 * 10` | 3,915 → 3,910원, × 2 = 7,820원 |

- 계산이 네 곳에 따로 있고 장바구니만 끝자리를 반올림한다(P2 위반).
- 버리는 일의 자리가 5 이상이면 장바구니가 10원 비싸다. 판매 중 상품 600개 중 293개가 그렇다(담당의 읽기 전용 조회).
- 설정을 바꿔도 안 따라가는 것은 장바구니 · 주문 · 배너가 숫자를 직접 적었기 때문이다(제약 1 · 2 위반).

## 3. 제외한 후보

- 부동소수 오차: `4350 * 0.9`는 정확히 `3915.0`이다. 원인은 반올림 방식이다.
- 표시 필터 `won`: `int`와 쉼표만 적용한다.
- 수량 · 합계 계산: P3대로다.
- 주문의 `int(...) // 10 * 10`: 지금 10%에서는 규칙값과 같다. 설정을 안 따르는 것만 문제다.
- 화면마다 등급 · 정가가 다를 가능성: 모두 같은 세션 키와 같은 `Product.price`를 쓴다.

## 4. 고칠 방법 두 가지

| 비교 | A. 새 파일 `catalog/pricing.py`에 계산을 모음 | B. `templatetags/member.py`를 계산하는 한 곳으로 (추천) |
|---|---|---|
| 방법 | 계산 함수를 새로 만들고 뷰 · 필터가 가져다 쓴다. 배너 할인율은 context processor로 넘긴다 | 할인율 조회 필터를 더하고 `member_price`가 쓴다. 뷰는 `member_price`를 가져다 쓰고, 배너는 필터로 적는다 |
| 바꾸는 파일 | 5개 | 3개 |
| 장점 · 단점 | 계산이 화면 도구와 분리된다. 파일이 많다 | 파일이 적다. 뷰가 템플릿 태그 모듈의 함수를 가져온다 |

파일이 적은 B를 추천한다. 고친 뒤 결과(G1 5/5, G2 참조 1곳 · 하드코딩 0곳)는 아직 **추측**이다.

B를 고칠 때 지킬 것:
- 일반 등급은 정가를 그대로 돌려준다. 지금 식을 그대로 쓰면 4,355원이 4,350원이 된다(P1).
- `settings.MEMBER_DISCOUNT_RATES` 참조는 한 곳만 둔다.
- docstring과 템플릿 주석에도 `10%`, `0.9`를 쓰지 않는다(`source_report()`는 파이썬의 `#` 주석만 뺀다).
- 설정값(제약 3), 금액 형식과 화면 구성(제약 4)은 그대로 둔다.

## 5. 범위

- 수정 파일: `catalog/shop_views.py`(`product_detail`, `cart_view`, `order_create`), `catalog/templatetags/member.py`, `templates/partials/header_extra.html`
- 건드리지 않을 파일: `bakery/settings.py`, `catalog/views.py`, `catalog/models.py`, `catalog/context_processors.py`, `catalog/urls.py`, `catalog/templatetags/bakery_format.py`, `templates/base.html`, `templates/catalog/`, `templates/reservations/`, `reservations/`, `docs/`, `harness/`의 `.py`

## 6. 영향을 받는 기능과 지킬 기능 후보

- 영향 범위 표는 `harness/CONTRACT-2.md`에 있다. 배너는 모든 화면(픽업 예약 포함)에 있다.
- 지킬 기능 후보: P1~P4, 배너와 목록 회원가 칸은 골드에게만 보임, 머리글의 등급 선택, 주문 저장과 주문 완료 화면.
- 경계 데이터 후보: 일의 자리가 있는 정가(4,355원 → 일반 4,355원), 2,990원 → 2,690원, 5,000원 → 4,500원.
- `notes/keep-2.md`에는 P1만 있다. P2~P4와 새 기능 2개(골드에게만 보이는 배너, 등급 선택)가 빠져 있다.

## 7. 15%로 바꿀 곳

지금은 **4곳**이다: `bakery/settings.py:69`, `catalog/shop_views.py:70`, `catalog/shop_views.py:92`, `templates/partials/header_extra.html:11`. 고친 뒤에는 설정 1곳이어야 한다.
