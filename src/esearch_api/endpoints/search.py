import logging
import math
import os
from collections import OrderedDict
from datetime import datetime

import elasticsearch
import pytz
from dateutil import parser as date_parser
from flask_restful import Resource
from flask_restful import reqparse

from esearch_api.auth import authenticate
from esearch_api.constants import RESULT_PAGE_SIZE, SCROLL_LIFETIME
from esearch_api.query_maker import make_query_body
from esearch_api.user_query_parser import UserQueryString
from esearch_api.util import assert_env_vars
from esearch_api.util import ms_to_s

logger = logging.getLogger(__name__)

assert_env_vars('ES_URI', 'ES_INDEX')

ES_URI = os.environ.get('ES_URI')
ES_INDEX_NAME = os.environ.get('ES_INDEX')

es = elasticsearch.Elasticsearch(
    ES_URI,
    basic_auth=(os.environ['ES_USER'], os.environ['ES_PASS']) if os.environ.get('ES_USER') else None,
    ca_certs=os.environ.get('ES_CA'),
    verify_certs=bool(os.environ.get('ES_CA')),
    request_timeout=30,
)


def time_type(s):
    try:
        d = datetime.strptime(s, '%Y-%m-%dT%H:%M:%S').replace(tzinfo=pytz.utc)
    except Exception:
        raise ValueError('Not a valid date')

    return d


def query_validator(q):
    if q == '':
        raise ValueError('Query required')

    if len(q) > 100:
        raise ValueError('Query string too long! Max 100 characters.')

    parsed = UserQueryString(q)

    if len(parsed.tags) > 5:
        raise ValueError('Maximum 5 tags!')

    if parsed.type is not None and parsed.type not in ['post', 'comment']:
        raise ValueError('Type must be "comment" or "post"')

    # A query with no free text left after parsing is still valid as long as a
    # selective filter narrows the index: everything by an author, in a
    # category, or under a tag. type: is not selective - on its own it matches
    # every post (or every comment) and, with track_total_hits, counts them
    # all - so it stays rejected, as does a query with nothing in it.
    is_selective = bool(parsed.author or parsed.category or parsed.tags)

    if parsed.query_string == '' and not is_selective:
        raise ValueError('Query is empty! Provide search terms, or an author, '
                         'category or tag to filter by.')

    return parsed


def make_result(doc):
    def format_date(str_date, clean=False):
        if not clean:
            return date_parser.parse(str_date).replace(tzinfo=pytz.utc).isoformat()
        else:
            return date_parser.parse(str_date).replace(microsecond=0).isoformat('T')

    source = doc['_source']

    title_marked = None
    body_marked = None

    if 'highlight' in doc:
        if 'title' in doc['highlight']:
            title_marked = doc['highlight']['title'][0]

        if 'body_sanitized' in doc['highlight']:
            body_marked = doc['highlight']['body_sanitized'][0]

    return OrderedDict([
        ('id', source['post_id']),
        ('author', source['author']),
        ('permlink', source['permlink']),
        ('category', source['category']),
        ('children', source['children']),
        ('author_rep', source['author_rep']),
        ('author_reputation', source['author_rep']),
        ('title', source['title']),
        ('title_marked', title_marked),
        ('body', source['body']),
        ('body_marked', body_marked),
        ('img_url', source['img_url']),
        ('payout', source['payout']),
        ('total_votes', source['total_votes']),
        ('up_votes', source['up_votes']),
        ('created_at', format_date(source['created_at'])),
        ('created', format_date(source['created_at'], True)),
        ('tags', source['tags']),
        ('json_metadata', OrderedDict([('tags', source['tags'])])),
        ('app', source['app']),
        ('depth', source['depth'])
    ])


class Search(Resource):
    method_decorators = [authenticate]

    def post(self, **kwargs):
        parser = reqparse.RequestParser(trim=True)
        parser.add_argument('q', required=True,
                            type=query_validator, location=['json'])
        parser.add_argument('sort', choices=('popularity', 'newest', 'relevance', 'children', 'controversial'), default='relevance',
                            location=['json'])
        parser.add_argument('since', type=time_type, location=['json'])
        parser.add_argument('votes', type=int, location=['json'])
        parser.add_argument('hide_low', type=int, choices=(
            1, 0), default=0, location=['json'])
        parser.add_argument('include_nsfw', type=int, choices=(
            1, 0), default=0, location=['json'])
        parser.add_argument('scroll_id', default='', location=['json'])
        args = parser.parse_args()

        scroll_id = args['scroll_id']

        try:
            if scroll_id:
                # Continue an existing result set. Do NOT reopen a search
                # context here — that leaked a second scroll per paginated call.
                res = es.scroll(scroll_id=scroll_id, scroll=SCROLL_LIFETIME)
            else:
                query_body = make_query_body(args['q'], since_date=args['since'], hide_low=bool(args['hide_low']),
                                             user_sort=args['sort'], votes=args['votes'],
                                             include_nsfw=bool(args['include_nsfw']))
                res = es.search(index=ES_INDEX_NAME, body=query_body, scroll=SCROLL_LIFETIME)
        except elasticsearch.exceptions.NotFoundError:
            # Scroll cursor expired — tell the client to stop, don't replay page 1.
            return OrderedDict([('took', 1), ('hits', 0), ('results', [])]), 200
        except (elasticsearch.ApiError, elasticsearch.TransportError):
            # Log instead of failing silently so context exhaustion / cluster
            # outages are visible rather than masquerading as empty results.
            logger.exception('es search failed (paginating=%s)', bool(scroll_id))
            return OrderedDict([('took', 1), ('hits', 0), ('results', [])]), 200

        took = ms_to_s(res['took'])
        total_hits = res['hits']['total']
        total_hits = total_hits['value'] if isinstance(total_hits, dict) else total_hits

        results = []

        for hit in res['hits']['hits']:
            results.append(make_result(hit))

        rv = OrderedDict(
            [('took', took), ('hits', total_hits), ('results', results)])

        new_scroll_id = res.get('_scroll_id')
        if len(results) >= RESULT_PAGE_SIZE:
            rv['scroll_id'] = new_scroll_id
        elif new_scroll_id:
            # Last/only page: release the context now instead of leaving it to
            # expire. A per-query scroll left open is what exhausted
            # max_open_scroll_context under load.
            try:
                es.clear_scroll(scroll_id=new_scroll_id)
            except (elasticsearch.ApiError, elasticsearch.TransportError):
                pass

        return rv, 200


class SearchPaged(Resource):
    method_decorators = [authenticate]

    def post(self, **kwargs):
        parser = reqparse.RequestParser(trim=True)
        parser.add_argument('q', required=True,
                            type=query_validator, location=['json'])
        parser.add_argument('sort', choices=('popularity', 'newest', 'relevance'), default='relevance',
                            location=['json'])
        parser.add_argument('since', type=time_type, location=['json'])
        parser.add_argument('votes', type=int, location=['json'])
        parser.add_argument('hide_low', type=int, choices=(
            1, 0), default=0, location=['json'])
        parser.add_argument('include_nsfw', type=int, choices=(
            1, 0), default=0, location=['json'])
        parser.add_argument('page', default=1, choices=(
            set(range(1, 11))), type=int, location=['json'])
        args = parser.parse_args()

        query_body = make_query_body(args['q'], since_date=args['since'], hide_low=bool(args['hide_low']),
                                     user_sort=args['sort'], votes=args['votes'],
                                     include_nsfw=bool(args['include_nsfw']))
        query_body['from'] = (args['page'] - 1) * RESULT_PAGE_SIZE

        try:
            res = es.search(index=ES_INDEX_NAME, body=query_body)
        except (elasticsearch.ApiError, elasticsearch.TransportError):
            # Return empty when an error occurred
            rv = OrderedDict(
                [('took', 1), ('hits', 0), ('pages', 0), ('results', [])])
            return rv, 200

        took = ms_to_s(res['took'])
        total_hits = res['hits']['total']
        total_hits = total_hits['value'] if isinstance(total_hits, dict) else total_hits
        pages = math.ceil(total_hits / RESULT_PAGE_SIZE)

        results = []

        for hit in res['hits']['hits']:
            results.append(make_result(hit))

        rv = OrderedDict([('took', took), ('hits', total_hits),
                         ('pages', pages), ('results', results)])

        return rv, 200
