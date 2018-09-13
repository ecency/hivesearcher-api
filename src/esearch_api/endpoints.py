from collections import OrderedDict

import elasticsearch
import pytz
from dateutil import parser as date_parser
from flask_restful import Resource
from flask_restful import reqparse
from xonfig import get_option

from esearch_api.auth import authenticate
from esearch_api.user_query_parser import UserQueryString
from esearch_api.util import ms_to_s

ES_URL = get_option('ES', 'URL')
ES_INDEX_NAME = get_option('ES', 'INDEX')
RESULT_PAGE_SIZE = 20
SCROLL_LIFETIME = '5m'

es = elasticsearch.Elasticsearch(ES_URL)


def query_validator(q):
    if q == '':
        raise ValueError('Query required')

    if len(q) > 100:
        raise ValueError('Query string too long! Max 50 characters.')

    parsed = UserQueryString(q)

    if len(parsed.tags) > 5:
        raise ValueError('Maximum 5 tags!')

    if len(parsed.authors) > 5:
        raise ValueError('Maximum 5 authors!')

    if parsed.query_string == '':
        raise ValueError('Parsed query is empty!')

    return parsed


class PostSearch(Resource):
    method_decorators = [authenticate]

    @staticmethod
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
            ('app', source['app'])
        ])

    def post(self):
        parser = reqparse.RequestParser(trim=True)
        parser.add_argument('q', required=True, type=query_validator, location=['json'])
        parser.add_argument('sort', choices=('popularity', 'newest', 'relevance'), default='relevance',
                            location=['json'])
        parser.add_argument('scroll_id', default='', location=['json'])
        parser.add_argument('type', default='post', choices=('all', 'comment', 'post'), location=['json'])
        args = parser.parse_args()

        scroll_id = args['scroll_id']

        # parsed query
        query = args['q']

        # setup filters
        must_filters = []

        if args['type'] == 'post':
            must_filters.append({'range': {'depth': {'lte': 0}}})

        if args['type'] == 'comment':
            must_filters.append({'range': {'depth': {'gte': 1}}})

        # append tag filters
        for tag in query.tags:
            must_filters.append({"term": {'tags': tag}})

        # append author filters
        for author in query.authors:
            must_filters.append({"term": {'author': author}})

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
        if args['sort'] == 'popularity':
            sort = [
                {"payout": {"order": "desc"}},
                {"up_votes": {"order": "desc"}},
                {"children": {"order": "desc"}},
                {"author_rep": {"order": "desc"}}
            ]
        elif args['sort'] == 'newest':
            sort = {
                "created_at": {
                    "order": "desc"
                }
            }
        else:
            sort = {}

        query_body = {
            "query": {
                "bool": {
                    "must": {
                        "query_string": {
                            "fields": [
                                "searchable"
                            ],
                            "query": query.query_string,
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
            "sort": sort
        }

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
            results.append(self.make_result(hit))

        rv = OrderedDict([('took', took), ('hits', total_hits), ('results', results)])

        if len(results) >= RESULT_PAGE_SIZE:
            rv['scroll_id'] = res['_scroll_id']

        return rv, 200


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
