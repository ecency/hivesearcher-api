from flask_restful import reqparse, abort, request
from sqlalchemy import func

from esearch_api.constants import *
from esearch_api.db import session_maker
from esearch_api.model import ApiKey, RequestLog
from esearch_api.util import now_utc, now_utc_date


def authenticate(f):
    def decorator(**kwargs):
        parser = reqparse.RequestParser(bundle_errors=True)
        parser.add_argument('Authorization', required=True, type=str, help='Auth token required.', location=['headers'])
        args = parser.parse_args()

        if args['Authorization'] == "":
            abort(400, code=16, message={'Authorization': 'Authorization token required'})

        db_session = session_maker()

        api_key = db_session.query(ApiKey) \
            .filter(ApiKey.secret == args['Authorization']) \
            .filter(ApiKey.status == API_KEY_STATUS_ON).first()

        if api_key is None:
            db_session.close()
            abort(401, code=17, message={'Authorization': 'Could not authenticate you'})

        request_limit = api_key.package.request_limit

        # Only count today's requests when a finite daily limit applies.
        # Unlimited keys (request_limit IS NULL) skip the count entirely — it
        # was a per-request count(*) over a multi-GB request_logs table for the
        # busiest key, which saturated Postgres and stalled the API.
        request_count = None
        if request_limit is not None:
            request_count = db_session.query(func.count(RequestLog.id)) \
                .filter(RequestLog.api_key == api_key.id) \
                .filter(RequestLog.date == now_utc_date()) \
                .scalar()

            if request_count >= request_limit:
                db_session.close()
                abort(406, code=18, message={'Limit': 'Daily request limit reached'})

        api_key.last_seen = now_utc()

        # Don't log some paths
        if request.path not in ['/stats', '/state']:
            # Log request
            log = RequestLog()
            log.api_key = api_key.id
            log.path = request.path

            if request.data not in [b'', '']:
                log.json = request.json

            log.datetime = now_utc()
            log.date = now_utc_date()
            db_session.add(log)

        db_session.commit()

        kwargs['request_count'] = request_count
        kwargs['request_limit'] = request_limit
        kwargs['key_expires'] = api_key.expires.isoformat() if api_key.expires is not None else None

        db_session.close()

        return f(**kwargs)

    return decorator
