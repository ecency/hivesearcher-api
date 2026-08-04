import unittest

from esearch_api.db import enable_test_mode

enable_test_mode()

from .user_query_parser_test import UserQueryStringCase
from .query_maker import QueryMakerCase
from .query_validator_test import QueryValidatorCase
from .util_test import UtilTestCase
from .api_test import ApiTestCase


def make_suite():
    test_1 = unittest.TestLoader().loadTestsFromTestCase(UserQueryStringCase)
    test_2 = unittest.TestLoader().loadTestsFromTestCase(QueryMakerCase)
    test_3 = unittest.TestLoader().loadTestsFromTestCase(QueryValidatorCase)
    test_4 = unittest.TestLoader().loadTestsFromTestCase(UtilTestCase)
    test_5 = unittest.TestLoader().loadTestsFromTestCase(ApiTestCase)

    suite = unittest.TestSuite([test_1, test_2, test_3, test_4, test_5])
    return suite


def do_tests():
    runner = unittest.TextTestRunner()
    test_suite = make_suite()
    result = runner.run(test_suite)

    # Without this the runner reports failures on stdout and still exits 0, so
    # a red suite reads as a green one to anything checking the exit status.
    if not result.wasSuccessful():
        raise SystemExit(1)
