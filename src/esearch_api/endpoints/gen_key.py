from flask_restful import Resource, abort
from flask_restful import reqparse

from esearch_api.constants import *
from esearch_api.db import session_maker

from esearch_api.model import ApiKey


class GenKey(Resource):
    def post(self, **kwargs):
        parser = reqparse.RequestParser(trim=True)
        parser.add_argument('u', required=True, location=['json'])
        args = parser.parse_args()

        username = args['u']

        db_session = session_maker()

        key = db_session.query(ApiKey).filter(ApiKey.label == username) \
            .filter(ApiKey.status == API_KEY_STATUS_ON) \
            .limit(1).first()

        if key is not None:
            db_session.close()
            abort(400, code=41, message={'Limit': 'There can be only one active api key per user for free package'})

        key = ApiKey()
        key.package_id = PACKAGE_FREE
        key.label = username
        key.status = API_KEY_STATUS_ON

        db_session.add(key)
        db_session.commit()

        rv = {
            'api_key': key.secret
        }

        return rv, 200
