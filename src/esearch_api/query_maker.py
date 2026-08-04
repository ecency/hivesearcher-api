from collections import OrderedDict
from esearch_api.constants import (
    RESULT_PAGE_SIZE,
    RELEVANCE_RECENCY_OFFSET,
    RELEVANCE_RECENCY_SCALE,
    RELEVANCE_RECENCY_DECAY,
)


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
# Gentle, multi-year recency decay — used only by the "relevance" sort.
# Unlike the popularity sort's aggressive 30-day Gaussian, this is an
# exponential decay with a grace `offset` (recent posts keep full weight) and a
# multi-year `scale`, so it only de-prioritises genuinely old content rather
# than chasing freshness. exp (not gauss) keeps a softer tail, so a strong
# 9-year-old match still scores instead of dropping to ~0. It exists to
# counteract the 2016-2018 payout inflation in ln2p(payout) — not to make
# relevance behave like popularity. Parameters live in constants.py.
_RELEVANCE_RECENCY = {
    "exp": {
        "created_at": {
            "origin": "now",
            "offset": RELEVANCE_RECENCY_OFFSET,
            "scale": RELEVANCE_RECENCY_SCALE,
            "decay": RELEVANCE_RECENCY_DECAY,
        }
    }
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

    # Filter-only search (e.g. "everything by @user"): there is no free text
    # left after parsing, and a query_string query with an empty query matches
    # nothing at all. match_all hands the selection over to the term filters
    # above, and the function_score branches below still order the result set
    # by payout and recency.
    has_text = bool(user_query.query_string)
    must = _build_text_query(user_query.query_string) if has_text else {"match_all": {}}

    bool_query = {
        "bool": {
            "must": must,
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
        # The 30-day Gaussian is steep enough to underflow: 0.5^((age/30)^2) is
        # ~2.5e-45 at one year and casts to exactly 0.0f past ~13 months, so a
        # result set that is entirely old scores 0 throughout and comes back in
        # index order with payout having no say at all. Measured on the live
        # index: every one of one author's 4,815 pre-2020 posts scored 0.0, and
        # a $194 post ranked below a $0.81 one.
        #
        # The explicit _score first keeps the ranking above identical wherever
        # scores still discriminate (verified: same top 10 for a normal text
        # query, with and without this). payout then orders the decayed tail,
        # which is what "popularity" means once recency has stopped saying
        # anything, and created_at makes the order deterministic for scrolling.
        sort = [
            {"_score": {"order": "desc"}},
            {"payout": {"order": "desc"}},
            {"created_at": {"order": "desc"}},
        ]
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
        # 'relevance' (default): BM25 text score is the lead signal
        # (boost_mode="multiply"), lifted by post value and nudged down by a
        # *gentle* multi-year recency decay. The decay only exists to stop
        # Hive's 2016-2018 reward-era posts — whose inflated payouts dominate
        # ln2p(payout) — from monopolising all-time results. It is far softer
        # than the popularity sort's 30-day freshness (see _RELEVANCE_RECENCY),
        # so strong older matches stay findable. An earlier attempt that reused
        # the aggressive popularity decay here pulled low-quality recent posts
        # above strong matches — hence the wide scale + grace offset.
        outer_query = {
            "function_score": {
                "query": bool_query,
                "functions": [_PAYOUT_FACTOR, _RELEVANCE_RECENCY],
                "score_mode": "multiply",
                "boost_mode": "multiply",
            }
        }

    query_body = OrderedDict({
        "query": outer_query,
        "sort": sort,
        "size": RESULT_PAGE_SIZE,
        "track_total_hits": True,
    })

    # Only highlight when there is something the user actually typed. With
    # require_field_match off, Lucene hands the highlighter the terms from the
    # FILTER clauses too, so a bare tag:travel would come back with "travel"
    # marked up and a body fragment centred on wherever that word happens to
    # appear - presented as a match for a search term that was never entered.
    # Skipping the block also skips re-analysing body_sanitized for every hit.
    if has_text:
        query_body["highlight"] = {
            "require_field_match": False,
            "pre_tags": ["<mark>"],
            "post_tags": ["</mark>"],
            "fields": [
                {"title": {"fragment_size": 100, "number_of_fragments": 1}},
                {"body_sanitized": {"fragment_size": 200, "number_of_fragments": 1}},
            ],
        }

    return dict(query_body)
