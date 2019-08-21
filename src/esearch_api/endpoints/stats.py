import os
from collections import OrderedDict

import elasticsearch

from flask_restful import Resource

from esearch_api.auth import authenticate
from esearch_api.util import assert_env_vars

assert_env_vars('ES_URI', 'ES_INDEX')

ES_URI = os.environ.get('ES_URI')
ES_INDEX_NAME = os.environ.get('ES_INDEX')

es = elasticsearch.Elasticsearch(ES_URI)


class Stats(Resource):
    method_decorators = [authenticate]

    def get(self, **kwargs):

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
