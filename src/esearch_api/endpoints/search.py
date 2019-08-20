from collections import OrderedDict

import elasticsearch
from flask_restful import Resource
from flask_restful import reqparse
from sqlalchemy import create_engine
from xonfig import get_option

from esearch_api.auth import authenticate
from esearch_api.constants import RESULT_PAGE_SIZE, SCROLL_LIFETIME
from esearch_api.endpoints.helper import query_validator, make_result
from esearch_api.query_maker import make_query_body
from esearch_api.util import ms_to_s

ES_URL = get_option('ES', 'URL')
ES_INDEX_NAME = get_option('ES', 'INDEX')

es = elasticsearch.Elasticsearch(ES_URL)

db_url = get_option('HIVE', 'URL')
db_engine = create_engine(db_url)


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
