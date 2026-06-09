import unittest

from esearch_api.constants import RELEVANCE_RECENCY_OFFSET, RELEVANCE_RECENCY_SCALE
from esearch_api.query_maker import make_query_body
from esearch_api.user_query_parser import UserQueryString


def _bool_query(body):
    """Return the inner bool query, whether or not it's wrapped in function_score."""
    q = body["query"]
    if "function_score" in q:
        q = q["function_score"]["query"]
    return q["bool"]


def _function_score(body):
    return body["query"].get("function_score")


def _has_factor(functions, field):
    return any(f.get("field_value_factor", {}).get("field") == field for f in functions)


def _has_gauss(functions, field):
    return any(field in f.get("gauss", {}) for f in functions)


def _has_exp(functions, field):
    return any(field in f.get("exp", {}) for f in functions)


def _exp_decay(functions, field):
    return next(f["exp"][field] for f in functions if field in f.get("exp", {}))


class QueryMakerCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.maxDiff = None

    # --- text query & always-on filters ---

    def test_text_query_preserved(self):
        body = make_query_body(UserQueryString('lorem ipsum'), user_sort='relevance')
        must = _bool_query(body)["must"]
        # query_string keeps the documented syntax (quotes, -exclude, AND/OR/NOT).
        self.assertIn("query_string", must["bool"]["must"])
        self.assertEqual(must["bool"]["must"]["query_string"]["query"], 'lorem ipsum')

    def test_spam_filters_always_on(self):
        must_not = _bool_query(make_query_body(UserQueryString('lorem ipsum'),
                                               user_sort='relevance'))["must_not"]
        self.assertIn({"term": {"is_grayed": True}}, must_not)
        self.assertIn({"range": {"flag_weight": {"gte": 3.0}}}, must_not)

    def test_nsfw_filtered_by_default(self):
        must_not = _bool_query(make_query_body(UserQueryString('lorem ipsum'),
                                               user_sort='relevance'))["must_not"]
        self.assertIn({"term": {"tags": "nsfw"}}, must_not)
        self.assertIn({"term": {"tags": "dporn"}}, must_not)

    def test_include_nsfw_drops_nsfw_filter(self):
        must_not = _bool_query(make_query_body(UserQueryString('lorem ipsum'),
                                               user_sort='relevance',
                                               include_nsfw=True))["must_not"]
        self.assertNotIn({"term": {"tags": "nsfw"}}, must_not)
        self.assertIn({"term": {"is_grayed": True}}, must_not)  # spam filters still apply

    # --- structured filters ---

    def test_author_tag_type_filters(self):
        filters = _bool_query(make_query_body(
            UserQueryString('lorem ipsum author:good-karma tag:esteem tag:surfer type:post'),
            user_sort='relevance'))["filter"]
        self.assertIn({"term": {"author": "good-karma"}}, filters)
        self.assertIn({"term": {"tags": "esteem"}}, filters)
        self.assertIn({"term": {"tags": "surfer"}}, filters)
        self.assertIn({"range": {"depth": {"lte": 0}}}, filters)  # type:post

    def test_hide_low_adds_quality_floor(self):
        filters = _bool_query(make_query_body(UserQueryString('lorem ipsum'),
                                              user_sort='relevance',
                                              hide_low=True))["filter"]
        self.assertIn({"range": {"payout": {"gte": 0.5}}}, filters)
        self.assertIn({"range": {"author_rep": {"gte": 25}}}, filters)

    # --- sort modes ---

    def test_relevance_is_payout_weighted_bm25_with_gentle_recency(self):
        fs = _function_score(make_query_body(UserQueryString('lorem ipsum'),
                                             user_sort='relevance'))
        self.assertIsNotNone(fs)
        self.assertEqual(fs["boost_mode"], "multiply")              # keeps BM25 text score
        self.assertTrue(_has_factor(fs["functions"], "payout"))
        # Gentle multi-year exp decay counteracts the 2016-18 payout era-bias...
        self.assertTrue(_has_exp(fs["functions"], "created_at"))
        # ...but NOT the popularity sort's aggressive 30-day Gaussian.
        self.assertFalse(_has_gauss(fs["functions"], "created_at"))

    def test_relevance_recency_is_gentle_and_tunable(self):
        fs = _function_score(make_query_body(UserQueryString('lorem ipsum'),
                                             user_sort='relevance'))
        decay = _exp_decay(fs["functions"], "created_at")
        # Wide scale + grace offset (from constants) = "don't bury old gems",
        # which is what keeps relevance from collapsing into the popularity sort.
        self.assertEqual(decay["offset"], RELEVANCE_RECENCY_OFFSET)
        self.assertEqual(decay["scale"], RELEVANCE_RECENCY_SCALE)

    def test_popularity_is_payout_and_recency(self):
        fs = _function_score(make_query_body(UserQueryString('lorem ipsum'),
                                             user_sort='popularity'))
        self.assertIsNotNone(fs)
        self.assertEqual(fs["boost_mode"], "multiply")              # text-aware (was "replace")
        self.assertTrue(_has_factor(fs["functions"], "payout"))
        self.assertTrue(_has_gauss(fs["functions"], "created_at"))

    def test_relevance_and_popularity_use_distinct_recency(self):
        # The two value-aware sorts must not converge on the same algorithm:
        # popularity chases freshness (fast 30-day Gaussian); relevance only
        # de-prioritises genuinely old content (gentle multi-year exp).
        rel = _function_score(make_query_body(UserQueryString('x'), user_sort='relevance'))
        pop = _function_score(make_query_body(UserQueryString('x'), user_sort='popularity'))
        self.assertTrue(_has_exp(rel["functions"], "created_at"))
        self.assertFalse(_has_gauss(rel["functions"], "created_at"))
        self.assertTrue(_has_gauss(pop["functions"], "created_at"))
        self.assertFalse(_has_exp(pop["functions"], "created_at"))

    def test_newest_sorts_by_date_without_scoring(self):
        body = make_query_body(UserQueryString('lorem ipsum'), user_sort='newest')
        self.assertNotIn("function_score", body["query"])
        self.assertEqual(body["sort"], [{"created_at": {"order": "desc"}}])

    def test_page_size_and_total_hits(self):
        body = make_query_body(UserQueryString('lorem ipsum'), user_sort='relevance')
        self.assertEqual(body["size"], 40)
        self.assertTrue(body["track_total_hits"])
