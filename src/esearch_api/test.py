import unittest
from user_query_parser import UserQueryString
from util import ms_to_s


class UtilCase(unittest.TestCase):
    def test_ms_2_s(self):
        """
        Should convert milliseconds to seconds
        """

        self.assertEqual(ms_to_s(9), 0.009)
        self.assertEqual(ms_to_s(50), 0.050)


class UserQueryStringCase(unittest.TestCase):
    def setUp(self):
        pass

    def test_query_string(self):
        """
        Should grab author, tags, and query
        """
        q = 'lorem ipsum author:bill tag:foo'
        s = UserQueryString(q)

        self.assertEqual(s.authors, ['bill'])
        self.assertEqual(s.tags, ['foo'])
        self.assertEqual(s.query_string, 'lorem ipsum')

    def test_query_string_01(self):
        """
        No author and no tag. Should trim and replace multi spaces
        """
        q = ' lorem     ipsum    '
        s = UserQueryString(q)

        self.assertEqual(s.authors, [])
        self.assertEqual(s.tags, [])
        self.assertEqual(s.query_string, 'lorem ipsum')

    def test_query_string_02(self):
        """
        Wrong author and tag declaration
        """
        q = 'lorem ipsum author: bill tag: foo'
        s = UserQueryString(q)

        self.assertEqual(s.authors, [])
        self.assertEqual(s.tags, [])
        self.assertEqual(s.query_string, 'lorem ipsum author\: bill tag\: foo')

    def test_query_string_03(self):
        """
        Should merge authors and tags from multiple declaration. Should make unique
        """
        q = 'lorem ipsum author:bill,jack,bobby author:jack tag:foo tag:bar tag:baz tag:bar dolor sit amet'
        s = UserQueryString(q)

        self.assertEqual(s.authors, ['bill', 'bobby', 'jack'])
        self.assertEqual(s.tags, ['bar', 'baz', 'foo'])
        self.assertEqual(s.query_string, 'lorem ipsum dolor sit amet')

    def test_query_string_05(self):
        """
        Should escape special characters
        """
        q = 'lorem&ipsum dolor^ sit !amet lepresum *'
        s = UserQueryString(q)

        self.assertEqual(s.query_string, 'lorem\&ipsum dolor\^ sit \!amet lepresum \*')


if __name__ == '__main__':
    unittest.main()
