import unittest

from esearch_api.db import enable_test_mode

enable_test_mode()

from .user_query_parser_test import UserQueryStringCase
from .query_maker import QueryMakerCase
from .util_test import UtilTestCase
from .api_test import ApiTestCase
from .payment_verifier import PaymentVerifierTestCase


def make_suite():
    test_1 = unittest.TestLoader().loadTestsFromTestCase(UserQueryStringCase)
    test_2 = unittest.TestLoader().loadTestsFromTestCase(QueryMakerCase)
    test_3 = unittest.TestLoader().loadTestsFromTestCase(UtilTestCase)
    test_4 = unittest.TestLoader().loadTestsFromTestCase(ApiTestCase)
    test_5 = unittest.TestLoader().loadTestsFromTestCase(PaymentVerifierTestCase)

    suite = unittest.TestSuite([test_1, test_2, test_3, test_4, test_5])
    return suite


def do_tests():
    runner = unittest.TextTestRunner()
    test_suite = make_suite()
    runner.run(test_suite)
