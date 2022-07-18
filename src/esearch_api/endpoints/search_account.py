from collections import OrderedDict

from flask_restful import Resource
from flask_restful import reqparse
from sqlalchemy import or_, and_, func
from datetime import timedelta

from esearch_api.auth import authenticate
from esearch_api.db import session_maker
from esearch_api.endpoints.helper import reputation_to_score
from esearch_api.model import AccountCache
from esearch_api.util import now_utc

class SearchAccount(Resource):
    method_decorators = [authenticate]

    def post(self, **kwargs):
        parser = reqparse.RequestParser(trim=True)
        parser.add_argument('q', location=['json'])
        parser.add_argument('limit', type=int, choices=(5, 10, 20, 40), default=20, location=['json'])
        parser.add_argument('random', type=int, choices=(0, 1), default=1, location=['json'])
        args = parser.parse_args()

        q = args['q']
        limit = args['limit']
        random = args['random']

        db_session = session_maker()

        query = db_session.query(AccountCache)
        min_date = now_utc() - timedelta(days=365)
        
        if random:
            query = query.filter(AccountCache.about != '').filter(AccountCache.full_name != '').filter(AccountCache.updated >= min_date).order_by(func.random())

        if q:
            q_f = '%{}%'.format(q)
            or_list = or_(AccountCache.name == q, and_(AccountCache.full_name!='', AccountCache.about!='', AccountCache.name.ilike(q_f)), and_(AccountCache.full_name!='', AccountCache.about!='', AccountCache.full_name.ilike(q_f)), and_(AccountCache.full_name!='', AccountCache.about!='', AccountCache.about.ilike(q_f)))
            query = query.filter(or_list)

        rows = query.limit(limit).all()

        rv = [OrderedDict(
            [
                ('name', x.name),
                ('full_name', x.full_name),
                ('about', x.about),
                ('updated', x.updated),
                ('reputation', float("{:.2f}".format(reputation_to_score(x.reputation))))
            ]) for x in rows]

        db_session.close()

        return rv
