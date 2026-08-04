import re
import unittest

from esearch_api.endpoints.search import query_validator


class QueryValidatorCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pass

    def test_free_text(self):
        """
        Should accept plain search terms
        """
        parsed = query_validator('lorem ipsum')

        self.assertEqual(parsed.query_string, 'lorem ipsum')

    def test_author_only(self):
        """
        Should accept a filter-only query. All posts by an author.
        """
        parsed = query_validator('author:good-karma')

        self.assertEqual(parsed.author, 'good-karma')
        self.assertEqual(parsed.query_string, '')

    def test_tag_only(self):
        """
        Should accept a filter-only query. All posts under a tag.
        """
        parsed = query_validator('tag:esteem')

        self.assertEqual(parsed.tags, ['esteem'])
        self.assertEqual(parsed.query_string, '')

    def test_category_only(self):
        """
        Should accept a filter-only query. All posts in a category.
        """
        parsed = query_validator('category:hive-125125')

        self.assertEqual(parsed.category, 'hive-125125')
        self.assertEqual(parsed.query_string, '')

    def test_comma_separated_tags(self):
        """
        Should accept the comma joined tag token the clients send.
        The token regex stops at whitespace, so multiple tags arrive as one
        comma joined value rather than as several tag: tokens.
        """
        parsed = query_validator('tag:travel,photography')

        self.assertEqual(parsed.tags, ['photography', 'travel'])
        self.assertEqual(parsed.query_string, '')

    def test_leading_space_filter_only(self):
        """
        Should accept a query that is nothing but whitespace and a token.
        That is the shape a client produces when the free text field is empty
        and the filter is simply appended to it.
        """
        parsed = query_validator(' author:demo')

        self.assertEqual(parsed.author, 'demo')
        self.assertEqual(parsed.query_string, '')

    def test_tag_limit(self):
        """
        Should accept 5 tags and reject 6. Clients mirror this cap, so a
        change here has to be matched there.
        """
        parsed = query_validator('tag:a,b,c,d,e')
        self.assertEqual(len(parsed.tags), 5)

        with self.assertRaises(ValueError):
            query_validator('tag:a,b,c,d,e,f')

        # Tags from separate tokens are merged before the count is taken, so
        # splitting them up is not a way past the cap.
        with self.assertRaises(ValueError):
            query_validator('lorem tag:a,b,c,d,e tag:f')

    def test_invalid_type(self):
        """
        Should raise. Only post and comment map onto an indexed depth.
        """
        with self.assertRaises(ValueError):
            query_validator('lorem type:foo')

    def test_type_with_selective_filter(self):
        """
        type: narrows a query that is already selective
        """
        parsed = query_validator('type:post author:good-karma')

        self.assertEqual(parsed.type, 'post')
        self.assertEqual(parsed.author, 'good-karma')
        self.assertEqual(parsed.query_string, '')

    def test_type_only(self):
        """
        Should raise. type: alone is not selective, it matches the whole index.
        """
        with self.assertRaises(ValueError):
            query_validator('type:post')

    def test_empty(self):
        """
        Should raise. Nothing to search for.
        """
        with self.assertRaises(ValueError):
            query_validator('')

        with self.assertRaises(ValueError):
            query_validator('   ')

    def test_too_long_message(self):
        """
        Should raise, stating the limit that is actually enforced.
        The message used to say 50 while the code rejected at 101, leaving no
        way to tell how much to trim. Clients mirror this cap, so the 100 here
        is a cross repo contract, not an arbitrary number.
        """
        with self.assertRaises(ValueError) as ctx:
            query_validator('l' * 101)

        message = str(ctx.exception)
        self.assertIn('100', message)

        # The number quoted has to BE the boundary, not just appear near it.
        stated = int(re.search(r'\d+', message).group())
        self.assertEqual(len(query_validator('l' * stated).query_string), stated)

        with self.assertRaises(ValueError):
            query_validator('l' * (stated + 1))
