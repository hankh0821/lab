"""회원가 계산. 할인율 설정을 읽고 끝자리를 버리는 곳은 여기 하나다.

화면 코드(뷰)는 member_price를 불러 쓰고, 템플릿은 필터로 쓴다.

    {% load member %}
    {{ product.price|member_price:member_tier|won }}
    {{ member_tier|discount_rate }}
"""

from django import template
from django.conf import settings

register = template.Library()


@register.filter
def discount_rate(tier):
    """회원 등급에 적용하는 할인율(%)."""
    return settings.MEMBER_DISCOUNT_RATES[tier]


@register.filter
def member_price(price, tier):
    """정가와 회원 등급으로 적용할 단가(원)를 계산한다. 할인이 없는 등급은 정가 그대로다."""
    rate = discount_rate(tier)
    if not rate:
        return price
    discounted = price * (100 - rate) // 100
    return discounted - discounted % 10  # 10원 미만 버림
