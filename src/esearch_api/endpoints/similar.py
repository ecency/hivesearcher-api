import logging
from collections import OrderedDict
from datetime import datetime, timedelta

import elasticsearch
import pytz
from flask_restful import Resource
from flask_restful import reqparse

from esearch_api.auth import authenticate
from esearch_api.endpoints.search import ES_INDEX_NAME, es, make_result, time_type
from esearch_api.query_maker import _nsfw_must_not, _spam_must_not
from esearch_api.util import ms_to_s

logger = logging.getLogger(__name__)

# Recommendations only need a few rows; the client de-dupes to one per author
# and renders at most 3. A small over-fetch gives that de-dup headroom.
SIMILAR_RESULT_SIZE = 20

# Default recency window when the caller doesn't pass `since`. The window is
# also the latency lever: more_like_this scores the candidate set, so bounding
# it to recent posts keeps this fast instead of scanning the whole index.
SIMILAR_SINCE_DAYS = 182


class Similar(Resource):
    method_decorators = [authenticate]

    def post(self, **kwargs):
        parser = reqparse.RequestParser(trim=True)
        parser.add_argument('author', required=True, location=['json'])
        parser.add_argument('permlink', required=True, location=['json'])
        parser.add_argument('title', default='', location=['json'])
        parser.add_argument('body', default='', location=['json'])
        parser.add_argument('tags', type=str, action='append', location=['json'])
        parser.add_argument('since', type=time_type, location=['json'])
        parser.add_argument('include_nsfw', type=int, choices=(1, 0), default=0, location=['json'])
        args = parser.parse_args()

        tags = args['tags'] or []
        since = args['since'] or (
            datetime.utcnow().replace(tzinfo=pytz.utc) - timedelta(days=SIMILAR_SINCE_DAYS))

        # Build the "like" document from the source post itself rather than
        # referencing it by _id — the post may not be indexed yet, and the
        # caller already has its text.
        like_doc = {
            'title': args['title'] or '',
            'body_sanitized': (args['body'] or '')[:4000],
            'tags': tags,
        }

        must_not = _spam_must_not()
        if not args['include_nsfw']:
            must_not += _nsfw_must_not()
        # "Read next" is about discovering other authors. Excluding the source
        # author also drops the post itself and stops prolific same-topic
        # authors from crowding out every recommendation slot.
        must_not.append({'term': {'author': args['author']}})

        query_body = {
            'size': SIMILAR_RESULT_SIZE,
            'query': {
                'bool': {
                    'must': {
                        'more_like_this': {
                            'fields': ['title^3', 'body_sanitized', 'tags^2'],
                            'like': [{'doc': like_doc}],
                            'min_term_freq': 1,
                            'max_query_terms': 30,
                            'min_doc_freq': 4,
                            'minimum_should_match': '25%',
                        }
                    },
                    'filter': [
                        {'range': {'depth': {'lte': 0}}},
                        {'range': {'created_at': {'gte': since.isoformat()}}},
                    ],
                    'must_not': must_not,
                }
            },
        }

        try:
            res = es.search(index=ES_INDEX_NAME, body=query_body)
        except (elasticsearch.ApiError, elasticsearch.TransportError):
            # Log instead of silently returning empty so failures stay visible.
            logger.exception('es similar failed')
            # X-Accel-Expires: 0 keeps the nginx /similar cache from storing
            # this empty fallback as if it were a real answer.
            return OrderedDict([('took', 1), ('hits', 0), ('results', [])]), 200, {'X-Accel-Expires': '0'}

        took = ms_to_s(res['took'])
        total_hits = res['hits']['total']
        total_hits = total_hits['value'] if isinstance(total_hits, dict) else total_hits

        results = [make_result(hit) for hit in res['hits']['hits']]

        # nginx caches /similar for a day; an empty answer (new post, thin
        # index window) gets only 10 minutes so it can fill in soon.
        headers = {} if results else {'X-Accel-Expires': '600'}

        return OrderedDict([
            ('took', took),
            ('hits', total_hits),
            ('results', results),
        ]), 200, headers
