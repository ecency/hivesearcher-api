from flask_restful import Resource

from esearch_api.db import session_maker
from esearch_api.model import Package


class Packages(Resource):
    def get(self):
        db_session = session_maker()

        packages = db_session.query(Package).filter(Package.list_flag == 1).order_by(Package.id.asc())

        rv = [{'id': x.id, 'name': x.name, 'price': x.price, 'request_limit': x.request_limit} for x in packages]

        db_session.close()

        return rv, 200
