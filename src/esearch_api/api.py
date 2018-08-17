from flask import Flask
from flask_restful import Api
from werkzeug.contrib.fixers import ProxyFix
from xonfig import get_option
from flask_restful import Resource, abort
from flask_restful import reqparse
import elasticsearch
from collections import OrderedDict
from esearch_api.user_query_parser import UserQueryString
from esearch_api.util import ms_to_s

es = elasticsearch.Elasticsearch(get_option('ES', 'URL'))


def query_validator(q):
    if q == '':
        raise ValueError('Query required')

    if len(q) > 50:
        raise ValueError('Query string too long! Max 50 characters.')

    parsed = UserQueryString(q)

    if len(parsed.tags) > 5:
        raise ValueError('Maximum 5 tags!')

    if len(parsed.authors) > 5:
        raise ValueError('Maximum 5 authors!')

    if parsed.query_string == '':
        raise ValueError('Parsed query is empty!')

    return parsed


class Search(Resource):
    @staticmethod
    def make_result(doc):
        source = doc['_source']

        title_marked = None
        body_marked = None

        if 'highlight' in doc:
            if 'title' in doc['highlight']:
                title_marked = doc['highlight']['title'][0]

            if 'body' in doc['highlight']:
                body_marked = doc['highlight']['body'][0]

        return OrderedDict([
            ('id', source['post_id']),
            ('author', source['author']),
            ('permlink', source['permlink']),
            ('category', source['category']),
            ('children', source['children']),
            ('author_rep', source['author_rep']),
            ('title', source['title']),
            ('title_marked', title_marked),
            ('body', source['body']),
            ('body_marked', body_marked),
            ('img_url', source['img_url']),
            ('created_at', source['created_at']),
            ('tags', source['tags'])
        ])

    def get(self):
        parser = reqparse.RequestParser(trim=True)
        parser.add_argument('q', required=True, type=query_validator, location=['args', 'json'])
        # parser.add_argument('result_type', choices=('post', 'comment'), default='post', location=['args', 'json'])
        parser.add_argument('sort', choices=('reputation', 'newest'), default='reputation', location=['args', 'json'])
        parser.add_argument('scroll_id', default='', location=['args', 'json'])

        args = parser.parse_args()

        scroll_id = args['scroll_id']

        query = args['q']

        must_filters = [
            {'term': {'depth': 0}},
        ]

        for tag in query.tags:
            must_filters.append({"term": {'tag': tag}})

        query_body = {
            "query": {
                "bool": {
                    "must": {
                        "query_string": {
                            "fields": [
                                "title",
                                "body"
                            ],
                            "query": query.query_string
                        }
                    },

                    "filter": {
                        "bool": {
                            "must": [
                                must_filters
                            ]
                        }
                    }

                }
            },
            "highlight": {
                "pre_tags": ["<mark>"],
                "post_tags": ["</mark>"],
                "fields": [{
                    "title": {"fragment_size": 60, "number_of_fragments": 1}
                }, {
                    "body": {"fragment_size": 400, "number_of_fragments": 1}
                }]
            },
            "sort": {
                "created_at": {
                    "order": "desc"
                }
            }
        }

        res = es.search(index=get_option('ES', 'INDEX'), body=query_body, scroll='5m', size=20)

        if scroll_id:
            try:
                res = es.scroll(scroll_id, scroll='5m')
            except elasticsearch.exceptions.NotFoundError:
                pass

        took = ms_to_s(res['took'])
        total_hits = res['hits']['total']

        results = []

        for hit in res['hits']['hits']:
            results.append(self.make_result(hit))

        # sid = res['_scroll_id']

        # print("Got Hits:  %d" % res['hits']['total'])

        rv = OrderedDict([('took', took), ('hits', total_hits), ('results', results)])

        if total_hits > 0:
            rv['scroll_id'] = res['_scroll_id']

        return rv, 200


app = None


def __flask_setup():
    global app

    app = Flask(__name__)
    app.wsgi_app = ProxyFix(app.wsgi_app)

    app.config['DEVELOPMENT'] = get_option('FLASK', 'DEVELOPMENT')
    app.config['DEBUG'] = get_option('FLASK', 'DEBUG')


def __api_setup():
    global app

    api = Api(app)
    api.add_resource(Search, '/')


def __run_dev_server():
    global app

    app.run(host='127.0.0.1', port=8089)


__flask_setup()
__api_setup()


def main():
    __run_dev_server()


if __name__ == '__main__':
    main()
