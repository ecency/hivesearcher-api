from flask_restful import Resource, abort
from flask_restful import reqparse

from esearch_api.constants import *
from esearch_api.db import session_maker
from esearch_api.helper import gen_payment_key, gen_expire_date
from esearch_api.model import Package, ApiKey


class GenKey(Resource):
    def post(self, **kwargs):
        parser = reqparse.RequestParser(trim=True)
        parser.add_argument('p', required=True, type=int, location=['json'])
        parser.add_argument('u', required=True, location=['json'])
        args = parser.parse_args()

        package_id = args['p']
        username = args['u']

        db_session = session_maker()
        package = db_session.query(Package).filter(Package.id == package_id).filter(Package.list_flag == 1).first()

        if package is None:
            db_session.close()
            abort(400, code=31, message={'Package': 'Invalid package'})

        if package_id == PACKAGE_FREE:
            key = db_session.query(ApiKey).filter(ApiKey.label == username) \
                .filter(ApiKey.status == API_KEY_STATUS_ON) \
                .filter(ApiKey.package_id == PACKAGE_FREE) \
                .limit(1).first()

            if key is not None:
                db_session.close()
                abort(400, code=41, message={'Limit': 'There can be only one active api key per user for free package'})

        key = ApiKey()
        key.package_id = package_id
        key.label = username

        if package_id == 1:
            key.status = API_KEY_STATUS_ON
        else:
            key.status = API_KEY_STATUS_NEW
            key.expires = gen_expire_date()
            key.payment_key = gen_payment_key()

        db_session.add(key)
        db_session.commit()

        rv = {
            'api_key': key.secret,
            'payment_key': key.payment_key
        }

        return rv, 200
