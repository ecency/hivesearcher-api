import math
from collections import OrderedDict

import elasticsearch
import pytz
from dateutil import parser as date_parser
from flask_restful import Resource
from flask_restful import reqparse
from sqlalchemy import create_engine, text
from xonfig import get_option

from esearch_api.auth import authenticate
from esearch_api.constants import RESULT_PAGE_SIZE, SCROLL_LIFETIME
from esearch_api.query_maker import make_query_body
from esearch_api.user_query_parser import UserQueryString
from esearch_api.util import ms_to_s

ES_URL = get_option('ES', 'URL')
ES_INDEX_NAME = get_option('ES', 'INDEX')

es = elasticsearch.Elasticsearch(ES_URL)

db_url = get_option('HIVE', 'URL')
db_engine = create_engine(db_url)


def query_validator(q):
    if q == '':
        raise ValueError('Query required')

    if len(q) > 100:
        raise ValueError('Query string too long! Max 50 characters.')

    parsed = UserQueryString(q)

    if len(parsed.tags) > 5:
        raise ValueError('Maximum 5 tags!')

    if parsed.type is not None and parsed.type not in ['post', 'comment']:
        raise ValueError('Type must be "comment" or "post"')

    if parsed.query_string == '':
        raise ValueError('Parsed query is empty!')

    return parsed


def make_result(doc):
    def format_date(str_date):
        return date_parser.parse(str_date).replace(tzinfo=pytz.utc).isoformat()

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
        ('title', source['title']),
        ('title_marked', title_marked),
        ('body', source['body']),
        ('body_marked', body_marked),
        ('img_url', source['img_url']),
        ('payout', source['payout']),
        ('total_votes', source['total_votes']),
        ('up_votes', source['up_votes']),
        ('created_at', format_date(source['created_at'])),
        ('tags', source['tags']),
        ('app', source['app']),
        ('depth', source['depth'])
    ])


"""
class Search(Resource):
    method_decorators = [authenticate]

    def post(self):
        parser = reqparse.RequestParser(trim=True)
        parser.add_argument('q', required=True, type=query_validator, location=['json'])
        parser.add_argument('sort', choices=('popularity', 'newest', 'relevance'), default='relevance',
                            location=['json'])
        parser.add_argument('scroll_id', default='', location=['json'])
        parser.add_argument('type', default='post', choices=('all', 'comment', 'post'), location=['json'])
        args = parser.parse_args()

        scroll_id = args['scroll_id']

        query_body = make_query_body(args['q'], args['sort'])

        try:
            res = es.search(index=ES_INDEX_NAME, body=query_body, scroll=SCROLL_LIFETIME, size=RESULT_PAGE_SIZE)
        except elasticsearch.ElasticsearchException:
            # Return empty when an error occured
            rv = OrderedDict([('took', 1), ('hits', 0), ('results', [])])
            return rv, 200

        if scroll_id:
            try:
                res = es.scroll(scroll_id, scroll=SCROLL_LIFETIME)
            except elasticsearch.exceptions.NotFoundError:
                pass

        took = ms_to_s(res['took'])
        total_hits = res['hits']['total']

        results = []

        for hit in res['hits']['hits']:
            results.append(make_result(hit))

        rv = OrderedDict([('took', took), ('hits', total_hits), ('results', results)])

        if len(results) >= RESULT_PAGE_SIZE:
            rv['scroll_id'] = res['_scroll_id']

        return rv, 200
"""

"""
class SearchPaged(Resource):
    method_decorators = [authenticate]

    def post(self):
        parser = reqparse.RequestParser(trim=True)
        parser.add_argument('q', required=True, type=query_validator, location=['json'])
        parser.add_argument('sort', choices=('popularity', 'newest', 'relevance'), default='relevance',
                            location=['json'])
        parser.add_argument('page', default=1, choices=(set(range(1, 11))), type=int, location=['json'])
        args = parser.parse_args()

        query_body = make_query_body(args['q'], args['sort'])
        query_body['from'] = (args['page'] - 1) * RESULT_PAGE_SIZE

        try:
            res = es.search(index=ES_INDEX_NAME, body=query_body)
        except elasticsearch.ElasticsearchException:
            # Return empty when an error occurred
            rv = OrderedDict([('took', 1), ('hits', 0), ('pages', 0), ('results', [])])
            return rv, 200

        took = ms_to_s(res['took'])
        total_hits = res['hits']['total']
        pages = math.ceil(total_hits / RESULT_PAGE_SIZE)

        results = []

        for hit in res['hits']['hits']:
            results.append(make_result(hit))

        rv = OrderedDict([('took', took), ('hits', total_hits), ('pages', pages), ('results', results)])

        return rv, 200
"""

'''
class SearchFollower(Resource):
    method_decorators = [authenticate]

    def post(self, following):
        parser = reqparse.RequestParser(trim=True)
        parser.add_argument('q', required=True, location=['json'])
        args = parser.parse_args()

        q = args['q']

        sql = text("""
            SELECT * FROM (
                   SELECT
                     t2.name, t2.display_name AS full_name, t2.reputation
                   FROM public.hive_follows t1 
                   LEFT JOIN hive_accounts t2 ON t1.follower = t2.id AND t2.name LIKE ( :search || '%') 
                   WHERE t1.following = (SELECT id  FROM hive_accounts WHERE "name" = :following) AND t1.state = 1
            ) AS drv1 WHERE name IS NOT NULL ORDER BY reputation DESC LIMIT 20
        """)

        rows = db_engine.execute(sql, following=following, search=q)

        rv = [OrderedDict([('name', x.name), ('full_name', x.full_name), ('reputation', x.reputation)]) for x in rows]

        return rv
'''

'''
class SearchFollowing(Resource):
    method_decorators = [authenticate]

    def post(self, follower):
        parser = reqparse.RequestParser(trim=True)
        parser.add_argument('q', required=True, location=['json'])
        args = parser.parse_args()

        q = args['q']

        sql = text("""
            SELECT * FROM (
                   SELECT
                     t2.name, t2.display_name AS full_name, t2.reputation
                   FROM public.hive_follows t1 
                   LEFT JOIN hive_accounts t2 ON t1.following = t2.id AND t2.name LIKE ( :search || '%') 
                   WHERE t1.follower = (SELECT id  FROM hive_accounts WHERE "name" = :follower) AND t1.state = 1
            ) AS drv1 WHERE name IS NOT NULL ORDER BY reputation DESC LIMIT 20
        """)

        rows = db_engine.execute(sql, follower=follower, search=q)

        rv = [OrderedDict([('name', x.name), ('full_name', x.full_name), ('reputation', x.reputation)]) for x in rows]

        return rv
'''

""""
class SearchPath(Resource):
    method_decorators = [authenticate]

    def post(self):
        parser = reqparse.RequestParser(trim=True)
        parser.add_argument('q', required=True, location=['json'])
        args = parser.parse_args()

        q = args['q']

        sql = text(
            '''SELECT "path" from path_index WHERE "path" LIKE ( :search || '%')  ORDER BY created_at DESC LIMIT 20''')

        rows = db_engine.execute(sql, search=q)

        rv = [x.path for x in rows]

        return rv
"""


class Stats(Resource):
    method_decorators = [authenticate]

    def get(self):

        query_body = {
            'query': {
                'match_all': {}
            },
            'size': 0
        }

        try:
            res = es.search(index=ES_INDEX_NAME, body=query_body)
        except elasticsearch.ElasticsearchException:
            # Return empty when an error occured
            rv = OrderedDict([('took', 1), ('hits', 0), ('count', 0)])
            return rv, 200

        total_hits = res['hits']['total']
        rv = OrderedDict([('hits', total_hits)])

        return rv, 200
