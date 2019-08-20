import math
from collections import OrderedDict

import elasticsearch
from flask_restful import Resource
from flask_restful import reqparse
from sqlalchemy import create_engine
from xonfig import get_option

from esearch_api.auth import authenticate
from esearch_api.constants import RESULT_PAGE_SIZE
from esearch_api.endpoints.helper import query_validator, make_result
from esearch_api.query_maker import make_query_body
from esearch_api.util import ms_to_s

ES_URL = get_option('ES', 'URL')
ES_INDEX_NAME = get_option('ES', 'INDEX')

es = elasticsearch.Elasticsearch(ES_URL)

db_url = get_option('HIVE', 'URL')
db_engine = create_engine(db_url)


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
