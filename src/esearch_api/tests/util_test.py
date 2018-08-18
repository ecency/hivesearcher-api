import unittest

from esearch_api.util import ms_to_s


class UtilTestCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pass

    def test_ms_2_s(self):
        """
        Should convert milliseconds to seconds
        """

        self.assertEqual(ms_to_s(9), 0.009)
        self.assertEqual(ms_to_s(50), 0.050)
