import json
import os

from flask_restful import reqparse, abort


def authenticate(f):
    def decorator(**kwargs):
        parser = reqparse.RequestParser(bundle_errors=True)
        parser.add_argument('Authorization', required=True, type=str, help='Auth token required.', location=['headers'])
        args = parser.parse_args()

        if args['Authorization'] == "":
            abort(400, message={'Authorization': 'Authorization token required'})

        this_dir = os.path.abspath(os.path.dirname(__file__))

        with open(os.path.join(this_dir, '../../tokens.json'), 'r') as fh:
            tokens = json.loads(fh.read())
            fh.close()

        if args['Authorization'] not in tokens:
            abort(401, message={'Authorization': 'Could not authenticate you'})

        return f(**kwargs)

    return decorator
