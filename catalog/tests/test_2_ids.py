"""문제 2의 그 밖의 테스트: 매핑과 테스트의 고유 ID 검사."""

from django.test import SimpleTestCase

from catalog.tests.ids import IdChecks


class IdTest(IdChecks, SimpleTestCase):
    pass
