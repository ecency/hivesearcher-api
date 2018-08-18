import json
import os

from flask_restful import reqparse, abort


def authenticate(f):
    def decorator(**kwargs):
        parser = reqparse.RequestParser(bundle_errors=True)
        parser.add_argument('X-Token', required=True, type=str, help='X-Token required.', location=['headers'])
        args = parser.parse_args()

        if args['X-Token'] == "":
            abort(400, message={'X-Token': 'X-Token required'})

        this_dir = os.path.abspath(os.path.dirname(__file__))

        with open(os.path.join(this_dir, '../../tokens.json'), 'r') as fh:
            tokens = json.loads(fh.read())

        if args['X-Token'] not in tokens:
            abort(401, message={'Auth': 'Could not authenticate you'})

        return f(**kwargs)

    return decorator
