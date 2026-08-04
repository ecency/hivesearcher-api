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

    def test_token_must_start_a_word(self):
        """A token glued to a preceding word is ordinary text, not a filter."""
        q = UserQueryString('prototype:v2')
        self.assertIsNone(q.type)
        self.assertEqual(q.query_string, UserQueryString.escape_special('prototype:v2'))

        q = UserQueryString('subcategory:hive-1')
        self.assertIsNone(q.category)
        self.assertEqual(q.query_string, UserQueryString.escape_special('subcategory:hive-1'))

        q = UserQueryString('filetype:pdf hive')
        self.assertIsNone(q.type)
        self.assertEqual(q.query_string, UserQueryString.escape_special('filetype:pdf hive'))

    def test_real_token_beside_a_lookalike(self):
        """The lookalike stays text and the real token still filters."""
        q = UserQueryString('prototype:v2 type:post')
        self.assertEqual(q.type, 'post')
        self.assertEqual(q.query_string, UserQueryString.escape_special('prototype:v2'))

    def test_removing_a_token_keeps_words_apart(self):
        """Stripping a mid-query token must not join its neighbours."""
        q = UserQueryString('foo tag:a,b bar')
        self.assertEqual(q.tags, ['a', 'b'])
        self.assertEqual(q.query_string, 'foo bar')
