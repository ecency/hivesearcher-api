import unittest

from esearch_api.user_query_parser import UserQueryString


class UserQueryStringCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pass

    def test_query_string(self):
        """
        Should grab author, tags, type and query
        """
        q = 'lorem ipsum author:bill tag:foo type:comment category:hive-120078'
        s = UserQueryString(q)

        self.assertEqual(s.author, 'bill')
        self.assertEqual(s.tags, ['foo'])
        self.assertEqual(s.type, 'comment')
        self.assertEqual(s.category, 'hive-120078')
        self.assertEqual(s.query_string, 'lorem ipsum')

    def test_query_string_01(self):
        """
        No author, tag and type. Should trim and replace multi spaces
        """
        q = ' lorem     ipsum    '
        s = UserQueryString(q)

        self.assertEqual(s.author, None)
        self.assertEqual(s.tags, [])
        self.assertEqual(s.type, None)
        self.assertEqual(s.query_string, 'lorem ipsum')

    def test_query_string_02(self):
        """
        Wrong author, tag, type declaration
        """
        q = 'lorem ipsum author: bill tag: foo type :loo'
        s = UserQueryString(q)

        self.assertEqual(s.author, None)
        self.assertEqual(s.tags, [])
        self.assertEqual(s.type, None)
        self.assertEqual(s.query_string, 'lorem ipsum author\: bill tag\: foo type \:loo')

    def test_query_string_03(self):
        """
        Should merge tags from multiple declaration. Should make unique
        """
        q = 'lorem ipsum tag:foo tag:bar tag:baz tag:bar dolor sit amet'
        s = UserQueryString(q)
        self.assertEqual(s.tags, ['bar', 'baz', 'foo'])
        self.assertEqual(s.query_string, 'lorem ipsum dolor sit amet')

    def test_query_string_04(self):
        """
        Author and type should grab first match
        """
        q = 'lorem ipsum author:good-karma author:talhasch type:comment type:post'
        s = UserQueryString(q)
        self.assertEqual(s.author, 'good-karma')
        self.assertEqual(s.type, 'comment')
        self.assertEqual(s.query_string, 'lorem ipsum')

    def test_query_string_05(self):
        """
        Should escape special characters
        """
        q = 'lorem&ipsum dolor^ sit !amet lepresum'
        s = UserQueryString(q)

        self.assertEqual(s.query_string, 'lorem\&ipsum dolor\^ sit \!amet lepresum')
