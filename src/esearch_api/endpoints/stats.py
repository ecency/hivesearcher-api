import os
from collections import OrderedDict

import elasticsearch

from flask_restful import Resource

from esearch_api.auth import authenticate
from esearch_api.util import assert_env_vars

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


class Stats(Resource):
    method_decorators = [authenticate]

    def get(self, **kwargs):

        try:
            res = es.count(index=ES_INDEX_NAME)
        except (elasticsearch.ApiError, elasticsearch.TransportError):
            # Return empty when an error occured
            rv = OrderedDict([('took', 1), ('hits', 0), ('count', 0)])
            return rv, 200

        total_hits = res['count']
        rv = OrderedDict([('hits', total_hits)])

        return rv, 200
