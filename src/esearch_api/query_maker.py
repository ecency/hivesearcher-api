from collections import OrderedDict
from esearch_api.constants import RESULT_PAGE_SIZE


# Always-on quality filters.
#   is_grayed: ~3.5% of corpus, the real spam/abuse signal on Hive.
#   flag_weight >= 3: ~0.12%, heavily-flagged outliers not caught by is_grayed.
# is_hidden / is_paidout are intentionally absent — never written by the indexer.
def _spam_must_not():
    return [
        {"term": {"is_grayed": True}},
        {"range": {"flag_weight": {"gte": 3.0}}},
    ]


# is_nsfw is under-populated (~0.0008% true vs. ~1-2% expected), so combine
# with the `nsfw` tag. Also exclude `dporn` — the adult-content community
# on Hive, where roughly half of posts don't carry the `nsfw` tag explicitly.
def _nsfw_must_not():
    return [
        {"term": {"is_nsfw": True}},
        {"term": {"tags": "nsfw"}},
        {"term": {"tags": "dporn"}},
    ]


# Score-shaping functions shared by the relevance and popularity sorts.
# ln2p(payout) = ln(2 + payout): a gentle multiplier (~0.7 at $0, ~4 at $50)
# that lifts valuable posts without letting payout dominate the text score.
_PAYOUT_FACTOR = {
    "field_value_factor": {"field": "payout", "modifier": "ln2p", "missing": 0}
}
# 30-day Gaussian recency decay — used only by the "popularity" sort.
_RECENCY_30D = {
    "gauss": {"created_at": {"origin": "now", "scale": "30d", "decay": 0.5}}
}


def _build_text_query(query_string):
    # query_string preserves the documented syntax: quoted phrases, -exclude,
    # AND/OR/NOT, field:value, etc. The `fields` array adds per-field boosts
    # without losing those capabilities.
    return {
        "bool": {
            "must": {
                "query_string": {
                    "query": query_string,
                    "fields": ["title^5", "tags^3", "searchable^1"],
                    "default_operator": "AND",
                    "allow_leading_wildcard": "false",
                }
            },
            "should": [
                {"match_phrase": {"title": {"query": query_string, "boost": 10}}},
                {"match_phrase": {"searchable": {"query": query_string, "boost": 2}}},
            ],
        }
    }


def make_query_body(user_query, since_date=None, hide_low=False, user_sort=None,
                    votes=None, include_nsfw=False):
    filters = []

    if user_query.type == 'post':
        filters.append({'range': {'depth': {'lte': 0}}})
    if user_query.type == 'comment':
        filters.append({'range': {'depth': {'gte': 1}}})

    if since_date is not None:
        filters.append({'range': {'created_at': {'gte': since_date.isoformat()}}})

    if hide_low:
        # Raised from payout >= 0.05 (dust) to a threshold that actually filters spam.
        filters.append({'range': {'payout': {'gte': 0.5}}})
        filters.append({'range': {'author_rep': {'gte': 25}}})

    if votes is not None:
        filters.append({'range': {'total_votes': {'gte': votes}}})

    for tag in user_query.tags:
        filters.append({"term": {'tags': tag}})

    if user_query.author:
        filters.append({"term": {'author': user_query.author}})

    if user_query.category:
        filters.append({"term": {'category': user_query.category}})

    must_not = list(_spam_must_not())
    if not include_nsfw:
        must_not.extend(_nsfw_must_not())

    bool_query = {
        "bool": {
            "must": _build_text_query(user_query.query_string),
            "filter": filters,
            "must_not": must_not,
        }
    }

    sort = []
    outer_query = bool_query

    if user_sort == 'popularity':
        # "Fresh + valuable": BM25 multiplied by payout and a 30-day recency
        # decay, so results stay on-topic but the most engaging recent posts
        # rise. (Previously boost_mode was "replace", which threw away the text
        # score and surfaced high-payout posts that barely matched the query.)
        outer_query = {
            "function_score": {
                "query": bool_query,
                "functions": [_PAYOUT_FACTOR, _RECENCY_30D],
                "score_mode": "multiply",
                "boost_mode": "multiply",
            }
        }
    elif user_sort == 'newest':
        sort = [{"created_at": {"order": "desc"}}]
    elif user_sort == 'children':
        sort = [
            {"children": {"order": "desc"}},
            {"created_at": {"order": "desc"}},
        ]
    elif user_sort == 'controversial':
        sort = [
            {"flag_weight": {"order": "desc"}},
            {"payout": {"order": "desc"}},
            {"created_at": {"order": "desc"}},
        ]
    else:
        # 'relevance' (default): BM25 text score nudged by post value, so
        # genuinely useful posts outrank bare keyword matches that have no
        # engagement. No recency term here on purpose — adding one pulled
        # low-quality recent posts above strong matches; use "popularity" for
        # freshness.
        outer_query = {
            "function_score": {
                "query": bool_query,
                "functions": [_PAYOUT_FACTOR],
                "score_mode": "multiply",
                "boost_mode": "multiply",
            }
        }

    query_body = OrderedDict({
        "query": outer_query,
        "highlight": {
            "require_field_match": False,
            "pre_tags": ["<mark>"],
            "post_tags": ["</mark>"],
            "fields": [
                {"title": {"fragment_size": 100, "number_of_fragments": 1}},
                {"body_sanitized": {"fragment_size": 200, "number_of_fragments": 1}},
            ],
        },
        "sort": sort,
        "size": RESULT_PAGE_SIZE,
        "track_total_hits": True,
    })

    return dict(query_body)
