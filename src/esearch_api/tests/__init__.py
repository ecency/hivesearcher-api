import unittest

from .user_query_parser_test import UserQueryStringCase
from .util_test import UtilTestCase
from .api_test import ApiTestCase


def make_suite():
    test_1 = unittest.TestLoader().loadTestsFromTestCase(UserQueryStringCase)
    test_2 = unittest.TestLoader().loadTestsFromTestCase(UtilTestCase)
    test_3 = unittest.TestLoader().loadTestsFromTestCase(ApiTestCase)

    suite = unittest.TestSuite([test_1, test_2, test_3])
    return suite


def do_tests():
    runner = unittest.TextTestRunner()
    test_suite = make_suite()
    runner.run(test_suite)
