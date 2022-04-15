from collections import OrderedDict
from esearch_api.constants import RESULT_PAGE_SIZE


def make_query_body(user_query, since_date=None, hide_low=False, user_sort=None, votes=None):
    # setup filters
    must_filters = []

    if user_query.type == 'post':
        must_filters.append({'range': {'depth': {'lte': 0}}})

    if user_query.type == 'comment':
        must_filters.append({'range': {'depth': {'gte': 1}}})

    # since (date) filter
    if since_date is not None:
        must_filters.append({'range': {'created_at': {'gte': since_date.isoformat()}}})

    if hide_low:
        must_filters.append({'range': {'payout': {'gte': 0.05}}})

    if votes is not None:
        must_filters.append({'range': {'total_votes': {'gte': votes}}})

    # append tag filters
    for tag in user_query.tags:
        must_filters.append({"term": {'tags': tag}})

    # append author filter
    if user_query.author:
        must_filters.append({"term": {'author': user_query.author}})

    # append category filter
    if user_query.category:
        must_filters.append({"term": {'category': user_query.category}})

    query_filter = {"bool": {}}
    if len(must_filters) > 0:
        query_filter = {
            "bool": {
                "must": [
                    must_filters
                ]
            }
        }

    # setup sort
    if user_sort == 'popularity':
        sort = [
            {"payout": {"order": "desc"}},
            {"up_votes": {"order": "desc"}},
            {"children": {"order": "desc"}},
            {"author_rep": {"order": "desc"}}
        ]
    elif user_sort == 'newest':
        sort = {
            "created_at": {"order": "desc"}
        }
    elif user_sort == 'children':
        sort = [
            {"children": {"order": "desc"}},
            {"created_at": {"order": "desc"}},
            {"author_rep": {"order": "desc"}}
        ]
    elif user_sort == 'controversial':
        sort = [
            {"rshares": {"order": "asc"}},
            {"flag_weight": {"order": "desc"}},
            {"payout": {"order": "desc"}},
            {"created_at": {"order": "desc"}}
        ]
    else:
        sort = {}

    query_body = OrderedDict({
        "query": {
            "bool": {
                "must": {
                    "query_string": {
                        "fields": [
                            "searchable"
                        ],
                        "query": user_query.query_string,
                        "default_operator": "AND",
                        "allow_leading_wildcard": "false"
                    }
                },
                "filter": query_filter

            }
        },
        "highlight": {
            "require_field_match": "false",
            "pre_tags": ["<mark>"],
            "post_tags": ["</mark>"],
            "fields": [{
                "title": {"fragment_size": 100, "number_of_fragments": 1}
            }, {
                "body_sanitized": {"fragment_size": 200, "number_of_fragments": 1}
            }]
        },
        "sort": sort,
        "size": RESULT_PAGE_SIZE
    })

    return dict(query_body)
