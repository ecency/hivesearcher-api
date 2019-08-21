import os

from flask_restful import Resource
from flask_restful import reqparse
from sqlalchemy import create_engine, text

from esearch_api.auth import authenticate
from esearch_api.util import assert_env_vars

assert_env_vars('HIVE_DB_URI')

db_url = os.environ.get('HIVE_DB_URI')
db_engine = create_engine(db_url)


class SearchPath(Resource):
    method_decorators = [authenticate]

    def post(self, **kwargs):
        parser = reqparse.RequestParser(trim=True)
        parser.add_argument('q', required=True, location=['json'])
        args = parser.parse_args()

        q = args['q']

        sql = text(
            '''SELECT "path" from path_index WHERE "path" LIKE ( :search || '%')  ORDER BY created_at DESC LIMIT 20''')

        rows = db_engine.execute(sql, search=q)

        rv = [x.path for x in rows]

        return rv
