from flask_restful import Resource

from esearch_api.auth import authenticate


class State(Resource):
    method_decorators = [authenticate]

    def get(self, **kwargs):
        rv = {
            'request_count': kwargs['request_count'],
            'request_limit': kwargs['request_limit'],
            'key_expires': kwargs['key_expires']
        }

        return rv, 200
