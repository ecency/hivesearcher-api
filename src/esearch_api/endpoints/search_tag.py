from collections import OrderedDict

from flask_restful import Resource
from flask_restful import reqparse
from sqlalchemy import func

from esearch_api.auth import authenticate
from esearch_api.db import session_maker
from esearch_api.model import TagCache


class SearchTag(Resource):
    method_decorators = [authenticate]

    def post(self, **kwargs):
        parser = reqparse.RequestParser(trim=True)
        parser.add_argument('q', location=['json'])
        parser.add_argument('limit', type=int, choices=(5, 10, 20, 40), default=20, location=['json'])
        parser.add_argument('random', type=int, choices=(0, 1), default=0, location=['json'])
        args = parser.parse_args()

        q = args['q']
        limit = args['limit']
        random = args['random']

        db_session = session_maker()

        query = db_session.query(TagCache)

        if random:
            query = query.order_by(func.random())
        else:
            query = query.order_by(TagCache.repeat.desc())

        if q:
            q_f = '%{}%'.format(q)
            query = query.filter(TagCache.tag.ilike(q_f))

        rows = query.limit(limit).all()

        rv = [OrderedDict(
            [
                ('tag', x.tag),
                ('repeat', x.repeat),
            ]) for x in rows]

        db_session.close()

        return rv
