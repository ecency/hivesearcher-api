import os
from collections import OrderedDict

from flask_restful import Resource
from flask_restful import reqparse
from sqlalchemy import create_engine, text

from esearch_api.auth import authenticate
from esearch_api.util import assert_env_vars
import json

assert_env_vars('HIVE_DB_URI')

db_url = os.environ.get('HIVE_DB_URI')
db_engine = create_engine(db_url)


def get_full_name(row):
    try:
        js = json.loads(row.json_metadata)
    except BaseException:
        return ""

    if "profile" in js and "name" in js["profile"]:
        return js["profile"]["name"]

    return ""


class SearchFollower(Resource):
    method_decorators = [authenticate]

    def post(self, following, **kwargs):
        parser = reqparse.RequestParser(trim=True)
        parser.add_argument('q', required=True, location=['json'])
        args = parser.parse_args()

        q = args['q']

        sql = text("""
            SELECT * FROM (
                   SELECT
                     t2.name, t2.posting_json_metadata AS json_metadata, t2.reputation
                   FROM public.hive_follows t1 
                   LEFT JOIN hive_accounts t2 ON t1.follower = t2.id AND t2.name LIKE ( :search || '%') 
                   WHERE t1.following = (SELECT id  FROM hive_accounts WHERE "name" = :following) AND t1.state = 1
            ) AS drv1 WHERE name IS NOT NULL ORDER BY reputation DESC LIMIT 20
        """)

        rows = db_engine.execute(sql, following=following, search=q)

        rv = [OrderedDict([('name', x.name), ('full_name', get_full_name(x)), ('reputation', x.reputation)]) for x in rows]

        return rv
